#!/usr/bin/env python3
"""
Batch/pilot image generator via Google Cloud Vertex AI (gemini-nano-banana-2.1).
Uses pure stdlib + google.genai so it runs directly inside gemini_surf_buddy\.venv.
Outputs 896x1200 (1K 3:4) raw PNGs to 美术母版/卡牌风格方案_v4/raw/raw_<card_id>.png.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Prevent API-key env vars from colliding with gcloud ADC on Vertex AI
for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(_k, None)

from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V4_RAW = ROOT / "美术母版" / "卡牌风格方案_v4" / "raw"
STYLE_ANCHOR = ROOT / "美术母版" / "卡牌风格方案_v4" / "style_anchor_woodcut_master.jpg"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
MODEL_ID = "gemini-nano-banana-2.1"

STYLE_PREFIX = (
    "Strictly match the exact bold black-ink woodcut print texture, Persona 5 Royal "
    "meets 1909 Rider-Waite-Smith three-tone cel shading, heavy carved ink outlines, "
    "subtle aged gold line accents, and deep obsidian void (#090a10) background of the "
    "first attached style anchor image: "
)

PILOT_MANIFEST: dict[str, dict] = {
    "sword_10": {
        "name": "宝剑十·终裁",
        "kind": "public_decount",
        "refs": [STYLE_ANCHOR],
        "prompt": (
            STYLE_PREFIX
            + "Slay-the-Spire style dramatic single-focus weapon scene showing ONE colossal "
            "bronze-and-obsidian execution greatsword plunging vertically downward to cleave "
            "a rune-carved dark slate decree tablet into halves beneath a dark eclipsed moon, "
            "glowing antique gold fracture cracks and ink-etched stone shards flying outward, "
            "strictly ONE greatsword only (never multiple swords, no sword array), clean black "
            "negative space in the bottom 22%, vertical 3:4 composition, strictly NO text, "
            "NO letters, NO Roman numerals, NO card frame or border, strictly NO human figure or face."
        ),
    },
    "chatgpt_c01": {
        "name": "燃星法印",
        "kind": "ai_totem_skill",
        "refs": [STYLE_ANCHOR],
        "prompt": (
            STYLE_PREFIX
            + "Macro ancient alchemy woodcut close-up featuring an ornate brass-and-ebony magic wand "
            "engraved with tiny '>' command glyphs piercing and igniting a hovering hexagonal "
            "six-petal interwoven knot medallion forged in antique solar gold (subtle OpenAI knot "
            "alchemy emblem), accompanied beside it by ONE small rounded sky-blue cloud spirit "
            "with two simple white oval eyes billowing into ink-hatched starlight wisps and fiery "
            "amber sparks on #090a10 obsidian void, clean black negative space in the bottom 22%, "
            "vertical 3:4 composition, strictly antique woodcut alchemy aesthetic (NO modern screens, "
            "NO UI windows, NO cyberpunk neon), strictly NO text or words, NO border, strictly NO human face or figure."
        ),
    },
    "kimi_c01": {
        "name": "月影涟漪",
        "kind": "ai_totem_skill",
        "refs": [STYLE_ANCHOR],
        "prompt": (
            STYLE_PREFIX
            + "Macro ancient alchemy woodcut close-up of a matte black obsidian triangular prism "
            "inlaid with a slender silver crescent moon, refracting ONE slender restrained antique "
            "muted prism light beam across dark cross-hatched midnight ocean ripples, alongside an "
            "ornate silver transverse flute etched with black-and-white piano-key frets, delicate "
            "musical staff engraving, and a tiny hanging brass medallion shaped like a stylized "
            "emblem 'K' on #090a10 obsidian void, clean black negative space in the bottom 22%, "
            "vertical 3:4 composition, strictly antique woodcut print aesthetic (NO harsh neon glow, "
            "NO modern screens), strictly NO border, strictly NO human face or figure."
        ),
    },
    "chatgpt_c08": {
        "name": "万象真言",
        "kind": "ai_rare_character",
        "refs": [STYLE_ANCHOR, REF_LITE / "ref_gpt.jpg"],
        "prompt": (
            "Use the first attached 2x2 collage ONLY as the strict rendering style anchor "
            "(Persona 5 Royal x 1909 Rider-Waite-Smith bold black-ink three-tone woodcut print, "
            "heavy carved ink outlines, antique warm solar gold filigree, deep #090a10 obsidian background). "
            "Faithfully depict the character design from the second attached character sheet: "
            "the white-haired magician anime heroine with curved white dragon horns, luminous starry "
            "white dragon wings, ornate white-and-gold magician attire, accompanied by her small rounded "
            "sky-blue cloud familiar with two simple white oval eyes floating near her shoulder. "
            "Upper-body dynamic Tarot Magician action pose cradling a palm-sized glowing solar-gold "
            "hexagonal six-petal interwoven alchemy astrolabe radiating fiery amber sparks and "
            "rune-etched golden ribbons, clean black negative space in the bottom 22%, vertical 3:4 "
            "composition, strictly transform flat anime shading into bold woodcut ink hatching, "
            "NO white background, NO text or letters, NO border."
        ),
    },
}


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


_THREAD_LOCAL = threading.local()
_REF_CACHE_LOCK = threading.Lock()
_REF_PARTS_CACHE: dict[str, tuple[bytes, str]] = {}


def get_thread_client() -> genai.Client:
    cli = getattr(_THREAD_LOCAL, "client", None)
    if cli is None:
        cli = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)
        _THREAD_LOCAL.client = cli
    return cli


def load_ref_bytes(ref_path: str | Path) -> tuple[bytes, str]:
    key = str(Path(ref_path))
    with _REF_CACHE_LOCK:
        if key in _REF_PARTS_CACHE:
            return _REF_PARTS_CACHE[key]
    rp = Path(ref_path)
    if not rp.is_file():
        raise FileNotFoundError(f"Missing reference image: {rp}")
    val = (rp.read_bytes(), mime_for(rp))
    with _REF_CACHE_LOCK:
        _REF_PARTS_CACHE[key] = val
    return val


def is_hard_block_error(msg: str) -> bool:
    low = msg.lower()
    return any(tok in low for tok in ("403", "permission_denied", "sorry", "automated queries", "spending cap", "billing"))


def generate_one(
    card_id: str,
    spec: dict,
    force: bool = False,
    abort_event: threading.Event | None = None,
) -> dict:
    V4_RAW.mkdir(parents=True, exist_ok=True)
    out_path = V4_RAW / f"raw_{card_id}.png"
    if out_path.exists() and not force:
        return {"card_id": card_id, "name": spec.get("name", ""), "status": "skipped_exists", "path": str(out_path), "bytes": out_path.stat().st_size}

    if abort_event and abort_event.is_set():
        return {"card_id": card_id, "name": spec.get("name", ""), "status": "aborted_prior_hard_block"}

    contents = []
    for ref_path in spec["refs"]:
        data, mt = load_ref_bytes(ref_path)
        contents.append(types.Part.from_bytes(data=data, mime_type=mt))
    contents.append(spec["prompt"])

    backoff = (6, 18, 40)
    last_err = ""
    client = get_thread_client()
    for attempt in range(len(backoff) + 1):
        if abort_event and abort_event.is_set():
            return {"card_id": card_id, "name": spec.get("name", ""), "status": "aborted_prior_hard_block"}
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
            return {
                "card_id": card_id,
                "name": spec.get("name", ""),
                "status": "generated",
                "path": str(out_path),
                "bytes": len(img_bytes),
                "attempts": attempt + 1,
                "prompt_tokens": getattr(usage, "prompt_token_count", None) if usage else None,
                "candidates_tokens": getattr(usage, "candidates_token_count", None) if usage else None,
                "thoughts_tokens": getattr(usage, "thoughts_token_count", None) if usage else None,
                "total_tokens": getattr(usage, "total_token_count", None) if usage else None,
            }
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {exc}"
            if is_hard_block_error(last_err):
                return {"card_id": card_id, "name": spec.get("name", ""), "status": "hard_blocked", "error": last_err[:400]}
            if attempt < len(backoff):
                time.sleep(backoff[attempt])

    return {"card_id": card_id, "name": spec.get("name", ""), "status": "failed", "error": last_err[:400]}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Generate Tarot Spire card art via Vertex AI Gemini Nano Banana 2.1")
    parser.add_argument("--manifest", type=Path, default=None, help="Optional JSON manifest path")
    parser.add_argument("--cards", nargs="+", default=None, help="Specific card IDs to generate")
    parser.add_argument("--all", action="store_true", help="Generate all cards in manifest")
    parser.add_argument("--force", action="store_true", help="Overwrite existing raw PNGs")
    parser.add_argument("--workers", type=int, default=3, help="Concurrent worker threads (default 3)")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else PILOT_MANIFEST
    target_ids = list(manifest.keys()) if args.all else (args.cards or list(PILOT_MANIFEST.keys()))

    missing = [c for c in target_ids if c not in manifest]
    if missing:
        print(f"Unknown card IDs: {missing}", file=sys.stderr)
        return 2

    V4_RAW.mkdir(parents=True, exist_ok=True)
    log_path = V4_RAW / "generation_log.jsonl"
    io_lock = threading.Lock()
    abort_event = threading.Event()
    state = {"consec_hard": 0, "done": 0, "gen": 0, "skip": 0, "fail": 0}
    total = len(target_ids)

    def worker(idx: int, cid: str) -> dict:
        if idx > 0 and idx < args.workers:
            time.sleep(idx * 1.0)
        res = generate_one(cid, manifest[cid], force=args.force, abort_event=abort_event)
        with io_lock:
            state["done"] += 1
            st = res["status"]
            if st == "generated":
                state["gen"] += 1
                state["consec_hard"] = 0
            elif st == "skipped_exists":
                state["skip"] += 1
            else:
                state["fail"] += 1
                if st == "hard_blocked":
                    state["consec_hard"] += 1
                    if state["consec_hard"] >= 3:
                        abort_event.set()
            with log_path.open("a", encoding="utf-8") as fp:
                fp.write(json.dumps(res, ensure_ascii=False) + "\n")
            print(f"[{state['done']}/{total}] {cid}: {st} " + json.dumps(res, ensure_ascii=False), flush=True)
        return res

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [pool.submit(worker, i, cid) for i, cid in enumerate(target_ids)]
        for f in as_completed(futures):
            f.result()

    print(f"[SUMMARY] total={total}, generated={state['gen']}, skipped={state['skip']}, failed={state['fail']}, aborted={abort_event.is_set()}", flush=True)
    return 1 if state["fail"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
