#!/usr/bin/env python3
"""
Render website-parrikh/content/projects/chanakya/glossary.html with all 528
entries from chanakya/rea/world/old_to_new_dictionary.json, preserving any
existing rich hyperlinked definitions while adding modern spoken Indian English
mappings, Devanagari, IAST, categories, and aliases.
Strictly obeys website-parrikh/constitution.md (zero em-dashes, zero inline CSS).
"""

from __future__ import annotations

import html
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path("/Users/ritvvijparrikh/dev/humane-apps")
DICT_PATH = ROOT / "chanakya/rea/world/old_to_new_dictionary.json"
GLOSS_PATH = ROOT / "website-parrikh/content/projects/chanakya/glossary.html"

TODAY = "2026-12-30"

CAT_LABELS = {
    "character": "Character",
    "place": "Place",
    "location": "Place",
    "river_or_route": "River & Route",
    "cultural_term": "Statecraft & Culture",
    "title_or_office": "Title & Office",
    "faction": "Faction & Polity",
    "unit_or_measure": "Currency & Measure",
    "event": "Historical Event",
    "institution": "Institution",
}


def strip_diacritics(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", strip_diacritics(s).lower()).strip("-")


def no_emdash(text: str) -> str:
    if not text:
        return ""
    s = text.replace("—", ", ").replace("–", "-").replace("&mdash;", ", ").replace("&#8212;", ", ")
    return re.sub(r"\s{2,}", " ", s).strip()


def esc(text: str) -> str:
    return html.escape(no_emdash(text), quote=True)


def parse_existing_rich_defs(existing_html: str) -> Dict[str, str]:
    """Keep any existing rich hyperlinked <p> definitions keyed by item id."""
    out: Dict[str, str] = {}
    for m in re.finditer(
        r'<div class="cw-glossary-item" id="([^"]+)">\s*<h3>.*?</h3>\s*(<p>.*?</p>)\s*</div>',
        existing_html,
        re.DOTALL,
    ):
        item_id, p_html = m.group(1), m.group(2)
        if "<a " in p_html:
            out[item_id] = no_emdash(p_html)
    return out


def main() -> None:
    dic = json.loads(DICT_PATH.read_text(encoding="utf-8"))
    entries: Dict[str, Dict[str, Any]] = dic["entries"]
    existing_rich = parse_existing_rich_defs(GLOSS_PATH.read_text(encoding="utf-8")) if GLOSS_PATH.exists() else {}

    # Prepare normalized items sorted alphabetically by display headword
    items: List[Dict[str, Any]] = []
    used_ids: set[str] = set()

    for key, e in entries.items():
        head = (e.get("modern_spelling") or e.get("display_short") or strip_diacritics(key)).strip()
        base_id = slugify(head) or slugify(key)
        item_id = base_id
        n = 2
        while item_id in used_ids:
            item_id = f"{base_id}-{n}"
            n += 1
        used_ids.add(item_id)

        first_ch = strip_diacritics(head)[0].upper() if head else "A"
        if not first_ch.isalpha():
            first_ch = "A"

        items.append({
            "id": item_id,
            "letter": first_ch,
            "sort_key": strip_diacritics(head).lower(),
            "head": head,
            "key": key,
            "iast": (e.get("canonical_iast") or "").strip(),
            "deva": (e.get("devanagari") or "").strip(),
            "cat": CAT_LABELS.get((e.get("category") or "").strip(), "Statecraft & Culture"),
            "spoken": (e.get("spoken_indian_english") or "").strip(),
            "ref": (e.get("modern_reference") or "").strip(),
            "aliases": [a.strip() for a in (e.get("textbook_aliases") or []) if a and a.strip()],
        })

    items.sort(key=lambda x: (x["letter"], x["sort_key"], x["id"]))

    by_letter: Dict[str, List[Dict[str, Any]]] = {}
    for it in items:
        by_letter.setdefault(it["letter"], []).append(it)

    letters = sorted(by_letter.keys())
    alpha_nav = '<nav class="cw-alpha-nav" aria-label="Glossary alphabetical index">' + "".join(
        f'<a href="#letter-{L.lower()}">{L}</a>' for L in letters
    ) + "</nav>"

    sections: List[str] = []
    for L in letters:
        blocks: List[str] = []
        for it in by_letter[L]:
            parts = [esc(it["head"])]
            if it["deva"]:
                parts.append(f'<span class="cw-glossary-deva">{esc(it["deva"])}</span>')
            if it["iast"] and strip_diacritics(it["iast"]).lower() != strip_diacritics(it["head"]).lower():
                parts.append(f'<span class="cw-tree-count">({esc(it["iast"])})</span>')
            elif it["iast"] and it["iast"] != it["head"]:
                parts.append(f'<span class="cw-tree-count">({esc(it["iast"])})</span>')
            parts.append(f'<span class="cw-tree-badge is-season">{esc(it["cat"])}</span>')
            if it["spoken"] and it["spoken"].lower() != it["head"].lower():
                parts.append(f'<span class="cw-tree-badge is-ctx">Spoken: {esc(it["spoken"])}</span>')

            h3 = " ".join(parts)

            # Prefer existing rich hyperlinked <p> if matched, else render modern_reference
            if it["id"] in existing_rich:
                body_p = existing_rich[it["id"]]
            else:
                desc = it["ref"] or it["spoken"] or it["head"]
                extra_aliases = [
                    a for a in it["aliases"]
                    if strip_diacritics(a).lower() not in (strip_diacritics(it["head"]).lower(), strip_diacritics(it["spoken"]).lower())
                ]
                if extra_aliases:
                    desc = f"{desc.rstrip('.')}. Also known as: {', '.join(extra_aliases[:6])}."
                body_p = f"<p>{esc(desc)}</p>"

            blocks.append(
                f'  <div class="cw-glossary-item" id="{it["id"]}">\n'
                f'    <h3>{h3}</h3>\n'
                f'    {body_p}\n'
                f'  </div>'
            )

        sections.append(
            f'<section class="cw-glossary-group" id="letter-{L.lower()}">\n'
            f'  <h2>{L}</h2>\n'
            + "\n".join(blocks) + "\n"
            f'</section>'
        )

    out_html = f"""---
title: "Glossary of Statecraft & Culture | World of Chanakya"
seo_title: "Ancient Indian Statecraft Glossary (528 Entries) | World of Chanakya"
heading: "Glossary of Statecraft & Culture"
linkTitle: "Glossary"
url: "/projects/chanakya/glossary/"
aliases:
  - "/projects/chanakya/world/glossary/"
description: "Complete 528-entry glossary of Sanskrit titles, Mauryan state offices, characters, ancient cities, coinage, spy bureaus, and modern Indian English spoken equivalents across 4th-century BCE Bharat."
image: "/projects/chanakya/images/chanakya-movement-style-guide.jpg"
schema_type: "DefinedTermSet"
doc_id: "chanakya-glossary"
collapsible: false
date: 2026-12-27
lastmod: {TODAY}
keywords:
  - "Arthashastra glossary"
  - "Karshapana"
  - "Kantakashodhana"
  - "Shikha-Pratigya"
  - "Ganaparishad"
  - "ancient Indian statecraft"
faqs:
  - q: "What was Karshapana in ancient Magadha?"
    a: "Karshapana was the punch-marked silver coin standard across Magadha and the Uttarapatha trade network."
  - q: "What was Kantakashodhana?"
    a: "In Kautilya's classical Arthashastra (Book IV), Kantakashodhana ('Suppression of Criminals') was the criminal, anti-cartel, and forensic magistracy staffed by three ministerial Pradeshtas; Doordarshan's 1991-1992 series adapts it as Magadha's internal security and counter-espionage corps under Amatya Rakshasa."
  - q: "What was the Shikha-Pratigya?"
    a: "Shikha-Pratigya was Chanakya's solemn vow in Suganga Palace never to knot his shikha until the Nanda dynasty was uprooted and lawful rule restored."
breadcrumbs:
  - title: "Projects"
    url: "/ritvvij-parrikh/projects/"
  - title: "Chanakya"
    url: "/projects/chanakya/"
---
<nav class="cw-nav" aria-label="Chanakya World Navigation">
  <a href="/projects/chanakya/">Overview</a>
  <a href="/projects/chanakya/who/">Who</a>
  <a href="/projects/chanakya/where/">Where</a>
  <a href="/projects/chanakya/when/">When</a>
  <a href="/projects/chanakya/how/">How</a>
  <a href="/projects/chanakya/episodes/">Episodes</a>
  <a href="/projects/chanakya/glossary/" class="is-active">Glossary</a>
  <a href="/projects/chanakya/bibliography/">Citations</a>
  <a href="/projects/chanakya/changelog/">Changelog</a>
  <div class="cw-search" data-cw-search>
    <input type="search" placeholder="Search people, places, terms..." aria-label="Search World of Chanakya" autocomplete="off">
    <div class="cw-search-results" data-cw-results hidden></div>
  </div>
</nav>
<script src="/scripts/chanakya-search.js" defer></script>
<p class="cw-made-with"><strong>How it was made:</strong> Built with <a href="/projects/llama-drama/">Llama Drama</a>&#x27;s <a href="/projects/llama-drama/lore-researcher/">Lore Researcher</a> agent.</p>
<p class="doc-lead">Complete 528-entry lexicon of Sanskrit titles, Mauryan state offices, characters, ancient cities, spy classes, coinage, legal customs, and modern Indian English spoken equivalents across 4th-century BCE Bharat. Institutional definitions cite the primary canon (<a href="/projects/chanakya/bibliography/#SRC-006"><code>SRC-006</code></a>, <a href="/projects/chanakya/bibliography/#SRC-029"><code>SRC-029</code></a>, <a href="/projects/chanakya/bibliography/#SRC-038"><code>SRC-038</code></a>); television-specific terms are attributed to Doordarshan&#x27;s 1991-1992 series (<a href="/projects/chanakya/bibliography/#SRC-094"><code>SRC-094</code></a>).</p>
{alpha_nav}

""" + "\n\n".join(sections) + "\n"

    GLOSS_PATH.write_text(out_html, encoding="utf-8")
    em = any(tok in out_html for tok in ("—", "&mdash;", "&#8212;", "&#x2014;"))
    st = bool(re.search(r'<style\b|\bstyle\s*=', out_html, re.I))
    print(json.dumps({
        "entries_rendered": len(items),
        "letters": len(letters),
        "rich_defs_preserved": sum(1 for it in items if it["id"] in existing_rich),
        "em_dash": em,
        "inline_style": st,
    }, indent=2))


if __name__ == "__main__":
    main()
