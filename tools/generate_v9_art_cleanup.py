#!/usr/bin/env python3
"""
v9 Art Cleanup, Orientation Flip & Major Arcana Dark Gothic Redraw Pipeline.

Phases:
  --phase backup : Backup all 19 target production files into 美术母版/全美术补齐_v9_穿帮与大阿卡纳重绘/backup/
  --phase gen    : Sequential Vertex AI generation + VLM QA (concurrency=1, $3.20 cap) in .venv python
  --phase post   : Post-process raw outputs -> masters/, cutout_png/, webp/ + build comparison sheets (system python)
  --phase flip   : Zero-cost horizontal flip of 4 right-facing enemies -> webp/enemies_flipped/ (system python)
  --phase deploy : Copy visually-verified WebPs from webp/ -> prototype/public/assets/ (ONLY after manual review)

Strict workspace scope:
- Writes ONLY to tools/generate_v9_art_cleanup.py, 美术母版/全美术补齐_v9_穿帮与大阿卡纳重绘/,
  and (exclusively during --phase deploy) the 19 listed production WebP targets.
- NEVER touches act2_elite_emperor.webp, cards_v5_43/, cards_v5_test/, _arcana_*.webp,
  chars_cutout/*.webp, code/data files, 用户要求清单.md, or 项目状态.md.
"""

from __future__ import annotations

import argparse
import base64
import io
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
PUBLIC_ASSETS = ROOT / "prototype" / "public" / "assets"

OUT_DIR = ROOT / "美术母版" / "全美术补齐_v9_穿帮与大阿卡纳重绘"
BACKUP_DIR = OUT_DIR / "backup"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
MASTERS_DIR = OUT_DIR / "masters"
WEBP_DIR = OUT_DIR / "webp"
WEBP_FLIPPED_DIR = WEBP_DIR / "enemies_flipped"

BUDGET_LEDGER_PATH = OUT_DIR / "v9_budget_ledger.json"
GEN_REPORT_PATH = OUT_DIR / "v9_gen_report.json"
AUDIT_PATH = OUT_DIR / "v9_audit.json"
SHEET_FIXES_PATH = OUT_DIR / "2026-11-22_v9_穿帮与卡面修复_前后对比.png"
SHEET_ARCANA_PATH = OUT_DIR / "2026-11-22_v9_大阿卡纳10张暗黑塔罗重绘_前后对比.png"

# Internal references
REF_GPT = ROOT / "美术母版" / "标准人设参考" / "upload_lite" / "ref_gpt.jpg"
REF_DEEPSEEK_MINI = ROOT / "美术母版" / "标准人设参考" / "upload_lite" / "ref_deepseek_mini.jpg"
REF_FOOL_CAND3 = ROOT / "美术母版" / "全美术补齐_v8_愚者暗黑塔罗" / "cutout_png" / "fool_v8_cand3.png"
REF_FOOL_CAND3_WHITE = MASTERS_DIR / "_ref_fool_cand3_white.png"
REF_FOOL_CAND3_OBSIDIAN = MASTERS_DIR / "_ref_fool_cand3_obsidian.png"
REF_SW03 = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_sword_03.png"
REF_SW06 = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_sword_06.png"
REF_CLAUDE = PUBLIC_ASSETS / "chars" / "claude.png"

# Read-only comparison anchors for overview sheets
ANCHOR_EMPEROR_ENEMY = PUBLIC_ASSETS / "enemies" / "act2_elite_emperor.webp"
ANCHOR_FOOL_IDLE = PUBLIC_ASSETS / "player" / "fool_idle.webp"
ANCHOR_LEGEND_CARDS = [
    ("legend_chariot", PUBLIC_ASSETS / "cards" / "legend_chariot.webp"),
    ("legend_emperor", PUBLIC_ASSETS / "cards" / "legend_emperor.webp"),
    ("legend_death", PUBLIC_ASSETS / "cards" / "legend_death.webp"),
    ("legend_tower", PUBLIC_ASSETS / "cards" / "legend_tower.webp"),
]

# Vertex AI & Budget Configuration
PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 3.20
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

DECONTAM_RGB = (20.0, 25.0, 24.0)  # #141918
OBSIDIAN_BG = (12, 18, 17)  # #0c1211

FLIP_ENEMY_IDS = [
    "act1_elite_knight",
    "act2_norm_cup",
    "act3_norm_cup",
    "act3_norm_wand",
]

FLIP_ENEMY_TITLES = {
    "act1_elite_knight": "Act 1 精英 · 逆位骑士",
    "act2_norm_cup": "Act 2 小怪 · 圣杯石像鬼",
    "act3_norm_cup": "Act 3 小怪 · 深渊主教",
    "act3_norm_wand": "Act 3 小怪 · 烬担火魔",
}

ARCANA_IDS = [
    "major_00_fool",
    "major_02_priestess",
    "major_03_empress",
    "major_05_hierophant",
    "major_09_hermit",
    "major_12_hanged",
    "major_14_temperance",
    "major_19_sun",
    "major_20_judgment",
    "major_21_world",
]

# ---------------------------------------------------------------------------
# Style Locks & Asset Specifications (15 API Redraws)
# ---------------------------------------------------------------------------

MONSTER_STYLE_LOCK = (
    "DARK GOTHIC-TAROT WOODCUT CEL-PAINTED MONSTER SPRITE (2D GAME CHARACTER ART): "
    "Rich dark gothic-tarot woodcut and flat 3-tone cel-painted creature matching dark Tarot engraving aesthetics "
    "(bold confident #090a10 carved ink linework, crisp straight directional hatching in shadows, deep #090a10 obsidian blacks, muted slate midtones, and sharp suit highlights). "
    "SILHOUETTE SEALING REQUIREMENT (CRITICAL): Every outer edge AND interior bright edge of the entire creature, armor, wheels, chain-whip, and horn "
    "MUST be enclosed by a crisp, continuous, thick #090a10 dark ink outline (NEVER leave un-outlined white metal, white bone, or un-outlined floating cyan glow!). "
    "Shade all pale metal/bone/highlights in aged parchment (#bfb39b), ash-grey (#8d959e), or abyss-teal (#63d8cb) — NEVER pure flat paper-white (#FFFFFF) inside the body. "
    "Substantial, imposing silhouette occupying roughly 55%-74% of canvas with >= 10% empty #FFFFFF margin on ALL 4 sides (top, bottom, left, right — zero clipped horns, weapons, wheels, or whip tips!). "
    "BACKGROUND & ISOLATION (STRICTLY MANDATORY): "
    "Isolated on a 100% pure flat solid #FFFFFF white studio background ONLY — "
    "ZERO cast floor shadow, ZERO ground plane, ZERO pedestal or rubble base, ZERO dark vignette, ZERO night sky, "
    "ZERO detached floating sparks/droplets/ember specks separated from the creature, ZERO border, ZERO frame, ZERO text or numerals."
)

CHAR_COMMON_WOODCUT_STYLE = (
    "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
    "Dark obsidian-indigo #090a10 woodcut emblem-and-artifact still-life card art (native 4:3 full-bleed) with bold carved black ink outlines, "
    "crisp straight directional ink hatching, and three-tone flat cel shading (deep #090a10 void, muted slate shadows, tarnished antique gold & crimson highlights). "
    "PURE OBJECT / ARTIFACT STILL-LIFE COMPOSITION — STRICTLY ZERO humans, ZERO hands, ZERO fingers, ZERO faces, ZERO eyes, ZERO borders, ZERO frames, ZERO text or letters!"
)

V8_LEGEND_STYLE_LOCK = (
    "MOODY DARK GOTHIC SEMI-REALISTIC PAINTERLY TAROT CARD ARTWORK (NATIVE 4:3 FULL-BLEED):\n"
    "STYLE & PALETTE TRANSFER FROM THE ATTACHED INTERNAL STYLE REFERENCES:\n"
    "- Merge the vintage painterly gouache/oil dark-fantasy brushwork and dusty antique starlight of claude.png "
    "with the deep #070a0f obsidian slate-teal chiaroscuro shadows, tarnished oxidized antique bronze-gold (#b89858), "
    "muted aged ivory-parchment (#cfc3a9), and fine dark copperplate etching contours of sword_06.png.\n"
    "- STRICT DO-NOT-COPY RULES: DO NOT copy the orange-haired girl, female gender, white Victorian dress, or book from claude.png! "
    "DO NOT copy the boat, oars, or hooded rower from sword_06.png! Transfer ONLY brushwork, moody chiaroscuro darkness, and antique gothic tarot color harmony.\n\n"
    "HARD COMPOSITION & HYGIENE MANDATES (ZERO EXCEPTIONS):\n"
    "- FULL EDGE-TO-EDGE BLEED ONLY: STRICTLY ZERO card borders, ZERO frames, ZERO thin gold Art Nouveau corner flourishes, "
    "ZERO Roman numerals, ZERO card title banners, ZERO English/Latin letters or words (no B, J, TORA, Venus symbol, etc.), ZERO watermarks!\n"
    "- STRICTLY NO glossy anime moe faces, NO bright big-eyed gacha anime style, NO cheerful smiling cartoon faces, "
    "NO bright sunny azure skies, NO neon/fluorescent rainbows, NO tiny distant <20% miniatures!\n"
    "- DOMINANT FOREGROUND / 3/4 SUBJECT (>= 60% OF FRAME) with 10%-12% dark atmospheric headroom at top so crowns, staffs, halos, and wreaths never clip!"
)


