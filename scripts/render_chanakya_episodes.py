#!/usr/bin/env python3
"""
Render /projects/chanakya/episodes/_index.html and ep-01.html..ep-54.html
from chanakya/audio-episodes/run_2/cleaned_up/ strictly obeying
website-parrikh/constitution.md (zero em-dashes, zero inline CSS, zero
hardcoded heading numbers, zero internal technical leaks).
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path("/Users/ritvvijparrikh/dev/humane-apps")
CLEANED = ROOT / "chanakya/audio-episodes/run_2/cleaned_up"
SITE = ROOT / "website-parrikh"
EP_DIR = SITE / "content/projects/chanakya/episodes"
HOW_DIR = SITE / "content/projects/chanakya/how"
WHERE_DIR = SITE / "content/projects/chanakya/where"
WHO_DIR = SITE / "content/projects/chanakya/who"

TODAY = "2026-12-30"


def no_emdash(text: str) -> str:
    if not text:
        return ""
    s = text.replace("—", " - ").replace("–", "-").replace("&mdash;", " - ").replace("&#8212;", " - ")
    s = re.sub(r"\s+-\s+", ": ", s, count=1) if " - " in s and len(s) < 90 else s.replace(" - ", ", ")
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def esc(text: str) -> str:
    return html.escape(no_emdash(text), quote=True)


def yaml_esc(text: str) -> str:
    s = no_emdash(text).replace("\\", "\\\\").replace('"', '\\"')
    return s


def build_slug_maps() -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
    inv_map: Dict[str, str] = {}
    for f in HOW_DIR.glob("inv-*.html"):
        m = re.match(r"^(inv-\d{3})-", f.stem)
        if m:
            inv_map[m.group(1).upper()] = f"/projects/chanakya/how/{f.stem}/"

    where_map: Dict[str, str] = {}
    for f in WHERE_DIR.glob("*.html"):
        if f.name != "_index.html":
            where_map[f.stem] = f"/projects/chanakya/where/{f.stem}/"

    who_stems = {f.stem for f in WHO_DIR.glob("*.html") if f.name != "_index.html"}
    return inv_map, where_map, {s: f"/projects/chanakya/who/{s}/" for s in who_stems}


def match_who_url(canonical: str, spoken: str, who_map: Dict[str, str]) -> Optional[str]:
    candidates = [
        canonical,
        re.sub(r"\s*\([^)]*\)", "", canonical).strip(),
        spoken,
    ]
    overrides = {
        "Chanakya (Vishnugupta)": "vishnugupta",
        "Chandragupta": "candragupta",
        "Samrat Dhanananda": "dhanananda",
        "Samrat Mahapadma Nanda (Ugrasena)": "mahapadma-nanda",
        "Mahamatya Shaktar": "shaktar",
        "Amatya Rakshasa": "amatya-raksasa",
        "Mahamantri Vararuchi": "mahamantri-vararuci",
        "Acharya Chanaka": "acarya-canaka",
        "Acharya Indradatta": "acarya-indradatta",
        "Acharya Sthulabhadra": "sthulabhadra",
        "Alexander": "alaksendra",
        "King Purushottama": "king-purusottama",
        "King Ambhi": "ambhi",
        "Raja Ambhiraja": "ambhiraja",
        "King Abhisares (Abhisara)": "abhisares",
        "Queen Mura (Moriya Matriarch)": "mura",
        "Empress Durdhara": "durdhara",
        "Emperor Bindusara (Amitraghata)": "bindusara",
        "Maharaja Parvateshwara": "parvatesvara",
        "Prince Malayaketu": "malayaketu",
        "Prince Pabbata": "pabbata",
        "Minister Kalpaka": "kalpaka",
        "Minister Subandhu": "subandhu",
        "Senapati Bhadrasala": "bhadrasala",
        "Shreshthi Chandandasa": "candandasa",
        "Shrutakevalin Bhadrabahu": "bhadrabahu",
        "Physician Abhayadatta": "abhayadatta",
        "Bhante Jivasiddhi": "bhante-jivasiddhi",
        "Sakatadasa": "sakatadasa",
        "Siddharthaka": "siddharthaka",
        "Nipunaka": "nipunaka",
        "Bhagurayana": "bhagurayana",
        "Viradhagupta": "viradhagupta",
        "Vakranasa": "vakranasa",
        "Shishupala": "sisupala",
        "Shveta (The Vishakanya)": "sveta",
        "Seleucus I Nicator": "seleucus-nicator",
        "Megasthenes": "megasthenes",
        "Satrap Philippus": "philippus",
        "Satrap Peithon (Son of Agenor)": "peithon",
        "Commander Eudemos": "eudemos",
        "Craterus": "craterus",
        "Admiral Nearchus": "nearchus",
        "General Coenus (Koinos)": "coenus",
        "Shashigupta (Sisikottos)": "sasigupta",
        "King Musicanus (Mushika of Sind)": "musicanus",
        "Rashtriya Pushyagupta": "pushyagupta",
        "Koshadhyaksha": "kosadhyaksa",
        "Mudradhyaksha": "mudradhyaksa",
        "Ashvadhyaksha": "asvadhyaksa",
        "Angada's Mother": "angadas-mother",
        "Ganaparishad Chief": "ganaparisad-chief",
        "Astes (Hasti) & Sangaeus (Sanjaya)": "astes-sangaeus",
        "Rajni Kripa & Princess Alka": "rajni-krpa",
    }
    if canonical in overrides and overrides[canonical] in who_map:
        return who_map[overrides[canonical]]
    for c in candidates:
        slug = re.sub(r"[^a-z0-9]+", "-", c.lower()).strip("-")
        if slug in who_map:
            return who_map[slug]
    return None


GEO_ATLAS_TO_WHERE_SLUG: Dict[str, str] = {
    "pataliputra": "patna",
    "pataligrama": "patna",
    "rajagriha-girivraja": "rajgir",
    "vaishali-vajji": "vaishali",
    "champa-anga": "bhagalpur",
    "kashi-varanasi": "kashi",
    "shravasti-kosala": "shravasti",
    "mallarajya": "kushinagar",
    "sohgaura": "gorakhpur",
    "ujjayini-avanti": "ujjain",
    "sudarshana-girnar": "girnar",
    "bharukaccha": "bharuch",
    "tosali": "kalinga",
    "tamralipti": "tamluk",
    "vipasa": "beas-river",
    "takshashila-taxila": "taxila",
    "paurava-jhelum": "porus-kingdom",
    "sakala": "sialkot",
    "vahika": "central-punjab",
    "malava-kshudraka": "multan-republics",
    "abhisara": "poonch",
    "sindhu-indus": "hund",
    "pushkalavati-gandhara": "peshawar",
    "purushapura": "peshawar",
    "masakavati": "swat-fort",
    "aornos": "pir-sar-peak",
    "kapisi": "kabul",
    "kasmira": "kashmir",
    "kuluta": "kullu",
    "nepala": "nepal",
}


def geo_label(slug: str) -> str:
    labels = {
        "Pataliputra": "Patna",
        "Pataligrama": "Patna",
        "Takshashila_Taxila": "Taxila",
        "Ujjayini_Avanti": "Ujjain",
        "Kashi_Varanasi": "Kashi",
        "Vaishali_Vajji": "Vaishali",
        "Shravasti_Kosala": "Shravasti",
        "Sohgaura": "Gorakhpur",
        "Tamralipti": "Tamluk",
        "Pushkalavati_Gandhara": "Peshawar",
        "Purushapura": "Peshawar",
        "Masakavati": "Swat Fort",
        "Aornos": "Pir-Sar Peak",
        "Sindhu_Indus": "Hund",
        "Kapisi": "Kabul",
        "Abhisara": "Poonch",
        "Paurava_Jhelum": "Porus's Kingdom",
        "Vahika": "Central Punjab",
        "Sakala": "Sialkot",
        "Vipasa": "Beas Mutiny Camp",
        "Malava_Kshudraka": "Multan Republics",
        "Himalayan_Foothills": "Himalayan Foothills",
        "Vindhya_Forests": "Vindhya Forests",
        "Sudarshana_Girnar": "Girnar",
        "Bharukaccha": "Bharuch",
        "Tosali": "Kalinga",
        "Kuluta": "Kullu",
        "Kasmira": "Kashmir",
        "Nepala": "Nepal",
        "Mallarajya": "Kushinagar",
        "Champa_Anga": "Bhagalpur",
        "Rajagriha_Girivraja": "Rajgir",
    }
    return labels.get(slug, slug.replace("_", " "))


NAV_HTML = """<nav class="cw-nav" aria-label="Chanakya World Navigation">
  <a href="/projects/chanakya/">Overview</a>
  <a href="/projects/chanakya/who/">Who</a>
  <a href="/projects/chanakya/where/">Where</a>
  <a href="/projects/chanakya/when/">When</a>
  <a href="/projects/chanakya/how/">How</a>
  <a href="/projects/chanakya/episodes/" class="is-active">Episodes</a>
  <a href="/projects/chanakya/glossary/">Glossary</a>
  <a href="/projects/chanakya/bibliography/">Citations</a>
  <a href="/projects/chanakya/changelog/">Changelog</a>
  <div class="cw-search" data-cw-search>
    <input type="search" placeholder="Search people, places, terms..." aria-label="Search World of Chanakya" autocomplete="off">
    <div class="cw-search-results" data-cw-results hidden></div>
  </div>
