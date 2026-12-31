#!/usr/bin/env python3
"""
Render website-parrikh/content/projects/starkodds/chanakya/glossary.html from the
deduplicated, citation-backed `glossary_concordance` inside
chanakya/rea/world/old_to_new_dictionary.json.

Format:
  - No A-Z jump nav; Types rendered as H2 sections with live search & jump pills
  - 2-column table per Type H2:
      Names in Citations (UL + Meaning) | Name used in script (+ Rationale)
  - Everyday English Style Swaps H2 renders replaced words in UL with ZERO citations
  - Preserves all legacy #anchor IDs so existing links across /projects/starkodds/chanakya/ never break
  - Strictly obeys website-parrikh/constitution.md (zero em-dashes, zero inline CSS, zero internal jargon)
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
SOURCES_PATH = ROOT / "website-parrikh/static/projects/starkodds/chanakya/bibliography/sources.json"
GLOSS_PATH = ROOT / "website-parrikh/content/projects/starkodds/chanakya/glossary.html"

TODAY = "2026-12-31"
MOVED_OUT_SECTIONS = {"Characters", "Places", "Rivers & Routes"}

SECTION_META: Dict[str, Dict[str, str]] = {
    "Characters": {
        "id": "type-characters",
        "col2": "Names in Citations",
        "note": "Historical figures, monarchs, ministers, scholars, and spies across Indian, Greek, Latin, and dramatic traditions, unified to one clear name.",
    },
    "Places": {
        "id": "type-places",
        "col2": "Names in Citations",
        "note": "Ancient cities, palaces, forts, and regions anchored to recognizable modern Indian and South Asian geography.",
    },
    "Rivers & Routes": {
        "id": "type-rivers-routes",
        "col2": "Names in Citations",
        "note": "Subcontinental highways and river crossings mapped from Vedic, Sanskrit, and Greek names to modern geography.",
    },
    "Titles & Offices": {
        "id": "type-titles-offices",
        "col2": "Names in Citations",
        "note": "Court ranks, ministerial offices, and state superintendents translated from Sanskrit into clear everyday English titles.",
    },
    "Statecraft, Military & Culture": {
        "id": "type-statecraft-culture",
        "col2": "Names in Citations",
        "note": "Governance doctrines, espionage systems, coinage, weapons, customs, and story props grounded in primary sources.",
    },
    "Everyday English Style Swaps": {
        "id": "type-everyday-english",
        "col2": "Replaced Word(s)",
        "note": "Plain spoken-English replacements for bookish period-drama wording so eyes-closed listening stays natural and effortless.",
    },
}


def strip_diacritics(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(s))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def no_emdash(text: str) -> str:
    if not text:
        return ""
    s = text.replace("—", ", ").replace("–", "-").replace("&mdash;", ", ").replace("&#8212;", ", ")
    return re.sub(r"\s{2,}", " ", s).strip()


def esc(text: str) -> str:
    return html.escape(no_emdash(text), quote=True)


def main() -> None:
    dic = json.loads(DICT_PATH.read_text(encoding="utf-8"))
    concordance = dic.get("glossary_concordance")
    if not concordance or not concordance.get("entries"):
        raise RuntimeError("Missing glossary_concordance in old_to_new_dictionary.json")

    sources_data = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    src_tooltips: Dict[str, str] = {}
    for s in sources_data["sources"]:
        src_tooltips[s["id"]] = no_emdash(f"{s['author']}: {s['title']}")

    section_order: List[str] = [
        s for s in concordance["section_order"] if s not in MOVED_OUT_SECTIONS
    ]
    entries: List[Dict[str, Any]] = [
        row for row in concordance["entries"] if row["type_section"] not in MOVED_OUT_SECTIONS
    ]
    total = len(entries)

    by_sec: Dict[str, List[Dict[str, Any]]] = {s: [] for s in section_order}
    for row in entries:
        by_sec[row["type_section"]].append(row)

    # Top jump pills for each H2 Type
    jump_pills = []
    for sec in section_order:
        meta = SECTION_META[sec]
        cnt = len(by_sec[sec])
        jump_pills.append(
            f'<a class="cw-glossary-jump" data-glossary-jump href="#{meta["id"]}">'
            f'{esc(sec)} <span class="cw-glossary-pill-count" data-pill-count>{cnt}</span></a>'
        )
    jumps_html = '<nav class="cw-glossary-jumps" aria-label="Glossary categories">' + "".join(jump_pills) + "</nav>"

    # Render each H2 Type section with a 4-column table
    sections_html: List[str] = []
    used_dom_ids: set[str] = set()

    for sec in section_order:
        meta = SECTION_META[sec]
        sec_rows = by_sec[sec]
        is_style = (sec == "Everyday English Style Swaps")
        col2_label = meta["col2"]

        tr_blocks: List[str] = []
        for r in sec_rows:
            slug = r["slug"]
            row_id = slug
            if row_id in used_dom_ids:
                idx = 2
                while f"{slug}-{idx}" in used_dom_ids:
                    idx += 1
                row_id = f"{slug}-{idx}"
            used_dom_ids.add(row_id)

            # Invisible legacy anchor spans (zero duplicate DOM ids!)
            legacy_spans = []
            for anc in r.get("legacy_anchors") or []:
                if anc and anc not in used_dom_ids:
                    used_dom_ids.add(anc)
                    legacy_spans.append(f'<span class="cw-legacy-anchor" id="{esc(anc)}" aria-hidden="true"></span>')
            legacy_html = "".join(legacy_spans)

            cons = r["consolidated_name"]
            if r.get("detail_url"):
                name_head = f'<div class="cw-cons-name"><a href="{esc(r["detail_url"])}">{esc(cons)}</a></div>'
            else:
                name_head = f'<div class="cw-cons-name">{esc(cons)}</div>'
            rationale_p = f'<p class="cw-cons-rationale">{esc(r["rationale"])}</p>' if r.get("rationale") else ""
            name_cell = f"{name_head}{rationale_p}"

            # Build Names in Citations UL
            li_items: List[str] = []
            search_tokens: List[str] = [cons, sec, r["meaning"], r["rationale"], slug] + list(r.get("legacy_anchors") or [])
            for v in r.get("citation_variants") or []:
                vname = v["name"]
                vdeva = (v.get("devanagari") or "").strip()
                vsrcs = [] if is_style else (v.get("sources") or [])
                search_tokens.append(vname)
                if vdeva:
                    search_tokens.append(vdeva)
                search_tokens.extend(vsrcs)

                parts = [f'<span class="cw-cite-name">{esc(vname)}</span>']
                if vdeva and not is_style:
                    parts.append(f'<span class="cw-glossary-deva">{esc(vdeva)}</span>')
                if vsrcs and not is_style:
                    chips = "".join(
                        f'<a href="/projects/starkodds/chanakya/bibliography/#{esc(sid)}" title="{esc(src_tooltips.get(sid, sid))}">{esc(sid)}</a>'
                        for sid in vsrcs
                    )
                    parts.append(f'<span class="cw-cite-refs">{chips}</span>')
                li_items.append("<li>" + " ".join(parts) + "</li>")

            cite_ul = '<ul class="cw-cite-list">' + "".join(li_items) + "</ul>"
            meaning_p = f'<p class="cw-cite-meaning">{esc(r["meaning"])}</p>' if r.get("meaning") else ""
            search_hay = strip_diacritics(" ".join(search_tokens)).lower()
            search_hay = re.sub(r"\s+", " ", search_hay).strip()

            tr_blocks.append(
                f'        <tr id="{esc(row_id)}" data-search="{esc(search_hay)}">\n'
                f'          <td data-label="{esc(col2_label)}">{legacy_html}{cite_ul}{meaning_p}</td>\n'
                f'          <td data-label="Name used in script">{name_cell}</td>\n'
                f'        </tr>'
            )

        sections_html.append(
            f'<section class="cw-glossary-section" id="{meta["id"]}" data-glossary-section>\n'
            f'  <h2>{esc(sec)} <span class="cw-glossary-section-count" data-section-count>{len(sec_rows)}</span></h2>\n'
            f'  <p class="cw-glossary-section-note">{esc(meta["note"])}</p>\n'
            f'  <table class="cw-glossary-table">\n'
            f'    <thead>\n'
            f'      <tr>\n'
            f'        <th scope="col">{esc(col2_label)}</th>\n'
            f'        <th scope="col">Name used in script</th>\n'
            f'      </tr>\n'
            f'    </thead>\n'
            f'    <tbody>\n'
            + "\n".join(tr_blocks) + "\n"
            f'    </tbody>\n'
            f'  </table>\n'
            f'</section>'
        )

    out_html = f"""---