def build_redraw_specs() -> list[dict]:
    specs: list[dict] = [
        # 1. evt_main_chatgpt
        {
            "id": "evt_main_chatgpt",
            "group": "fix",
            "title": "主事件 · 万象案台 (ChatGPT 双臂穿帮修复)",
            "aspect": "4:3",
            "deploy_subdir": "events",
            "target_size": (640, 480),
            "master_size": (800, 600),
            "webp_quality": 90,
            "is_rgba": False,
            "refs": [{"path": REF_GPT, "bg": None}],
            "qa_refs": [{"path": REF_GPT, "bg": None}],
            "qa_type": "evt_main_chatgpt",
            "prompt": (
                "DARK GOTHIC-TAROT CHIAROSCURO ANIME EVENT ILLUSTRATION (NATIVE 4:3 FULL-BLEED):\n"
                "Depict the EXACT dragon-girl character ChatGPT from the attached character reference sheet inside a moody obsidian-walnut occult chamber "
                "framed by rich dark pomegranate-patterned crimson velvet curtains and flickering warm brass altar candles.\n\n"
                "CRITICAL ANATOMY MANDATE — EXACTLY TWO (2) ARMS ONLY (FIX PRIOR 3-ARM DEFECT):\n"
                "- DO NOT copy the chest-touching hand pose from the reference sheet!\n"
                "- She has STRICTLY TWO SHOULDERS, TWO ARMS, AND TWO HANDS TOTAL — NEVER draw a 3rd arm or extra hand emerging from sleeves or chest!\n"
                "- HER RIGHT ARM (viewer's left) reaches naturally upward/forward from her right shoulder, holding ONE slender lit wooden star-tipped magus wand "
                "kindling with a soft warm starlight ember at its tip.\n"
                "- HER LEFT ARM (viewer's right) extends naturally from her left shoulder with open palm gently cradling/petting the cute small sky-blue cloud-puff spirit floating beside her.\n"
                "- Keep both sheer detached sleeves cleanly aligned with those SAME TWO arms only!\n\n"
                "EXACT CHARACTER SHEET TRAITS TO MATCH FAITHFULLY:\n"
                "- Silver-white wavy hair with top ahoge strand, calm lilac eyes, pointed elf ears, TWO curved white dragon horns, "
                "white Chinese-knot tassel hairpin on her left ear side, white high-collar sleeveless Chinese gown with detached sheer sleeves, "
                "and translucent ivory-cream dragon wings behind her shoulders.\n\n"
                "ALTAR TABLE & COMPOSITION HYGIENE:\n"
                "- Across the lower foreground stands the wide dark black-walnut magus altar table ('万象案台') displaying the four Tarot suit artifacts near its corners: "
                "a forged steel sword, an engraved antique bronze chalice, a glowing wooden wand/scroll candle, and a forged-brass pentacle coin.\n"
                "- Leave 10%-14% clean dark headroom above the curved dragon horns & ahoge tip. ZERO borders, ZERO card frames, ZERO text or Roman numerals."
            ),
            "scene_check": (
                "ChatGPT dragon-girl behind black-walnut magus altar table with pomegranate crimson velvet curtains, 4 tarot artifacts (sword, chalice, wand, pentacle coin), "
                "cute small sky-blue cloud puff spirit, and EXACTLY TWO (2) ARMS ONLY (one arm holding lit wooden wand, one arm cradling blue cloud puff; ZERO 3rd arm/hand)."
            ),
        },
        # 2. act3_elite_chariot
        {
            "id": "act3_elite_chariot",
            "group": "fix",
            "title": "Act 3 精英 · 逆位战车失控 (双臂左向重绘)",
            "aspect": "1:1",
            "deploy_subdir": "enemies",
            "target_size": (512, 512),
            "webp_quality": 92,
            "is_rgba": True,
            "cutout_mode": "monster",
            "occ_range": (0.25, 0.78),
            "refs": [],  # Strictly NO dark starry refs
            "qa_refs": [],
            "qa_type": "act3_elite_chariot",
            "prompt": (
                f"{MONSTER_STYLE_LOCK}\n"
                "SUIT PALETTE: luminous abyss-teal (#63d8cb) spectral energy, oxidized dark bronze, deep #090a10 obsidian armor.\n\n"
                "MONSTER DESIGN — APOCALYPTIC STAR-WHEEL CHARIOT CONSTRUCT (act3_elite_chariot):\n"
                "- ORIENTATION (MANDATORY): Chariot prow, armored torso, horned helm gaze, and charging motion MUST be posed in a dynamic 3/4 stance FACING LEFT toward the LEFT edge of the canvas!\n"
                "- LOWER CHASSIS: Interlocking spiked obsidian and abyss-teal (#63d8cb) bladed star-wheels welded to a sharp gothic armored war-chariot hull.\n"
                "- UPPER CHARIOTEER: Fused atop the chariot rises a grim horned spectral charioteer torso clad in jagged obsidian gothic plate armor with abyss-teal chest runes.\n"
                "- HARD ANATOMY LIMIT — EXACTLY TWO (2) ARMS ONLY:\n"
                "  * STRICTLY TWO SHOULDERS AND TWO ARMS TOTAL — NEVER 3 OR 4 ARMS!\n"
                "  * Left/front gauntleted arm grips taut, solid-ink-outlined abyss-teal energy chain reins anchored to the chariot prow.\n"
                "  * Right/rear gauntleted arm swings ONE single continuous solid-ink-outlined abyss-teal energy chain-whip curving back/up safely inside margins.\n"
                "- CRITICAL CUTOUT HYGIENE: Thick #090a10 black outer ink contour seals EVERY blade spike, wheel rim, chain link, and glowing energy whip! "
                "100% pure flat #FFFFFF white background, >=10% white margin on ALL 4 sides, ZERO detached floating sparks/flames, ZERO shadow or ground."
            ),
            "scene_check": (
                "Apocalyptic star-wheel chariot construct with horned armored charioteer upper torso, interlocking spiked obsidian & abyss-teal (#63d8cb) bladed wheels, "
                "EXACTLY TWO (2) ARMS ONLY (one gripping chain reins, one wielding a single energy chain whip), charging 3/4 FACING LEFT on 100% pure flat #FFFFFF white background."
            ),
        },
        # 3. hud_fool_token
        {
            "id": "hud_fool_token",
            "group": "fix",
            "title": "HUD 地图棋子 · 愚者 v8 暗黑星仪徽章",
            "aspect": "1:1",
            "deploy_subdir": "hud",
            "target_size": (256, 256),
            "webp_quality": 92,
            "is_rgba": True,
            "cutout_mode": "token",
            "occ_range": (0.45, 0.80),
            "refs": [{"path": REF_FOOL_CAND3_WHITE, "display": "fool_v8_cand3.png"}],
            "qa_refs": [{"path": REF_FOOL_CAND3_WHITE, "display": "fool_v8_cand3.png"}],
            "qa_type": "hud_fool_token",
            "prompt": (
                "DARK GOTHIC-TAROT WOODCUT HUD MEDALLION TOKEN (1:1 PURE #FFFFFF BACKGROUND):\n"
                "Design a compact, ultra-crisp circular oxidized antique-bronze & obsidian astrolabe medallion bust token ('hud_fool_token') "
                "engineered for instant high-contrast readability even when scaled down to tiny 14px–28px UI icon size!\n\n"
                "CHARACTER IDENTITY MATCH TO ATTACHED REFERENCE (fool_v8_cand3.png):\n"
                "- Inside a bold, heavy circular oxidized antique-bronze astrolabe outer ring (#c8a258 / #d6b267) engraved ONLY with simple geometric tick-notches and tiny round rivets "
                "(STRICTLY NO Roman numerals like I/II/III/IV/V/VI/IX/XII, NO clock numbers, NO zodiac letters or symbols on the ring!) filled with a deep obsidian (#070a0f) backdrop disc, "
                "render a large, clear chest-and-head close-up portrait bust of the EXACT same mature dark-gothic Fool from the reference image:\n"
                "  * Tousled dark ash-charcoal layered hair (#262c34 to #3f4750), bareheaded (NO hat, NO hood!).\n"
                "  * Calm, dignified semi-realistic 3/4 profile face facing slightly RIGHT with softly shadowed ash-silver eyes (#98a3ab).\n"
                "  * High structured obsidian-slate occult coat collar (#151a1d) and prominent high-contrast aged ivory-parchment multi-folded cravat/scarf (#cfc3a9 — shaded warm ivory, NEVER pure #FFFFFF).\n"
                "  * A restrained curve of tarnished bronze armillary star-ring and subtle misty-teal starlight glow (#6bc8bd) nestled cleanly INSIDE the circular bronze outer bezel.\n\n"
                "STRICT PROHIBITIONS & CUTOUT HYGIENE:\n"
                "- FORBIDDEN: STRICTLY ZERO red/crimson jester hat, ZERO bells, ZERO ruffled Elizabethan clown collar, ZERO grinning joker face, ZERO feathered beret!\n"
                "- Do NOT waste space on a tall skinny chess pedestal; keep the circular medallion bust compact and substantial (occupying ~55%-72% of the 1:1 square) for maximum 15px clarity!\n"
                "- Enclose the entire outer circular bronze medallion rim in a thick solid continuous #090a10 black outer ink contour.\n"
                "- 100% uniform pure flat solid #FFFFFF white studio background ONLY, >=12% empty white margin on ALL 4 sides, ZERO floating exterior sparks/dots, "
                "ZERO text, ZERO letters, ZERO digits, ZERO Roman numerals anywhere on the bronze bezel ring or image!"
            ),
            "scene_check": (
                "Circular oxidized antique-bronze obsidian astrolabe medallion bust token containing the exact dark gothic Fool bust from fool_v8_cand3.png "
                "(bareheaded tousled dark charcoal hair, calm shadowed ash-silver eyes, high obsidian coat collar, folded ivory-parchment cravat, subtle bronze ring & teal glint inside bezel); "
                "ZERO jester hat, ZERO bells, ZERO clown ruff, 100% pure white background, bold black ink outer rim."
            ),
        },
        # 4. deepseek_c08
        {
            "id": "deepseek_c08",
            "group": "fix",
            "title": "DeepSeek 稀有卡 · 希望满溢 (去金角框全出血)",
            "aspect": "4:3",
            "deploy_subdir": "cards",
            "target_size": (480, 360),
            "master_size": (800, 600),
            "webp_quality": 92,
            "is_rgba": False,
            "refs": [{"path": REF_DEEPSEEK_MINI, "bg": None}],
            "qa_refs": [{"path": REF_DEEPSEEK_MINI, "bg": None}],
            "qa_type": "deepseek_c08",
            "prompt": (
                "LUMINOUS ANIME FANTASY CARD ART (NATIVE 4:3 PURE EDGE-TO-EDGE FULL-BLEED — ZERO BORDERS OR CORNER FILIGREE):\n"
                "Chest-up / upper-waist close-up heroic illustration (>=60% canvas subject) of the EXACT 3-head-tall chibi whale-maid girl from the attached character reference sheet:\n"
                "1) Vibrant cobalt-to-icy-cyan wavy hair with her signature curved top ahoge hair tuft, large sparkling sapphire eyes with warm blush, "
                "twin dark-navy whale-fin ears with cyan ribbon bow on her ear, and crisp white ruffled maid headband.\n"
                "2) Exact dark-navy collared maid dress with small navy bow and sapphire gem brooch, crisp white ruffled bib apron clearly displaying "
                "the embroidered dark-navy spouting-whale emblem, and her dark-navy forked whale tail curving visibly behind her side.\n"
                "3) Arms gently outstretched welcoming luminous sapphire-turquoise starry water ribbons beneath a glowing translucent constellation whale arcing through deep midnight indigo cosmic nebula.\n\n"
                "STRICT FULL-BLEED PROHIBITIONS:\n"
                "- 100% EDGE-TO-EDGE FULL-BLEED SCENE ONLY: STRICTLY ZERO gold corner flourishes, ZERO Art Nouveau corner ornaments, ZERO card borders, ZERO outer frames, ZERO text or labels!\n"
                "- Leave 12% unobstructed starry nebula headroom above the curved top ahoge and whale-fin ears so nothing is cropped."
            ),
            "scene_check": (
                "Chibi whale-maid girl matching ref_deepseek_mini.jpg in chest-up close-up (>=60%) with constellation whale and starry water ribbons; "
                "100% full-bleed with ZERO golden corner filigree/scrolls, ZERO border, ZERO text, ahoge & whale ears unclipped."
            ),
        },
        # 5. grok_c04
        {
            "id": "grok_c04",
            "group": "fix",
            "title": "Grok 普卡 · 预支代价 (无英文乱码木刻精修)",
            "aspect": "4:3",
            "deploy_subdir": "cards",
            "target_size": (480, 360),
            "master_size": (800, 600),
            "webp_quality": 92,
            "is_rgba": False,
            "woodcut_pull": True,
            "refs": [{"path": REF_SW03, "bg": None}, {"path": REF_SW06, "bg": None}],
            "qa_refs": [],
            "qa_type": "grok_c04",
            "prompt": (
                f"{CHAR_COMMON_WOODCUT_STYLE}\n\n"
                "STILL-LIFE COMPOSITION (grok_c04 — '预支代价'):\n"
                "- On a dark cracked #090a10 obsidian-wood altar table framed by shadowy iron chain links, arrange a heavy stack of dark crimson, charcoal-black, "
                "and burnished-gold round gambling chips marked solely with a simple geometric circle-with-diagonal-slash emblem.\n"
                "- Directly beside the stacked chips lies an unrolled, charred-edged antique parchment contract scroll stamped at its lower corner with a sculpted dark crimson-and-gold devil-claw wax seal.\n\n"
                "CRITICAL ZERO-TEXT / ZERO-HANDWRITING RULE:\n"
                "- The surface of the scorched parchment scroll MUST contain STRICTLY ZERO handwriting, ZERO calligraphy, ZERO cursive script lines, ZERO Latin/English letters, "
                "ZERO words (never write 'Lorem ipsum', 'Promissory Note', or pseudo-text!), and ZERO numbers!\n"
                "- Leave the parchment surface clean and uninscribed, decorated ONLY with two very faint, sparse geometric star-orbit arc curves and light paper scorch cracks.\n"
                "- STRICTLY ZERO humans, ZERO hands, ZERO borders, ZERO card frames."
            ),
            "scene_check": (
                "Dark #090a10 woodcut still life of stacked crimson-black-gold circle-slash gambling chips beside a charred antique parchment scroll stamped with a crimson-gold claw wax seal; "
                "parchment has ONLY faint geometric star-orbit arc lines and STRICTLY ZERO English/Latin words, handwriting, fake cursive text, or numbers; ZERO humans/hands, ZERO borders."
            ),
        },
    ]

    # 6-15. 10 Major Arcana Dark Gothic Redraws
    arcana_defs = [
        {
            "id": "major_00_fool",
            "title": "0 · 愚者 (暗黑塔罗重绘)",
            "use_fool_ref": True,
            "brief": (
                "0 · THE FOOL — MOODY DARK GOTHIC NIGHT CLIFF WANDERER:\n"
                "- Protagonist MUST match the EXACT mature male wanderer from the FIRST attached reference (fool_v8_cand3.png): "
                "bareheaded tousled ash-charcoal hair, calm shadowed ash-silver eyes, high-collared obsidian-slate occult coat, "
                "aged ivory-parchment multi-folded cravat, leather cross-straps and astrolabe pouch, broad billowing midnight star-chart cloak with tarnished bronze orbits.\n"
                "- Standing poised at the edge of a jagged nocturnal obsidian cliff overlooking misty starlit abyss clouds, "
                "raising his tarnished oxidized-bronze armillary astrolabe lantern staff (soft misty-teal star core #6bc8bd) in one hand and holding an aged ivory-parchment white rose in the other.\n"
                "- Beside his boots in drifting dark mist lurks a subtle pale ash-grey spectral hound/wolf silhouette (dark gothic phantom companion — NOT a cute cartoon puppy!).\n"
                "- STRICTLY DO NOT copy the female character, orange hair, or white dress from claude.png! Keep 10%-12% dark night sky headroom above head and armillary finial."
            ),
            "scene_check": (
                "Dark gothic Fool wanderer matching fool_v8_cand3.png stepping at nocturnal obsidian cliff edge raising oxidized-bronze armillary lantern staff and ivory rose, "
                "with subtle pale ash-grey spectral hound silhouette near boots; ZERO female traits, ZERO sunny yellow sky, ZERO gold corner filigree, ZERO text/numerals."
            ),
        },
        {
            "id": "major_02_priestess",
            "title": "II · 女祭司 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "II · THE HIGH PRIESTESS — OBSIDIAN & DEEP INDIGO SANCTUM:\n"
                "- Enthroned solemnly frontally in layered obsidian-black, deep indigo-slate, and muted silver vestments with a dark silver-hemmed veil "
                "and tarnished bronze-and-silver lunar-horns & moon-disc crown.\n"
                "- Flanked tightly by one dark carved obsidian-black stone pillar on the left and one weathered ash-ivory stone pillar on the right — "
                "BOTH pillars carved ONLY with subtle abstract crescent/full lunar-phase reliefs (STRICTLY ZERO letters 'B' or 'J'!).\n"
                "- Behind her hangs a heavy matte dark pomegranate-crimson and black velvet tapestry curtain.\n"
                "- Resting quietly in her veiled lap is an unrolled dark-bound starry-chart parchment scroll marked ONLY with subtle geometric planetary orbit lines and wax seal "
                "(STRICTLY ZERO 'TORA' text or any letters!).\n"
                "- At her robes' hem over wet obsidian stone gleams a quiet silver crescent moon reflection. Keep 10%-12% dark headroom above lunar crown."
            ),
            "scene_check": (
                "Dark gothic High Priestess in deep indigo-obsidian robes & lunar crown seated between black and weathered-ivory stone pillars before dark pomegranate-black velvet curtain, "
                "holding unrolled star-chart scroll in lap with silver crescent reflection below; STRICTLY ZERO B/J/TORA letters, ZERO gold corner filigree, ZERO numeral II."
            ),
        },
        {
            "id": "major_03_empress",
            "title": "III · 皇后 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "III · THE EMPRESS — TWELVE-STAR DARK VELVET SOVEREIGN:\n"
                "- Poised, regal dark-gothic Empress wearing a delicate tarnished antique-bronze circlet crown of TWELVE muted glowing stars, "
                "draped in heavy folds of matte dark pomegranate-crimson velvet and weathered antique-ivory layered robes.\n"
                "- Reclining solemnly amid low-saturation twilight wheat stalks and brooding nocturnal mist beneath shadowy cypress silhouettes (NO sunny green cartoon meadow!).\n"
                "- Holds an engraved oxidized-bronze imperial scepter upright in one hand, leaning beside a carved heart-shaped dark stone shield embossed solely with "
                "sculpted pomegranate-and-wheat vine relief (STRICTLY ZERO green glowing Venus '♀' symbol and ZERO letters!). Keep 10%-12% dark sky headroom above twelve-star crown."
            ),
            "scene_check": (
                "Dark gothic Empress wearing twelve tarnished-bronze stars crown in dark pomegranate velvet & antique ivory robes amidst twilight wheat & nocturnal mist, "
                "holding bronze scepter beside carved pomegranate-vine stone heart shield; STRICTLY ZERO Venus '♀' symbol, ZERO sunny forest, ZERO corner filigree/numerals."
            ),
        },
        {
            "id": "major_05_hierophant",
            "title": "V · 教皇 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "V · THE HIEROPHANT — OCCULT CATHEDRAL HIGH PRIEST:\n"
                "- Austere dark-occult Hierophant clad in heavy charcoal-obsidian and dark pomegranate-crimson vestments embroidered with tarnished antique gold, "
                "wearing a tall triple-tiered dark gothic crown, enthroned closely between fluted ancient obsidian temple pillars.\n"
                "- Raises his right ringed hand in a solemn occult two-finger blessing gesture while his left hand grips a tall triple-crossed tarnished bronze ceremonial staff.\n"
                "- Resting prominently in the lower foreground across dark carved stone steps lie TWO large crossed antique sanctuary keys (one oxidized bronze, one tarnished iron-silver).\n"
                "- Moody baroque candlelight chiaroscuro, >=60% close-up composition, 10%-12% dark archway headroom above triple crown."
            ),
            "scene_check": (
                "Dark gothic Hierophant in pomegranate-charcoal & tarnished gold vestments with tall triple-tiered gothic crown seated between stone pillars, "
                "raising blessing hand and holding triple-cross bronze staff with two crossed antique keys in foreground; ZERO corner filigree, ZERO text/numerals."
            ),
        },
        {
            "id": "major_09_hermit",
            "title": "IX · 隐士 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "IX · THE HERMIT — NOCTURNAL OBSIDIAN RIDGE SEEKER:\n"
                "- Commanding 3/4 portrait of a solitary weathered Hermit wrapped deeply in heavy layered ash-charcoal & slate wool cloaks and deep cowl, "
                "standing atop a windswept snow-dusted black obsidian mountain ridge above dark abyssal clouds.\n"
                "- One gloved hand leans firmly on a tall gnarled ironwood pilgrim staff while the other holds aloft an ornate tarnished-bronze gothic lantern "
                "enclosing a focused, steady antique-gold & pale-amber six-pointed star flame.\n"
                "- Dramatic chiaroscuro lantern-glow illuminating weathered noble profile and frost-dusted folds; 10%-12% dark night sky headroom above hood and lantern."
            ),
            "scene_check": (
                "Dark gothic hooded Hermit in charcoal robes on snow-dusted obsidian mountain ridge gripping gnarled ironwood staff and holding aloft oxidized-bronze lantern "
                "with six-pointed star flame; deep moody chiaroscuro, ZERO corner filigree, ZERO text/numerals."
            ),
        },
        {
            "id": "major_12_hanged",
            "title": "XII · 倒吊人 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "XII · THE HANGED MAN — SUSPENDED ASTRAL ASCETIC:\n"
                "- Contemplative dark-gothic mystic draped in matte dark slate-indigo and muted dried-crimson traveler robes, "
                "suspended calmly upside-down by a single coarse hemp rope bound around one ankle from a heavy gnarled black obsidian-bark T-shaped deadwood beam "
                "sprouting tiny pale ash-ivory/muted-olive buds along its dark bark.\n"
                "- Both arms rest calmly folded behind the back; calm inverted semi-realistic face surrounded by a restrained tarnished antique-bronze astrolabe ring faint aura "
                "(subtle quiet glow, NO blinding cartoon sunburst, NO pain or gore).\n"
                "- Deep #070a0f chiaroscuro void behind; frame entire T-beam crossbar and inverted head cleanly inside 10%-12% top/bottom margins."
            ),
            "scene_check": (
                "Dark gothic mystic in slate-indigo & muted deep-crimson robes suspended calmly upside-down by one ankle hemp rope from sprouting black T-shaped deadwood beam, "
                "hands behind back and restrained bronze astrolabe halo around head; ZERO gore, ZERO corner filigree, ZERO text/numerals."
            ),
        },
        {
            "id": "major_14_temperance",
            "title": "XIV · 节制 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "XIV · TEMPERANCE — OXIDIZED-WINGED ALCHEMICAL ANGEL:\n"
                "- Solemn dark-gothic angel with sweeping charcoal-ash & tarnished verdigris-copper feathered wings, dressed in weathered aged-ivory parchment robes "
                "marked subtly at the chest with a tarnished bronze triangle sigil.\n"
                "- Stands with one foot on mossy dark obsidian stone and one foot touching a shadowy twilight iris pool flanked by muted slate-violet irises.\n"
                "- Tilts two engraved antique-bronze chalices to pour an unbroken alchemical stream intertwining misty abyss-teal (#63d8cb) and tarnished antique-gold starlight diagonally between the cups.\n"
                "- STRICTLY FORBIDDEN: ZERO bright green daytime valley, ZERO neon rainbow beams, ZERO bright yellow anime sun! Keep deep dark #070a0f nocturnal chiaroscuro."
            ),
            "scene_check": (
                "Dark gothic Temperance angel with charcoal-ash & oxidized copper wings in aged-ivory robes by shadowy twilight iris pool pouring abyss-teal & antique-gold liquid "
                "between two bronze chalices; STRICTLY ZERO bright rainbow/green sunny valley, ZERO corner filigree, ZERO text/numerals."
            ),
        },
        {
            "id": "major_19_sun",
            "title": "XIX · 太阳 (暗黑哥特巴洛克重绘)",
            "use_fool_ref": False,
            "brief": (
                "XIX · THE SUN — DARK GOTHIC BAROQUE CHIAROSCURO SOLAR HERALD:\n"
                "- Reimagine The Sun strictly in MOODY DARK GOTHIC BAROQUE CHIAROSCURO (deep #070a0f obsidian storm shadows anchoring >=30% of the canvas so it integrates smoothly into dark UI — "
                "STRICTLY ZERO bright azure sky, ZERO pastel rainbow glare, ZERO cute smiling cartoon sun face, ZERO laughing anime chibi!):\n"
                "- High amid parted brooding #070a0f obsidian thunderclouds shines a solemn, sculptural ANTIQUE-GOLD RELIEF SOLAR MEDALLION DISC (carved tarnished-gold rays and classical astrological relief — NO cartoon smiley face!) "
                "casting restrained dramatic golden-amber chiaroscuro light shafts downward.\n"
                "- Across shadowed dark-stone garden ramparts and low-saturation antique ochre-gold twilight sunflowers rides a dignified young solar herald wearing a small tarnished-gold leaf crown "
                "astride a noble pale ash-silver warhorse/steed, raising a flowing deep crimson-and-tarnished-gold banner.\n"
                "- Keep 10%-12% dark stormy headroom above the relief sun disc and banner tip; zero borders or corner filigree."
            ),
            "scene_check": (
                "Dark gothic baroque chiaroscuro Sun card: sculptural antique-gold relief sun disc parting dark obsidian thunderclouds casting restrained amber beams over dark stone wall, "
                "muted ochre sunflowers, pale ash-silver steed, and dignified crowned youth raising dark crimson-gold banner; STRICTLY ZERO bright blue sky, ZERO smiling cartoon sun/chibi, ZERO corner filigree/numerals."
            ),
        },
        {
            "id": "major_20_judgment",
            "title": "XX · 审判 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "XX · JUDGEMENT — DARK-WINGED CELESTIAL AWAKENING:\n"
                "- Towering half-body gothic Judgement Archangel with sweeping dark charcoal-and-silver feathered wings emerging dramatically from parted #070a0f obsidian storm clouds "
                "and restrained antique-gold starlight rays, raising a long tarnished-bronze herald trumpet draped with a weathered ivory-parchment cross-banner.\n"
                "- Below in brooding nocturnal sea-fog and dark stone sarcophagi, shrouded pale ash-stone awakened figures lift solemn arms out of cracked stone coffins.\n"
                "- Dramatic Rembrandtesque dark gothic oil & copperplate chiaroscuro; keep 10%-12% dark storm headroom above angel wings and trumpet banner."
            ),
            "scene_check": (
                "Dark gothic dark-feathered Judgement angel emerging from obsidian storm clouds & antique-gold rays blowing bronze cross-banner trumpet over shrouded ash-stone figures rising "
                "from dark fog-wrapped sarcophagi below; ZERO bright daytime clouds, ZERO corner filigree, ZERO text/numerals."
            ),
        },
        {
            "id": "major_21_world",
            "title": "XXI · 世界 (暗黑塔罗重绘)",
            "use_fool_ref": False,
            "brief": (
                "XXI · THE WORLD — GRAND OBSIDIAN-BRONZE ARMILLARY WREATH:\n"
                "- Dominating the 4:3 frame rises a monumental oval laurel-and-armillary cosmic ring forged of dark obsidian leaves and tarnished antique bronze (#b89858), "
                "bound top and bottom with matte dark pomegranate-crimson velvet ribbons against a deep #070a0f starry midnight abyss.\n"
                "- Blending subtly inside the four dark shadowy outer corners (carved faintly out of nocturnal gloom — NEVER forming gold picture-frame corner flourishes!) "
                "appear dark sculptural chiaroscuro reliefs of the four cosmic guardians: lion, bull, eagle, and winged sentinel.\n"
                "- Floating serenely inside the central ring void hovers the Star Dancer draped in translucent deep-indigo and muted antique-gold star-veil scarves, "
                "holding two slender tarnished-bronze star-tipped wands. Keep 10%-12% dark cosmic headroom above the top laurel wreath."
            ),
            "scene_check": (
                "Grand dark obsidian-and-bronze starry laurel armillary wreath bound with matte dark pomegranate ribbons centering Star Dancer in translucent deep-indigo & pale-gold veil "
                "holding two bronze star wands, with dim shadowy relief lion/bull/eagle/angel guardians in dark outer corners; ZERO gold Art Nouveau corner frame, ZERO text/numerals."
            ),
        },
    ]

    for adef in arcana_defs:
        refs = (
            [
                {"path": REF_FOOL_CAND3_OBSIDIAN, "display": "fool_v8_cand3.png"},
                {"path": REF_SW06, "bg": None},
                {"path": REF_CLAUDE, "bg": None},
            ]
            if adef["use_fool_ref"]
            else [{"path": REF_SW06, "bg": None}, {"path": REF_CLAUDE, "bg": None}]
        )
        qa_refs = [{"path": REF_FOOL_CAND3_OBSIDIAN, "display": "fool_v8_cand3.png"}] if adef["use_fool_ref"] else []
        specs.append({
            "id": adef["id"],
            "group": "arcana",
            "title": adef["title"],
            "aspect": "4:3",
            "deploy_subdir": "arcana",
            "target_size": (480, 360),
            "master_size": (800, 600),
            "webp_quality": 92,
            "is_rgba": False,
            "refs": refs,
            "qa_refs": qa_refs,
            "qa_type": "arcana_fool" if adef["use_fool_ref"] else "arcana",
            "prompt": f"{V8_LEGEND_STYLE_LOCK}\n\nCARD BRIEF ({adef['id']} — {adef['title']}):\n{adef['brief']}",
            "scene_check": adef["scene_check"],
        })

    return specs


