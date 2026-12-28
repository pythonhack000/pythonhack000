"""Build card.svg: a neofetch-style terminal with a spinning ASCII Earth.

Usage: GH_TOKEN=... python scripts/card.py
Live numbers come from the GitHub GraphQL API; the script fails loudly when
they can't be fetched, so a broken run never overwrites a good card.
"""

import json
import os
import random
import re
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from globe import render
from record import fetch_record, podiums

ROOT = Path(__file__).resolve().parent.parent
LOGIN = "pythonhack000"

W, H = 1000, 540
FONT = "'JetBrains Mono','SFMono-Regular',Menlo,Consolas,'DejaVu Sans Mono',monospace"
GLOBE_X, GLOBE_Y = 34, 96
CELL_W, CELL_H, GLOBE_ROWS, GLOBE_COLS = 7.2, 13, 28, 50
FRAMES, FRAME_SECONDS = 48, 0.15
INFO_X, INFO_Y, INFO_STEP = 476, 222, 20
VALUE_OFFSET = 90
PIXEL, PIXEL_GAP = 9, 1
TYPE_START, TYPE_STEP = 1.5, 0.11

PORTFOLIO_PROJECTS = "https://raw.githubusercontent.com/pythonhack000/pythonhack000.github.io/main/script.js"

QUERY = """query($login:String!){ user(login:$login){ createdAt
  repositories(first:3, ownerAffiliations:OWNER, privacy:PUBLIC,
    orderBy:{field:PUSHED_AT, direction:DESC}){ nodes{ name pushedAt } }
  contributionsCollection{ totalCommitContributions } } }"""

# 5x7 bitmaps, one string per row
LETTERS = {
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
}


def fetch_stats() -> dict:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN or GITHUB_TOKEN is required to read live GitHub numbers")
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        payload = json.load(res)
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise SystemExit(f"GitHub API returned no user: {payload.get('errors')}")
    return {
        "created": datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00")).date(),
        "latest": latest_repo(user["repositories"]["nodes"]),
        "commits": user["contributionsCollection"]["totalCommitContributions"],
    }


def count_shipped(source: str) -> int:
    """Projects listed on the portfolio: the entries of `const PROJECTS = Object.freeze([...])`."""
    match = re.search(r"const PROJECTS = Object\.freeze\(\[(.*?)\]\);", source, re.S)
    count = len(re.findall(r"^\s*\{\s*name:", match.group(1), re.M)) if match else 0
    if count == 0:
        raise SystemExit("could not find the PROJECTS list in the portfolio's script.js")
    return count


