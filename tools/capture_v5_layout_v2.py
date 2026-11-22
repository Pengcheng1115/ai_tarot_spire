#!/usr/bin/env python3
"""
v5 Card Layout v2 (Slay-the-Spire Inspired) Audit & Deliverable Capturer.
Modes:
  --capture-old-baseline   Capture pre-change v1A baseline cards (sword_02, sword_05, sword_10, sword_page, deepseek_c08)
  (default)                Run full layout v2 DOM audit + generate all 4 deliverable PNGs
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CAPTURES_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "captures"
OLD_DIR = CAPTURES_DIR / "_old_v1_baseline"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\9326c94e-2073-4601-9fd6-df5e9d67ca53")
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8766"

OUT_COMPARE = "2026-11-21_v5_版式调整_新旧版式并排对比图.png"
OUT_HOVER = "2026-11-21_v5_版式调整_悬停放大与关键词弹框截图.png"
OUT_TABLE = "2026-11-21_v5_版式调整_150x214实机手牌图.png"
OUT_CROP = "2026-11-21_v5_版式调整_15卡新窗口构图裁切检查图.png"

TARGET_COMPARE_CARDS = [
    ("sword_02", "宝剑二·双刃守势", "普通 · 技能 · 风"),
    ("sword_05", "宝剑五·夺胜", "普通 · 攻击 · 风"),
    ("sword_10", "宝剑十·终裁", "普通 · 攻击 · 风"),
    ("sword_page", "宝剑侍从·风讯追击", "罕见 · 攻击 · 风"),
    ("deepseek_c08", "希望满溢 (大招)", "稀有 · 能力 · 水 · 镭射"),
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def crop_card_from_hand(page, url: str, idx: int, tmp_path: Path, scale: int) -> Image.Image:
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_function(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            if (!cards.length) return false;
            const imgs = [...document.querySelectorAll('.hand .card img')];
            return imgs.every(im => im.complete && im.naturalWidth > 0);
        }""",
        timeout=15000,
    )
    page.wait_for_timeout(160)
    page.mouse.move(10, 10)
    page.wait_for_timeout(80)
    loc = page.locator(".hand .card").nth(idx)
    loc.evaluate(
        """(el) => {
            el.style.zIndex = '30';
            el.style.setProperty('--rot', '0deg');
            el.style.setProperty('--lift', '0px');
            el.style.transition = 'none';
            el.style.transform = 'none';
        }"""
    )
    page.wait_for_timeout(120)
    bx = loc.bounding_box()
    assert bx is not None, f"Missing bounding box for idx={idx} on {url}"
    page.screenshot(path=str(tmp_path))
    im = Image.open(tmp_path).convert("RGB")
    pad = 2
    crop = im.crop((
        max(0, int(round((bx["x"] - pad) * scale))),
        max(0, int(round((bx["y"] - pad) * scale))),
        min(im.width, int(round((bx["x"] + bx["width"] + pad) * scale))),
        min(im.height, int(round((bx["y"] + bx["height"] + pad) * scale))),
    ))
    return crop


def capture_old_baseline() -> int:
    OLD_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = CAPTURES_DIR / "_tmp_old"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    scale = 2
    specs = [
        ("sword_02", f"{BASE_URL}/?v5test=swords", 1),
        ("sword_05", f"{BASE_URL}/?v5test=swords", 2),
        ("sword_10", f"{BASE_URL}/?v5test=swords", 4),
        ("deepseek_c08", f"{BASE_URL}/?v5test=swords", 5),
        ("sword_page", f"{BASE_URL}/?v5test=swords_court", 0),
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE, headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=scale)
        page = context.new_page()
        for cid, url, idx in specs:
            crop = crop_card_from_hand(page, url, idx, tmp_dir / f"{cid}_raw.png", scale)
            out_p = OLD_DIR / f"{cid}.png"
            crop.save(out_p, format="PNG")
            print(f"[OLD BASELINE] {cid}: {crop.size} -> {out_p}", flush=True)
        context.close()
        browser.close()

    shutil.rmtree(tmp_dir, ignore_errors=True)
    return 0