# ---------------------------------------------------------------------------
# Helpers: Directories, Backups, Budget & JSON State
# ---------------------------------------------------------------------------

def ensure_dirs() -> None:
    for d in (
        OUT_DIR,
        BACKUP_DIR,
        BACKUP_DIR / "events",
        BACKUP_DIR / "enemies",
        BACKUP_DIR / "hud",
        BACKUP_DIR / "cards",
        BACKUP_DIR / "arcana",
        RAW_DIR,
        REJECTED_DIR,
        CUTOUT_PNG_DIR,
        MASTERS_DIR,
        WEBP_DIR,
        WEBP_DIR / "events",
        WEBP_DIR / "enemies",
        WEBP_DIR / "hud",
        WEBP_DIR / "cards",
        WEBP_DIR / "arcana",
        WEBP_FLIPPED_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)


def run_backup() -> None:
    ensure_dirs()
    from PIL import Image  # type: ignore

    specs = build_redraw_specs()
    backup_targets: list[tuple[Path, Path]] = []
    for sp in specs:
        sub = sp["deploy_subdir"]
        sid = sp["id"]
        backup_targets.append((PUBLIC_ASSETS / sub / f"{sid}.webp", BACKUP_DIR / sub / f"{sid}.webp"))
    for eid in FLIP_ENEMY_IDS:
        backup_targets.append((PUBLIC_ASSETS / "enemies" / f"{eid}.webp", BACKUP_DIR / "enemies" / f"{eid}.webp"))

    copied = 0
    preserved = 0
    for src, dst in backup_targets:
        if not src.is_file():
            raise FileNotFoundError(f"Missing production asset to back up: {src}")
        if not dst.is_file():
            shutil.copy2(src, dst)
            copied += 1
            print(f"[BACKUP] {src.relative_to(ROOT)} -> {dst.relative_to(ROOT)}", flush=True)
        else:
            preserved += 1
        # Keep PNG preview copy alongside backup for lossless inspection
        png_dst = dst.with_suffix(".png")
        if not png_dst.is_file():
            with Image.open(dst) as im:
                im.save(png_dst, format="PNG")

    # Pre-bake flattened RGB PNG versions of fool_v8_cand3.png for .venv Vertex AI calls (no PIL in .venv)
    if REF_FOOL_CAND3.is_file():
        with Image.open(REF_FOOL_CAND3) as fim:
            rgba = fim.convert("RGBA")
            for dst_p, bg_rgb in (
                (REF_FOOL_CAND3_WHITE, (255, 255, 255)),
                (REF_FOOL_CAND3_OBSIDIAN, (7, 10, 15)),
            ):
                if not dst_p.is_file():
                    canvas = Image.new("RGBA", rgba.size, bg_rgb + (255,))
                    canvas.alpha_composite(rgba)
                    canvas.convert("RGB").save(dst_p, format="PNG")
    print(f"[BACKUP FINISH] copied={copied} preserved={preserved} total={len(backup_targets)}", flush=True)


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
        "remaining_budget_usd": BUDGET_CAP_USD,
    }


