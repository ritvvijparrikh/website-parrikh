#!/usr/bin/env python3
"""
Master Script-Name /where/ generator & migrator for World of Chanakya.

Responsibilities:
1. Syncs old_to_new_dictionary.json["glossary_concordance"] with locked Script Names
   and adds the 6 western/southern travel hubs + 4 extra map rivers for a 100%
   Glossary <-> /where/ mirror (never touching dictionary["entries"]).
2. Migrates all 31 kept pre-existing /where/<old>.html pages to Script-Name slugs,
   folds pataligrama into /where/patna/ (with Hugo redirect alias), updates page
   titles/URLs/aliases, and injects the "Names in Citations" block (IAST + Devanagari
   + clickable SRC badges) onto every page.
3. Generates all 27 standalone Script-Name /where/<slug>.html pages (including Awadh,
   Bajaur, Tarbela, Sindh, Balochistan, Northern Hill State, Macedonia, Babylon, etc.)
   with "Names in Citations", Episodes, Events & Cross-Links, and Primary Source Excerpts.
4. Writes expanded locations.json (58 locations, 17 rivers, 9 corridors), rebuilds
   /where/_index.html (Script Names only + City Interiors table + Macro Realms table),
   updates search-index.json, and rewrites /where/<old>/ cross-links across non-/who/
   content files (STRICTLY never touching content/projects/starkodds/chanakya/who/).
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path("/Users/ritvvijparrikh/dev/humane-apps")
SITE = ROOT / "website-parrikh"
WHERE_DIR = SITE / "content/projects/starkodds/chanakya/where"
DATA_DIR = SITE / "static/projects/starkodds/chanakya/data"
LOCATIONS_JSON = DATA_DIR / "locations.json"
SOURCES_JSON = SITE / "static/projects/starkodds/chanakya/bibliography/sources.json"
SEARCH_INDEX_JSON = SITE / "static/projects/starkodds/chanakya/search-index.json"
HOW_DIR = SITE / "content/projects/starkodds/chanakya/how"

DICT_JSON = ROOT / "chanakya/rea/world/old_to_new_dictionary.json"
WWW_JSON = ROOT / "chanakya/research/who_where_when_graph.json"
PASSAGE_BANK_JSON = ROOT / "chanakya/research/who_batches/passage_bank.json"
CLEANED_OUTLINE_JSON = ROOT / "chanakya/audio-episodes/run_2/cleaned_up/series_outline.json"
CANON_OUTLINE_JSON = ROOT / "chanakya/audio-episodes/run_2/series_outline.json"
STORY_TREE_JSON = ROOT / "chanakya/audio-episodes/run_2/story_tree_v2.json"

TODAY = "2026-12-31"


def no_emdash(text: str) -> str:
    if not text:
        return ""
    s = (
        str(text)
        .replace("\u2014", ", ")
        .replace("\u2013", "-")
        .replace("&mdash;", ", ")
        .replace("&#8212;", ", ")
        .replace("&#x2014;", ", ")
    )
    s = re.sub(r"\s+,\s+", ", ", s)
    s = re.sub(r",\s*,+", ",", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def no_emdash_multiline(text: str) -> str:
    if not text:
        return ""
    lines = []
    for ln in str(text).splitlines():
        s = (
            ln.replace("\u2014", ", ")
            .replace("\u2013", "-")
            .replace("&mdash;", ", ")
            .replace("&#8212;", ", ")
            .replace("&#x2014;", ", ")
        )
        lines.append(s)
    return "\n".join(lines)


def esc(text: str) -> str:
    return html.escape(no_emdash(text), quote=True)


def fold_search(text: str) -> str:
    norm = unicodedata.normalize("NFKD", no_emdash(text))
    stripped = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def yaml_esc(text: str) -> str:
    return no_emdash(text).replace("\\", "\\\\").replace('"', '\\"')


# Canonical old -> new slug map for EVERY renamed/folded /where/ page (used for aliases + link rewrites)
OLD_TO_NEW_SLUG: Dict[str, str] = {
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
    "masakavati": "swat-fort",
    "aornos": "pir-sar-peak",
    "kapisi": "kabul",
    "kasmira": "kashmir",
    "kuluta": "kullu",
    "nepala": "nepal",
    # Previous generated slugs renamed to locked Script-Name slugs
    "hastinapura": "hastinapur",
    "kanyakubja": "kannauj",
    "prayaga": "prayagraj",
    "patala-sindh": "sindh",
    "nysa": "bajaur",
    "embolima": "tarbela",
    "magadha": "magadh",
    "panchanada": "punjab",
    "malaya-himalaya": "northern-hill-state",
    "rechna-doab": "ravi-chenab-plains",
    "aratta": "western-punjab-plains",
    "gedrosia": "balochistan",
    "arachosia": "kandahar",
    "bactria-balkh": "balkh",
    "aria-herat": "herat",
    "carmania": "southern-iran",
    "syria-antioch": "syria",
    "ipsus-anatolia": "ipsus",
    "macedonia-pella": "macedonia",
}


# 31 KEPT existing rich /where/ pages (pataligrama folded into patna)
KEPT_31_LOCATIONS: List[Dict[str, Any]] = [
    {"old_slug": "pataliputra", "slug": "patna", "name": "Patna", "modern_table": "Patna, Bihar, India", "lat": 25.61, "lng": 85.14, "region": "Magadh & Eastern Plains", "realm": "Imperial capital of Magadh at the Ganga-Son confluence", "sets": 31, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "patna", "extra_aliases": ["/projects/chanakya/where/pataligrama/"]},
    {"old_slug": "rajagriha-girivraja", "slug": "rajgir", "name": "Rajgir", "modern_table": "Rajgir, Bihar, India", "lat": 25.03, "lng": 85.42, "region": "Magadh & Eastern Plains", "realm": "Ancient hill-ringed former capital of Magadh", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "rajgir"},
    {"old_slug": "vaishali-vajji", "slug": "vaishali", "name": "Vaishali", "modern_table": "Vaishali (Basarh), Bihar, India", "lat": 25.99, "lng": 85.13, "region": "Magadh & Eastern Plains", "realm": "Republican assembly capital north of the Ganga", "sets": 1, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "vaishali"},
    {"old_slug": "champa-anga", "slug": "bhagalpur", "name": "Bhagalpur", "modern_table": "Bhagalpur, Bihar, India", "lat": 25.24, "lng": 86.96, "region": "Magadh & Eastern Plains", "realm": "Eastern river port and trade hub on the Ganga", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "bhagalpur"},
    {"old_slug": "kashi-varanasi", "slug": "kashi", "name": "Kashi", "modern_table": "Varanasi (Kashi), Uttar Pradesh, India", "lat": 25.32, "lng": 83.01, "region": "Gangetic Heartland", "realm": "Silk-guild powerhouse and sacred river city on the Ganga", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "kashi"},
    {"old_slug": "shravasti-kosala", "slug": "shravasti", "name": "Shravasti", "modern_table": "Shravasti (Sahet-Mahet), Uttar Pradesh, India", "lat": 27.51, "lng": 82.05, "region": "Gangetic Heartland", "realm": "Commercial crossroads and northern royal capital of Awadh", "sets": 1, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "shravasti"},
    {"old_slug": "mallarajya", "slug": "kushinagar", "name": "Kushinagar", "modern_table": "Kushinagar & Pava, Eastern Uttar Pradesh, India", "lat": 26.74, "lng": 83.89, "region": "Gangetic Heartland", "realm": "Oligarchic republic along the northern trade corridor", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "kushinagar"},
    {"old_slug": "sohgaura", "slug": "gorakhpur", "name": "Gorakhpur", "modern_table": "Sohgaura (Gorakhpur district), Uttar Pradesh, India", "lat": 26.52, "lng": 83.49, "region": "Gangetic Heartland", "realm": "Mauryan famine-relief state granary complex", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "gorakhpur"},
    {"old_slug": "ujjayini-avanti", "slug": "ujjain", "name": "Ujjain", "modern_table": "Ujjain, Madhya Pradesh, India", "lat": 23.18, "lng": 75.78, "region": "Central & Western Trade Routes", "realm": "Western imperial trade and astronomical center", "sets": 0, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "ujjain"},
    {"old_slug": "vindhya-forests", "slug": "vindhya-forests", "name": "Vindhya Forests", "modern_table": "Vindhyachal range, MP / UP border, India", "lat": 24.40, "lng": 80.80, "region": "Central & Western Trade Routes", "realm": "Dense central forest belt sheltering exiles and couriers", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "vindhya-forests"},
    {"old_slug": "sudarshana-girnar", "slug": "girnar", "name": "Girnar", "modern_table": "Junagadh (Girnar hills), Gujarat, India", "lat": 21.52, "lng": 70.47, "region": "Western India", "realm": "Mauryan irrigation reservoir engineered by Pushyagupta", "sets": 0, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "girnar"},
    {"old_slug": "bharukaccha", "slug": "bharuch", "name": "Bharuch", "modern_table": "Bharuch (Narmada estuary), Gujarat, India", "lat": 21.70, "lng": 72.99, "region": "Western India", "realm": "Premier western Arabian Sea port on the Narmada estuary", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "bharuch"},
    {"old_slug": "tosali", "slug": "kalinga", "name": "Kalinga", "modern_table": "Dhauli / Sisupalgarh (Odisha), India", "lat": 20.23, "lng": 85.85, "region": "Eastern Coast", "realm": "Fortified eastern coastal kingdom and provincial capital", "sets": 0, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "kalinga"},
    {"old_slug": "tamralipti", "slug": "tamluk", "name": "Tamluk", "modern_table": "Tamluk (Purba Medinipur), West Bengal, India", "lat": 22.30, "lng": 87.92, "region": "Magadh & Eastern Plains", "realm": "Premier eastern maritime port on the Bay of Bengal", "sets": 0, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "tamluk"},
    {"old_slug": "vipasa", "slug": "beas-river", "name": "Beas Mutiny Camp", "modern_table": "Beas crossing (near Gurdaspur / Amritsar), Punjab, India", "lat": 31.70, "lng": 75.50, "region": "Punjab & Five Rivers", "realm": "Eastern limit of Alexander's invasion and the 326 BCE mutiny camp", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "beas-mutiny-camp"},
    {"old_slug": "takshashila-taxila", "slug": "taxila", "name": "Taxila", "modern_table": "Taxila (near Rawalpindi), Punjab, Pakistan", "lat": 33.75, "lng": 72.83, "region": "Northwestern Frontier", "realm": "Dressed-stone university city and strategic gateway of the northwest", "sets": 2, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "taxila"},
    {"old_slug": "paurava-jhelum", "slug": "porus-kingdom", "name": "Porus's Kingdom", "modern_table": "Jhelum basin, Punjab, Pakistan", "lat": 32.93, "lng": 73.73, "region": "Punjab & Five Rivers", "realm": "River-fortified warrior kingdom of King Porus along the Jhelum", "sets": 1, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "porus-kingdom"},
    {"old_slug": "sakala", "slug": "sialkot", "name": "Sialkot", "modern_table": "Sialkot, Punjab, Pakistan", "lat": 32.49, "lng": 74.53, "region": "Punjab & Five Rivers", "realm": "Fortified Madra capital along the Grand Trunk Road", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "sialkot"},
    {"old_slug": "vahika", "slug": "central-punjab", "name": "Central Punjab", "modern_table": "Central Punjab plains (Lahore-Kasur-Amritsar belt), Pakistan / India", "lat": 31.55, "lng": 74.35, "region": "Punjab & Five Rivers", "realm": "Plains confederacy of the central Punjab rivers", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "central-punjab"},
    {"old_slug": "malava-kshudraka", "slug": "multan-republics", "name": "Multan Republics", "modern_table": "Lower Ravi-Chenab doab (Multan-Sahiwal belt), Punjab, Pakistan", "lat": 30.20, "lng": 71.47, "region": "Punjab & Five Rivers", "realm": "Allied warrior republics of southern Punjab around Multan", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "multan-republics"},
    {"old_slug": "abhisara", "slug": "poonch", "name": "Poonch", "modern_table": "Poonch & Rajouri hills, Jammu & Kashmir", "lat": 33.77, "lng": 74.09, "region": "Northwest Frontier", "realm": "Hill kingdom between Taxila and Kashmir ruled by King Abhisar", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "poonch"},
    {"old_slug": "sindhu-indus", "slug": "hund", "name": "Hund", "modern_table": "Hund (Ohind Indus crossing), Khyber Pakhtunkhwa, Pakistan", "lat": 33.90, "lng": 72.24, "region": "Punjab & Five Rivers", "realm": "Historic Indus river crossing and Greek pontoon-bridge landing", "sets": 1, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "hund"},
    {"old_slug": "pushkalavati-gandhara", "slug": "peshawar", "name": "Peshawar", "modern_table": "Charsadda (Peshawar basin), Khyber Pakhtunkhwa, Pakistan", "lat": 34.15, "lng": 71.74, "region": "Northwestern Frontier", "realm": "Western frontier citadel near the Kabul-Swat confluence", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "peshawar"},
    {"old_slug": "masakavati", "slug": "swat-fort", "name": "Swat Fort", "modern_table": "Chakdara / Swat-Buner valley, Khyber Pakhtunkhwa, Pakistan", "lat": 34.72, "lng": 72.10, "region": "Northwestern Frontier", "realm": "Mountain fortress of Queen Cleophis and the Swat Valley clans", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "swat-fort"},
    {"old_slug": "aornos", "slug": "pir-sar-peak", "name": "Pir-Sar Peak", "modern_table": "Pir-Sar ridge (Shangla / Swat-Indus bend), Khyber Pakhtunkhwa, Pakistan", "lat": 34.86, "lng": 72.83, "region": "Northwest Frontier", "realm": "Sheer granite cliff fortress above the Indus gorge", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "pir-sar-peak"},
    {"old_slug": "kapisi", "slug": "kabul", "name": "Kabul", "modern_table": "Bagram (Kabul / Parwan basin), Afghanistan", "lat": 34.99, "lng": 69.29, "region": "Northwest Frontier", "realm": "Northwestern caravan terminus beneath the Hindu Kush", "sets": 0, "kind": "city", "tier": "world", "provenance": "Historical Primary", "group": "subcontinent", "glossary_slug": "kabul"},
    {"old_slug": "kasmira", "slug": "kashmir", "name": "Kashmir", "modern_table": "Kashmir Valley, Jammu & Kashmir, India", "lat": 34.08, "lng": 74.79, "region": "Himalayan Frontier", "realm": "High valley realm overlooking the northwestern passes", "sets": 0, "kind": "city", "tier": "subcontinent", "provenance": "Classical Literary", "group": "classical", "glossary_slug": "kashmir"},
    {"old_slug": "kuluta", "slug": "kullu", "name": "Kullu", "modern_table": "Kullu Valley, Himachal Pradesh, India", "lat": 31.96, "lng": 77.11, "region": "Himalayan Frontier", "realm": "Cedar-and-stone mountain kingdom in the Beas headwaters", "sets": 0, "kind": "city", "tier": "detail", "provenance": "Classical Literary", "group": "classical", "glossary_slug": "kullu"},
    {"old_slug": "himalayan-foothills", "slug": "himalayan-foothills", "name": "Himalayan Foothills", "modern_table": "Dehradun & Himachal foothills, Uttarakhand / Himachal Pradesh, India", "lat": 29.80, "lng": 79.60, "region": "Himalayan Frontier", "realm": "Mountain confederacy staging grounds and covert passes", "sets": 1, "kind": "city", "tier": "detail", "provenance": "Classical Literary", "group": "classical", "glossary_slug": "himalayan-foothills"},
    {"old_slug": "nepala", "slug": "nepal", "name": "Nepal", "modern_table": "Kathmandu Valley, Nepal", "lat": 27.71, "lng": 85.32, "region": "Himalayan Frontier", "realm": "Cedar-and-stone Himalayan valley kingdom north of Magadh", "sets": 1, "kind": "city", "tier": "subcontinent", "provenance": "Classical Literary", "group": "classical", "glossary_slug": "nepal"},
    {"old_slug": "kekaya", "slug": "kekaya", "name": "Kekaya", "modern_table": "Chaj Doab (Sargodha-Shahpur region), Punjab, Pakistan", "lat": 32.55, "lng": 73.15, "region": "Punjab & Five Rivers", "realm": "Stone-court realm between the Jhelum and Chenab (Doordarshan adaptation)", "sets": 1, "kind": "city", "tier": "detail", "provenance": "Modern Literary", "group": "modern_literary", "glossary_slug": ""},
]


# 27 GENERATED standalone /where/ pages (all Script-Name titles & slugs, including Awadh)
GENERATED_27_LOCATIONS: List[Dict[str, Any]] = [
    {
        "old_slug": "hastinapura",
        "slug": "hastinapur",
        "name": "Hastinapur",
        "modern_table": "Hastinapur (Meerut district), Uttar Pradesh, India",
        "lat": 29.17,
        "lng": 78.02,
        "kind": "city",
        "tier": "subcontinent",
        "region": "Gangetic Heartland",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Upper Ganga plain station along the Grand Trunk Road",
        "lead": "Historic city on the upper Ganga plain northeast of modern Delhi, serving as a dry-season staging station where the Grand Trunk Road entered the Yamuna-Ganga Doab.",
        "provenance_note": "Deloche (1993), Transport and Communications in India Prior to Steam Locomotion, Vol. I, pp. 31-32.",
        "sources": ["SRC-056", "SRC-012", "SRC-053"],
        "architecture": "Earthen flood-embankment ramparts, baked-brick drainage wells, timber-framed dwellings, and highway rest pavilions overlooking the old Ganga channel.",
        "landscape": "Fertile upper alluvial plains with winter fog, monsoon river-shift braids, tall riverine reed grass, and mango-shisham groves.",
        "glossary_slug": "hastinapur",
        "match_patterns": [r"\bhastinapur"],
    },
    {
        "old_slug": "mathura",
        "slug": "mathura",
        "name": "Mathura",
        "modern_table": "Mathura (Yamuna bank), Uttar Pradesh, India",
        "lat": 27.49,
        "lng": 77.67,
        "kind": "city",
        "tier": "subcontinent",
        "region": "Gangetic Heartland",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Historic Yamuna river crossroads linking the northern trunk road to western trade lanes",
        "lead": "Historic Yamuna river commercial and religious center in western Uttar Pradesh, recorded by Greek visitors and linked to both the northern trunk road and western caravan lanes toward Ujjain.",
        "provenance_note": "Megasthenes via Arrian (Indica VIII, McCrindle SRC-013); Mookerji (SRC-053); Hemachandra, Parishishtaparvan (SRC-019).",
        "sources": ["SRC-013", "SRC-053", "SRC-019"],
        "architecture": "Mud-rampart fortifications along the right bank of the Yamuna, stepped bathing ghats, merchant warehouses, and red-sandstone-trimmed urban shrines.",
        "landscape": "Semi-arid Yamuna river plain with hot dry summers, monsoon floods, thorny acacia fringes, and dense cultivated mustard and wheat belts.",
        "glossary_slug": "mathura",
        "match_patterns": [r"\bmathura", r"\bmethora"],
    },
    {
        "old_slug": "kanyakubja",
        "slug": "kannauj",
        "name": "Kannauj",
        "modern_table": "Kannauj (Ganga bank), Uttar Pradesh, India",
        "lat": 27.05,
        "lng": 79.92,
        "kind": "city",
        "tier": "subcontinent",
        "region": "Gangetic Heartland",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Central Ganga-plain crossroads along the Grand Trunk Road",
        "lead": "Strategic river-bluff town in the central Ganga-Yamuna Doab along the Mauryan Grand Trunk Road linking the northwestern frontier to Prayagraj, Kashi, and Patna.",
        "provenance_note": "Deloche (1993), SRC-056, pp. 31-32 (ancient northern royal highway alignment through the central Doab).",
        "sources": ["SRC-056", "SRC-053"],
        "architecture": "High bluff-top mud-and-brick watchposts, riverside barge docks, and fortified caravan sarais serving east-west royal dispatches.",
        "landscape": "Broad fertile Gangetic doab marked by slow meandering channels, alluvial bluffs, seasonal orchards, and lush post-monsoon grain fields.",
        "glossary_slug": "kannauj",
        "match_patterns": [r"\bkannauj", r"\bkanyakubja"],
    },
    {
        "old_slug": "prayaga",
        "slug": "prayagraj",
        "name": "Prayagraj",
        "modern_table": "Prayagraj (Ganga-Yamuna confluence), Uttar Pradesh, India",
        "lat": 25.44,
        "lng": 81.85,
        "kind": "city",
        "tier": "subcontinent",
        "region": "Gangetic Heartland",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Strategic confluence of the Ganga and Yamuna along the Grand Trunk Road",
        "lead": "Major ferry crossing and strategic river junction where the Yamuna meets the Ganga, forming a vital eastern gateway between the central Doab and the Magadh heartland.",
        "provenance_note": "Deloche (1993), SRC-056, pp. 31-32, 124-129 (riverine ferry networks and northern highway corridor).",
        "sources": ["SRC-056", "SRC-053"],
        "architecture": "Timber ferry piers, sandbar encampments, customs inspection booths, and raised brick shrines above the high-water confluence mark.",
        "landscape": "Wide sandy river flats uniting two massive alluvial rivers, shifting dramatically between dry winter sandbanks and mile-wide monsoon currents.",
        "glossary_slug": "prayagraj",
        "match_patterns": [r"\bprayag"],
    },
    {
        "old_slug": "",
        "slug": "awadh",
        "name": "Awadh",
        "modern_table": "Awadh (Ayodhya-Lucknow-Gonda-Shravasti belt), Uttar Pradesh, India",
        "lat": 26.85,
        "lng": 82.15,
        "kind": "region",
        "tier": "subcontinent",
        "region": "Gangetic Heartland",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Fertile Gangetic kingdom centered on Shravasti and Ayodhya absorbed into Magadh",
        "lead": "Major northern Gangetic kingdom (ancient Kosala) spanning eastern-central Uttar Pradesh between the Gomti and Gandak rivers, absorbed into the expanding Nanda-Magadh empire and served by the royal cities of Shravasti and Ayodhya.",
        "provenance_note": "Kautilya, Arthashastra (SRC-006); Pargiter, Dynasties of the Kali Age (SRC-020); Mookerji (SRC-053); Sastri (SRC-054).",
        "sources": ["SRC-006", "SRC-020", "SRC-053", "SRC-054"],
        "architecture": "Fortified river towns along the Ghaghara and Rapti, brick monastic viharas, and northern trade warehouses linking Magadh to Nepal.",
        "landscape": "Broad fertile plains cut by the Ghaghara and Rapti rivers, with rich rice fields, mango groves, and humid monsoon summers.",
        "glossary_slug": "awadh",
        "match_patterns": [r"\bkosala\b", r"\bawadh\b"],
    },
    {
        "old_slug": "patala-sindh",
        "slug": "sindh",
        "name": "Sindh",
        "modern_table": "Indus Delta (near Hyderabad), Sindh, Pakistan",
        "lat": 25.39,
        "lng": 68.37,
        "kind": "city",
        "tier": "world",
        "region": "Lower Indus & Arabian Sea",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Lower Indus delta port where Alexander built his ocean fleet before the desert retreat",
        "lead": "Great commercial citadel at the apex of the Indus Delta in Sindh (ancient Patala), evacuated by King Moeris in 325 BCE before Alexander fortified its harbor and split his returning forces into Nearchus's fleet and the Balochistan desert column.",
        "provenance_note": "Arrian, Anabasis VI.17-20 & Indica (McCrindle SRC-013); Sastri (SRC-054); Mookerji (SRC-053).",
        "sources": ["SRC-013", "SRC-053", "SRC-054"],
        "architecture": "Brick-walled delta citadel flanked by dual Indus arms, excavated tidal shipyards, slipways, and dry-season grain depots.",
        "landscape": "Hot, humid alluvial delta braided with tidal channels, salt flats, tamarisk scrub, and fierce coastal sea-winds.",
        "glossary_slug": "sindh",
        "match_patterns": [r"\bpatala\b", r"\bmoeris\b", r"\bmusicanus\b", r"\bsindh\b"],
    },
    {
        "old_slug": "nysa",
        "slug": "bajaur",
        "name": "Bajaur",
        "modern_table": "Bajaur (foot of Koh-i-Mor, Kunar-Swat frontier), Khyber Pakhtunkhwa, Pakistan",
        "lat": 34.73,
        "lng": 71.52,
        "kind": "city",
        "tier": "detail",
        "region": "Northwestern Frontier",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Frontier mountain city near Koh-i-Mor whose elder council parleyed with Alexander",
        "lead": "Oligarchic hill city on the Kabul-Swat frontier (identified by Aurel Stein and K. A. Nilakanta Sastri with the Koh-i-Mor / Bajaur foothills, classical Nysa) whose council of 300 elders secured autonomy from Alexander in 327 BCE before he crossed the Panjkora River into Swat.",
        "provenance_note": "Arrian, Anabasis V.1-2 (McCrindle SRC-013); Sastri (SRC-054, noting Mount Meros / Koh-i-Mor); Mookerji (SRC-053).",
        "sources": ["SRC-013", "SRC-053", "SRC-054"],
        "architecture": "Stone-terraced hillside town with dry-stone retaining walls, council courtyards, and wooded sacred groves overlooking frontier passes.",
        "landscape": "Cool foothill slopes clothed in wild ivy, laurel, deodar cedar, and terraced hillside vineyards beneath snow-dusted ridges.",
        "glossary_slug": "bajaur",
        "match_patterns": [r"\bnysa\b", r"\bakuphis\b", r"\bbajaur\b"],
    },
    {
        "old_slug": "embolima",
        "slug": "tarbela",
        "name": "Tarbela",
        "modern_table": "Upper Tarbela / Amb-Darband stretch of the Indus, Khyber Pakhtunkhwa, Pakistan",
        "lat": 34.25,
        "lng": 72.70,
        "kind": "city",
        "tier": "detail",
        "region": "Northwest Frontier",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Upper Indus supply depot fortified by Craterus two days south of Pir-Sar Peak",
        "lead": "Strategic Indus riverbank supply town (ancient Embolima, identified in SRC-054 with Amb-Darband, whose valley now lies beneath the upper Tarbela Lake reservoir) fortified by Alexander's general Craterus as a grain and siege depot for the 326 BCE assault on Pir-Sar Peak.",
        "provenance_note": "Arrian, Anabasis IV.28 (McCrindle SRC-013); Sastri (SRC-054, identifying Embolima with Amb on the right bank of the Indus).",
        "sources": ["SRC-013", "SRC-054"],
        "architecture": "Timber-and-rubble riverfront stockade, grain magazines, mule-train corrals, and narrow switchback supply trails climbing toward the gorge.",
        "landscape": "Steep boulder-strewn Indus gorge walls with rushing glacial water, narrow shingle shelves, and biting winter canyon drafts.",
        "glossary_slug": "tarbela",
        "match_patterns": [r"\bembolima\b", r"\btarbela\b"],
    },
    {
        "old_slug": "shravanabelagola",
        "slug": "shravanabelagola",
        "name": "Shravanabelagola",
        "modern_table": "Shravanabelagola (Hassan district), Karnataka, India",
        "lat": 12.85,
        "lng": 76.49,
        "kind": "city",
        "tier": "world",
        "region": "Southern India (Karnataka)",
        "group": "classical",
        "provenance": "Classical Literary",
        "realm": "Southern Jain hill sanctuary associated with Chandragupta's abdication and Bhadrabahu",
        "lead": "Twin granite hill sanctuary in southern Karnataka preserved in Jain chronicles and later inscriptions as the retreat where Chandragupta Maurya accompanied Acharya Bhadrabahu south after abdicating the throne during the twelve-year famine.",
        "provenance_note": "Hemachandra, Parishishtaparvan (SRC-019); Sastri (SRC-054); Mookerji (SRC-053).",
        "sources": ["SRC-019", "SRC-053", "SRC-054"],
        "architecture": "Bare weathered granite hilltops (Chandragiri), rock-cut rain-catchment ponds, monastic cave shelters, and austere open meditation ledges.",
        "landscape": "Sun-warmed Deccan plateau dotted with smooth granite domes, coconut and palm groves, red-earth plains, and quiet dry-season skies.",
        "glossary_slug": "shravanabelagola",
        "match_patterns": [r"\bshravanabelagola", r"\bsravanabelagola", r"\bchandragiri\b", r"\bwalking south\b"],
    },
    {
        "old_slug": "magadha",
        "slug": "magadh",
        "name": "Magadh",
        "modern_table": "Southern Bihar heartland (Patna-Gaya-Rajgir belt), India",
        "lat": 25.10,
        "lng": 85.85,
        "kind": "region",
        "tier": "subcontinent",
        "region": "Magadh & Eastern Plains",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Imperial eastern heartland of the Nanda and Mauryan dynasties",
        "lead": "Fertile iron-rich and elephant-forest empire of southern Bihar, whose fiscal capacity and timbered capital at Patna powered both Nanda and Mauryan statecraft.",
        "provenance_note": "Kautilya, Arthashastra (SRC-006); Megasthenes (SRC-013); Mahavamsa (SRC-018); Sastri (SRC-054).",
        "sources": ["SRC-006", "SRC-013", "SRC-018", "SRC-054"],
        "architecture": "Timber-palisaded river cities, stone hill forts along the Rajgir ridge, iron-smelting villages, and royal elephant preserves.",
        "landscape": "Alluvial rice plains bordered north by the Ganga and south by iron-bearing hills and dense sal forests.",
        "glossary_slug": "magadh",
        "match_patterns": [r"\bmagadh", r"\bprasioi\b"],
    },
    {
        "old_slug": "panchanada",
        "slug": "punjab",
        "name": "Punjab",
        "modern_table": "Five Rivers Basin (Indus to Sutlej), Pakistan / India",
        "lat": 31.35,
        "lng": 73.15,
        "kind": "region",
        "tier": "subcontinent",
        "region": "Punjab & Five Rivers",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Land of the Five Rivers forming India's northwestern strategic theatre",
        "lead": "Broad alluvial basin drained by the Jhelum, Chenab, Ravi, Beas, and Sutlej rivers, divided in 326 BCE among fierce monarchies and warrior republics before Chandragupta and Chanakya forged them into a coalition.",
        "provenance_note": "Greek Alexander historians (McCrindle SRC-013); Mookerji (SRC-053); Sastri (SRC-054).",
        "sources": ["SRC-013", "SRC-053", "SRC-054"],
        "architecture": "Brick-and-mud walled river towns, dry-season pontoon crossings, and fortified doab republic citadels.",
        "landscape": "Flat fertile interfluves sliced by five snow-fed rivers that flood into impassable sheets during the July-August monsoon.",
        "glossary_slug": "punjab",
        "match_patterns": [r"\bpunjab\b", r"\bpanjab\b", r"\bpancanada\b", r"\bfive rivers\b"],
    },
    {
        "old_slug": "saurashtra",
        "slug": "saurashtra",
        "name": "Saurashtra",
        "modern_table": "Kathiawar Peninsula, Gujarat, India",
        "lat": 22.25,
        "lng": 70.95,
        "kind": "region",
        "tier": "subcontinent",
        "region": "Western India",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Western Mauryan maritime province governed by Governor Pushya",
        "lead": "Coastal western peninsula of Gujarat famed in the Arthashastra for warrior-merchant guilds and governed under Chandragupta Maurya by provincial viceroy Pushyagupta, builder of the Girnar reservoir.",
        "provenance_note": "Kautilya, Arthashastra KA 11.1.4 (SRC-006); Majumdar (SRC-029); Junagadh Rock Inscription in Mookerji (SRC-053) and Sastri (SRC-054).",
        "sources": ["SRC-006", "SRC-029", "SRC-053", "SRC-054"],
        "architecture": "Basalt-and-stone masonry reservoirs, coastal customs ports, and guild-fortified market towns.",
        "landscape": "Rocky basalt hills rising over scrub plains, arid salt marshes, and monsoon-fed coastal rivers draining into the Arabian Sea.",
        "glossary_slug": "saurashtra",
        "match_patterns": [r"\bsaurashtra\b", r"\bsurashtra\b"],
    },
    {
        "old_slug": "hindu-kush",
        "slug": "hindu-kush",
        "name": "Hindu Kush",
        "modern_table": "Hindu Kush mountain range, Afghanistan / Pakistan",
        "lat": 35.65,
        "lng": 70.35,
        "kind": "region",
        "tier": "world",
        "region": "Northwest Frontier",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "High snowbound alpine wall separating Central Asia from the Indian plains",
        "lead": "Formidable mountain barrier whose high snow passes governed every invasion and diplomatic embassy between Balkh and the Kabul-Indus corridor.",
        "provenance_note": "Arrian & Strabo (McCrindle SRC-013); Sastri (SRC-054); Deloche (SRC-056).",
        "sources": ["SRC-013", "SRC-054", "SRC-056"],
        "architecture": "Stone-piled cairn waystations, narrow pass watchtowers, and caravan shelters huddled below glacier saddles.",
        "landscape": "Jagged granite ridges over 4,500 meters, avalanche chutes, thin icy air, and brief summer snowmelt corridors.",
        "glossary_slug": "hindu-kush",
        "match_patterns": [r"\bhindu kush\b", r"\bparopamis", r"\bparopanis"],
    },
    {
        "old_slug": "kamboja",
        "slug": "kamboja",
        "name": "Kamboja",
        "modern_table": "Northeastern Afghanistan / Badakhshan-Pamir passes",
        "lat": 36.45,
        "lng": 70.85,
        "kind": "region",
        "tier": "detail",
        "region": "Northwest Frontier",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Frontier horse-breeding warrior republic attested in the Arthashastra",
        "lead": "Highland frontier realm spanning the Pamir-Badakhshan passes north of Peshawar, celebrated in the Arthashastra (KA 2.30.29, 11.1.4) for both prized cavalry remounts and self-governing warrior-guild communities.",
        "provenance_note": "Kautilya, Arthashastra KA 2.30.29 & 11.1.4 (SRC-006); Mookerji (SRC-053); Sastri (SRC-054).",
        "sources": ["SRC-006", "SRC-053", "SRC-054"],
        "architecture": "High-valley stone fortresses, winter horse paddocks, and mountain caravan toll gates.",
        "landscape": "Alpine meadows, braided snowmelt valleys, windswept high pastures, and rugged mountain passes.",
        "glossary_slug": "kamboja",
        "match_patterns": [r"\bkamboja\b"],
    },
    {
        "old_slug": "malaya-himalaya",
        "slug": "northern-hill-state",
        "name": "Northern Hill State",
        "modern_table": "Mandi / Kangra hill belt, Himachal Pradesh, India (literary Malaya)",
        "lat": 31.71,
        "lng": 76.93,
        "kind": "region",
        "tier": "detail",
        "region": "Himalayan Frontier",
        "group": "classical",
        "provenance": "Classical Literary",
        "realm": "Northern mountain principality allied with Prince Malay in the Mudrarakshasa",
        "lead": "Northern Himalayan hill realm (ancient Malaya in Vishakhadatta's Mudrarakshasa, grouped right beside Kullu and Kangra and placed near Mandi in Himachal Pradesh; Daniel Balogh SRC-012 pp. 59-61 notes the scholarly debate over its exact geography).",
        "provenance_note": "Vishakhadatta, Mudrarakshasa (SRC-010, SRC-011); Balogh (SRC-012, pp. 59-61).",
        "sources": ["SRC-010", "SRC-011", "SRC-012"],
        "architecture": "Cedar-timbered hillside forts, stone-flagged ridge camps, and mountain beacon posts.",
        "landscape": "Mist-shrouded pine and deodar ridges, steep terraced valleys, and cold mountain streams.",
        "glossary_slug": "northern-hill-state",
        "match_patterns": [r"\bmalaya\b", r"\bsimhanada\b"],
    },
    {
        "old_slug": "rechna-doab",
        "slug": "ravi-chenab-plains",
        "name": "Ravi-Chenab Plains",
        "modern_table": "Interfluve between the Ravi and Chenab rivers (Rechna Doab), Punjab, Pakistan",
        "lat": 31.95,
        "lng": 73.75,
        "kind": "region",
        "tier": "detail",
        "region": "Punjab & Five Rivers",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Fertile central Punjab plain crossed between the Chenab and Ravi",
        "lead": "Wide alluvial corridor lying between the Chenab and Ravi rivers, traversed by Alexander's column in 326 BCE on its march from Porus's Kingdom toward Sialkot and the Beas River.",
        "provenance_note": "Arrian, Anabasis V.21-24 (McCrindle SRC-013); Sastri (SRC-054).",
        "sources": ["SRC-013", "SRC-054"],
        "architecture": "Low mud-brick agricultural towns, walled cattle compounds, and timber river-ferry landings.",
        "landscape": "Flat fertile plains broken by seasonal monsoon creeks, tall grass uplands, and irrigated winter crop strips.",
        "glossary_slug": "ravi-chenab-plains",
        "match_patterns": [r"\brechna\b"],
    },
    {
        "old_slug": "aratta",
        "slug": "western-punjab-plains",
        "name": "Western Punjab Plains",
        "modern_table": "Western Punjab plains (between Indus and Jhelum), Pakistan",
        "lat": 31.65,
        "lng": 72.15,
        "kind": "region",
        "tier": "detail",
        "region": "Punjab & Five Rivers",
        "group": "subcontinent",
        "provenance": "Historical Primary",
        "realm": "Western Punjab plains prized in the Arthashastra for warhorse breeding",
        "lead": "Ancient western Punjab grassland belt named alongside Kamboja and the Indus plains in the Arthashastra (KA 2.30.29) as a prime breeding ground for Mauryan cavalry remounts.",
        "provenance_note": "Kautilya, Arthashastra KA 2.30.29 (SRC-006); Mookerji (SRC-053).",
        "sources": ["SRC-006", "SRC-053"],
        "architecture": "Open pastoral grazing stations, horse-traders' mud caravanserais, and stockaded watering wells.",
        "landscape": "Dry grassy plains between the Indus and Jhelum suited to hardy warhorse herds and fast dry-season transit.",
        "glossary_slug": "western-punjab-plains",
        "match_patterns": [r"\baratta\b"],
    },
    # --- Western Corridor (10) ---
    {
        "old_slug": "gedrosia",
        "slug": "balochistan",
        "name": "Balochistan",
        "modern_table": "Makran Coast & Southern Balochistan, Pakistan",
        "lat": 25.85,
        "lng": 64.10,
        "kind": "region",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Arid coastal desert of Alexander's 325 BCE disaster and the 305 BCE Mauryan cession",
        "lead": "Scorched coastal desert stretching along the Makran shoreline of modern Balochistan, where Alexander's retreating army suffered catastrophic dehydration losses in 325 BCE and which Seleucus later ceded to Chandragupta Maurya.",
        "provenance_note": "Arrian, Anabasis VI.22-26 (SRC-013); Strabo & Justin (SRC-015); Sastri (SRC-054).",
        "sources": ["SRC-013", "SRC-015", "SRC-053", "SRC-054"],
        "architecture": "Sparse mud-brick oasis outposts, brackish stone-lined cisterns, and wind-scoured coastal fishing hamlets.",
        "landscape": "Shifting sand dunes, jagged barren coastal ridges, dry wadi beds, and searing desert heat.",
        "glossary_slug": "balochistan",
        "match_patterns": [r"\bgedrosia\b", r"\bbalochistan\b", r"\bmakran\b"],
    },
    {
        "old_slug": "arachosia",
        "slug": "kandahar",
        "name": "Kandahar",
        "modern_table": "Kandahar, Southern Afghanistan",
        "lat": 31.62,
        "lng": 65.71,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Southern Afghan satrapy of Sibyrtius and Megasthenes, ceded to Chandragupta in 305 BCE",
        "lead": "Strategic southern Afghan province centered on modern Kandahar, governed by Satrap Sibyrtius (whose court hosted the diplomat Megasthenes) and formally ceded to Chandragupta Maurya in the 500-elephant treaty of c. 305-303 BCE.",
        "provenance_note": "Strabo XV.2.9 & Arrian Indica V (SRC-013); Justin XV.4 (SRC-015); Sastri (SRC-054); Thapar (SRC-055).",
        "sources": ["SRC-013", "SRC-015", "SRC-053", "SRC-054", "SRC-055"],
        "architecture": "Massive mud-brick citadel ramparts (Old Kandahar), irrigated qanat oasis gardens, and Greek-garrisoned administrative quarters.",
        "landscape": "Arid southern Afghan plateau irrigated by the Arghandab river valley, framed by red desert hills and fertile pomegranate orchards.",
        "glossary_slug": "kandahar",
        "match_patterns": [r"\barachosia\b", r"\bkandahar\b", r"\bsibyrtius\b"],
    },
    {
        "old_slug": "bactria-balkh",
        "slug": "balkh",
        "name": "Balkh",
        "modern_table": "Balkh (Mazar-i-Sharif plains), Northern Afghanistan",
        "lat": 36.75,
        "lng": 66.90,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Northern Central Asian base of Alexander's Indian invasion across the Hindu Kush",
        "lead": "Wealthy Central Asian province and capital on the northern slopes of the Hindu Kush, from which Alexander launched his spring 327 BCE invasion into India and where Greco-Bactrian cavalry power endured.",
        "provenance_note": "Kautilya, Arthashastra (SRC-006); Arrian (SRC-013); Justin (SRC-015); Sastri (SRC-054).",
        "sources": ["SRC-006", "SRC-013", "SRC-015", "SRC-054"],
        "architecture": "Thick sun-dried mud-brick concentric walls, Bactrian citadel towers, and Silk Road horse-and-lapis trade depots.",
        "landscape": "Broad wind-swept loess plains fed by the Balkh river south of the Oxus, with freezing winters and hot dry summers.",
        "glossary_slug": "balkh",
        "match_patterns": [r"\bbactria\b", r"\bbactra\b", r"\bbalkh\b", r"\bbahlika\b"],
    },
    {
        "old_slug": "aria-herat",
        "slug": "herat",
        "name": "Herat",
        "modern_table": "Herat, Western Afghanistan",
        "lat": 34.35,
        "lng": 62.20,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Western Afghan crossroads named among the territories of the 305 BCE Indus settlement",
        "lead": "Fertile western Afghan crossroads province centered on the Hari Rud valley (modern Herat), linking Persia to Balkh and Kandahar and cited by classical historians in accounts of the 305 BCE Seleucid-Mauryan frontier settlement.",
        "provenance_note": "Pliny & Strabo (McCrindle SRC-013); Sastri (SRC-054); Thapar (SRC-055).",
        "sources": ["SRC-013", "SRC-054", "SRC-055"],
        "architecture": "Fortified mud-brick citadels guarding the Hari Rud oasis crossroads and walled caravan exchanges.",
        "landscape": "Green river-irrigated valley surrounded by arid western Afghan ridges and fierce seasonal desert winds.",
        "glossary_slug": "herat",
        "match_patterns": [r"\baria\b", r"\bherat\b"],
    },
    {
        "old_slug": "carmania",
        "slug": "southern-iran",
        "name": "Southern Iran",
        "modern_table": "Kerman Province, Southern Iran",
        "lat": 28.95,
        "lng": 57.75,
        "kind": "region",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Southern Iranian regrouping ground where Alexander learned of Governor Philip's murder",
        "lead": "Fertile southern Iranian province where Alexander reunited his battered Balochistan marchers with Craterus's column and Admiral Nearchus in late 325 BCE, and where urgent dispatches arrived announcing the assassination of Taxila's Greek governor Philippus.",
        "provenance_note": "Arrian, Anabasis VI.27-28 (McCrindle SRC-013); Sastri (SRC-054).",
        "sources": ["SRC-013", "SRC-054"],
        "architecture": "Achaemenid-era provincial palaces, walled oasis storehouses, and royal courier relay stations.",
        "landscape": "High desert basins punctuated by date-palm oases, mountain passes, and dry steppe routes leading west into Persia.",
        "glossary_slug": "southern-iran",
        "match_patterns": [r"\bcarmania\b", r"\bsouthern iran\b"],
    },
    {
        "old_slug": "persia",
        "slug": "persia",
        "name": "Persia",
        "modern_table": "Fars & Khuzestan (Persepolis / Susa), Iran",
        "lat": 29.93,
        "lng": 52.89,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Heartland of the former Achaemenid Empire linking Babylon to the Indus frontier",
        "lead": "Imperial heartland of the fallen Achaemenid Empire, whose captured bullion at Susa and Persepolis financed Alexander's march to India and whose satrapies later anchored Seleucus's eastern empire.",
        "provenance_note": "Kautilya, Arthashastra (SRC-006); Arrian (SRC-013); Justin (SRC-015); Sastri (SRC-054).",
        "sources": ["SRC-006", "SRC-013", "SRC-015", "SRC-054"],
        "architecture": "Monumental stone-columned terrace palaces, royal treasury vaults, and imperial stone-paved post roads.",
        "landscape": "High Zagros mountain valleys descending to sunlit limestone plains and dry plateau highways.",
        "glossary_slug": "persia",
        "match_patterns": [r"\bpersia\b", r"\bpersepolis\b", r"\bsusa\b", r"\bparasika\b"],
    },
    {
        "old_slug": "babylon",
        "slug": "babylon",
        "name": "Babylon",
        "modern_table": "Hillah (Euphrates bank), Central Iraq",
        "lat": 32.54,
        "lng": 44.42,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Imperial Mesopotamian capital where Alexander died (323 BCE) and Seleucus built his dynasty",
        "lead": "Great mud-brick metropolis on the Euphrates where Alexander died in June 323 BCE, triggering the Partition of Babylon that fractured Greek authority over India and later became Seleucus's launching pad toward the Indus.",
        "provenance_note": "Justin XIII.4 & XV.4 (SRC-015); Arrian (SRC-013); Mookerji (SRC-053); Sastri (SRC-054).",
        "sources": ["SRC-013", "SRC-015", "SRC-053", "SRC-054"],
        "architecture": "Glazed-brick processional avenues, colossal stepped mud-brick palaces, river bridges across the Euphrates, and cuneiform archive halls.",
        "landscape": "Flat irrigated Mesopotamian river plain framed by date-palm canals, baking summer heat, and shimmering desert horizons.",
        "glossary_slug": "babylon",
        "match_patterns": [r"\bbabylon\b"],
    },
    {
        "old_slug": "syria-antioch",
        "slug": "syria",
        "name": "Syria",
        "modern_table": "Northern Levant (Orontes Valley / Antakya), Syria / Turkey",
        "lat": 36.20,
        "lng": 36.16,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Western Diadochi theatre of Triparadisus (321 BCE) and Seleucus's later imperial capital",
        "lead": "Strategic Mediterranean crossroads where Regent Antipater's 321 BCE Partition of Triparadisus quietly conceded real power in India to local kings, and where Antigonus's western threat forced Seleucus into his 500-elephant settlement with Chandragupta.",
        "provenance_note": "Justin & Diodorus (SRC-015); Sastri (SRC-054); Thapar (SRC-055).",
        "sources": ["SRC-015", "SRC-054", "SRC-055"],
        "architecture": "Hellenistic-planned limestone colonnades, river fortresses along the Orontes, and royal war-council encampments.",
        "landscape": "Mediterranean limestone hills, olive groves, fertile coastal valleys, and warm coastal trade winds.",
        "glossary_slug": "syria",
        "match_patterns": [r"\bsyria\b", r"\btriparadisus\b", r"\bantioch\b"],
    },
    {
        "old_slug": "ipsus-anatolia",
        "slug": "ipsus",
        "name": "Ipsus",
        "modern_table": "Afyonkarahisar plains (Phrygia), Central Turkey",
        "lat": 38.68,
        "lng": 30.86,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Anatolian battlefield (301 BCE) decided by Chandragupta's 500 treaty war elephants",
        "lead": "Central Anatolian plain where, in 301 BCE, Seleucus deployed the 500 war elephants obtained from Chandragupta Maurya to cut off Demetrius's cavalry and crush Antigonus Monophthalmus, reshaping the Mediterranean world.",
        "provenance_note": "Plutarch, Demetrius & Justin (SRC-015); Sastri (SRC-054); Thapar (SRC-055).",
        "sources": ["SRC-015", "SRC-054", "SRC-055"],
        "architecture": "Open Anatolian military staging roads, fortified Phrygian hill citadels, and coalition camp palisades.",
        "landscape": "Elevated central Anatolian steppe plains bordered by arid ridges and sweeping dry cavalry ground.",
        "glossary_slug": "ipsus",
        "match_patterns": [r"\bipsus\b", r"\bphrygia\b"],
    },
    {
        "old_slug": "macedonia-pella",
        "slug": "macedonia",
        "name": "Macedonia",
        "modern_table": "Pella (Central Macedonia), Northern Greece",
        "lat": 40.76,
        "lng": 22.52,
        "kind": "city",
        "tier": "world",
        "region": "Western Corridor (Indus to Macedonia)",
        "group": "western",
        "provenance": "Historical Primary",
        "realm": "Royal homeland of Alexander and his generals, launching point of the eastern invasion",
        "lead": "Northern Greek kingdom and royal capital at Pella where Philip II forged the pike phalanx and cavalry that Alexander marched over 5,000 kilometers east to the Indus and Beas, setting Chanakya's continental counter-strategy in motion.",
        "provenance_note": "Arrian & Curtius (SRC-013); Justin (SRC-015); Mookerji (SRC-053); Sastri (SRC-054).",
        "sources": ["SRC-013", "SRC-015", "SRC-053", "SRC-054"],
        "architecture": "Doric limestone royal palaces with pebble-mosaic courtyards, fortified citadels, and coastal Aegean harbors.",
        "landscape": "Cool Mediterranean coastal plains ringed by rugged Balkan mountains, oak forests, and northern Aegean sea inlets.",
        "glossary_slug": "macedonia",
        "match_patterns": [r"\bmacedon", r"\bpella\b"],
    },
]


# 17 Rivers (Script Names ONLY on the map; citations shown cleanly in table)
RIVERS_DATA: List[Dict[str, Any]] = [
    {
        "id": "ganga",
        "name": "Ganga",
        "citations": "Gaṅgā (गङ्गा); Ganges (Greek & Latin)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#ganga",
        "summary": "Primary northern Indian river highway carrying grain barges, Kashi silk, and Magadh river patrols from the Himalayas past Prayagraj, Kashi, Patna, and Bhagalpur to Bengal.",
        "labelAt": [26.15, 81.20],
        "pts": [[30.9, 78.9], [29.9, 78.2], [29.17, 78.02], [28.3, 78.6], [27.05, 79.92], [26.4, 80.5], [25.44, 81.85], [25.32, 83.01], [25.61, 85.14], [25.24, 86.96], [24.8, 87.9], [23.8, 88.6], [22.3, 88.2]],
    },
    {
        "id": "yamuna",
        "name": "Yamuna",
        "citations": "Yamunā (यमुना); Jomanes (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#yamuna",
        "summary": "Great western tributary of the Ganga flowing south past Mathura to meet the Ganga at Prayagraj.",
        "labelAt": [26.75, 78.15],
        "pts": [[31.0, 78.4], [29.8, 77.5], [28.6, 77.2], [27.49, 77.67], [26.8, 78.6], [26.1, 79.8], [25.44, 81.85]],
    },
    {
        "id": "sona",
        "name": "Son River",
        "citations": "Śoṇa / Hiraṇyavāha (शोण); Erannoboas (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#son-river",
        "summary": "Major southern tributary that met the Ganga right beside ancient Patna, forming the capital's natural western moat.",
        "labelAt": [24.65, 83.75],
        "pts": [[22.7, 81.7], [23.6, 81.3], [24.4, 82.6], [24.8, 84.1], [25.58, 85.08]],
    },
    {
        "id": "sarayu",
        "name": "Ghaghara",
        "citations": "Sarayū (सरयू)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#ghaghara",
        "summary": "Northern Himalayan tributary draining Awadh and eastern Uttar Pradesh into the Ganga west of Patna.",
        "labelAt": [27.35, 81.35],
        "pts": [[29.2, 81.1], [28.2, 81.3], [27.4, 81.6], [26.7, 82.6], [26.25, 83.75], [25.75, 84.7]],
    },
    {
        "id": "rapti",
        "name": "Rapti River",
        "citations": "Aciravatī (अचिरवती)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#rapti-river",
        "summary": "River flowing directly past Shravasti and the Mauryan famine-relief granary at Gorakhpur into the Ghaghara.",
        "labelAt": [27.15, 82.95],
        "pts": [[28.1, 81.85], [27.51, 82.05], [27.15, 82.75], [26.75, 83.35], [26.52, 83.49], [26.25, 83.75]],
    },
    {
        "id": "gandaki",
        "name": "Gandak River",
        "citations": "Gaṇḍakī / Sadānīrā (गण्डकी); Kondochates (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#gandak-river",
        "summary": "Perennial Himalayan river flowing past Kushinagar and Vaishali to join the Ganga directly opposite Patna.",
        "labelAt": [26.95, 84.65],
        "pts": [[28.1, 83.85], [27.45, 83.95], [26.85, 84.25], [26.3, 84.85], [25.99, 85.13], [25.67, 85.18]],
    },
    {
        "id": "sindhu",
        "name": "Indus",
        "citations": "Sindhu (सिन्धु); Indos (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/hund/",
        "summary": "Great western frontier river crossed by Alexander's pontoon bridge at Hund in 326 BCE and sailed down to the delta in Sindh in 325 BCE.",
        "labelAt": [29.40, 70.15],
        "pts": [[34.9, 75.5], [35.4, 74.6], [34.86, 72.83], [34.25, 72.70], [33.90, 72.24], [32.9, 71.5], [31.8, 70.9], [30.5, 70.8], [29.2, 70.6], [27.7, 68.85], [26.4, 68.0], [25.39, 68.37], [24.0, 67.5]],
    },
    {
        "id": "kubha",
        "name": "Kabul River",
        "citations": "Kubhā (कुभा); Kophes (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#kabul-river",
        "summary": "Northwestern invasion corridor flowing from the Kabul basin past Bajaur and Peshawar into the Indus near Hund.",
        "labelAt": [34.28, 70.10],
        "pts": [[34.55, 69.20], [34.50, 69.85], [34.43, 70.45], [34.25, 71.25], [34.15, 71.74], [33.90, 72.24]],
    },
    {
        "id": "suvastu",
        "name": "Swat River",
        "citations": "Suvāstu (सुवास्तु); Soastos (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#swat-river",
        "summary": "Mountain river draining the Swat valley past Queen Cleophis's stronghold at Swat Fort into the Kabul River near Peshawar.",
        "labelAt": [34.95, 72.28],
        "pts": [[35.30, 72.55], [34.95, 72.35], [34.72, 72.10], [34.42, 71.85], [34.15, 71.74]],
    },
    {
        "id": "vitasta",
        "name": "Jhelum River",
        "citations": "Vitastā (वितस्ता); Hydaspes (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/porus-kingdom/",
        "summary": "First of the Five Rivers, flowing from Kashmir past Porus's Kingdom and its monsoon battleground into the Chenab.",
        "labelAt": [32.95, 73.15],
        "pts": [[34.08, 74.79], [34.2, 73.8], [33.5, 73.6], [32.93, 73.73], [32.2, 72.9], [31.2, 72.15]],
    },
    {
        "id": "asikni",
        "name": "Chenab River",
        "citations": "Asiknī (असिक्नी); Acesines (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#chenab-river",
        "summary": "Second of the Five Rivers, surging past Sialkot and collecting the Jhelum, Ravi, and Sutlej before joining the Indus.",
        "labelAt": [32.15, 73.85],
        "pts": [[32.9, 76.4], [32.7, 74.8], [32.2, 73.9], [31.2, 72.15], [29.9, 71.2], [29.2, 70.6]],
    },
    {
        "id": "parushni",
        "name": "Ravi River",
        "citations": "Paruṣṇī / Irāvatī (परुष्णी); Hydraotes (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#ravi-river",
        "summary": "Central Punjab river flowing past the Lahore plains and Multan Republics into the Chenab.",
        "labelAt": [31.38, 73.85],
        "pts": [[32.55, 76.12], [32.35, 75.55], [31.90, 74.95], [31.55, 74.35], [31.05, 73.15], [30.60, 71.85]],
    },
    {
        "id": "vipasa",
        "name": "Beas River",
        "citations": "Vipāśā (विपाशा); Hyphasis (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/beas-river/",
        "summary": "Fourth of the Five Rivers, descending from Kullu to the famous 326 BCE mutiny camp where Alexander's army refused to march east against Magadh.",
        "labelAt": [31.55, 75.75],
        "pts": [[32.2, 77.1], [31.96, 77.11], [31.9, 76.0], [31.70, 75.50], [31.1, 74.9]],
    },
    {
        "id": "shutudri",
        "name": "Sutlej River",
        "citations": "Śutudrī (शुतुद्री); Hesidrus (Greek)",
        "theater": "subcontinent",
        "where_url": "/projects/starkodds/chanakya/where/#sutlej-river",
        "summary": "Easternmost of the Five Rivers, meeting the Beas and sweeping southwest toward Multan and the Indus confluence.",
        "labelAt": [30.65, 75.45],
        "pts": [[31.8, 78.5], [31.3, 77.2], [31.0, 76.2], [31.1, 74.9], [30.2, 73.6], [29.4, 71.5]],
    },
    {
        "id": "euphrates",
        "name": "Euphrates",
        "citations": "Euphrates (Greek & Classical)",
        "theater": "western",
        "where_url": "/projects/starkodds/chanakya/where/babylon/",
        "summary": "Great Mesopotamian river running from northern Syria directly through Babylon to the Persian Gulf.",
        "labelAt": [33.8, 41.8],
        "pts": [[37.2, 38.0], [36.0, 38.6], [35.2, 40.3], [34.2, 42.3], [33.3, 43.8], [32.54, 44.42], [31.2, 46.1], [30.0, 48.4]],
    },
    {
        "id": "tigris",
        "name": "Tigris",
        "citations": "Tigris (Greek & Classical)",
        "theater": "western",
        "where_url": "/projects/starkodds/chanakya/where/babylon/",
        "summary": "Twin river of Mesopotamia running parallel to the Euphrates past the royal roads connecting Babylon and Persia.",
        "labelAt": [34.6, 44.5],
        "pts": [[37.4, 40.2], [36.3, 43.1], [34.8, 43.7], [33.3, 44.4], [32.2, 46.1], [31.0, 47.4], [30.0, 48.4]],
    },
    {
        "id": "tamra-stream",
        "name": "Tamra Stream",
        "citations": "Tamrā / Tamra Nala",
        "theater": "local",
        "where_url": "/projects/starkodds/chanakya/where/taxila/#taxila-tamra-stream",
        "summary": "Small perennial stream skirting Taxila's ancient city mound, used as a water source and landmark in Taxila scenes (highlighted at Taxila).",
        "highlight_slug": "taxila",
        "labelAt": None,
        "pts": [],
    },
]


# 9 Highways & Campaign Corridors using new Script-Name slugs
HIGHWAYS_DATA: List[Dict[str, Any]] = [
    {
        "id": "uttarapatha",
        "name": "Grand Trunk Road (Northern Royal Highway)",
        "theater": "subcontinent",
        "description": "The great 1,800 km continental trunk road linking Kabul, Peshawar, and Taxila across the Punjab rivers and the Ganga-Yamuna Doab (Hastinapur, Kannauj, Prayagraj) to Patna, Bhagalpur, and Tamluk.",
        "stops": [
            "kabul",
            "bajaur",
            "peshawar",
            "hund",
            "taxila",
            "porus-kingdom",
            "sialkot",
            "beas-river",
            "hastinapur",
            "kannauj",
            "prayagraj",
            "kashi",
            "patna",
            "bhagalpur",
            "tamluk",
        ],
    },
    {
        "id": "western-imperial-road",
        "name": "Western Imperial Road (Macedonia to Taxila)",
        "theater": "western",
        "description": "Transcontinental campaign and diplomatic axis connecting Macedonia, Ipsus, Syria, Babylon, and Persia through Herat and Balkh over the Hindu Kush to Kabul, Peshawar, and Taxila.",
        "stops": [
            "macedonia",
            "ipsus",
            "syria",
            "babylon",
            "persia",
            "herat",
            "balkh",
            "kabul",
            "peshawar",
            "taxila",
        ],
    },
    {
        "id": "alexander-gedrosian-return",
        "name": "Indus Fleet & Balochistan Return Corridor",
        "theater": "western",
        "description": "Alexander's 326-324 BCE southward river campaign from Taxila and Porus's Kingdom through Multan Republics to Sindh, followed by the catastrophic retreat across Balochistan and Southern Iran to Persia and Babylon.",
        "stops": [
            "taxila",
            "porus-kingdom",
            "multan-republics",
            "sindh",
            "balochistan",
            "southern-iran",
            "persia",
            "babylon",
        ],
    },
    {
        "id": "ganga-river-corridor",
        "name": "Ganga River Corridor",
        "theater": "subcontinent",
        "description": "Magadh's commercial artery carrying grain barges, Kashi silk, and imperial tax patrols from Prayagraj and Kashi through Patna and Vaishali to Bhagalpur and Tamluk.",
        "stops": [
            "prayagraj",
            "kashi",
            "patna",
            "vaishali",
            "bhagalpur",
            "tamluk",
        ],
    },
    {
        "id": "himalayan-frontier-route",
        "name": "Kashmir-Taxila & Himalayan Route",
        "theater": "subcontinent",
        "description": "Northern foothill and mountain passes linking Taxila, Poonch, Kashmir, Kullu, Himalayan Foothills, and Nepal.",
        "stops": [
            "taxila",
            "poonch",
            "kashmir",
            "kullu",
            "himalayan-foothills",
            "nepal",
        ],
    },
    {
        "id": "southern-avanti-route",
        "name": "Southern Trade Road (Patna to Ujjain, Bharuch & Girnar)",
        "theater": "subcontinent",
        "description": "Overland corridor linking Patna and Kashi across the Vindhya Forests to Ujjain, Bharuch, and the Girnar reservoir in Saurashtra.",
        "stops": [
            "patna",
            "kashi",
            "vindhya-forests",
            "ujjain",
            "bharuch",
            "girnar",
        ],
    },
    {
        "id": "sub-himalayan-northern-loop",
        "name": "Northern Caravan & Granary Loop",
        "theater": "subcontinent",
        "description": "Northern Gangetic caravan and monastic circuit linking Rajgir and Patna through Vaishali, Kushinagar, Gorakhpur, and Shravasti.",
        "stops": [
            "rajgir",
            "patna",
            "vaishali",
            "kushinagar",
            "gorakhpur",
            "shravasti",
            "kashi",
        ],
    },
    {
        "id": "eastern-kalinga-road",
        "name": "Eastern Kalinga & Coastal Branch",
        "theater": "subcontinent",
        "description": "Southeastern imperial road linking Patna and Rajgir to Kalinga and the eastern maritime port of Tamluk.",
        "stops": [
            "patna",
            "rajgir",
            "kalinga",
            "tamluk",
        ],
    },
    {
        "id": "southern-jain-route",
        "name": "Southern Migration Corridor (Patna to Shravanabelagola)",
        "theater": "subcontinent",
        "description": "Long southern Deccan track associated in Jain chronicles with Acharya Bhadrabahu and Chandragupta Maurya's journey south during the twelve-year famine.",
        "stops": [
            "patna",
            "vindhya-forests",
            "ujjain",
            "shravanabelagola",
        ],
    },
]


def sync_raw_dictionary_entries(d: Dict[str, Any]) -> Tuple[int, int]:
    """Keep top-level old_to_new_dictionary.json['entries'] 100% synced with locked Script Names."""
    raw_entries: Dict[str, Any] = d.get("entries", {})
    updates: Dict[str, Dict[str, Any]] = {
        "Paurava Kingdom": {
            "modern_spelling": "Porus's Kingdom",
            "display_short": "Porus's Kingdom",
            "spoken_indian_english": "Porus's Kingdom",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Porus's Kingdom.",
        },
        "Mālava": {
            "modern_spelling": "Multan Republics",
            "display_short": "Multan Republics",
            "spoken_indian_english": "Multan Republics",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Multan Republics.",
        },
        "Kṣudraka": {
            "modern_spelling": "Multan Republics",
            "display_short": "Multan Republics",
            "spoken_indian_english": "Multan Republics",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Multan Republics.",
        },
        "Mālava-Kṣudraka": {
            "modern_spelling": "Multan Republics",
            "display_short": "Multan Republics",
            "spoken_indian_english": "Multan Republics",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Multan Republics.",
        },
        "Patala (Indus Delta)": {
            "modern_spelling": "Sindh",
            "display_short": "Sindh",
            "spoken_indian_english": "Sindh",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Sindh.",
        },
        "Gedrosia": {
            "modern_spelling": "Balochistan",
            "display_short": "Balochistan",
            "spoken_indian_english": "Balochistan",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Balochistan.",
        },
        "Himavatkūṭa": {
            "modern_spelling": "Himalayan Foothills",
            "display_short": "Himalayan Foothills",
            "spoken_indian_english": "Himalayan Foothills",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Himalayan Foothills.",
        },
        "Rechna Doab": {
            "modern_spelling": "Ravi-Chenab Plains",
            "display_short": "Ravi-Chenab Plains",
            "spoken_indian_english": "Ravi-Chenab Plains",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Ravi-Chenab Plains.",
        },
        "Araṭṭa": {
            "modern_spelling": "Western Punjab Plains",
            "display_short": "Western Punjab Plains",
            "spoken_indian_english": "Western Punjab Plains",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Western Punjab Plains.",
        },
        "Nysa": {
            "modern_spelling": "Bajaur",
            "display_short": "Bajaur",
            "modern_reference": "Bajaur (foot of Koh-i-Mor, KP, Pakistan), frontier hill city encountered by Alexander",
            "spoken_indian_english": "Bajaur",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Bajaur (replacing Greek Nysa).",
        },
        "Embolima": {
            "modern_spelling": "Tarbela",
            "display_short": "Tarbela",
            "modern_reference": "Upper Tarbela / Amb-Darband stretch of the Indus below Pir-Sar Peak",
            "spoken_indian_english": "Tarbela",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Tarbela (replacing Greek Embolima).",
        },
        "Kośala": {
            "modern_spelling": "Awadh",
            "display_short": "Awadh",
            "modern_reference": "Awadh (eastern-central Uttar Pradesh, India), centered on Shravasti and Ayodhya",
            "spoken_indian_english": "Awadh",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Awadh.",
        },
        "Śrāvastī (Kośala)": {
            "modern_spelling": "Shravasti",
            "display_short": "Shravasti",
            "spoken_indian_english": "Shravasti",
            "spoken_action": "keep",
            "spoken_note": "Locked Script Name: Shravasti.",
        },
        "Abhisāra": {
            "modern_spelling": "Poonch",
            "display_short": "Poonch",
            "spoken_indian_english": "Poonch",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Poonch.",
        },
        "Abhisara Kingdom": {
            "modern_spelling": "Poonch",
            "display_short": "Poonch",
            "spoken_indian_english": "Poonch",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Poonch.",
        },
        "Tamrā": {
            "modern_spelling": "Tamra Stream",
            "display_short": "Tamra Stream",
            "spoken_indian_english": "Tamra Stream",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Tamra Stream (replacing Tamra Nadi / Tamra Nala).",
        },
        "Kekaya": {
            "modern_spelling": "Kekaya",
            "display_short": "Kekaya",
            "modern_reference": "Chaj Doab (Sargodha-Shahpur region), Punjab, Pakistan (epic & 1991 TV serial)",
            "spoken_indian_english": "Kekaya",
            "spoken_action": "keep",
            "spoken_note": "Encyclopedia provenance entry (Doordarshan 1991 TV serial); historical northwestern geopolitics are anchored to Poonch.",
        },
    }

    updated_count = 0
    for key, patch in updates.items():
        if key in raw_entries and isinstance(raw_entries[key], dict):
            ent = raw_entries[key]
            for pk, pv in patch.items():
                ent[pk] = pv
            if ent.get("modern_reference"):
                ent["display_with_context"] = f"{ent['display_short']} ({ent['modern_reference']})"
            updated_count += 1

    new_entries: Dict[str, Dict[str, Any]] = {
        "Malaya (Himalayan state)": {
            "canonical_iast": "Malaya (Himalayan state)",
            "devanagari": "मलय",
            "category": "place",
            "modern_spelling": "Northern Hill State",
            "modern_reference": "Mandi / Kangra hill belt, Himachal Pradesh (literary Malaya in Mudrarakshasa)",
            "display_short": "Northern Hill State",
            "display_with_context": "Northern Hill State (Mandi / Kangra hill belt, Himachal Pradesh)",
            "textbook_aliases": ["Malaya", "Malaya Hills"],
            "disambiguation_note": "Distinct from South India's Malaya hills (Western Ghats).",
            "spoken_indian_english": "Northern Hill State",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Northern Hill State (placed near Mandi, Himachal Pradesh).",
        },
        "Macedonia (Pella)": {
            "canonical_iast": "Macedonia (Pella)",
            "devanagari": None,
            "category": "place",
            "modern_spelling": "Macedonia",
            "modern_reference": "Pella (Central Macedonia), Northern Greece",
            "display_short": "Macedonia",
            "display_with_context": "Macedonia (Pella, Northern Greece)",
            "textbook_aliases": ["Macedonia", "Pella"],
            "disambiguation_note": None,
            "spoken_indian_english": "Macedonia",
            "spoken_action": "keep",
            "spoken_note": "Western origin hub on the /where/ map.",
        },
        "Ipsus (Phrygia)": {
            "canonical_iast": "Ipsus (Phrygia)",
            "devanagari": None,
            "category": "place",
            "modern_spelling": "Ipsus",
            "modern_reference": "Afyonkarahisar plains (Phrygia), Central Turkey",
            "display_short": "Ipsus",
            "display_with_context": "Ipsus (Central Anatolia, 301 BCE battlefield)",
            "textbook_aliases": ["Ipsus", "Phrygia"],
            "disambiguation_note": None,
            "spoken_indian_english": "Ipsus",
            "spoken_action": "keep",
            "spoken_note": "Anatolian battlefield decided by Chandragupta's 500 treaty elephants.",
        },
        "Syria (Triparadisus & Antioch)": {
            "canonical_iast": "Syria (Triparadisus & Antioch)",
            "devanagari": None,
            "category": "place",
            "modern_spelling": "Syria",
            "modern_reference": "Northern Levant (Orontes Valley / Antakya), Syria / Turkey",
            "display_short": "Syria",
            "display_with_context": "Syria (Northern Levant, Diadochi western front)",
            "textbook_aliases": ["Syria", "Triparadisus", "Antioch"],
            "disambiguation_note": None,
            "spoken_indian_english": "Syria",
            "spoken_action": "keep",
            "spoken_note": "Western Seleucid theatre.",
        },
        "Babylon": {
            "canonical_iast": "Babylon",
            "devanagari": None,
            "category": "place",
            "modern_spelling": "Babylon",
            "modern_reference": "Hillah (Euphrates bank), Central Iraq",
            "display_short": "Babylon",
            "display_with_context": "Babylon (Central Iraq, Euphrates bank)",
            "textbook_aliases": ["Babylon", "Babylonia"],
            "disambiguation_note": None,
            "spoken_indian_english": "Babylon",
            "spoken_action": "keep",
            "spoken_note": "Imperial capital where Alexander died (323 BCE) and Seleucus ruled.",
        },
        "Aria (Artacoana)": {
            "canonical_iast": "Aria (Artacoana)",
            "devanagari": None,
            "category": "place",
            "modern_spelling": "Herat",
            "modern_reference": "Herat (Hari Rud valley), Western Afghanistan",
            "display_short": "Herat",
            "display_with_context": "Herat (Western Afghanistan)",
            "textbook_aliases": ["Aria", "Artacoana", "Herat"],
            "disambiguation_note": None,
            "spoken_indian_english": "Herat",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Herat (replacing classical Aria).",
        },
        "Śravaṇabeḷagoḷa": {
            "canonical_iast": "Śravaṇabeḷagoḷa",
            "devanagari": "श्रवणबेलगोला",
            "category": "place",
            "modern_spelling": "Shravanabelagola",
            "modern_reference": "Shravanabelagola (Hassan district), Karnataka, India",
            "display_short": "Shravanabelagola",
            "display_with_context": "Shravanabelagola (Karnataka, India)",
            "textbook_aliases": ["Shravanabelagola", "Sravanabelagola", "Chandragiri"],
            "disambiguation_note": None,
            "spoken_indian_english": "Shravanabelagola",
            "spoken_action": "keep",
            "spoken_note": "Southern Jain hill sanctuary in Karnataka.",
        },
        "Yamunā": {
            "canonical_iast": "Yamunā",
            "devanagari": "यमुना",
            "category": "river",
            "modern_spelling": "Yamuna",
            "modern_reference": "Major northern Indian river meeting the Ganga at Prayagraj",
            "display_short": "Yamuna",
            "display_with_context": "Yamuna (major Ganga tributary)",
            "textbook_aliases": ["Yamuna", "Jomanes"],
            "disambiguation_note": None,
            "spoken_indian_english": "Yamuna",
            "spoken_action": "keep",
            "spoken_note": "Living modern river name.",
        },
        "Sarayū": {
            "canonical_iast": "Sarayū",
            "devanagari": "सरयू",
            "category": "river",
            "modern_spelling": "Ghaghara",
            "modern_reference": "Ghaghara river draining Awadh into the Ganga",
            "display_short": "Ghaghara",
            "display_with_context": "Ghaghara (ancient Sarayu river)",
            "textbook_aliases": ["Sarayu", "Ghaghara"],
            "disambiguation_note": None,
            "spoken_indian_english": "Ghaghara",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Ghaghara.",
        },
        "Euphrates": {
            "canonical_iast": "Euphrates",
            "devanagari": None,
            "category": "river",
            "modern_spelling": "Euphrates",
            "modern_reference": "Mesopotamian river flowing past Babylon to the Persian Gulf",
            "display_short": "Euphrates",
            "display_with_context": "Euphrates (Mesopotamian river past Babylon)",
            "textbook_aliases": ["Euphrates"],
            "disambiguation_note": None,
            "spoken_indian_english": "Euphrates",
            "spoken_action": "keep",
            "spoken_note": "Western map river anchoring Babylon.",
        },
        "Tigris": {
            "canonical_iast": "Tigris",
            "devanagari": None,
            "category": "river",
            "modern_spelling": "Tigris",
            "modern_reference": "Twin Mesopotamian river running parallel to the Euphrates",
            "display_short": "Tigris",
            "display_with_context": "Tigris (Mesopotamian river)",
            "textbook_aliases": ["Tigris"],
            "disambiguation_note": None,
            "spoken_indian_english": "Tigris",
            "spoken_action": "keep",
            "spoken_note": "Western map river anchoring Mesopotamia.",
        },
        "Dakṣiṇāpatha": {
            "canonical_iast": "Dakṣiṇāpatha",
            "devanagari": "दक्षिणापथ",
            "category": "river_or_route",
            "modern_spelling": "Southern Trade Road",
            "modern_reference": "Overland corridor linking Patna and Kashi across the Vindhya Forests to Ujjain, Bharuch, and Girnar",
            "display_short": "Southern Trade Road",
            "display_with_context": "Southern Trade Road (ancient Dakshinapatha)",
            "textbook_aliases": ["Dakshinapatha", "Daksinapatha"],
            "disambiguation_note": None,
            "spoken_indian_english": "Southern Trade Road",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Southern Trade Road (replacing Sanskrit Dakshinapatha).",
        },
        "Achaemenid Royal Road": {
            "canonical_iast": "Achaemenid Royal Road",
            "devanagari": None,
            "category": "river_or_route",
            "modern_spelling": "Western Imperial Road",
            "modern_reference": "Transcontinental campaign and diplomatic axis connecting Macedonia, Syria, Babylon, Persia, Herat, Balkh, Kabul, and Taxila",
            "display_short": "Western Imperial Road",
            "display_with_context": "Western Imperial Road (Macedonia to Taxila)",
            "textbook_aliases": ["Persian Royal Road", "Achaemenid Royal Road"],
            "disambiguation_note": None,
            "spoken_indian_english": "Western Imperial Road",
            "spoken_action": "replace",
            "spoken_note": "Locked Script Name: Western Imperial Road.",
        },
        "Antaḥpura": {
            "canonical_iast": "Antaḥpura",
            "devanagari": "अन्तःपुर",
            "category": "place",
            "modern_spelling": "Dhanananda's Private Chambers",
            "modern_reference": "Inner private royal quarters inside Patna's Royal Palace",
            "display_short": "Dhanananda's Private Chambers",
            "display_with_context": "Dhanananda's Private Chambers (inner palace quarters in Patna)",
            "textbook_aliases": ["Antahpura"],
            "disambiguation_note": None,
            "spoken_indian_english": "Dhanananda's Private Chambers",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Antahpura.",
        },
        "Āyudhāgāra": {
            "canonical_iast": "Āyudhāgāra",
            "devanagari": "आयुधागार",
            "category": "place",
            "modern_spelling": "War Chamber & Armory",
            "modern_reference": "Imperial war room and weapons store inside Patna's Royal Palace",
            "display_short": "War Chamber & Armory",
            "display_with_context": "War Chamber & Armory (Patna palace armory)",
            "textbook_aliases": ["Ayudhagara"],
            "disambiguation_note": None,
            "spoken_indian_english": "War Chamber & Armory",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Ayudhagara.",
        },
        "Nāṭyaśālā": {
            "canonical_iast": "Nāṭyaśālā",
            "devanagari": "नाट्यशाला",
            "category": "place",
            "modern_spelling": "Dance Hall & Courtesan Quarter",
            "modern_reference": "Performance hall and aristocratic courtesan quarter in Patna",
            "display_short": "Dance Hall & Courtesan Quarter",
            "display_with_context": "Dance Hall & Courtesan Quarter (Patna performance district)",
            "textbook_aliases": ["Natyashala", "Ganika-vata"],
            "disambiguation_note": None,
            "spoken_indian_english": "Dance Hall & Courtesan Quarter",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Natyashala.",
        },
        "Paścima Dvāra": {
            "canonical_iast": "Paścima Dvāra",
            "devanagari": "पश्चिम द्वार",
            "category": "place",
            "modern_spelling": "Western Trade Gate",
            "modern_reference": "Fortified western gate of Patna overlooking the Son river approach",
            "display_short": "Western Trade Gate",
            "display_with_context": "Western Trade Gate (Patna Son river entrance)",
            "textbook_aliases": ["Pascima Dvara", "Pashchima Dwara"],
            "disambiguation_note": None,
            "spoken_indian_english": "Western Trade Gate",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Pascima Dvara.",
        },
        "Dakṣiṇa Dvāra": {
            "canonical_iast": "Dakṣiṇa Dvāra",
            "devanagari": "दक्षिण द्वार",
            "category": "place",
            "modern_spelling": "Southern Highway Gate",
            "modern_reference": "Main southern timber-and-brick city gate of Patna opening toward Rajgir",
            "display_short": "Southern Highway Gate",
            "display_with_context": "Southern Highway Gate (Patna southern city gate)",
            "textbook_aliases": ["Dakshina Dvara", "Daksina Dvara"],
            "disambiguation_note": None,
            "spoken_indian_english": "Southern Highway Gate",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Dakshina Dvara.",
        },
        "Madhuśālā (Patna)": {
            "canonical_iast": "Madhuśālā",
            "devanagari": "मधुशाला",
            "category": "place",
            "modern_spelling": "Patna Tavern",
            "modern_reference": "Riverfront tavern and night alley in Patna frequented by guards, dockworkers, and informants",
            "display_short": "Patna Tavern",
            "display_with_context": "Patna Tavern (riverfront drinking house in Patna)",
            "textbook_aliases": ["Patna Madhushala"],
            "disambiguation_note": None,
            "spoken_indian_english": "Patna Tavern",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Patna's Madhushala.",
        },
        "Śmaśāna": {
            "canonical_iast": "Śmaśāna",
            "devanagari": "श्मशान",
            "category": "place",
            "modern_spelling": "Cremation Grounds",
            "modern_reference": "Downstream Ganga cremation grounds outside Patna",
            "display_short": "Cremation Grounds",
            "display_with_context": "Cremation Grounds (downstream Ganga edge outside Patna)",
            "textbook_aliases": ["Shmashana", "Smasana"],
            "disambiguation_note": None,
            "spoken_indian_english": "Cremation Grounds",
            "spoken_action": "replace",
            "spoken_note": "Plain everyday English for Shmashana.",
        },
    }

    added_count = 0
    for key, val in new_entries.items():
        if key not in raw_entries:
            added_count += 1
        raw_entries[key] = val

    d["entries"] = raw_entries
    if "total_entries" in d:
        d["total_entries"] = len(raw_entries)
    if "entry_count" in d:
        d["entry_count"] = len(raw_entries)
    return updated_count, added_count


# Sync dictionary["glossary_concordance"] AND dictionary["entries"] for 100% consistency
def sync_glossary_concordance() -> Dict[str, Dict[str, Any]]:
    d = json.loads(DICT_JSON.read_text(encoding="utf-8"))
    raw_upd, raw_add = sync_raw_dictionary_entries(d)
    gc = d["glossary_concordance"]
    entries: List[Dict[str, Any]] = gc["entries"]

    # 1. Rename the shortened Script Names & merge Abhisara Kingdom + Poonch, Kashmir -> Poonch
    renames: Dict[str, Tuple[str, str, str]] = {
        "king-porus-s-kingdom-on-the-jhelum": ("Porus's Kingdom", "porus-kingdom", "/projects/starkodds/chanakya/where/porus-kingdom/"),
        "the-punjab-republics-near-multan": ("Multan Republics", "multan-republics", "/projects/starkodds/chanakya/where/multan-republics/"),
        "the-indus-river-delta-in-sindh": ("Sindh", "sindh", "/projects/starkodds/chanakya/where/sindh/"),
        "the-balochistan-desert": ("Balochistan", "balochistan", "/projects/starkodds/chanakya/where/balochistan/"),
        "the-himalayan-foothills": ("Himalayan Foothills", "himalayan-foothills", "/projects/starkodds/chanakya/where/himalayan-foothills/"),
        "the-plains-between-the-ravi-and-chenab": ("Ravi-Chenab Plains", "ravi-chenab-plains", "/projects/starkodds/chanakya/where/ravi-chenab-plains/"),
        "western-punjab-horse-plains": ("Western Punjab Plains", "western-punjab-plains", "/projects/starkodds/chanakya/where/western-punjab-plains/"),
        "the-northern-hill-state": ("Northern Hill State", "northern-hill-state", "/projects/starkodds/chanakya/where/northern-hill-state/"),
        "a-frontier-mountain-town-near-kabul": ("Bajaur", "bajaur", "/projects/starkodds/chanakya/where/bajaur/"),
        "the-river-supply-town-below-pir-sar": ("Tarbela", "tarbela", "/projects/starkodds/chanakya/where/tarbela/"),
        "kosala": ("Awadh", "awadh", "/projects/starkodds/chanakya/where/awadh/"),
        "poonch-kashmir": ("Poonch", "poonch", "/projects/starkodds/chanakya/where/poonch/"),
        "tamra-nadi": ("Tamra Stream", "tamra-stream", "/projects/starkodds/chanakya/where/taxila/#taxila-tamra-stream"),
    }

    # Drop duplicate Abhisara Kingdom entry (merging its legacy anchors into Poonch)
    abhisara_anchors: List[str] = []
    abhisara_variants: List[Dict[str, Any]] = []
    kept_entries: List[Dict[str, Any]] = []
    for e in entries:
        if e.get("slug") == "abhisara-kingdom" and e.get("type_section") == "Places":
            abhisara_anchors.extend(e.get("legacy_anchors", []))
            abhisara_anchors.append("abhisara-kingdom")
            abhisara_variants.extend(e.get("citation_variants", []))
            continue
        kept_entries.append(e)
    entries = kept_entries

    for e in entries:
        eslug = e.get("slug", "")
        if eslug in renames:
            new_name, new_slug, new_url = renames[eslug]
            la = list(e.get("legacy_anchors", []))
            if eslug not in la and eslug != new_slug:
                la.append(eslug)
            if new_slug == "poonch":
                for a in abhisara_anchors:
                    if a not in la and a != new_slug:
                        la.append(a)
                e["meaning"] = "Mountain kingdom in the Poonch-Rajouri hills between Taxila and Kashmir ruled by King Abhisar."
                e["rationale"] = "Uses the modern regional name Poonch consistently across scripts and the map rather than classical Abhisara."
            elif new_slug == "bajaur":
                e["meaning"] = "Oligarchic frontier mountain city near Koh-i-Mor (modern Bajaur, KP, Pakistan) whose elders parleyed with Alexander before he crossed into Swat."
                e["rationale"] = "Replaces the one-off Greek name Nysa with its strongest modern geographic match, Bajaur."
            elif new_slug == "tarbela":
                e["meaning"] = "Upper Indus riverbank supply town below Pir-Sar Peak (historic Amb-Darband, now beneath the upper Tarbela reservoir) fortified by Craterus during the 326 BCE siege."
                e["rationale"] = "Anchors classical Embolima to the recognizable modern Tarbela stretch of the upper Indus."
            elif new_slug == "awadh":
                e["meaning"] = "Major ancient Gangetic kingdom covering modern Awadh in eastern-central Uttar Pradesh, centered on Shravasti and Ayodhya."
                e["rationale"] = "Uses the familiar modern regional name Awadh for classical Kosala."
            elif new_slug == "northern-hill-state":
                e["meaning"] = "Northern Himalayan principality allied with Prince Malay in the Mudrarakshasa (placed near Mandi / Kangra in Himachal Pradesh; distinct from South India's Malaya hills)."
                e["rationale"] = "Avoids confusion with South India's Malaya hills while reflecting its disputed literary geography in the play."
            elif new_slug == "tamra-stream":
                e["meaning"] = "Small perennial stream flowing beside ancient Taxila (Bhir Mound) in northern Punjab, Pakistan."
                e["rationale"] = "Pairs authentic Tamra with plain English Stream so listeners immediately picture Taxila's local stream."
            e["consolidated_name"] = new_name
            e["slug"] = new_slug
            e["detail_url"] = new_url
            e["legacy_anchors"] = sorted(set(la))

        # Keep Beas River cleanly pointed to the Rivers filter (Beas Mutiny Camp owns /where/beas-river/)
        if e.get("slug") == "beas-river" and e.get("type_section") == "Rivers & Routes":
            e["detail_url"] = "/projects/starkodds/chanakya/where/#rivers"
        # Ensure already-renamed tamra-stream keeps its exact anchor URL and rationale
        if e.get("slug") == "tamra-stream":
            e["consolidated_name"] = "Tamra Stream"
            e["detail_url"] = "/projects/starkodds/chanakya/where/taxila/#taxila-tamra-stream"
            e["meaning"] = "Small perennial stream flowing beside ancient Taxila (Bhir Mound) in northern Punjab, Pakistan."
            e["rationale"] = "Pairs authentic Tamra with plain English Stream so listeners immediately picture Taxila's local stream."
            la_ts = list(e.get("legacy_anchors", []))
            if "tamra-nadi" not in la_ts:
                la_ts.append("tamra-nadi")
            e["legacy_anchors"] = sorted(set(la_ts))

        # Rewrite ANY old /where/<old>/ URL inside detail_url to /where/<new>/
        du = e.get("detail_url") or ""
        if "/projects/starkodds/chanakya/where/" in du and not du.endswith("/where/") and "#" not in du:
            tail = du.rstrip("/").split("/")[-1]
            if tail in OLD_TO_NEW_SLUG:
                e["detail_url"] = f"/projects/starkodds/chanakya/where/{OLD_TO_NEW_SLUG[tail]}/"

    # 2. Add the 6 new travel hubs (Places) & 4 extra map rivers (Rivers & Routes) if absent
    existing_slugs = {e["slug"] for e in entries}
    new_glossary_entries: List[Dict[str, Any]] = [
        {
            "consolidated_name": "Macedonia",
            "slug": "macedonia",
            "legacy_anchors": ["macedonia-pella", "pella"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/macedonia/",
            "citation_variants": [
                {"name": "Macedonia / Pella (Greek)", "devanagari": "", "sources": ["SRC-013", "SRC-015", "SRC-053", "SRC-054"]},
            ],
            "meaning": "Northern Greek kingdom and royal capital at Pella from which Alexander launched his eastward campaign to the Indus.",
            "rationale": "Anchors the western origin point of Alexander's invasion on the Macedonia-to-Bengal map.",
        },
        {
            "consolidated_name": "Ipsus",
            "slug": "ipsus",
            "legacy_anchors": ["ipsus-anatolia", "phrygia"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/ipsus/",
            "citation_variants": [
                {"name": "Ipsus / Phrygia (Greek)", "devanagari": "", "sources": ["SRC-015", "SRC-054", "SRC-055"]},
            ],
            "meaning": "Central Anatolian battlefield (301 BCE) where Seleucus deployed Chandragupta's 500 treaty war elephants to crush Antigonus.",
            "rationale": "Shows the distant geopolitical payoff of Chanakya's 500-elephant Indus treaty.",
        },
        {
            "consolidated_name": "Syria",
            "slug": "syria",
            "legacy_anchors": ["syria-antioch", "triparadisus", "antioch"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/syria/",
            "citation_variants": [
                {"name": "Syria / Triparadisus / Antioch (Greek)", "devanagari": "", "sources": ["SRC-015", "SRC-054", "SRC-055"]},
            ],
            "meaning": "Eastern Mediterranean theatre of the 321 BCE Partition of Triparadisus and Seleucus's later western capital.",
            "rationale": "Explains the two-front western pressure that forced Seleucus to settle with Chandragupta.",
        },
        {
            "consolidated_name": "Babylon",
            "slug": "babylon",
            "legacy_anchors": ["babylonia"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/babylon/",
            "citation_variants": [
                {"name": "Babylon (Greek & Classical)", "devanagari": "", "sources": ["SRC-013", "SRC-015", "SRC-053", "SRC-054"]},
            ],
            "meaning": "Mesopotamian capital on the Euphrates where Alexander died in 323 BCE and Seleucus built his eastern power base.",
            "rationale": "Universally recognizable city anchoring the Partition of Babylon and Seleucus's eastern campaigns.",
        },
        {
            "consolidated_name": "Herat",
            "slug": "herat",
            "legacy_anchors": ["aria", "aria-herat", "artacoana"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/herat/",
            "citation_variants": [
                {"name": "Aria / Artacoana (Greek)", "devanagari": "", "sources": ["SRC-013", "SRC-054", "SRC-055"]},
            ],
            "meaning": "Western Afghan crossroads province in the Hari Rud valley cited in accounts of the 305 BCE Seleucid-Mauryan settlement.",
            "rationale": "Replaces classical Aria with its clear modern Afghan city name, Herat.",
        },
        {
            "consolidated_name": "Shravanabelagola",
            "slug": "shravanabelagola",
            "legacy_anchors": ["sravanabelagola", "chandragiri"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/shravanabelagola/",
            "citation_variants": [
                {"name": "Śravaṇabeḷagoḷa / Chandragiri", "devanagari": "श्रवणबेलगोला", "sources": ["SRC-019", "SRC-053", "SRC-054"]},
            ],
            "meaning": "Granite hill Jain sanctuary in Karnataka associated in Jain tradition with Chandragupta Maurya's abdication and Bhadrabahu's southern migration.",
            "rationale": "Keeps the authentic modern Karnataka place name for Chandragupta's final southern retreat.",
        },
        {
            "consolidated_name": "Yamuna",
            "slug": "yamuna",
            "legacy_anchors": ["jomanes"],
            "type_section": "Rivers & Routes",
            "detail_url": "/projects/starkodds/chanakya/where/#rivers",
            "citation_variants": [
                {"name": "Yamunā", "devanagari": "यमुना", "sources": ["SRC-053", "SRC-056"]},
                {"name": "Jomanes (Greek)", "devanagari": "", "sources": ["SRC-013"]},
            ],
            "meaning": "Major northern Indian river flowing past Mathura to meet the Ganga at Prayagraj.",
            "rationale": "Keeps the living modern river name used across India.",
        },
        {
            "consolidated_name": "Ghaghara",
            "slug": "ghaghara",
            "legacy_anchors": ["sarayu"],
            "type_section": "Rivers & Routes",
            "detail_url": "/projects/starkodds/chanakya/where/#rivers",
            "citation_variants": [
                {"name": "Sarayū", "devanagari": "सरयू", "sources": ["SRC-053", "SRC-056"]},
            ],
            "meaning": "Northern Himalayan tributary flowing through Awadh and collecting the Rapti before entering the Ganga west of Patna.",
            "rationale": "Uses the familiar modern river name on the map while documenting classical Sarayu.",
        },
        {
            "consolidated_name": "Euphrates",
            "slug": "euphrates",
            "legacy_anchors": [],
            "type_section": "Rivers & Routes",
            "detail_url": "/projects/starkodds/chanakya/where/#rivers",
            "citation_variants": [
                {"name": "Euphrates (Greek & Classical)", "devanagari": "", "sources": ["SRC-013", "SRC-015"]},
            ],
            "meaning": "Great Mesopotamian river running from northern Syria directly through Babylon to the Persian Gulf.",
            "rationale": "Anchors Babylon geographically on the Macedonia-to-Bengal map.",
        },
        {
            "consolidated_name": "Tigris",
            "slug": "tigris",
            "legacy_anchors": [],
            "type_section": "Rivers & Routes",
            "detail_url": "/projects/starkodds/chanakya/where/#rivers",
            "citation_variants": [
                {"name": "Tigris (Greek & Classical)", "devanagari": "", "sources": ["SRC-013", "SRC-015"]},
            ],
            "meaning": "Twin Mesopotamian river running parallel to the Euphrates along the royal roads between Babylon and Persia.",
            "rationale": "Completes the Mesopotamian river pair on the full western map.",
        },
        {
            "consolidated_name": "Beas Mutiny Camp",
            "slug": "beas-mutiny-camp",
            "legacy_anchors": ["beas-camp", "hyphasis-camp", "vipasa-camp"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/beas-river/",
            "citation_variants": [
                {"name": "Vipāśā / Hyphasis Mutiny Camp", "devanagari": "विपाशा", "sources": ["SRC-013", "SRC-029", "SRC-053", "SRC-054"]},
            ],
            "meaning": "Monsoon riverbank camp near Gurdaspur / Amritsar in Punjab where Alexander's army mutinied in 326 BCE and refused to cross against Magadh.",
            "rationale": "Separates the historic 326 BCE mutiny camp site from the Beas River channel itself.",
        },
        {
            "consolidated_name": "Kekaya",
            "slug": "kekaya",
            "legacy_anchors": ["kaikeya"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/kekaya/",
            "citation_variants": [
                {"name": "Kekaya (Doordarshan 1991 TV adaptation)", "devanagari": "केकय", "sources": ["SRC-094"]},
                {"name": "Kekaya (Vedic & Epic Punjab tribe)", "devanagari": "केकय", "sources": ["SRC-053"]},
            ],
            "meaning": "Punjab doab realm between the Jhelum and Chenab rivers (modern Sargodha-Shahpur belt), dramatized in the 1991 TV serial in the role historically held by Poonch.",
            "rationale": "Retained on the World Atlas for provenance clarity; historical 4th-century BCE hill diplomacy is anchored to Poonch.",
        },
        {
            "consolidated_name": "Southern Trade Road",
            "slug": "southern-trade-road",
            "legacy_anchors": ["dakshinapatha", "daksinapatha"],
            "type_section": "Rivers & Routes",
            "detail_url": "/projects/starkodds/chanakya/where/#highways",
            "citation_variants": [
                {"name": "Dakṣiṇāpatha", "devanagari": "दक्षिणापथ", "sources": ["SRC-006", "SRC-053", "SRC-054"]},
            ],
            "meaning": "Great overland trade highway linking Patna and Kashi across the Vindhya Forests to Ujjain, Bharuch, and Girnar.",
            "rationale": "Translates Sanskrit Dakshinapatha into clear modern English matching Grand Trunk Road.",
        },
        {
            "consolidated_name": "Western Imperial Road",
            "slug": "western-imperial-road",
            "legacy_anchors": ["achaemenid-royal-road", "persian-royal-road"],
            "type_section": "Rivers & Routes",
            "detail_url": "/projects/starkodds/chanakya/where/#highways",
            "citation_variants": [
                {"name": "Achaemenid Royal Road (Greek & Classical)", "devanagari": "", "sources": ["SRC-013", "SRC-015", "SRC-054"]},
            ],
            "meaning": "Transcontinental campaign and diplomatic trunk linking Macedonia, Syria, Babylon, and Persia via Herat and Balkh over the Hindu Kush to Kabul and Taxila.",
            "rationale": "Distinguishes the Persian-Mediterranean western axis cleanly from India's Grand Trunk Road.",
        },
        {
            "consolidated_name": "Dhanananda's Private Chambers",
            "slug": "dhanananda-s-private-chambers",
            "legacy_anchors": ["antahpura"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-nandas-chambers",
            "citation_variants": [
                {"name": "Antaḥpura", "devanagari": "अन्तःपुर", "sources": ["SRC-006", "SRC-053"]},
            ],
            "meaning": "Guarded private royal quarters tucked behind the main audience hall inside Patna's Royal Palace.",
            "rationale": "Translates classical Sanskrit Antahpura into clear everyday English.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-nandas-chambers",
            "district": "Royal Palace Complex",
        },
        {
            "consolidated_name": "War Chamber & Armory",
            "slug": "war-chamber-armory",
            "legacy_anchors": ["ayudhagara"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-senapati-chamber",
            "citation_variants": [
                {"name": "Āyudhāgāra", "devanagari": "आयुधागार", "sources": ["SRC-006", "SRC-053"]},
            ],
            "meaning": "Imperial war room and weapons storehouse inside Patna's Royal Palace stocked with campaign maps, dispatch rolls, and Magadh arms.",
            "rationale": "Replaces Sanskrit Ayudhagara with vivid everyday English.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-senapati-chamber",
            "district": "Royal Palace Complex",
        },
        {
            "consolidated_name": "Dance Hall & Courtesan Quarter",
            "slug": "dance-hall-courtesan-quarter",
            "legacy_anchors": ["natyashala", "ganika-vata"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-ajaya-residence",
            "citation_variants": [
                {"name": "Nāṭyaśālā / Gaṇikā-vāṭa", "devanagari": "नाट्यशाला", "sources": ["SRC-006", "SRC-019"]},
            ],
            "meaning": "Cultured residential lane and performance quarter in Patna where high-society patrons, dancers, and court informants cross paths.",
            "rationale": "Translates classical Natyashala directly into an unmistakable urban setting.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-ajaya-residence",
            "district": "Aristocratic & Ministerial Quarter",
        },
        {
            "consolidated_name": "Western Trade Gate",
            "slug": "western-trade-gate",
            "legacy_anchors": ["pascima-dvara", "pashchima-dwara"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-western-son-gate",
            "citation_variants": [
                {"name": "Paścima Dvāra", "devanagari": "पश्चिम द्वार", "sources": ["SRC-006", "SRC-053"]},
            ],
            "meaning": "Fortified western trade gate of Patna guarding the Son river confluence approach and overland caravans from Taxila.",
            "rationale": "Uses plain directional English instead of Sanskrit Pascima Dvara.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-western-son-gate",
            "district": "City Markets, Trade Gates & Bazaars",
        },
        {
            "consolidated_name": "Southern Highway Gate",
            "slug": "southern-highway-gate",
            "legacy_anchors": ["dakshina-dvara", "daksina-dvara"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-southern-highway-gate",
            "citation_variants": [
                {"name": "Dakṣiṇa Dvāra", "devanagari": "दक्षिण द्वार", "sources": ["SRC-006", "SRC-053"]},
            ],
            "meaning": "Towering timber-and-brick southern main city entrance of Patna opening onto the highway from Rajgir.",
            "rationale": "Uses plain directional English instead of Sanskrit Dakshina Dvara.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-southern-highway-gate",
            "district": "City Markets, Trade Gates & Bazaars",
        },
        {
            "consolidated_name": "Patna Tavern",
            "slug": "patna-tavern",
            "legacy_anchors": ["patna-madhushala", "pataliputra-tavern"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-tavern-exterior",
            "citation_variants": [
                {"name": "Madhuśālā (Patna riverfront tavern)", "devanagari": "मधुशाला", "sources": ["SRC-006", "SRC-019"]},
            ],
            "meaning": "Riverfront timber tavern and night alley in Patna where dockworkers, off-duty guards, and spies trade rumors.",
            "rationale": "Translates classical Madhushala into plain everyday English and distinguishes it from Taxila's tavern.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-tavern-exterior",
            "district": "Ganga Riverbank, Outskirts & Underworld",
        },
        {
            "consolidated_name": "Cremation Grounds",
            "slug": "cremation-grounds",
            "legacy_anchors": ["shmashana", "smasana"],
            "type_section": "Places",
            "detail_url": "/projects/starkodds/chanakya/where/patna/#pataliputra-cremation-grounds",
            "citation_variants": [
                {"name": "Śmaśāna", "devanagari": "श्मशान", "sources": ["SRC-006", "SRC-053"]},
            ],
            "meaning": "Downstream Ganga cremation grounds outside Patna where funeral pyres burn beside the disputed Nanda Funeral Tax checkpoints.",
            "rationale": "Translates Sanskrit Shmashana into clear everyday English.",
            "parent_city_slug": "patna",
            "set_anchor": "pataliputra-cremation-grounds",
            "district": "Ganga Riverbank, Outskirts & Underworld",
        },
    ]

    for ne in new_glossary_entries:
        if ne["slug"] not in existing_slugs:
            entries.append(ne)
            existing_slugs.add(ne["slug"])

    # Keep sections sorted alphabetically within each section order
    sec_rank = {sec: i for i, sec in enumerate(gc["section_order"])}
    entries.sort(key=lambda x: (sec_rank.get(x["type_section"], 99), x["consolidated_name"].lower()))

    counts: Dict[str, int] = {}
    for sec in gc["section_order"]:
        counts[sec] = sum(1 for e in entries if e["type_section"] == sec)
    gc["entries"] = entries
    gc["counts_by_section"] = counts
    gc["total_entries"] = len(entries)

    DICT_JSON.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Return lookup by glossary slug AND by detail_url slug
    by_gslug: Dict[str, Dict[str, Any]] = {e["slug"]: e for e in entries}
    return by_gslug


def render_names_in_citations_html(entry: Optional[Dict[str, Any]], fallback_items: Optional[List[Dict[str, Any]]] = None) -> str:
    variants = (entry.get("citation_variants") if entry else None) or fallback_items or []
    if not variants:
        return ""
    lis: List[str] = []
    for v in variants:
        nm = esc(v.get("name", ""))
        dev = no_emdash(v.get("devanagari", ""))
        srcs = v.get("sources", [])
        dev_html = f' <span class="cw-glossary-dev">{esc(dev)}</span>' if dev else ""
        cites_html = ""
        if srcs:
            badges = "".join(
                f'<a class="cw-cite-badge" href="/projects/starkodds/chanakya/bibliography/#{esc(sid)}">{esc(sid)}</a>'
                for sid in srcs
            )
            cites_html = f' <span class="cw-glossary-cites">{badges}</span>'
        lis.append(f'    <li><span class="cw-glossary-cite-name">{nm}</span>{dev_html}{cites_html}</li>')
    return (
        '<!-- NAMES_IN_CITATIONS_START -->\n'
        '<section class="doc-section cw-names-in-citations" id="names-in-citations">\n'
        '  <h2>Names in Citations</h2>\n'
        '  <ul class="cw-glossary-cite-list">\n'
        + "\n".join(lis)
        + "\n  </ul>\n"
        "</section>\n"
        "<!-- NAMES_IN_CITATIONS_END -->"
    )


def rewrite_where_urls_in_text(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        old = m.group(1)
        new = OLD_TO_NEW_SLUG.get(old, old)
        return f"/projects/starkodds/chanakya/where/{new}/"

    return re.sub(r"/projects/starkodds/chanakya/where/([a-z0-9-]+)/", repl, text)


def migrate_kept_page(
    loc: Dict[str, Any],
    glossary_by_slug: Dict[str, Dict[str, Any]],
) -> None:
    old_slug = loc["old_slug"]
    new_slug = loc["slug"]
    script_name = loc["name"]

    old_path = WHERE_DIR / f"{old_slug}.html"
    new_path = WHERE_DIR / f"{new_slug}.html"

    # Idempotent: read from old_path if it exists, else new_path; recover pristine YAML from git HEAD if flattened
    src_path = old_path if old_path.exists() else new_path
    if not src_path.exists():
        raise FileNotFoundError(f"Missing existing page for {old_slug} / {new_slug}")
    raw = src_path.read_text(encoding="utf-8")
    if re.search(r"^(?:aliases|keywords|faqs|breadcrumbs):\s+-\s+", raw, flags=re.M):
        raw = subprocess.check_output(
            ["git", "-C", str(SITE), "show", f"HEAD:content/projects/starkodds/chanakya/where/{old_slug}.html"],
            text=True,
        )

    # Split frontmatter and body
    fm_m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not fm_m:
        raise RuntimeError(f"Malformed frontmatter in {src_path}")
    fm, body = fm_m.group(1), fm_m.group(2)

    # Update title (Script Name ONLY), description, keywords, faqs, & seo_title
    fm = re.sub(r'^title:\s*"[^"]*"', f'title: "{yaml_esc(script_name)}"', fm, count=1, flags=re.M)
    if new_slug == "patna":
        fm = re.sub(
            r'^seo_title:\s*"[^"]*"',
            'seo_title: "Patna 3D City Atlas & 31 Sets | World of Chanakya"',
            fm,
            count=1,
            flags=re.M,
        )
        fm = fm.replace("What is included in the Pataliputra visual atlas?", "What is included in the Patna visual atlas?")
        fm = fm.replace("The Pataliputra atlas includes", "The Patna atlas includes")
        fm = fm.replace("What are the five districts of Pataliputra in the World of Chanakya?", "What are the five districts of Patna in the World of Chanakya?")

    # Clean old-slug descriptions & FAQs so Script Name leads cleanly
    fm = re.sub(
        r'^description:\s*"' + re.escape(old_slug) + r'\s+in the World of Chanakya:([^"]*)"',
        lambda m: f'description: "{yaml_esc(script_name)} in the World of Chanakya:{m.group(1).rstrip(".") + (")" if "(" in m.group(1) and ")" not in m.group(1) else "")}."',
        fm,
        count=1,
        flags=re.M | re.I,
    )
    fm = re.sub(
        r'Where was ' + re.escape(old_slug) + r' located',
        f'Where is {yaml_esc(script_name)} located',
        fm,
        flags=re.I,
    )
    fm = re.sub(
        r'Which primary sources attest ' + re.escape(old_slug) + r'\?',
        f'Which primary sources attest {yaml_esc(script_name)}?',
        fm,
        flags=re.I,
    )
    fm = re.sub(
        r'a:\s*"' + re.escape(old_slug) + r'\s+is documented in',
        f'a: "{yaml_esc(script_name)} is documented in',
        fm,
        flags=re.I,
    )
    fm = re.sub(
        r'^(\s*-\s*")' + re.escape(old_slug) + r'(\s+[^"]*")',
        lambda m: m.group(1) + yaml_esc(script_name) + m.group(2),
        fm,
        flags=re.M | re.I,
    )

    # Update url
    new_url = f"/projects/starkodds/chanakya/where/{new_slug}/"
    if re.search(r'^url:\s*"[^"]*"', fm, flags=re.M):
        fm = re.sub(r'^url:\s*"[^"]*"', f'url: "{new_url}"', fm, count=1, flags=re.M)
    else:
        fm += f'\nurl: "{new_url}"'

    # Collect required redirect aliases (old /projects/chanakya/ URLs + any extra aliases like pataligrama)
    needed_aliases: List[str] = [f"/projects/chanakya/where/{new_slug}/"]
    if old_slug != new_slug:
        needed_aliases.append(f"/projects/chanakya/where/{old_slug}/")
    for ea in loc.get("extra_aliases", []):
        if ea not in needed_aliases and ea != new_url:
            needed_aliases.append(ea)

    if needed_aliases:
        if re.search(r"^aliases:\s*$", fm, flags=re.M):
            existing_aliases = set(re.findall(r'^\s*-\s*"([^"]+)"', fm, flags=re.M))
            to_add = [a for a in needed_aliases if a not in existing_aliases]
            if to_add:
                add_lines = "\n".join(f'  - "{a}"' for a in to_add)
                fm = re.sub(r"^(aliases:\s*)$", r"\1\n" + add_lines, fm, count=1, flags=re.M)
        else:
            add_block = "aliases:\n" + "\n".join(f'  - "{a}"' for a in needed_aliases)
            fm = re.sub(r'^(url:\s*"[^"]*")$', r"\1\n" + add_block, fm, count=1, flags=re.M)

    # Update lastmod
    if re.search(r"^lastmod:", fm, flags=re.M):
        fm = re.sub(r"^lastmod:.*$", f"lastmod: {TODAY}", fm, count=1, flags=re.M)
    else:
        fm += f"\nlastmod: {TODAY}"

    # Remove any old Names in Citations block so injection is idempotent
    body = re.sub(
        r"\n*<!-- NAMES_IN_CITATIONS_START -->.*?<!-- NAMES_IN_CITATIONS_END -->\n*",
        "\n",
        body,
        flags=re.S,
    )

    # Build Names in Citations block from glossary concordance (with clean fallback for Kekaya)
    g_entry = glossary_by_slug.get(loc.get("glossary_slug", ""))
    fallback = None
    if new_slug == "kekaya":
        fallback = [{"name": "Kekaya (Doordarshan 1991 TV adaptation)", "devanagari": "केकय", "sources": ["SRC-094"]}]
    nic_html = render_names_in_citations_html(g_entry, fallback)

    # Inject Names in Citations right after the opening lead <p>...</p> (which follows chanakya-search.js)
    if nic_html:
        anchor_pat = r'(<script src="/scripts/chanakya-search\.js" defer></script>\s*<p>.*?</p>)'
        if re.search(anchor_pat, body, flags=re.S):
            body = re.sub(anchor_pat, lambda m: m.group(1) + "\n\n" + nic_html, body, count=1, flags=re.S)
        else:
            body = body.replace(
                '<script src="/scripts/chanakya-search.js" defer></script>',
                '<script src="/scripts/chanakya-search.js" defer></script>\n' + nic_html,
                1,
            )

    # Clean inner legacy headings ("Sets in ...", "Explore Pataliputra...", Events intro line, Patna lead)
    body = re.sub(
        r"<h2>Sets in [^<]+</h2>",
        f"<h2>Sets in {esc(script_name)}</h2>",
        body,
    )
    if new_slug == "patna":
        body = body.replace(
            "<h2>Explore Pataliputra by District (31 Locations)</h2>",
            "<h2>Explore Patna by District (31 Locations)</h2>",
        )
        body = body.replace(
            "<p>Pataliputra (modern-day Patna, Bihar) was the fortified imperial capital of Magadha",
            "<p>Patna (ancient Pataliputra, Bihar) was the fortified imperial capital of Magadh",
        )
    body = re.sub(
        r'(<p class="cw-events-intro">Chronological events anchored at )[^,]+(, cross-linking)',
        lambda m: m.group(1) + esc(script_name) + m.group(2),
        body,
    )

    # Rewrite internal /where/<old>/ links in body & preserve exact YAML indentation
    body = rewrite_where_urls_in_text(body)
    final_txt = f"---\n{no_emdash_multiline(fm)}\n---\n{body.lstrip()}"

    new_path.write_text(final_txt, encoding="utf-8")
    if old_path.exists() and old_path != new_path:
        old_path.unlink()


def load_sources_map() -> Dict[str, Dict[str, Any]]:
    raw = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    return {s["id"]: s for s in raw.get("sources", [])}


def load_how_map() -> Dict[str, Tuple[str, str]]:
    out: Dict[str, Tuple[str, str]] = {}
    for f in HOW_DIR.glob("inv-*.html"):
        m = re.match(r"^(inv-\d{3})-", f.stem)
        if m:
            inv_id = m.group(1).upper()
            txt = f.read_text(encoding="utf-8")
            tm = re.search(r'^title:\s*"([^"]+)"', txt, re.M)
            title = tm.group(1) if tm else inv_id
            out[inv_id] = (f"/projects/starkodds/chanakya/how/{f.stem}/", no_emdash(title))
    return out


def build_who_titles() -> Dict[str, str]:
    who_dir = SITE / "content/projects/starkodds/chanakya/who"
    out: Dict[str, str] = {}
    for f in who_dir.glob("*.html"):
        if f.name == "_index.html":
            continue
        txt = f.read_text(encoding="utf-8")
        tm = re.search(r'^title:\s*"([^"]+)"', txt, re.M)
        raw_t = tm.group(1) if tm else f.stem.replace("-", " ").title()
        out[f.stem] = no_emdash(raw_t.split("|")[0].strip())
    return out


def format_source_citation(sinfo: Dict[str, Any], sid: str) -> str:
    author = no_emdash(sinfo.get("author", ""))
    year = no_emdash(str(sinfo.get("year", "")))
    title = no_emdash(sinfo.get("title", ""))
    bits = []
    if author:
        bits.append(f"{author} ({year})" if year else author)
    elif year:
        bits.append(f"({year})")
    if title:
        bits.append(title)
    return ", ".join(bits) if bits else sid


def format_provenance_badge(raw_tag: str) -> Tuple[str, str]:
    up = (raw_tag or "").upper()
    if "PRIMARY" in up:
        return ("Historical Primary", "is-primary")
    if "MODERN" in up:
        return ("Modern Literary", "is-modern")
    return ("Classical Literary", "is-literary")


def build_episode_blobs() -> List[Dict[str, Any]]:
    cleaned = json.loads(CLEANED_OUTLINE_JSON.read_text(encoding="utf-8"))
    canon = json.loads(CANON_OUTLINE_JSON.read_text(encoding="utf-8"))
    tree = json.loads(STORY_TREE_JSON.read_text(encoding="utf-8"))

    leaf_to_ep: Dict[str, str] = {}
    canon_by_ep: Dict[str, Dict[str, Any]] = {}
    for s in canon["seasons"]:
        for ep in s["episodes"]:
            canon_by_ep[ep["episode_id"]] = ep
            for lid in ep.get("leaf_ids", []):
                leaf_to_ep[lid] = ep["episode_id"]

    tree_text_by_ep: Dict[str, List[str]] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            nid = node.get("id")
            if nid in leaf_to_ep:
                tree_text_by_ep.setdefault(leaf_to_ep[nid], []).append(json.dumps(node).lower())
            for ch in node.get("children", []):
                walk(ch)

    walk(tree.get("root", tree))

    eps: List[Dict[str, Any]] = []
    for s in cleaned["seasons"]:
        snum = s["season_num"]
        for ep in s["episodes"]:
            eid = ep["episode_id"]
            ep_num = int(eid.split("_")[1])
            ep_url = f"/projects/starkodds/chanakya/episodes/ep-{ep_num:02d}/"
            blob = (
                json.dumps(ep).lower()
                + "\n"
                + json.dumps(canon_by_ep.get(eid, {})).lower()
                + "\n"
                + "\n".join(tree_text_by_ep.get(eid, []))
            )
            eps.append(
                {
                    "episode_id": eid,
                    "ep_num": ep_num,
                    "season_num": snum,
                    "title": no_emdash(ep.get("title", eid)),
                    "url": ep_url,
                    "blob": blob,
                }
            )
    return eps


def render_generated_location_page(
    loc: Dict[str, Any],
    glossary_by_slug: Dict[str, Dict[str, Any]],
    sources_map: Dict[str, Dict[str, Any]],
    www_events: List[Dict[str, Any]],
    eras_map: Dict[str, str],
    who_titles: Dict[str, str],
    how_map: Dict[str, Tuple[str, str]],
    passages_bank: Dict[str, Dict[str, Any]],
    episodes_data: List[Dict[str, Any]],
) -> str:
    slug = loc["slug"]
    old_slug = loc.get("old_slug", "")
    title = no_emdash(loc["name"])
    modern_table = no_emdash(loc["modern_table"])
    lead = no_emdash(loc["lead"])
    src_ids: List[str] = loc["sources"]
    src_csv = ", ".join(src_ids)
    pats = [re.compile(p, re.I) for p in loc["match_patterns"]]

    matched_events = [
        ev
        for ev in www_events
        if any(
            p.search(ev.get("title", "") + " " + ev.get("why_there", "") + " " + ev.get("story_context", ""))
            for p in pats
        )
    ][:6]

    matched_passages = [
        p
        for p in passages_bank.values()
        if any(pat.search(p.get("topic", "") + " " + " ".join(p.get("paragraphs", []))) for pat in pats)
    ][:6]

    matched_eps = [ep for ep in episodes_data if any(pat.search(ep["blob"]) for pat in pats)]

    src_links = ", ".join(
        f'<a href="/projects/starkodds/chanakya/bibliography/#{sid}"><code>{sid}</code></a>'
        for sid in src_ids
    )

    desc = no_emdash(
        f"{title} in the World of Chanakya: 4th-century BCE historical geography, story context, and primary sources ({src_csv})."
    )
    faq_where_a = no_emdash(f"{modern_table}. {lead}")
    faq_src_a = no_emdash(
        f"{title} is documented in the World of Chanakya Mandatory Canon via {src_csv}."
    )

    g_entry = glossary_by_slug.get(loc.get("glossary_slug", ""))
    nic_html = render_names_in_citations_html(g_entry)

    parts: List[str] = []
    parts.append("---")
    parts.append(f'title: "{yaml_esc(title)}"')
    parts.append(f'description: "{yaml_esc(desc)}"')
    parts.append(f'url: "/projects/starkodds/chanakya/where/{slug}/"')
    parts.append("aliases:")
    parts.append(f'  - "/projects/chanakya/where/{slug}/"')
    if old_slug and old_slug != slug:
        parts.append(f'  - "/projects/chanakya/where/{old_slug}/"')
    parts.append('layout: "single"')
    parts.append("keywords:")
    parts.append(f'  - "{yaml_esc(title)} Chanakya"')
    parts.append('  - "4th century BCE geography"')
    parts.append('  - "World of Chanakya"')
    parts.append("faqs:")
    parts.append(f'  - q: "Where is {yaml_esc(title)} located and why does it matter in Chanakya\'s story?"')
    parts.append(f'    a: "{yaml_esc(faq_where_a)}"')
    parts.append(f'  - q: "Which primary sources attest {yaml_esc(title)}?"')
    parts.append(f'    a: "{yaml_esc(faq_src_a)}"')
    parts.append("breadcrumbs:")
    parts.append('  - title: "Projects"')
    parts.append('    url: "/ritvvij-parrikh/projects/"')
    parts.append('  - title: "StarkOdds"')
    parts.append('    url: "/projects/starkodds/"')
    parts.append('  - title: "Chanakya"')
    parts.append('    url: "/projects/starkodds/chanakya/"')
    parts.append('  - title: "Where"')
    parts.append('    url: "/projects/starkodds/chanakya/where/"')
    parts.append(f"lastmod: {TODAY}")
    parts.append("---")
    parts.append('<nav class="cw-nav" aria-label="Chanakya World Navigation">')
    parts.append('  <a href="/projects/starkodds/chanakya/">Overview</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/who/">Who</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/where/" class="is-active">Where</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/when/">When</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/how/">How</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/episodes/">Episodes</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/glossary/">Glossary</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/bibliography/">Citations</a>')
    parts.append('  <a href="/projects/starkodds/chanakya/changelog/">Changelog</a>')
    parts.append('  <div class="cw-search" data-cw-search>')
    parts.append('    <input type="search" placeholder="Search people, places, terms..." aria-label="Search World of Chanakya" autocomplete="off">')
    parts.append('    <div class="cw-search-results" data-cw-results hidden></div>')
    parts.append("  </div>")
    parts.append("</nav>")
    parts.append('<script src="/scripts/chanakya-search.js" defer></script>')
    parts.append(f"<p>{esc(lead)}</p>")
    if nic_html:
        parts.append("")
        parts.append(nic_html)
    parts.append("")
    parts.append('<div class="doc-section" id="visual-reference">')
    parts.append("  <h2>Visual &amp; Environmental Reference</h2>")
    parts.append(f"  <p><strong>Modern Location:</strong> {esc(modern_table)}.</p>")
    parts.append(f"  <p><strong>Region:</strong> {esc(loc['region'])} &middot; <strong>Coordinates:</strong> {loc['lat']:.2f}&deg;N, {loc['lng']:.2f}&deg;E.</p>")
    parts.append(f"  <p><strong>Provenance:</strong> {esc(loc['provenance'])} ({src_links}: {esc(loc['provenance_note'])})</p>")
    parts.append("  <h3>Architecture &amp; Materials</h3>")
    parts.append(f"  <p>{esc(loc['architecture'])}</p>")
    parts.append("  <h3>Flora, Weather &amp; Landscape</h3>")
    parts.append(f"  <p>{esc(loc['landscape'])}</p>")
    parts.append("</div>")

    if matched_eps:
        parts.append("")
        parts.append('<section class="doc-section" id="episodes-cross-links">')
        parts.append(f"  <h2>Series Episodes ({len(matched_eps)})</h2>")
        parts.append(f"  <p>Episodes of the Chanakya audio series referencing or passing through {esc(title)}:</p>")
        parts.append('  <div class="cw-event-chips">')
        for ep in matched_eps[:16]:
            label = f"S{ep['season_num']} Ep {ep['ep_num']}: {ep['title']}"
            parts.append(f'    <a class="cw-event-chip" href="{ep["url"]}">{esc(label)}</a>')
        parts.append("  </div>")
        parts.append("</section>")

    if matched_events:
        parts.append("")
        parts.append("<!-- EVENTS_XREF_START -->")
        parts.append('<section class="doc-section cw-events-xref" id="events-cross-links">')
        parts.append(f"  <h2>Events &amp; Cross-Links ({len(matched_events)})</h2>")
        parts.append(
            f'  <p class="cw-events-intro">Chronological events connected to {esc(title)}, cross-linking <strong>When</strong>, <strong>Who</strong>, citations, and <strong>How</strong>.</p>'
        )
        parts.append('  <div class="cw-events-list">')
        for ev in matched_events:
            ev_id = ev["event_id"]
            ev_date = no_emdash(ev.get("date_range", ""))
            prov, badge_cls = format_provenance_badge(ev.get("provenance_tag", "HISTORICAL_PRIMARY"))
            ev_srcs = ev.get("src_ids", [])
            ev_src_inline = ", ".join(
                f'<a href="/projects/starkodds/chanakya/bibliography/#{sid}"><code>{sid}</code></a>'
                for sid in ev_srcs
            )
            why = esc(ev.get("why_there", ""))
            if ev_src_inline:
                why = f"{why} ({ev_src_inline})"
            story = esc(ev.get("story_context", ""))
            era_id = ev.get("era_id", "")
            era_title = eras_map.get(era_id, era_id)

            parts.append('    <article class="cw-event-card">')
            parts.append('      <div class="cw-event-head">')
            parts.append(f'        <a class="cw-event-id" href="/projects/starkodds/chanakya/when/#{esc(ev_id)}">{esc(ev_id)}</a>')
            parts.append(f'        <span class="cw-event-date">{esc(ev_date)}</span>')
            parts.append(f'        <span class="cw-event-badge {badge_cls}">{esc(prov)}</span>')
            parts.append("      </div>")
            parts.append(f'      <h3 class="cw-event-title">{esc(ev.get("title", ""))}</h3>')
            parts.append(f'      <p class="cw-event-why"><strong>Why there:</strong> {why}</p>')
            if story:
                parts.append(f'      <p class="cw-event-story"><strong>Story context:</strong> {story}</p>')
            parts.append('      <div class="cw-event-meta">')
            if era_id:
                parts.append(
                    f'        <div class="cw-event-row"><span class="cw-event-label">When</span><div class="cw-event-chips"><a class="cw-event-chip" href="/projects/starkodds/chanakya/when/#{esc(era_id)}">{esc(ev_date)} &middot; {esc(era_title)}</a></div></div>'
                )
            char_slugs = [c for c in ev.get("character_slugs", []) if c in who_titles]
            if char_slugs:
                chips = "".join(
                    f'<a class="cw-event-chip" href="/projects/starkodds/chanakya/who/{c}/">{esc(who_titles[c])}</a>'
                    for c in char_slugs
                )
                parts.append(
                    f'        <div class="cw-event-row"><span class="cw-event-label">Who</span><div class="cw-event-chips">{chips}</div></div>'
                )
            inv_ids = [i for i in ev.get("invention_ids", []) if i in how_map]
            if inv_ids:
                chips = "".join(
                    f'<a class="cw-event-chip is-how" href="{how_map[i][0]}" title="{esc(how_map[i][1])}">{esc(i)}: {esc(how_map[i][1].split(":", 1)[-1].strip()[:56])}</a>'
                    for i in inv_ids
                )
                parts.append(
                    f'        <div class="cw-event-row"><span class="cw-event-label">How</span><div class="cw-event-chips">{chips}</div></div>'
                )
            if ev_srcs:
                chips = "".join(
                    f'<a class="cw-event-chip is-cite" href="/projects/starkodds/chanakya/bibliography/#{sid}">{sid}</a>'
                    for sid in ev_srcs
                )
                parts.append(
                    f'        <div class="cw-event-row"><span class="cw-event-label">Citation</span><div class="cw-event-chips">{chips}</div></div>'
                )
            parts.append("      </div>")
            parts.append("    </article>")
        parts.append("  </div>")
        parts.append("</section>")
        parts.append("<!-- EVENTS_XREF_END -->")

    if matched_passages:
        parts.append("")
        parts.append('<div class="doc-section" id="primary-source-excerpts">')
        parts.append("  <h2>Primary Source Excerpts (Mandatory Canon)</h2>")
        parts.append(
            f'  <p>Verbatim passages extracted from the <a href="/projects/starkodds/chanakya/bibliography/">World of Chanakya Mandatory Canon</a> ({len(matched_passages)} verified passages). Expand any accordion below to read the full text.</p>'
        )
        parts.append('  <div class="cwr-book-list" aria-label="Primary Source Excerpts">')
        for p in matched_passages:
            sid = p.get("src_id", "")
            sinfo = sources_map.get(sid, {})
            sname = format_source_citation(sinfo, sid)
            topic = no_emdash(p.get("topic", ""))
            locator = no_emdash(p.get("locator", ""))
            paras = [no_emdash(x) for x in p.get("paragraphs", []) if x.strip()]
            parts.append('<details class="cwr-book-accordion">')
            parts.append(f"  <summary><strong>{esc(sid)}</strong> &middot; {esc(topic)}</summary>")
            parts.append("  <blockquote>")
            for para in paras:
                parts.append(f"    <p>{esc(para)}</p>")
            parts.append("  </blockquote>")
            cite_detail = f"{sname} ({locator})" if locator and locator not in sname else sname
            parts.append(
                f'  <p class="cwr-excerpt-cite"><strong>Citation:</strong> <a href="/projects/starkodds/chanakya/bibliography/#{esc(sid)}"><code>{esc(sid)}</code></a> &middot; {esc(cite_detail)}.</p>'
            )
            parts.append("</details>")
        parts.append("  </div>")
        parts.append("</div>")

    gslug = loc.get("glossary_slug") or ""
    if gslug:
        parts.append(
            f'<p><a href="/projects/starkodds/chanakya/where/">&larr; All Places</a> &middot; <a href="/projects/starkodds/chanakya/where/#{esc(gslug)}">View in Old to New Dictionary &rarr;</a></p>'
        )
    else:
        parts.append('<p><a href="/projects/starkodds/chanakya/where/">&larr; All Places</a></p>')

    return "\n".join(parts) + "\n"


def render_where_dictionary_html(
    glossary_entries: List[Dict[str, Any]],
    sources_map: Dict[str, Dict[str, Any]],
) -> str:
    city_label_by_slug = {l["slug"]: l["name"] for l in KEPT_31_LOCATIONS}
    section_defs = [
        (
            "Cities, Kingdoms & Regions",
            "type-places",
            "Ancient cities, fortresses, kingdoms, and macro-realms anchored to modern Indian and South Asian geography.",
        ),
        (
            "Places Inside Cities",
            "type-city-places",
            "Palace halls, treasuries, prisons, tunnels, markets, ghats, and universities inside Patna, Taxila, and Vaishali, linking directly to each room or set.",
        ),
        (
            "Rivers & Routes",
            "type-rivers-routes",
            "Subcontinental highways and river crossings mapped from Vedic, Sanskrit, and Greek names to modern geography.",
        ),
    ]
    by_sec: Dict[str, List[Dict[str, Any]]] = {name: [] for name, _, _ in section_defs}
    for row in glossary_entries:
        sec = row.get("type_section")
        if sec == "Places":
            if row.get("parent_city_slug"):
                by_sec["Places Inside Cities"].append(row)
            else:
                by_sec["Cities, Kingdoms & Regions"].append(row)
        elif sec == "Rivers & Routes":
            by_sec["Rivers & Routes"].append(row)

    # Sort Places Inside Cities cleanly by parent city (Patna, Taxila, Vaishali) then A-Z
    by_sec["Places Inside Cities"].sort(
        key=lambda r: (city_label_by_slug.get(r.get("parent_city_slug", ""), r.get("parent_city_slug", "")).lower(), r["consolidated_name"].lower())
    )

    total = sum(len(v) for v in by_sec.values())
    src_tooltips: Dict[str, str] = {
        sid: no_emdash(f"{s['author']}: {s['title']}") for sid, s in sources_map.items()
    }

    jump_pills = [
        f'<a class="cw-glossary-jump" data-glossary-jump href="#{sec_id}">'
        f'{esc(sec_name)} <span class="cw-glossary-pill-count" data-pill-count>{len(by_sec[sec_name])}</span></a>'
        for sec_name, sec_id, _ in section_defs
    ]
    jumps_html = '<nav class="cw-glossary-jumps" aria-label="Old to New Dictionary categories">' + "".join(jump_pills) + "</nav>"

    used_dom_ids: set[str] = {
        "archaeological-material-record",
        "old-to-new-dictionary",
        "type-places",
        "type-city-places",
        "type-rivers-routes",
    }
    sections_html: List[str] = []

    for sec_name, sec_id, sec_note in section_defs:
        sec_rows = by_sec[sec_name]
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

            legacy_spans = []
            for anc in r.get("legacy_anchors") or []:
                if anc and anc not in used_dom_ids:
                    used_dom_ids.add(anc)
                    legacy_spans.append(f'<span class="cw-legacy-anchor" id="{esc(anc)}" aria-hidden="true"></span>')
            legacy_html = "".join(legacy_spans)

            cons = r["consolidated_name"]
            parent_slug = r.get("parent_city_slug") or ""
            parent_badge = ""
            if parent_slug:
                p_label = city_label_by_slug.get(parent_slug, parent_slug.title())
                parent_badge = f' <span class="cw-inside-city-pill">Inside {esc(p_label)}</span>'

            durl = (r.get("detail_url") or "").strip()
            if durl == "/projects/starkodds/chanakya/where/":
                durl = ""
            elif durl.startswith("/projects/starkodds/chanakya/where/#"):
                durl = "#" + durl.split("#", 1)[1]
            if durl:
                name_head = f'<div class="cw-cons-name"><a href="{esc(durl)}">{esc(cons)}</a>{parent_badge}</div>'
            else:
                name_head = f'<div class="cw-cons-name">{esc(cons)}{parent_badge}</div>'
            rationale_p = f'<p class="cw-cons-rationale">{esc(r["rationale"])}</p>' if r.get("rationale") else ""
            name_cell = f"{name_head}{rationale_p}"

            li_items: List[str] = []
            search_tokens: List[str] = [cons, sec_name, r.get("meaning", ""), r.get("rationale", ""), slug] + list(r.get("legacy_anchors") or [])
            if parent_slug:
                search_tokens.extend([parent_slug, city_label_by_slug.get(parent_slug, ""), f"inside {city_label_by_slug.get(parent_slug, parent_slug)}"])
            for v in r.get("citation_variants") or []:
                vname = v["name"]
                vdeva = (v.get("devanagari") or "").strip()
                vsrcs = v.get("sources") or []
                search_tokens.append(vname)
                if vdeva:
                    search_tokens.append(vdeva)
                search_tokens.extend(vsrcs)

                parts = [f'<span class="cw-cite-name">{esc(vname)}</span>']
                if vdeva:
                    parts.append(f'<span class="cw-glossary-deva">{esc(vdeva)}</span>')
                if vsrcs:
                    chips = "".join(
                        f'<a href="/projects/starkodds/chanakya/bibliography/#{esc(sid)}" title="{esc(src_tooltips.get(sid, sid))}">{esc(sid)}</a>'
                        for sid in vsrcs
                    )
                    parts.append(f'<span class="cw-cite-refs">{chips}</span>')
                li_items.append("<li>" + " ".join(parts) + "</li>")

            cite_ul = '<ul class="cw-cite-list">' + "".join(li_items) + "</ul>"
            meaning_p = f'<p class="cw-cite-meaning">{esc(r["meaning"])}</p>' if r.get("meaning") else ""
            search_hay = fold_search(" ".join(str(t) for t in search_tokens if t))

            tr_blocks.append(
                f'        <tr id="{esc(row_id)}" data-search="{esc(search_hay)}">\n'
                f'          <td data-label="Names in Citations">{legacy_html}{cite_ul}{meaning_p}</td>\n'
                f'          <td data-label="Name used in script">{name_cell}</td>\n'
                f'        </tr>'
            )

        sections_html.append(
            f'<section class="cw-glossary-section" id="{sec_id}" data-glossary-section>\n'
            f'  <h3>{esc(sec_name)} <span class="cw-glossary-section-count" data-section-count>{len(sec_rows)}</span></h3>\n'
            f'  <p class="cw-glossary-section-note">{esc(sec_note)}</p>\n'
            f'  <table class="cw-glossary-table">\n'
            f'    <thead>\n'
            f'      <tr>\n'
            f'        <th scope="col">Names in Citations</th>\n'
            f'        <th scope="col">Name used in script</th>\n'
            f'      </tr>\n'
            f'    </thead>\n'
            f'    <tbody>\n'
            + "\n".join(tr_blocks) + "\n"
            f'    </tbody>\n'
            f'  </table>\n'
            f'</section>'
        )

    return f"""<h2 id="old-to-new-dictionary">Old to New Dictionary</h2>
