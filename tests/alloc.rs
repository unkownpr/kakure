// SPDX-License-Identifier: Apache-2.0
//! SPEC §7 olc vekili: sicak yolda tahsis = 0 (gecis + isabet yolu, bilinen degerler tekrar geldiginde).
mod common;
use common::*;
use kakure::Redactor;
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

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

#[test]
fn steady_state_redact_allocates_nothing() {
    let mut rng = Rng::new(1);
    let mut r = Redactor::new(KEY);
    let (e, s) = (email(&mut rng), secret(&mut rng, 2));
    let clean = request(&[user_msg("plain text, nothing here \u{e9}"), asst_msg("ok"), user_msg("line\nbreaks and \\ slashes")]);
    let hit = request(&[user_msg(&format!("mail {e} key {s}")), asst_msg(&format!("echo {e}")), user_msg("thanks")]);
    for b in [&clean, &hit] {
        r.redact(b.as_bytes()).unwrap(); // isinma: tamponlar + vault girisleri
        let before = ALLOCS.load(Relaxed);
        for _ in 0..50 {
            r.redact(b.as_bytes()).unwrap();
        }
        assert_eq!(ALLOCS.load(Relaxed) - before, 0, "sicak yolda tahsis var");
    }
}
