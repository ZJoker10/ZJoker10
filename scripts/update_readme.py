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
import math
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from theme import (
    AMBER,
    BG_DEEP,
    BG_INSET,
    BG_PANEL,
    BORDER,
    CYAN,
    CYAN_DIM,
    DIM,
    FAINT,
    GREEN,
    GRID,
    LANG_COLORS,
    MONO,
    MUTED,
    PALETTE,
    REDUCED_MOTION_CSS,
    TEXT,
    mix,
    panel_background,
    shared_defs,
    svg_open,
)

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"

USERNAME = "ZJoker10"
API = "https://api.github.com"
EXCLUDED_REPOS = {"ZJoker10", "Test_Repo"}
MAX_RECENT_REPOS = 6
MAX_ACTIVITY_ITEMS = 5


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
        svg_open(width, height, f"GitHub stats for {escape(USERNAME)}"),
        "<style>",
        REDUCED_MOTION_CSS,
        "</style>",
        *shared_defs(width, height),
        *panel_background(width, height),
        f'<line x1="42" y1="24" x2="42" y2="66" stroke="{CYAN}" stroke-width="3" '
        'stroke-linecap="round"/>',
        f'<text x="56" y="47" font-family="{MONO}" font-size="22" font-weight="700" '
        f'fill="{TEXT}" letter-spacing="1.2">ZEYAD KANDIL</text>',
        f'<text x="56" y="65" font-family="{MONO}" font-size="10.5" fill="{MUTED}">'
        "AI &amp; Robotics Engineer · last 12 months of GitHub activity</text>",
    ]

    if latest_release:
        _, repo_name, tag = latest_release
        parts.append(
            f'<text x="{width - 30}" y="46" text-anchor="end" font-family="{MONO}" '
            f'font-size="10" font-weight="700" fill="{AMBER}" letter-spacing="0.8">'
            f"LATEST RELEASE · {escape(_truncate(tag, 28))}</text>"
        )
        parts.append(
            f'<text x="{width - 30}" y="64" text-anchor="end" font-family="{MONO}" '
            f'font-size="10" fill="{MUTED}">{escape(_truncate(repo_name, 30))}</text>'
        )
    else:
        parts.append(
            f'<text x="{width - 30}" y="46" text-anchor="end" font-family="{MONO}" '
            f'font-size="10" font-weight="700" fill="{MUTED}" letter-spacing="0.8">'
            "AUTO-REFRESHED</text>"
        )
        parts.append(
            f'<text x="{width - 30}" y="64" text-anchor="end" font-family="{MONO}" '
            f'font-size="10" fill="{MUTED}">via GitHub Actions</text>'
        )

    parts.append(
        f'<line x1="28" y1="84" x2="{width - 28}" y2="84" stroke="{GRID}" stroke-width="1"/>'
    )

    stats = [
        (_human_number(public_repos), "PUBLIC REPOS", CYAN),
        (_human_number(total), "CONTRIBUTIONS", AMBER),
        (_human_number(active_days), "ACTIVE DAYS", GREEN),
    ]
    for index, (value, label, color) in enumerate(stats):
        x = 42 + index * 138
        parts.append(
            f'<text x="{x}" y="142" font-family="{MONO}" font-size="32" font-weight="700" '
            f'fill="{color}">{escape(value)}</text>'
        )
        parts.append(
            f'<text x="{x}" y="163" font-family="{MONO}" font-size="9.5" font-weight="700" '
            f'fill="{MUTED}" letter-spacing="1">{escape(label)}</text>'
        )

    parts.append(
        f'<line x1="458" y1="100" x2="458" y2="224" stroke="{GRID}" stroke-width="1"/>'
    )
    parts.append(
        f'<text x="482" y="110" font-family="{MONO}" font-size="9.5" font-weight="700" '
        f'fill="{CYAN}" letter-spacing="1.2">TOP LANGUAGES · BY PROJECT</text>'
    )

    if ranked:
        for index, (language, project_count) in enumerate(ranked):
            share = project_count / project_total
            bar_width = max(3.0, (width - 30 - 482) * share)
            color = LANG_COLORS.get(language, PALETTE[index % len(PALETTE)])
            label_y = 132 + index * 24
            bar_y = label_y + 5
            parts.append(
                f'<text x="482" y="{label_y}" font-family="{MONO}" font-size="11" '
                f'fill="{TEXT}">{escape(_truncate(language, 22))}</text>'
            )
            noun = "repo" if project_count == 1 else "repos"
            parts.append(
                f'<text x="{width - 30}" y="{label_y}" text-anchor="end" font-family="{MONO}" '
                f'font-size="10" fill="{MUTED}">{project_count} {noun}</text>'
            )
            parts.append(
                f'<rect x="482" y="{bar_y}" width="{width - 30 - 482}" height="6" rx="3" '
                f'fill="{BG_DEEP}" stroke="{GRID}" stroke-width="0.8"/>'
            )
            parts.append(
                f'<rect x="482" y="{bar_y}" width="{bar_width:.1f}" height="6" rx="3" '
                f'fill="{color}"/>'
            )
    else:
        parts.append(
            f'<text x="482" y="138" font-family="{MONO}" font-size="11" fill="{MUTED}">'
            "No language data yet</text>"
        )

    parts.append(
        f'<text x="30" y="{height - 20}" font-family="{MONO}" font-size="9.5" '
        f'fill="{FAINT}">github.com/{escape(USERNAME)}</text>'
    )
    parts.append(
        f'<text x="{width - 30}" y="{height - 20}" text-anchor="end" font-family="{MONO}" '
        f'font-size="9.5" fill="{FAINT}">auto-generated from GitHub API</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_contributions_skyline_svg(contributions: dict) -> str:
    """Render the contribution calendar as an isometric 3D bar skyline."""
    width, height = 860, 480
    total = int(contributions["total"])
    weeks = contributions["weeks"]
    days = contributions["days"]
    active_days = sum(1 for day in days if day["count"] > 0)
    max_count = max((day["count"] for day in days), default=0)

    dx, dy = 11.8, 2.75
    ox, oy = 158.6, 286.0
    half_w, half_h = 5.4, 2.7
    max_bar = 46.0

    parts: list[str] = [
        svg_open(
            width,
            height,
            f"Isometric 3D skyline of {USERNAME}'s GitHub contributions over the last 12 months",
        ),
        "<style>",
        REDUCED_MOTION_CSS,
        "</style>",
        *shared_defs(width, height),
        "<defs>",
        f'  <clipPath id="skyClip"><rect x="28" y="82" width="804" height="372"/></clipPath>',
        '  <linearGradient id="sweepGrad" x1="0" y1="0" x2="1" y2="0">',
        f'    <stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>',
        f'    <stop offset="0.5" stop-color="{TEXT}" stop-opacity="0.20"/>',
        f'    <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>',
        "  </linearGradient>",
        "</defs>",
        *panel_background(width, height),
        f'<text x="32" y="34" font-family="{MONO}" font-size="9.5" fill="{CYAN}" '
        'letter-spacing="1.5">CONTRIBUTION SKYLINE · LAST 12 MONTHS</text>',
        f'<text x="828" y="34" text-anchor="end" font-family="{MONO}" font-size="9.5" '
        f'fill="{MUTED}">ISOMETRIC · UTC CALENDAR DAYS</text>',
        f'<text x="828" y="56" text-anchor="end" font-family="{MONO}" font-size="9" '
        f'fill="{FAINT}">bar height = contributions / day</text>',
        f'<text x="32" y="65" font-family="{MONO}" font-size="22" font-weight="700" '
        f'fill="{TEXT}">{_human_number(total)} contributions '
        f'<tspan font-size="12.5" font-weight="400" fill="{MUTED}">· '
        f"{_human_number(active_days)} active days</tspan></text>",
    ]

    # Month labels along the upper ridge of the isometric grid.
    previous_month = None
    last_label_x = -999
    for week_index, week in enumerate(weeks):
        if not week:
            continue
        month = week[0]["date"][:7]
        if not month:
            continue
        if month != previous_month:
            x = ox + week_index * dx
            if x - last_label_x >= 34:
                year, month_number = month.split("-")
                label = calendar.month_abbr[int(month_number)]
                y = oy + week_index * dy - max_bar - 12
                parts.append(
                    f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" '
                    f'font-family="{MONO}" font-size="8.5" fill="{MUTED}">{escape(label)}</text>'
                )
                last_label_x = x
        previous_month = month

    # Draw back-to-front so nearer bars occlude farther flat tiles.
    cells: list[tuple[int, int, int, int, int]] = []
    for week_index, week in enumerate(weeks):
        for day in week:
            count = int(day["count"])
            weekday = int(day["weekday"])
            cells.append((week_index + weekday, week_index, weekday, count, day.get("date", "")))
    cells.sort(key=lambda item: (item[0], item[1]))

    parts.append('<g clip-path="url(#skyClip)">')
    for _, week_index, weekday, count, date in cells:
        base_x = ox + (week_index - weekday) * dx
        base_y = oy + (week_index + weekday) * dy
        noun = "contribution" if count == 1 else "contributions"
        if count <= 0:
            points = (
                f"{base_x:.1f},{base_y - half_h:.1f} {base_x + half_w:.1f},{base_y:.1f} "
                f"{base_x:.1f},{base_y + half_h:.1f} {base_x - half_w:.1f},{base_y:.1f}"
            )
            parts.append(
                f'<g><title>{escape(date)}: 0 {noun}</title>'
                f'<polygon points="{points}" fill="{BG_INSET}" stroke="{GRID}" '
                'stroke-width="0.7"/></g>'
            )
            continue

        ratio = count / max_count if max_count > 0 else 1.0
        bar_h = 3.5 + ratio * max_bar
        color = mix(CYAN, AMBER, ratio)
        top_fill = mix(color, TEXT, 0.22)
        left_fill = mix(color, BG_DEEP, 0.34)
        right_fill = mix(color, BG_DEEP, 0.58)
        top = (
            f"{base_x:.1f},{base_y - bar_h - half_h:.1f} "
            f"{base_x + half_w:.1f},{base_y - bar_h:.1f} "
            f"{base_x:.1f},{base_y - bar_h + half_h:.1f} "
            f"{base_x - half_w:.1f},{base_y - bar_h:.1f}"
        )
        left = (
            f"{base_x - half_w:.1f},{base_y - bar_h:.1f} "
            f"{base_x:.1f},{base_y - bar_h + half_h:.1f} "
            f"{base_x:.1f},{base_y + half_h:.1f} "
            f"{base_x - half_w:.1f},{base_y:.1f}"
        )
        right = (
            f"{base_x:.1f},{base_y - bar_h + half_h:.1f} "
            f"{base_x + half_w:.1f},{base_y - bar_h:.1f} "
            f"{base_x + half_w:.1f},{base_y:.1f} "
            f"{base_x:.1f},{base_y + half_h:.1f}"
        )
        parts.append(
            f'<g><title>{escape(date)}: {count} {noun}</title>'
            f'<polygon points="{left}" fill="{left_fill}"/>'
            f'<polygon points="{right}" fill="{right_fill}"/>'
            f'<polygon points="{top}" fill="{top_fill}" stroke="{mix(color, TEXT, 0.35)}" '
            'stroke-width="0.4"/></g>'
        )
    parts.append("</g>")

    # Slow diagonal light sweep across the skyline (hidden for reduced motion).
    parts.extend(
        [
            '<g clip-path="url(#skyClip)">',
            '  <g class="motion-only" transform="skewX(-18)">',
            '    <rect x="-120" y="60" width="130" height="430" fill="url(#sweepGrad)">',
            '      <animateTransform attributeName="transform" type="translate" '
            'values="-260 0; 1180 0" dur="11s" repeatCount="indefinite"/>',
            "    </rect>",
            "  </g>",
            "</g>",
        ]
    )

    # Legend: flat tile plus cyan -> amber intensity ramp.
    legend_y = 466
    parts.append(
        f'<text x="32" y="{legend_y}" font-family="{MONO}" font-size="9.5" '
        f'fill="{FAINT}">UTC calendar days · GitHub GraphQL API</text>'
    )
    legend_x = width - 156
    parts.append(
        f'<text x="{legend_x}" y="{legend_y}" font-family="{MONO}" font-size="9.5" '
        f'fill="{MUTED}">0</text>'
    )
    for index in range(5):
        t = index / 4
        fill = BG_INSET if index == 0 else mix(CYAN, AMBER, t)
        x = legend_x + 14 + index * 17
        parts.append(
            f'<rect x="{x}" y="{legend_y - 9}" width="11" height="11" rx="2" '
            f'fill="{fill}" stroke="{GRID}" stroke-width="0.7"/>'
        )
    parts.append(
        f'<text x="{legend_x + 102}" y="{legend_y}" font-family="{MONO}" font-size="9.5" '
        f'fill="{MUTED}">{_human_number(max_count)}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_today_svg(contributions: dict) -> str:
    """Render a small daily Lissajous glyph derived from the last 7 day counts."""
    width, height = 860, 148
    days = contributions["days"]
    last_seven = days[-7:] if len(days) >= 7 else days
    counts = [int(day.get("count", 0)) for day in last_seven]
    total_seven = sum(counts)
    peak = max(counts, default=0)
    active = sum(1 for count in counts if count > 0)
    weighted = sum((index + 1) * count for index, count in enumerate(counts))
    frame_date = (last_seven[-1].get("date") if last_seven else "") or "unknown"

    # Deterministic Lissajous parameters derived only from the 7-day counts.
    if total_seven <= 0:
        freq_x, freq_y, phase_deg = 2, 3, 90
    else:
        freq_x = 2 + active % 3
        freq_y = 3 + (peak + total_seven) % 3
        phase_deg = (total_seven * 11 + weighted) % 360
    duration_s = 5.0 + (total_seven % 5)
    phase = math.radians(phase_deg)

    center_x, center_y = 101.0, 84.0
    radius_x, radius_y = 54.0, 31.0
    samples = 180
    points: list[tuple[float, float]] = []
    for index in range(samples + 1):
        t = 2.0 * math.pi * index / samples
        x = center_x + radius_x * math.sin(freq_x * t + phase)
        y = center_y + radius_y * math.sin(freq_y * t)
        points.append((x, y))
    path_d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in points)
    start_x, start_y = points[0]

    parts: list[str] = [
        svg_open(
            width,
            height,
            f"Today's Lissajous glyph for {escape(frame_date)}, derived from the last 7 days of GitHub contributions",
        ),
        "<style>",
        REDUCED_MOTION_CSS,
        ".reduced-static { display: none; }",
        "</style>",
        *shared_defs(width, height),
        *panel_background(width, height),
        f'<text x="26" y="29" font-family="{MONO}" font-size="9.5" fill="{CYAN}" '
        'letter-spacing="1.4">TODAY · LISSAJOUS FROM LAST 7 DAYS</text>',
        f'<text x="828" y="29" text-anchor="end" font-family="{MONO}" font-size="10.5" '
        f'fill="{AMBER}">frame {escape(frame_date)}</text>',
        # Oscilloscope glyph box.
        f'<rect x="26" y="42" width="150" height="82" rx="8" fill="{BG_INSET}" '
        f'stroke="{GRID}" stroke-width="1"/>',
        f'<rect x="26" y="42" width="150" height="82" rx="8" fill="url(#grid)" opacity="0.25"/>',
        f'<line x1="{center_x}" y1="46" x2="{center_x}" y2="120" stroke="{GRID}" stroke-width="0.8"/>',
        f'<line x1="30" y1="{center_y}" x2="172" y2="{center_y}" stroke="{GRID}" stroke-width="0.8"/>',
        f'<path d="{path_d}" fill="none" stroke="{CYAN}" stroke-width="1.2" opacity="0.35" '
        'filter="url(#glow)" transform="translate(0 0)"/>',
        f'<path d="{path_d}" fill="none" stroke="{CYAN}" stroke-width="1.1"/>',
        f'<circle class="motion-only" r="3" fill="{AMBER}" filter="url(#glow)">'
        f'<animateMotion path="{path_d}" dur="{duration_s:.1f}s" repeatCount="indefinite"/>'
        "</circle>",
        f'<circle class="reduced-static" cx="{start_x:.2f}" cy="{start_y:.2f}" r="3" '
        f'fill="{AMBER}"/>',
        # Seven-day mini bars.
        f'<text x="194" y="56" font-family="{MONO}" font-size="8.5" fill="{CYAN}" '
        'letter-spacing="1.1">7-DAY COUNTS</text>',
        f'<line x1="194" y1="106" x2="300" y2="106" stroke="{GRID}" stroke-width="1"/>',
    ]
    bar_max_height = 32.0
    weekday_labels = ["S", "M", "T", "W", "T", "F", "S"]
    for index, day in enumerate(last_seven):
        count = int(day.get("count", 0))
        x = 194 + index * 15
        if count <= 0:
            bar_height = 1.5
            fill = DIM
        else:
            bar_height = 4.0 + (count / peak) * bar_max_height if peak > 0 else 4.0
            fill = mix(CYAN, AMBER, count / peak if peak > 0 else 1.0)
        y = 106 - bar_height
        weekday = int(day.get("weekday", 0)) % 7
        parts.append(
            f'<rect x="{x}" y="{y:.1f}" width="9" height="{bar_height:.1f}" rx="1.5" '
            f'fill="{fill}"><title>{escape(str(day.get("date", "")))}: {count} '
            f'{"contribution" if count == 1 else "contributions"}</title></rect>'
        )
        parts.append(
            f'<text x="{x + 4.5:.1f}" y="117" text-anchor="middle" font-family="{MONO}" '
            f'font-size="7.5" fill="{FAINT}">{weekday_labels[weekday]}</text>'
        )

    # Readout columns.
    parts.extend(
        [
            f'<text x="334" y="56" font-family="{MONO}" font-size="8.5" fill="{CYAN}" '
            'letter-spacing="1.1">7-DAY COMMITS</text>',
            f'<text x="334" y="88" font-family="{MONO}" font-size="27" font-weight="700" '
            f'fill="{CYAN}">{total_seven}</text>',
            f'<text x="334" y="106" font-family="{MONO}" font-size="8.5" fill="{MUTED}">'
            f"peak {peak}/day · {active}/7 active days</text>",
            f'<text x="514" y="56" font-family="{MONO}" font-size="8.5" fill="{CYAN}" '
            'letter-spacing="1.1">LISSAJOUS PARAMS</text>',
            f'<text x="514" y="82" font-family="{MONO}" font-size="11.5" fill="{TEXT}">'
            f"ax {freq_x} · by {freq_y} · phase {phase_deg}°</text>",
            f'<text x="514" y="100" font-family="{MONO}" font-size="8.5" fill="{MUTED}">'
            f"cycle {duration_s:.1f}s · derived from real counts</text>",
            f'<line x1="26" y1="132" x2="828" y2="132" stroke="{GRID}" stroke-width="1"/>',
            f'<text x="26" y="142" font-family="{MONO}" font-size="8.5" fill="{FAINT}">'
            "seed = last 7 days of contribution counts</text>",
            f'<text x="828" y="142" text-anchor="end" font-family="{MONO}" font-size="8.5" '
            f'fill="{FAINT}">today.svg · auto-generated from GitHub API</text>',
            "</svg>",
        ]
    )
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
            ASSETS / "contributions-skyline.svg": render_contributions_skyline_svg(
                data["contributions"]
            ),
            ASSETS / "today.svg": render_today_svg(data["contributions"]),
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
