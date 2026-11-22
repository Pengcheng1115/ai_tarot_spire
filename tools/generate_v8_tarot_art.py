#!/usr/bin/env python3
"""
v8 Dark Gothic Tarot Art Pipeline:
1. Protagonist '0 · The Fool' v8 redraw (3 sequential candidates on pure #FFFFFF, cutout 512x512 RGBA).
2. 4 Legend Major Arcana redraws (legend_chariot, legend_emperor, legend_death, legend_tower) in 4:3 full-bleed.
3. Zero-cost dark obsidian & antique-parchment color grading on 3 muted woodcut cards (sword_04, cup_02, wand_02).

Strict workspace scope:
- Writes ONLY under:
  - tools/generate_v8_tarot_art.py (this file)
  - 美术母版/全美术补齐_v8_愚者暗黑塔罗/
  - 美术母版/全美术补齐_v8_传说牌与木刻精修/
  - Final deployed targets ONLY on `--phase deploy`:
    - prototype/public/assets/player/fool_idle.webp
    - prototype/public/assets/cards/{legend_chariot,legend_emperor,legend_death,legend_tower,sword_04,cup_02,wand_02}.webp
- Never loads 美术标杆/ external files or high-highlight anime gacha refs (v5_43_grok_c08 / v5_43_deepseek_c08).
- Strictly passes ONLY two restrained internal atmosphere refs:
  1) 美术母版/卡牌风格方案_v5_分层测试/assets_v5_43/v5_43_sword_06.png
  2) prototype/public/assets/chars/claude.png

Usage:
  1. Backup existing production assets (system python):
     python tools/generate_v8_tarot_art.py --phase backup
  2. Sequential Vertex AI generation with strict concurrency=1 & $1.65 budget cap (.venv python):
     C:\\Users\\82362\\.gemini\\antigravity\\scratch\\gemini_surf_buddy\\.venv\\Scripts\\python.exe tools/generate_v8_tarot_art.py --phase gen --target all
  3. Post-process Fool cutouts, Legend 800x600 masters, Woodcut dark grading & comparison sheets (system python):
     python tools/generate_v8_tarot_art.py --phase post --target all --best cand1
  4. Visually inspect EVERY asset via read_file, then deploy winning assets (system python):
     python tools/generate_v8_tarot_art.py --phase deploy --best cand1
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
TOOLS_DIR = ROOT / "tools"

# Task directories
FOOL_OUT_DIR = ROOT / "美术母版" / "全美术补齐_v8_愚者暗黑塔罗"
FOOL_RAW_DIR = FOOL_OUT_DIR / "raw"
FOOL_PRECLEAN_DIR = FOOL_OUT_DIR / "preclean"
FOOL_REJECTED_DIR = FOOL_OUT_DIR / "rejected"
FOOL_CUTOUT_PNG_DIR = FOOL_OUT_DIR / "cutout_png"
FOOL_CUTOUT_WEBP_DIR = FOOL_OUT_DIR / "cutout_webp"

LEGENDS_OUT_DIR = ROOT / "美术母版" / "全美术补齐_v8_传说牌与木刻精修"
LEGENDS_BACKUP_DIR = LEGENDS_OUT_DIR / "backup"
LEGENDS_RAW_DIR = LEGENDS_OUT_DIR / "raw"
LEGENDS_REJECTED_DIR = LEGENDS_OUT_DIR / "rejected"
LEGENDS_MASTERS_DIR = LEGENDS_OUT_DIR / "masters"
LEGENDS_WEBP_DIR = LEGENDS_OUT_DIR / "webp"

# Reports & comparison sheets
BUDGET_LEDGER_PATH = FOOL_OUT_DIR / "v8_budget_ledger.json"
FOOL_GEN_REPORT_PATH = FOOL_OUT_DIR / "v8_fool_gen_report.json"
FOOL_AUDIT_PATH = FOOL_OUT_DIR / "v8_fool_cutout_audit.json"
FOOL_SHEET_PATH = FOOL_OUT_DIR / "2026-11-22_愚者v8暗黑塔罗_三候选与全卡同框自检.png"

LEGENDS_GEN_REPORT_PATH = LEGENDS_OUT_DIR / "v8_legends_gen_report.json"
LEGENDS_AUDIT_PATH = LEGENDS_OUT_DIR / "v8_cards_audit.json"
LEGENDS_SHEET_PATH = LEGENDS_OUT_DIR / "2026-11-22_传说4牌重绘与3张木刻校色前后对比.png"

# Production paths & backups
PROD_FOOL_WEBP = ROOT / "prototype" / "public" / "assets" / "player" / "fool_idle.webp"
BACKUP_V7_WEBP = FOOL_OUT_DIR / "fool_idle_v7_backup.webp"
BACKUP_V7_PNG = FOOL_OUT_DIR / "fool_idle_v7_backup.png"
BACKUP_V6_WEBP = ROOT / "美术母版" / "全美术补齐_v7_愚者融合" / "fool_idle_v6_backup.webp"

PROD_CARDS_DIR = ROOT / "prototype" / "public" / "assets" / "cards"
V5_MASTERS_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43"

# Strictly ONLY 2 restrained internal atmosphere reference images
REF_SWORD06 = V5_MASTERS_DIR / "v5_43_sword_06.png"
REF_CLAUDE = ROOT / "prototype" / "public" / "assets" / "chars" / "claude.png"

# Read-only comparison assets for contact sheets
GEMINI_CUTOUT = ROOT / "prototype" / "public" / "assets" / "chars_cutout" / "gemini.webp"
CLAUDE_CUTOUT = ROOT / "prototype" / "public" / "assets" / "chars_cutout" / "claude.webp"
BOSS_DEATH_WEBP = ROOT / "prototype" / "public" / "assets" / "enemies" / "act1_boss_death.webp"
ACT1_ARENA_WEBP = ROOT / "prototype" / "public" / "assets" / "arenas" / "act1_arena.webp"
SWORD06_PROD_WEBP = PROD_CARDS_DIR / "sword_06.webp"

# Vertex AI configuration
PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 1.65
PRECALL_BUFFER_USD = 0.09
BACKOFF_429_SCHEDULE = [30, 60, 90, 120, 120, 120]
RETRY_WAIT_OTHER_SEC = 8
MAX_QA_ATTEMPTS = 3
MAX_NON429_ERRORS = 3
INTER_CALL_PAUSE_SEC = 2.0

IMAGE_OUTPUT_COST_USD = 0.0672
INPUT_TOKEN_RATE_PER_M = 0.50
THOUGHTS_TOKEN_RATE_PER_M = 3.00
QA_INPUT_RATE_PER_M = 0.50
QA_OUTPUT_RATE_PER_M = 3.00

LEGEND_IDS = ["legend_chariot", "legend_emperor", "legend_death", "legend_tower"]
WOODCUT_IDS = ["sword_04", "cup_02", "wand_02"]

# ---------------------------------------------------------------------------
# Prompts: Moody Dark Gothic Semi-Realistic Painterly Tarot Illustration
# ---------------------------------------------------------------------------

FOOL_STYLE_LOCK = (
    "MOODY DARK GOTHIC SEMI-REALISTIC PAINTERLY TAROT ILLUSTRATION — '0 · THE FOOL' (MATURE OCCULT WANDERER):\n"
    "Full-body standing character portrait of an original MATURE young-adult / adult MALE occult tarot wanderer.\n\n"
    "PURE STYLE & MOOD TRANSFER FROM THE 2 ATTACHED INTERNAL REFERENCES ONLY:\n"
    "- Extract ONLY the vintage painterly dark-fantasy gouache/oil brushwork, delicate dusty antique starlight patina, "
    "and fine copperplate etching contours from the references, anchored in deep obsidian slate-teal (#070a0f / #151a1d), "
    "tarnished oxidized antique bronze-gold (#b89858), and aged ivory-parchment (#cfc3a9) highlights.\n"
    "- STRICT DO-NOT-COPY RULES: DO NOT copy the female gender, orange hair, white Victorian dress, or book from reference 2 (claude.png)! "
    "DO NOT copy the boat, oars, hooded figure, or dark night backgrounds from either reference! "
    "IGNORE both dark backgrounds completely — isolate the character cleanly on a 100% PURE FLAT SOLID #FFFFFF WHITE STUDIO BACKGROUND.\n\n"
    "HARD STYLE PROHIBITIONS (REJECT IF PRESENT):\n"
    "- STRICTLY NO big sparkling moe/gacha anime eyes, NO cel-shaded glossiness, NO heterochromia (both eyes MUST be identical muted color), "
    "NO bright royal-blue spiky anime bangs, NO saturated bright crimson-blue prince uniform, NO juvenile/shonen boy proportions, "
    "and NO heavy thick black Western comic-book marker outlines!\n\n"
    "CHARACTER DESIGN ('0 · THE FOOL'):\n"
    "- PROPORTIONS & FACE: Tall, dignified 7.5-to-8-head semi-realistic occult scholar-traveler proportions with refined gothic bone structure "
    "and calm, enigmatic expression. Natural anatomical eye size — softly shadowed MUTED ASH-SILVER GREY natural eyes (#98a3ab under subtle brow shadow, "
    "ZERO anime sparkle highlights). Tousled, slightly windswept MUTED ASH-CHARCOAL / DARK SLATE-BLACK layered hair (#1b2026 to #353c44).\n"
    "- ATTIRE & FULLER WIND-SWEPT SILHOUETTE (TARGET 30%-38% CANVAS OCCUPANCY — NOT SKINNY!):\n"
    "  * Matte obsidian-slate tailored high-collar occult trench coat (#151a1d) over dark charcoal waistcoat, leather cross-straps, "
    "and a worn leather astrolabe scroll pouch at his hip.\n"
    "  * Broad, heavy-draping MIDNIGHT CHARCOAL STAR-CHART TRAVELER CLOAK (#0f1417) billowing generously outward to the left in rich painterly folds "
    "to build an unmistakable, substantial heroic silhouette — embellished with TARNISHED OXIDIZED BRONZE-GOLD astral orbit & star-chart motifs (#b89858) "
    "and restrained dark burnt-burgundy / umber inner lining (#3b1c20, dusty matte antique tone — NEVER bright red).\n"
    "  * AGED IVORY-PARCHMENT (#cfc3a9 — shaded warm sepia-ivory, NEVER pure #FFFFFF!) multi-layered folded traveler cravat/scarf around neck, "
    "dark gloves, and scuffed matte black leather traveler boots.\n"
    "- 1/4-SCALE INSTANTLY READABLE TAROT ARTIFACTS:\n"
    "  1) A tall, sturdy TARNISHED OXIDIZED-BRONZE ARMILLARY ASTROLABE LANTERN STAFF (#b89858 metal, fine dark-sepia etched contours) crowned with "
    "cleanly closed interlocking circular astrolabe rings enclosing a soft MISTY PALE-TEAL STARLIGHT CORE (#6bc8bd), with clean #FFFFFF white space inside open ring gaps.\n"
    "  2) A single AGED IVORY-PARCHMENT TAROT WHITE ROSE (#d8ceba petals shaded with warm sepia-taupe and completely enclosed in fine continuous dark-sepia "
    "copperplate ink petal outlines so zero petal merges into white) held gracefully forward in the opposite hand.\n\n"
    "ORIENTATION & CUTOUT HYGIENE (MANDATORY):\n"
    "- FACING RIGHT: Head, gaze, and 3/4 stride oriented toward the RIGHT edge of the image.\n"
    "- 100% UNIFORM FLAT SOLID #FFFFFF PURE WHITE STUDIO BACKGROUND ONLY: ZERO cast floor shadow, ZERO dark smudge under boots, "
    "ZERO ground/cliff, ZERO detached floating stars/sparkles/petals/dust outside the body, ZERO card frame, ZERO text or Roman numerals.\n"
    "- FULL UNCLIPPED FIGURE: Keep >= 10% empty #FFFFFF white margin on ALL 4 sides (top, bottom, left, right — zero clipping of cloak, staff, rose, or boots)."
)

FOOL_CANDIDATES: list[dict] = [
    {
        "id": "cand1",
        "code": "fool_v8_cand1",
        "title": "v8_cand1 · 挺拔迈步三四分身·后曳宽斗篷·斜握星仪杖",
        "pose_brief": (
            "POSE 1 — UPRIGHT ARISTOCRATIC 3/4 STRIDE & BROAD TRAILING STAR-CHART CLOAK:\n"
            "- Poised, dignified 3/4 forward step FACING RIGHT (7.5-8 heads tall mature occult wanderer, bareheaded showing tousled ash-charcoal hair "
            "and calm shadowed ash-silver eyes).\n"
            "- High structured coat collar and wide, heavy-folded midnight star-chart cloak trailing generously backward-left in wind, "
            "revealing hints of dark umber-burgundy lining (#3b1c20), tarnished bronze star-orbit embroidery (#b89858), and the leather scroll pouch at his waist.\n"
            "- Rear/right gloved hand holds the slender oxidized-bronze armillary astrolabe staff diagonally slanted clear of his torso so the closed bronze rings "
            "and soft misty-teal star core (#6bc8bd) stand cleanly against pure #FFFFFF white.\n"
            "- Front/left gloved hand reaches gracefully forward-right at chest level holding the aged ivory-parchment white rose (#d8ceba)."
        ),
    },
    {
        "id": "cand2",
        "code": "fool_v8_cand2",
        "title": "v8_cand2 · 风吹半披兜帽神秘旅人·宽幅星图长斗篷·斜驻长杖",
        "pose_brief": (
            "POSE 2 — WIND-SWEPT HALF-HOODED MYSTERIOUS WANDERER & FULL BILLOWING STAR CLOAK:\n"
            "- Mysterious dark-gothic traveler striding forward toward the RIGHT edge with a loose midnight traveler's hood half-draped back/over the crown of his head "
            "— MUST keep his calm semi-realistic 3/4 face, shadowed ash-silver eyes, and tousled ash-charcoal hair strands clearly visible (NOT a faceless void!).\n"
            "- Wide, voluminous midnight star-chart long cloak billows dramatically outward and upward to the left in sweeping painterly folds, "
            "establishing a bold, broad 33%-38% silhouette adorned with tarnished bronze astrolabe arcs (#b89858) and muted aged-parchment cravat (#cfc3a9).\n"
            "- Grips the tarnished-bronze armillary astrolabe lantern staff planted/slanted firmly at an angle beside his stride with clear white gap around the circular rings, "
            "while his forward hand presents the dark-outlined aged ivory white rose (#d8ceba) calmly toward the right."
        ),
    },
    {
        "id": "cand3",
        "code": "fool_v8_cand3",
        "title": "v8_cand3 · 沉静贵族守夜观星者·高抬灯杖过肩·白玫瑰前伸",
        "pose_brief": (
            "POSE 3 — SERENE NOBLE NIGHT-WATCH STARGAZER & RAISED ARMILLARY LANTERN STAFF:\n"
            "- Composed, aristocratic 3/4 step FACING RIGHT (bareheaded mature wanderer with tousled dark slate-charcoal hair and tranquil shadowed ash-silver eyes).\n"
            "- Tailored obsidian-slate coat (#151a1d) with wide star-chart mantle cloak draping richly off both shoulders and flaring broadly to the left.\n"
            "- Holds the oxidized-bronze armillary astrolabe lantern staff RAISED slightly above shoulder height ahead/above his rear shoulder so the ornate closed circular bronze cage "
            "and misty-teal star core (#6bc8bd) shine as a high beacon cleanly isolated in pure white space (still keeping >=10% white headroom above the staff finial!).\n"
            "- Opposite gloved hand extends calmly forward-right presenting the fine-inked aged ivory white rose (#d8ceba) like a solemn tarot offering."
        ),
    },
]

LEGEND_STYLE_LOCK = (
    "MOODY DARK GOTHIC SEMI-REALISTIC PAINTERLY TAROT CARD ARTWORK (NATIVE 4:3 FULL-BLEED):\n"
    "STYLE & PALETTE TRANSFER FROM THE 2 ATTACHED INTERNAL REFERENCES ONLY:\n"
    "- Merge the vintage painterly gouache/oil dark-fantasy brushwork and dusty antique starlight of reference 2 (claude.png) "
    "with the deep #070a0f obsidian slate-teal shadows, tarnished oxidized antique bronze-gold (#b89858), muted aged ivory-parchment (#cfc3a9), "
    "and fine dark copperplate etching contours of reference 1 (sword_06.png).\n"
    "- STRICT DO-NOT-COPY RULES: DO NOT copy the orange-haired girl, female gender, white Victorian dress, or book from claude.png! "
    "DO NOT copy the boat, oar, or hooded rower from sword_06.png! Transfer ONLY brushwork, moody chiaroscuro lighting, and antique tarot color harmony.\n\n"
    "HARD COMPOSITION & HYGIENE MANDATES (ZERO EXCEPTIONS):\n"
    "- FULL EDGE-TO-EDGE BLEED ONLY: STRICTLY ZERO card borders, ZERO frames, ZERO thin gold corner Art Nouveau flourishes, "
    "ZERO Roman numerals, ZERO card title banners, ZERO text or watermarks!\n"
    "- NO glossy anime moe faces, NO bright cel-shading, NO cheerful sunny cartoon skies, NO distant miniature <20% landscape scenes!\n"
    "- DOMINANT CLOSE-UP / 3/4 FOREGROUND SUBJECT (>= 65% OF FRAME): Monumental dramatic framing that reads unmistakably even at small card scale, "
    "while keeping 10%-12% dark atmospheric headroom above the highest crown, canopy finial, banner tip, or shattered tower crown so nothing clips."
)

LEGEND_SPECS: list[dict] = [
    {
        "id": "legend_chariot",
        "title": "战车·正位 (The Chariot)",
        "scene_check": (
            "Low-angle dramatic close-up of armored charioteer under obsidian starry canopy gripping gold reins & spear, "
            "with large carved obsidian-black sphinx head & moon-silver sphinx head thrusting boldly in foreground; "
            "moody dark gothic painterly tarot, >=65% subject, 0 borders/corner flourishes, 0 text/numerals."
        ),
        "prompt": (
            "VII · THE CHARIOT — MONUMENTAL LOW-ANGLE FOREGROUND CLOSE-UP:\n"
            "- Beneath a dark obsidian-indigo starry velvet canopy embroidered with tarnished bronze stars (#b89858) (keep canopy crest 10%-12% inside top edge), "
            "a stern silver-and-charcoal-steel armored charioteer fills the upper-center frame in a dramatic low-angle 3/4 close-up, "
            "gripping taut tarnished-gold reins and an upright engraved iron-and-bronze lance firmly in dark gauntleted hands, calm shadowed semi-realistic face crowned by an iron star diadem.\n"
            "- Surging prominently out of swirling nocturnal mist across the left and right lower foreground (large monumental sculptural busts!): "
            "one carved OBSIDIAN-BLACK SPHINX HEAD on the left and one carved MOONLIT PALE-SILVER SPHINX HEAD on the right, breaking forward through subtle dusty starlight streaks.\n"
            "- Strictly NO distant castles, NO sunny meadows/rivers, NO gold corner flourishes, NO Roman numeral VII, NO text."
        ),
    },
    {
        "id": "legend_death",
        "title": "死神·正位 (Death)",
        "scene_check": (
            "Medium close-up of weathered obsidian-and-aged-silver full-plate White-Rose Knight in wind-torn dark cloak raising a black war-banner "
            "bearing a bright aged-ivory five-petaled rose, flanked tightly by the raised pale spectral warhorse head against obsidian sky with a narrow dark-gold/crimson dawn slit; "
            "ZERO distant crowd/priest/bishop, ZERO scattered petals, ZERO corner flourishes/text."
        ),
        "prompt": (
            "XIII · DEATH — INTIMATE MEDIUM CLOSE-UP KNIGHT & SPECTRAL STEED:\n"
            "- Tight, commanding medium close-up portrait (>=65% of frame): a solemn knight clad in weathered obsidian and tarnished-silver gothic plate armor "
            "(dark gothic closed visor helm or deeply shadowed austere helm visage — solemn gothic gravity, NOT a cartoon skull!) wrapped in a tattered wind-ravaged midnight cloak.\n"
            "- Both dark gauntleted hands grip the shaft of a hoisted BLACK WAR-BANNER emblazoned boldly with a luminous AGED-IVORY FIVE-PETALED SACRED WHITE ROSE (#cfc3a9 / #d8ceba), "
            "kept cleanly 10%-12% inside top edge without clipping the spear-tip finial.\n"
            "- Tightly beside the knight in the side foreground rises the noble, eerie head and arched neck of a PALE SPECTRAL WARHORSE in muted ghostly ivory-grey with dark iron bridle.\n"
            "- Background: ONLY deep #070a0f obsidian night sky slit low along one horizon edge by a narrow smoldering ribbon of tarnished gold and muted crimson dawn light.\n"
            "- STRICTLY FORBIDDEN: ZERO distant landscape, ZERO bishop/priest/king/child crowd, ZERO floating pink petals, ZERO corner filigree, ZERO text/numerals."
        ),
    },
    {
        "id": "legend_emperor",
        "title": "皇帝·正位 (The Emperor)",
        "scene_check": (
            "Imposing low-angle 3/4 close-up portrait of silver-haired/bearded Emperor in dark armor & muted crimson-gold royal cloak seated forward on "
            "carved obsidian-and-dark-ruby ram-head stone throne holding glowing tarnished-gold Ankh scepter & astrolabe orb; deep dramatic chiaroscuro, 0 corner flourishes/text."
        ),
        "prompt": (
            "IV · THE EMPEROR — IMPOSING LOW-ANGLE 3/4 CLOSE-UP THRONE PORTRAIT:\n"
            "- Brooding, commanding 3/4 close-up (>=65% frame) of an iron-willed mature sovereign with windswept silver-grey hair and trimmed silver beard, "
            "wearing dark etched charcoal-steel battle armor draped in heavy folds of deep MUTED GARNET-CRIMSON & TARNISHED ANTIQUE-GOLD royal mantle (#4d181c & #b89858).\n"
            "- Seated forward upon a monumental CARVED OBSIDIAN & DARK BLOOD-JASPER STONE THRONE whose fierce sculpted ram heads closely frame his shoulders and armrests.\n"
            "- Right gauntleted hand grips an upright faintly glowing tarnished-gold ANKH SCEPTER; left hand clasps an engraved antique-bronze celestial orb; "
            "cold shadowed semi-realistic gaze beneath an aged iron-and-bronze spiked crown (10%-12% dark smoky headroom above crown spikes!).\n"
            "- Intense baroque dark chiaroscuro backdrop — strictly NO sunny cartoon orange mountains, NO corner flourishes, NO Roman numeral IV, NO text."
        ),
    },
    {
        "id": "legend_tower",
        "title": "高塔·正位 (The Tower)",
        "scene_check": (
            "Steep dramatic close-up of colossal jagged obsidian stone fortress tower in foreground split open at upper battlements by pale-violet & antique-gold lightning, "
            "blasting tarnished gilt crown skyward with gold embers & black stone shards; ZERO falling little people, ZERO corner flourishes/text."
        ),
        "prompt": (
            "XVI · THE TOWER — STEEP CLAUSTROPHOBIC FOREGROUND CLOSE-UP CATASTROPHE:\n"
            "- Dramatic steep low-angle close-up filling the canvas (>=65% subject): a colossal jagged ANCIENT OBSIDIAN-STONE FORTRESS TOWER looms right in the foreground, "
            "its carved gothic masonry and upper battlements violently split open by a single blinding PALE-VIOLET & ANTIQUE-GOLD CELESTIAL LIGHTNING BOLT tearing down from stormy #070a0f clouds.\n"
            "- Blasted cleanly off the shattered parapet (and kept 10%-12% inside top headroom!), a heavy TARNISHED-GILT IRON CROWN tumbles violently through dark smoke, "
            "surrounded by showering tarnished-gold fire embers, ash streaks, and heavy fractured black obsidian stone blocks.\n"
            "- STRICTLY FORBIDDEN: ZERO falling people, ZERO tiny silhouettes or chibi figures tumbling down, ZERO glossy cartoon purple sky, ZERO corner filigree, ZERO text/numerals."
        ),
    },
]


class RateLimitPauseError(RuntimeError):
    """Raised when consecutive 429 responses exceed the backoff schedule."""


def is_429_error(exc: Exception) -> bool:
    s = f"{type(exc).__name__}: {exc}"
    return ("429" in s) or ("RESOURCE_EXHAUSTED" in s)


def extract_final_image_bytes(resp) -> bytes:
    import base64

    candidates = getattr(resp, "candidates", None) or []
    if not candidates:
        raise RuntimeError("Empty candidates in response")
    parts = getattr(candidates[0].content, "parts", None) or []
    chosen = None
    for p in parts:
        if getattr(p, "thought", False):
            continue
        inline = getattr(p, "inline_data", None)
        if inline and getattr(inline, "data", None):
            chosen = inline.data
    if chosen is None:
        raise RuntimeError("No non-thought inline image found in response")
    if isinstance(chosen, (bytes, bytearray)):
        return bytes(chosen)
    if isinstance(chosen, str):
        return base64.b64decode(chosen)
    raise TypeError(f"Unsupported inline_data type: {type(chosen)}")


def calc_gen_cost_usd(usage) -> float:
    p_tok = getattr(usage, "prompt_token_count", 0) or 0
    t_tok = getattr(usage, "thoughts_token_count", 0) or 0
    return round(
        (p_tok / 1_000_000) * INPUT_TOKEN_RATE_PER_M
        + (t_tok / 1_000_000) * THOUGHTS_TOKEN_RATE_PER_M
        + IMAGE_OUTPUT_COST_USD,
        6,
    )


def calc_qa_cost_usd(usage) -> float:
    p_tok = getattr(usage, "prompt_token_count", 0) or 0
    c_tok = getattr(usage, "candidates_token_count", 0) or 0
    t_tok = getattr(usage, "thoughts_token_count", 0) or 0
    return round(
        (p_tok / 1_000_000) * QA_INPUT_RATE_PER_M
        + ((c_tok + t_tok) / 1_000_000) * QA_OUTPUT_RATE_PER_M,
        6,
    )


def call_with_429_backoff(fn, label: str, on_429):
    consec_429 = 0
    while True:
        try:
            return fn()
        except Exception as exc:
            if not is_429_error(exc):
                raise
            on_429(exc)
            if consec_429 >= len(BACKOFF_429_SCHEDULE):
                raise RateLimitPauseError(
                    f"{label}: >{len(BACKOFF_429_SCHEDULE)} consecutive 429 responses; pausing cleanly."
                ) from exc
            wait_s = BACKOFF_429_SCHEDULE[consec_429]
            consec_429 += 1
            print(f"  -> 429 #{consec_429} on {label}, sleeping {wait_s}s...", flush=True)
            time.sleep(wait_s)


# ---------------------------------------------------------------------------
# Phase 1: Backup
# ---------------------------------------------------------------------------

def ensure_dirs() -> None:
    for d in (
        FOOL_OUT_DIR,
        FOOL_RAW_DIR,
        FOOL_PRECLEAN_DIR,
        FOOL_REJECTED_DIR,
        FOOL_CUTOUT_PNG_DIR,
        FOOL_CUTOUT_WEBP_DIR,
        LEGENDS_OUT_DIR,
        LEGENDS_BACKUP_DIR,
        LEGENDS_RAW_DIR,
        LEGENDS_REJECTED_DIR,
        LEGENDS_MASTERS_DIR,
        LEGENDS_WEBP_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)


def run_backup() -> None:
    ensure_dirs()
    from PIL import Image  # type: ignore

    # Backup Fool v7
    if not BACKUP_V7_WEBP.is_file():
        if not PROD_FOOL_WEBP.is_file():
            raise FileNotFoundError(f"Missing production fool_idle.webp: {PROD_FOOL_WEBP}")
        shutil.copy2(PROD_FOOL_WEBP, BACKUP_V7_WEBP)
        print(f"[BACKUP] fool_idle v7 -> {BACKUP_V7_WEBP}", flush=True)
    else:
        print(f"[BACKUP] Preserved fool v7 backup -> {BACKUP_V7_WEBP}", flush=True)

    if not BACKUP_V7_PNG.is_file():
        with Image.open(BACKUP_V7_WEBP) as im:
            im.convert("RGBA").save(BACKUP_V7_PNG, format="PNG")
        print(f"[BACKUP] fool_idle v7 PNG -> {BACKUP_V7_PNG}", flush=True)

    # Backup 7 production cards
    for cid in LEGEND_IDS + WOODCUT_IDS:
        src = PROD_CARDS_DIR / f"{cid}.webp"
        if not src.is_file():
            raise FileNotFoundError(f"Missing production card: {src}")
        dst_w = LEGENDS_BACKUP_DIR / f"{cid}.webp"
        dst_p = LEGENDS_BACKUP_DIR / f"{cid}.png"
        if not dst_w.is_file():
            shutil.copy2(src, dst_w)
            print(f"[BACKUP] {cid}.webp -> {dst_w}", flush=True)
        if not dst_p.is_file():
            with Image.open(dst_w) as im:
                im.convert("RGB").save(dst_p, format="PNG")


# ---------------------------------------------------------------------------
# Phase 2: Sequential Vertex AI Generation + QA
# ---------------------------------------------------------------------------

def load_budget_ledger() -> dict:
    if BUDGET_LEDGER_PATH.is_file():
        try:
            d = json.loads(BUDGET_LEDGER_PATH.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {
        "budget_cap_usd": BUDGET_CAP_USD,
        "precall_buffer_usd": PRECALL_BUFFER_USD,
        "total_gen_calls": 0,
        "total_qa_calls": 0,
        "total_429_events": 0,
        "total_retries_qa": 0,
        "total_gen_cost_usd": 0.0,
        "total_qa_cost_usd": 0.0,
        "spent_usd": 0.0,
        "fool_gen_cost_usd": 0.0,
        "fool_qa_cost_usd": 0.0,
        "legends_gen_cost_usd": 0.0,
        "legends_qa_cost_usd": 0.0,
    }


def save_budget_ledger(ledger: dict) -> None:
    ledger["spent_usd"] = round(float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"]), 6)
    ledger["remaining_budget_usd"] = round(max(0.0, BUDGET_CAP_USD - ledger["spent_usd"]), 6)
    ledger["updated_at"] = datetime.now(timezone.utc).isoformat()
    BUDGET_LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json_records(path: Path) -> dict[str, dict]:
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("results"), list):
                return {r["id"]: r for r in data["results"] if isinstance(r, dict) and "id" in r}
        except Exception:
            pass
    return {}


def save_task_report(path: Path, specs: list[dict], records_by_id: dict[str, dict], ledger: dict, kind: str, stopped_reason: str = "") -> None:
    ordered = [records_by_id[s["id"]] for s in specs if s["id"] in records_by_id]
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "kind": kind,
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "concurrency": 1,
        "style_refs": [REF_SWORD06.name, REF_CLAUDE.name],
        "global_budget_cap_usd": BUDGET_CAP_USD,
        "global_spent_usd": ledger["spent_usd"],
        "global_remaining_usd": round(max(0.0, BUDGET_CAP_USD - ledger["spent_usd"]), 6),
        "task_gen_cost_usd": round(sum(float(r.get("gen_cost_usd", 0.0)) for r in ordered), 6),
        "task_qa_cost_usd": round(sum(float(r.get("qa_cost_usd", 0.0)) for r in ordered), 6),
        "task_total_cost_usd": round(sum(float(r.get("total_cost_usd", 0.0)) for r in ordered), 6),
        "stopped_reason": stopped_reason,
        "total_target": len(specs),
        "generated": sum(1 for r in ordered if r.get("status") == "generated"),
        "results": ordered,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def check_refs() -> list[Path]:
    refs = [REF_SWORD06, REF_CLAUDE]
    for rp in refs:
        if not rp.is_file():
            raise FileNotFoundError(f"Required internal reference image missing: {rp}")
    return refs


def build_fool_prompt(spec: dict, attempt: int, last_reason: str = "") -> str:
    esc = ""
    if attempt > 1:
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL: Background MUST be 100% PURE FLAT SOLID #FFFFFF WHITE ONLY (ZERO dark sky, ZERO floor shadow, ZERO floating stars/dust).\n"
            "- CRITICAL: Character MUST be a mature semi-realistic gothic male wanderer (7.5-8 heads tall, shadowed uniform ash-silver natural eyes, "
            "NO big anime gacha eyes, NO bright blue anime bangs, NO heterochromia, NO female features, NO thick comic marker outlines).\n"
            "- CRITICAL: Broad wind-swept star-chart cloak billowing outward for substantial silhouette; keep >=10% empty #FFFFFF white margin on ALL 4 edges and face clearly RIGHT.\n"
        )
    return f"{FOOL_STYLE_LOCK}{esc}\n\n{spec['pose_brief']}"


def build_legend_prompt(spec: dict, attempt: int, last_reason: str = "") -> str:
    esc = ""
    if attempt > 1:
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL: FULL-BLEED ARTWORK WITH ZERO BORDERS AND ZERO CORNER GOLD FILIGREE! ZERO ROMAN NUMERALS AND ZERO TEXT!\n"
            "- CRITICAL: MOODY DARK GOTHIC SEMI-REALISTIC PAINTERLY TAROT ILLUSTRATION (NO glossy anime cel-shading, NO bright cartoon mountains/sunsets).\n"
            "- CRITICAL: DOMINANT CLOSE-UP FOREGROUND SUBJECT (>=65% of 4:3 frame) with 10%-12% clean dark headroom at top (NO tiny <20% figures, NO clipping crown/banner/tower top!).\n"
        )
    return f"{LEGEND_STYLE_LOCK}{esc}\n\nCARD BRIEF ({spec['id']} — {spec['title']}):\n{spec['prompt']}"


def run_fool_qa(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qa_prompt = (
        f"Strictly inspect this 1:1 sprite candidate '{spec['code']}' ({spec['title']}) for Protagonist '0 · The Fool' "
        "(Moody Dark Gothic Semi-Realistic Painterly Tarot Illustration).\n"
        f"Pose brief:\n{spec['pose_brief']}\n\n"
        "Return JSON ONLY with exact keys:\n"
        '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_ground": bool, '
        '"has_floating_detached_particles": bool, "full_body_unclipped": bool, '
        '"facing_right": bool, "is_dark_gothic_painterly_male_not_anime": bool, '
        '"has_uniform_shadowed_silver_eyes_no_heterochromia": bool, '
        '"has_armillary_staff_and_ivory_rose_closed_contour": bool, '
        '"has_extra_limbs_or_deformed_hands": bool, "passed": bool, "reason": str}\n\n'
        "Strict rules for passed=true:\n"
        "- is_pure_solid_white_bg: true ONLY if background outside character is 100% uniform flat solid #FFFFFF white (NO dark sky, NO frame).\n"
        "- has_floor_shadow_or_ground: false ONLY if ZERO cast shadow, ZERO dark smudge under boots, ZERO ground line.\n"
        "- has_floating_detached_particles: false ONLY if ZERO detached stars, sparks, petals, or wisps floating outside the silhouette.\n"
        "- full_body_unclipped: true ONLY if head/hood, cloak tails, armillary staff, rose, and both boots are 100% inside with white margin on all 4 sides.\n"
        "- facing_right: true ONLY if head, gaze, and body stride toward the RIGHT edge.\n"
        "- is_dark_gothic_painterly_male_not_anime: true ONLY if mature semi-realistic gothic painterly male wanderer (~7.5-8 heads tall, ash-charcoal/dark hair, matte dark coat & broad star-chart cloak) — REJECT (false) if big bright sparkling gacha/moe anime eyes, bright blue spiky anime hair, cel-shaded boyish look, female traits, OR thick heavy comic marker outlines!\n"
        "- has_uniform_shadowed_silver_eyes_no_heterochromia: true ONLY if eyes look natural/muted/shadowed grey-silver and symmetric (NO heterochromia, NO neon glow).\n"
        "- has_armillary_staff_and_ivory_rose_closed_contour: true ONLY if antique-bronze armillary astrolabe staff with intact circular rings & soft teal core AND dark-outlined pale ivory rose are clearly visible and cleanly separated from white background.\n"
        "- has_extra_limbs_or_deformed_hands: false ONLY if normal two arms/legs/hands with proper anatomy."
    )
    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=[types_mod.Part.from_bytes(data=img_bytes, mime_type="image/png"), qa_prompt],
            config=types_mod.GenerateContentConfig(response_mime_type="application/json"),
        ),
        label=f"{spec['code']} QA",
        on_429=on_429,
    )
    usage = getattr(resp, "usage_metadata", None)
    qa_usage = {
        "prompt_tokens": getattr(usage, "prompt_token_count", 0) or 0,
        "candidates_tokens": getattr(usage, "candidates_token_count", 0) or 0,
        "thoughts_tokens": getattr(usage, "thoughts_token_count", 0) or 0,
        "cost_usd": calc_qa_cost_usd(usage),
    }
    raw_txt = (resp.text or "{}").strip()
    try:
        m = re.search(r"\{.*\}", raw_txt, re.S)
        parsed = json.loads(m.group(0) if m else raw_txt)
    except Exception:
        parsed = {"passed": False, "reason": f"Invalid QA JSON: {raw_txt[:160]}"}

    strict_pass = (
        bool(parsed.get("passed"))
        and bool(parsed.get("is_pure_solid_white_bg"))
        and (not bool(parsed.get("has_floor_shadow_or_ground")))
        and (not bool(parsed.get("has_floating_detached_particles")))
        and bool(parsed.get("full_body_unclipped"))
        and bool(parsed.get("facing_right"))
        and bool(parsed.get("is_dark_gothic_painterly_male_not_anime"))
        and bool(parsed.get("has_uniform_shadowed_silver_eyes_no_heterochromia"))
        and bool(parsed.get("has_armillary_staff_and_ivory_rose_closed_contour"))
        and (not bool(parsed.get("has_extra_limbs_or_deformed_hands")))
    )
    parsed["passed"] = strict_pass
    return parsed, qa_usage


def run_legend_qa(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qa_prompt = (
        f"Strictly inspect this 4:3 tarot card illustration '{spec['id']}' ({spec['title']}).\n"
        f"Required scene & framing:\n{spec['scene_check']}\n\n"
        "Return JSON ONLY with exact keys:\n"
        '{"is_dark_gothic_painterly_not_anime": bool, "has_border_or_corner_filigree": bool, '
        '"has_text_or_roman_numeral": bool, "is_dominant_closeup_not_distant_tiny": bool, '
        '"top_headroom_unclipped": bool, "matches_scene_no_extra_crowd_or_limbs": bool, '
        '"passed": bool, "reason": str}\n\n'
        "Strict rules for passed=true:\n"
        "- is_dark_gothic_painterly_not_anime: true ONLY if moody dark gothic semi-realistic painterly tarot illustration (deep obsidian & tarnished bronze chiaroscuro — REJECT bright glossy anime/cartoon look or sepia paper print).\n"
        "- has_border_or_corner_filigree: false ONLY if ZERO card border, ZERO frame, AND ZERO gold Art Nouveau corner flourishes in any corner.\n"
        "- has_text_or_roman_numeral: false ONLY if ZERO Roman numerals (VII, IV, XIII, XVI), ZERO letters, ZERO title banners.\n"
        "- is_dominant_closeup_not_distant_tiny: true ONLY if primary subject occupies >=60-65% of the frame in strong close-up/foreground (REJECT distant miniature <20% landscape scenes!).\n"
        "- top_headroom_unclipped: true ONLY if canopy crest, banner finial, emperor crown, or flying tower crown sits intact inside top margin without clipping.\n"
        "- matches_scene_no_extra_crowd_or_limbs: true ONLY if exact scene requirements hold (no priests/crowd in Death, no falling little people in Tower, no deformed hands/extra arms)."
    )
    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=[types_mod.Part.from_bytes(data=img_bytes, mime_type="image/png"), qa_prompt],
            config=types_mod.GenerateContentConfig(response_mime_type="application/json"),
        ),
        label=f"{spec['id']} QA",
        on_429=on_429,
    )
    usage = getattr(resp, "usage_metadata", None)
    qa_usage = {
        "prompt_tokens": getattr(usage, "prompt_token_count", 0) or 0,
        "candidates_tokens": getattr(usage, "candidates_token_count", 0) or 0,
        "thoughts_tokens": getattr(usage, "thoughts_token_count", 0) or 0,
        "cost_usd": calc_qa_cost_usd(usage),
    }
    raw_txt = (resp.text or "{}").strip()
    try:
        m = re.search(r"\{.*\}", raw_txt, re.S)
        parsed = json.loads(m.group(0) if m else raw_txt)
    except Exception:
        parsed = {"passed": False, "reason": f"Invalid QA JSON: {raw_txt[:160]}"}

    strict_pass = (
        bool(parsed.get("passed"))
        and bool(parsed.get("is_dark_gothic_painterly_not_anime"))
        and (not bool(parsed.get("has_border_or_corner_filigree")))
        and (not bool(parsed.get("has_text_or_roman_numeral")))
        and bool(parsed.get("is_dominant_closeup_not_distant_tiny"))
        and bool(parsed.get("top_headroom_unclipped"))
        and bool(parsed.get("matches_scene_no_extra_crowd_or_limbs"))
    )
    parsed["passed"] = strict_pass
    return parsed, qa_usage


def run_gen_group(
    *,
    client,
    types_mod,
    refs: list[Path],
    specs: list[dict],
    raw_dir: Path,
    rejected_dir: Path,
    report_path: Path,
    ledger: dict,
    kind: str,
    aspect_ratio: str,
    force: bool,
) -> tuple[bool, bool]:
    records_by_id = load_json_records(report_path)
    budget_stopped = False
    rate_limited_paused = False
    ref_bytes = [(rp.name, rp.read_bytes()) for rp in refs]

    for idx, spec in enumerate(specs):
        iid = spec["id"]
        fname = f"{spec.get('code', iid)}.png"
        out_path = raw_dir / fname
        prev_rec = records_by_id.get(iid)

        if not force and out_path.is_file() and out_path.stat().st_size > 10_000:
            print(f"[{kind} {idx+1}/{len(specs)}] SKIP existing {fname}", flush=True)
            continue

        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        item_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (force and prev_rec) else 0.0
        item_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (force and prev_rec) else 0.0
        final_rec: dict | None = None
        last_reason = ""

        def on_429_event(exc: Exception) -> None:
            nonlocal retries_429
            retries_429 += 1
            ledger["total_429_events"] = int(ledger.get("total_429_events", 0)) + 1
            errors.append(f"429: {str(exc)[:180]}")

        qa_attempt = 0
        while qa_attempt < MAX_QA_ATTEMPTS:
            spent = float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"])
            if spent + PRECALL_BUFFER_USD > BUDGET_CAP_USD:
                print(
                    f"[BUDGET STOP] global spent=${spent:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}",
                    flush=True,
                )
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt = (
                build_fool_prompt(spec, attempt_num, last_reason)
                if kind == "fool"
                else build_legend_prompt(spec, attempt_num, last_reason)
            )
            print(
                f"[{kind} {idx+1}/{len(specs)}] {fname} attempt {attempt_num}/{MAX_QA_ATTEMPTS} "
                f"refs={[n for n, _ in ref_bytes]} spent=${spent:.4f}",
                flush=True,
            )

            try:
                content_parts = [
                    types_mod.Part.from_bytes(data=b, mime_type="image/png")
                    for _, b in ref_bytes
                ] + [prompt_txt]

                def do_gen():
                    ledger["total_gen_calls"] = int(ledger.get("total_gen_calls", 0)) + 1
                    return client.models.generate_content(
                        model=GEN_MODEL,
                        contents=content_parts,
                        config=types_mod.GenerateContentConfig(
                            response_modalities=["IMAGE"],
                            image_config=types_mod.ImageConfig(
                                aspect_ratio=aspect_ratio,
                                image_size="1K",
                                output_mime_type="image/png",
                            ),
                        ),
                    )

                resp = call_with_429_backoff(do_gen, label=f"{fname} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage_meta = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage_meta)
                item_gen_cost += att_gen_cost
                ledger["total_gen_cost_usd"] = float(ledger["total_gen_cost_usd"]) + att_gen_cost
                if kind == "fool":
                    ledger["fool_gen_cost_usd"] = float(ledger.get("fool_gen_cost_usd", 0.0)) + att_gen_cost
                else:
                    ledger["legends_gen_cost_usd"] = float(ledger.get("legends_gen_cost_usd", 0.0)) + att_gen_cost

                qa_attempt += 1
                ledger["total_qa_calls"] = int(ledger.get("total_qa_calls", 0)) + 1
                if kind == "fool":
                    qa, qa_usage = run_fool_qa(client, types_mod, img_bytes, spec, on_429=on_429_event)
                else:
                    qa, qa_usage = run_legend_qa(client, types_mod, img_bytes, spec, on_429=on_429_event)

                item_qa_cost += qa_usage["cost_usd"]
                ledger["total_qa_cost_usd"] = float(ledger["total_qa_cost_usd"]) + qa_usage["cost_usd"]
                if kind == "fool":
                    ledger["fool_qa_cost_usd"] = float(ledger.get("fool_qa_cost_usd", 0.0)) + qa_usage["cost_usd"]
                else:
                    ledger["legends_qa_cost_usd"] = float(ledger.get("legends_qa_cost_usd", 0.0)) + qa_usage["cost_usd"]
                save_budget_ledger(ledger)

                passed = bool(qa.get("passed"))
                last_reason = str(qa.get("reason", ""))[:220]
                attempt_logs.append({
                    "attempt": qa_attempt,
                    "refs": [n for n, _ in ref_bytes],
                    "bytes": len(img_bytes),
                    "gen_usage": {
                        "prompt_tokens": getattr(usage_meta, "prompt_token_count", 0) or 0,
                        "thoughts_tokens": getattr(usage_meta, "thoughts_token_count", 0) or 0,
                        "cost_usd": att_gen_cost,
                    },
                    "qa_usage": qa_usage,
                    "qa": qa,
                })
                print(
                    f"  -> Gen OK ({len(img_bytes)} B, gen=${att_gen_cost:.4f}, qa=${qa_usage['cost_usd']:.4f}, "
                    f"global=${ledger['spent_usd']:.4f}), QA pass={passed}: {last_reason}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "id": iid,
                        "code": spec.get("code", iid),
                        "title": spec["title"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": qa_attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "failed_attempts": non429_errors,
                        "gen_cost_usd": round(item_gen_cost, 6),
                        "qa_cost_usd": round(item_qa_cost, 6),
                        "total_cost_usd": round(item_gen_cost + item_qa_cost, 6),
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break

                rejected_attempts += 1
                ledger["total_retries_qa"] = int(ledger.get("total_retries_qa", 0)) + 1
                rej_path = rejected_dir / f"{spec.get('code', iid)}_rej_attempt{qa_attempt}.png"
                rej_path.write_bytes(img_bytes)
                save_budget_ledger(ledger)
                if qa_attempt < MAX_QA_ATTEMPTS:
                    time.sleep(1.5)

            except RateLimitPauseError as rle:
                print(f"  -> [RATE LIMIT PAUSE] {rle}", flush=True)
                rate_limited_paused = True
                errors.append(str(rle))
                break
            except Exception as exc:
                err_str = f"{type(exc).__name__}: {exc}"
                errors.append(err_str[:400])
                non429_errors += 1
                print(f"  -> Non-429 ERR ({non429_errors}/{MAX_NON429_ERRORS}): {err_str[:220]}", flush=True)
                if non429_errors >= MAX_NON429_ERRORS:
                    break
                time.sleep(RETRY_WAIT_OTHER_SEC)

        if budget_stopped or rate_limited_paused:
            records_by_id[iid] = {
                "id": iid,
                "code": spec.get("code", iid),
                "title": spec["title"],
                "status": "budget_stopped" if budget_stopped else "rate_limited_paused",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(item_gen_cost, 6),
                "qa_cost_usd": round(item_qa_cost, 6),
                "total_cost_usd": round(item_gen_cost + item_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }
            save_budget_ledger(ledger)
            save_task_report(
                report_path, specs, records_by_id, ledger, kind,
                stopped_reason="budget_cap" if budget_stopped else "rate_limit_429",
            )
            return budget_stopped, rate_limited_paused

        if final_rec is None:
            final_rec = {
                "id": iid,
                "code": spec.get("code", iid),
                "title": spec["title"],
                "status": "qa_failed" if len(attempt_logs) > 0 else "error_failed",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(item_gen_cost, 6),
                "qa_cost_usd": round(item_qa_cost, 6),
                "total_cost_usd": round(item_gen_cost + item_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        records_by_id[iid] = final_rec
        save_budget_ledger(ledger)
        save_task_report(report_path, specs, records_by_id, ledger, kind)
        if idx < len(specs) - 1:
            time.sleep(INTER_CALL_PAUSE_SEC)

    return False, False


def run_gen(args) -> int:
    for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(_k, None)

    from google import genai  # type: ignore
    from google.genai import types  # type: ignore

    ensure_dirs()
    refs = check_refs()
    ledger = load_budget_ledger()
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None

    print(
        f"=== v8 Dark Gothic Tarot Generator | concurrency=1 | global spent=${ledger['spent_usd']:.4f} / ${BUDGET_CAP_USD:.2f} ===",
        flush=True,
    )

    if args.target in ("fool", "all"):
        fool_specs = [s for s in FOOL_CANDIDATES if (sel_ids is None or s["id"] in sel_ids)]
        if fool_specs:
            b_stop, r_pause = run_gen_group(
                client=client,
                types_mod=types,
                refs=refs,
                specs=fool_specs,
                raw_dir=FOOL_RAW_DIR,
                rejected_dir=FOOL_REJECTED_DIR,
                report_path=FOOL_GEN_REPORT_PATH,
                ledger=ledger,
                kind="fool",
                aspect_ratio="1:1",
                force=args.force,
            )
            if b_stop or r_pause:
                return 2 if r_pause else 1

    if args.target in ("legends", "all"):
        leg_specs = [s for s in LEGEND_SPECS if (sel_ids is None or s["id"] in sel_ids)]
        if leg_specs:
            b_stop, r_pause = run_gen_group(
                client=client,
                types_mod=types,
                refs=refs,
                specs=leg_specs,
                raw_dir=LEGENDS_RAW_DIR,
                rejected_dir=LEGENDS_REJECTED_DIR,
                report_path=LEGENDS_GEN_REPORT_PATH,
                ledger=ledger,
                kind="legends",
                aspect_ratio="4:3",
                force=args.force,
            )
            if b_stop or r_pause:
                return 2 if r_pause else 1

    print(
        f"[FINISH GEN] global_spent=${ledger['spent_usd']:.4f} gen_calls={ledger['total_gen_calls']} "
        f"qa_calls={ledger['total_qa_calls']} 429s={ledger['total_429_events']}",
        flush=True,
    )
    return 0


# ---------------------------------------------------------------------------
# Phase 3: Post-Processing (Fool Cutout, Legend Fit, Woodcut Dark Grading)
# ---------------------------------------------------------------------------

def _load_cjk_font(size: int):
    from PIL import ImageFont  # type: ignore

    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def preclean_enclosed_cyan_halo(src_path: Path, dst_path: Path) -> int:
    """
    Clear faint pale-cyan/teal ambient glow trapped inside pierced armillary rings
    so process_white_bg_cutout punches clean open transparent ring gaps.
    """
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    im = Image.open(src_path).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8).copy()
    h, w, _ = arr.shape
    cmin = arr.min(axis=2)
    cmax = arr.max(axis=2)
    white = (cmin > 238) & ((cmax - cmin) < 18)

    ext = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for y in range(h):
        for x in (0, w - 1):
            if white[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    for x in range(w):
        for y in (0, h - 1):
            if white[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not ext[ny, nx] and white[ny, nx]:
                ext[ny, nx] = True
                q.append((ny, nx))

    holes = white & (~ext)
    vis = np.zeros((h, w), dtype=bool)
    big_holes = np.zeros((h, w), dtype=bool)
    for y0, x0 in zip(*np.where(holes)):
        if vis[y0, x0]:
            continue
        cq: deque[tuple[int, int]] = deque([(y0, x0)])
        vis[y0, x0] = True
        pts: list[tuple[int, int]] = [(y0, x0)]
        while cq:
            cy, cx = cq.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and holes[ny, nx]:
                    vis[ny, nx] = True
                    cq.append((ny, nx))
                    pts.append((ny, nx))
        if len(pts) >= 140:
            for py, px in pts:
                big_holes[py, px] = True

    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    pale_cyan = (r > 180) & (g > 216) & (b > 220) & ((np.minimum(g, b) - r) >= 4)

    vis2 = big_holes.copy()
    q2: deque[tuple[int, int]] = deque(zip(*np.where(big_holes)))
    cleared = 0
    while q2:
        cy, cx = q2.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not vis2[ny, nx] and pale_cyan[ny, nx]:
                vis2[ny, nx] = True
                q2.append((ny, nx))
                arr[ny, nx] = (255, 255, 255)
                cleared += 1

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr, mode="RGB").save(dst_path, format="PNG")
    return cleared


def audit_rgba_webp(aid: str, subgroup: str, webp_path: Path) -> dict:
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    with Image.open(webp_path) as chk:
        chk_rgba = chk.convert("RGBA")
        w_arr = np.asarray(chk_rgba)
        w_alpha = w_arr[:, :, 3]
        corners = [int(w_alpha[0, 0]), int(w_alpha[0, -1]), int(w_alpha[-1, 0]), int(w_alpha[-1, -1])]
        occupancy = float((w_alpha > 16).mean())
        semitrans = (w_alpha > 16) & (w_alpha < 215)
        edge_luma = (
            float((0.299 * w_arr[:, :, 0] + 0.587 * w_arr[:, :, 1] + 0.114 * w_arr[:, :, 2])[semitrans].mean())
            if semitrans.any()
            else 0.0
        )
        white_edge_ratio = (
            float(((w_arr[:, :, 0] > 210) & (w_arr[:, :, 1] > 210) & (w_arr[:, :, 2] > 210) & semitrans).sum())
            / max(1, int(semitrans.sum()))
        )

    return {
        "id": aid,
        "subgroup": subgroup,
        "size": list(chk_rgba.size),
        "mode": "RGBA",
        "bytes": webp_path.stat().st_size,
        "corners_alpha": corners,
        "occupancy": round(occupancy, 4),
        "occupancy_pct": round(occupancy * 100.0, 2),
        "edge_mean_luma": round(edge_luma, 2),
        "white_edge_ratio": round(white_edge_ratio, 4),
        "webp_path": str(webp_path),
    }


def make_silhouette_thumb(rgba_im, size: tuple[int, int]):
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    thumb = rgba_im.resize(size, Image.Resampling.LANCZOS)
    arr = np.asarray(thumb)
    a = arr[:, :, 3]
    sil = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    sil[:, :, 0] = 207
    sil[:, :, 1] = 195
    sil[:, :, 2] = 169
    sil[:, :, 3] = a
    return Image.fromarray(sil, mode="RGBA")


def compose_fool_sheet(records_by_id: dict[str, dict], best_cid: str) -> Path:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps  # type: ignore

    arena_dark = (20, 25, 24)  # #141918
    sheet_bg = (10, 13, 14)    # #0a0d0e
    w, h = 2460, 1540
    sheet = Image.new("RGBA", (w, h), sheet_bg + (255,))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(28)
    f_sec = _load_cjk_font(18)
    f_lbl = _load_cjk_font(14)
    f_sm = _load_cjk_font(12)

    draw.text(
        (36, 20),
        "《AI 塔罗尖塔》v8 暗黑哥特半写实主角「0 · 愚者」三候选与全卡同框验收总览",
        fill=(207, 195, 169, 255),
        font=f_title,
    )
    draw.text(
        (36, 58),
        "v6 美漫版 vs v7 二游版 vs v8 暗黑哥特半写实 3 候选 | #141918 暗底去白边 | 1/4 缩略与剪影 | 战局 & claude/gemini/act1_boss_death/sword_06 同框对比",
        fill=(166, 178, 174, 255),
        font=f_sec,
    )

    cols = [
        ("v6_backup", "v6 Cand2 美漫旧版", BACKUP_V6_WEBP),
        ("v7_backup", "v7 Cand1 二游旧版", BACKUP_V7_WEBP),
        ("cand1", "v8_cand1 · 挺拔宽披斜杖", FOOL_CUTOUT_WEBP_DIR / "fool_v8_cand1.webp"),
        ("cand2", "v8_cand2 · 半披兜帽满披风", FOOL_CUTOUT_WEBP_DIR / "fool_v8_cand2.webp"),
        ("cand3", "v8_cand3 · 高举星仪观星步", FOOL_CUTOUT_WEBP_DIR / "fool_v8_cand3.webp"),
    ]

    # ROW 1: 5 columns on #141918
    y_r1 = 100
    draw.text((36, y_r1), "一、1:1 透明去底对比（#141918 实机暗底 · 检验摆脱二次元赛璐璐/美漫粗线、占空比 30%-38% 与零白边）", fill=(184, 152, 88, 255), font=f_sec)
    y_cards1 = y_r1 + 32
    cw, ch = 456, 466
    gap = 27

    for i, (cid, title, wp) in enumerate(cols):
        cx = 36 + i * (cw + gap)
        is_best = cid == best_cid
        outline_col = (107, 200, 189, 240) if is_best else ((140, 120, 82, 180) if cid.startswith("cand") else (96, 86, 80, 150))
        draw.rectangle([cx, y_cards1, cx + cw, y_cards1 + ch], fill=arena_dark + (255,), outline=outline_col, width=3 if is_best else 1)
        badge = f" ★ 选定: {title}" if is_best else f" {title}"
        draw.text((cx + 12, y_cards1 + 10), badge, fill=(138, 232, 218, 255) if is_best else (216, 206, 186, 255), font=f_lbl)
        if wp.is_file():
            with Image.open(wp) as im:
                sp = im.convert("RGBA").resize((392, 392), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sp, (cx + (cw - 392) // 2, y_cards1 + 40))
        rec = records_by_id.get(cid)
        if rec:
            status_col = (140, 224, 168, 255) if (rec["white_edge_ratio"] == 0.0 and max(rec["corners_alpha"]) == 0) else (246, 124, 114, 255)
            draw.text(
                (cx + 12, y_cards1 + ch - 22),
                f"512×512 RGBA | occ={rec['occupancy_pct']:.1f}% | wE={rec['white_edge_ratio']} | c={rec['corners_alpha']}",
                fill=status_col,
                font=f_sm,
            )

    # ROW 2: 1/4 scale (128x128)
    y_r2 = 620
    draw.text((36, y_r2), "二、精确 1/4 缩略尺寸 (128×128) 五官质感与纯剪影轮廓（左：实色缩略 | 右：同尺寸纯剪影）", fill=(184, 152, 88, 255), font=f_sec)
    y_cards2 = y_r2 + 32
    ch2 = 200
    for i, (cid, title, wp) in enumerate(cols):
        cx = 36 + i * (cw + gap)
        is_best = cid == best_cid
        draw.rectangle([cx, y_cards2, cx + cw, y_cards2 + ch2], fill=arena_dark + (255,), outline=(107, 200, 189, 220) if is_best else (82, 100, 94, 180), width=2 if is_best else 1)
        draw.text((cx + 12, y_cards2 + 8), f"1/4 缩略 · {title}", fill=(224, 232, 226, 255), font=f_sm)
        if wp.is_file():
            with Image.open(wp) as im:
                rgba = im.convert("RGBA")
                q_im = rgba.resize((128, 128), Image.Resampling.LANCZOS)
                q_sil = make_silhouette_thumb(rgba, (128, 128))
                sheet.alpha_composite(q_im, (cx + 62, y_cards2 + 40))
                sheet.alpha_composite(q_sil, (cx + 266, y_cards2 + 40))
                draw.rectangle([cx + 62, y_cards2 + 40, cx + 190, y_cards2 + 168], outline=(58, 72, 68, 140), width=1)
                draw.rectangle([cx + 266, y_cards2 + 40, cx + 394, y_cards2 + 168], outline=(58, 72, 68, 140), width=1)
                draw.text((cx + 88, y_cards2 + 174), "128×128 实色", fill=(168, 182, 176, 255), font=f_sm)
                draw.text((cx + 288, y_cards2 + 174), "128×128 纯剪影", fill=(207, 195, 169, 255), font=f_sm)

    # ROW 3: Combat Stage + In-Game Co-Frame (claude / gemini / act1_boss_death / sword_06)
    y_r3 = 876
    draw.text((36, y_r3), f"三、实机战局与全角色/卡牌质感同框检视（选中 {best_cid} · 左：实战舞台对比 | 右：claude / gemini / act1_boss_death / sword_06 并排）", fill=(184, 152, 88, 255), font=f_sec)
    y_stage = y_r3 + 32
    sh = 594

    sx, sy = 36, y_stage
    w_left = 1140
    if ACT1_ARENA_WEBP.is_file():
        with Image.open(ACT1_ARENA_WEBP) as bg_im:
            bg_fit = ImageOps.fit(bg_im.convert("RGB"), (w_left, sh), method=Image.Resampling.LANCZOS, centering=(0.5, 0.56))
            bg_fit = ImageEnhance.Brightness(bg_fit).enhance(0.50)
            bg_fit = ImageEnhance.Contrast(bg_fit).enhance(0.86)
            stage_bg = bg_fit.convert("RGBA")
    else:
        stage_bg = Image.new("RGBA", (w_left, sh), arena_dark + (255,))
    sheet.alpha_composite(stage_bg, (sx, sy))
    draw.rectangle([sx, sy, sx + w_left, sy + sh], outline=(140, 120, 82, 200), width=2)

    floor_y = sy + sh - 54

    def draw_shadow(cx_s: int, cy_s: int, rx: int, ry: int, alpha_s: int = 165) -> None:
        shad = Image.new("RGBA", (rx * 2 + 12, ry * 2 + 12), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shad)
        sd.ellipse([6, 6, rx * 2 + 6, ry * 2 + 6], fill=(6, 10, 9, alpha_s))
        shad = shad.filter(ImageFilter.GaussianBlur(radius=7))
        sheet.alpha_composite(shad, (cx_s - rx - 6, cy_s - ry - 6))

    if CLAUDE_CUTOUT.is_file():
        with Image.open(CLAUDE_CUTOUT) as cim:
            cw_s = int(round(178 * cim.width / cim.height))
            cl_res = cim.convert("RGBA").resize((cw_s, 178), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.85))
            cl_arr = cl_res.split()
            cl_a = cl_arr[3].point(lambda v: int(v * 0.44))
            cl_res = Image.merge("RGBA", (cl_arr[0], cl_arr[1], cl_arr[2], cl_a))
            sheet.alpha_composite(cl_res, (sx + 76, floor_y - 178 - 32))

    if GEMINI_CUTOUT.is_file():
        with Image.open(GEMINI_CUTOUT) as gim:
            gw_s = int(round(248 * gim.width / gim.height))
            gm_res = gim.convert("RGBA").resize((gw_s, 248), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.55))
            gm_arr = gm_res.split()
            gm_a = gm_arr[3].point(lambda v: int(v * 0.56))
            gm_res = Image.merge("RGBA", (gm_arr[0], gm_arr[1], gm_arr[2], gm_a))
            sheet.alpha_composite(gm_res, (sx + 152, floor_y - 248 - 70))

    best_wp = FOOL_CUTOUT_WEBP_DIR / f"fool_v8_{best_cid}.webp"
    if best_wp.is_file():
        draw_shadow(sx + 388, floor_y - 6, 86, 15, 190)
        with Image.open(best_wp) as fim:
            f_res = fim.convert("RGBA").resize((332, 332), Image.Resampling.LANCZOS)
            sheet.alpha_composite(f_res, (sx + 388 - 166, floor_y - 332 + 8))

    if BOSS_DEATH_WEBP.is_file():
        draw_shadow(sx + w_left - 250, floor_y - 4, 130, 18, 200)
        with Image.open(BOSS_DEATH_WEBP) as dim:
            d_res = dim.convert("RGBA").resize((420, 420), Image.Resampling.LANCZOS)
            sheet.alpha_composite(d_res, (sx + w_left - 250 - 210, floor_y - 420 + 12))

    draw.text((sx + 20, sy + 16), "实机战局比例预演：虚化 Claude/Gemini + 0·愚者 v8 + 逆位死神 Boss", fill=(214, 224, 220, 245), font=f_lbl)
    draw.text((sx + 278, floor_y + 16), f"0·愚者 ({best_cid})", fill=(207, 195, 169, 255), font=f_lbl)
    draw.text((sx + w_left - 350, floor_y + 16), "第一幕 Boss · 逆位死神 (←朝左)", fill=(236, 152, 144, 255), font=f_lbl)

    # Right panel: 5 slots (fool_v8, claude, gemini, act1_boss_death, sword_06)
    rx = sx + w_left + 20
    w_right = w - 36 - rx  # 2460 - 36 - 1196 = 1228
    draw.rectangle([rx, sy, rx + w_right, sy + sh], fill=(15, 20, 19, 255), outline=(140, 120, 82, 200), width=2)
    draw.text((rx + 18, sy + 14), "跨画风桥梁同框对比（0·愚者 v8 vs claude / gemini / 死神 Boss / 宝剑六）", fill=(207, 195, 169, 255), font=f_lbl)

    co_tiles = [
        ("fool_v8", f"0·愚者 ({best_cid})", best_wp, True),
        ("claude", "claude (复古厚涂)", CLAUDE_CUTOUT, False),
        ("gemini", "gemini (星魂)", GEMINI_CUTOUT, False),
        ("boss_death", "act1_boss_death", BOSS_DEATH_WEBP, False),
        ("sword_06", "sword_06 (暗黑木刻)", SWORD06_PROD_WEBP, False),
    ]
    tile_w = 226
    tile_gap = 15
    tile_h = 514
    tile_y = sy + 48
    for idx, (tid, tlabel, tpath, is_fool_t) in enumerate(co_tiles):
        tx = rx + 18 + idx * (tile_w + tile_gap)
        t_outline = (107, 200, 189, 235) if is_fool_t else (140, 120, 82, 190)
        draw.rectangle([tx, tile_y, tx + tile_w, tile_y + tile_h], fill=(20, 25, 24, 255), outline=t_outline, width=2 if is_fool_t else 1)
        draw.text((tx + 8, tile_y + 8), tlabel, fill=(138, 232, 218, 255) if is_fool_t else (216, 206, 186, 255), font=f_sm)
        if tpath.is_file():
            with Image.open(tpath) as cim:
                c_rgba = cim.convert("RGBA")
                full_fit = ImageOps.contain(c_rgba, (tile_w - 14, 242), Image.Resampling.LANCZOS)
                sheet.alpha_composite(full_fit, (tx + (tile_w - full_fit.width) // 2, tile_y + 38))
                draw.line([tx + 10, tile_y + 290, tx + tile_w - 10, tile_y + 290], fill=(92, 108, 102, 160), width=1)
                if tid in ("fool_v8", "claude", "gemini", "boss_death"):
                    bbox = c_rgba.getbbox()
                    if bbox:
                        bx0, by0, bx1, by1 = bbox
                        bh = by1 - by0
                        detail = c_rgba.crop((max(0, bx0 - 8), max(0, by0 - 6), min(c_rgba.width, bx1 + 8), min(c_rgba.height, by0 + int(bh * 0.48))))
                    else:
                        detail = c_rgba
                else:
                    cw0, ch0 = c_rgba.size
                    detail = c_rgba.crop((int(cw0 * 0.22), int(ch0 * 0.14), int(cw0 * 0.78), int(ch0 * 0.78)))
                detail_fit = ImageOps.contain(detail, (tile_w - 14, 204), Image.Resampling.LANCZOS)
                sheet.alpha_composite(detail_fit, (tx + (tile_w - detail_fit.width) // 2, tile_y + 300))

    FOOL_SHEET_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(FOOL_SHEET_PATH, format="PNG")
    return FOOL_SHEET_PATH


def grade_woodcut_card(im: "Image.Image", card_id: str) -> "Image.Image":
    """
    Zero-cost dark obsidian (#070a0f) & antique-parchment/bronze contrast grading
    modeled on v5_43_sword_06.png. Preserves 100% original carved ink linework with
    zero spatial blur or halo ringing.
    """
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    params_map = {
        "sword_04": {
            "shadow_floor": 34.0,
            "shadow_strength": 0.62,
            "mid_gamma": 1.18,
            "hi_pivot": 96.0,
            "hi_gain": 1.30,
            "warm_r": 11.0,
            "warm_g": 4.5,
            "warm_b": -12.0,
            "sat_scale": 0.96,
        },
        "cup_02": {
            "shadow_floor": 35.0,
            "shadow_strength": 0.64,
            "mid_gamma": 1.24,
            "hi_pivot": 102.0,
            "hi_gain": 1.22,
            "warm_r": 10.0,
            "warm_g": 3.5,
            "warm_b": -13.0,
            "sat_scale": 0.92,
        },
        "wand_02": {
            "shadow_floor": 36.0,
            "shadow_strength": 0.66,
            "mid_gamma": 1.22,
            "hi_pivot": 86.0,
            "hi_gain": 1.72,
            "warm_r": 18.0,
            "warm_g": 7.0,
            "warm_b": -14.0,
            "sat_scale": 0.96,
        },
    }
    p = params_map[card_id]

    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # 1. Smooth tonal S-curve on luminance: deepen washed shadows/mids, lift highlights
    t = np.clip(luma / 255.0, 0.0, 1.0)
    l_dark = (t ** p["mid_gamma"]) * 255.0
    hi_mask = np.clip((luma - p["hi_pivot"]) / (255.0 - p["hi_pivot"]), 0.0, 1.0)
    l_target = l_dark + hi_mask * (luma - l_dark) + np.maximum(0.0, luma - p["hi_pivot"]) * (p["hi_gain"] - 1.0)
    l_target = np.clip(l_target, 0.0, 244.0)

    # Apply luminance scale with subtle chroma restraint so dark crimson/ochre don't oversaturate
    scale = l_target / np.maximum(luma, 1.0)
    scaled = arr * scale[:, :, None]
    l_scaled = 0.299 * scaled[:, :, 0] + 0.587 * scaled[:, :, 1] + 0.114 * scaled[:, :, 2]
    scaled = l_scaled[:, :, None] + (scaled - l_scaled[:, :, None]) * p["sat_scale"]

    # 2. Pull deep shadows smoothly toward #070a0f (matching sword_06 obsidian ink floor)
    obs = np.array([7.0, 10.0, 15.0], dtype=np.float32)
    sh_w = np.clip((p["shadow_floor"] - luma) / p["shadow_floor"], 0.0, 1.0) ** 1.25 * p["shadow_strength"]
    graded = scaled * (1.0 - sh_w[:, :, None]) + obs[None, None, :] * sh_w[:, :, None]

    # 3. Antique parchment / tarnished bronze highlight patina on bright strokes
    w_hi = np.clip((l_target - 92.0) / 110.0, 0.0, 1.0) ** 1.15
    graded[:, :, 0] += w_hi * p["warm_r"]
    graded[:, :, 1] += w_hi * p["warm_g"]
    graded[:, :, 2] += w_hi * p["warm_b"]

    return Image.fromarray(np.clip(graded, 0, 255).astype(np.uint8), mode="RGB")


def grade_legend_emperor_relief(im: "Image.Image") -> "Image.Image":
    """
    Zero-cost tonal relief boost for legend_emperor:
    Preserves obsidian shadows (luma <= 14 untouched, keeping dark<20 >= 22%)
    while lifting sculpted ram-head armrests, Ankh scepter, armor, and orb highlights
    into the ~136-146 p95 luminance band without blowing highlights.
    """
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    w = np.clip((luma - 14.0) / 42.0, 0.0, 1.0)
    w = w * w * (3.0 - 2.0 * w)
    l_new = luma * (1.0 + 0.30 * w)
    over = np.maximum(0.0, l_new - 195.0)
    l_new = np.where(l_new > 195.0, 195.0 + over * 0.55, l_new)
    l_new = np.clip(l_new, 0.0, 245.0)

    scale = l_new / np.maximum(luma, 1.0)
    out = np.clip(arr * scale[:, :, None], 0.0, 255.0)
    return Image.fromarray(out.astype(np.uint8), mode="RGB")


def compute_rgb_stats(path: Path) -> dict:
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    with Image.open(path) as im:
        rgb = im.convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32)
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        p5, p25, p50, p75, p95 = [round(float(v), 1) for v in np.percentile(luma, [5, 25, 50, 75, 95])]
        return {
            "size": list(rgb.size),
            "mode": rgb.mode,
            "bytes": path.stat().st_size,
            "mean_rgb": [round(float(v), 1) for v in arr.mean(axis=(0, 1))],
            "luma_p5_p25_p50_p75_p95": [p5, p25, p50, p75, p95],
            "dark_lt20_pct": round(float((luma < 20.0).mean() * 100.0), 1),
        }


def compose_cards_comparison_sheet(card_audit: dict[str, dict]) -> Path:
    from PIL import Image, ImageDraw, ImageOps  # type: ignore

    sheet_bg = (10, 13, 14)
    w, h = 2240, 1780
    sheet = Image.new("RGB", (w, h), sheet_bg)
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(28)
    f_sec = _load_cjk_font(18)
    f_lbl = _load_cjk_font(14)
    f_sm = _load_cjk_font(12)

    draw.text(
        (32, 18),
        "《AI 塔罗尖塔》v8 传说 4 牌暗黑哥特重绘 & 3 张灰柔木刻零成本校色前后对比",
        fill=(207, 195, 169),
        font=f_title,
    )
    draw.text(
        (32, 56),
        "左：旧版原图 (backup) | 中：v8 新版成品 (800×600母版 / 480×360 WebP) | 右：1/4 缩略验证 + sword_06 / claude 风格锚点对照",
        fill=(166, 178, 174),
        font=f_sec,
    )

    # Section 1: 4 Legend cards (2x2 grid or 4 rows) -> 4 rows gives huge clear before/after/1-4 check!
    # Wait: 4 rows * 250px = 1000px, plus 3 rows * 200px = 600px -> fits neatly in 1780px!
    # Or even cleaner: 2 columns x 2 rows for Legend cards (each pair = Before 320x240 + After 320x240 + 1/4 120x90)!
    # Let's check width: 2 pairs * (340 + 340 + 130 + 60) = ~1740 + right anchor column (~420)!
    # Actually 4 rows stacked for Legend? Let's compute:
    # 4 Legend rows of card tile 300x225: 4 * 256 = 1024px height!
    # Top y=98, Legend section 4 rows = 98 + 30 + 4*242 = 1096px.
    # Woodcut section y=1110, 3 rows * 204 = 612 -> 1110 + 30 + 612 = 1752px!
    # With 4 rows (1 per Legend card), we can show HUGE Before (300x225) | After (300x225) | 1/4 Scale (120x90) | Ref Anchor compare!
    y = 96
    draw.text((32, y), "一、4 张传说大阿卡纳重绘对比（去掉金角框/远景小人，升级为暗黑哥特近景强主体构图）", fill=(184, 152, 88), font=f_sec)
    y += 32

    tw, th = 296, 222
    row_h = 250
    for idx, cid in enumerate(LEGEND_IDS):
        ry = y + idx * row_h
        title_map = {
            "legend_chariot": "战车·正位 (legend_chariot)",
            "legend_emperor": "皇帝·正位 (legend_emperor)",
            "legend_death": "死神·正位 (legend_death)",
            "legend_tower": "高塔·正位 (legend_tower)",
        }
        draw.rectangle([32, ry, w - 32, ry + row_h - 10], fill=(16, 20, 21), outline=(74, 86, 84), width=1)
        draw.text((46, ry + 6), title_map[cid], fill=(224, 214, 192), font=f_lbl)

        old_p = LEGENDS_BACKUP_DIR / f"{cid}.png"
        new_p = LEGENDS_MASTERS_DIR / f"{cid}.png"
        new_webp = LEGENDS_WEBP_DIR / f"{cid}.webp"

        # Col 1: Before
        x1 = 46
        draw.text((x1, ry + 26), "旧版 (Before)", fill=(208, 134, 126), font=f_sm)
        if old_p.is_file():
            with Image.open(old_p) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x1, ry + 44))
                draw.rectangle([x1, ry + 44, x1 + tw - 1, ry + 44 + th - 1], outline=(136, 92, 88), width=1)

        # Col 2: After (800x600 master)
        x2 = x1 + tw + 24
        draw.text((x2, ry + 26), "新版 v8 (After · 800×600)", fill=(138, 232, 218), font=f_sm)
        if new_p.is_file():
            with Image.open(new_p) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x2, ry + 44))
                draw.rectangle([x2, ry + 44, x2 + tw - 1, ry + 44 + th - 1], outline=(107, 200, 189), width=2)

        # Col 3: 1/4 Scale check
        x3 = x2 + tw + 28
        draw.text((x3, ry + 26), "1/4 缩略辨识 (120×90)", fill=(207, 195, 169), font=f_sm)
        if old_p.is_file():
            with Image.open(old_p) as im:
                sheet.paste(im.convert("RGB").resize((120, 90), Image.Resampling.LANCZOS), (x3, ry + 48))
                draw.text((x3 + 128, ry + 84), "旧 1/4", fill=(168, 136, 132), font=f_sm)
        if new_webp.is_file():
            with Image.open(new_webp) as im:
                sheet.paste(im.convert("RGB").resize((120, 90), Image.Resampling.LANCZOS), (x3, ry + 150))
                draw.text((x3 + 128, ry + 186), "新 1/4", fill=(138, 232, 218), font=f_sm)

        # Col 4: Reference anchors + stats on row 0/1/2/3
        x4 = x3 + 230
        rec = card_audit.get(cid, {})
        b_st = rec.get("before", {})
        a_st = rec.get("after", {})
        draw.text((x4, ry + 48), f"旧版指标: size={b_st.get('size')} luma={b_st.get('luma_p5_p25_p50_p75_p95')}", fill=(176, 168, 160), font=f_sm)
        draw.text((x4, ry + 72), f"新版指标: size={a_st.get('size')} webp={rec.get('webp_bytes', 0)//1024}KB luma={a_st.get('luma_p5_p25_p50_p75_p95')}", fill=(140, 224, 168), font=f_sm)
        draw.text((x4, ry + 98), f"黑曜暗部(<20): 旧={b_st.get('dark_lt20_pct')}% -> 新={a_st.get('dark_lt20_pct')}%", fill=(207, 195, 169), font=f_sm)

        # Show style anchors on right side of legend panel
        ax = w - 580
        if idx == 0 and REF_SWORD06.is_file():
            draw.text((ax, ry + 26), "内部风格锚点 1: sword_06 (黑曜+古铜暗调)", fill=(184, 152, 88), font=f_sm)
            with Image.open(REF_SWORD06) as rim:
                sheet.paste(rim.convert("RGB").resize((248, 186), Image.Resampling.LANCZOS), (ax, ry + 48))
        elif idx == 1 and REF_CLAUDE.is_file():
            draw.text((ax, ry + 26), "内部风格锚点 2: claude (复古厚涂与星光笔触)", fill=(184, 152, 88), font=f_sm)
            with Image.open(REF_CLAUDE) as cim:
                contained = ImageOps.contain(cim.convert("RGB"), (248, 186), Image.Resampling.LANCZOS)
                sheet.paste(contained, (ax + (248 - contained.width) // 2, ry + 48))

    # Section 2: 3 Woodcut color-graded cards (side-by-side 3 columns)
    y2 = y + 4 * row_h + 12
    draw.text((32, y2), "二、3 张灰柔公共木刻牌零成本暗黑高反差校色（对齐 sword_06 #070a0f 暗部与古铜羊皮高光，完整保留原刻线）", fill=(184, 152, 88), font=f_sec)
    y2 += 32
    col_w = 708
    col_gap = 26
    wtw, wth = 324, 243
    for idx, cid in enumerate(WOODCUT_IDS):
        cx = 32 + idx * (col_w + col_gap)
        draw.rectangle([cx, y2, cx + col_w, y2 + 370], fill=(16, 20, 21), outline=(92, 108, 102), width=1)
        draw.text((cx + 12, y2 + 8), f"{cid} · Before (灰柔旧版) vs After (暗黑高反差精修)", fill=(224, 214, 192), font=f_lbl)
        old_p = LEGENDS_BACKUP_DIR / f"{cid}.png"
        new_p = LEGENDS_MASTERS_DIR / f"{cid}.png"
        if old_p.is_file():
            with Image.open(old_p) as im:
                sheet.paste(im.convert("RGB").resize((wtw, wth), Image.Resampling.LANCZOS), (cx + 18, y2 + 34))
                draw.rectangle([cx + 18, y2 + 34, cx + 18 + wtw - 1, y2 + 34 + wth - 1], outline=(136, 92, 88), width=1)
        if new_p.is_file():
            with Image.open(new_p) as im:
                sheet.paste(im.convert("RGB").resize((wtw, wth), Image.Resampling.LANCZOS), (cx + 24 + wtw, y2 + 34))
                draw.rectangle([cx + 24 + wtw, y2 + 34, cx + 24 + wtw * 2 - 1, y2 + 34 + wth - 1], outline=(107, 200, 189), width=2)
        rec = card_audit.get(cid, {})
        b_st = rec.get("before", {})
        a_st = rec.get("after", {})
        draw.text((cx + 18, y2 + 286), f"旧版 luma p[5,25,50,75,95]: {b_st.get('luma_p5_p25_p50_p75_p95')} | dark<20={b_st.get('dark_lt20_pct')}%", fill=(188, 168, 162), font=f_sm)
        draw.text((cx + 18, y2 + 308), f"新版 luma p[5,25,50,75,95]: {a_st.get('luma_p5_p25_p50_p75_p95')} | dark<20={a_st.get('dark_lt20_pct')}%", fill=(140, 224, 168), font=f_sm)
        draw.text((cx + 18, y2 + 332), f"mean_rgb: {b_st.get('mean_rgb')} -> {a_st.get('mean_rgb')} | webp={rec.get('webp_bytes', 0)//1024}KB", fill=(207, 195, 169), font=f_sm)

    # Crop height cleanly to fit
    final_h = y2 + 390
    if final_h < h:
        sheet = sheet.crop((0, 0, w, final_h))
    LEGENDS_SHEET_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(LEGENDS_SHEET_PATH, format="PNG")
    return LEGENDS_SHEET_PATH


def run_post(args) -> int:
    ensure_dirs()
    run_backup()

    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    from process_v5_hud_fool import process_white_bg_cutout  # type: ignore
    from PIL import Image, ImageOps  # type: ignore

    failures: list[str] = []

    # 1. Fool v8 Cutouts & Contact Sheet
    if args.target in ("fool", "all"):
        fool_records: dict[str, dict] = {}
        if BACKUP_V6_WEBP.is_file():
            fool_records["v6_backup"] = audit_rgba_webp("v6_backup", "player", BACKUP_V6_WEBP)
        if BACKUP_V7_WEBP.is_file():
            fool_records["v7_backup"] = audit_rgba_webp("v7_backup", "player", BACKUP_V7_WEBP)

        for spec in FOOL_CANDIDATES:
            cid = spec["id"]
            code = spec["code"]
            raw_p = FOOL_RAW_DIR / f"{code}.png"
            if not raw_p.is_file():
                failures.append(f"Missing Fool raw image: {raw_p}")
                continue
            pre_p = FOOL_PRECLEAN_DIR / f"{code}.png"
            halo_cleared = preclean_enclosed_cyan_halo(raw_p, pre_p)
            rec = process_white_bg_cutout(
                aid=code,
                src_path=pre_p,
                out_webp=FOOL_CUTOUT_WEBP_DIR / f"{code}.webp",
                out_png=FOOL_CUTOUT_PNG_DIR / f"{code}.png",
                target_size=512,
                subgroup="player",
                bottom_align=True,
            )
            rec["cand_id"] = cid
            rec["title"] = spec["title"]
            rec["halo_preclean_px"] = halo_cleared
            fool_records[cid] = rec
            ok = (rec["size"] == [512, 512]) and (max(rec["corners_alpha"]) == 0) and (rec["white_edge_ratio"] == 0.0)
            if not ok:
                failures.append(f"{code} cutout audit failed: {rec}")
            print(
                f"[FOOL CUTOUT] {code} -> 512x512 RGBA ({rec['bytes']//1024} KB) | "
                f"occ={rec['occupancy_pct']:.2f}% edgeY={rec['edge_mean_luma']} whiteEdge={rec['white_edge_ratio']} "
                f"corners={rec['corners_alpha']} holes={rec['holes_pixels']} haloClean={halo_cleared}px",
                flush=True,
            )

        best_cid = args.best
        if best_cid not in ("cand1", "cand2", "cand3"):
            raise ValueError(f"--best must be cand1, cand2, or cand3, got {best_cid}")
        fsheet = compose_fool_sheet(fool_records, best_cid)
        print(f"[FOOL SHEET] {fsheet}", flush=True)

        FOOL_AUDIT_PATH.write_text(
            json.dumps(
                {
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "best_previewed": best_cid,
                    "contact_sheet": str(fsheet),
                    "failures": [f for f in failures if "fool" in f.lower()],
                    "records": fool_records,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    # 2. 4 Legends & 3 Woodcut Cards Post-Processing
    if args.target in ("legends", "woodcut", "all"):
        card_audit: dict[str, dict] = {}
        # Reference baseline stats (sword_06)
        if REF_SWORD06.is_file():
            card_audit["ref_sword_06"] = compute_rgb_stats(REF_SWORD06)

        if args.target in ("legends", "all"):
            for cid in LEGEND_IDS:
                raw_p = LEGENDS_RAW_DIR / f"{cid}.png"
                if not raw_p.is_file():
                    failures.append(f"Missing Legend raw image: {raw_p}")
                    continue
                src = Image.open(raw_p).convert("RGB")
                master = ImageOps.fit(src, (800, 600), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
                if cid == "legend_emperor":
                    master = grade_legend_emperor_relief(master)
                out_png = LEGENDS_MASTERS_DIR / f"{cid}.png"
                out_webp = LEGENDS_WEBP_DIR / f"{cid}.webp"
                master.save(out_png, format="PNG")
                master.resize((480, 360), Image.Resampling.LANCZOS).save(out_webp, format="WEBP", quality=92, method=6)
                before_st = compute_rgb_stats(LEGENDS_BACKUP_DIR / f"{cid}.png")
                after_st = compute_rgb_stats(out_png)
                webp_st = compute_rgb_stats(out_webp)
                card_audit[cid] = {
                    "kind": "legend_redraw",
                    "before": before_st,
                    "after": after_st,
                    "webp_size": webp_st["size"],
                    "webp_bytes": webp_st["bytes"],
                    "master_path": str(out_png),
                    "webp_path": str(out_webp),
                }
                print(
                    f"[LEGEND MASTER] {cid} -> 800x600 PNG + 480x360 WebP ({webp_st['bytes']//1024} KB) | "
                    f"luma={after_st['luma_p5_p25_p50_p75_p95']} dark<20={after_st['dark_lt20_pct']}%",
                    flush=True,
                )

        if args.target in ("woodcut", "all"):
            for cid in WOODCUT_IDS:
                master_src = V5_MASTERS_DIR / f"v5_43_{cid}.png"
                if not master_src.is_file():
                    master_src = LEGENDS_BACKUP_DIR / f"{cid}.png"
                src = Image.open(master_src).convert("RGB")
                if src.size != (800, 600):
                    src = ImageOps.fit(src, (800, 600), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
                graded = grade_woodcut_card(src, cid)
                out_png = LEGENDS_MASTERS_DIR / f"{cid}.png"
                out_webp = LEGENDS_WEBP_DIR / f"{cid}.webp"
                graded.save(out_png, format="PNG")
                graded.resize((480, 360), Image.Resampling.LANCZOS).save(out_webp, format="WEBP", quality=92, method=6)
                before_st = compute_rgb_stats(LEGENDS_BACKUP_DIR / f"{cid}.png")
                after_st = compute_rgb_stats(out_png)
                webp_st = compute_rgb_stats(out_webp)
                card_audit[cid] = {
                    "kind": "woodcut_zero_cost_grade",
                    "source_master": str(master_src),
                    "before": before_st,
                    "after": after_st,
                    "webp_size": webp_st["size"],
                    "webp_bytes": webp_st["bytes"],
                    "master_path": str(out_png),
                    "webp_path": str(out_webp),
                }
                print(
                    f"[WOODCUT GRADED] {cid} -> 800x600 PNG + 480x360 WebP ({webp_st['bytes']//1024} KB) | "
                    f"luma {before_st['luma_p5_p25_p50_p75_p95']} -> {after_st['luma_p5_p25_p50_p75_p95']} | "
                    f"dark<20 {before_st['dark_lt20_pct']}% -> {after_st['dark_lt20_pct']}%",
                    flush=True,
                )

        csheet = compose_cards_comparison_sheet(card_audit)
        print(f"[CARDS SHEET] {csheet}", flush=True)
        LEGENDS_AUDIT_PATH.write_text(
            json.dumps(
                {
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "contact_sheet": str(csheet),
                    "cards": card_audit,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    print(f"[POST FINISH] failures={len(failures)}", flush=True)
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# Phase 4: Deploy Verified Assets to prototype/public/assets/
# ---------------------------------------------------------------------------

def run_deploy(args) -> int:
    ensure_dirs()
    best_cid = args.best
    if best_cid not in ("cand1", "cand2", "cand3"):
        raise ValueError(f"--best must be cand1, cand2, or cand3, got {best_cid}")

    # Refresh post sheets & verify audits first
    rc = run_post(argparse.Namespace(target="all", best=best_cid))
    if rc != 0:
        raise RuntimeError("Post audit failed; aborting deploy!")

    best_fool_webp = FOOL_CUTOUT_WEBP_DIR / f"fool_v8_{best_cid}.webp"
    if not best_fool_webp.is_file():
        raise FileNotFoundError(f"Missing winning Fool cutout: {best_fool_webp}")
    shutil.copy2(best_fool_webp, PROD_FOOL_WEBP)
    fool_prod_audit = audit_rgba_webp("fool_idle_prod", "player", PROD_FOOL_WEBP)
    print(
        f"[DEPLOY FOOL] {best_fool_webp.name} -> {PROD_FOOL_WEBP} "
        f"(size={fool_prod_audit['size']} occ={fool_prod_audit['occupancy_pct']}% "
        f"wE={fool_prod_audit['white_edge_ratio']} c={fool_prod_audit['corners_alpha']})",
        flush=True,
    )

    deployed_cards: dict[str, dict] = {}
    for cid in LEGEND_IDS + WOODCUT_IDS:
        src_w = LEGENDS_WEBP_DIR / f"{cid}.webp"
        if not src_w.is_file():
            raise FileNotFoundError(f"Missing card webp to deploy: {src_w}")
        dst_w = PROD_CARDS_DIR / f"{cid}.webp"
        shutil.copy2(src_w, dst_w)
        st = compute_rgb_stats(dst_w)
        deployed_cards[cid] = st
        print(f"[DEPLOY CARD] {cid}.webp -> {dst_w} (size={st['size']} mode={st['mode']} bytes={st['bytes']})", flush=True)

    # Record deployment status into audits
    if FOOL_AUDIT_PATH.is_file():
        fa = json.loads(FOOL_AUDIT_PATH.read_text(encoding="utf-8"))
        fa["deployed_to_production"] = True
        fa["best_selected"] = best_cid
        fa["production_path"] = str(PROD_FOOL_WEBP)
        fa["fool_idle_prod"] = fool_prod_audit
        FOOL_AUDIT_PATH.write_text(json.dumps(fa, ensure_ascii=False, indent=2), encoding="utf-8")

    if LEGENDS_AUDIT_PATH.is_file():
        la = json.loads(LEGENDS_AUDIT_PATH.read_text(encoding="utf-8"))
        la["deployed_to_production"] = True
        la["deployed_cards"] = deployed_cards
        LEGENDS_AUDIT_PATH.write_text(json.dumps(la, ensure_ascii=False, indent=2), encoding="utf-8")

    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["backup", "gen", "post", "deploy"], required=True)
    parser.add_argument("--target", choices=["fool", "legends", "woodcut", "all"], default="all")
    parser.add_argument("--ids", default="", help="Optional comma-separated IDs (e.g. cand1,legend_chariot)")
    parser.add_argument("--force", action="store_true", help="Regenerate raw images even if already present")
    parser.add_argument("--best", default="cand1", help="Selected Fool v8 candidate for preview/deploy (cand1/cand2/cand3)")
    args = parser.parse_args()

    if args.phase == "backup":
        run_backup()
        return 0
    if args.phase == "gen":
        return run_gen(args)
    if args.phase == "post":
        return run_post(args)
    if args.phase == "deploy":
        return run_deploy(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
