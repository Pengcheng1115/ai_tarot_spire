#!/usr/bin/env python3
"""
v10 Final Live Verification & Deliverable Composer (runs in SYSTEM python).
- Audits http://127.0.0.1:8766/ with 0 console/page/HTTP>=400 errors
- Captures new map screenshots & composes before/after map comparison sheets
- Captures live same-suit normal-enemy battles (enc_act2_swords + enc_act2_cups) confirming distinct enemy sprites + 中文「基础」label
- Audits all card zenith labels (0 BASIC/STATUS/CURSE/TOKEN/ACE/PAGE/KNIGHT/QUEEN/KING)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V10_DIR = ROOT / "美术母版" / "美术收尾_v10"
CAP_DIR = V10_DIR / "captures"
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

SHEET_MAP_COMPARE = V10_DIR / "2026-11-22_新地图实机前后对比.png"
SHEET_MAP_FULL = V10_DIR / "2026-11-22_新地图实机全貌.png"
SHEET_COMBAT_SAME_SUIT = V10_DIR / "2026-11-22_同花色双普通怪实机不撞脸.png"
AUDIT_JSON = V10_DIR / "v10_live_audit.json"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def compose_map_deliverables() -> None:
    b_bot = CAP_DIR / "map_before.png"
    b_mid = CAP_DIR / "map_before_mid.png"
    a_bot = CAP_DIR / "map_after.png"
    a_mid = CAP_DIR / "map_after_mid.png"
    assert b_bot.is_file() and a_bot.is_file() and a_mid.is_file()

    f_t = load_font(26)
    f_s = load_font(15)
    f_lbl = load_font(16)

    # 1) Before / After Comparison (2 rows x 2 cols)
    tw, th = 840, 504  # 16:9.6 (exact 0.525x of 1600x960)
    pad_x, top_y, gap_x, gap_y = 32, 92, 24, 34
    cw = pad_x * 2 + tw * 2 + gap_x
    ch = top_y + (28 + th) * 2 + gap_y + 28
    canvas = Image.new("RGB", (cw, ch), (11, 16, 15))
    d = ImageDraw.Draw(canvas)
    d.text((pad_x, 18), "《AI 塔罗尖塔》新旧地图实机前后对比（暗黑星仪底图显影 + 节点形色分化 + 高对比路线）", fill=(242, 213, 144), font=f_t)
    d.text((pad_x, 54), "1600×960 实机截取：上排为第 1 幕起手视角（第 1–6 层），下排为中上段分支视角（精英/商店/篝火/宝箱/？/星坛）", fill=(180, 192, 188), font=f_s)

    pairs = [
        (0, "改造前 Before · 起手视角（底图偏黑、节点同质）", b_bot, (208, 114, 108), False),
        (1, "改造后 After · 起手视角（星仪清晰、节点一目了然）", a_bot, (124, 224, 168), True),
        (2, "改造前 Before · 中段分支视角（路线与节点类型难分辨）", b_mid if b_mid.is_file() else b_bot, (208, 114, 108), False),
        (3, "改造后 After · 中段分支视角（普通/精英/商店/篝火/宝箱/？形色鲜明）", a_mid, (124, 224, 168), True),
    ]
    for idx, title, p, col, is_new in pairs:
        c, r = idx % 2, idx // 2
        x = pad_x + c * (tw + gap_x)
        y = top_y + r * (28 + th + gap_y)
        d.text((x, y), title, fill=col, font=f_lbl)
        im = ImageOps.contain(Image.open(p).convert("RGB"), (tw, th), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y + 26))
        d.rectangle([x, y + 26, x + tw - 1, y + 26 + th - 1], outline=col, width=2 if is_new else 1)

    canvas.save(SHEET_MAP_COMPARE, format="PNG")

    # 2) New Map Full Showcase
    w2 = 1664
    h2 = 96 + 960 + 28 + 960 + 36
    c2 = Image.new("RGB", (w2, h2), (11, 16, 15))
    d2 = ImageDraw.Draw(c2)
    d2.text((32, 18), "《AI 塔罗尖塔》新版暗黑星仪地图实机全貌（1600×960 原分辨率）", fill=(242, 213, 144), font=f_t)
    d2.text((32, 54), "上：第 1 幕起手视角（含路线悬停高亮演示）；下：第 1 幕中上段高分支路线视角", fill=(180, 192, 188), font=f_s)
    c2.paste(Image.open(a_bot).convert("RGB"), (32, 92))
    d2.rectangle([32, 92, 32 + 1600 - 1, 92 + 960 - 1], outline=(99, 216, 203), width=2)
    c2.paste(Image.open(a_mid).convert("RGB"), (32, 92 + 960 + 28))
    d2.rectangle([32, 92 + 960 + 28, 32 + 1600 - 1, 92 + 960 + 28 + 960 - 1], outline=(214, 178, 103), width=2)
    c2.save(SHEET_MAP_FULL, format="PNG")


def compose_combat_deliverable() -> None:
    s1 = CAP_DIR / "combat_enc_act2_swords.png"
    s2 = CAP_DIR / "combat_enc_act2_cups.png"
    assert s1.is_file() and s2.is_file()

    im1 = Image.open(s1).convert("RGB")
    im2 = Image.open(s2).convert("RGB")
    # Top: full 1600x960 combat screenshot of enc_act2_swords (shows two distinct sword monsters + 中文「基础」手牌 + glm_c08/kimi_c08/kimi_c14)
    # Bottom: cropped stage strip (860x470 centered on player/enemies/labels) of enc_act2_cups confirming second same-suit pair
    crop2 = im2.crop((0, 70, 1600, 620))
    f_t = load_font(26)
    f_s = load_font(15)
    f_lbl = load_font(15)

    w = 1664
    h = 92 + im1.height + 44 + crop2.height + 32
    canvas = Image.new("RGB", (w, h), (11, 16, 15))
    d = ImageDraw.Draw(canvas)
    d.text((32, 18), "《AI 塔罗尖塔》实机战斗验收：同花色双普通怪不再撞脸 + 基础牌中文「基础」标签 + 去字重绘卡面", fill=(242, 213, 144), font=f_t)
    d.text((32, 54), "上方：第 2 幕「惊醒与潜行 (enc_act2_swords)」逆位宝剑四(石棺骑士) vs 逆位宝剑七(潜行双匕贼)，手牌含「基础」与去字重绘 3 张大招", fill=(180, 192, 188), font=f_s)
    canvas.paste(im1, (32, 92))
    d.rectangle([32, 92, 32 + im1.width - 1, 92 + im1.height - 1], outline=(99, 216, 203), width=2)

    y2 = 92 + im1.height + 16
    d.text((32, y2), "补充对照组：第 2 幕「溺水旧梦 (enc_act2_cups)」逆位圣杯五(双角蝠翼魔) vs 逆位圣杯六(旧梦铜镜花蕾木偶) 同场绝不撞脸", fill=(138, 232, 218), font=f_lbl)
    canvas.paste(crop2, (32, y2 + 26))
    d.rectangle([32, y2 + 26, 32 + crop2.width - 1, y2 + 26 + crop2.height - 1], outline=(214, 178, 103), width=1)
    canvas.save(SHEET_COMBAT_SAME_SUIT, format="PNG")


def run_verify() -> int:
    CAP_DIR.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        context = browser.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1)
        page = context.new_page()
        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        # 1. Title screen check (no OBSIDIAN ASTROLABE)
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        title_txt = page.locator("body").inner_text()
        assert "OBSIDIAN ASTROLABE" not in title_txt, "Title screen still contains OBSIDIAN ASTROLABE!"
        title_imgs_ok = page.evaluate("""() => [...document.querySelectorAll('img')].every(im => im.complete && im.naturalWidth > 0)""")
        assert title_imgs_ok, "Broken image on title screen"

        # 2. Map screen verification + screenshots
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".char-col button", timeout=15000)
        page.locator(".char-col button").first.click()
        page.wait_for_selector(".map-node.avail", timeout=15000)
        page.wait_for_function("""() => {
            const bg = document.querySelector('img.map-bg-img');
            const nodes = [...document.querySelectorAll('.map-node img.node-icon-img')];
            return bg && bg.complete && bg.naturalWidth === 1280 && nodes.length > 10 && nodes.every(im => im.complete && im.naturalWidth > 0);
        }""", timeout=15000)
        page.wait_for_timeout(350)

        # Hover an unvisited mid node briefly to show crisp path preview + capture map_after.png
        hover_idx = page.evaluate("""() => {
            const nodes = [...document.querySelectorAll('.map-node:not(.visited)')];
            const cand = nodes.find(n => (n.getAttribute('aria-label') || '').includes('第 3 层')) || nodes.find(n => n.classList.contains('avail'));
            return cand ? [...document.querySelectorAll('.map-node')].indexOf(cand) : -1;
        }""")
        if hover_idx >= 0:
            box = page.locator(".map-node").nth(hover_idx).bounding_box()
            if box:
                page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=4)
                page.wait_for_timeout(180)
        map_audit = page.evaluate("""() => ({
            bgSrc: document.querySelector('img.map-bg-img')?.getAttribute('src'),
            bgSize: [document.querySelector('img.map-bg-img')?.naturalWidth, document.querySelector('img.map-bg-img')?.naturalHeight],
            availCount: document.querySelectorAll('.map-node.avail').length,
            previewPaths: document.querySelectorAll('.map-line.preview-path').length,
            bossText: document.querySelector('.boss-crest-badge')?.textContent?.trim() || '',
            brokenImgs: [...document.querySelectorAll('img')].filter(im => !im.complete || im.naturalWidth === 0).map(im => im.src),
        })""")
        assert map_audit["bgSize"] == [1280, 720], f"Map bg size unexpected: {map_audit}"
        assert "BOSS" not in map_audit["bossText"], f"Boss badge still contains BOSS: {map_audit['bossText']}"
        assert not map_audit["brokenImgs"], f"Broken map images: {map_audit['brokenImgs']}"
        page.screenshot(path=str(CAP_DIR / "map_after.png"))

        # Scroll to ~28% for mid-upper map nodes (elite/shop/campfire/sun/mystery)
        page.mouse.move(8, 8)
        page.evaluate("""() => {
            const sc = document.querySelector('.map-scroll');
            if (sc) sc.scrollTop = Math.max(0, sc.scrollHeight * 0.28);
        }""")
        page.wait_for_timeout(300)
        page.screenshot(path=str(CAP_DIR / "map_after_mid.png"))

        # Test clicking an available node actually enters combat!
        page.evaluate("""() => {
            const sc = document.querySelector('.map-scroll');
            if (sc) sc.scrollTop = sc.scrollHeight;
        }""")
        page.wait_for_timeout(150)
        page.locator(".map-node.avail").first.click()
        page.wait_for_selector(".screen-combat .hand .card", timeout=15000)

        # 3. Same-suit normal monster combats + 中文「基础」 + 3 redrawn cards
        combat_audits = {}
        for enc_id in ("enc_act2_swords", "enc_act2_cups"):
            cards_q = quote("basic_sword_strike,basic_cup_guard,glm_c08,kimi_c08,kimi_c14")
            page.goto(f"{BASE_URL}?prod_preview={cards_q}&enc={enc_id}", wait_until="networkidle", timeout=30000)
            page.wait_for_function("""() => {
                const cards = [...document.querySelectorAll('.hand .card img.s2-art')];
                const enemies = [...document.querySelectorAll('img.enemy-monster-img')];
                return cards.length === 5 && cards.every(i => i.complete && i.naturalWidth > 0)
                    && enemies.length === 2 && enemies.every(i => i.complete && i.naturalWidth > 0);
            }""", timeout=15000)
            page.wait_for_timeout(350)
            ca = page.evaluate("""() => {
                const enemies = [...document.querySelectorAll('.enemy-entity')].map(el => ({
                    name: el.querySelector('.enemy-name')?.textContent?.trim() || '',
                    src: el.querySelector('img.enemy-monster-img')?.getAttribute('src') || '',
                    w: el.querySelector('img.enemy-monster-img')?.naturalWidth || 0,
                    h: el.querySelector('img.enemy-monster-img')?.naturalHeight || 0,
                }));
                const cards = [...document.querySelectorAll('.hand .card')].map(el => ({
                    name: el.querySelector('.s2-name')?.textContent?.trim() || '',
                    zenith: el.querySelector('.s1-zenith')?.textContent?.trim() || '',
                    src: el.querySelector('img.s2-art')?.getAttribute('src') || '',
                }));
                return { enemies, cards };
            }""")
            srcs = [e["src"] for e in ca["enemies"]]
            assert len(srcs) == 2 and len(set(srcs)) == 2, f"{enc_id} enemies still share art: {ca['enemies']}"
            assert all(e["w"] == 512 and e["h"] == 512 for e in ca["enemies"]), f"{enc_id} enemy size != 512x512: {ca['enemies']}"
            assert ca["cards"][0]["zenith"] == "基础" and ca["cards"][1]["zenith"] == "基础", f"Basic label not 中文 基础: {ca['cards'][:2]}"
            page.screenshot(path=str(CAP_DIR / f"combat_{enc_id}.png"))
            combat_audits[enc_id] = ca

        # 4. Audit ALL 193 cards for zero leftover English zenith labels (BASIC/STATUS/CURSE/TOKEN/ACE/PAGE/KNIGHT/QUEEN/KING)
        forbidden_en = {"BASIC", "STATUS", "CURSE", "TOKEN", "ACE", "PAGE", "KNIGHT", "QUEEN", "KING"}
        meta = json.loads((ROOT / "prototype/src/engine/card_meta_1a.json").read_text(encoding="utf-8"))
        all_193 = list(meta.keys())
        bad_zeniths = []
        for i in range(0, len(all_193), 6):
            chunk = all_193[i:i + 6]
            page.goto(f"{BASE_URL}?prod_preview={quote(','.join(chunk))}", wait_until="networkidle", timeout=30000)
            page.wait_for_function(f"() => document.querySelectorAll('.hand .card .s1-zenith').length === {len(chunk)}", timeout=15000)
            zeniths = page.evaluate("() => [...document.querySelectorAll('.hand .card')].map(el => [el.querySelector('.s2-name')?.textContent?.trim(), el.querySelector('.s1-zenith')?.textContent?.trim()])")
            for nm, z in zeniths:
                if z in forbidden_en:
                    bad_zeniths.append((nm, z))
        assert not bad_zeniths, f"Found unlocalized English zenith labels: {bad_zeniths}"

        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP >=400 errors: {http_errors}"

    compose_map_deliverables()
    compose_combat_deliverable()
    AUDIT_JSON.write_text(
        json.dumps(
            {
                "console_errors": console_errors,
                "page_errors": page_errors,
                "http_errors": http_errors,
                "map_audit": map_audit,
                "combat_audits": combat_audits,
                "cards_zenith_checked": len(all_193),
                "bad_zeniths": bad_zeniths,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[VERIFY V10 PASS] 0 errors | 193 card labels checked | map & same-suit combat screenshots saved!")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_verify())
