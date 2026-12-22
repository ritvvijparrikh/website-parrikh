#!/usr/bin/env python3
"""
Automatically build website-parrikh/content/projects/vasu/commits.html
from GitHub / local git commit history across the Vasu repositories.

Usage:
  python3 scripts/generate_vasu_changelog.py            # Use local sibling repos (default)
  python3 scripts/generate_vasu_changelog.py --github   # Fetch from GitHub API (uses GITHUB_TOKEN if set)
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT.parent
DATA_PATH = ROOT / "data" / "vasu-changelog.json"
OUT_PATH = ROOT / "content" / "projects" / "vasu" / "commits.html"

REPOS = [
    ("TheHumaneClub", "vasu"),
    ("TheHumaneClub", "VideoEditorOnRust"),
    ("TheHumaneClub", "AnchorOnRust"),
    ("TheHumaneClub", "ProducerOnRust"),
    ("TheHumaneClub", "LaunchpadOnRust"),
    ("TheHumaneClub", "RustOnRails"),
    ("TheHumaneClub", "MotionGraphicsOnJS"),
]

# Patterns that indicate internal plumbing/tests/refactors not suitable for user-facing changelog.
INTERNAL_SKIP_RE = re.compile(
    r"^(merge |chore|ci|test|tests|refactor|docs\(|spec\s+\d+|tasks?\(|wip|fixup|squash|reformat|"
    r"regenerate|sync uniffi|update .*\.md|add behavioral guidelines|add 12-article constitution|"
    r"add agents_|rename .* references to |prune unused|remove dead|gate test|deflake|"
    r"co-locate unit tests|add unit tests|bump )",
    re.IGNORECASE,
)

# Forbidden internal terms per website-parrikh/constitution.md (Section 5).
SANITIZE_REPLACEMENTS = [
    (r"\b(UniFFI|VasuBindings|VasuEngine|VasuApp|VasuDLS|ReadNCut|VideoPlayerKit|AmbientLightKit)\b", ""),
    (r"\b(VideoEditorOnRust|AnchorOnRust|ProducerOnRust|LaunchpadOnRust|RustOnRails|MotionGraphicsOnJS)\b", ""),
    (r"\b(Supabase|PostHog|CoreML|Codex|Gemini|Chirp\s*3|Silero|Whisper|Parakeet|GoogleDecisions|NoulCriteria|Supernormal|PykCharts|Datawrapper|HeyGen|Fish\s*Audio|Chromium|Iced)\b", ""),
    (r"\b(economictimes\.com_ai|economictimes_ai|ET\s+AI@Work|AnchorFace|AIavatar)\b", ""),
    (r"\b(Stage\s*\d+[A-Z]?|Tier\s*\d+(/\d+)?|Phase\s*\d+(/\d+)?|Chunk\s*\d+|PATCH-\d+|Wave\s*\d+(\.\d+)?)\b", ""),
    (r"\b(RPC|FFI|SQL|AVPlayer|MainActor|LOC|STT|LLM|NLP|OCR|CLI|VB01|HKDF|AES)\b", ""),
    (r"[—–]", ", "),
    (r"\s{2,}", " "),
]


def fetch_local_commits() -> dict[str, list[str]]:
    by_date: dict[str, list[str]] = collections.defaultdict(list)
    for _, repo_name in REPOS:
        repo_path = WORKSPACE / repo_name
        if not (repo_path / ".git").exists():
            continue
        out = subprocess.check_output(
            ["git", "-C", str(repo_path), "log", "--no-merges", "--format=%ad|%s", "--date=short"],
            text=True,
        )
        for line in out.splitlines():
            if "|" not in line:
                continue
            date_str, subj = line.split("|", 1)
            by_date[date_str.strip()].append(subj.strip())
    return by_date


def fetch_github_commits() -> dict[str, list[str]]:
    by_date: dict[str, list[str]] = collections.defaultdict(list)
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "website-parrikh-changelog"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    for owner, repo_name in REPOS:
        url = f"https://api.github.com/repos/{owner}/{repo_name}/commits?per_page=100"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                commits = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"Warning: could not fetch {owner}/{repo_name} from GitHub: {exc}", file=sys.stderr)
            continue

        for item in commits:
            commit = item.get("commit", {})
            msg = (commit.get("message") or "").splitlines()[0].strip()
            date_iso = (commit.get("author") or {}).get("date") or (commit.get("committer") or {}).get("date") or ""
            if not msg or len(date_iso) < 10:
                continue
            if msg.lower().startswith("merge "):
                continue
            by_date[date_iso[:10]].append(msg)
    return by_date


def sanitize_subject(subj: str) -> str | None:
    if INTERNAL_SKIP_RE.search(subj):
        return None
    cleaned = subj
    for pattern, repl in SANITIZE_REPLACEMENTS:
        cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+([,.;:])", r"\1", cleaned).strip(" ,;:-")
    if len(cleaned) < 12:
        return None
    if not cleaned.endswith("."):
        cleaned += "."
    return cleaned[0].upper() + cleaned[1:]


def format_date_heading(date_str: str) -> str:
    d = dt.date.fromisoformat(date_str)
    return d.strftime("%B %-d, %Y")


def render_html(days: list[dict]) -> str:
    # Sort newest first
    sorted_days = sorted(days, key=lambda x: x["date"], reverse=True)

    sections: list[str] = []
    for day in sorted_days:
        date_str = day["date"]
        entries = day.get("entries") or []
        if not entries:
            continue
        heading = format_date_heading(date_str)
        items_html = "\n".join(f"          <li>{html.escape(e)}</li>" for e in entries)
        sections.append(
            f'        <h2 id="d-{date_str}">{html.escape(heading)}</h2>\n'
            f"        <ul>\n"
            f"{items_html}\n"
            f"        </ul>"
        )

    body = "\n\n".join(sections)
    latest_date = sorted_days[0]["date"] if sorted_days else dt.date.today().isoformat()

    return f"""---
