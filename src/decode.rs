// SPDX-License-Identifier: Apache-2.0
//! Istek govdesi gzip decode (SPEC §2/§3.16/§6). Upstream'e her zaman identity govde gider.
use crate::walk::MAX_BODY;
use bytes::Bytes;
use std::io::Read;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum DecodeError {
    /// Bilinmeyen `Content-Encoding` ya da bomba -> 415.
    Unsupported,
    Bomb,
    /// Header gzip diyor ama govde gecerli gzip degil -> 400.
    Corrupt,
}

const SNIFF_AFTER: usize = 1 << 20;
const MAX_RATIO: usize = 100;

fn is_gzip(b: &[u8]) -> bool {
    b.starts_with(&[0x1f, 0x8b])
}

/// `ce`: `Content-Encoding` degeri (yoksa `None`). Duz govde kopyasiz doner.
pub fn decode(body: Bytes, ce: Option<&str>) -> Result<Bytes, DecodeError> {
    let gz = match ce.map(|c| c.trim().to_ascii_lowercase()) {
        None => is_gzip(&body), // magic-byte sniff: JSON 0x1f ile baslayamaz
        Some(c) if c.is_empty() || c == "identity" => is_gzip(&body),
        Some(c) if c == "gzip" || c == "x-gzip" => {
            if !is_gzip(&body) {
                return Err(DecodeError::Corrupt);
            }
            true
        }
        Some(_) => return Err(DecodeError::Unsupported),
    };
    if !gz {
        return Ok(body);
    }
    let mut dec = flate2::read::MultiGzDecoder::new(&body[..]);
    let mut out = Vec::with_capacity((body.len() * 4).min(1 << 20));
    let mut buf = [0u8; 16 << 10];
    loop {
        let n = dec.read(&mut buf).map_err(|_| DecodeError::Corrupt)?;
        if n == 0 {
            return Ok(Bytes::from(out));
        }
        out.extend_from_slice(&buf[..n]);
        // ponytail: oran, tum sikistirilmis girdi boyutuna gore (okunan kadarina degil); 100x'i asan mesru girdi gorulmedi.
        if out.len() > MAX_BODY || (out.len() > SNIFF_AFTER && out.len() / body.len().max(1) > MAX_RATIO) {
            return Err(DecodeError::Bomb);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use flate2::{write::GzEncoder, Compression};
    use std::io::Write;

    fn gz(d: &[u8]) -> Bytes {
        let mut e = GzEncoder::new(Vec::new(), Compression::fast());
        e.write_all(d).unwrap();
        Bytes::from(e.finish().unwrap())
    }
    #[test]
    fn roundtrip_plain_bomb_unknown() {
        let d = br#"{"a":1}"#;
        assert_eq!(&decode(gz(d), Some("gzip")).unwrap()[..], d);
        assert_eq!(&decode(gz(d), None).unwrap()[..], d);
        assert_eq!(&decode(Bytes::from_static(d), None).unwrap()[..], d);
        assert_eq!(decode(Bytes::from_static(d), Some("gzip")), Err(DecodeError::Corrupt));
        assert_eq!(decode(Bytes::from_static(d), Some("br")), Err(DecodeError::Unsupported));
        assert_eq!(decode(gz(&vec![0u8; 3 << 20]), Some("gzip")), Err(DecodeError::Bomb));
    }
}