def save_budget_ledger(ledger: dict) -> None:
    ledger["spent_usd"] = round(float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"]), 6)
    ledger["remaining_budget_usd"] = round(max(0.0, BUDGET_CAP_USD - ledger["spent_usd"]), 6)
    ledger["updated_at"] = datetime.now(timezone.utc).isoformat()
    BUDGET_LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def load_gen_records() -> dict[str, dict]:
    if GEN_REPORT_PATH.is_file():
        try:
            data = json.loads(GEN_REPORT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("results"), list):
                return {r["id"]: r for r in data["results"] if isinstance(r, dict) and "id" in r}
        except Exception:
            pass
    return {}


def save_gen_report(specs: list[dict], records_by_id: dict[str, dict], ledger: dict, stopped_reason: str = "") -> None:
    ordered = [records_by_id[s["id"]] for s in specs if s["id"] in records_by_id]
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "concurrency": 1,
        "budget_cap_usd": BUDGET_CAP_USD,
        "spent_usd": ledger["spent_usd"],
        "remaining_budget_usd": ledger["remaining_budget_usd"],
        "total_gen_cost_usd": round(float(ledger["total_gen_cost_usd"]), 6),
        "total_qa_cost_usd": round(float(ledger["total_qa_cost_usd"]), 6),
        "stopped_reason": stopped_reason,
        "total_target": len(specs),
        "generated": sum(1 for r in ordered if r.get("status") == "generated"),
        "qa_failed": [r["id"] for r in ordered if r.get("status") == "qa_failed"],
        "results": ordered,
    }
    GEN_REPORT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# Vertex AI Generation + Strict QA Gate
# ---------------------------------------------------------------------------

class RateLimitPauseError(RuntimeError):
    """Raised when consecutive 429 responses exceed the backoff schedule."""


def is_429_error(exc: Exception) -> bool:
    s = f"{type(exc).__name__}: {exc}"
    return ("429" in s) or ("RESOURCE_EXHAUSTED" in s)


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


def extract_final_image_bytes(resp) -> bytes:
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


def load_ref_bytes_and_mime(ref_cfg: dict) -> tuple[str, bytes, str]:
    """Load pre-baked RGB reference bytes cleanly using stdlib only (.venv has no PIL)."""
    rp: Path = ref_cfg["path"]
    if not rp.is_file():
        raise FileNotFoundError(f"Required reference image missing (run --phase backup first if _ref_fool_cand3): {rp}")
    display_name = ref_cfg.get("display") or rp.name
    ext = rp.suffix.lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/webp" if ext == ".webp" else "image/png")
    return display_name, rp.read_bytes(), mime


def build_prompt_with_retry(spec: dict, attempt: int, last_reason: str) -> str:
    base = spec["prompt"]
    if attempt <= 1:
        return base
    qtype = spec["qa_type"]
    if qtype == "evt_main_chatgpt":
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL ANATOMY FIX: Count arms carefully! She MUST have ONLY TWO (2) ARMS and TWO (2) HANDS TOTAL!\n"
            "- NEVER draw a 3rd hand near her chest or peeking out under a sheer sleeve! Right hand holds the lit wand; left hand cradles the blue cloud puff.\n"
            "- Keep 10%-14% empty top headroom above horns/ahoge, ZERO borders, ZERO text."
        )
    elif qtype == "act3_elite_chariot":
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX 1: EXACTLY TWO (2) ARMS ONLY! Strictly 1 left arm + 1 right arm total (NO 3 or 4 arms!).\n"
            "- CRITICAL FIX 2: Chariot prow & horned driver MUST charge 3/4 FACING LEFT toward the LEFT edge!\n"
            "- CRITICAL FIX 3: 100% PURE FLAT #FFFFFF WHITE BACKGROUND ONLY with >=10% empty margin on all 4 sides, ZERO detached floating sparks, solid thick #090a10 ink outline around everything!"
        )
    elif qtype == "hud_fool_token":
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX: Match the EXACT bareheaded dark charcoal-haired, ash-silver-eyed Fool bust in obsidian high-collar coat & ivory folded cravat from fool_v8_cand3.png!\n"
            "- STRICTLY NO jester hat, NO bells, NO clown ruff, NO smile! Decorate the circular bronze outer ring ONLY with plain geometric ticks and round rivets — "
            "STRICTLY ZERO Roman numerals (no I, II, III, IV, V, VI, IX, XII), ZERO clock digits, ZERO letters! Bold #090a10 outer ink outline on 100% pure #FFFFFF white backdrop, >=12% white margin."
        )
    elif qtype == "deepseek_c08":
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX: REMOVE ALL corner ornaments, gold corner flourishes, scrollwork, frames, and borders! Pure 100% full-bleed cosmic illustration edge-to-edge!\n"
            "- Keep chibi whale-maid chest-up >=60%, matching ref_deepseek_mini.jpg faithfully with 12% dark cosmic headroom above ahoge/ears."
        )
    elif qtype == "grok_c04":
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL TEXT REMOVAL FIX: The parchment scroll MUST have ZERO handwriting, ZERO cursive squiggles, ZERO English/Latin words, ZERO letters, ZERO numbers!\n"
            "- Paint the aged parchment clean with ONLY two faint circular star-orbit arc lines and scorched edges beside the claw wax seal and stacked chips! ZERO borders, ZERO hands/humans."
        )
    else:
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX 1: STRICTLY ZERO gold corner flourishes, ZERO Art Nouveau corner ornaments, ZERO card borders/frames!\n"
            "- CRITICAL FIX 2: STRICTLY ZERO Roman numerals, ZERO letters or words (no B, J, TORA, Venus symbol, etc.) anywhere in the image!\n"
            "- CRITICAL FIX 3: MOODY DARK GOTHIC PAINTERLY CHIAROSCURO ONLY (deep #070a0f shadows, tarnished bronze, aged ivory — NO sunny blue sky, NO rainbow, NO bright anime cartoon smile), >=60% subject, 10%-12% top headroom."
        )
    return base + esc


