// SPDX-License-Identifier: Apache-2.0
//! Sayaclar ve cikis ozeti (SPEC §8). Hicbir deger, placeholder id'si, header ya da yol (token) tasimaz.
use crate::{restore::Counts, Stats};
use std::{fmt::Write as _, fs::File, io::Write as _, time::Duration};

const RING: usize = 4096;

/// Son `RING` ornegi tutan sabit boyutlu halka (sicak yolda tahsis yok).
struct Samples {
    v: Vec<f32>,
    n: usize,
}
impl Samples {
    fn new() -> Self {
        Self { v: Vec::with_capacity(RING), n: 0 }
    }
    fn push(&mut self, x: f32) {
        if self.v.len() < RING {
            self.v.push(x);
        } else {
            self.v[self.n % RING] = x;
        }
        self.n += 1;
    }
    fn p99(&self) -> Option<f32> {
        if self.v.is_empty() {
            return None;
        }
        let mut s = self.v.clone();
        s.sort_by(f32::total_cmp);
        Some(s[((s.len() as f32 * 0.99).ceil() as usize).clamp(1, s.len()) - 1])
    }
}

pub struct Report {
    /// Gecerli token ile gelen her istek.
    pub seen: u64,
    /// Redaksiyondan gecen (messages / count_tokens) istek.
    pub scanned: u64,
    /// Redaksiyon yolunda upstream'e gitmeden reddedilen istek.
    pub rejected: u64,
    pub counts: Counts,
    scan: Samples,
    added: Samples,
    log: Option<File>,
}

impl Report {
    pub fn new(log: Option<File>) -> Self {
        Self { seen: 0, scanned: 0, rejected: 0, counts: Counts::default(), scan: Samples::new(), added: Samples::new(), log }
    }
    /// Tarama suresi (ms / 100 KB). Sabit maliyet kucuk govdede sayiyi sisirir: yalniz >= 4 KB govdeler.
    pub fn sample_scan(&mut self, bytes: usize, d: Duration) {
        if bytes >= 4096 {
            self.scan.push((d.as_secs_f64() * 1e3 / (bytes as f64 / 102_400.0)) as f32);
        }
    }
    /// Vekilin forward'dan once harcadigi sure (okuma sonrasi decode + redaksiyon + header).
    pub fn sample_added(&mut self, d: Duration) {
        self.added.push((d.as_secs_f64() * 1e3) as f32);
    }
    pub fn add_restore(&mut self, c: &Counts) {
        self.counts.restored += c.restored;
        self.counts.unknown += c.unknown;
        self.counts.held += c.held;
    }
    /// `--log` satiri: yalniz sayac ve rota sinifi. Hata olursa sessizce birakilir (log istegi bozmaz).
    pub fn log_line(&mut self, route: &str, status: u16, body: usize, masked: u64, ms: f64) {
        if let Some(f) = self.log.as_mut() {
            let _ = writeln!(f, "istek={} rota={route} durum={status} govde_bayt={body} maske={masked} islem_ms={ms:.3}", self.seen);
        }
    }

    /// Cikis ozeti (child cikinca stderr'e). `peak_rss_kb`: VmHWM.
    pub fn summary(&self, label: &str, dur: Duration, st: Stats, peak_rss_kb: Option<u64>) -> String {
        let mut o = String::new();
        let s = dur.as_secs();
        let t = if s >= 60 { format!("{} dk", s / 60) } else { format!("{s} sn") };
        let _ = writeln!(o, "kakure — oturum özeti ({label}, {t})");
        if self.scanned + self.rejected == 0 {
            let _ = writeln!(o, "KORUNMUYOR: ajan proxy üzerinden hiç istek göndermedi (KORUNMADIN).");
            return o;
        }
        let _ = writeln!(o, "İstek      : {} görüldü · {} tarandı · {} reddedildi", self.seen, self.scanned, self.rejected);
        let names = ["secret", "email", "phone", "iban", "kart", "NATID", "listendeki kelime"];
        let m: Vec<String> = st.masked.iter().zip(names).filter(|(n, _)| **n > 0).map(|(n, k)| format!("{n} {k}")).collect();
        let _ = writeln!(o, "Maskelenen : {}", if m.is_empty() { "yok".into() } else { m.join(" · ") });
        if st.unknown_blocks > 0 {
            let names: Vec<&str> = st.unknown_types.iter().filter(|t| t.n > 0).map(|t| t.name()).collect();
            let more = if st.unknown_types.iter().map(|t| t.n).sum::<u64>() < st.unknown_blocks { ", …" } else { "" };
            let _ = writeln!(o, "bilinmeyen block tipi: {} ({}{more})", st.unknown_blocks, names.join(", "));
        }
        let c = &self.counts;
        let _ = writeln!(o, "Geri konan : {} · bilinmeyen etiket: {} · tool argümanında tutulan (secret yalnız yerel dosya tool'una geri konur): {}", c.restored, c.unknown, c.held);
        let f = |x: Option<f32>| x.map_or("-".into(), |v| format!("{v:.2}"));
        let rss = peak_rss_kb.map_or("-".into(), |k| format!("{:.1}", k as f64 / 1024.0));
        let _ = writeln!(o, "Ölçüm      : tarama p99 {} ms/100 KB · eklenen gecikme p99 {} ms · tepe RSS {rss} MB", f(self.scan.p99()), f(self.added.p99()));
        if st.late_detect > 0 {
            let _ = writeln!(o, "{} değer daha önce maskesiz gitmiş: değiştir (rotate).", st.late_detect);
        }
        o
    }
}

/// Linux: VmHWM (kB). Diger platformlarda `None`.
pub fn peak_rss_kb() -> Option<u64> {
    let s = std::fs::read_to_string("/proc/self/status").ok()?;
    s.lines().find_map(|l| l.strip_prefix("VmHWM:")?.trim().strip_suffix("kB")?.trim().parse().ok())
}
