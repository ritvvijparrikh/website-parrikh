#!/usr/bin/env python3
"""
Master Script-Name /who/ generator, migrator & sitewide character-name normalizer
for World of Chanakya (StarkOdds).

Responsibilities:
1. Migrates all 143 /who/ character pages to locked modern Script Names and clean
   URL slugs (splitting 5 multi-person compound pages into 11 individual pages,
   folding 6 fold_to_role duplicates into their locked targets, and modernizing
   every standalone character title and slug), preserving 100% of old URLs in
   Hugo `aliases:` and classical variants in `alternate_names:` (Person JSON-LD).
2. Injects `## Names in Citations` (IAST + Devanagari + Greek/Pali + clickable
   SRC-### badges) and live `## Episodes & Scenes (8 Seasons, 54 Episodes)`
   from `cleaned_up/series_outline.json` onto every /who/ page, removes the
   stale `/world/` breadcrumb, and repairs truncated meta descriptions.
3. Syncs `old_to_new_dictionary.json["glossary_concordance"]` (never modifying
   `dictionary["entries"]`) so 100% of /who/ pages have valid StarkOdds
   `detail_url`s and full provenance.
4. Rebuilds `/who/_index.html` into an interactive searchable/filterable
   directory (By Faction + A-Z view, live search, scope & provenance filters,
   portraits & voice players preserved) with inline `#old-to-new-dictionary`.
5. Rewrites all ~8,100 `/who/<old>/` URLs and normalizes editorial legacy
   character names across the entire website (strictly protecting verbatim
   `<blockquote>` quotes, `Names in Citations`, `#old-to-new-dictionary` col 1,
   `History vs. Drama`, `Primary Source Excerpts`, `aliases:`, `alternate_names:`,
   `data-search`, work titles, and media filenames).
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

ROOT = Path("/Users/ritvvijparrikh/dev/humane-apps")
SITE = ROOT / "website-parrikh"
CHAN_DIR = SITE / "content/projects/starkodds/chanakya"
WHO_DIR = CHAN_DIR / "who"
STATIC_CHAN = SITE / "static/projects/starkodds/chanakya"
SOURCES_JSON = STATIC_CHAN / "bibliography/sources.json"
SEARCH_INDEX_JSON = STATIC_CHAN / "search-index.json"
DICT_JSON = ROOT / "chanakya/rea/world/old_to_new_dictionary.json"
OUTLINE_JSON = ROOT / "chanakya/audio-episodes/run_2/cleaned_up/series_outline.json"

BASE_URL = "/projects/starkodds/chanakya"
TODAY = "2026-12-31"


def no_emdash(text: str) -> str:
    if not text:
        return ""
    s = (
        text.replace("—", ", ")
        .replace("–", "-")
        .replace("&mdash;", ", ")
        .replace("&#8212;", ", ")
        .replace("&#x2014;", ", ")
    )
    return re.sub(r"\s{2,}", " ", s).strip()


def esc(text: str) -> str:
    return html.escape(no_emdash(text), quote=True)


def yaml_esc(text: str) -> str:
    return no_emdash(text).replace("\\", "\\\\").replace('"', '\\"')


def strip_diacritics(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(s))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def slugify_clean(name: str) -> str:
    s = strip_diacritics(name).lower()
    s = s.replace("'", "").replace("\u2019", "")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


# =============================================================================
# 1. MASTER CHARACTER REGISTRY (143 legacy /who/ stems -> 143 clean Script-Name pages)
#    - 6 fold_to_role duplicates fold into their locked target
#    - 5 multi-person compound files split into 11 clean individual pages
#    - All remaining 132 pages map 1:1 to locked modern Script Names & slugs
# =============================================================================

# Tuple format: (new_slug, script_name, primary_source_stem, extra_source_stems, gc_lookup_name)
# primary_source_stem: existing /who/<stem>.html to read content from (or new_slug if already migrated)
# extra_source_stems: folded old stems whose URLs & citations merge into this page
# gc_lookup_name: matching consolidated_name in old_to_new_dictionary.json["glossary_concordance"] (if any)

CHARACTER_SPECS: List[Tuple[str, str, str, List[str], Optional[str]]] = [
    # --- Core & Concordance Characters (1:1 and folded) ---
    ("chanakya", "Chanakya", "vishnugupta", [], "Chanakya"),
    ("chandragupta", "Chandragupta", "candragupta", [], "Chandragupta"),
    ("dhanananda", "Dhanananda", "dhanananda", [], "Dhanananda"),
    ("mahapadma-nanda", "Mahapadma Nanda", "mahapadma-nanda", [], "Mahapadma Nanda"),
    ("minister-rakshasa", "Minister Rakshasa", "amatya-raksasa", [], "Minister Rakshasa"),
    ("prime-minister-shaktar", "Prime Minister Shaktar", "shaktar", [], "Prime Minister Shaktar"),
    ("minister-varun", "Minister Varun", "mahamantri-vararuci", [], "Prime Minister Vararuchi"),
    ("alexander", "Alexander", "alaksendra", [], "Alexander"),
    ("king-porus", "King Porus", "king-purusottama", [], "King Porus"),
    ("ambhi", "Ambhi", "king-ambhi", [], "Ambhi"),
    ("old-king-of-taxila", "Old King of Taxila", "raja-ambhiraja", [], "Old King of Taxila"),
    ("king-parvatak", "King Parvatak", "parvatesvara", [], "King Parvatak"),
    ("prince-malay", "Prince Malay", "malayaketu", [], "Prince Malay"),
    ("prince-pabbata", "Prince Pabbata", "pabbata", [], "Prince Pabbata"),
    ("queen-mura", "Queen Mura", "mura", [], "Queen Mura"),
    ("queen-durdhara", "Queen Durdhara", "durdhara", [], "Queen Durdhara"),
    ("bindusara", "Bindusara", "bindusara", [], "Bindusara"),
    ("teacher-chanak", "Teacher Chanak", "acarya-canaka", [], "Teacher Chanak"),
    ("teacher-indradatta", "Teacher Indradatta", "acarya-indradatta", [], "Teacher Indradatta"),
    ("teacher-bhadra", "Teacher Bhadra", "sthulabhadra", [], "Teacher Bhadra"),
    ("guru-bahu", "Guru Bahu", "bhadrabahu", [], "Guru Bahu"),
    ("general-bhadrasala", "General Bhadrasala", "senapati-bhadrasala", [], "General Bhadrasala"),
    ("general-shikhar", "General Shikhar", "senapati-sikharasena", [], "General Shikhar"),
    ("palace-captain", "Palace Captain", "vakranasa", [], "Palace Captain"),
    ("treasurer", "Treasurer", "koshadhyaksha", [], None),
    ("gate-and-seal-chief", "Gate and Seal Chief", "mudradhyaksa", [], "Gate and Seal Chief"),
    ("cavalry-chief", "Cavalry Chief", "asvadhyaksa", [], "Cavalry Chief"),
    ("republic-council-chief", "Republic Council Chief", "ganaparisad-chief", [], "Republic Council Chief"),
    ("queen", "Queen", "maharani", [], None),
    ("king-of-kekaya", "King of Kekaya", "kaikeyaraja", [], None),
    ("shaktars-ancestor", "Shaktar's Ancestor", "kalpaka", [], "Shaktar's ancestor"),
    ("minister-subandhu", "Minister Subandhu", "subandhu", [], "Minister Subandhu"),
    ("seth-chandan", "Seth Chandan", "candandasa", [], "Seth Chandan"),
    ("bhikshu-jiva", "Bhikshu Jiva", "bhante-jivasiddhi", [], "Bhikshu Jiva"),
    ("scribe-das", "Scribe Das", "sakatadasa", [], "Scribe Das"),
    ("siddharth", "Siddharth", "siddharthaka", [], "Siddharth"),
    ("nipun", "Nipun", "nipunaka", [], "Nipun"),
    ("bhaguray", "Bhaguray", "bhagurayana", [], "Bhaguray"),
    ("viradha", "Viradha", "viradhagupta", [], "Viradha"),
    ("shveta", "Shveta", "sveta", [], "Shveta"),
    ("the-boatman", "The Boatman", "shishupala", [], "the boatman"),
    ("charioteers-mother", "Charioteer's Mother", "angadas-mother", [], "Angada's Mother"),
    ("vaidya-abhay", "Vaidya Abhay", "abhayadatta", [], "Vaidya Abhay"),
    ("pramod", "Pramod", "pramodaka", [], "Pramod"),
    ("captain-pravir", "Captain Pravir", "praviraka", [], "Captain Pravir"),
    ("garrison-officer-bala", "Garrison Officer Bala", "balagupta", [], "Garrison officer Bala"),
    ("kosha", "Kosha", "kosha-upakosha", [], "Kosha"),
    ("seleucus", "Seleucus", "seleucus-nicator", [], "Seleucus"),
    ("megasthenes", "Megasthenes", "megasthenes", [], "Megasthenes"),
    ("governor-philip", "Governor Philip", "philippus", [], "Governor Philip"),
    ("governor-peithon", "Governor Peithon", "peithon", [], "Governor Peithon"),
    ("governor-pushya", "Governor Pushya", "pushyagupta", [], "Governor Pushya"),
    ("commander-eudemos", "Commander Eudemos", "eudemos", [], "Commander Eudemos"),
    ("general-craterus", "General Craterus", "craterus", [], "General Craterus"),
    ("admiral-nearchus", "Admiral Nearchus", "nearchus", [], "Admiral Nearchus"),
    ("general-coenus", "General Coenus", "coenus", [], "General Coenus"),
    ("king-abhisar", "King Abhisar", "abhisares", [], "King Abhisar"),
    ("king-shashi", "King Shashi", "shashigupta", [], "King Shashi"),
    ("king-mushika-of-sindh", "King Mushika of Sindh", "musicanus", [], "King Mushika of Sindh"),
    ("king-bhagala", "King Bhagala", "phegelas", [], "King Bhagala"),
    ("king-chitravarma-of-kullu", "King Chitravarma of Kullu", "citravarman", [], "King Chitravarma of Kullu"),
    ("king-pushkar", "King Pushkar", "king-of-kasmira", [], "King Pushkar"),
    ("king-of-nepal", "King of Nepal", "king-of-nepala", [], "King of Nepal"),
    ("king-kalashoka", "King Kalashoka", "kalashoka", ["mahanandin"], "King Kalashoka"),
    ("maniya-the-highway-bandit-chief", "Maniya, the Highway Bandit Chief", "maniyatappo", [], "Maniya, the highway bandit chief"),
    ("neighboring-sindh-chiefs", "Neighboring Sindh Chiefs", "sambus-oxycanus", [], "Neighboring Sindh chiefs"),
    ("parvataks-brother-virodhak", "Parvatak's Brother Virodhak", "vairodhaka", [], "Parvatak's brother Virodhak"),
    ("the-aging-nanda-elder", "The Aging Nanda Elder", "sarvarthasiddhi", [], "The Aging Nanda Elder"),
    ("one-of-the-elder-nanda-brothers", "One of the Elder Nanda Brothers", "sukalpa", [], "One of the elder Nanda brothers"),
    ("the-bedroom-assassin", "The Bedroom Assassin", "varvaraka", [], "The bedroom assassin"),
    ("the-camp-gate-captain", "The Camp Gate Captain", "jajali", [], "The camp gate captain"),
    ("the-gate-saboteur", "The Gate Saboteur", "bibhatsaka", [], "The gate saboteur"),
    ("the-jain-teacher", "The Jain Teacher", "susthita", ["the-junior-treasury-clerk"], "The junior treasury clerk"),
    ("the-mountain-town-elder", "The Mountain Town Elder", "meroes-akuphis", [], "The mountain town elder"),
    ("the-palace-mason", "The Palace Mason", "daruvarman", [], "The palace mason"),
    ("the-regent-in-greece", "The Regent in Greece", "antipater", [], "The regent in Greece"),
    ("the-salt-range-king", "The Salt Range King", "sophytes", [], "The Salt Range king"),
    ("the-senior-jain-abbot", "The Senior Jain Abbot", "sambhutavijaya", [], "The senior Jain abbot"),
    ("two-undercover-jewel-brokers", "Two Undercover Jewel Brokers", "unduraka-vishvavasu", [], "Two undercover jewel brokers"),
    ("a-local-merchant", "A Local Merchant", "acala-dirghachakshus", [], "A local merchant"),
    ("a-planted-mauryan-defector", "A Planted Mauryan Defector", "purusadatta", [], "A planted Mauryan defector"),
    ("alexanders-deputy", "Alexander's Deputy", "hephaestion", [], "Alexander's deputy"),
    ("alexanders-senior-marshal", "Alexander's Senior Marshal", "ptolemy-perdiccas", [], "Alexander's senior marshal"),
    ("bindusaras-younger-minister", "Bindusara's Younger Minister", "khallataka-radhagupta", [], "Bindusara's younger minister"),
    ("chanakyas-messenger", "Chanakya's Messenger", "sarngarava", [], "Chanakya's messenger"),
    ("poruss-forward-commander", "Porus's Forward Commander", "spitaces", [], "Porus's forward commander"),
    ("rakshasas-courier", "Rakshasa's Courier", "durlabha-karabhaka", [], "Rakshasa's courier"),
    ("seleucus-chief-scout", "Seleucus's Chief Scout", "patrocles", [], "Seleucus's chief scout"),
    ("seleucus-son", "Seleucus's Son", "antiochus-i", [], "Seleucus's son"),

    # --- Folded Role Targets (6 duplicates folded in!) ---
    ("alexanders-greek-chronicler", "Alexander's Greek Chronicler", "aristobulus", ["onesicritus"], "Alexander's Greek chronicler"),
    ("a-local-frontier-chief", "A Local Frontier Chief", "arsakes-kophaios-assagetes", ["samaxus"], "A local frontier chief"),
    ("one-of-chanakyas-senior-aides", "One of Chanakya's Senior Aides", "bhadrabhata", ["priyamvadaka", "vaihinari"], "One of Chanakya's senior aides"),
    ("an-allied-hill-king", "An Allied Hill-King", "meghaksha", ["sindhusena"], "An allied hill-king"),

    # --- 5 Split Multi-Person Compound Pages (-> 11 individual pages) ---
    # Primary keeps compound alias; companion gets its own clean page & links to primary
    ("sanjay", "Sanjay", "astes-sangaeus", [], "Sanjay"),
    ("king-hasti", "King Hasti", "astes-sangaeus", [], "King Hasti"),
    ("panini", "Panini", "panini-vyadi-upavarsha", [], "Panini"),
    ("vyadi", "Vyadi", "panini-vyadi-upavarsha", [], "Vyadi"),
    ("upavarsha", "Upavarsha", "panini-vyadi-upavarsha", [], "Upavarsha"),
    ("swami-dandami", "Swami Dandami", "dandayana-kalanasa", [], "Swami Dandami"),
    ("teacher-kalyan", "Teacher Kalyan", "dandayana-kalanasa", [], "Teacher Kalyan"),
    ("princess-alka", "Princess Alka", "rajni-krpa", [], "Princess Alka"),
    ("queen-kripa", "Queen Kripa", "rajni-krpa", [], "Queen Kripa"),
    ("alexanders-northern-governor", "Alexander's Northern Governor", "nicanor-oxyartes-sibyrtius", [], "Alexander's northern governor"),
    ("seleucus-kandahar-governor", "Seleucus's Kandahar Governor", "nicanor-oxyartes-sibyrtius", [], "Seleucus's Kandahar governor"),

    # --- Remaining 37 Modernized Standalone Figures ---
    ("teacher-ajaya", "Teacher Ajaya", "acarya-ajaya", [], None),
    ("agnivesha", "Agnivesha", "agnivesa", [], None),
    ("akshaya", "Akshaya", "aksaya", [], None),
    ("antigonus-and-eumenes", "Antigonus and Eumenes", "antigonus-eumenes", [], None),
    ("bhamini", "Bhamini", "bhamini", [], None),
    ("palace-marshal-chandrabhanu", "Palace Marshal Chandrabhanu", "candrabhanu", [], None),
    ("chaneshvari", "Chaneshvari", "canesvari", [], None),
    ("cleitus", "Cleitus", "cleitus", [], None),
    ("deimachus-and-dionysius", "Deimachus and Dionysius", "deimachus-dionysius", [], None),
    ("princess-dharini", "Princess Dharini", "dharini", [], None),
    ("gautami", "Gautami", "gautami", [], None),
    ("princess-kalyani", "Princess Kalyani", "kalyani", [], None),
    ("laghurudra", "Laghurudra", "laghurudra", [], None),
    ("leonnatus-and-peucestas", "Leonnatus and Peucestas", "leonnatus-peucestas", [], None),
    ("maitreyi", "Maitreyi", "maitreyi", [], None),
    ("king-of-malaya", "King of Malaya", "malayaraja", [], None),
    ("meleager-attalus-gorgias", "Meleager, Attalus and Gorgias", "meleager-attalus-gorgias", [], None),
    ("king-moeris-of-patala", "King Moeris of Patala", "moeris-of-patala", [], None),
    ("the-nanda-princess", "The Nanda Princess", "nandas-daughter", [], None),
    ("milinda", "Milinda", "paura-milinda", [], None),
    ("porus-the-younger", "Porus the Younger", "porus-the-younger", [], None),
    ("prince-sutanu", "Prince Sutanu", "prince-sutanu", [], None),
    ("rohitaksha-vijayavarman", "Rohitaksha and Vijayavarman", "rohitaksha-vijayavarman", [], None),
    ("saudamini", "Saudamini", "saudamini", [], None),
    ("general-simhala", "General Simhala", "simhala", [], None),
    ("general-simharana", "General Simharana", "simharana", [], None),
    ("shonottara", "Shonottara", "sonottara", [], None),
    ("seth-dushyant", "Seth Dushyant", "sresthi-dusyanta", [], None),
    ("shriyaka", "Shriyaka", "sriyaka", [], None),
    ("minstrel-stanakalasha", "Minstrel Stanakalasha", "stanakalasha", [], None),
    ("shubhada", "Shubhada", "subhada", [], None),
    ("susiddharthaka", "Susiddharthaka", "susiddharthaka", [], None),
    ("sutanus-mother", "Sutanu's Mother", "sutanus-mother", [], None),
    ("suvasini", "Suvasini", "suvasini", [], None),
    ("udraka", "Udraka", "udraka", [], None),
    ("vasudha", "Vasudha", "vasudha", [], None),
    ("fortress-warden-vijayapala", "Fortress Warden Vijayapala", "vijayapala", [], None),
    ("king-yogananda", "King Yogananda", "yogananda", [], None),
    ("prince-sukesh", "Prince Sukesh", "yuvaraja-sukesa", [], None),
]

# Which split targets are the PRIMARY owner of the old compound slug alias
SPLIT_PRIMARY: Dict[str, str] = {
    "astes-sangaeus": "sanjay",
    "panini-vyadi-upavarsha": "panini",
    "dandayana-kalanasa": "swami-dandami",
    "rajni-krpa": "princess-alka",
    "nicanor-oxyartes-sibyrtius": "alexanders-northern-governor",
}

SPLIT_COMPANIONS: Dict[str, List[Tuple[str, str]]] = {
    "sanjay": [("king-hasti", "King Hasti")],
    "king-hasti": [("sanjay", "Sanjay")],
    "panini": [("vyadi", "Vyadi"), ("upavarsha", "Upavarsha")],
    "vyadi": [("panini", "Panini"), ("upavarsha", "Upavarsha")],
    "upavarsha": [("panini", "Panini"), ("vyadi", "Vyadi")],
    "swami-dandami": [("teacher-kalyan", "Teacher Kalyan")],
    "teacher-kalyan": [("swami-dandami", "Swami Dandami")],
    "princess-alka": [("queen-kripa", "Queen Kripa")],
    "queen-kripa": [("princess-alka", "Princess Alka")],
    "alexanders-northern-governor": [("seleucus-kandahar-governor", "Seleucus's Kandahar Governor")],
    "seleucus-kandahar-governor": [("alexanders-northern-governor", "Alexander's Northern Governor")],
}

# Build OLD_TO_NEW_WHO map (covers all 143 legacy stems + common alias stems)
OLD_TO_NEW_WHO: Dict[str, str] = {}
NEW_TO_NAME: Dict[str, str] = {}
for new_slug, name, prim, extras, _ in CHARACTER_SPECS:
    NEW_TO_NAME[new_slug] = name
    if prim in SPLIT_PRIMARY:
        OLD_TO_NEW_WHO[prim] = SPLIT_PRIMARY[prim]
    else:
        OLD_TO_NEW_WHO[prim] = new_slug
    for ex in extras:
        OLD_TO_NEW_WHO[ex] = new_slug
# Extra historical/legacy slugs that appeared in scripts/links
OLD_TO_NEW_WHO.update({
    "bhadrasala": "general-bhadrasala",
    "sisupala": "the-boatman",
    "sasigupta": "king-shashi",
    "kosadhyaksa": "treasurer",
    "alexander-s-deputy": "alexanders-deputy",
    "alexander-s-greek-chronicler": "alexanders-greek-chronicler",
    "alexander-s-northern-governor": "alexanders-northern-governor",
    "alexander-s-senior-marshal": "alexanders-senior-marshal",
    "angada-s-mother": "charioteers-mother",
    "bindusara-s-younger-minister": "bindusaras-younger-minister",
    "chanakya-s-messenger": "chanakyas-messenger",
    "one-of-chanakya-s-senior-aides": "one-of-chanakyas-senior-aides",
    "parvatak-s-brother-virodhak": "parvataks-brother-virodhak",
    "porus-s-forward-commander": "poruss-forward-commander",
    "rakshasa-s-courier": "rakshasas-courier",
    "seleucus-s-chief-scout": "seleucus-chief-scout",
    "seleucus-s-kandahar-governor": "seleucus-kandahar-governor",
    "seleucuss-son": "seleucus-son",
    "prime-minister-vararuchi": "minister-varun",
    "kalpaka": "shaktars-ancestor",
    "shishupala": "the-boatman",
    "the-junior-treasury-clerk": "the-jain-teacher",
    "susthita": "the-jain-teacher",
})

# =============================================================================
# 2. SITEWIDE EDITORIAL CHARACTER-NAME NORMALIZER (Single-Pass Longest-First)
# =============================================================================

# Ordered list of (regex_pattern, replacement_string)
# Compiled as a single longest-first / priority-ordered regex so we NEVER double-prefix!
NAME_REPLACEMENT_RULES: List[Tuple[str, str]] = [
    # Full compound / parenthetical forms first
    (r"\bSamr[aā]t\s+Mah[aā]padma\s+Nanda\s*\(Ugrasena\)", "Mahapadma Nanda"),
    (r"\bSamr[aā]t\s+Mah[aā]padma\s+Nanda\b", "Mahapadma Nanda"),
    (r"\bEmperor\s+Mah[aā]padma\s+Nanda\b", "Mahapadma Nanda"),
    (r"\bChanakya\s*\(Vishnugupta\)", "Chanakya"),
    (r"\bC[aā][nṇ]akya\s*\(Vi[sṣ][nṇ]ugupta\)", "Chanakya"),
    (r"\b[AĀ]c[aā]rya\s+Chanakya\b", "Chanakya"),
    (r"\b[AĀ]c[aā]rya\s+Vishnugupta\b", "Chanakya"),
    (r"\bAcharya\s+Chanakya\b", "Chanakya"),
    (r"\bAcharya\s+Vishnugupta\b", "Chanakya"),
    (r"\bEmperor\s+Bindus[aā]ra\s*\(Amitraghata\)", "Bindusara"),
    (r"\bEmperor\s+Bindus[aā]ra\b", "Bindusara"),
    (r"\bQueen\s+Mura\s*\(Moriya\s+Matriarch\)", "Queen Mura"),
    (r"\bEmpress\s+Durdhara\b", "Queen Durdhara"),
    (r"\bSamr[aā]t\s+Dhanananda\b", "Dhanananda"),
    (r"\bEmperor\s+Dhanananda\b", "Dhanananda"),
    (r"\bAm[aā]tya\s+R[aā]k[sṣ]h?asa\b", "Minister Rakshasa"),
    (r"\bMah[aā]m[aā]tya\s+R[aā]k[sṣ]h?asa\b", "Minister Rakshasa"),
    (r"(?<!Minister )(?<!Mudra)(?<!Mudrā)\bR[aā]k[sṣ]h?asa\b(?!['’]s\s+Courier)", "Minister Rakshasa"),
    (r"\bMah[aā]m[aā]tya\s+(?:Shaktar|Sakatara|Śakaṭāra|Sakatala)\b", "Prime Minister Shaktar"),
    (r"\bMah[aā]mantr[iī]\s+Shaktar\b", "Prime Minister Shaktar"),
    (r"\bMantri\s+Shaktar\b", "Prime Minister Shaktar"),
    (r"(?<!Prime )\bMinister\s+(?:Shaktar|Sakatara|Śakaṭāra|Sakatala)\b", "Prime Minister Shaktar"),
    (r"\bShakatara\b", "Prime Minister Shaktar"),
    (r"\bSakatala\b", "Prime Minister Shaktar"),
    (r"\bSakatara\b", "Prime Minister Shaktar"),
    (r"\bPrime\s+Minister\s+Vararu[cch]+i\b", "Minister Varun"),
    (r"\bMah[aā]mantr[iī]\s+Vararu[cch]+i\b", "Minister Varun"),
    (r"\bMinister\s+Vararu[cch]+i\b", "Minister Varun"),
    (r"\bVararu[cch]+i\b", "Minister Varun"),
    (r"\bKing\s+Puru[sṣ]h?ottama\s*\(Porus\)", "King Porus"),
    (r"\bKing\s+Puru[sṣ]h?ottama\b", "King Porus"),
    (r"\bRaja\s+Puru[sṣ]h?ottama?\b", "King Porus"),
    (r"\bPuru[sṣ]h?ottama\b", "King Porus"),
    (r"\bMah[aā]r[aā]ja\s+Parvate[sś]h?wara\b", "King Parvatak"),
    (r"\bMah[aā]r[aā]ja\s+Parvate[sś]vara\b", "King Parvatak"),
    (r"\bRaja\s+Parvataka?\b", "King Parvatak"),
    (r"\bParvate[sś]h?wara\b", "King Parvatak"),
    (r"\bParvate[sś]vara\b", "King Parvatak"),
    (r"\bParvataka\b", "King Parvatak"),
    (r"\bPrince\s+Malayaketu\b", "Prince Malay"),
    (r"\bMalayaketu\b", "Prince Malay"),
    (r"\bSen[aā]pati\s+Bhadras[aā]la\b", "General Bhadrasala"),
    (r"\bSen[aā]pati\s+(?:Sh|S)ikharasena\b", "General Shikhar"),
    (r"\b(?:Sh|S)ikharasena\b", "General Shikhar"),
    (r"\bSen[aā]pati\s+Simharana\b", "General Simharana"),
    (r"\bSen[aā]pati\s+Simhala(?:\s*\(Simhabala\))?", "General Simhala"),
    (r"\b[AĀ]ch?[aā]rya\s+Ch?anaka\b", "Teacher Chanak"),
    (r"\b[AĀ]ch?[aā]rya\s+Indradatta\b", "Teacher Indradatta"),
    (r"\b[AĀ]ch?[aā]rya\s+Sth[uū]labhadra\b", "Teacher Bhadra"),
    (r"\bSth[uū]labhadra\b", "Teacher Bhadra"),
    (r"\b[AĀ]ch?[aā]rya\s+Ajaya\b", "Teacher Ajaya"),
    (r"\bShrutakevalin\s+Bhadrab[aā]hu\b", "Guru Bahu"),
    (r"\bBhadrab[aā]hu\b", "Guru Bahu"),
    (r"\b(?:Shreshthi|Sresthi|Śreṣṭhin?)\s+Ch?andan(?:a)?d[aā]sa\b", "Seth Chandan"),
    (r"\bCh?andan(?:a)?d[aā]sa\b", "Seth Chandan"),
    (r"\b(?:Shreshthi|Sresthi)\s+Dushyanta\b", "Seth Dushyant"),
    (r"\bBhante\s+J[iī]vasiddhi\b", "Bhikshu Jiva"),
    (r"\bJ[iī]vasiddhi\b", "Bhikshu Jiva"),
    (r"\b(?:S|Ś)aka[tṭ]ad[aā]sa\b", "Scribe Das"),
    (r"\bNipu[nṇ]aka\b", "Nipun"),
    (r"\bBh[aā]gur[aā]ya[nṇ]a\b", "Bhaguray"),
    (r"\bVir[aā]dhagupta\b", "Viradha"),
    (r"\bVakran[aā]sa\b", "Palace Captain"),
    (r"\bSiddh[aā]rthaka\b", "Siddharth"),
    (r"\bKo[sśṣ]h?[aā]dhyak[sṣ]h?a\b", "Treasurer"),
    (r"\bMudr[aā]dhyak[sṣ]h?a\b", "Gate and Seal Chief"),
    (r"\bA[sś]h?v[aā]dhyak[sṣ]h?a\b", "Cavalry Chief"),
    (r"\bGa[nṇ]apari[sṣ]h?ad\s+Chief\b", "Republic Council Chief"),
    (r"\bR[aā]j[aā]\s+[AĀ]mbhir[aā]ja\b", "Old King of Taxila"),
    (r"\b[AĀ]mbhir[aā]ja\b", "Old King of Taxila"),
    (r"\bKing\s+Ambhi\b", "Ambhi"),
    (r"\bPrince\s+Ambhi\b", "Ambhi"),
    (r"\bKing\s+Abhisares(?:\s*\(Abhisara\))?", "King Abhisar"),
    (r"\bAbhisares\b", "King Abhisar"),
    (r"\bSatrap\s+Philippus\b", "Governor Philip"),
    (r"\bSatrap\s+Philip\b", "Governor Philip"),
    (r"\bPhilippus\b", "Governor Philip"),
    (r"\bSatrap\s+Peithon(?:\s*\(Son\s+of\s+Agenor\))?", "Governor Peithon"),
    (r"\bSeleucus\s+I\s+Nicator\b", "Seleucus"),
    (r"\bSeleucus\s+Nicator\b", "Seleucus"),
    (r"\bPhysician\s+Abhayadatta\b", "Vaidya Abhay"),
    (r"\bAbhayadatta\b", "Vaidya Abhay"),
    (r"\bR[aā][sṣ]h?[tṭ]riya\s+Pu[sṣ]h?yagupta\b", "Governor Pushya"),
    (r"\bPu[sṣ]h?yagupta\b", "Governor Pushya"),
    (r"\bMinister\s+Kalpaka\b", "Shaktar's Ancestor"),
    (r"\bKalpaka\b", "Shaktar's Ancestor"),
    (r"\b(?:Sh|S)i(?:sh|s)up[aā]la\b", "The Boatman"),
    (r"\bAngada(?:'|&#x27;|&#39;)s\s+Mother\b", "Charioteer's Mother"),
    (r"\b(?:Sh|S)a(?:sh|s)igupta(?:\s*\(Sisikottos\))?", "King Shashi"),
    (r"\bKing\s+Musicanus(?:\s*\(Mushika\s+of\s+Sind(?:h)?\))?", "King Mushika of Sindh"),
    (r"\bMusicanus\b", "King Mushika of Sindh"),
    (r"\bGeneral\s+Coenus\s*\(Koinos\)", "General Coenus"),
    (r"(?<!General )\bCraterus\b", "General Craterus"),
    (r"(?<!Admiral )\bNearchus\b", "Admiral Nearchus"),
    (r"(?<!Commander )\bEudemos\b", "Commander Eudemos"),
    (r"\bHephaestion\b", "Alexander's Deputy"),
    (r"\bAristobulus\b", "Alexander's Greek Chronicler"),
    (r"\bOnesicritus\b", "Alexander's Greek Chronicler"),
    (r"\bPerdiccas\b", "Alexander's Senior Marshal"),
    (r"\bRegent\s+Antipater\b", "The Regent in Greece"),
    (r"\bAntipater\b", "The Regent in Greece"),
    (r"\bKing\s+Antiochus\s+I\s+Soter\b", "Seleucus's Son"),
    (r"\bAntiochus\s+I\s+Soter\b", "Seleucus's Son"),
    (r"\bAntiochus\s+I\b", "Seleucus's Son"),
    (r"\bAntiochus\b", "Seleucus's Son"),
    (r"\bDandamis\b", "Swami Dandami"),
    (r"\bDandayana\b", "Swami Dandami"),
    (r"\bKalanos\b", "Teacher Kalyan"),
    (r"\bKalanasa\b", "Teacher Kalyan"),
    (r"\bCalanus\b", "Teacher Kalyan"),
    (r"\bSarv[aā]rthasiddhi\b", "The Aging Nanda Elder"),
    (r"\bDaruvarman\b", "The Palace Mason"),
    (r"\bVarvaraka\b", "The Bedroom Assassin"),
    (r"\bBibhatsaka\b", "The Gate Saboteur"),
    (r"\bPramodaka\b", "Pramod"),
    (r"\bSh[aā]r[nṅ]garava\b", "Chanakya's Messenger"),
    (r"\bSarngarava\b", "Chanakya's Messenger"),
    (r"\bCh?itravarman(?:\s+of\s+Kul[uū]ta)?\b", "King Chitravarma of Kullu"),
    (r"\bGajadhyaksha\s+Bhadrabhata\b", "One of Chanakya's Senior Aides"),
    (r"\bBhadrabhata\b", "One of Chanakya's Senior Aides"),
    (r"\bKanchukin\s+Vaihinari\b", "One of Chanakya's Senior Aides"),
    (r"\bDurgapala\s+Vijayapala\b", "Fortress Warden Vijayapala"),
    (r"\bYuvaraja\s+Sukesha\b", "Prince Sukesh"),
    (r"\bKaikeyaraja\b", "King of Kekaya"),
    (r"\bShveta\s*\(The\s+Vishakanya\)", "Shveta"),
    (r"\bRajni\s+Kripa\b", "Queen Kripa"),
    (r"\b[Qq]ueen\s+Cleophis\b", "Queen Kripa"),
    (r"\bCleophis\b", "Queen Kripa"),
    (r"\bAstes\s*\(Hasti\)", "King Hasti"),
    (r"\bSangaeus\s*\(Sanjaya\)", "Sanjay"),
    (r"\bSangaeus\b", "Sanjay"),
    (r"\bCommander\s+Praviraka\b", "Captain Pravir"),
    (r"\bPraviraka\b", "Captain Pravir"),
    (r"\bBalagupta\b", "Garrison Officer Bala"),
    (r"\bVairodhaka\b", "Parvatak's Brother Virodhak"),
    (r"\bSpitaces\b", "Porus's Forward Commander"),
    (r"\bPatrocles\b", "Seleucus's Chief Scout"),
    (r"\bSibyrtius\b", "Seleucus's Kandahar Governor"),
    (r"\bPhegelas\b", "King Bhagala"),
    (r"\b(?:Salt\s+Range\s+king|King)\s+Sophytes(?:\s*\(Saubhuti\))?", "The Salt Range King"),
    (r"\bSophytes\b", "The Salt Range King"),
    (r"\b[AĀ]ch?[aā]rya\s+Sambh[uū]tavijaya\b", "The Senior Jain Abbot"),
    (r"\bSambh[uū]tavijaya\b", "The Senior Jain Abbot"),
    (r"\bSukalpa\b", "One of the Elder Nanda Brothers"),
    (r"\b(?:[AĀ]ch?[aā]rya|Teacher)\s+(?:Susthita(?:suri)?|[Tt]he\s+[Jj]unior\s+[Tt]reasury\s+[Cc]lerk)(?:\s*\(Susthita(?:suri)?\))?", "The Jain Teacher"),
    (r"\b[Tt]he\s+[Jj]unior\s+[Tt]reasury\s+[Cc]lerk\b", "The Jain Teacher"),
    (r"\bSusthita\b", "The Jain Teacher"),
    (r"\bJajali\b", "The Camp Gate Captain"),
    (r"\bManiyatappo\b", "Maniya, the Highway Bandit Chief"),
    (r"\bPurusadatta\b", "A Planted Mauryan Defector"),
    (r"\bMeghaksha\b", "An Allied Hill-King"),
    (r"\bCanakya\b", "Chanakya"),
    (r"\bCandragupta\b", "Chandragupta"),
    (r"\bAlaksendra\b", "Alexander"),
    (r"(?<!born )(?<!Kautilya, )(?<!Chanakya \()\bVi[sṣ]h?[nṇ]ugupta\b", "Chanakya"),
    (r"\bKumara\s+Prince\s+Malay\b", "Prince Malay"),
    (r"\bPurushapura\b", "Peshawar"),
    (r"\bSudarshana\s+Tataka\s*\(Girinagara\)", "Girnar"),
    (r"\bGirinagara\s*\(Girnar\)", "Girnar"),
    (r"\bGirinagara\b", "Girnar"),
    (r"\bMah[aā]m[aā]tya\b", "Prime Minister"),
    (r"\bSen[aā]pati\b", "General"),
]

# Build single master regex (combining rules via named groups is capped at 100 groups in Python,
# so compile each rule individually or match with a single alternation + exact-match dispatch!)
_COMPILED_RULES: List[Tuple[re.Pattern, str]] = [
    (re.compile(pat), repl) for pat, repl in NAME_REPLACEMENT_RULES
]


def normalize_plain_text(text: str) -> str:
    """Apply character-name rules safely to plain text (outside tags/protected zones)."""
    if not text:
        return text
    # Use placeholder tokens during pass so no downstream rule re-matches an already-replaced span!
    holders: List[str] = []

    def sub_one(m: re.Match, repl: str) -> str:
        idx = len(holders)
        holders.append(repl)
        return f"\x00CHAR{idx}\x00"

    cur = text
    for rx, repl in _COMPILED_RULES:
        cur = rx.sub(lambda m, r=repl: sub_one(m, r), cur)

    if holders:
        cur = re.sub(r"\x00CHAR(\d+)\x00", lambda m: holders[int(m.group(1))], cur)

    # Guard against accidental double-article, double-title, or title+descriptive-role collisions
    cur = re.sub(r"\bthe\s+The\s+", "the ", cur)
    cur = re.sub(r"\bThe\s+The\s+", "The ", cur)
    cur = re.sub(r"(?:Greek\s+)+Governor\s+Alexander(?:'|&#x27;)s\s+[Nn]orthern\s+[Gg]overnor", "Alexander's Northern Governor", cur)
    cur = re.sub(r"Alexander(?:'|&#x27;)s\s+northern\s+governor", "Alexander's Northern Governor", cur)
    cur = re.sub(r"Seleucus(?:'|&#x27;)s\s+Kandahar\s+governor", "Seleucus's Kandahar Governor", cur)
    cur = re.sub(r"\b(?:Acharya|Teacher)\s+[Tt]he\s+[Ss]enior\s+[Jj]ain\s+[Aa]bbot\b", "The Senior Jain Abbot", cur)
    cur = re.sub(r"\b(?:Acharya|Teacher)\s+[Tt]he\s+[Jj]ain\s+[Tt]eacher(?:\s*\(Susthitasuri\))?", "The Jain Teacher", cur)
    cur = re.sub(r"\b(?:Salt\s+Range\s+king|King)\s+[Tt]he\s+[Ss]alt\s+[Rr]ange\s+[Kk]ing(?:\s*\(Saubhuti\)|\s*/\s*Saubhuti)?", "The Salt Range King", cur, flags=re.I)
    cur = re.sub(r"\b(?:elder\s+Nanda\s+patriarch\s+King|elder\s+king|King)\s+[Tt]he\s+[Aa]ging\s+[Nn]anda\s+[Ee]lder\b", "The Aging Nanda Elder", cur, flags=re.I)
    cur = re.sub(r"\boutpost\s+commander\s+[Tt]he\s+[Cc]amp\s+[Gg]ate\s+[Cc]aptain\b", "The Camp Gate Captain", cur, flags=re.I)
    cur = re.sub(r"\bCommander\s+Captain\s+Pravir\b", "Captain Pravir", cur, flags=re.I)
    cur = re.sub(r"\bMinister\s+Prime\s+Minister\s+", "Prime Minister ", cur, flags=re.I)
    cur = re.sub(r"\bPrime\s+Prime\s+Minister\s+", "Prime Minister ", cur)
    cur = re.sub(r"\bPrime\s+Minister\s+Prime\s+Minister\s+", "Prime Minister ", cur)
    cur = re.sub(r"\bcommander\s+General\s+", "General ", cur, flags=re.I)
    cur = re.sub(r"\bGreek\s+Greek\b", "Greek", cur)
    cur = re.sub(r"\b([Ww])hite\s+white\s+funeral\s+cloth\b", r"\1hite funeral cloth", cur)
    cur = re.sub(r"Patna(?:'|&#x27;)s\s+Royal\s+Palace(?:'|&#x27;)s", "Patna Royal Palace's", cur)
    cur = re.sub(r"\beighty\s+ten\s+million\b", "800 million", cur)
    cur = re.sub(r"\bEighty\s+ten\s+million\b", "800 Million", cur)
    cur = re.sub(r"\ban\s+Poonch\b", "a Poonch", cur)
    cur = re.sub(r"\bAn\s+Poonch\b", "A Poonch", cur)
    for title in ("Governor", "General", "Minister", "King", "Queen", "Prince", "Teacher", "Captain", "Commander", "Admiral", "Scribe", "Guru"):
        cur = re.sub(rf"\b{title}\s+{title}\b", title, cur, flags=re.I)
    return cur


# Protected block patterns inside HTML bodies (never normalize prose inside these!)
_PROTECTED_BLOCK_RE = re.compile(
    r"("
    r"<!--\s*NAMES_IN_CITATIONS_START\s*-->.*?<!--\s*NAMES_IN_CITATIONS_END\s*-->"
    r"|<!--\s*SUBLOC_DICT_START\s*-->.*?<!--\s*SUBLOC_DICT_END\s*-->"
    r"|<!--\s*HISTORY_VS_DRAMA_START[^>]*-->.*?<!--\s*HISTORY_VS_DRAMA_END[^>]*-->"
    r"|<div class=\"cw-info-item\"><dt>(?:Sanskrit / IAST|Classical Variants)</dt>.*?</div>"
    r"|<h2 id=\"old-to-new-dictionary\">.*$"
    r"|<div class=\"cwr-book-list\"[^>]*>.*?</div>"
    r"|<blockquote\b[^>]*>.*?</blockquote>"
    r"|<code\b[^>]*>.*?</code>"
    r"|<script\b[^>]*>.*?</script>"
    r")",
    re.S | re.I,
)

_HTML_TAG_RE = re.compile(r"(<[^>]+>)")

# Deduplicate title prefixes split across an opening <a> tag (e.g. "western governor <a ...>Governor Pushya</a>")
_CROSS_TAG_DUP_RULES: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:Satrap|Governor)\s+(<a\b[^>]*>)Governor\s+", re.I), r"\1Governor "),
    (re.compile(r"\b(?:King|Raja|Maharaja)\s+(<a\b[^>]*>)King\s+", re.I), r"\1King "),
    (re.compile(r"\b(?:General|Senapati|Commander)\s+(<a\b[^>]*>)General\s+", re.I), r"\1General "),
    (re.compile(r"\b(?:Prime\s+Minister|Mahamatya|Minister)\s+(<a\b[^>]*>)Prime\s+Minister\s+", re.I), r"\1Prime Minister "),
    (re.compile(r"\b(?:Amatya|Minister)\s+(<a\b[^>]*>)Minister\s+", re.I), r"\1Minister "),
    (re.compile(r"\b(?:Acharya|Teacher)\s+(<a\b[^>]*>)Teacher\s+", re.I), r"\1Teacher "),
    (re.compile(r"\bPrince\s+(<a\b[^>]*>)Prince\s+", re.I), r"\1Prince "),
    (re.compile(r"\b(?:Queen|Empress|Rajni)\s+(<a\b[^>]*>)Queen\s+", re.I), r"\1Queen "),
    (re.compile(r"\b(?:Shreshthi|Seth)\s+(<a\b[^>]*>)Seth\s+", re.I), r"\1Seth "),
    (re.compile(r"\b(?:Commander|Captain)\s+(<a\b[^>]*>)Captain\s+", re.I), r"\1Captain "),
    (re.compile(r"\b(?:Scribe)\s+(<a\b[^>]*>)Scribe\s+", re.I), r"\1Scribe "),
    (re.compile(r"\b(?:Acharya|Teacher)\s+(<a\b[^>]*>)(The\s+(?:Senior\s+Jain\s+Abbot|Jain\s+Teacher))", re.I), r"\1\2"),
    (re.compile(r"\b(?:Salt\s+Range\s+king|King)\s+(<a\b[^>]*>)(The\s+Salt\s+Range\s+King)", re.I), r"\1\2"),
    (re.compile(r"\b(?:elder\s+king|King)\s+(<a\b[^>]*>)(The\s+Aging\s+Nanda\s+Elder)", re.I), r"\1\2"),
    (re.compile(r"\b(?:Samrat|Emperor)\s+(<a\b[^>]*>)(Dhanananda|Mahapadma\s+Nanda|Bindusara)", re.I), r"\1\2"),
]


def rewrite_who_urls(text: str) -> str:
    """Rewrite stale /projects/chanakya/ body links -> /projects/starkodds/chanakya/ and old /who/<old>/ -> /who/<new>/."""
    text = text.replace('href="/projects/chanakya/', 'href="/projects/starkodds/chanakya/')

    def repl(m: re.Match) -> str:
        prefix = m.group(1)
        old_s = m.group(2)
        new_s = OLD_TO_NEW_WHO.get(old_s, old_s)
        return f"{prefix}{new_s}/"

    return re.sub(r"(/projects/starkodds/chanakya/who/)([a-z0-9-]+)/", repl, text)


def normalize_html_body(body: str) -> str:
    """Rewrite all /who/ URLs everywhere, and normalize character names ONLY outside protected zones & HTML tags."""
    body = rewrite_who_urls(body)
    parts = _PROTECTED_BLOCK_RE.split(body)
    out: List[str] = []
    for idx, chunk in enumerate(parts):
        if not chunk:
            continue
        if idx % 2 == 1:
            # Protected zone: keep verbatim prose (URLs already rewritten above!)
            out.append(chunk)
        else:
            # Normal HTML: split tags vs text nodes so attributes/classes/URLs are never touched
            tokens = _HTML_TAG_RE.split(chunk)
            rebuilt = []
            for t_idx, tok in enumerate(tokens):
                if t_idx % 2 == 1:
                    rebuilt.append(tok)
                else:
                    rebuilt.append(normalize_plain_text(tok))
            seg = "".join(rebuilt)
            for rx, repl in _CROSS_TAG_DUP_RULES:
                seg = rx.sub(repl, seg)
            out.append(seg)
    return "".join(out)


def normalize_frontmatter_names(fm: str) -> str:
    """Normalize legacy character names in non-alias/non-alternate_names/non-url frontmatter lines."""
    lines = fm.splitlines()
    out: List[str] = []
    skip_block = False
    for ln in lines:
        if re.match(r"^(?:aliases|alternate_names):\s*$", ln):
            skip_block = True
            out.append(ln)
            continue
        if skip_block:
            if ln.startswith("  ") or ln.startswith("\t"):
                out.append(ln)
                continue
            skip_block = False
        if re.match(r"^(?:url|image|thumbnail|content_url|doc_id|date|lastmod|schema_type|layout|collapsible|sitemap_exclude):", ln):
            out.append(ln)
            continue
        out.append(normalize_plain_text(ln))
    return "\n".join(out)


# =============================================================================
# 3. LOAD 54-EPISODE APPEARANCES & DICTIONARY
# =============================================================================

# Map 54-episode outline canonical names -> new /who/ slug(s)
OUTLINE_CANON_TO_SLUG: Dict[str, Union[str, List[str]]] = {
    "Chanakya (Vishnugupta)": "chanakya",
    "Chandragupta": "chandragupta",
    "Samrat Dhanananda": "dhanananda",
    "Samrat Mahapadma Nanda (Ugrasena)": "mahapadma-nanda",
    "Mahamatya Shaktar": "prime-minister-shaktar",
    "Amatya Rakshasa": "minister-rakshasa",
    "Mahamantri Vararuchi": "minister-varun",
    "Acharya Chanaka": "teacher-chanak",
    "Acharya Indradatta": "teacher-indradatta",
    "Acharya Sthulabhadra": "teacher-bhadra",
    "Alexander": "alexander",
    "King Purushottama": "king-porus",
    "King Ambhi": "ambhi",
    "Raja Ambhiraja": "old-king-of-taxila",
    "King Abhisares (Abhisara)": "king-abhisar",
    "Queen Mura (Moriya Matriarch)": "queen-mura",
    "Empress Durdhara": "queen-durdhara",
    "Emperor Bindusara (Amitraghata)": "bindusara",
    "Maharaja Parvateshwara": "king-parvatak",
    "Prince Malayaketu": "prince-malay",
    "Prince Pabbata": "prince-pabbata",
    "Minister Kalpaka": "shaktars-ancestor",
    "Minister Subandhu": "minister-subandhu",
    "Senapati Bhadrasala": "general-bhadrasala",
    "Shreshthi Chandandasa": "seth-chandan",
    "Shrutakevalin Bhadrabahu": "guru-bahu",
    "Physician Abhayadatta": "vaidya-abhay",
    "Bhante Jivasiddhi": "bhikshu-jiva",
    "Sakatadasa": "scribe-das",
    "Siddharthaka": "siddharth",
    "Nipunaka": "nipun",
    "Bhagurayana": "bhaguray",
    "Viradhagupta": "viradha",
    "Vakranasa": "palace-captain",
    "Shishupala": "the-boatman",
    "Shveta (The Vishakanya)": "shveta",
    "Seleucus I Nicator": "seleucus",
    "Megasthenes": "megasthenes",
    "Satrap Philippus": "governor-philip",
    "Satrap Peithon (Son of Agenor)": "governor-peithon",
    "Commander Eudemos": "commander-eudemos",
    "Craterus": "general-craterus",
    "Admiral Nearchus": "admiral-nearchus",
    "General Coenus (Koinos)": "general-coenus",
    "Shashigupta (Sisikottos)": "king-shashi",
    "King Musicanus (Mushika of Sind)": "king-mushika-of-sindh",
    "Rashtriya Pushyagupta": "governor-pushya",
    "Koshadhyaksha": "treasurer",
    "Mudradhyaksha": "gate-and-seal-chief",
    "Ashvadhyaksha": "cavalry-chief",
    "Angada's Mother": "charioteers-mother",
    "Ganaparishad Chief": "republic-council-chief",
    "Astes (Hasti) & Sangaeus (Sanjaya)": ["sanjay", "king-hasti"],
    "Rajni Kripa & Princess Alka": ["princess-alka", "queen-kripa"],
}


def clean_ep_title_for_who(title: str) -> str:
    s = normalize_plain_text(no_emdash(title))
    s = re.sub(r"\bKaumudi\s+Festival-Mahotsava\b", "Autumn Lamp Festival", s)
    s = re.sub(r"\bKaumudi\s+Festival\b", "Autumn Lamp Festival", s)
    s = re.sub(r"\bSandrocottus\s*\(Chandragupta\)", "Chandragupta", s)
    s = re.sub(r"\bSandrocottus\b", "Chandragupta", s)
    s = re.sub(r"\bin\s+the\s+Taxila\s+tavern\b", "in Taxila's wine house", s)
    exact = {
        "White funeral cloth, Loose Tongues": "White Funeral Cloth, Loose Tongues",
        "A Thousand silver coins for a Boy-King": "A Thousand Silver Coins for a Boy-King",
        "Overturned palace steps": "Overturned Palace Steps",
    }
    return exact.get(s, s)


def load_54_episode_appearances() -> Dict[str, List[Dict[str, Any]]]:
    outline = json.loads(OUTLINE_JSON.read_text(encoding="utf-8"))
    # slug -> list of episode dicts {ep_num, ep_title, season_title, scenes: [(title, year_bce)]}
    by_slug: Dict[str, Dict[int, Dict[str, Any]]] = defaultdict(dict)
    for season in outline.get("seasons", []):
        s_title = no_emdash(season.get("title", ""))
        for ep in season.get("episodes", []):
            ep_num = int(ep["episode_num"])
            ep_title = clean_ep_title_for_who(ep.get("youtube_title_seed") or ep["title"])
            for beat in ep.get("beats", []):
                b_title = clean_ep_title_for_who(beat.get("title", ""))
                b_yr = beat.get("year_bce")
                for ch in beat.get("characters", []):
                    target = OUTLINE_CANON_TO_SLUG.get(ch)
                    if not target:
                        continue
                    slugs = target if isinstance(target, list) else [target]
                    for slug in slugs:
                        rec = by_slug[slug].setdefault(
                            ep_num,
                            {
                                "ep_num": ep_num,
                                "ep_title": ep_title,
                                "season_title": s_title,
                                "scenes": [],
                            },
                        )
                        rec["scenes"].append((b_title, b_yr))
    return {
        slug: [by_slug[slug][n] for n in sorted(by_slug[slug].keys())]
        for slug in by_slug
    }


def build_who_nav_html() -> str:
    return (
        '<nav class="cw-nav" aria-label="Chanakya World Navigation">\n'
        f'  <a href="{BASE_URL}/">Overview</a>\n'
        f'  <a href="{BASE_URL}/who/" class="is-active">Who</a>\n'
        f'  <a href="{BASE_URL}/where/">Where</a>\n'
        f'  <a href="{BASE_URL}/when/">When</a>\n'
        f'  <a href="{BASE_URL}/how/">How</a>\n'
        f'  <a href="{BASE_URL}/episodes/">Episodes</a>\n'
        f'  <a href="{BASE_URL}/glossary/">Glossary</a>\n'
        f'  <a href="{BASE_URL}/bibliography/">Citations</a>\n'
        f'  <a href="{BASE_URL}/changelog/">Changelog</a>\n'
        '  <div class="cw-search" data-cw-search>\n'
        '    <input type="search" placeholder="Search people, places, terms..." aria-label="Search World of Chanakya" autocomplete="off">\n'
        '    <div class="cw-search-results" data-cw-results hidden></div>\n'
        '  </div>\n'
        '</nav>\n'
        '<script src="/scripts/chanakya-search.js" defer></script>'
    )


def clamp_desc(text: str, limit: int = 152) -> str:
    s = re.sub(r"\s+", " ", no_emdash(text)).strip()
    if len(s) <= limit:
        return s
    # Trim cleanly at sentence or word boundary without ugly "..."
    cut = s[:limit]
    last_dot = cut.rfind(". ")
    if last_dot >= 65:
        return cut[: last_dot + 1]
    last_sp = cut.rfind(" ")
    if last_sp >= 60:
        return cut[:last_sp].rstrip(",;:-") + "."
    return cut.rstrip(",;:-") + "."


def parse_existing_who_page(path: Path) -> Dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    end = raw.find("\n---\n", 4)
    fm = raw[4:end]
    body = raw[end + 5 :]

    def fm_str(key: str) -> str:
        m = re.search(rf'^{key}:\s*"([^"]*)"', fm, re.M)
        return m.group(1) if m else ""

    aliases = re.findall(r'^\s*-\s*"([^"]+)"', fm.split("aliases:", 1)[1].split("\n\n", 1)[0] if "aliases:" in fm else "", re.M)
    # Restrict aliases extraction strictly to indented lines right after aliases:
    aliases_clean: List[str] = []
    fm_lines = fm.splitlines()
    for i, ln in enumerate(fm_lines):
        if re.match(r"^aliases:\s*$", ln):
            j = i + 1
            while j < len(fm_lines) and fm_lines[j].startswith("  -"):
                ma = re.match(r'^\s*-\s*"([^"]+)"', fm_lines[j])
                if ma:
                    aliases_clean.append(ma.group(1))
                j += 1
            break

    url = fm_str("url")
    if url and url not in aliases_clean:
        aliases_clean.insert(0, url)

    prov_m = re.search(r"Provenance:</strong>\s*<code>([^<]+)</code>", body)
    prov = prov_m.group(1) if prov_m else "CLASSICAL_LITERARY"

    role_m = re.search(r"<dt>Title / Role</dt><dd>(.*?)</dd>", body, re.S)
    role = re.sub(r"<[^>]+>", "", role_m.group(1)).strip() if role_m else ""
    role = html.unescape(role)

    iast_m = re.search(r"<dt>Sanskrit / IAST</dt><dd>(.*?)</dd>", body, re.S)
    iast = html.unescape(re.sub(r"<[^>]+>", "", iast_m.group(1)).strip()) if iast_m else ""

    var_m = re.search(r"<dt>Classical Variants</dt><dd>(.*?)</dd>", body, re.S)
    classical_vars = html.unescape(re.sub(r"<[^>]+>", "", var_m.group(1)).strip()) if var_m else ""

    win_m = re.search(r"<dt>Date Window</dt><dd>(.*?)</dd>", body, re.S)
    window = html.unescape(re.sub(r"<[^>]+>", "", win_m.group(1)).strip()) if win_m else ""

    lead_m = re.search(r'<p class="doc-lead">(.*?)</p>', body, re.S)
    lead_plain = html.unescape(re.sub(r"<[^>]+>", "", lead_m.group(1)).strip()) if lead_m else ""

    subhead_m = re.search(r'<p class="cw-subhead">(.*?)</p>', body, re.S)
    subhead_raw = subhead_m.group(1) if subhead_m else ""
    # Extract Devanagari from subhead before &middot;
    deva = ""
    if "&middot;" in subhead_raw:
        cand = html.unescape(subhead_raw.split("&middot;", 1)[0]).strip()
        if any("\u0900" <= ch <= "\u097F" for ch in cand):
            deva = cand

    voice_m = re.search(r'src="(/projects/starkodds/chanakya/audio/voices/[^"]+)"', body)
    voice_src = voice_m.group(1) if voice_m else ""

    hero_m = re.search(r'<figure class="cw-hero"><img src="([^"]+)"', body)
    hero_img = hero_m.group(1) if hero_m else ""

    src_ids = sorted(set(re.findall(r"SRC-\d{3}", body)))

    return {
        "stem": path.stem,
        "fm": fm,
        "body": body,
        "heading": fm_str("heading") or path.stem,
        "description": fm_str("description"),
        "image": fm_str("image"),
        "date": fm_str("date") or "2026-12-27",
        "aliases": aliases_clean,
        "prov": prov,
        "role": role,
        "iast": iast,
        "deva": deva,
        "classical_vars": classical_vars,
        "window": window,
        "lead_plain": lead_plain,
        "voice_src": voice_src,
        "hero_img": hero_img,
        "src_ids": src_ids,
    }


def extract_index_faction_and_avatars() -> Tuple[Dict[str, Tuple[str, str]], Dict[str, str], List[Tuple[str, str, str, str]]]:
    """Read current /who/_index.html to preserve the 6 faction metadata headers, style guides, and avatar paths."""
    idx_txt = (WHO_DIR / "_index.html").read_text(encoding="utf-8")
    fac_map: Dict[str, Tuple[str, str]] = {}
    avatar_map: Dict[str, str] = {}
    factions_meta: List[Tuple[str, str, str, str]] = []  # (id, title, intro_p, hero_img)

    # Extract avatars by href
    for m in re.finditer(
        r'<a class="cw-card-main" href="[^"]*/who/([a-z0-9-]+)/">\s*<div class="cw-card-img is-portrait"><img src="([^"]+)"',
        idx_txt,
        re.S,
    ):
        avatar_map[m.group(1)] = m.group(2)

    chunks = re.split(r'(<h2 id="[^"]+">.*?</h2>)', idx_txt)
    cur_fid = None
    cur_ftitle = None
    for i, ch in enumerate(chunks):
        mh = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', ch)
        if mh:
            fid = mh.group(1)
            if fid == "old-to-new-dictionary":
                cur_fid = None
                continue
            cur_fid = fid
            # Unescape iteratively & strip any HTML tags or repeated trailing (N) count suffixes (100% idempotent!)
            raw_t = mh.group(2)
            for _ in range(4):
                raw_t = html.unescape(raw_t)
            raw_t = re.sub(r"<[^>]+>", "", raw_t)
            cur_ftitle = re.sub(r"(?:\s*\(\d+\))+\s*$", "", raw_t).strip()
            # Grab intro <p> and style-guide <figure> from next chunk
            nxt = chunks[i + 1] if i + 1 < len(chunks) else ""
            mp = re.search(r"^\s*<p>(.*?)</p>", nxt, re.S)
            mfig = re.search(r'<figure class="cw-hero"><img src="([^"]+)"', nxt)
            factions_meta.append((
                cur_fid,
                cur_ftitle,
                mp.group(1).strip() if mp else "",
                mfig.group(1) if mfig else "",
            ))
            continue
        if cur_fid:
            for s in re.findall(r"/who/([a-z0-9-]+)/", ch):
                fac_map.setdefault(s, (cur_fid, cur_ftitle))

    return fac_map, avatar_map, factions_meta


def render_names_in_citations_block(
    gc_entry: Optional[Dict[str, Any]],
    fallback_iast: str,
    fallback_deva: str,
    fallback_srcs: List[str],
    src_tooltips: Dict[str, str],
) -> Tuple[str, List[str]]:
    """Build standardized ## Names in Citations HTML block + clean list of alternate_names for JSON-LD."""
    lis: List[str] = []
    alt_names: List[str] = []

    if gc_entry and gc_entry.get("citation_variants"):
        for v in gc_entry["citation_variants"]:
            vname = no_emdash(v.get("name", ""))
            vdeva = (v.get("devanagari") or "").strip()
            vsrcs = v.get("sources") or []
            if vname and vname not in alt_names:
                alt_names.append(vname)
            if vdeva and vdeva not in alt_names:
                alt_names.append(vdeva)
            parts = [f'<span class="cw-glossary-cite-name">{esc(vname)}</span>']
            if vdeva:
                parts.append(f'<span class="cw-glossary-dev">{esc(vdeva)}</span>')
            if vsrcs:
                badges = "".join(
                    f'<a class="cw-cite-badge" href="{BASE_URL}/bibliography/#{esc(sid)}" title="{esc(src_tooltips.get(sid, sid))}">{esc(sid)}</a>'
                    for sid in vsrcs
                )
                parts.append(f'<span class="cw-glossary-cites">{badges}</span>')
            lis.append("    <li>" + " ".join(parts) + "</li>")
    else:
        # Synthesize from infobox Sanskrit/IAST + Devanagari + page SRC badges
        raw_names = [x.strip() for x in re.split(r"[;]", fallback_iast) if x.strip()] or []
        if not raw_names and fallback_deva:
            raw_names = [fallback_deva]
        for idx, rn in enumerate(raw_names):
            clean_rn = no_emdash(rn)
            if clean_rn and clean_rn not in alt_names:
                alt_names.append(clean_rn)
            parts = [f'<span class="cw-glossary-cite-name">{esc(clean_rn)}</span>']
            if idx == 0 and fallback_deva and fallback_deva != clean_rn:
                parts.append(f'<span class="cw-glossary-dev">{esc(fallback_deva)}</span>')
                if fallback_deva not in alt_names:
                    alt_names.append(fallback_deva)
            if idx == 0 and fallback_srcs:
                badges = "".join(
                    f'<a class="cw-cite-badge" href="{BASE_URL}/bibliography/#{esc(sid)}" title="{esc(src_tooltips.get(sid, sid))}">{esc(sid)}</a>'
                    for sid in fallback_srcs[:6]
                )
                parts.append(f'<span class="cw-glossary-cites">{badges}</span>')
            lis.append("    <li>" + " ".join(parts) + "</li>")

    if not lis:
        return "", alt_names

    block = (
        "<!-- NAMES_IN_CITATIONS_START -->\n"
        '<section class="doc-section cw-names-in-citations" id="names-in-citations">\n'
        "  <h2>Names in Citations</h2>\n"
        '  <ul class="cw-glossary-cite-list">\n'
        + "\n".join(lis)
        + "\n  </ul>\n"
        "</section>\n"
        "<!-- NAMES_IN_CITATIONS_END -->"
    )
    return block, alt_names