title: "Glossary & Naming Concordance | World of Chanakya"
seo_title: "Chanakya Glossary & Citation Naming Concordance ({total} Entries) | World of Chanakya"
heading: "Glossary & Naming Concordance"
linkTitle: "Glossary"
url: "/projects/starkodds/chanakya/glossary/"
aliases:
  - "/projects/chanakya/glossary/"
  - "/projects/chanakya/world/glossary/"
description: "Complete {total}-entry citation concordance mapping ancient Sanskrit, Pali, Greek, and dramatic names across 4th-century BCE India to one consolidated modern Indian English name, with meaning, source citations, and editorial rationale."
image: "/projects/starkodds/chanakya/images/chanakya-movement-style-guide.jpg"
schema_type: "DefinedTermSet"
doc_id: "chanakya-glossary"
collapsible: false
date: 2026-12-27
lastmod: {TODAY}
keywords:
  - "Chanakya glossary"
  - "Arthashastra glossary"
  - "Sandrokottos Chandragupta"
  - "ancient Indian statecraft"
faqs:
  - q: "Why does the series consolidate ancient Sanskrit and Greek names into modern Indian English?"
    a: "Ancient Indian, Greek, Latin, and dramatic sources often give three or four different names to the same ruler, office, or concept (such as Chandragupta and Sandrokottos). Consolidating each entity to one clear modern name lets listeners follow complex politics eyes-closed while preserving every historical variant in citations."
  - q: "Where can I find the old-to-new naming dictionaries for characters and places?"
    a: "All character naming concordances live in the Old to New Dictionary section on the Who page, and all places, rivers, and campaign routes live in the Old to New Dictionary section on the Where page."
  - q: "Are archaic English script-style replacements also documented?"
    a: "Yes. Everyday English replacements for bookish period-drama wording (such as white funeral cloth for shroud or ferry for barge) appear in a dedicated Everyday English Style Swaps section at the end without historical citations."
