# 03 — Multilingual PII detection without heavy ML

Research date: 2026-11-30. Scope: TR, EN, DE, ES, JA, KO, HI/IN, extensible.

Evidence labels used below:
- **[V]** verified this session against the cited source.
- **[T]** algorithm implemented and run this session against a published or standard test vector (all passed).
- **[M]** from general knowledge, not re-checked against a source this session. Treat as unverified until tested.
- **[E]** my own estimate or derivation.

---

## A. Structured identifiers (tier 0: regex + checksum)

Notation: `d1..dn` are digits left to right. All candidates should be matched with digit boundaries
(`(?<![0-9A-Za-z_])…(?![0-9A-Za-z_])`), then validated. Checksum passing proves format only, never issuance.

### A.1 Turkey

| ID | Format | Validation | FP risk in code |
|---|---|---|---|
| TCKN | 11 digits, `d1 != 0` | `d10 = ((d1+d3+d5+d7+d9)*7 - (d2+d4+d6+d8)) mod 10`; `d11 = (d1+…+d10) mod 10`. Last digit is always even. Vector `12345678950` [T][V] | Low. Two checks give about 1/100 random pass rate; 11-digit timestamps/IDs still collide. |
| VKN (tax no., legal entities) | 10 digits | For i=0..8: `t=(d[i]+9-i) mod 10`; `r=(t*2^(9-i)) mod 9`; if `t!=0 and r==0` then `r=9`. Check = `(10 - (sum r mod 10)) mod 10` [T][V] | Medium. 1/10 random pass; 10-digit numbers are everywhere (Unix epoch seconds, phone). Require context word (`VKN`, `vergi`). |
| IBAN | `TR` + 2 check + 5 bank + 1 reserved + 16 account = 26 chars | mod-97 (A.8). Vector `TR330006100519786457841326` [T] | Very low. |
| Phone | `+90` / `0` + 10 digits; mobile starts `5xx` | Format only. `(?:\+90|0)?\s?5\d{2}\s?\d{3}\s?\d{2}\s?\d{2}` [M] | Medium without prefix. |
| Plate | `NN L{1,3} N{2,4}`, province 01–81 | Format only [M] | High (`34 ABC 123` looks like tokens). Context only. |

Sources: https://github.com/ilkertokat/tr-dogrula , https://www.tcknvkn.com/ , https://sorgulaa.com/rehber/tc-kimlik-no-algoritmasi .
No primary NVI/GIB source was found; all are third-party but mutually consistent.

### A.2 Germany

| ID | Format | Validation | FP risk |
|---|---|---|---|
| Steuer-ID (IdNr) | 11 digits, `d1 != 0` | ISO 7064 MOD 11,10: `p=10`; for each of d1..d10: `s=(d+p) mod 10; if s==0: s=10; p=(2*s) mod 11`. Check = `(11-p) mod 10`. Structure rule on d1..d10: exactly one digit value repeats, 2 or 3 times (triple allowed since 2016, not three in a row); all other values at most once. Vector `86095742719` [T][V] | Low. Structure rule plus checksum rejects most random 11-digit numbers. |
| Personalausweis serial | 9 alphanumeric + 1 check digit; new cards use letters `CFGHJKLMNPRTVWXYZ` and digits | MRZ 7-3-1 weights (A.9) over the 9 chars [M] | Medium. 10-char alnum resembles hashes/IDs; require context. |
| IBAN | `DE` + 2 check + 8 BLZ + 10 account = 22 chars | mod-97. Vector `DE89370400440532013000` [T] | Very low. |

Sources: ELSTER spec https://download.elster.de/download/schnittstellen/Pruefung_der_Steuer_und_Steueridentifikatsnummer.pdf ,
https://kryptografie.de/kryptografie/chiffre/steuer-id.htm . Third-party sites disagree on the repetition wording; ELSTER is authoritative.

### A.3 Spain

