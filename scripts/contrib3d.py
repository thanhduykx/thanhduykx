# Copyright (c) Thanh Duy-Steve Author (@thanhduykx) - original contributions. https://github.com/thanhduykx
"""Draw the 3D contribution graph (light and dark SVG) used by README.md.

Needs Python 3.9+ and a signed-in GitHub CLI. Run: python scripts/contrib3d.py
"""
import json
import math
import subprocess
import sys
from collections import Counter
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "build"  # not committed: published to the render branch
QUERY = """{ viewer { login contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    contributionCount contributionLevel date weekday } } } }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false) { nodes {
    languages(first: 20) { edges { size node { name color } } } } } } }"""
# Markup, styling and notebook formats inflate code size without being "languages used".
IGNORED = {"HTML", "CSS", "SCSS", "Wolfram Language", "Mathematica", "Jupyter Notebook", "Dockerfile", "Batchfile"}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "light": dict(bg="#ffffff", text="#1f2328", muted="#59636e",
                  levels=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]),
    "dark": dict(bg="#0d1117", text="#f0f6fc", muted="#9198a1",
                 levels=["#1c2330", "#0e5a30", "#0f8a3f", "#2bbd4f", "#56e36c"]),
}
WIDTH, HEIGHT = 1000, 610
DX, DY = 15, 7.5
ORIGIN_X, ORIGIN_Y = 125, 110


def fetch():
    run = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}"],
                         capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        sys.exit(f"GitHub query failed: {run.stderr.strip()}")
    viewer = json.loads(run.stdout)["data"]["viewer"]
    return viewer["login"], viewer["contributionsCollection"]["contributionCalendar"], viewer["repositories"]["nodes"]


def shade(color, factor):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * factor):02x}" for i in (1, 3, 5))


def points(*pairs):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pairs)


def bar(week, day, theme, peak):
    count = day["contributionCount"]
    color = theme["levels"][LEVELS.index(day["contributionLevel"])]
    x = ORIGIN_X + (week - day["weekday"]) * DX
    y = ORIGIN_Y + (week + day["weekday"]) * DY
    h = 3 + (85 * math.log1p(count) / math.log1p(peak) if count else 0)
    w, d = DX * 0.92, DY * 0.92
    top = points((x, y - d - h), (x + w, y - h), (x, y + d - h), (x - w, y - h))
    left = points((x - w, y - h), (x, y + d - h), (x, y + d), (x - w, y))
    right = points((x + w, y - h), (x, y + d - h), (x, y + d), (x + w, y))
    return (f'<g class="b" style="animation-delay:{week * 18}ms">'
            f'<title>{day["date"]}: {count}</title>'
            f'<polygon points="{left}" fill="{shade(color, .78)}"/>'
            f'<polygon points="{right}" fill="{shade(color, .6)}"/>'
            f'<polygon points="{top}" fill="{color}"/></g>')


def languages(repos, limit=7):
    totals, colors = Counter(), {}
    for edge in (e for repo in repos for e in repo["languages"]["edges"]):
        name = edge["node"]["name"]
        if name not in IGNORED:
            totals[name] += edge["size"]
            colors[name] = edge["node"]["color"] or "#8b949e"
    top = [(name, n, colors[name]) for name, n in totals.most_common(limit)]
    rest = sum(totals.values()) - sum(n for _, n, _ in top)
    return top + ([("Other", rest, "#8b949e")] if rest > 0.005 * sum(totals.values()) else [])


def longest_streak(days):
    best = current = 0
    for day in days:
        current = current + 1 if day["contributionCount"] else 0
        best = max(best, current)
    return best


def donut(langs, theme, cx=115, cy=490, radius=62):
    total = sum(n for _, n, _ in langs)
    if not total:
        return ""
    circumference, offset, out = 2 * math.pi * radius, 0, []
    for i, (name, n, color) in enumerate(langs):
        length = circumference * n / total
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" '
                   f'stroke-width="30" stroke-dasharray="{length:.2f} {circumference - length:.2f}" '
                   f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>')
        y = cy - (len(langs) - 1) * 11 + i * 22
        out.append(f'<rect x="{cx + 98}" y="{y - 6}" width="12" height="12" rx="2" fill="{color}"/>'
                   f'<text x="{cx + 118}" y="{y + 5}" font-size="14" fill="{theme["text"]}">{escape(name)}'
                   f'<tspan fill="{theme["muted"]}"> {100 * n / total:.0f}%</tspan></text>')
        offset += length
    return "".join(out)


def render(login, calendar, repos, theme):
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max(max(d["contributionCount"] for d in days), 1)
    bars = "".join(bar(i, d, theme, peak) for i, w in enumerate(weeks) for d in w["contributionDays"])
    stats = [("Active days", sum(d["contributionCount"] > 0 for d in days)),
             ("Longest streak (days)", longest_streak(days)),
             ("Best day", peak)]
    rows = "".join(
        f'<text x="730" y="{118 + i * 24}" font-size="15" fill="{theme["muted"]}">{label}</text>'
        f'<text x="960" y="{118 + i * 24}" font-size="15" font-weight="600" text-anchor="end" '
        f'fill="{theme["text"]}">{value:,}</text>' for i, (label, value) in enumerate(stats))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
            f'width="{WIDTH}" height="{HEIGHT}" role="img" font-family="Segoe UI,Helvetica,Arial,sans-serif">'
            f'<title>{escape(login)}: {calendar["totalContributions"]:,} contributions in the last year</title>'
            '<style>.b{animation:rise .6s ease-out backwards}'
            '@keyframes rise{from{opacity:0;transform:translateY(24px)}}'
            '@media (prefers-reduced-motion:reduce){.b{animation:none}}</style>'
            f'<rect width="{WIDTH}" height="{HEIGHT}" rx="12" fill="{theme["bg"]}"/>{bars}'
            f'<text x="960" y="62" font-size="38" font-weight="700" text-anchor="end" fill="{theme["text"]}">'
            f'{calendar["totalContributions"]:,}</text>'
            f'<text x="960" y="84" font-size="14" text-anchor="end" fill="{theme["muted"]}">'
            f'contributions, {days[0]["date"]} to {days[-1]["date"]}</text>'
            f'<text x="38" y="392" font-size="14" fill="{theme["muted"]}">Languages by code size</text>'
            f'{rows}{donut(languages(repos), theme)}</svg>\n')


def main():
    login, calendar, repos = fetch()
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        path = OUT / f"contrib-3d-{name}.svg"
        path.write_text(render(login, calendar, repos, theme), encoding="utf-8", newline="\n")
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
