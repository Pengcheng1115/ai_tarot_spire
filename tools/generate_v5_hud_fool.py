#!/usr/bin/env python3
"""
Vertex AI v5 Asset Generator (16 Assets: Fool Idle + 7 Status Icons + 7 HUD Icons + Shop BG).
Runs in gemini_surf_buddy .venv python (uses google.genai).

Hard rules enforced:
- Concurrency = 1 (strictly sequential)
- Separate 429 rate-limit exponential backoff [30, 60, 90, 120, 120, 120]s from max 3 QA attempts
- Hard budget cap $2.50 with PRECALL_BUFFER_USD = 0.09 (halt before calling if spent + 0.09 > 2.50)
- Persistent JSON report at 美术母版/全美术补齐_v5/v5_assets_report.json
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
FOOL_CARD_REF = ROOT / "prototype" / "public" / "assets" / "arcana" / "major_00_fool.webp"

OUT_DIR = ROOT / "美术母版" / "全美术补齐_v5"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
REPORT_PATH = OUT_DIR / "v5_assets_report.json"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 2.50
PRECALL_BUFFER_USD = 0.09
BACKOFF_429_SCHEDULE = [30, 60, 90, 120, 120, 120]
RETRY_WAIT_OTHER_SEC = 8
MAX_QA_ATTEMPTS = 3
MAX_NON429_ERRORS = 3
INTER_CALL_PAUSE_SEC = 1.5

IMAGE_OUTPUT_COST_USD = 0.0672
INPUT_TOKEN_RATE_PER_M = 0.50
THOUGHTS_TOKEN_RATE_PER_M = 3.00
QA_INPUT_RATE_PER_M = 0.50
QA_OUTPUT_RATE_PER_M = 3.00

FOOL_STYLE_LOCK = (
    "DARK GOTHIC-TAROT WOODCUT CEL-PAINTED PROTAGONIST SPRITE (2D GAME CHARACTER ART): "
    "Full-body standing Protagonist '0 · The Fool' rendered in rich obsidian-emerald woodcut & crisp 3-tone cel shading "
    "(bold confident #090a10 carved ink linework, crisp straight directional shadow hatching, deep obsidian blacks, and antique brass highlights) "
    "matching the Sword 3 & Sword 6 woodcut reference cards and adapting the costume design of major_00_fool.webp. "
    "DIRECTION (CRITICAL): 3/4 dynamic battle stance FACING RIGHT (head, eyes, torso, stepping boots, and extended rose hand clearly facing toward the RIGHT edge of the image toward enemies!). "
    "SILHOUETTE SEALING REQUIREMENT (CRITICAL): Every single outer edge AND interior pale surface (the rose petals, ruffled collar, puffy sleeves, face, skin) "
    "MUST be enclosed by a heavy, continuous #090a10 dark exterior ink outline! "
    "NEVER use pure flat #FFFFFF white on the white rose, shirt sleeves, ruffled collar, or face — shade all pale areas in warm antique parchment (#bfb39b), dusty ivory (#b8ab92), and ink cross-hatching! "
    "SOLO CHARACTER ONLY: ZERO dog, ZERO cliff, ZERO sun or mountains, ZERO cast floor shadow, ZERO ground line, ZERO frame/border, ZERO text or Roman numerals. "
    "Full head-to-boots body occupying roughly 62%-76% height with >= 10% clean flat #FFFFFF pure white studio margin on ALL 4 edges (top, bottom, left, right)."
)

ICON_STYLE_LOCK = (
    "DARK GOTHIC-TAROT WOODCUT GAME HUD/STATUS EMBLEM (2D VECTOR-ENGRAVED SPRITE): "
    "Single cohesive, bold, crisp dark gothic-tarot carved ink emblem matching deep obsidian-emerald (#090a10..#121c1a), "
    "forged antique brass (#d6b267 / #f2d590), muted slate, and jewel-toned arcane highlights, "
    "drawn with thick confident #090a10 black outer ink contours and crisp woodcut hatching + clean 3-tone cel shading. "
    "SILHOUETTE SEALING REQUIREMENT (CRITICAL): Every single outer edge of the emblem MUST be enclosed by a solid thick #090a10 dark ink outline "
    "(NEVER leave un-outlined bright highlights bleeding into white! Shade any bright ivory/silver/pearl surfaces in warm antique parchment #bfb39b or silver-slate #8d959e — NEVER pure #FFFFFF!). "
    "COMPOSITION & ISOLATION (STRICTLY MANDATORY): "
    "One unified, strongly-connected silhouette centered inside the 1:1 square with generous >= 12% pure white empty margin on ALL 4 edges (top, bottom, left, right — ZERO clipped points!). "
    "Sitting on a 100% uniform flat solid #FFFFFF pure white studio background ONLY — "
    "ZERO cast floor shadow, ZERO ground plane, ZERO dark square backdrop behind the icon, ZERO vignette, "
    "ZERO detached floating dust/sparks/crumbs/droplets separated from the emblem, ZERO text, ZERO letters, ZERO numbers or Roman numerals."
)

SHOP_BG_STYLE = (
    "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
    "Dark gothic-tarot woodcut architectural interior illustration (16:9 widescreen full-bleed) with bold #090a10 carved ink outlines, "
    "crisp straight directional line hatching, 3-tone flat cel shading, deep obsidian-emerald (#090a10..#121c1a) shadows, "
    "muted pomegranate-velvet drapery, and restrained tarnished antique forged-brass (#d6b267 / #f2d590) accents. "
    "STRICTLY NO oil-paint blur, NO cartoon gloss, NO bright blinding highlights in the center. "
    "STAGE READABILITY (CRITICAL): Keep a wide, calm, low-contrast dark obsidian-emerald & deep velvet center zone (middle 60% width x 65% height) "
    "so foreground shop cards, relic displays, and price badges remain crisp and effortless to read! "
    "STRICTLY ZERO characters, ZERO shopkeeper, ZERO hands, ZERO monsters, ZERO UI buttons/cards, ZERO text, ZERO Roman numerals, ZERO outer frames or borders."
)

ASSET_SPECS: list[dict] = [
    # 1. Protagonist Fool Idle (1:1)
    {
        "id": "fool_idle",
        "batch": "FOOL",
        "subgroup": "player",
        "aspect": "1:1",
        "title": "0 · 愚者主角站姿立绘 (面朝右侧)",
        "brief": (
            "Full-body standing Protagonist '0 · The Fool' in 3/4 battle stance FACING RIGHT toward enemies: "
            "tousled dark-olive hair, crimson feathered beret cap, dark mossy-green embroidered tunic with subtle forged-brass trim & filigree cuffs, "
            "warm antique-parchment (#bfb39b) ruffled collar and undershirt cuffs, weathered brown-gold traveler boots planted firmly, "
            "a knotted wooden travel staff with patterned cloth satchel slung over his shoulder, and one hand extended forward-right holding a pale parchment-shaded rose (#bfb39b petals with thick #090a10 ink outline). "
            "Zero dog, zero cliff, zero background, 100% flat pure #FFFFFF white backdrop."
        ),
    },
    # 2-8. 7 Status Icons (1:1)
    {
        "id": "status_vulnerable",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "易伤状态图标 (Vulnerable)",
        "brief": (
            "Cracked dark-slate and tarnished-brass armor breastplate emblem pierced sharply across its diagonal split by a glowing ruby-crimson blade slit flare "
            "(all fused cleanly into ONE single solid ink-outlined shield/plate silhouette, ZERO detached flying shards or sparks)."
        ),
    },
    {
        "id": "status_weak",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "虚弱状态图标 (Weak)",
        "brief": (
            "A snapped tarnished steel-and-iron sword whose fractured blade tip droops downward bound tightly to the crossguard and hilt by heavy dark-iron chains "
            "(one single joined connected silhouette with thick #090a10 outline, ZERO floating disconnected chain links or sparks)."
        ),
    },
    {
        "id": "status_frail",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "脆弱状态图标 (Frail)",
        "brief": (
            "A round forged-brass and dark-slate buckler shield cracked steeply down the middle with deep jagged obsidian fissure lines and chipped rim notches, "
            "held together as ONE single cohesive fractured shield emblem (do NOT separate into two disconnected halves!)."
        ),
    },
    {
        "id": "status_sharpness",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "锋锐状态图标 (Sharpness)",
        "brief": (
            "A keen forged-brass & icy-cyan honed dagger pointing upward mounted solidly over a crisp radiant four-pointed antique-gold star aura crest "
            "fused directly behind its hilt and blade into ONE single connected emblem (ZERO detached floating sparks)."
        ),
    },
    {
        "id": "status_resolve",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "坚毅状态图标 (Resolve)",
        "brief": (
            "A fortified dark obsidian-and-forged-brass bastion rune anvil / armored bulwark crest engraved at center with a steady luminous emerald-teal protection glyph."
        ),
    },
    {
        "id": "status_mark",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "星痕印记状态图标 (Mark)",
        "brief": (
            "A forged-brass celestial all-seeing eye & intersecting astrolabe reticle sigil medallion with a sharp crimson-amber iris core joined cleanly by brass crosshairs."
        ),
    },
    {
        "id": "status_tide",
        "batch": "STATUS",
        "subgroup": "status",
        "aspect": "1:1",
        "title": "潮汐状态图标 (Tide)",
        "brief": (
            "An ornate forged-brass crescent moon cradling a single sculptural swirling abyss-teal (#63d8cb) ocean wave crest fused smoothly inside the crescent curve "
            "(solid thick #090a10 ink contours around both moon and wave, ZERO detached water droplets!)."
        ),
    },
    # 9-15. 7 HUD / Map Icons (1:1)
    {
        "id": "hud_hp_heart",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "生命值红心容器 (HP Heart)",
        "brief": (
            "An ornate faceted crimson ruby heart vessel framed tightly in sculpted antique forged-brass gothic filigree tendrils and dark obsidian bezel."
        ),
    },
    {
        "id": "hud_stardust",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "星尘货币图标 (Stardust)",
        "brief": (
            "Stacked forged-brass astrolabe pentacle coins fused cleanly onto a cluster of glowing golden stardust crystals emerging from behind the coins "
            "(ONE connected compact emblem with bold #090a10 ink outline, ZERO loose scattered dust crumbs or detached sparkles!)."
        ),
    },
    {
        "id": "hud_shield",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "格挡盾牌图标 (Shield)",
        "brief": (
            "A classic gothic forged-brass and dark-iron heraldic kite shield boss emblem with raised central brass rivet, riveted rim, and incised cross-star ribs."
        ),
    },
    {
        "id": "hud_deck_back",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "卡组牌背微章 (Deck Back)",
        "brief": (
            "An upright mini gothic Tarot card back emblem centered cleanly inside the 1:1 square with 14% white margin, featuring deep obsidian-emerald face, "
            "ornate antique gold astrolabe geometry, double brass border filigree, and thick #090a10 outer ink outline (ZERO text or Roman numerals)."
        ),
    },
    {
        "id": "hud_energy_core",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "能量核心星盘 (Energy Core)",
        "brief": (
            "A luminous forged-brass octagram astral compass power core enclosing a radiant golden-and-teal celestial core orb welded solidly inside the brass ring."
        ),
    },
    {
        "id": "hud_fool_token",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "地图愚者棋子标 (Fool Token)",
        "brief": (
            "A golden sculpted tabletop map-marker pawn medallion bearing the unmistakable silhouette bust of The Fool wearing his crimson feathered cap and ruffled brass collar on a flared brass pawn base."
        ),
    },
    {
        "id": "hud_empty_companion_seal",
        "batch": "HUD",
        "subgroup": "hud",
        "aspect": "1:1",
        "title": "空伴星锁定符印 (Empty Companion Seal)",
        "brief": (
            "A dormant dark-slate and muted tarnished-brass crescent star-shrine lock sigil medallion: calm low-saturation slate-obsidian crescent moon framing a sealed octagonal keyhole rune."
        ),
    },
    # 16. Shop Background (16:9)
    {
        "id": "shop_bg",
        "batch": "SHOP",
        "subgroup": "arena",
        "aspect": "16:9",
        "title": "III 皇后星尘商店背景 (16:9)",
        "brief": (
            "Dark obsidian-emerald Gothic woodcut interior of 'III · Empress' arcane curiosity velvet shop: "
            "tarnished forged-brass apothecary & curiosity display shelves, pomegranate-crimson velvet arched drapes, small glass phials, brass scales, and hanging astrolabe lanterns "
            "framing ONLY the outer left/right walls and upper gothic arch edge, with a subtle dark velvet & carved wood merchant counter rail along the lower edge. "
            "Across the entire wide central zone lies a calm, dark, unobstructed low-contrast obsidian-emerald & deep indigo velvet backdrop so foreground cards, relics, and price labels read effortlessly. "
            "ZERO characters, ZERO shopkeeper, ZERO hands, ZERO UI overlays, ZERO text or Roman numerals."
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
            print(f"  -> 429 #{consec_429} on {label}, sleeping {wait_s}s (not counting QA retry)...", flush=True)
            time.sleep(wait_s)


def build_prompt(spec: dict, attempt: int, last_reason: str = "") -> tuple[str, list[Path]]:
    batch = spec["batch"]
    refs: list[Path] = []

    if batch == "FOOL":
        # Attach woodcut refs + major_00_fool on attempt 1; if prior rejection leaked dark bg, drop SW3/SW6 on retry
        if attempt == 1:
            for r in (SW3_REF, SW6_REF, FOOL_CARD_REF):
                if r.is_file():
                    refs.append(r)
        elif attempt == 2 and FOOL_CARD_REF.is_file():
            refs.append(FOOL_CARD_REF)
        ref_clause = (
            "REFERENCE GUIDANCE: Match the bold #090a10 woodcut outlines & 3-tone cel shading of the Sword 3/6 reference cards "
            "and the Protagonist '0 · The Fool' costume design (crimson feathered beret, dark mossy-green embroidered tunic, staff+satchel, pale rose) from major_00_fool.webp — "
            "STRICTLY DO NOT copy any sunset sky, mountains, dog, starry clouds, or corner frame! Isolate the lone Protagonist on 100% pure flat solid #FFFFFF white.\n\n"
            if refs
            else ""
        )
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}): "
            "MUST be facing RIGHT in 3/4 stance, solo character (no dog/ground/shadow), on 100% uniform pure #FFFFFF white backdrop, "
            "with >= 10% white margin on all 4 edges, bold thick #090a10 exterior ink outline sealing the entire silhouette including the pale rose (#bfb39b) and collar (#bfb39b)!\n"
            if attempt > 1
            else ""
        )
        return f"{ref_clause}{FOOL_STYLE_LOCK}{esc}\n\nCHARACTER BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}", refs

    if batch in ("STATUS", "HUD"):
        # Pure #FFFFFF icons: never attach dark starry SW3/SW6 refs (avoids dark square leakage)
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}): "
            "MUST sit on 100% uniform flat pure #FFFFFF white backdrop with ZERO shadow, ZERO dark box behind it, "
            "ZERO detached floating specks/sparks/droplets, >= 12% clean white margin on ALL 4 edges, "
            "solid thick #090a10 outer ink outline sealing 100% of the icon, and ZERO text/numbers!"
            if attempt > 1
            else ""
        )
        return f"{ICON_STYLE_LOCK}{esc}\n\nICON BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}", refs

    # SHOP (16:9)
    if SW3_REF.is_file() and SW6_REF.is_file():
        refs = [SW3_REF, SW6_REF]
    esc = (
        f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}): "
        "Keep central 60% width x 65% height calm, dark, and unobstructed! ZERO characters, ZERO shopkeeper, ZERO text/numerals/frames."
        if attempt > 1
        else ""
    )
    return f"{SHOP_BG_STYLE}{esc}\n\nSHOP INTERIOR BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}", refs


def run_qa_gate(client: genai.Client, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    batch = spec["batch"]
    parts: list = [types.Part.from_bytes(data=img_bytes, mime_type="image/png")]

    if batch == "FOOL":
        if FOOL_CARD_REF.is_file():
            parts.append(types.Part.from_bytes(data=FOOL_CARD_REF.read_bytes(), mime_type=mime_for(FOOL_CARD_REF)))
        qa_text = (
            "Inspect Image 1 strictly as a 1:1 game sprite for Protagonist '0 · The Fool' (Image 2 is the Fool Tarot card costume reference).\n"
            f"Design brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_ground": bool, '
            '"has_floating_detached_particles": bool, "full_body_unclipped": bool, '
            '"bold_dark_ink_closed_silhouette": bool, "facing_right": bool, '
            '"has_dog_or_env": bool, "has_frame_or_text": bool, "matches_fool_identity": bool, '
            '"passed": bool, "reason": str}\n'
            "Strict rules for passed=true:\n"
            "- is_pure_solid_white_bg: true ONLY if background outside character is 100% uniform flat pure #FFFFFF white.\n"
            "- has_floor_shadow_or_ground: false ONLY if ZERO cast shadow, ZERO dark smudge under boots, ZERO stone/cliff ground.\n"
            "- has_floating_detached_particles: false ONLY if ZERO detached sparkles, petals, or dust motes.\n"
            "- full_body_unclipped: true ONLY if cap feather, rose, staff, satchel, and boots all sit inside canvas with visible white margin on all 4 edges.\n"
            "- bold_dark_ink_closed_silhouette: true ONLY if entire outer silhouette (including pale rose and collar!) is enclosed by dark #090a10 ink outline.\n"
            "- facing_right: true ONLY if the character is clearly facing/turning toward the RIGHT side of the image.\n"
            "- has_dog_or_env: false ONLY if there is NO dog and NO cliff/sky/scenery.\n"
            "- has_frame_or_text: false ONLY if ZERO frame, border, text, or numerals.\n"
            "- matches_fool_identity: true if feathered crimson cap, mossy-green tunic, staff+satchel, and pale rose match The Fool."
        )
    elif batch in ("STATUS", "HUD"):
        qa_text = (
            f"Inspect this 1:1 transparent-cutout source icon '{spec['id']}' ({spec['title']}):\n"
            f"Brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_dark_box": bool, '
            '"has_severe_detached_debris": bool, "full_object_unclipped": bool, '
            '"bold_dark_ink_closed_silhouette": bool, "has_text_or_numerals": bool, '
            '"matches_brief": bool, "passed": bool, "reason": str}\n'
            "Strict rules for passed=true:\n"
            "- is_pure_solid_white_bg: true ONLY if background outside icon is uniform flat pure #FFFFFF white.\n"
            "- has_floor_shadow_or_dark_box: false ONLY if ZERO floor shadow, ZERO ground smudge, ZERO dark card box behind the icon.\n"
            "- has_severe_detached_debris: false ONLY if single cohesive connected silhouette (fail if separated shards/droplets/sparks/coins float disconnected).\n"
            "- full_object_unclipped: true ONLY if entire icon sits cleanly inside canvas with generous white margin on all 4 edges.\n"
            "- bold_dark_ink_closed_silhouette: true ONLY if outer edge is enclosed by dark #090a10 ink outline (no bright white highlight bleeding open into white bg).\n"
            "- has_text_or_numerals: false ONLY if ZERO words, letters, digits, or Roman numerals.\n"
            "- matches_brief: true if icon clearly reads as requested subject."
        )
    else:  # SHOP
        qa_text = (
            f"Inspect this 16:9 shop interior backdrop '{spec['id']}' ({spec['title']}):\n"
            f"Brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_dark_gothic_woodcut_style": bool, "calm_readable_center_zone": bool, '
            '"has_characters_or_hands": bool, "has_text_or_border": bool, "matches_brief": bool, '
            '"passed": bool, "reason": str}\n'
            "Strict rules for passed=true:\n"
            "- is_dark_gothic_woodcut_style: true if crisp dark obsidian-emerald & tarnished-brass gothic woodcut style.\n"
            "- calm_readable_center_zone: true ONLY if the wide central zone is dark, quiet, and uncluttered for foreground cards/relics.\n"
            "- has_characters_or_hands: false ONLY if ZERO people, shopkeepers, silhouettes, or hands appear.\n"
            "- has_text_or_border: false ONLY if ZERO text, price tags, Roman numerals, or outer picture frame.\n"
            "- matches_brief: true."
        )

    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=parts + [qa_text],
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

    if batch == "FOOL":
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_pure_solid_white_bg"))
            and (not bool(parsed.get("has_floor_shadow_or_ground")))
            and (not bool(parsed.get("has_floating_detached_particles")))
            and bool(parsed.get("full_body_unclipped"))
            and bool(parsed.get("bold_dark_ink_closed_silhouette"))
            and bool(parsed.get("facing_right"))
            and (not bool(parsed.get("has_dog_or_env")))
            and (not bool(parsed.get("has_frame_or_text")))
            and bool(parsed.get("matches_fool_identity"))
        )
    elif batch in ("STATUS", "HUD"):
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_pure_solid_white_bg"))
            and (not bool(parsed.get("has_floor_shadow_or_dark_box")))
            and (not bool(parsed.get("has_severe_detached_debris")))
            and bool(parsed.get("full_object_unclipped"))
            and bool(parsed.get("bold_dark_ink_closed_silhouette"))
            and (not bool(parsed.get("has_text_or_numerals")))
            and bool(parsed.get("matches_brief"))
        )
    else:
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_dark_gothic_woodcut_style"))
            and bool(parsed.get("calm_readable_center_zone"))
            and (not bool(parsed.get("has_characters_or_hands")))
            and (not bool(parsed.get("has_text_or_border")))
            and bool(parsed.get("matches_brief"))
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
    all_specs: list[dict],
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
    ordered_ids = [s["id"] for s in all_specs]
    ordered_results = [records_by_id[aid] for aid in ordered_ids if aid in records_by_id]
    qa_failed = [r for r in ordered_results if r.get("status") == "qa_failed"]
    remaining = [
        {"id": s["id"], "batch": s["batch"], "status": records_by_id[s["id"]].get("status") if s["id"] in records_by_id else "not_started"}
        for s in all_specs
        if records_by_id.get(s["id"], {}).get("status") != "generated"
    ]
    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)
    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "concurrency": 1,
        "budget_cap_usd": BUDGET_CAP_USD,
        "precall_buffer_usd": PRECALL_BUFFER_USD,
        "budget_stopped": budget_stopped,
        "rate_limited_paused": rate_limited_paused,
        "spent_usd": spent_usd,
        "remaining_budget_usd": round(max(0.0, BUDGET_CAP_USD - spent_usd), 6),
        "total_target": len(all_specs),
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
    parser.add_argument("--batch", default="ALL", help="Comma-separated batches: FOOL, STATUS, HUD, SHOP, or ALL")
    parser.add_argument("--ids", default="", help="Optional comma-separated asset IDs")
    parser.add_argument("--force", action="store_true", help="Regenerate even if raw/<id>.png already exists")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    all_specs = list(ASSET_SPECS)
    assert len(all_specs) == 16, f"Expected 16 v5 assets, got {len(all_specs)}"

    sel_batches = {x.strip().upper() for x in args.batch.split(",") if x.strip()}
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()}

    if sel_ids:
        known = {s["id"] for s in all_specs}
        unknown = sel_ids - known
        if unknown:
            raise ValueError(f"Unknown asset IDs: {sorted(unknown)}")
        target_specs = [s for s in all_specs if s["id"] in sel_ids]
    elif "ALL" in sel_batches:
        target_specs = list(all_specs)
    else:
        valid_b = {"FOOL", "STATUS", "HUD", "SHOP"}
        unknown_b = sel_batches - valid_b
        if unknown_b:
            raise ValueError(f"Unknown batches: {sorted(unknown_b)}")
        target_specs = [s for s in all_specs if s["batch"] in sel_batches]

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

    print(
        f"=== v5 HUD & Fool Generator: {len(target_specs)}/{len(all_specs)} targets | "
        f"spent=${spent_usd:.4f} / ${BUDGET_CAP_USD:.2f} ===",
        flush=True,
    )

    for idx, spec in enumerate(target_specs):
        aid = spec["id"]
        out_path = RAW_DIR / f"{aid}.png"
        prev_rec = records_by_id.get(aid)

        if not args.force and out_path.is_file() and out_path.stat().st_size > 10_000:
            if prev_rec is None or prev_rec.get("status") != "generated":
                records_by_id[aid] = {
                    "id": aid,
                    "batch": spec["batch"],
                    "aspect": spec["aspect"],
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
            print(f"[{idx+1}/{len(target_specs)}] SKIP existing {aid}", flush=True)
            continue

        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        asset_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        asset_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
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
                print(
                    f"[BUDGET STOP] spent=${spent_usd:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}. Halting before {aid}!",
                    flush=True,
                )
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt, refs = build_prompt(spec, attempt_num, last_reason=last_reason)
            print(
                f"[{idx+1}/{len(target_specs)}] [{spec['batch']} {spec['aspect']}] {aid} "
                f"attempt {attempt_num}/{MAX_QA_ATTEMPTS} refs={[r.name for r in refs]} spent=${spent_usd:.4f}",
                flush=True,
            )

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
                                aspect_ratio=spec["aspect"],
                                image_size="1K",
                                output_mime_type="image/png",
                            ),
                        ),
                    )

                resp = call_with_429_backoff(do_gen, label=f"{aid} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage)
                asset_gen_cost += att_gen_cost
                total_gen_cost_usd += att_gen_cost
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                qa_attempt += 1
                total_qa_calls += 1
                qa, qa_usage = run_qa_gate(client, img_bytes, spec, on_429=on_429_event)
                asset_qa_cost += qa_usage["cost_usd"]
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
                        "id": aid,
                        "batch": spec["batch"],
                        "aspect": spec["aspect"],
                        "title": spec["title"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": qa_attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "failed_attempts": non429_errors,
                        "gen_cost_usd": round(asset_gen_cost, 6),
                        "qa_cost_usd": round(asset_qa_cost, 6),
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break
                else:
                    rejected_attempts += 1
                    total_retries_qa += 1
                    rej_path = REJECTED_DIR / f"{aid}_rej_attempt{qa_attempt}.png"
                    rej_path.write_bytes(img_bytes)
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
            records_by_id[aid] = {
                "id": aid,
                "batch": spec["batch"],
                "aspect": spec["aspect"],
                "title": spec["title"],
                "status": "budget_stopped" if budget_stopped else "rate_limited_paused",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(asset_gen_cost, 6),
                "qa_cost_usd": round(asset_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }
            save_report(
                all_specs=all_specs,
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
                "id": aid,
                "batch": spec["batch"],
                "aspect": spec["aspect"],
                "title": spec["title"],
                "status": "qa_failed" if len(attempt_logs) > 0 else "error_failed",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(asset_gen_cost, 6),
                "qa_cost_usd": round(asset_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        records_by_id[aid] = final_rec
        save_report(
            all_specs=all_specs,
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
