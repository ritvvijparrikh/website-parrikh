# Website Parrikh: Constitution

Rules that every page and data entry under `projects/` MUST follow.

## 1. Visual System & Typography
- Use `./../style/style.css` (spacing scale, grey ramp, hairlines, and `--reading-width: 960px`).
- Use **Inter** as the primary font (loaded via Google Fonts).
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

## 5. Public-Facing Confidentiality & Privacy
- This is a public-facing website. Nothing communicated here may expose the inner workings of code, architecture, algorithms, prompts, or implementation details in a way that would allow an LLM or reader to reverse-engineer what was built.
- Never include personal details of the author or any other individual (such as private contact info, locations, personal identifiers, or private anecdotes).
- All private, internal, or implementation-level details belong in `website-parrikh-private`, never in `website-parrikh`.
