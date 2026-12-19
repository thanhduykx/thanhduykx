"""Grow the garden banner (light and dark SVG) used by README.md.

One plant per week of the last year: height = contributions, canopy bubbles =
active days. The busiest weeks get rain, empty weeks stay moss.
Needs Python 3.9+ and a signed-in GitHub CLI. Run: python scripts/garden.py
"""
import math
import random
from datetime import date
from html import escape

from contrib3d import OUT, fetch

WIDTH, HEIGHT, GROUND = 1000, 420, 345
RAINY_WEEKS = 3
# One canopy palette per month, January to December.
CANOPY = [("#8fd3c1", "#c6efe3"), ("#f7a8c4", "#fdd7e4"), ("#f48fb1", "#fbc4d6"), ("#a5d86e", "#d5f0b0"),
          ("#7ccf7a", "#bfebb8"), ("#4fb477", "#a0dcb5"), ("#3fa796", "#9bd8cc"), ("#58b4d1", "#b0e0ef"),
          ("#f6c453", "#fde6a8"), ("#f39c5a", "#fbd0a8"), ("#e57f6b", "#f8c1b4"), ("#b79ce6", "#dfd0f7")]
THEMES = {
    "light": dict(sky=("#e3f6fb", "#fdf6ec"), orb="#ffe29a", text="#24483a", muted="#5f7f72", cloud="#ffffff",
                  rain="#6fb7dc", hill="#cdebcf", moss="#8ecb8f", soil="#6fae78", trunk="#9a7357", bubble="#ffffff"),
    "dark": dict(sky=("#0b1626", "#16323a"), orb="#f4efcf", text="#e8f5ec", muted="#9dbdb0", cloud="#3a5166",
                 rain="#7cc4ea", hill="#1c4440", moss="#2f6b4c", soil="#235340", trunk="#80644f", bubble="#ffe58a"),
}


