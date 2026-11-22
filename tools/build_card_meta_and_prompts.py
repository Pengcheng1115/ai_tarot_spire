#!/usr/bin/env python3
"""
Deterministic validator & compiler for:
  1. prototype/src/engine/card_meta_1a.json (all 193 cards)
  2. 美术母版/卡牌风格方案_v3/角色112卡_Flow批产提示词清单.json & .md (all 112 character cards)

Takes draft JSON files produced via run_workflow(model="flash") (or verifies existing outputs)
and enforces strict deterministic checks:
  - Exact 193-card and 112-card coverage
  - Roman numeral, shortName (<= 6 CJK chars), and floatTag / upFloatTag conventions
  - Layout 1A visual width <= 23.0 units (non-ASCII=1.0, ASCII=0.55) + 2-line / zero-orphan guard
  - 100% numerical conservation between data/*.json and text1a/upText1a (deducting extracted prefix contract:N)
  - Zero banned Flow safety words across all 112 English prompts
  - Real on-disk reference file verification for all 16 rare character cards (c08, c14)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA_DIR = ROOT / "data"
REF_DIR = ROOT / "美术母版" / "标准人设参考"
OUT_META_JSON = ROOT / "prototype" / "src" / "engine" / "card_meta_1a.json"
OUT_PROMPT_JSON = ROOT / "美术母版" / "卡牌风格方案_v3" / "角色112卡_Flow批产提示词清单.json"
OUT_PROMPT_MD = ROOT / "美术母版" / "卡牌风格方案_v3" / "角色112卡_Flow批产提示词清单.md"

CHAR_ROMAN: dict[str, str] = {
    "chatgpt": "I",
    "gemini": "VI",
    "claude": "VIII",
    "qwen": "X",
    "glm": "XI",
    "grok": "XV",
    "deepseek": "XVII",
    "kimi": "XVIII",
}

MINOR_ROMAN: dict[str, str] = {
    "A": "ACE",
    "2": "II",
    "3": "III",
    "4": "IV",
    "5": "V",
    "6": "VI",
    "7": "VII",
    "8": "VIII",
    "9": "IX",
    "10": "X",
    "page": "PAGE",
    "knight": "KNIGHT",
    "queen": "QUEEN",
    "king": "KING",
}

LEGEND_ROMAN: dict[str, str] = {
    "legend_chariot": "VII",
    "legend_emperor": "IV",
    "legend_death": "XIII",
    "legend_tower": "XVI",
}

MISC_POOL_ROMAN: dict[str, str] = {
    "basic": "BASIC",
    "token": "TOKEN",
    "status": "STATUS",
    "curse": "CURSE",
}

CHAR_REFS: dict[str, dict[str, str]] = {
    "chatgpt": {
        "name": "ChatGPT",
        "arcana": "I 魔术师",
        "suit": "wand",
        "ref_master": "美术母版/标准人设参考/ref_gpt.png",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_gpt.jpg",
    },
    "gemini": {
        "name": "Gemini",
        "arcana": "VI 恋人",
        "suit": "sword",
        "ref_master": "美术母版/标准人设参考/ref_gemini.png",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_gemini.jpg",
    },
    "claude": {
        "name": "Claude",
        "arcana": "VIII 力量",
        "suit": "wand",
        "ref_master": "美术母版/标准人设参考/ref_claude.png",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_claude.jpg",
    },
    "qwen": {
        "name": "千问 Qwen",
        "arcana": "X 命运之轮",
        "suit": "coin",
        "ref_master": "美术母版/标准人设参考/ref_qwen.jpg",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_qwen.jpg",
    },
    "glm": {
        "name": "智谱 GLM",
        "arcana": "XI 正义",
        "suit": "sword",
        "ref_master": "美术母版/标准人设参考/ref_glm.jpg",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_glm.jpg",
    },
    "grok": {
        "name": "Grok",
        "arcana": "XV 恶魔",
        "suit": "coin",
        "ref_master": "美术母版/标准人设参考/ref_grok.jpg",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_grok.jpg",
    },
    "deepseek": {
        "name": "小 DeepSeek",
        "arcana": "XVII 星星",
        "suit": "cup",
        "ref_master": "美术母版/标准人设参考/ref_deepseek_chibi.png",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_deepseek_mini.jpg",
    },
    "kimi": {
        "name": "Kimi",
        "arcana": "XVIII 月亮",
        "suit": "cup",
        "ref_master": "美术母版/标准人设参考/ref_kimi.jpg",
        "ref_lite": "美术母版/标准人设参考/upload_lite/ref_kimi.jpg",
    },
}

COMPLETED_V3_CARDS = {"grok_c01", "deepseek_c01", "deepseek_c08"}

# Strict Flow rejection guard: substring ban for the 6 required words + additional youth variants,
# plus word-boundary ban for short English words that can appear inside numbers (e.g. "seventeen").
STRICT_SUBSTR_BANNED = [
    "chibi",
    "child",
    "little",
    "young",
    "miniature",
    "nendoroid",
    "loli",
    "underage",
    "juvenile",
    "toddler",
]
WORD_BANNED = ["kid", "kids", "teen", "teens", "teenager", "girl", "girls", "boy", "boys"]
BANNED_RE = re.compile(
    r"(?:"
    + "|".join(re.escape(w) for w in STRICT_SUBSTR_BANNED)
    + r")|\b(?:"
    + "|".join(re.escape(w) for w in WORD_BANNED)
    + r")\b",
    re.IGNORECASE,
)


def load_all_data() -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    """Load all 193 cards in deterministic order, plus card index and character definitions."""
    pub = json.loads((DATA_DIR / "cards_public.json").read_text(encoding="utf-8"))
    misc = json.loads((DATA_DIR / "cards_misc.json").read_text(encoding="utf-8"))
    chars: dict[str, dict] = {}
    char_cards: list[dict] = []

    char_order = ["chatgpt", "gemini", "claude", "qwen", "glm", "grok", "deepseek", "kimi"]
    for cid in char_order:
        path = DATA_DIR / "characters" / f"{cid}.json"
        ch = json.loads(path.read_text(encoding="utf-8"))
        for c in ch["cards"]:
            if not c.get("owner"):
                c["owner"] = ch["id"]
            char_cards.append(c)
        chars[cid] = ch

    all_cards = pub + misc + char_cards
    by_id = {c["id"]: c for c in all_cards}
    assert len(all_cards) == 193, f"Expected 193 total cards, got {len(all_cards)}"
    assert len(char_cards) == 112, f"Expected 112 character cards, got {len(char_cards)}"
    return all_cards, by_id, chars


def compute_roman(card: dict) -> str:
    """Deterministically compute the top-center Roman / category pill label."""
    pool = card["pool"]
    if pool == "character":
        return CHAR_ROMAN[card["owner"]]
    if pool == "public":
        return MINOR_ROMAN[card["rank"]]
    if pool == "legend":
        return LEGEND_ROMAN[card["id"]]
    if pool in MISC_POOL_ROMAN:
        return MISC_POOL_ROMAN[pool]
    raise ValueError(f"Unknown pool '{pool}' on card {card['id']}")


def compute_short_name(name: str) -> str:
    """Keep names with <= 6 CJK chars verbatim; shorten longer names to core Tarot title."""
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", name))
    if cjk_count <= 6:
        return name
    core = name.split("·", 1)[0].strip()
    if len(re.findall(r"[\u4e00-\u9fff]", core)) <= 6:
        return core
    return core[:6]


def visual_width(text: str) -> float:
    """Compute visual width weight: non-ASCII = 1.0, ASCII digit/symbol/space = 0.55."""
    total = 0.0
    for ch in text:
        total += 0.55 if ord(ch) < 128 else 1.0
    return round(total, 4)


def extract_numbers(text: str, normalize_yizhang: bool = False) -> list[str]:
    """Extract Arabic numerals in order; optionally map Chinese '一张' -> '1'."""
    src = text
    if normalize_yizhang:
        src = src.replace("一张", "1张")
    return re.findall(r"\d+", src)


def expected_numbers(orig_text: str, keywords: list[str], float_tag: str) -> list[str]:
    """
    Compute numerals from original card text that MUST appear in text1a/upText1a.
    Only prefix keyword numbers explicitly extracted into floatTag (such as '契约 2') are deducted.
    """
    nums = extract_numbers(orig_text, normalize_yizhang=True)
    for kw in keywords:
        if kw.startswith("contract:"):
            val = kw.split(":", 1)[1]
            if val in float_tag and re.search(rf"契约\s*{re.escape(val)}", orig_text) and val in nums:
                nums.remove(val)
    return nums


def check_orphan_and_lines(text: str, line_limit: float = 13.4) -> list[str]:
    """
    Simulate line wrapping at 150px card chamber width (~13.4 units) and check for:
      - > 2 lines overflow
      - 2nd line having only 1 CJK character (orphan like '汐。')
    """
    errs: list[str] = []
    vw = visual_width(text)
    if vw > 23.0:
        errs.append(f"visual_width={vw:.2f} > 23.0")

    # Tokenize into sticky units (spaces break, CJK chars break individually unless trailing punct)
    tokens: list[str] = []
    buf = ""
    no_break_start = set("，。：；、！？）】」％%+-")
    for ch in text:
        if ch == " ":
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(" ")
        elif ord(ch) < 128 and ch not in "+-/":
            buf += ch
        else:
            if ch in no_break_start and tokens and not buf:
                tokens[-1] += ch
            else:
                if buf:
                    tokens.append(buf)
                    buf = ""
                tokens.append(ch)
    if buf:
        tokens.append(buf)

    lines: list[str] = [""]
    for tok in tokens:
        cand = lines[-1] + tok
        if lines[-1] and visual_width(cand.strip()) > line_limit and tok != " ":
            lines.append(tok)
        else:
            lines[-1] = cand

    lines = [ln.strip() for ln in lines if ln.strip()]
    if len(lines) > 2:
        errs.append(f"wraps to {len(lines)} lines at width {line_limit}: {lines}")
    elif len(lines) == 2:
        cjk_line2 = re.findall(r"[\u4e00-\u9fff]", lines[1])
        # Under CSS text-wrap: balance, 2 lines only produce a 1-CJK-char orphan if line 1 couldn't break earlier
        # or if total string ends with a single CJK char right after punctuation and <= 15 units
        if len(cjk_line2) <= 1 and len(lines[1]) <= 2:
            errs.append(f"potential 1-char orphan on line 2 ({lines[1]!r}) in '{text}'")

    # Guard against 3-line overflow on .card.small (128x186 -> ~114px text width at 9.5px)
    if visual_width(text) > 21.55:
        errs.append(f"visual_width={vw:.2f} > 21.55 (risk of 3-line wrap on .card.small): '{text}'")
    return errs


def validate_meta_entry(card: dict, entry: dict) -> list[str]:
    """Validate a single card's 1A metadata entry strictly."""
    errs: list[str] = []
    required = ("roman", "shortName", "floatTag", "upFloatTag", "text1a", "upText1a")
    for k in required:
        if k not in entry or not isinstance(entry[k], str):
            errs.append(f"missing or non-string field '{k}'")
    if errs:
        return errs

    exp_roman = compute_roman(card)
    if entry["roman"] != exp_roman:
        errs.append(f"roman mismatch: got {entry['roman']!r}, expected {exp_roman!r}")

    exp_short = compute_short_name(card["name"])
    if entry["shortName"] != exp_short:
        errs.append(f"shortName mismatch: got {entry['shortName']!r}, expected {exp_short!r}")

    up = card.get("upgrade")
    variants = [
        ("base", card["text"], card.get("keywords", []), entry["floatTag"], entry["text1a"]),
        (
            "up",
            up["text"] if up else card["text"],
            up.get("keywords", card.get("keywords", [])) if up else card.get("keywords", []),
            entry["upFloatTag"],
            entry["upText1a"],
        ),
    ]
    for label, orig_txt, kws, ftag, t1a in variants:
        if not t1a.strip():
            errs.append(f"{label}: empty text1a")
            continue
        errs.extend(f"{label}: {e}" for e in check_orphan_and_lines(t1a))

        req_nums = expected_numbers(orig_txt, kws, ftag)
        got_nums = extract_numbers(t1a)
        pool_nums = list(got_nums)
        for n in req_nums:
            if n in pool_nums:
                pool_nums.remove(n)
            else:
                errs.append(f"{label}: number '{n}' omitted from '{t1a}' (orig='{orig_txt}')")

        for kw in kws:
            if kw.startswith("contract:"):
                val = kw.split(":", 1)[1]
                if val not in ftag:
                    errs.append(f"{label}: contract '{val}' missing from floatTag '{ftag}'")

    return errs


