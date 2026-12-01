#!/usr/bin/env python3
"""Render the "Clean glass" profile dashboard as one animated SVG.

Same live data as build_terminal.py, drawn in the clean-glass mockup style:
drifting blue/violet light behind frosted panels, Space Grotesk name, typed
tagline, glass badges, stats and language cards, contribution grid with a
glowing snake, floating trophies.

Usage:
  GITHUB_TOKEN=... python scripts/build_glass.py --user Tejaszz-epsilon --out assets/glass.svg
  python scripts/build_glass.py --sample --out preview.svg
"""
import argparse
import base64
import os
import re
import sys
import urllib.parse
import urllib.request
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_terminal import TROPHY, fetch, sample, short, streak, top_langs  # noqa: E402

NAME = "Tejas Amarnath"
TAGLINE = "AI Engineer · Researcher · Curious Builder"
BADGES = [
    ("Python", "#ffd43b"), ("SQL", "#44a8e0"), ("MongoDB", "#47a248"),
    ("JavaScript", "#f7df1e"), ("Docker", "#2496ed"), ("Git", "#f05032"),
    ("Claude", "#d97757"),
]
FOOTER = "Last updated by GitHub Actions"

# ---------------------------------------------------------------- palette (from the mockup)
BG, FG, SUB, HEAD, MUTE = "#0e1117", "#eef1f6", "#a9b4c6", "#9fb0c8", "#8b949e"
BADGE_FG, TROPHY_C, SNAKE_GLOW = "#dbe3f0", "#9bbcff", "#6ea8ff"
LEVELS = ["#1a2030", "#27406f", "#3a64b8", "#5b8fef", "#a9c8ff"]
BLOB_A, BLOB_B = "#4f8cff", "#9b6bff"
UI = "'Inter','Segoe UI',Helvetica,Arial,sans-serif"
DISPLAY = "'Space Grotesk','Segoe UI',Helvetica,Arial,sans-serif"


# ---------------------------------------------------------------- fonts
def embed_font(family, weight, chars):
    """Fetch a Google Fonts subset holding only `chars` and return an @font-face rule.

    Images on GitHub can't load web fonts, but a font inlined as a data URI works.
    Returns "" on any failure so the SVG falls back to system fonts.
    """
    try:
        q = urllib.parse.urlencode({"family": f"{family}:wght@{weight}", "text": "".join(sorted(set(chars)))})
        req = urllib.request.Request(f"https://fonts.googleapis.com/css2?{q}", headers={"User-Agent": "Mozilla/5.0"})
        css = urllib.request.urlopen(req, timeout=20).read().decode()
        url = re.search(r"url\((https://[^)]+)\)", css).group(1)
        blob = urllib.request.urlopen(url, timeout=20).read()
        fmt = "woff2" if blob[:4] == b"wOF2" else "truetype"
        mime = "font/woff2" if fmt == "woff2" else "font/ttf"
        b64 = base64.b64encode(blob).decode()
        return (f"@font-face{{font-family:'{family}';font-weight:{weight};"
                f"src:url(data:{mime};base64,{b64}) format('{fmt}')}}")
    except Exception as e:  # network down, API change: degrade, don't fail the build
        print(f"note: could not embed {family} {weight}: {e}", file=sys.stderr)
        return ""


def t(x, y, s, size, fill, weight=None, anchor=None, family=None, cls=None, fit=None, extra=""):
    a = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{size}"', f'fill="{fill}"']
    if weight:
        a.append(f'font-weight="{weight}"')
    if anchor:
        a.append(f'text-anchor="{anchor}"')
    if family:
        a.append(f'font-family="{escape(family)}"')
    if cls:
        a.append(f'class="{cls}"')
    if fit:
        a.append(f'textLength="{fit:.1f}" lengthAdjust="spacingAndGlyphs"')
    return f'<text {" ".join(a)} {extra}>{escape(s)}</text>'


def approx_w(s, size, k=0.56):
    """Rough proportional text width; textLength pins the real glyphs to it."""
    narrow = sum(1 for c in s if c in "ilIjt.,·':;|!f r")
    return (len(s) - narrow * 0.45) * size * k


def glass(x, y, w, h, r, fill_op=".04", stroke_op=".10"):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
            f'fill="#ffffff" fill-opacity="{fill_op}" stroke="#ffffff" stroke-opacity="{stroke_op}"/>')


