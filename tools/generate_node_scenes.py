#!/usr/bin/env python3
"""
Item 6 Vertex AI 2K 16:9 Node Scene Generator (AI Tarot Spire).

Generates 6 full-screen 16:9 (>=1920x1080) Gothic woodcut scene backgrounds:
  - node_campfire (IX Hermit · 篝火)
  - node_sun (XIX Sun · 太阳宝箱)
  - node_temperance (XIV Temperance · 节制)
  - node_judgment (XX Judgment · 审判)
  - node_hanged (XII Hanged Man · 倒吊人)
  - node_altar (V Hierophant · 星坛)

Phases:
  --phase gen    : Sequential Vertex AI 2K generation + VLM QA (concurrency=1, $1.50 cap) in .venv python
  --phase post   : Resize/export 1920x1080 PNG masters + WebPs + build 2x3 overview sheet (system python)
  --phase deploy : Copy verified WebPs -> prototype/public/assets/arenas/node_*.webp
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
ARENAS_DIR = ROOT / "prototype" / "public" / "assets" / "arenas"
OUT_DIR = ROOT / "美术母版" / "节点场景_v11"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
MASTERS_DIR = OUT_DIR / "masters"
WEBP_DIR = OUT_DIR / "webp"

LEDGER_PATH = OUT_DIR / "node_scenes_budget_ledger.json"
REPORT_PATH = OUT_DIR / "node_scenes_report.json"
OVERVIEW_PATH = ROOT / "美术审查" / "构图修正_20261123" / "03_6张节点场景图总览.png"

REF_ACT1 = ARENAS_DIR / "act1_arena.webp"
REF_ACT2 = ARENAS_DIR / "act2_arena.webp"
REF_SHOP = ARENAS_DIR / "shop_bg.webp"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 1.50
PRECALL_BUFFER_USD = 0.13
BACKOFF_429_SCHEDULE = [30, 60, 90, 120, 120, 120]
RETRY_WAIT_OTHER_SEC = 8
MAX_QA_ATTEMPTS = 3
MAX_NON429_ERRORS = 3
INTER_CALL_PAUSE_SEC = 2.0

# 2K image output = 1680 image tokens * $60/1M = $0.1008 base
IMAGE_OUTPUT_COST_USD_2K = 0.1008
INPUT_TOKEN_RATE_PER_M = 0.50
THOUGHTS_TOKEN_RATE_PER_M = 3.00
OUTPUT_IMAGE_TOKEN_RATE_PER_M = 60.00
QA_INPUT_RATE_PER_M = 0.50
QA_OUTPUT_RATE_PER_M = 3.00

STYLE_LOCK = (
    "STYLE LOCK TO ATTACHED ARENA & SHOP REFERENCE IMAGES (16:9 FULL-BLEED GAME BACKGROUND):\n"
    "Dark gothic-tarot woodcut & pen-and-ink cel-painted illustration with crisp #090a10 black carved ink outlines, "
    "clean directional parallel ink hatching in shadows and stone recesses, flat 3-tone architectural shading, "
    "deep obsidian-emerald (#0c181a to #1b3133) environment palette with burnished tarnished forged-brass (#9a834c to #e2c074) details.\n"
    "STRICTLY NO photorealistic 3D blur, NO painterly oil smudge, NO Van Gogh swirl sky.\n"
    "COMPOSITION FOR TRANSLUCENT LOWER-CENTER UI PANEL (CRITICAL):\n"
    "- Place the primary landmark focal monument, lighting source, and iconic props clearly in the UPPER-CENTER (y: 12%-52%) and LEFT/RIGHT flanking architecture so they remain completely visible above and around a lower-center floating card/dialog.\n"
    "- Keep the LOWER-CENTER zone (x: 24%-76%, y: 52%-95%) calm, flat, dark, low-contrast stone floor, dais, or dark mirror water with NO busy bright clutter.\n"
    "STRICT HYGIENE RULES:\n"
    "- Pure atmospheric environment & sacred objects ONLY: ZERO living people, ZERO human figures, ZERO statues with hands/feet, ZERO multi-limb motifs.\n"
    "- STRICTLY ZERO text, ZERO letters, ZERO words, ZERO Roman numerals, ZERO UI borders or outer picture frames."
)

SCENE_SPECS: list[dict] = [
    {
        "id": "node_campfire",
        "title": "IX 隐士 · 篝火营地",
        "refs": [REF_ACT1, REF_ACT2, REF_SHOP],
        "require_warm_cold": True,
        "brief": (
            "Midnight Gothic stone ruin sanctuary & mossy cliffside archway in deep cold slate-teal night mist (#0b1a1f, #132c33), "
            "with a dramatic WARM AMBER-ORANGE BRASS HEARTH BONFIRE burning brightly in the mid-upper stone altar pit (y: 28%-50%) "
            "beneath a hanging carved forged-brass hexagonal Hermit lantern on an iron crook! "
            "Rich warm golden-amber and ember-orange firelight (#f59b42, #ffcf78) illuminates the stone hearth rims, drifting sparks, and inner arch ribs, "
            "creating a striking warm-vs-cold contrast against the cool deep indigo-emerald night ruins, weathered Gothic columns, and distant cold moonlit mist. "
            "The lower-center foreground (y: 54%-95%) is a quiet, flat, dark obsidian flagstone terrace inlaid with a subtle brass astrolabe ring."
        ),
        "scene_check": (
            "Dark gothic woodcut cliffside ruin with a brightly glowing warm amber-orange bonfire + hanging brass Hermit lantern in the upper-center/midground "
            "contrasting strongly against cool midnight teal-slate night ruins; clean flat dark stone floor in lower-center; zero people/hands/text."
        ),
    },
    {
        "id": "node_sun",
        "title": "XIX 太阳 · 黄金宝库",
        "refs": [REF_ACT1, REF_SHOP],
        "require_warm_cold": False,
        "brief": (
            "Grand Gothic Sun-Chamber vaulted sanctum. Dominating the upper-center vault (y: 6%-44%) is an ornate gilded brass and amber stained-glass "
            "radiant solar rose window casting crisp diagonal warm-gold sunbeams down onto an open forged-brass & obsidian treasure chest overflowing with faint golden stardust glow "
            "resting upon a raised stone pedestal in the mid-upper background (y: 34%-52%). "
            "Flanking left and right are carved obsidian-emerald Gothic pillars with brass astrolabe sun-rings and hanging censers. "
            "Keep the lower-center foreground (y: 54%-95%) a calm, flat, dark slate-stone temple floor in quiet shadow."
        ),
        "scene_check": (
            "Dark gothic woodcut vaulted chamber featuring a radiant brass solar rose window above casting golden beams onto an open ornate brass treasure coffer "
            "in the upper-center/midground, with carved pillars on flanks and quiet flat dark floor in lower-center; zero people/hands/text."
        ),
    },
    {
        "id": "node_temperance",
        "title": "XIV 节制 · 双杯炼金廊",
        "refs": [REF_ACT1, REF_SHOP],
        "require_warm_cold": False,
        "brief": (
            "Serene moonlit Gothic alchemy cloister & dark mirror reflection hall. "
            "At the upper-center stone shrine arch (y: 18%-50%), two ornate oversized forged-brass ritual chalices sit slightly staggered on carved stone brackets, "
            "connected by an unbroken luminous emerald-aqua and pale-gold liquid stream arcing gracefully from the upper chalice into the lower chalice! "
            "Flanking left and right are pointed Gothic colonnades, delicate brass balance scales, and hanging crystal astrolabe weights. "
            "The lower-center foreground (y: 53%-95%) is a calm, dark, still obsidian mirror-water basin bordered by flat dark stone ledges."
        ),
        "scene_check": (
            "Dark gothic woodcut alchemy cloister with two ornate brass chalices pouring a luminous cyan-emerald & pale-gold water arc in the upper-center arch, "
            "flanking Gothic arches/scales, and a quiet dark reflective water/stone surface in lower-center; zero people/hands/text."
        ),
    },
    {
        "id": "node_judgment",
        "title": "XX 审判 · 钟楼锻造圣殿",
        "refs": [REF_ACT1, REF_SHOP],
        "require_warm_cold": False,
        "brief": (
            "Soaring obsidian Gothic belfry & star-forging cathedral hall. "
            "Suspended in the upper-center vaulted choir (y: 8%-46%) are giant gilded forged-brass ceremonial resonance trumpets and plain smooth beveled concentric brass rings "
            "(STRICTLY smooth polished brass metal bands with ONLY round rivets — ZERO inscriptions, ZERO runes, ZERO tick marks, ZERO scribbles on the brass ring bands!) "
            "bathed in crisp pale-gold and icy-teal awakening shafts breaking through high lancet arches, shining down onto a distant brass-inlaid star anvil in the mid-upper sanctuary (y: 38%-52%). "
            "Left and right flanks feature heavy carved stone flying buttresses, plain smooth brass organ pipes, and etched star-forging tongs. "
            "The lower-center foreground (y: 54%-95%) is a wide, flat, unobstructed dark obsidian nave floor."
        ),
        "scene_check": (
            "Dark gothic woodcut soaring belfry hall with suspended ornate brass ceremonial trumpets, celestial rings, awakening light shafts, and a distant star anvil "
            "in upper-center, flanked by Gothic buttresses/pipes, and calm dark obsidian floor in lower-center; zero people/hands/text."
        ),
    },
    {
        "id": "node_hanged",
        "title": "XII 倒吊人 · 倒悬秘祭廊",
        "refs": [REF_ACT1, REF_SHOP],
        "require_warm_cold": False,
        "brief": (
            "Brooding subterranean Gothic sacrifice crypt & vaulted reflection gallery. "
            "Spanning the upper-center arch (y: 10%-48%) stands a monumental dark oak & forged-brass T-shaped gallows crossbeam adorned with intricate braided brass-wire knots, "
            "suspended inverted astrolabe pendulums, and a solitary inverted glowing haloed brass censer-lantern emitting eerie rose-crimson and warm-gold luminescence. "
            "Flanking left and right stand tall iron candelabra with wax candles, crimson velvet banners, and weathered Gothic ribs. "
            "The lower-center foreground (y: 54%-95%) is a quiet, dark, flat obsidian altar pavement with subtle shallow water reflections."
        ),
        "scene_check": (
            "Dark gothic woodcut subterranean crypt with a monumental oak-and-brass T-beam crosspiece in upper-center suspending braided ropes, inverted brass astrolabe pendulums, "
            "and a glowing rose-crimson/gold haloed lantern, flanked by tall candelabras, with quiet dark flat pavement in lower-center; zero people/hands/text."
        ),
    },
    {
        "id": "node_altar",
        "title": "V 教皇 · 星象大殿星坛",
        "refs": [REF_ACT1, REF_SHOP],
        "require_warm_cold": False,
        "brief": (
            "Majestic celestial cathedral Hierophant high altar hall. "
            "In the upper-center soaring choir (y: 6%-46%), deep sapphire-teal and gold stained-glass lancet windows frame massive floating concentric forged-brass armillary rings "
            "and a sacred crossed-keys brass emblem glowing gently with azure-cyan starlight above a tiered obsidian-and-brass high lectern. "
            "Flanking left and right are towering Gothic bookcases filled with ancient brass-clasped grimoires, tall pillar candles, and stone pillars. "
            "Keep the entire lower-center foreground (y: 48%-96%, x: 18%-82%) broad, flat, quiet dark obsidian sanctuary pavement so a wide 3-card altar panel fits effortlessly."
        ),
        "scene_check": (
            "Dark gothic woodcut cathedral altar hall with sapphire-gold stained glass, concentric brass armillary rings, crossed-keys emblem, and lectern in upper-center, "
            "flanked by tall grimoire bookshelves/pillars, leaving broad quiet dark stone pavement across the lower-center; zero people/hands/text."
        ),
    },
]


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
    c_tok = getattr(usage, "candidates_token_count", 0) or 0
    img_usd = max(IMAGE_OUTPUT_COST_USD_2K, (c_tok / 1_000_000) * OUTPUT_IMAGE_TOKEN_RATE_PER_M)
    return round(
        (p_tok / 1_000_000) * INPUT_TOKEN_RATE_PER_M
        + (t_tok / 1_000_000) * THOUGHTS_TOKEN_RATE_PER_M
        + img_usd,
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
                raise RuntimeError(f"{label}: >{len(BACKOFF_429_SCHEDULE)} consecutive 429 responses") from exc
            wait_s = BACKOFF_429_SCHEDULE[consec_429]
            consec_429 += 1
            print(f"  -> 429 #{consec_429} on {label}, sleeping {wait_s}s...", flush=True)
            time.sleep(wait_s)


def ensure_dirs() -> None:
    for d in (OUT_DIR, RAW_DIR, REJECTED_DIR, MASTERS_DIR, WEBP_DIR, OVERVIEW_PATH.parent):
        d.mkdir(parents=True, exist_ok=True)


def load_ledger() -> dict:
    if LEDGER_PATH.is_file():
        return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    return {
        "budget_cap_usd": BUDGET_CAP_USD,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "image_size": "2K",
        "aspect_ratio": "16:9",
        "total_gen_calls": 0,
        "total_qa_calls": 0,
        "total_429_events": 0,
        "total_gen_cost_usd": 0.0,
        "total_qa_cost_usd": 0.0,
        "spent_usd": 0.0,
    }


def save_ledger(ledger: dict) -> None:
    ledger["spent_usd"] = round(float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"]), 6)
    ledger["updated_at"] = datetime.now(timezone.utc).isoformat()
    LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def load_records() -> dict[str, dict]:
    if REPORT_PATH.is_file():
        try:
            data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
            return {r["id"]: r for r in data.get("items", []) if "id" in r}
        except Exception:
            pass
    return {}


def save_report(ledger: dict, records_by_id: dict[str, dict], stopped_reason: str = "") -> None:
    items = [records_by_id[s["id"]] for s in SCENE_SPECS if s["id"] in records_by_id]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "budget_cap_usd": BUDGET_CAP_USD,
        "spent_usd": round(float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"]), 6),
        "total_gen_cost_usd": round(float(ledger["total_gen_cost_usd"]), 6),
        "total_qa_cost_usd": round(float(ledger["total_qa_cost_usd"]), 6),
        "total_gen_calls": ledger["total_gen_calls"],
        "total_qa_calls": ledger["total_qa_calls"],
        "total_429_events": ledger["total_429_events"],
        "stopped_reason": stopped_reason,
        "items": items,
    }
    REPORT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_prompt(spec: dict, attempt_num: int, last_reason: str) -> str:
    extra = ""
    if attempt_num > 1 and last_reason:
        extra = (
            f"\nRETRY FIX MANDATE (Attempt {attempt_num}): Previous candidate failed QA due to: {last_reason}. "
            "Fix that issue strictly: ZERO letters/text/Roman numerals, ZERO people/hands/feet, crisp gothic woodcut lines matching the reference arenas, "
            "strong subject in upper-center, and calm unobstructed dark lower-center floor."
        )
    return f"{STYLE_LOCK}\n\nSCENE BRIEF ({spec['title']}):\n{spec['brief']}{extra}"


def run_qa(client, types_mod, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    warm_rule = (
        ' "has_warm_fire_vs_cold_contrast": bool,'
        if spec.get("require_warm_cold")
        else ""
    )
    warm_note = (
        " ALSO check has_warm_fire_vs_cold_contrast=true (strong warm amber/orange bonfire light contrasting clearly against cold midnight blue-teal ruins)."
        if spec.get("require_warm_cold")
        else ""
    )
    qa_prompt = (
        f"Strictly inspect this 16:9 full-screen game scene background for '{spec['id']}' ({spec['title']}).\n"
        f"Expected scene: {spec['scene_check']}\n"
        "Inspect every surface, arch, stained glass, candle, stone carving, and scroll carefully.\n"
        "Return JSON ONLY with exact keys:\n"
        '{"has_text_or_letters": bool, "has_people_or_extra_limbs": bool, "has_clear_subject_and_mood": bool, '
        '"center_lower_panel_space_clean": bool, "style_matches_gothic_woodcut": bool,'
        f"{warm_rule} "
        '"passed": bool, "reason": str}\n'
        "Rules: passed=true ONLY if:\n"
        "- has_text_or_letters=false (REJECT if ANY letter, word, signature, or Roman numeral appears anywhere!)\n"
        "- has_people_or_extra_limbs=false (REJECT if ANY people, extra arms/hands/legs/feet, or mutated anatomy appear!)\n"
        "- has_clear_subject_and_mood=true (clear focal architectural/symbolic subject in upper-center with distinct atmosphere)\n"
        "- center_lower_panel_space_clean=true (lower-center x:24%-76% y:52%-94% is calm/dark/flat enough for a translucent UI panel)\n"
        "- style_matches_gothic_woodcut=true (dark gothic woodcut ink outlines + hatching matching our obsidian-emerald + forged-brass arenas, NOT photorealistic 3D or blurred oil paint)"
        f"{warm_note}"
    )
    parts = [types_mod.Part.from_bytes(data=img_bytes, mime_type="image/png"), qa_prompt]
    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=parts,
            config=types_mod.GenerateContentConfig(response_mime_type="application/json"),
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
        parsed = {"passed": False, "reason": f"Invalid QA JSON: {raw_txt[:160]}"}

    strict = (
        bool(parsed.get("passed"))
        and (not bool(parsed.get("has_text_or_letters")))
        and (not bool(parsed.get("has_people_or_extra_limbs")))
        and bool(parsed.get("has_clear_subject_and_mood"))
        and bool(parsed.get("center_lower_panel_space_clean"))
        and bool(parsed.get("style_matches_gothic_woodcut"))
        and (not spec.get("require_warm_cold") or bool(parsed.get("has_warm_fire_vs_cold_contrast")))
    )
    parsed["passed"] = strict
    return parsed, qa_usage


def run_gen(args) -> int:
    for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(_k, None)

    from google import genai  # type: ignore
    from google.genai import types  # type: ignore

    ensure_dirs()
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None
    target_specs = [s for s in SCENE_SPECS if (sel_ids is None or s["id"] in sel_ids)]

    ledger = load_ledger()
    records_by_id = load_records()
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    print(
        f"=== Item 6 Node Scenes (2K 16:9) | concurrency=1 | targets={len(target_specs)} | "
        f"spent=${ledger['spent_usd']:.4f} / ${BUDGET_CAP_USD:.2f} ===",
        flush=True,
    )

    stopped_reason = ""
    for idx, spec in enumerate(target_specs):
        sid = spec["id"]
        out_path = RAW_DIR / f"{sid}.png"
        prev_rec = records_by_id.get(sid)

        if not args.force and out_path.is_file() and out_path.stat().st_size > 50_000:
            print(f"[{idx+1}/{len(target_specs)}] SKIP existing {out_path.name}", flush=True)
            continue

        if args.force and out_path.is_file():
            ts = int(time.time())
            shutil.move(str(out_path), str(REJECTED_DIR / f"{sid}_prev_{ts}.png"))

        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        item_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        item_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        final_rec: dict | None = None
        last_reason = ""
        budget_stopped = False

        def on_429_event(exc: Exception) -> None:
            nonlocal retries_429
            retries_429 += 1
            ledger["total_429_events"] = int(ledger.get("total_429_events", 0)) + 1
            errors.append(f"429: {str(exc)[:180]}")

        qa_attempt = 0
        while qa_attempt < MAX_QA_ATTEMPTS:
            spent = float(ledger["total_gen_cost_usd"]) + float(ledger["total_qa_cost_usd"])
            if spent + PRECALL_BUFFER_USD > BUDGET_CAP_USD:
                stopped_reason = f"BUDGET STOP before {sid}: spent=${spent:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}"
                print(f"[{stopped_reason}]", flush=True)
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt = build_prompt(spec, attempt_num, last_reason)
            loaded_refs = [(rp.name, rp.read_bytes(), mime_for(rp)) for rp in spec["refs"] if rp.is_file()]
            print(
                f"[{idx+1}/{len(target_specs)}] {sid} attempt {attempt_num}/{MAX_QA_ATTEMPTS} "
                f"refs={[n for n, _, _ in loaded_refs]} spent=${spent:.4f}",
                flush=True,
            )

            try:
                parts = [types.Part.from_bytes(data=b, mime_type=m) for _, b, m in loaded_refs] + [prompt_txt]

                def do_gen():
                    ledger["total_gen_calls"] = int(ledger.get("total_gen_calls", 0)) + 1
                    return client.models.generate_content(
                        model=GEN_MODEL,
                        contents=parts,
                        config=types.GenerateContentConfig(
                            response_modalities=["IMAGE"],
                            image_config=types.ImageConfig(
                                aspect_ratio="16:9",
                                image_size="2K",
                                output_mime_type="image/png",
                            ),
                        ),
                    )

                resp = call_with_429_backoff(do_gen, label=f"{sid} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage_meta = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage_meta)
                item_gen_cost += att_gen_cost
                ledger["total_gen_cost_usd"] = float(ledger["total_gen_cost_usd"]) + att_gen_cost

                qa_attempt += 1
                ledger["total_qa_calls"] = int(ledger.get("total_qa_calls", 0)) + 1
                qa, qa_usage = run_qa(client, types, img_bytes, spec, on_429=on_429_event)
                item_qa_cost += qa_usage["cost_usd"]
                ledger["total_qa_cost_usd"] = float(ledger["total_qa_cost_usd"]) + qa_usage["cost_usd"]
                save_ledger(ledger)

                passed = bool(qa.get("passed"))
                last_reason = str(qa.get("reason", ""))[:180]
                attempt_logs.append({
                    "attempt": qa_attempt,
                    "bytes": len(img_bytes),
                    "gen_cost_usd": att_gen_cost,
                    "qa_usage": qa_usage,
                    "qa": qa,
                })
                print(
                    f"  -> Gen OK ({len(img_bytes)//1024}KB, ${att_gen_cost:.4f}, total=${ledger['spent_usd']:.4f}) "
                    f"QA pass={passed}: {last_reason}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "id": sid,
                        "title": spec["title"],
                        "status": "generated",
                        "raw_path": str(out_path),
                        "attempts": qa_attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "non429_errors": non429_errors,
                        "gen_cost_usd": round(item_gen_cost, 6),
                        "qa_cost_usd": round(item_qa_cost, 6),
                        "total_cost_usd": round(item_gen_cost + item_qa_cost, 6),
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break

                rejected_attempts += 1
                rej_path = REJECTED_DIR / f"{sid}_rej_attempt{qa_attempt}.png"
                rej_path.write_bytes(img_bytes)

            except Exception as exc:
                non429_errors += 1
                errors.append(f"err: {type(exc).__name__}: {str(exc)[:220]}")
                print(f"  -> Error #{non429_errors}: {errors[-1]}", flush=True)
                save_ledger(ledger)
                if non429_errors >= MAX_NON429_ERRORS:
                    break
                time.sleep(RETRY_WAIT_OTHER_SEC)

        if final_rec is None:
            final_rec = {
                "id": sid,
                "title": spec["title"],
                "status": "budget_stopped" if budget_stopped else "failed",
                "attempts": qa_attempt,
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "non429_errors": non429_errors,
                "gen_cost_usd": round(item_gen_cost, 6),
                "qa_cost_usd": round(item_qa_cost, 6),
                "total_cost_usd": round(item_gen_cost + item_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }
        records_by_id[sid] = final_rec
        save_ledger(ledger)
        save_report(ledger, records_by_id, stopped_reason=stopped_reason)

        if budget_stopped:
            return 2
        if idx + 1 < len(target_specs):
            time.sleep(INTER_CALL_PAUSE_SEC)

    print(
        f"=== GEN DONE | spent=${ledger['spent_usd']:.4f} / ${BUDGET_CAP_USD:.2f} | "
        f"gen_calls={ledger['total_gen_calls']} | qa_calls={ledger['total_qa_calls']} | 429s={ledger['total_429_events']} ===",
        flush=True,
    )
    return 0


def load_font(size: int):
    from PIL import ImageFont
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def run_post() -> int:
    from PIL import Image, ImageDraw
    ensure_dirs()
    tiles: list[tuple[dict, Image.Image]] = []
    for spec in SCENE_SPECS:
        sid = spec["id"]
        raw = RAW_DIR / f"{sid}.png"
        if not raw.is_file():
            raise FileNotFoundError(f"Missing raw image: {raw}")
        im = Image.open(raw).convert("RGB")
        rw, rh = im.size
        assert rw >= 1920 and rh >= 1080, f"{sid} raw resolution {rw}x{rh} < 1920x1080!"
        # Fit exact 16:9 1920x1080 (raw from 2K 16:9 is 2752x1536 -> exact 1.791 vs 1.777, tiny center crop or lanczos)
        target_ratio = 1920 / 1080
        cur_ratio = rw / rh
        if abs(cur_ratio - target_ratio) > 0.005:
            if cur_ratio > target_ratio:
                new_w = int(round(rh * target_ratio))
                left = (rw - new_w) // 2
                im = im.crop((left, 0, left + new_w, rh))
            else:
                new_h = int(round(rw / target_ratio))
                top = (rh - new_h) // 2
                im = im.crop((0, top, rw, top + new_h))
        master = im.resize((1920, 1080), Image.Resampling.LANCZOS)
        m_path = MASTERS_DIR / f"{sid}_1920x1080.png"
        w_path = WEBP_DIR / f"{sid}.webp"
        master.save(m_path, format="PNG")
        master.save(w_path, format="WEBP", quality=86, method=6)
        print(f"[POST] {sid:16} raw={rw}x{rh} -> master=1920x1080 PNG + WebP ({w_path.stat().st_size//1024}KB)")
        tiles.append((spec, master))

    # Compose 03_6张节点场景图总览.png (3 cols x 2 rows)
    cols = 3
    tw, th = 640, 360
    lbl_h = 30
    pad_x, top_y, gap_x, gap_y = 28, 76, 18, 22
    cw = pad_x * 2 + cols * tw + (cols - 1) * gap_x
    ch = top_y + 2 * (lbl_h + th + gap_y) + 12
    canvas = Image.new("RGB", (cw, ch), (10, 14, 14))
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(26)
    f_s = load_font(15)
    f_l = load_font(16)
    draw.text((pad_x, 14), "《AI 塔罗尖塔》第 6 项 · 6 张节点全屏场景图总览（原生 2K 16:9 生成 · 1920×1080 实机规格）", fill=(242, 213, 144), font=f_t)
    draw.text((pad_x, 46), "暗黑木刻 + 哥特建筑 + 暗墨幽翠与黄铜主调 | 上方清朗主体，中下留出半透明面板空间 | 无文字、无人形畸变", fill=(176, 188, 184), font=f_s)

    for idx, (spec, im) in enumerate(tiles):
        c, r = idx % cols, idx // cols
        px = pad_x + c * (tw + gap_x)
        py = top_y + r * (lbl_h + th + gap_y)
        draw.text((px + 2, py + 3), f"{spec['title']} ({spec['id']}.webp · 1920×1080)", fill=(224, 232, 226), font=f_l)
        thumb = im.resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(thumb, (px, py + lbl_h))
        draw.rectangle([px, py + lbl_h, px + tw - 1, py + lbl_h + th - 1], outline=(108, 96, 68), width=1)

    canvas.save(OVERVIEW_PATH, format="PNG")
    print(f"[OVERVIEW] Saved {OVERVIEW_PATH}")
    return 0


def run_deploy() -> int:
    ARENAS_DIR.mkdir(parents=True, exist_ok=True)
    for spec in SCENE_SPECS:
        sid = spec["id"]
        src = WEBP_DIR / f"{sid}.webp"
        dst = ARENAS_DIR / f"{sid}.webp"
        shutil.copy2(src, dst)
        print(f"[DEPLOY] {src.name} -> {dst} ({dst.stat().st_size//1024}KB)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["gen", "post", "deploy"], required=True)
    parser.add_argument("--ids", default="", help="Optional comma-separated IDs")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.phase == "gen":
        return run_gen(args)
    if args.phase == "post":
        return run_post()
    return run_deploy()


if __name__ == "__main__":
    raise SystemExit(main())
