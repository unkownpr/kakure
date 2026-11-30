// SPDX-License-Identifier: Apache-2.0
//! SPEC §3.11 vault cap'i: gercek cap (65 536). Tablo dolunca ucusta olmayan en eski kayitlar atilir; 400 yalniz tek request'in
//! kendi basina cap'i asmasidir. Sure degil sayi sinanir.
mod common;
use common::*;
use kakure::{restore::restore_text, vault::MAX_ENTRIES, Error, Redactor, Type, Vault};

fn val(n: usize) -> Vec<u8> {
    format!("u{n:08}@vault.example").into_bytes()
}
fn ph(v: &Vault, ix: u32) -> Vec<u8> {
    let mut o = Vec::new();
    v.write_placeholder(ix, &mut o);
    o
}
fn put(v: &mut Vault, n: usize) -> Vec<u8> {
    let ix = v.intern(Type::Email, &val(n), 1).unwrap();
    ph(v, ix)
}
/// (restore sonucu, `unknown` sayisi)
fn restore(v: &Vault, p: &[u8]) -> (Vec<u8>, u64) {
    let mut o = Vec::new();
    let c = restore_text(v, p, &mut o);
    (o, c.unknown)
}
/// `n` farkli deger, her biri `per` degerlik ayri request'lerle (ucustaki request yok).
fn fill(v: &mut Vault, start: usize, n: usize, per: usize) -> usize {
    for i in 0..n {
        if i % per == 0 {
            v.begin_request();
        }
        v.intern(Type::Email, &val(start + i), 1).unwrap();
    }
    start + n
}

#[test]
fn full_table_evicts_oldest_instead_of_400() {
    let mut v = Vault::new(KEY);
    v.begin_request();
    let first = put(&mut v, 0);
    let next = fill(&mut v, 1, MAX_ENTRIES - 1, 64);
    assert_eq!(v.len(), MAX_ENTRIES);
    assert_eq!(restore(&v, &first), (val(0), 0), "dolmadan once kayit duruyor");

    // sonraki request 400 almaz
    v.begin_request();
    let last_new = put(&mut v, next);
    assert!(v.len() <= MAX_ENTRIES);
    assert!(v.len() < MAX_ENTRIES, "atma bos yer acmali (toplu)");
    assert_eq!(restore(&v, &last_new), (val(next), 0));
    // en eski atildi: placeholder `unknown` sayilir, yerinde kalir
    assert_eq!(restore(&v, &first), (first.clone(), 1));
    // aynı deger yeniden gelirse ayni placeholder
    v.begin_request();
    assert_eq!(put(&mut v, 0), first);
    assert_eq!(restore(&v, &first), (val(0), 0));
}

#[test]
fn redactor_masks_new_values_after_table_filled() {
    let mut rng = Rng::new(3);
    let mut r = Redactor::new(KEY);
    fill(r.vault_mut(), 0, MAX_ENTRIES, 100);
    assert_eq!(r.vault().len(), MAX_ENTRIES);
    let (e, s) = (email(&mut rng), secret(&mut rng, 2));
    let body = request(&[user_msg(&format!("mail {e} key {s}"))]);
    let a = r.redact(body.as_bytes()).expect("dolu tabloda 400 yok").expect("maskelenmeli").to_vec();
    assert_eq!((count(&a, e.as_bytes()), count(&a, s.as_bytes())), (0, 0));
    assert_eq!(placeholders(&a).len(), 2);
    // ayni deger, atmadan sonra, ayni placeholder'lar
    let b = r.redact(body.as_bytes()).unwrap().unwrap().to_vec();
    assert_eq!(a, b);
}

