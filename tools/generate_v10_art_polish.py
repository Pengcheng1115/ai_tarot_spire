#!/usr/bin/env python3
"""
v10 Art Polish Pipeline (AI Tarot Spire).

Phases:
  --phase gen    : Sequential Vertex AI generation + VLM QA (concurrency=1, $2.00 cap) in .venv python
  --phase post   : Post-process raw outputs -> masters/, cutout_png/, webp/ + build overview/compare sheets (system python)
  --phase deploy : Copy verified WebPs from webp/ -> prototype/public/assets/ (ONLY after visual inspection; originals already backed up)

Strict boundaries:
- Budget cap: $2.00 tracked persistently in 美术母版/美术收尾_v10/v10_budget_ledger.json
- Before every gen call: if spent_usd + 0.085 > 2.00 -> halt cleanly.
- Concurrency = 1, 2.0s pause between calls, 429 backoff [30, 60, 90, 120, 120, 120]s (not counted as QA retry).
- Max 3 QA attempts per asset.
"""

from __future__ import annotations

import argparse
import base64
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
PUBLIC_ASSETS = ROOT / "prototype" / "public" / "assets"
BACKUP_V10_DIR = ROOT / "美术母版" / "_archive_build_cleanup" / "v10_pre_polish_backup"

OUT_DIR = ROOT / "美术母版" / "美术收尾_v10"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
MASTERS_DIR = OUT_DIR / "masters"
WEBP_DIR = OUT_DIR / "webp"

BUDGET_LEDGER_PATH = OUT_DIR / "v10_budget_ledger.json"
GEN_REPORT_PATH = OUT_DIR / "v10_gen_report.json"
POST_AUDIT_PATH = OUT_DIR / "v10_post_audit.json"

SHEET_MONSTERS_PATH = OUT_DIR / "2026-11-22_24种普通怪独立立绘总览.png"
SHEET_FIXES_PATH = OUT_DIR / "2026-11-22_4张去字重画前后对比.png"

V5_RAW_LEGACY = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "raw"
SW3_REF = V5_RAW_LEGACY / "v5_raw_sword_03.png"
SW6_REF = V5_RAW_LEGACY / "v5_raw_sword_06.png"
REF_GLM = ROOT / "美术母版" / "标准人设参考" / "upload_lite" / "ref_glm.jpg"
REF_KIMI = ROOT / "美术母版" / "标准人设参考" / "upload_lite" / "ref_kimi.jpg"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 2.00
PRECALL_BUFFER_USD = 0.085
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

SUIT_ACCENTS = {
    "sword": "icy steel-cyan (#7cd4ef) wind-edge glints, cold tarnished steel, slate-indigo shadows",
    "cup": "luminous abyss-teal (#63d8cb) spectral water/mist sheen, oxidized bronze, dark sea-slate",
    "wand": "glowing ember-orange (#efa05e) furnace/cinder firelight, charred obsidian bark, scorched iron",
    "coin": "burnished forged-brass (#b8cc6e / #d6b267) pentacle metal, weathered basalt stone, heavy chains",
}

MONSTER_STYLE_LOCK = (
    "DARK GOTHIC-TAROT WOODCUT CEL-PAINTED MONSTER SPRITE (2D GAME CHARACTER ART): "
    "Rich dark gothic-tarot woodcut and flat 3-tone cel-painted creature/sentinel matching dark Tarot engraving aesthetics "
    "(bold confident #090a10 carved ink linework, crisp straight hatching in shadows, deep #090a10 obsidian blacks, muted slate midtones, and sharp suit highlights). "
    "SILHOUETTE SEALING REQUIREMENT (CRITICAL): Every outer edge AND interior bright edge of the entire creature, armor, cloak, weapon, bone, horn, and fabric "
    "MUST be enclosed by a crisp, continuous, thick #090a10 dark ink outline (NEVER leave un-outlined white bone, white cloth, or white glow bleeding into the backdrop!). "
    "Shade all pale bone, skulls, porcelain, cloth, or pale metal in warm antique parchment (#bfb39b), ash-grey (#8d959e), or suit tint — NEVER flat paper-white (#FFFFFF) inside the body. "
    "Substantial, imposing full-body silhouette filling roughly 60%-76% of the canvas width/height, posed in dynamic three-quarter battle stance facing slightly LEFT toward the player, "
    "with at least 10% clean empty white margin on ALL 4 edges (top, bottom, left, right — zero clipped horns, weapons, capes, or feet!). "
    "ANATOMY & HYGIENE MANDATE: Strictly coherent anatomy (ONLY 2 arms/hands or natural creature limbs — ZERO extra arms, ZERO extra hands, ZERO mutated fingers!). "
    "BACKGROUND & ISOLATION (STRICTLY MANDATORY): "
    "Isolated on a 100% pure flat solid #FFFFFF white studio background ONLY — "
    "ZERO cast floor shadow, ZERO ground plane, ZERO pedestal or rubble base, ZERO dark vignette, ZERO sky or environment, "
    "ZERO detached floating dust/sparks/droplets/rocks separated from the creature, ZERO border, ZERO frame, ZERO Roman numerals, ZERO text or letters anywhere."
)

# Full 24 normal monsters table (12 kept + 12 new) for overview sheet
NORMAL_MONSTERS_24: list[tuple[str, int, str, str, str, str, bool]] = [
    # (enemy_id, act, suit, zh_name, webp_filename, role_tag, is_new)
    ("act1_sword_three", 1, "sword", "逆位宝剑三", "act1_norm_sword.webp", "旧图保留 · 黑羽渡鸦剑士", False),
    ("act1_sword_ace",   1, "sword", "逆位宝剑 A", "act1_sword_ace.webp", "本轮新绘 · 失衡盲刃构装", True),
    ("act1_cup_three",   1, "cup",   "逆位圣杯三", "act1_norm_cup.webp",   "旧图保留 · 假面迷雾术士", False),
    ("act1_cup_two",     1, "cup",   "逆位圣杯二", "act1_cup_two.webp",   "本轮新绘 · 背裂双面陶偶", True),
    ("act1_wand_ace",    1, "wand",  "逆位权杖 A", "act1_norm_wand.webp",  "旧图保留 · 鹿角熔岩枯树", False),
    ("act1_wand_two",    1, "wand",  "逆位权杖二", "act1_wand_two.webp",  "本轮新绘 · 城垛锁杖哨兵", True),
    ("act1_coin_two",    1, "coin",  "逆位星币二", "act1_norm_coin.webp",  "旧图保留 · 蝠翼天平石像鬼", False),
    ("act1_coin_three",  1, "coin",  "逆位星币三", "act1_coin_three.webp", "本轮新绘 · 拙石垒墙工匠", True),

    ("act2_sword_seven", 2, "sword", "逆位宝剑七", "act2_norm_sword.webp", "旧图保留 · 潜行行囊盗贼", False),
    ("act2_sword_four",  2, "sword", "逆位宝剑四", "act2_sword_four.webp", "本轮新绘 · 惊眠石棺骑士", True),
    ("act2_cup_five",    2, "cup",   "逆位圣杯五", "act2_norm_cup.webp",   "旧图保留 · 双角蝠翼倾杯魔", False),
    ("act2_cup_six",     2, "cup",   "逆位圣杯六", "act2_cup_six.webp",   "本轮新绘 · 旧梦铜镜花蕾偶", True),
    ("act2_wand_five",   2, "wand",  "逆位权杖五", "act2_norm_wand.webp",  "旧图保留 · 牛角双火杖狂魔", False),
    ("act2_wand_six",    2, "wand",  "逆位权杖六", "act2_wand_six.webp",  "本轮新绘 · 断冠残旗执旗傀儡", True),
    ("act2_coin_four",   2, "coin",  "逆位星币四", "act2_norm_coin.webp",  "旧图保留 · 龟壳重甲星币巨像", False),
    ("act2_coin_seven",  2, "coin",  "逆位星币七", "act2_coin_seven.webp", "本轮新绘 · 焦枯金穗铁镰傀儡", True),

    ("act3_sword_ten",   3, "sword", "逆位宝剑十", "act3_norm_sword.webp", "旧图保留 · 满身插剑骸骨剑灵", False),
    ("act3_sword_eight", 3, "sword", "逆位宝剑八", "act3_sword_eight.webp", "本轮新绘 · 断带囚笼盲女剑影", True),
    ("act3_cup_nine",    3, "cup",   "逆位圣杯九", "act3_norm_cup.webp",   "旧图保留 · 触手歪冠虚空主教", False),
    ("act3_cup_eight",   3, "cup",   "逆位圣杯八", "act3_cup_eight.webp", "本轮新绘 · 徘徊灯篙渡水幽旅", True),
    ("act3_wand_ten",    3, "wand",  "逆位权杖十", "act3_norm_wand.webp",  "旧图保留 · 背负十火刺巨魔", False),
    ("act3_wand_eight",  3, "wand",  "逆位权杖八", "act3_wand_eight.webp", "本轮新绘 · 失控炎箭石像弩隼", True),
    ("act3_coin_ten",    3, "coin",  "逆位星币十", "act3_norm_coin.webp",  "旧图保留 · 齿轮锁链重装守卫", False),
    ("act3_coin_nine",   3, "coin",  "逆位星币九", "act3_coin_nine.webp", "本轮新绘 · 铜笼鹰隼贵族算师", True),
]