</nav>
<script src="/scripts/chanakya-search.js" defer></script>
<p class="cw-made-with"><strong>How it was made:</strong> Built with <a href="/projects/llama-drama/">Llama Drama</a>&#x27;s <a href="/projects/llama-drama/showrunner/">Showrunner</a> and <a href="/projects/llama-drama/screenwriter/">Screenwriter</a> agents.</p>"""


def main() -> None:
    outline = json.loads((CLEANED / "series_outline.json").read_text(encoding="utf-8"))
    tree = json.loads((CLEANED / "story_tree_v2.json").read_text(encoding="utf-8"))
    manifest = json.loads((CLEANED / "release_order_manifest.json").read_text(encoding="utf-8"))
    inv_map, where_map, who_map = build_slug_maps()
    bib_as_pages = {f.stem for f in (SITE / "content/projects/chanakya/bibliography").glob("as-*.html")}
    inv_to_eps: Dict[str, List[Tuple[int, str, str]]] = {}

    tree_nodes: Dict[str, Dict[str, Any]] = {}
    def collect(n: Dict[str, Any]) -> None:
        tree_nodes[n["id"]] = n
        for c in n.get("children", []):
            collect(c)
    collect(tree["root"])

    ep_by_id: Dict[str, Dict[str, Any]] = {}
    ep_season: Dict[str, Dict[str, Any]] = {}
    for s in outline["seasons"]:
        for ep in s["episodes"]:
            ep_by_id[ep["episode_id"]] = ep
            ep_season[ep["episode_id"]] = s

    # Flatten release order for Prev/Next watch-order navigation
    watch_order: List[Dict[str, Any]] = []
    for phase in manifest["release_order"]:
        for item in phase["episodes"]:
            watch_order.append(item)

    # Remove old ep-*.html files before rendering fresh 54
    for old_f in EP_DIR.glob("ep-*.html"):
        old_f.unlink()

    # 1. Render _index.html
    season_sections: List[str] = []
    for phase in manifest["release_order"]:
        snum = phase["season_num"]
        sid = f"season-{snum}"
        stitle = esc(phase["title"])
        s_obj = next(s for s in outline["seasons"] if s["season_num"] == snum)
        s_q = esc(s_obj.get("macro_arc_question", ""))
        badge = ' <span class="cw-tree-badge is-ctx">Bonus Prequel</span>' if phase.get("is_bonus_prequel") else (
            ' <span class="cw-tree-badge is-season">Start Here</span>' if snum == 1 else ""
        )
        rows: List[str] = []
        for item in phase["episodes"]:
            eid = item["canonical_episode_id"]
            ep = ep_by_id[eid]
            ep_num = ep["episode_num"]
            ep_url = f"/projects/chanakya/episodes/ep-{ep_num:02d}/"
            yt = esc(ep.get("youtube_title_seed") or ep["title"])
            q = esc(ep["episode_question"])
            runtime = f"{sum(b['target_words'] for b in ep['beats']) / 165.0:.0f} min"
            inv_id = ep.get("primary_invention_id")
            inv_badge = ""
            if inv_id and inv_id in inv_map:
                inv_badge = f' <a href="{inv_map[inv_id]}" class="cw-tree-badge is-ctx"><code>{inv_id}</code></a>'
            rows.append(
                f'      <tr>'
                f'<td><strong><a href="{ep_url}">Ep {ep_num:02d}</a></strong><br><small>{runtime}</small></td>'
                f'<td><strong><a href="{ep_url}">{yt}</a></strong>{inv_badge}<br>{q}</td>'
                f'</tr>'
            )
        season_sections.append(
            f'<section class="cw-crisis-group" id="{sid}">\n'
            f'  <h2>{stitle}{badge}</h2>\n'
            f'  <p>{s_q}</p>\n'
            f'  <table class="cw-timeline-table">\n'
            f'    <thead>\n'
            f'      <tr><th>Ep</th><th>Episode &amp; Dramatic Question</th></tr>\n'
            f'    </thead>\n'
            f'    <tbody>\n'
            + "\n".join(rows) + "\n"
            f'    </tbody>\n'
            f'  </table>\n'
            f'</section>'
        )

    index_html = f"""---
title: "Episodes (8 Seasons, 54 Episodes) | World of Chanakya"
seo_title: "Chanakya Episodes Guide: 8 Seasons, 54 Episodes | World of Chanakya"
heading: "Chanakya Episodes"
linkTitle: "Episodes"
url: "/projects/chanakya/episodes/"
aliases:
  - "/projects/chanakya/story-tree/"
description: "Complete 8-season, 54-episode guide for Chanakya, spanning 364 BCE to 297 BCE from the Nanda usurpation through Alexander, the Mudrarakshasa signet war, Seleucus, and Chanakya's final casket trap."
image: "/projects/chanakya/images/chanakya-showrunner-fractal-tree.svg"
schema_type: "CollectionPage"
doc_id: "chanakya-episodes"
collapsible: false
date: 2026-12-29
lastmod: {TODAY}
breadcrumbs:
  - title: "Projects"
    url: "/ritvvij-parrikh/projects/"
  - title: "Chanakya"
    url: "/projects/chanakya/"
keywords:
  - "Chanakya episodes"
  - "Chanakya season guide"
  - "Llama Drama Showrunner"
  - "World of Chanakya series"
faqs:
  - q: "How many seasons and episodes are in Chanakya?"
    a: "Chanakya spans 8 seasons and 54 episodes (7 main seasons plus a 5-episode Season 0 Bonus Prequel), covering 67 years from 364 BCE to 297 BCE."
  - q: "Which episode should I start with?"
    a: "Start with Season 1, Episode 6 (Five Silver Coins to Burn Your Dead: Chanakya's Origin), then watch Season 0 (Episodes 1 to 5) as the bonus prequel before continuing into Season 2."
---
{NAV_HTML}
<p class="doc-lead">Eight seasons and 54 episodes charting 67 years of statecraft, espionage, and empire-building (364 BCE to 297 BCE). Listed in recommended watch order: start with Season 1, then explore the Season 0 Bonus Prequel before continuing through Alexander, the signet-ring war, Seleucus, and the final casket trap.</p>

""" + "\n\n".join(season_sections) + "\n"

    (EP_DIR / "_index.html").write_text(index_html, encoding="utf-8")

    # 2. Render all 54 individual episode pages
    for idx, item in enumerate(watch_order):
        eid = item["canonical_episode_id"]
        ep = ep_by_id[eid]
        s_obj = ep_season[eid]
        ep_num = ep["episode_num"]
        ep_title = ep.get("youtube_title_seed") or ep["title"]
        ep_q = ep["episode_question"]
        ep_closure = ep["episode_closure"]
        runtime_min = round(sum(b["target_words"] for b in ep["beats"]) / 165.0)
        years = [b["year_bce"] for b in ep["beats"] if b.get("year_bce")]
        year_span = f"~{max(years)} BCE" if (not years or min(years) == max(years)) else f"~{max(years)} to {min(years)} BCE"

        # Cast links using spoken_cast_card
        cast_links: List[str] = []
        seen_sp: set[str] = set()
        for card in ep.get("spoken_cast_card", []):
            sp_name = card["spoken_name"]
            if sp_name == "Narrator" or sp_name in seen_sp:
                continue
            seen_sp.add(sp_name)
            url = match_who_url(card["canonical"], sp_name, who_map)
            if url:
                cast_links.append(f'<a href="{url}">{esc(sp_name)}</a>')
            else:
                cast_links.append(esc(sp_name))

        # Where links
        where_links: List[str] = []
        seen_geo: set[str] = set()
        for b in ep["beats"]:
            g = b.get("geo_atlas_id")
            if not g:
                continue
            raw_slug = g.lower().replace("_", "-")
            gslug = GEO_ATLAS_TO_WHERE_SLUG.get(raw_slug, raw_slug)
            if gslug in seen_geo:
                continue
            seen_geo.add(gslug)
            glabel = esc(geo_label(g))
            if gslug in where_map:
                where_links.append(f'<a href="{where_map[gslug]}">{glabel}</a>')
            else:
                where_links.append(glabel)

        # Primary invention link
        inv_id = ep.get("primary_invention_id")
        inv_html = ""
        if inv_id and inv_id in inv_map:
            inv_html = f'<div class="cw-info-item"><dt>Core System</dt><dd><a href="{inv_map[inv_id]}"><code>{inv_id}</code></a></dd></div>\n    '
            inv_to_eps.setdefault(inv_id, []).append((ep_num, eid, ep_title))

        # Render scenes & context beats
        beat_blocks: List[str] = []
        for b_idx, b in enumerate(ep["beats"], start=1):
            bid = b["beat_id"]
            tn = tree_nodes.get(bid, {})
            is_ctx = b.get("beat_type") == "narrator_context"
            kind_label = "Invention Zoom-Out" if is_ctx else f"Scene {b_idx}"
            yr = f"~{b['year_bce']} BCE" if b.get("year_bce") else ""
            kicker_parts = [kind_label]
            if yr:
                kicker_parts.append(yr)
            if b.get("geo_atlas_id"):
                kicker_parts.append(geo_label(b["geo_atlas_id"]))
            kicker = " &middot; ".join(esc(p) for p in kicker_parts)

            b_title = esc(b["title"])
            body_text = b.get("spoken_zoomout_hook") if is_ctx and b.get("spoken_zoomout_hook") else (tn.get("digest") or b.get("dramatic_goal") or "")
            body_html = f"<p>{esc(body_text)}</p>"
            cs = tn.get("context_spec") or {}
            if is_ctx and cs.get("rival_contrast"):
                body_html += f"\n  <p><strong>Rival vs. Chanakya:</strong> {esc(cs['rival_contrast'])}</p>"

            # Beat Who
            b_who: List[str] = []
            card_by_canon: Dict[str, List[Dict[str, str]]] = {}
            for card in ep.get("spoken_cast_card", []):
                card_by_canon.setdefault(card["canonical"], []).append(card)
            for ch in b.get("characters", []):
                for card in card_by_canon.get(ch, [{"canonical": ch, "spoken_name": ch}]):
                    sn = card["spoken_name"]
                    u = match_who_url(ch, sn, who_map)
                    b_who.append(f'<a href="{u}">{esc(sn)}</a>' if u else esc(sn))

            # Beat Where
            bg = b.get("geo_atlas_id") or ""
            bg_raw = bg.lower().replace("_", "-")
            bg_slug = GEO_ATLAS_TO_WHERE_SLUG.get(bg_raw, bg_raw)
            bg_html = f'<a href="{where_map[bg_slug]}">{esc(geo_label(bg))}</a>' if bg_slug in where_map else esc(geo_label(bg))

            # Scene-level Invention link (INV-XXX)
            scene_inv = b.get("invention_id") or ((tn.get("scene_spec") or {}).get("invention_engine") or {}).get("inv_id")
            if scene_inv and scene_inv in inv_map:
                inv_to_eps.setdefault(scene_inv, []).append((ep_num, eid, ep_title))

            # Beat Citations (SRC-XXX + AS-* verse anchors)
            cit_links: List[str] = []
            seen_cit: set[str] = set()
            for cit in b.get("citations", []):
                sid = cit.get("source_id", "")
                loc = cit.get("locator", "")
                ckey = f"{sid}|{loc}"
                if sid and ckey not in seen_cit:
                    seen_cit.add(ckey)
                    label = f"{sid} ({esc(loc)})" if loc else sid
                    cit_links.append(f'<a href="/projects/chanakya/bibliography/#{sid}"><code>{label}</code></a>')
                vid = (cit.get("verse_id") or "").strip()
                if vid and vid.lower() in bib_as_pages and vid not in seen_cit:
                    seen_cit.add(vid)
                    cit_links.append(f'<a href="/projects/chanakya/bibliography/{vid.lower()}/"><code>{esc(vid)}</code></a>')

            meta_parts = []
            if b_who:
                meta_parts.append(f"<div><strong>Who:</strong> {', '.join(b_who)}</div>")
            if bg:
                meta_parts.append(f"<div><strong>Where:</strong> {bg_html}</div>")
            if scene_inv and scene_inv in inv_map:
                meta_parts.append(f'<div><strong>System:</strong> <a href="{inv_map[scene_inv]}"><code>{scene_inv}</code></a></div>')
            if cit_links:
                meta_parts.append(f"<div><strong>Citations:</strong> {', '.join(cit_links)}</div>")

            beat_blocks.append(
                f'<section class="cw-scene-block">\n'
                f'  <p class="cw-scene-kicker">{kicker}</p>\n'
                f'  <h2>{b_title}</h2>\n'
                f'  {body_html}\n'
                f'  <div class="cw-ep-meta">{"".join(meta_parts)}</div>\n'
                f'</section>'
            )

        # Cast guide list
        cast_guide_rows: List[str] = []
        seen_cg: set[str] = set()
        for card in ep.get("spoken_cast_card", []):
            sn = card["spoken_name"]
            if sn == "Narrator" or sn in seen_cg:
                continue
            seen_cg.add(sn)
            u = match_who_url(card["canonical"], sn, who_map)
            name_html = f'<a href="{u}">{esc(sn)}</a>' if u else esc(sn)
            cast_guide_rows.append(f'    <li><strong>{name_html}:</strong> {esc(card.get("role_intro_1line", ""))}</li>')
        cast_guide_html = (
            '  <h2>Cast Guide</h2>\n  <ul>\n' + "\n".join(cast_guide_rows) + '\n  </ul>\n\n'
            if cast_guide_rows else ""
        )

        # Continuity & Next Episode
        cont_items: List[str] = []
        if ep.get("active_subplots"):
            cont_items.append(f'  <div class="cw-info-item"><dt>Active Threads</dt><dd>{esc("; ".join(ep["active_subplots"]))}</dd></div>')
        if ep.get("open_loops"):
            cont_items.append(f'  <div class="cw-info-item"><dt>Open Questions</dt><dd>{esc("; ".join(ep["open_loops"]))}</dd></div>')
        if ep.get("next_ep_danger_hook"):
            cont_items.append(f'  <div class="cw-info-item"><dt>Coming Next</dt><dd>{esc(ep["next_ep_danger_hook"])}</dd></div>')

        # Prev / Next in watch order
        prev_link = ""
        if idx > 0:
            p_ep = ep_by_id[watch_order[idx - 1]["canonical_episode_id"]]
            p_num = p_ep["episode_num"]
            p_title = esc(p_ep.get("youtube_title_seed") or p_ep["title"])
            prev_link = f'    <a href="/projects/chanakya/episodes/ep-{p_num:02d}/">&larr; Ep {p_num:02d}: {p_title}</a>\n'
        next_link = ""
        if idx + 1 < len(watch_order):
            n_ep = ep_by_id[watch_order[idx + 1]["canonical_episode_id"]]
            n_num = n_ep["episode_num"]
            n_title = esc(n_ep.get("youtube_title_seed") or n_ep["title"])
            next_link = f'    <a href="/projects/chanakya/episodes/ep-{n_num:02d}/">Ep {n_num:02d}: {n_title} &rarr;</a>\n'

        ep_html = f"""---
title: "Episode {ep_num}: {yaml_esc(ep_title)} | World of Chanakya"
seo_title: "Episode {ep_num}: {yaml_esc(ep_title)} | Chanakya"
heading: "{yaml_esc(ep_title)}"
linkTitle: "Ep {ep_num:02d}: {yaml_esc(ep_title)}"
url: "/projects/chanakya/episodes/ep-{ep_num:02d}/"
description: "{yaml_esc(ep_q)}"
image: "/projects/chanakya/images/chanakya-showrunner-fractal-tree.svg"
schema_type: "TVEpisode"
doc_id: "chanakya-ep-{ep_num:02d}"
collapsible: false
date: 2026-12-29
lastmod: {TODAY}
faqs:
  - q: "What happens in {yaml_esc(ep_title)}?"
    a: "{yaml_esc(ep_q)}"
breadcrumbs:
  - title: "Projects"
    url: "/ritvvij-parrikh/projects/"
  - title: "Chanakya"
    url: "/projects/chanakya/"
  - title: "Episodes"
    url: "/projects/chanakya/episodes/"
keywords:
  - "Chanakya Episode {ep_num}"
  - "{yaml_esc(ep_title)}"
  - "World of Chanakya"
---
{NAV_HTML}
<p class="cw-subhead">{esc(s_obj['title'])} &middot; Episode {ep_num} of 54 &middot; ~{runtime_min} min</p>
<p class="doc-lead">{esc(ep['cold_entry_anchor'])}</p>

<section class="cw-crisis-group">
  <dl class="cw-infobox">
    <div class="cw-info-item"><dt>Dramatic Question</dt><dd>{esc(ep_q)}</dd></div>
    <div class="cw-info-item"><dt>Timeline</dt><dd>{esc(year_span)}</dd></div>
    {inv_html}<div class="cw-info-item"><dt>Who</dt><dd>{', '.join(cast_links)}</dd></div>
    <div class="cw-info-item"><dt>Where</dt><dd>{', '.join(where_links)}</dd></div>
    <div class="cw-info-item"><dt>Episode Closure</dt><dd>{esc(ep_closure)}</dd></div>
  </dl>

""" + "\n\n".join(beat_blocks) + f"""

{cast_guide_html}  <h2>Series Continuity &amp; Story Threads</h2>
  <dl class="cw-infobox">
{chr(10).join(cont_items)}
  </dl>

  <div class="cw-chapter-nav" aria-label="Episode navigation">
{prev_link}    <a href="/projects/chanakya/episodes/">All 54 Episodes</a>
{next_link}  </div>
</section>
"""
        (EP_DIR / f"ep-{ep_num:02d}.html").write_text(ep_html, encoding="utf-8")

    # 3. Sync reverse backlinks and Geo-Atlas Location links on /projects/chanakya/how/inv-*.html
    how_updated = 0
    how_geo_updated = 0
    for f in sorted(HOW_DIR.glob("inv-*.html")):
        m = re.match(r"^(inv-\d{3})-", f.stem)
        if not m:
            continue
        iid = m.group(1).upper()
        txt = f.read_text(encoding="utf-8")
        new_txt = txt

        # 3a. Sync Episode(s) reverse backlinks
        eps_for_inv = inv_to_eps.get(iid, [])
        if eps_for_inv:
            dedup_eps: List[Tuple[int, str, str]] = []
            seen_en: set[int] = set()
            for en, ceid, et in eps_for_inv:
                if en not in seen_en:
                    seen_en.add(en)
                    dedup_eps.append((en, ceid, et))
            links = [
                f'<a href="/projects/chanakya/episodes/ep-{en:02d}/">Episode {en}: <em>{esc(et)}</em></a>'
                for en, _ceid, et in dedup_eps
            ]
            label = "Episodes" if len(links) > 1 else "Episode"
            new_li = f'  <li><strong>{label}:</strong> {", ".join(links)}</li>'
            new_txt, n = re.subn(
                r'^\s*<li><strong>Episodes?:</strong>\s*<a href="/projects/chanakya/episodes/.*?</li>',
                new_li,
                new_txt,
                count=1,
                flags=re.MULTILINE,
            )
            if n > 0 and new_txt != txt:
                how_updated += 1

        # 3b. Link Geo-Atlas Location to canonical /projects/chanakya/where/<slug>/ subpage
        def _link_geo(gm: re.Match[str]) -> str:
            prefix, gid, rest = gm.group(1), gm.group(2), gm.group(3)
            g_raw = gid.lower().replace("_", "-")
            g_slug = GEO_ATLAS_TO_WHERE_SLUG.get(g_raw, g_raw)
            g_name = esc(geo_label(gid))
            if g_slug in where_map:
                return f'{prefix}<a href="{where_map[g_slug]}">{g_name}</a> (<code>{gid}</code>{rest})</li>'
            return gm.group(0)

        geo_txt, gn = re.subn(
            r'^(\s*<li><strong>Geo-Atlas Location:</strong>\s*).*?\(<code>([^<]+)</code>(;[^<\n]*)\)</li>$',
            _link_geo,
            new_txt,
            count=1,
            flags=re.MULTILINE,
        )
        if gn > 0 and geo_txt != new_txt:
            new_txt = geo_txt
            how_geo_updated += 1

        if new_txt != txt:
            f.write_text(new_txt, encoding="utf-8")

    # Verify zero em-dashes and zero inline styles across all 55 files
    em_hits = 0
    style_hits = 0
    for f in EP_DIR.glob("*.html"):
        txt = f.read_text(encoding="utf-8")
        if any(tok in txt for tok in ("—", "&mdash;", "&#8212;", "&#x2014;")):
            em_hits += 1
        if re.search(r'<style\b|\bstyle\s*=', txt, re.I):
            style_hits += 1
    print(json.dumps({
        "rendered_index": str(EP_DIR / "_index.html"),
        "rendered_episodes": len(list(EP_DIR.glob("ep-*.html"))),
        "how_backlinks_updated": how_updated,
        "how_geo_links_updated": how_geo_updated,
        "em_dash_files": em_hits,
        "inline_style_files": style_hits,
    }, indent=2))


if __name__ == "__main__":
    main()
