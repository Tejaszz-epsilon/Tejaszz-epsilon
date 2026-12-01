#!/usr/bin/env python3
"""Render the terminal-style profile dashboard as one animated SVG.

Pulls live numbers from the GitHub GraphQL API and draws them in the exact
look of the "Terminal" mockup: ASCII name banner, typed `whoami`, tech badges,
stats and language cards, contribution grid with a slithering snake, trophies.

Usage:
  GITHUB_TOKEN=... python scripts/build_terminal.py --user Tejaszz-epsilon --out assets/terminal.svg
  python scripts/build_terminal.py --sample --out preview.svg      # offline preview with fake data
"""
import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from html import escape

# ---------------------------------------------------------------- profile text
NAME = "Tejas Amarnath"
COMMAND = "whoami --verbose"
TAGLINE = "ai engineer · researcher · curious builder"
BADGES = [  # (label, dot colour)
    ("Python", "#ffd43b"), ("SQL", "#44a8e0"), ("MongoDB", "#47a248"),
    ("JavaScript", "#f7df1e"), ("Docker", "#2496ed"), ("Git", "#f05032"),
    ("Claude", "#d97757"),
]
FOOTER = "exit 0 · last updated by GitHub Actions"

# ---------------------------------------------------------------- palette (from the mockup)
BG, PANEL, EDGE = "#050a05", "#0a140a", "#1f5a26"
TXT, HEAD, H2, VAL, MUTE = "#7dff8a", "#4cd964", "#b6ffbd", "#e8ffe9", "#4c9a56"
LEVELS = ["#0f1f10", "#14451c", "#1f7a2e", "#33b84a", "#7dff8a"]
FONT = "'JetBrains Mono','Cascadia Mono',Consolas,'DejaVu Sans Mono',Menlo,monospace"
CW = 0.6  # monospace advance width, in em

# ---------------------------------------------------------------- figlet "small" glyphs
GLYPHS = {
    "T": [" _____ ", "|_   _|", "  | |  ", "  |_|  ", "       "],
    "e": ["     ", " ___ ", "/ -_)", "\\___|", "     "],
    "j": ["  _ ", " (_)", " | |", "_/ |", "|__/"],
    "a": ["      ", " __ _ ", "/ _` |", "\\__,_|", "      "],
    "s": ["    ", " ___", "(_-<", "/__/", "    "],
    " ": ["   "] * 5,
    "A": ["   _   ", "  /_\\  ", " / _ \\ ", "/_/ \\_\\", "       "],
    "m": ["       ", " _ __  ", "| '  \\ ", "|_|_|_|", "       "],
    "r": ["     ", " _ _ ", "| '_|", "|_|  ", "     "],
    "n": ["      ", " _ _  ", "| ' \\ ", "|_||_|", "      "],
    "t": [" _   ", "| |_ ", "|  _|", " \\__|", "     "],
    "h": [" _    ", "| |_  ", "| ' \\ ", "|_||_|", "      "],
}


def figlet(text):
    rows = ["".join(GLYPHS[c][i] for c in text).rstrip() for i in range(5)]
    while rows and not rows[-1].strip():
        rows.pop()
    return rows