def build_v10_specs() -> list[dict]:
    specs: list[dict] = [
        # ---------------- Batch 1: 4 Text-Cleanup In-Place Redraws (via preclean_<id>.png) ----------------
        {
            "id": "glm_c08",
            "group": "fix_card",
            "title": "智谱 GLM 稀有卡 · 终审判决 (无字预遮罩局部重绘)",
            "aspect": "4:3",
            "deploy_subdir": "cards",
            "target_size": (480, 360),
            "master_size": (800, 600),
            "webp_quality": 92,
            "is_rgba": False,
            "refs": [MASTERS_DIR / "preclean_glm_c08.png"],
            "qa_refs": [REF_GLM],
            "qa_type": "fix_anime_card",
            "scene_check": (
                "Preserves exact composition, character likeness (matching ref_glm: jet-black straight hair, violet-blue eyes, wolf ears, white maid headband with black eye-mask, twin silver bell bow, Gothic maid dress, wolf tail), "
                "luminous silver magic circle & scales on left, black book cradled in left arm, 5 glowing ice-blue daggers, starry #090a10 night. "
                "CRITICAL: ZERO letters/text anywhere — NO 'Z', NO 'GLM', NO 'Model' on book cover, hair bow, collar bow, sleeve, or waist!"
            ),
            "prompt": (
                "IN-PLACE SEAMLESS ARTWORK CLEANUP & RESTORATION (NATIVE 4:3 FULL-BLEED — ZERO LETTERS OR TEXT):\n"
                "Use the attached pre-cleaned illustration as your EXACT base image. Keep 98% of the composition, character face, violet eyes, hair, pose, outfit, glowing scales, magic circle, 5 floating blue daggers, and starry cosmos IDENTICAL.\n"
                "ONLY seamlessly repaint and refine the small smoothed-out areas where letters used to be:\n"
                "1) On the black hardcover book held against her chest: paint clean textured dark black leather with ONLY the minimalist silver diamond-line geometric filigree frame — STRICTLY ZERO letters, ZERO 'Z', ZERO 'GLM', ZERO 'Model'!\n"
                "2) On her hair ribbon bow (right side), collar bow, right sleeve cuff, and lower skirt ribbon: replace the smoothed badge spots with simple small unlettered silver diamond gems and tiny bows.\n"
                "3) Keep the glowing magic circle composed purely of clean geometric concentric rings, triangles, and stars — NO pseudo-letters or 'Z' glyphs inside the runes!\n"
                "4) Strictly TWO (2) arms and TWO (2) normal hands, ZERO card borders, ZERO text anywhere."
            ),
        },
        {
            "id": "kimi_c08",
            "group": "fix_card",
            "title": "Kimi 稀有卡 · 苍蓝月蚀 (无字预遮罩局部重绘)",
            "aspect": "4:3",
            "deploy_subdir": "cards",
            "target_size": (480, 360),
            "master_size": (800, 600),
            "webp_quality": 92,
            "is_rgba": False,
            "refs": [MASTERS_DIR / "preclean_kimi_c08.png"],
            "qa_refs": [REF_KIMI],
            "qa_type": "fix_anime_card",
            "scene_check": (
                "Preserves exact composition, character likeness (matching ref_kimi: silver-white hair with pale blue streaks, lavender-grey eyes, white lace headband with silver crescent & rainbow prism, navy capelet with gold music staves & moons), "
                "sapphire-ringed lunar eclipse backdrop, luminous blue-white water waves & musical notes. "
                "CRITICAL: ZERO letters/text anywhere — NO 'K K K' on waist chain, NO 'K' on collar bow or hair ribbon!"
            ),
            "prompt": (
                "IN-PLACE SEAMLESS ARTWORK CLEANUP & RESTORATION (NATIVE 4:3 FULL-BLEED — ZERO LETTERS OR 'K'):\n"
                "Use the attached pre-cleaned illustration as your EXACT base image. Keep 98% of the composition, character face, eyes, silver-white hair, rainbow prism, pose, glowing sapphire lunar eclipse, swirling water waves, and golden music staves IDENTICAL.\n"
                "ONLY seamlessly repaint and refine the small smoothed-out areas where 'K' charms used to be:\n"
                "1) Along her waist chain (beside the silver treble clef & crescent moon): hang ONLY small round silver pearls, four-point stars, and tiny silver crescent charms — STRICTLY ZERO metal 'K' charms (NO 'K K K')!\n"
                "2) On her dark navy collar bow center and her headband dark navy ribbon: paint plain round silver pearl/crescent medallions with ZERO letters!\n"
                "3) Strictly TWO (2) arms and TWO (2) normal hands, ZERO card borders, ZERO letters or text anywhere."
            ),
        },
        {
            "id": "kimi_c14",
            "group": "fix_card",
            "title": "Kimi 稀有卡 · 渊海归寂 (无字预遮罩局部重绘)",
            "aspect": "4:3",
            "deploy_subdir": "cards",
            "target_size": (480, 360),
            "master_size": (800, 600),
            "webp_quality": 92,
            "is_rgba": False,
            "refs": [MASTERS_DIR / "preclean_kimi_c14.png"],
            "qa_refs": [REF_KIMI],
            "qa_type": "fix_anime_card",
            "scene_check": (
                "Preserves exact composition, character likeness (matching ref_kimi: silver-white hair with pale blue streaks, calm lavender eyes, white lace headband with crescent rainbow prism, starry music-staff capelet, silver flute at waist), "
                "symmetrical half-body amid deep sapphire starlight, rainbow diagonal shafts & water ribbons. "
                "CRITICAL: ZERO letters/text anywhere — NO 'K K K' on waist chain, NO black 'K' tag near flute, NO 'K' on collar or hair bow!"
            ),
            "prompt": (
                "IN-PLACE SEAMLESS ARTWORK CLEANUP & RESTORATION (NATIVE 4:3 FULL-BLEED — ZERO LETTERS OR 'K'):\n"
                "Use the attached pre-cleaned illustration as your EXACT base image. Keep 98% of the composition, symmetrical half-body pose, face, eyes, silver-white hair, rainbow prism, silver transverse flute, starry music-staff capelet, and glowing water ribbons IDENTICAL.\n"
                "ONLY seamlessly repaint and refine the small smoothed-out areas where 'K' letters used to be:\n"
                "1) Along her waist chain: hang ONLY small silver pearls, tiny crescent moons, and music-note charms — STRICTLY ZERO metal 'K' charms!\n"
                "2) Remove the lower-right black rectangular 'K' tag beside the flute completely, smoothly extending the white ruffled skirt folds across that spot.\n"
                "3) Keep the collar bow and hair ribbon center decorated with plain silver pearls/moons ONLY (ZERO 'K' letters anywhere!).\n"
                "4) Strictly TWO (2) arms and TWO (2) normal hands, ZERO card borders, ZERO letters or text anywhere."
            ),
        },
        {
            "id": "act2_elite_emperor",
            "group": "fix_enemy",
            "title": "Act 2 精英 · 逆位皇帝·铁律 (无字预遮罩局部重绘)",
            "aspect": "1:1",
            "deploy_subdir": "enemies",
            "target_size": (512, 512),
            "webp_quality": 93,
            "is_rgba": True,
            "refs": [MASTERS_DIR / "preclean_act2_elite_emperor.png"],
            "qa_refs": [],
            "qa_type": "fix_emperor_enemy",
            "scene_check": (
                "Preserves exact dark gothic woodcut Clockwork Inquisitor-Emperor sprite standing 3/4 facing LEFT on 100% pure flat #FFFFFF white background "
                "(iron-crowned helm with glowing ember T-visor, ram-horn pauldron, clockwork gears & furnace grille chest, upright ember-caged pole-halberd in left hand, chained square basalt tablet in right hand). "
                "CRITICAL: Stone tablet has ZERO letters, ZERO pseudo-Latin words, ZERO lines of text — clean cracked dark slate basalt only!"
            ),
            "prompt": (
                "IN-PLACE SEAMLESS MONSTER SPRITE CLEANUP (1:1 PURE SOLID #FFFFFF WHITE STUDIO BACKGROUND):\n"
                "Use the attached pre-cleaned dark gothic woodcut sprite as your EXACT base image. Keep 98% of the Emperor automaton silhouette, 3/4 LEFT-facing pose, armor, ram-skull pauldron, clockwork chestplate, glowing ember-caged halberd, and 100% pure solid #FFFFFF white background IDENTICAL.\n"
                "ONLY seamlessly refine the smoothed-out face of the square stone tablet dangling from iron chains in his right hand (lower-left):\n"
                "- Render the tablet surface as plain, weathered dark charcoal basalt stone with simple vertical/diagonal stone cracks, 4 corner iron rivets, and ONE clean empty geometric carved circle border — "
                "STRICTLY ZERO written text, ZERO horizontal text lines, ZERO alphabet letters, ZERO pseudo-Latin words, ZERO runes on the tablet!\n"
                "- Keep thick #090a10 black outer ink outline around everything, ZERO floor shadow, ZERO detached sparks, >=10% pure white margin on all 4 edges."
            ),
        },
    ]

    # ---------------- Batch 2: 12 New Normal Monsters ----------------
    # Put the two same-suit encounter pairs FIRST (act2_sword_four, act2_cup_six) so they are guaranteed!
    normal_defs = [
        {
            "id": "act2_sword_four",
            "act": 2,
            "suit": "sword",
            "title": "Act 2 逆位宝剑四 · 惊眠石棺断剑骑士",
            "brief": (
                "Sleepless Crypt-Sarcophagus Knight Effigy (MUST look completely distinct from a hooded thief with backpack!): "
                "a solemn pale weathered limestone-and-tarnished-steel armored effigy knight jolting upright half-emerged from a heavy cracked carved grey stone sarcophagus slab tilted on end behind its back "
                "(the upright broken stone coffin lid & knight move together as one solid enclosed statue-like silhouette!). "
                "Open visored helm revealing two cold glowing icy-cyan (#7cd4ef) sleepless eyes beneath a furrowed carved brow, "
                "both steel-gauntleted hands clutching a heavy ancient notched broadsword horizontally across its breastplate in rigid startled guard, draped in tattered slate funerary cloth, facing 3/4 LEFT."
            ),
        },
        {
            "id": "act2_cup_six",
            "act": 2,
            "suit": "cup",
            "title": "Act 2 逆位圣杯六 · 旧梦铜镜花蕾人偶",
            "brief": (
                "Nostalgic Porcelain-Mirror Marionette Wraith (MUST look completely distinct from a horned bat-winged demon!): "
                "a tall, eerie, slender antique gothic porcelain doll-automaton in a faded sea-slate puffed-sleeve Victorian coat and tattered pleated bell skirt, "
                "cracked porcelain face with hollow tear-streaked eyes and parted wooden doll-joints, snapped wooden control cross-bars and severed twine dangling closely beside its shoulders (enclosed with black ink outline!). "
                "Cradling an ornate cracked oval antique bronze hand-mirror glowing with misty abyss-teal (#63d8cb) dreamlight in one hand and a tarnished chalice holding wilted dried lotus buds in the other, facing 3/4 LEFT."
            ),
        },
        {
            "id": "act1_sword_ace",
            "act": 1,
            "suit": "sword",
            "title": "Act 1 逆位宝剑 A · 失衡盲刃构装侍从",
            "brief": (
                "Blindfolded Overbalanced Iron Blade-Squire Construct (MUST have NO bird beak, NO raven head, and NO wings!): "
                "a stocky, heavy-shouldered squat obsidian-iron armor automaton with a cracked iron bucket-helm wrapped tightly in a tattered parchment blindfold ribbon across its visor, "
                "lunging clumsily off-balance forward-left as both heavy gauntleted arms heave up an oversized chipped cold-steel greatsword edged with icy-cyan (#7cd4ef) wind cracks, tattered dark surcoat swirling behind."
            ),
        },
        {
            "id": "act1_cup_two",
            "act": 1,
            "suit": "cup",
            "title": "Act 1 逆位圣杯二 · 背裂双面陶杯傀儡",
            "brief": (
                "Split-Amphora Janus Ceramic Golem (MUST look completely distinct from a hooded green-robed mage!): "
                "a tall slender creature built from a cracked antique dark-bronze twin-handled amphora urn torso literally splitting down the middle with glowing abyss-teal (#63d8cb) spectral water shimmering inside the seam, "
                "crowned by a split Janus ceramic mask looking coldly left, holding a snapped-string broken bronze lyre-harp in one articulated bronze hand and a cracked semicircular teal-veined shield in the other, facing 3/4 LEFT."
            ),
        },
        {
            "id": "act1_wand_two",
            "act": 1,
            "suit": "wand",
            "title": "Act 1 逆位权杖二 · 闭关城垛提灯哨兵",
            "brief": (
                "Barricaded Battlement Gate-Sentinel (MUST look completely distinct from an antlered tree-imp!): "
                "a tall gaunt shrouded watchman whose heavy dark charcoal cloak and shoulder armor are sculpted like notched stone castle battlements and iron portcullis bars, "
                "chest housing a glowing ember-orange (#efa05e) barred iron brazier cage; both gauntlets clutch two heavy charred wooden boundary-staves bound together by thick iron padlock chains blocking the way forward, facing 3/4 LEFT."
            ),
        },
        {
            "id": "act1_coin_three",
            "act": 1,
            "suit": "coin",
            "title": "Act 1 逆位星币三 · 拙石垒墙泥像工匠",
            "brief": (
                "Crude Masonry Wall-Bearer Stone Golem (MUST have NO wings, NO white apron, and NO balance scale!): "
                "a broad, blocky, hunched primitive golem cobbled unevenly from rough dark basalt blocks, cracked mortar, and tarnished forged-brass (#b8cc6e / #d6b267) corner clamps, "
                "its massive left forearm fused into a crooked broken gothic stone archway shield-wall studded with dull bronze coins while its right fist grips a heavy blunt stone mason's chisel-mallet, facing 3/4 LEFT."
            ),
        },
        {
            "id": "act2_wand_six",
            "act": 2,
            "suit": "wand",
            "title": "Act 2 逆位权杖六 · 断冠残旗焦铁执旗傀儡",
            "brief": (
                "Scorched Fallen-Standard Bearer Knight (MUST look completely distinct from a bare-chested horned brawler!): "
                "a tall gaunt iron-plated herald sentinel wearing a bent, half-melted antique bronze laurel wreath welded askew atop a dented tall sallet helm and a scorched crimson-charcoal tattered mantle, "
                "gripping with both gauntlets a tall charred iron banner-pike draped in a burnt torn triumph pennant around an ember-orange (#efa05e) smoldering brazier ring, strutting defiantly 3/4 LEFT."
            ),
        },
        {
            "id": "act2_coin_seven",
            "act": 2,
            "suit": "coin",
            "title": "Act 2 逆位星币七 · 焦枯金穗铁镰稻草傀儡",
            "brief": (
                "Withered Harvest-Scythe Scarecrow Construct (MUST look completely distinct from a round turtle-shell golem!): "
                "a lean, spindly, twisted-wood and tarnished-brass gothic scarecrow harvester wearing a tattered wide-brimmed iron field hat, "
                "hunched beneath an overflowing broken wicker-and-iron back-basket stuffed with withered dark bronze wheat sheaves and dull corroded pentacle coins (#b8cc6e / #d6b267), "
                "raising a long-handled jagged rusty iron sickle-hoe aggressively forward-left."
            ),
        },
        {
            "id": "act3_sword_eight",
            "act": 3,
            "suit": "sword",
            "title": "Act 3 逆位宝剑八 · 断带囚笼盲女剑影",
            "brief": (
                "Unbound Iron-Crinoline Banshee Duelist (MUST look completely distinct from a heavy skeletal knight full of swords!): "
                "a lithe, eerie tall veiled wraith in a torn midnight-slate gown over an exposed wrought-iron cage crinoline skirt frame, "
                "torn ragged blindfold strips flying from half of a cracked pale steel face mask revealing one cold suspicious icy-cyan (#7cd4ef) glowing eye, "
                "wielding two slender curved executioner sabers poised to strike left in a fierce guarded stance facing 3/4 LEFT."
            ),
        },
        {
            "id": "act3_cup_eight",
            "act": 3,
            "suit": "cup",
            "title": "Act 3 逆位圣杯八 · 徘徊灯篙渡水幽旅",
            "brief": (
                "Lingering Anchor-Ferryman Phantom (MUST have NO tentacles and NO bishop miter!): "
                "a tall, stoop-shouldered faceless wanderer ghost wrapped in a heavy soaked sea-slate hooded oilskin cloak with a rusted dark-iron ship anchor strapped sideways across its shoulder blades, "
                "leaning on a crooked driftwood staff strung with two empty tarnished pewter cups in one hand while raising a dripping abyss-teal (#63d8cb) mist lantern in the other, drifting 3/4 LEFT."
            ),
        },
        {
            "id": "act3_wand_eight",
            "act": 3,
            "suit": "wand",
            "title": "Act 3 逆位权杖八 · 失控炎箭石像弩隼",
            "brief": (
                "Runaway Ember-Arrow Gargoyle Falcon (MUST look completely distinct from an upright hunched colossus!): "
                "a sleek, low-crouching winged iron-and-basalt mechanical raptor-griffin monster built like a living siege crossbow on clawed talons, "
                "swept dark iron wings feathered with glowing ember-orange (#efa05e) copper arrow-vanes and forward-aimed iron bolt barrels tucked beneath its armored falcon beak, lunging sharply toward the LEFT."
            ),
        },
        {
            "id": "act3_coin_nine",
            "act": 3,
            "suit": "coin",
            "title": "Act 3 逆位星币九 · 铜笼鹰隼贵族算师",
            "brief": (
                "Gilded-Cage Falconer Noble Automaton (MUST look completely distinct from a bulky heavy axe-guard!): "
                "an aristocratic tall slender dark-bronze and velvet-mantled clockwork noble wearing a high ruffled iron collar and sleek beaked Venetian bronze plague-aristocrat mask, "
                "a blindfolded mechanical brass clockwork falcon perched atop its left gauntlet while its right hand clutches a heavy forged-brass (#b8cc6e / #d6b267) pentacle abacus-shield and gilded cane-scepter, facing 3/4 LEFT."
            ),
        },
    ]

    for nd in normal_defs:
        specs.append({
            "id": nd["id"],
            "group": "new_normal",
            "act": nd["act"],
            "suit": nd["suit"],
            "title": nd["title"],
            "aspect": "1:1",
            "deploy_subdir": "enemies",
            "target_size": (512, 512),
            "webp_quality": 93,
            "is_rgba": True,
            "refs": [SW3_REF, SW6_REF],
            "qa_refs": [],
            "qa_type": "new_normal_monster",
            "scene_check": nd["brief"],
            "prompt": (
                "STYLE REFERENCE GUIDANCE: Match the bold dark #090a10 carved ink outlines, straight woodcut shadow hatching, and 3-tone cel shading of the attached Sword 3 & Sword 6 reference cards — "
                "STRICTLY DO NOT copy their dark starry sky or card background! Replace the entire background with 100% pure flat solid #FFFFFF studio white.\n\n"
                f"{MONSTER_STYLE_LOCK}\n"
                f"SUIT COLOR PALETTE ACCENT: {SUIT_ACCENTS[nd['suit']]}.\n\n"
                f"MONSTER DESIGN BRIEF ({nd['id']} — {nd['title']}):\n{nd['brief']}"
            ),
        })

    # ---------------- Batch 3: 1 Visible Dark Astrolabe Map Backdrop ----------------
    specs.append({
        "id": "star_chart_bg",
        "group": "map_bg",
        "title": "暗黑星仪地图底图（清晰可见古铜星盘环与暗青羊皮纸星轨）",
        "aspect": "16:9",
        "deploy_subdir": "map",
        "target_size": (1280, 720),
        "master_size": (1280, 720),
        "webp_quality": 92,
        "is_rgba": False,
        "refs": [SW3_REF, SW6_REF],
        "qa_refs": [],
        "qa_type": "map_bg",
        "scene_check": (
            "Top-down 16:9 dark gothic obsidian-emerald & weathered midnight slate-parchment astrolabe star-chart game map background with CLEARLY VISIBLE "
            "engraved antique forged-brass concentric astrolabe rings, subtle celestial latitude/longitude arcs, delicate gold constellation dot-lines, and soft teal nebula wash in dark moody tones — "
            "definitely NOT pitch black void, NO characters, NO monsters, ZERO letters/words/Roman numerals, ZERO heavy outer card frame."
        ),
        "prompt": (
            "DARK GOTHIC ASTROLABE & NOCTURNAL STAR-CHART GAME MAP BACKDROP (16:9 FULL-BLEED):\n"
            "Create a rich, atmospheric, CLEARLY VISIBLE dark obsidian-teal & weathered nocturnal parchment celestial map tabletop for a dark Tarot roguelike route map.\n"
            "LIGHTING & CONTRAST (CRITICAL — MUST NOT BE PITCH BLACK!):\n"
            "- Base surface should be deep moody slate-teal parchment & dark indigo-emerald (#172524 to #243836 in mid-zones, gently vignetting to #0c1211 near the far outer edges — NEVER flat pitch black!).\n"
            "- Paint crisp, clearly legible tarnished antique forged-brass (#c9a45c & #9c7c3e) concentric astrolabe rings, dual intersecting celestial meridian circles, delicate geometric tick marks, subtle corner wind-rose compass flourishes, and glowing faint misty-cyan constellation star-lines & pinprick stars across the chart.\n"
            "- Keep the middle band harmonious and painterly without noisy high-contrast clutter so colored circular map nodes and glowing gold/cyan route paths placed over it remain effortless to read.\n"
            "STRICT PROHIBITIONS:\n"
            "- STRICTLY ZERO written text, ZERO English/Latin letters, ZERO words, ZERO Roman numerals, ZERO numbers, ZERO characters, ZERO monsters, ZERO UI buttons, ZERO thick picture-frame borders."
        ),
    })
    return specs