def run_v9_qa(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qtype = spec["qa_type"]
    parts: list = []
    qa_refs = spec.get("qa_refs") or []
    for qr in qa_refs:
        _, qb, qmime = load_ref_bytes_and_mime(qr)
        parts.append(types_mod.Part.from_bytes(data=qb, mime_type=qmime))
    parts.append(types_mod.Part.from_bytes(data=img_bytes, mime_type="image/png"))

    ref_note = (
        "Image 1 is the reference sheet/character; Image 2 is the generated candidate to inspect."
        if qa_refs
        else "Inspect the attached generated candidate image."
    )

    if qtype == "evt_main_chatgpt":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 4:3 event illustration for '{spec['id']}'.\n"
            f"Expected scene: {spec['scene_check']}\n"
            "Count EVERY visible arm and hand VERY carefully (check shoulders, chest, sleeves, wand hand, cloud hand).\n"
            "Return JSON ONLY with exact keys:\n"
            '{"arm_count": int, "matches_character_sheet": bool, "no_text_or_border": bool, "unclipped": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if arm_count == 2 (reject 3 or more arms/hands!), matches_character_sheet=true (dragon horns, silver wavy hair+ahoge, lilac eyes, white high-collar gown+detached sleeves, dragon wings, blue cloud puff, altar table & artifacts), no_text_or_border=true, unclipped=true (horns/ahoge cleanly below top edge)."
        )
    elif qtype == "act3_elite_chariot":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 1:1 monster sprite for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Count EVERY visible arm/gauntlet VERY carefully on the charioteer torso.\n"
            "Return JSON ONLY with exact keys:\n"
            '{"arm_count": int, "facing_left": bool, "pure_white_bg": bool, "no_detached_sparks": bool, "unclipped": bool, "matches_woodcut_style": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if arm_count == 2 (reject 3 or 4 arms!), facing_left=true (chariot prow & charioteer face/charge toward LEFT edge), pure_white_bg=true (100% solid flat #FFFFFF outside, zero floor shadow/ground), no_detached_sparks=true (zero floating disconnected sparks/droplets), unclipped=true (all wheels, blades, horns, whip inside white margins), matches_woodcut_style=true (bold dark #090a10 ink outline around everything)."
        )
    elif qtype == "hud_fool_token":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 1:1 HUD medallion token for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Compare the bust inside the medallion directly against Image 1 (fool_v8_cand3.png), AND zoom closely onto the outer circular bronze ring to verify ZERO Roman numerals (I, II, III, IV, V, VI, VII, VIII, IX, X, XI, XII), ZERO numbers, and ZERO letters!\n"
            "Return JSON ONLY with exact keys:\n"
            '{"matches_v8_dark_fool": bool, "no_jester_hat_or_bells": bool, "pure_white_bg": bool, "no_text": bool, "unclipped": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if matches_v8_dark_fool=true (bareheaded tousled dark charcoal hair, calm shadowed face/eyes, high dark coat collar & aged ivory folded cravat inside circular oxidized-bronze ring), no_jester_hat_or_bells=true (strictly NO jester hat, NO bells, NO clown ruff, NO feathered beret), pure_white_bg=true (100% flat #FFFFFF backdrop, bold closed #090a10 outer rim, zero floor shadow or detached dots), no_text=true (STRICTLY ZERO Roman numerals like XII/III/VI, ZERO digits, ZERO letters anywhere on the bronze bezel ring or image!), unclipped=true (12% white margins)."
        )
    elif qtype == "deepseek_c08":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 4:3 anime card illustration for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Check EVERY corner carefully for any thin gold corner filigree/scrolls.\n"
            "Return JSON ONLY with exact keys:\n"
            '{"matches_character_sheet": bool, "is_bust_closeup": bool, "has_any_border_or_corner_filigree": bool, "has_text": bool, "cropped": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if matches_character_sheet=true (blue whale-maid matching Image 1, whale-fin ears, spouting-whale bib apron, whale tail, constellation whale), is_bust_closeup=true (>=60% canvas subject), has_any_border_or_corner_filigree=false (ZERO gold corner ornaments or frames!), has_text=false, cropped=false (ahoge, ears, hands, whale tail intact)."
        )
    elif qtype == "grok_c04":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 4:3 dark woodcut card illustration for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Zoom closely into the parchment scroll and inspect for ANY letters, words, cursive script lines, or numbers!\n"
            "Return JSON ONLY with exact keys:\n"
            '{"has_any_text_or_letters": bool, "woodcut_style_match": bool, "has_human_or_hand": bool, "has_border": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if has_any_text_or_letters=false (REJECT if ANY handwritten words, cursive pseudo-text squiggles, 'Lorem ipsum', 'Promissory Note', English/Latin letters, or numbers appear on the parchment scroll! Note: pure geometric circle-slash symbols on the round chips are allowed), woodcut_style_match=true (bold dark #090a10 woodcut engraving), has_human_or_hand=false, has_border=false."
        )
    else:
        extra_fool = (
            " Also verify against Image 1 (fool_v8_cand3.png) that the protagonist matches the exact dark-gothic male Fool (tousled ash-charcoal hair, obsidian coat, ivory cravat, broad star-chart cloak, armillary staff, white rose; NOT female!)."
            if qtype == "arcana_fool"
            else ""
        )
        extra_key = '"matches_v8_dark_fool": bool, ' if qtype == "arcana_fool" else ""
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 4:3 dark gothic tarot card illustration for '{spec['id']}' ({spec['title']}).\n"
            f"Expected scene: {spec['scene_check']}{extra_fool}\n"
            "Inspect all 4 corners for any gold corner filigree, and inspect pillars/scrolls/shields for ANY letters or symbols (B, J, TORA, ♀, Roman numerals).\n"
            "Return JSON ONLY with exact keys:\n"
            f'{{"matches_tarot_arcana": bool, "matches_dark_gothic_style": bool, {extra_key}"has_any_border_or_corner_filigree": bool, '
            '"has_any_text_or_letters": bool, "too_bright_cartoon": bool, "unclipped": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if matches_tarot_arcana=true, matches_dark_gothic_style=true (moody dark obsidian chiaroscuro, tarnished bronze, aged ivory painterly/copperplate gothic look), "
            "has_any_border_or_corner_filigree=false (ZERO frames, ZERO corner scrollwork!), has_any_text_or_letters=false (ZERO Roman numerals, ZERO letters like B/J/TORA or ♀ symbol!), "
            "too_bright_cartoon=false (REJECT sunny azure skies, fluorescent rainbows, cute smiling cartoon faces, bright anime gacha eyes!), unclipped=true (crowns/staffs/halos/wreath cleanly inside top margin)."
        )

    parts.append(qa_prompt)
    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=parts,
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

    if qtype == "evt_main_chatgpt":
        strict = (
            bool(parsed.get("passed"))
            and parsed.get("arm_count") == 2
            and bool(parsed.get("matches_character_sheet"))
            and bool(parsed.get("no_text_or_border"))
            and bool(parsed.get("unclipped"))
        )
    elif qtype == "act3_elite_chariot":
        strict = (
            bool(parsed.get("passed"))
            and parsed.get("arm_count") == 2
            and bool(parsed.get("facing_left"))
            and bool(parsed.get("pure_white_bg"))
            and bool(parsed.get("no_detached_sparks"))
            and bool(parsed.get("unclipped"))
            and bool(parsed.get("matches_woodcut_style"))
        )
    elif qtype == "hud_fool_token":
        strict = (
            bool(parsed.get("passed"))
            and bool(parsed.get("matches_v8_dark_fool"))
            and bool(parsed.get("no_jester_hat_or_bells"))
            and bool(parsed.get("pure_white_bg"))
            and bool(parsed.get("no_text"))
            and bool(parsed.get("unclipped"))
        )
    elif qtype == "deepseek_c08":
        strict = (
            bool(parsed.get("passed"))
            and bool(parsed.get("matches_character_sheet"))
            and bool(parsed.get("is_bust_closeup"))
            and (not bool(parsed.get("has_any_border_or_corner_filigree")))
            and (not bool(parsed.get("has_text")))
            and (not bool(parsed.get("cropped")))
        )
    elif qtype == "grok_c04":
        strict = (
            bool(parsed.get("passed"))
            and (not bool(parsed.get("has_any_text_or_letters")))
            and bool(parsed.get("woodcut_style_match"))
            and (not bool(parsed.get("has_human_or_hand")))
            and (not bool(parsed.get("has_border")))
        )
    else:
        strict = (
            bool(parsed.get("passed"))
            and bool(parsed.get("matches_tarot_arcana"))
            and bool(parsed.get("matches_dark_gothic_style"))
            and (not bool(parsed.get("has_any_border_or_corner_filigree")))
            and (not bool(parsed.get("has_any_text_or_letters")))
            and (not bool(parsed.get("too_bright_cartoon")))
            and bool(parsed.get("unclipped"))
        )
        if qtype == "arcana_fool":
            strict = strict and bool(parsed.get("matches_v8_dark_fool"))

    parsed["passed"] = strict
    return parsed, qa_usage