# ---------------------------------------------------------------- data
QUERY = """
query($login:String!, $from:DateTime!){
  user(login:$login){
    followers{totalCount}
    pullRequests{totalCount}
    merged: pullRequests(states:MERGED){totalCount}
    repositories(ownerAffiliations:OWNER, isFork:false, first:100){
      nodes{
        stargazerCount
        languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } }
      }
    }
    year: contributionsCollection(from:$from){ totalCommitContributions }
    contributionsCollection{
      totalCommitContributions
      contributionCalendar{ weeks{ contributionDays{ date weekday contributionCount contributionLevel } } }
    }
  }
}"""
LEVEL_INDEX = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch(user, token):
    year = dt.date.today().year
    body = json.dumps({"query": QUERY, "variables": {"login": user, "from": f"{year}-01-01T00:00:00Z"}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-terminal-card"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    u = payload["data"]["user"]

    repos = u["repositories"]["nodes"]
    langs = {}
    for repo in repos:
        for e in repo["languages"]["edges"]:
            name, color = e["node"]["name"], e["node"]["color"] or "#8b949e"
            size, _ = langs.get(name, (0, color))
            langs[name] = (size + e["size"], color)

    weeks = [[(d["date"], d["weekday"], d["contributionCount"], LEVEL_INDEX[d["contributionLevel"]])
              for d in w["contributionDays"]] for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]]

    return {
        "year": year,
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits_year": u["year"]["totalCommitContributions"],
        "commits_total": u["contributionsCollection"]["totalCommitContributions"],
        "prs": u["pullRequests"]["totalCount"],
        "merged": u["merged"]["totalCount"],
        "followers": u["followers"]["totalCount"],
        "langs": langs,
        "weeks": weeks,
    }


def sample():
    rnd = random.Random(7)
    start = dt.date.today() - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    weeks, day = [], start
    while day <= dt.date.today():
        week = []
        for _ in range(7):
            if day > dt.date.today():
                break
            v = rnd.random()
            lvl = 0 if v < .35 else 1 if v < .6 else 2 if v < .8 else 3 if v < .93 else 4
            week.append((day.isoformat(), (day.weekday() + 1) % 7, lvl * 3, lvl))
            day += dt.timedelta(days=1)
        weeks.append(week)
    return {"year": dt.date.today().year, "stars": 34, "commits_year": 612, "commits_total": 640,
            "prs": 41, "merged": 37, "followers": 58,
            "langs": {"Python": (52000, "#3572A5"), "Jupyter Notebook": (30000, "#DA5B0B"),
                      "JavaScript": (12000, "#f1e05a"), "HTML": (5000, "#e34c26"), "CSS": (1500, "#563d7c")},
            "weeks": weeks}


def streak(weeks):
    days = [d for w in weeks for d in w]
    days.sort()
    today = dt.date.today().isoformat()
    i = len(days) - 1
    if i >= 0 and days[i][0] == today and days[i][2] == 0:
        i -= 1  # today not started yet: don't break the streak
    n = 0
    while i >= 0 and days[i][2] > 0:
        n += 1
        i -= 1
    return n


def top_langs(langs, k=4):
    total = sum(s for s, _ in langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1][0])
    out = [(n, round(s * 100 / total), c) for n, (s, c) in ranked[:k]]
    rest = 100 - sum(p for _, p, _ in out)
    if len(ranked) > k and rest > 0:
        out.append(("Other", rest, "#8b949e"))
    return [x for x in out if x[1] > 0]


def short(n):
    return f"{n / 1000:.1f}k+".replace(".0k", "k") if n >= 1000 else str(n)


# ---------------------------------------------------------------- svg helpers
def text(x, y, s, size, fill, weight=None, anchor=None, cls=None, mono_fit=False, extra=""):
    attrs = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{size}"', f'fill="{fill}"']
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if cls:
        attrs.append(f'class="{cls}"')
    if mono_fit:  # pin the width so animations line up whatever mono font the viewer has
        attrs.append(f'textLength="{len(s) * size * CW:.1f}" lengthAdjust="spacingAndGlyphs"')
    return f'<text {" ".join(attrs)} {extra}>{escape(s)}</text>'


TROPHY = ('<path d="M8 4h8v5a4 4 0 0 1-8 0V4z"/><path d="M8 6H4v1a3 3 0 0 0 4 2.8M16 6h4v1a3 3 0 0 1-4 2.8"/>'
          '<path d="M12 13v4M8 20h8M10 17h4"/>')