class RateLimitPauseError(RuntimeError):
    """Raised when >6 consecutive 429 events occur."""


def is_429_error(exc: Exception) -> bool:
    s = str(exc)
    return "429" in s or "RESOURCE_EXHAUSTED" in s


def mime_for(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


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


def call_with_429_backoff(fn, label: str, on_429) -> object:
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
                    f"{label}: >{len(BACKOFF_429_SCHEDULE)} consecutive 429 RESOURCE_EXHAUSTED responses."
                ) from exc
            wait_s = BACKOFF_429_SCHEDULE[consec_429]
            consec_429 += 1
            print(f"  -> 429 #{consec_429} on {label}, sleeping {wait_s}s...", flush=True)
            time.sleep(wait_s)


def ensure_dirs() -> None:
    for d in (
        OUT_DIR, RAW_DIR, REJECTED_DIR, CUTOUT_PNG_DIR, MASTERS_DIR,
        WEBP_DIR / "cards", WEBP_DIR / "enemies", WEBP_DIR / "map",
    ):
        d.mkdir(parents=True, exist_ok=True)


def load_budget_ledger() -> dict:
    if BUDGET_LEDGER_PATH.is_file():
        return json.loads(BUDGET_LEDGER_PATH.read_text(encoding="utf-8"))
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
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def save_budget_ledger(ledger: dict) -> None:
    spent = round(float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"]), 6)
    ledger["spent_usd"] = spent
    ledger["remaining_budget_usd"] = round(max(0.0, BUDGET_CAP_USD - spent), 6)
    ledger["updated_at"] = datetime.now(timezone.utc).isoformat()
    BUDGET_LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def load_gen_records() -> dict[str, dict]:
    if GEN_REPORT_PATH.is_file():
        try:
            d = json.loads(GEN_REPORT_PATH.read_text(encoding="utf-8"))
            return {r["id"]: r for r in d.get("results", []) if isinstance(r, dict) and "id" in r}
        except Exception:
            pass
    return {}


def save_gen_report(specs: list[dict], records_by_id: dict[str, dict], ledger: dict, stopped_reason: str = "") -> None:
    ordered = [records_by_id[s["id"]] for s in specs if s["id"] in records_by_id]
    rem = [s["id"] for s in specs if records_by_id.get(s["id"], {}).get("status") != "generated"]
    GEN_REPORT_PATH.write_text(
        json.dumps(
            {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "project_id": PROJECT_ID,
                "location": LOCATION,
                "gen_model": GEN_MODEL,
                "qa_model": QA_MODEL,
                "concurrency": 1,
                "budget_cap_usd": BUDGET_CAP_USD,
                "stopped_reason": stopped_reason,
                "ledger": ledger,
                "total_target": len(specs),
                "generated": sum(1 for r in ordered if r.get("status") == "generated"),
                "remaining_ids": rem,
                "results": ordered,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def build_prompt_for_attempt(spec: dict, attempt: int, last_reason: str) -> tuple[str, list[Path]]:
    base = spec["prompt"]
    refs = list(spec.get("refs", []))
    if attempt <= 1:
        return base, refs

    qtype = spec["qa_type"]
    if qtype == "fix_anime_card":
        # Keep character sheet ref on retry, sharpen anti-text & anatomy constraint
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL ZERO-TEXT OVERRIDE: Zoom in mentally on the book cover, hair ribbon bow, neck bow, sleeve cuffs, waist chain, and skirt area! "
            "There MUST be ZERO English letters ('Z', 'K', 'GLM', 'Model', etc.), ZERO words, ZERO text tags anywhere!\n"
            "- CRITICAL ANATOMY: Exactly 2 arms and 2 normal 5-finger hands ONLY! Keep full-bleed 4:3 with 0 borders."
        )
    elif qtype == "fix_emperor_enemy":
        # Keep preclean_act2_elite_emperor.png (pure white bg) on retry
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX 1: The stone tablet AND the halberd blade MUST have ZERO letters, ZERO pseudo-words, ZERO runes, ZERO scribbles — only plain cracked dark stone!\n"
            "- CRITICAL FIX 2: Keep 3/4 facing LEFT, strictly 2 arms, 100% pure solid #FFFFFF white backdrop, >=10% white margins, bold #090a10 ink outline, ZERO detached sparks."
        )
    elif qtype == "new_normal_monster":
        refs = []  # Drop dark SW refs on retry so background stays pure white
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX: MUST face 3/4 LEFT, sit on 100% pure solid #FFFFFF studio white (ZERO floor shadow, ZERO dark sky, ZERO detached specks), "
            ">=10% clean white margin on all 4 sides, solid #090a10 ink outline sealing every bright edge, strictly coherent anatomy (no extra arms/legs), ZERO text or letters."
        )
    else:  # map_bg
        esc = (
            f"\n\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL FIX: Increase ambient dark teal-slate parchment brightness and engraved antique-gold astrolabe ring visibility so it is clearly readable (NOT pitch black!), "
            "while keeping ZERO text, ZERO letters, ZERO Roman numerals, ZERO characters/monsters, ZERO outer picture frame."
        )
    return base + esc, refs


def run_v10_qa(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qtype = spec["qa_type"]
    parts: list = []
    qa_refs: list[Path] = spec.get("qa_refs") or []
    for rp in qa_refs:
        parts.append(types_mod.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp)))
    parts.append(types_mod.Part.from_bytes(data=img_bytes, mime_type="image/png"))

    ref_note = (
        "Image 1 is the character reference sheet; Image 2 is the generated candidate to inspect."
        if qa_refs
        else "Inspect the attached generated candidate image."
    )

    if qtype == "fix_anime_card":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect Image 2 (4:3 anime card illustration) for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Inspect VERY closely: book cover, hair bow, collar bow, waist hanging chain/charms, sleeve cuffs, and background for ANY letters ('Z', 'K', 'GLM', 'Model', etc.) or words, AND count arms/hands.\n"
            "Return JSON ONLY with exact keys:\n"
            '{"matches_character_sheet": bool, "has_any_text_or_letters": bool, "anatomy_ok": bool, "has_border_or_frame": bool, "unclipped": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if matches_character_sheet=true, has_any_text_or_letters=false (REJECT if ANY letter Z/K/word appears!), anatomy_ok=true (exact 2 arms & normal hands/fingers), has_border_or_frame=false, unclipped=true."
        )
    elif qtype == "fix_emperor_enemy":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 1:1 monster sprite for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Zoom closely onto the rectangular stone tablet in his right hand AND the halberd blade in his left hand: reject if ANY letters, pseudo-Latin words, or runes appear!\n"
            "Return JSON ONLY with exact keys:\n"
            '{"has_any_text_or_letters": bool, "facing_left": bool, "pure_white_bg": bool, "no_detached_sparks": bool, "anatomy_ok": bool, "unclipped": bool, "matches_woodcut_style": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if has_any_text_or_letters=false, facing_left=true, pure_white_bg=true (100% #FFFFFF, no floor shadow), no_detached_sparks=true, anatomy_ok=true (2 arms), unclipped=true, matches_woodcut_style=true."
        )
    elif qtype == "new_normal_monster":
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 1:1 monster sprite for '{spec['id']}' ({spec['title']}).\n"
            f"Expected design: {spec['scene_check']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"facing_left": bool, "pure_white_bg": bool, "has_severe_detached_debris": bool, "has_any_text_or_letters": bool, "anatomy_ok": bool, "unclipped": bool, "matches_woodcut_style": bool, "matches_brief": bool, "passed": bool, "reason": str}\n'
            "Rules:\n"
            "- facing_left: true if creature/weapon faces or strides slightly LEFT (record false if facing right; we can horizontally flip in post if otherwise great!).\n"
            "- pure_white_bg: true ONLY if background outside creature is 100% solid flat #FFFFFF (no cast floor shadow, no grey ground, no dark sky).\n"
            "- has_severe_detached_debris: false if cohesive sprite (ignore tiny 1-3px dust specks/droplets that post-cutout cleans automatically; true ONLY if large disconnected smoke clouds, ground rubble, or separate floating objects).\n"
            "- has_any_text_or_letters: false ONLY if ZERO letters, words, or Roman numerals.\n"
            "- anatomy_ok: true ONLY if coherent anatomy (NO extra arms, NO extra hands, NO mutated extra legs).\n"
            "- unclipped: true ONLY if full body & weapons have visible white margin on all 4 sides.\n"
            "- matches_woodcut_style: true ONLY if bold #090a10 ink outline seals silhouette in dark woodcut cel-painted style.\n"
            "- matches_brief: true.\n"
            "- passed: true if ALL checks above pass (ignore facing_left so mirrorable sprites aren't wasted; still report facing_left accurately)."
        )
    else:  # map_bg
        qa_prompt = (
            f"{ref_note}\nStrictly inspect this 16:9 game map background for '{spec['id']}'.\n"
            f"Expected design: {spec['scene_check']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_visible_not_pitch_black": bool, "matches_dark_astrolabe_style": bool, "has_any_text_or_letters": bool, "has_characters_or_monsters": bool, "no_outer_frame": bool, "passed": bool, "reason": str}\n'
            "Rules: passed=true ONLY if is_visible_not_pitch_black=true (astrolabe brass rings & slate-teal parchment texture are clearly visible and NOT pitch-black!), matches_dark_astrolabe_style=true, "
            "has_any_text_or_letters=false (ZERO words/letters/Roman numerals!), has_characters_or_monsters=false, no_outer_frame=true."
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

    if qtype == "fix_anime_card":
        strict = (
            bool(parsed.get("passed"))
            and bool(parsed.get("matches_character_sheet"))
            and (not bool(parsed.get("has_any_text_or_letters")))
            and bool(parsed.get("anatomy_ok"))
            and (not bool(parsed.get("has_border_or_frame")))
            and bool(parsed.get("unclipped"))
        )
    elif qtype == "fix_emperor_enemy":
        strict = (
            bool(parsed.get("passed"))
            and (not bool(parsed.get("has_any_text_or_letters")))
            and bool(parsed.get("facing_left"))
            and bool(parsed.get("pure_white_bg"))
            and bool(parsed.get("no_detached_sparks"))
            and bool(parsed.get("anatomy_ok"))
            and bool(parsed.get("unclipped"))
            and bool(parsed.get("matches_woodcut_style"))
        )
    elif qtype == "new_normal_monster":
        strict = (
            bool(parsed.get("passed"))
            and bool(parsed.get("pure_white_bg"))
            and (not bool(parsed.get("has_severe_detached_debris")))
            and (not bool(parsed.get("has_any_text_or_letters")))
            and bool(parsed.get("anatomy_ok"))
            and bool(parsed.get("unclipped"))
            and bool(parsed.get("matches_woodcut_style"))
            and bool(parsed.get("matches_brief"))
        )
    else:
        strict = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_visible_not_pitch_black"))
            and bool(parsed.get("matches_dark_astrolabe_style"))
            and (not bool(parsed.get("has_any_text_or_letters")))
            and (not bool(parsed.get("has_characters_or_monsters")))
            and bool(parsed.get("no_outer_frame"))
        )

    parsed["passed"] = strict
    return parsed, qa_usage