def run_gen(args) -> int:
    for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(_k, None)

    from google import genai  # type: ignore
    from google.genai import types  # type: ignore

    ensure_dirs()
    specs = build_redraw_specs()
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None
    if sel_ids:
        known = {s["id"] for s in specs}
        unknown = sel_ids - known
        if unknown:
            raise ValueError(f"Unknown --ids: {sorted(unknown)}")
        target_specs = [s for s in specs if s["id"] in sel_ids]
    else:
        target_specs = specs

    ledger = load_budget_ledger()
    records_by_id = load_gen_records()
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    print(
        f"=== v9 Art Cleanup Generator | concurrency=1 | targets={len(target_specs)} | "
        f"spent=${ledger['spent_usd']:.4f} / ${BUDGET_CAP_USD:.2f} ===",
        flush=True,
    )

    for idx, spec in enumerate(target_specs):
        iid = spec["id"]
        out_path = RAW_DIR / f"{iid}.png"
        prev_rec = records_by_id.get(iid)

        if not args.force and out_path.is_file() and out_path.stat().st_size > 10_000:
            print(f"[{idx+1}/{len(target_specs)}] SKIP existing {out_path.name}", flush=True)
            continue

        if args.force and out_path.is_file():
            ts = int(time.time())
            shutil.move(str(out_path), str(REJECTED_DIR / f"{iid}_prev_{ts}.png"))

        loaded_refs = [load_ref_bytes_and_mime(r) for r in spec["refs"]]
        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        item_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        item_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        final_rec: dict | None = None
        last_reason = ""
        budget_stopped = False
        rate_limited_paused = False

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
                    f"[BUDGET STOP] spent=${spent:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}",
                    flush=True,
                )
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt = build_prompt_with_retry(spec, attempt_num, last_reason)
            print(
                f"[{idx+1}/{len(target_specs)}] {iid} attempt {attempt_num}/{MAX_QA_ATTEMPTS} "
                f"aspect={spec['aspect']} refs={[n for n, _, _ in loaded_refs]} spent=${spent:.4f}",
                flush=True,
            )

            try:
                content_parts = [
                    types.Part.from_bytes(data=b, mime_type=m)
                    for _, b, m in loaded_refs
                ] + [prompt_txt]

                def do_gen():
                    ledger["total_gen_calls"] = int(ledger.get("total_gen_calls", 0)) + 1
                    return client.models.generate_content(
                        model=GEN_MODEL,
                        contents=content_parts,
                        config=types.GenerateContentConfig(
                            response_modalities=["IMAGE"],
                            image_config=types.ImageConfig(
                                aspect_ratio=spec["aspect"],
                                image_size="1K",
                                output_mime_type="image/png",
                            ),
                        ),
                    )

                resp = call_with_429_backoff(do_gen, label=f"{iid} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage_meta = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage_meta)
                item_gen_cost += att_gen_cost
                ledger["total_gen_cost_usd"] = float(ledger["total_gen_cost_usd"]) + att_gen_cost

                qa_attempt += 1
                ledger["total_qa_calls"] = int(ledger.get("total_qa_calls", 0)) + 1
                qa, qa_usage = run_v9_qa(client, types, img_bytes, spec, on_429=on_429_event)

                item_qa_cost += qa_usage["cost_usd"]
                ledger["total_qa_cost_usd"] = float(ledger["total_qa_cost_usd"]) + qa_usage["cost_usd"]
                save_budget_ledger(ledger)

                passed = bool(qa.get("passed"))
                last_reason = str(qa.get("reason", ""))[:240]
                attempt_logs.append({
                    "attempt": qa_attempt,
                    "refs": [n for n, _, _ in loaded_refs],
                    "bytes": len(img_bytes),
                    "gen_cost_usd": att_gen_cost,
                    "qa_usage": qa_usage,
                    "qa": qa,
                })
                print(
                    f"  -> Gen OK ({len(img_bytes)} B, gen=${att_gen_cost:.4f}, qa=${qa_usage['cost_usd']:.4f}, "
                    f"total=${ledger['spent_usd']:.4f}), QA pass={passed}: {last_reason}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "id": iid,
                        "group": spec["group"],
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
                rej_path = REJECTED_DIR / f"{iid}_rej_attempt{qa_attempt}.png"
                rej_path.write_bytes(img_bytes)
                save_budget_ledger(ledger)
                if qa_attempt < MAX_QA_ATTEMPTS:
                    time.sleep(INTER_CALL_PAUSE_SEC)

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
                "group": spec["group"],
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
            save_gen_report(specs, records_by_id, ledger, stopped_reason="budget_cap" if budget_stopped else "rate_limit_429")
            return 2 if rate_limited_paused else 1

        if final_rec is None:
            final_rec = {
                "id": iid,
                "group": spec["group"],
                "title": spec["title"],
                "status": "qa_failed" if attempt_logs else "error_failed",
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
        save_gen_report(specs, records_by_id, ledger)
        if idx < len(target_specs) - 1:
            time.sleep(INTER_CALL_PAUSE_SEC)

    print(
        f"[FINISH GEN] spent=${ledger['spent_usd']:.4f} / ${BUDGET_CAP_USD:.2f} | "
        f"gen_calls={ledger['total_gen_calls']} qa_calls={ledger['total_qa_calls']} 429s={ledger['total_429_events']}",
        flush=True,
    )
    return 0


# ---------------------------------------------------------------------------
# Phase 3 & 4: Post-Processing, Flip & Comparison Sheets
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


def subtle_woodcut_obsidian_pull(im):
    """Exact shadow-floor pull toward #090a10 from process_v5_plan3.py for A-tier woodcut cards."""
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    weight = np.clip((24.0 - luma) / 24.0, 0.0, 1.0) * 0.45
    target = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    out = arr * (1.0 - weight[:, :, None]) + target[None, None, :] * weight[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def process_white_bg_cutout_v9(
    *,
    aid: str,
    src_path: Path,
    out_png: Path,
    out_webp: Path,
    target_size: int,
    mode: str,
) -> dict:
    """
    White-backdrop flood-fill + enclosed-hole punch + #141918 pre/post edge decontamination.
    Reuses the exact flood-fill logic of process_enemy_monsters.py + post-resample trim of process_v5_hud_fool.py.
    """
    import numpy as np  # type: ignore
    from PIL import Image, ImageFilter  # type: ignore

    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    from process_enemy_monsters import find_enclosed_holes, flood_exterior_mask, remove_stray_specks  # type: ignore

    im0 = Image.open(src_path).convert("RGB")
    norm_size = 1024
    im = im0.resize((norm_size, norm_size), Image.Resampling.LANCZOS) if im0.size != (norm_size, norm_size) else im0

    arr = np.asarray(im, dtype=np.float32)
    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)

    white_cand = (c_min > 232.0) & ((c_max - c_min) < 24.0)
    barrier_u8 = (~white_cand).astype(np.uint8) * 255
    barrier_closed = (
        Image.fromarray(barrier_u8, mode="L")
        .filter(ImageFilter.MaxFilter(5))
        .filter(ImageFilter.MinFilter(5))
    )
    closed_white = np.asarray(barrier_closed, dtype=np.uint8) < 128

    bg_ext = flood_exterior_mask(closed_white)
    aa_cand = (c_min > 205.0) & ((c_max - c_min) < 26.0)
    bg_expand1 = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand1) > 127) & aa_cand)

    holes_mask = find_enclosed_holes(arr, c_min, c_max, bg_ext, min_hole_area=8 if mode == "monster" else 48)
    bg_mask = bg_ext | holes_mask
    bg_expand_holes = Image.fromarray(bg_mask.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_mask = bg_mask | ((np.asarray(bg_expand_holes) > 127) & aa_cand)

    fg_raw = ~bg_mask
    fg_clean, specks_removed = remove_stray_specks(
        fg_raw,
        min_speck_area=55 if mode == "monster" else 75,
        keep_largest_only=(mode == "token"),
    )

    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.82))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    decontam = np.array(DECONTAM_RGB, dtype=np.float32)
    edge_blend = np.clip((0.97 - alpha) / 0.97, 0.0, 1.0) ** 1.1
    rgb = arr * (1.0 - edge_blend[..., None] * 0.95) + decontam * (edge_blend[..., None] * 0.95)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise RuntimeError(f"{aid}: empty foreground mask")
    y0, y1 = max(0, int(ys.min()) - 2), min(norm_size, int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(norm_size, int(xs.max()) + 3)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    cw, ch = cropped.size
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    if mode == "monster":
        # Bottom-center aligned 512x512 matching process_enemy_monsters.py
        max_w, max_h, bottom_margin = 472, 468, 16
        scale = min(max_w / cw, max_h / ch)
        nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        px = (target_size - nw) // 2
        py = target_size - bottom_margin - nh
        if py < 12:
            py = max(8, (target_size - nh) // 2)
        canvas.paste(resized, (px, py))
    else:
        # Centered 256x256 token maximizing small-size 14-28px clarity (occupancy ~55%-72%)
        max_dim = 228
        scale = min(max_dim / cw, max_dim / ch)
        nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        px = (target_size - nw) // 2
        py = (target_size - nh) // 2
        canvas.paste(resized, (px, py))

    # Post-resample #141918 decontamination on semi-transparent boundary to guarantee white_edge_ratio == 0.0
    out_arr = np.asarray(canvas, dtype=np.float32).copy()
    out_a = out_arr[:, :, 3] / 255.0
    semi = (out_a > 0.0) & (out_a < 0.88)
    if semi.any():
        bright_rim = semi & ((out_arr[:, :, 0] > 165) & (out_arr[:, :, 1] > 165) & (out_arr[:, :, 2] > 165))
        rem_mix = np.clip((0.88 - out_a) / 0.88, 0.0, 1.0)
        mix = np.where(bright_rim, 1.0, rem_mix * 0.85)
        for c in range(3):
            out_arr[:, :, c] = np.where(semi, out_arr[:, :, c] * (1.0 - mix) + decontam[c] * mix, out_arr[:, :, c])

    out_u8 = np.clip(out_arr, 0, 255).astype(np.uint8)
    out_u8[:2, :, 3] = 0
    out_u8[-2:, :, 3] = 0
    out_u8[:, :2, 3] = 0
    out_u8[:, -2:, 3] = 0
    final_im = Image.fromarray(out_u8, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=92, method=6)

    rec = audit_rgba_webp(aid, out_webp)
    rec["specks_removed"] = specks_removed
    rec["holes_pixels"] = int(holes_mask.sum())
    return rec


def audit_rgba_webp(aid: str, webp_path: Path) -> dict:
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    with Image.open(webp_path) as chk:
        rgba = chk.convert("RGBA")
        arr = np.asarray(rgba)
        a = arr[:, :, 3]
        corners = [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])]
        occ = float((a > 16).mean())
        semi = (a > 16) & (a < 215)
        edge_luma = (
            float((0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])[semi].mean())
            if semi.any()
            else 0.0
        )
        white_edge_ratio = (
            float(((arr[:, :, 0] > 210) & (arr[:, :, 1] > 210) & (arr[:, :, 2] > 210) & semi).sum())
            / max(1, int(semi.sum()))
        )
    return {
        "id": aid,
        "size": list(rgba.size),
        "mode": "RGBA",
        "bytes": webp_path.stat().st_size,
        "corners_alpha": corners,
        "occupancy": round(occ, 4),
        "occupancy_pct": round(occ * 100.0, 2),
        "edge_mean_luma": round(edge_luma, 2),
        "white_edge_ratio": round(white_edge_ratio, 4),
        "webp_path": str(webp_path),
    }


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


