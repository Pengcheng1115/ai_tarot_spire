#!/usr/bin/env python3
"""
v5 Tiered Art Pilot Generator (ONLY 4 test cards via Vertex AI gemini-nano-banana-2.1).
Does NOT touch existing v3/v4/public webp folders. Outputs raw PNGs to:
  美术母版/卡牌风格方案_v5_分层测试/raw/v5_raw_<card_id>.png
Strict execution discipline:
  - concurrency = 1 (sequential, zero parallel threads)
  - 429 RESOURCE_EXHAUSTED backoff = 30s sleep before retry
  - max attempts per card = 3
"""

from __future__ import annotations

import base64
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Prevent API-key env vars from colliding with gcloud ADC on Vertex AI
for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(_k, None)

from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
V5_RAW = V5_DIR / "raw"
REPORT_PATH = V5_DIR / "v5_generation_report.json"

STYLE_ANCHOR = ROOT / "美术母版" / "卡牌风格方案_v4" / "style_anchor_woodcut_master.jpg"
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
MODEL_ID = "gemini-nano-banana-2.1"

MAX_ATTEMPTS = 3
RETRY_WAIT_429_SEC = 30
RETRY_WAIT_OTHER_SEC = 10
INTER_CARD_PAUSE_SEC = 2.0

MANIFEST: list[dict] = [
    {
        "card_id": "sword_03",
        "name": "宝剑三·裂风",
        "tier": "public_rws_woodcut",
        "refs": [STYLE_ANCHOR, RWS_RAW / "Swords03.png"],
        "prompt": (
            "Use the FIRST attached 2x2 collage strictly as the rendering style anchor "
            "(Persona 5 Royal x 1909 Rider-Waite-Smith bold black-ink woodcut print, "
            "heavy carved ink outlines, three-tone cel shading, aged warm gold highlights, "
            "and deep #090a10 obsidian tone). "
            "Use the SECOND attached 1909 Rider-Waite-Smith Three of Swords master strictly as the "
            "compositional and symbolic reference: depict a sculpted deep-crimson woodcut heart "
            "suspended in front of turbulent dark indigo storm rainclouds and diagonal ink-carved rain streaks, "
            "pierced cleanly through its center by strictly TWO crossed antique steel-and-gold swords "
            "(strictly 2 swords total forming an X cross through the heart, with subtle crimson droplets "
            "and pale cyan wind edge highlights). Transform the pale cream sky of the old engraving into "
            "brooding obsidian storm clouds and ensure the lower 22% fades smoothly into clean #090a10 "
            "obsidian negative space. Full-bleed vertical 3:4 artwork, strictly NO text, NO letters, "
            "NO Roman numerals, NO card border, NO cream parchment frame."
        ),
    },
    {
        "card_id": "sword_06",
        "name": "宝剑六·渡风",
        "tier": "public_rws_woodcut",
        "refs": [STYLE_ANCHOR, RWS_RAW / "Swords06.png"],
        "prompt": (
            "Use the FIRST attached 2x2 collage strictly as the rendering style anchor "
            "(Persona 5 Royal x 1909 Rider-Waite-Smith bold black-ink woodcut print, "
            "heavy carved ink outlines, three-tone cel shading, aged solar-gold accents, "
            "and deep #090a10 obsidian atmosphere). "
            "Use the SECOND attached 1909 Rider-Waite-Smith Six of Swords master strictly as the "
            "compositional and symbolic reference: preserve the stern rear-three-quarter view of a "
            "carved dark wooden ferryboat crossing from restless choppy ink waves on the near right "
            "toward calm mirror-still twilight water and a quiet distant shoreline silhouette on the horizon. "
            "Show the silhouetted ferryman standing on the stern poling forward with a long wooden oar, "
            "and a traveler hunched in a heavy hooded slate-teal cloak seated calmly in the vessel, "
            "with ONLY TWO slender ornate antique swords standing upright near the prow "
            "(never 6 swords—strictly 2 symbolic blades beside the passenger). "
            "Keep the foreground water shadow across the bottom 22% in clean #090a10 obsidian negative space. "
            "Full-bleed vertical 3:4 artwork, strictly NO text, NO letters, NO Roman numerals, "
            "NO card border, NO cream parchment frame."
        ),
    },
    {
        "card_id": "sword_09",
        "name": "宝剑九·梦魇低语",
        "tier": "public_rws_woodcut",
        "refs": [STYLE_ANCHOR, RWS_RAW / "Swords09.png"],
        "prompt": (
            "Use the FIRST attached 2x2 collage strictly as the rendering style anchor "
            "(Persona 5 Royal x 1909 Rider-Waite-Smith bold black-ink woodcut print, "
            "heavy carved ink outlines, three-tone cel shading, aged warm gold accents, "
            "and deep #090a10 obsidian void). "
            "Use the SECOND attached 1909 Rider-Waite-Smith Nine of Swords master strictly as the "
            "compositional and symbolic reference: show the figure startled upright in bed at midnight, "
            "bowed forward and burying their face in both hands in agonized sleepless dread, "
            "wearing an ink-pleated nightshirt beneath an ornate woodcut quilt etched with crimson "
            "roses and subtle gold astrological grids. Across the oppressive #090a10 obsidian chamber wall "
            "behind the bed, depict strictly TWO OR THREE long horizontal gleaming swords hovering "
            "parallel above the headboard in pale silver-cyan moonlight (strictly 2 or 3 swords, never 9 blades). "
            "Ensure the lower 22% of the blanket shadows melts cleanly into pure #090a10 obsidian negative space. "
            "Full-bleed vertical 3:4 artwork, strictly NO text, NO letters, NO Roman numerals, "
            "NO card border, NO cream parchment frame."
        ),
    },
    {
        "card_id": "deepseek_c08",
        "name": "希望满溢",
        "tier": "special_rare_anime",
        "refs": [REF_LITE / "ref_deepseek_mini.jpg"],
        "prompt": (
            "Full-bleed luminous jewel-toned anime tarot key-visual illustration "
            "(vibrant collectible anime foil-card painting style like an ultra-rare starry anime tarot card, "
            "strictly NOT dark woodcut). Faithfully match the exact character appearance and costume "
            "from the attached character reference sheet: the azure-blue haired anime maid heroine with her "
            "twin cerulean-gradient whale-fin hair ornaments tied with cyan ribbons, playful curved ahoge "
            "hair strand, white frilled maid headband, bright clear sapphire-teal eyes, fitted dark navy "
            "collared maid dress, crisp white apron with the navy spouting-whale emblem on the chest bib, "
            "white lace cuffs, and twin dark navy forked whale tail curving behind her. "
            "Compose her centered-upper at three-quarter length with face clear in the upper-middle third, "
            "arms gently outstretched welcoming a cascading torrent of iridescent sapphire starlight and "
            "glowing turquoise water ribbons pouring around her, framed by an ethereal celestial constellation "
            "whale shimmering in a radiant twilight sapphire-and-cerulean nebula studded with intricate "
            "Art Nouveau gold filigree astrolabe rings, eight-pointed golden stars, shimmering stardust motes, "
            "and crisp rim lighting. Keep colors bright, crisp, and densely detailed across the upper 72%, "
            "and naturally deepen the bottom 24% swirling starry abyss into rich dark indigo (#090c1c) so UI "
            "card text reads clearly below. Edge-to-edge full-bleed vertical 3:4 illustration, strictly NO "
            "written title text, NO English or Chinese letters, NO Roman numerals, NO thick outer border, NO white paper margins."
        ),
    },
]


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


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    V5_RAW.mkdir(parents=True, exist_ok=True)
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    results: list[dict] = []
    total_429 = 0
    total_failures = 0

    for idx, spec in enumerate(MANIFEST):
        card_id = spec["card_id"]
        out_path = V5_RAW / f"v5_raw_{card_id}.png"

        # Pre-flight verify refs exist
        contents = []
        ref_names = []
        for rp in spec["refs"]:
            if not rp.is_file():
                raise FileNotFoundError(f"Missing ref for {card_id}: {rp}")
            ref_names.append(rp.name)
            contents.append(types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp)))
        contents.append(spec["prompt"])

        if out_path.exists():
            print(f"[{idx + 1}/4] {card_id}: exists at {out_path}, skipping to preserve existing art.", flush=True)
            results.append({
                "card_id": card_id,
                "name": spec["name"],
                "tier": spec["tier"],
                "refs": ref_names,
                "status": "skipped_exists",
                "path": str(out_path),
                "bytes": out_path.stat().st_size,
                "attempts": 0,
                "retries_429": 0,
                "failed_attempts": 0,
                "errors": [],
            })
            continue

        retries_429 = 0
        failed_attempts = 0
        errors: list[str] = []
        rec: dict | None = None

        t0 = time.monotonic()
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(f"[{idx + 1}/4] {card_id} ({spec['tier']}) attempt {attempt}/{MAX_ATTEMPTS} refs={ref_names}...", flush=True)
            try:
                resp = client.models.generate_content(
                    model=MODEL_ID,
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
                out_path.write_bytes(img_bytes)
                usage = getattr(resp, "usage_metadata", None)
                elapsed = round(time.monotonic() - t0, 2)
                rec = {
                    "card_id": card_id,
                    "name": spec["name"],
                    "tier": spec["tier"],
                    "refs": ref_names,
                    "status": "generated",
                    "path": str(out_path),
                    "bytes": len(img_bytes),
                    "attempts": attempt,
                    "retries_429": retries_429,
                    "failed_attempts": failed_attempts,
                    "errors": errors,
                    "elapsed_s": elapsed,
                    "prompt_tokens": getattr(usage, "prompt_token_count", None) if usage else None,
                    "candidates_tokens": getattr(usage, "candidates_token_count", None) if usage else None,
                    "thoughts_tokens": getattr(usage, "thoughts_token_count", None) if usage else None,
                    "total_tokens": getattr(usage, "total_token_count", None) if usage else None,
                }
                print(f"  -> OK {card_id}: {len(img_bytes)} bytes, {elapsed}s, tokens={rec['prompt_tokens']}/{rec['candidates_tokens']}/{rec['thoughts_tokens']}", flush=True)
                break
            except Exception as exc:
                err_str = f"{type(exc).__name__}: {exc}"
                errors.append(err_str[:400])
                failed_attempts += 1
                total_failures += 1
                is_429 = ("429" in err_str) or ("RESOURCE_EXHAUSTED" in err_str)
                print(f"  -> ERR attempt {attempt} ({'429' if is_429 else 'other'}): {err_str[:220]}", flush=True)
                if is_429:
                    retries_429 += 1
                    total_429 += 1
                if attempt < MAX_ATTEMPTS:
                    wait_s = RETRY_WAIT_429_SEC if is_429 else RETRY_WAIT_OTHER_SEC
                    print(f"  -> Sleeping {wait_s}s before retry...", flush=True)
                    time.sleep(wait_s)

        if rec is None:
            elapsed = round(time.monotonic() - t0, 2)
            rec = {
                "card_id": card_id,
                "name": spec["name"],
                "tier": spec["tier"],
                "refs": ref_names,
                "status": "failed",
                "path": None,
                "bytes": 0,
                "attempts": MAX_ATTEMPTS,
                "retries_429": retries_429,
                "failed_attempts": failed_attempts,
                "errors": errors,
                "elapsed_s": elapsed,
            }
            print(f"  -> FAILED {card_id} after {MAX_ATTEMPTS} attempts.", flush=True)

        results.append(rec)
        if idx < len(MANIFEST) - 1:
            time.sleep(INTER_CARD_PAUSE_SEC)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "model_id": MODEL_ID,
        "concurrency": 1,
        "retry_wait_429_sec": RETRY_WAIT_429_SEC,
        "max_attempts": MAX_ATTEMPTS,
        "cards_requested": len(MANIFEST),
        "cards_succeeded": sum(1 for r in results if r["status"] == "generated"),
        "cards_failed": sum(1 for r in results if r["status"] == "failed"),
        "total_failed_attempts": total_failures,
        "total_429_events": total_429,
        "results": results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Report saved to {REPORT_PATH}", flush=True)
    print(f"[SUMMARY] succeeded={summary['cards_succeeded']}/{len(MANIFEST)}, failed_cards={summary['cards_failed']}, failed_attempts={total_failures}, total_429={total_429}", flush=True)
    return 1 if summary["cards_failed"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