def run_gen(args) -> int:
    for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(_k, None)

    from google import genai  # type: ignore
    from google.genai import types  # type: ignore

    ensure_dirs()
    specs = build_v10_specs()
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
        f"=== v10 Art Polish Generator | concurrency=1 | targets={len(target_specs)} | "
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
                    f"[BUDGET STOP] spent=${spent:.4f} + ${PRECALL_BUFFER_USD:.3f} > ${BUDGET_CAP_USD:.2f}",
                    flush=True,
                )
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt, refs = build_prompt_for_attempt(spec, attempt_num, last_reason)
            loaded_refs = [(rp.name, rp.read_bytes(), mime_for(rp)) for rp in refs if rp.is_file()]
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
                qa, qa_usage = run_v10_qa(client, types, img_bytes, spec, on_429=on_429_event)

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
# Phase 2: Post-Processing & Overview / Comparison Sheets (System Python)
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


def _flood_exterior_mask(passable):
    import numpy as np  # type: ignore

    h, w = passable.shape
    bg = np.zeros((h, w), dtype=bool)
    bg[0, :] = passable[0, :]
    bg[-1, :] = passable[-1, :]
    bg[:, 0] |= passable[:, 0]
    bg[:, -1] |= passable[:, -1]
    while True:
        prev = bg.copy()
        bg[1:, :] |= bg[:-1, :] & passable[1:, :]
        bg[:-1, :] |= bg[1:, :] & passable[:-1, :]
        bg[:, 1:] |= bg[:, :-1] & passable[:, 1:]
        bg[:, :-1] |= bg[:, 1:] & passable[:, :-1]
        if np.array_equal(bg, prev):
            break
    return bg


