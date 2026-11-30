# kakure palette

Ink and paper. The identity is monochrome; contrast ratios are WCAG 2.x relative-luminance ratios.

## Primary

| Role  | Hex       | Use                                                              |
|-------|-----------|------------------------------------------------------------------|
| ink   | `#121816` | dark background (primary); mark, wordmark and text on light      |
| paper | `#F4F1E8` | mark, wordmark and text on dark (primary); light background      |

## Optional highlight

Not part of the mark or wordmark. Use sparingly in surrounding UI (a link, a single emphasised token).

| Role          | Hex       | Use                                             |
|---------------|-----------|-------------------------------------------------|
| accent        | `#D95B22` | highlight on paper; graphics and large text only |
| accent (dark) | `#F08A4B` | highlight on ink; fine for text                 |

## Contrast

| Pair                                    | Ratio   | WCAG                   |
|-----------------------------------------|---------|------------------------|
| paper `#F4F1E8` on ink `#121816`        | 15.92:1 | AAA                    |
| ink `#121816` on paper `#F4F1E8`        | 15.92:1 | AAA                    |
| accent `#D95B22` on paper `#F4F1E8`     | 3.40:1  | graphics only (>= 3:1) |
| accent `#D95B22` on ink `#121816`       | 4.68:1  | AA                     |
| dark accent `#F08A4B` on ink `#121816`  | 7.23:1  | AAA                    |