<div class="cw-glossary-controls">
  <div class="cw-glossary-search-row">
    <input type="search" class="cw-glossary-search-input" data-glossary-filter placeholder="Filter cities, interior sites, rivers &amp; routes (e.g. Pataliputra, Suganga, Kaaragar, Vidyapitha, SRC-013)..." aria-label="Filter Old to New Dictionary entries" autocomplete="off">
    <button type="button" class="cw-glossary-clear" data-glossary-clear hidden>Clear</button>
  </div>
  <p class="cw-glossary-status" data-glossary-status>{total} consolidated entries across {len(section_defs)} categories</p>
  {jumps_html}
</div>
<div class="cw-glossary-empty" data-glossary-empty hidden>
  No dictionary entries match that search. Try a modern name, a Sanskrit or Greek spelling, or a citation code such as <code>SRC-013</code>.
</div>

""" + "\n\n".join(sections_html)


GEO_ATLAS_TO_SLUG: Dict[str, str] = {
    "Abhisara": "poonch",
    "Aornos": "pir-sar-peak",
    "Bharukaccha": "bharuch",
    "Himalayan_Foothills": "himalayan-foothills",
    "Kapisi": "kabul",
    "Kashi_Varanasi": "kashi",
    "Malava_Kshudraka": "multan-republics",
    "Mallarajya": "kushinagar",
    "Masakavati": "swat-fort",
    "Nepala": "nepal",
    "Pataligrama": "patna",
    "Pataliputra": "patna",
    "Paurava_Jhelum": "porus-kingdom",
    "Pushkalavati_Gandhara": "peshawar",
    "Sakala": "sialkot",
    "Shravasti_Kosala": "shravasti",
    "Sindhu_Indus": "hund",
    "Sohgaura": "gorakhpur",
    "Sudarshana_Girnar": "girnar",
    "Takshashila_Taxila": "taxila",
    "Tamralipti": "tamluk",
    "Ujjayini_Avanti": "ujjain",
    "Vahika": "central-punjab",
    "Vaishali_Vajji": "vaishali",
    "Vindhya_Forests": "vindhya-forests",
    "Vipasa": "beas-river",
}

RIVER_BEAT_TERMS: Dict[str, List[str]] = {
    "ganga": ["ganga", "ganges"],
    "yamuna": ["yamuna", "jomanes"],
    "sona": ["son river", "sona", "hiranyavaha", "erannoboas"],
    "sarayu": ["ghaghara", "sarayu"],
    "rapti": ["rapti", "rapti river", "aciravati"],
    "gandaki": ["gandak", "gandak river", "gandaki", "sadanira", "kondochates"],
    "sindhu": ["indus", "sindhu", "indos"],
    "kubha": ["kabul river", "kubha", "kophes"],
    "suvastu": ["swat river", "suvastu", "soastos"],
    "vitasta": ["jhelum", "jhelum river", "vitasta", "hydaspes"],
    "asikni": ["chenab", "chenab river", "asikni", "acesines"],
    "parushni": ["ravi river", "parusni", "parushni", "iravati", "hydraotes"],
    "vipasa": ["beas", "beas river", "vipasa", "vipasha", "hyphasis"],
    "shutudri": ["sutlej", "sutlej river", "shutudri", "sutudri", "hesidrus"],
    "euphrates": ["euphrates"],
    "tigris": ["tigris"],
    "tamra-stream": ["tamra stream", "tamra nadi", "tamra nala", "tamra"],
}

CORRIDOR_BEAT_TERMS: Dict[str, List[str]] = {
    "uttarapatha": ["uttarapatha", "grand trunk road", "northern royal highway", "royal highway", "royal road"],
    "western-imperial-road": ["western imperial", "persian royal road", "macedon", "babylon", "balkh", "herat"],
    "alexander-gedrosian-return": ["gedrosia", "makran", "indus fleet", "nearchus", "balochistan"],
    "ganga-river-corridor": ["ganga barge", "grain barge", "river patrol", "river corridor", "ganga"],
    "himalayan-frontier-route": ["himalayan pass", "kashmir", "kullu", "poonch", "mountain pass"],
    "southern-avanti-route": ["dakshinapatha", "southern trade", "ujjain", "bharuch", "girnar"],
    "sub-himalayan-northern-loop": ["sohgaura", "gorakhpur", "shravasti", "kushinagar", "vaishali"],
    "eastern-kalinga-road": ["kalinga", "tamluk", "tamralipti"],
    "southern-jain-route": ["shravanabelagola", "bhadrabahu", "southern migration", "karnataka", "famine"],
}


def compute_where_episode_scene_counts(
    all_locations: List[Dict[str, Any]],
    glossary_by_slug: Dict[str, Dict[str, Any]],
) -> Tuple[Dict[str, Tuple[int, int]], Dict[str, Tuple[int, int]], Dict[str, Tuple[int, int]], Dict[str, Tuple[int, int]]]:
    """Return ({loc_slug: (eps, scenes)}, {river_id: (eps, scenes)}, {hw_id: (eps, scenes)}, {interior_slug: (eps, scenes)})."""
    cleaned = json.loads(CLEANED_OUTLINE_JSON.read_text(encoding="utf-8"))
    canon = json.loads(CANON_OUTLINE_JSON.read_text(encoding="utf-8"))
    tree = json.loads(STORY_TREE_JSON.read_text(encoding="utf-8"))

    leaf_prose: Dict[str, str] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            nid = node.get("id")
            if nid:
                parts: List[str] = [str(node.get("title") or ""), str(node.get("digest") or "")]
                ss = node.get("scene_spec") or {}
                cs = node.get("context_spec") or {}
                for k in ("dramatic_goal", "value_shift", "stakes", "asymmetry_hook", "unique_prop_engine"):
                    if ss.get(k):
                        parts.append(str(ss[k]))
                for k in ("topic", "why_listener_needs_it", "rival_contrast"):
                    if cs.get(k):
                        parts.append(str(cs[k]))
                leaf_prose[nid] = fold_search(" ".join(p for p in parts if p))
            for ch in node.get("children", []):
                walk(ch)

    walk(tree.get("root", tree))

    canon_beats: Dict[str, Dict[str, Any]] = {}
    for s in canon.get("seasons", []):
        for ep in s.get("episodes", []):
            for b in ep.get("beats", []):
                canon_beats[b["beat_id"]] = b

    beats: List[Tuple[str, str, str, str]] = []
    for s in cleaned.get("seasons", []):
        for ep in s.get("episodes", []):
            eid = ep["episode_id"]
            prev_slug = ""
            for b in ep.get("beats", []):
                bid = b["beat_id"]
                slug = GEO_ATLAS_TO_SLUG.get(b.get("geo_atlas_id") or "", "")
                cb = canon_beats.get(bid, {})
                prose = fold_search(
                    " ".join(
                        str(x)
                        for x in (
                            b.get("title"),
                            b.get("dramatic_goal"),
                            b.get("value_shift"),
                            b.get("unique_prop_engine"),
                            b.get("spatial_bridge_cue"),
                            b.get("spoken_zoomout_hook"),
                            cb.get("title"),
                            cb.get("dramatic_goal"),
                            cb.get("value_shift"),
                            leaf_prose.get(bid, ""),
                        )
                        if x
                    )
                )
                beats.append((eid, prev_slug, slug, prose))
                if slug:
                    prev_slug = slug

    gen_search_by_slug = {g["slug"]: list(g.get("search_terms") or []) for g in GENERATED_27_LOCATIONS}
    loc_counts: Dict[str, Tuple[int, int]] = {}
    for l in all_locations:
        sl = l["slug"]
        terms: set[str] = {fold_search(l["name"])}
        for st in gen_search_by_slug.get(sl, []):
            ft = fold_search(st)
            if len(ft) >= 4:
                terms.add(ft)
        ge = glossary_by_slug.get(sl)
        if ge:
            for v in ge.get("citation_variants", []):
                vn = fold_search(re.sub(r"\([^)]*\)", "", v.get("name", "")))
                for sub in vn.split("/"):
                    sub = sub.strip()
                    if len(sub) >= 4 and sub not in ("greek", "india", "malaya"):
                        terms.add(sub)
        terms = {t for t in terms if len(t) >= 4}
        pat = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in sorted(terms)) + r")\b") if terms else None
        ep_set: set[str] = set()
        sc_cnt = 0
        for eid, _, bslug, prose in beats:
            if bslug == sl or (pat is not None and pat.search(prose)):
                ep_set.add(eid)
                sc_cnt += 1
        loc_counts[sl] = (len(ep_set), sc_cnt)

    river_counts: Dict[str, Tuple[int, int]] = {}
    for riv in RIVERS_DATA:
        rid = riv["id"]
        terms_r = [fold_search(t) for t in RIVER_BEAT_TERMS.get(rid, [riv["name"]])]
        pat_r = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in sorted(set(terms_r)) if t) + r")\b")
        ep_set_r: set[str] = set()
        sc_cnt_r = 0
        for eid, _, _, prose in beats:
            if pat_r.search(prose):
                ep_set_r.add(eid)
                sc_cnt_r += 1
        river_counts[rid] = (len(ep_set_r), sc_cnt_r)

    corridor_counts: Dict[str, Tuple[int, int]] = {}
    for hw in HIGHWAYS_DATA:
        hid = hw["id"]
        stops = set(hw.get("stops", []))
        terms_h = [fold_search(t) for t in CORRIDOR_BEAT_TERMS.get(hid, [])]
        pat_h = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in sorted(set(terms_h)) if t) + r")\b") if terms_h else None
        ep_set_h: set[str] = set()
        sc_cnt_h = 0
        for eid, pslug, bslug, prose in beats:
            is_hop = bool(pslug and bslug and pslug != bslug and pslug in stops and bslug in stops)
            is_mention = bool(pat_h is not None and pat_h.search(prose))
            if is_hop or is_mention:
                ep_set_h.add(eid)
                sc_cnt_h += 1
        corridor_counts[hid] = (len(ep_set_h), sc_cnt_h)

    interior_counts: Dict[str, Tuple[int, int]] = {}
    for sl, ge in glossary_by_slug.items():
        parent_slug = ge.get("parent_city_slug") or ""
        if not parent_slug:
            continue
        terms_i: set[str] = set()
        cname = fold_search(ge.get("consolidated_name", ""))
        if len(cname) >= 4:
            terms_i.add(cname)
            if cname.startswith("the "):
                terms_i.add(cname[4:])
        for v in ge.get("citation_variants", []):
            vn = fold_search(re.sub(r"\([^)]*\)", "", v.get("name", "")))
            for sub in vn.split("/"):
                sub = sub.strip()
                if len(sub) >= 4:
                    terms_i.add(sub)
        for la in ge.get("legacy_anchors") or []:
            la_s = fold_search(str(la).replace("-", " "))
            if len(la_s) >= 4:
                terms_i.add(la_s)
        pat_i = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in sorted(terms_i)) + r")\b") if terms_i else None
        ep_set_i: set[str] = set()
        sc_cnt_i = 0
        for eid, _, _, prose in beats:
            if pat_i is not None and pat_i.search(prose):
                ep_set_i.add(eid)
                sc_cnt_i += 1
        interior_counts[sl] = (len(ep_set_i), sc_cnt_i)

    return loc_counts, river_counts, corridor_counts, interior_counts


LOCATION_QUALIFIER_BY_SLUG: Dict[str, str] = {
    # India (State / UT)
    "awadh": "Uttar Pradesh",
    "beas-river": "Punjab",
    "bhagalpur": "Bihar",
    "bharuch": "Gujarat",
    "girnar": "Gujarat",
    "gorakhpur": "Uttar Pradesh",
    "hastinapur": "Uttar Pradesh",
    "himalayan-foothills": "Uttarakhand & Himachal Pradesh",
    "kalinga": "Odisha",
    "kannauj": "Uttar Pradesh",
    "kashi": "Uttar Pradesh",
    "kullu": "Himachal Pradesh",
    "kushinagar": "Uttar Pradesh",
    "magadh": "Bihar",
    "mathura": "Uttar Pradesh",
    "northern-hill-state": "Himachal Pradesh",
    "patna": "Bihar",
    "poonch": "Jammu & Kashmir",
    "prayagraj": "Uttar Pradesh",
    "rajgir": "Bihar",
    "saurashtra": "Gujarat",
    "shravanabelagola": "Karnataka",
    "shravasti": "Uttar Pradesh",
    "tamluk": "West Bengal",
    "ujjain": "Madhya Pradesh",
    "vaishali": "Bihar",
    "vindhya-forests": "Madhya Pradesh & Uttar Pradesh",
    # Pakistan (Province)
    "bajaur": "Khyber Pakhtunkhwa",
    "hund": "Khyber Pakhtunkhwa",
    "kekaya": "Punjab",
    "multan-republics": "Punjab",
    "peshawar": "Khyber Pakhtunkhwa",
    "pir-sar-peak": "Khyber Pakhtunkhwa",
    "porus-kingdom": "Punjab",
    "ravi-chenab-plains": "Punjab",
    "sialkot": "Punjab",
    "swat-fort": "Khyber Pakhtunkhwa",
    "tarbela": "Khyber Pakhtunkhwa",
    "taxila": "Punjab",
    # Outside India & Pakistan (Country)
    "babylon": "Iraq",
    "balkh": "Afghanistan",
    "herat": "Afghanistan",
    "hindu-kush": "Afghanistan & Pakistan",
    "ipsus": "Turkey",
    "kabul": "Afghanistan",
    "kamboja": "Afghanistan",
    "kandahar": "Afghanistan",
    "macedonia": "Greece",
    "persia": "Iran",
}


def fmt_plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular}" if n == 1 else f"{n} {plural}"


def render_where_index(
    all_locations: List[Dict[str, Any]],
    glossary_by_slug: Dict[str, Dict[str, Any]],
    glossary_entries: Optional[List[Dict[str, Any]]] = None,
    sources_map: Optional[Dict[str, Dict[str, Any]]] = None,
) -> str:
    by_slug = {l["slug"]: l for l in all_locations}
    loc_counts, river_counts, corridor_counts, interior_counts = compute_where_episode_scene_counts(all_locations, glossary_by_slug)

    # Index glossary citation variants & within-city places for rich A-Z search + nested sidebar rooms
    glossary_by_url: Dict[str, List[Dict[str, Any]]] = {}
    interiors_by_city: Dict[str, List[Dict[str, Any]]] = {}
    for e in glossary_by_slug.values():
        if e.get("type_section") != "Places":
            continue
        du = e.get("detail_url") or ""
        if du:
            base_du = du.split("#", 1)[0]
            glossary_by_url.setdefault(base_du, []).append(e)
        p_city = e.get("parent_city_slug") or ""
        if p_city:
            interiors_by_city.setdefault(p_city, []).append(e)
    for plist in interiors_by_city.values():
        plist.sort(key=lambda r: r["consolidated_name"].lower())

    total_locs = len(all_locations)
    total_rivers = len(RIVERS_DATA)
    mapped_rivers = sum(1 for r in RIVERS_DATA if r["pts"])
    total_hw = len(HIGHWAYS_DATA)
    total_entries = total_locs + total_rivers + total_hw

    locate_svg = (
        '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="7"/><line x1="12" y1="2" x2="12" y2="5"/>'
        '<line x1="12" y1="19" x2="12" y2="22"/><line x1="2" y1="12" x2="5" y2="12"/>'
        '<line x1="19" y1="12" x2="22" y2="12"/><circle cx="12" cy="12" r="2" fill="currentColor" stroke="none"/></svg>'
    )

    unified_items: List[Tuple[str, str]] = []

    for l in all_locations:
        slug = l["slug"]
        name = l["name"]
        state_lbl = LOCATION_QUALIFIER_BY_SLUG.get(slug, "")
        state_html = f'<span class="cw-where-item-state">, {esc(state_lbl)}</span>' if state_lbl else ""
        sets_n = int(l.get("sets") or 0)
        ep_n, sc_n = loc_counts.get(slug, (0, 0))
        stats_label = (
            f"{fmt_plural(sets_n, 'set', 'sets')}, "
            f"{fmt_plural(ep_n, 'episode', 'episodes')}, "
            f"{fmt_plural(sc_n, 'scene', 'scenes')}"
        )
        sets_cls = " has-sets" if sets_n > 0 else ""

        search_parts: List[str] = [
            name,
            state_lbl,
            l.get("modern_table", ""),
            l.get("region", ""),
            l.get("realm", ""),
            l.get("provenance", ""),
            l.get("kind", ""),
            "location",
            slug.replace("-", " "),
        ]
        url_key = f"/projects/starkodds/chanakya/where/{slug}/"
        seen_ge: set[str] = set()
        for ge in glossary_by_url.get(url_key, []) + ([glossary_by_slug[slug]] if slug in glossary_by_slug else []):
            gslug = ge.get("slug", "")
            if gslug in seen_ge:
                continue
            seen_ge.add(gslug)
            search_parts.append(ge.get("consolidated_name", ""))
            for v in ge.get("citation_variants", []):
                search_parts.append(v.get("name", ""))
            for la in ge.get("legacy_anchors", []):
                search_parts.append(str(la).replace("-", " "))
        search_hay = fold_search(" ".join(dict.fromkeys(p for p in search_parts if p)))

        city_children = interiors_by_city.get(slug, [])
        if city_children:
            sub_lis: List[str] = []
            for ch in city_children:
                ch_slug = ch["slug"]
                ch_name = no_emdash(ch["consolidated_name"])
                ch_anchor = ch.get("set_anchor")
                ch_href = f"/projects/starkodds/chanakya/where/{slug}/#{ch_anchor}" if ch_anchor else f"/projects/starkodds/chanakya/where/{slug}/#old-to-new-dictionary"
                ch_ep, ch_sc = interior_counts.get(ch_slug, (0, 0))
                ch_stats = f"{fmt_plural(ch_ep, 'episode', 'episodes')}, {fmt_plural(ch_sc, 'scene', 'scenes')}"
                ch_tokens = [ch_name, name, state_lbl, ch_slug.replace("-", " "), ch.get("district", ""), ch.get("meaning", "")]
                for v in ch.get("citation_variants", []):
                    ch_tokens.append(v.get("name", ""))
                for la in ch.get("legacy_anchors") or []:
                    ch_tokens.append(str(la).replace("-", " "))
                ch_hay = fold_search(" ".join(str(t) for t in ch_tokens if t))
                sub_lis.append(
                    f'          <li class="cw-where-subitem" data-parent-slug="{slug}" data-search="{esc(ch_hay)}">\n'
                    f'            <a class="cw-where-subitem-link" href="{esc(ch_href)}">'
                    f'<span class="cw-where-subitem-name">{esc(ch_name)}</span>'
                    f'<span class="cw-where-subitem-meta">({ch_stats})</span>'
                    f"</a>\n"
                    f'            <button type="button" class="cw-where-locate-btn is-sub" data-where-locate="{slug}" data-locate-kind="location" aria-label="Highlight {esc(name)} on map" title="Highlight {esc(name)} on map">{locate_svg}</button>\n'
                    f"          </li>"
                )
            sub_ul = (
                f'        <ul class="cw-where-sublist" data-where-sublist="{slug}">\n'
                + "\n".join(sub_lis)
                + "\n        </ul>"
            )
            item_html = (
                f'      <li class="cw-where-item has-children" data-item-kind="location" data-loc-slug="{slug}" data-loc-group="{esc(l.get("group", ""))}" data-search="{esc(search_hay)}">\n'
                f'        <div class="cw-where-item-row">\n'
                f'          <a class="cw-where-item-link" href="/projects/starkodds/chanakya/where/{slug}/">'
                f'<span class="cw-where-item-top"><span class="cw-where-item-name">{esc(name)}{state_html}</span> '
                f'<span class="cw-where-child-pill">{len(city_children)} inside</span></span>'
                f'<span class="cw-where-item-sets{sets_cls}">({stats_label})</span>'
                f"</a>\n"
                f'          <button type="button" class="cw-where-locate-btn" data-where-locate="{slug}" data-locate-kind="location" aria-label="Locate {esc(name)} on map" title="Locate {esc(name)} on map">{locate_svg}</button>\n'
                f"        </div>\n"
                f"{sub_ul}\n"
                f"      </li>"
            )
        else:
            item_html = (
                f'      <li class="cw-where-item" data-item-kind="location" data-loc-slug="{slug}" data-loc-group="{esc(l.get("group", ""))}" data-search="{esc(search_hay)}">\n'
                f'        <div class="cw-where-item-row">\n'
                f'          <a class="cw-where-item-link" href="/projects/starkodds/chanakya/where/{slug}/">'
                f'<span class="cw-where-item-top"><span class="cw-where-item-name">{esc(name)}{state_html}</span></span>'
                f'<span class="cw-where-item-sets{sets_cls}">({stats_label})</span>'
                f"</a>\n"
                f'          <button type="button" class="cw-where-locate-btn" data-where-locate="{slug}" data-locate-kind="location" aria-label="Locate {esc(name)} on map" title="Locate {esc(name)} on map">{locate_svg}</button>\n'
                f"        </div>\n"
                f"      </li>"
            )
        unified_items.append((name.lower(), item_html))

    for riv in RIVERS_DATA:
        rid = riv["id"]
        rname = no_emdash(riv["name"])
        rhref = riv["where_url"]
        if rhref.startswith("/projects/starkodds/chanakya/where/#"):
            rhref = "#" + rhref.split("#", 1)[1]
        ep_n, sc_n = river_counts.get(rid, (0, 0))
        r_stats = f"0 sets, {fmt_plural(ep_n, 'episode', 'episodes')}, {fmt_plural(sc_n, 'scene', 'scenes')}"
        search_hay = fold_search(
            f"{rname} {riv.get('citations', '')} {riv.get('summary', '')} {riv.get('theater', '')} river {rid.replace('-', ' ')}"
        )
        item_html = (
            f'      <li class="cw-where-item" data-item-kind="river" data-river-id="{rid}" data-search="{esc(search_hay)}">\n'
            f'        <div class="cw-where-item-row">\n'
            f'          <a class="cw-where-item-link" href="{esc(rhref)}">'
            f'<span class="cw-where-item-top"><span class="cw-where-item-name">{esc(rname)}</span> '
            f'<span class="cw-where-item-kind is-river">River</span></span>'
            f'<span class="cw-where-item-sets">({r_stats})</span>'
            f"</a>\n"
            f'          <button type="button" class="cw-where-locate-btn" data-where-locate="{rid}" data-locate-kind="river" aria-label="Locate {esc(rname)} on map" title="Locate {esc(rname)} on map">{locate_svg}</button>\n'
            f"        </div>\n"
            f"      </li>"
        )
        unified_items.append((rname.lower(), item_html))

    for hw in HIGHWAYS_DATA:
        hid = hw["id"]
        hname = no_emdash(hw["name"])
        stop_names = " ".join(by_slug[s]["name"] for s in hw.get("stops", []) if s in by_slug)
        ep_n, sc_n = corridor_counts.get(hid, (0, 0))
        h_stats = f"0 sets, {fmt_plural(ep_n, 'episode', 'episodes')}, {fmt_plural(sc_n, 'scene', 'scenes')}"
        search_hay = fold_search(
            f"{hname} {hw.get('description', '')} {stop_names} {hw.get('theater', '')} corridor highway road {hid.replace('-', ' ')}"
        )
        item_html = (
            f'      <li class="cw-where-item" data-item-kind="corridor" data-highway-id="{hid}" data-search="{esc(search_hay)}">\n'
            f'        <div class="cw-where-item-row">\n'
            f'          <button type="button" class="cw-where-item-link" data-where-locate="{hid}" data-locate-kind="corridor">'
            f'<span class="cw-where-item-top"><span class="cw-where-item-name">{esc(hname)}</span> '
            f'<span class="cw-where-item-kind is-corridor">Corridor</span></span>'
            f'<span class="cw-where-item-sets">({h_stats})</span>'
            f"</button>\n"
            f'          <button type="button" class="cw-where-locate-btn" data-where-locate="{hid}" data-locate-kind="corridor" aria-label="Locate {esc(hname)} on map" title="Locate {esc(hname)} on map">{locate_svg}</button>\n'
            f"        </div>\n"
            f"      </li>"
        )
        unified_items.append((hname.lower(), item_html))

    unified_items.sort(key=lambda pair: pair[0])
    loc_list_items = [pair[1] for pair in unified_items]

    # Preserve Archaeological & Material Record section verbatim (idempotent across runs)
    old_index = (WHERE_DIR / "_index.html").read_text(encoding="utf-8")
    arch_m = re.search(
        r'(<h2 id="archaeological-material-record">.*?)(?:<h2\s+id="old-to-new-dictionary">|<h2(?:\s+id="locations")?>Locations|<script\s+src="/scripts/chanakya-locations-map\.js")',
        old_index,
        re.S,
    )
    if not arch_m:
        raise RuntimeError("Could not locate archaeological-material-record block in existing where/_index.html")
    arch_block = rewrite_where_urls_in_text(no_emdash(arch_m.group(1)).rstrip())

    entries_list = glossary_entries if glossary_entries is not None else list(glossary_by_slug.values())
    smap = sources_map if sources_map is not None else load_sources_map()
    dictionary_block = render_where_dictionary_html(entries_list, smap)

    return f"""---