def _find_enclosed_holes(c_min, c_max, bg_ext, min_hole_area: int = 8):
    import numpy as np  # type: ignore
    from PIL import Image, ImageFilter  # type: ignore

    h, w = c_min.shape
    hole_cand = (c_min > 238.0) & ((c_max - c_min) < 18.0) & (~bg_ext)
    dark_ink = c_max < 115.0
    ink_halo = (
        np.asarray(
            Image.fromarray(dark_ink.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(5)),
            dtype=np.uint8,
        )
        > 127
    )
    visited = np.zeros((h, w), dtype=bool)
    holes_mask = np.zeros((h, w), dtype=bool)
    ys_h, xs_h = np.where(hole_cand)
    for y_start, x_start in zip(ys_h.tolist(), xs_h.tolist()):
        if visited[y_start, x_start]:
            continue
        q = deque([(y_start, x_start)])
        visited[y_start, x_start] = True
        comp = [(y_start, x_start)]
        border_pts = set()
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w:
                    if not visited[ny, nx] and hole_cand[ny, nx]:
                        visited[ny, nx] = True
                        q.append((ny, nx))
                        comp.append((ny, nx))
                    elif not hole_cand[ny, nx] and not bg_ext[ny, nx]:
                        border_pts.add((ny, nx))
        if len(comp) < min_hole_area:
            continue
        comp_arr = np.array(comp, dtype=np.int32)
        if float(np.median(c_min[comp_arr[:, 0], comp_arr[:, 1]])) < 248.0:
            continue
        if border_pts:
            b_arr = np.array(list(border_pts), dtype=np.int32)
            ink_ratio = float(ink_halo[b_arr[:, 0], b_arr[:, 1]].mean())
            req_ink = 0.65 if len(comp) < 120 else 0.45
            if ink_ratio < req_ink:
                continue
        for cy, cx in comp:
            holes_mask[cy, cx] = True
    return holes_mask


