#!/usr/bin/env python3
"""
Plan A (Obsidian Astromancer / 黑曜星象观星旅人) Protagonist '0 · The Fool' v6 Generator & Cutout Pipeline.

Strict scope:
- Writes ONLY under:
  - tools/generate_v6_fool.py (this file)
  - 美术母版/全美术补齐_v6_愚者/
  - prototype/public/assets/player/fool_idle.webp
- Never loads external screenshots from 美术标杆/.

Usage:
  1. Backup + Vertex sequential generation (in gemini_surf_buddy .venv python):
     C:\\Users\\82362\\.gemini\\antigravity\\scratch\\gemini_surf_buddy\\.venv\\Scripts\\python.exe tools/generate_v6_fool.py --phase gen
  2. Cutout, pixel audit & 3-row comparison contact sheet (in system python with PIL+numpy):
     python tools/generate_v6_fool.py --phase post --best cand1
  3. After visual inspection via read_file, promote winning candidate & refresh Row 3 sheet:
     python tools/generate_v6_fool.py --phase select --best cand2
"""

from __future__ import annotations

import argparse
from collections import deque
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_DIR = ROOT / "美术母版" / "全美术补齐_v6_愚者"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
CUTOUT_WEBP_DIR = OUT_DIR / "cutout_webp"

GEN_REPORT_PATH = OUT_DIR / "v6_fool_gen_report.json"
CUTOUT_AUDIT_PATH = OUT_DIR / "v6_fool_cutout_audit.json"
CONTACT_SHEET_PATH = OUT_DIR / "2026-11-22_愚者方案A_新旧与1_4剪影并排对比.png"

PROD_FOOL_WEBP = ROOT / "prototype" / "public" / "assets" / "player" / "fool_idle.webp"
BACKUP_WEBP = OUT_DIR / "fool_idle_v5_backup.webp"
BACKUP_PNG = OUT_DIR / "fool_idle_v5_backup.png"

# Strictly internal style anchor (NEVER any 美术标杆/ external screenshot)
SW3_REF = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "raw" / "v5_raw_sword_03.png"
GEMINI_CUTOUT = ROOT / "prototype" / "public" / "assets" / "chars_cutout" / "gemini.webp"
CLAUDE_CUTOUT = ROOT / "prototype" / "public" / "assets" / "chars_cutout" / "claude.webp"
BOSS_DEATH_WEBP = ROOT / "prototype" / "public" / "assets" / "enemies" / "act1_boss_death.webp"
ACT1_ARENA_WEBP = ROOT / "prototype" / "public" / "assets" / "arenas" / "act1_arena.webp"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 0.90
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