title: "Map of Chanakya's World"
seo_title: "Map of Chanakya's World: Ancient India (364-297 BCE) | Interactive Atlas"
heading: "Map of Chanakya's World"
linkTitle: "Where"
url: "/projects/starkodds/chanakya/where/"
aliases:
  - "/projects/chanakya/where/"
  - "/projects/chanakya/world/kingdoms/"
  - "/projects/chanakya/world/locations/"
  - "/projects/chanakya/world/cities/"
  - "/projects/chanakya/world/locations/uttarapatha-highway/"
description: "Interactive Macedonia-to-Bengal map of {total_locs} locations, {mapped_rivers} major rivers, and {total_hw} ancient corridors across Chanakya's 4th-century BCE world."
image: "/projects/starkodds/chanakya/images/pataliputra/pataliputra-locations-collage.jpg"
schema_type: "CollectionPage"
doc_id: "chanakya-locations"
collapsible: false
date: 2026-12-29
lastmod: {TODAY}
keywords:
  - "World of Chanakya locations"
  - "Ancient Bharat map"
  - "Macedonia to Bengal 4th century BCE map"
  - "Patna 3D atlas"
  - "Grand Trunk Road Uttarapatha"
  - "Taxila"
  - "Kashi"
  - "4th century BCE India map"