def _remove_stray_specks(fg_mask, min_speck_area: int = 55):
    import numpy as np  # type: ignore

    h, w = fg_mask.shape
    visited = np.zeros((h, w), dtype=bool)
    comps = []
    ys, xs = np.where(fg_mask)
    for y_start, x_start in zip(ys.tolist(), xs.tolist()):
        if visited[y_start, x_start]:
            continue
        q = deque([(y_start, x_start)])
        visited[y_start, x_start] = True
        comp = [(y_start, x_start)]
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and fg_mask[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
                    comp.append((ny, nx))
        comps.append(comp)
    clean = np.zeros((h, w), dtype=bool)
    removed = 0
    for comp in comps:
        if len(comp) >= min_speck_area:
            for cy, cx in comp:
                clean[cy, cx] = True
        else:
            removed += 1
    return clean, removed


def process_white_bg_monster(mid: str, src_path: Path, out_webp: Path, out_png: Path, flip_h: bool = False) -> dict:
    import numpy as np  # type: ignore
    from PIL import Image, ImageFilter  # type: ignore

    im0 = Image.open(src_path).convert("RGB")
    if flip_h:
        im0 = im0.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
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

    bg_ext = _flood_exterior_mask(closed_white)
    aa_cand = (c_min > 205.0) & ((c_max - c_min) < 26.0)
    bg_expand1 = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand1) > 127) & aa_cand)

    holes_mask = _find_enclosed_holes(c_min, c_max, bg_ext, min_hole_area=8)
    bg_mask = bg_ext | holes_mask
    bg_expand_holes = Image.fromarray(bg_mask.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_mask = bg_mask | ((np.asarray(bg_expand_holes) > 127) & aa_cand)

    fg_clean, specks_removed = _remove_stray_specks(~bg_mask, min_speck_area=55)
    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.85))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    decontam_rgb = np.array([20.0, 25.0, 24.0], dtype=np.float32)
    edge_blend = np.clip((0.96 - alpha) / 0.96, 0.0, 1.0) ** 1.15
    rgb = arr * (1.0 - edge_blend[..., None] * 0.92) + decontam_rgb * (edge_blend[..., None] * 0.92)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise RuntimeError(f"{mid}: Foreground mask is empty!")

    y0, y1 = max(0, int(ys.min()) - 2), min(norm_size, int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(norm_size, int(xs.max()) + 3)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    target = 512
    cw, ch = cropped.size
    scale = min(472 / cw, 468 / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
    px = (target - nw) // 2
    py = target - 16 - nh
    if py < 12:
        py = max(8, (target - nh) // 2)
    canvas.paste(resized, (px, py))

    out_arr = np.asarray(canvas).copy()
    out_arr[:2, :, 3] = 0
    out_arr[-2:, :, 3] = 0
    out_arr[:, :2, 3] = 0
    out_arr[:, -2:, 3] = 0
    final_im = Image.fromarray(out_arr, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=93, method=6)

    with Image.open(out_webp) as chk:
        chk_rgba = chk.convert("RGBA")
        w_arr = np.asarray(chk_rgba)
        w_alpha = w_arr[:, :, 3]
        corners = [int(w_alpha[0, 0]), int(w_alpha[0, -1]), int(w_alpha[-1, 0]), int(w_alpha[-1, -1])]
        occ = float((w_alpha > 16).mean())
        semitrans = (w_alpha > 16) & (w_alpha < 215)
        eluma = (
            float((0.299 * w_arr[:, :, 0] + 0.587 * w_arr[:, :, 1] + 0.114 * w_arr[:, :, 2])[semitrans].mean())
            if semitrans.any() else 0.0
        )
        we_ratio = (
            float(((w_arr[:, :, 0] > 210) & (w_arr[:, :, 1] > 210) & (w_arr[:, :, 2] > 210) & semitrans).sum())
            / max(1, int(semitrans.sum()))
        )
        return {
            "id": mid,
            "size": list(chk_rgba.size),
            "mode": chk.mode,
            "bytes": out_webp.stat().st_size,
            "corners_alpha": corners,
            "occupancy": round(occ, 4),
            "occupancy_pct": round(occ * 100.0, 2),
            "specks_removed": specks_removed,
            "holes_pixels": int(holes_mask.sum()),
            "edge_mean_luma": round(eluma, 2),
            "white_edge_ratio": round(we_ratio, 4),
            "webp_path": str(out_webp),
        }


def compose_24_normal_monsters_sheet() -> Path:
    from PIL import Image, ImageDraw  # type: ignore

    cols = 6
    rows = 4
    tile_sz = 276
    hdr_h = 42
    ftr_h = 24
    cell_w, cell_h = tile_sz, hdr_h + tile_sz + ftr_h
    pad_x, pad_top, pad_bot = 32, 96, 30
    gap_x, gap_y = 18, 18

    w = pad_x * 2 + cols * cell_w + (cols - 1) * gap_x
    h = pad_top + rows * cell_h + (rows - 1) * gap_y + pad_bot

    sheet = Image.new("RGBA", (w, h), (12, 18, 17, 255))
    draw = ImageDraw.Draw(sheet)
    f_title = _load_cjk_font(26)
    f_sub = _load_cjk_font(15)
    f_lbl = _load_cjk_font(13)
    f_sm = _load_cjk_font(12)

    draw.text(
        (pad_x, 20),
        "《AI 塔罗尖塔》24 种普通怪独立立绘总览（12 张既有保留 + 12 张本轮新绘 · 一怪一图）",
        fill=(242, 213, 144, 255),
        font=f_title,
    )
    draw.text(
        (pad_x, 56),
        "每行按幕×花色成对并列对比（同花色两怪绝不撞脸 · 统一朝左 · 512×512 RGBA 黑曜深底 #0c1211 去白边核验）",
        fill=(182, 194, 189, 255),
        font=f_sub,
    )

    suit_colors = {
        "sword": (124, 212, 239, 255),
        "cup": (99, 216, 203, 255),
        "wand": (239, 160, 94, 255),
        "coin": (184, 204, 110, 255),
    }

    for idx, (eid, act, suit, zh_name, fn, role_tag, is_new) in enumerate(NORMAL_MONSTERS_24):
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (cell_w + gap_x)
        y = pad_top + row * (cell_h + gap_y)

        border_col = (99, 216, 203, 220) if is_new else (112, 102, 82, 160)
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], fill=(15, 22, 21, 255), outline=border_col, width=2 if is_new else 1)

        draw.text((x + 8, y + 6), f"{idx+1:02d}. {zh_name} · 第{act}幕", fill=suit_colors[suit], font=f_lbl)
        draw.text((x + 8, y + 23), eid, fill=(180, 188, 184, 255), font=f_sm)

        wp = (WEBP_DIR / "enemies" / fn) if is_new else (PUBLIC_ASSETS / "enemies" / fn)
        if wp.is_file():
            with Image.open(wp) as sim:
                sprite = sim.convert("RGBA").resize((tile_sz - 12, tile_sz - 12), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sprite, (x + 6, y + hdr_h + 4))

        tag_col = (140, 224, 168, 255) if is_new else (214, 178, 103, 255)
        draw.text((x + 8, y + cell_h - 20), role_tag, fill=tag_col, font=f_sm)

    SHEET_MONSTERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET_MONSTERS_PATH, format="PNG")
    return SHEET_MONSTERS_PATH