def render(d):
    W, P = 880, 22
    IW = W - 2 * P
    out = []
    css = []

    # ---- banner
    by = P
    art = figlet(NAME)
    art_size, art_lh = 12, 13.8
    pre_top = by + 18
    rows_h = len(art) * art_lh
    h2_base = pre_top + rows_h + 10 + 24
    tag_base = h2_base + 9 + 8 + 15
    bh = tag_base + 6 + 18 - by
    out.append(f'<rect x="{P}" y="{by}" width="{IW}" height="{bh:.1f}" fill="{PANEL}" stroke="{EDGE}"/>')
    for i, row in enumerate(art):
        out.append(text(P + 18, pre_top + 11 + i * art_lh, row, art_size, HEAD, mono_fit=True,
                        extra='xml:space="preserve" style="white-space:pre"'))

    h2s = 22
    cw2 = h2s * CW
    x0 = P + 18
    out.append(text(x0, h2_base, "$ ", h2s, HEAD, weight=500, mono_fit=True, extra='xml:space="preserve"'))
    tx = x0 + 2 * cw2
    tw = len(COMMAND) * cw2
    out.append(text(tx, h2_base, COMMAND, h2s, H2, weight=500, mono_fit=True))
    out.append(f'<g class="type"><rect x="{tx:.1f}" y="{h2_base - 22:.1f}" width="{tw + 6:.1f}" height="30" fill="{PANEL}"/>'
               f'<rect class="caret" x="{tx:.1f}" y="{h2_base - 20:.1f}" width="2" height="26" fill="{H2}"/></g>')
    css.append(f".type{{animation:type 3.2s steps({len(COMMAND)}) infinite alternate}}"
               f"@keyframes type{{to{{transform:translateX({tw:.1f}px)}}}}"
               ".caret{animation:blink .5s step-end infinite}@keyframes blink{50%{opacity:0}}")

    ts = 14
    out.append(text(x0, tag_base, TAGLINE, ts, MUTE, mono_fit=True))
    cx = x0 + (len(TAGLINE) + 1) * ts * CW
    out.append(f'<rect class="cur" x="{cx:.1f}" y="{tag_base - 13:.1f}" width="9" height="16" fill="{TXT}"/>')
    css.append(".cur{animation:blink2 1s step-end infinite}@keyframes blink2{50%{opacity:0}}")

    # ---- badges
    y = by + bh + 16
    bx, bs = P, 11
    for label, dot in BADGES:
        w = 9 + 7 + 6 + len(label) * bs * CW + 9
        if bx + w > P + IW:
            bx, y = P, y + 30
        out.append(f'<rect x="{bx:.1f}" y="{y:.1f}" width="{w:.1f}" height="24" fill="{PANEL}" stroke="{EDGE}"/>'
                   f'<circle cx="{bx + 12.5:.1f}" cy="{y + 12:.1f}" r="3.5" fill="{dot}"/>')
        out.append(text(bx + 22, y + 16, label, bs, TXT, weight=600, mono_fit=True))
        bx += w + 6
    y += 24 + 16

    # ---- stats + languages cards
    cw_ = (IW - 14) / 2
    ch = 168
    for i in range(2):
        out.append(f'<rect x="{P + i * (cw_ + 14):.1f}" y="{y:.1f}" width="{cw_:.1f}" height="{ch}" fill="{PANEL}" stroke="{EDGE}"/>')
    h3 = lambda x, yy, s: text(x, yy, "> " + s.upper(), 13, HEAD, weight=700, extra='letter-spacing="0.78" xml:space="preserve"')

    sx = P + 14
    out.append(h3(sx, y + 14 + 14, "Stats"))
    rows = [("Total stars", f"{d['stars']:,}"), (f"Commits ({d['year']})", f"{d['commits_year']:,}"),
            ("Pull requests", f"{d['prs']:,}"), ("Current streak", f"{streak(d['weeks'])} days")]
    for i, (k, v) in enumerate(rows):
        ry = y + 14 + 19.5 + 10 + i * 27.5 + 18
        out.append(text(sx, ry, k, 13, TXT))
        out.append(text(P + cw_ - 14, ry, v, 13, VAL, weight=700, anchor="end"))

    lx = P + cw_ + 14 + 14
    lw = cw_ - 28
    out.append(h3(lx, y + 14 + 14, "Top languages"))
    langs = top_langs(d["langs"])
    bar_y = y + 14 + 19.5 + 10 + 8
    out.append(f'<clipPath id="barclip"><rect x="{lx:.1f}" y="{bar_y:.1f}" width="{lw:.1f}" height="8" rx="4"/></clipPath>')
    out.append('<g clip-path="url(#barclip)">')
    ox = lx
    for i, (n, pct, col) in enumerate(langs):
        sw = lw * pct / 100
        out.append(f'<rect class="seg" style="animation-delay:{i * .15:.2f}s" x="{ox:.1f}" y="{bar_y:.1f}" '
                   f'width="{sw + .5:.1f}" height="8" fill="{col}"/>')
        ox += sw
    out.append('</g>')
    css.append(".seg{transform-box:fill-box;transform-origin:left;animation:grow 1.4s ease-out both}"
               "@keyframes grow{from{transform:scaleX(0)}}")
    ix, iy = lx, bar_y + 8 + 10 + 13
    for n, pct, col in langs:
        label = f"{n} {pct}%"
        w = 13 + len(label) * 12 * CW
        if ix + w > lx + lw:
            ix, iy = lx, iy + 18
        out.append(f'<circle cx="{ix + 4:.1f}" cy="{iy - 4:.1f}" r="4" fill="{col}"/>')
        out.append(text(ix + 13, iy, label, 12, MUTE))
        ix += w + 14
    y += ch + 14

    # ---- contribution grid + snake
    weeks = d["weeks"][-53:]
    gh = 14 + 19.5 + 10 + 95 + 14
    out.append(f'<rect x="{P}" y="{y:.1f}" width="{IW}" height="{gh:.1f}" fill="{PANEL}" stroke="{EDGE}"/>')
    out.append(h3(P + 14, y + 14 + 14, "git log --contributions"))
    gx, gy = P + 14, y + 14 + 19.5 + 10
    cells = []
    for c, week in enumerate(weeks):
        for (_, wd, _, lvl) in week:
            cells.append(f'<rect x="{gx + c * 14}" y="{gy + wd * 14:.1f}" width="11" height="11" rx="2" fill="{LEVELS[lvl]}"/>')
    out.append("".join(cells))
    # serpentine path: down column 0, step right, up column 1, ...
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
    out.append(f'<rect class="snake" x="{gx}" y="{gy:.1f}" width="11" height="11" rx="3" fill="#ffffff"/>')
    css.append(f".snake{{animation:slither {len(weeks) * .75:.1f}s linear infinite}}@keyframes slither{{{frames}}}")
    y += gh + 14

    # ---- trophies
    trophies = [("Commits", short(d["commits_total"])), ("Stars", short(d["stars"])),
                ("PRs merged", short(d["merged"])), ("Followers", short(d["followers"]))]
    tw_ = (IW - 30) / 4
    th = 95
    for i, (label, val) in enumerate(trophies):
        tx_ = P + i * (tw_ + 10)
        mid = tx_ + tw_ / 2
        out.append(f'<g class="float" style="animation-delay:{i * .4:.1f}s">'
                   f'<rect x="{tx_:.1f}" y="{y:.1f}" width="{tw_:.1f}" height="{th}" fill="{PANEL}" stroke="{EDGE}"/>'
                   f'<g transform="translate({mid - 15:.1f},{y + 12:.1f}) scale(1.25)" fill="none" stroke="{HEAD}" '
                   f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{TROPHY}</g>'
                   + text(mid, y + 12 + 30 + 6 + 13, val, 12, TXT, weight=700, anchor="middle")
                   + text(mid, y + 12 + 30 + 6 + 13 + 16, label, 11, TXT, anchor="middle")
                   + '</g>')
    css.append(".float{animation:float 3.2s ease-in-out infinite}@keyframes float{50%{transform:translateY(-4px)}}")
    y += th + 14

    out.append(text(W / 2, y + 13, FOOTER, 12, MUTE, anchor="middle", extra='opacity=".7"'))
    H = y + 18 + P

    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}.type{display:none}}")
    label = f"{NAME}: {TAGLINE}. Terminal-style GitHub stats dashboard."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}" '
        f'role="img" aria-label="{escape(label)}" font-family="{escape(FONT)}">'
        f'<title>{escape(label)}</title>'
        f'<defs><pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">'
        f'<rect width="4" height="1" fill="#000000" fill-opacity=".2"/></pattern>'
        f'<clipPath id="frame"><rect width="{W}" height="{H:.0f}" rx="10"/></clipPath></defs>'
        f'<style>{"".join(css)}</style>'
        f'<g clip-path="url(#frame)"><rect width="{W}" height="{H:.0f}" fill="{BG}"/>'
        + "".join(out)
        + f'<rect width="{W}" height="{H:.0f}" fill="url(#scan)" pointer-events="none"/></g></svg>\n'
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER"))
    ap.add_argument("--out", default="assets/terminal.svg")
    ap.add_argument("--sample", action="store_true", help="use fake data (no network)")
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
        f.write(render(data))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