def run_flip(args) -> int:
    ensure_dirs()
    run_backup()
    from PIL import Image  # type: ignore

    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None
    targets = [eid for eid in FLIP_ENEMY_IDS if (sel_ids is None or eid in sel_ids)]

    flip_records: dict[str, dict] = {}
    for eid in targets:
        if eid == "act2_elite_emperor":
            raise RuntimeError("Safety block: act2_elite_emperor MUST NEVER be flipped or touched!")
        bak_p = BACKUP_DIR / "enemies" / f"{eid}.webp"
        if not bak_p.is_file():
            raise FileNotFoundError(f"Missing enemy backup: {bak_p}")
        with Image.open(bak_p) as im:
            rgba = im.convert("RGBA")
            flipped = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if flipped.size != (512, 512):
                flipped = flipped.resize((512, 512), Image.Resampling.LANCZOS)
            out_png = CUTOUT_PNG_DIR / f"{eid}_flipped.png"
            out_webp = WEBP_FLIPPED_DIR / f"{eid}.webp"
            flipped.save(out_png, format="PNG")
            flipped.save(out_webp, format="WEBP", quality=93, method=6)
        rec = audit_rgba_webp(eid, out_webp)
        assert rec["size"] == [512, 512], f"{eid}: unexpected size {rec['size']}"
        assert max(rec["corners_alpha"]) == 0, f"{eid}: corner alpha nonzero {rec['corners_alpha']}"
        flip_records[eid] = rec
        print(
            f"[FLIP] {eid:20s} -> 512x512 RGBA ({rec['bytes']//1024:3d} KB) | "
            f"occ={rec['occupancy_pct']:.1f}% corners={rec['corners_alpha']}",
            flush=True,
        )

    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8")) if AUDIT_PATH.is_file() else {}
    audit["flipped_enemies"] = flip_records
    audit["updated_at"] = datetime.now(timezone.utc).isoformat()
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def compose_fixes_comparison_sheet(post_records: dict[str, dict], flip_records: dict[str, dict]) -> Path:
    from PIL import Image, ImageDraw, ImageOps  # type: ignore

    w, h = 2360, 1780
    sheet = Image.new("RGBA", (w, h), OBSIDIAN_BG + (255,))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(28)
    f_sec = _load_cjk_font(18)
    f_lbl = _load_cjk_font(14)
    f_sm = _load_cjk_font(12)

    draw.text(
        (32, 18),
        "《AI 塔罗尖塔》v9 穿帮修复 / 愚者棋子 / 卡面净化 / 4 怪朝左翻转 前后对比总览",
        fill=(228, 212, 178, 255),
        font=f_title,
    )
    draw.text(
        (32, 56),
        "纯黑曜底 #0c1211 实机校验 | 检查：ChatGPT 双臂、战车双臂+朝左、愚者棋子 128/28/15px 小图清晰度、DeepSeek 去金角框、Grok 去英文、4 怪镜像朝左",
        fill=(166, 182, 178, 255),
        font=f_sec,
    )

    # Section 1: 5 API-fixed items (3 top row + 2 bottom row + Fool token scale panel)
    y_s1 = 96
    draw.text((32, y_s1), "一、5 项穿帮与卡面修复（左：旧版 Backup | 右：v9 修复版）", fill=(184, 152, 88, 255), font=f_sec)
    y_cards = y_s1 + 32

    fix_items = [
        ("evt_main_chatgpt", "1. evt_main_chatgpt (仅2臂校验)", "events", (296, 222)),
        ("act3_elite_chariot", "2. act3_elite_chariot (2臂+朝左)", "enemies", (240, 240)),
        ("deepseek_c08", "4. deepseek_c08 (去金角框全出血)", "cards", (296, 222)),
        ("grok_c04", "5. grok_c04 (去英文乱码+木刻)", "cards", (296, 222)),
    ]

    # Row 1: 3 wide cards (evt_main_chatgpt, deepseek_c08, grok_c04)
    row1 = [fix_items[0], fix_items[2], fix_items[3]]
    box_w = 740
    box_h = 286
    gap_x = 34
    for i, (fid, title, sub, (tw, th)) in enumerate(row1):
        bx = 32 + i * (box_w + gap_x)
        by = y_cards
        draw.rectangle([bx, by, bx + box_w, by + box_h], fill=(17, 23, 22, 255), outline=(88, 102, 98, 180), width=1)
        draw.text((bx + 12, by + 8), title, fill=(236, 224, 198, 255), font=f_lbl)
        bak_p = BACKUP_DIR / sub / f"{fid}.webp"
        new_p = WEBP_DIR / sub / f"{fid}.webp"
        if bak_p.is_file():
            with Image.open(bak_p) as im:
                fit = ImageOps.contain(im.convert("RGBA"), (tw, th), Image.Resampling.LANCZOS)
                sheet.alpha_composite(fit, (bx + 20, by + 36))
                draw.rectangle([bx + 20, by + 36, bx + 20 + fit.width, by + 36 + fit.height], outline=(146, 94, 88, 200), width=1)
                draw.text((bx + 20, by + 262), "旧版 Before", fill=(214, 134, 128, 255), font=f_sm)
        if new_p.is_file():
            with Image.open(new_p) as im:
                fit = ImageOps.contain(im.convert("RGBA"), (tw, th), Image.Resampling.LANCZOS)
                nx = bx + 20 + tw + 24
                sheet.alpha_composite(fit, (nx, by + 36))
                draw.rectangle([nx, by + 36, nx + fit.width, by + 36 + fit.height], outline=(99, 216, 203, 220), width=2)
                rec = post_records.get(fid, {})
                sz = rec.get("size", [])
                kb = rec.get("bytes", 0) // 1024
                draw.text((nx, by + 262), f"v9 After ({sz[0]}x{sz[1]}, {kb}KB)", fill=(140, 224, 168, 255), font=f_sm)

    # Row 2: act3_elite_chariot (left half) + hud_fool_token with 128/28/15px strip (right half)
    y_r2 = y_cards + box_h + 18
    r2_h = 340
    # Left box: act3_elite_chariot (w=940)
    cx = 32
    cw = 940
    draw.rectangle([cx, y_r2, cx + cw, y_r2 + r2_h], fill=(17, 23, 22, 255), outline=(88, 102, 98, 180), width=1)
    draw.text((cx + 12, y_r2 + 8), "2. act3_elite_chariot — 从 4臂朝右 -> 仅 2 臂 (缰绳+能链鞭) + 3/4 朝左", fill=(236, 224, 198, 255), font=f_lbl)
    for label, wp, ox, ocol in [
        ("旧版 Before (4臂朝右)", BACKUP_DIR / "enemies" / "act3_elite_chariot.webp", 40, (146, 94, 88, 200)),
        ("v9 After (2臂朝左)", WEBP_DIR / "enemies" / "act3_elite_chariot.webp", 360, (99, 216, 203, 220)),
    ]:
        draw.text((cx + ox, y_r2 + 34), label, fill=(214, 134, 128, 255) if "旧版" in label else (140, 224, 168, 255), font=f_sm)
        if wp.is_file():
            with Image.open(wp) as im:
                sp = im.convert("RGBA").resize((260, 260), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sp, (cx + ox, y_r2 + 54))
                draw.rectangle([cx + ox, y_r2 + 54, cx + ox + 260, y_r2 + 314], outline=ocol, width=1)
    ch_rec = post_records.get("act3_elite_chariot", {})
    if ch_rec:
        draw.text(
            (cx + 660, y_r2 + 90),
            f"512×512 RGBA\n{ch_rec.get('bytes', 0)//1024} KB\nocc = {ch_rec.get('occupancy_pct')}%\nwE = {ch_rec.get('white_edge_ratio')}\ncorners = {ch_rec.get('corners_alpha')}",
            fill=(168, 218, 188, 255),
            font=f_lbl,
        )

    # Right box: hud_fool_token + fool_v8_cand3 ref + 128/28/15px inspection
    tx = cx + cw + 24
    tw_box = w - 32 - tx
    draw.rectangle([tx, y_r2, tx + tw_box, y_r2 + r2_h], fill=(17, 23, 22, 255), outline=(99, 216, 203, 200), width=1)
    draw.text((tx + 12, y_r2 + 8), "3. hud_fool_token — 废除旧版红金小丑帽，统一为 v8 暗黑哥特愚者古铜星仪棋子 (含 128/28/15px 小尺寸实测)", fill=(236, 224, 198, 255), font=f_lbl)

    token_tiles = [
        ("参考: fool_v8_cand3", REF_FOOL_CAND3, tx + 24, 210),
        ("旧版 (红金小丑)", BACKUP_DIR / "hud" / "hud_fool_token.webp", tx + 264, 210),
        ("v9 After (256px)", WEBP_DIR / "hud" / "hud_fool_token.webp", tx + 504, 210),
    ]
    for lbl, p, px, sz in token_tiles:
        draw.text((px, y_r2 + 36), lbl, fill=(184, 152, 88, 255) if "参考" in lbl else ((214, 134, 128, 255) if "旧版" in lbl else (140, 224, 168, 255)), font=f_sm)
        if p.is_file():
            with Image.open(p) as im:
                sp = im.convert("RGBA").resize((sz, sz), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sp, (px, y_r2 + 56))
                draw.rectangle([px, y_r2 + 56, px + sz, y_r2 + 56 + sz], outline=(76, 94, 88, 170), width=1)

    # Small scale verification strip: 128px, 28px, 15px
    sx_strip = tx + 744
    draw.text((sx_strip, y_r2 + 36), "小尺寸辨识检验 (#0c1211):", fill=(138, 232, 218, 255), font=f_sm)
    tok_new = WEBP_DIR / "hud" / "hud_fool_token.webp"
    if tok_new.is_file():
        with Image.open(tok_new) as im:
            rgba_tok = im.convert("RGBA")
            # 128px
            t128 = rgba_tok.resize((128, 128), Image.Resampling.LANCZOS)
            sheet.alpha_composite(t128, (sx_strip, y_r2 + 64))
            draw.rectangle([sx_strip, y_r2 + 64, sx_strip + 128, y_r2 + 192], outline=(92, 108, 104, 150), width=1)
            draw.text((sx_strip + 38, y_r2 + 198), "128px", fill=(180, 192, 188, 255), font=f_sm)
            # 28px
            t28 = rgba_tok.resize((28, 28), Image.Resampling.LANCZOS)
            sheet.alpha_composite(t28, (sx_strip + 160, y_r2 + 86))
            draw.rectangle([sx_strip + 158, y_r2 + 84, sx_strip + 190, y_r2 + 116], outline=(92, 108, 104, 150), width=1)
            draw.text((sx_strip + 156, y_r2 + 122), "28px (地图)", fill=(180, 192, 188, 255), font=f_sm)
            # 15px
            t15 = rgba_tok.resize((15, 15), Image.Resampling.LANCZOS)
            sheet.alpha_composite(t15, (sx_strip + 166, y_r2 + 154))
            draw.rectangle([sx_strip + 164, y_r2 + 152, sx_strip + 183, y_r2 + 171], outline=(92, 108, 104, 150), width=1)
            draw.text((sx_strip + 156, y_r2 + 176), "15px (HUD)", fill=(180, 192, 188, 255), font=f_sm)

    tk_rec = post_records.get("hud_fool_token", {})
    if tk_rec:
        draw.text(
            (tx + 504, y_r2 + 276),
            f"256×256 RGBA | occ={tk_rec.get('occupancy_pct')}% | wE={tk_rec.get('white_edge_ratio')} | corners={tk_rec.get('corners_alpha')}",
            fill=(140, 224, 168, 255),
            font=f_sm,
        )

    # Section 2: 4 Flipped Enemies + Untouched act2_elite_emperor Reference
    y_s2 = y_r2 + r2_h + 24
    draw.text((32, y_s2), "二、零成本水平翻转 4 只朝右敌人 -> 朝左迎战玩家（严禁触碰 act2_elite_emperor）", fill=(184, 152, 88, 255), font=f_sec)
    y_f = y_s2 + 32
    f_box_w = 442
    f_box_h = 330
    f_gap = 18

    for idx, eid in enumerate(FLIP_ENEMY_IDS):
        fx = 32 + idx * (f_box_w + f_gap)
        draw.rectangle([fx, y_f, fx + f_box_w, y_f + f_box_h], fill=(17, 23, 22, 255), outline=(88, 102, 98, 180), width=1)
        draw.text((fx + 10, y_f + 8), f"{FLIP_ENEMY_TITLES[eid]} ({eid})", fill=(236, 224, 198, 255), font=f_sm)
        old_e = BACKUP_DIR / "enemies" / f"{eid}.webp"
        new_e = WEBP_FLIPPED_DIR / f"{eid}.webp"
        if old_e.is_file():
            with Image.open(old_e) as im:
                sheet.alpha_composite(im.convert("RGBA").resize((196, 196), Image.Resampling.LANCZOS), (fx + 14, y_f + 42))
                draw.rectangle([fx + 14, y_f + 42, fx + 210, y_f + 238], outline=(146, 94, 88, 180), width=1)
                draw.text((fx + 14, y_f + 244), "Before (朝右)", fill=(214, 134, 128, 255), font=f_sm)
        if new_e.is_file():
            with Image.open(new_e) as im:
                sheet.alpha_composite(im.convert("RGBA").resize((196, 196), Image.Resampling.LANCZOS), (fx + 228, y_f + 42))
                draw.rectangle([fx + 228, y_f + 42, fx + 424, y_f + 238], outline=(99, 216, 203, 220), width=2)
                draw.text((fx + 228, y_f + 244), "Flipped (←朝左)", fill=(140, 224, 168, 255), font=f_sm)
        frec = flip_records.get(eid, {})
        if frec:
            draw.text((fx + 14, y_f + 276), f"512×512 RGBA | {frec.get('bytes', 0)//1024}KB | occ={frec.get('occupancy_pct')}%", fill=(168, 184, 180, 255), font=f_sm)

    # 5th slot: untouched act2_elite_emperor
    ex = 32 + 4 * (f_box_w + f_gap)
    ew = w - 32 - ex
    draw.rectangle([ex, y_f, ex + ew, y_f + f_box_h], fill=(17, 23, 22, 255), outline=(184, 152, 88, 180), width=1)
    draw.text((ex + 10, y_f + 8), "对照组（未触碰）: act2_elite_emperor", fill=(214, 178, 103, 255), font=f_sm)
    if ANCHOR_EMPEROR_ENEMY.is_file():
        with Image.open(ANCHOR_EMPEROR_ENEMY) as im:
            sheet.alpha_composite(im.convert("RGBA").resize((230, 230), Image.Resampling.LANCZOS), (ex + (ew - 230) // 2, y_f + 42))
    draw.text((ex + 14, y_f + 278), "保持原文件未动 · 本来即朝左", fill=(184, 152, 88, 255), font=f_sm)

    final_h = y_f + f_box_h + 28
    sheet = sheet.crop((0, 0, w, final_h))
    SHEET_FIXES_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET_FIXES_PATH, format="PNG")
    return SHEET_FIXES_PATH


def compose_arcana_comparison_sheet(post_records: dict[str, dict]) -> Path:
    from PIL import Image, ImageDraw, ImageOps  # type: ignore

    w, h = 2360, 1980
    sheet = Image.new("RGBA", (w, h), OBSIDIAN_BG + (255,))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(28)
    f_sec = _load_cjk_font(18)
    f_lbl = _load_cjk_font(14)
    f_sm = _load_cjk_font(12)

    draw.text(
        (32, 18),
        "《AI 塔罗尖塔》v9 大阿卡纳 10 张暗黑哥特重绘前后对比总览（对齐 v8 愚者与传说 4 牌暗调）",
        fill=(228, 212, 178, 255),
        font=f_title,
    )
    draw.text(
        (32, 56),
        "2 列 × 5 行：旧版亮色二游/金角框 (Before) vs v9 暗黑哥特半写实全出血 (After 800×600 / 480×360) + 底部 fool_idle & legend_* 风格锚点同框",
        fill=(166, 182, 178, 255),
        font=f_sec,
    )

    arcana_titles = {
        "major_00_fool": "0 · 愚者 (对齐 fool_v8_cand3)",
        "major_02_priestess": "II · 女祭司 (无 B/J/TORA)",
        "major_03_empress": "III · 皇后 (无 ♀)",
        "major_05_hierophant": "V · 教皇",
        "major_09_hermit": "IX · 隐士",
        "major_12_hanged": "XII · 倒吊人",
        "major_14_temperance": "XIV · 节制 (去彩虹绿谷)",
        "major_19_sun": "XIX · 太阳 (暗黑巴洛克明暗)",
        "major_20_judgment": "XX · 审判",
        "major_21_world": "XXI · 世界 (无金角框)",
    }

    cols = 2
    col_w = 1134
    col_gap = 28
    row_h = 284
    row_gap = 14
    y_start = 98
    tw, th = 296, 222

    for idx, aid in enumerate(ARCANA_IDS):
        col = idx % cols
        row = idx // cols
        x = 32 + col * (col_w + col_gap)
        y = y_start + row * (row_h + row_gap)
        draw.rectangle([x, y, x + col_w, y + row_h], fill=(17, 23, 22, 255), outline=(82, 98, 92, 180), width=1)
        draw.text((x + 12, y + 8), f"{idx+1:02d}. {arcana_titles[aid]} ({aid})", fill=(236, 224, 198, 255), font=f_lbl)

        bak_p = BACKUP_DIR / "arcana" / f"{aid}.webp"
        new_master = MASTERS_DIR / f"{aid}.png"
        new_webp = WEBP_DIR / "arcana" / f"{aid}.webp"

        # Before
        x1 = x + 16
        draw.text((x1, y + 30), "旧版 Before", fill=(214, 134, 128, 255), font=f_sm)
        if bak_p.is_file():
            with Image.open(bak_p) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x1, y + 48))
                draw.rectangle([x1, y + 48, x1 + tw, y + 48 + th], outline=(146, 94, 88, 200), width=1)

        # After
        x2 = x1 + tw + 22
        draw.text((x2, y + 30), "v9 After (800×600)", fill=(140, 224, 168, 255), font=f_sm)
        if new_master.is_file():
            with Image.open(new_master) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x2, y + 48))
                draw.rectangle([x2, y + 48, x2 + tw, y + 48 + th], outline=(99, 216, 203, 220), width=2)

        # 1/4 thumbnail + stats
        x3 = x2 + tw + 22
        draw.text((x3, y + 30), "1/4 缩略 (120×90)", fill=(207, 195, 169, 255), font=f_sm)
        if new_webp.is_file():
            with Image.open(new_webp) as im:
                sheet.paste(im.convert("RGB").resize((120, 90), Image.Resampling.LANCZOS), (x3, y + 52))
                draw.rectangle([x3, y + 52, x3 + 120, y + 142], outline=(99, 216, 203, 180), width=1)
        rec = post_records.get(aid, {})
        b_st = rec.get("before", {})
        a_st = rec.get("after", {})
        draw.text(
            (x3, y + 158),
            f"旧版 dark<20: {b_st.get('dark_lt20_pct', '-')}% | p50={b_st.get('luma_p5_p25_p50_p75_p95', ['-']*5)[2]}\n"
            f"v9   dark<20: {a_st.get('dark_lt20_pct', '-')}% | p50={a_st.get('luma_p5_p25_p50_p75_p95', ['-']*5)[2]}\n"
            f"WebP: {rec.get('size', [])} {rec.get('bytes', 0)//1024}KB",
            fill=(168, 184, 180, 255),
            font=f_sm,
        )

    # Bottom Strip: Style Anchors (fool_idle + 4 legend_* + sword_06)
    y_anc = y_start + 5 * (row_h + row_gap) + 12
    draw.text(
        (32, y_anc),
        "风格一致性锚点同框：fool_idle (v8愚者) + legend_chariot / emperor / death / tower (v8传说) + v5_43_sword_06",
        fill=(184, 152, 88, 255),
        font=f_sec,
    )
    y_strip = y_anc + 32
    anc_items = [("fool_idle (v8愚者)", ANCHOR_FOOL_IDLE)] + [(cid, p) for cid, p in ANCHOR_LEGEND_CARDS] + [("sword_06 (暗黑基准)", REF_SW06)]
    aw = 360
    ah = 220
    agap = 26
    for i, (albl, ap) in enumerate(anc_items):
        ax = 32 + i * (aw + agap)
        draw.rectangle([ax, y_strip, ax + aw, y_strip + ah + 32], fill=(17, 23, 22, 255), outline=(140, 120, 82, 180), width=1)
        draw.text((ax + 10, y_strip + 6), albl, fill=(214, 178, 103, 255), font=f_sm)
        if ap.is_file():
            with Image.open(ap) as im:
                fit = ImageOps.contain(im.convert("RGBA"), (aw - 16, ah - 8), Image.Resampling.LANCZOS)
                sheet.alpha_composite(fit, (ax + (aw - fit.width) // 2, y_strip + 28 + (ah - fit.height) // 2))

    final_h = y_strip + ah + 56
    sheet = sheet.crop((0, 0, w, final_h))
    SHEET_ARCANA_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET_ARCANA_PATH, format="PNG")
    return SHEET_ARCANA_PATH


def run_post(args) -> int:
    ensure_dirs()
    run_backup()
    from PIL import Image, ImageOps  # type: ignore

    specs = build_redraw_specs()
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None

    audit_data = json.loads(AUDIT_PATH.read_text(encoding="utf-8")) if AUDIT_PATH.is_file() else {}
    post_records: dict[str, dict] = audit_data.get("redraw_records", {})
    failures: list[str] = []

    for sp in specs:
        sid = sp["id"]
        if sel_ids is not None and sid not in sel_ids:
            continue
        raw_p = RAW_DIR / f"{sid}.png"
        if not raw_p.is_file():
            failures.append(f"Missing raw image: {raw_p}")
            continue

        sub = sp["deploy_subdir"]
        out_webp = WEBP_DIR / sub / f"{sid}.webp"

        if sp["is_rgba"]:
            out_png = CUTOUT_PNG_DIR / f"{sid}.png"
            rec = process_white_bg_cutout_v9(
                aid=sid,
                src_path=raw_p,
                out_png=out_png,
                out_webp=out_webp,
                target_size=sp["target_size"][0],
                mode=sp["cutout_mode"],
            )
            occ_lo, occ_hi = sp["occ_range"]
            ok = (
                rec["size"] == list(sp["target_size"])
                and max(rec["corners_alpha"]) == 0
                and rec["white_edge_ratio"] == 0.0
                and occ_lo <= rec["occupancy"] <= occ_hi
            )
            if not ok:
                failures.append(f"{sid} RGBA audit failed: {rec}")
            print(
                f"[POST RGBA {'OK' if ok else 'FAIL'}] {sid:20s} -> {rec['size']} ({rec['bytes']//1024:3d} KB) | "
                f"occ={rec['occupancy_pct']:.2f}% (target {int(occ_lo*100)}-{int(occ_hi*100)}%) | "
                f"wE={rec['white_edge_ratio']} corners={rec['corners_alpha']}",
                flush=True,
            )
            post_records[sid] = rec
        else:
            src = Image.open(raw_p).convert("RGB")
            mw, mh = sp["master_size"]
            tw, th = sp["target_size"]
            master = ImageOps.fit(src, (mw, mh), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
            if sp.get("woodcut_pull"):
                master = subtle_woodcut_obsidian_pull(master)
            out_master = MASTERS_DIR / f"{sid}.png"
            master.save(out_master, format="PNG")
            final_im = master.resize((tw, th), Image.Resampling.LANCZOS) if (tw, th) != (mw, mh) else master
            final_im.save(out_webp, format="WEBP", quality=sp["webp_quality"], method=6)

            bak_p = BACKUP_DIR / sub / f"{sid}.webp"
            before_st = compute_rgb_stats(bak_p) if bak_p.is_file() else {}
            after_st = compute_rgb_stats(out_webp)
            ok = after_st["size"] == [tw, th] and after_st["mode"] == "RGB"
            if not ok:
                failures.append(f"{sid} RGB audit failed: {after_st}")
            rec = {
                "id": sid,
                "size": after_st["size"],
                "mode": after_st["mode"],
                "bytes": after_st["bytes"],
                "before": before_st,
                "after": after_st,
                "master_path": str(out_master),
                "webp_path": str(out_webp),
            }
            post_records[sid] = rec
            print(
                f"[POST RGB {'OK' if ok else 'FAIL'}]  {sid:20s} -> {tw}x{th} ({after_st['bytes']//1024:3d} KB) | "
                f"luma={after_st['luma_p5_p25_p50_p75_p95']} dark<20={after_st['dark_lt20_pct']}%",
                flush=True,
            )

    flip_records = audit_data.get("flipped_enemies", {})
    s1 = compose_fixes_comparison_sheet(post_records, flip_records)
    s2 = compose_arcana_comparison_sheet(post_records)
    print(f"[SHEET 1] {s1}", flush=True)
    print(f"[SHEET 2] {s2}", flush=True)

    audit_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    audit_data["redraw_records"] = post_records
    audit_data["failures"] = failures
    audit_data["sheets"] = {"fixes": str(s1), "arcana": str(s2)}
    AUDIT_PATH.write_text(json.dumps(audit_data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[POST FINISH] processed={len(post_records)} failures={len(failures)}", flush=True)
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# Phase 5: Deploy Verified Assets
# ---------------------------------------------------------------------------

def run_deploy(args) -> int:
    ensure_dirs()
    from PIL import Image  # type: ignore

    specs = build_redraw_specs()
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None

    deployed: list[dict] = []
    for sp in specs:
        sid = sp["id"]
        if sel_ids is not None and sid not in sel_ids:
            continue
        sub = sp["deploy_subdir"]
        src_w = WEBP_DIR / sub / f"{sid}.webp"
        dst_w = PUBLIC_ASSETS / sub / f"{sid}.webp"
        if not src_w.is_file():
            raise FileNotFoundError(f"Missing processed WebP for deploy: {src_w}")
        shutil.copy2(src_w, dst_w)
        with Image.open(dst_w) as im:
            assert list(im.size) == list(sp["target_size"]), f"{sid} deployed size mismatch: {im.size}"
        deployed.append({"id": sid, "dst": str(dst_w), "bytes": dst_w.stat().st_size, "size": list(sp["target_size"])})
        print(f"[DEPLOY] {sid:20s} -> {dst_w.relative_to(ROOT)} ({dst_w.stat().st_size//1024} KB)", flush=True)

    for eid in FLIP_ENEMY_IDS:
        if sel_ids is not None and eid not in sel_ids:
            continue
        if eid == "act2_elite_emperor":
            raise RuntimeError("Safety block: act2_elite_emperor MUST NEVER be touched!")
        src_w = WEBP_FLIPPED_DIR / f"{eid}.webp"
        dst_w = PUBLIC_ASSETS / "enemies" / f"{eid}.webp"
        if not src_w.is_file():
            raise FileNotFoundError(f"Missing flipped enemy WebP for deploy: {src_w}")
        shutil.copy2(src_w, dst_w)
        with Image.open(dst_w) as im:
            assert list(im.size) == [512, 512], f"{eid} deployed size mismatch: {im.size}"
        deployed.append({"id": eid, "dst": str(dst_w), "bytes": dst_w.stat().st_size, "size": [512, 512]})
        print(f"[DEPLOY FLIP] {eid:15s} -> {dst_w.relative_to(ROOT)} ({dst_w.stat().st_size//1024} KB)", flush=True)

    audit_data = json.loads(AUDIT_PATH.read_text(encoding="utf-8")) if AUDIT_PATH.is_file() else {}
    audit_data["deployed_at"] = datetime.now(timezone.utc).isoformat()
    audit_data["deployed_to_production"] = True
    audit_data["deployed_files"] = deployed
    AUDIT_PATH.write_text(json.dumps(audit_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DEPLOY FINISH] total deployed={len(deployed)}", flush=True)
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="v9 Art Cleanup, Flip & Major Arcana Dark Gothic Pipeline")
    parser.add_argument("--phase", choices=["backup", "gen", "post", "flip", "deploy"], required=True)
    parser.add_argument("--ids", default="", help="Optional comma-separated asset IDs")
    parser.add_argument("--force", action="store_true", help="Force regeneration even if raw image exists")
    args = parser.parse_args()

    if args.phase == "backup":
        run_backup()
        return 0
    if args.phase == "gen":
        return run_gen(args)
    if args.phase == "post":
        return run_post(args)
    if args.phase == "flip":
        return run_flip(args)
    if args.phase == "deploy":
        return run_deploy(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