faqs:
  - q: "How many locations, rivers, and corridors are mapped in the World of Chanakya?"
    a: "The interactive map and searchable A-Z directory cover {total_locs} locations, {mapped_rivers} major rivers, and {total_hw} ancient corridors spanning from Macedonia, Babylon, and Persia across Taxila and Patna to Bengal and Karnataka."
  - q: "Can you zoom out from India all the way to Macedonia on the map?"
    a: "Yes. The map opens on Jambudweepe (Greece to India) by default, with one-click view presets to zoom in to Bharatvarshe (the Indian Subcontinent) and Aryavarte (Kabul to Kalinga)."
  - q: "Which location has the most detailed set documentation?"
    a: "Patna (ancient Pataliputra), the imperial capital of Magadh, features an interactive 3D city map and 31 illustrated sets across five districts, each documented with five consistent camera angles (wide, reverse, sightline, close detail, and night)."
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
  <a href="/projects/starkodds/chanakya/where/" class="is-active">Where</a>
  <a href="/projects/starkodds/chanakya/when/">When</a>
  <a href="/projects/starkodds/chanakya/how/">How</a>
  <a href="/projects/starkodds/chanakya/episodes/">Episodes</a>
  <a href="/projects/starkodds/chanakya/glossary/">Glossary</a>
  <a href="/projects/starkodds/chanakya/bibliography/">Citations</a>
  <a href="/projects/starkodds/chanakya/changelog/">Changelog</a>
  <div class="cw-search" data-cw-search>
    <input type="search" placeholder="Search people, places, terms..." aria-label="Search World of Chanakya" autocomplete="off">
    <div class="cw-search-results" data-cw-results hidden></div>
  </div>
