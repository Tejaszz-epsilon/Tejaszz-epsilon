#!/usr/bin/env python3
"""Render the robot-eyes banner: two big glowing eyes drawn in text characters
that blink frame by frame, echoing the profile avatar.

Usage:
  python scripts/build_eyes.py --out assets/eyes.svg
  python scripts/build_eyes.py --out preview.svg --no-fonts
"""
import argparse
import math
import os
import random
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_glass import embed_font  # noqa: E402

NAME = "Tejas Amarnath"
TAGLINE = "ai engineer · researcher · curious builder"

W, H = 880, 372
FS = 11                 # character size
CW, CH = FS * 0.6, 12   # cell width/height in px
COLS, ROWS = int(W // CW), H // CH
EYE_Y, EYE_DX, R = 150, 172, 102      # eye centre row (px), half-spacing, radius
VISOR_W, VISOR_H = 2 * EYE_DX + 2 * R + 92, 2 * R + 64

RAMP = " .:-=+*#%@"
# colour per intensity band, from the avatar: steel shadows -> cyan glow -> white core
LEVELS = [None, "#22313c", "#1d5a80", "#2a8fd0", "#38b6ff", "#a8e4ff", "#ffffff"]
BG = "#111417"
STEEL = "#3a4d5a"
MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'DejaVu Sans Mono',Menlo,monospace"

# blink timeline (percent of a 7s loop): open, blink, open, quick double-blink
LIDS = [1.0, 0.55, 0.2, 0.0]
TIMELINE = [(0, 0), (82, 1), (83.2, 2), (84.4, 3), (85.6, 2), (86.8, 1), (88, 0),
            (92, 2), (93, 3), (94, 2), (95, 0)]


def eye_cell(px, py, lid):
    """(char, level) for one cell of the eye layer, or None if empty."""
    best = None
    for cx in (W / 2 - EYE_DX, W / 2 + EYE_DX):
        dx, dy = px - cx, py - EYE_Y
        r = math.hypot(dx, dy) / R
        half = lid * R
        if r <= 1.0:
            if abs(dy) > half + CH * 0.5:
                continue  # hidden behind the lid
            if abs(abs(dy) - half) <= CH * 0.5 and lid < 1.0:
                return ("=" if lid > 0 else "-", 4 if lid > 0 else 5)  # lid edge
            # specular highlight, top-left of each eye like the avatar
            if math.hypot(dx + R * .32, dy + R * .32) < R * .16:
                return ("@", 6)
            if r < .34:
                v, lvl = 1.0, 6
            elif r < .62:
                v, lvl = .85 - (r - .34) * .6, 5
            elif r < .86:
                v, lvl = .7 - (r - .62) * .8, 4
            else:
                v, lvl = .55 - (r - .86) * 1.5, 3
            return (RAMP[min(len(RAMP) - 1, max(1, int(v * (len(RAMP) - 1))))], lvl)
        if r < 1.75 and lid > 0:
            if abs(dy) > lid * R * 1.4 + CH:
                continue
            v = (1.75 - r) / .75 * lid
            if v > .08:
                c = RAMP[1 + int(v * 3)]
                cand = (c, 2 if v > .45 else 1)
                if best is None or cand[1] > best[1]:
                    best = cand
    return best


def static_cell(px, py, rnd):
    """Visor outline + sparse noise, drawn once behind the animated eyes."""
    # rounded-pill visor: distance to its edge
    hx, hy = VISOR_W / 2 - VISOR_H / 2, VISOR_H / 2
    qx = max(abs(px - W / 2) - hx, 0)
    d = math.hypot(qx, py - EYE_Y) - hy
    if abs(d) < CH * 0.45:
        return ("·" if rnd.random() < .5 else ".", 1)
    if d > 0 and rnd.random() < .035:
        return (rnd.choice(".:'`"), 1)
    return None


def layer_rows(cells):
    """cells[row][col] -> (char, level)|None  =>  <text> rows grouped by colour."""
    out = []
    for r, row in enumerate(cells):
        y = (r + 1) * CH - 3
        for lvl in range(1, len(LEVELS)):
            line = "".join(c[0] if c and c[1] == lvl else " " for c in row)
            if line.strip():
                out.append(f'<text x="0" y="{y}" fill="{LEVELS[lvl]}" textLength="{COLS * CW:.1f}" '
                           f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{escape(line)}</text>')
    return "".join(out)


def frame_css(i):
    """Opacity keyframes that show frame i only during its slots of the timeline."""
    stops = "".join(f"{p}%{{opacity:{1 if f == i else 0}}}" for p, f in TIMELINE)
    return f".f{i}{{animation:f{i} 7s step-end infinite}}@keyframes f{i}{{{stops}100%{{opacity:{1 if i == 0 else 0}}}}}"


def render(fonts=True):
    rnd = random.Random(3)
    centre = lambda c, r: (c * CW + CW / 2, r * CH + CH / 2)
    static = [[static_cell(*centre(c, r), rnd) for c in range(COLS)] for r in range(ROWS)]

    frames, used = [], set()
    for i, lid in enumerate(LIDS):
        cells = [[eye_cell(*centre(c, r), lid) for c in range(COLS)] for r in range(ROWS)]
        used.update(ch for row in cells for c in row if c for ch in c[0])
        glow = "".join(f'<circle cx="{W / 2 + s * EYE_DX}" cy="{EYE_Y}" r="{R * 1.9}" fill="url(#halo)" '
                       f'opacity="{.85 * lid:.2f}"/>' for s in (-1, 1)) if lid > 0 else ""
        frames.append(f'<g class="f{i}" opacity="{1 if i == 0 else 0}">{glow}'
                      f'<g filter="url(#glow)">{layer_rows(cells)}</g></g>')
    used.update(ch for row in static for c in row if c for ch in c[0])

    name_y, tag_y = 326, 351
    faces = ""
    if fonts:
        faces = embed_font("JetBrains Mono", 400, used | set(TAGLINE)) + embed_font("JetBrains Mono", 700, NAME)

    css = "".join(frame_css(i) for i in range(len(LIDS)))
    css += (".pulse{animation:pulse 3.5s ease-in-out infinite}@keyframes pulse{50%{opacity:.72}}"
            ".cur{animation:blink 1s step-end infinite}@keyframes blink{50%{opacity:0}}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    name_w = len(NAME) * 30 * 0.6
    tag_w = len(TAGLINE) * 13 * 0.6
    label = f"{NAME}: {TAGLINE}. Two glowing robot eyes drawn in text characters, blinking."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="{escape(label)}" font-family="{escape(MONO)}" font-size="{FS}">'
        f'<title>{escape(label)}</title>'
        f'<defs>'
        f'<radialGradient id="halo"><stop offset="0" stop-color="#38b6ff" stop-opacity=".30"/>'
        f'<stop offset=".5" stop-color="#38b6ff" stop-opacity=".10"/><stop offset="1" stop-color="#38b6ff" stop-opacity="0"/></radialGradient>'
        f'<filter id="glow" x="-5%" y="-10%" width="110%" height="120%">'
        f'<feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{BG}" stop-opacity=".92"/></linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'</defs>'
        f'<style>{faces}{css}</style>'
        f'<g clip-path="url(#frame)">'
        f'<rect width="{W}" height="{H}" fill="{BG}"/>'
        f'{layer_rows(static)}'
        f'<g class="pulse">{"".join(frames)}</g>'
        f'<rect y="{H - 96}" width="{W}" height="96" fill="url(#fade)"/>'
        f'<text x="{W / 2}" y="{name_y}" text-anchor="middle" font-size="30" font-weight="700" fill="#ffffff" '
        f'textLength="{name_w:.1f}" lengthAdjust="spacingAndGlyphs">{escape(NAME)}</text>'
        f'<text x="{W / 2 - 6}" y="{tag_y}" text-anchor="middle" font-size="13" fill="#7f97a8" '
        f'textLength="{tag_w:.1f}" lengthAdjust="spacingAndGlyphs">{escape(TAGLINE)}</text>'
        f'<rect class="cur" x="{W / 2 + tag_w / 2 - 2:.1f}" y="{tag_y - 11}" width="7" height="14" fill="#38b6ff"/>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="11.5" fill="none" stroke="#25313a"/>'
        f'</g></svg>\n'
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets/eyes.svg")
    ap.add_argument("--no-fonts", action="store_true")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(render(fonts=not a.no_fonts))
    print(f"wrote {a.out} ({os.path.getsize(a.out) // 1024} KB)")


if __name__ == "__main__":
    main()
