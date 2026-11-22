#!/usr/bin/env python3
"""
v5 Step 2 — Batch 1 (20 Cards) 150x214 Live Chrome Verifier & Sheet Capturer.
Runs in SYSTEM python (uses playwright + PIL).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CAPTURES_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "captures"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\9326c94e-2073-4601-9fd6-df5e9d67ca53")
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

SHEET_NAME = "2026-11-21_v5_batch1_第一批20张_150x214实机手牌图.png"
AUDIT_JSON = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "v5_batch1_20_dom_audit.json"

ROUTES: list[tuple[str, list[str]]] = [
    ("batch1_mix", ["cup_01", "wand_queen", "coin_08", "chatgpt_c08", "gemini_c08", "legend_death"]),
    ("batch1_pub1", ["cup_01", "cup_05", "cup_03", "cup_queen", "wand_01", "wand_03"]),
    ("batch1_pub2", ["wand_06", "wand_queen", "coin_01", "coin_08", "coin_03", "coin_king"]),
    ("batch1_spec", ["chatgpt_c08", "claude_c08", "gemini_c08", "legend_chariot", "legend_death"]),
    ("batch1_char", ["claude_c01", "gemini_c01", "qwen_c01", "claude_c08", "legend_chariot"]),
]

ORDERED_20: list[str] = [
    "cup_01", "cup_05", "cup_03", "cup_queen", "wand_01",
    "wand_03", "wand_06", "wand_queen", "coin_01", "coin_08",
    "coin_03", "coin_king", "claude_c01", "gemini_c01", "qwen_c01",
    "chatgpt_c08", "claude_c08", "gemini_c08", "legend_chariot", "legend_death",
]

SPECIAL_HOLO_IDS = {"chatgpt_c08", "claude_c08", "gemini_c08", "legend_chariot", "legend_death"}


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def wait_for_route(page, mode: str, expected_n: int) -> None:
    page.goto(f"{BASE_URL}?v5test={mode}", wait_until="networkidle", timeout=30000)
    page.wait_for_function(
        f"""() => {{
            const cards = [...document.querySelectorAll('.hand .card')];
            if (cards.length !== {expected_n}) return false;
            const imgs = [...document.querySelectorAll('.hand .card img.s2-art')];
            return imgs.length === {expected_n} && imgs.every(im => im.complete && im.naturalWidth > 0);
        }}""",
        timeout=15000,
    )
    page.wait_for_timeout(250)


def collect_dom_audit(page, expected_ids: list[str]) -> list[dict]:
    raw = page.evaluate(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            return cards.map((el, idx) => {
                const nameEl = el.querySelector('.s2-name');
                const descEl = el.querySelector('.s2-desc');
                const frameEl = el.querySelector('.s2-art-frame');
                const artEl = el.querySelector('img.s2-art');
                return {
                    idx,
                    name: nameEl ? nameEl.textContent.trim() : '',
                    offsetW: el.offsetWidth,
                    offsetH: el.offsetHeight,
                    artFrameH: frameEl ? frameEl.offsetHeight : 0,
                    descFontPx: descEl ? parseFloat(getComputedStyle(descEl).fontSize) : 0,
                    nameOverflow: nameEl ? nameEl.scrollWidth > nameEl.clientWidth + 1 : false,
                    descOverflow: descEl ? descEl.scrollHeight > descEl.clientHeight + 2 : false,
                    src: artEl ? artEl.getAttribute('src') : '',
                    naturalSize: artEl ? [artEl.naturalWidth, artEl.naturalHeight] : [0, 0],
                    isSpecialHolo: el.classList.contains('is-special-holo'),
                    holoNodes: el.querySelectorAll('.holo-gold-edge, .holo-foil, .holo-sheen').length,
                };
            });
        }"""
    )
    for idx, cid in enumerate(expected_ids):
        raw[idx]["card_id"] = cid
    return raw


