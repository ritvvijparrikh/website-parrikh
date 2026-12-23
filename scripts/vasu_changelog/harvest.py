#!/usr/bin/env python3
"""Harvest new commits since 2026-11-05 across all 9 Vasu-ecosystem repos.

Reads website-parrikh/scripts/vasu_changelog/state.json to skip already-processed
commits (both released and skipped) and emits a compact JSON payload of new commits
plus currently tracked releases for the LLM release-grouping step.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
WEBSITE_ROOT = SCRIPT_DIR.parent.parent
WORKSPACE_ROOT = WEBSITE_ROOT.parent
DEFAULT_STATE_PATH = SCRIPT_DIR / "state.json"
DEFAULT_SINCE = "2026-11-05"

REPOS: list[dict[str, str]] = [
    {"name": "website-parrikh", "github": "https://github.com/ritvvijparrikh/website-parrikh"},
    {"name": "vasu", "github": "https://github.com/TheHumaneClub/vasu"},
    {"name": "VideoEditorOnRust", "github": "https://github.com/TheHumaneClub/VideoEditorOnRust"},
    {"name": "ProducerOnRust", "github": "https://github.com/TheHumaneClub/ProducerOnRust"},
    {"name": "AnchorOnRust", "github": "https://github.com/TheHumaneClub/AnchorOnRust"},
    {"name": "MotionGraphicsOnJS", "github": "https://github.com/TheHumaneClub/MotionGraphicsOnJS"},
    {"name": "cerebro", "github": "https://github.com/TheHumaneClub/cerebro"},
    {"name": "LaunchpadOnRust", "github": "https://github.com/TheHumaneClub/LaunchpadOnRust"},
    {"name": "RustOnRails", "github": "https://github.com/TheHumaneClub/RustOnRails"},
]


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "schema_version": 1,
            "since": DEFAULT_SINCE,
            "releases": [],
            "skipped_commits": [],
        }
    return json.loads(path.read_text(encoding="utf-8"))


def collect_seen_shas(state: dict[str, Any]) -> set[str]:
    seen: set[str] = set()
    for rel in state.get("releases", []):
        for c in rel.get("commits", []):
            if c.get("sha"):
                seen.add(c["sha"])
        for item in rel.get("items", []):
            for c in item.get("commits", []):
                if c.get("sha"):
                    seen.add(c["sha"])
    for c in state.get("skipped_commits", []):
        if isinstance(c, str):
            seen.add(c)
        elif isinstance(c, dict) and c.get("sha"):
            seen.add(c["sha"])
    return seen


def git_log_repo(repo_dir: Path, repo_name: str, github_url: str, since: str) -> list[dict[str, str]]:
    if not (repo_dir / ".git").exists():
        print(f"WARN: repo not found at {repo_dir}", file=sys.stderr)
        return []

    fmt = "%H%x1f%h%x1f%cs%x1f%s"
    cmd = [
        "git",
        "-C",
        str(repo_dir),
        "log",
        f"--since={since} 00:00:00",
        "--no-merges",
        f"--pretty=format:{fmt}",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        print(f"WARN: git log failed for {repo_name}: {res.stderr.strip()}", file=sys.stderr)
        return []

    commits: list[dict[str, str]] = []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\x1f")
        if len(parts) != 4:
            continue
        sha, short_sha, date_str, subject = parts
        commits.append(
            {
                "repo": repo_name,
                "sha": sha,
                "short_sha": short_sha,
                "date": date_str,
                "subject": subject.strip(),
                "url": f"{github_url}/commit/{sha}",
            }
        )
    return commits


def main() -> int:
    parser = argparse.ArgumentParser(description="Harvest new commits across Vasu repos.")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE_PATH, help="Path to state.json")
    parser.add_argument("--since", type=str, default=None, help="Override start date (YYYY-MM-DD)")
    parser.add_argument("--out", type=Path, default=None, help="Optional file path to write JSON output")
    args = parser.parse_args()

    state = load_state(args.state)
    since = args.since or state.get("since") or DEFAULT_SINCE
    seen = collect_seen_shas(state)

    new_commits: list[dict[str, str]] = []
    per_repo_counts: dict[str, int] = {}

    for repo in REPOS:
        repo_dir = WORKSPACE_ROOT / repo["name"]
        commits = git_log_repo(repo_dir, repo["name"], repo["github"], since)
        fresh = [c for c in commits if c["sha"] not in seen]
        per_repo_counts[repo["name"]] = len(fresh)
        new_commits.extend(fresh)

    # Sort chronologically (oldest first) so 7-day release windows form naturally.
    new_commits.sort(key=lambda c: (c["date"], c["repo"], c["short_sha"]))

    existing_releases_summary = [
        {
            "id": r["id"],
            "title": r["title"],
            "description": r["description"],
            "start_date": r["start_date"],
            "end_date": r["end_date"],
            "item_count": len(r.get("items", [])),
            "commit_count": len(r.get("commits", []))
            + sum(len(it.get("commits", [])) for it in r.get("items", [])),
        }
        for r in state.get("releases", [])
    ]

    payload = {
        "since": since,
        "new_commit_count": len(new_commits),
        "seen_commit_count": len(seen),
        "per_repo_new_counts": per_repo_counts,
        "existing_releases": existing_releases_summary,
        "new_commits": new_commits,
    }

    encoded = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(encoded + "\n", encoding="utf-8")
        print(f"Wrote {len(new_commits)} new commits to {args.out}")
    else:
        print(encoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