def render_episodes_block(ep_records: List[Dict[str, Any]], char_name: str) -> str:
    if not ep_records:
        return ""
    total_scenes = sum(len(r["scenes"]) for r in ep_records)
    lis: List[str] = []
    for r in ep_records:
        ep_num = r["ep_num"]
        ep_url = f"{BASE_URL}/episodes/ep-{ep_num:02d}/"
        scene_labels = []
        for st, syr in r["scenes"]:
            yr_tag = f" (~{syr} BCE)" if syr else ""
            scene_labels.append(f"{st}{yr_tag}")
        scenes_str = " &middot; ".join(esc(x) for x in scene_labels)
        lis.append(
            f'    <li><a href="{ep_url}"><strong>Episode {ep_num}: {esc(r["ep_title"])}</strong></a> '
            f'({esc(r["season_title"])})'
            f'<span class="cw-who-ep-scenes">{scenes_str}</span></li>'
        )
    ep_word = "episode" if len(ep_records) == 1 else "episodes"
    sc_word = "scene" if total_scenes == 1 else "scenes"
    return (
        "<!-- WHO_EPISODES_START -->\n"
        '<section class="doc-section" id="episodes-and-scenes">\n'
        f"  <h2>Episodes &amp; Scenes ({len(ep_records)} {ep_word}, {total_scenes} {sc_word})</h2>\n"
        f"  <p>{esc(char_name)} appears across {len(ep_records)} {ep_word} ({total_scenes} {sc_word}) in the 8-season, 54-episode series outline.</p>\n"
        '  <ul class="cw-who-episodes-list">\n'
        + "\n".join(lis)
        + "\n  </ul>\n"
        "</section>\n"
        "<!-- WHO_EPISODES_END -->"
    )