def audit_hand(page, url: str) -> list[dict]:
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_function(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            if (cards.length !== 6) return false;
            const imgs = [...document.querySelectorAll('.hand .card img.s2-art')];
            return imgs.length === 6 && imgs.every(im => im.complete && im.naturalWidth > 0);
        }""",
        timeout=15000,
    )
    page.wait_for_timeout(180)
    page.mouse.move(10, 10)
    page.wait_for_timeout(120)

    audit = page.evaluate(
        """() => [...document.querySelectorAll('.hand .card')].map((el, idx) => {
            const cs = getComputedStyle(el);
            const artFrame = el.querySelector('.s2-art-frame');
            const nameEl = el.querySelector('.s2-name');
            const descEl = el.querySelector('.s2-desc');
            const suitEl = el.querySelector('.s2-suit-pill');
            const typeEl = el.querySelector('.s2-type-pill');
            const img = el.querySelector('img.s2-art');
            const descStyle = descEl ? getComputedStyle(descEl) : null;
            return {
                idx,
                name: nameEl ? nameEl.textContent.trim() : '',
                width: parseFloat(cs.width),
                height: parseFloat(cs.height),
                artFrameH: artFrame ? artFrame.offsetHeight : 0,
                descFontPx: descStyle ? parseFloat(descStyle.fontSize) : 0,
                suitText: suitEl ? suitEl.textContent.trim() : '',
                typeText: typeEl ? typeEl.textContent.trim() : '',
                isSpecialHolo: el.classList.contains('is-special-holo'),
                holoNodes: el.querySelectorAll('.holo-foil, .holo-sheen, .holo-gold-edge').length,
                nameOverflow: nameEl ? (nameEl.scrollWidth > nameEl.clientWidth + 1) : true,
                src: img ? img.getAttribute('src') : '',
                naturalWidth: img ? img.naturalWidth : 0,
            };
        })"""
    )
    for item in audit:
        assert abs(item["width"] - 150.0) < 0.6 and abs(item["height"] - 214.0) < 0.6, item
        assert 96.0 <= item["artFrameH"] <= 107.0, item
        assert item["descFontPx"] >= 10.0, item
        assert not item["nameOverflow"], item
        assert item["suitText"] in ("风", "水", "火", "土", ""), item
        assert item["typeText"] in ("攻击", "技能", "能力", "状态", "诅咒"), item
        assert item["naturalWidth"] > 0, item
    return audit


def capture_hover_sample(page, url: str, idx: int, tmp_dir: Path, tag: str, scale: int, extra_mx: float = 0.72, extra_my: float = 0.36) -> tuple[Image.Image, dict]:
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_function("() => document.querySelectorAll('.hand .card').length === 6")
    page.wait_for_timeout(160)

    card_loc = page.locator(".hand .card").nth(idx)
    bx = card_loc.bounding_box()
    assert bx is not None
    page.mouse.move(bx["x"] + bx["width"] * 0.5, bx["y"] + bx["height"] * 0.5)
    page.wait_for_function(
        """() => {
            const pop = document.getElementById('card-inspect-pop');
            return !!pop && pop.matches(':popover-open') && !!pop.querySelector('.card-zoomed');
        }""",
        timeout=5000,
    )
    page.wait_for_timeout(160)

    # Move pointer over the zoomed card slightly to activate holo angle for special cards
    z_bx = page.locator("#card-inspect-pop .card-zoomed").bounding_box()
    assert z_bx is not None
    page.mouse.move(z_bx["x"] + z_bx["width"] * extra_mx, z_bx["y"] + z_bx["height"] * extra_my)
    page.wait_for_timeout(140)

    info = page.evaluate(
        """() => {
            const pop = document.getElementById('card-inspect-pop');
            const z = pop.querySelector('.card-zoomed');
            const kwBoxes = [...pop.querySelectorAll('.kw-tip-box')];
            const flavor = pop.querySelector('.s2-flavor');
            const stage = pop.querySelector('.inspect-stage');
            const zr = z.getBoundingClientRect();
            const sr = stage.getBoundingClientRect();
            const kwr = pop.querySelector('.inspect-kw-col').getBoundingClientRect();
            return {
                zoomW: z.offsetWidth,
                zoomH: z.offsetHeight,
                flavorText: flavor ? flavor.textContent.trim() : '',
                kwCount: kwBoxes.length,
                kwTitles: kwBoxes.map(k => k.querySelector('.kw-tip-title')?.textContent?.trim()),
                stageBox: { x: sr.left, y: sr.top, right: sr.right, bottom: sr.bottom },
                zoomBox: { x: zr.left, y: zr.top, right: zr.right, bottom: zr.bottom },
                kwBox: { x: kwr.left, y: kwr.top, right: kwr.right, bottom: kwr.bottom },
                vw: window.innerWidth,
                vh: window.innerHeight,
            };
        }"""
    )
    assert abs(info["zoomW"] - 300.0) < 1.0 and info["zoomH"] >= 427.0, info
    assert info["flavorText"], info
    assert info["kwCount"] >= 2, info
    assert info["stageBox"]["x"] >= 0 and info["stageBox"]["y"] >= 0, info
    assert info["stageBox"]["right"] <= info["vw"] and info["stageBox"]["bottom"] <= info["vh"], info

    full_p = tmp_dir / f"hover_{tag}_full.png"
    page.screenshot(path=str(full_p))
    full_im = Image.open(full_p).convert("RGB")
    return full_im, info


def crop_art_frame_from_card(page, url: str, idx: int, tmp_path: Path, scale: int) -> Image.Image:
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_function("() => document.querySelectorAll('.hand .card').length === 6")
    page.wait_for_timeout(120)
    page.mouse.move(10, 10)
    loc = page.locator(".hand .card").nth(idx)
    loc.evaluate(
        """(el) => {
            el.style.zIndex = '30';
            el.style.setProperty('--rot', '0deg');
            el.style.setProperty('--lift', '0px');
            el.style.transition = 'none';
            el.style.transform = 'none';
        }"""
    )
    page.wait_for_timeout(80)
    fbx = loc.locator(".s2-art-frame").bounding_box()
    assert fbx is not None
    page.screenshot(path=str(tmp_path))
    im = Image.open(tmp_path).convert("RGB")
    return im.crop((
        max(0, int(round(fbx["x"] * scale))),
        max(0, int(round(fbx["y"] * scale))),
        min(im.width, int(round((fbx["x"] + fbx["width"]) * scale))),
        min(im.height, int(round((fbx["y"] + fbx["height"]) * scale))),
    ))


def save_deliverable(img: Image.Image, filename: str) -> Path:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    out_cap = CAPTURES_DIR / filename
    img.save(out_cap, format="PNG")
    shutil.copy2(out_cap, ARTIFACT_DIR / filename)
    print(f"[DELIVERABLE] Saved {filename} ({img.size}) -> {out_cap}", flush=True)
    return out_cap


def build_all_deliverables() -> int:
    tmp_dir = CAPTURES_DIR / "_tmp_v2"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    scale = 2

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE, headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=scale)
        page = context.new_page()

        console_errors: list[str] = []
        page_errors: list[str] = []
        http_errors: list[str] = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        # 1. Audit core routes
        audit_layout = audit_hand(page, f"{BASE_URL}/?v5test=layout")
        audit_swords = audit_hand(page, f"{BASE_URL}/?v5test=swords")
        audit_court = audit_hand(page, f"{BASE_URL}/?v5test=swords_court")
        print("[AUDIT] layout:", json.dumps(audit_layout, ensure_ascii=False), flush=True)
        print("[AUDIT] swords:", json.dumps(audit_swords, ensure_ascii=False), flush=True)
        print("[AUDIT] court:", json.dumps(audit_court, ensure_ascii=False), flush=True)

        assert [c["isSpecialHolo"] for c in audit_layout] == [False, False, False, False, False, True]
        assert [c["holoNodes"] for c in audit_layout] == [0, 0, 0, 0, 0, 3]

        # 2. Capture full table screenshot of ?v5test=layout
        page.goto(f"{BASE_URL}/?v5test=layout", wait_until="networkidle", timeout=30000)
        page.wait_for_function("() => document.querySelectorAll('.hand .card').length === 6")
        page.wait_for_timeout(160)
        page.mouse.move(10, 10)
        page.wait_for_timeout(80)
        table_full_p = tmp_dir / "layout_table.png"
        page.screenshot(path=str(table_full_p))
        table_im = Image.open(table_full_p).convert("RGB")

        # 3. Capture upright 2x individual cards for layout & comparison
        new_crops: dict[str, Image.Image] = {}
        layout_ids = ["sword_02", "sword_05", "sword_10", "sword_page", "sword_king", "deepseek_c08"]
        for i, cid in enumerate(layout_ids):
            new_crops[cid] = crop_card_from_hand(page, f"{BASE_URL}/?v5test=layout", i, tmp_dir / f"new_{cid}.png", scale)

        # Also capture upgraded sword_02+
        sword02_up_crop = crop_card_from_hand(page, f"{BASE_URL}/?v5test=layout&up=1", 0, tmp_dir / "new_sword_02_up.png", scale)

        # 4. Capture 2 hover inspect states (Deliverable 2)
        hover_page_im, hover_page_info = capture_hover_sample(page, f"{BASE_URL}/?v5test=layout", 3, tmp_dir, "page", scale)
        hover_ds_im, hover_ds_info = capture_hover_sample(page, f"{BASE_URL}/?v5test=layout", 5, tmp_dir, "deepseek", scale)
        print("[HOVER] sword_page:", json.dumps(hover_page_info, ensure_ascii=False), flush=True)
        print("[HOVER] deepseek_c08:", json.dumps(hover_ds_info, ensure_ascii=False), flush=True)

        # 5. Capture all 14 Swords + DeepSeek bust art-window crop comparison (?crop=uniform vs calibrated)
        crop_specs = [
            ("sword_01", "宝剑王牌", "swords", 0),
            ("sword_02", "宝剑二", "swords", 1),
            ("sword_03", "宝剑三", "swords_court", 4),
            ("sword_04", "宝剑四", "1", 0),
            ("sword_05", "宝剑五", "swords", 2),
            ("sword_06", "宝剑六", "swords_court", 5),
            ("sword_07", "宝剑七", "swords", 3),
            ("sword_08", "宝剑八", "1", 1),
            ("sword_09", "宝剑九", "1", 3),
            ("sword_10", "宝剑十", "swords", 4),
            ("sword_page", "宝剑侍从", "swords_court", 0),
            ("sword_knight", "宝剑骑士", "swords_court", 1),
            ("sword_queen", "宝剑王后", "swords_court", 2),
            ("sword_king", "宝剑国王", "swords_court", 3),
            ("deepseek_c08", "希望满溢", "swords", 5),
        ]
        # Wait: in mode='1', handIds = ['sword_03', 'sword_06', 'deepseek_c08', 'sword_09', 'grok_c01', 'legend_chariot']
        # So sword_04 and sword_08 are not in mode='1' hand! Let's check: in mode='swords' we have 01,02,05,07,10,deepseek; in swords_court we have page,knight,queen,king,03,06; in mode='1' we have 09.
        # What about sword_04 and sword_08? We can render them or crop via CSS/app.ts OR add ?v5test=swords_extra or read from ?v5test=swords_all!
        # Let's check app.ts: we can support `?v5test=swords_rest` -> ['sword_04', 'sword_08', 'sword_09', 'sword_03', 'sword_06', 'deepseek_c08']!
        crop_pairs: list[tuple[str, str, Image.Image, Image.Image]] = []
        # Update specs for 04 and 08 to use swords_rest
        crop_specs_fixed = [
            ("sword_01", "宝剑王牌", "swords", 0),
            ("sword_02", "宝剑二", "swords", 1),
            ("sword_03", "宝剑三", "swords_court", 4),
            ("sword_04", "宝剑四", "swords_rest", 0),
            ("sword_05", "宝剑五", "swords", 2),
            ("sword_06", "宝剑六", "swords_court", 5),
            ("sword_07", "宝剑七", "swords", 3),
            ("sword_08", "宝剑八", "swords_rest", 1),
            ("sword_09", "宝剑九", "swords_rest", 2),
            ("sword_10", "宝剑十", "swords", 4),
            ("sword_page", "宝剑侍从", "swords_court", 0),
            ("sword_knight", "宝剑骑士", "swords_court", 1),
            ("sword_queen", "宝剑王后", "swords_court", 2),
            ("sword_king", "宝剑国王", "swords_court", 3),
            ("deepseek_c08", "希望满溢", "swords", 5),
        ]
        for cid, cname, mode, idx in crop_specs_fixed:
            uni = crop_art_frame_from_card(page, f"{BASE_URL}/?v5test={mode}&crop=uniform", idx, tmp_dir / f"u_{cid}.png", scale)
            cal = crop_art_frame_from_card(page, f"{BASE_URL}/?v5test={mode}", idx, tmp_dir / f"c_{cid}.png", scale)
            crop_pairs.append((cid, cname, uni, cal))

        assert not console_errors, console_errors
        assert not page_errors, page_errors
        assert not http_errors, http_errors

        context.close()
        browser.close()

    f_t = load_font(22)
    f_s = load_font(14)
    f_l = load_font(15)
    f_c = load_font(13)
    f_xs = load_font(12)

    # ---------------- Deliverable 1: Side-by-side Old vs New Comparison ----------------
    cw_tile, ch_tile = 240, 342
    pair_gap = 12
    col_gap = 28
    pad_x = 30
    cols = 3
    rows = 2
    pair_w = cw_tile * 2 + pair_gap
    d1_w = pad_x * 2 + cols * pair_w + (cols - 1) * col_gap
    block_h = 42 + ch_tile + 22
    d1_h = 88 + rows * block_h + 26 + 24

    d1 = Image.new("RGB", (d1_w, d1_h), (9, 10, 16))
    draw1 = ImageDraw.Draw(d1)
    draw1.text((pad_x, 14), "交付 1 · 新旧卡面版式并排对比图（宝剑二、五、十、侍从 & DeepSeek 大招 + 升级版示例）", fill=(240, 212, 143), font=f_t)
    draw1.text((pad_x, 46), "左：旧版 1A（短名 + 1行压缩效果 + 缺类型/稀有度/元素提示）；右：新版 v2（完整牌名 + 45.8%画窗 + 类型条 + 稀有度宝石 + 3~4行完整高亮描述）", fill=(176, 168, 152), font=f_s)

    for idx, (cid, cname, desc_tag) in enumerate(TARGET_COMPARE_CARDS):
        old_p = OLD_DIR / f"{cid}.png"
        assert old_p.is_file(), f"Missing old baseline {old_p}; run --capture-old-baseline first!"
        old_im = Image.open(old_p).convert("RGB").resize((cw_tile, ch_tile), Image.Resampling.LANCZOS)
        new_im = new_crops[cid].resize((cw_tile, ch_tile), Image.Resampling.LANCZOS)

        col = idx % cols
        row = idx // cols
        x0 = pad_x + col * (pair_w + col_gap)
        y0 = 88 + row * (block_h + 18)

        draw1.text((x0, y0), f"{cname}  ({desc_tag})", fill=(240, 212, 143), font=f_l)
        draw1.text((x0, y0 + 22), "旧版 1A", fill=(160, 152, 138), font=f_xs)
        draw1.text((x0 + cw_tile + pair_gap, y0 + 22), "新版 v2", fill=(124, 212, 239), font=f_xs)
        d1.paste(old_im, (x0, y0 + 40))
        d1.paste(new_im, (x0 + cw_tile + pair_gap, y0 + 40))
        draw1.rectangle([x0 - 1, y0 + 39, x0 + cw_tile, y0 + 40 + ch_tile], outline=(86, 78, 66), width=1)
        draw1.rectangle([x0 + cw_tile + pair_gap - 1, y0 + 39, x0 + pair_w, y0 + 40 + ch_tile], outline=(124, 212, 239), width=1)

    # 6th slot: Upgraded card vs Un-upgraded comparison (sword_02 vs sword_02+)
    x0 = pad_x + 2 * (pair_w + col_gap)
    y0 = 88 + 1 * (block_h + 18)
    base02 = new_crops["sword_02"].resize((cw_tile, ch_tile), Image.Resampling.LANCZOS)
    up02 = sword02_up_crop.resize((cw_tile, ch_tile), Image.Resampling.LANCZOS)
    draw1.text((x0, y0), "升级状态对比（牌名后加「+」并亮绿）", fill=(159, 226, 168), font=f_l)
    draw1.text((x0, y0 + 22), "未升级：宝剑二·双刃守势", fill=(176, 168, 152), font=f_xs)
    draw1.text((x0 + cw_tile + pair_gap, y0 + 22), "已升级：宝剑二·双刃守势+", fill=(159, 226, 168), font=f_xs)
    d1.paste(base02, (x0, y0 + 40))
    d1.paste(up02, (x0 + cw_tile + pair_gap, y0 + 40))
    draw1.rectangle([x0 - 1, y0 + 39, x0 + cw_tile, y0 + 40 + ch_tile], outline=(86, 78, 66), width=1)
    draw1.rectangle([x0 + cw_tile + pair_gap - 1, y0 + 39, x0 + pair_w, y0 + 40 + ch_tile], outline=(159, 226, 168), width=1)

    save_deliverable(d1, OUT_COMPARE)

    # ---------------- Deliverable 2: Hover 2x Zoom + Keyword Tooltip Popover ----------------
    # Crop bottom-center region from the 2880x1800 2x screenshots so zoom card & tooltip read razor sharp
    def crop_hover_region(full_im: Image.Image, info: dict) -> Image.Image:
        sb = info["stageBox"]
        pad = 36
        # Include surrounding hand context & bottom edge
        x1 = max(0, int((sb["x"] - 140) * scale))
        y1 = max(0, int((sb["y"] - 40) * scale))
        x2 = min(full_im.width, int((sb["right"] + 120) * scale))
        y2 = full_im.height
        return full_im.crop((x1, y1, x2, y2))

    crop_h_page = crop_hover_region(hover_page_im, hover_page_info)
    crop_h_ds = crop_hover_region(hover_ds_im, hover_ds_info)
    target_w = 1360
    r_page = crop_h_page.resize((target_w, int(round(crop_h_page.height * target_w / crop_h_page.width))), Image.Resampling.LANCZOS)
    r_ds = crop_h_ds.resize((target_w, int(round(crop_h_ds.height * target_w / crop_h_ds.width))), Image.Resampling.LANCZOS)

    d2_w = target_w + 60
    d2_h = 84 + 28 + r_page.height + 24 + 28 + r_ds.height + 28
    d2 = Image.new("RGB", (d2_w, d2_h), (9, 10, 16))
    draw2 = ImageDraw.Draw(d2)
    draw2.text((30, 14), "交付 2 · 悬停约 2 倍放大（300×428）+ 侧边关键词说明框 + 正位塔罗牌义风味", fill=(240, 212, 143), font=f_t)
    draw2.text((30, 44), "悬停时原卡隐藏防重影，Top Layer 弹出 2× 放大卡（展开完整描述与 1 行正位牌义）并在旁侧动态叠放词条框与元素说明", fill=(176, 168, 152), font=f_s)

    y_cur = 82
    draw2.text((30, y_cur), "样本 A · 悬停「宝剑侍从·风讯追击」（木刻罕见攻击牌 -> 侧弹 连打 / 连击 / 宝剑·风元素）", fill=(124, 212, 239), font=f_l)
    d2.paste(r_page, (30, y_cur + 26))
    draw2.rectangle([29, y_cur + 25, 30 + target_w, y_cur + 26 + r_page.height], outline=(92, 82, 64), width=1)

    y_cur += 26 + r_page.height + 22
    draw2.text((30, y_cur), "样本 B · 悬停「希望满溢」（亮色二次元稀有能力牌 -> 展开 50 字全文 + 星星正位牌义 + 保留实时镭射 + 侧弹 格挡 / 圣杯·水元素）", fill=(240, 212, 143), font=f_l)
    d2.paste(r_ds, (30, y_cur + 26))
    draw2.rectangle([29, y_cur + 25, 30 + target_w, y_cur + 26 + r_ds.height], outline=(92, 82, 64), width=1)

    save_deliverable(d2, OUT_HOVER)

    # ---------------- Deliverable 3: 150x214 Live Hand Table + 1:1 Strips ----------------
    tw = 1220
    th = int(round(table_im.height * (tw / table_im.width)))
    table_r = table_im.resize((tw, th), Image.Resampling.LANCZOS)

    d3_w = 1280
    d3_h = 84 + th + 24 + 26 + 218 + 36
    d3 = Image.new("RGB", (d3_w, d3_h), (9, 10, 16))
    draw3 = ImageDraw.Draw(d3)
    draw3.text((30, 14), "交付 3 · 新版式 150×214 实机手牌图（:8766/?v5test=layout 混排牌桌 + 1:1 真实像素手牌条）", fill=(240, 212, 143), font=f_t)
    draw3.text((30, 44), "下排按游戏实际 150×214 逻辑像素（1:1 原大）展示：覆盖普通/罕见/稀有、技能/攻击/能力、风/水元素、木刻/二次元镭射、升级「+」绿名", fill=(176, 168, 152), font=f_s)

    d3.paste(table_r, (30, 82))
    draw3.rectangle([29, 81, 30 + tw, 82 + th], outline=(92, 82, 64), width=1)

    strip_y = 82 + th + 20
    draw3.text((30, strip_y), "1:1 实机像素（150×214）无旋转单卡检视（含第 7 格升级版「宝剑二·双刃守势+」）", fill=(240, 212, 143), font=f_l)
    strip_cards = [
        ("宝剑二 (普通·技能)", new_crops["sword_02"]),
        ("宝剑二+ (升级版)", sword02_up_crop),
        ("宝剑五 (普通·攻击)", new_crops["sword_05"]),
        ("宝剑十 (普通·攻击)", new_crops["sword_10"]),
        ("宝剑侍从 (罕见·攻击)", new_crops["sword_page"]),
        ("宝剑国王 (稀有·能力)", new_crops["sword_king"]),
        ("希望满溢 (特殊·镭射)", new_crops["deepseek_c08"]),
    ]
    sgap = 22
    sx0 = 30 + (tw - (len(strip_cards) * 154 + (len(strip_cards) - 1) * sgap)) // 2
    for idx, (lbl, c_im) in enumerate(strip_cards):
        c1x = c_im.resize((154, 218), Image.Resampling.LANCZOS)
        cx = sx0 + idx * (154 + sgap)
        draw3.text((cx, strip_y + 24), lbl, fill=(159, 226, 168) if "+" in lbl else (224, 214, 194), font=f_xs)
        d3.paste(c1x, (cx, strip_y + 42))

    save_deliverable(d3, OUT_TABLE)

    # ---------------- Deliverable 4 Appendix: 15-Card New Frame Crop Check ----------------
    aw, ah = 138, 98
    pair_g = 8
    pair_cw = aw * 2 + pair_g
    cg = 22
    rg = 26
    cols4 = 3
    rows4 = 5
    d4_w = 60 + cols4 * pair_cw + (cols4 - 1) * cg
    d4_h = 92 + rows4 * (24 + ah + rg) + 20
    d4 = Image.new("RGB", (d4_w, d4_h), (9, 10, 16))
    draw4 = ImageDraw.Draw(d4)
    f_t4 = load_font(19)
    draw4.text((30, 15), "交付 4 附图 · 14 张宝剑 + DeepSeek 大招在新画窗（138×98 / 45.8%）中的裁切评估", fill=(240, 212, 143), font=f_t4)
    draw4.text((30, 44), "左列：统一 top-18% 裁切（低姿态构图易被截切）；右列：经 registry 逐卡校准 object-position 后的实机画窗效果", fill=(176, 168, 152), font=f_c)

    for idx, (cid, cname, uni, cal) in enumerate(crop_pairs):
        col = idx % cols4
        row = idx // cols4
        x0 = 30 + col * (pair_cw + cg)
        y0 = 90 + row * (24 + ah + rg)
        draw4.text((x0, y0), f"{cname} ({cid})：统一 18%  vs  校准焦点", fill=(240, 212, 143), font=f_xs)
        u_r = uni.resize((aw, ah), Image.Resampling.LANCZOS)
        c_r = cal.resize((aw, ah), Image.Resampling.LANCZOS)
        d4.paste(u_r, (x0, y0 + 20))
        d4.paste(c_r, (x0 + aw + pair_g, y0 + 20))
        draw4.rectangle([x0 - 1, y0 + 19, x0 + aw, y0 + 20 + ah], outline=(110, 96, 78), width=1)
        draw4.rectangle([x0 + aw + pair_g - 1, y0 + 19, x0 + pair_cw, y0 + 20 + ah], outline=(124, 212, 239), width=1)

    save_deliverable(d4, OUT_CROP)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture-old-baseline", action="store_true")
    args = parser.parse_args()
    if args.capture_old_baseline:
        return capture_old_baseline()
    return build_all_deliverables()


if __name__ == "__main__":
    raise SystemExit(main())
