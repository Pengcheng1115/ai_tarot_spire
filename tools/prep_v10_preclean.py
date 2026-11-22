#!/usr/bin/env python3
"""
Step 1 helper for v10 text-removal redraws:
- --phase detect : (.venv python) Use gemini-3-flash-preview to locate all letters/text/tags bboxes [ymin, xmin, ymax, xmax] (0..1000) and log cost to v10_budget_ledger.json
- --phase paint  : (system python) Use PIL + numpy to cleanly erase/blur-fill detected text areas into 美术母版/美术收尾_v10/masters/preclean_<id>.png
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V10_DIR = ROOT / "美术母版" / "美术收尾_v10"
MASTERS_DIR = V10_DIR / "masters"
LEDGER_PATH = V10_DIR / "v10_budget_ledger.json"
BBOX_PATH = MASTERS_DIR / "preclean_bboxes.json"

SOURCES = {
    "glm_c08": ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_glm_c08.png",
    "kimi_c08": ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_kimi_c08.png",
    "kimi_c14": ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "assets_v5_43" / "v5_43_kimi_c14.png",
    "act2_elite_emperor": ROOT / "美术母版" / "敌人怪物立绘_v1" / "raw" / "act2_elite_emperor.png",
}

DETECT_HINTS = {
    "glm_c08": "Find EVERY occurrence of letters/text/Z badges: book cover 'Z' and 'GLM Model', hair bow 'Z', collar bow 'Z', sleeve 'Z', waist chain/badge 'Z', or any small lettering.",
    "kimi_c08": "Find EVERY occurrence of letters/K charms: waist chain three metal 'K' charms ('K K K'), collar bow center 'K', hair ribbon bow 'K', and any text.",
    "kimi_c14": "Find EVERY occurrence of letters/K charms: waist chain three metal 'K' charms ('K K K'), black rectangular 'K' tag hanging near waist/flute, collar bow center 'K', hair ribbon bow 'K', and any text.",
    "act2_elite_emperor": "Find EVERY occurrence of pseudo-English letters / rune lines on the square stone tablet held in his right hand AND any letters/runes on the axe blade.",
}


def run_detect() -> int:
    for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(_k, None)
    from google import genai  # type: ignore
    from google.genai import types  # type: ignore

    MASTERS_DIR.mkdir(parents=True, exist_ok=True)
    client = genai.Client(vertexai=True, project="gen-lang-client-0965932809", location="global")
    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8")) if LEDGER_PATH.is_file() else {
        "budget_cap_usd": 2.0,
        "precall_buffer_usd": 0.085,
        "total_gen_calls": 0,
        "total_qa_calls": 0,
        "total_429_events": 0,
        "total_retries_qa": 0,
        "total_gen_cost_usd": 0.0,
        "total_qa_cost_usd": 0.0,
        "spent_usd": 0.0,
        "remaining_budget_usd": 2.0,
    }

    results: dict = {}
    for iid, sp in SOURCES.items():
        prompt = (
            f"Locate EVERY text, letter, word, initial badge, or rune string in this image ({iid}).\n"
            f"Focus hint: {DETECT_HINTS[iid]}\n"
            "Do NOT include faces, eyes, or clean jewelry without letters.\n"
            "Return JSON ONLY with normalized coordinates 0..1000:\n"
            '{"boxes": [{"label": str, "box_2d": [ymin, xmin, ymax, xmax]}]}'
        )
        resp = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=[types.Part.from_bytes(data=sp.read_bytes(), mime_type="image/png"), prompt],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        usage = getattr(resp, "usage_metadata", None)
        p_tok = getattr(usage, "prompt_token_count", 0) or 0
        c_tok = getattr(usage, "candidates_token_count", 0) or 0
        t_tok = getattr(usage, "thoughts_token_count", 0) or 0
        cost = round((p_tok / 1_000_000) * 0.50 + ((c_tok + t_tok) / 1_000_000) * 3.00, 6)
        ledger["total_qa_calls"] = int(ledger.get("total_qa_calls", 0)) + 1
        ledger["total_qa_cost_usd"] = round(float(ledger.get("total_qa_cost_usd", 0.0)) + cost, 6)

        raw = (resp.text or "{}").strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
        start = raw.find("{")
        if start >= 0:
            parsed, _ = json.JSONDecoder().raw_decode(raw[start:])
        else:
            parsed = {"boxes": []}
        results[iid] = parsed.get("boxes", [])
        print(f"[DETECT] {iid:20s}: {len(results[iid])} boxes (cost=${cost:.5f}) -> {results[iid]}", flush=True)

    spent = round(float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"]), 6)
    ledger["spent_usd"] = spent
    ledger["remaining_budget_usd"] = round(max(0.0, 2.0 - spent), 6)
    ledger["updated_at"] = datetime.now(timezone.utc).isoformat()
    LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    BBOX_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[SAVED] {BBOX_PATH} | spent=${spent:.4f}", flush=True)
    return 0


def run_paint(pad_px: int = 6) -> int:
    import numpy as np  # type: ignore
    from PIL import Image, ImageFilter  # type: ignore

    bboxes = json.loads(BBOX_PATH.read_text(encoding="utf-8"))
    for iid, sp in SOURCES.items():
        im = Image.open(sp).convert("RGB")
        w, h = im.size
        arr = np.asarray(im, dtype=np.float32).copy()
        boxes = bboxes.get(iid, [])
        mask_total = np.zeros((h, w), dtype=bool)

        for item in boxes:
            b = item.get("box_2d")
            if not b or len(b) != 4:
                continue
            ymin, xmin, ymax, xmax = b
            y0 = max(0, int(round(ymin * h / 1000.0)) - pad_px)
            x0 = max(0, int(round(xmin * w / 1000.0)) - pad_px)
            y1 = min(h, int(round(ymax * h / 1000.0)) + pad_px)
            x1 = min(w, int(round(xmax * w / 1000.0)) + pad_px)
            if y1 <= y0 or x1 <= x0:
                continue
            mask_total[y0:y1, x0:x1] = True

            # Sample a 4px outer ring around this box for local median background color
            ry0, rx0 = max(0, y0 - 5), max(0, x0 - 5)
            ry1, rx1 = min(h, y1 + 5), min(w, x1 + 5)
            ring_mask = np.zeros((ry1 - ry0, rx1 - rx0), dtype=bool)
            ring_mask[:, :] = True
            ring_mask[(y0 - ry0):(y1 - ry0), (x0 - rx0):(x1 - rx0)] = False
            patch = arr[ry0:ry1, rx0:rx1]
            ring_pixels = patch[ring_mask]
            fill_col = np.median(ring_pixels, axis=0) if len(ring_pixels) > 0 else np.array([24.0, 26.0, 34.0])
            arr[y0:y1, x0:x1] = fill_col

        base_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        blurred = base_im.filter(ImageFilter.GaussianBlur(radius=3.5))
        blur_arr = np.asarray(blurred, dtype=np.float32)
        # Soft blend on masked pixels only
        soft_mask = Image.fromarray(mask_total.astype(np.uint8) * 255, mode="L").filter(ImageFilter.GaussianBlur(radius=2.0))
        alpha = (np.asarray(soft_mask, dtype=np.float32) / 255.0)[..., None]
        out_arr = arr * (1.0 - alpha) + blur_arr * alpha
        out_p = MASTERS_DIR / f"preclean_{iid}.png"
        Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), mode="RGB").save(out_p, format="PNG")
        print(f"[PAINT] {iid:20s} -> {out_p} ({len(boxes)} boxes masked)", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["detect", "paint"], required=True)
    parser.add_argument("--pad", type=int, default=6)
    args = parser.parse_args()
    if args.phase == "detect":
        return run_detect()
    return run_paint(pad_px=args.pad)


if __name__ == "__main__":
    raise SystemExit(main())