def restore_classical_infobox_rows(body: str, prim_stem: str) -> str:
    """Restore pristine Sanskrit / IAST and Classical Variants infobox rows from git HEAD so classical provenance is never normalized away."""
    res = subprocess.run(
        ["git", "-C", str(SITE), "show", f"HEAD:content/projects/chanakya/who/{prim_stem}.html"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or not res.stdout:
        return body
    head_txt = res.stdout
    for dt_label in ("Sanskrit / IAST", "Classical Variants"):
        m_head = re.search(rf'<div class="cw-info-item"><dt>{re.escape(dt_label)}</dt><dd>.*?</dd></div>', head_txt, re.S)
        if m_head:
            orig_row = no_emdash(m_head.group(0))
            body = re.sub(
                rf'<div class="cw-info-item"><dt>{re.escape(dt_label)}</dt><dd>.*?</dd></div>',
                lambda _m, r=orig_row: r,
                body,
                count=1,
                flags=re.S,
            )
    return body


def update_body_for_character(
    body: str,
    new_slug: str,
    prim_stem: str,
    script_name: str,
    role_clean: str,
    nic_block: str,
    episodes_block: str,
    ep_records: List[Dict[str, Any]],
    companions: List[Tuple[str, str]],
) -> str:
    # 0. Restore pristine classical infobox rows from git HEAD before normalization (protected by _PROTECTED_BLOCK_RE)
    body = restore_classical_infobox_rows(body, prim_stem)

    # 1. Strip any previous injected markers (idempotency!)
    body = re.sub(
        r"\s*<!-- NAMES_IN_CITATIONS_START -->.*?<!-- NAMES_IN_CITATIONS_END -->\s*",
        "\n",
        body,
        flags=re.S,
    )
    body = re.sub(
        r"\s*<!-- WHO_EPISODES_START -->.*?<!-- WHO_EPISODES_END -->\s*",
        "\n",
        body,
        flags=re.S,
    )
    body = re.sub(
        r"\s*<!-- WHO_COMPANION_START -->.*?<!-- WHO_COMPANION_END -->\s*",
        "\n",
        body,
        flags=re.S,
    )

    # 2. Replace nav cleanly
    body = re.sub(
        r'<nav class="cw-nav".*?</nav>\s*<script src="/scripts/chanakya-search\.js" defer></script>',
        build_who_nav_html(),
        body,
        count=1,
        flags=re.S,
    )

    # 3. Clean subhead (remove Devanagari prefix clutter since it now lives in Names in Citations, keep crisp role)
    if role_clean:
        body = re.sub(
            r'<p class="cw-subhead">.*?</p>',
            f'<p class="cw-subhead">{esc(role_clean)}</p>',
            body,
            count=1,
            flags=re.S,
        )

    # 4. Update .cw-cast-sheet episode tags if character has a voice sheet
    if '<section class="cw-cast-sheet"' in body and ep_records:
        ep_tags = "".join(
            f'<a class="cw-cast-tag is-episode" href="{BASE_URL}/episodes/ep-{r["ep_num"]:02d}/">Episode {r["ep_num"]}: {esc(r["ep_title"])}</a>'
            for r in ep_records[:3]
        )
        body = re.sub(
            r'<div class="cw-cast-featured-row">\s*(?:<(?:span|a) class="cw-cast-tag is-episode"[^>]*>.*?</(?:span|a)>\s*)+</div>',
            f'<div class="cw-cast-featured-row">{ep_tags}</div>',
            body,
            count=1,
            flags=re.S,
        )

    # 5. Fix Varsha -> Monsoon typo on Panini/Vyadi/Upavarsha pages
    if new_slug in {"panini", "vyadi", "upavarsha"}:
        body = body.replace("Monsoon, Upavarsha", "Varsha, Upavarsha")
        body = body.replace("Monsoon and his brother Upavarsha", "Varsha and his brother Upavarsha")
        body = body.replace("teacher Monsoon", "teacher Varsha")
        body = body.replace("(Monsoon, Upavarsha", "(Varsha, Upavarsha")

    # 6. Replace obsolete 32-episode / Season 6 Finale paragraph if character has live 54-episode records
    if ep_records:
        body = re.sub(
            r"<h3>Story &amp; Timeline Integration</h3>\s*<p>.*?</p>",
            "<h3>Story &amp; Timeline Integration</h3>",
            body,
            count=1,
            flags=re.S,
        )

    # 7. Normalize all /who/ URLs and legacy character names outside protected zones
    body = normalize_html_body(body)

    # 8. Inject companion cross-link note for split pages
    companion_html = ""
    if companions:
        links = ", ".join(
            f'<a href="{BASE_URL}/who/{esc(cs)}/">{esc(cn)}</a>'
            for cs, cn in companions
        )
        companion_html = (
            "<!-- WHO_COMPANION_START -->\n"
            f'<p class="cw-made-with"><strong>Related figure in classical sources:</strong> See also {links}.</p>\n'
            "<!-- WHO_COMPANION_END -->\n"
        )

    # 9. Inject Names in Citations block right after doc-lead (or cw-who-meta-tags if no doc-lead)
    insert_top = companion_html + (nic_block + "\n" if nic_block else "")
    if insert_top:
        if '<p class="doc-lead">' in body:
            body = re.sub(
                r'(<p class="doc-lead">.*?</p>)',
                lambda m: m.group(1) + "\n\n" + insert_top,
                body,
                count=1,
                flags=re.S,
            )
        elif "<!-- WHO_AUDIT_TAGS_END -->" in body:
            body = body.replace(
                "<!-- WHO_AUDIT_TAGS_END -->",
                "<!-- WHO_AUDIT_TAGS_END -->\n\n" + insert_top,
                1,
            )

    # 10. Inject live 54-episode section right before History vs. Drama or Primary Source Excerpts (or at end)
    if episodes_block:
        if "<!-- HISTORY_VS_DRAMA_START" in body:
            body = body.replace(
                "<!-- HISTORY_VS_DRAMA_START",
                episodes_block + "\n\n<!-- HISTORY_VS_DRAMA_START",
                1,
            )
        elif "<h2>Primary Source Excerpts (Mandatory Canon)</h2>" in body:
            body = body.replace(
                "<h2>Primary Source Excerpts (Mandatory Canon)</h2>",
                episodes_block + "\n\n<h2>Primary Source Excerpts (Mandatory Canon)</h2>",
                1,
            )
        else:
            body = body.rstrip() + "\n\n" + episodes_block + "\n"

    # Strip any accidental em-dashes outside Primary Source Excerpts / blockquotes
    return body


def render_dictionary_table_html(
    char_gc_rows: List[Dict[str, Any]],
    src_tooltips: Dict[str, str],
) -> str:
    tr_blocks: List[str] = []
    used_ids: Set[str] = set()
    rows_sorted = sorted(char_gc_rows, key=lambda r: strip_diacritics(r["consolidated_name"]).lower())

    for r in rows_sorted:
        slug = r["slug"]
        row_id = f"dict-{slug}"
        if row_id in used_ids:
            k = 2
            while f"{row_id}-{k}" in used_ids:
                k += 1
            row_id = f"{row_id}-{k}"
        used_ids.add(row_id)

        legacy_spans: List[str] = []
        for anc in [slug] + list(r.get("legacy_anchors") or []):
            if anc and anc not in used_ids and anc not in {"chanakya-movement", "nanda-empire", "institutional-old-guard", "northwestern-kingdoms", "yavana-empire", "magadha-underground", "old-to-new-dictionary", "type-characters"}:
                used_ids.add(anc)
                legacy_spans.append(f'<span class="cw-legacy-anchor" id="{esc(anc)}" aria-hidden="true"></span>')
        legacy_html = "".join(legacy_spans)

        cons = r["consolidated_name"]
        du = r.get("detail_url")
        if du:
            name_head = f'<div class="cw-cons-name"><a href="{esc(du)}">{esc(cons)}</a></div>'
        else:
            name_head = f'<div class="cw-cons-name">{esc(cons)}</div>'
        rat_p = f'<p class="cw-cons-rationale">{esc(r["rationale"])}</p>' if r.get("rationale") else ""
        name_cell = f"{name_head}{rat_p}"

        li_items: List[str] = []
        search_tokens: List[str] = [cons, "characters", r.get("meaning", ""), r.get("rationale", ""), slug] + list(r.get("legacy_anchors") or [])
        for v in r.get("citation_variants") or []:
            vname = v.get("name", "")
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
                    f'<a href="{BASE_URL}/bibliography/#{esc(sid)}" title="{esc(src_tooltips.get(sid, sid))}">{esc(sid)}</a>'
                    for sid in vsrcs
                )
                parts.append(f'<span class="cw-cite-refs">{chips}</span>')
            li_items.append("<li>" + " ".join(parts) + "</li>")

        cite_ul = '<ul class="cw-cite-list">' + "".join(li_items) + "</ul>"
        meaning_p = f'<p class="cw-cite-meaning">{esc(r.get("meaning", ""))}</p>' if r.get("meaning") else ""
        search_hay = re.sub(r"\s+", " ", strip_diacritics(" ".join(search_tokens)).lower()).strip()

        tr_blocks.append(
            f'        <tr id="{esc(row_id)}" data-search="{esc(search_hay)}">\n'
            f'          <td data-label="Names in Citations">{legacy_html}{cite_ul}{meaning_p}</td>\n'
            f'          <td data-label="Name used in script">{name_cell}</td>\n'
            f"        </tr>"
        )

    total = len(rows_sorted)
    return (
        '<h2 id="old-to-new-dictionary">Old to New Dictionary</h2>\n'
        '<div class="cw-glossary-controls">\n'
        '  <div class="cw-glossary-search-row">\n'
        '    <input type="search" class="cw-glossary-search-input" data-glossary-filter placeholder="Filter character citations &amp; script names (e.g. Vishnugupta, Amatya Rakshasa, Sandrokottos, SRC-011)..." aria-label="Filter Old to New Character Dictionary" autocomplete="off">\n'
        '    <button type="button" class="cw-glossary-clear" data-glossary-clear hidden>Clear</button>\n'
        "  </div>\n"
        f'  <p class="cw-glossary-status" data-glossary-status>{total} consolidated character entries</p>\n'
        "</div>\n"
        '<div class="cw-glossary-empty" data-glossary-empty hidden>\n'
        "  No character dictionary entries match that search. Try a modern script name, a Sanskrit or Greek spelling, or a citation code such as <code>SRC-011</code>.\n"
        "</div>\n\n"
        '<section class="cw-glossary-section" id="type-characters" data-glossary-section>\n'
        f'  <h3>Characters <span class="cw-glossary-section-count" data-section-count>{total}</span></h3>\n'
        '  <p class="cw-glossary-section-note">Historical figures, monarchs, ministers, scholars, and spies across Indian, Greek, Latin, and dramatic traditions, unified to one clear modern Script Name.</p>\n'
        '  <table class="cw-glossary-table">\n'
        "    <thead>\n"
        "      <tr>\n"
        '        <th scope="col">Names in Citations</th>\n'
        '        <th scope="col">Name used in script</th>\n'
        "      </tr>\n"
        "    </thead>\n"
        "    <tbody>\n"
        + "\n".join(tr_blocks)
        + "\n    </tbody>\n"
        "  </table>\n"
        "</section>"
    )


def main() -> None:
    # Verify no duplicate new_slugs in CHARACTER_SPECS
    new_slugs = [s[0] for s in CHARACTER_SPECS]
    assert len(new_slugs) == len(set(new_slugs)), "Duplicate new_slug in CHARACTER_SPECS!"

    sources_data = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    src_tooltips = {
        s["id"]: no_emdash(f"{s['author']}: {s['title']}")
        for s in sources_data["sources"]
    }

    dict_data = json.loads(DICT_JSON.read_text(encoding="utf-8"))
    gc = dict_data["glossary_concordance"]
    gc_entries: List[Dict[str, Any]] = gc["entries"]

    # Index existing Characters entries in glossary_concordance by BOTH slug and consolidated_name (100% idempotent!)
    gc_char_by_slug: Dict[str, Dict[str, Any]] = {}
    gc_char_by_name: Dict[str, Dict[str, Any]] = {}
    deduped_entries: List[Dict[str, Any]] = []
    seen_char_slugs: Set[str] = set()
    for e in gc_entries:
        if e.get("type_section") == "Characters":
            s = e.get("slug", "")
            if s in seen_char_slugs:
                continue
            seen_char_slugs.add(s)
            gc_char_by_slug[s] = e
            gc_char_by_name[e["consolidated_name"]] = e
        deduped_entries.append(e)
    gc_entries = deduped_entries
    gc["entries"] = gc_entries

    # Load existing /who/ index metadata (factions + avatars) BEFORE modifying files
    fac_map, avatar_map, factions_meta = extract_index_faction_and_avatars()

    # Load ALL existing /who/*.html files into memory (idempotent: check both old & new stems)
    existing_pages: Dict[str, Dict[str, Any]] = {}
    for f in sorted(WHO_DIR.glob("*.html")):
        if f.name == "_index.html":
            continue
        existing_pages[f.stem] = parse_existing_who_page(f)

    # Assert every existing file on disk is accounted for
    accounted_stems: Set[str] = set()
    for ns, _, prim, extras, _ in CHARACTER_SPECS:
        accounted_stems.add(ns)
        accounted_stems.add(prim)
        accounted_stems.update(extras)
    unaccounted = sorted(set(existing_pages.keys()) - accounted_stems)
    if unaccounted:
        raise RuntimeError(f"Unaccounted /who/ files on disk: {unaccounted}")

    # Load 54-episode appearances
    ep_apps = load_54_episode_appearances()

    # =========================================================================
    # STEP A: Build & write all 143 migrated /who/<new-slug>.html pages
    # =========================================================================
    rendered_records: List[Dict[str, Any]] = []
    files_to_write: Dict[Path, str] = {}
    all_target_filenames: Set[str] = {f"{ns}.html" for ns, *_ in CHARACTER_SPECS}
    all_target_filenames.add("_index.html")

    # Track synced glossary_concordance Characters entries
    synced_char_gc_by_slug: Dict[str, Dict[str, Any]] = {}

    for new_slug, script_name, prim_stem, extra_stems, gc_lookup in CHARACTER_SPECS:
        # Resolve primary parsed record (prefer prim_stem, then new_slug, then first extra_stem on migration re-run)
        src_rec = existing_pages.get(prim_stem) or existing_pages.get(new_slug)
        if not src_rec:
            for ex in extra_stems:
                if ex in existing_pages:
                    src_rec = existing_pages[ex]
                    break
        if not src_rec:
            raise RuntimeError(f"Missing source file for {new_slug} (tried {prim_stem}, {new_slug}, {extra_stems})")

        extra_recs = [existing_pages[ex] for ex in extra_stems if ex in existing_pages and existing_pages[ex] is not src_rec]
        is_split_companion = (prim_stem in SPLIT_PRIMARY and SPLIT_PRIMARY[prim_stem] != new_slug)

        # Resolve faction (inherit from prim_stem, new_slug, or extra_stems)
        fid, ftitle = (
            fac_map.get(prim_stem)
            or fac_map.get(new_slug)
            or next((fac_map[ex] for ex in extra_stems if ex in fac_map), None)
            or ("chanakya-movement", "Chanakya's Circle, Taxila & the Mauryan Court")
        )
        avatar_url = (
            avatar_map.get(prim_stem)
            or avatar_map.get(new_slug)
            or next((avatar_map[ex] for ex in extra_stems if ex in avatar_map), "")
        )
        if is_split_companion:
            avatar_url = ""  # companion doesn't duplicate primary portrait unless present

        # Resolve or synthesize glossary_concordance entry (idempotent lookup by slug, extra_stems, script_name, or gc_lookup)
        gc_entry = (
            gc_char_by_slug.get(new_slug)
            or next((gc_char_by_slug[ex] for ex in extra_stems if ex in gc_char_by_slug), None)
            or gc_char_by_name.get(script_name)
            or (gc_char_by_name.get(gc_lookup) if gc_lookup else None)
        )
        if gc_entry is not None:
            # Update locked Script Name, slug, detail_url, and preserve old slug in legacy_anchors
            old_gc_slug = gc_entry["slug"]
            gc_entry["consolidated_name"] = script_name
            gc_entry["slug"] = new_slug
            gc_entry["detail_url"] = f"{BASE_URL}/who/{new_slug}/"
            if new_slug == "the-jain-teacher":
                gc_entry["meaning"] = "Austere Jain teacher in Patna whose monks passed Chanakya's dust-floor integrity audit."
                gc_entry["rationale"] = "Clear role name (The Jain Teacher) matching Hemachandra's Parishishtaparvan Canto VIII.376-435."
            ancs = list(gc_entry.get("legacy_anchors") or [])
            for a in [old_gc_slug, prim_stem] + extra_stems:
                if a and a != new_slug and a not in ancs:
                    ancs.append(a)
            gc_entry["legacy_anchors"] = ancs
            # Merge citation variants from folded extra_recs if any
            if extra_recs:
                existing_vnames = {v["name"].lower() for v in gc_entry.get("citation_variants", [])}
                for er in extra_recs:
                    vlabel = no_emdash(er["heading"])
                    if vlabel and vlabel.lower() not in existing_vnames:
                        gc_entry.setdefault("citation_variants", []).append({
                            "name": vlabel,
                            "devanagari": er["deva"],
                            "sources": er["src_ids"][:5],
                        })
                        existing_vnames.add(vlabel.lower())
            # Modernize meaning/rationale prose lightly
            if gc_entry.get("meaning"):
                gc_entry["meaning"] = no_emdash(normalize_plain_text(gc_entry["meaning"]))
            if gc_entry.get("rationale"):
                gc_entry["rationale"] = no_emdash(gc_entry["rationale"])
            synced_char_gc_by_slug[new_slug] = gc_entry
        else:
            # Build clean new concordance row for standalone character
            variants: List[Dict[str, Any]] = []
            raw_iast_parts = [x.strip() for x in re.split(r"[;]", src_rec["iast"]) if x.strip()]
            if raw_iast_parts:
                for idx_i, part in enumerate(raw_iast_parts[:4]):
                    variants.append({
                        "name": no_emdash(part),
                        "devanagari": src_rec["deva"] if idx_i == 0 else "",
                        "sources": src_rec["src_ids"][:5] if idx_i == 0 else [],
                    })
            else:
                variants.append({
                    "name": no_emdash(src_rec["heading"]),
                    "devanagari": src_rec["deva"],
                    "sources": src_rec["src_ids"][:5],
                })
            meaning = clamp_desc(normalize_plain_text(src_rec["role"] or src_rec["lead_plain"]), 180)
            ancs = [a for a in ([prim_stem] + extra_stems) if a and a != new_slug]
            new_gc = {
                "consolidated_name": script_name,
                "slug": new_slug,
                "legacy_anchors": ancs,
                "type_section": "Characters",
                "detail_url": f"{BASE_URL}/who/{new_slug}/",
                "citation_variants": variants,
                "meaning": meaning,
                "rationale": f"Standardized modern Script Name ({script_name}) linked directly to the /who/ character dossier.",
            }
            gc_entries.append(new_gc)
            gc_entry = new_gc
            synced_char_gc_by_slug[new_slug] = new_gc

        # Collect ALL redirect aliases cleanly (zero self-alias, zero duplicates!)
        new_url = f"{BASE_URL}/who/{new_slug}/"
        aliases: List[str] = []

        def add_alias(u: str) -> None:
            if not u or u == new_url:
                return
            if u not in aliases:
                aliases.append(u)

        # Always alias old /projects/chanakya/who/<new_slug>/
        add_alias(f"/projects/chanakya/who/{new_slug}/")

        if not is_split_companion:
            # Inherit all previous aliases from src_rec + folded extra_recs
            for a in src_rec["aliases"]:
                add_alias(a)
            if prim_stem != new_slug:
                add_alias(f"{BASE_URL}/who/{prim_stem}/")
                add_alias(f"/projects/chanakya/who/{prim_stem}/")
                add_alias(f"/projects/chanakya/world/characters/{prim_stem}/")
            for ex in extra_stems:
                add_alias(f"{BASE_URL}/who/{ex}/")
                add_alias(f"/projects/chanakya/who/{ex}/")
            for er in extra_recs:
                for a in er["aliases"]:
                    add_alias(a)
                add_alias(f"{BASE_URL}/who/{er['stem']}/")
                add_alias(f"/projects/chanakya/who/{er['stem']}/")
                add_alias(f"/projects/chanakya/world/characters/{er['stem']}/")
            # Alias old hyphenated-apostrophe concordance slugs if different
            for anc in gc_entry.get("legacy_anchors") or []:
                if anc != new_slug and anc in OLD_TO_NEW_WHO and OLD_TO_NEW_WHO[anc] == new_slug:
                    add_alias(f"/projects/chanakya/who/{anc}/")
                    add_alias(f"{BASE_URL}/who/{anc}/")

        # Build Names in Citations + alternate_names
        nic_html, alt_names = render_names_in_citations_block(
            gc_entry,
            src_rec["iast"],
            src_rec["deva"],
            src_rec["src_ids"],
            src_tooltips,
        )
        # Ensure original page heading is also in alternate_names if different from script_name
        orig_head = no_emdash(src_rec["heading"])
        if orig_head and orig_head.lower() != script_name.lower() and orig_head not in alt_names:
            alt_names.append(orig_head)
        # Remove script_name itself (and retired wrong label) from alternate_names
        alt_names = [a for a in alt_names if a.lower() not in {script_name.lower(), "the junior treasury clerk"}]

        # Clean role & description
        role_clean = normalize_plain_text(no_emdash(src_rec["role"]))
        if is_split_companion and gc_entry.get("meaning"):
            raw_desc = f"{script_name} in the World of Chanakya: {gc_entry['meaning']}"
        else:
            raw_desc = normalize_plain_text(src_rec["lead_plain"] or src_rec["description"])
            if not raw_desc or len(raw_desc) < 40:
                raw_desc = f"{script_name}: {role_clean or 'Historical figure in 4th-century BCE Bharat (World of Chanakya).'}"
        desc_clean = clamp_desc(raw_desc, 152)

        # Episodes block
        ep_recs = ep_apps.get(new_slug, [])
        ep_html = render_episodes_block(ep_recs, script_name)

        # Update body HTML
        companions = SPLIT_COMPANIONS.get(new_slug, [])
        new_body = update_body_for_character(
            src_rec["body"],
            new_slug,
            prim_stem,
            script_name,
            role_clean,
            nic_html,
            ep_html,
            ep_recs,
            companions,
        )

        # Clean keywords & FAQs
        kws: List[str] = [script_name, "World of Chanakya", "StarkOdds", "4th century BCE India"]
        if role_clean and role_clean not in kws:
            kws.insert(1, role_clean[:70])
        for an in alt_names[:3]:
            if an not in kws:
                kws.append(an)

        faq_a1 = clamp_desc(normalize_plain_text(src_rec["lead_plain"] or raw_desc), 280)
        ep_summary = (
            f" Appears in {len(ep_recs)} episodes ({sum(len(r['scenes']) for r in ep_recs)} scenes) of the 8-season series."
            if ep_recs
            else ""
        )
        faq_a2 = no_emdash(
            f"{script_name} ({role_clean or 'World of Chanakya figure'}) is documented under {src_rec['prov'].replace('_', ' ').title()} provenance"
            + (f" ({src_rec['window']})" if src_rec["window"] else "")
            + "."
            + ep_summary
        )

        fm_parts: List[str] = [
            "---",
            f'title: "{yaml_esc(script_name)} | Who | World of Chanakya"',
            f'seo_title: "{yaml_esc(script_name)} | Chanakya (StarkOdds)"',
            f'heading: "{yaml_esc(script_name)}"',
            f'linkTitle: "{yaml_esc(script_name)}"',
            f'url: "{new_url}"',
        ]
        if aliases:
            fm_parts.append("aliases:")
            for a in aliases:
                fm_parts.append(f'  - "{yaml_esc(a)}"')
        fm_parts.extend([
            f'description: "{yaml_esc(desc_clean)}"',
            f'image: "{yaml_esc(src_rec["image"] or f"{BASE_URL}/images/chanakya-cast-lineup.jpg")}"',
            'schema_type: "Person"',
            f'doc_id: "chanakya-char-{new_slug}"',
            "collapsible: false",
            f'date: {src_rec["date"]}',
            f"lastmod: {TODAY}",
        ])
        if alt_names:
            fm_parts.append("alternate_names:")
            for an in alt_names[:10]:
                fm_parts.append(f'  - "{yaml_esc(an)}"')
        fm_parts.append("keywords:")
        for kw in kws:
            fm_parts.append(f'  - "{yaml_esc(kw)}"')
        fm_parts.extend([
            "faqs:",
            f'  - q: "Who is {yaml_esc(script_name)} in Chanakya?"',
            f'    a: "{yaml_esc(faq_a1)}"',
            f'  - q: "What is {yaml_esc(script_name)}\'s historical provenance and role?"',
            f'    a: "{yaml_esc(faq_a2)}"',
            "breadcrumbs:",
            '  - title: "Projects"',
            '    url: "/ritvvij-parrikh/projects/"',
            '  - title: "StarkOdds"',
            '    url: "/projects/starkodds/"',
            '  - title: "Chanakya"',
            f'    url: "{BASE_URL}/"',
            '  - title: "Who"',
            f'    url: "{BASE_URL}/who/"',
            "---",
        ])

        full_html = "\n".join(fm_parts) + "\n" + new_body.lstrip("\n")
        files_to_write[WHO_DIR / f"{new_slug}.html"] = full_html

        # Search haystack for directory
        search_bits = [script_name, new_slug, role_clean, ftitle, src_rec["prov"], src_rec["window"]] + alt_names + src_rec["src_ids"]
        search_hay = re.sub(r"\s+", " ", strip_diacritics(" ".join(search_bits)).lower()).strip()

        rendered_records.append({
            "slug": new_slug,
            "name": script_name,
            "role": role_clean,
            "prov": src_rec["prov"],
            "window": src_rec["window"],
            "faction_id": fid,
            "faction_title": ftitle,
            "avatar": avatar_url,
            "voice": src_rec["voice_src"] if not is_split_companion else "",
            "ep_count": len(ep_recs),
            "scene_count": sum(len(r["scenes"]) for r in ep_recs),
            "search_hay": search_hay,
            "alt_names": alt_names,
            "desc": desc_clean,
        })

    # Verify ZERO alias collisions across all 143 pages!
    seen_alias: Dict[str, str] = {}
    all_urls = {f"{BASE_URL}/who/{r['slug']}/" for r in rendered_records}
    for path, content in files_to_write.items():
        fm_part = content[4 : content.find("\n---\n", 4)]
        fm_lines = fm_part.splitlines()
        in_al = False
        for ln in fm_lines:
            if re.match(r"^aliases:\s*$", ln):
                in_al = True
                continue
            if in_al:
                if ln.startswith("  -"):
                    au = re.match(r'^\s*-\s*"([^"]+)"', ln).group(1)
                    if au in all_urls:
                        raise RuntimeError(f"Alias {au} in {path.name} collides with a canonical URL!")
                    if au in seen_alias:
                        raise RuntimeError(f"Duplicate alias {au} in {path.name} and {seen_alias[au]}!")
                    seen_alias[au] = path.name
                else:
                    in_al = False

    # Write all new /who/ pages and remove obsolete renamed/folded/split files
    for path, content in files_to_write.items():
        path.write_text(content, encoding="utf-8")

    removed_files: List[str] = []
    for f in sorted(WHO_DIR.glob("*.html")):
        if f.name not in all_target_filenames:
            f.unlink()
            removed_files.append(f.name)

    # =========================================================================
    # STEP B: Sync glossary_concordance in old_to_new_dictionary.json
    #         (Update ALL StarkOdds detail_urls across Places, Rivers & Characters!)
    # =========================================================================
    for e in gc_entries:
        du = e.get("detail_url")
        if du and du.startswith("/projects/chanakya/"):
            e["detail_url"] = du.replace("/projects/chanakya/", f"{BASE_URL}/", 1)
        if e.get("type_section") == "Characters":
            # Ensure clean detail_url pointing to new slug
            if e["slug"] in NEW_TO_NAME:
                e["detail_url"] = f"{BASE_URL}/who/{e['slug']}/"
            elif e["slug"] in OLD_TO_NEW_WHO:
                ns = OLD_TO_NEW_WHO[e["slug"]]
                e["slug"] = ns
                e["consolidated_name"] = NEW_TO_NAME[ns]
                e["detail_url"] = f"{BASE_URL}/who/{ns}/"
        if e.get("meaning"):
            e["meaning"] = no_emdash(normalize_plain_text(e["meaning"]))

    # Recompute counts_by_section & total_entries
    counts_by_sec: Dict[str, int] = {}
    for sec in gc["section_order"]:
        counts_by_sec[sec] = sum(1 for e in gc_entries if e.get("type_section") == sec)
    gc["counts_by_section"] = counts_by_sec
    gc["total_entries"] = len(gc_entries)
    DICT_JSON.write_text(json.dumps(dict_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # =========================================================================
    # STEP C: Build interactive /who/_index.html + inline #old-to-new-dictionary
    # =========================================================================
    total_chars = len(rendered_records)
    in_eps_count = sum(1 for r in rendered_records if r["ep_count"] > 0)
    portrait_count = sum(1 for r in rendered_records if r["avatar"])
    voice_count = sum(1 for r in rendered_records if r["voice"])
    prov_order = [
        ("HISTORICAL_PRIMARY", "Historical Primary"),
        ("CLASSICAL_LITERARY", "Classical Literary"),
        ("GENERIC_OFFICE", "Generic Office"),
        ("MODERN_LITERARY", "Modern Literary"),
    ]
    prov_totals = {
        code: sum(1 for r in rendered_records if r["prov"] == code)
        for code, _ in prov_order
    }

    # Build By-Faction sections (preserving style guides, portrait cards, voice players, and tier headers)
    faction_blocks: List[str] = []
    for fid, ftitle, fintro, fhero in factions_meta:
        fac_chars = [r for r in rendered_records if r["faction_id"] == fid]
        if not fac_chars:
            continue
        fintro_clean = normalize_html_body(fintro) if fintro else ""
        tier_htmls: List[str] = []
        for pcode, plabel in prov_order:
            t_chars = [r for r in fac_chars if r["prov"] == pcode]
            if not t_chars:
                continue
            # Sort: portrait/voiced first, then by episode count desc, then alphabetical
            t_chars.sort(key=lambda r: (0 if r["avatar"] else 1, -r["ep_count"], r["name"].lower()))
            cards = [r for r in t_chars if r["avatar"]]
            plain = [r for r in t_chars if not r["avatar"]]

            parts_t: List[str] = [
                f'<div data-who-tier-group>',
                f'<h3>{esc(plabel)} (<span data-tier-count>{len(t_chars)}</span>)</h3>',
            ]
            if cards:
                parts_t.append('<div class="cw-list">')
                for r in cards:
                    ep_badge = (
                        f'<span class="cw-who-ep-badge">({r["ep_count"]} eps, {r["scene_count"]} scenes)</span>'
                        if r["ep_count"] > 0
                        else ""
                    )
                    audio_html = (
                        f'\n    <div class="cw-voice-player"><audio controls preload="none" src="{esc(r["voice"])}" aria-label="Voice design sample for {esc(r["name"])}"></audio></div>'
                        if r["voice"]
                        else ""
                    )
                    parts_t.append(
                        f'  <div class="cw-card" data-who-item data-prov="{esc(r["prov"])}" data-in-eps="{1 if r["ep_count"] else 0}" data-has-portrait="1" data-has-voice="{1 if r["voice"] else 0}" data-search="{esc(r["search_hay"])}">\n'
                        f'    <a class="cw-card-main" href="{BASE_URL}/who/{esc(r["slug"])}/">\n'
                        f'      <div class="cw-card-img is-portrait"><img src="{esc(r["avatar"])}" alt="{esc(r["name"])}" loading="lazy" decoding="async"></div>\n'
                        f'      <div class="cw-card-body">\n'
                        f'        <h4>{esc(r["name"])} {ep_badge}</h4>\n'
                        f'        <p>{esc(r["role"])}</p>\n'
                        f"      </div>\n"
                        f"    </a>{audio_html}\n"
                        f"  </div>"
                    )
                parts_t.append("</div>")
            if plain:
                parts_t.append("<ul>")
                for r in plain:
                    ep_txt = (
                        f' <span class="cw-who-ep-badge">({r["ep_count"]} eps, {r["scene_count"]} scenes)</span>'
                        if r["ep_count"] > 0
                        else ""
                    )
                    win_txt = f" ({esc(r['window'])})" if r["window"] else ""
                    role_txt = f" &middot; {esc(r['role'])}" if r["role"] else ""
                    parts_t.append(
                        f'  <li data-who-item data-prov="{esc(r["prov"])}" data-in-eps="{1 if r["ep_count"] else 0}" data-has-portrait="0" data-has-voice="{1 if r["voice"] else 0}" data-search="{esc(r["search_hay"])}">'
                        f'<a href="{BASE_URL}/who/{esc(r["slug"])}/">{esc(r["name"])}</a>{win_txt}{role_txt}{ep_txt}</li>'
                    )
                parts_t.append("</ul>")
            parts_t.append("</div>")
            tier_htmls.append("\n".join(parts_t))

        hero_block = (
            f'<figure class="cw-hero"><img src="{esc(fhero)}" alt="{esc(ftitle)}" loading="lazy" decoding="async"></figure>\n'
            if fhero
            else ""
        )
        faction_blocks.append(
            f'<section data-who-faction>\n'
            f'<h2 id="{esc(fid)}">{esc(ftitle)} (<span data-faction-count>{len(fac_chars)}</span>)</h2>\n'
            + (f"<p>{fintro_clean}</p>\n" if fintro_clean else "")
            + hero_block
            + "\n".join(tier_htmls)
            + "\n</section>"
        )

    # Build Unified A-Z List pane
    az_rows: List[str] = []
    for r in sorted(rendered_records, key=lambda x: strip_diacritics(x["name"]).lower()):
        ep_txt = (
            f"{r['ep_count']} eps, {r['scene_count']} scenes"
            if r["ep_count"] > 0
            else r["prov"].replace("_", " ").title()
        )
        az_rows.append(
            f'  <li class="cw-who-az-row" data-who-item data-prov="{esc(r["prov"])}" data-in-eps="{1 if r["ep_count"] else 0}" data-has-portrait="{1 if r["avatar"] else 0}" data-has-voice="{1 if r["voice"] else 0}" data-search="{esc(r["search_hay"])}">'
            f'<span class="cw-who-az-main"><a class="cw-who-az-name" href="{BASE_URL}/who/{esc(r["slug"])}/">{esc(r["name"])}</a>'
            f'<span class="cw-who-az-role">{esc(r["role"])}</span></span>'
            f'<span class="cw-who-ep-badge">{esc(ep_txt)}</span></li>'
        )

    # Build inline Old to New Character Dictionary table
    char_gc_all = [e for e in gc_entries if e.get("type_section") == "Characters"]
    dict_html = render_dictionary_table_html(char_gc_all, src_tooltips)

    who_index_html = f"""---
title: "Who Shapes Chanakya's World"
seo_title: "Who Shapes Chanakya's World ({total_chars} Profiles) | Chanakya (StarkOdds)"
heading: "Who Shapes Chanakya's World"
linkTitle: "Who"
url: "{BASE_URL}/who/"
aliases:
  - "/projects/chanakya/who/"
  - "/projects/chanakya/world/characters/"
description: "Interactive directory of {total_chars} source-verified characters across 4th-century BCE Bharat with 54-episode appearances, portraits, voice samples, and Old to New Dictionary."
image: "{BASE_URL}/images/chanakya-movement-style-guide.jpg"
schema_type: "CollectionPage"
doc_id: "chanakya-characters"
collapsible: false
date: 2026-12-27
lastmod: {TODAY}
keywords:
  - "Chanakya characters"
  - "Chandragupta"
  - "Minister Rakshasa"
  - "Dhanananda"
  - "King Porus"
  - "Prime Minister Shaktar"
  - "StarkOdds Chanakya cast"
faqs:
  - q: "How many historical and dramatic figures are profiled in the World of Chanakya?"
    a: "The directory profiles {total_chars} figures across Magadh, Taxila, the northwestern kingdoms, the Himalayan Confederacy, and Alexander's Macedonian command, audited against a 30-source Mandatory Canon."
  - q: "Who are Chanakya's main allies and rivals?"
    a: "Chanakya's closest allies include Chandragupta, Prime Minister Shaktar, Teacher Indradatta, Teacher Chanak, and Shonottara; his chief rivals include Dhanananda, Minister Rakshasa, King Parvatak, and Palace Captain."
  - q: "Where can I look up ancient Sanskrit or Greek spellings for characters?"
    a: "Search directly in the character explorer above (which matches both locked Script Names and classical spellings like Vishnugupta, Amatya Rakshasa, or Sandrokottos), or scroll to the Old to New Dictionary table at the bottom of this page."
breadcrumbs:
  - title: "Projects"
    url: "/ritvvij-parrikh/projects/"
  - title: "StarkOdds"
    url: "/projects/starkodds/"
  - title: "Chanakya"
    url: "{BASE_URL}/"
---
{build_who_nav_html()}
<script src="/scripts/chanakya-who-directory.js" defer></script>
<script src="/scripts/chanakya-glossary-filter.js" defer></script>
<p class="cw-made-with"><strong>How it was made:</strong> Built with <a href="/projects/llama-drama/">Llama Drama</a>&#x27;s <a href="/projects/llama-drama/lore-researcher/">Lore Researcher</a> and <a href="/projects/llama-drama/character-and-voice-designer/">Character &amp; Voice Designer</a> agents.</p>
<p class="doc-lead">Complete biographical directory of {total_chars} rulers, ministers, scholars, generals, governors, envoys, spies, and citizens across 4th-century BCE Bharat and the Hellenistic frontier, audited against our 30-source <a href="{BASE_URL}/bibliography/">Mandatory Canon</a>. Every profile uses its locked modern Script Name, with classical Sanskrit, Pali, and Greek variants preserved in <a href="#old-to-new-dictionary">Old to New Dictionary</a>.</p>

<div data-who-explorer>
  <div class="cw-who-controls">
    <div class="cw-who-top-row">
      <div class="cw-who-search-wrap">
        <input type="search" class="cw-who-search-input" data-who-search placeholder="Search characters by modern or classical name (e.g. Chanakya, Vishnugupta, King Porus, Rakshasa, Treasurer)..." aria-label="Search characters" autocomplete="off">
        <button type="button" class="cw-who-search-clear" data-who-clear hidden aria-label="Clear search">&times;</button>
      </div>
      <div class="cw-who-view-toggle" role="group" aria-label="Directory layout">
        <button type="button" class="cw-who-view-btn is-active" data-who-view="faction" aria-pressed="true">By Realm</button>
        <button type="button" class="cw-who-view-btn" data-who-view="az" aria-pressed="false">A-Z List</button>
      </div>
    </div>
    <div class="cw-who-filter-row" role="group" aria-label="Filter by series scope">
      <button type="button" class="cw-who-filter-btn is-active" data-who-scope="all" aria-pressed="true">All ({total_chars})</button>
      <button type="button" class="cw-who-filter-btn" data-who-scope="episodes" aria-pressed="false">In 54 Episodes ({in_eps_count})</button>
      <button type="button" class="cw-who-filter-btn" data-who-scope="portrait" aria-pressed="false">With Portrait ({portrait_count})</button>
      <button type="button" class="cw-who-filter-btn" data-who-scope="voice" aria-pressed="false">With Voice ({voice_count})</button>
    </div>
    <div class="cw-who-filter-row" role="group" aria-label="Filter by historical provenance">
      <button type="button" class="cw-who-filter-btn" data-who-prov="HISTORICAL_PRIMARY" aria-pressed="false">Historical Primary ({prov_totals['HISTORICAL_PRIMARY']})</button>
      <button type="button" class="cw-who-filter-btn" data-who-prov="CLASSICAL_LITERARY" aria-pressed="false">Classical Literary ({prov_totals['CLASSICAL_LITERARY']})</button>
      <button type="button" class="cw-who-filter-btn" data-who-prov="GENERIC_OFFICE" aria-pressed="false">Generic Office ({prov_totals['GENERIC_OFFICE']})</button>
      <button type="button" class="cw-who-filter-btn" data-who-prov="MODERN_LITERARY" aria-pressed="false">Modern Literary ({prov_totals['MODERN_LITERARY']})</button>
    </div>
    <div class="cw-who-status-row">
      <p data-who-status>{total_chars} characters across {len(faction_blocks)} realms</p>
      <button type="button" class="cw-who-reset-btn" data-who-show-all hidden>Reset filters</button>
    </div>
  </div>

  <div class="cw-who-empty" data-who-empty hidden>
    No characters match that filter. Try clearing the search or resetting filters.
  </div>

  <div data-who-pane="faction">
{chr(10).join(faction_blocks)}
  </div>

  <div data-who-pane="az" hidden>
    <ul class="cw-who-az-list">
{chr(10).join(az_rows)}
    </ul>
  </div>
</div>

{dict_html}
"""
    (WHO_DIR / "_index.html").write_text(who_index_html, encoding="utf-8")

    # =========================================================================
    # STEP D: Sitewide URL & Editorial Character-Name Normalization across website-parrikh
    # =========================================================================
    sitewide_targets: List[Path] = []
    # Content pages outside /who/ (including episodes so legacy names inside beat prose/FAQs are normalized too!)
    for sub in ["where", "how", "episodes", "bibliography", "changelog", "world"]:
        d = CHAN_DIR / sub
        if d.exists():
            sitewide_targets.extend(sorted(d.rglob("*.html")))
    for single_p in [
        CHAN_DIR / "when.html",
        CHAN_DIR / "how.html",
        CHAN_DIR / "bibliography.html",
        CHAN_DIR / "recap.html",
        SITE / "content/projects/starkodds/chanakya.html",
        SITE / "content/projects/llama-drama/character-and-voice-designer.html",
    ]:
        if single_p.exists():
            sitewide_targets.append(single_p)

    html_updated = 0
    for p in sitewide_targets:
        raw = p.read_text(encoding="utf-8")
        if not raw.startswith("---\n"):
            continue
        end = raw.find("\n---\n", 4)
        if end == -1:
            continue
        fm = raw[4:end]
        body = raw[end + 5 :]
        new_fm = normalize_frontmatter_names(rewrite_who_urls(fm))
        new_body = normalize_html_body(body)
        new_raw = f"---\n{new_fm}\n---\n{new_body}"
        if new_raw != raw:
            p.write_text(new_raw, encoding="utf-8")
            html_updated += 1

    # Update layouts/index.llms.txt character names
    llms_p = SITE / "layouts/index.llms.txt"
    llms_raw = llms_p.read_text(encoding="utf-8")
    llms_new = normalize_plain_text(llms_raw)
    if llms_new != llms_raw:
        llms_p.write_text(llms_new, encoding="utf-8")

    # Update static JSON/GeoJSON feeds cleanly
    def walk_json_normalize(obj: Any, skip_keys: Set[str] = frozenset()) -> Any:
        if isinstance(obj, dict):
            out_d = {}
            for k, v in obj.items():
                if k in skip_keys:
                    out_d[k] = rewrite_who_urls(v) if isinstance(v, str) else v
                elif k in {"url", "detail_url", "href"} and isinstance(v, str):
                    u = rewrite_who_urls(v)
                    # Fix stale pataliputra.geojson landmark URLs!
                    u = re.sub(
                        r"/projects/starkodds/chanakya/world/cities/pataliputra/locations/([a-z0-9-]+)/",
                        r"/projects/starkodds/chanakya/where/patna/#\1",
                        u,
                    )
                    out_d[k] = u
                else:
                    out_d[k] = walk_json_normalize(v, skip_keys)
            return out_d
        if isinstance(obj, list):
            return [walk_json_normalize(x, skip_keys) for x in obj]
        if isinstance(obj, str):
            return normalize_plain_text(rewrite_who_urls(obj))
        return obj

    # 1. search-index.json: rebuild cleanly from 100% live canonical StarkOdds URLs (Characters, Episodes, Locations, Glossary, Events, Inventions)
    si_data = json.loads(SEARCH_INDEX_JSON.read_text(encoding="utf-8"))
    if isinstance(si_data, list):
        # 1a. Characters (143)
        char_items = []
        for r in rendered_records:
            prov_label = r["prov"].replace("_", " ").title()
            ep_bit = f" · {r['ep_count']} eps" if r["ep_count"] else ""
            win_bit = f" · {r['window']}" if r["window"] else ""
            summary = no_emdash(f"{r['role']} ({prov_label}{win_bit}{ep_bit})" if r["role"] else f"{prov_label}{win_bit}{ep_bit}")
            fold_title = strip_diacritics(r["name"]).lower()
            char_items.append({
                "title": r["name"],
                "kind": "Character",
                "url": f"{BASE_URL}/who/{r['slug']}/",
                "summary": summary,
                "fold_title": fold_title,
                "fold_all": r["search_hay"],
            })

        # 1b. Episodes (54) from live rendered episodes/ep-*.html
        ep_items = []
        for ep_f in sorted((CHAN_DIR / "episodes").glob("ep-*.html")):
            et = ep_f.read_text(encoding="utf-8")
            m_head = re.search(r'^heading:\s*"([^"]+)"', et, re.M)
            m_desc = re.search(r'^description:\s*"([^"]+)"', et, re.M)
            m_num = re.match(r"ep-(\d+)", ep_f.stem)
            ep_n = int(m_num.group(1)) if m_num else 0
            ep_title = f"Ep {ep_n:02d}: {m_head.group(1)}" if m_head else ep_f.stem
            ep_sum = no_emdash(m_desc.group(1)) if m_desc else ""
            ep_items.append({
                "title": ep_title,
                "kind": "Episode",
                "url": f"{BASE_URL}/episodes/{ep_f.stem}/",
                "summary": clamp_desc(ep_sum, 140),
                "fold_title": strip_diacritics(ep_title).lower(),
                "fold_all": strip_diacritics(f"{ep_title} episode {ep_n} {ep_sum}").lower(),
            })

        # 1c. Events (8 live anchors in /when/#<slug>)
        event_items = []
        for item in si_data:
            if not isinstance(item, dict) or item.get("kind") != "Event":
                continue
            u = str(item.get("url", ""))
            m_ev = re.search(r"/events/([^/]+)/?$", u)
            ev_url = f"{BASE_URL}/when/#{m_ev.group(1)}" if m_ev else u
            title_c = normalize_plain_text(no_emdash(str(item.get("title", ""))))
            sum_c = normalize_plain_text(no_emdash(str(item.get("summary", ""))))
            event_items.append({
                "title": title_c,
                "kind": "Event",
                "url": ev_url,
                "summary": sum_c,
                "fold_title": strip_diacritics(title_c).lower(),
                "fold_all": strip_diacritics(f"{title_c} {sum_c} {item.get('fold_all', '')}").lower(),
            })

        # 1d. Locations (preserve valid /where/ locations + verify #anchor exists, deduplicate, fix redundant titles)
        where_stems = {f.stem for f in (CHAN_DIR / "where").glob("*.html") if f.name != "_index.html"}
        where_anchors: Dict[str, Set[str]] = {
            ws: set(re.findall(r'id="([^"]+)"', (CHAN_DIR / "where" / f"{ws}.html").read_text(encoding="utf-8")))
            for ws in where_stems
        }
        loc_items = []
        seen_loc_urls: Set[str] = set()
        for item in si_data:
            if not isinstance(item, dict) or item.get("kind") != "Location":
                continue
            u = rewrite_who_urls(str(item.get("url", "")))
            m_w = re.match(r"^/projects/starkodds/chanakya/where/([^/#]+)/(?:#(.+))?$", u)
            if not m_w or m_w.group(1) not in where_stems:
                continue
            wslug, wfrag = m_w.group(1), m_w.group(2)
            if wfrag and wfrag not in where_anchors.get(wslug, set()):
                u = f"{BASE_URL}/where/{wslug}/"
            if u in seen_loc_urls:
                continue
            seen_loc_urls.add(u)
            t = normalize_plain_text(no_emdash(str(item.get("title", ""))))
            t = t.replace("Patna Royal Palace (Patna's Royal Palace)", "Patna Royal Palace")
            s = normalize_plain_text(no_emdash(str(item.get("summary", ""))))
            loc_items.append({
                "title": t,
                "kind": "Location",
                "url": u,
                "summary": s,
                "fold_title": strip_diacritics(t).lower(),
                "fold_all": strip_diacritics(f"{t} {s} {item.get('fold_all', '')}").lower(),
            })
        # Ensure all 58 /where/<slug>/ pages are present in search-index
        for ws in sorted(where_stems):
            wu = f"{BASE_URL}/where/{ws}/"
            if wu in seen_loc_urls:
                continue
            wt = (CHAN_DIR / "where" / f"{ws}.html").read_text(encoding="utf-8")
            m_t = re.search(r'^title:\s*"([^"]+)"', wt, re.M)
            m_d = re.search(r'^description:\s*"([^"]+)"', wt, re.M)
            lt = m_t.group(1).split(" | ")[0] if m_t else ws
            ls = clamp_desc(m_d.group(1), 130) if m_d else ""
            loc_items.append({
                "title": lt,
                "kind": "Location",
                "url": wu,
                "summary": ls,
                "fold_title": strip_diacritics(lt).lower(),
                "fold_all": strip_diacritics(f"{lt} {ws} {ls}").lower(),
            })

        # 1e. Glossary (147 live rows directly from glossary_concordance matching real id="<slug>" on /glossary/)
        gloss_sections = {"Titles & Offices", "Statecraft, Military & Culture", "Everyday English Style Swaps"}
        gloss_html_ids = set(re.findall(r'id="([^"]+)"', (CHAN_DIR / "glossary.html").read_text(encoding="utf-8")))
        gloss_items = []
        for ge in gc_entries:
            if ge.get("type_section") not in gloss_sections:
                continue
            gslug = ge["slug"]
            gname = no_emdash(ge["consolidated_name"])
            gmean = clamp_desc(normalize_plain_text(ge.get("meaning", "")), 140)
            cv_tokens = " ".join(
                f"{v.get('name', '')} {v.get('devanagari', '')} {' '.join(v.get('sources') or [])}"
                for v in (ge.get("citation_variants") or [])
            )
            g_anchor = gslug if gslug in gloss_html_ids else (f"dict-{gslug}" if f"dict-{gslug}" in gloss_html_ids else "")
            gloss_items.append({
                "title": gname,
                "kind": "Glossary",
                "url": f"{BASE_URL}/glossary/#{g_anchor}" if g_anchor else f"{BASE_URL}/glossary/",
                "summary": gmean,
                "fold_title": strip_diacritics(gname).lower(),
                "fold_all": re.sub(r"\s+", " ", strip_diacritics(f"{gname} {gslug} {gmean} {cv_tokens}").lower()).strip(),
            })

        # 1f. Inventions (41 live /how/inv-*.html pages)
        inv_items = []
        for inv_f in sorted((CHAN_DIR / "how").glob("inv-*.html")):
            it = inv_f.read_text(encoding="utf-8")
            m_h = re.search(r'^heading:\s*"([^"]+)"', it, re.M)
            m_d = re.search(r'^description:\s*"([^"]+)"', it, re.M)
            ititle = no_emdash(m_h.group(1)) if m_h else inv_f.stem
            isum = clamp_desc(normalize_plain_text(m_d.group(1)), 140) if m_d else ""
            inv_items.append({
                "title": ititle,
                "kind": "Invention",
                "url": f"{BASE_URL}/how/{inv_f.stem}/",
                "summary": isum,
                "fold_title": strip_diacritics(ititle).lower(),
                "fold_all": strip_diacritics(f"{ititle} {inv_f.stem} {isum}").lower(),
            })

        si_new = char_items + ep_items + loc_items + inv_items + gloss_items + event_items
        SEARCH_INDEX_JSON.write_text(json.dumps(si_new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Other JSON / GeoJSON files
    for rel_json in [
        "story-data.json",
        "matrix.json",
        "progress.json",
        "data/locations.json",
        "bibliography/sources.json",
        "maps/pataliputra/pataliputra.geojson",
    ]:
        jp = STATIC_CHAN / rel_json
        if not jp.exists():
            continue
        data = json.loads(jp.read_text(encoding="utf-8"))
        # Preserve image/audio/id/slug/coordinates/quotes/author/title on bibliography books
        skip_k = {
            "id", "slug", "landmark_id", "district_id", "route_id", "layer_type",
            "image", "map_image", "audio", "src", "author", "citation", "quote",
            "text", "excerpt", "search", "aliases",
        }
        updated_j = walk_json_normalize(data, skip_keys=skip_k)
        jp.write_text(json.dumps(updated_j, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. Update stale SVG text labels in chanakya-showrunner-fractal-tree.svg
    svg_p = STATIC_CHAN / "images/chanakya-showrunner-fractal-tree.svg"
    if svg_p.exists():
        svg_txt = svg_p.read_text(encoding="utf-8")
        svg_txt = svg_txt.replace(">68 Characters<", f">{total_chars} Characters<")
        svg_txt = svg_txt.replace(">24 Kingdoms<", ">58 Locations<")
        svg_p.write_text(svg_txt, encoding="utf-8")

    # Final constitution check on generated /who/ index & pages
    em_pages = []
    style_pages = []
    for p in sorted(WHO_DIR.glob("*.html")):
        t = p.read_text(encoding="utf-8")
        # Strip blockquotes/excerpts for em-dash check (some primary book translations may contain quoted punctuation)
        t_clean = _PROTECTED_BLOCK_RE.sub("", t)
        if any(tok in t_clean for tok in ("—", "&mdash;", "&#8212;", "&#x2014;")):
            em_pages.append(p.name)
        if re.search(r"<style\b|\bstyle\s*=", t_clean, re.I):
            style_pages.append(p.name)

    print(json.dumps({
        "who_pages_written": len(files_to_write),
        "old_who_files_removed": len(removed_files),
        "unique_aliases_registered": len(seen_alias),
        "in_54_episodes": in_eps_count,
        "with_portrait": portrait_count,
        "with_voice": voice_count,
        "glossary_concordance_characters": len(char_gc_all),
        "sitewide_html_updated": html_updated,
        "em_dash_violations": em_pages[:10],
        "inline_style_violations": style_pages[:10],
    }, indent=2))


if __name__ == "__main__":
    main()
