#!/usr/bin/env python3
"""
Vertex AI 24-Monster Sprite Generator for AI Tarot Spire (1:1 Pure White Backdrop).
Runs in gemini_surf_buddy .venv python (uses google.genai).

Hard rules enforced:
- Concurrency = 1 (strictly sequential)
- Separate 429 rate-limit backoff ([30, 60, 90, 120, 120, 120]s, max 6 consecutive 429s) from QA attempts
- Max 3 generated-image QA attempts per monster
- Hard budget cap $4.00 tracked persistently in 美术母版/敌人怪物立绘_v1/enemy_monsters_report.json
- Before every image-gen call: if spent_usd + 0.09 > 4.00 -> immediate stop
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(_k, None)

from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V5_RAW_LEGACY = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "raw"
SW3_REF = V5_RAW_LEGACY / "v5_raw_sword_03.png"
SW6_REF = V5_RAW_LEGACY / "v5_raw_sword_06.png"

OUT_DIR = ROOT / "美术母版" / "敌人怪物立绘_v1"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
REPORT_PATH = OUT_DIR / "enemy_monsters_report.json"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 4.00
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

SUIT_ACCENTS = {
    "sword": "icy steel-cyan (#7cd4ef) wind-edge glints, cold tarnished steel, slate-indigo shadows",
    "cup": "luminous abyss-teal (#63d8cb) spectral water/mist sheen, oxidized bronze, dark sea-slate",
    "wand": "glowing ember-orange (#efa05e) furnace/cinder firelight, charred obsidian bark, scorched iron",
    "coin": "burnished forged-brass (#b8cc6e / #d6b267) pentacle metal, weathered basalt stone, heavy chains",
}

MONSTER_STYLE_LOCK = (
    "DARK GOTHIC-TAROT WOODCUT CEL-PAINTED MONSTER SPRITE (2D GAME CHARACTER ART): "
    "Rich dark gothic-tarot woodcut and flat 3-tone cel-painted creature/sentinel matching dark Tarot engraving aesthetics "
    "(bold confident carved ink linework, crisp straight hatching in shadows, deep #090a10 obsidian blacks, muted slate midtones, and sharp suit highlights). "
    "SILHOUETTE SEALING REQUIREMENT (CRITICAL): Every outer edge AND interior bright edge of the entire creature, cloak, weapon, bone, horn, and aura "
    "MUST be enclosed by a crisp, continuous, thick #090a10 dark ink outline (NEVER leave un-outlined white bone, white cloth, or white glow bleeding into the backdrop!). "
    "Shade all pale bone, skulls, eyes, scrolls, or pale metal in warm antique parchment (#bfb39b), ash-grey (#8d959e), or suit tint — NEVER flat paper-white (#FFFFFF) inside the body. "
    "Substantial, imposing full-body silhouette filling roughly 60%-78% of the canvas width/height, posed in dynamic three-quarter battle stance facing slightly LEFT toward the player, "
    "with at least 10% clean empty white margin on ALL 4 edges (top, bottom, left, right — zero clipped horns, weapons, capes, or feet!). "
    "BACKGROUND & ISOLATION (STRICTLY MANDATORY): "
    "Isolated on a 100% pure flat solid #FFFFFF white studio background ONLY — "
    "ZERO cast floor shadow, ZERO ground plane, ZERO pedestal or rubble base, ZERO dark vignette, ZERO sky or environment, "
    "ZERO detached floating dust/sparks/droplets/rocks separated from the creature, ZERO border, ZERO frame, ZERO Roman numerals or text."
)

MONSTER_SPECS: list[dict] = [
    # === 3 BOSSES ===
    {
        "id": "act1_boss_death",
        "tier": "boss",
        "act": 1,
        "suit": "cup",
        "title": "XIII 逆位死神 (Act 1 Boss)",
        "covers": ["act1_boss_death"],
        "brief": (
            "Towering undead Tarot Death Reaper refusing its own end, half-risen armored skeletal sentinel wearing dark funerary obsidian plate "
            "and tattered sea-slate burial robes with glowing abyss-teal (#63d8cb) spirit-fire veins inside its cracked ash-bone ribcage. "
            "Crowned with a jagged iron horned skull-helm (shaded antique parchment/ash-grey bone with heavy black ink hatching, NO pure white!), "
            "a ghostly skeletal horse-skull pauldron mounted on its shoulder, gripping a massive curved obsidian-and-iron scythe braced across its body, facing slightly left."
        ),
    },
    {
        "id": "act2_boss_tower",
        "tier": "boss",
        "act": 2,
        "suit": "wand",
        "title": "XVI 逆位高塔 (Act 2 Boss)",
        "covers": ["act2_boss_tower"],
        "brief": (
            "Colossal living Gothic Watchtower Siege-Golem refusing to collapse: a hulking humanoid monster built of stacked cracked charred-obsidian "
            "fortress masonry, iron buttresses, and heavy bound chains with roaring ember-orange (#efa05e) magma-fire blazing inside its arched furnace chest and visor slits. "
            "A shattered crooked antique brass-gold crown clings askew atop its jagged stone battlement head, massive stone-pillar fists clenched at its sides, facing slightly left."
        ),
    },
    {
        "id": "act3_boss_world",
        "tier": "boss",
        "act": 3,
        "suit": "coin",
        "title": "XXI 逆位世界 (Act 3 Boss)",
        "covers": ["act3_boss_world"],
        "brief": (
            "Regal ominous Cosmic Broken-Ouroboros Archon guardian: a towering four-winged obsidian-and-forged-brass celestial sentinel armored in heavy dark gothic plates "
            "etched with burnished brass (#b8cc6e / #d6b267) zodiac gears. Behind its shoulders rises a thick heavy broken iron-and-brass thorny laurel/zodiac ring "
            "with a clean gap at the top apex (keep bold black ink outlines on both inner and outer edges of the ring!), four carved brass beast-masks (lion, bull, eagle, seraph) on its pauldrons, "
            "holding two heavy brass astral scepter-staves, facing slightly left."
        ),
    },
    # === 9 ELITES ===
    {
        "id": "act1_elite_chariot",
        "tier": "elite",
        "act": 1,
        "suit": "cup",
        "title": "逆位战车·脱缰 (Act 1 Elite)",
        "covers": ["act1_elite_chariot"],
        "brief": (
            "Unbridled Runaway Tarot War-Chariot Sentinel: a fierce armored obsidian centaur-chariot chimera fusing a grim horned dark-iron charioteer upper torso "
            "onto a heavy spiked bronze war-carriage hull flanked by twin carved black-and-ash-grey snarling sphinx-hound prows and spoked iron wheels. "
            "Broken brass reins whip tightly around its gauntlets, abyss-teal (#63d8cb) spectral wave crests flaring along its armor rim, charging slightly left."
        ),
    },
    {
        "id": "act1_elite_emperor",
        "tier": "elite",
        "act": 1,
        "suit": "wand",
        "title": "逆位皇帝·独断 (Act 1 Elite)",
        "covers": ["act1_elite_emperor"],
        "brief": (
            "Rigid Iron-Usurper Throne Sentinel: a stocky towering tyrannical monarch encased in jagged dark-steel and scorched-crimson plate fused directly into a heavy spiked ram-horned iron throne carapace. "
            "Wears a severe bearded iron mask beneath a serrated iron crown, gripping an ember-orange (#efa05e) burning decree-scepter in one gauntlet and a heavy chained iron lock-orb in the other, immovable wide stance facing slightly left."
        ),
    },
    {
        "id": "act1_elite_knight",
        "tier": "elite",
        "act": 1,
        "suit": "sword",
        "title": "逆位骑士 (Act 1 Elite)",
        "covers": ["act1_elite_knight"],
        "brief": (
            "Reckless Blind-Charged Tarot Knight astride a compact rearing dark-armored warhorse (both horse and rider cleanly inside 10% margins!): "
            "jagged charcoal gothic plate armor with tattered dark plume, tilted visored helm glowing with icy-cyan (#7cd4ef) slit eyes, "
            "couching a notched cavalry broadsword straight forward-left, subtle antique brass and elemental runes engraved on the horse barding."
        ),
    },
    {
        "id": "act2_elite_chariot",
        "tier": "elite",
        "act": 2,
        "suit": "cup",
        "title": "逆位战车·狂奔 (Act 2 Elite)",
        "covers": ["act2_elite_chariot"],
        "brief": (
            "Rampaging Abyssal Bull-Chariot Juggernaut (distinct from a sphinx chariot): a massive armored minotaur-like dark bronze bull-beast "
            "welded into a razor-wheeled spiked iron war-prow, roaring with curved horns lowered toward the left, glowing abyss-teal (#63d8cb) tidal rune plating "
            "and thick iron shackles snapping at its shoulders, heavy charging silhouette."
        ),
    },
    {
        "id": "act2_elite_emperor",
        "tier": "elite",
        "act": 2,
        "suit": "wand",
        "title": "逆位皇帝·铁律 (Act 2 Elite)",
        "covers": ["act2_elite_emperor"],
        "brief": (
            "Cold Iron-Law Clockwork Inquisitor-Emperor (distinct from a seated throne): a tall relentless gothic bronze-and-obsidian automaton monarch "
            "in layered heavy judge-paladin armor with ram-skull pauldrons and glowing ember-orange (#efa05e) furnace-slit visor, "
            "wielding a towering ember-branded censor halberd in one hand and a heavy chained dark-stone tablet of edicts in the other, facing slightly left."
        ),
    },
    {
        "id": "act2_elite_queen",
        "tier": "elite",
        "act": 2,
        "suit": "sword",
        "title": "逆位王后 (Act 2 Elite)",
        "covers": ["act2_elite_queen"],
        "brief": (
            "Frost-Veiled Suspicious Gothic Queen Sentinel: a sharp-silhouetted regal armored sorceress in high-collared midnight-obsidian cloak and plated skirts, "
            "crowned with jagged ice-cyan (#7cd4ef) frost spires over a shadowed dark-iron veil-mask, holding a large spiked antique-brass & obsidian mirror-buckler shield "
            "forward and a long slender frost-edged sword upright, cold guarded stance facing slightly left."
        ),
    },
    {
        "id": "act3_elite_chariot",
        "tier": "elite",
        "act": 3,
        "suit": "cup",
        "title": "逆位战车·失控 (Act 3 Elite)",
        "covers": ["act3_elite_chariot"],
        "brief": (
            "Apocalyptic Star-Wheel Chariot Construct (distinct from animal/bull chariots): a terrifying gothic phantom engine formed of interlocking "
            "spiked obsidian and abyss-teal (#63d8cb) bladed war-wheels supporting a horned multi-armed spectral charioteer torso in jagged plate armor, "
            "cracking solid-outlined glowing teal energy whip-chains attached firmly to its gauntlets, lunging slightly left."
        ),
    },
    {
        "id": "act3_elite_emperor",
        "tier": "elite",
        "act": 3,
        "suit": "wand",
        "title": "逆位皇帝·暴政 (Act 3 Elite)",
        "covers": ["act3_elite_emperor"],
        "brief": (
            "Winged Obsidian Tyrant-Archon Emperor (distinct from throne/clockwork): an oppressive colossal armored warlord with sweeping jagged forged-iron "
            "gothic heraldic wings, towering horned imperial crown, heavy ember-orange (#efa05e) magma-cracked dark armor and trailing wrist chains, "
            "gripping a massive spiked obsidian executioner war-mace scepter, looming slightly left."
        ),
    },
    {
        "id": "act3_elite_king",
        "tier": "elite",
        "act": 3,
        "suit": "sword",
        "title": "逆位国王 (Act 3 Elite)",
        "covers": ["act3_elite_king"],
        "brief": (
            "Paranoia-Crowned Obsidian Sovereign Executioner King: a broad-shouldered towering monarch in jagged dark-steel gothic mail, heavy slate mantle, "
            "twin roaring storm-eagle pauldrons, iron crown with glowing ice-cyan (#7cd4ef) cold eyes beneath dark brow, "
            "gripping a colossal two-handed serrated executioner greatsword crackling with etched cyan runes, facing slightly left."
        ),
    },
    # === 12 NORMAL MONSTERS (Act 1-3 x 4 Suits) ===
    {
        "id": "act1_norm_sword",
        "tier": "normal",
        "act": 1,
        "suit": "sword",
        "title": "Act 1 宝剑小怪 (Ace & Three)",
        "covers": ["act1_sword_ace", "act1_sword_three"],
        "brief": (
            "Cracked-Heart Storm Crow Wraith: a hunched tattered slate-hooded raven-winged gothic phantom with beak-like iron mask, "
            "its armored chest split to reveal a carved dark crimson woodcut heart pierced by two short iron blades, "
            "clumsily lunging slightly left while gripping an oversized notched steel broadsword edged with icy-cyan (#7cd4ef) frost."
        ),
    },
    {
        "id": "act1_norm_cup",
        "tier": "normal",
        "act": 1,
        "suit": "cup",
        "title": "Act 1 圣杯小怪 (Two & Three)",
        "covers": ["act1_cup_two", "act1_cup_three"],
        "brief": (
            "Split-Mask Chalice Reveler Specter: a eerie hunched gothic masquerade wraith wearing a split weeping-and-grinning antique bronze theater mask, "
            "draped in heavy tattered damp slate-teal robes, holding two tilted ornate cracked bronze chalices with thick solid-ink-outlined abyss-teal (#63d8cb) mist curls pouring into a shield-barrier around its arm, facing slightly left."
        ),
    },
    {
        "id": "act1_norm_wand",
        "tier": "normal",
        "act": 1,
        "suit": "wand",
        "title": "Act 1 权杖小怪 (Ace & Two)",
        "covers": ["act1_wand_ace", "act1_wand_two"],
        "brief": (
            "Gnarled Cinder-Bark Imp Sentinel: a compact fierce dark-woodland construct with twisted charred-oak antlers, cracked charcoal-bark armored plates "
            "glowing with ember-orange (#efa05e) smoldering cracks, bracing behind a crooked burnt-timber buckler while gripping a knotted blazing wand-cudgel, facing slightly left."
        ),
    },
    {
        "id": "act1_norm_coin",
        "tier": "normal",
        "act": 1,
        "suit": "coin",
        "title": "Act 1 星币小怪 (Two & Three)",
        "covers": ["act1_coin_two", "act1_coin_three"],
        "brief": (
            "Crooked Mason-Scale Gargoyle: a squat broad-shouldered dark basalt and tarnished-brass gargoyle construct wearing a cracked stone artisan apron, "
            "carrying a tilted forged-brass balance staff hung with heavy notched pentacle coin-weights (#b8cc6e / #d6b267) in one claw and a blunt stone hammer in the other, facing slightly left."
        ),
    },
    {
        "id": "act2_norm_sword",
        "tier": "normal",
        "act": 2,
        "suit": "sword",
        "title": "Act 2 宝剑小怪 (Four & Seven)",
        "covers": ["act2_sword_four", "act2_sword_seven"],
        "brief": (
            "Sleepless Crypt-Thief Effigy: a gaunt predatory undead limestone-and-steel sentinel half-wrapped in tattered dark burial shrouds, "
            "wearing a cracked knight's sallet helm with one glowing icy-cyan (#7cd4ef) eye slit, hunched stealthily left clutching twin curved frost-steel thief blades and a slung dark cloth bundle."
        ),
    },
    {
        "id": "act2_norm_cup",
        "tier": "normal",
        "act": 2,
        "suit": "cup",
        "title": "Act 2 圣杯小怪 (Five & Six)",
        "covers": ["act2_cup_five", "act2_cup_six"],
        "brief": (
            "Weeping Cloister Fountain Gargoyle: a sorrowful hunched winged obsidian-stone abbey gargoyle draped in mossy tattered velvet vestments, "
            "clutching inverted cracked bronze chalices that pour solid-ink-outlined ribbons of luminous abyss-teal (#63d8cb) sorrow-water curling tightly around its legs, facing slightly left."
        ),
    },
    {
        "id": "act2_norm_wand",
        "tier": "normal",
        "act": 2,
        "suit": "wand",
        "title": "Act 2 权杖小怪 (Five & Six)",
        "covers": ["act2_wand_five", "act2_wand_six"],
        "brief": (
            "Scorched Arena Brawler-Fiend: a fierce horned cinder-hound-masked gladiator in battered blackened iron arena plates with a torn singed crimson triumph banner and crooked burnt laurel crown, "
            "crossing two heavy charred-oak ember-orange (#efa05e) flaming war-staves in a brawling stance facing slightly left."
        ),
    },
    {
        "id": "act2_norm_coin",
        "tier": "normal",
        "act": 2,
        "suit": "coin",
        "title": "Act 2 星币小怪 (Four & Seven)",
        "covers": ["act2_coin_four", "act2_coin_seven"],
        "brief": (
            "Hoarding Bronze Scarab-Warden: a heavy armored hunchbacked beetle-carapace golem built of riveted dark iron and forged-brass (#b8cc6e / #d6b267) shell plates, "
            "clamping three oversized notched brass pentacle coin-shields tightly across its chest and back with chains while gripping a heavy bronze mining maul, facing slightly left."
        ),
    },
    {
        "id": "act3_norm_sword",
        "tier": "normal",
        "act": 3,
        "suit": "sword",
        "title": "Act 3 宝剑小怪 (Eight & Ten)",
        "covers": ["act3_sword_eight", "act3_sword_ten"],
        "brief": (
            "Iron-Caged Blade Revenant: a tall jagged obsidian-armored phantom bound inside a wrought-iron torture ribcage frame with dark slate blindfold ribbons streaming behind its horned iron mask, "
            "bristling with jagged snapped dark-steel and icy-cyan (#7cd4ef) swords sprouting firmly from its iron cage shoulders and gauntlets, lunging slightly left."
        ),
    },
    {
        "id": "act3_norm_cup",
        "tier": "normal",
        "act": 3,
        "suit": "cup",
        "title": "Act 3 圣杯小怪 (Eight & Nine)",
        "covers": ["act3_cup_eight", "act3_cup_nine"],
        "brief": (
            "Abyssal Glutton-Prelate Leviathan: a hulking barnacled deep-sea gothic bishop monster wearing a crooked corroded bronze miter crown over a shadowy void hood, "
            "draped in heavy coiled abyss-teal (#63d8cb) kraken-like cloak folds and clutching stacked overflowing antique chalices in clawed armored gauntlets, facing slightly left."
        ),
    },
    {
        "id": "act3_norm_wand",
        "tier": "normal",
        "act": 3,
        "suit": "wand",
        "title": "Act 3 权杖小怪 (Eight & Ten)",
        "covers": ["act3_wand_eight", "act3_wand_ten"],
        "brief": (
            "Cinder-Burdened Flame Colossus: a massive bent-backed volcanic obsidian demon staggering forward under a heavy iron back-rack strapped with ten blazing ember-orange (#efa05e) charred staves "
            "fanning outward like fiery wings (all attached cleanly to the rack with dark ink outlines!), gripping a scorched iron brazier-club, facing slightly left."
        ),
    },
    {
        "id": "act3_norm_coin",
        "tier": "normal",
        "act": 3,
        "suit": "coin",
        "title": "Act 3 星币小怪 (Nine & Ten)",
        "covers": ["act3_coin_nine", "act3_coin_ten"],
        "brief": (
            "Vault-Cathedral Iron Golem: an ancient colossal gothic treasury guardian sculpted of cracked dark basalt arches, corroded forged-brass (#b8cc6e / #d6b267) filigree gears, "
            "heavy iron padlocks, and interlocking brass pentacle shields bolted across its broad torso, wielding a massive brass sanctuary key-halberd, facing slightly left."
        ),
    },
]


class RateLimitPauseError(RuntimeError):
    """Raised when >6 consecutive 429 events occur on a single request."""


def is_429_error(exc: Exception) -> bool:
    s = f"{type(exc).__name__}: {exc}"
    return ("429" in s) or ("RESOURCE_EXHAUSTED" in s)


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
    """Executes API call with progressive 429 backoff; never counts 429 against QA attempts."""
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
                    f"{label}: >{len(BACKOFF_429_SCHEDULE)} consecutive 429 RESOURCE_EXHAUSTED responses; pausing cleanly."
                ) from exc
            wait_s = BACKOFF_429_SCHEDULE[consec_429]
            consec_429 += 1
            print(f"  -> 429 rate-limit #{consec_429} on {label}, sleeping {wait_s}s (not counting QA retry)...", flush=True)
            time.sleep(wait_s)


def build_prompt(spec: dict, attempt: int, use_refs: bool, last_reason: str = "") -> str:
    suit_note = SUIT_ACCENTS[spec["suit"]]
    ref_clause = (
        "STYLE REFERENCE GUIDANCE: Match the bold dark #090a10 carved ink outlines, straight woodcut shadow hatching, and 3-tone cel shading of the attached Sword 3 & Sword 6 reference cards — "
        "STRICTLY DO NOT copy their dark starry sky or card background! Replace the entire background with 100% pure flat solid #FFFFFF studio white.\n\n"
        if use_refs
        else ""
    )
    escalation = ""
    if attempt > 1:
        escalation = (
            f"\nRETRY ESCALATION (Attempt {attempt}/3 — fix prior rejection: {last_reason}): "
            "MUST sit on 100% uniform pure #FFFFFF white backdrop with ZERO grey floor shadow, ZERO ground line, ZERO vignette, "
            "ZERO floating sparks/embers/dust disconnected from body, FULL body and weapons 100% unclipped inside 10% margins, "
            "and solid thick #090a10 ink outline sealing 100% of the creature silhouette!\n"
        )
    return (
        f"{ref_clause}"
        f"{MONSTER_STYLE_LOCK}\n"
        f"SUIT COLOR PALETTE ACCENT: {suit_note}.\n"
        f"{escalation}\n"
        f"MONSTER DESIGN BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}"
    )


def run_qa_gate(client: genai.Client, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qa_text = (
        f"Inspect this 1:1 sprite strictly for game monster '{spec['id']}' ({spec['title']}):\n"
        f"Expected design: {spec['brief']}\n"
        "Return JSON ONLY with these exact keys:\n"
        '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_ground": bool, '
        '"has_floating_detached_particles": bool, "full_body_unclipped": bool, '
        '"bold_dark_ink_closed_silhouette": bool, "has_frame_or_text": bool, '
        '"matches_arcana_identity": bool, "passed": bool, "reason": str}\n'
        "Strict rules for passed=true:\n"
        "- is_pure_solid_white_bg: true ONLY if background outside creature is 100% uniform flat pure #FFFFFF white (no grey gradient, no dark vignette, no fog).\n"
        "- has_floor_shadow_or_ground: false ONLY if there is ZERO cast floor shadow, ZERO dark smudge under feet, ZERO stone ground/platform.\n"
        "- has_floating_detached_particles: false ONLY if there are ZERO detached sparks, dust motes, pebbles, or floating droplets separated from the monster body.\n"
        "- full_body_unclipped: true ONLY if the entire creature (head/horns/crown, weapons, cape, feet/base) sits cleanly inside the canvas with visible white margin on all 4 edges.\n"
        "- bold_dark_ink_closed_silhouette: true ONLY if the entire silhouette is enclosed by bold dark #090a10 ink outlines (no open bright white highlights bleeding directly into the white background).\n"
        "- has_frame_or_text: false ONLY if there is ZERO border, frame, label, or text.\n"
        "- matches_arcana_identity: true if the gothic silhouette clearly reads as the requested Tarot enemy."
    )
    parts = [types.Part.from_bytes(data=img_bytes, mime_type="image/png"), qa_text]
    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=parts,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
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
        parsed = {"passed": False, "reason": f"Invalid JSON from QA: {raw_txt[:160]}"}

    strict_pass = (
        bool(parsed.get("passed"))
        and bool(parsed.get("is_pure_solid_white_bg"))
        and (not bool(parsed.get("has_floor_shadow_or_ground")))
        and (not bool(parsed.get("has_floating_detached_particles")))
        and bool(parsed.get("full_body_unclipped"))
        and bool(parsed.get("bold_dark_ink_closed_silhouette"))
        and (not bool(parsed.get("has_frame_or_text")))
        and bool(parsed.get("matches_arcana_identity"))
    )
    parsed["passed"] = strict_pass
    return parsed, qa_usage


def load_existing_state() -> dict:
    if REPORT_PATH.is_file():
        try:
            data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("results"), list):
                return data
        except Exception:
            pass
    return {
        "total_gen_calls": 0,
        "total_qa_calls": 0,
        "total_429_events": 0,
        "total_retries_qa": 0,
        "total_gen_cost_usd": 0.0,
        "total_qa_cost_usd": 0.0,
        "spent_usd": 0.0,
        "results": [],
    }


def save_report(
    *,
    specs: list[dict],
    records_by_id: dict[str, dict],
    total_gen_calls: int,
    total_qa_calls: int,
    total_429: int,
    total_retries_qa: int,
    total_gen_cost_usd: float,
    total_qa_cost_usd: float,
    budget_stopped: bool,
    rate_limited_paused: bool = False,
) -> None:
    ordered_ids = [s["id"] for s in specs]
    ordered_results = [records_by_id[mid] for mid in ordered_ids if mid in records_by_id]
    qa_failed = [r for r in ordered_results if r.get("status") == "qa_failed"]
    remaining = [
        {"id": s["id"], "status": records_by_id[s["id"]].get("status") if s["id"] in records_by_id else "not_started"}
        for s in specs
        if records_by_id.get(s["id"], {}).get("status") != "generated"
    ]
    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)
    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "aspect_ratio": "1:1",
        "image_size": "1K",
        "concurrency": 1,
        "budget_cap_usd": BUDGET_CAP_USD,
        "precall_buffer_usd": PRECALL_BUFFER_USD,
        "budget_stopped": budget_stopped,
        "rate_limited_paused": rate_limited_paused,
        "spent_usd": spent_usd,
        "remaining_budget_usd": round(max(0.0, BUDGET_CAP_USD - spent_usd), 6),
        "total_target": len(specs),
        "generated": sum(1 for r in ordered_results if r.get("status") == "generated"),
        "qa_failed": len(qa_failed),
        "remaining": len(remaining),
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "total_retries_qa": total_retries_qa,
        "total_gen_cost_usd": round(total_gen_cost_usd, 6),
        "total_qa_cost_usd": round(total_qa_cost_usd, 6),
        "qa_failed_ids": [r["id"] for r in qa_failed],
        "remaining_ids": remaining,
        "results": ordered_results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--ids", default="", help="Comma-separated monster IDs (default: all 24)")
    parser.add_argument("--force", action="store_true", help="Regenerate even if raw/<id>.png already exists")
    parser.add_argument("--no-refs", action="store_true", help="Skip attaching Sword 3/6 style reference images")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    selected_ids = {x.strip() for x in args.ids.split(",") if x.strip()}
    if selected_ids:
        known = {s["id"] for s in MONSTER_SPECS}
        unknown = selected_ids - known
        if unknown:
            raise ValueError(f"Unknown monster IDs: {sorted(unknown)}")
        target_specs = [s for s in MONSTER_SPECS if s["id"] in selected_ids]
    else:
        target_specs = list(MONSTER_SPECS)

    state = load_existing_state()
    records_by_id: dict[str, dict] = {
        r["id"]: r for r in state.get("results", []) if isinstance(r, dict) and "id" in r
    }
    total_gen_calls = int(state.get("total_gen_calls", 0))
    total_qa_calls = int(state.get("total_qa_calls", 0))
    total_429 = int(state.get("total_429_events", 0))
    total_retries_qa = int(state.get("total_retries_qa", 0))
    total_gen_cost_usd = float(state.get("total_gen_cost_usd", 0.0))
    total_qa_cost_usd = float(state.get("total_qa_cost_usd", 0.0))
    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)
    budget_stopped = False
    rate_limited_paused = False

    print(f"=== Enemy Monster Generator: {len(target_specs)} targets, current spent_usd=${spent_usd:.4f} / ${BUDGET_CAP_USD:.2f} ===", flush=True)

    for idx, spec in enumerate(target_specs):
        mid = spec["id"]
        out_path = RAW_DIR / f"{mid}.png"
        prev_rec = records_by_id.get(mid)

        if not args.force and out_path.is_file() and out_path.stat().st_size > 10_000:
            if prev_rec is None or prev_rec.get("status") != "generated":
                records_by_id[mid] = {
                    "id": mid,
                    "tier": spec["tier"],
                    "act": spec["act"],
                    "suit": spec["suit"],
                    "title": spec["title"],
                    "status": "generated",
                    "path": str(out_path),
                    "bytes": out_path.stat().st_size,
                    "attempts": prev_rec.get("attempts", 0) if prev_rec else 0,
                    "retries_429": prev_rec.get("retries_429", 0) if prev_rec else 0,
                    "rejected_attempts": prev_rec.get("rejected_attempts", 0) if prev_rec else 0,
                    "failed_attempts": prev_rec.get("failed_attempts", 0) if prev_rec else 0,
                    "gen_cost_usd": prev_rec.get("gen_cost_usd", 0.0) if prev_rec else 0.0,
                    "qa_cost_usd": prev_rec.get("qa_cost_usd", 0.0) if prev_rec else 0.0,
                    "errors": prev_rec.get("errors", []) if prev_rec else [],
                    "attempt_logs": prev_rec.get("attempt_logs", []) if prev_rec else [],
                }
            print(f"[{idx+1}/{len(target_specs)}] SKIP existing {mid}", flush=True)
            continue

        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        mon_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        mon_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        final_rec: dict | None = None
        last_reason = ""

        def on_429_event(exc: Exception) -> None:
            nonlocal retries_429, total_429
            retries_429 += 1
            total_429 += 1
            errors.append(f"429: {str(exc)[:180]}")

        qa_attempt = 0
        while qa_attempt < MAX_QA_ATTEMPTS:
            if spent_usd + PRECALL_BUFFER_USD > BUDGET_CAP_USD:
                print(f"[BUDGET STOP] spent=${spent_usd:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}. Halting before {mid}!", flush=True)
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            # Use Sword 3/6 refs on attempt 1 unless --no-refs; if rejected due to bg leakage, drop refs on retry
            use_refs = (not args.no_refs) and (attempt_num == 1) and SW3_REF.is_file() and SW6_REF.is_file()
            refs = [SW3_REF, SW6_REF] if use_refs else []
            prompt_txt = build_prompt(spec, attempt_num, use_refs, last_reason=last_reason)

            print(f"[{idx+1}/{len(target_specs)}] {mid} attempt {attempt_num}/{MAX_QA_ATTEMPTS} refs={[r.name for r in refs]} spent=${spent_usd:.4f}", flush=True)
            try:
                content_parts = [
                    types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp))
                    for rp in refs
                ] + [prompt_txt]

                def do_gen():
                    nonlocal total_gen_calls
                    total_gen_calls += 1
                    return client.models.generate_content(
                        model=GEN_MODEL,
                        contents=content_parts,
                        config=types.GenerateContentConfig(
                            response_modalities=["IMAGE"],
                            image_config=types.ImageConfig(
                                aspect_ratio="1:1",
                                image_size="1K",
                                output_mime_type="image/png",
                            ),
                        ),
                    )

                resp = call_with_429_backoff(do_gen, label=f"{mid} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage)
                mon_gen_cost += att_gen_cost
                total_gen_cost_usd += att_gen_cost
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                qa_attempt += 1
                total_qa_calls += 1
                qa, qa_usage = run_qa_gate(client, img_bytes, spec, on_429=on_429_event)
                mon_qa_cost += qa_usage["cost_usd"]
                total_qa_cost_usd += qa_usage["cost_usd"]
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                passed = bool(qa.get("passed"))
                last_reason = str(qa.get("reason", ""))[:180]
                attempt_logs.append({
                    "attempt": qa_attempt,
                    "refs": [r.name for r in refs],
                    "bytes": len(img_bytes),
                    "gen_cost_usd": att_gen_cost,
                    "qa_usage": qa_usage,
                    "qa": qa,
                })
                print(
                    f"  -> Gen OK ({len(img_bytes)} B, ${att_gen_cost:.4f}, total=${spent_usd:.4f}), QA pass={passed}: {last_reason}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "id": mid,
                        "tier": spec["tier"],
                        "act": spec["act"],
                        "suit": spec["suit"],
                        "title": spec["title"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": qa_attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "failed_attempts": non429_errors,
                        "gen_cost_usd": round(mon_gen_cost, 6),
                        "qa_cost_usd": round(mon_qa_cost, 6),
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break
                else:
                    rejected_attempts += 1
                    total_retries_qa += 1
                    rej_path = REJECTED_DIR / f"{mid}_rej_attempt{qa_attempt}.png"
                    rej_path.write_bytes(img_bytes)
                    if qa_attempt < MAX_QA_ATTEMPTS:
                        time.sleep(2.0)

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
            records_by_id[mid] = {
                "id": mid,
                "tier": spec["tier"],
                "act": spec["act"],
                "suit": spec["suit"],
                "title": spec["title"],
                "status": "budget_stopped" if budget_stopped else "rate_limited_paused",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(mon_gen_cost, 6),
                "qa_cost_usd": round(mon_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }
            save_report(
                specs=MONSTER_SPECS,
                records_by_id=records_by_id,
                total_gen_calls=total_gen_calls,
                total_qa_calls=total_qa_calls,
                total_429=total_429,
                total_retries_qa=total_retries_qa,
                total_gen_cost_usd=total_gen_cost_usd,
                total_qa_cost_usd=total_qa_cost_usd,
                budget_stopped=budget_stopped,
                rate_limited_paused=rate_limited_paused,
            )
            break

        if final_rec is None:
            final_rec = {
                "id": mid,
                "tier": spec["tier"],
                "act": spec["act"],
                "suit": spec["suit"],
                "title": spec["title"],
                "status": "qa_failed" if len(attempt_logs) > 0 else "error_failed",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(mon_gen_cost, 6),
                "qa_cost_usd": round(mon_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        records_by_id[mid] = final_rec
        save_report(
            specs=MONSTER_SPECS,
            records_by_id=records_by_id,
            total_gen_calls=total_gen_calls,
            total_qa_calls=total_qa_calls,
            total_429=total_429,
            total_retries_qa=total_retries_qa,
            total_gen_cost_usd=total_gen_cost_usd,
            total_qa_cost_usd=total_qa_cost_usd,
            budget_stopped=False,
            rate_limited_paused=False,
        )
        if idx < len(target_specs) - 1:
            time.sleep(INTER_CALL_PAUSE_SEC)

    print(
        f"[FINISH] spent_usd=${spent_usd:.4f} gen_calls={total_gen_calls} qa_calls={total_qa_calls} 429s={total_429} budget_stopped={budget_stopped}",
        flush=True,
    )
    return 2 if rate_limited_paused else 0


if __name__ == "__main__":
    raise SystemExit(main())