def validate_flow_prompt_entry(card: dict, entry: dict) -> list[str]:
    """Validate a single character card's Flow prompt entry strictly."""
    errs: list[str] = []
    cid = card["id"]
    is_rare = card["rarity"] == "rare"
    exp_mode = "rare_character_ref" if is_rare else "action_prop_woodcut"

    prompt_en = entry.get("prompt_en", "").strip()
    if len(prompt_en) < 80:
        errs.append(f"{cid}: prompt_en too short ({len(prompt_en)} chars)")

    if entry.get("mode") != exp_mode:
        errs.append(f"{cid}: mode={entry.get('mode')!r}, expected {exp_mode!r}")

    banned_hits = BANNED_RE.findall(prompt_en)
    if banned_hits:
        errs.append(f"{cid}: banned words detected in prompt_en: {banned_hits}")

    if "#090a10" not in prompt_en.lower() and "090a10" not in prompt_en.lower():
        errs.append(f"{cid}: missing #090a10 deep cosmic background specification")

    if "22%" not in prompt_en and "bottom" not in prompt_en.lower():
        errs.append(f"{cid}: missing bottom 22% dark space specification")

    meta_ref = CHAR_REFS[card["owner"]]
    if is_rare:
        master_path = ROOT / meta_ref["ref_master"]
        lite_path = ROOT / meta_ref["ref_lite"]
        if not master_path.is_file():
            errs.append(f"{cid}: missing master reference file {master_path}")
        if not lite_path.is_file():
            errs.append(f"{cid}: missing upload_lite reference file {lite_path}")
    return errs