| ID | Format | Validation | FP risk |
|---|---|---|---|
| DNI | 8 digits + letter | letter = `"TRWAGMYFPDXBNJZSQVHLCKE"[number mod 23]`. Vector `12345678Z` [T] | Low (1/23). |
| NIE | `[XYZ]` + 7 digits + letter | Replace X/Y/Z with 0/1/2, then DNI rule. Vector `X1234567L` [T] | Low. |
| CIF | letter `[ABCDEFGHJNPQRSUVW]` + 7 digits + control (digit or letter) | Over the 7 digits: A = sum of even positions; B = sum over odd positions of digit-sum(2*d); `c=(10-(A+B) mod 10) mod 10`. Control is `c` or `"JABCDEFGHI"[c]`. Vector `A58818501` [T] | Low to medium. |

Algorithms are [M] (not re-sourced this session) but pass the standard vectors above.

### A.4 Japan

| ID | Format | Validation | FP risk |
|---|---|---|---|
| My Number (individual) | 12 digits | Weights left to right over d1..d11: `6,5,4,3,2,7,6,5,4,3,2`. `r = sum mod 11`; check = `0 if r<=1 else 11-r`. Vector `123456789018` [T][V] | Medium. About 1/11 random pass. Require context (`マイナンバー`, `個人番号`). |
| Phone | `0\d{1,4}-\d{1,4}-\d{4}`; mobile `0[789]0-\d{4}-\d{4}`; `+81` | Format only [M] | Medium. |
| Postal | `〒?\d{3}-\d{4}` | Format only [M] | High alone (`123-4567` is common). Redact only with `〒` or address context. |

Also normalise full-width digits (`０-９`, U+FF10..FF19) and `ー`/`－` to ASCII before matching. NFKC does this.
Sources: https://box4.dev/en/japan/my-number-validator , https://github.com/code4fukui/Modulus11 (no primary ordinance text retrieved).

### A.5 Korea

| ID | Format | Validation | FP risk |
|---|---|---|---|
| RRN | `YYMMDD-GNNNNNC` (13 digits); G: 1–4 citizens, 5–8 foreigners, 9/0 for 1800s | Legacy check: weights `2,3,4,5,6,7,8,9,2,3,4,5` over d1..d12; `d13 = (11 - (sum mod 11)) mod 10` [T: self-derived vector only]. **Since Oct 2020 the trailing digits are random and the checksum no longer holds** for new or reissued numbers, so do not require it. Validate: valid date in YYMMDD + G in range + hyphen form. | Low with hyphen and date check; medium for bare 13 digits. |
| Phone | mobile `01[016789]-\d{3,4}-\d{4}`; `+82` | Format only [M] | Medium. |

Sources: https://en.wikipedia.org/wiki/Resident_registration_number , https://github.com/koblas/stdnum-js/pull/202 ,
https://github.com/koblas/stdnum-js/issues/134 . Note: Korea Herald reporting only mentions the region digits becoming random;
"checksum dropped" comes from Wikipedia/NamuWiki/library maintainers, not a primary government source.

### A.6 India

| ID | Format | Validation | FP risk |
|---|---|---|---|
| Aadhaar | 12 digits, `d1` in 2–9, often `4-4-4` spaced | Verhoeff: `c=0`; for i, digit in reversed string: `c = D[c][P[i mod 8][digit]]`; valid if `c==0`. D = dihedral D5 multiplication table, P = standard 8-row permutation table (copy from any reference impl). `123456789010` passes Verhoeff but fails the first-digit rule [T][V] | Medium (1/10). The 16-digit Virtual ID uses the same scheme. |
| PAN | `[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]` | No public check algorithm. 4th char = holder type (P = person) [V] | Medium: resembles constants; uppercase-only helps. |
| GSTIN | 15 chars: 2-digit state + PAN + entity char + `Z` + check | Base-36 (`0-9A-Z`), factors alternate 1,2 starting with 1 from the left over 14 chars; `p=value*factor; sum += p div 36 + p mod 36`; check = `charset[(36 - sum mod 36) mod 36]`. Vectors `29ABCDE1234F1ZW`, `33AAACC1206D1ZN` [T][V] | Low. |
| Phone | `(?:\+91[\s-]?)?[6-9]\d{9}` | Format only [M] | High for bare 10 digits. |

Sources: https://github.com/eishan05/aadhaar-check , https://github.com/HarshBardhann/aadhaar-verhoeff-validator ,
https://dev.to/automate-archit/build-an-offline-gstin-validator-in-62-lines-of-python-7df , https://www.lookuptax.com/docs/tax-identification-number/india-tax-id-guide .

