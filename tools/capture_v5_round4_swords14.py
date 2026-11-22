#!/usr/bin/env python3
"""
v5.4 Live :8766 Playwright Capturer for Deliverable 2:
  - 2026-11-21_v5r4_宝剑新版_150x214实机手牌图.png
Audits & captures BOTH:
  - ?v5test=swords      -> [sword_01, sword_02, sword_05, sword_07, sword_10, deepseek_c08]
  - ?v5test=swords_court -> [sword_page, sword_knight, sword_queen, sword_king, sword_03, sword_06]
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
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

URL_SWORDS = "http://127.0.0.1:8766/?v5test=swords"
URL_COURT = "http://127.0.0.1:8766/?v5test=swords_court"
OUT_NAME = "2026-11-21_v5r4_宝剑新版_150x214实机手牌图.png"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def capture_batch(page, url: str, tmp_dir: Path, tag: str, scale: int) -> tuple[Image.Image, list[Image.Image], list[dict]]:
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_function(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            if (cards.length !== 6) return false;
            const imgs = [...document.querySelectorAll('.hand .card img.s1-art')];
            return imgs.length === 6 && imgs.every(im => im.complete && im.naturalWidth > 0);
        }""",
        timeout=15000,
    )
    page.wait_for_timeout(200)
    page.mouse.move(20, 20)
    page.wait_for_timeout(150)

    audit = page.evaluate(
        """() => [...document.querySelectorAll('.hand .card')].map((el, idx) => {
            const cs = getComputedStyle(el);
            const chamber = el.querySelector('.s1-chamber');
            const art = el.querySelector('img.s1-art');
            const name = el.querySelector('.s1-name');
            const desc = el.querySelector('.s1-desc-1a');
            return {
                idx,
                name: name ? name.textContent.trim() : '',
                width: parseFloat(cs.width),
                height: parseFloat(cs.height),
                chamberH: chamber ? chamber.offsetHeight : 0,
                isSpecialHolo: el.classList.contains('is-special-holo'),
                holoNodes: el.querySelectorAll('.holo-foil, .holo-sheen, .holo-gold-edge').length,
                src: art ? art.getAttribute('src') : '',
                naturalSize: art ? [art.naturalWidth, art.naturalHeight] : [0, 0],
                overflow: (name && name.scrollWidth > name.clientWidth + 1) || (desc && desc.scrollHeight > desc.clientHeight + 2),
            };
        })"""
    )
    print(f"[AUDIT] {tag}:", json.dumps(audit, ensure_ascii=False), flush=True)
    for item in audit:
        assert abs(item["width"] - 150.0) < 0.6 and abs(item["height"] - 214.0) < 0.6, item
        assert item["chamberH"] == 58 and not item["overflow"] and item["naturalSize"][0] > 0, item

    full_p = tmp_dir / f"{tag}_table.png"
    page.screenshot(path=str(full_p))

    crops: list[Image.Image] = []
    for idx in range(6):
        page.goto(url, wait_until="networkidle", timeout=30000)
        page.wait_for_function("() => document.querySelectorAll('.hand .card').length === 6")
        page.wait_for_timeout(100)
        page.locator(".hand .card").nth(idx).evaluate(
            """(el) => {
                el.style.zIndex = '30';
                el.style.setProperty('--rot', '0deg');
                el.style.setProperty('--lift', '0px');
            }"""
        )
        page.wait_for_timeout(160)
        bx = page.locator(".hand .card").nth(idx).bounding_box()
        sp = tmp_dir / f"{tag}_c{idx}.png"
        page.screenshot(path=str(sp))
        im = Image.open(sp).convert("RGB")
        crop = im.crop((
            max(0, int(round((bx["x"] - 2) * scale))),
            max(0, int(round((bx["y"] - 2) * scale))),
            min(im.width, int(round((bx["x"] + bx["width"] + 2) * scale))),
            min(im.height, int(round((bx["y"] + bx["height"] + 2) * scale))),
        )).resize((154, 218), Image.Resampling.LANCZOS)
        crops.append(crop)

    return Image.open(full_p).convert("RGB"), crops, audit


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = CAPTURES_DIR / "_tmp_r4"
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

        table_a, crops_a, audit_a = capture_batch(page, URL_SWORDS, tmp_dir, "swords", scale)
        _, crops_b, audit_b = capture_batch(page, URL_COURT, tmp_dir, "court", scale)

        assert [c["isSpecialHolo"] for c in audit_a] == [False, False, False, False, False, True], audit_a
        assert [c["isSpecialHolo"] for c in audit_b] == [False, False, False, False, False, False], audit_b
        for fn, a in zip(["v5_sword_01.webp", "v5_sword_02.webp", "v5_sword_05.webp", "v5_sword_07.webp", "v5_sword_10.webp"], audit_a[:5]):
            assert fn in a["src"], a
        for fn, b in zip(["v5_sword_page.webp", "v5_sword_knight.webp", "v5_sword_queen.webp", "v5_sword_king.webp", "v5_sword_03.webp", "v5_sword_06.webp"], audit_b):
            assert fn in b["src"], b

        assert not console_errors, console_errors
        assert not page_errors, page_errors
        assert not http_errors, http_errors

        context.close()
        browser.close()

    tw = 1160
    th = int(round(table_a.height * (tw / table_a.width)))
    table_r = table_a.resize((tw, th), Image.Resampling.LANCZOS)

    cw = 1220
    ch = 78 + th + 24 + 28 + 250 + 26 + 250 + 28
    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    d = ImageDraw.Draw(canvas)
    f_t = load_font(22)
    f_s = load_font(14)
    f_l = load_font(15)
    f_c = load_font(13)

    d.text((30, 14), "v5.4 宝剑新绘 9 卡实机手牌图（150×214 全真像素）：含牌桌混排 + 全新 9 张 + 基准 3/6 无遮挡对照", fill=(240, 212, 143), font=f_t)
    d.text((30, 44), "全部 14 张宝剑严格哑光无闪光（0 悬浮贴纸、0 漩涡油画感），统一金框与底栏 58px 齐平，与亮色特殊大招《希望满溢》协调共处", fill=(176, 168, 152), font=f_s)

    canvas.paste(table_r, (30, 78))
    d.rectangle([30, 78, 30 + tw - 1, 78 + th - 1], outline=(92, 82, 64), width=1)

    gap = 46
    x_start = 30 + (tw - (6 * 154 + 5 * gap)) // 2

    y1 = 78 + th + 20
    d.text((30, y1), "Row A · 1:1 实机 (150×214)：王牌 / 宝剑 2 / 宝剑 5 / 宝剑 7(布包) / 宝剑 10(断剑无血) × 希望满溢", fill=(240, 212, 143), font=f_l)
    lbl_a = ["王牌 (新绘)", "宝剑二 (新绘)", "宝剑五 (新绘)", "宝剑七 (布包新)", "宝剑十 (断剑新)", "希望满溢 (特殊)"]
    for idx, (crop, lbl) in enumerate(zip(crops_a, lbl_a)):
        cx = x_start + idx * (154 + gap)
        d.text((cx, y1 + 26), lbl, fill=(240, 212, 143) if idx < 5 else (124, 212, 239), font=f_c)
        canvas.paste(crop, (cx, y1 + 46))

    y2 = y1 + 46 + 218 + 20
    d.text((30, y2), "Row B · 1:1 实机 (150×214)：宝剑侍从 / 宝剑骑士 / 宝剑王后 / 宝剑国王 × 风格标杆（宝剑 3 / 宝剑 6）", fill=(240, 212, 143), font=f_l)
    lbl_b = ["侍从 (新绘)", "骑士 (新绘)", "王后 (新绘)", "国王 (新绘)", "宝剑三 (标杆)", "宝剑六 (标杆)"]
    for idx, (crop, lbl) in enumerate(zip(crops_b, lbl_b)):
        cx = x_start + idx * (154 + gap)
        d.text((cx, y2 + 26), lbl, fill=(240, 212, 143) if idx < 4 else (124, 212, 239), font=f_c)
        canvas.paste(crop, (cx, y2 + 46))

    out_cap = CAPTURES_DIR / OUT_NAME
    canvas.save(out_cap, format="PNG")
    shutil.copy2(out_cap, ARTIFACT_DIR / OUT_NAME)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"[OK] Deliverable 2 saved: {out_cap} ({canvas.size})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
