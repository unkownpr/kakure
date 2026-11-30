// SPDX-License-Identifier: Apache-2.0
//! Diferansiyel test surucusu (tools/diff_ref.sh cagirir): experiments/gen.py corpus'unu okur, SECRET_PREFIXED ve EMAIL span'lerini
//! (karakter ofsetinde) yazar. `cargo test` varsayilaninda calismaz (#[ignore]; KAKURE_DIFF_IN/OUT ister).
use kakure::{detect::detect_text, Type};
use serde_json::Value;
use std::fmt::Write as _;

#[test]
#[ignore]
fn emit_spans_for_corpus() {
    let inp = std::env::var("KAKURE_DIFF_IN").expect("KAKURE_DIFF_IN");
    let outp = std::env::var("KAKURE_DIFF_OUT").expect("KAKURE_DIFF_OUT");
    let mut out = String::new();
    let mut n = 0;
    for (i, line) in std::fs::read_to_string(inp).unwrap().lines().enumerate() {
        let v: Value = serde_json::from_str(line).unwrap();
        let text = v["text"].as_str().unwrap();
        let _ = write!(out, "{i}\t");
        match detect_text(text.as_bytes()) {
            Ok(sp) => {
                let ch = |b: u32| text[..b as usize].chars().count();
                let items: Vec<String> = sp
                    .iter()
                    .filter_map(|s| {
                        let t = match s.ty {
                            Type::Secret => "SECRET_PREFIXED",
                            Type::Email => "EMAIL",
                            _ => return None,
                        };
                        Some(format!("{}-{}-{t}", ch(s.start), ch(s.end)))
                    })
                    .collect();
                out.push_str(&items.join(";"));
            }
            Err(e) => out.push_str(&format!("ERR:{e:?}")),
        }
        out.push('\n');
        n += 1;
    }
    std::fs::write(outp, out).unwrap();
    eprintln!("rust: {n} belge");
}