### A.7 United States

SSN `AAA-GG-SSSS`: reject area `000`, `666`, `900–999`; group `00`; serial `0000`. No checksum (randomised since 2011) [M].
FP risk: high for bare 9 digits. Match the hyphenated form by default; bare form only with context (`SSN`, `social security`).

### A.8 Generic identifiers

| Type | Rule | FP risk in code |
|---|---|---|
| Credit card | 13–19 digits, optional space/hyphen groups. Luhn: from the right, double every second digit, subtract 9 if >9, total mod 10 == 0 [T]. Prefix gate [M]: Visa `4`; Mastercard `51–55`, `2221–2720`; Amex `34`,`37` (15); Discover `6011`,`65`,`644–649`; JCB `3528–3589`; UnionPay `62`; Diners `300–305`,`36`,`38`; RuPay `60`,`65`,`81`,`82`,`508`; Troy (TR) `9792`. | Luhn alone passes 1/10 random numbers. Luhn + prefix + length is low. Test cards (`4111 1111 1111 1111`) appear in code constantly: allowlist them. |
| IBAN | `[A-Z]{2}\d{2}[A-Z0-9]{11,30}`, per-country length table. Move first 4 chars to the end, map letters A=10..Z=35, big-integer mod 97 == 1 [T] | Very low. |
| Email | pragmatic `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}` | Many non-personal hits: `git@github.com`, `noreply@`, `user@example.com`, npm scopes `@scope/pkg` (no match, but check), decorators. Allowlist `example.*`, `noreply`, `localhost`. |
| Phone (E.164) | `\+[1-9]\d{6,14}` with optional separators. Full validity needs libphonenumber metadata (large). | High without `+`. Version strings, timestamps, IDs. |
| IPv4 | 4 octets 0–255 | High in code: `127.0.0.1`, `0.0.0.0`, RFC 1918, version strings `1.2.3.4`. Default: skip loopback/private/doc ranges. |
| IPv6 | 8 hex groups with `::` compression; parse rather than regex | Medium. `::1`, `fe80::`; also collides with `std::vector::` style tokens if regex is loose. |
| MAC | `([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}` | Medium. Hex dumps, `00:00:00:00:00:00`. |
| IMEI | 15 digits, Luhn. Vector `490154203237518` [T] | Medium (1/10); require context. |
| Passport MRZ | Check digit: values `0-9`, `A-Z`=10..35, `<`=0; weights `7,3,1` repeating; sum mod 10. Vectors `L898902C3`→6, `740812`→2 (ICAO 9303 specimen) [T]. TD3 = 2 lines × 44 chars. | Very low for full MRZ lines. Bare passport numbers have no check: context only. |
| Date of birth | Parse dates in ISO, `DD.MM.YYYY` (TR/DE), `DD/MM/YYYY` (ES/IN), `MM/DD/YYYY` (US), `YYYY年M月D日`, `YYYY년 M월 D일`. | Very high. A date is PII only with a trigger (`DOB`, `doğum tarihi`, `geboren`, `nacimiento`, `生年月日`, `생년월일`, `जन्म तिथि`). Never redact bare dates. |
| BTC | Legacy `[13][1-9A-HJ-NP-Za-km-z]{25,34}` with Base58Check (last 4 bytes = double SHA-256 prefix); bech32 `bc1[02-9ac-hj-np-z]{11,71}` with BCH polymod checksum [M] | Low when checksum verified; unverified Base58 collides with hashes/tokens. |
| ETH | `0x[0-9a-fA-F]{40}`; EIP-55 mixed-case checksum via Keccak-256 [M] | Medium. Any 20-byte hex. Contract addresses are public, not personal; make this opt-in. |

### A.9 Source-code false positives: cross-cutting rules

A prompt-proxy mostly sees code, logs and config, so precision matters more than in document redaction.

