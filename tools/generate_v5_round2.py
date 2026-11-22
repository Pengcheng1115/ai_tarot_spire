#!/usr/bin/env python3
"""
v5.2 Targeted 2-Card Revision Generator via Vertex AI (gemini-nano-banana-2.1).
Does NOT resume 160-card bulk generation and NEVER overwrites existing v3/v4/v5 raw PNGs.
Outputs ONLY:
  - 美术母版/卡牌风格方案_v5_分层测试/raw/v5_raw_sword_09_v2.png
  - 美术母版/卡牌风格方案_v5_分层测试/raw/v5_raw_deepseek_c08_bust.png
Strict constraints:
  - concurrency = 1
  - 429 backoff = 30s
  - max attempts per card = 3
  - Hard Rule #3: auto object-count verifier via gemini-2.5-flash; reject & retry if sword_count > 2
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
REPORT_PATH = V5_DIR / "v5_round2_generation_report.json"

STYLE_ANCHOR = ROOT / "美术母版" / "卡牌风格方案_v4" / "style_anchor_woodcut_master.jpg"
MASKED_SW09_REF = REFS_DIR / "v5_ref_sword_09_masked.png"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite" / "ref_deepseek_mini.jpg"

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


def verify_sword_count(client: genai.Client, img_bytes: bytes, max_swords: int = 2) -> dict:
    """Automatic Hard Rule #3 visual count check using Gemini Flash."""
    prompt = (
        "Count EVERY sword/blade visible anywhere in this Tarot illustration, including partial blades. "
        "Return strict JSON with keys: "
        '{"sword_count": <integer>, "scene_ok": <boolean whether there is a person sitting in bed hiding face in hands>, "notes": "<brief 1-sentence visual check>"}.'
    )
    resp = client.models.generate_content(
        model=QA_MODEL,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    raw_txt = (getattr(resp, "text", None) or "").strip()
    m = re.search(r"\{.*\}", raw_txt, re.S)
    parsed = json.loads(m.group(0) if m else raw_txt)
    cnt = int(parsed.get("sword_count", 99))
    scene_ok = bool(parsed.get("scene_ok", False))
    usage = getattr(resp, "usage_metadata", None)
    return {
        "sword_count": cnt,
        "scene_ok": scene_ok,
        "notes": str(parsed.get("notes", "")),
        "passed": (1 <= cnt <= max_swords) and scene_ok,
        "qa_prompt_tokens": getattr(usage, "prompt_token_count", 0) if usage else 0,
        "qa_output_tokens": getattr(usage, "candidates_token_count", 0) if usage else 0,
    }


def verify_bust_framing(client: genai.Client, img_bytes: bytes) -> dict:
    """Verify bust framing occupies large frame fraction and matches character sheet."""
    prompt = (
        "Inspect this anime collectible card illustration for framing and fidelity: "
        "1) Roughly what percentage (0-100) of the canvas height does the girl occupy (face+torso+accessories)? "
        "2) Is it chest-up/upper-waist-up close framing (vs tiny full-body)? "
        "3) Is there any baked text or Roman numerals on the card? "
        'Return strict JSON: {"height_pct": <int>, "is_bust_closeup": <bool>, "has_text": <bool>, "notes": "<brief sentence>"}.'
    )
    resp = client.models.generate_content(
        model=QA_MODEL,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    raw_txt = (getattr(resp, "text", None) or "").strip()
    m = re.search(r"\{.*\}", raw_txt, re.S)
    parsed = json.loads(m.group(0) if m else raw_txt)
    hpct = int(parsed.get("height_pct", 0))
    is_bust = bool(parsed.get("is_bust_closeup", False))
    has_text = bool(parsed.get("has_text", False))
    usage = getattr(resp, "usage_metadata", None)
    return {
        "height_pct": hpct,
        "is_bust_closeup": is_bust,
        "has_text": has_text,
        "notes": str(parsed.get("notes", "")),
        "passed": (hpct >= 58) and is_bust and (not has_text),
        "qa_prompt_tokens": getattr(usage, "prompt_token_count", 0) if usage else 0,
        "qa_output_tokens": getattr(usage, "candidates_token_count", 0) if usage else 0,
    }


def build_sword_09_prompt(use_masked_ref: bool) -> str:
    ref_clause = (
        "Use the SECOND attached masked composition reference ONLY for the figure sitting upright in bed "
        "hiding their face in both hands and the rose-patterned quilt — ALL horizontal blades in the reference "
        "have been erased; DO NOT invent any sword array from tarot memory. "
        if use_masked_ref
        else "Text-staged Rider-Waite Nine of Swords scene (NO extra reference clutter): "
    )
    return (
        "Use the FIRST attached 2x2 collage strictly as the rendering style anchor "
        "(Persona 5 Royal x 1909 Rider-Waite-Smith bold black-ink woodcut print, "
        "heavy carved ink outlines, three-tone cel shading, aged solar-gold accents, "
        "deep #090a10 obsidian darkness). "
        + ref_clause
        + "SCENE: In the dead of night on a carved wooden bed draped with a quilted blanket etched with crimson "
        "roses and subtle gold astrological motifs, an agonized sleeper sits bolt upright in a pleated pale nightshirt, "
        "bowing forward and burying their face tightly in both hands in sleepless dread. "
        "STRICT OBJECT CAP — READ CAREFULLY: Draw STRICTLY AT MOST TWO (2) swords total in the ENTIRE illustration: "
        "hovering in the upper half across the vast empty #090a10 pitch-black wall behind the bed, show "
        "EXACTLY TWO (2) parallel horizontal antique steel-and-gold swords separated by generous wide black void "
        "(ONLY 2 blades total in the entire image — NEVER 3, 4, 5, or 9 swords; leave wide empty pitch-black night space "
        "between and around those 2 blades). "
        "Keep the bottom 22% of the blanket shadow fading smoothly into #090a10 obsidian negative space. "
        "Full-bleed vertical 3:4 artwork, strictly NO text, NO letters, NO Roman numerals, NO border, NO cream sky."
    )


DEEPSEEK_BUST_PROMPT = (
    "Full-bleed luminous jewel-toned anime tarot key-visual BUST CLOSE-UP portrait "
    "(vibrant Japanese collectible ultra-rare foil card illustration, strictly NOT dark woodcut). "
    "COMPOSITION SIZE REQUIREMENT: Frame the character in an intimate chest-up / waist-up close-up hero pose "
    "where she occupies 65% to 75% of the frame height and width so her face, luminous sapphire eyes, and details "
    "stay large and unmistakable even at 150x214 small card size (strictly NOT tiny distant full-body). "
    "Faithfully reproduce the exact design of the attached character reference sheet: "
    "the azure-haired anime whale-maid with vibrant cobalt-cerulean wavy hair fading to icy cyan tips, "
    "distinctive curved top ahoge strand, twin dark-navy whale-fin ears (with soft cyan ribbon bow on her ear), "
    "crisp white ruffled maid headband, joyful sparkling sapphire eyes with warm blush, "
    "fitted dark-navy collared maid dress with small navy bow and sapphire gem, "
    "crisp white ruffled bib apron prominently displaying the embroidered dark-navy spouting-whale emblem on center chest/waist, "
    "white lace cuffs with gentle welcoming hands posed gracefully near chest height, and her dark-navy forked whale tail "
    "arching clearly around her lower side caught by crisp bright turquoise rim lighting so the tail stands out against the cosmos. "
    "Place a translucent glowing celestial constellation whale arcing gracefully behind her across a vivid "
    "cobalt-cerulean cosmic nebula with twinkling golden stars, iridescent water-starlight ribbons, and retain "
    "delicate Art Nouveau antique gold filigree corner curls neatly tucked near the upper-left and upper-right edges. "
    "Keep the character centered-upper above the bottom 25%, and naturally transition the bottom 25% into deep midnight indigo (#090c1c) "
    "for dark UI contrast. Full-bleed vertical 3:4 canvas, ZERO text, ZERO Roman numerals, ZERO letters, ZERO white paper margins, NO thick heavy outer slab."
)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    V5_RAW.mkdir(parents=True, exist_ok=True)
    if not STYLE_ANCHOR.is_file() or not MASKED_SW09_REF.is_file() or not REF_LITE.is_file():
        raise FileNotFoundError("Missing required reference file(s) before generation.")

    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    jobs = [
        {
            "card_id": "sword_09_v2",
            "name": "宝剑九（v5.2 严格最多 2 把剑）",
            "tier": "public_rws_woodcut_strict_count",
            "out_name": "v5_raw_sword_09_v2.png",
        },
        {
            "card_id": "deepseek_c08_bust",
            "name": "希望满溢（v5.2 半身特写 >=60%）",
            "tier": "special_rare_anime_bust",
            "out_name": "v5_raw_deepseek_c08_bust.png",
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
            print(f"[{idx + 1}/2] {cid}: already exists at {out_path}, skipping.", flush=True)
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
            use_masked = (cid == "sword_09_v2") and (attempt == 1)
            if cid == "sword_09_v2":
                refs = [STYLE_ANCHOR, MASKED_SW09_REF] if use_masked else [STYLE_ANCHOR]
                prompt_txt = build_sword_09_prompt(use_masked_ref=use_masked)
            else:
                refs = [REF_LITE]
                prompt_txt = DEEPSEEK_BUST_PROMPT

            contents = [types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp)) for rp in refs]
            contents.append(prompt_txt)
            ref_names = [rp.name for rp in refs]

            print(f"[{idx + 1}/2] {cid} attempt {attempt}/{MAX_ATTEMPTS} refs={ref_names}...", flush=True)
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

                # Hard Rule #3 / Framing Verification via Flash
                total_qa_calls += 1
                qa = (
                    verify_sword_count(client, img_bytes, max_swords=2)
                    if cid == "sword_09_v2"
                    else verify_bust_framing(client, img_bytes)
                )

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
                print(f"  -> Gen OK ({len(img_bytes)} B), QA check: {json.dumps(qa, ensure_ascii=False)}", flush=True)

                if qa["passed"]:
                    out_path.write_bytes(img_bytes)
                    elapsed = round(time.monotonic() - t0, 2)
                    final_rec = {
                        "card_id": cid,
                        "name": job["name"],
                        "tier": job["tier"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": attempt,
                        "retries_429": retries_429,
                        "failed_attempts": failed_attempts,
                        "rejected_attempts": rejected_attempts,
                        "errors": errors,
                        "elapsed_s": elapsed,
                        "attempt_logs": attempt_logs,
                    }
                    break
                else:
                    rejected_attempts += 1
                    rej_path = V5_RAW / f"{out_path.stem}_rej_attempt{attempt}.png"
                    rej_path.write_bytes(img_bytes)
                    print(f"  -> REJECTED by gate, saved {rej_path.name}; retrying...", flush=True)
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
            elapsed = round(time.monotonic() - t0, 2)
            final_rec = {
                "card_id": cid,
                "name": job["name"],
                "tier": job["tier"],
                "status": "failed",
                "path": None,
                "bytes": 0,
                "attempts": MAX_ATTEMPTS,
                "retries_429": retries_429,
                "failed_attempts": failed_attempts,
                "rejected_attempts": rejected_attempts,
                "errors": errors,
                "elapsed_s": elapsed,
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
