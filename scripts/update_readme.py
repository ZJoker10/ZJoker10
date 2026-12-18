#!/usr/bin/env python3
"""Refresh ZJoker10's profile README sections and SVG cards from the GitHub API.

The script intentionally uses only the Python standard library so the GitHub
Actions workflow does not need third-party packages. It needs a token with
public read access (the workflow's GITHUB_TOKEN works; locally use
``GITHUB_TOKEN=$(gh auth token) python3 scripts/update_readme.py``).
"""

from __future__ import annotations

import argparse
import calendar
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"

USERNAME = "ZJoker10"
API = "https://api.github.com"
EXCLUDED_REPOS = {"ZJoker10", "Test_Repo"}
MAX_RECENT_REPOS = 6
MAX_ACTIVITY_ITEMS = 5

SANS = "Segoe UI, Helvetica Neue, Arial, sans-serif"
MONO = "SFMono-Regular, Consolas, DejaVu Sans Mono, monospace"

PALETTE = ["#00F7FF", "#FF6B6B", "#FFD93D", "#BB86FC", "#3FB950", "#FF9E64"]
LANG_COLORS = {
    "Python": "#00F7FF",
    "Jupyter Notebook": "#FFD93D",
    "C++": "#FF6B6B",
    "JavaScript": "#F7DF1E",
    "HTML": "#BB86FC",
    "Shell": "#3FB950",
    "CMake": "#8B949E",
    "CSS": "#58A6FF",
    "C": "#A8B9CC",
    "Makefile": "#FF9E64",
}
HEAT_COLORS = ["#161B22", "#083D4D", "#0B6B82", "#00A9C2", "#00F7FF"]


