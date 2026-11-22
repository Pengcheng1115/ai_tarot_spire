#!/usr/bin/env python3
"""
v5.3 Live :8766 Playwright Capturer for Deliverable 2:
  - 2026-11-21_v5r3_宝剑五卡与特殊牌_150x214实机手牌图.png
Loads http://127.0.0.1:8766/?v5test=swords showing the 6-card hand:
  [sword_03, sword_04, sword_06, sword_08, sword_09, deepseek_c08]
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
URL = "http://127.0.0.1:8766/?v5test=swords"

OUT_NAME = "2026-11-21_v5r3_宝剑五卡与特殊牌_150x214实机手牌图.png"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = CAPTURES_DIR / "_tmp_r3"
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

        page.goto(URL, wait_until="networkidle", timeout=30000)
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
        print("[AUDIT] v5.3 swords hand:", json.dumps(audit, ensure_ascii=False), flush=True)
        for item in audit:
            assert abs(item["width"] - 150.0) < 0.6 and abs(item["height"] - 214.0) < 0.6, item
            assert item["chamberH"] == 58 and not item["overflow"] and item["naturalSize"][0] > 0, item
        assert [c["isSpecialHolo"] for c in audit] == [False, False, False, False, False, True], audit
        assert "v5_sword_04_tomb.webp" in audit[1]["src"], audit[1]
        assert "v5_sword_08_cage.webp" in audit[3]["src"], audit[3]
        assert "v5_sword_09_shadow.webp" in audit[4]["src"], audit[4]

        full_shot_p = tmp_dir / "swords_table.png"
        page.screenshot(path=str(full_shot_p))
        hand_box = page.locator(".hand").bounding_box()

        # Also capture unobstructed 1:1 upright single cards for crisp bottom inspect strip
        card_upright_crops: list[Image.Image] = []
        for idx in range(6):
            page.goto(URL, wait_until="networkidle", timeout=30000)
            page.wait_for_function("() => document.querySelectorAll('.hand .card').length === 6")
            page.wait_for_timeout(120)
            page.locator(".hand .card").nth(idx).evaluate(
                """(el) => {
                    el.style.zIndex = '30';
                    el.style.setProperty('--rot', '0deg');
                    el.style.setProperty('--lift', '0px');
                }"""
            )
            page.wait_for_timeout(180)
            bx = page.locator(".hand .card").nth(idx).bounding_box()
            sp = tmp_dir / f"card_{idx}.png"
            page.screenshot(path=str(sp))
            im = Image.open(sp).convert("RGB")
            crop = im.crop((
                max(0, int(round((bx["x"] - 2) * scale))),
                max(0, int(round((bx["y"] - 2) * scale))),
                min(im.width, int(round((bx["x"] + bx["width"] + 2) * scale))),
                min(im.height, int(round((bx["y"] + bx["height"] + 2) * scale))),
            )).resize((154, 218), Image.Resampling.LANCZOS)
            card_upright_crops.append(crop)

        assert not console_errors, console_errors
        assert not page_errors, page_errors
        assert not http_errors, http_errors

        context.close()
        browser.close()

    # Compose clean showcase: full tabletop (top) + native 1:1 150x214 unobstructed row (bottom)
    im_table = Image.open(full_shot_p).convert("RGB")
    tw = 1160
    th = int(round(im_table.height * (tw / im_table.width)))
    im_table_r = im_table.resize((tw, th), Image.Resampling.LANCZOS)

    cw = 1220
    ch = 78 + th + 28 + 260 + 24
    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    d = ImageDraw.Draw(canvas)
    f_t = load_font(22)
    f_s = load_font(14)
    f_l = load_font(15)

    d.text((30, 14), "v5.3 宝剑重设计 150×214 实机手牌图：宝剑 3 / 4(墓雕) / 6 / 8(影笼) / 9(窗影) × 希望满溢", fill=(240, 212, 143), font=f_t)
    d.text((30, 44), "所有 5 张宝剑牌严格纯哑光且零悬浮阵列（4/8/9 无实体剑亦能借右上宝剑角标与影子/墓雕意象清晰辨识），与亮色半身特殊牌共框协调", fill=(176, 168, 152), font=f_s)

    canvas.paste(im_table_r, (30, 78))
    d.rectangle([30, 78, 30 + tw - 1, 78 + th - 1], outline=(92, 82, 64), width=1)

    y2 = 78 + th + 22
    d.text((30, y2), "1:1 实机原始像素尺寸（150×214，垂直摆正无邻牌遮挡对比）", fill=(240, 212, 143), font=f_l)
    gap = 46
    x_start = 30 + (tw - (6 * 154 + 5 * gap)) // 2
    labels = ["宝剑三 (保留)", "宝剑四 (墓雕新)", "宝剑六 (标杆)", "宝剑八 (影笼新)", "宝剑九 (窗影新)", "希望满溢 (特殊)"]
    for idx, (crop, lbl) in enumerate(zip(card_upright_crops, labels)):
        cx = x_start + idx * (154 + gap)
        d.text((cx, y2 + 28), lbl, fill=(240, 212, 143) if idx in (1, 3, 4) else (188, 182, 170), font=load_font(13))
        canvas.paste(crop, (cx, y2 + 50))

    out_cap = CAPTURES_DIR / OUT_NAME
    canvas.save(out_cap, format="PNG")
    shutil.copy2(out_cap, ARTIFACT_DIR / OUT_NAME)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"[OK] Deliverable 2 saved: {out_cap} ({canvas.size})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