PLAN_A_STYLE_LOCK = (
    "DARK GOTHIC-TAROT × ANIME DARK-FANTASY PROTAGONIST SPRITE (2D GAME CHARACTER ART — PLAN A: OBSIDIAN ASTROMANCER):\n"
    "Full-body standing Protagonist '0 · The Fool' as an enigmatic Obsidian Astromancer Wanderer bridging "
    "refined Japanese dark-fantasy anime beauty (sharp handsome young man facial features, windswept silver-ink hair: "
    "deep obsidian-slate locks with cool silver-cyan highlights, NO hat, NO beret, NO hood covering hair) "
    "with bold, heavy #090a10 carved black ink exterior contours, clean structural ink lines, 3-tone dark cel shading, "
    "subtle directional woodcut shadow hatching, and forged antique-brass + cool icy-cyan (#63d8cb) rim highlights.\n\n"
    "MANDATORY CHARACTER DESIGN (STRICTLY REPLACE OLD BARD LOOK):\n"
    "- NO crimson feathered cap, NO green peasant tunic, NO medieval village bard outfit.\n"
    "- HEAD & FACE: Handsome dark-fantasy anime youth (unobstructed bare head with dynamic silver-ink hair), "
    "cool icy-cyan glowing starlight irises (#63d8cb) subtly echoing celestial star spirits, and an intricate pierced "
    "forged-brass astrolabe monocle frame with fine brass suspension chain over his RIGHT eye.\n"
    "- OUTFIT & SILHOUETTE: Dramatic asymmetric obsidian-indigo (#101524..#1a2238) high-collared wind-swept hunter cloak / "
    "star-chart long trench coat with a tall upturned collar and long coat-tails flaring aggressively to the LEFT in dynamic wind, "
    "embroidered along dark indigo hems and shoulder mantle with delicate tarnished-gold astrolabe compass & star-track motifs. "
    "Underneath: fitted deep charcoal-grey leather traveler vest & harnesses with dark-gold astrolabe buckles, dark gloves, "
    "tall charcoal-leather buckled traveler boots, and a fine brass-chained astrolabe parchment satchel slung at his hip.\n"
    "- SIGNATURE PROPS (MUST READ INSTANTLY EVEN AT 1/4 THUMBNAIL SCALE):\n"
    "  1) A shoulder-height dark wood & forged-brass ARMILLARY ASTROLABE LANTERN TRAVEL STAFF topped with pierced multi-ring "
    "forged-brass astrolabe rings enclosing a gentle glowing cool icy-cyan star-flame core — held cleanly AWAY from the body "
    "to carve a clear white negative-space gap!\n"
    "  2) A pale antique-silver / dusty-parchment WHITE ROSE (#bfb39b / #b8b6ae petals — NEVER pure #FFFFFF white!) "
    "completely sealed in bold continuous #090a10 black exterior ink outlines, held delicately in the opposite hand.\n\n"
    "DIRECTION & CUTOUT HYGIENE (CRITICAL):\n"
    "- FACING RIGHT (3/4 combat stance looking and oriented toward the RIGHT edge of the image to confront enemies on the right).\n"
    "- SILHOUETTE SEALING: Every single outer edge AND every pale surface (rose petals, silver hair highlights, face skin, "
    "parchment satchel, cyan lantern aura) MUST be enclosed inside solid continuous #090a10 dark ink outlines — "
    "ZERO un-outlined bright glow bleeding into white, ZERO pure #FFFFFF pixels inside the character!\n"
    "- SOLO CHARACTER ONLY on 100% uniform flat solid #FFFFFF pure white studio background ONLY: "
    "ZERO cast floor shadow, ZERO dark smudge under boots, ZERO ground/cliff/stone, ZERO dog, "
    "ZERO detached floating stars/sparkles/petals/dust particles, ZERO text, ZERO Roman numerals, ZERO borders/frames.\n"
    "- Full head-to-boots figure centered with >= 10% empty pure #FFFFFF margin on ALL 4 edges (top, bottom, left, right — ZERO clipping!)."
)

CANDIDATE_SPECS: list[dict] = [
    {
        "id": "cand1",
        "code": "fool_v6_cand1",
        "title": "Cand 1 · 前跨步举玫瑰+高持星仪悬灯杖",
        "pose_brief": (
            "POSE & SILHOUETTE VARIANT 1 — COMMANDING FORWARD STRIDE & HIGH LANTERN SPIRE:\n"
            "- Dynamic 3/4 combat stride FACING RIGHT: left boot planted firmly back, right boot stepping forward toward the right; "
            "torso angled 3/4 toward viewer-right with calm, resolute dark-fantasy hero posture.\n"
            "- RIGHT/REAR HAND raised high near shoulder/head height gripping the vertical forged-brass armillary astrolabe lantern travel staff, "
            "raising the pierced brass multi-ring armillary cage and glowing cyan star-flame high above his shoulder with crisp open white space between staff and cloak.\n"
            "- LEFT/FRONT HAND extended cleanly forward-right at chest height delicately pinching the #090a10-outlined dusty-parchment/silver white rose toward the enemy.\n"
            "- Massive asymmetric obsidian-indigo high-collared cloak billows dramatically backward to the UPPER-LEFT and MID-LEFT in sweeping wind arcs, "
            "revealing the chained astrolabe parchment satchel at his hip and gold star-track embroidery."
        ),
    },
    {
        "id": "cand2",
        "code": "fool_v6_cand2",
        "title": "Cand 2 · 微俯蓄势单目微光+三角广角风衣",
        "pose_brief": (
            "POSE & SILHOUETTE VARIANT 2 — COILED FORWARD-LEANING DUELIST & WIDE TRIANGULAR CAPE:\n"
            "- Agile, intense 3/4 combat-ready forward lean FACING RIGHT: knees slightly bent in an alert weight-shifted stance, "
            "shoulders slightly crouched forward toward the right enemy like a sharp-eyed arcane duelist.\n"
            "- Sharp handsome anime face turned sharply right; his right-eye pierced forged-brass astrolabe monocle lens catches a crisp ink-framed "
            "cool icy-cyan astral gleam matching his glowing cyan irises, silver-ink hair whipping back in wind.\n"
            "- His asymmetric obsidian-indigo high-collared long trench coat and cloak stream aggressively backward-left into a bold, "
            "WIDE TRIANGULAR WIND-SWEPT SILHOUETTE with razor-sharp star-chart gold hem geometry.\n"
            "- Rear/lower hand braces the forged-brass armillary astrolabe lantern staff diagonally outward-forward (or braced upright just ahead/clear of his torso) "
            "with the glowing cyan armillary sphere projecting into open white negative space, while his opposite hand holds the bold ink-outlined "
            "antique-parchment white rose poised crisply forward-right."
        ),
    },
    {
        "id": "cand3",
        "code": "fool_v6_cand3",
        "title": "Cand 3 · 3/4凛冽回眸+包肩展开+斜持长杖",
        "pose_brief": (
            "POSE & SILHOUETTE VARIANT 3 — REGAL OVER-SHOULDER GAZE & DIAGONAL ASTROLABE STAFF:\n"
            "- Noble, commanding 3/4 front-right stance with torso slightly open toward the viewer while his sharp handsome face turns crisply RIGHT "
            "in a cool, piercing gaze toward the right-side enemy; windswept silver-ink strands sweep across his brow above his brass astrolabe monocle.\n"
            "- The high-collared obsidian-indigo cloak wraps broadly across both shoulders (stately shoulder-mantle cape) and unfurls dynamically outward "
            "on his left/rear flank into twin sweeping wind-whipped star-chart coat-tails.\n"
            "- Holds the forged-brass armillary astrolabe lantern staff DIAGONALLY SLANTED (~40 degrees) across/beside his stance so the ornate "
            "pierced brass armillary lantern head projects prominently upward and clear of his shoulders into pure white space, "
            "while his extended right hand presents the crisp #090a10-outlined antique-silver parchment rose cleanly outward to the right."
        ),
    },
]


