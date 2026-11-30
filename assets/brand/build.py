"""Generates the kakure identity (mark, lockups, favicon, PNG exports, social card, preview.png).
The mark and wordmark geometry live here; every other file in this directory is output.
Run: docker run --rm -v "$PWD":/w -w /w python:3.12-slim sh -c "apt-get update -qq && apt-get install -y -qq libcairo2 && pip install -q cairosvg && python build.py"
"""
import glob, xml.dom.minidom

INK, PAPER = "#121816", "#F4F1E8"
THEMES = {"dark": PAPER, "light": INK}  # theme name = the background it is for -> mark colour
SIZES = (512, 128, 32, 16)

# 64-unit grid, disc r=24. Gaps sit at y 16-20 and 28-32, i.e. exactly one pixel each at 16 px.
MARK = """<g fill="currentColor">
    <path d="M15.06 15A24 24 0 0 1 48.94 15z"/>
    <path d="M11.22 20h41.56A24 24 0 0 1 55.66 28H8.34A24 24 0 0 1 11.22 20z"/>
    <path d="M8 32h48A24 24 0 0 1 8 32z"/>
  </g>"""
WORDMARK = """<g transform="translate(84 0)" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
    <path d="M0 8v38M0 37l14-15M5.5 31.1L15 46"/>
    <circle cx="34" cy="34" r="12"/>
    <path d="M46 22v24"/>
    <path d="M60 8v38M60 37l14-15M65.5 31.1L75 46"/>
    <path d="M83 22v14a10 10 0 0 0 20 0M103 22v24"/>
    <path d="M117 22v24M117 33a11 11 0 0 1 11-11"/>
    <path d="M133 34h24A12 12 0 1 0 154.19 41.71"/>
  </g>"""
LOCKUP = MARK + "\n  " + WORDMARK
FAVICON_CSS = f"<style>svg{{color:{INK}}}@media(prefers-color-scheme:dark){{svg{{color:{PAPER}}}}}</style>\n  "


def svg(width, inner, color=None):
    c = f' color="{color}"' if color else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 64"{c}>\n  <title>kakure</title>\n  {inner}\n</svg>\n'


def place(inner, x, y, scale, color):
    return f'<g transform="translate({x} {y}) scale({scale})" color="{color}">{inner}</g>'


# social card: lockup ink spans x 8..243.5, y 5.5..56 -> centre (125.75, 30.75); 3x on 1280x640
CARD = f'<rect width="1280" height="640" fill="{INK}"/>' + place(LOCKUP, 640 - 3 * 125.75, 320 - 3 * 30.75, 3, PAPER)

files = {"kakure-mark.svg": svg(64, MARK), "favicon.svg": svg(64, FAVICON_CSS + MARK)}
for theme, colour in THEMES.items():
    files[f"kakure-mark-{theme}.svg"] = svg(64, MARK, colour)
    files[f"kakure-lockup-{theme}.svg"] = svg(248, LOCKUP, colour)
for name, text in files.items():
    open(name, "w").write(text)

# contact sheet: dark half | light half. Row 1 mark at 256/64/32/16, row 2 lockup + social card thumbnail.
HALF, H = 800, 536
sheet = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*HALF}" height="{H}" viewBox="0 0 {2*HALF} {H}">']
for hx, (bg, fg) in ((0, (INK, PAPER)), (HALF, (PAPER, INK))):
    sheet.append(f'<rect x="{hx}" width="{HALF}" height="{H}" fill="{bg}"/>')
    x = hx + 40
    for px in (256, 64, 32, 16):
        sheet.append(place(MARK, x, 40 + (256 - px) / 2, px / 64, fg))
        x += px + 32
    sheet.append(place(LOCKUP, hx + 40, 336 + 32, 1.5, fg))
    sheet.append(f'<g transform="translate({hx + 440} 336) scale(.25)">{CARD}</g>')
    sheet.append(f'<rect x="{hx + 440.5}" y="336.5" width="319" height="159" fill="none" stroke="{fg}" stroke-opacity=".3"/>')  # card edge, else invisible on ink
sheet = "\n".join(sheet + ["</svg>"])
card = f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" viewBox="0 0 1280 640">{CARD}</svg>'

for f in glob.glob("*.svg"):
    xml.dom.minidom.parse(f)
xml.dom.minidom.parseString(sheet)
xml.dom.minidom.parseString(card)
print("all SVGs parse")

import cairosvg

for theme in THEMES:
    for px in SIZES:
        cairosvg.svg2png(url=f"kakure-mark-{theme}.svg", write_to=f"kakure-mark-{theme}-{px}.png", output_width=px, output_height=px)
cairosvg.svg2png(bytestring=card.encode(), write_to="social-card.png")
cairosvg.svg2png(bytestring=sheet.encode(), write_to="preview.png")
print("wrote PNGs")