title: "Commits to Vasu"
logo: "/logo/vasu-logo.png"
logo_alt: "Vasu"
heading: "Commits to Vasu"
description: "Day-by-day record of user-facing features, audio and motion graphics upgrades, and reliability improvements shipped in Vasu."
schema_type: "WebPage"
lastmod: {latest_date}
doc_id: "vasu-commits-doc"
collapsible: false
essay_layout: true
url: "/project/vasu/commits/"
aliases:
  - "/projects/vasu/commits/"
breadcrumbs:
  - title: "Projects"
    url: "/projects/"
  - title: "Vasu"
    url: "/projects/vasu/"
keywords:
  - "Vasu daily commits"
  - "Vasu shipping log"
  - "AI video editor updates"
  - "Vasu feature changelog"
faqs:
  - q: "How is the Commits to Vasu page generated?"
    a: "It summarizes daily user-facing features and reliability upgrades shipped across Vasu's audio, motion graphics, editing, and export systems in chronological order."
weight: 20
---
<p class="doc-lead">A day-by-day record of user-facing features and improvements shipped in <a href="/projects/vasu/">Vasu</a>, built automatically from daily commits.</p>

{body}
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Vasu daily changelog page.")
    parser.add_argument("--github", action="store_true", help="Fetch commits from GitHub API instead of local repos.")
    args = parser.parse_args()

    if DATA_PATH.exists():
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    else:
        data = {"generated_from": "git", "days": []}

    existing_by_date = {d["date"]: d for d in data.get("days", [])}
    commits_by_date = fetch_github_commits() if args.github else fetch_local_commits()

    new_days_added = 0
    for date_str, subjects in sorted(commits_by_date.items(), reverse=True):
        if date_str in existing_by_date:
            continue
        entries: list[str] = []
        seen: set[str] = set()
        for subj in subjects:
            cleaned = sanitize_subject(subj)
            if cleaned and cleaned.lower() not in seen:
                seen.add(cleaned.lower())
                entries.append(cleaned)
            if len(entries) >= 5:
                break
        if entries:
            existing_by_date[date_str] = {"date": date_str, "entries": entries}
            new_days_added += 1

    data["days"] = sorted(existing_by_date.values(), key=lambda x: x["date"], reverse=True)
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_html(data["days"]), encoding="utf-8")

    print(f"Generated {OUT_PATH} with {len(data['days'])} days ({new_days_added} newly ingested).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