class RateLimitPauseError(RuntimeError):
    """Raised when consecutive 429 rate-limit responses exceed the backoff schedule."""


def ensure_backup() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)
    CUTOUT_PNG_DIR.mkdir(parents=True, exist_ok=True)
    CUTOUT_WEBP_DIR.mkdir(parents=True, exist_ok=True)

    if not BACKUP_WEBP.is_file():
        if not PROD_FOOL_WEBP.is_file():
            raise FileNotFoundError(f"Missing existing production fool_idle.webp: {PROD_FOOL_WEBP}")
        shutil.copy2(PROD_FOOL_WEBP, BACKUP_WEBP)
        print(f"[BACKUP] Copied v5 fool_idle.webp -> {BACKUP_WEBP}", flush=True)
    else:
        print(f"[BACKUP] Preserved existing backup -> {BACKUP_WEBP}", flush=True)

    # Convert to PNG too if PIL is available (always available in system python; optional in .venv)
    if not BACKUP_PNG.is_file():
        try:
            from PIL import Image  # type: ignore

            with Image.open(BACKUP_WEBP) as im:
                im.convert("RGBA").save(BACKUP_PNG, format="PNG")
            print(f"[BACKUP] Saved PNG backup -> {BACKUP_PNG}", flush=True)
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
    # Attach internal SW3 card ONLY on attempt 1 for carved #090a10 ink weight & antique-brass cel shading anchor;
    # drop it on retry if background contamination or dark mood leaked.
    if attempt == 1 and SW3_REF.is_file():
        refs.append(SW3_REF)

    ref_clause = (
        "STYLE ANCHOR NOTE: Match ONLY the bold #090a10 carved ink outline weight, crisp 3-tone dark cel shading, "
        "and tarnished antique-brass + icy-cyan highlights of the attached internal card reference — "
        "STRICTLY DO NOT copy any dark stormy sky, clouds, hearts, swords, or frame from it! "
        "Render the character as a handsome dark-fantasy anime youth isolated on 100% pure flat solid #FFFFFF white.\n\n"
        if refs
        else ""
    )
    esc = (
        f"\nRETRY ESCALATION (Attempt {attempt}/{MAX_QA_ATTEMPTS} — fix prior rejection: {last_reason}):\n"
        "- Character MUST be facing RIGHT in 3/4 stance, bareheaded (NO hat/beret), wearing obsidian-indigo high-collared cloak + brass right-eye monocle.\n"
        "- MUST sit on 100% uniform flat pure #FFFFFF white backdrop with ZERO shadow, ZERO ground line, ZERO detached sparkles/petals.\n"
        "- MUST keep >= 10% empty white margin on ALL 4 edges (top, bottom, left, right — zero clipping of cloak, staff, rose, or boots!).\n"
        "- MUST seal 100% of the outer silhouette AND pale rose (#bfb39b) with heavy #090a10 black exterior ink lines.\n"
        if attempt > 1
        else ""
    )
    prompt = f"{ref_clause}{PLAN_A_STYLE_LOCK}{esc}\n\n{spec['pose_brief']}"
    return prompt, refs