1. Never match inside a longer alphanumeric run (hashes, UUIDs, base64, JWTs). Boundary assertions first.
2. Checksum-less numeric patterns (phones, VKN, postal, plates, bare SSN, DOB) fire only with a context trigger within about 40 characters.
3. Allowlist documentation values: `example.com`, `192.0.2.0/24`, `2001:db8::/32`, test card numbers, `123-45-6789`, `12345678950`.
4. Skip loopback/private IPs and `0.0.0.0` by default.
5. Presidio hit the same problem: release 2.2.359 disabled Aadhaar, ES NIF and other country recognizers by default "to cut false positives" [V]
   (https://github.com/microsoft/presidio/releases). Make country packs explicit, enabled per user locale.
6. Presidio is a useful reference for pattern coverage (DE_TAX_ID, KR_RRN, IN_AADHAAR, IN_GSTIN, ES_NIF/NIE, Turkish recognizers) [V]
   (https://github.com/microsoft/presidio/blob/main/docs/supported_entities.md).

---

## B. Unstructured PII (names, addresses, organisations)

### B.1 Options ranked by size and latency

| Rank | Approach | Disk | CPU cost | Accuracy | Notes |
|---|---|---|---|---|---|
| 1 | Context-trigger rules | < 50 KB | negligible | High precision, low recall | Catches self-disclosure only. |
| 2 | Name gazetteer (FST/DAWG) | about 0.3–2 MB for 7 languages [E] | microseconds per token | Medium recall, poor precision alone | Needs context or casing to be safe. |
| 3 | Small multilingual encoder, int8 ONNX | 107–113 MB + ONNX Runtime | about 70–90 ms per 1K tokens [E, derived] | F1 0.5–0.8 by language | No JA/KO/HI/TR evidence. |
| 4 | GLiNER multi PII | 234–349 MB quantized, 1.1 GB float | 40–90 ms per sentence (hardware unstated) | vendor F1 76.9% | int8 build loses name recall. |
| 5 | OpenAI Privacy Filter and fine-tunes | 1.5B params (several GB) | needs GPU in practice | 0.91–0.93 F1 on EU languages | Out of scope for "few MB". |

### B.2 Context-trigger rules (tier 1)

Capture the 1–4 tokens after (or before) a trigger. Starter set, all [M] / to be reviewed by native speakers:

| Lang | Self-introduction triggers | Titles / honorifics |
|---|---|---|
| EN | `my name is`, `I am`, `I'm`, `this is`, `sincerely,`, `regards,` | `Mr.`, `Mrs.`, `Ms.`, `Dr.`, `Prof.` |
| TR | `adım`, `ismim`, `benim adım`, `ben` + Capitalised, `saygılarımla` | postposed `Bey`, `Hanım`; preposed `Sayın`, `Dr.`, `Av.` |
| DE | `ich heiße`, `mein Name ist`, `ich bin`, `mit freundlichen Grüßen` | `Herr`, `Frau`, `Dr.`, `Prof.` |
| ES | `me llamo`, `mi nombre es`, `soy`, `atentamente` | `Sr.`, `Sra.`, `Srta.`, `Don`, `Doña`, `Dr.` |
| JA | `私は…です`, `…と申します`, `名前は…` | suffix `さん`, `様`, `氏`, `君`, `ちゃん`, `先生` |
| KO | `저는 …입니다`, `제 이름은 …`, `…라고 합니다` | suffix `님`, `씨`, `선생님` |
| HI | `मेरा नाम … है`, `मैं … हूँ` | `श्री`, `श्रीमती`, suffix `जी`; Latin `Shri`, `Smt.` |

Language-specific handling:

- **Turkish suffixes.** Proper nouns take case suffixes after an apostrophe: `Ahmet'in`, `Ayşe'ye`, `İstanbul'da`.
  Split on `'` / `’` before lookup and redact only the stem, keeping the suffix (`[NAME_1]'in`), which preserves grammar for the LLM.
  Apostrophe + suffix after a capitalised token is itself a strong proper-noun signal.
  Use Turkish-aware case folding: `I`↔`ı`, `İ`↔`i`. Default Unicode lowercasing breaks gazetteer lookups.
- **Japanese / Korean (no spaces).** Do not ship a tokenizer (MeCab dictionaries are tens of MB).
  Anchor on the honorific suffix and walk backwards over 1–4 kanji/katakana (JA) or 2–4 Hangul syllables (KO).
  Korean names are highly regular: a short closed set of surnames (김, 이, 박, 최, 정 …) + 1–2 syllables, so
  surname-set + length + trailing `님`/`씨` or particle (`은/는/이/가/을/를`) is a workable rule. [E]
  For gazetteer matching without segmentation, use Aho-Corasick over the raw text and accept matches only when a trigger or honorific is adjacent.
- **German.** All nouns are capitalised, so capitalisation is not a name signal. Rely on titles and triggers.
- **Hindi/India.** Names appear in both Devanagari and Latin transliteration with variable spelling; gazetteers need both forms.

### B.3 Gazetteers

- Compression evidence: the Rust `fst` crate stores a 119,095-word English dictionary (1.1 MB raw) in 324 KB, 29.4% of raw [V]
  (https://burntsushi.net/transducers/). Lookups are memory-mapped with no load step.
- Estimate [E]: 10k first names + 10k surnames per language × 7 languages ≈ 140k keys ≈ 1.2 MB raw ≈ **0.4–0.6 MB as FST**.
  A Bloom filter at 1% FP needs about 9.6 bits/key ≈ 170 KB for the same set but cannot enumerate or prefix-match; FST is the better default.
- Sources: `philipperemy/name-dataset` (730K first / 983K last names, 105 countries, pip package 55.7 MB, needs about 3.2 GB RAM as shipped) [V]
  https://github.com/philipperemy/name-dataset . It derives from the 2021 leaked Facebook dump: provenance is a legal/ethical risk for an OSS privacy tool.
  Whether TR/JP/KR/IN are among the 105 countries was **not verified**. Prefer census/government name-frequency lists and Wikidata where available.
- Precision problem: many names are ordinary words (`Deniz` = sea, `Can` = life/soul, `Rose`, `Mark`, `Will`, `Angel`, `Güneş`).
  In code prompts, `Mark`, `Will`, `Grace`, `Chase` appear constantly. Gazetteer hits must be gated by a trigger, an honorific,
  or two adjacent name hits (first + surname). Never redact on a single dictionary hit.
- Addresses: no small reliable method. Use triggers (`adres`, `Straße`/`str.`, `Calle`, `Mah.`/`Sok.`/`Cad.`, `〒`, `都道府県/市/区/町`, `시/구/동`, `PIN`) plus postal-code patterns. Expect low recall.
- Organisations: usually not personal data. Recommend leaving them out of the default set.

### B.4 Tiny NER models (tier 2 candidates)

No multilingual PII model under 50 MB was found. The XLM-R / multilingual vocabulary embedding table is the size floor
(96M of 117M parameters in one model) [V].

| Model | Size on disk | CPU latency | Reported quality | Languages | License |
|---|---|---|---|---|---|
| crp4222/privaite-pii-minilm | int8 ONNX **113 MB**, fp32 448 MB, 117M params | 14.8 ms/doc, **22.7 ms per 1,000 chars** (M1 Pro, 8 threads) | 82.7–97.9% of persons fully masked on unseen sets; 63.5% on long legal text; only 22% of credentials in code | 11 tagged (en, de, es, fr, it, nl, pt, fi, sv, uk …). No TR/JA/KO/HI | BSD-3 |
| ScienceSoft/scnsoft-pii-encoder-small | int8 ONNX **107.6 MB** | 7.69 ms per 450-char window, 1 thread (aarch64) | F1 0.704 overall; en 0.773, es 0.807, **de 0.507**, ar 0.567, ru 0.683 | 7 tagged | **Proprietary, no production use** |
| urchade/gliner_multi_pii-v1 | float ONNX 1,103 MB; int8 349 MB; 4-bit weight-only 234 MB | 40–90 ms/sentence float, about 55 ms 4-bit (hardware not stated) | 76.86% F1 on Knowledgator's benchmark. **int8 export found zero names** in EN/CZ/PL/DE tests | multilingual | Apache-2.0 |
| knowledgator/gliner-pii-edge / base v1.0 | FP16 330 MB, UINT8 197 MB | not published | base 80.99% F1, large 83.25% (vendor) | card lists English | Apache-2.0 |
| DataikuNLP/kiji-pii-model-onnx | INT8 DistilBERT, size not retrieved | not retrieved | not retrieved | en, de, fr, es, nl, da | not retrieved |
| Tamarillo/pii-secrets-guard-small | INT8 ONNX 417 MB (mmBERT-small, 140M) | 21.5 ms p50 | not retrieved | multilingual | not retrieved |
| openai/privacy-filter | 1.5B params total, 50M active/token (MoE); disk size not published | no benchmark; described elsewhere as needing GPU | PII-Masking-300k F1: en 0.934, es 0.933, de 0.926, fr 0.927, it 0.921, nl 0.914. Synthetic F1: **tr 0.867, ja 0.881, ko 0.895, hi 0.886** | "Primarily English" | Apache-2.0 |
| OpenMed/privacy-filter-multilingual | same 1.4–1.5B base | not published | no per-language numbers; card says **JA/KO/ZH "remain the main bottleneck"** | 16 incl. tr, de, es, ja, ko, hi | check card |

Sources: https://huggingface.co/crp4222/privaite-pii-minilm , https://huggingface.co/ScienceSoft/scnsoft-pii-encoder-small ,
https://huggingface.co/hansa-institute/gliner_multi_pii-v1-onnx-w4 , https://huggingface.co/blinzl/gliner_multi_pii-v1-q8w ,
https://huggingface.co/knowledgator/gliner-pii-edge-v1.0 , https://huggingface.co/openai/privacy-filter ,
https://arxiv.org/html/2608.18274 , https://huggingface.co/OpenMed/privacy-filter-multilingual .

Derived per-1K-token latency [E], assuming about 4 chars/token: privaite int8 ≈ 90 ms (8 threads); scnsoft-small ≈ 70 ms (1 thread).
These come from different hardware and are not comparable to each other.

Independent checks that temper the vendor numbers:

- Third-party evaluation of OpenAI Privacy Filter across 32 benchmarks (https://arxiv.org/html/2608.02616) [V]:
  zero-shot F1 0.855 on AI4Privacy but only 0.04–0.40 on general NER sets; person names 0.40, addresses 0.49; email 0.78, phone 0.76.
  MultiCoNER person F1: en 0.397, de 0.318, hi 0.268, zh 0.138, Farsi 0.038, Ukrainian 0.027. Turkish, Japanese and Korean were not evaluated.
  Precision 0.31–0.54 against recall 0.70–0.85, so it over-redacts.
- Synthetic-benchmark scores (ai4privacy-style templates) overstate real-world name detection for every model listed.
- RedactionBench (https://arxiv.org/html/2606.18782): best encoder R-Score 0.58, GLiNER 0.47, best small LM 0.45 on human-annotated documents.
- REDACT (https://arxiv.org/abs/2606.19881): Presidio recall 0.07 on high-sensitivity categories. Rules alone miss contextual PII.
- A 141M-parameter encoder trained on 77 relabelled public datasets reports 2–10x the throughput of larger baselines
  (https://arxiv.org/abs/2610.22597); the size floor for credible quality is still ~100M+ parameters.

**model2vec / static-embedding token classifiers:** not verified. model2vec publishes sizes (potion-base-2M 7.8 MB, 8M 30.5 MB;
https://github.com/minishlab/model2vec) and sentence-level classifiers only. No published token-level PII/NER model or F1 was found.
Static embeddings have no context, so they cannot separate `Deniz` (name) from `deniz` (sea) beyond what a gazetteer does.
This is a research bet, not an available component.

### B.5 Evaluation datasets

| Dataset | Languages | Size | Notes |
|---|---|---|---|
| ai4privacy/pii-masking-300k | en, fr, de, it, es, nl | about 300k | Used in the OpenAI model card. Synthetic. |
| ai4privacy/pii-masking-400k | en, fr, de, it, es, nl (8 jurisdictions) | about 407k, 17 public classes | Synthetic. https://huggingface.co/datasets/ai4privacy/pii-masking-400k |
| ai4privacy/pii-masking-openpii-1.5m | 30 languages | 1.64M rows, CC-BY-4.0 | Whether tr/ja/ko/hi are included was **not verified** (page showed en, fr, de "+27"). https://huggingface.co/datasets/ai4privacy/pii-masking-openpii-1.5m |
| nvidia/Nemotron-PII | en | not retrieved | Synthetic, used as benchmark in arXiv 2610.22597. |
| MultiCoNER v2 | many incl. hi, de, es, zh | — | Real text; PERSON only. Good reality check for names. |
| REDACT | 25 languages, 9 scripts | 13,427 records, 51 types | Language list not verified. |
| RedactionBench | en | 200 samples, 53,286 annotations | Human-annotated, contextual. |

Gap: no verified public PII benchmark covering Turkish, Japanese and Korean with real text. Plan to build a small hand-labelled
set (a few hundred prompts per language, including code-heavy prompts) for this project; it is the only way to measure tier 1.

---

## C. Recommendation: tiered design

| Tier | Contents | Disk | Speed | Default |
|---|---|---|---|---|
| **0** | Regex + checksum validators for A.1–A.8; allowlists; NFKC normalisation; context gating for checksum-less patterns | < 200 KB of tables/code on top of the binary [E] | Single pass; a compiled multi-pattern regex set (Rust `regex`/`aho-corasick` class) runs at hundreds of MB/s, i.e. well under 1 ms for a typical prompt [E, unverified] | Always on |
| **1** | Trigger/honorific rules per language + name FSTs + Turkish apostrophe-suffix and JA/KO honorific-anchored extraction | 0.5–2 MB [E] | Aho-Corasick over the text plus FST lookups: still sub-millisecond per prompt [E] | On, per-locale packs |
| **2** | Optional downloaded NER model via ONNX Runtime | 110–350 MB model + about 15–30 MB runtime [E for runtime] | about 70–90 ms per 1K tokens on CPU [E, derived] | Off; explicit opt-in download |

Design decisions that follow from the evidence:

1. **Tiers 0+1 meet the "few MB, no GPU" constraint; tier 2 cannot.** The smallest credible multilingual PII model found is 107–113 MB int8.
2. **Ship country packs as data, not code.** Each pack = patterns + validator name + context words + allowlist + optional name FST.
   That gives extensibility and lets users enable only their locales, which is also the main false-positive control.
3. **Context-gate everything without a strong checksum.** Strong: TCKN, Steuer-ID, IBAN, GSTIN, DNI/NIE, card (Luhn + prefix), MRZ, BTC.
   Weak (1/10–1/11, need context): VKN, My Number, Aadhaar, IMEI. None: RRN (post-2020), PAN, SSN, phones, plates, postal codes, DOB.
4. **Be honest about tier 1 recall.** Rules catch names that are introduced or addressed (`my name is`, `Ahmet Bey`, `田中さん`),
   not names embedded in free narrative. Expose this in docs; do not market tiers 0+1 as complete name redaction.
5. **Tier 2 choice today:** `crp4222/privaite-pii-minilm` is the only small candidate found with both a permissive license and
   published CPU numbers, but it has no evidence for TR/JA/KO/HI. For those languages no small model with verified quality exists;
   the only reported numbers (OpenAI filter, synthetic, 0.87–0.90 F1) come from a 1.5B-parameter model. Treat tier 2 as a pluggable
   ONNX token-classifier interface and benchmark candidates on the project's own labelled set before recommending one.
6. **Avoid activation-quantized int8 GLiNER exports**: two independent cards report lost name detection; weight-only quantization kept it.
7. **Reversible placeholders** (`[NAME_1]`, `[TCKN_1]`) with a per-request map, keeping Turkish suffixes outside the placeholder,
   so the LLM response can be re-hydrated locally.

### Open items / not verified

- Primary government sources for TCKN, VKN, My Number, RRN checksum removal, and GSTIN were not retrieved; third-party sources agree and vectors pass.
- DNI/NIE/CIF, Personalausweis, SSN rules, BIN ranges, phone formats, crypto address formats and all trigger phrases are from general knowledge [M].
- Tier 0/1 throughput figures are estimates; no benchmark was run.
- Language coverage of openpii-1.5m, REDACT and name-dataset for TR/JA/KO/HI is unconfirmed.
- No per-1K-token CPU benchmark on common x64 hardware exists for any listed model; all latency figures are vendor-reported on differing hardware.
