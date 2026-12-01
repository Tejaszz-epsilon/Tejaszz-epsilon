#!/usr/bin/env python3
"""Render the stats panel that sits under the robot-eyes banner.

Same live data as the other dashboards, drawn in the banner's look: charcoal
ground, flat panels, monospace type, cyan from the avatar's eyes. Tech badges,
stats and language cards, contribution grid with a glowing snake, trophies.

Usage:
  GITHUB_TOKEN=... python scripts/build_robot.py --user Tejaszz-epsilon --out assets/robot.svg
  python scripts/build_robot.py --sample --out preview.svg
"""
import argparse
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_glass import embed_font  # noqa: E402
from build_terminal import TROPHY, fetch, sample, short, streak, top_langs  # noqa: E402

BADGES = [
    ("Python", "#ffd43b"), ("SQL", "#44a8e0"), ("MongoDB", "#47a248"),
    ("JavaScript", "#f7df1e"), ("Docker", "#2496ed"), ("Git", "#f05032"),
    ("Claude", "#d97757"),
]
FOOTER = "updated every 6 hours by GitHub Actions"

# palette shared with build_eyes.py (sampled from the avatar)
BG, PANEL, EDGE = "#111417", "#161c21", "#25313a"
TXT, VAL, MUTE, HEAD = "#c9d6df", "#ffffff", "#7f97a8", "#38b6ff"
LEVELS = ["#1a2228", "#173a52", "#1f6a99", "#38b6ff", "#a8e4ff"]
MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'DejaVu Sans Mono',Menlo,monospace"
CWK = 0.6  # monospace advance, em


def t(x, y, s, size, fill, weight=None, anchor=None, extra=""):
    a = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{size}"', f'fill="{fill}"',
         f'textLength="{len(s) * size * CWK:.1f}"', 'lengthAdjust="spacingAndGlyphs"']
    if weight:
        a.append(f'font-weight="{weight}"')
    if anchor:
        a.append(f'text-anchor="{anchor}"')
    return f'<text {" ".join(a)} {extra}>{escape(s)}</text>'


def panel(x, y, w, h):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" fill="{PANEL}" stroke="{EDGE}"/>'