</nav>
<script src="/scripts/chanakya-search.js" defer></script>
<p class="cw-made-with"><strong>How it was made:</strong> Built with <a href="/projects/llama-drama/">Llama Drama</a>&#x27;s <a href="/projects/llama-drama/lore-researcher/">Lore Researcher</a> and <a href="/projects/llama-drama/production-designer/">Production Designer</a> agents.</p>

<div class="cw-where-explorer" data-chanakya-geo-map>
  <div class="cw-geo-map-pane" data-where-map-pane>
    <div class="cw-geo-map-toolbar">
      <div class="cw-geo-toolbar-controls">
        <div class="cw-geo-name-toggle" role="group" aria-label="Map region view">
          <button type="button" class="cw-geo-toggle-btn is-active" data-geo-view="jambudweepe" title="Whole map from Greece to India">Jambudweepe</button>
          <button type="button" class="cw-geo-toggle-btn" data-geo-view="bharatvarshe" title="Indian Subcontinent: India, Pakistan, Bangladesh, Nepal, Bhutan, Sri Lanka, Afghanistan &amp; Myanmar">Bharatvarshe</button>
          <button type="button" class="cw-geo-toggle-btn" data-geo-view="aryavarte" title="Zoomed corridor from Kabul to Kalinga">Aryavarte</button>
        </div>
      </div>
    </div>
    <div class="cw-geo-map-stage" data-geo-stage>
      <svg class="cw-geo-map-svg" viewBox="0 0 1600 928" role="img" aria-label="Interactive map of Chanakya locations, rivers, and corridors from Macedonia to Bengal" data-geo-svg></svg>
      <div class="cw-geo-zoom-controls" role="group" aria-label="Map zoom controls">
        <button type="button" class="cw-geo-zoom-btn" data-geo-zoom="in" aria-label="Zoom in">+</button>
        <button type="button" class="cw-geo-zoom-btn is-reset" data-geo-zoom="reset" aria-label="Reset zoom">1x</button>
        <button type="button" class="cw-geo-zoom-btn" data-geo-zoom="out" aria-label="Zoom out">&minus;</button>
      </div>
    </div>
  </div>

  <aside class="cw-where-list-pane" aria-label="All locations, rivers, and corridors A to Z">
    <div class="cw-where-list-head">
      <div class="cw-where-search-row">
        <input type="search" class="cw-where-search-input" placeholder="Search locations, rivers, corridors..." aria-label="Search locations, rivers, and corridors A to Z" autocomplete="off" data-where-filter>
        <button type="button" class="cw-where-search-clear" data-where-clear hidden aria-label="Clear search">&times;</button>
      </div>
      <div class="cw-where-type-filters" role="group" aria-label="Filter directory by category">
        <button type="button" class="cw-where-type-btn" data-where-type="location" aria-pressed="false"><span class="cw-where-type-count" data-type-count="location">{total_locs}</span> Locations</button>
        <button type="button" class="cw-where-type-btn" data-where-type="river" aria-pressed="false"><span class="cw-where-type-count" data-type-count="river">{total_rivers}</span> Rivers</button>
        <button type="button" class="cw-where-type-btn" data-where-type="corridor" aria-pressed="false"><span class="cw-where-type-count" data-type-count="corridor">{total_hw}</span> Corridors</button>
      </div>
      <div class="cw-where-list-meta-row">
        <p class="cw-where-list-meta" data-where-status>{total_entries} entries &middot; A-Z</p>
        <button type="button" class="cw-where-show-all-btn" data-where-show-all hidden>Show all</button>
      </div>
    </div>
    <ul class="cw-where-list" data-where-list>
{chr(10).join(loc_list_items)}
    </ul>
    <div class="cw-where-empty" data-where-empty hidden>
      <p>No matching entries found.</p>
      <button type="button" class="cw-where-empty-reset" data-where-reset>Show all {total_entries}</button>
    </div>
  </aside>
