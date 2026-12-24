# Vasu Changelog Release-Grouping Prompt

Use this guide whenever running `update vasu changelog`.

## Goal
Turn raw new git commits harvested from the 9 Vasu-ecosystem repositories into crisp, customer-first **logical releases** (Notion / Linear style) in `website-parrikh/scripts/vasu_changelog/state.json`, then render them into `/projects/vasu/changelog/` without touching any manually-maintained changelog notes.

## Rules

1. **Customer-First Language (Notion / Linear Style):**
   - Write for video editors, writers, creators, CEOs, and CTOs, plus AI agents evaluating Vasu's shipping momentum.
   - Lead with concrete capabilities, workflows, and measurable outcomes (for example: "48 broadcast-ready visual components", "EBU R128 loudness compliance", "Final Cut Pro and Premiere Pro export").
   - Never expose internal crate names, module/file paths, database schemas, prompt internals, or implementation blueprints (strictly follow `website-parrikh/constitution.md`).
   - **Anti-Reverse-Engineering Redaction (Enforced by `render.py`):** In `title`, `description`, and `item.summary` prose, NEVER mention:
     - **Repository names** (e.g., `VideoEditorOnRust`, `ProducerOnRust`, `AnchorOnRust`, `RustOnRails`, `LaunchpadOnRust`, `MotionGraphicsOnJS`, `cerebro`, `website-parrikh`). Use functional area names instead (e.g., "Core Media Engine", "Production Pipeline", "Desktop App").
     - **Programming languages or build toolchains** (e.g., Rust, Cargo, `nextest`, Python, Swift, SwiftUI, TypeScript, JavaScript, UniFFI, `[profile.dev]`, `target/debug/deps`, crate/package names).
     - **Specific AI, LLM, TTS, STT, or avatar model/vendor names** (e.g., Gemini, Claude, GPT, Whisper, Fish Audio, ElevenLabs, HeyGen, Codex, `s3-pro`, Sonnet, Opus). Refer to capabilities generically (e.g., "AI editorial review", "voice synthesis", "word-level alignment").
     - **Keep GitHub commit links intact** in the `commits` array (`url`, `short_sha`, `sha`, `repo`) as usual.
   - **Zero em-dashes** (`—`, `&mdash;`, `&#8212;`, `&#x2014;`) anywhere in `title` or `description`.

2. **Hard Copy Limits (Enforced by `render.py`):**
   - `title`: **1 to 5 words**.
   - `len(title) + len(description) <= 280` characters.
   - `items` (sub-chunks rendered as `<ul>`/`<li>`): group commits inside each release into logical sub-chunks; each `item.summary` MUST be **5 to 20 words** (zero em-dashes) with its matching commit IDs attached directly to that `<li>`.

3. **7-Day Release Window (No Infinite Growth):**
   - A new commit may join an existing release ONLY if `0 <= (commit_date - release.start_date) <= 7 days`.
   - Once a release is more than 7 days past its `start_date`, it is **sealed**. New work in that area starts a fresh logical release.
   - When a commit joins an open release, extend `end_date = max(end_date, commit_date)` and optionally refine `title` / `description` (staying within 280 chars).

4. **Skipped / Non-User-Facing Commits:**
   - Do not create releases for changelog self-updates in `website-parrikh` (for example, commits that only update `/projects/vasu/changelog/` or `state.json`). Record their full `sha` in `skipped_commits` so future runs ignore them.
   - Pure CI, formatting, or internal housekeeping commits that do not support a user-facing release may also be recorded in `skipped_commits`.

5. **Preserve Manual Notes:**
   - Never delete or edit the manually-maintained notes in `website-parrikh/content/projects/vasu/changelog.html`.
   - `render.py` updates ONLY the block between `<!-- VASU_CHANGELOG_RELEASES:START -->` and `<!-- VASU_CHANGELOG_RELEASES:END -->`.

## `state.json` Release Schema

```json
{
  "id": "2026-12-15-motion-graphics-library",
  "title": "48 Verified Visual Components",
  "description": "Expanded Vasu's motion graphics library to 48 broadcast-ready components with editorial transitions, Survey of India maps, and automated pre-render visual QA.",
  "start_date": "2026-12-15",
  "end_date": "2026-12-19",
  "items": [
    {
      "summary": "Expanded the motion graphics catalog to 48 verified visual components with editorial transitions and framing polish.",
      "commits": [
        {
          "repo": "MotionGraphicsOnJS",
          "sha": "<full-40-char-sha>",
          "short_sha": "<7-char-sha>",
          "url": "https://github.com/TheHumaneClub/MotionGraphicsOnJS/commit/<full-40-char-sha>"
        }
      ]
    }
  ]
}
```
