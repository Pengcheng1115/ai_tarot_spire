#!/usr/bin/env python3
"""
v5.3 Swords Zero-Physical-Sword Redesign Test Generator via Vertex AI (gemini-nano-banana-2.1).
Does NOT touch existing v3/v4/prior-v5 raw PNGs and does NOT start bulk generation.
Outputs ONLY 3 new test images to 美术母版/卡牌风格方案_v5_分层测试/raw/:
  - v5_raw_sword_09_shadow.png (moonlight criss-crossing window mullion shadows on wall, 0 physical swords)
  - v5_raw_sword_04_tomb.png   (stone knight effigy + carved tomb bas-relief sword, 0 physical swords)
  - v5_raw_sword_08_cage.png   (blindfolded rope-bound woman surrounded by cast sword shadows on mud, 0 physical swords)
Strict rules:
  - concurrency = 1
  - 429 backoff = 30s
  - max attempts per card = 3
  - Auto vision gate (gemini-3-flash-preview): checks physical_sword_count <= 0 AND has_floating_or_array == False
"""

from __future__ import annotations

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
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
V5_RAW = V5_DIR / "raw"
REFS_DIR = V5_DIR / "refs"
REPORT_PATH = V5_DIR / "v5_round3_generation_report.json"

STYLE_ANCHOR = ROOT / "美术母版" / "卡牌风格方案_v4" / "style_anchor_woodcut_master.jpg"
MASKED_SW09_REF = REFS_DIR / "v5_ref_sword_09_masked.png"
MASKED_SW04_REF = REFS_DIR / "v5_ref_sword_04_masked.png"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

MAX_ATTEMPTS = 3
RETRY_WAIT_429_SEC = 30
RETRY_WAIT_OTHER_SEC = 6
INTER_CARD_PAUSE_SEC = 2.0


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
        raise RuntimeError(f"Empty candidates in response: {resp}")
    parts = getattr(candidates[0].content, "parts", None) or []
    chosen = None
    for p in parts:
        if getattr(p, "thought", False):
            continue
        inline = getattr(p, "inline_data", None)
        if inline and getattr(inline, "data", None):
            chosen = inline.data
    if chosen is None:
        raise RuntimeError(f"No non-thought inline image found in parts: {parts}")
    if isinstance(chosen, (bytes, bytearray)):
        return bytes(chosen)
    if isinstance(chosen, str):
        return base64.b64decode(chosen)
    raise TypeError(f"Unsupported inline_data type: {type(chosen)}")