def compile_meta_json(
    all_cards: list[dict],
    draft_1a: dict[str, dict],
) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Build final 193-card card_meta_1a.json dict and return any validation errors."""
    out: dict[str, dict[str, str]] = {}
    errors: list[str] = []

    for card in all_cards:
        cid = card["id"]
        raw = draft_1a.get(cid)
        if not raw:
            errors.append(f"{cid}: missing from 1A draft")
            continue
        entry = {
            "roman": compute_roman(card),
            "shortName": compute_short_name(card["name"]),
            "floatTag": raw["floatTag"].strip(),
            "upFloatTag": raw["upFloatTag"].strip(),
            "text1a": raw["text1a"].strip(),
            "upText1a": raw["upText1a"].strip(),
        }
        card_errs = validate_meta_entry(card, entry)
        if card_errs:
            errors.extend(f"{cid}: {e}" for e in card_errs)
        out[cid] = entry

    return out, errors


def compile_prompts_outputs(
    chars: dict[str, dict],
    draft_prompts: dict[str, dict],
) -> tuple[dict[str, Any], str, list[str]]:
    """Build structured JSON and human-friendly Markdown for all 112 character Flow prompts."""
    errors: list[str] = []
    cards_out: list[dict[str, Any]] = []
    rare_count = 0
    action_count = 0

    for char_id, ch in chars.items():
        cmeta = CHAR_REFS[char_id]
        for card in ch["cards"]:
            cid = card["id"]
            raw = draft_prompts.get(cid)
            if not raw:
                errors.append(f"{cid}: missing from prompt draft")
                continue

            is_rare = card["rarity"] == "rare"
            if is_rare:
                rare_count += 1
            else:
                action_count += 1

            item = {
                "id": cid,
                "owner": char_id,
                "owner_name": cmeta["name"],
                "arcana": cmeta["arcana"],
                "suit": card["suit"],
                "name": card["name"],
                "rarity": card["rarity"],
                "type": card["type"],
                "cost": card["cost"],
                "mode": "rare_character_ref" if is_rare else "action_prop_woodcut",
                "status": "completed_v3" if cid in COMPLETED_V3_CARDS else "pending_flow",
                "raw_filename": f"raw_{cid}.png",
                "ref_image": cmeta["ref_master"] if is_rare else "",
                "ref_upload_lite": cmeta["ref_lite"] if is_rare else "",
                "composition_cn": raw["composition_cn"].strip(),
                "prompt_en": raw["prompt_en"].strip(),
                "aspect_ratio": "3:4",
                "target_size": "600x856 (v3a PNG) -> 450x642 (prototype WebP)",
            }
            p_errs = validate_flow_prompt_entry(card, item)
            if p_errs:
                errors.extend(p_errs)
            cards_out.append(item)

    payload = {
        "schema_version": "v3a_flow_batch_112",
        "stats": {
            "total": len(cards_out),
            "action_prop_woodcut": action_count,
            "rare_character_ref": rare_count,
            "completed_v3": sum(1 for c in cards_out if c["status"] == "completed_v3"),
            "pending_flow": sum(1 for c in cards_out if c["status"] == "pending_flow"),
            "banned_words_checked": STRICT_SUBSTR_BANNED + WORD_BANNED,
            "banned_hits": 0 if not any("banned words" in e for e in errors) else -1,
        },
        "character_references": CHAR_REFS,
        "cards": cards_out,
    }

    # Build clean categorized Markdown checklist
    md_lines = [
        "# 角色专属 112 卡 · Google Flow 批产提示词清单（版 α 木刻统一规范）",
        "",
        "## 总览与硬性规范",
        f"- **总计**：`{len(cards_out)}` 张（8 角色 × 14 张）= **`{action_count}` 张招式/器物木刻特写**（严禁放人脸大头/站桩立绘）+ **`{rare_count}` 张稀有大招人物牌**（每角色 `c08` / `c14`，显式绑定 `@ZipZipPipe` 标准人设参考图）。",
        f"- **已定稿底图**：`{payload['stats']['completed_v3']}` 张（`grok_c01`、`deepseek_c01`、`deepseek_c08`）；待批产：`{payload['stats']['pending_flow']}` 张。",
        "- **统一画幅与底色**：Google Flow 竖版 `3:4`、`#090a10` 深空暗底、底部 `22%` 留暗无主体、无文字无边框；出图命名 `raw_<card_id>.png`，由 `python tools/import_flow_batch.py` 批量转码为 `v3a_<card_id>.png` (`600×856`) 与 `prototype/public/assets/cards/<card_id>.webp` (`450×642`)。",
        "- **Flow 安全词校验**：全 `112` 条英文提示词已通过 Python 自动化脚本断言 `0` 命中禁用词（`chibi` / `child` / `little` / `young` / `miniature` / `Nendoroid` 等）。",
        "",
        "## 8 角色标准人设参考图对照（供 16 张稀有大招上传附图）",
        "",
        "| 角色 | 大阿卡纳 | 标准原图（`标准人设参考/`） | Flow 轻量上传图（`upload_lite/`） | 对应稀有大招 ID |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for cid, cmeta in CHAR_REFS.items():
        md_lines.append(
            f"| {cmeta['name']} (`{cid}`) | {cmeta['arcana']} | `{cmeta['ref_master']}` | `{cmeta['ref_lite']}` | `{cid}_c08`, `{cid}_c14` |"
        )

    for char_id, ch in chars.items():
        cmeta = CHAR_REFS[char_id]
        md_lines.extend([
            "",
            f"## {cmeta['name']} (`{char_id}` · {cmeta['arcana']})",
            "",
        ])
        char_cards = [c for c in cards_out if c["owner"] == char_id]
        for c in char_cards:
            tag = "【稀有大招 · 需传参考图】" if c["mode"] == "rare_character_ref" else "【招式/器物木刻 · 禁人脸】"
            done_mark = " ✅已定稿" if c["status"] == "completed_v3" else ""
            md_lines.append(f"### `{c['id']}` · {c['name']} ({c['rarity']} / {c['type']}){done_mark}")
            md_lines.append(f"- **类别**：{tag} ｜ **保存文件名**：`{c['raw_filename']}`")
            if c["ref_image"]:
                md_lines.append(f"- **参考附图**：`{c['ref_upload_lite']}`（原档：`{c['ref_image']}`）")
            else:
                md_lines.append("- **参考附图**：无（清空参考图槽位后生图）")
            md_lines.append(f"- **中文构图要点**：{c['composition_cn']}")
            md_lines.append("```text")
            md_lines.append(c["prompt_en"])
            md_lines.append("```")
            md_lines.append("")

    return payload, "\n".join(md_lines), errors


def verify_existing_outputs() -> int:
    """Verify already-written output JSONs against all deterministic rules."""
    all_cards, by_id, chars = load_all_data()
    all_errors: list[str] = []

    if not OUT_META_JSON.is_file():
        print(f"[ERR] Missing {OUT_META_JSON}")
        return 1
    meta_data = json.loads(OUT_META_JSON.read_text(encoding="utf-8"))
    if set(meta_data.keys()) != set(by_id.keys()):
        missing = sorted(set(by_id.keys()) - set(meta_data.keys()))
        extra = sorted(set(meta_data.keys()) - set(by_id.keys()))
        all_errors.append(f"card_meta_1a ID mismatch: missing={missing}, extra={extra}")
    for cid, card in by_id.items():
        if cid in meta_data:
            all_errors.extend(f"1A {cid}: {e}" for e in validate_meta_entry(card, meta_data[cid]))

    if not OUT_PROMPT_JSON.is_file():
        print(f"[ERR] Missing {OUT_PROMPT_JSON}")
        return 1
    prompt_data = json.loads(OUT_PROMPT_JSON.read_text(encoding="utf-8"))
    p_cards = {c["id"]: c for c in prompt_data.get("cards", [])}
    expected_char_ids = {c["id"] for c in all_cards if c["pool"] == "character"}
    if set(p_cards.keys()) != expected_char_ids:
        missing = sorted(expected_char_ids - set(p_cards.keys()))
        extra = sorted(set(p_cards.keys()) - expected_char_ids)
        all_errors.append(f"prompt ID mismatch: missing={missing}, extra={extra}")
    for cid in sorted(expected_char_ids):
        if cid in p_cards:
            all_errors.extend(validate_flow_prompt_entry(by_id[cid], p_cards[cid]))

    if not OUT_PROMPT_MD.is_file():
        all_errors.append(f"Missing {OUT_PROMPT_MD}")

    if all_errors:
        print(f"[FAIL] {len(all_errors)} validation error(s):")
        for e in all_errors[:40]:
            print(f"  - {e}")
        return 1

    max_vw = max(
        max(visual_width(v["text1a"]), visual_width(v["upText1a"]))
        for v in meta_data.values()
    )
    print(
        f"[PASS] Verified 193/193 card_meta_1a.json (max visual_width={max_vw:.2f} <= 23.0, 0 number omissions, 0 orphans) "
        f"& 112/112 Flow prompts (16 rare refs verified on disk, 0 banned words)."
    )
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="校验并生成全 193 卡版式 1A 元数据与全 112 角色卡 Flow 批产提示词清单",
    )
    parser.add_argument("--draft-1a", type=Path, help="run_workflow(flash) 生成的 193 卡 1A 草稿 JSON")
    parser.add_argument("--draft-prompts", type=Path, help="run_workflow(flash) 生成的 112 卡提示词草稿 JSON")
    parser.add_argument("--verify-only", action="store_true", help="仅对已落盘输出做全量确定性校验")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    args = parse_args(argv)
    if args.verify_only:
        return verify_existing_outputs()

    if not args.draft_1a or not args.draft_prompts:
        print("请提供 --draft-1a 与 --draft-prompts，或使用 --verify-only。", file=sys.stderr)
        return 2

    all_cards, _, chars = load_all_data()
    draft_1a = json.loads(args.draft_1a.read_text(encoding="utf-8"))
    draft_prompts = json.loads(args.draft_prompts.read_text(encoding="utf-8"))

    meta_out, meta_errs = compile_meta_json(all_cards, draft_1a)
    prompts_json_out, prompts_md_out, prompt_errs = compile_prompts_outputs(chars, draft_prompts)

    all_errs = [f"[1A] {e}" for e in meta_errs] + [f"[FLOW] {e}" for e in prompt_errs]
    if all_errs:
        print(f"[FAIL] {len(all_errs)} validation error(s):", file=sys.stderr)
        for e in all_errs[:50]:
            print(f"  - {e}", file=sys.stderr)
        return 1

    OUT_META_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_META_JSON.write_text(json.dumps(meta_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    OUT_PROMPT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_PROMPT_JSON.write_text(json.dumps(prompts_json_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_PROMPT_MD.write_text(prompts_md_out + "\n", encoding="utf-8")

    return verify_existing_outputs()


if __name__ == "__main__":
    raise SystemExit(main())