</div>

{dictionary_block}

{arch_block}

<script src="/scripts/chanakya-locations-map.js" defer></script>
<script src="/scripts/chanakya-glossary-filter.js" defer></script>
"""


def rewrite_non_who_cross_links() -> int:
    chanakya_root = SITE / "content/projects/starkodds/chanakya"
    updated = 0
    for fp in chanakya_root.rglob("*.html"):
        rel = fp.relative_to(chanakya_root)
        # STRICTLY NEVER TOUCH /who/
        if rel.parts[0] == "who" or rel.parts[0] == "where":
            continue
        txt = fp.read_text(encoding="utf-8")
        new_txt = rewrite_where_urls_in_text(txt)
        if new_txt != txt:
            fp.write_text(new_txt, encoding="utf-8")
            updated += 1
    return updated


def sync_search_index(all_locations: List[Dict[str, Any]]) -> int:
    sidx = json.loads(SEARCH_INDEX_JSON.read_text(encoding="utf-8"))
    by_slug = {l["slug"]: l for l in all_locations}
    new_sidx: List[Dict[str, Any]] = []
    seen_where_urls: set[str] = set()

    for item in sidx:
        url = item.get("url", "")
        if "/projects/starkodds/chanakya/where/" in url:
            # Rewrite URL to new slug
            new_url = rewrite_where_urls_in_text(url)
            item["url"] = new_url
            # If it's a top-level location page (no fragment), drop old duplicate and re-add cleanly below
            if "#" not in new_url and new_url != "/projects/starkodds/chanakya/where/":
                continue
        new_sidx.append(item)

    for loc in all_locations:
        url = f"/projects/starkodds/chanakya/where/{loc['slug']}/"
        if url in seen_where_urls:
            continue
        seen_where_urls.add(url)
        title = no_emdash(loc["name"])
        summary = no_emdash(loc["modern_table"])
        fold_all = f"{title} {summary} {loc['region']} {loc['realm']}".lower()
        new_sidx.append(
            {
                "title": title,
                "devanagari": "",
                "kind": "Location",
                "url": url,
                "summary": summary,
                "fold_title": title.lower(),
                "fold_all": fold_all,
            }
        )

    SEARCH_INDEX_JSON.write_text(json.dumps(new_sidx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(seen_where_urls)


def render_subloc_dict_rows(
    rows_data: List[Dict[str, Any]],
    src_tooltips: Dict[str, str],
) -> str:
    tr_blocks: List[str] = []
    for r in rows_data:
        cons = r["consolidated_name"]
        name_head = f'<div class="cw-cons-name">{esc(cons)}</div>'
        rationale_p = f'<p class="cw-cons-rationale">{esc(r["rationale"])}</p>' if r.get("rationale") else ""
        name_cell = f"{name_head}{rationale_p}"

        li_items: List[str] = []
        for v in r.get("citation_variants") or []:
            vname = v["name"]
            vdeva = (v.get("devanagari") or "").strip()
            vsrcs = v.get("sources") or []
            parts = [f'<span class="cw-cite-name">{esc(vname)}</span>']
            if vdeva:
                parts.append(f'<span class="cw-glossary-deva">{esc(vdeva)}</span>')
            if vsrcs:
                chips = "".join(
                    f'<a href="/projects/starkodds/chanakya/bibliography/#{esc(sid)}" title="{esc(src_tooltips.get(sid, sid))}">{esc(sid)}</a>'
                    for sid in vsrcs
                )
                parts.append(f'<span class="cw-cite-refs">{chips}</span>')
            li_items.append("<li>" + " ".join(parts) + "</li>")

        cite_ul = '<ul class="cw-cite-list">' + "".join(li_items) + "</ul>"
        meaning_p = f'<p class="cw-cite-meaning">{esc(r["meaning"])}</p>' if r.get("meaning") else ""
        tr_blocks.append(
            f'      <tr id="dict-{esc(r["slug"])}">\n'
            f'        <td data-label="Names in Citations">{cite_ul}{meaning_p}</td>\n'
            f'        <td data-label="Name used in script">{name_cell}</td>\n'
            f"      </tr>"
        )
    return "\n".join(tr_blocks)


def render_subloc_dict_block(
    rows_data: List[Dict[str, Any]],
    src_tooltips: Dict[str, str],
) -> str:
    if not rows_data:
        return ""
    return (
        "    <!-- SUBLOC_DICT_START -->\n"
        '    <div class="cw-subloc-dict">\n'
        '      <p class="cw-subloc-dict-kicker">Old to New Dictionary</p>\n'
        '      <table class="cw-glossary-table cw-glossary-table--compact">\n'
        "        <thead>\n"
        "          <tr>\n"
        '            <th scope="col">Names in Citations</th>\n'
        '            <th scope="col">Name used in script</th>\n'
        "          </tr>\n"
        "        </thead>\n"
        "        <tbody>\n"
        + render_subloc_dict_rows(rows_data, src_tooltips)
        + "\n        </tbody>\n"
        "      </table>\n"
        "    </div>\n"
        "    <!-- SUBLOC_DICT_END -->"
    )


def render_historical_subloc_article(
    anchor_id: str,
    heading_tag: str,
    title: str,
    desc: str,
    rows_data: List[Dict[str, Any]],
    src_tooltips: Dict[str, str],
) -> str:
    dict_html = render_subloc_dict_block(rows_data, src_tooltips)
    return (
        "  <!-- EXTRA_SUBLOC_START -->\n"
        f'  <article class="city-loc-block is-historical" id="{esc(anchor_id)}">\n'
        f"    <{heading_tag}>{esc(title)}</{heading_tag}>\n"
        f'    <p class="city-loc-desc">{esc(desc)}</p>\n'
        + (dict_html + "\n" if dict_html else "")
        + "  </article>\n"
        "  <!-- EXTRA_SUBLOC_END -->"
    )


def build_patna_city_explorer_block(
    patna_html: str,
    glossary_entries: List[Dict[str, Any]],
) -> str:
    district_short = {
        "Royal Palace Complex (Rajamahala)": ("palace", "Palace"),
        "Aristocratic & Ministerial Quarter": ("ministers", "Ministers"),
        "Scholar & Commoner Quarter": ("scholars", "Scholars"),
        "Market & Commercial Spine (Nagara Bazaar)": ("market", "Market"),
        "Ganga Riverbank, Outskirts & Underworld": ("river", "River & Underworld"),
    }

    dict_by_anchor: Dict[str, List[Dict[str, Any]]] = {}
    for e in glossary_entries:
        if e.get("parent_city_slug") == "patna":
            anc = e.get("set_anchor")
            if anc:
                dict_by_anchor.setdefault(anc, []).append(e)

    sets_start = patna_html.find("<h2>Explore Patna by District")
    sets_end = patna_html.find('<div class="doc-section" id="visual-reference">', sets_start)
    sets_slice = patna_html[sets_start:sets_end] if sets_start != -1 and sets_end != -1 else patna_html

    cur_dist_key = "palace"
    cur_dist_label = "Palace"
    items: List[Tuple[str, str, str, str, str, str]] = []
    dist_counts: Dict[str, int] = {k: 0 for k, _ in district_short.values()}

    for tok in re.finditer(
        r'<h3>([^<]+)</h3>|<article class="city-loc-block([^"]*)" id="([^"]+)"[^>]*>\s*<h4>([^<]+)</h4>(?:\s*<p class="city-loc-desc">([^<]*)</p>)?',
        sets_slice,
    ):
        if tok.group(1):
            d_raw = html.unescape(tok.group(1)).strip()
            if d_raw in district_short:
                cur_dist_key, cur_dist_label = district_short[d_raw]
            continue
        extra_cls = tok.group(2) or ""
        set_id = tok.group(3)
        raw_title = no_emdash(html.unescape(tok.group(4)).strip())
        desc = no_emdash(html.unescape(tok.group(5) or "").strip())
        search_parts = [raw_title, desc, cur_dist_label, set_id.replace("-", " ")]
        for ge in dict_by_anchor.get(set_id, []):
            search_parts.append(ge.get("consolidated_name", ""))
            for v in ge.get("citation_variants", []):
                search_parts.append(v.get("name", ""))
            for la in ge.get("legacy_anchors") or []:
                search_parts.append(str(la).replace("-", " "))
        hay = fold_search(" ".join(p for p in search_parts if p))
        dist_counts[cur_dist_key] = dist_counts.get(cur_dist_key, 0) + 1
        meta_lbl = f"{cur_dist_label} · Historical site" if "is-historical" in extra_cls else f"{cur_dist_label} · 5 camera views"
        items.append((raw_title.lower(), set_id, raw_title, cur_dist_key, meta_lbl, hay))

    items.sort(key=lambda x: x[0])

    dist_btns = [
        f'<button type="button" class="cw-city-dist-btn" data-city-district="{k}" aria-pressed="false">'
        f'<span data-dist-count>{dist_counts.get(k, 0)}</span> {esc(lbl)}</button>'
        for k, lbl in district_short.values()
    ]
    li_blocks = [
        f'      <li class="cw-city-item" data-district="{d_key}" data-search="{esc(hay)}">\n'
        f'        <a class="cw-city-item-link" href="#{esc(anchor)}">'
        f'<span class="cw-where-item-name">{esc(title)}</span>'
        f'<span class="cw-city-item-meta">{esc(meta)}</span>'
        f"</a>\n"
        f"      </li>"
        for _, anchor, title, d_key, meta, hay in items
    ]

    return (
        "<!-- CITY_EXPLORER_START -->\n"
        '<div class="cw-city-explorer" data-city-explorer>\n'
        '  <div class="cw-city-map-pane">\n'
        '    <iframe src="/projects/starkodds/chanakya/maps/pataliputra/pataliputra-map.html" title="Patna Interactive 3D Map" loading="lazy"></iframe>\n'
        "  </div>\n"
        '  <aside class="cw-city-list-pane" aria-label="Places inside Patna A to Z">\n'
        '    <div class="cw-where-list-head">\n'
        '      <div class="cw-where-search-row">\n'
        '        <input type="search" class="cw-where-search-input" placeholder="Search Patna places (e.g. Treasury, Suganga, brick pit)..." aria-label="Search places inside Patna" autocomplete="off" data-city-filter>\n'
        '        <button type="button" class="cw-where-search-clear" data-city-clear hidden aria-label="Clear search">&times;</button>\n'
        "      </div>\n"
        '      <div class="cw-city-dist-filters" role="group" aria-label="Filter Patna places by district">\n'
        + "\n".join("        " + b for b in dist_btns)
        + "\n      </div>\n"
        '      <div class="cw-where-list-meta-row">\n'
        f'        <p class="cw-where-list-meta" data-city-status>{len(items)} places inside Patna &middot; A-Z</p>\n'
        '        <button type="button" class="cw-where-show-all-btn" data-city-show-all hidden>Show all</button>\n'
        "      </div>\n"
        "    </div>\n"
        '    <ul class="cw-where-list">\n'
        + "\n".join(li_blocks)
        + "\n    </ul>\n"
        '    <div class="cw-where-empty" data-city-empty hidden>\n'
        "      <p>No matching Patna places found.</p>\n"
        f'      <button type="button" class="cw-where-empty-reset" data-city-reset>Show all {len(items)}</button>\n'
        "    </div>\n"
        "  </aside>\n"
        "</div>\n"
        "<!-- CITY_EXPLORER_END -->"
    )


def upgrade_city_subpages(
    all_locations: List[Dict[str, Any]],
    glossary_by_slug: Dict[str, Dict[str, Any]],
    glossary_entries: List[Dict[str, Any]],
    sources_map: Dict[str, Dict[str, Any]],
) -> List[str]:
    src_tooltips: Dict[str, str] = {
        sid: no_emdash(f"{s['author']}: {s['title']}") for sid, s in sources_map.items()
    }
    loc_name_by_slug = {l["slug"]: l["name"] for l in all_locations}
    city_slugs = sorted({e["parent_city_slug"] for e in glossary_entries if e.get("parent_city_slug")})
    updated: List[str] = []

    for cslug in city_slugs:
        cpath = WHERE_DIR / f"{cslug}.html"
        if not cpath.exists():
            continue
        cname = loc_name_by_slug.get(cslug, cslug.title())
        txt = cpath.read_text(encoding="utf-8")

        # 1. Restore compact single-city Names in Citations at top (keeps 3D map above the fold!)
        top_cites = render_names_in_citations_html(glossary_by_slug.get(cslug))
        if top_cites and "<!-- NAMES_IN_CITATIONS_START -->" in txt:
            txt = re.sub(
                r"<!-- NAMES_IN_CITATIONS_START -->.*?<!-- NAMES_IN_CITATIONS_END -->",
                lambda _m: top_cites,
                txt,
                count=1,
                flags=re.S,
            )

        # 2. Clean any previously injected strips / extra sub-location cards / inline subloc tables (idempotent)
        txt = re.sub(r"\n?<!-- CITY_INTERIORS_STRIP_START -->.*?<!-- CITY_INTERIORS_STRIP_END -->\n?", "\n", txt, flags=re.S)
        txt = re.sub(r"\n?\s*<!-- EXTRA_SUBLOC_START -->.*?<!-- EXTRA_SUBLOC_END -->\n?", "\n", txt, flags=re.S)
        txt = re.sub(r"\n?\s*<!-- SUBLOC_DICT_START -->.*?<!-- SUBLOC_DICT_END -->", "", txt, flags=re.S)

        # Map sub-location dictionary rows by set_anchor
        dict_by_anchor: Dict[str, List[Dict[str, Any]]] = {}
        for e in glossary_entries:
            if e.get("parent_city_slug") == cslug and e.get("set_anchor"):
                dict_by_anchor.setdefault(e["set_anchor"], []).append(e)
        for rows in dict_by_anchor.values():
            rows.sort(key=lambda r: r["consolidated_name"].lower())

        # 3. Inject unillustrated historical sub-locations, clean legacy set headings, & update section H2
        if cslug == "patna":
            patna_clean_headings = {
                "pataliputra-palace-corridor-entrance": "Royal Palace Main Gate & Colonnaded Corridor",
                "pataliputra-vasantotsava-courtyard": "Central Palace Courtyard",
                "pataliputra-main-palace-hall": "Patna's Royal Palace (Main Assembly Hall)",
                "pataliputra-council-of-ministers": "The Inner War Room (Council Chamber)",
                "pataliputra-nandas-chambers": "Dhanananda's Private Chambers",
                "pataliputra-royal-treasury": "The Royal Treasury & Underground Vault",
                "pataliputra-senapati-chamber": "War Chamber & Armory",
                "pataliputra-royal-stables": "Royal Stables & Cavalry Quarters",
                "pataliputra-street-near-shakatara": "Ministerial Lane near Shaktar's House",
                "pataliputra-shakatara-courtyard": "Shaktar's House: Courtyard, Porch & Upper Terrace",
                "pataliputra-shakatara-office": "Shaktar's House: Private Office & Audit Hall",
                "pataliputra-raksasa-residence": "Minister Rakshasa & Vararuchi Residences",
                "pataliputra-ajaya-residence": "Dance Hall & Courtesan Quarter",
                "pataliputra-chanakya-house": "Chanakya's Mud Hut",
                "pataliputra-angada-house": "Commoner Lanes & Cottages",
                "pataliputra-western-son-gate": "Western Trade Gate (Son River Approach)",
                "pataliputra-market-main-spine": "Pushpa Chowk & Main Bazaar Spine",
                "pataliputra-market-spice-textile-row": "Market Sub-District: Spice, Grain & Textile Stalls",
                "pataliputra-market-craft-scribe-row": "Market Sub-District: Pottery, Smiths & Moneychangers",
                "pataliputra-southern-highway-gate": "Southern Highway Gate (Main City Entrance)",
                "pataliputra-royal-proclamation-courtyard": "Royal Proclamation Square",
                "pataliputra-dungeons": "Underground Brick Pit (Palace Dungeons)",
                "pataliputra-tavern-exterior": "Patna Tavern Exterior & Night Alley",
                "pataliputra-tavern-interior": "Patna Tavern Interior",
                "pataliputra-shishupala-hideout": "Underground Rebel Hideout & Alley",
                "pataliputra-eastern-harbor-ghat": "Patna's River Steps & Eastern Harbor Dock",
                "pataliputra-ganga-riverbank": "Ganga Riverbank & Bathing Steps",
                "pataliputra-cremation-grounds": "Cremation Grounds (Downstream Ganga Edge)",
                "pataliputra-secret-palace-tunnel": "Secret Tunnel (Underground Palace Escape Passage)",
                "pataliputra-hidden-river-postern": "Eastern Palisade Culvert & Cremation Trail",
                "pataliputra-distant-ganga-vista": "Distant Panorama of Patna (Ganga Approach)",
            }
            for bid, clean_h in patna_clean_headings.items():
                txt = re.sub(
                    rf'(<article class="city-loc-block[^"]*" id="{re.escape(bid)}"[^>]*>\s*<h4>)([^<]+)(</h4>)',
                    lambda m, ch=clean_h: m.group(1) + esc(ch) + m.group(3),
                    txt,
                    count=1,
                )
            txt = re.sub(
                r"<h2>Explore Patna by District(?:\s*\(\d+ Locations\))?</h2>",
                "<h2>Explore Patna by District (33 Locations)</h2>",
                txt,
                count=1,
            )
            kumrahar_entry = glossary_by_slug.get("patna-s-great-pillared-hall")
            if kumrahar_entry:
                kumrahar_card = render_historical_subloc_article(
                    "pataliputra-kumrahar",
                    "h4",
                    "Patna's Great Pillared Hall (Kumrahar)",
                    kumrahar_entry.get("meaning", ""),
                    [kumrahar_entry],
                    src_tooltips,
                )
                txt = re.sub(
                    r"(  <h3>Aristocratic (?:&amp;|&) Ministerial Quarter</h3>)",
                    lambda m: kumrahar_card + "\n" + m.group(1),
                    txt,
                    count=1,
                )
            garden_entry = glossary_by_slug.get("the-overgrown-old-garden")
            if garden_entry:
                garden_card = render_historical_subloc_article(
                    "pataliputra-jirnodyana",
                    "h4",
                    "The Overgrown Old Garden",
                    garden_entry.get("meaning", ""),
                    [garden_entry],
                    src_tooltips,
                )
                txt = txt.replace(
                    '</div>\n\n<div class="doc-section" id="visual-reference">',
                    garden_card + '\n</div>\n\n<div class="doc-section" id="visual-reference">',
                    1,
                )
        elif cslug == "taxila":
            taxila_clean_headings = {
                "taksasila-gurukula": "Taxila University & Assembly Hall",
                "taksasila-palace-dungeon": "Taxila Royal Palace, Dungeons & Tavern",
            }
            for bid, clean_h in taxila_clean_headings.items():
                txt = re.sub(
                    rf'(<article class="city-loc-block[^"]*" id="{re.escape(bid)}"[^>]*>\s*<h3>)([^<]+)(</h3>)',
                    lambda m, ch=clean_h: m.group(1) + esc(ch) + m.group(3),
                    txt,
                    count=1,
                )
            txt = re.sub(
                r"<h2>(?:Sets in Taxila|Explore Places Inside Taxila[^<]*)</h2>",
                "<h2>Explore Places Inside Taxila (4 Locations)</h2>",
                txt,
                count=1,
            )
            extra_taxila: List[str] = []
            sirkap_e = glossary_by_slug.get("taxila-s-later-planned-city")
            if sirkap_e:
                extra_taxila.append(
                    render_historical_subloc_article(
                        "taxila-sirkap",
                        "h3",
                        "Taxila's Later Planned City (Sirkap)",
                        sirkap_e.get("meaning", ""),
                        [sirkap_e],
                        src_tooltips,
                    )
                )
            tamra_e = glossary_by_slug.get("tamra-stream")
            if tamra_e:
                extra_taxila.append(
                    render_historical_subloc_article(
                        "taxila-tamra-stream",
                        "h3",
                        "Tamra Stream",
                        tamra_e.get("meaning", ""),
                        [tamra_e],
                        src_tooltips,
                    )
                )
            if extra_taxila:
                txt = txt.replace(
                    '</div>\n\n<div class="doc-section" id="visual-reference">',
                    "\n".join(extra_taxila) + '\n</div>\n\n<div class="doc-section" id="visual-reference">',
                    1,
                )
        elif cslug == "vaishali":
            txt = re.sub(
                r'(<article class="city-loc-block[^"]*" id="vaisali-ganaparisad-hall"[^>]*>\s*<h3>)([^<]+)(</h3>)',
                lambda m: m.group(1) + "Vaishali Assembly Hall" + m.group(3),
                txt,
                count=1,
            )
            txt = re.sub(
                r"<h2>(?:Sets in Vaishali|Explore Places Inside Vaishali[^<]*)</h2>",
                "<h2>Explore Places Inside Vaishali (1 Location)</h2>",
                txt,
                count=1,
            )

        # 4. Inject inline Old to New Dictionary rows right below description & above images in every matching city-loc-block
        def inject_into_article(m: re.Match) -> str:
            art = m.group(0)
            aid = m.group(1)
            if "<!-- SUBLOC_DICT_START -->" in art:
                return art
            rows = dict_by_anchor.get(aid)
            if not rows:
                return art
            sub_dict = render_subloc_dict_block(rows, src_tooltips)
            fig_m = re.search(r'(\n?[ \t]*<figure class="city-loc-hero")', art)
            if fig_m:
                pos = fig_m.start()
                return art[:pos] + "\n" + sub_dict + art[pos:]
            return art[:-len("</article>")] + sub_dict + "\n  </article>"

        txt = re.sub(
            r'<article class="city-loc-block[^"]*" id="([^"]+)"[^>]*>.*?</article>',
            inject_into_article,
            txt,
            flags=re.S,
        )

        # 5. On Patna: rebuild side-by-side 3D Map + 33-place Explorer now that historical cards exist
        if cslug == "patna":
            explorer_block = build_patna_city_explorer_block(txt, glossary_entries)
            if "<!-- CITY_EXPLORER_START -->" in txt:
                txt = re.sub(
                    r"<!-- CITY_EXPLORER_START -->.*?<!-- CITY_EXPLORER_END -->",
                    lambda _m: explorer_block,
                    txt,
                    count=1,
                    flags=re.S,
                )
            elif '<div class="map-embed-frame">' in txt:
                txt = re.sub(
                    r'<div class="map-embed-frame">.*?</div>',
                    lambda _m: explorer_block,
                    txt,
                    count=1,
                    flags=re.S,
                )

        cpath.write_text(txt, encoding="utf-8")
        updated.append(cslug)
    return updated


def main() -> None:
    index_only = "--index-only" in sys.argv[1:]

    # Build unified 58-location list for locations.json / _index.html
    all_locations: List[Dict[str, Any]] = []
    for loc in KEPT_31_LOCATIONS:
        all_locations.append(
            {
                "slug": loc["slug"],
                "name": no_emdash(loc["name"]),
                "modern_table": no_emdash(loc["modern_table"]),
                "lat": loc["lat"],
                "lng": loc["lng"],
                "region": no_emdash(loc["region"]),
                "realm": no_emdash(loc["realm"]),
                "sets": loc["sets"],
                "kind": loc["kind"],
                "tier": loc["tier"],
                "provenance": loc["provenance"],
                "group": loc["group"],
            }
        )
    for loc in GENERATED_27_LOCATIONS:
        all_locations.append(
            {
                "slug": loc["slug"],
                "name": no_emdash(loc["name"]),
                "modern_table": no_emdash(loc["modern_table"]),
                "lat": loc["lat"],
                "lng": loc["lng"],
                "region": no_emdash(loc["region"]),
                "realm": no_emdash(loc["realm"]),
                "sets": 0,
                "kind": loc["kind"],
                "tier": loc["tier"],
                "provenance": loc["provenance"],
                "group": loc["group"],
            }
        )

    if index_only:
        glossary_by_slug = sync_glossary_concordance()
        out_json = {
            "locations": all_locations,
            "rivers": RIVERS_DATA,
            "highways": HIGHWAYS_DATA,
        }
        LOCATIONS_JSON.write_text(json.dumps(out_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        dict_data = json.loads(DICT_JSON.read_text(encoding="utf-8"))
        entries_list = dict_data.get("glossary_concordance", {}).get("entries", [])
        glossary_by_slug = {e["slug"]: e for e in entries_list}
        sources_map = load_sources_map()
        (WHERE_DIR / "_index.html").write_text(
            render_where_index(all_locations, glossary_by_slug, entries_list, sources_map),
            encoding="utf-8",
        )
        upgraded = upgrade_city_subpages(all_locations, glossary_by_slug, entries_list, sources_map)
        sync_search_index(all_locations)
        print(
            f"OK (index-only): /where/_index.html updated ({len(all_locations)} A-Z locations + Old to New Dictionary) "
            f"| upgraded city sub-pages: {', '.join(upgraded)}"
        )
        return

    # 1. Sync Glossary Concordance (mirror + shortened Script Names + new URLs)
    glossary_by_slug = sync_glossary_concordance()

    # 2. Remove folded pataligrama.html if still present
    pataligrama_file = WHERE_DIR / "pataligrama.html"
    if pataligrama_file.exists():
        pataligrama_file.unlink()

    # 3. Migrate all 31 kept existing rich pages to Script-Name slugs + Names in Citations
    for loc in KEPT_31_LOCATIONS:
        migrate_kept_page(loc, glossary_by_slug)

    # 4. Generate all 27 standalone Script-Name pages (removing stale old generated files)
    sources_map = load_sources_map()
    www = json.loads(WWW_JSON.read_text(encoding="utf-8"))
    www_events = www.get("events", [])
    eras_map = {er["era_id"]: no_emdash(er.get("label", er.get("title", er["era_id"]))) for er in www.get("eras", [])}
    who_titles = build_who_titles()
    how_map = load_how_map()
    passages_bank = json.loads(PASSAGE_BANK_JSON.read_text(encoding="utf-8"))
    episodes_data = build_episode_blobs()

    for loc in GENERATED_27_LOCATIONS:
        old_slug = loc.get("old_slug", "")
        new_slug = loc["slug"]
        page_html = render_generated_location_page(
            loc, glossary_by_slug, sources_map, www_events, eras_map, who_titles, how_map, passages_bank, episodes_data
        )
        (WHERE_DIR / f"{new_slug}.html").write_text(page_html, encoding="utf-8")
        if old_slug and old_slug != new_slug:
            old_p = WHERE_DIR / f"{old_slug}.html"
            if old_p.exists():
                old_p.unlink()

    # 5. Write expanded locations.json
    out_json = {
        "locations": all_locations,
        "rivers": RIVERS_DATA,
        "highways": HIGHWAYS_DATA,
    }
    LOCATIONS_JSON.write_text(json.dumps(out_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 6. Write updated /where/_index.html & city sub-pages with interior sites
    dict_data = json.loads(DICT_JSON.read_text(encoding="utf-8"))
    entries_list = dict_data.get("glossary_concordance", {}).get("entries", [])
    (WHERE_DIR / "_index.html").write_text(
        render_where_index(all_locations, glossary_by_slug, entries_list, sources_map),
        encoding="utf-8",
    )
    upgrade_city_subpages(all_locations, glossary_by_slug, entries_list, sources_map)

    # 7. Rewrite cross-links in non-/who/ content files & sync search-index.json
    rewritten_files = rewrite_non_who_cross_links()
    search_locs = sync_search_index(all_locations)

    print(
        f"OK: {len(all_locations)} /where/ locations (31 migrated + 27 generated) | "
        f"{len(RIVERS_DATA)} rivers | {len(HIGHWAYS_DATA)} corridors | "
        f"{rewritten_files} non-/who/ files updated | {search_locs} search-index locations"
    )


if __name__ == "__main__":
    main()