breadcrumbs:
  - title: "Projects"
    url: "/ritvvij-parrikh/projects/"
  - title: "StarkOdds"
    url: "/projects/starkodds/"
  - title: "Chanakya"
    url: "/projects/starkodds/chanakya/"
---
<nav class="cw-nav" aria-label="Chanakya World Navigation">
  <a href="/projects/starkodds/chanakya/">Overview</a>
  <a href="/projects/starkodds/chanakya/who/">Who</a>
  <a href="/projects/starkodds/chanakya/where/">Where</a>
  <a href="/projects/starkodds/chanakya/when/">When</a>
  <a href="/projects/starkodds/chanakya/how/">How</a>
  <a href="/projects/starkodds/chanakya/episodes/">Episodes</a>
  <a href="/projects/starkodds/chanakya/glossary/" class="is-active">Glossary</a>
  <a href="/projects/starkodds/chanakya/bibliography/">Citations</a>
  <a href="/projects/starkodds/chanakya/changelog/">Changelog</a>
  <div class="cw-search" data-cw-search>
    <input type="search" placeholder="Search people, places, terms..." aria-label="Search World of Chanakya" autocomplete="off">
    <div class="cw-search-results" data-cw-results hidden></div>
  </div>
</nav>
<script src="/scripts/chanakya-search.js" defer></script>
<script src="/scripts/chanakya-glossary-filter.js" defer></script>
<p class="cw-made-with"><strong>How it was made:</strong> Built with <a href="/projects/llama-drama/">Llama Drama</a>&#x27;s <a href="/projects/llama-drama/lore-researcher/">Lore Researcher</a> agent.</p>
<p class="doc-lead">Complete {total}-entry naming concordance covering court titles, statecraft concepts, and everyday English script swaps in the Chanakya series. Each historical entry maps classical Sanskrit, Pali, Greek, Latin, and dramatic variants directly to primary sources (<a href="/projects/starkodds/chanakya/bibliography/">Bibliography</a>). For characters, see the <a href="/projects/starkodds/chanakya/who/#old-to-new-dictionary">Old to New Dictionary on the Who page</a>; for places, rivers, and campaign routes, see the <a href="/projects/starkodds/chanakya/where/#old-to-new-dictionary">Old to New Dictionary on the Where page</a>.</p>

<div class="cw-glossary-controls">
  <div class="cw-glossary-search-row">
    <input type="search" class="cw-glossary-search-input" data-glossary-filter placeholder="Filter glossary live by modern name, classical spelling, citation (e.g. Sandrokottos, SRC-006, Amatya, ferry)..." aria-label="Filter glossary entries" autocomplete="off">
    <button type="button" class="cw-glossary-clear" data-glossary-clear hidden>Clear</button>
  </div>
  <p class="cw-glossary-status" data-glossary-status>{total} consolidated entries across {len(section_order)} categories</p>
  {jumps_html}
</div>

<div class="cw-glossary-empty" data-glossary-empty hidden>
  No glossary entries match that search. Try a modern name, a Sanskrit or Greek spelling, or a citation code such as <code>SRC-006</code>.
</div>

""" + "\n\n".join(sections_html) + "\n"

    GLOSS_PATH.write_text(out_html, encoding="utf-8")

    # Strict constitution verification
    em = any(tok in out_html for tok in ("—", "&mdash;", "&#8212;", "&#x2014;"))
    st = bool(re.search(r"<style\b|\bstyle\s*=", out_html, re.I))
    style_sec_m = re.search(r'id="type-everyday-english".*?</section>', out_html, re.S)
    style_has_cites = bool(re.search(r"SRC-\d+", style_sec_m.group(0))) if style_sec_m else True

    print(json.dumps({
        "entries_rendered": total,
        "sections": {sec: len(by_sec[sec]) for sec in section_order},
        "unique_dom_ids": len(used_dom_ids),
        "em_dash": em,
        "inline_style": st,
        "style_swaps_has_citations": style_has_cites,
        "output_bytes": len(out_html.encode("utf-8")),
    }, indent=2))
    if em or st or style_has_cites:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
