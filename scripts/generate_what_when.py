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
VASU_COMMITS_JSON = DATA_DIR / "vasu-changelog.json"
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
    "JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE",
    "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER",
]

DOW_SHORT = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

CAT_LABELS = {
    "project": "Project",
    "milestone": "Milestone",
    "build": "Vasu Daily Build",
    "essay": "Essay",
}

DATE_ONLY_HEADING_RE = re.compile(
    r"^(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}$",
    re.IGNORECASE,
)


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
            cat = "project"
            if rel == "projects/vasu/motion-graphics.html":
                series = "Vasu's Motion Graphics"
            else:
                slug = rel.split("/")[1].replace(".html", "")
                series_map = {"vasu": "Vasu", "cerebro": "Cerebro", "hawa-kal": "HawaKal"}
                series = series_map.get(slug, slug.replace("-", " ").title())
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
    cl_path = CONTENT_DIR / "projects" / "vasu" / "changelog.html"
    if not cl_path.exists():
        return []
    raw = cl_path.read_text(encoding="utf-8", errors="ignore")
    _, body = parse_frontmatter(raw)
    events: list[dict] = []

    date_only_titles = {
        "2026-12-07": "Completed 30 days of Vasu development and began feedback chats",
        "2026-12-01": "Shared Vasu product progress update on X",
        "2026-11-17": "Shared early Vasu build demo on X",
    }

    pattern = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>\s*(.*?)(?=<h2 id="|\Z)', re.S)
    for m in pattern.finditer(body):
        hid, raw_h = m.group(1), m.group(2)
        dm = re.match(r"^([a-z]+)-(\d{1,2})-(\d{4})$", hid)
        if not dm:
            continue
        month_num = MONTH_MAP.get(dm.group(1))
        if not month_num:
            continue
        date_str = f"{int(dm.group(3)):04d}-{month_num:02d}-{int(dm.group(2)):02d}"
        if date_str == "2026-11-05":
            continue

        heading = strip_html(raw_h)
        title = date_only_titles.get(date_str, f"Vasu milestone ({heading})") if DATE_ONLY_HEADING_RE.match(heading) else heading
        events.append(
            {
                "date": date_str,
                "cat": "milestone",
                "cat_label": CAT_LABELS["milestone"],
                "series": "Vasu Changelog",
                "title": sanitize_text(title),
                "url": f"/projects/vasu/changelog/#{hid}",
            }
        )
    return events


def extract_vasu_daily_build_events() -> list[dict]:
    if not VASU_COMMITS_JSON.exists():
        return []
    data = json.loads(VASU_COMMITS_JSON.read_text(encoding="utf-8"))
    events: list[dict] = []
    for day in data.get("days", []):
        date_str = day.get("date", "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            continue
        for entry in day.get("entries", []):
            cleaned = sanitize_text(entry)
            if cleaned:
                events.append(
                    {
                        "date": date_str,
                        "cat": "build",
                        "cat_label": CAT_LABELS["build"],
                        "series": "Vasu Daily Build",
                        "title": cleaned,
                        "url": f"/project/vasu/commits/#d-{date_str}",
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
        + extract_vasu_daily_build_events()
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
    week_ids_desc = sorted(by_week.keys(), reverse=True)
    latest_week_id = week_ids_desc[0] if week_ids_desc else ""

    cadence = compute_cadence(raw_events, by_day, by_week)

    summaries_changed = False
    weeks_out: list[dict] = []
    seen_years: set[int] = set()

    for wk_id in week_ids_desc:
        items = by_week[wk_id]
        iso_y_s, iso_w_s = wk_id.split("-W")
        monday, sunday = iso_week_bounds(int(iso_y_s), int(iso_w_s))
        label = format_week_label(monday, sunday)
        primary_month = collections.Counter(it["date"][:7] for it in items).most_common(1)[0][0]
        year_int = int(primary_month[:4])
        month_int = int(primary_month[5:7])
        month_vert = f"{MONTH_NAMES_UPPER[month_int - 1]} {year_int}"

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
                    "day_label": day_label_for_items(day_items),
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
