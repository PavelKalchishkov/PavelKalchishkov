"""Draws activity.svg: a cross of commits, code review, issues and pull
requests, with last year's contribution squares below it.

In GitHub Actions it reads GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER.
Run with --empty to draw the placeholder without contacting GitHub.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "activity.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestReviewContributions
      totalIssueContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { weekday contributionLevel } }
      }
    }
  }
}
"""

CX, CY, ARM = 230, 140, 90
CROSS_HEIGHT = 320
CALENDAR_HEIGHT = 100
LEVELS = {
    "FIRST_QUARTILE": 0.35,
    "SECOND_QUARTILE": 0.55,
    "THIRD_QUARTILE": 0.8,
    "FOURTH_QUARTILE": 1,
}


def fetch_activity():
    """Returns ([commits, reviews, issues, pull requests], calendar) for the last year."""
    body = json.dumps(
        {"query": QUERY, "variables": {"login": os.environ["GITHUB_REPOSITORY_OWNER"]}}
    ).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        sys.exit(f"GitHub API error: {result['errors']}")
    data = result["data"]["user"]["contributionsCollection"]
    counts = [
        data["totalCommitContributions"],
        data["totalPullRequestReviewContributions"],
        data["totalIssueContributions"],
        data["totalPullRequestContributions"],
    ]
    return counts, data["contributionCalendar"]


def render_calendar(calendar):
    parts = [
        f'<text x="{CX}" y="16" text-anchor="middle" font-size="13">'
        f'{calendar["totalContributions"]:,} contributions in the last year</text>'
    ]
    weeks = calendar["weeks"]
    left = CX - (len(weeks) * 8.4 - 1.4) / 2
    for column, week in enumerate(weeks):
        for day in week["contributionDays"]:
            opacity = LEVELS.get(day["contributionLevel"])
            fill = f'fill="#40c463" fill-opacity="{opacity}"' if opacity else 'fill-opacity="0.18"'
            x = round(left + column * 8.4, 1)
            y = round(30 + day["weekday"] * 8.4, 1)
            parts.append(f'<rect x="{x}" y="{y}" width="7" height="7" rx="1.5" {fill}/>')
    return parts


def render(counts, note, calendar=None):
    total = sum(counts)
    largest = max(counts) or 1
    # Order matches counts: left, top, right, bottom.
    directions = [(-1, 0), (0, -1), (1, 0), (0, 1)]
    points = [
        (round(CX + dx * ARM * n / largest, 1), round(CY + dy * ARM * n / largest, 1))
        for (dx, dy), n in zip(directions, counts)
    ]
    percents = [f"{round(100 * n / total) if total else 0}%" for n in counts]
    labels = [
        ("Commits", CX - ARM - 12, CY - 4, "end"),
        ("Code review", CX, CY - ARM - 26, "middle"),
        ("Issues", CX + ARM + 12, CY - 4, "start"),
        ("Pull requests", CX, CY + ARM + 22, "middle"),
    ]

    height = CROSS_HEIGHT + (CALENDAR_HEIGHT if calendar else 0)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="{height}" viewBox="0 0 460 {height}" '
        'font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="12" fill="#8b949e">',
        f'<path d="M{CX - ARM} {CY}H{CX + ARM}M{CX} {CY - ARM}V{CY + ARM}" stroke="#40c463" stroke-width="2"/>',
    ]
    if total:
        shape = " ".join(f"{x},{y}" for x, y in points)
        parts.append(
            f'<polygon points="{shape}" fill="#40c463" fill-opacity="0.45" stroke="#40c463" stroke-width="2"/>'
        )
        parts += [
            f'<circle cx="{x}" cy="{y}" r="3.5" fill="#ffffff" stroke="#40c463" stroke-width="2"/>'
            for x, y in points
        ]
    for (name, x, y, anchor), percent in zip(labels, percents):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}">{percent}</text>')
        parts.append(f'<text x="{x}" y="{y + 15}" text-anchor="{anchor}">{name}</text>')
    parts.append(f'<text x="{CX}" y="290" text-anchor="middle" font-size="11">{note}</text>')
    if calendar:
        parts.append(f'<g transform="translate(0 {CROSS_HEIGHT})">')
        parts += render_calendar(calendar)
        parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    if "--empty" in sys.argv:
        svg = render([0, 0, 0, 0], "Waiting for the first update")
    else:
        counts, calendar = fetch_activity()
        svg = render(counts, "Public activity in the last year", calendar)
    OUTPUT.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