def compose_4_text_fixes_sheet() -> Path:
    from PIL import Image, ImageDraw, ImageOps  # type: ignore

    w, h = 1920, 1520
    sheet = Image.new("RGBA", (w, h), (12, 18, 17, 255))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(26)
    f_sub = _load_cjk_font(15)
    f_lbl = _load_cjk_font(15)
    f_sm = _load_cjk_font(13)

    draw.text(
        (32, 18),
        "《AI 塔罗尖塔》4 张去字重画前后对比（去书封 Z/GLM Model · 去腰链 K K K · 去石碑伪字）",
        fill=(242, 213, 144, 255),
        font=f_title,
    )
    draw.text(
        (32, 54),
        "左：标准人设参考（若适用）｜ 中：旧版带文字原图（Before）｜ 右：v10 去字重绘定稿（After）",
        fill=(182, 194, 189, 255),
        font=f_sub,
    )

    items = [
        ("glm_c08", "1. glm_c08 · 终审判决（移除书封 'Z / GLM Model' 及全身 'Z' 字样）", REF_GLM, BACKUP_V10_DIR / "cards" / "glm_c08.webp", WEBP_DIR / "cards" / "glm_c08.webp"),
        ("kimi_c08", "2. kimi_c08 · 苍蓝月蚀（移除腰链 'K K K' 及领结/发饰 'K'）", REF_KIMI, BACKUP_V10_DIR / "cards" / "kimi_c08.webp", WEBP_DIR / "cards" / "kimi_c08.webp"),
        ("kimi_c14", "3. kimi_c14 · 渊海归寂（移除腰链 'K K K' 及黑色 'K' 吊牌）", REF_KIMI, BACKUP_V10_DIR / "cards" / "kimi_c14.webp", WEBP_DIR / "cards" / "kimi_c14.webp"),
        ("act2_elite_emperor", "4. act2_elite_emperor · 逆位皇帝·铁律（移除石碑伪英文行与斧刃符文）", SW3_REF, BACKUP_V10_DIR / "enemies" / "act2_elite_emperor.webp", WEBP_DIR / "enemies" / "act2_elite_emperor.webp"),
    ]

    y = 96
    row_h = 334
    gap = 18
    for idx, (iid, title, ref_p, old_p, new_p) in enumerate(items):
        ry = y + idx * (row_h + gap)
        draw.rectangle([32, ry, w - 32, ry + row_h], fill=(16, 23, 22, 255), outline=(88, 102, 98, 180), width=1)
        draw.text((48, ry + 10), title, fill=(236, 224, 198, 255), font=f_lbl)

        is_sq = iid == "act2_elite_emperor"
        box_w, box_h = (256, 256) if is_sq else (340, 255)
        cols_cfg = [
            ("参考 Reference" if iid != "act2_elite_emperor" else "木刻参考锚点", ref_p, 56, (184, 152, 88, 200)),
            ("旧版 Before（含文字乱码）", old_p, 56 + 440, (200, 96, 88, 220)),
            ("v10 After（去字重绘定稿）", new_p, 56 + 980, (99, 216, 203, 240)),
        ]
        for lbl, p, cx, ocol in cols_cfg:
            draw.text((cx, ry + 38), lbl, fill=ocol, font=f_sm)
            if p.is_file():
                with Image.open(p) as im:
                    fit = ImageOps.contain(im.convert("RGBA"), (box_w, box_h), Image.Resampling.LANCZOS)
                    px = cx + (box_w - fit.width) // 2
                    py = ry + 62 + (box_h - fit.height) // 2
                    sheet.alpha_composite(fit, (px, py))
                    draw.rectangle([cx, ry + 62, cx + box_w, ry + 62 + box_h], outline=ocol, width=2 if "After" in lbl else 1)

        if new_p.is_file():
            with Image.open(new_p) as nim:
                info_x = 56 + 980 + box_w + 36
                draw.text(
                    (info_x, ry + 110),
                    f"资产 ID: {iid}\n尺寸: {nim.size[0]} × {nim.size[1]}\n模式: {nim.mode}\n大小: {new_p.stat().st_size // 1024} KB",
                    fill=(170, 212, 192, 255),
                    font=f_sm,
                )

    SHEET_FIXES_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET_FIXES_PATH, format="PNG")
    return SHEET_FIXES_PATH


