#!/usr/bin/env python3
"""
v5.2 Live :8766 Playwright Capturer for:
  - Deliverable B: 2026-11-21_v5r2_DeepSeek大招全身版vs半身版_150x214实机对比图.png
  - Deliverable C: 2026-11-21_v5r2_新镭射效果_紫青金虹彩多角度对比图.png
  - Updated live tabletop: 2026-11-21_v5r2_150x214实机牌桌更新图.png
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CAPTURES_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "captures"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")
REF_DS = ROOT / "美术母版" / "标准人设参考" / "upload_lite" / "ref_deepseek_mini.jpg"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

URL_FULL = "http://127.0.0.1:8766/?v5test=1&ds=full"
URL_BUST = "http://127.0.0.1:8766/?v5test=1"

DELIV_B_NAME = "2026-11-21_v5r2_DeepSeek大招全身版vs半身版_150x214实机对比图.png"
DELIV_C_NAME = "2026-11-21_v5r2_新镭射效果_紫青金虹彩多角度对比图.png"
DELIV_TABLE_NAME = "2026-11-21_v5r2_150x214实机牌桌更新图.png"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def wait_ready(page, url: str) -> None:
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


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = CAPTURES_DIR / "_tmp_r2"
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

        # 1. Capture FULL-BODY DeepSeek C08 live hand & upright unobstructed card crop
        wait_ready(page, URL_FULL)
        page.mouse.move(20, 20)
        page.wait_for_timeout(150)
        full_shot_p = tmp_dir / "full_table.png"
        page.screenshot(path=str(full_shot_p))
        hand_box_full = page.locator(".hand").bounding_box()

        page.locator(".hand .card").nth(2).evaluate(
            """(el) => {
                el.style.zIndex = '30';
                el.style.setProperty('--rot', '0deg');
                el.style.setProperty('--lift', '0px');
            }"""
        )
        page.wait_for_timeout(200)
        full_up_p = tmp_dir / "full_upright.png"
        page.screenshot(path=str(full_up_p))
        full_up_box = page.locator(".hand .card").nth(2).bounding_box()

        # 2. Capture BUST DeepSeek C08 + SWORD_09_V2 live tabletop & audit
        wait_ready(page, URL_BUST)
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
        print("[AUDIT] v5.2 hand:", json.dumps(audit, ensure_ascii=False), flush=True)
        for item in audit:
            assert abs(item["width"] - 150.0) < 0.6 and abs(item["height"] - 214.0) < 0.6, item
            assert item["chamberH"] == 58 and not item["overflow"] and item["naturalSize"][0] > 0, item
        assert "v5_sword_09_v2.webp" in audit[3]["src"], audit[3]
        assert "v5_deepseek_c08_bust.webp" in audit[2]["src"], audit[2]

        page.mouse.move(20, 20)
        page.wait_for_timeout(160)
        bust_shot_p = CAPTURES_DIR / DELIV_TABLE_NAME
        page.screenshot(path=str(bust_shot_p))
        shutil.copy2(bust_shot_p, ARTIFACT_DIR / DELIV_TABLE_NAME)
        bust_ds_box = page.locator(".hand .card").nth(2).bounding_box()
        hand_box_bust = page.locator(".hand").bounding_box()

        # Also isolate upright unobstructed 150x214 DeepSeek bust card (before Deliverable C resets page)
        page.locator(".hand .card").nth(2).evaluate(
            """(el) => {
                el.style.zIndex = '30';
                el.style.setProperty('--rot', '0deg');
                el.style.setProperty('--lift', '0px');
            }"""
        )
        page.wait_for_timeout(200)
        bust_up_p = tmp_dir / "bust_upright.png"
        page.screenshot(path=str(bust_up_p))
        bust_up_box = page.locator(".hand .card").nth(2).bounding_box()

        # Reload cleanly before Deliverable C holographic multi-angle captures
        wait_ready(page, URL_BUST)
        bust_ds_box = page.locator(".hand .card").nth(2).bounding_box()

        # Compose Deliverable B: Full-body vs Bust Live 150x214 Comparison
        im_full = Image.open(full_shot_p).convert("RGB")
        im_bust = Image.open(bust_shot_p).convert("RGB")
        im_full_up = Image.open(full_up_p).convert("RGB")
        im_bust_up = Image.open(bust_up_p).convert("RGB")

        def crop_css(im_src: Image.Image, bx: dict, px: int = 0, py: int = 0, pw: int = 0, ph: int = 0) -> Image.Image:
            return im_src.crop((
                max(0, int(round((bx["x"] - px) * scale))),
                max(0, int(round((bx["y"] - py) * scale))),
                min(im_src.width, int(round((bx["x"] + bx["width"] + pw) * scale))),
                min(im_src.height, int(round((bx["y"] + bx["height"] + ph) * scale))),
            ))

        card_full_1x = crop_css(im_full_up, full_up_box, 4, 4, 4, 4).resize((300, 428), Image.Resampling.LANCZOS)
        card_bust_1x = crop_css(im_bust_up, bust_up_box, 4, 4, 4, 4).resize((300, 428), Image.Resampling.LANCZOS)
        # 1:1 native 150x214 pair (no rotation, zero overlap!)
        card_full_native = crop_css(im_full_up, full_up_box, 2, 2, 2, 2).resize((154, 218), Image.Resampling.LANCZOS)
        card_bust_native = crop_css(im_bust_up, bust_up_box, 2, 2, 2, 2).resize((154, 218), Image.Resampling.LANCZOS)
        strip_full = crop_css(im_full, hand_box_full, 0, 4, 0, 8)
        strip_bust = crop_css(im_bust, hand_box_bust, 0, 4, 0, 8)
        strip_w = 1080
        strip_h = int(round(strip_full.height * (strip_w / strip_full.width)))
        strip_full_r = strip_full.resize((strip_w, strip_h), Image.Resampling.LANCZOS)
        strip_bust_r = strip_bust.resize((strip_w, strip_h), Image.Resampling.LANCZOS)

        cw = 1140
        ch = 84 + 28 + strip_h + 22 + 28 + strip_h + 32 + 462 + 30
        b_canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
        bd = ImageDraw.Draw(b_canvas)
        f_t = load_font(22)
        f_s = load_font(14)
        f_l = load_font(15)

        bd.text((30, 16), "DeepSeek 大招（希望满溢）全身版 vs 半身特写版 · 150×214 实机牌桌对比", fill=(240, 212, 143), font=f_t)
        bd.text((30, 46), "半身版人物占画面约 65%–70%，150×214 下脸部五官、发箍、鲸鳍耳、蝴蝶结与右侧青边分叉鲸尾清晰可辨（裙摆下方鲸徽因半身特写自然退入底栏黑底）", fill=(176, 168, 152), font=f_s)

        y = 84
        bd.text((30, y), "A. 旧全身版实机 6 牌手牌区（人物占比偏小，五官仅约十余像素）", fill=(192, 186, 174), font=f_l)
        b_canvas.paste(strip_full_r, (30, y + 26))
        bd.rectangle([30, y + 26, 30 + strip_w - 1, y + 26 + strip_h - 1], outline=(88, 78, 60), width=1)
        y += 26 + strip_h + 18

        bd.text((30, y), "B. v5.2 半身版 + 2剑宝剑九 实机 6 牌手牌区（人物主体占画面 60%+，主副层级更扎实）", fill=(240, 212, 143), font=f_l)
        b_canvas.paste(strip_bust_r, (30, y + 26))
        bd.rectangle([30, y + 26, 30 + strip_w - 1, y + 26 + strip_h - 1], outline=(214, 178, 103), width=2)
        y += 26 + strip_h + 26

        # Bottom comparisons: 1:1 native pair + 2x detail pair + char sheet ref
        bd.text((30, y), "1:1 实机 (150×214) 全身 / 半身对比", fill=(224, 218, 206), font=f_l)
        b_canvas.paste(card_full_native, (30, y + 28))
        b_canvas.paste(card_bust_native, (202, y + 28))
        bd.text((386, y), "2× 细节对比：旧全身版", fill=(180, 174, 162), font=f_l)
        b_canvas.paste(card_full_1x, (386, y + 28))
        bd.text((706, y), "2× 细节对比：v5.2 半身特写版（保留角纹）", fill=(240, 212, 143), font=f_l)
        b_canvas.paste(card_bust_1x, (706, y + 28))
        # Also tuck mini ref right under 1:1 pair
        ref_sm = ImageOps.contain(Image.open(REF_DS).convert("RGB"), (140, 190), Image.Resampling.LANCZOS)
        bd.text((30, y + 262), "标准人设参考 (ref_deepseek_mini)", fill=(166, 158, 144), font=f_s)
        b_canvas.paste(ref_sm, (110, y + 284))

        out_b = CAPTURES_DIR / DELIV_B_NAME
        b_canvas.save(out_b, format="PNG")
        shutil.copy2(out_b, ARTIFACT_DIR / DELIV_B_NAME)
        print(f"[OK] Deliverable B saved: {out_b} ({b_canvas.size})", flush=True)

        # 3. Capture Deliverable C: New Purple/Cyan/Gold Holo Multi-Angle Showcase (on bust version)
        ds_loc = page.locator(".hand .card").nth(2)
        sw9_loc = page.locator(".hand .card").nth(3)

        page.mouse.move(20, 20)
        page.wait_for_timeout(150)
        c_s0 = tmp_dir / "c0.png"
        page.screenshot(path=str(c_s0))
        panels = [{
            "label": "1. 半身大招静置态（零白膜 · 原始饱和度）",
            "sub": "hs=low | 面部与底栏纯黑零遮挡",
            "shot": c_s0,
            "box": bust_ds_box,
        }]

        page.mouse.move(bust_ds_box["x"] + bust_ds_box["width"] * 0.5, bust_ds_box["y"] + bust_ds_box["height"] * 0.35, steps=6)
        page.wait_for_timeout(200)
        ds_lift = ds_loc.bounding_box()

        angles = [
            ("2. 左上斜扫（紫/青/金强虹彩 + 左上金边高光）", 0.14, 0.18),
            ("3. 右上斜扫（虹彩斜向迁移 + 右上金边高光）", 0.86, 0.18),
            ("4. 左下斜扫（白光减半不洗淡 · 底部文字零干扰）", 0.16, 0.78),
            ("5. 右下斜扫（紫青金边角闪烁 · 脸部高清通透）", 0.86, 0.78),
        ]
        for idx_a, (lbl, fx, fy) in enumerate(angles, start=1):
            tx = ds_lift["x"] + ds_lift["width"] * fx
            ty = ds_lift["y"] + ds_lift["height"] * fy
            page.mouse.move(tx, ty, steps=8)
            page.wait_for_timeout(160)
            tel = ds_loc.evaluate(
                """(el) => ({
                    rx: el.style.getPropertyValue('--rx'),
                    ry: el.style.getPropertyValue('--ry'),
                    mx: el.style.getPropertyValue('--mx'),
                    my: el.style.getPropertyValue('--my'),
                    ang: el.style.getPropertyValue('--holo-angle'),
                    transform: getComputedStyle(el).transform
                })"""
            )
            assert "matrix3d" in tel["transform"], tel
            sp = tmp_dir / f"c{idx_a}.png"
            page.screenshot(path=str(sp))
            panels.append({
                "label": lbl,
                "sub": f"rx={tel['rx']} ry={tel['ry']} | mx={tel['mx']} my={tel['my']} | ang={tel['ang']}",
                "shot": sp,
                "box": ds_lift,
            })

        # Panel 6: Control matte sword_09_v2 (new 2-sword card hovered!)
        sw9_rest = sw9_loc.bounding_box()
        page.mouse.move(sw9_rest["x"] + sw9_rest["width"] * 0.80, sw9_rest["y"] + sw9_rest["height"] * 0.24, steps=10)
        page.wait_for_timeout(200)
        sw9_lift = sw9_loc.bounding_box()
        sw9_tel = sw9_loc.evaluate(
            """(el) => ({
                isHolo: el.classList.contains('is-special-holo'),
                holoCount: el.querySelectorAll('.holo-foil, .holo-sheen, .holo-gold-edge').length,
                transform: getComputedStyle(el).transform
            })"""
        )
        assert not sw9_tel["isHolo"] and sw9_tel["holoCount"] == 0 and "matrix3d" not in sw9_tel["transform"], sw9_tel
        c_s5 = tmp_dir / "c5.png"
        page.screenshot(path=str(c_s5))
        panels.append({
            "label": "6. 对照组：新版宝剑九 (<=2剑 · 纯哑光零镭射)",
            "sub": f"isSpecialHolo={sw9_tel['isHolo']} | holoNodes={sw9_tel['holoCount']} | matrix=2D",
            "shot": c_s5,
            "box": sw9_lift,
        })

        cw_c = 3 * 390 + 2 * 24 + 56
        ch_c = 84 + 2 * (444 + 52) + 28 + 24
        c_canvas = Image.new("RGB", (cw_c, ch_c), (9, 10, 16))
        cd = ImageDraw.Draw(c_canvas)
        cd.text((28, 16), "v5.2 新版实时镭射对比：白色扫光减半 × 紫/青/金虹彩加强 × 面部/底栏强保护", fill=(240, 212, 143), font=f_t)
        cd.text((28, 46), "高饱和紫/青/金棱镜主要落在星空背景与金边上；半身人物五官（居中60%+）与下方文字清晰不被白膜洗淡；宝剑九新版纯哑光 2 剑对照", fill=(176, 168, 152), font=load_font(12))

        for idx, p_info in enumerate(panels):
            im = Image.open(p_info["shot"]).convert("RGB")
            bx = p_info["box"]
            px0 = max(0, int(round((bx["x"] - 44) * scale)))
            py0 = max(0, int(round((bx["y"] - 16) * scale)))
            px1 = min(im.width, int(round((bx["x"] + bx["width"] + 44) * scale)))
            py1 = min(im.height, int(round((bx["y"] + bx["height"] + 20) * scale)))
            tile = im.crop((px0, py0, px1, py1)).resize((390, 444), Image.Resampling.LANCZOS)
            col = idx % 3
            row = idx // 3
            x = 28 + col * (390 + 24)
            y = 84 + row * (444 + 52 + 24)
            cd.text((x + 2, y), p_info["label"], fill=(240, 212, 143) if idx != 5 else (124, 212, 239), font=f_l)
            cd.text((x + 2, y + 22), p_info["sub"], fill=(166, 158, 144), font=load_font(12))
            c_canvas.paste(tile, (x, y + 44))
            cd.rectangle([x, y + 44, x + 389, y + 44 + 443], outline=(214, 178, 103) if idx != 5 else (92, 82, 64), width=2)

        out_c = CAPTURES_DIR / DELIV_C_NAME
        c_canvas.save(out_c, format="PNG")
        shutil.copy2(out_c, ARTIFACT_DIR / DELIV_C_NAME)
        print(f"[OK] Deliverable C saved: {out_c} ({c_canvas.size})", flush=True)

        assert not console_errors, console_errors
        assert not page_errors, page_errors
        assert not http_errors, http_errors

        context.close()
        browser.close()
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
