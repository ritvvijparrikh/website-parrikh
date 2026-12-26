# Website Parrikh: Constitution

Rules that every page and data entry under `projects/` MUST follow.

## 1. Visual System & Typography
- Standardize on the Vasu Design Language System: load `/style/vasu-tokens.css` (generated from Vasu's contrast-verified token source) before `/style/style.css` (4px spacing scale, warm paper `#F0ECE4` light ground / Tokyo Night `#1A1B26` dark ground, `#FFFEFB` / `#24283B` raised panels, Vasu Red `#C03018` / `#F7768E` brand accent, and `--reading-width: 960px`).
- Use **Newsreader** (optical-sized editorial serif) for headings (`H1`–`H5`, pull-quotes) and **Inter** as the primary body, kicker (`H6`), and UI font, with system monospace (`ui-monospace`, `SF Mono`) for code and commit hashes.
- **No Hardcoded or Inline CSS in Pages:** Never place `<style>` blocks or inline `style="..."` attributes inside `content/` pages, `layouts/` templates, or page-generator scripts (except strictly data-driven numeric chart/bar dimensions like `width: 82%`). All visual rules MUST live in `static/style/` stylesheets and reference Vasu CSS tokens (`var(--*)`) instead of hardcoded hex colors.
- Cap all inline images proportionally in both width and height (`max-width: min(100%, var(--photo-max))` and `max-height: var(--photo-max)`).

## 2. Collapsible Document Structure
- Wrap long-form project content in `<section class="doc-section">` and load `./../scripts/collapsible-headings.js`.
- Every heading (`H2` through `H6`) inside `.doc-section` MUST be collapsible like Notion via a `▸` toggle on the left.
- Every heading with nested sub-headings MUST show a hover `Collapse all below` / `Expand all below` control that collapses or expands all sub-sections beneath it without hiding the clicked heading itself.
- **Default open level**: On page load, `H2`–`H4` sections that contain sub-headings stay open; leaf sections and `H5`+ sections start collapsed.

## 3. Automatic Hierarchical Heading Numbering
Every heading inside `.doc-section` MUST be automatically numbered by `collapsible-headings.js` according to its level:
- `H2` → `1`, `2`, `3`, …
- `H3` → `1.1`, `1.2`, `2.1`, …
- `H4` → `1.1.1`, `1.2.1`, `2.1.1`, …
- `H5` → `1.1.1.1`, `1.1.1.2`, …
- `H6` → `1.1.1.1.1`, `1.1.1.1.2`, …

Do not hardcode manual section numbers in heading HTML; let the script compute and render them automatically.

## 4. Writing Style & Punctuation
- Never use em-dashes (`—`, `&mdash;`, `&#8212;`, or `&#x2014;`) anywhere in prose, headings, titles, or documentation. Use periods, commas, colons, semicolons, or parentheses instead.

## 5. Public-Facing Confidentiality & Privacy (All AI-Updated Pages)
- This is a public-facing website. Nothing communicated here may expose the inner workings of code, architecture, algorithms, prompts, or implementation details in a way that would allow an LLM or reader to reverse-engineer what was built.
- **Tech Stack Ceiling:** High-level platform facts (for example, "native Apple Silicon", "on-device AI", "cloud sync") and neutral, factual mentions of off-the-shelf third-party AI APIs, models, and services that users bring, opt into, or pay for at cost (for example, Claude, ChatGPT, Gemini, Google Cloud Speech-to-Text / `chirp_3`, Google Cloud Text-to-Speech, HeyGen, ElevenLabs, Fish Audio) are allowed. Never name internal code libraries, crates, local/on-device model weights, or internal backend/infrastructure vendors (such as database, auth, or hosting providers).
- **Forbidden Technical Internals:** Never include repo names, crate/module names, file paths, code identifiers, internal or local AI model names/weights (outside the user-facing third-party AI APIs permitted above), prompt templates, thresholds, heuristics, scoring formulas, database schemas, table/column names, API/RPC endpoints, auth/infrastructure topology, or internal pipeline diagrams / step-by-step system architectures that could serve as an LLM build spec.
- **Forbidden Business & Product Details:** Never include unreleased, planned, or work-in-progress features (document only shipped capabilities); pricing, unit economics, API/compute costs, or revenue/user metrics; client names, customer quotes, or real user media/transcripts without explicit approval; or internal timelines, sprint/milestone dates, or known bugs/limitations.
- **Forbidden Personal, Visual & Benchmark Details:** Never include personal contact info, physical location/city, personal identifiers, or private anecdotes of the author or any individual; screenshots showing real personal data, private file paths, usernames, or internal debug UI; or exact performance benchmarks / hardware test numbers unless explicitly approved.
- **Forbidden Mentions of People & Organizations:** Never mention past or current employers, colleagues, collaborators, advisors, or investors without explicit approval; never mention family members, friends, or private individuals; and never criticize specific competitors, vendors, or public figures, or name competitors or internal backend vendors (neutral factual mentions of user-facing third-party AI APIs and integration targets permitted above are allowed).
- **Forbidden User Feedback & Community Leaks:** Never publish verbatim user emails, DMs, support tickets, or private feedback quotes without explicit consent; never include usernames, handles, avatars, company names, or identifiable project details from user feedback; and never publish raw bug reports or unfiltered negative feedback (only approved testimonials or anonymized, synthesized insights).
- **Forbidden Sensitive & Personal Topics (Blogs & General Pages):** Never publish politics, religion, or controversial social commentary; personal finances, health, family life, or real-time travel/location details; or legal, medical, or financial advice (or unverified claims stated as fact).
- **Forbidden Links, Claims & AI Artifacts:** Never include private or internal URLs (private GitHub repos, Notion/Docs links, staging/dev URLs, localhost); unverified statistics, fabricated quotes/case studies, or uncited third-party claims; or draft artifacts, TODOs, placeholder text, or AI meta-commentary.
- All private, internal, or implementation-level details belong in `website-parrikh-private`, never in `website-parrikh`.

## 6. Audience, Tone & Cross-Site Header Parity
- **Target Audience (`website-parrikh`):** Write for clients: video editors, writers, authors, CEOs, CTOs, and financial decision makers. Content MUST be persuasive and compelling (clear user benefits and proof of technical depth) without exposing implementation blueprints.
- **Exact Header Parity:** Paired documents across `website-parrikh` and `website-parrikh-private` (such as `projects/vasu.html` and `projects/vasu-detailed.html`) MUST have identical heading text for every heading level (`H2` through `H6`) in the exact same sequence.
