// SPDX-License-Identifier: Apache-2.0
//! Kucuk benchmark (criterion yok; `#[ignore]`): `cargo test --release --test bench -- --ignored --nocapture`.
//! Girdiler: tests/data/bench_negatives_200k.txt (experiments/gen.py negatives --seed 1 --kb 200), tests/data/bench_corpus_200k.txt
//! (git'te izlenmez; `make data` = tools/gen_data.sh uretir: gen.corpus(5, 4000) metinleri "\n\n" ile, metin baytlari >= 200 KiB olana dek)
//! ve Rust'ta uretilen isabet-yogun govde. Sayaçli global allocator yalniz bu test ikilisinde.
mod common;
use common::*;
use kakure::Redactor;
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::time::Instant;

struct Counting;
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Relaxed);
        System.alloc(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        System.dealloc(p, l)
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        ALLOCS.fetch_add(1, Relaxed);
        System.realloc(p, l, n)
    }
}
#[global_allocator]
static A: Counting = Counting;

/// Metni ~10 KB'lik user mesajlarina bol (satir sinirinda): gercekci cok-leaf govde.
fn body_of(text: &str) -> Vec<u8> {
    let mut msgs = Vec::new();
    let mut cur = String::new();
    for line in text.split_inclusive('\n') {
        cur.push_str(line);
        if cur.len() >= 10_000 {
            msgs.push(user_msg(&cur));
            cur.clear();
        }
    }
    if !cur.is_empty() {
        msgs.push(user_msg(&cur));
    }
    request(&msgs).into_bytes()
}

fn hit_dense() -> String {
    let mut rng = Rng::new(99);
    let mut t = String::new();
    while t.len() < 200 * 1024 {
        let v = if rng.chance(1, 3) { email(&mut rng) } else { let k = rng.below(SECRET_KINDS - 1); secret(&mut rng, k) };
        t.push_str(&format!("{} {} {}\n", rng.pick(&["token", "deploy", "mail", "see", "key:"]), v, rng.pick(&["done", "ok", "fixme", "later"])));
    }
    t
}

fn load() -> String {
    std::fs::read_to_string("/proc/loadavg").unwrap_or_default().trim().to_string()
}

fn med_min(mut v: Vec<f64>) -> (f64, f64) {
    v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    (v[v.len() / 2], v[0])
}

#[test]
#[ignore]
fn bench() {
    let neg = std::fs::read_to_string("tests/data/bench_negatives_200k.txt").unwrap();
    let corp = std::fs::read_to_string("tests/data/bench_corpus_200k.txt").expect("tests/data/bench_corpus_200k.txt yok: `make data`");
    let inputs = [("kod-benzeri (gen.py negatives)", body_of(&neg), 0.85), ("isabet-yogun (Rust uretimi)", body_of(&hit_dense()), 0.0), ("corpus metni (gen.py corpus)", body_of(&corp), 2.5)];
    eprintln!("yuk basta: {}", load());
    eprintln!("| girdi | govde | maske/istek | sicak vault ms/100KB med [min] | soguk vault ms/100KB med [min] | tahsis/istek (sicak) | tahsis/istek (soguk) | butce | isabet/100KB | us/isabet (soguk, taban 0.85 ustune) |");
    let mut r = Redactor::new(KEY);
    for (name, body, budget) in &inputs {
        let n = 300;
        let per100k = |s: f64| s * 1000.0 / (body.len() as f64 / 100_000.0);
        // sicak: vault dolu (konusma turlari ayni degerleri tekrar gorur)
        r.redact(body).unwrap();
        let m0 = r.stats().masked.iter().sum::<u64>();
        r.redact(body).unwrap();
        let masked = r.stats().masked.iter().sum::<u64>() - m0;
        let a0 = ALLOCS.load(Relaxed);
        let mut warm = Vec::new();
        for _ in 0..n {
            let t = Instant::now();
            let o = r.redact(body).unwrap();
            std::hint::black_box(o);
            warm.push(per100k(t.elapsed().as_secs_f64()));
        }
        let allocs = (ALLOCS.load(Relaxed) - a0) as f64 / n as f64;
        // soguk: her istekte vault bosaltilir (ilk gorulen degerler)
        let mut cold = Vec::new();
        let c0 = ALLOCS.load(Relaxed);
        for _ in 0..n {
            r.vault_mut().clear();
            let t = Instant::now();
            let o = r.redact(body).unwrap();
            std::hint::black_box(o);
            cold.push(per100k(t.elapsed().as_secs_f64()));
        }
        let callocs = (ALLOCS.load(Relaxed) - c0) as f64 / n as f64;
        let (wm, wn) = med_min(warm);
        let (cm, cn) = med_min(cold);
        // isabet-yogun (SPEC §7 ii): kapi isabet basina ek maliyet <= 2 us (taban 0.85 ms/100KB ustune); butce 0.0 = bu satir
        let hits100k = masked as f64 / (body.len() as f64 / 100_000.0);
        let (bud, per_hit) = if *budget == 0.0 {
            ("<= 2 us/isabet".to_string(), if hits100k > 0.0 { format!("{:.3}", (cm - 0.85) * 1000.0 / hits100k) } else { "n/a".into() })
        } else {
            (format!("<= {budget}"), "-".to_string())
        };
        eprintln!("| {name} | {} B | {masked} | {wm:.3} [{wn:.3}] | {cm:.3} [{cn:.3}] | {allocs:.1} | {callocs:.1} | {bud} | {hits100k:.1} | {per_hit} |", body.len());
    }
    // HMAC + sozluk aramasi maliyeti (isabet basina): isabet-yogun govdedeki gercek degerlerle
    let mut rng = Rng::new(5);
    let vals: Vec<String> = (0..2000).map(|_| { let k = rng.below(SECRET_KINDS - 1); secret(&mut rng, k) }).collect();
    let mut v = kakure::Vault::new(KEY);
    for s in &vals {
        v.intern(kakure::Type::Secret, s.as_bytes(), 1).unwrap();
    }
    let t = Instant::now();
    let mut hit = 0;
    for _ in 0..50 {
        for s in &vals {
            hit += v.seen(kakure::Type::Secret, s.as_bytes(), 1).unwrap().is_some() as usize;
        }
    }
    eprintln!("Vault::seen (HMAC-SHA256 + arama): {:.2} us/deger (n={hit})", t.elapsed().as_secs_f64() * 1e6 / (50.0 * vals.len() as f64));
    eprintln!("yuk son: {}", load());
}
