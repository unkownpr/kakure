// SPDX-License-Identifier: Apache-2.0
//! `kakure` ikilisi. Kutuphane cekirdegi `kakure` crate'indedir; burada yalniz CLI ve surec sertlestirme (`sys`) vardir.
#![deny(unsafe_code)]
mod cli;
mod sys;

fn main() -> std::process::ExitCode {
    cli::main()
}