def _fetch_json(url: str, token: str, payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": f"{USERNAME}-profile-readme",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        url, data=data, headers=headers, method="POST" if data is not None else "GET"
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"GitHub API {exc.code} for {url}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"could not reach {url}: {exc.reason}") from exc


def _fetch_optional(url: str, token: str):
    try:
        return _fetch_json(url, token)
    except RuntimeError as exc:
        if "GitHub API 404" in str(exc):
            return None
        raise


def fetch_contributions(token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                weekday
              }
            }
          }
        }
      }
    }
    """
    data = _fetch_json(f"{API}/graphql", token, {"query": query, "variables": {"login": USERNAME}})
    if data.get("errors"):
        message = "; ".join(str(item.get("message", item)) for item in data["errors"])
        raise RuntimeError(f"GraphQL error: {message}")
    try:
        calendar_data = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    except (KeyError, TypeError) as exc:
        raise RuntimeError("unexpected GraphQL response for contribution calendar") from exc
    weeks = [
        [
            {
                "date": str(day.get("date", "")),
                "count": int(day.get("contributionCount", 0)),
                "weekday": int(day.get("weekday", 0)),
            }
            for day in week.get("contributionDays", [])
        ]
        for week in calendar_data.get("weeks", [])
    ]
    days = [day for week in weeks for day in week]
    return {
        "total": int(calendar_data.get("totalContributions", 0)),
        "weeks": weeks,
        "days": days,
    }


def collect(token: str) -> dict:
    profile = _fetch_json(f"{API}/users/{USERNAME}", token)
    raw_repos = _fetch_json(
        f"{API}/users/{USERNAME}/repos?per_page=100&sort=pushed&direction=desc", token
    )
    repos = [
        repo
        for repo in raw_repos
        if not repo.get("fork") and repo.get("name") not in EXCLUDED_REPOS
    ]

    language_counts: dict[str, int] = {}
    latest_release = None
    for repo in repos:
        full_name = repo["full_name"]
        # Count each project once by its primary language instead of raw bytes:
        # raw linguist bytes over-weight one large notebook (outputs included) and
        # generated HTML reports, which made GitHub's "top languages" cards misleading.
        language = _clean(repo.get("language"))
        if language:
            if language == "Jupyter Notebook":
                language = "Python"
            language_counts[language] = language_counts.get(language, 0) + 1

        release = _fetch_optional(f"{API}/repos/{full_name}/releases/latest", token)
        if not release or release.get("draft"):
            continue
        tag = str(release.get("tag_name") or release.get("name") or "").strip()
        published = str(release.get("published_at") or "")
        if tag and (latest_release is None or published > latest_release[0]):
            latest_release = (published, repo["name"], tag)

    events = _fetch_json(f"{API}/users/{USERNAME}/events/public?per_page=100", token)
    contributions = fetch_contributions(token)
    return {
        "profile": profile,
        "repos": repos,
        "languages": language_counts,
        "events": events,
        "contributions": contributions,
        "latest_release": latest_release,
    }


def _clean(text: object) -> str:
    return " ".join(str(text or "").split())


def _truncate(text: str, limit: int) -> str:
    text = _clean(text)
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0]
    return (cut or text[: limit - 1]).rstrip(" ,;:-—") + "…"


def _md_cell(text: str) -> str:
    return _clean(text).replace("|", "\\|").replace("`", "'")


def render_repos_section(repos: list[dict]) -> str:
    candidates = [repo for repo in repos if _clean(repo.get("description"))]
    candidates.sort(key=lambda repo: str(repo.get("pushed_at") or ""), reverse=True)
    lines = [
        "| Repository | What it does | Language | Last push |",
        "| :--- | :--- | :--- | :---: |",
    ]
    for repo in candidates[:MAX_RECENT_REPOS]:
        name = _clean(repo.get("name"))
        url = _clean(repo.get("html_url"))
        description = _truncate(_md_cell(repo.get("description")), 180)
        language = _clean(repo.get("language")) or "—"
        pushed = str(repo.get("pushed_at") or "")[:10] or "—"
        lines.append(f"| [{name}]({url}) | {description} | `{language}` | {pushed} |")
    if len(lines) == 2:
        lines.append("| _No public repositories with descriptions yet._ | | | |")
    return "\n".join(lines)


def render_activity_section(events: list[dict]) -> str:
    items: list[tuple[str, str]] = []
    seen: set[tuple] = set()
    for event in events:
        event_type = str(event.get("type") or "")
        repo = str((event.get("repo") or {}).get("name") or "")
        if "/" not in repo:
            continue
        repo_name = repo.split("/", 1)[1]
        repo_url = f"https://github.com/{repo}"
        payload = event.get("payload") or {}
        date = str(event.get("created_at") or "")[:10] or "—"
        key: tuple
        text: str

        if event_type == "PushEvent":
            ref = str(payload.get("ref") or "")
            # GitHub's public events feed omits commit counts, so keep this count-free.
            key = (event_type, repo, ref)
            text = f"Pushed to [{repo_name}]({repo_url})"
        elif event_type == "ReleaseEvent":
            release = payload.get("release") or {}
            tag = _clean(release.get("tag_name") or release.get("name") or "release")
            release_url = _clean(release.get("html_url")) or f"{repo_url}/releases"
            key = (event_type, repo, tag)
            text = f"Released [{tag}]({release_url}) in [{repo_name}]({repo_url})"
        elif event_type == "CreateEvent":
            ref_type = str(payload.get("ref_type") or "")
            ref = _clean(payload.get("ref"))
            if ref_type == "repository":
                key = (event_type, repo, "repository")
                text = f"Created repository [{repo_name}]({repo_url})"
            elif ref_type in {"branch", "tag"} and ref:
                key = (event_type, repo, ref_type, ref)
                text = f"Created {ref_type} `{_md_cell(ref)}` in [{repo_name}]({repo_url})"
            else:
                continue
        elif event_type == "PullRequestEvent":
            number = payload.get("number")
            action = str(payload.get("action") or "updated")
            pr_url = _clean((payload.get("pull_request") or {}).get("html_url")) or repo_url
            key = (event_type, repo, number, action)
            text = f"{action.capitalize()} PR [#{number}]({pr_url}) in [{repo_name}]({repo_url})"
        elif event_type == "IssuesEvent":
            issue = payload.get("issue") or {}
            number = issue.get("number")
            action = str(payload.get("action") or "updated")
            issue_url = _clean(issue.get("html_url")) or repo_url
            key = (event_type, repo, number, action)
            text = f"{action.capitalize()} issue [#{number}]({issue_url}) in [{repo_name}]({repo_url})"
        else:
            continue

        if key in seen:
            continue
        seen.add(key)
        items.append((date, text))
        if len(items) >= MAX_ACTIVITY_ITEMS:
            break

    if not items:
        return "- _No recent public activity._"
    return "\n".join(f"- **{date}** · {text}" for date, text in items)


def _replace_section(text: str, name: str, content: str) -> str:
    start = f"<!-- AUTO:{name}:START -->"
    end = f"<!-- AUTO:{name}:END -->"
    start_index = text.find(start)
    end_index = text.find(end)
    if start_index == -1 or end_index == -1 or end_index < start_index:
        raise RuntimeError(f"README is missing the {name} markers: {start} / {end}")
    return (
        text[: start_index + len(start)]
        + "\n"
        + content.rstrip()
        + "\n"
        + text[end_index:]
    )


def _human_number(value: int) -> str:
    return f"{value:,}"


def render_stats_svg(
    profile: dict,
    contributions: dict,
    language_counts: dict[str, int],
    latest_release: tuple[str, str, str] | None,
) -> str:
    width, height = 860, 262
    public_repos = int(profile.get("public_repos", 0))
    total = int(contributions["total"])
    active_days = sum(1 for day in contributions["days"] if day["count"] > 0)

    ranked = sorted(language_counts.items(), key=lambda item: (-item[1], item[0]))[:4]
    project_total = sum(language_counts.values()) or 1

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="GitHub stats for {escape(USERNAME)}">',
        "<defs>",
        '  <linearGradient id="accent" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0" stop-color="#00F7FF"/>',
        '    <stop offset="1" stop-color="#FF6B6B"/>',
        "  </linearGradient>",
        "</defs>",
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" '
        'fill="#0D1117" stroke="#30363D" stroke-width="2"/>',
        '<rect x="30" y="30" width="5" height="40" rx="2.5" fill="url(#accent)"/>',
        f'<text x="50" y="50" font-family="{SANS}" font-size="25" font-weight="800" '
        'fill="#FFFFFF" letter-spacing="1">ZEYAD KANDIL</text>',
        f'<text x="50" y="69" font-family="{SANS}" font-size="12.5" fill="#8B949E">'
        "AI &amp; Robotics Engineer · last 12 months of GitHub activity</text>",
    ]

    if latest_release:
        _, repo_name, tag = latest_release
        parts.append(
            f'<text x="{width - 30}" y="48" text-anchor="end" font-family="{SANS}" '
            f'font-size="12" font-weight="700" fill="#FFD93D" letter-spacing="0.8">'
            f"LATEST RELEASE · {escape(_truncate(tag, 28))}</text>"
        )
        parts.append(
            f'<text x="{width - 30}" y="66" text-anchor="end" font-family="{SANS}" '
            f'font-size="11" fill="#8B949E">{escape(_truncate(repo_name, 30))}</text>'
        )
    else:
        parts.append(
            f'<text x="{width - 30}" y="48" text-anchor="end" font-family="{SANS}" '
            'font-size="11" font-weight="700" fill="#8B949E" letter-spacing="0.8">'
            "AUTO-REFRESHED</text>"
        )
        parts.append(
            f'<text x="{width - 30}" y="66" text-anchor="end" font-family="{SANS}" '
            'font-size="11" fill="#8B949E">via GitHub Actions</text>'
        )

    parts.append(
        f'<line x1="30" y1="88" x2="{width - 30}" y2="88" stroke="#21262D" stroke-width="1"/>'
    )

    stats = [
        (_human_number(public_repos), "PUBLIC REPOS", "#00F7FF"),
        (_human_number(total), "CONTRIBUTIONS", "#FF6B6B"),
        (_human_number(active_days), "ACTIVE DAYS", "#FFD93D"),
    ]
    for index, (value, label, color) in enumerate(stats):
        x = 32 + index * 152
        parts.append(
            f'<text x="{x}" y="148" font-family="{SANS}" font-size="38" font-weight="800" '
            f'fill="{color}">{escape(value)}</text>'
        )
        parts.append(
            f'<text x="{x}" y="170" font-family="{SANS}" font-size="10" font-weight="700" '
            f'fill="#8B949E" letter-spacing="1">{escape(label)}</text>'
        )

    parts.append(
        '<line x1="496" y1="104" x2="496" y2="228" stroke="#21262D" stroke-width="1"/>'
    )
    parts.append(
        f'<text x="524" y="112" font-family="{SANS}" font-size="10" font-weight="700" '
        'fill="#00F7FF" letter-spacing="1.2">TOP LANGUAGES · BY PROJECT</text>'
    )

    if ranked:
        for index, (language, project_count) in enumerate(ranked):
            share = project_count / project_total
            bar_width = max(3.0, (width - 30 - 524) * share)
            color = LANG_COLORS.get(language, PALETTE[index % len(PALETTE)])
            label_y = 136 + index * 25
            bar_y = label_y + 5
            parts.append(
                f'<text x="524" y="{label_y}" font-family="{SANS}" font-size="11.5" '
                f'fill="#E6EDF3">{escape(_truncate(language, 22))}</text>'
            )
            noun = "repo" if project_count == 1 else "repos"
            parts.append(
                f'<text x="{width - 30}" y="{label_y}" text-anchor="end" font-family="{SANS}" '
                f'font-size="10.5" fill="#8B949E">{project_count} {noun}</text>'
            )
            parts.append(
                f'<rect x="524" y="{bar_y}" width="{width - 30 - 524}" height="7" rx="3.5" '
                'fill="#161B22"/>'
            )
            parts.append(
                f'<rect x="524" y="{bar_y}" width="{bar_width:.1f}" height="7" rx="3.5" '
                f'fill="{color}"/>'
            )
    else:
        parts.append(
            f'<text x="524" y="140" font-family="{SANS}" font-size="11.5" fill="#8B949E">'
            "No language data yet</text>"
        )

    parts.append(
        f'<text x="30" y="{height - 20}" font-family="{MONO}" font-size="10.5" '
        f'fill="#8B949E">github.com/{escape(USERNAME)}</text>'
    )
    parts.append(
        f'<text x="{width - 30}" y="{height - 20}" text-anchor="end" font-family="{MONO}" '
        'font-size="10.5" fill="#8B949E">auto-generated from GitHub API</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _heat_level(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 1:
        return 4
    ratio = count / max_count
    if ratio <= 0.25:
        return 1
    if ratio <= 0.5:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def render_contributions_svg(contributions: dict) -> str:
    width, height = 856, 236
    total = int(contributions["total"])
    weeks = contributions["weeks"]
    days = contributions["days"]
    active_days = sum(1 for day in days if day["count"] > 0)
    max_count = max((day["count"] for day in days), default=0)

    grid_x, grid_y = 56, 100
    pitch = 14
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="GitHub contribution calendar for {escape(USERNAME)}">',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" '
        'fill="#0D1117" stroke="#30363D" stroke-width="2"/>',
        f'<text x="32" y="36" font-family="{SANS}" font-size="10" font-weight="700" '
        'fill="#00F7FF" letter-spacing="1.6">CONTRIBUTION PULSE · LAST 12 MONTHS</text>',
        f'<text x="32" y="65" font-family="{SANS}" font-size="23" font-weight="800" '
        f'fill="#FFFFFF">{_human_number(total)} contributions '
        f'<tspan font-size="13" font-weight="500" fill="#8B949E">· '
        f"{_human_number(active_days)} active days</tspan></text>",
    ]

    # Month labels aligned with the first week of each month.
    previous_month = None
    last_label_x = -999
    for week_index, week in enumerate(weeks):
        if not week:
            continue
        month = week[0]["date"][:7]
        if not month:
            continue
        if month != previous_month:
            x = grid_x + week_index * pitch
            if x - last_label_x >= 40:
                year, month_number = month.split("-")
                label = calendar.month_abbr[int(month_number)]
                parts.append(
                    f'<text x="{x}" y="91" font-family="{SANS}" font-size="10" '
                    f'fill="#8B949E">{escape(label)}</text>'
                )
                last_label_x = x
        previous_month = month

    for weekday, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        y = grid_y + weekday * pitch + 9.5
        parts.append(
            f'<text x="{grid_x - 8}" y="{y:.1f}" text-anchor="end" font-family="{SANS}" '
            f'font-size="9.5" fill="#8B949E">{label}</text>'
        )

    for week_index, week in enumerate(weeks):
        for day in week:
            x = grid_x + week_index * pitch
            y = grid_y + day["weekday"] * pitch
            level = _heat_level(day["count"], max_count)
            fill = HEAT_COLORS[level]
            stroke = (
                ' stroke="#21262D" stroke-width="0.6"' if level == 0 else ""
            )
            noun = "contribution" if day["count"] == 1 else "contributions"
            parts.append(
                f'<rect x="{x}" y="{y}" width="11" height="11" rx="2.5" fill="{fill}"{stroke}>'
                f'<title>{escape(day["date"])}: {day["count"]} {noun}</title></rect>'
            )

    # Legend: Less -> More.
    legend_y = 216
    less_x = width - 166
    cells_x = less_x + 32
    more_x = cells_x + 5 * pitch + 4
    parts.append(
        f'<text x="{less_x}" y="{legend_y}" font-family="{SANS}" font-size="10" '
        'fill="#8B949E">Less</text>'
    )
    for level, color in enumerate(HEAT_COLORS):
        parts.append(
            f'<rect x="{cells_x + level * pitch}" y="{legend_y - 10}" width="11" height="11" '
            f'rx="2.5" fill="{color}"/>'
        )
    parts.append(
        f'<text x="{more_x}" y="{legend_y}" font-family="{SANS}" font-size="10" '
        'fill="#8B949E">More</text>'
    )
    parts.append(
        f'<text x="32" y="{legend_y}" font-family="{MONO}" font-size="10" fill="#8B949E">'
        "UTC calendar days · GitHub GraphQL API</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare generated output with files on disk without writing",
    )
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print(
            "error: set GITHUB_TOKEN or GH_TOKEN "
            "(locally: GITHUB_TOKEN=$(gh auth token) python3 scripts/update_readme.py)",
            file=sys.stderr,
        )
        return 2

    try:
        data = collect(token)
        readme = README.read_text(encoding="utf-8")
        readme = _replace_section(
            readme, "REPOS", render_repos_section(data["repos"])
        )
        readme = _replace_section(
            readme, "ACTIVITY", render_activity_section(data["events"])
        )
        generated = {
            ASSETS / "stats-card.svg": render_stats_svg(
                data["profile"],
                data["contributions"],
                data["languages"],
                data["latest_release"],
            ),
            ASSETS / "contributions.svg": render_contributions_svg(data["contributions"]),
        }
    except Exception as exc:  # noqa: BLE001 - surface a clear failure for CI logs
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.check:
        stale: list[str] = []
        if README.read_text(encoding="utf-8") != readme:
            stale.append("README.md")
        for path, content in generated.items():
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(str(path.relative_to(ROOT)))
        if stale:
            print("stale: " + ", ".join(stale))
            return 1
        print("already up to date")
        return 0

    ASSETS.mkdir(parents=True, exist_ok=True)
    README.write_text(readme, encoding="utf-8")
    print("wrote README.md")
    for path, content in generated.items():
        path.write_text(content, encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