def render(d, fonts=True):
    W, P = 880, 22
    IW = W - 2 * P
    out, css, used = [], [], set()

    def T(*args, **kw):
        used.update(args[2])
        return t(*args, **kw)

    # ---- banner
    by = P
    bh = 147
    out.append(glass(P, by, IW, bh, 8, ".04", ".11"))
    out.append(t(P + 26, by + 30 + 44, NAME, 40, FG, weight=500, family=DISPLAY, extra='letter-spacing="-0.4"'))
    tx, ty, ts = P + 26, by + 30 + 60 + 6 + 15, 14
    tw = approx_w(TAGLINE, ts)
    # typing: a clip window slides right one character at a time (works over the
    # glowing background, unlike a solid cover); the caret rides its right edge
    out.append(f'<clipPath id="typeclip"><rect class="type" x="{tx - tw - 4:.1f}" y="{ty - 16:.1f}" '
               f'width="{tw + 4:.1f}" height="22"/></clipPath>')
    out.append(T(tx, ty, TAGLINE, ts, SUB, fit=tw, extra='clip-path="url(#typeclip)"'))
    out.append(f'<g class="type"><rect class="caret" x="{tx:.1f}" y="{ty - 14:.1f}" width="2" height="19" fill="{SUB}"/></g>')
    css.append(f".type{{animation:type 4s steps({len(TAGLINE)}) infinite alternate}}"
               f"@keyframes type{{to{{transform:translateX({tw:.1f}px)}}}}"
               ".caret{animation:blink .7s step-end infinite}@keyframes blink{50%{opacity:0}}"
               f"@media (prefers-reduced-motion:reduce){{.type{{transform:translateX({tw:.1f}px)}}}}")

    # ---- badges
    y = by + bh + 16
    bx, bs = P, 11
    for label, dot in BADGES:
        lw = approx_w(label, bs, 0.6)
        w = 9 + 7 + 6 + lw + 9
        if bx + w > P + IW:
            bx, y = P, y + 30
        out.append(f'<rect x="{bx:.1f}" y="{y:.1f}" width="{w:.1f}" height="24" rx="4" fill="#ffffff" '
                   f'fill-opacity=".06" stroke="#ffffff" stroke-opacity=".12"/>'
                   f'<circle cx="{bx + 12.5:.1f}" cy="{y + 12:.1f}" r="3.5" fill="{dot}"/>')
        out.append(T(bx + 22, y + 16, label, bs, BADGE_FG, weight=500, fit=lw))
        bx += w + 6
    y += 24 + 16

    # ---- stats + languages cards
    cw = (IW - 14) / 2
    ch = 168
    for i in range(2):
        out.append(glass(P + i * (cw + 14), y, cw, ch, 12))
    h3 = lambda x, yy, s: T(x, yy, s.upper(), 13, HEAD, weight=500, extra='letter-spacing="0.78"')

    sx = P + 14
    out.append(h3(sx, y + 28, "Stats"))
    rows = [("Total stars", f"{d['stars']:,}"), (f"Commits ({d['year']})", f"{d['commits_year']:,}"),
            ("Pull requests", f"{d['prs']:,}"), ("Current streak", f"{streak(d['weeks'])} days")]
    for i, (k, v) in enumerate(rows):
        ry = y + 14 + 19.5 + 10 + i * 27.5 + 18
        out.append(T(sx, ry, k, 13, FG))
        out.append(T(P + cw - 14, ry, v, 13, "#ffffff", weight=700, anchor="end",
                     extra='style="font-variant-numeric:tabular-nums"'))

    lx, lw = P + cw + 28, cw - 28
    out.append(h3(lx, y + 28, "Top languages"))
    langs = top_langs(d["langs"])
    bar_y = y + 14 + 19.5 + 10 + 8
    out.append(f'<clipPath id="barclip"><rect x="{lx:.1f}" y="{bar_y:.1f}" width="{lw:.1f}" height="8" rx="4"/></clipPath><g clip-path="url(#barclip)">')
    ox = lx
    for i, (n, pct, col) in enumerate(langs):
        sw = lw * pct / 100
        out.append(f'<rect class="seg" style="animation-delay:{i * .15:.2f}s" x="{ox:.1f}" y="{bar_y:.1f}" width="{sw + .5:.1f}" height="8" fill="{col}"/>')
        ox += sw
    out.append("</g>")
    css.append(".seg{transform-box:fill-box;transform-origin:left;animation:grow 1.4s ease-out both}"
               "@keyframes grow{from{transform:scaleX(0)}}")
    ix, iy = lx, bar_y + 8 + 10 + 13
    for n, pct, col in langs:
        label = f"{n} {pct}%"
        lab_w = approx_w(label, 12, 0.6)
        w = 13 + lab_w
        if ix + w > lx + lw:
            ix, iy = lx, iy + 18
        out.append(f'<circle cx="{ix + 4:.1f}" cy="{iy - 4:.1f}" r="4" fill="{col}"/>')
        out.append(T(ix + 13, iy, label, 12, MUTE, fit=lab_w))
        ix += w + 14
    y += ch + 14

    # ---- contribution grid + snake
    weeks = d["weeks"][-53:]
    gh = 14 + 19.5 + 10 + 95 + 14
    out.append(glass(P, y, IW, gh, 12))
    out.append(h3(P + 14, y + 28, "Contributions"))
    gx, gy = P + 14, y + 14 + 19.5 + 10
    out.append("".join(f'<rect x="{gx + c * 14}" y="{gy + wd * 14:.1f}" width="11" height="11" rx="2" fill="{LEVELS[lvl]}"/>'
                       for c, week in enumerate(weeks) for (_, wd, _, lvl) in week))
    pts = [(0, 0)]
    for c in range(len(weeks)):
        down = c % 2 == 0
        pts.append((c * 14, 84 if down else 0))
        if c < len(weeks) - 1:
            pts.append(((c + 1) * 14, 84 if down else 0))
    dist = [0.0]
    for (ax, ay), (bx2, by2) in zip(pts, pts[1:]):
        dist.append(dist[-1] + abs(bx2 - ax) + abs(by2 - ay))
    frames = "".join(f"{dd / dist[-1] * 100:.3f}%{{transform:translate({px}px,{py}px)}}" for (px, py), dd in zip(pts, dist))
    out.append(f'<rect class="snake" x="{gx}" y="{gy:.1f}" width="11" height="11" rx="3" fill="#ffffff" filter="url(#snakeglow)"/>')
    css.append(f".snake{{animation:slither {len(weeks) * .75:.1f}s linear infinite}}@keyframes slither{{{frames}}}")
    y += gh + 14

    # ---- trophies
    trophies = [("Commits", short(d["commits_total"])), ("Stars", short(d["stars"])),
                ("PRs merged", short(d["merged"])), ("Followers", short(d["followers"]))]
    tw_ = (IW - 30) / 4
    th = 95
    for i, (label, val) in enumerate(trophies):
        x0 = P + i * (tw_ + 10)
        mid = x0 + tw_ / 2
        out.append(f'<g class="float" style="animation-delay:{i * .4:.1f}s">' + glass(x0, y, tw_, th, 12)
                   + f'<g transform="translate({mid - 15:.1f},{y + 12:.1f}) scale(1.25)" fill="none" stroke="{TROPHY_C}" '
                     f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{TROPHY}</g>'
                   + T(mid, y + 61, val, 12, FG, weight=700, anchor="middle")
                   + T(mid, y + 77, label, 11, FG, anchor="middle") + "</g>")
    css.append(".float{animation:float 3.2s ease-in-out infinite}@keyframes float{50%{transform:translateY(-4px)}}")
    y += th + 14

    out.append(T(W / 2, y + 13, FOOTER, 12, FG, anchor="middle", extra='opacity=".7"'))
    H = y + 18 + P

    css.append(".blobA{animation:drift 12s ease-in-out infinite alternate}"
               ".blobB{animation:drift 14s ease-in-out infinite alternate-reverse}"
               "@keyframes drift{to{transform:translate(-26px,30px) scale(1.08)}}"
               ".blobA,.blobB{transform-box:fill-box;transform-origin:center}")
    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    faces = ""
    if fonts:
        faces = embed_font("Space Grotesk", 500, NAME)
        for wgt in (400, 500, 700):
            faces += embed_font("Inter", wgt, used)

    label = f"{NAME}: {TAGLINE}. GitHub stats dashboard."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}" '
        f'role="img" aria-label="{escape(label)}" font-family="{escape(UI)}">'
        f'<title>{escape(label)}</title>'
        f'<defs>'
        f'<radialGradient id="glowA"><stop offset="0" stop-color="{BLOB_A}" stop-opacity=".42"/>'
        f'<stop offset=".45" stop-color="{BLOB_A}" stop-opacity=".2"/><stop offset="1" stop-color="{BLOB_A}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="glowB"><stop offset="0" stop-color="{BLOB_B}" stop-opacity=".34"/>'
        f'<stop offset=".45" stop-color="{BLOB_B}" stop-opacity=".16"/><stop offset="1" stop-color="{BLOB_B}" stop-opacity="0"/></radialGradient>'
        f'<filter id="snakeglow" x="-200%" y="-200%" width="500%" height="500%"><feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="{SNAKE_GLOW}"/></filter>'
        f'<clipPath id="frame"><rect width="{W}" height="{H:.0f}" rx="10"/></clipPath>'
        f'</defs>'
        f'<style>{faces}{"".join(css)}</style>'
        f'<g clip-path="url(#frame)"><rect width="{W}" height="{H:.0f}" fill="{BG}"/>'
        f'<circle class="blobA" cx="90" cy="50" r="360" fill="url(#glowA)"/>'
        f'<circle class="blobB" cx="{W - 80}" cy="330" r="320" fill="url(#glowB)"/>'
        + "".join(out) + "</g></svg>\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER"))
    ap.add_argument("--out", default="assets/glass.svg")
    ap.add_argument("--sample", action="store_true", help="use fake data (no GitHub call)")
    ap.add_argument("--no-fonts", action="store_true", help="skip embedding Google Fonts")
    a = ap.parse_args()
    if a.sample:
        data = sample()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not (token and a.user):
            raise SystemExit("Set GITHUB_TOKEN and --user (or use --sample)")
        data = fetch(a.user, token)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(render(data, fonts=not a.no_fonts))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