def verify_grounded_card(client: genai.Client, img_bytes: bytes, card_id: str, scene_desc: str, max_physical: int = 0) -> dict:
    """Hard Rule Gate: check BOTH physical object count AND zero floating/aligned arrays."""
    prompt = (
        "Inspect this dark woodcut Tarot card artwork strictly against grounded composition rules:\n"
        f"Target concept for {card_id}: {scene_desc}\n"
        "Carefully distinguish between ACTUAL solid physical metal/steel swords vs purely cast shadows or shallow monochrome stone tomb carvings.\n"
        "Return STRICT JSON with exact keys:\n"
        '{"physical_sword_count": <int: solid metal/steel blades present anywhere>, '
        '"has_floating_or_array": <bool: true if ANY weapon floats unattached in midair or appears in a row/fence/array>, '
        '"scene_and_emotion_ok": <bool: main human subject and intended mood clearly match target>, '
        '"sword_motif_recognizable": <bool: cast shadows or stone carving clearly evoke sword imagery>, '
        '"notes": "<1 concise factual sentence>"}'
    )
    resp = client.models.generate_content(
        model=QA_MODEL,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    raw_txt = (getattr(resp, "text", None) or "").strip()
    m = re.search(r"\{.*\}", raw_txt, re.S)
    parsed = json.loads(m.group(0) if m else raw_txt)
    phys = int(parsed.get("physical_sword_count", 99))
    floating = bool(parsed.get("has_floating_or_array", True))
    scene_ok = bool(parsed.get("scene_and_emotion_ok", False))
    motif_ok = bool(parsed.get("sword_motif_recognizable", False))
    usage = getattr(resp, "usage_metadata", None)
    return {
        "physical_sword_count": phys,
        "has_floating_or_array": floating,
        "scene_and_emotion_ok": scene_ok,
        "sword_motif_recognizable": motif_ok,
        "notes": str(parsed.get("notes", "")),
        "passed": (phys <= max_physical) and (not floating) and scene_ok and motif_ok,
        "qa_prompt_tokens": getattr(usage, "prompt_token_count", 0) if usage else 0,
        "qa_output_tokens": getattr(usage, "candidates_token_count", 0) if usage else 0,
    }


def build_prompt(card_id: str, attempt: int) -> tuple[list[Path], str]:
    style_hdr = (
        "Use the FIRST attached 2x2 collage strictly as the rendering style anchor "
        "(Persona 5 Royal x 1909 Rider-Waite-Smith bold black-ink woodcut print, heavy carved ink outlines, "
        "three-tone cel shading, muted aged solar-gold accents, deep #090a10 obsidian background). "
    )
    no_ui = (
        "Keep the lower 22% fading smoothly into clean #090a10 obsidian negative space for UI legibility. "
        "Vertical 3:4 full-bleed artwork, strictly NO text, NO letters, NO Roman numerals, NO borders."
    )

    if card_id == "sword_09_shadow":
        use_ref = (attempt == 1) and MASKED_SW09_REF.is_file()
        refs = [STYLE_ANCHOR, MASKED_SW09_REF] if use_ref else [STYLE_ANCHOR]
        ref_note = (
            "Use the SECOND attached masked reference ONLY for the seated sleepless figure hiding their face in their hands and the rose-patterned quilt — ALL physical weapons in the reference were erased; DO NOT invent floating steel swords! "
            if use_ref
            else "Text-staged pure woodcut composition (NO hanging swords anywhere): "
        )
        p = (
            style_hdr
            + ref_note
            + "SCENE & EMOTION: Midnight nightmare inside a quiet moonlit bedroom. Sitting upright in bed draped with a crimson-rose and gold quilted blanket, an agonized sleeper bows forward burying their face in both hands in dread. "
            "MOTIF VIA CAST SHADOWS ONLY (ZERO PHYSICAL SWORDS): An unseen tall leaded Gothic window off to the side floods the dark bedroom wall behind the bed with a pale silver-blue moonlight beam, projecting crisp dark diagonal window-frame and mullion cross-bar shadows across the obsidian stone wall whose crossed slender silhouette shafts look unmistakably like looming crossed swords hovering in shadow behind the bed. "
            "STRICT ZERO-WEAPON RULE: Strictly ZERO physical metal swords, ZERO steel blades, ZERO sword hilts hanging or floating on the wall or air — ONLY light, moonlight glow, and dark cast architectural shadows! "
            + no_ui
        )
        return refs, p

    if card_id == "sword_04_tomb":
        use_ref = (attempt == 1) and MASKED_SW04_REF.is_file()
        refs = [STYLE_ANCHOR, MASKED_SW04_REF] if use_ref else [STYLE_ANCHOR]
        ref_note = (
            "Use the SECOND attached masked reference ONLY as loose inspiration for the Gothic stained-glass window (top left) and the peacefully resting stone knight effigy — the wall swords were erased; elevate the sarcophagus slightly into the middle frame so its carved stone front stays above the bottom 22% dark shadow. "
            if use_ref
            else "Text-staged pure woodcut composition: "
        )
        p = (
            style_hdr
            + ref_note
            + "SCENE & EMOTION: Peaceful respite inside a quiet Gothic chapel sanctuary. Across the middle horizontal third of the composition, a weathered monochrome limestone knight effigy sculpture lies recumbent on top of a carved stone sarcophagus tomb, serene closed eyes and stone gauntleted hands clasped calmly in prayer over chest, bathed softly in pale cyan and muted amber rays coming from a Gothic stained-glass window at the upper left. "
            "MOTIF VIA TOMB CARVING ONLY (ZERO PHYSICAL SWORDS): Sculpted directly INTO the flat carved stone front panel / lid bevel of the grey-beige stone sarcophagus (centered neatly between y=48% and y=70% of the canvas height) is ONE shallow chiseled stone bas-relief sword etched monochrome into the rock itself — completely part of the carved tomb stone, same stone material and color. "
            "STRICT ZERO-WEAPON RULE: Strictly ZERO real metal or gleaming steel swords anywhere! The upper-right chapel wall above the knight contains ONLY dark shadowed Gothic arches — ZERO swords hanging on the wall, ZERO floating blades, ZERO separate weapons resting near the figure. "
            + no_ui
        )
        return refs, p

    if card_id == "sword_08_cage":
        # Always text-only with STYLE_ANCHOR so we never trigger RWS 8-sword metal fence!
        refs = [STYLE_ANCHOR]
        p = (
            style_hdr
            + "SCENE & EMOTION: Psychological self-imprisonment under oppressive mist. Centered prominently as the main dramatic subject, a solitary young woman in a tattered crimson-and-ochre woodcut-hatched dress stands hesitant in ankle-deep dark muddy marsh puddles, bound loosely around her arms and waist with coarse hemp rope and blindfolded with a strip of pale grey cloth, tiny distant castle keep silhouette hidden behind low twilight mist. "
            "MOTIF VIA GROUND SHADOWS ONLY (ZERO PHYSICAL SWORDS): Cast across the wet reflective mudflats, bank edges, and rolling low night fog around her feet and surrounding ground are elongated, razor-sharp ink-black CAST SHADOWS shaped like an encircling ring of towering broadswords and cross-guards pressing inward toward her like a dark spectral shadow-cage trapping her on the mud — pure flat cast shadows projected onto ground and mist only! "
            "STRICT ZERO-WEAPON RULE: Strictly ZERO physical metal swords, ZERO wooden stakes, ZERO steel blades planted upright in the ground or floating in the air! She is surrounded ONLY by eerie flat dark sword-shaped cast shadows lying across the mud and low haze, keeping the sky and backdrop around her shoulders free of metal poles. "
            + no_ui
        )
        return refs, p

    raise ValueError(f"Unknown card_id: {card_id}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    V5_RAW.mkdir(parents=True, exist_ok=True)
    if not STYLE_ANCHOR.is_file():
        raise FileNotFoundError(f"Missing style anchor: {STYLE_ANCHOR}")

    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    jobs = [
        {
            "card_id": "sword_09_shadow",
            "name": "宝剑九·月光剑影版",
            "scene_check": "Person sitting upright in bed hiding face in hands; criss-crossing moonlight window-mullion shadows resembling swords on dark wall behind; ZERO physical metal swords.",
            "out_name": "v5_raw_sword_09_shadow.png",
        },
        {
            "card_id": "sword_04_tomb",
            "name": "宝剑四·骑士墓雕版",
            "scene_check": "Sleeping carved stone knight effigy praying atop a Gothic tomb sarcophagus with stained glass at left and ONE shallow monochrome bas-relief sword carved into the stone tomb slab; ZERO hanging or physical steel swords.",
            "out_name": "v5_raw_sword_04_tomb.png",
        },
        {
            "card_id": "sword_08_cage",
            "name": "宝剑八·剑影牢笼版",
            "scene_check": "Blindfolded, rope-bound woman standing on muddy marsh ground surrounded by dark cast sword-shaped shadows on the ground/mist forming a prison cage; ZERO physical metal swords stuck in the ground or floating.",
            "out_name": "v5_raw_sword_08_cage.png",
        },
    ]

    results: list[dict] = []
    total_429 = 0
    total_gen_calls = 0
    total_qa_calls = 0

    for idx, job in enumerate(jobs):
        cid = job["card_id"]
        out_path = V5_RAW / job["out_name"]

        if out_path.exists():
            print(f"[{idx + 1}/3] {cid}: already exists at {out_path}, skipping.", flush=True)
            results.append({"card_id": cid, "status": "skipped_exists", "path": str(out_path)})
            continue

        retries_429 = 0
        failed_attempts = 0
        rejected_attempts = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        final_rec: dict | None = None
        t0 = time.monotonic()

        for attempt in range(1, MAX_ATTEMPTS + 1):
            refs, prompt_txt = build_prompt(cid, attempt)
            ref_names = [rp.name for rp in refs]
            contents = [types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp)) for rp in refs]
            contents.append(prompt_txt)

            print(f"[{idx + 1}/3] {cid} attempt {attempt}/{MAX_ATTEMPTS} refs={ref_names}...", flush=True)
            try:
                total_gen_calls += 1
                resp = client.models.generate_content(
                    model=GEN_MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(
                            aspect_ratio="3:4",
                            image_size="1K",
                            output_mime_type="image/png",
                        ),
                    ),
                )
                img_bytes = extract_final_image_bytes(resp)
                usage = getattr(resp, "usage_metadata", None)

                total_qa_calls += 1
                qa = verify_grounded_card(client, img_bytes, cid, job["scene_check"], max_physical=0)

                att_info = {
                    "attempt": attempt,
                    "refs": ref_names,
                    "bytes": len(img_bytes),
                    "prompt_tokens": getattr(usage, "prompt_token_count", None) if usage else None,
                    "candidates_tokens": getattr(usage, "candidates_token_count", None) if usage else None,
                    "thoughts_tokens": getattr(usage, "thoughts_token_count", None) if usage else None,
                    "total_tokens": getattr(usage, "total_token_count", None) if usage else None,
                    "qa": qa,
                }
                attempt_logs.append(att_info)
                print(f"  -> Gen OK ({len(img_bytes)} B), QA: {json.dumps(qa, ensure_ascii=False)}", flush=True)

                if qa["passed"]:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "card_id": cid,
                        "name": job["name"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": attempt,
                        "retries_429": retries_429,
                        "failed_attempts": failed_attempts,
                        "rejected_attempts": rejected_attempts,
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break
                else:
                    rejected_attempts += 1
                    rej_path = V5_RAW / f"{out_path.stem}_rej_attempt{attempt}.png"
                    rej_path.write_bytes(img_bytes)
                    print(f"  -> REJECTED by gate ({rej_path.name}); retrying...", flush=True)
                    if attempt < MAX_ATTEMPTS:
                        time.sleep(2.0)

            except Exception as exc:
                err_str = f"{type(exc).__name__}: {exc}"
                errors.append(err_str[:400])
                failed_attempts += 1
                is_429 = ("429" in err_str) or ("RESOURCE_EXHAUSTED" in err_str)
                print(f"  -> ERR attempt {attempt} ({'429' if is_429 else 'other'}): {err_str[:220]}", flush=True)
                if is_429:
                    retries_429 += 1
                    total_429 += 1
                if attempt < MAX_ATTEMPTS:
                    wait_s = RETRY_WAIT_429_SEC if is_429 else RETRY_WAIT_OTHER_SEC
                    print(f"  -> Sleeping {wait_s}s...", flush=True)
                    time.sleep(wait_s)

        if final_rec is None:
            final_rec = {
                "card_id": cid,
                "name": job["name"],
                "status": "failed",
                "path": None,
                "bytes": 0,
                "attempts": MAX_ATTEMPTS,
                "retries_429": retries_429,
                "failed_attempts": failed_attempts,
                "rejected_attempts": rejected_attempts,
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        results.append(final_rec)
        if idx < len(jobs) - 1:
            time.sleep(INTER_CARD_PAUSE_SEC)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "concurrency": 1,
        "retry_wait_429_sec": RETRY_WAIT_429_SEC,
        "max_attempts": MAX_ATTEMPTS,
        "cards_requested": len(jobs),
        "cards_succeeded": sum(1 for r in results if r["status"] == "generated"),
        "cards_failed": sum(1 for r in results if r["status"] == "failed"),
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "results": results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Report saved to {REPORT_PATH}", flush=True)
    return 1 if summary["cards_failed"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
