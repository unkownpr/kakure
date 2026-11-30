// SPDX-License-Identifier: Apache-2.0
//! Komut satiri (`std::env::args`, clap yok) ve `run` baslaticisi: ephemeral port + token, ortam enjeksiyonu, child spawn,
//! sinyal iletimi, child cikinca vekil cikar ve cikis kodu aktarilir. Child calisirken tty'ye 0 bayt.
use crate::sys;
use kakure::{
    listener::Listener,
    proxy::{Config, State},
    report::{self, Report},
    upstream::{self, Target},
};
use std::{ffi::OsString, io::Write, os::unix::{fs::OpenOptionsExt, process::ExitStatusExt}, process::ExitCode, time::Instant};

const HELP: &str = "kakure — LLM API'lerine giden isteklerde secret/e-postayi placeholder'la değiştiren yerel vekil

Kullanım:
  kakure run [--log <dosya>] [--strict] -- <komut> [argümanlar…]   komutu vekil üzerinden çalıştırır; komut çıkınca vekil de çıkar
  kakure --version | --help

Ortam (yalnız kakure sürecinde okunur):
  ANTHROPIC_BASE_URL   upstream (yalnız https ya da loopback http); yoksa api.anthropic.com
  NODE_EXTRA_CA_CERTS, SSL_CERT_FILE   gömülü köklere EKLENECEK PEM

  --strict   M1: yalnız bilinmeyen block tipi → 400 (varsayılan: bilinmeyen tip taranır ve geçer)

Bu sürüm (M1): yalnız Anthropic Messages. --mask, serve ve scan henüz yok.";

enum Cmd {
    Help,
    Version,
    Run { log: Option<OsString>, strict: bool, cmd: Vec<OsString> },
}

fn parse(args: Vec<OsString>) -> Result<Cmd, String> {
    let mut it = args.into_iter();
    match it.next().as_deref().and_then(|a| a.to_str()) {
        None | Some("--help" | "-h" | "help") => Ok(Cmd::Help),
        Some("--version" | "-V") => Ok(Cmd::Version),
        Some("run") => {
            let (mut log, mut strict) = (None, false);
            loop {
                let Some(a) = it.next() else { return Err("`--` ve ardından komut gerekli: kakure run -- <komut>".into()) };
                match a.to_str() {
                    Some("--") => break,
                    Some("--log") => log = Some(it.next().ok_or("--log bir dosya yolu ister")?),
                    Some("--strict") => strict = true,
                    Some("--mask") => return Err(format!("{} bu sürümde (M1) yok", a.to_string_lossy())),
                    _ => return Err(format!("bilinmeyen bayrak: {}", a.to_string_lossy())),
                }
            }
            let cmd: Vec<OsString> = it.collect();
            if cmd.is_empty() {
                return Err("`--` sonrasında komut yok".into());
            }
            Ok(Cmd::Run { log, strict, cmd })
        }
        Some(c @ ("serve" | "scan")) => Err(format!("`{c}` bu sürümde (M1) yok")),
        Some(c) => Err(format!("bilinmeyen komut: {c}")),
    }
}

fn say(s: &str) {
    let _ = writeln!(std::io::stderr(), "{s}");
}

