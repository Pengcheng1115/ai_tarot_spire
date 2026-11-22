#!/usr/bin/env python3
"""
v5 Plan III Full 183-Card Vertex AI Generator (Native 4:3, Hard $16.00 Budget Cap).
Runs in gemini_surf_buddy .venv python (uses google.genai).

Hard rules enforced:
- Concurrency = 1 (strictly sequential)
- Separate 429 rate-limit backoff ([30s, 60s, 90s, 120s, 120s, 120s]) from QA rejection retries!
  * 429 NEVER consumes QA attempts and NEVER marks a card as qa_failed!
  * If > 6 consecutive 429s occur on one step, pauses batch cleanly (status='rate_limited_paused', exit 2) for later resume.
- Max 3 generated-image QA attempts per card (at most 2 QA retries); still failing -> qa_failed (saved to rejected/)
- Persistent budget tracking in v5_plan3_generation_report.json
- Before EVERY image-gen API call: if spent_usd + 0.09 > 16.00 -> immediate stop (no Gen/QA calls)
- Never overwrites legacy raw/, cards_v5_test/, or prototype/public/assets/cards/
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan3_manifest import ROOT, V5_DIR, build_all_jobs  # noqa: E402

RAW_43_DIR = V5_DIR / "raw_v5_43"
REJECTED_DIR = RAW_43_DIR / "rejected"
REPORT_PATH = V5_DIR / "v5_plan3_generation_report.json"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 16.00
PRECALL_BUFFER_USD = 0.09
BACKOFF_429_SCHEDULE = [30, 60, 90, 120, 120, 120]  # max 6 consecutive 429 waits before pausing batch
RETRY_WAIT_OTHER_SEC = 8
MAX_QA_ATTEMPTS = 3
MAX_NON429_ERRORS = 3
INTER_CARD_PAUSE_SEC = 2.5

IMAGE_OUTPUT_COST_USD = 0.0672
INPUT_TOKEN_RATE_PER_M = 0.50
THOUGHTS_TOKEN_RATE_PER_M = 3.00
QA_INPUT_RATE_PER_M = 0.50
QA_OUTPUT_RATE_PER_M = 3.00

FRAME_43_INTEGRITY = (
    "NATIVE 4:3 HORIZONTAL FULL-BLEED COMPOSITION WITH FULL SUBJECT INTEGRITY: "
    "Leave 10%-14% clean unobstructed background headroom above the highest crown, horn, ear, ahoge hair tuft, hood, canopy, or banner finial, "
    "and 7%-10% clear breathing room on left and right edges so hands, robes, wings, companions, and weapon tips are 100% intact and NEVER clipped. "
    "Keep key faces, hands, emblems, and suit objects above the bottom 12% quiet foreground band. "
    "Pure edge-to-edge full-bleed artwork ONLY — ZERO borders, ZERO Tarot card frames, ZERO title banners, ZERO Roman numerals, ZERO text or watermarks."
)

PUBLIC_WOODCUT_STYLE = (
    "STYLE LOCK TO FIRST TWO ATTACHED REFERENCE CARDS (Sword 3 & Sword 6): "
    "Bold dark obsidian-slate woodcut illustration with thick confident carved black ink outlines, crisp straight line hatching, "
    "and strictly limited 3-tone flat cel shading: deep #090a10 midnight black shadows, muted cool indigo-slate mid-darks, "
    "and restrained antique brass / faded parchment / suit-muted highlights. "
    "Moody atmospheric darkness, grounded heavy ink silhouette readability. "
    "STRICTLY NO smooth painterly oil-paint gradients, NO glossy 3D lighting, NO impressionist or Van Gogh spiral/swirl brushstrokes in sky or water (use crisp straight woodcut strokes only)."
)

ANIME_ULT_STYLE = (
    "B-TIER LUMINOUS ANIME ULTIMATE CARD ILLUSTRATION: "
    "Vibrant, translucent high-craft anime fantasy splash illustration painted against a deep obsidian-indigo #090a10 midnight void "
    "with dramatic luminous colored rim lighting, radiant arcane motes, and crisp backlit atmospheric depth. "
    "Render ONLY ONE unified heroic bust/upper-body illustration filling the 4:3 canvas — "
    "DO NOT reproduce the reference sheet's multi-view layout, turnaround collage, color palette squares, or Chinese/English labels."
)

ANIME_LEGEND_STYLE = (
    "B-TIER LUMINOUS ANIME LEGEND TAROT ARTWORK: "
    "Reimagine the attached 1909 Rider-Waite reference 100% into luminous, vibrant modern anime fantasy card art "
    "with dramatic dark chiaroscuro lighting, rich jewel-toned anime cel/painterly highlights, radiant atmospheric sky glow, "
    "and very delicate hair-thin antique-gold Art Nouveau corner filigree accents strictly nestled inside the outer 4% sky corners (leaving the whole center open). "
    "Strictly NO sepia monochrome wash, NO old paper print border, NO Roman numerals, and NO card title text."
)

CHAR_COMMON_WOODCUT_STYLE = (
    "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
    "Dark obsidian-indigo #090a10 woodcut emblem-and-artifact still-life card art with bold carved black ink outlines, "
    "crisp straight ink hatching, and three-tone flat cel shading (deep #090a10 void, slate-indigo shadows, subtle warm gold/rose/amber highlights), "
    "STRICTLY NO oil-paint smoothing and NO Van Gogh sky swirls. "
    "PURE OBJECT / ARTIFACT TOTEM COMPOSITION — STRICTLY ZERO humans, ZERO faces, ZERO hands, ZERO eyes, ZERO humanoid silhouettes."
)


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


def build_prompt(job: dict, attempt: int) -> str:
    cat = job["category"]
    if cat == "public_woodcut":
        style = PUBLIC_WOODCUT_STYLE
    elif cat == "anime_ult":
        style = ANIME_ULT_STYLE
    elif cat == "anime_legend":
        style = ANIME_LEGEND_STYLE
    else:
        style = CHAR_COMMON_WOODCUT_STYLE

    escalation = ""
    if attempt > 1:
        if cat == "public_woodcut":
            escalation = "\nRETRY ESCALATION: Fix prior defects strictly — keep 0-3 grounded suit objects inside allowed count, ZERO floating/arrayed items, crisp straight woodcut hatching ONLY (no swirls/oil gradients), no clipped heads or tips."
        elif cat == "anime_ult":
            escalation = "\nRETRY ESCALATION: Frame tightly chest/waist-up (>=60% character scale) as ONE single 4:3 illustration matching the reference character traits exactly, keeping 12% clean sky above horns/ears/buns/ahoge."
        elif cat == "anime_legend":
            escalation = "\nRETRY ESCALATION: Render 100% vibrant luminous anime fantasy card art (NO 1909 sepia print look, NO Roman numerals/text) with full unclipped subjects."
        else:
            escalation = "\nRETRY ESCALATION: STRICTLY ZERO humans, ZERO hands, ZERO faces — pure dark woodcut relic/artifact still-life matching Sword 3 & Sword 6 bold outlines with crisp straight hatching."

    return f"{style}\n\n{FRAME_43_INTEGRITY}{escalation}\n\nCARD ART BRIEF:\n{job['prompt']}"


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
                    f"{label}: >{len(BACKOFF_429_SCHEDULE)} consecutive 429 RESOURCE_EXHAUSTED responses; pausing batch cleanly."
                ) from exc
            wait_s = BACKOFF_429_SCHEDULE[consec_429]
            consec_429 += 1
            print(f"  -> 429 rate-limit #{consec_429} on {label}, sleeping {wait_s}s (does NOT consume QA retry)...", flush=True)
            time.sleep(wait_s)


def run_qa_gate(client: genai.Client, img_bytes: bytes, job: dict, on_429) -> tuple[dict, dict]:
    cat = job["category"]
    extra_ref = job.get("extra_ref")
    parts: list = [types.Part.from_bytes(data=img_bytes, mime_type="image/png")]
    if cat == "anime_ult" and extra_ref is not None:
        parts.append(types.Part.from_bytes(data=extra_ref.read_bytes(), mime_type=mime_for(extra_ref)))
        ref_instruction = (
            "Image 1 is the generated 4:3 card artwork; Image 2 is the official character reference sheet. "
            "Verify Image 1 matches Image 2 character traits accurately (hair color/style, horns/ears/hairpin side, heterochromia left/right eye colors if Gemini, outfit, iconic prop/companion) "
            "AND that Image 1 is a single chest-up/upper-waist illustration >=55% frame (NOT a multi-view turnaround sheet)."
        )
    else:
        ref_instruction = "Image 1 is the generated 4:3 card artwork."

    if cat == "public_woodcut":
        qa_text = (
            f"{ref_instruction}\nInspect strictly for card {job['card_id']} ({job['name']}):\n"
            f"Target scene: {job['scene_check']}\n"
            f"Allowed suit physical object count: [{job['min_phys']}, {job['max_phys']}] (cast shadows or shallow monochrome stone reliefs count as 0 physical items).\n"
            "Return JSON ONLY with keys:\n"
            '{"physical_suit_count": int, "floating_or_array": bool, "oil_or_van_gogh_swirls": bool, '
            '"cropped_head_or_subject": bool, "has_baked_text_or_border": bool, "scene_match": bool, '
            '"passed": bool, "reason": str}\n'
            "Rules for passed=true: physical_suit_count inside allowed range, floating_or_array=false, "
            "oil_or_van_gogh_swirls=false, cropped_head_or_subject=false, has_baked_text_or_border=false, scene_match=true."
        )
    elif cat == "anime_ult":
        qa_text = (
            f"{ref_instruction}\nInspect strictly for ultimate bust {job['card_id']} ({job['name']}):\n"
            f"Requirements: {job['scene_check']}\n"
            "Return JSON ONLY with keys:\n"
            '{"matches_character_sheet": bool, "is_bust_closeup": bool, "cropped_head_horns_ears_or_buns": bool, '
            '"copied_reference_layout_collage": bool, "has_baked_text_or_border": bool, '
            '"passed": bool, "reason": str}\n'
            "Rules for passed=true: matches_character_sheet=true, is_bust_closeup=true, "
            "cropped_head_horns_ears_or_buns=false, copied_reference_layout_collage=false, has_baked_text_or_border=false.\n"
            "NOTE on has_baked_text_or_border: delicate hair-thin gold Art Nouveau filigree wisps tucked inside the outer 4% corners are ALLOWED (set false); only set true if there is a solid/thick card frame, title banner, Roman numerals, or written text."
        )
    elif cat == "anime_legend":
        qa_text = (
            f"{ref_instruction}\nInspect strictly for Major/Legend card {job['card_id']} ({job['name']}):\n"
            f"Requirements: {job['scene_check']}\n"
            "Return JSON ONLY with keys:\n"
            '{"luminous_anime_fantasy_style": bool, "still_looks_like_old_1909_print": bool, '
            '"cropped_canopy_banner_or_subject": bool, "has_roman_numeral_or_title_text": bool, '
            '"has_gore": bool, "passed": bool, "reason": str}\n'
            "Rules for passed=true: luminous_anime_fantasy_style=true, still_looks_like_old_1909_print=false, "
            "cropped_canopy_banner_or_subject=false, has_roman_numeral_or_title_text=false, has_gore=false.\n"
            "NOTE: hair-thin gold Art Nouveau filigree wisps strictly inside the outer 4% corners are ALLOWED; only reject Roman numerals, card title banners, or thick vintage paper borders."
        )
    else:  # char_common_woodcut or misc_woodcut
        qa_text = (
            f"{ref_instruction}\nInspect strictly for pure relic/emblem woodcut card {job['card_id']} ({job['name']}):\n"
            f"Requirements: {job['scene_check']}\n"
            "Return JSON ONLY with keys:\n"
            '{"has_human_or_face": bool, "bold_dark_woodcut_style": bool, "oil_or_van_gogh_swirls": bool, '
            '"cropped_artifact": bool, "has_baked_text_or_border": bool, "scene_match": bool, '
            '"passed": bool, "reason": str}\n'
            "Rules for passed=true: has_human_or_face=false, bold_dark_woodcut_style=true, oil_or_van_gogh_swirls=false, "
            "cropped_artifact=false, has_baked_text_or_border=false, scene_match=true.\n"
            "NOTE: Hollow armored gauntlets, sculpted stone reliefs, or non-human emblems do NOT count as has_human_or_face."
        )

    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=parts + [qa_text],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        ),
        label=f"{job['card_id']} QA",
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
    all_batches: dict[str, list[dict]],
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
    ordered_ids = [j["card_id"] for blist in all_batches.values() for j in blist]
    ordered_results = [records_by_id[cid] for cid in ordered_ids if cid in records_by_id]

    batch_stats: dict[str, dict] = {}
    remaining_ungenerated: list[dict] = []
    qa_failed_cards: list[dict] = []

    for bname, jobs in all_batches.items():
        gen_ok = 0
        qa_fail = 0
        pending = 0
        b_cost = 0.0
        for j in jobs:
            cid = j["card_id"]
            rec = records_by_id.get(cid)
            if rec and rec.get("status") == "generated":
                gen_ok += 1
            elif rec and rec.get("status") == "qa_failed":
                qa_fail += 1
                qa_failed_cards.append({
                    "batch": bname,
                    "card_id": cid,
                    "name": j["name"],
                    "category": j["category"],
                    "last_reason": (rec.get("attempt_logs") or [{}])[-1].get("qa", {}).get("reason", ""),
                    "errors": rec.get("errors", []),
                })
            else:
                pending += 1
                remaining_ungenerated.append({
                    "batch": bname,
                    "card_id": cid,
                    "name": j["name"],
                    "category": j["category"],
                    "status": rec.get("status") if rec else "not_started",
                })
            if rec:
                b_cost += float(rec.get("gen_cost_usd", 0.0)) + float(rec.get("qa_cost_usd", 0.0))
        batch_stats[bname] = {
            "target": len(jobs),
            "generated": gen_ok,
            "qa_failed": qa_fail,
            "remaining": pending,
            "cost_usd": round(b_cost, 6),
        }

    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)
    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "aspect_ratio": "4:3",
        "image_size": "1K",
        "concurrency": 1,
        "budget_cap_usd": BUDGET_CAP_USD,
        "precall_buffer_usd": PRECALL_BUFFER_USD,
        "budget_stopped": budget_stopped,
        "rate_limited_paused": rate_limited_paused,
        "spent_usd": spent_usd,
        "remaining_budget_usd": round(max(0.0, BUDGET_CAP_USD - spent_usd), 6),
        "total_target_cards": len(ordered_ids),
        "cards_generated": sum(1 for r in ordered_results if r.get("status") == "generated"),
        "cards_qa_failed": len(qa_failed_cards),
        "cards_remaining_ungenerated": len(remaining_ungenerated),
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "total_retries_qa": total_retries_qa,
        "total_gen_cost_usd": round(total_gen_cost_usd, 6),
        "total_qa_cost_usd": round(total_qa_cost_usd, 6),
        "batch_stats": batch_stats,
        "qa_failed_cards": qa_failed_cards,
        "remaining_ungenerated": remaining_ungenerated,
        "results": ordered_results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="ALL", help="Comma-separated batch names (e.g. B2 or B2,B3 or ALL)")
    args = parser.parse_args()

    for k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(k, None)

    all_batches = build_all_jobs()
    if args.batch.upper() == "ALL":
        selected_names = list(all_batches.keys())
    else:
        selected_names = [b.strip().upper() for b in args.batch.split(",") if b.strip()]
        for b in selected_names:
            if b not in all_batches:
                raise ValueError(f"Unknown batch name: {b}")

    RAW_43_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    state = load_existing_state()
    records_by_id: dict[str, dict] = {
        r["card_id"]: r for r in state.get("results", []) if isinstance(r, dict) and "card_id" in r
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

    for bname in selected_names:
        jobs = all_batches[bname]
        print(f"=== Running {bname} ({len(jobs)} cards), current spent_usd=${spent_usd:.4f} ===", flush=True)
        for idx, job in enumerate(jobs):
            cid = job["card_id"]
            out_path = RAW_43_DIR / f"v5_43_{cid}.png"
            prev_rec = records_by_id.get(cid)

            if out_path.is_file() and out_path.stat().st_size > 10_000:
                if prev_rec is None or prev_rec.get("status") != "generated":
                    records_by_id[cid] = {
                        "batch": bname,
                        "card_id": cid,
                        "name": job["name"],
                        "category": job["category"],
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
                print(f"[{bname} {idx+1}/{len(jobs)}] SKIP existing {cid}", flush=True)
                continue

            # Only skip true qa_failed cards that actually generated >=1 image and failed QA
            if prev_rec and prev_rec.get("status") == "qa_failed" and len(prev_rec.get("attempt_logs") or []) > 0:
                print(f"[{bname} {idx+1}/{len(jobs)}] SKIP genuine qa_failed {cid}", flush=True)
                continue

            t0 = time.monotonic()
            retries_429 = int(prev_rec.get("retries_429", 0)) if prev_rec and prev_rec.get("status") == "rate_limited_paused" else 0
            rejected_attempts = 0
            non429_errors = 0
            errors: list[str] = list(prev_rec.get("errors", [])) if prev_rec and prev_rec.get("status") == "rate_limited_paused" else []
            attempt_logs: list[dict] = []
            card_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if prev_rec and prev_rec.get("status") == "rate_limited_paused" else 0.0
            card_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if prev_rec and prev_rec.get("status") == "rate_limited_paused" else 0.0
            final_rec: dict | None = None

            def on_429_event(exc: Exception) -> None:
                nonlocal retries_429, total_429
                retries_429 += 1
                total_429 += 1
                errors.append(f"429: {str(exc)[:180]}")

            qa_attempt = 0
            while qa_attempt < MAX_QA_ATTEMPTS:
                if spent_usd + PRECALL_BUFFER_USD > BUDGET_CAP_USD:
                    print(
                        f"[BUDGET STOP] spent_usd=${spent_usd:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}. Halting immediately before {cid}!",
                        flush=True,
                    )
                    budget_stopped = True
                    break

                attempt_num = qa_attempt + 1
                refs: list[Path] = list(job["style_refs"])
                if job.get("extra_ref") is not None and not (job["category"] == "public_woodcut" and attempt_num > 1):
                    refs.append(job["extra_ref"])
                ref_names = [p.name for p in refs]
                prompt_txt = build_prompt(job, attempt_num)

                print(f"[{bname} {idx+1}/{len(jobs)}] {cid} qa_attempt {attempt_num}/{MAX_QA_ATTEMPTS} refs={ref_names} spent=${spent_usd:.4f}", flush=True)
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
                                    aspect_ratio="4:3",
                                    image_size="1K",
                                    output_mime_type="image/png",
                                ),
                            ),
                        )

                    resp = call_with_429_backoff(do_gen, label=f"{cid} gen", on_429=on_429_event)
                    img_bytes = extract_final_image_bytes(resp)
                    usage = getattr(resp, "usage_metadata", None)
                    att_gen_cost = calc_gen_cost_usd(usage)
                    card_gen_cost += att_gen_cost
                    total_gen_cost_usd += att_gen_cost
                    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                    # Successful image generated -> consumes 1 QA attempt slot
                    qa_attempt += 1
                    total_qa_calls += 1
                    qa, qa_usage = run_qa_gate(client, img_bytes, job, on_429=on_429_event)
                    card_qa_cost += qa_usage["cost_usd"]
                    total_qa_cost_usd += qa_usage["cost_usd"]
                    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                    passed = bool(qa.get("passed"))
                    att_info = {
                        "attempt": qa_attempt,
                        "refs": ref_names,
                        "bytes": len(img_bytes),
                        "prompt_tokens": getattr(usage, "prompt_token_count", None) if usage else None,
                        "thoughts_tokens": getattr(usage, "thoughts_token_count", None) if usage else None,
                        "gen_cost_usd": att_gen_cost,
                        "qa_usage": qa_usage,
                        "qa": qa,
                    }
                    attempt_logs.append(att_info)
                    print(
                        f"  -> Gen OK ({len(img_bytes)} B, ${att_gen_cost:.4f}, spent=${spent_usd:.4f}), QA pass={passed}: {qa.get('reason','')[:120]}",
                        flush=True,
                    )

                    if passed:
                        out_path.write_bytes(img_bytes)
                        final_rec = {
                            "batch": bname,
                            "card_id": cid,
                            "name": job["name"],
                            "category": job["category"],
                            "status": "generated",
                            "path": str(out_path),
                            "bytes": len(img_bytes),
                            "attempts": qa_attempt,
                            "retries_429": retries_429,
                            "rejected_attempts": rejected_attempts,
                            "failed_attempts": non429_errors,
                            "gen_cost_usd": round(card_gen_cost, 6),
                            "qa_cost_usd": round(card_qa_cost, 6),
                            "errors": errors,
                            "elapsed_s": round(time.monotonic() - t0, 2),
                            "attempt_logs": attempt_logs,
                        }
                        break
                    else:
                        rejected_attempts += 1
                        total_retries_qa += 1
                        rej_path = REJECTED_DIR / f"v5_43_{cid}_rej_attempt{qa_attempt}.png"
                        rej_path.write_bytes(img_bytes)
                        print(f"  -> QA REJECTED ({rej_path.name}); {'retrying' if qa_attempt < MAX_QA_ATTEMPTS else 'max QA attempts reached'}", flush=True)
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
                status_str = "budget_stopped" if budget_stopped else "rate_limited_paused"
                records_by_id[cid] = {
                    "batch": bname,
                    "card_id": cid,
                    "name": job["name"],
                    "category": job["category"],
                    "status": status_str,
                    "path": None,
                    "bytes": 0,
                    "attempts": len(attempt_logs),
                    "retries_429": retries_429,
                    "rejected_attempts": rejected_attempts,
                    "failed_attempts": non429_errors,
                    "gen_cost_usd": round(card_gen_cost, 6),
                    "qa_cost_usd": round(card_qa_cost, 6),
                    "errors": errors,
                    "elapsed_s": round(time.monotonic() - t0, 2),
                    "attempt_logs": attempt_logs,
                }
                save_report(
                    all_batches=all_batches,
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
                    "batch": bname,
                    "card_id": cid,
                    "name": job["name"],
                    "category": job["category"],
                    "status": "qa_failed" if len(attempt_logs) > 0 else "error_failed",
                    "path": None,
                    "bytes": 0,
                    "attempts": len(attempt_logs),
                    "retries_429": retries_429,
                    "rejected_attempts": rejected_attempts,
                    "failed_attempts": non429_errors,
                    "gen_cost_usd": round(card_gen_cost, 6),
                    "qa_cost_usd": round(card_qa_cost, 6),
                    "errors": errors,
                    "elapsed_s": round(time.monotonic() - t0, 2),
                    "attempt_logs": attempt_logs,
                }

            records_by_id[cid] = final_rec
            save_report(
                all_batches=all_batches,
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
            if idx < len(jobs) - 1:
                time.sleep(INTER_CARD_PAUSE_SEC)

        if budget_stopped or rate_limited_paused:
            break

    print(
        f"[FINISH] batches={selected_names} spent_usd=${spent_usd:.4f} gen_calls={total_gen_calls} qa_calls={total_qa_calls} 429s={total_429} budget_stopped={budget_stopped} rate_limited_paused={rate_limited_paused}",
        flush=True,
    )
    return 2 if rate_limited_paused else 0


if __name__ == "__main__":
    raise SystemExit(main())
