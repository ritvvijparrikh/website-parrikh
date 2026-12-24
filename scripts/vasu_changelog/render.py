#!/usr/bin/env python3
"""Validate state.json, render individual Vasu release blog posts in
content/projects/vasu/blogs/, build data/vasu-changelog.json (HEY-style weekly
calendar from Nov 5, 2026 onward), and write static/projects/vasu/changelog/changelog.json.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import html
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
WEBSITE_ROOT = SCRIPT_DIR.parent.parent
DEFAULT_STATE_PATH = SCRIPT_DIR / "state.json"
DEFAULT_BLOGS_DIR = WEBSITE_ROOT / "content/projects/vasu/changelog"
DEFAULT_CALENDAR_JSON_PATH = WEBSITE_ROOT / "data/vasu-changelog.json"
DEFAULT_JSON_FEED_PATH = WEBSITE_ROOT / "static/projects/vasu/changelog/changelog.json"

FORBIDDEN_EM_DASHES = ("\u2014", "&mdash;", "&#8212;", "&#x2014;")
ANTI_RE_ENFORCE_SINCE = date(2026, 12, 24)
FORBIDDEN_LEAK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "repository name",
        re.compile(
            r"\b(VideoEditorOnRust|ProducerOnRust|AnchorOnRust|RustOnRails|"
            r"LaunchpadOnRust|MotionGraphicsOnJS|website-parrikh|cerebro)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "language or build toolchain",
        re.compile(
            r"\b(Rust|Cargo|nextest|Python|SwiftUI|Swift|TypeScript|JavaScript|"
            r"Node\.js|UniFFI|rust-cache|cargo-lock)\b|\[profile\.dev\]|target/debug",
            re.IGNORECASE,
        ),
    ),
    (
        "specific AI/model vendor name",
        re.compile(
            r"\b(Gemini|Claude|GPT-?\d[\w.-]*|Whisper|Fish\s*Audio|ElevenLabs|"
            r"HeyGen|s3-pro|Opus|Sonnet|Haiku|Codex|DeepSeek|Llama|Qwen)\b",
            re.IGNORECASE,
        ),
    ),
)
MAX_COMBINED_CHARS = 280
MAX_WINDOW_DAYS = 7
SINCE_DATE = date(2026, 11, 5)

MONTH_ABBR = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
DOW_SHORT = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def parse_iso_date(val: str) -> date:
    return datetime.strptime(val, "%Y-%m-%d").date()


def fmt_human_date(d: date) -> str:
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def fmt_date_range(start_str: str, end_str: str) -> str:
    s = parse_iso_date(start_str)
    e = parse_iso_date(end_str)
    if s == e:
        return f'<time datetime="{start_str}">{fmt_human_date(s)}</time>'
    return (
        f'<time datetime="{start_str}">{fmt_human_date(s)}</time> to '
        f'<time datetime="{end_str}">{fmt_human_date(e)}</time>'
    )


def all_release_commits(rel: dict[str, Any]) -> list[dict[str, Any]]:
    if rel.get("items"):
        out: list[dict[str, Any]] = []
        for item in rel["items"]:
            out.extend(item.get("commits", []))
        return out
    return list(rel.get("commits", []))


def check_forbidden_leaks(text: str) -> list[str]:
    hits: list[str] = []
    for label, pattern in FORBIDDEN_LEAK_PATTERNS:
        m = pattern.search(text)
        if m:
            hits.append(f"{label} ({m.group(0)!r})")
    return hits


def validate_state(state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    releases = state.get("releases", [])
    seen_ids: set[str] = set()

    for idx, rel in enumerate(releases):
        rid = rel.get("id") or f"release[{idx}]"
        if rid in seen_ids:
            errors.append(f"{rid}: duplicate release id")
        seen_ids.add(rid)

        title = (rel.get("title") or "").strip()
        desc = (rel.get("description") or "").strip()
        words = title.split()
        if not (1 <= len(words) <= 5):
            errors.append(f"{rid}: title must be 1-5 words (got {len(words)}: {title!r})")

        combined_len = len(title) + len(desc)
        if combined_len > MAX_COMBINED_CHARS:
            errors.append(
                f"{rid}: len(title) + len(description) = {combined_len} > {MAX_COMBINED_CHARS}"
            )
        if not desc:
            errors.append(f"{rid}: description is empty")

        for bad in FORBIDDEN_EM_DASHES:
            if bad in title or bad in desc:
                errors.append(f"{rid}: contains forbidden em-dash ({bad})")

        enforce_anti_re = False
        try:
            s = parse_iso_date(rel["start_date"])
            e = parse_iso_date(rel["end_date"])
            enforce_anti_re = s >= ANTI_RE_ENFORCE_SINCE
            if e < s:
                errors.append(f"{rid}: end_date ({e}) < start_date ({s})")
            elif (e - s).days > MAX_WINDOW_DAYS:
                errors.append(
                    f"{rid}: date span {(e - s).days} days exceeds {MAX_WINDOW_DAYS}-day limit"
                )
        except Exception as exc:
            errors.append(f"{rid}: invalid start_date/end_date ({exc})")

        if enforce_anti_re:
            for hit in check_forbidden_leaks(f"{title} {desc}"):
                errors.append(f"{rid}: leaks {hit} in title/description")

        items = rel.get("items")
        if items is not None:
            if not isinstance(items, list) or not items:
                errors.append(f"{rid}: items must be a non-empty list")
            else:
                for i_idx, item in enumerate(items):
                    summary = (item.get("summary") or "").strip()
                    s_words = summary.split()
                    if not (5 <= len(s_words) <= 20):
                        errors.append(
                            f"{rid}.items[{i_idx}]: summary must be 5-20 words "
                            f"(got {len(s_words)}: {summary!r})"
                        )
                    for bad in FORBIDDEN_EM_DASHES:
                        if bad in summary:
                            errors.append(
                                f"{rid}.items[{i_idx}]: summary contains forbidden em-dash ({bad})"
                            )
                    if enforce_anti_re:
                        for hit in check_forbidden_leaks(summary):
                            errors.append(f"{rid}.items[{i_idx}]: summary leaks {hit}")
                    item_commits = item.get("commits", [])
                    if not item_commits:
                        errors.append(f"{rid}.items[{i_idx}]: must contain at least one commit")
                    for c in item_commits:
                        for key in ("repo", "sha", "short_sha", "url"):
                            if not c.get(key):
                                errors.append(f"{rid}.items[{i_idx}]: commit missing {key}")
        else:
            commits = rel.get("commits", [])
            if not commits:
                errors.append(f"{rid}: must contain at least one commit")
            for c in commits:
                for key in ("repo", "sha", "short_sha", "url"):
                    if not c.get(key):
                        errors.append(f"{rid}: commit missing {key}")

    return errors


def render_commit_links(commits: list[dict[str, Any]]) -> str:
    links: list[str] = []
    for c in commits:
        url = html.escape(c["url"])
        short_sha = html.escape(c["short_sha"])
        repo = html.escape(c["repo"])
        links.append(
            f'<a href="{url}" target="_blank" rel="noopener" '
            f'data-repo="{repo}" title="{repo}@{short_sha}" '
            f'style="color: inherit;">{short_sha}</a>'
        )
    return ", ".join(links)


def write_release_blog_posts(blogs_dir: Path, releases: list[dict[str, Any]]) -> None:
    blogs_dir.mkdir(parents=True, exist_ok=True)
    for rel in releases:
        rid = rel["id"]
        title = rel["title"].strip()
        desc = rel["description"].strip()
        safe_title = title.replace('"', "'")
        safe_desc = desc.replace('"', "'")
        date_range = fmt_date_range(rel["start_date"], rel["end_date"])

        body_lines = [
            f'<p style="color:gray">{date_range}</p>',
            f"<p>{html.escape(desc)}</p>",
        ]
        if rel.get("items"):
            body_lines.append("<ul>")
            for item in rel["items"]:
                summary = html.escape(item["summary"].strip())
                clinks = render_commit_links(item.get("commits", []))
                body_lines.append(
                    f'  <li>{summary} <span style="font-size: 10px; color: gray;">({clinks})</span></li>'
                )
            body_lines.append("</ul>")
        else:
            clinks = render_commit_links(rel.get("commits", []))
            body_lines.append(
                f'<p class="changelog-commits" style="font-size: 10px; color: gray;">{clinks}</p>'
            )

        post_html = (
            "---\n"
            f'title: "{safe_title}"\n'
            f'date: {rel["end_date"]}\n'
            f'lastmod: {rel["end_date"]}\n'
            'schema_type: "BlogPosting"\n'
            f'description: "{safe_desc}"\n'
            "collapsible: false\n"
            'doc_id: "vasu-blog-post"\n'
            'vasu_entry_type: "release"\n'
            "breadcrumbs:\n"
            '  - title: "Projects"\n'
            '    url: "/ritvvij-parrikh/projects/"\n'
            '  - title: "Vasu"\n'
            '    url: "/projects/vasu/"\n'
            '  - title: "Changelog"\n'
            '    url: "/projects/vasu/changelog/"\n'
            "---\n"
            + "\n".join(body_lines)
            + "\n"
        )
        (blogs_dir / f"release-{rid}.html").write_text(post_html, encoding="utf-8")


def parse_frontmatter(raw: str) -> dict[str, str]:
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", raw, re.S)
    if not m:
        return {}
    fm: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if not line or line.startswith(" ") or line.startswith("-") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] in ('"', "'") and v[-1] == v[0]:
            v = v[1:-1]
        fm[k.strip()] = v
    return fm


def format_week_label(start: date, end: date) -> str:
    if start.year == end.year and start.month == end.month:
        return f"{start.strftime('%b %-d')} to {end.strftime('%-d, %Y')}"
    if start.year == end.year:
        return f"{start.strftime('%b %-d')} to {end.strftime('%b %-d, %Y')}"
    return f"{start.strftime('%b %-d, %Y')} to {end.strftime('%b %-d, %Y')}"


def write_vasu_calendar_json(
    out_path: Path, blogs_dir: Path, state: dict[str, Any]
) -> None:
    releases = state.get("releases", [])
    total_commits = sum(len(all_release_commits(r)) for r in releases)
    repos_touched = sorted({c["repo"] for r in releases for c in all_release_commits(r)})

    by_day: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    total_entries = 0
    latest_date_obj = SINCE_DATE

    for p in sorted(blogs_dir.glob("*.html")):
        if p.name == "_index.html":
            continue
        fm = parse_frontmatter(p.read_text(encoding="utf-8", errors="ignore"))
        d_str = (fm.get("date") or "")[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d_str):
            continue
        d_obj = parse_iso_date(d_str)
        if d_obj < SINCE_DATE:
            continue
        if d_obj > latest_date_obj:
            latest_date_obj = d_obj

        entry_type = fm.get("vasu_entry_type", "milestone")
        cat = "milestone" if entry_type == "release" else "essay"
        slug = p.stem
        by_day[d_str].append(
            {
                "date": d_str,
                "cat": cat,
                "title": fm.get("title") or slug,
                "url": f"/projects/vasu/changelog/{slug}/",
            }
        )
        total_entries += 1

    latest_date_str = latest_date_obj.isoformat()
    today_obj = date.today()
    today_str = today_obj.isoformat()
    top_date_obj = max(latest_date_obj, today_obj)
    cur_mon = top_date_obj - dt.timedelta(days=top_date_obj.weekday())
    end_mon = SINCE_DATE - dt.timedelta(days=SINCE_DATE.weekday())

    weeks_out: list[dict[str, Any]] = []
    first_week = True
    while cur_mon >= end_mon:
        sunday = cur_mon + dt.timedelta(days=6)
        iso_y, iso_w, _ = cur_mon.isocalendar()
        wk_id = f"{iso_y}-W{iso_w:02d}"
        thursday = cur_mon + dt.timedelta(days=3)
        month_vert = f"{MONTH_ABBR[thursday.month - 1]} {thursday.year}"

        columns = []
        wk_entries = 0
        for offset in range(7):
            cur = cur_mon + dt.timedelta(days=offset)
            iso = cur.isoformat()
            day_items = by_day.get(iso, [])
            wk_entries += len(day_items)
            columns.append(
                {
                    "iso": iso,
                    "dow": DOW_SHORT[offset],
                    "dom": cur.day,
                    "is_latest": iso == today_str,
                    "is_quiet": len(day_items) == 0,
                    "items": day_items,
                }
            )

        weeks_out.append(
            {
                "id": wk_id,
                "label": format_week_label(cur_mon, sunday),
                "start": cur_mon.isoformat(),
                "end": sunday.isoformat(),
                "is_current": first_week,
                "month_vert": month_vert,
                "entry_count": wk_entries,
                "columns": columns,
            }
        )
        first_week = False
        cur_mon -= dt.timedelta(days=7)

    payload = {
        "since": SINCE_DATE.isoformat(),
        "since_human": fmt_human_date(SINCE_DATE),
        "latest_date": latest_date_str,
        "total_releases": len(releases),
        "total_commits": total_commits,
        "repo_count": len(repos_touched),
        "total_entries": total_entries,
        "weeks": weeks_out,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_json_feed(feed_path: Path, state: dict[str, Any], latest_date: str) -> None:
    releases = sorted(
        state.get("releases", []),
        key=lambda r: (r["end_date"], r["start_date"], r["id"]),
        reverse=True,
    )
    payload = {
        "schema_version": state.get("schema_version", 1),
        "product": "Vasu",
        "url": "https://parrikh.com/projects/vasu/changelog/",
        "since": state.get("since", "2026-11-05"),
        "latest_date": latest_date,
        "total_releases": len(releases),
        "total_commits": sum(len(all_release_commits(r)) for r in releases),
        "releases": [
            {
                "id": r["id"],
                "title": r["title"],
                "description": r["description"],
                "start_date": r["start_date"],
                "end_date": r["end_date"],
                "url": f"https://parrikh.com/projects/vasu/changelog/release-{r['id']}/",
                "items": r.get("items", []),
                "commits": all_release_commits(r),
            }
            for r in releases
        ],
    }
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    feed_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate state.json and render Vasu blog posts + calendar.")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE_PATH)
    parser.add_argument("--blogs-dir", type=Path, default=DEFAULT_BLOGS_DIR)
    parser.add_argument("--calendar-json", type=Path, default=DEFAULT_CALENDAR_JSON_PATH)
    parser.add_argument("--json-feed", type=Path, default=DEFAULT_JSON_FEED_PATH)
    args = parser.parse_args()

    state = json.loads(args.state.read_text(encoding="utf-8"))
    errors = validate_state(state)
    if errors:
        print("Validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    releases = state.get("releases", [])
    latest_date = max((r["end_date"] for r in releases), default=date.today().isoformat())

    write_release_blog_posts(args.blogs_dir, releases)
    write_vasu_calendar_json(args.calendar_json, args.blogs_dir, state)
    write_json_feed(args.json_feed, state, latest_date)

    print(
        f"Rendered {len(releases)} release posts in {args.blogs_dir}, "
        f"calendar in {args.calendar_json}, and feed in {args.json_feed}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
