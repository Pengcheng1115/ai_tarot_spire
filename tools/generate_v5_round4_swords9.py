#!/usr/bin/env python3
"""
v5.4 Remaining 9 Swords Generator via Vertex AI (gemini-nano-banana-2.1).
Does NOT touch Cups/Wands/Coins or other pools, NEVER overwrites existing files.
Aligns strictly to heavy-ink 3-tone woodcut style of v5_raw_sword_03 & v5_raw_sword_06:
  - Dual style anchors: [v5_raw_sword_03.png, v5_raw_sword_06.png] passed to EVERY card
  - Strict grounding (0-3 objects integrated into scene, NO floating/arrayed blades, NO Van Gogh swirls/oil paint)
  - Auto vision gate (gemini-3-flash-preview): checks exposed count, floating/array, scene, bold woodcut unity, no swirl/blood
  - concurrency = 1, 429 wait = 30s, max attempts = 3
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
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
REPORT_PATH = V5_DIR / "v5_round4_generation_report.json"

ANCHOR_SW03 = V5_RAW / "v5_raw_sword_03.png"
ANCHOR_SW06 = V5_RAW / "v5_raw_sword_06.png"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

MAX_ATTEMPTS = 3
RETRY_WAIT_429_SEC = 30
RETRY_WAIT_OTHER_SEC = 8
INTER_CARD_PAUSE_SEC = 2.0

STYLE_MANDATE = (
    "STRICT STYLE LOCK: Use the FIRST TWO attached finished cards (the crossed-sword crimson heart and the ferryboat woodcut) "
    "as the exact rendering style anchors — heavy bold carved black-ink outlines, flat crisp Persona 5 Royal x 1909 tarot "
    "three-tone graphic cel shading, deep #090a10 obsidian dark tones, muted aged solar-gold and slate-cyan highlights, "
    "and straight parallel carved ink hatching lines. "
    "STRICTLY FORBIDDEN STYLE ELEMENTS: NO soft oil-painting gradients, NO bright washed-out watercolor walls, "
    "NO Van Gogh swirling spiral cloud brushstrokes, NO pastel glowy digital airbrushing. "
    "Keep the bottom 22% fading cleanly into deep #090a10 obsidian negative space. "
    "Full-bleed 3:4 vertical woodcut card artwork, strictly NO border, NO Roman numerals, NO text or letters."
)

JOBS: list[dict] = [
    {
        "card_id": "sword_01",
        "name": "宝剑王牌·破晓初锋",
        "rws_ref": RWS_RAW / "Swords01.png",
        "min_phys": 1,
        "max_phys": 1,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "One solitary hand emerging from dark woodcut clouds gripping one upright regal sword bearing a crown near the tip.",
        "prompt": (
            "Use the THIRD attached 1909 Rider-Waite Ace of Swords strictly as loose pose inspiration (NOT its bright white sky): "
            "ONE gauntleted/bare stern hand thrusting out of sharp angular dark woodcut storm clouds, firmly gripping ONE solemn, "
            "ornate double-edged sovereign sword pointing vertically upward, wearing an antique solar-gold crown encircling its upper tip "
            "(this is the ONLY Sword card with the crowned weapon as central monument). Background dark obsidian dusk with distant jagged mountain silhouettes and straight ink wind lines."
        ),
    },
    {
        "card_id": "sword_02",
        "name": "宝剑二·双刃守势",
        "rws_ref": RWS_RAW / "Swords02.png",
        "min_phys": 2,
        "max_phys": 2,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "Blindfolded figure seated beside calm night water crossing both arms to hug two plain swords firmly against shoulders.",
        "prompt": (
            "Use the THIRD attached 1909 Rider-Waite Two of Swords strictly for character posture and mood: "
            "solitary blindfolded woman seated tense on a low dark stone bench beside calm ink-hatched midnight coastal waters under a slender crescent moon. "
            "Her arms are crossed firmly over her chest hugging TWO plain stark iron blades resting tightly in her gripped hands across her shoulders "
            "(simple cold steel short-to-medium blades — never identical flashy gold swords, never floating, held strictly inside her hands). Focus on her stoic blindfolded tension."
        ),
    },
    {
        "card_id": "sword_05",
        "name": "宝剑五·夺胜",
        "rws_ref": None,
        "min_phys": 1,
        "max_phys": 2,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "Smirking victor picking up a notched sword from dark cracked earth while two defeated figures walk away heads bowed behind; <= 2 physical swords total (none floating/aligned).",
        "prompt": (
            "Text-staged heavy-ink woodcut narrative (NO swirling clouds): Foreground-left, a smug cold-eyed victor in dark tattered cloak smirks slyly "
            "while stooping slightly to clutch ONE notched, battle-worn iron blade propped against his shoulder/hand, with AT MOST ONE other dull scarred sword lying flat abandoned on the dark cracked soil nearby "
            "(maximum 2 physical weapons TOTAL — never 3, 4, or 5 blades, zero floating weapons). In the gloomy flat-hatched background right, two defeated figures walk slowly away with bowed backs and slumped shoulders beside still dark water."
        ),
    },
    {
        "card_id": "sword_07",
        "name": "宝剑七·隐锋",
        "rws_ref": None,
        "min_phys": 0,
        "max_phys": 0,
        "require_bundle": True,
        "forbid_blood": False,
        "scene_check": "Hooded sneaky thief creeping away from night camp tents carrying ONE tied burlap cloth-wrapped bundle (0 bare naked blades sticking out).",
        "prompt": (
            "Text-staged stealthy dark woodcut scene: Nocturnal war camp in shadow; in foreground-right, a sly hunched hooded thief tiptoes furtively left along dark ground while looking stealthily back over their shoulder toward distant peaked pavilion tents with straight guy-ropes. "
            "Cradled tightly in BOTH arms against their chest is ONE lumpy coarse brown-grey burlap cloth-wrapped bundle bound shut with hemp twine — "
            "stolen weapons wrapped completely inside opaque cloth so the viewer CANNOT count any blades (strictly 0 bare metal swords, 0 hilts poking out, 0 swords planted behind on ground)."
        ),
    },
    {
        "card_id": "sword_10",
        "name": "宝剑十·终裁",
        "rws_ref": None,
        "min_phys": 1,
        "max_phys": 1,
        "require_bundle": False,
        "forbid_blood": True,
        "scene_check": "Exhausted cloaked figure collapsed on dark ground before pale horizon dawn with ONLY ONE broken sword planted obliquely in earth beside them; ZERO blood/gore and NO blades pierced into body.",
        "prompt": (
            "Text-staged solemn woodcut dawn ending scene (STRICTLY NO BLOOD, NO GORE, NO WEAPONS STUCK IN BODY): "
            "On dark flat cracked earth beside still black water, a solitary cloaked traveler lies collapsed face-down in utter exhaustion and stillness. "
            "Across the distant flat horizon beneath heavy ink-black storm clouds, a clean narrow band of pale muted gold dawn light breaks peacefully. "
            "Planted crookedly into the dark soil right beside the resting figure is ONLY ONE weathered, snapped rusted broken sword hilt-and-half-blade "
            "(strictly 1 broken weapon in the dirt only — zero intact array, zero floating swords, zero bloodstains or violence)."
        ),
    },
    {
        "card_id": "sword_page",
        "name": "宝剑侍从·风讯追击",
        "rws_ref": RWS_RAW / "Swords11.png",
        "min_phys": 1,
        "max_phys": 1,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "Alert youth on a windy rocky hillside holding ONE nimble sword with both hands while glancing sharply over their shoulder; straight wind lines (NO swirling sky).",
        "prompt": (
            "Use the THIRD attached 1909 Page of Swords strictly for agile watchful pose: "
            "slender cloaked youth standing poised on dark windswept craggy rocks with grass whipping hard under sharp straight parallel wind-hatching lines (NO spiral swirls in the sky!). "
            "They grip ONE slender agile short-sword aloft diagonally in both hands while twisting their head sharply back over their shoulder in alert vigilance."
        ),
    },
    {
        "card_id": "sword_knight",
        "name": "宝剑骑士·疾驰审断",
        "rws_ref": RWS_RAW / "Swords12.png",
        "min_phys": 1,
        "max_phys": 1,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "Armored knight charging forward on a galloping warhorse pointing ONE heavy war-sword ahead; straight dynamic engraving lines (NO swirling clouds).",
        "prompt": (
            "Use the THIRD attached 1909 Knight of Swords strictly for galloping forward charge pose: "
            "plated steel knight leaning low atop a muscular dark warhorse mid-gallop over obsidian meadow turf, thrusting ONE rugged cavalry broadsword straight forward ahead of him. "
            "Render rushing wind via crisp straight diagonal ink-carved speed hatches across dark night clouds — strictly NO spiral swirling brushstrokes!"
        ),
    },
    {
        "card_id": "sword_queen",
        "name": "宝剑王后·空明之锋",
        "rws_ref": RWS_RAW / "Swords13.png",
        "min_phys": 1,
        "max_phys": 1,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "Composed stone-throne Queen sitting in cloud-decked dusk holding ONE slender ceremonial sword upright in one hand and gesturing forward with the other.",
        "prompt": (
            "Use the THIRD attached 1909 Queen of Swords strictly for regal side-three-quarter enthroned silhouette: "
            "sharp-eyed solemn Queen in dark indigo-slate mantle seated erect on a carved dark stone cloud throne, "
            "holding ONE slender silver-grey ceremonial sword vertically upright in her right hand while extending her left hand forward calmly in judgement. Clean geometric dark woodcut cloud ledges, zero swirling strokes."
        ),
    },
    {
        "card_id": "sword_king",
        "name": "宝剑国王·万钧法度",
        "rws_ref": RWS_RAW / "Swords14.png",
        "min_phys": 1,
        "max_phys": 1,
        "require_bundle": False,
        "forbid_blood": False,
        "scene_check": "Authoritative King seated frontally on stone throne holding ONE austere sovereign sword upright before chest/body.",
        "prompt": (
            "Use the THIRD attached 1909 King of Swords strictly for imposing square frontal enthroned silhouette: "
            "stern crown-wearing King in deep charcoal and gold-trimmed robes seated squarely facing forward upon a massive carved obsidian-and-limestone throne, "
            "firmly holding ONE austere dark-steel sovereign sword vertically upright before his body. Quiet crisp straight-hatched dark chapel sky behind, zero swirls."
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


def verify_card(client: genai.Client, img_bytes: bytes, job: dict) -> dict:
    prompt = (
        "Inspect this dark woodcut Tarot card artwork strictly against grounded composition and style rules:\n"
        f"Card {job['card_id']}: {job['scene_check']}\n"
        "Return STRICT JSON with exact keys:\n"
        '{"exposed_sword_count": <int: count of visible bare/naked solid swords (0 if wrapped completely inside cloth bundle)>, '
        '"has_floating_or_array": <bool: true if ANY sword floats unattached in midair or appears aligned in a row/array>, '
        '"scene_and_emotion_ok": <bool: main human action, setting, and mood match target>, '
        '"cloth_bundle_visible": <bool: true if figure cradles a tied cloth-wrapped bundle (only relevant for sword_07)>, '
        '"no_blood_gore": <bool: true if NO bloodstains, gore, or blades piercing a person>, '
        '"style_matches_bold_woodcut": <bool: uses heavy bold black-ink outlines, flat 3-tone woodcut shading, and dark #090a10 ground>, '
        '"has_oil_paint_or_swirl_sky": <bool: true if sky contains Van Gogh-style spiral swirls or soft bright painterly oil washes>, '
        '"notes": "<brief 1-sentence observation>"}'
    )
    resp = client.models.generate_content(
        model=QA_MODEL,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    raw_txt = (getattr(resp, "text", None) or "").strip()
    m = re.search(r"\{.*\}", raw_txt, re.S)
    parsed = json.loads(m.group(0) if m else raw_txt)
    cnt = int(parsed.get("exposed_sword_count", 99))
    floating = bool(parsed.get("has_floating_or_array", True))
    scene_ok = bool(parsed.get("scene_and_emotion_ok", False))
    bundle_ok = bool(parsed.get("cloth_bundle_visible", False))
    no_blood = bool(parsed.get("no_blood_gore", False))
    woodcut_ok = bool(parsed.get("style_matches_bold_woodcut", False))
    swirl_oil = bool(parsed.get("has_oil_paint_or_swirl_sky", True))

    ok = (
        (job["min_phys"] <= cnt <= job["max_phys"])
        and (not floating)
        and scene_ok
        and woodcut_ok
        and (not swirl_oil)
        and ((not job["require_bundle"]) or bundle_ok)
        and ((not job["forbid_blood"]) or no_blood)
    )
    usage = getattr(resp, "usage_metadata", None)
    return {
        "exposed_sword_count": cnt,
        "has_floating_or_array": floating,
        "scene_and_emotion_ok": scene_ok,
        "cloth_bundle_visible": bundle_ok,
        "no_blood_gore": no_blood,
        "style_matches_bold_woodcut": woodcut_ok,
        "has_oil_paint_or_swirl_sky": swirl_oil,
        "notes": str(parsed.get("notes", "")),
        "passed": ok,
        "qa_prompt_tokens": getattr(usage, "prompt_token_count", 0) if usage else 0,
        "qa_output_tokens": getattr(usage, "candidates_token_count", 0) if usage else 0,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    V5_RAW.mkdir(parents=True, exist_ok=True)
    if not ANCHOR_SW03.is_file() or not ANCHOR_SW06.is_file():
        raise FileNotFoundError("Missing v5_raw_sword_03.png or v5_raw_sword_06.png anchor!")

    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    results: list[dict] = []
    total_429 = 0
    total_gen_calls = 0
    total_qa_calls = 0

    for idx, job in enumerate(JOBS):
        cid = job["card_id"]
        out_path = V5_RAW / f"v5_raw_{cid}.png"

        if out_path.exists():
            print(f"[{idx + 1}/9] {cid}: exists at {out_path}, skipping.", flush=True)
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
            refs = [ANCHOR_SW03, ANCHOR_SW06]
            use_rws = (attempt == 1) and (job["rws_ref"] is not None)
            if use_rws:
                refs.append(job["rws_ref"])
            ref_names = [rp.name for rp in refs]

            prompt_txt = (
                job["prompt"]
                + (
                    "\n(Attempt escalation: DO NOT copy any RWS wall/sky array; focus strictly on flat woodcut cel-shaded figures & grounded placement.)"
                    if (attempt > 1)
                    else ""
                )
                + "\n"
                + STYLE_MANDATE
            )
            contents = [types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp)) for rp in refs]
            contents.append(prompt_txt)

            print(f"[{idx + 1}/9] {cid} attempt {attempt}/{MAX_ATTEMPTS} refs={ref_names}...", flush=True)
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
                qa = verify_card(client, img_bytes, job)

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
                print(f"  -> Gen OK ({len(img_bytes)} B), QA pass={qa['passed']}: {json.dumps(qa, ensure_ascii=False)}", flush=True)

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
        if idx < len(JOBS) - 1:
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
        "cards_requested": len(JOBS),
        "cards_succeeded": sum(1 for r in results if r["status"] == "generated"),
        "cards_failed": sum(1 for r in results if r["status"] == "failed"),
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "results": results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Report saved to {REPORT_PATH}", flush=True)
    print(f"[SUMMARY] succeeded={summary['cards_succeeded']}/9, failed={summary['cards_failed']}, gen_calls={total_gen_calls}, 429s={total_429}", flush=True)
    return 1 if summary["cards_failed"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