def fetch_shipped() -> int:
    req = urllib.request.Request(PORTFOLIO_PROJECTS, headers={"User-Agent": "profile-card"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return count_shipped(res.read().decode("utf-8"))


def latest_repo(nodes: list[dict]) -> tuple[str, date] | None:
    """The newest push outside this profile repo, whose daily card commits would always win."""
    for node in nodes:
        if node["name"] != LOGIN and node["pushedAt"]:
            return node["name"], datetime.fromisoformat(node["pushedAt"].replace("Z", "+00:00")).date()
    return None


def now_line(latest: tuple[str, date] | None, today: date) -> str:
    if not latest:
        return "between projects"
    name, pushed = latest
    days = (today - pushed).days
    when = "today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago"
    return f"hacking on {name}  ({when})"


def hackathon_line(record: list[dict]) -> str:
    places = " · ".join(f"{label} place" for label, _ in podiums(record))
    entered = f"{len(record)} entered"
    return f"{places} · {entered}" if places else entered


def uptime(since: date, today: date) -> str:
    months = (today.year - since.year) * 12 + today.month - since.month - (today.day < since.day)
    years, months = divmod(months, 12)
    return f"{years} years, {months} months on github"


def info_rows(stats: dict, today: date) -> list[tuple[str, str]]:
    return [
        ("os", "Tajikistan / Dushanbe  38.56N 68.77E"),
        ("uptime", uptime(stats["created"], today)),
        ("host", "DII, computer science, class of 2029"),
        ("shell", "typescript, python, c/c++"),
        ("stack", "react · expo · supabase · three.js"),
        ("shipped", f"{stats['shipped']} products, some running real shops"),
        ("hackathons", hackathon_line(stats["record"])),
        ("commits", f"{stats['commits']:,} in the last 12 months"),
        ("hobby", "ctf, breaking my own apps first"),
        ("now", now_line(stats["latest"], today)),
        ("status", "open to remote work  ->  t.me/sabr_sf0"),
    ]


def style() -> str:
    total = FRAMES * FRAME_SECONDS
    step = 100 / FRAMES
    return f"""
  text {{ font-family: {FONT}; }}
  .dim {{ fill: #8a7350; }}
  .key {{ fill: #ffb000; font-weight: 700; }}
  .val {{ fill: #f1e4cc; }}
  .amber {{ fill: #ffb000; }}
  .globe {{ fill: #ffb000; font-size: 12px; white-space: pre; }}
  .hot {{ fill: #fff4d6; font-weight: 700; }}
  .f {{ opacity: 0; animation: spin {total:.2f}s step-end infinite; }}
  @keyframes spin {{ 0% {{ opacity: 1; }} {step:.4f}% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
  .type {{ animation: type .4s steps(24) both; }}
  @keyframes type {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
  .px {{ animation: px .5s steps(3) both; }}
  @keyframes px {{ 0% {{ opacity: 0; }} 50% {{ opacity: 1; fill: #fff4d6; }} 100% {{ opacity: 1; }} }}
  .fade {{ animation: fade .8s ease-out both; }}
  @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  .blink {{ animation: blink 1.1s step-end infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  .screen {{ animation: flicker 6s infinite; }}
  @keyframes flicker {{ 0%, 100% {{ opacity: 1; }} 47% {{ opacity: 1; }} 48% {{ opacity: .93; }} 49% {{ opacity: 1; }} 82% {{ opacity: .97; }} }}
  @media (prefers-reduced-motion: reduce) {{
    * {{ animation: none !important; }}
    .f0 {{ opacity: 1; }}
  }}"""


def defs() -> str:
    return """<defs>
  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="3.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="soft" x="-5%" y="-5%" width="110%" height="110%">
    <feGaussianBlur stdDeviation="1.1" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">
    <rect width="4" height="1" fill="#000" opacity=".35"/>
  </pattern>
  <radialGradient id="vignette" cx="50%" cy="50%" r="75%">
    <stop offset="60%" stop-color="#000" stop-opacity="0"/>
    <stop offset="100%" stop-color="#000" stop-opacity=".55"/>
  </radialGradient>
  <clipPath id="window"><rect x="6" y="6" width="988" height="528" rx="12"/></clipPath>
</defs>"""


def chrome() -> str:
    dots = "".join(
        f'<rect x="{24 + i * 18}" y="20" width="10" height="10" fill="none" stroke="#ffb000" stroke-opacity="{o}"/>'
        for i, o in enumerate((0.9, 0.55, 0.3))
    )
    return (
        '<rect x="6" y="6" width="988" height="528" rx="12" fill="#0d0a06" stroke="#ffb000" stroke-opacity=".25"/>'
        '<rect x="6" y="6" width="988" height="32" fill="#16110a" clip-path="url(#window)"/>'
        '<line x1="6" y1="38" x2="994" y2="38" stroke="#ffb000" stroke-opacity=".18"/>'
        f'{dots}<text x="500" y="27" text-anchor="middle" font-size="12" class="dim">bekha@dushanbe: ~/profile</text>'
    )


def typed(x: float, y: float, inner: str, delay: float, size: float = 13.5, cls: str = "") -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" class="type {cls}" xml:space="preserve" '
        f'style="animation-delay:{delay:.2f}s">{inner}</text>'
    )


NBSP = "\u00a0"  # renderers collapse plain spaces, which would squash the disc


def globe_rows(frame) -> list[str]:
    rows = [row.ljust(GLOBE_COLS) for row in frame.rows]
    if frame.home:
        col, r = frame.home
        rows[r] = rows[r][:col] + " " + rows[r][col + 1:]  # the marker takes this cell
    return [escape(row).replace(" ", NBSP) for row in rows]


def home_marker(frame) -> str:
    if not frame.home:
        return ""
    col, row = frame.home
    mx, my = GLOBE_X + col * CELL_W, GLOBE_Y + row * CELL_H
    marker = f'<text x="{mx:.1f}" y="{my}" class="hot" font-size="12">@</text>'
    label_x = mx + 2 * CELL_W
    if label_x + 86 < INFO_X - 8:
        marker += (
            f'<rect x="{label_x - 3:.1f}" y="{my - 10}" width="86" height="13" fill="#0d0a06"/>'
            f'<text x="{label_x:.1f}" y="{my}" class="hot" font-size="11">&lt;- dushanbe</text>'
        )
    return marker


def globe_svg() -> str:
    frames = render(ROOT / "assets" / "earth.jpg", FRAMES, GLOBE_ROWS, GLOBE_COLS)
    total = FRAMES * FRAME_SECONDS
    width = GLOBE_COLS * CELL_W
    out = ['<g class="fade" style="animation-delay:.5s" filter="url(#soft)">']
    for i, frame in enumerate(frames):
        delay = -((FRAMES - i) % FRAMES) * FRAME_SECONDS
        rows = "".join(
            f'<text x="{GLOBE_X}" y="{GLOBE_Y + r * CELL_H}" textLength="{width}" '
            f'lengthAdjust="spacing">{row}</text>'
            for r, row in enumerate(globe_rows(frame))
        )
        out.append(
            f'<g class="f f{i} globe" style="animation-delay:{delay:.2f}s;'
            f'animation-duration:{total:.2f}s">{rows}{home_marker(frame)}</g>'
        )
    out.append("</g>")
    return "".join(out)


def name_svg(rng: random.Random) -> str:
    rects, x0, y0 = [], INFO_X, 84
    for li, letter in enumerate("BEKHA"):
        for r, line in enumerate(LETTERS[letter]):
            for c, on in enumerate(line):
                if on != "#":
                    continue
                x = x0 + li * (5 * (PIXEL + PIXEL_GAP) + 12) + c * (PIXEL + PIXEL_GAP)
                y = y0 + r * (PIXEL + PIXEL_GAP)
                delay = 0.25 + rng.random() * 0.9
                rects.append(
                    f'<rect class="px amber" x="{x}" y="{y}" width="{PIXEL}" height="{PIXEL}" '
                    f'style="animation-delay:{delay:.2f}s"/>'
                )
    return f'<g filter="url(#glow)">{"".join(rects)}</g>'


def info_svg(rows: list[tuple[str, str]]) -> str:
    out = [
        typed(INFO_X, 176, '<tspan class="val">full-stack developer</tspan>'
              '<tspan class="dim">  ·  </tspan><tspan class="val">builds products, ships them</tspan>', 1.2),
        f'<line x1="{INFO_X}" y1="194" x2="{W - 40}" y2="194" stroke="#ffb000" stroke-opacity=".3" '
        f'stroke-dasharray="4 4" class="fade" style="animation-delay:1.3s"/>',
    ]
    for i, (key, value) in enumerate(rows):
        inner = (f'<tspan class="key">{escape(key)}</tspan>'
                 f'<tspan class="val" x="{INFO_X + VALUE_OFFSET}">{escape(value)}</tspan>')
        out.append(typed(INFO_X, INFO_Y + i * INFO_STEP, inner, TYPE_START + i * TYPE_STEP))
    return "".join(out)


def palette_svg(delay: float) -> str:
    shades = ("#2a1d08", "#4a3410", "#7a5412", "#a87410", "#d69200", "#ffb000", "#ffc94d", "#ffe4a3")
    y = INFO_Y + 12 * INFO_STEP - 4
    blocks = "".join(
        f'<rect x="{INFO_X + i * 30}" y="{y}" width="30" height="14" fill="{c}"/>' for i, c in enumerate(shades)
    )
    return f'<g class="fade" style="animation-delay:{delay:.2f}s">{blocks}</g>'


def build(stats: dict, today: date) -> str:
    rows = info_rows(stats, today)
    done = TYPE_START + len(rows) * TYPE_STEP
    prompt = '<tspan class="amber">bekha@dushanbe</tspan><tspan class="dim">:~$ </tspan>'
    body = [
        typed(34, 70, prompt + '<tspan class="val">neofetch --ascii earth</tspan>', 0.05, 14),
        globe_svg(),
        name_svg(random.Random(LOGIN)),
        info_svg(rows),
        palette_svg(done + 0.2),
        typed(34, 506, prompt, done + 0.4, 14),
        f'<rect x="186" y="494" width="9" height="15" class="amber" '
        f'style="animation: fade .2s {done + 0.4:.2f}s both, blink 1.1s step-end {done + 0.4:.2f}s infinite"/>',
    ]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Bekha: full-stack developer in Dushanbe, Tajikistan">'
        f"<style>{style()}</style>{defs()}{chrome()}"
        f'<g class="screen">{"".join(body)}</g>'
        f'<g clip-path="url(#window)" pointer-events="none">'
        f'<rect x="6" y="38" width="988" height="496" fill="url(#scan)"/>'
        f'<rect x="6" y="6" width="988" height="528" fill="url(#vignette)"/></g></svg>\n'
    )


def main() -> None:
    stats = {**fetch_stats(), "shipped": fetch_shipped(), "record": fetch_record()}
    svg = build(stats, date.today())
    (ROOT / "card.svg").write_text(svg, encoding="utf-8")
    print(f"card.svg written, {len(svg) // 1024} KB", file=sys.stderr)


if __name__ == "__main__":
    main()
