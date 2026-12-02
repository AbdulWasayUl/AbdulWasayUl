"""Render the themed contribution heatmap used in the profile README."""

import json
import os
import sys
import urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "AbdulWasayUl")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/contribution-activity.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}
"""

BG, BORDER, TITLE, TEXT, MUTED = "#050507", "#1f1f2b", "#ff1744", "#e8e8ef", "#6b6b7b"
LEVELS = {
    "NONE": "#14141d",
    "FIRST_QUARTILE": "#3a1530",
    "SECOND_QUARTILE": "#6e1a3f",
    "THIRD_QUARTILE": "#b8173f",
    "FOURTH_QUARTILE": "#ff1744",
}
CELL, GAP = 12, 3
STEP = CELL + GAP
LEFT, TOP = 58, 78
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif"


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(cal):
    weeks = cal["weeks"]
    width = LEFT + len(weeks) * STEP + 28
    height = TOP + 7 * STEP + 50
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{cal["totalContributions"]} contributions in the last year">',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="6" fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="30" y="44" font-family="{FONT}" font-size="22" fill="{TITLE}">Contribution Activity</text>',
        f'<text x="{width - 30}" y="44" text-anchor="end" font-family="{FONT}" font-size="14" fill="{TEXT}">'
        f'<tspan font-weight="600">{cal["totalContributions"]:,}</tspan>'
        f'<tspan fill="{MUTED}"> contributions in the last year</tspan></text>',
    ]

    last_month = None
    for i, week in enumerate(weeks):
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and i < len(weeks) - 2:
            if last_month is not None or first.day <= 7:
                out.append(
                    f'<text x="{LEFT + i * STEP}" y="{TOP - 10}" font-family="{FONT}" '
                    f'font-size="11" fill="{MUTED}">{first.strftime("%b")}</text>'
                )
            last_month = first.month
        for day in week["contributionDays"]:
            n = day["contributionCount"]
            out.append(
                f'<rect x="{LEFT + i * STEP}" y="{TOP + day["weekday"] * STEP}" width="{CELL}" height="{CELL}" '
                f'rx="2.5" fill="{LEVELS[day["contributionLevel"]]}">'
                f'<title>{n} contribution{"" if n == 1 else "s"} on {day["date"]}</title></rect>'
            )

    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(
            f'<text x="{LEFT - 10}" y="{TOP + row * STEP + CELL - 2}" text-anchor="end" '
            f'font-family="{FONT}" font-size="11" fill="{MUTED}">{label}</text>'
        )

    legend_y = TOP + 7 * STEP + 16
    x = width - 30 - 5 * STEP - 34
    out.append(f'<text x="{x - 8}" y="{legend_y + CELL - 2}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{MUTED}">Less</text>')
    for color in LEVELS.values():
        out.append(f'<rect x="{x}" y="{legend_y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}"/>')
        x += STEP
    out.append(f'<text x="{x + 5}" y="{legend_y + CELL - 2}" font-family="{FONT}" font-size="11" fill="{MUTED}">More</text>')

    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    svg = render(fetch())
    with open(OUT, "w") as f:
        f.write(svg + "\n")
    print(f"wrote {OUT}")