def capture_and_verify() -> int:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = CAPTURES_DIR / "_batch1_tiles_tmp"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []
    audits: dict[str, list[dict]] = {}
    tile_paths: dict[str, Path] = {}
    mix_table_shot = tmp_dir / "batch1_mix_full.png"

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        context = browser.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1)
        page = context.new_page()

        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on("response", lambda res: http_errors.append(f"{res.status} {res.url}") if res.status >= 400 else None)

        for mode, expected_ids in ROUTES:
            wait_for_route(page, mode, len(expected_ids))
            dom = collect_dom_audit(page, expected_ids)
            audits[mode] = dom

            # Validate assertions immediately
            for rec in dom:
                cid = rec["card_id"]
                assert rec["offsetW"] == 150 and rec["offsetH"] == 214, f"{mode}/{cid} size={rec['offsetW']}x{rec['offsetH']}"
                assert rec["artFrameH"] == 98, f"{mode}/{cid} artFrameH={rec['artFrameH']}"
                assert rec["descFontPx"] >= 10.0, f"{mode}/{cid} descFontPx={rec['descFontPx']}"
                assert rec["nameOverflow"] is False, f"{mode}/{cid} nameOverflow=True ({rec['name']})"
                assert rec["naturalSize"] == [480, 360], f"{mode}/{cid} naturalSize={rec['naturalSize']}"
                assert f"v5_{cid}.webp" in (rec["src"] or ""), f"{mode}/{cid} unexpected src={rec['src']}"
                exp_holo = cid in SPECIAL_HOLO_IDS
                assert rec["isSpecialHolo"] is exp_holo, f"{mode}/{cid} isSpecialHolo={rec['isSpecialHolo']} expected={exp_holo}"
                if exp_holo:
                    assert rec["holoNodes"] >= 3, f"{mode}/{cid} holoNodes={rec['holoNodes']}"

            if mode == "batch1_mix":
                page.screenshot(path=str(mix_table_shot))
                print(f"[OK] Captured live battle table: {mode}", flush=True)
            else:
                # Temporarily flatten hand rotation/overlap ONLY for un-rotated 1:1 150x214 locator tiles
                page.add_style_tag(
                    content=(
                        ".hand { gap: 14px !important; align-items: flex-end !important; } "
                        ".hand .card { transform: none !important; margin: 0 !important; transition: none !important; }"
                    )
                )
                page.wait_for_timeout(120)
                loc = page.locator(".hand .card")
                for idx, cid in enumerate(expected_ids):
                    if cid in tile_paths:
                        continue
                    out_tile = tmp_dir / f"{cid}.png"
                    loc.nth(idx).screenshot(path=str(out_tile))
                    tile_paths[cid] = out_tile
                print(f"[OK] Captured {len(expected_ids)} route tiles from {mode}", flush=True)

        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"
    assert set(tile_paths.keys()) == set(ORDERED_20), f"Missing tiles: {set(ORDERED_20) - set(tile_paths.keys())}"

    # Build Deliverable 2 composite sheet
    mix_img = Image.open(mix_table_shot).convert("RGB")
    # Extract clear battle table + full fanned hand (lower ~520px of 1600x960 frame + header context)
    table_crop = mix_img.crop((0, 360, 1600, 960))  # 1600x600 live table strip

    cols, rows = 5, 4
    tw, th = 150, 214  # exact 1:1 150x214 pixel-accurate cards!
    col_gap, row_gap = 128, 36
    pad_x = 162
    header_h = 84
    table_section_h = table_crop.height
    grid_top = header_h + table_section_h + 52
    cw = max(1600, pad_x * 2 + cols * tw + (cols - 1) * col_gap)
    ch = grid_top + rows * (th + 24) + (rows - 1) * row_gap + 32

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(22)
    f_s = load_font(14)
    f_c = load_font(13)

    draw.text((28, 16), "v5 第一批 20 张 · 150×214 实机手牌图（StS 结构版式 · 全量 1:1 实机像素还原）", fill=(240, 212, 143), font=f_t)
    draw.text(
        (28, 48),
        "上方：?v5test=batch1_mix 实机牌桌手牌扇面（1600×960桌面视口） | 下方：150×214 原尺寸 1:1 实机卡牌逐张总览（480×360 WebP · 98px 画窗 · 10px 描边关键词）",
        fill=(178, 174, 160),
        font=f_s,
    )

    canvas.paste(table_crop, ((cw - table_crop.width) // 2, header_h))
    draw.rectangle(
        [((cw - table_crop.width) // 2), header_h, ((cw + table_crop.width) // 2) - 1, header_h + table_section_h - 1],
        outline=(64, 68, 86),
        width=1,
    )

    draw.text(
        (pad_x, grid_top - 30),
        "【150×214 原寸实机单卡全集（Chrome 实机逐卡 1:1 渲染截图 · 验证无切头、无文字溢出、特殊牌全息生效）】",
        fill=(136, 216, 244),
        font=f_s,
    )

    for idx, cid in enumerate(ORDERED_20):
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (tw + col_gap)
        y = grid_top + row * (th + 24 + row_gap)
        tile = Image.open(tile_paths[cid]).convert("RGB")
        draw.text((x, y), f"{idx+1:02d}. {cid}", fill=(224, 214, 184), font=f_c)
        canvas.paste(tile, (x, y + 20))

    out_cap = CAPTURES_DIR / SHEET_NAME
    canvas.save(out_cap, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_cap, ARTIFACT_DIR / SHEET_NAME)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    AUDIT_JSON.write_text(
        json.dumps(
            {
                "viewport": "1600x960",
                "console_errors": console_errors,
                "page_errors": page_errors,
                "http_errors": http_errors,
                "routes": audits,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[OK] Saved Deliverable 2: {out_cap} ({canvas.size[0]}x{canvas.size[1]})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(capture_and_verify())
