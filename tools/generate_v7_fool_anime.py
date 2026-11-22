#!/usr/bin/env python3
"""
v7 Japanese Anime Fusion Protagonist '0 · The Fool' (日系黑曜鎏金星象旅人) Generator & Cutout Pipeline.

Strict scope:
- Writes ONLY under:
  - tools/generate_v7_fool_anime.py (this file)
  - 美术母版/全美术补齐_v7_愚者融合/
  - prototype/public/assets/player/fool_idle.webp (only on --phase select / --deploy)
- Never loads external screenshots from 美术标杆/ or modifies TS/CSS/JSON/other images.

Usage:
  1. Backup v6 fool_idle.webp -> fool_idle_v6_backup.webp/.png (system python):
     python tools/generate_v7_fool_anime.py --phase backup
  2. Sequential Vertex generation with pure art-style refs (gemini_surf_buddy .venv python):
     C:\\Users\\82362\\.gemini\\antigravity\\scratch\\gemini_surf_buddy\\.venv\\Scripts\\python.exe tools/generate_v7_fool_anime.py --phase gen
  3. Cutout via process_v5_hud_fool.process_white_bg_cutout & 3-row fusion contact sheet (system python):
     python tools/generate_v7_fool_anime.py --phase post --best cand1
  4. After visual inspection via read_file, deploy winning candidate & refresh contact sheet:
     python tools/generate_v7_fool_anime.py --phase select --best cand2
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
TOOLS_DIR = ROOT / "tools"
OUT_DIR = ROOT / "美术母版" / "全美术补齐_v7_愚者融合"
RAW_DIR = OUT_DIR / "raw"
PRECLEAN_DIR = OUT_DIR / "preclean"
REJECTED_DIR = OUT_DIR / "rejected"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
CUTOUT_WEBP_DIR = OUT_DIR / "cutout_webp"

GEN_REPORT_PATH = OUT_DIR / "v7_fool_gen_report.json"
CUTOUT_AUDIT_PATH = OUT_DIR / "v7_fool_cutout_audit.json"
CONTACT_SHEET_PATH = OUT_DIR / "2026-11-22_愚者日系融合_全卡同框自检总览.png"

PROD_FOOL_WEBP = ROOT / "prototype" / "public" / "assets" / "player" / "fool_idle.webp"
BACKUP_V6_WEBP = OUT_DIR / "fool_idle_v6_backup.webp"
BACKUP_V6_PNG = OUT_DIR / "fool_idle_v6_backup.png"
BACKUP_V5_WEBP = ROOT / "美术母版" / "全美术补齐_v6_愚者" / "fool_idle_v5_backup.webp"

# Strictly internal Japanese anime card art-style anchors ONLY (NEVER any 美术标杆/ external screenshot)
GROK_STYLE_REF = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_grok_c08.png"
DEEPSEEK_STYLE_REF = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_deepseek_c08.png"
SWORD06_CARD_WEBP = ROOT / "prototype" / "public" / "assets" / "cards" / "sword_06.webp"

GEMINI_CUTOUT = ROOT / "prototype" / "public" / "assets" / "chars_cutout" / "gemini.webp"
CLAUDE_CUTOUT = ROOT / "prototype" / "public" / "assets" / "chars_cutout" / "claude.webp"
BOSS_DEATH_WEBP = ROOT / "prototype" / "public" / "assets" / "enemies" / "act1_boss_death.webp"
ACT1_ARENA_WEBP = ROOT / "prototype" / "public" / "assets" / "arenas" / "act1_arena.webp"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 0.85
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

ANIME_STYLE_CORE = (
    "HIGH-END JAPANESE ANIME RPG CHARACTER SPRITE — '0 · THE FOOL' (OBSIDIAN & GILDED STAR-SEEKER):\n"
    "Full-body standing character sprite of an ORIGINAL handsome Japanese anime young male occult tarot traveler.\n\n"
    "PURE ART-STYLE & RENDERING TRANSFER (FROM THE 2 ATTACHED ANIME CARD REFERENCES):\n"
    "- Copy ONLY the crisp, thin dark-sepia/indigo anime ink linework (~1-2px delicate tapered strokes, fine eyelash & hair-strand lines, "
    "NOT heavy thick Western comic-book black marker, NOT coarse woodcut crosshatching!), luminous jewel-like multi-layered anime eyes, "
    "soft cel-shaded + smooth gradient coloring on hair and drapery, and ornate filigree warm antique forged-gold trim.\n"
    "- STRICT DO-NOT-COPY RULE: DO NOT copy any character's hair color, gender, ribbon, maid dress, apron, animal/whale ears, "
    "demon horns, bat wings, halo, giant axe, card frame border, or dark starry night sky from the style references! "
    "Ignore the dark backgrounds of the style references completely — output on 100% pure flat solid #FFFFFF white.\n\n"
    "ORIGINAL PROTAGONIST DESIGN ('0 · THE FOOL'):\n"
    "- ANATOMY & HEAD: Tall, slender, graceful Japanese anime young man proportions (light-novel / gacha-RPG bishounen elegance; NOT bulky comic muscles). "
    "Bareheaded (NO hat, NO beret, NO hood). Dynamic windswept OBSIDIAN NIGHT-BLUE short tousled anime hair (#10182b to #263963 with crisp layered strand highlights). "
    "Luminous layered anime eyes in PALE STAR-GOLD / CELESTIAL SKY-CYAN (#f2d590 & #7ae4db glow), with a delicate single-eye antique-bronze astrolabe monocle "
    "hanging from a whisper-thin gold chain over his right eye (refined scholar ornament, NOT thick heavy goggles).\n"
    "- BLACK-GOLD TAROT ATTIRE: Slim high-standing-collar deep obsidian-indigo (#0f1522) tailored occult traveler trench coat paired with an asymmetric "
    "wind-swept star-track long cloak. Subtle restrained DEEP GARNET-CRIMSON velvet cloak inner lining (#5c1d24) embroidered with delicate antique forged-gold "
    "star-chart & astrolabe filigree motifs (#d6b267 / #f2d590). Layered WARM IVORY-PARCHMENT (#dfd6c3 — strictly shaded warm cream/parchment, NEVER pure #FFFFFF!) "
    "pleated ascot cravat at the neck, dark charcoal vest & leather straps with tiny gold buckles, fine gold-chained astrology leather pouch at his hip, "
    "slim dark gloves, and sleek knight-style black-and-gold buckled tall traveler boots.\n"
    "- ICONIC PROPS (CRISP AT 1/4 THUMBNAIL SILHOUETTE):\n"
    "  1) A slender, ornate ANTIQUE FORGED-BRONZE ARMILLARY ASTROLABE STAFF topped with pierced twin/triple golden rings enclosing a softly glowing pale sky-cyan "
    "astral starlight core (#7be8dc, cleanly contained inside the dark-sepia/gold-outlined armillary rings with clear white space inside open ring gaps).\n"
    "  2) A single WARM IVORY-PARCHMENT WHITE ROSE (#dfd6c3 petals shaded with warm antique gold and softly glowing golden rim — completely enclosed in clean "
    "thin dark-sepia ink petal outlines so zero petal merges into white) pinched lightly in the opposite hand.\n\n"
    "POSE, ORIENTATION & CUTOUT HYGIENE (MANDATORY):\n"
    "- FACING RIGHT: 3/4 standing pose with face, gaze, and body oriented toward the RIGHT edge of the frame.\n"
    "- 100% UNIFORM FLAT SOLID #FFFFFF PURE WHITE STUDIO BACKGROUND ONLY: ZERO cast floor shadow, ZERO dark smudge under boots, ZERO ground/cliff, "
    "ZERO detached floating stars/sparkles/petals/smoke in empty white space, ZERO card frame, ZERO text or Roman numerals, ZERO dog.\n"
    "- FULL UNCLIPPED FIGURE: Keep >= 10% empty #FFFFFF white margin on ALL 4 sides (top, bottom, left, right — zero clipping of hair, cloak tails, staff, rose, or boots).\n"
    "- CLEAN SILHOUETTE EDGE: Every outer boundary and every pale element (face, #dfd6c3 cravat, #dfd6c3 ivory rose, armillary ring edges) must be cleanly bounded by "
    "thin continuous dark-sepia/indigo anime contour ink so automated white-background cutout leaves zero holes and zero white fringe."
)

CANDIDATE_SPECS: list[dict] = [
    {
        "id": "cand1",
        "code": "fool_v7_cand1",
        "title": "v7 Cand1 · 挺拔三四分微迈步+燕尾星轨披风",
        "pose_brief": (
            "POSE VARIANT 1 — POISED 3/4 STEP & SWALLOWTAIL STAR-TRACK CLOAK:\n"
            "- Upright, aristocratic 3/4 gentle forward-step stance FACING RIGHT: slim posture, calm confident anime protagonist poise.\n"
            "- The asymmetric obsidian-indigo cloak sweeps backward-left in crisp swallowtail-like wind tails, revealing glimpses of the deep garnet-crimson "
            "velvet lining (#5c1d24) and delicate gold star-chart embroidery (#d6b267) and the gold-chained astrology pouch at his hip.\n"
            "- Rear/left hand holds the slender antique-bronze armillary astrolabe staff diagonally upright/tilted clearly away from his torso so the pierced "
            "gold rings and soft cyan starlight core form a sharp, unmistakable silhouette against pure white.\n"
            "- Front/right hand extends gracefully forward-right at chest height delicately pinching the warm ivory-parchment white rose (#dfd6c3) with subtle pale-gold rim light."
        ),
    },
    {
        "id": "cand2",
        "code": "fool_v7_cand2",
        "title": "v7 Cand2 · 微侧身蓄势+新月风扬披风+微前指法杖",
        "pose_brief": (
            "POSE VARIANT 2 — BATTLE-READY TURN & DRAMATIC CRESCENT WIND-SWEPT CAPE:\n"
            "- Agile, poised slightly turned 3/4 battle-ready stance FACING RIGHT: weight shifted lightly onto front boot, anime gaze focused sharply right, "
            "wind-tousled obsidian night-blue locks and fine monocle chain sweeping back.\n"
            "- Dramatic asymmetric star-track cloak billows upward and backward-left into a sweeping, theatrical CRESCENT SILHOUETTE with rich folds of "
            "#0f1522 obsidian indigo, #5c1d24 garnet inner lining, and crisp #f2d590 gold filigree arcs.\n"
            "- One hand holds the bronze armillary astrolabe staff angled slightly forward-upward ahead/beside him with open negative space around the glowing cyan rings, "
            "while the other hand gracefully lifts the ink-outlined warm ivory rose (#dfd6c3) close to shoulder/chest level."
        ),
    },
    {
        "id": "cand3",
        "code": "fool_v7_cand3",
        "title": "v7 Cand3 · 从容披风负杖侧立+发丝领巾轻扬",
        "pose_brief": (
            "POSE VARIANT 3 — SERENE STANCE, RESTING STAFF & WIND-BLOWN CRAVAT:\n"
            "- Calm, enigmatic 3/4 side-profile standing pose FACING RIGHT: relaxed yet noble upright stance, obsidian night-blue hair strands and "
            "layered warm ivory-parchment ascot cravat (#dfd6c3) fluttering gracefully in a gentle breeze.\n"
            "- The asymmetric star-track cloak drapes effortlessly over one shoulder and flares softly down to the left with crisp gold star-chart filigree hems.\n"
            "- Holds the slender bronze armillary astrolabe staff slanted serenely across/over his rear shoulder so the luminous cyan-core golden rings sit cleanly "
            "above his shoulder in open white space, while his forward hand presents the soft-gold-haloed warm ivory rose (#dfd6c3) calmly toward the right."
        ),
    },
]


class RateLimitPauseError(RuntimeError):
    """Raised when consecutive 429 rate-limit responses exceed the backoff schedule."""


def ensure_dirs_and_backup() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PRECLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)
    CUTOUT_PNG_DIR.mkdir(parents=True, exist_ok=True)
    CUTOUT_WEBP_DIR.mkdir(parents=True, exist_ok=True)

    if not BACKUP_V6_WEBP.is_file():
        if not PROD_FOOL_WEBP.is_file():
            raise FileNotFoundError(f"Missing current production fool_idle.webp: {PROD_FOOL_WEBP}")
        shutil.copy2(PROD_FOOL_WEBP, BACKUP_V6_WEBP)
        print(f"[BACKUP] Copied current v6 fool_idle.webp -> {BACKUP_V6_WEBP}", flush=True)
    else:
        print(f"[BACKUP] Preserved existing v6 backup -> {BACKUP_V6_WEBP}", flush=True)

    if not BACKUP_V6_PNG.is_file():
        try:
            from PIL import Image  # type: ignore

            with Image.open(BACKUP_V6_WEBP) as im:
                im.convert("RGBA").save(BACKUP_V6_PNG, format="PNG")
            print(f"[BACKUP] Saved PNG backup -> {BACKUP_V6_PNG}", flush=True)
        except ImportError:
            pass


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


def build_prompt(spec: dict, attempt: int, last_reason: str = "") -> tuple[str, list[Path]]:
    refs: list[Path] = []
    for rp in (GROK_STYLE_REF, DEEPSEEK_STYLE_REF):
        if rp.is_file():
            refs.append(rp)
    if len(refs) < 2:
        raise FileNotFoundError(f"Missing style reference PNGs: {GROK_STYLE_REF}, {DEEPSEEK_STYLE_REF}")

    ref_header = (
        "STYLE REFERENCE IMAGES ATTACHED (2 IN-GAME JAPANESE ANIME CARDS — PURE RENDERING STYLE ONLY):\n"
        "- Match ONLY their Japanese anime illustration sensibility: thin ~1-2px tapered dark-sepia/indigo linework, "
        "luminous multi-layered anime eye rendering, soft cel-shaded hair/fabric gradients, and ornate antique gold filigree trim.\n"
        "- DO NOT copy hair color (NO blonde, NO blue), gender (MUST BE MALE), twin-tails, maid dress, apron, ribbon, "
        "whale/animal ears, demon horns, bat wings, halo, axe, card frame, or dark cosmic background!\n\n"
    )
    esc = ""
    if attempt > 1:
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
            "- CRITICAL OVERRIDE: Render on 100% PURE FLAT SOLID #FFFFFF WHITE STUDIO BACKGROUND (ZERO dark sky, ZERO floor shadow, ZERO detached stars/sparkles).\n"
            "- CRITICAL OVERRIDE: Character MUST be an original handsome anime YOUNG MALE with obsidian night-blue short hair (NO female, NO ears/horns/wings/maid outfit/hat).\n"
            "- CRITICAL OVERRIDE: Linework MUST be delicate thin Japanese anime strokes (~1-2px), NOT thick heavy black Western comic-book outlines.\n"
            "- CRITICAL OVERRIDE: Keep >=10% pure #FFFFFF white margin on ALL 4 edges and face clearly RIGHT.\n"
        )
    prompt = f"{ref_header}{ANIME_STYLE_CORE}{esc}\n\n{spec['pose_brief']}"
    return prompt, refs


def run_qa_gate(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qa_prompt = (
        f"Inspect this 1:1 sprite candidate '{spec['code']}' ({spec['title']}) for Protagonist '0 · The Fool' "
        "(Japanese Anime Obsidian & Gold Star-Seeker).\n"
        f"Pose brief:\n{spec['pose_brief']}\n\n"
        "Return JSON ONLY with exact keys:\n"
        '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_ground": bool, '
        '"has_floating_detached_particles": bool, "full_body_unclipped": bool, '
        '"facing_right": bool, "is_original_handsome_anime_male": bool, '
        '"is_refined_japanese_anime_linework": bool, "has_black_gold_outfit_monocle_staff_rose": bool, '
        '"closed_contour_for_cutout": bool, "passed": bool, "reason": str}\n\n'
        "Strict rules for passed=true:\n"
        "- is_pure_solid_white_bg: true ONLY if background outside character is 100% uniform flat pure #FFFFFF white (no galaxy/dark bg, no border/frame).\n"
        "- has_floor_shadow_or_ground: false ONLY if ZERO cast shadow, ZERO dark smudge under boots, ZERO ground line.\n"
        "- has_floating_detached_particles: false ONLY if ZERO detached stars, sparkles, petals, or wisps floating outside the silhouette.\n"
        "- full_body_unclipped: true ONLY if hair, cloak tails, armillary staff, rose, and both boots sit cleanly inside canvas with white margin on all 4 sides.\n"
        "- facing_right: true ONLY if character head, gaze, and body face toward the RIGHT edge.\n"
        "- is_original_handsome_anime_male: true ONLY if handsome young male anime character with dark/obsidian-blue short hair (ZERO female traits, ZERO maid dress, ZERO ribbons, ZERO animal ears, ZERO horns, ZERO wings, ZERO feathered bard hat).\n"
        "- is_refined_japanese_anime_linework: true ONLY if crisp thin delicate Japanese anime ink lines and soft cel+gradient anime shading (NOT heavy thick Western comic black marker outlines or coarse woodcut crosshatching!).\n"
        "- has_black_gold_outfit_monocle_staff_rose: true ONLY if dark obsidian-indigo coat/cloak with gold trim, warm ivory cravat, subtle single-eye monocle, bronze armillary astrolabe staff with cyan light core, AND pale ivory rose are all clearly visible.\n"
        "- closed_contour_for_cutout: true ONLY if pale rose, ivory cravat, face, and staff core have distinct outlines/shading separated cleanly from pure #FFFFFF."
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
        parsed = {"passed": False, "reason": f"Invalid JSON from QA: {raw_txt[:160]}"}

    strict_pass = (
        bool(parsed.get("passed"))
        and bool(parsed.get("is_pure_solid_white_bg"))
        and (not bool(parsed.get("has_floor_shadow_or_ground")))
        and (not bool(parsed.get("has_floating_detached_particles")))
        and bool(parsed.get("full_body_unclipped"))
        and bool(parsed.get("facing_right"))
        and bool(parsed.get("is_original_handsome_anime_male"))
        and bool(parsed.get("is_refined_japanese_anime_linework"))
        and bool(parsed.get("has_black_gold_outfit_monocle_staff_rose"))
        and bool(parsed.get("closed_contour_for_cutout"))
    )
    parsed["passed"] = strict_pass
    return parsed, qa_usage


def load_gen_state() -> dict:
    if GEN_REPORT_PATH.is_file():
        try:
            data = json.loads(GEN_REPORT_PATH.read_text(encoding="utf-8"))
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


def save_gen_report(
    *,
    records_by_id: dict[str, dict],
    total_gen_calls: int,
    total_qa_calls: int,
    total_429: int,
    total_retries_qa: int,
    total_gen_cost_usd: float,
    total_qa_cost_usd: float,
    budget_stopped: bool,
    rate_limited_paused: bool,
) -> None:
    ordered = [records_by_id[s["id"]] for s in CANDIDATE_SPECS if s["id"] in records_by_id]
    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)
    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "concurrency": 1,
        "style_refs": [GROK_STYLE_REF.name, DEEPSEEK_STYLE_REF.name],
        "budget_cap_usd": BUDGET_CAP_USD,
        "precall_buffer_usd": PRECALL_BUFFER_USD,
        "budget_stopped": budget_stopped,
        "rate_limited_paused": rate_limited_paused,
        "spent_usd": spent_usd,
        "remaining_budget_usd": round(max(0.0, BUDGET_CAP_USD - spent_usd), 6),
        "total_target": len(CANDIDATE_SPECS),
        "generated": sum(1 for r in ordered if r.get("status") == "generated"),
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "total_retries_qa": total_retries_qa,
        "total_gen_cost_usd": round(total_gen_cost_usd, 6),
        "total_qa_cost_usd": round(total_qa_cost_usd, 6),
        "results": ordered,
    }
    GEN_REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def run_gen(args) -> int:
    for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(_k, None)

    from google import genai  # type: ignore
    from google.genai import types  # type: ignore

    ensure_dirs_and_backup()

    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else {s["id"] for s in CANDIDATE_SPECS}
    target_specs = [s for s in CANDIDATE_SPECS if s["id"] in sel_ids]
    if not target_specs:
        raise ValueError(f"No matching candidate IDs in {sel_ids}")

    state = load_gen_state()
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
        f"=== v7 Fool Anime Fusion Generator: {len(target_specs)} candidates | concurrency=1 | "
        f"spent=${spent_usd:.4f} / ${BUDGET_CAP_USD:.2f} ===",
        flush=True,
    )

    for idx, spec in enumerate(target_specs):
        cid = spec["id"]
        code = spec["code"]
        out_path = RAW_DIR / f"{code}.png"
        prev_rec = records_by_id.get(cid)

        if not args.force and out_path.is_file() and out_path.stat().st_size > 10_000:
            print(f"[{idx+1}/{len(target_specs)}] SKIP existing {code}", flush=True)
            continue

        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        cand_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        cand_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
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
                print(f"[BUDGET STOP] spent=${spent_usd:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}", flush=True)
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt, refs = build_prompt(spec, attempt_num, last_reason=last_reason)
            print(
                f"[{idx+1}/{len(target_specs)}] {code} attempt {attempt_num}/{MAX_QA_ATTEMPTS} "
                f"refs={[r.name for r in refs]} spent=${spent_usd:.4f}",
                flush=True,
            )

            try:
                content_parts = [
                    types.Part.from_bytes(data=rp.read_bytes(), mime_type="image/png")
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

                resp = call_with_429_backoff(do_gen, label=f"{code} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage_meta = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage_meta)
                cand_gen_cost += att_gen_cost
                total_gen_cost_usd += att_gen_cost
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                qa_attempt += 1
                total_qa_calls += 1
                qa, qa_usage = run_qa_gate(client, types, img_bytes, spec, on_429=on_429_event)
                cand_qa_cost += qa_usage["cost_usd"]
                total_qa_cost_usd += qa_usage["cost_usd"]
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                passed = bool(qa.get("passed"))
                last_reason = str(qa.get("reason", ""))[:200]
                attempt_logs.append({
                    "attempt": qa_attempt,
                    "refs": [r.name for r in refs],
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
                    f"  -> Gen OK ({len(img_bytes)} B, ${att_gen_cost:.4f}, total=${spent_usd:.4f}), "
                    f"QA pass={passed}: {last_reason}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "id": cid,
                        "code": code,
                        "title": spec["title"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": qa_attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "failed_attempts": non429_errors,
                        "gen_cost_usd": round(cand_gen_cost, 6),
                        "qa_cost_usd": round(cand_qa_cost, 6),
                        "total_cost_usd": round(cand_gen_cost + cand_qa_cost, 6),
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break

                rejected_attempts += 1
                total_retries_qa += 1
                rej_path = REJECTED_DIR / f"{code}_rej_attempt{qa_attempt}.png"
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
            records_by_id[cid] = {
                "id": cid,
                "code": code,
                "title": spec["title"],
                "status": "budget_stopped" if budget_stopped else "rate_limited_paused",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(cand_gen_cost, 6),
                "qa_cost_usd": round(cand_qa_cost, 6),
                "total_cost_usd": round(cand_gen_cost + cand_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }
            save_gen_report(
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
                "id": cid,
                "code": code,
                "title": spec["title"],
                "status": "qa_failed" if len(attempt_logs) > 0 else "error_failed",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(cand_gen_cost, 6),
                "qa_cost_usd": round(cand_qa_cost, 6),
                "total_cost_usd": round(cand_gen_cost + cand_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        records_by_id[cid] = final_rec
        save_gen_report(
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
        f"[FINISH GEN] spent_usd=${spent_usd:.4f} gen_calls={total_gen_calls} qa_calls={total_qa_calls} 429s={total_429}",
        flush=True,
    )
    return 2 if rate_limited_paused else 0


# ---------------------------------------------------------------------------
# Cutout & Contact Sheet (Reusing process_v5_hud_fool.process_white_bg_cutout)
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
    sil[:, :, 0] = 216
    sil[:, :, 1] = 206
    sil[:, :, 2] = 176
    sil[:, :, 3] = a
    return Image.fromarray(sil, mode="RGBA")


def compose_comparison_sheet(records_by_id: dict[str, dict], best_cid: str) -> Path:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps  # type: ignore

    arena_dark = (20, 25, 24)  # #141918
    sheet_bg = (12, 16, 15)    # #0c100f
    w, h = 2460, 1540
    sheet = Image.new("RGBA", (w, h), sheet_bg + (255,))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(28)
    f_sec = _load_cjk_font(18)
    f_lbl = _load_cjk_font(14)
    f_sm = _load_cjk_font(12)

    draw.text(
        (36, 20),
        "《AI 塔罗尖塔》v7 日系二次元融合主角「0 · 愚者（黑曜鎏金星象旅人）」全卡同框与 1/4 剪影验收总览",
        fill=(242, 213, 144, 255),
        font=f_title,
    )
    draw.text(
        (36, 58),
        "v5 绿袍旧版 vs v6 美漫版 vs v7 日系 3 候选 | #141918 实机暗底去白边校验 | 1/4 缩略五官与剪影 | 战局比例 & 全卡同框家族感对比",
        fill=(182, 194, 189, 255),
        font=f_sec,
    )

    cols = [
        ("v5_backup", "v5 绿袍旧版", BACKUP_V5_WEBP),
        ("v6_backup", "v6 Cand2 美漫版", BACKUP_V6_WEBP),
        ("cand1", "v7_cand1 · 燕尾步姿", CUTOUT_WEBP_DIR / "fool_v7_cand1.webp"),
        ("cand2", "v7_cand2 · 新月蓄势", CUTOUT_WEBP_DIR / "fool_v7_cand2.webp"),
        ("cand3", "v7_cand3 · 从容负杖", CUTOUT_WEBP_DIR / "fool_v7_cand3.webp"),
    ]

    # === ROW 1: 5 columns on #141918 ===
    y_r1 = 100
    draw.text((36, y_r1), "一、1:1 全尺寸透明去底对比（#141918 实机暗底 · 对比线条精细度、日系五官美感、黑金配色与零白边）", fill=(214, 178, 103, 255), font=f_sec)
    y_cards1 = y_r1 + 32
    cw, ch = 456, 466
    gap = 27

    for i, (cid, title, wp) in enumerate(cols):
        cx = 36 + i * (cw + gap)
        is_best = cid == best_cid
        outline_col = (99, 216, 203, 240) if is_best else ((140, 120, 82, 180) if cid.startswith("cand") else (96, 86, 80, 150))
        draw.rectangle([cx, y_cards1, cx + cw, y_cards1 + ch], fill=arena_dark + (255,), outline=outline_col, width=3 if is_best else 1)
        badge = f" ★ 选定: {title}" if is_best else f" {title}"
        draw.text((cx + 12, y_cards1 + 10), badge, fill=(138, 232, 218, 255) if is_best else (232, 214, 168, 255), font=f_lbl)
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

    # === ROW 2: Exact 1/4 scale (128x128) ===
    y_r2 = 620
    draw.text((36, y_r2), "二、精确 1/4 缩略尺寸 (128×128) 五官清晰度与纯剪影轮廓对比（左：128×128 实机小图 | 右：同尺寸纯剪影）", fill=(214, 178, 103, 255), font=f_sec)
    y_cards2 = y_r2 + 32
    ch2 = 200

    for i, (cid, title, wp) in enumerate(cols):
        cx = 36 + i * (cw + gap)
        is_best = cid == best_cid
        draw.rectangle([cx, y_cards2, cx + cw, y_cards2 + ch2], fill=arena_dark + (255,), outline=(99, 216, 203, 220) if is_best else (82, 100, 94, 180), width=2 if is_best else 1)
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
                draw.text((cx + 288, y_cards2 + 174), "128×128 纯剪影", fill=(214, 198, 158, 255), font=f_sm)

    # === ROW 3: Full-card family co-frame & Combat Stage Ratio Preview ===
    y_r3 = 876
    draw.text((36, y_r3), f"三、全卡同框融合预演（选中 {best_cid} · 左：背后虚化 Gemini/Claude 星魂 + 右侧死神 Boss 实战牌桌 | 右：同框对比 deepseek_c08 / grok_c08 / sword_06）", fill=(214, 178, 103, 255), font=f_sec)
    y_stage = y_r3 + 32
    sh = 594

    # Left panel: Combat Stage Ratio Preview (w_left = 1320)
    sx, sy = 36, y_stage
    w_left = 1320
    if ACT1_ARENA_WEBP.is_file():
        with Image.open(ACT1_ARENA_WEBP) as bg_im:
            bg_fit = ImageOps.fit(bg_im.convert("RGB"), (w_left, sh), method=Image.Resampling.LANCZOS, centering=(0.5, 0.56))
            bg_fit = ImageEnhance.Brightness(bg_fit).enhance(0.52)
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

    # Scale ~1.48x CSS Round-2 proportions (Claude 120->178, Gemini 168->248, Fool ~216->320, Death Boss 290->428)
    if CLAUDE_CUTOUT.is_file():
        with Image.open(CLAUDE_CUTOUT) as cim:
            cw_s = int(round(178 * cim.width / cim.height))
            cl_res = cim.convert("RGBA").resize((cw_s, 178), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.85))
            cl_arr = cl_res.split()
            cl_a = cl_arr[3].point(lambda v: int(v * 0.44))
            cl_res = Image.merge("RGBA", (cl_arr[0], cl_arr[1], cl_arr[2], cl_a))
            sheet.alpha_composite(cl_res, (sx + 92, floor_y - 178 - 32))

    if GEMINI_CUTOUT.is_file():
        with Image.open(GEMINI_CUTOUT) as gim:
            gw_s = int(round(248 * gim.width / gim.height))
            gm_res = gim.convert("RGBA").resize((gw_s, 248), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.55))
            gm_arr = gm_res.split()
            gm_a = gm_arr[3].point(lambda v: int(v * 0.56))
            gm_res = Image.merge("RGBA", (gm_arr[0], gm_arr[1], gm_arr[2], gm_a))
            sheet.alpha_composite(gm_res, (sx + 168, floor_y - 248 - 70))

    best_wp = CUTOUT_WEBP_DIR / f"fool_v7_{best_cid}.webp"
    if best_wp.is_file():
        draw_shadow(sx + 408, floor_y - 6, 86, 15, 190)
        with Image.open(best_wp) as fim:
            f_res = fim.convert("RGBA").resize((324, 324), Image.Resampling.LANCZOS)
            sheet.alpha_composite(f_res, (sx + 408 - 162, floor_y - 324 + 8))

    if BOSS_DEATH_WEBP.is_file():
        draw_shadow(sx + w_left - 285, floor_y - 4, 134, 18, 200)
        with Image.open(BOSS_DEATH_WEBP) as dim:
            d_res = dim.convert("RGBA").resize((428, 428), Image.Resampling.LANCZOS)
            sheet.alpha_composite(d_res, (sx + w_left - 285 - 214, floor_y - 428 + 12))

    draw.text((sx + 20, sy + 16), "实机战局比例预演：虚化 Claude/Gemini 日系星魂 + 前景 0·愚者 v7 + 右侧逆位死神 Boss", fill=(214, 224, 220, 245), font=f_lbl)
    draw.text((sx + 298, floor_y + 16), f"主角前景 · 0 愚者 ({best_cid})", fill=(242, 213, 144, 255), font=f_lbl)
    draw.text((sx + w_left - 390, floor_y + 16), "第一幕 Boss · 逆位死神 (←朝左)", fill=(236, 152, 144, 255), font=f_lbl)

    # Right panel: In-game card family comparison (Fool v7 close-up + full vs deepseek_c08, grok_c08, sword_06)
    rx = sx + w_left + 24
    w_right = w - 36 - rx
    draw.rectangle([rx, sy, rx + w_right, sy + sh], fill=(15, 20, 19, 255), outline=(140, 120, 82, 200), width=2)
    draw.text((rx + 18, sy + 14), "同框画风一致度肉眼检视（黑金塔罗牌桌并排）", fill=(242, 213, 144, 255), font=f_lbl)

    # 4 tiles in 2x2 grid or 4-column strip? A 2x2 grid gives big crisp 480x248 or 4-col tall cards!
    # Wait: w_right = 2460 - 36 - (36 + 1320 + 24) = 1044!
    # 4 vertical slots of width 240 x 490 fit cleanly in 1044!
    # Let's check 4*240 + 3*14 + 2*20 = 960 + 42 + 40 = 1042!
    tile_w, tile_h = 240, 514
    tile_gap = 14
    tile_y = sy + 48
    card_tiles = [
        ("fool_v7", f"0 · 愚者 ({best_cid})", best_wp),
        ("deepseek_c08", "deepseek_c08 (日系锚点)", DEEPSEEK_STYLE_REF),
        ("grok_c08", "grok_c08 (日系暗黑锚点)", GROK_STYLE_REF),
        ("sword_06", "sword_06 (牌桌小阿尔卡那)", SWORD06_CARD_WEBP),
    ]
    for idx, (tid, tlabel, tpath) in enumerate(card_tiles):
        tx = rx + 20 + idx * (tile_w + tile_gap)
        is_fool_tile = tid == "fool_v7"
        t_outline = (99, 216, 203, 235) if is_fool_tile else (164, 138, 86, 200)
        draw.rectangle([tx, tile_y, tx + tile_w, tile_y + tile_h], fill=(20, 25, 24, 255), outline=t_outline, width=2 if is_fool_tile else 1)
        draw.text((tx + 8, tile_y + 8), tlabel, fill=(138, 232, 218, 255) if is_fool_tile else (232, 214, 168, 255), font=f_sm)

        if tid == "fool_v7" and tpath.is_file():
            with Image.open(tpath) as fim:
                f_rgba = fim.convert("RGBA")
                # Upper bust closeup (top 56% of figure) to compare face/eyes/line-weight directly at same portrait scale!
                bbox = f_rgba.getbbox()
                if bbox:
                    bx0, by0, bx1, by1 = bbox
                    bh = by1 - by0
                    bust = f_rgba.crop((max(0, bx0 - 16), max(0, by0 - 10), min(f_rgba.width, bx1 + 16), min(f_rgba.height, by0 + int(bh * 0.55))))
                else:
                    bust = f_rgba
                bust_fit = ImageOps.contain(bust, (tile_w - 16, 236), Image.Resampling.LANCZOS)
                full_fit = ImageOps.contain(f_rgba, (tile_w - 16, 218), Image.Resampling.LANCZOS)
                sheet.alpha_composite(bust_fit, (tx + (tile_w - bust_fit.width) // 2, tile_y + 34))
                draw.line([tx + 12, tile_y + 276, tx + tile_w - 12, tile_y + 276], fill=(92, 108, 102, 160), width=1)
                sheet.alpha_composite(full_fit, (tx + (tile_w - full_fit.width) // 2, tile_y + 284))
        elif tpath.is_file():
            with Image.open(tpath) as cim:
                c_rgb = cim.convert("RGBA")
                c_fit = ImageOps.contain(c_rgb, (tile_w - 16, 240), Image.Resampling.LANCZOS)
                # Put card centered vertically + show a 1.5x zoomed face detail below so line weight matches directly
                sheet.alpha_composite(c_fit, (tx + (tile_w - c_fit.width) // 2, tile_y + 38))
                cw0, ch0 = c_rgb.size
                detail = c_rgb.crop((int(cw0 * 0.22), int(ch0 * 0.08), int(cw0 * 0.78), int(ch0 * 0.62)))
                detail_fit = ImageOps.contain(detail, (tile_w - 16, 216), Image.Resampling.LANCZOS)
                draw.line([tx + 12, tile_y + 276, tx + tile_w - 12, tile_y + 276], fill=(92, 108, 102, 160), width=1)
                sheet.alpha_composite(detail_fit, (tx + (tile_w - detail_fit.width) // 2, tile_y + 284))

    CONTACT_SHEET_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(CONTACT_SHEET_PATH, format="PNG")
    return CONTACT_SHEET_PATH


def preclean_enclosed_cyan_halo(src_path: Path, dst_path: Path) -> int:
    """
    Clear faint pale-cyan ambient glow inside enclosed pierced openings (e.g. armillary rings)
    that sits outside the cyan core's crisp contour outline, so process_white_bg_cutout
    punches clean transparent ring gaps instead of leaving jagged pale-aqua wedges.
    """
    from collections import deque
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
        if len(pts) >= 150:
            for py, px in pts:
                big_holes[py, px] = True

    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    pale_cyan = (r > 180) & (g > 218) & (b > 224) & ((np.minimum(g, b) - r) >= 4)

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

    # Second pass inside the upper-staff armillary cage bbox (derived dynamically from upper big_holes):
    # clears trapped pale-cyan diamond corner pockets between crossing bronze rings & the orb's circular outline,
    # while preserving the orb's bright core (touch_ring=False) intact.
    upper_holes_y, upper_holes_x = np.where(big_holes & (np.arange(h)[:, None] < int(h * 0.45)))
    if len(upper_holes_y) > 0:
        by0 = max(0, int(upper_holes_y.min()) - 24)
        by1 = min(h, int(upper_holes_y.max()) + 24)
        bx0 = max(0, int(upper_holes_x.min()) - 24)
        bx1 = min(w, int(upper_holes_x.max()) + 24)
        r2 = arr[:, :, 0].astype(np.int32)
        g2 = arr[:, :, 1].astype(np.int32)
        b2 = arr[:, :, 2].astype(np.int32)
        bright_cage = np.zeros((h, w), dtype=bool)
        bright_cage[by0:by1, bx0:bx1] = (
            (~ext[by0:by1, bx0:bx1])
            & (r2[by0:by1, bx0:bx1] > 202)
            & (g2[by0:by1, bx0:bx1] > 226)
            & (b2[by0:by1, bx0:bx1] > 230)
        )
        vis3 = np.zeros((h, w), dtype=bool)
        for y0, x0 in zip(*np.where(bright_cage)):
            if vis3[y0, x0]:
                continue
            cq3: deque[tuple[int, int]] = deque([(y0, x0)])
            vis3[y0, x0] = True
            pts3: list[tuple[int, int]] = [(y0, x0)]
            while cq3:
                cy, cx = cq3.popleft()
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and not vis3[ny, nx] and bright_cage[ny, nx]:
                        vis3[ny, nx] = True
                        cq3.append((ny, nx))
                        pts3.append((ny, nx))
            if len(pts3) < 12:
                continue
            touch_ring = False
            for py, px in pts3:
                patch = arr[max(0, py - 2) : py + 3, max(0, px - 2) : px + 3]
                pr = patch[:, :, 0].astype(np.int32)
                pb = patch[:, :, 2].astype(np.int32)
                if ((pr - pb >= 12) | (patch.max(axis=2) < 150)).any():
                    touch_ring = True
                    break
            if touch_ring:
                for py, px in pts3:
                    if not white[py, px]:
                        cleared += 1
                    arr[py, px] = (255, 255, 255)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr, mode="RGB").save(dst_path, format="PNG")
    return cleared


def run_post(args) -> int:
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    from process_v5_hud_fool import process_white_bg_cutout  # type: ignore

    ensure_dirs_and_backup()

    records_by_id: dict[str, dict] = {}
    if BACKUP_V5_WEBP.is_file():
        records_by_id["v5_backup"] = audit_rgba_webp("v5_backup", "player", BACKUP_V5_WEBP)
    if BACKUP_V6_WEBP.is_file():
        records_by_id["v6_backup"] = audit_rgba_webp("v6_backup", "player", BACKUP_V6_WEBP)

    failures: list[str] = []
    for spec in CANDIDATE_SPECS:
        cid = spec["id"]
        code = spec["code"]
        raw_path = RAW_DIR / f"{code}.png"
        if not raw_path.is_file():
            failures.append(f"Missing raw image: {raw_path}")
            continue
        preclean_path = PRECLEAN_DIR / f"{code}.png"
        halo_cleared = preclean_enclosed_cyan_halo(raw_path, preclean_path)
        rec = process_white_bg_cutout(
            aid=code,
            src_path=preclean_path,
            out_webp=CUTOUT_WEBP_DIR / f"{code}.webp",
            out_png=CUTOUT_PNG_DIR / f"{code}.png",
            target_size=512,
            subgroup="player",
            bottom_align=True,
        )
        rec["cand_id"] = cid
        rec["title"] = spec["title"]
        rec["halo_preclean_px"] = halo_cleared
        records_by_id[cid] = rec
        ok = (rec["size"] == [512, 512]) and (max(rec["corners_alpha"]) == 0) and (rec["white_edge_ratio"] == 0.0)
        if not ok:
            failures.append(f"{code} pixel audit failed: {rec}")
        print(
            f"[CUTOUT OK] {code} -> 512x512 RGBA ({rec['bytes']//1024} KB) | "
            f"occ={rec['occupancy_pct']:.2f}% edgeY={rec['edge_mean_luma']} whiteEdge={rec['white_edge_ratio']} "
            f"corners={rec['corners_alpha']} holes={rec['holes_pixels']} haloClean={halo_cleared}px specks_rm={rec['specks_removed']}",
            flush=True,
        )

    best_cid = args.best
    if best_cid not in ("cand1", "cand2", "cand3"):
        raise ValueError(f"--best must be cand1, cand2, or cand3, got {best_cid}")

    sheet_path = compose_comparison_sheet(records_by_id, best_cid)
    print(f"[SHEET] {sheet_path}", flush=True)

    deployed = False
    if args.deploy:
        best_webp = CUTOUT_WEBP_DIR / f"fool_v7_{best_cid}.webp"
        if not best_webp.is_file():
            raise FileNotFoundError(f"Cannot deploy missing candidate cutout: {best_webp}")
        shutil.copy2(best_webp, PROD_FOOL_WEBP)
        prod_audit = audit_rgba_webp("fool_idle_prod", "player", PROD_FOOL_WEBP)
        records_by_id["fool_idle_prod"] = prod_audit
        deployed = True
        print(
            f"[DEPLOY] Copied {best_webp} -> {PROD_FOOL_WEBP} "
            f"(size={prod_audit['size']} wE={prod_audit['white_edge_ratio']} c={prod_audit['corners_alpha']})",
            flush=True,
        )

    audit_out = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "best_selected": best_cid,
        "deployed_to_production": deployed,
        "production_path": str(PROD_FOOL_WEBP),
        "backup_v6_webp": str(BACKUP_V6_WEBP),
        "backup_v6_png": str(BACKUP_V6_PNG),
        "contact_sheet": str(sheet_path),
        "failures": failures,
        "records": records_by_id,
    }
    CUTOUT_AUDIT_PATH.write_text(json.dumps(audit_out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[AUDIT] {CUTOUT_AUDIT_PATH} | failures={len(failures)}", flush=True)
    return 1 if failures else 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["backup", "gen", "post", "select"], required=True)
    parser.add_argument("--ids", default="", help="Optional comma-separated candidate IDs (e.g. cand1,cand2)")
    parser.add_argument("--force", action="store_true", help="Regenerate raw images even if already present")
    parser.add_argument("--best", default="cand1", help="Selected candidate for Row 3 / deployment: cand1, cand2, or cand3")
    parser.add_argument("--deploy", action="store_true", help="Deploy --best candidate to prototype/public/assets/player/fool_idle.webp")
    args = parser.parse_args()

    if args.phase == "backup":
        ensure_dirs_and_backup()
        return 0
    if args.phase == "gen":
        return run_gen(args)
    if args.phase == "select":
        args.deploy = True
        return run_post(args)
    return run_post(args)


if __name__ == "__main__":
    raise SystemExit(main())
