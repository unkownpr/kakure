// SPDX-License-Identifier: Apache-2.0
//! Surec sertlestirme (SPEC §6 Process): core dump kapali, ptrace/dump yok. Projedeki TEK `unsafe` yeri.
#![allow(unsafe_code)]

/// Baslangicta bir kez: RLIMIT_CORE=0; Linux `PR_SET_DUMPABLE=0`; macOS `PT_DENY_ATTACH`. Digerlerinde no-op.
pub fn harden() {
    #[cfg(unix)]
    // SAFETY: setrlimit'e gecerli, yigindaki bir `rlimit` gosterilir; donus degeri bilerek yok sayilir (sertlestirme en iyi caba).
    unsafe {
        let z = libc::rlimit { rlim_cur: 0, rlim_max: 0 };
        libc::setrlimit(libc::RLIMIT_CORE, &z);
    }
    #[cfg(target_os = "linux")]
    // SAFETY: prctl, tamsayi argumanli ve bellek gostermez.
    unsafe {
        libc::prctl(libc::PR_SET_DUMPABLE, 0, 0, 0, 0);
    }
    #[cfg(target_os = "macos")]
    // SAFETY: PT_DENY_ATTACH bellek gostermeyen argumanlarla.
    unsafe {
        libc::ptrace(libc::PT_DENY_ATTACH, 0, std::ptr::null_mut(), 0);
    }
}

/// Child'a sinyal iletir (SIGTERM/SIGHUP).
pub fn signal(pid: u32, sig: i32) {
    #[cfg(unix)]
    // SAFETY: kill, tamsayi argumanli.
    unsafe {
        libc::kill(pid as i32, sig);
    }
    #[cfg(not(unix))]
    let _ = (pid, sig);
}

#[cfg(all(test, target_os = "linux"))]
mod tests {
    #[test]
    fn harden_sets_core_zero_and_undumpable() {
        super::harden();
        // SAFETY: salt-okunur sorgular.
        let (d, mut r) = unsafe { (libc::prctl(libc::PR_GET_DUMPABLE), std::mem::zeroed::<libc::rlimit>()) };
        // SAFETY: gecerli rlimit gostergesi.
        unsafe { libc::getrlimit(libc::RLIMIT_CORE, &mut r) };
        assert_eq!((d, r.rlim_cur, r.rlim_max), (0, 0, 0));
    }
}
