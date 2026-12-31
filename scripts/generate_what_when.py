#!/usr/bin/env python3
"""
Build website-parrikh/data/what-when.json for the HEY-style weekly Changelog
from all public dated content across website-parrikh (essays, projects,
Vasu changelog milestones, and Vasu daily builds), including verified rolling
cadence, streak, and multi-year consistency metrics for both humans and AI agents.

Usage:
  python3 scripts/generate_what_when.py         # Rebuild using cached LLM weekly summaries
  python3 scripts/generate_what_when.py --llm   # Also synthesize new/changed weeks via LLM API
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
DATA_DIR = ROOT / "data"
VASU_STATE_JSON = ROOT / "scripts" / "vasu_changelog" / "state.json"
SUMMARIES_PATH = DATA_DIR / "what-when-summaries.json"
OUT_PATH = DATA_DIR / "what-when.json"

MONTH_MAP = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

MONTH_NAMES_UPPER = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

DOW_SHORT = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

CAT_LABELS = {
    "project": "Project",
    "milestone": "Code",
    "build": "Vasu Daily Build",
    "essay": "Media",
}

CUSTOM_DAY_LABELS: dict[str, str] = {
    "2026-09-30": "🫡 End of Era",
    "2026-10-09": "📍 Gujarat",
    "2026-10-10": "📍 Gujarat",
    "2026-10-11": "📍 Gujarat",
    "2026-10-12": "📍 Gujarat",
    "2026-10-13": "📍 Gujarat",
    "2026-11-05": "🚩 So it begins",
    "2026-11-27": "📍 Bengaluru",
    "2026-11-28": "📍 Bengaluru",
    "2026-11-29": "📍 Bengaluru",
    "2026-11-30": "📍 Chennai",
    "2026-12-18": "📍 Gujarat",
    "2026-12-19": "📍 Gujarat",
    "2026-12-20": "📍 Gujarat",
}

DATE_ONLY_HEADING_RE = re.compile(
    r"^(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}$",
    re.IGNORECASE,
)


GITHUB_USERNAME = "ritvvijparrikh"


def fetch_github_commit_dates(username: str, years: list[int]) -> set[str]:
    """Fetch public GitHub contribution dates (data-level > 0) for each year."""
    active_dates: set[str] = set()
    for yr in sorted(set(years)):
        url = f"https://github.com/users/{username}/contributions?from={yr}-01-01&to={yr}-12-31"
        req = urllib.request.Request(url, headers={"User-Agent": "website-parrikh-changelog/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                html_body = resp.read().decode("utf-8", errors="ignore")
            for d_str, lvl in re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d+)"', html_body):
                if int(lvl) > 0:
                    active_dates.add(d_str)
        except Exception as exc:
            print(f"[warn] GitHub contributions fetch failed for {yr}: {exc}", file=sys.stderr)
    return active_dates


def sanitize_text(text: str) -> str:
    """Normalize entities and enforce constitution rules (zero em-dashes)."""
    if not text:
        return ""
    s = html.unescape(text)
    s = s.replace('\\"', '"').replace("\\'", "'")
    s = re.sub(r"\\+$", "", s)
    s = s.replace("\u2014", ", ").replace("\u2013", ": ")
    s = re.sub(r"\s+([,.;:])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", raw, re.S)
    if not m:
        return {}, raw
    fm_block, body = m.group(1), m.group(2)
    fm: dict[str, str] = {}
    for line in fm_block.splitlines():
        if not line or line.startswith(" ") or line.startswith("-") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
            val = val[1:-1]
        elif len(val) >= 2 and val[0] == "'" and val[-1] == "'":
            val = val[1:-1]
        elif val.startswith('"') and not val.endswith('"'):
            val = val[1:]
        elif val.startswith("'") and not val.endswith("'"):
            val = val[1:]
        fm[key] = sanitize_text(val)
    return fm, body


def strip_html(fragment: str) -> str:
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment, flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return sanitize_text(cleaned)


def extract_page_events() -> list[dict]:
    events: list[dict] = []
    for path in sorted(CONTENT_DIR.rglob("*.html")):
        rel = str(path.relative_to(CONTENT_DIR)).replace("\\", "/")
        if rel == "ritvvij-parrikh/what-when.html" or rel.startswith("ritvvij-parrikh/changelog"):
            continue
        raw = path.read_text(encoding="utf-8", errors="ignore")
        fm, _ = parse_frontmatter(raw)
        if not fm or fm.get("noindex", "").lower() == "true":
            continue

        date_raw = fm.get("date", "")
        if not date_raw or len(date_raw) < 10 or not re.match(r"^\d{4}-\d{2}-\d{2}", date_raw):
            continue
        date_str = date_raw[:10]

        url = fm.get("url")
        if not url:
            url = "/" + rel[: -len("_index.html")] if rel.endswith("/_index.html") else "/" + rel[: -len(".html")] + "/"

        title = fm.get("title") or fm.get("heading") or rel
        if title.count('"') % 2 == 1:
            title = title.replace('"', "")
        if title.endswith("'Left, Right & Centre"):
            title = title + "'"
        if title.endswith("'Media Flywheels"):
            title = title + "'"

        if rel.startswith("projects/"):
            continue
        elif "algorithmic-flywheels/" in rel:
            cat, series = "essay", "Algorithmic Flywheels"
        elif "techno-nomics/" in rel:
            cat, series = "essay", "Techno-nomics"
        elif "dhandho-maxers/" in rel:
            cat, series = "essay", "Dhandho Maxers"
        elif "neimanlabs/" in rel:
            cat, series = "essay", "Nieman Lab"
        elif "times-internet/" in rel:
            cat, series = "essay", "Times Internet"
        else:
            cat, series = "essay", "Journal"

        events.append({"date": date_str, "cat": cat, "cat_label": CAT_LABELS[cat], "series": series, "title": sanitize_text(title), "url": url})
    return events


def extract_vasu_changelog_events() -> list[dict]:
    blogs_dir = CONTENT_DIR / "projects" / "vasu" / "changelog"
    if not blogs_dir.exists():
        return []
    events: list[dict] = []
    for path in sorted(blogs_dir.glob("*.html")):
        if path.name == "_index.html":
            continue
        fm, _ = parse_frontmatter(path.read_text(encoding="utf-8", errors="ignore"))
        date_raw = fm.get("date", "")
        if not date_raw or len(date_raw) < 10 or not re.match(r"^\d{4}-\d{2}-\d{2}", date_raw):
            continue
        date_str = date_raw[:10]
        if date_str == "2026-11-05":
            continue
        title = fm.get("title") or path.stem
        events.append(
            {
                "date": date_str,
                "cat": "milestone",
                "cat_label": CAT_LABELS["milestone"],
                "series": "Vasu Changelog",
                "title": sanitize_text(title),
                "url": f"/projects/vasu/changelog/{path.stem}/",
            }
        )
    return events


def extract_chanakya_changelog_events() -> list[dict]:
    blogs_dir = CONTENT_DIR / "projects" / "starkodds" / "chanakya" / "changelog"
    if not blogs_dir.exists():
        return []
    events: list[dict] = []
    for path in sorted(blogs_dir.glob("*.html")):
        if path.name == "_index.html":
            continue
        fm, _ = parse_frontmatter(path.read_text(encoding="utf-8", errors="ignore"))
        date_raw = fm.get("date", "")
        if not date_raw or len(date_raw) < 10 or not re.match(r"^\d{4}-\d{2}-\d{2}", date_raw):
            continue
        date_str = date_raw[:10]
        title = fm.get("title") or path.stem
        events.append(
            {
                "date": date_str,
                "cat": "milestone",
                "cat_label": CAT_LABELS["milestone"],
                "series": "Chanakya Changelog",
                "title": sanitize_text(title),
                "url": f"/projects/starkodds/chanakya/changelog/{path.stem}/",
            }
        )
    return events


def extract_llama_drama_changelog_events() -> list[dict]:
    blogs_dir = CONTENT_DIR / "projects" / "llama-drama" / "changelog"
    if not blogs_dir.exists():
        return []
    events: list[dict] = []
    for path in sorted(blogs_dir.glob("*.html")):
        if path.name == "_index.html":
            continue
        fm, _ = parse_frontmatter(path.read_text(encoding="utf-8", errors="ignore"))
        date_raw = fm.get("date", "")
        if not date_raw or len(date_raw) < 10 or not re.match(r"^\d{4}-\d{2}-\d{2}", date_raw):
            continue
        date_str = date_raw[:10]
        title = fm.get("title") or path.stem
        events.append(
            {
                "date": date_str,
                "cat": "milestone",
                "cat_label": CAT_LABELS["milestone"],
                "series": "Llama Drama Changelog",
                "title": sanitize_text(title),
                "url": f"/projects/llama-drama/changelog/{path.stem}/",
            }
        )
    return events


def extract_vasu_release_events() -> list[dict]:
    """Read logical Vasu product releases from scripts/vasu_changelog/state.json."""
    if not VASU_STATE_JSON.exists():
        return []
    data = json.loads(VASU_STATE_JSON.read_text(encoding="utf-8"))
    events: list[dict] = []
    for rel in data.get("releases", []):
        date_str = rel.get("end_date") or rel.get("start_date") or ""
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            continue
        title = sanitize_text(rel.get("title", ""))
        rid = rel.get("id", "")
        if title and rid:
            events.append(
                {
                    "date": date_str,
                    "cat": "milestone",
                    "cat_label": CAT_LABELS["milestone"],
                    "series": "Vasu Changelog",
                    "title": title,
                    "url": f"/projects/vasu/changelog/#release-{rid}",
                }
            )
    return events


def fingerprint(items: list[dict]) -> str:
    payload = json.dumps(
        [(it["date"], it["cat"], it["series"], it["title"]) for it in items],
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def iso_week_bounds(iso_year: int, iso_week: int) -> tuple[dt.date, dt.date]:
    monday = dt.date.fromisocalendar(iso_year, iso_week, 1)
    return monday, monday + dt.timedelta(days=6)


def format_week_label(start: dt.date, end: dt.date) -> str:
    if start.year == end.year and start.month == end.month:
        return f"{start.strftime('%b %-d')} to {end.strftime('%-d, %Y')}"
    if start.year == end.year:
        return f"{start.strftime('%b %-d')} to {end.strftime('%b %-d, %Y')}"
    return f"{start.strftime('%b %-d, %Y')} to {end.strftime('%b %-d, %Y')}"


def day_label_for_items(items: list[dict]) -> str:
    for it in items:
        if it["cat"] == "project":
            if it["series"] == "Vasu's Motion Graphics":
                return "Motion Graphics Launch"
            return f"{it['series']} Launch"
    for it in items:
        if it["cat"] == "milestone":
            low = it["title"].lower()
            if "30 days" in low:
                return "30 Days of Vasu"
            if "packaged both" in low:
                return "Full Video"
            if "publish-ready" in low:
                return "Vasu Packaging"
            if "deep research" in low:
                return "Cerebro POC"
            if "charting" in low or "motion graphics" in low:
                return "Motion Graphics POC"
    for it in items:
        if it["series"] == "Nieman Lab":
            return "Nieman Lab"
    return ""


def compute_cadence(raw_events: list[dict], by_day: dict[str, list[dict]], by_week: dict[str, list[dict]]) -> dict:
    sorted_dates = [dt.date.fromisoformat(d) for d in sorted(by_day.keys())]
    if not sorted_dates:
        return {}

    first_d = sorted_dates[0]
    latest_d = sorted_dates[-1]
    active_date_set = set(sorted_dates)

    # Current consecutive daily streak ending at latest_d
    cur_daily = 0
    cursor = latest_d
    while cursor in active_date_set:
        cur_daily += 1
        cursor -= dt.timedelta(days=1)

    # Longest consecutive daily streak ever
    longest_daily = 0
    longest_start = first_d
    longest_end = first_d
    run_len = 0
    run_start = sorted_dates[0]
    prev_d: dt.date | None = None
    for d in sorted_dates:
        if prev_d is not None and (d - prev_d).days == 1:
            run_len += 1
        else:
            run_len = 1
            run_start = d
        if run_len >= longest_daily:
            longest_daily = run_len
            longest_start = run_start
            longest_end = d
        prev_d = d

    # Current consecutive weekly streak ending at latest week
    active_mondays = {
        dt.date.fromisocalendar(int(wk.split("-W")[0]), int(wk.split("-W")[1]), 1)
        for wk in by_week.keys()
    }
    latest_iso = latest_d.isocalendar()
    cur_week_monday = dt.date.fromisocalendar(latest_iso[0], latest_iso[1], 1)
    cur_weekly = 0
    w_cursor = cur_week_monday
    while w_cursor in active_mondays:
        cur_weekly += 1
        w_cursor -= dt.timedelta(days=7)

    # Rolling window stats anchored at latest_d (inclusive of latest_d)
    def window_stats(days_span: int) -> dict:
        cutoff = latest_d - dt.timedelta(days=days_span - 1)
        win_events = [e for e in raw_events if dt.date.fromisoformat(e["date"]) >= cutoff]
        win_days = len({e["date"] for e in win_events})
        win_projects = sorted({e["series"] for e in win_events if e["cat"] == "project"})
        return {
            "window_days": days_span,
            "active_days": win_days,
            "entries": len(win_events),
            "projects_launched": win_projects,
        }

    # Yearly breakdown
    by_year_events: dict[int, list[dict]] = collections.defaultdict(list)
    for ev in raw_events:
        by_year_events[int(ev["date"][:4])].append(ev)

    yearly_rows = []
    for yr in sorted(by_year_events.keys(), reverse=True):
        evs = by_year_events[yr]
        yr_days = len({e["date"] for e in evs})
        yr_weeks = len({
            f"{dt.date.fromisoformat(e['date']).isocalendar()[0]}-W{dt.date.fromisoformat(e['date']).isocalendar()[1]:02d}"
            for e in evs
        })
        yr_cats = collections.Counter(e["cat"] for e in evs)
        yr_dates = sorted({e["date"] for e in evs})
        yearly_rows.append(
            {
                "year": yr,
                "first_date": yr_dates[0],
                "last_date": yr_dates[-1],
                "entries": len(evs),
                "active_days": yr_days,
                "active_weeks": yr_weeks,
                "projects": yr_cats["project"],
                "milestones": yr_cats["milestone"],
                "builds": yr_cats["build"],
                "essays": yr_cats["essay"],
            }
        )

    cat_totals = collections.Counter(e["cat"] for e in raw_events)
    months_active = len({d.strftime("%Y-%m") for d in sorted_dates})
    w7 = window_stats(7)
    w30 = window_stats(30)
    w45 = window_stats(45)
    w90 = window_stats(90)

    return {
        "span_start": first_d.isoformat(),
        "span_end": latest_d.isoformat(),
        "total_entries": len(raw_events),
        "active_days": len(sorted_dates),
        "active_weeks": len(by_week),
        "active_months": months_active,
        "years_active": len(yearly_rows),
        "categories": {
            "projects": cat_totals["project"],
            "milestones": cat_totals["milestone"],
            "builds": cat_totals["build"],
            "essays": cat_totals["essay"],
        },
        "streaks": {
            "current_daily": cur_daily,
            "longest_daily": longest_daily,
            "longest_daily_start": longest_start.isoformat(),
            "longest_daily_end": longest_end.isoformat(),
            "current_weekly": cur_weekly,
        },
        "rolling": {
            "last_7d": w7,
            "last_30d": w30,
            "last_45d": w45,
            "last_90d": w90,
        },
        "by_year": yearly_rows,
        "summary_sentence": (
            f"Last shipped {latest_d.isoformat()}. "
            f"{len(raw_events)} public entries shipped across {len(sorted_dates)} active days and {len(by_week)} weeks "
            f"({first_d.year} to {latest_d.year}), including a {cur_daily}-day current streak "
            f"({w30['active_days']} of the last 30 days active, {w30['entries']} updates across "
            f"{cat_totals['project']} launched projects, {cat_totals['build']} daily builds, and {cat_totals['essay']} essays)."
        ),
    }


def call_llm_synthesize(week_label: str, items: list[dict]) -> dict[str, str] | None:
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_key and not openai_key:
        return None

    bullet_lines = [f"- [{it['date']} | {it['series']}] {it['title']}" for it in items[:25]]
    prompt = (
        f"You are writing a concise weekly summary for Ritvvij Parrikh's public Changelog.\n"
        f"Week: {week_label}\n"
        f"Rules:\n"
        f"- NEVER use em-dashes or en-dashes. Use periods, commas, or colons.\n"
        f"- Return strict JSON with keys \"headline\" (4 to 9 words) and \"summary\" (1 crisp sentence, max 200 chars).\n\n"
        f"Entries:\n" + "\n".join(bullet_lines)
    )

    try:
        if gemini_key:
            model = os.environ.get("WHAT_WHEN_GEMINI_MODEL", "gemini-2.5-flash")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
            }
            req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(raw["candidates"][0]["content"]["parts"][0]["text"])
            return {"headline": sanitize_text(parsed.get("headline", "")), "summary": sanitize_text(parsed.get("summary", ""))}
        if openai_key:
            model = os.environ.get("WHAT_WHEN_OPENAI_MODEL", "gpt-4.1-mini")
            url = "https://api.openai.com/v1/chat/completions"
            body = {
                "model": model,
                "response_format": {"type": "json_object"},
                "temperature": 0.3,
                "messages": [{"role": "user", "content": prompt}],
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(raw["choices"][0]["message"]["content"])
            return {"headline": sanitize_text(parsed.get("headline", "")), "summary": sanitize_text(parsed.get("summary", ""))}
    except Exception as exc:
        print(f"Warning: LLM synthesis failed for {week_label}: {exc}", file=sys.stderr)
    return None


def build_weekly_changelog(use_llm: bool = False) -> dict:
    raw_events = (
        extract_page_events()
        + extract_vasu_changelog_events()
        + extract_chanakya_changelog_events()
        + extract_llama_drama_changelog_events()
    )

    cat_order = {"project": 0, "milestone": 1, "essay": 2, "build": 3}
    raw_events.sort(key=lambda e: (-int(e["date"].replace("-", "")), cat_order.get(e["cat"], 9), e["title"]))

    if SUMMARIES_PATH.exists():
        cached = json.loads(SUMMARIES_PATH.read_text(encoding="utf-8"))
    else:
        cached = {"weeks": {}}
    cached.setdefault("weeks", {})

    by_day: dict[str, list[dict]] = collections.defaultdict(list)
    by_week: dict[str, list[dict]] = collections.defaultdict(list)
    for ev in raw_events:
        d = dt.date.fromisoformat(ev["date"])
        iso_y, iso_w, _ = d.isocalendar()
        wk_id = f"{iso_y}-W{iso_w:02d}"
        by_day[ev["date"]].append(ev)
        by_week[wk_id].append(ev)

    all_dates = sorted(by_day.keys())
    latest_date = all_dates[-1] if all_dates else ""
    week_ids_desc: list[str] = []
    if all_dates:
        earliest_d = dt.date.fromisoformat(all_dates[0])
        latest_d = dt.date.fromisoformat(all_dates[-1])
        cur_mon = latest_d - dt.timedelta(days=latest_d.weekday())
        end_mon = earliest_d - dt.timedelta(days=earliest_d.weekday())
        while cur_mon >= end_mon:
            iso_y, iso_w, _ = cur_mon.isocalendar()
            week_ids_desc.append(f"{iso_y}-W{iso_w:02d}")
            cur_mon -= dt.timedelta(days=7)
    latest_week_id = week_ids_desc[0] if week_ids_desc else ""

    cadence = compute_cadence(raw_events, by_day, by_week)

    years_to_fetch = list(range(int(all_dates[0][:4]), int(all_dates[-1][:4]) + 1)) if all_dates else []
    github_commit_dates = fetch_github_commit_dates(GITHUB_USERNAME, years_to_fetch)

    summaries_changed = False
    weeks_out: list[dict] = []
    seen_years: set[int] = set()

    for wk_id in week_ids_desc:
        items = by_week.get(wk_id, [])
        iso_y_s, iso_w_s = wk_id.split("-W")
        monday, sunday = iso_week_bounds(int(iso_y_s), int(iso_w_s))
        label = format_week_label(monday, sunday)
        if items:
            primary_month = collections.Counter(it["date"][:7] for it in items).most_common(1)[0][0]
            year_int = int(primary_month[:4])
            month_int = int(primary_month[5:7])
        else:
            thursday = monday + dt.timedelta(days=3)
            year_int = thursday.year
            month_int = thursday.month
        month_vert = f"{MONTH_NAMES_UPPER[month_int - 1]} {year_int}"

        if not items:
            headline = ""
            summary = ""
        else:
            fp = fingerprint(items)
            entry = cached["weeks"].get(wk_id)
            if entry and entry.get("headline") and (entry.get("locked") or entry.get("hash") == fp):
                headline = sanitize_text(entry["headline"])
                summary = sanitize_text(entry.get("summary", ""))
            elif use_llm:
                synth = call_llm_synthesize(label, items)
                if synth and synth.get("headline"):
                    cached["weeks"][wk_id] = {"headline": synth["headline"], "summary": synth["summary"], "hash": fp}
                    summaries_changed = True
                    headline, summary = synth["headline"], synth["summary"]
                else:
                    headline = items[0]["title"]
                    summary = f"{len(items)} updates shipped this week."
            elif entry and entry.get("headline"):
                headline = sanitize_text(entry["headline"])
                summary = sanitize_text(entry.get("summary", ""))
            else:
                headline = items[0]["title"]
                summary = f"{len(items)} updates shipped this week."

        hero_key = ""
        best_rank = 99
        for it in items:
            rank = cat_order.get(it["cat"], 9)
            if rank < best_rank:
                best_rank = rank
                hero_key = f"{it['date']}::{it['title']}"
        allow_circle = best_rank in (0, 1) or (best_rank == 2 and len(items) >= 3)

        columns: list[dict] = []
        active_day_count = 0
        for offset in range(7):
            cur = monday + dt.timedelta(days=offset)
            iso = cur.isoformat()
            day_items = by_day.get(iso, [])
            if day_items:
                active_day_count += 1

            # Include 100% of items in the DOM (first 3 as blocks, remaining as bottom pills so nothing is ever hidden)
            main_items = []
            for it in day_items[:3]:
                is_hero = allow_circle and (f"{iso}::{it['title']}" == hero_key)
                main_items.append(
                    {
                        "title": it["title"],
                        "url": it["url"],
                        "cat": it["cat"],
                        "cat_label": it["cat_label"],
                        "series": it["series"],
                        "date": iso,
                        "circled": is_hero,
                    }
                )

            overflow_items = [
                {
                    "title": it["title"],
                    "url": it["url"],
                    "cat": it["cat"],
                    "cat_label": it["cat_label"],
                    "series": it["series"],
                    "date": iso,
                }
                for it in day_items[3:]
            ]

            columns.append(
                {
                    "iso": iso,
                    "dow": DOW_SHORT[offset],
                    "dom": cur.day,
                    "is_latest": iso == latest_date,
                    "is_quiet": len(day_items) == 0,
                    "day_label": CUSTOM_DAY_LABELS.get(iso, ""),
                    "committed_code": iso in github_commit_dates,
                    "items": main_items,
                    "overflow_items": overflow_items,
                }
            )

        is_first_of_year = year_int not in seen_years
        seen_years.add(year_int)

        weeks_out.append(
            {
                "id": wk_id,
                "label": label,
                "start": monday.isoformat(),
                "end": sunday.isoformat(),
                "year": year_int,
                "is_first_of_year": is_first_of_year,
                "is_current": wk_id == latest_week_id,
                "month_vert": month_vert,
                "active_days": active_day_count,
                "entry_count": len(items),
                "headline": headline,
                "summary": summary,
                "columns": columns,
            }
        )

    if summaries_changed:
        SUMMARIES_PATH.parent.mkdir(parents=True, exist_ok=True)
        SUMMARIES_PATH.write_text(json.dumps(cached, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "generated_at": latest_date or dt.date.today().isoformat(),
        "years": sorted(seen_years, reverse=True),
        "cadence": cadence,
        "weeks": weeks_out,
        "entries": [
            {
                "date": e["date"],
                "year": int(e["date"][:4]),
                "cat": e["cat"],
                "cat_label": e["cat_label"],
                "series": e["series"],
                "title": e["title"],
                "url": e["url"],
            }
            for e in raw_events
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate HEY-style weekly Changelog JSON.")
    parser.add_argument("--llm", action="store_true", help="Synthesize new/changed weekly summaries via LLM API.")
    args = parser.parse_args()

    payload = build_weekly_changelog(use_llm=args.llm)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    cad = payload["cadence"]
    print(
        f"Generated {OUT_PATH}: {cad['total_entries']} entries, {cad['active_weeks']} weeks, "
        f"current streak {cad['streaks']['current_daily']}d (longest {cad['streaks']['longest_daily']}d), "
        f"last 30d: {cad['rolling']['last_30d']['active_days']}/30 days ({cad['rolling']['last_30d']['entries']} entries)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