def render(d, fonts=True):
    W, P = 880, 22
    IW = W - 2 * P
    out, css, used = [], [], set()

    def T(x, y, s, *a, **kw):
        used.update(s)
        return t(x, y, s, *a, **kw)

    def head(x, y, s):
        out.append(f'<rect x="{x:.1f}" y="{y - 9:.1f}" width="6" height="6" fill="{HEAD}"/>')
        out.append(T(x + 13, y, s.upper(), 12, HEAD, weight=700, extra='letter-spacing="1"'))

    # ---- badges
    y = P
    bx, bs = P, 11
    for label, dot in BADGES:
        w = 9 + 7 + 6 + len(label) * bs * CWK + 10
        if bx + w > P + IW:
            bx, y = P, y + 30
        out.append(f'<rect x="{bx:.1f}" y="{y:.1f}" width="{w:.1f}" height="24" rx="5" fill="{PANEL}" stroke="{EDGE}"/>'
                   f'<circle cx="{bx + 12.5:.1f}" cy="{y + 12:.1f}" r="3.5" fill="{dot}"/>')
        out.append(T(bx + 22, y + 16, label, bs, TXT, weight=500))
        bx += w + 6
    y += 24 + 16

    # ---- stats + languages
    cw = (IW - 14) / 2
    ch = 172
    out.append(panel(P, y, cw, ch) + panel(P + cw + 14, y, cw, ch))
    sx = P + 16
    head(sx, y + 28, "stats")
    rows = [("total stars", f"{d['stars']:,}"), (f"commits {d['year']}", f"{d['commits_year']:,}"),
            ("pull requests", f"{d['prs']:,}"), ("current streak", f"{streak(d['weeks'])} days")]
    for i, (k, v) in enumerate(rows):
        ry = y + 62 + i * 28
        out.append(T(sx, ry, k, 13, TXT))
        # dotted leader between label and value, like a terminal table
        lead_x0 = sx + len(k) * 13 * CWK + 8
        lead_x1 = P + cw - 16 - len(v) * 13 * CWK - 8
        if lead_x1 > lead_x0:
            out.append(f'<line x1="{lead_x0:.1f}" y1="{ry - 4:.1f}" x2="{lead_x1:.1f}" y2="{ry - 4:.1f}" '
                       f'stroke="{EDGE}" stroke-width="1.5" stroke-dasharray="1.5 4" stroke-linecap="round"/>')
        out.append(T(P + cw - 16, ry, v, 13, VAL, weight=700, anchor="end"))

    lx, lw = P + cw + 14 + 16, cw - 32
    head(lx, y + 28, "top languages")
    langs = top_langs(d["langs"])
    bar_y = y + 50
    out.append(f'<clipPath id="barclip"><rect x="{lx:.1f}" y="{bar_y:.1f}" width="{lw:.1f}" height="8" rx="4"/></clipPath>'
               '<g clip-path="url(#barclip)">')
    ox = lx
    for i, (n, pct, col) in enumerate(langs):
        sw = lw * pct / 100
        out.append(f'<rect class="seg" style="animation-delay:{i * .15:.2f}s" x="{ox:.1f}" y="{bar_y:.1f}" '
                   f'width="{max(sw - 2, 1):.1f}" height="8" fill="{col}"/>')
        ox += sw
    out.append("</g>")
    css.append(".seg{transform-box:fill-box;transform-origin:left;animation:grow 1.4s ease-out both}"
               "@keyframes grow{from{transform:scaleX(0)}}")
    for i, (n, pct, col) in enumerate(langs):
        ry = bar_y + 34 + i * 20
        out.append(f'<circle cx="{lx + 4:.1f}" cy="{ry - 4:.1f}" r="4" fill="{col}"/>')
        out.append(T(lx + 14, ry, n, 12, TXT))
        out.append(T(lx + lw, ry, f"{pct}%", 12, MUTE, anchor="end"))
    y += ch + 14

    # ---- contribution grid + snake
    weeks = d["weeks"][-53:]
    gh = 150
    out.append(panel(P, y, IW, gh))
    head(P + 16, y + 28, "contributions · last 12 months")
    gx, gy = P + 16 + (IW - 32 - (len(weeks) * 14 - 3)) / 2, y + 42
    out.append("".join(f'<rect x="{gx + c * 14:.1f}" y="{gy + wd * 14:.1f}" width="11" height="11" rx="2" fill="{LEVELS[lvl]}"/>'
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
    out.append(f'<rect class="snake" x="{gx:.1f}" y="{gy:.1f}" width="11" height="11" rx="3" fill="#ffffff" filter="url(#glow)"/>')
    css.append(f".snake{{animation:slither {len(weeks) * .75:.1f}s linear infinite}}@keyframes slither{{{frames}}}")
    y += gh + 14

    # ---- trophies
    trophies = [("commits", short(d["commits_total"])), ("stars", short(d["stars"])),
                ("prs merged", short(d["merged"])), ("followers", short(d["followers"]))]
    tw = (IW - 30) / 4
    th = 96
    for i, (label, val) in enumerate(trophies):
        x0 = P + i * (tw + 10)
        mid = x0 + tw / 2
        out.append(f'<g class="float" style="animation-delay:{i * .4:.1f}s">' + panel(x0, y, tw, th)
                   + f'<g transform="translate({mid - 15:.1f},{y + 12:.1f}) scale(1.25)" fill="none" stroke="{HEAD}" '
                     f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" filter="url(#glow)">{TROPHY}</g>'
                   + T(mid, y + 63, val, 15, VAL, weight=700, anchor="middle")
                   + T(mid, y + 81, label, 11, MUTE, anchor="middle") + "</g>")
    css.append(".float{animation:float 3.2s ease-in-out infinite}@keyframes float{50%{transform:translateY(-4px)}}")
    y += th + 16

    out.append(T(W / 2, y + 10, FOOTER, 11, MUTE, anchor="middle", extra='opacity=".75"'))
    H = y + 14 + P
    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    faces = ""
    if fonts:
        faces = embed_font("JetBrains Mono", 400, used) + embed_font("JetBrains Mono", 500, used) \
            + embed_font("JetBrains Mono", 700, used)

    label = "GitHub stats for Tejas Amarnath: tech stack, stars, commits, languages, contributions and trophies."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}" '
        f'role="img" aria-label="{escape(label)}" font-family="{escape(MONO)}">'
        f'<title>{escape(label)}</title>'
        f'<defs><filter id="glow" x="-200%" y="-200%" width="500%" height="500%">'
        f'<feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="{HEAD}" flood-opacity=".8"/></filter>'
        f'<clipPath id="frame"><rect width="{W}" height="{H:.0f}" rx="12"/></clipPath></defs>'
        f'<style>{faces}{"".join(css)}</style>'
        f'<g clip-path="url(#frame)"><rect width="{W}" height="{H:.0f}" fill="{BG}"/>'
        + "".join(out)
        + f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1:.0f}" rx="11.5" fill="none" stroke="{EDGE}"/></g></svg>\n'
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER"))
    ap.add_argument("--out", default="assets/robot.svg")
    ap.add_argument("--sample", action="store_true", help="use fake data (no GitHub call)")
    ap.add_argument("--no-fonts", action="store_true")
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