def circle(x, y, r, fill, opacity=1.0, extra=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" opacity="{opacity}"{extra}/>'


def plant(x, base, total, active, peak, month, label, theme, rng):
    title = f"<title>Week of {label}: {total} contributions, {active} active days</title>"
    if not total:
        return f"<g>{title}{circle(x, base, 8, theme['moss'])}{circle(x + 7, base + 1, 5, theme['hill'])}</g>"
    main, glow = CANOPY[month - 1]
    height = 28 + 165 * math.sqrt(total / peak)
    top, lean = base - height, rng.uniform(-7, 7)
    size = 7 + height / 17
    parts = [f'<path d="M{x:.1f} {base}Q{x - lean:.1f} {base - height / 2:.1f} {x + lean:.1f} {top:.1f}" '
             f'stroke="{theme["trunk"]}" stroke-width="{2 + height / 55:.1f}" fill="none" stroke-linecap="round"/>']
    for i in range(active):
        angle = 2 * math.pi * i / active + rng.uniform(-.3, .3)
        spread = 0 if active == 1 else size * .8
        cx, cy = x + lean + math.cos(angle) * spread, top + math.sin(angle) * spread * .8
        parts.append(circle(cx, cy, size * rng.uniform(.8, 1.05), main, .88))
        parts.append(circle(cx - size * .28, cy - size * .3, size * .32, glow, .9))
    style = f"transform-origin:{x:.1f}px {base}px;animation-delay:-{rng.uniform(0, 6):.1f}s"
    return f'<g class="sway" style="{style}">{title}{"".join(parts)}</g>'


def rain(x, theme, rng):
    drops = "".join(
        f'<path class="drop" style="animation-delay:-{rng.uniform(0, 1.2):.2f}s" '
        f'd="M{x + dx} {100 + rng.randint(0, 14)}v9" stroke="{theme["rain"]}" stroke-width="2" stroke-linecap="round"/>'
        for dx in range(-24, 28, 8))
    cloud = "".join(circle(x + dx, 84 + dy, r, theme["cloud"])
                    for dx, dy, r in ((-22, 4, 12), (-8, -4, 17), (10, -2, 15), (24, 5, 11)))
    return drops + cloud


def render(login, calendar, name, theme):
    weeks = [[d for d in w["contributionDays"]] for w in calendar["weeks"]]
    totals = [sum(d["contributionCount"] for d in w) for w in weeks]
    peak = max(max(totals), 1)
    step = (WIDTH - 80) / max(len(weeks) - 1, 1)
    back, front, labels, seen = [], [], [], None
    for i, week in enumerate(weeks):
        first = date.fromisoformat(week[0]["date"])
        x, is_front = 40 + i * step, i % 2
        active = sum(d["contributionCount"] > 0 for d in week)
        (front if is_front else back).append(
            plant(x, GROUND + (14 if is_front else -4), totals[i], active, peak, first.month,
                  first.isoformat(), theme, random.Random(first.toordinal())))
        if first.month != seen and (not labels or i - labels[-1][0] >= 3):
            labels.append((i, f'<text x="{x:.1f}" y="402" font-size="12" text-anchor="middle" '
                              f'fill="{theme["text"]}">{first:%b}</text>'))
        seen = first.month
    rng = random.Random(login)
    rainy = [i for i in sorted(range(len(totals)), key=totals.__getitem__, reverse=True)[:RAINY_WEEKS] if totals[i]]
    clouds = "".join(rain(40 + i * step, theme, rng) for i in rainy)
    floaters = "".join(
        circle(rng.uniform(20, 980), rng.uniform(130, 320), rng.uniform(1.6, 3) if name == "dark" else rng.uniform(3, 8),
               theme["bubble"], .8 if name == "dark" else .6, f' class="float" style="animation-delay:-{rng.uniform(0, 8):.1f}s"')
        for _ in range(26))
    active_days = sum(d["contributionCount"] > 0 for w in weeks for d in w)
    grown = sum(t > 0 for t in totals)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
            f'role="img" font-family="Segoe UI,Helvetica,Arial,sans-serif">'
            f'<title>{escape(login)}: a garden of {grown} plants grown from {calendar["totalContributions"]:,} contributions</title>'
            '<style>.sway{animation:sway 6s ease-in-out infinite}.drop{animation:drop 1.2s linear infinite}'
            '.float{animation:float 8s ease-in-out infinite}'
            '@keyframes sway{0%,100%{transform:rotate(-1.2deg)}50%{transform:rotate(1.2deg)}}'
            '@keyframes drop{from{transform:translateY(0);opacity:1}to{transform:translateY(70px);opacity:0}}'
            '@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-18px)}}'
            '@media (prefers-reduced-motion:reduce){.sway,.drop,.float{animation:none}}</style>'
            f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{theme["sky"][0]}"/>'
            f'<stop offset="1" stop-color="{theme["sky"][1]}"/></linearGradient>'
            f'<clipPath id="card"><rect width="{WIDTH}" height="{HEIGHT}" rx="18"/></clipPath></defs>'
            f'<g clip-path="url(#card)"><rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>'
            f'{circle(930, 66, 30, theme["orb"])}'
            f'<path d="M0 300Q180 235 380 290T760 275T1000 290V420H0Z" fill="{theme["hill"]}"/>'
            f'<path d="M0 338Q250 322 500 338T1000 336V420H0Z" fill="{theme["moss"]}"/>{"".join(back)}'
            f'<path d="M0 360Q250 348 500 360T1000 356V420H0Z" fill="{theme["soil"]}"/>{"".join(front)}'
            f'{clouds}{floaters}{"".join(text for _, text in labels)}'
            f'<text x="32" y="46" font-size="26" font-weight="700" fill="{theme["text"]}">Duy\'s garden</text>'
            f'<text x="32" y="68" font-size="14" fill="{theme["muted"]}">{calendar["totalContributions"]:,} contributions, '
            f'{active_days} days tended, {grown} plants grown</text></g></svg>\n')


def main():
    login, calendar, _ = fetch()
    for name, theme in THEMES.items():
        path = OUT / f"garden-{name}.svg"
        path.write_text(render(login, calendar, name, theme), encoding="utf-8", newline="\n")
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