def run_qa_gate(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    qa_prompt = (
        f"Inspect this 1:1 transparent-cutout candidate sprite '{spec['code']}' ({spec['title']}) for Protagonist '0 · The Fool' (Plan A: Obsidian Astromancer).\n"
        f"Pose brief:\n{spec['pose_brief']}\n\n"
        "Return JSON ONLY with exact keys:\n"
        '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_ground": bool, '
        '"has_floating_detached_particles": bool, "full_body_unclipped": bool, '
        '"bold_dark_ink_closed_silhouette": bool, "facing_right": bool, '
        '"has_old_hat_or_green_bard_look": bool, "has_astrolabe_lantern_staff_and_rose": bool, '
        '"has_obsidian_cloak_monocle_anime_youth": bool, "has_dog_env_frame_or_text": bool, '
        '"passed": bool, "reason": str}\n\n'
        "Strict rules for passed=true:\n"
        "- is_pure_solid_white_bg: true ONLY if background outside character is 100% uniform flat pure #FFFFFF white.\n"
        "- has_floor_shadow_or_ground: false ONLY if ZERO cast shadow, ZERO dark smudge under boots, ZERO ground line.\n"
        "- has_floating_detached_particles: false ONLY if ZERO detached stars, sparks, petals, or dust motes floating away from the character.\n"
        "- full_body_unclipped: true ONLY if cloak tail, hair, astrolabe lantern staff top, rose, and both boots all sit cleanly inside canvas with white margin on all 4 edges.\n"
        "- bold_dark_ink_closed_silhouette: true ONLY if entire outer silhouette (including pale rose, face, hair, and lantern rim) is enclosed in dark #090a10 ink outline without bright white bleeding into bg.\n"
        "- facing_right: true ONLY if character head, gaze, and body stance face toward the RIGHT side of the image.\n"
        "- has_old_hat_or_green_bard_look: false ONLY if NO beret/hat and NO green medieval bard tunic.\n"
        "- has_astrolabe_lantern_staff_and_rose: true ONLY if BOTH a pierced brass armillary astrolabe lantern staff (with cyan flame/light) AND a pale ink-outlined rose are clearly visible.\n"
        "- has_obsidian_cloak_monocle_anime_youth: true ONLY if handsome dark-fantasy anime youth with silver-ink hair, brass right-eye monocle, and asymmetric obsidian-indigo wind-swept cloak.\n"
        "- has_dog_env_frame_or_text: false ONLY if ZERO dog, ZERO scenery, ZERO frame, ZERO text/numerals."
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
        and bool(parsed.get("bold_dark_ink_closed_silhouette"))
        and bool(parsed.get("facing_right"))
        and (not bool(parsed.get("has_old_hat_or_green_bard_look")))
        and bool(parsed.get("has_astrolabe_lantern_staff_and_rose"))
        and bool(parsed.get("has_obsidian_cloak_monocle_anime_youth"))
        and (not bool(parsed.get("has_dog_env_frame_or_text")))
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

    ensure_backup()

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
        f"=== v6 Fool Plan A Generator: {len(target_specs)} candidates | concurrency=1 | "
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
                att_gen_cost = calc_gen_cost_usd(getattr(resp, "usage_metadata", None))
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
                else:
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
            # If all 3 QA attempts rejected, save the last attempt into raw ONLY if nothing generated?
            # Wait: don't silently treat failed QA as passed; mark qa_failed cleanly in report.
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
# Cutout Pipeline (Reused faithfully from tools/process_v5_hud_fool.py)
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


def flood_exterior_mask(passable):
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


def find_enclosed_holes(c_min, c_max, bg_ext, min_hole_area: int = 8):
    import numpy as np  # type: ignore
    from PIL import Image, ImageFilter  # type: ignore

    h, w = c_min.shape
    hole_cand = (c_min > 236.0) & ((c_max - c_min) < 20.0) & (~bg_ext)
    dark_ink = c_max < 120.0
    ink_halo = np.asarray(
        Image.fromarray(dark_ink.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(5)),
        dtype=np.uint8,
    ) > 127

    visited = np.zeros((h, w), dtype=bool)
    holes_mask = np.zeros((h, w), dtype=bool)

    ys_h, xs_h = np.where(hole_cand)
    for y_start, x_start in zip(ys_h.tolist(), xs_h.tolist()):
        if visited[y_start, x_start]:
            continue
        q = deque([(y_start, x_start)])
        visited[y_start, x_start] = True
        comp: list[tuple[int, int]] = [(y_start, x_start)]
        border_pts: set[tuple[int, int]] = set()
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
        vals = c_min[comp_arr[:, 0], comp_arr[:, 1]]
        if float(np.median(vals)) < 245.0:
            continue
        if border_pts:
            b_arr = np.array(list(border_pts), dtype=np.int32)
            ink_ratio = float(ink_halo[b_arr[:, 0], b_arr[:, 1]].mean())
            req_ink = 0.62 if len(comp) < 120 else 0.42
            if ink_ratio < req_ink:
                continue
        for cy, cx in comp:
            holes_mask[cy, cx] = True

    return holes_mask


def remove_stray_specks(fg_mask, min_speck_area: int = 70, keep_largest_only: bool = False):
    import numpy as np  # type: ignore

    h, w = fg_mask.shape
    visited = np.zeros((h, w), dtype=bool)
    comps: list[list[tuple[int, int]]] = []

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
    removed_count = 0
    if not comps:
        return clean, 0

    largest_idx = max(range(len(comps)), key=lambda i: len(comps[i]))
    for idx, comp in enumerate(comps):
        keep = (idx == largest_idx) if keep_largest_only else (len(comp) >= min_speck_area)
        if keep:
            for cy, cx in comp:
                clean[cy, cx] = True
        else:
            removed_count += 1
    return clean, removed_count


def process_white_bg_cutout(
    aid: str,
    src_path: Path,
    out_webp: Path,
    out_png: Path,
    target_size: int = 512,
    subgroup: str = "player",
    bottom_align: bool = True,
) -> dict:
    import numpy as np  # type: ignore
    from PIL import Image, ImageFilter  # type: ignore

    decontam_rgb = np.array([20.0, 25.0, 24.0], dtype=np.float32)  # #141918
    im0 = Image.open(src_path).convert("RGB")
    norm_size = 1024
    im = im0.resize((norm_size, norm_size), Image.Resampling.LANCZOS) if im0.size != (norm_size, norm_size) else im0

    arr = np.asarray(im, dtype=np.float32)
    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)

    white_thr = 232.0
    chroma_thr = 24.0
    white_cand = (c_min > white_thr) & ((c_max - c_min) < chroma_thr)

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

    holes_mask = find_enclosed_holes(c_min, c_max, bg_ext, min_hole_area=12)

    bg_mask = bg_ext | holes_mask
    bg_expand_holes = Image.fromarray(bg_mask.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_mask = bg_mask | ((np.asarray(bg_expand_holes) > 127) & aa_cand)
    fg_raw = ~bg_mask
    fg_clean, specks_removed = remove_stray_specks(fg_raw, min_speck_area=70, keep_largest_only=False)

    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.85))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    # #141918 edge decontamination prior to downscale
    edge_blend = np.clip((0.97 - alpha) / 0.97, 0.0, 1.0) ** 1.1
    rgb = arr * (1.0 - edge_blend[..., None] * 0.95) + decontam_rgb * (edge_blend[..., None] * 0.95)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise RuntimeError(f"{aid}: Foreground mask is empty!")

    y0, y1 = max(0, int(ys.min()) - 2), min(norm_size, int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(norm_size, int(xs.max()) + 3)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    cw, ch = cropped.size
    if bottom_align:
        max_w, max_h, bottom_margin = 472, 468, 16
        scale = min(max_w / cw, max_h / ch)
        nw = max(1, int(round(cw * scale)))
        nh = max(1, int(round(ch * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        px = (target_size - nw) // 2
        py = target_size - bottom_margin - nh
        if py < 12:
            py = max(8, (target_size - nh) // 2)
        canvas.paste(resized, (px, py))
    else:
        max_dim = int(round(target_size * 0.88))
        scale = min(max_dim / cw, max_dim / ch)
        nw = max(1, int(round(cw * scale)))
        nh = max(1, int(round(ch * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        canvas.paste(resized, ((target_size - nw) // 2, (target_size - nh) // 2))

    out_arr = np.asarray(canvas, dtype=np.float32).copy()
    out_a = out_arr[:, :, 3] / 255.0
    semi = (out_a > 0.0) & (out_a < 0.88)
    if semi.any():
        bright_rim = semi & ((out_arr[:, :, 0] > 165) & (out_arr[:, :, 1] > 165) & (out_arr[:, :, 2] > 165))
        rem_mix = np.clip((0.88 - out_a) / 0.88, 0.0, 1.0)
        mix = np.where(bright_rim, 1.0, rem_mix * 0.85)
        for c in range(3):
            out_arr[:, :, c] = np.where(semi, out_arr[:, :, c] * (1.0 - mix) + decontam_rgb[c] * mix, out_arr[:, :, c])

    out_u8 = np.clip(out_arr, 0, 255).astype(np.uint8)
    out_u8[:2, :, 3] = 0
    out_u8[-2:, :, 3] = 0
    out_u8[:, :2, 3] = 0
    out_u8[:, -2:, 3] = 0
    final_im = Image.fromarray(out_u8, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=93, method=6)

    rec = audit_rgba_webp(aid, subgroup, out_webp)
    rec["specks_removed"] = specks_removed
    rec["holes_pixels"] = int(holes_mask.sum())
    return rec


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
    # Cool pale silver-gold silhouette against #141918 to test shape recognition purely
    sil[:, :, 0] = 212
    sil[:, :, 1] = 204
    sil[:, :, 2] = 178
    sil[:, :, 3] = a
    return Image.fromarray(sil, mode="RGBA")


def compose_comparison_sheet(records_by_id: dict[str, dict], best_cid: str) -> Path:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps  # type: ignore

    arena_dark = (20, 25, 24)  # #141918
    sheet_bg = (12, 16, 15)    # #0c100f
    w, h = 2120, 1520
    sheet = Image.new("RGBA", (w, h), sheet_bg + (255,))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_cjk_font(28)
    f_sec = _load_cjk_font(18)
    f_lbl = _load_cjk_font(14)
    f_sm = _load_cjk_font(12)

    draw.text(
        (36, 20),
        "《AI 塔罗尖塔》v6 方案 A（黑曜星象观星旅人）主角「0 · 愚者」重绘对比与 1/4 剪影验收",
        fill=(242, 213, 144, 255),
        font=f_title,
    )
    draw.text(
        (36, 58),
        "实机战场暗底 #141918 去底校验 | 1/4 缩略轮廓与纯剪影可读性 | 后置虚化星魂 (Gemini/Claude) 与死神 Boss 同框比例预演",
        fill=(182, 194, 189, 255),
        font=f_sec,
    )

    cols = [
        ("v5_backup", "v5 旧愚者 (备份对照)", BACKUP_WEBP),
        ("cand1", "Cand 1 · 前跨步+高持悬灯杖", CUTOUT_WEBP_DIR / "fool_v6_cand1.webp"),
        ("cand2", "Cand 2 · 蓄势单目+三角风衣", CUTOUT_WEBP_DIR / "fool_v6_cand2.webp"),
        ("cand3", "Cand 3 · 凛冽回眸+斜持长杖", CUTOUT_WEBP_DIR / "fool_v6_cand3.webp"),
    ]

    # === ROW 1: 4 columns on #141918 (each 490 x 510) ===
    y_r1 = 100
    draw.text((36, y_r1), "一、1:1 全尺寸透明去底对比（#141918 实机暗底 · 检验面部美型度、墨线封闭、法器负空间与零白边）", fill=(214, 178, 103, 255), font=f_sec)
    y_cards1 = y_r1 + 32
    cw, ch = 492, 496
    gap = 26

    for i, (cid, title, wp) in enumerate(cols):
        cx = 36 + i * (cw + gap)
        is_best = cid == best_cid
        outline_col = (99, 216, 203, 240) if is_best else ((140, 120, 82, 180) if cid != "v5_backup" else (110, 96, 86, 150))
        draw.rectangle([cx, y_cards1, cx + cw, y_cards1 + ch], fill=arena_dark + (255,), outline=outline_col, width=3 if is_best else 1)
        badge = f" ★ 选定: {title}" if is_best else f" {title}"
        draw.text((cx + 12, y_cards1 + 10), badge, fill=(138, 232, 218, 255) if is_best else (232, 214, 168, 255), font=f_lbl)
        if wp.is_file():
            with Image.open(wp) as im:
                sp = im.convert("RGBA").resize((420, 420), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sp, (cx + (cw - 420) // 2, y_cards1 + 42))
        rec = records_by_id.get(cid)
        if rec:
            status_col = (140, 224, 168, 255) if (rec["white_edge_ratio"] == 0.0 and max(rec["corners_alpha"]) == 0) else (246, 124, 114, 255)
            draw.text(
                (cx + 12, y_cards1 + ch - 24),
                f"512×512 RGBA | occ={rec['occupancy_pct']:.1f}% | wE={rec['white_edge_ratio']} | c={rec['corners_alpha']}",
                fill=status_col,
                font=f_sm,
            )

    # === ROW 2: Exact 1/4 scale (128x128) + pure silhouette cutout on #141918 ===
    y_r2 = 648
    draw.text((36, y_r2), "二、精确 1/4 缩略尺寸 (128×128) 轮廓与纯剪影可读性对比（左：实色 1/4 缩略 | 右：同尺寸纯剪影块）", fill=(214, 178, 103, 255), font=f_sec)
    y_cards2 = y_r2 + 32
    ch2 = 204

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
                sheet.alpha_composite(q_im, (cx + 76, y_cards2 + 44))
                sheet.alpha_composite(q_sil, (cx + 288, y_cards2 + 44))
                draw.rectangle([cx + 76, y_cards2 + 44, cx + 204, y_cards2 + 172], outline=(58, 72, 68, 140), width=1)
                draw.rectangle([cx + 288, y_cards2 + 44, cx + 416, y_cards2 + 172], outline=(58, 72, 68, 140), width=1)
                draw.text((cx + 104, y_cards2 + 178), "128×128 实色", fill=(168, 182, 176, 255), font=f_sm)
                draw.text((cx + 314, y_cards2 + 178), "128×128 纯剪影", fill=(214, 198, 158, 255), font=f_sm)

    # === ROW 3: Combat Stage Ratio Preview (Translucent Spirits Behind Best Fool vs Death Boss) ===
    y_r3 = 908
    draw.text((36, y_r3), f"三、战局同框比例与双画风桥接预演（选中 {best_cid} · 左后方半透明虚化 Gemini/Claude 星魂 -> 前景愚者 -> 右侧死神 Boss）", fill=(214, 178, 103, 255), font=f_sec)
    y_stage = y_r3 + 34
    sw, sh = w - 72, 548
    sx, sy = 36, y_stage

    # Build dimmed gothic arena stage backdrop
    if ACT1_ARENA_WEBP.is_file():
        with Image.open(ACT1_ARENA_WEBP) as bg_im:
            bg_fit = ImageOps.fit(bg_im.convert("RGB"), (sw, sh), method=Image.Resampling.LANCZOS, centering=(0.5, 0.56))
            bg_fit = ImageEnhance.Brightness(bg_fit).enhance(0.54)
            bg_fit = ImageEnhance.Contrast(bg_fit).enhance(0.86)
            stage_bg = bg_fit.convert("RGBA")
    else:
        stage_bg = Image.new("RGBA", (sw, sh), arena_dark + (255,))
    sheet.alpha_composite(stage_bg, (sx, sy))
    draw.rectangle([sx, sy, sx + sw, sy + sh], outline=(140, 120, 82, 200), width=2)

    floor_y = sy + sh - 54
    # Subtle contact shadow helper
    def draw_shadow(cx_s: int, cy_s: int, rx: int, ry: int, alpha_s: int = 165) -> None:
        shad = Image.new("RGBA", (rx * 2 + 8, ry * 2 + 8), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shad)
        sd.ellipse([4, 4, rx * 2 + 4, ry * 2 + 4], fill=(6, 10, 9, alpha_s))
        shad = shad.filter(ImageFilter.GaussianBlur(radius=6))
        sheet.alpha_composite(shad, (cx_s - rx - 4, cy_s - ry - 4))

    # Scale factor ~1.7x CSS pixels (Fool 184->312, Gemini 148->252, Claude 106->180, Death Boss 238->404)
    # 1. Companion Spirit Claude (far left rear, translucent & softly blurred)
    if CLAUDE_CUTOUT.is_file():
        with Image.open(CLAUDE_CUTOUT) as cim:
            cw_s = int(round(180 * cim.width / cim.height))
            cl_res = cim.convert("RGBA").resize((cw_s, 180), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.8))
            cl_arr = cl_res.split()
            cl_a = cl_arr[3].point(lambda v: int(v * 0.54))
            cl_res = Image.merge("RGBA", (cl_arr[0], cl_arr[1], cl_arr[2], cl_a))
            sheet.alpha_composite(cl_res, (sx + 135, floor_y - 180 - 36))

    # 2. Main Spirit Gemini (behind/left-above Fool, translucent & softly blurred)
    if GEMINI_CUTOUT.is_file():
        with Image.open(GEMINI_CUTOUT) as gim:
            gw_s = int(round(252 * gim.width / gim.height))
            gm_res = gim.convert("RGBA").resize((gw_s, 252), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.6))
            gm_arr = gm_res.split()
            gm_a = gm_arr[3].point(lambda v: int(v * 0.62))
            gm_res = Image.merge("RGBA", (gm_arr[0], gm_arr[1], gm_arr[2], gm_a))
            sheet.alpha_composite(gm_res, (sx + 230, floor_y - 252 - 22))

    # 3. Best Fool Candidate (sharp primary focal anchor in front-left)
    best_wp = CUTOUT_WEBP_DIR / f"fool_v6_{best_cid}.webp"
    if best_wp.is_file():
        draw_shadow(sx + 475, floor_y - 6, 84, 14, 185)
        with Image.open(best_wp) as fim:
            f_res = fim.convert("RGBA").resize((312, 312), Image.Resampling.LANCZOS)
            sheet.alpha_composite(f_res, (sx + 475 - 156, floor_y - 312 + 8))

    # 4. Right Enemy Death Boss (facing left across open combat corridor)
    if BOSS_DEATH_WEBP.is_file():
        draw_shadow(sx + sw - 340, floor_y - 4, 128, 18, 195)
        with Image.open(BOSS_DEATH_WEBP) as dim:
            d_res = dim.convert("RGBA").resize((404, 404), Image.Resampling.LANCZOS)
            sheet.alpha_composite(d_res, (sx + sw - 340 - 202, floor_y - 404 + 10))

    # Labels inside stage preview
    draw.text((sx + 130, sy + 18), "虚化 AI 星魂队列 (Claude 54% / Gemini 62%)", fill=(166, 212, 232, 240), font=f_lbl)
    draw.text((sx + 380, floor_y + 14), f"主角前景焦距焦点 · 0 愚者 ({best_cid})", fill=(242, 213, 144, 255), font=f_lbl)
    draw.text((sx + sw - 430, floor_y + 14), "敌方第一幕 Boss · 逆位死神 (←朝左)", fill=(236, 152, 144, 255), font=f_lbl)

    CONTACT_SHEET_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(CONTACT_SHEET_PATH, format="PNG")
    return CONTACT_SHEET_PATH


def run_post(args) -> int:
    ensure_backup()

    records_by_id: dict[str, dict] = {}
    if BACKUP_WEBP.is_file():
        records_by_id["v5_backup"] = audit_rgba_webp("v5_backup", "player", BACKUP_WEBP)

    failures: list[str] = []
    for spec in CANDIDATE_SPECS:
        cid = spec["id"]
        code = spec["code"]
        raw_path = RAW_DIR / f"{code}.png"
        if not raw_path.is_file():
            failures.append(f"Missing raw image: {raw_path}")
            continue
        rec = process_white_bg_cutout(
            aid=code,
            src_path=raw_path,
            out_webp=CUTOUT_WEBP_DIR / f"{code}.webp",
            out_png=CUTOUT_PNG_DIR / f"{code}.png",
            target_size=512,
            subgroup="player",
            bottom_align=True,
        )
        rec["cand_id"] = cid
        rec["title"] = spec["title"]
        records_by_id[cid] = rec
        ok = (rec["size"] == [512, 512]) and (max(rec["corners_alpha"]) == 0) and (rec["white_edge_ratio"] == 0.0)
        if not ok:
            failures.append(f"{code} pixel audit failed: {rec}")
        print(
            f"[CUTOUT OK] {code} -> 512x512 RGBA ({rec['bytes']//1024} KB) | "
            f"occ={rec['occupancy_pct']:.2f}% edgeY={rec['edge_mean_luma']} whiteEdge={rec['white_edge_ratio']} "
            f"corners={rec['corners_alpha']} holes={rec['holes_pixels']} specks_rm={rec['specks_removed']}",
            flush=True,
        )

    best_cid = args.best
    if best_cid not in ("cand1", "cand2", "cand3"):
        raise ValueError(f"--best must be cand1, cand2, or cand3, got {best_cid}")

    sheet_path = compose_comparison_sheet(records_by_id, best_cid)
    print(f"[SHEET] {sheet_path}", flush=True)

    deployed = False
    if args.deploy:
        best_webp = CUTOUT_WEBP_DIR / f"fool_v6_{best_cid}.webp"
        if not best_webp.is_file():
            raise FileNotFoundError(f"Cannot deploy missing candidate cutout: {best_webp}")
        shutil.copy2(best_webp, PROD_FOOL_WEBP)
        prod_audit = audit_rgba_webp("fool_idle_prod", "player", PROD_FOOL_WEBP)
        records_by_id["fool_idle_prod"] = prod_audit
        deployed = True
        print(f"[DEPLOY] Copied {best_webp} -> {PROD_FOOL_WEBP} (size={prod_audit['size']} wE={prod_audit['white_edge_ratio']} c={prod_audit['corners_alpha']})", flush=True)

    audit_out = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "best_selected": best_cid,
        "deployed_to_production": deployed,
        "production_path": str(PROD_FOOL_WEBP),
        "backup_webp": str(BACKUP_WEBP),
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
        ensure_backup()
        return 0
    if args.phase == "gen":
        return run_gen(args)
    if args.phase == "select":
        args.deploy = True
        return run_post(args)
    return run_post(args)


if __name__ == "__main__":
    raise SystemExit(main())