#[test]
fn in_flight_values_survive_eviction_finished_ones_do_not() {
    let mut rng = Rng::new(4);
    let mut r = Redactor::new(KEY);
    let e = email(&mut rng);
    let body = request(&[user_msg(&format!("mail {e} please"))]);
    let out = r.redact(body.as_bytes()).unwrap().unwrap().to_vec();
    let p = placeholders(&out).remove(0);
    let flight = r.hold(); // yaniti hala akiyor

    // iki tam cap kadar baska deger: tablo birkac kez dolar ve atilir
    let next = fill(r.vault_mut(), 0, 2 * MAX_ENTRIES, 100);
    assert!(r.vault().len() <= MAX_ENTRIES);
    assert_eq!(restore(r.vault(), &p), (e.clone().into_bytes(), 0), "ucustaki request'in degeri atilmamali");

    drop(flight); // yanit bitti
    fill(r.vault_mut(), next, MAX_ENTRIES + 1, 100);
    assert_eq!(restore(r.vault(), &p), (p.clone(), 1), "biten request'in degeri atilabilir, placeholder unknown");
}

#[test]
fn one_request_over_cap_is_400_with_actionable_message_and_does_not_stick() {
    let mut v = Vault::new(KEY);
    fill(&mut v, 1_000_000, 1000, 10); // eski request'ler: atilabilir
    v.begin_request();
    for n in 0..MAX_ENTRIES {
        v.intern(Type::Email, &val(n), 1).unwrap_or_else(|_| panic!("{n}. deger sigmali"));
    }
    assert_eq!(v.intern(Type::Email, &val(MAX_ENTRIES), 1), Err(Error::VaultFull));
    assert!(Error::VaultFull.message().contains("/compact") && Error::VaultFull.message().contains("/clear"));
    // kalici degil: sonraki request calisir
    v.begin_request();
    v.intern(Type::Email, &val(7_000_000), 1).unwrap();

    // govde duzeyinde: 65 537 farkli e-posta tek request'te
    let mut r = Redactor::new(KEY);
    let text: String = (0..=MAX_ENTRIES).map(|n| format!("m{n:06}@big.dev ")).collect();
    let big = request(&[user_msg(&text)]);
    assert_eq!(r.redact(big.as_bytes()).err(), Some(Error::VaultFull));
    let ok = request(&[user_msg("write to alice@small.dev now")]);
    assert!(r.redact(ok.as_bytes()).unwrap().is_some(), "ardindan normal request gecer");
}

#[test]
fn arena_byte_cap_evicts_instead_of_permanent_400() {
    let mut v = Vault::new(KEY);
    let mut v1 = vec![b'x'; 1 << 20];
    let mut first = None;
    for i in 0..300usize {
        // 300 x 1 MiB > 256 MiB arena siniri; her deger ayri request'te
        v1[..8].copy_from_slice(&(i as u64).to_le_bytes());
        v.begin_request();
        let ix = v.intern(Type::Secret, &v1, 1).unwrap_or_else(|_| panic!("{i}. request arena yuzunden 400"));
        if i == 0 {
            first = Some(ph(&v, ix));
        }
        if i == 299 {
            assert_eq!(restore(&v, &ph(&v, ix)).0.len(), 1 << 20, "en yeni deger duruyor");
        }
    }
    let f = first.unwrap();
    assert_eq!(restore(&v, &f), (f.clone(), 1), "en eski deger atildi");
    assert!(v.len() < 300);
}

#[test]
fn clear_with_live_flight_does_not_panic_or_pin_wrongly() {
    let mut v = Vault::new(KEY);
    v.begin_request();
    for n in 0..4 {
        put(&mut v, n);
    }
    let flight = v.hold();
    v.clear();
    drop(flight);
    v.begin_request();
    let p = put(&mut v, 100);
    v.begin_request();
    assert_eq!(restore(&v, &p), (val(100), 0));
    // eski ucusun birakilmasi yeni kaydi sabitlememeli: tablo dolunca atilabilir
    let next = fill(&mut v, 101, MAX_ENTRIES, 64);
    v.begin_request();
    put(&mut v, next);
    assert_eq!(restore(&v, &p), (p.clone(), 1), "eski ucus yeni kaydi sabitledi");
}