pub fn main() -> ExitCode {
    std::panic::set_hook(Box::new(|i| {
        // yalniz dosya:satir (payload gövde parçası içerebilir)
        let _ = writeln!(std::io::stderr(), "kakure: panic {}", i.location().map_or("?".into(), |l| format!("{}:{}", l.file(), l.line())));
    }));
    match parse(std::env::args_os().skip(1).collect()) {
        Ok(Cmd::Help) => {
            println!("{HELP}");
            ExitCode::SUCCESS
        }
        Ok(Cmd::Version) => {
            println!("kakure {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        Ok(Cmd::Run { log, strict, cmd }) => run(log, strict, cmd),
        Err(e) => {
            say(&format!("kakure: {e}\n\n{HELP}"));
            ExitCode::from(2)
        }
    }
}

fn run(log: Option<OsString>, strict: bool, cmd: Vec<OsString>) -> ExitCode {
    sys::harden();
    let (target, from_env) = match std::env::var("ANTHROPIC_BASE_URL").ok().filter(|v| !v.is_empty()) {
        Some(u) => match Target::parse(&u) {
            Ok(t) => (t, true),
            Err(e) => {
                say(&format!("kakure: ANTHROPIC_BASE_URL: {e}"));
                return ExitCode::from(2);
            }
        },
        None => (Target::anthropic(), false),
    };
    if from_env {
        say(&format!("upstream: {} (env)", target.host_header()));
    }
    let mut pems = Vec::new();
    for p in upstream::extra_ca_paths() {
        match std::fs::read(&p) {
            Ok(b) => {
                say(&format!("ek CA: {p}"));
                pems.push(b);
            }
            Err(_) => say(&format!("ek CA okunamadı: {p}")),
        }
    }
    let tls = target.tls.then(|| {
        let (c, bad) = upstream::tls_connector(&pems);
        if bad > 0 {
            say(&format!("ek CA: {bad} sertifika geçersiz, atlandı"));
        }
        c
    });
    let logf = match log.map(|p| std::fs::OpenOptions::new().create(true).append(true).mode(0o600).open(p)) {
        Some(Ok(f)) => Some(f),
        Some(Err(e)) => {
            say(&format!("kakure: --log açılamadı: {:?}", e.kind()));
            return ExitCode::from(2);
        }
        None => None,
    };
    #[allow(unused_mut)]
    let mut cfg = Config { strict, ..Config::default() };
    #[cfg(feature = "bench-passthrough")]
    {
        cfg.passthrough = std::env::var_os("KAKURE_BENCH_PASSTHROUGH").is_some();
    }
    let rt = match tokio::runtime::Builder::new_current_thread().enable_io().enable_time().max_blocking_threads(1).build() {
        Ok(r) => r,
        Err(_) => {
            say("kakure: çalışma zamanı kurulamadı");
            return ExitCode::from(1);
        }
    };
    let local = tokio::task::LocalSet::new();
    local.block_on(&rt, async move {
        let started = Instant::now();
        let l = match Listener::bind().await {
            Ok(l) => l,
            Err(_) => {
                say("kakure: 127.0.0.1 üzerinde dinlenemedi");
                return ExitCode::from(1);
            }
        };
        let url = l.base_url();
        let st = match State::new(cfg, l.port, l.token.clone(), target, tls, Report::new(logf)) {
            Ok(s) => s,
            Err(e) => {
                say(&format!("kakure: {e}"));
                return ExitCode::from(1);
            }
        };
        let proxy = tokio::task::spawn_local(l.serve(st.clone()));
        let mut c = tokio::process::Command::new(&cmd[0]);
        c.args(&cmd[1..])
            .env("ANTHROPIC_BASE_URL", &url)
            .env("ANTHROPIC_API_BASE", &url)
            .env("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "1");
        let mut child = match c.spawn() {
            Ok(c) => c,
            Err(e) => {
                say(&format!("kakure: komut başlatılamadı ({}): {:?}", cmd[0].to_string_lossy(), e.kind()));
                return ExitCode::from(if e.kind() == std::io::ErrorKind::PermissionDenied { 126 } else { 127 });
            }
        };
        if let Some(pid) = child.id() {
            use tokio::signal::unix::{signal, SignalKind};
            for (kind, sig) in [(SignalKind::terminate(), libc::SIGTERM), (SignalKind::hangup(), libc::SIGHUP)] {
                if let Ok(mut s) = signal(kind) {
                    tokio::task::spawn_local(async move {
                        while s.recv().await.is_some() {
                            sys::signal(pid, sig);
                        }
                    });
                }
            }
            // SIGINT: terminalden child'a zaten gider (ayni process grubu); vekil yalniz kendi olmesini engeller.
            if let Ok(mut s) = signal(SignalKind::interrupt()) {
                tokio::task::spawn_local(async move { while s.recv().await.is_some() {} });
            }
        }
        let code = match child.wait().await {
            Ok(s) => s.code().or_else(|| s.signal().map(|n| 128 + n)).unwrap_or(1),
            Err(_) => 1,
        };
        proxy.abort();
        let label = std::path::Path::new(&cmd[0]).file_name().map_or_else(|| "?".into(), |n| n.to_string_lossy().into_owned());
        let stats = st.redactor.borrow().stats();
        let text = st.report.borrow().summary(&label, started.elapsed(), stats, report::peak_rss_kb());
        let _ = write!(std::io::stderr(), "{text}");
        ExitCode::from(code.clamp(0, 255) as u8)
    })
}