def run_post(args) -> int:
    import numpy as np  # type: ignore
    from PIL import Image, ImageOps  # type: ignore

    ensure_dirs()
    specs = build_v10_specs()
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None
    flip_ids = {x.strip() for x in args.flip_ids.split(",") if x.strip()} if args.flip_ids else set()

    post_records: dict[str, dict] = {}
    failures: list[str] = []

    for sp in specs:
        sid = sp["id"]
        if sel_ids is not None and sid not in sel_ids:
            continue
        raw_p = RAW_DIR / f"{sid}.png"
        if not raw_p.is_file():
            failures.append(f"Missing raw: {raw_p}")
            continue

        sub = sp["deploy_subdir"]
        out_webp = WEBP_DIR / sub / f"{sid}.webp"

        if sp["is_rgba"]:
            out_png = CUTOUT_PNG_DIR / f"{sid}.png"
            rec = process_white_bg_monster(sid, raw_p, out_webp, out_png, flip_h=(sid in flip_ids))
            ok = rec["size"] == [512, 512] and max(rec["corners_alpha"]) == 0 and 0.20 <= rec["occupancy"] <= 0.78
            if not ok:
                failures.append(f"{sid} RGBA audit failed: {rec}")
            print(
                f"[POST RGBA {'OK' if ok else 'FAIL'}] {sid:20s} -> 512x512 ({rec['bytes']//1024:3d} KB) | "
                f"occ={rec['occupancy_pct']:5.2f}% | edgeY={rec['edge_mean_luma']:5.1f} | wE={rec['white_edge_ratio']}",
                flush=True,
            )
            post_records[sid] = rec
        else:
            src = Image.open(raw_p).convert("RGB")
            mw, mh = sp["master_size"]
            tw, th = sp["target_size"]
            centering = (0.5, 0.48) if sub == "cards" else (0.5, 0.5)
            master = ImageOps.fit(src, (mw, mh), method=Image.Resampling.LANCZOS, centering=centering)
            out_master = MASTERS_DIR / f"{sid}.png"
            master.save(out_master, format="PNG")
            final_im = master.resize((tw, th), Image.Resampling.LANCZOS) if (tw, th) != (mw, mh) else master
            final_im.save(out_webp, format="WEBP", quality=sp["webp_quality"], method=6)
            arr = np.asarray(Image.open(out_webp).convert("RGB"), dtype=float)
            mean_rgb = [round(float(x), 1) for x in arr.mean(axis=(0, 1))]
            p95 = round(float(np.percentile(arr, 95)), 1)
            rec = {
                "id": sid,
                "size": list(final_im.size),
                "mode": final_im.mode,
                "bytes": out_webp.stat().st_size,
                "mean_rgb": mean_rgb,
                "p95": p95,
                "webp_path": str(out_webp),
            }
            post_records[sid] = rec
            print(
                f"[POST RGB OK]  {sid:20s} -> {tw}x{th} ({rec['bytes']//1024:3d} KB) | meanRGB={mean_rgb} p95={p95}",
                flush=True,
            )

    s_mon = compose_24_normal_monsters_sheet()
    s_fix = compose_4_text_fixes_sheet()
    print(f"[SHEET MONSTERS] {s_mon}", flush=True)
    print(f"[SHEET FIXES]    {s_fix}", flush=True)

    POST_AUDIT_PATH.write_text(
        json.dumps(
            {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "failures": failures,
                "records": post_records,
                "sheets": {"monsters_24": str(s_mon), "fixes_4": str(s_fix)},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return 1 if failures else 0


def run_deploy(args) -> int:
    from PIL import Image  # type: ignore

    specs = build_v10_specs()
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None
    deployed = []
    for sp in specs:
        sid = sp["id"]
        if sel_ids is not None and sid not in sel_ids:
            continue
        sub = sp["deploy_subdir"]
        src_w = WEBP_DIR / sub / f"{sid}.webp"
        dst_w = PUBLIC_ASSETS / sub / f"{sid}.webp"
        if not src_w.is_file():
            raise FileNotFoundError(f"Missing processed WebP: {src_w}")
        shutil.copy2(src_w, dst_w)
        with Image.open(dst_w) as im:
            assert list(im.size) == list(sp["target_size"]), f"{sid} size mismatch {im.size}"
        deployed.append({"id": sid, "dst": str(dst_w.relative_to(ROOT)), "bytes": dst_w.stat().st_size, "size": list(sp["target_size"])})
        print(f"[DEPLOY] {sid:20s} -> {dst_w.relative_to(ROOT)} ({dst_w.stat().st_size // 1024} KB)", flush=True)
    print(f"[DEPLOY FINISH] {len(deployed)} files deployed.", flush=True)
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="v10 Art Polish Pipeline")
    parser.add_argument("--phase", choices=["gen", "post", "deploy"], required=True)
    parser.add_argument("--ids", default="", help="Optional comma-separated asset IDs")
    parser.add_argument("--force", action="store_true", help="Force regenerate even if raw exists")
    parser.add_argument("--flip-ids", default="", help="Comma-separated IDs to flip horizontally during --phase post")
    args = parser.parse_args()

    if args.phase == "gen":
        return run_gen(args)
    if args.phase == "post":
        return run_post(args)
    if args.phase == "deploy":
        return run_deploy(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
