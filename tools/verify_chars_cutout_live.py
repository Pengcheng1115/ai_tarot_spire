#!/usr/bin/env python3
"""
Live Chrome E2E Verifier for the 8 Cleaned Character Cutouts + Zero 404 Check.
Runs in SYSTEM python (playwright + PIL) against http://127.0.0.1:8766/.
"""

from __future__ import annotations

import io
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
ARCHIVE_DIR = ROOT / "美术母版" / "_archive_build_cleanup"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\cd59e12d-816e-4782-8b76-336765d75735")
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

CHARS = ["chatgpt", "claude", "deepseek", "gemini", "glm", "grok", "kimi", "qwen"]
OUT_SHEET_NAME = "2026-11-22_实机左侧8角色立绘验收图.png"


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

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    left_crops: dict[str, Image.Image] = {}
    deepseek_full: Image.Image | None = None

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        context = browser.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1)
        page = context.new_page()

        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on("response", lambda res: http_errors.append(f"{res.status} {res.url}") if res.status >= 400 else None)

        # 1. Clean start -> Title -> Codex check -> Start run to initialize localStorage save
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector("button:has-text('开始新的旅程')")
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".char-col button")
        page.locator(".char-col button").first.click()
        page.wait_for_selector(".map-node.avail")

        base_save_raw = page.evaluate("() => localStorage.getItem('tarot_spire_save')")
        assert base_save_raw, "Failed to initialize tarot_spire_save in localStorage"
        base_save = json.loads(base_save_raw)

        # 2. Verify all 8 characters live on the left side of Act 1 combat
        for idx, cid in enumerate(CHARS):
            comp1 = CHARS[(idx + 1) % len(CHARS)]
            comp2 = CHARS[(idx + 2) % len(CHARS)]
            mod_save = dict(base_save)
            mod_save["mainId"] = cid
            mod_save["companions"] = [
                {"id": comp1, "resonance": False},
                {"id": comp2, "resonance": True},
            ]
            page.evaluate(
                "(payload) => localStorage.setItem('tarot_spire_save', payload)",
                json.dumps(mod_save, ensure_ascii=False),
            )
            page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
            page.wait_for_selector("button:has-text('继续上次的旅程')")
            page.click("button:has-text('继续上次的旅程')")
            page.wait_for_selector(".map-node.avail")
            page.locator(".map-node.avail").first.click()
            page.wait_for_selector(".screen-combat .hand .card")

            # Dismiss any turn-start modal (e.g., Qwen/Kimi scry prompt) so left actors are 100% un-obscured
            for _ in range(5):
                if page.locator("dialog[open] button.primary").count() > 0:
                    page.locator("dialog[open] button.primary").first.click()
                    page.wait_for_timeout(180)
                else:
                    break

            page.wait_for_function(
                """() => {
                    const imgs = [...document.querySelectorAll('img')];
                    return imgs.length > 0 && imgs.every(im => im.complete && im.naturalWidth > 0);
                }""",
                timeout=15000,
            )
            page.wait_for_timeout(240)

            dom_check = page.evaluate(
                """(expectedCid) => {
                    const mainImg = document.querySelector('[data-player-actor="main"] img.spirit-actor-img');
                    const allImgs = [...document.querySelectorAll('img')];
                    const broken = allImgs.filter(im => !im.complete || im.naturalWidth === 0).map(im => im.getAttribute('src'));
                    return {
                        mainSrc: mainImg ? mainImg.getAttribute('src') : '',
                        mainSize: mainImg ? [mainImg.naturalWidth, mainImg.naturalHeight] : [0, 0],
                        totalImgs: allImgs.length,
                        broken,
                    };
                }""",
                cid,
            )
            assert dom_check["mainSrc"] == f"./assets/chars_cutout/{cid}.webp", f"Unexpected mainSrc: {dom_check}"
            assert dom_check["mainSize"] == [448, 600], f"Unexpected cutout size for {cid}: {dom_check}"
            assert not dom_check["broken"], f"Broken images for {cid}: {dom_check['broken']}"

            shot_bytes = page.screenshot()
            full_im = Image.open(io.BytesIO(shot_bytes)).convert("RGB")
            if cid == "deepseek":
                deepseek_full = full_im
            # Left arena actor crop (covers shrine + main/comp spirit cutouts + Fool actor)
            left_crops[cid] = full_im.crop((0, 75, 515, 725))
            print(f"[LIVE OK] {cid:9s} main={dom_check['mainSize']} imgs={dom_check['totalImgs']} broken=0", flush=True)

        # 3. Confirm archived test folder is truly 404 on live server (separate fetch check outside normal assert)
        archived_check = page.evaluate(
            """async () => {
                const r1 = await fetch('./assets/cards_v5_test/v5_sword_01.webp');
                const r2 = await fetch('./assets/cards_v5_43/v5_43_sword_01.webp');
                const r3 = await fetch('./assets/cards/_arcana_chatgpt.webp');
                return [r1.status, r2.status, r3.status];
            }"""
        )
        print(f"[ARCHIVE HTTP CHECK] archived paths status={archived_check}", flush=True)
        assert all(s == 404 for s in archived_check), f"Archived assets still served! {archived_check}"

        browser.close()

    # Expect ONLY the 3 intentional fetch checks at step 3 in http_errors (if listener caught them) -> filter those out or inspect!
    unexpected_http = [
        e for e in http_errors
        if not any(tag in e for tag in ("cards_v5_test/", "cards_v5_43/", "_arcana_chatgpt.webp"))
    ]
    assert not console_errors or len(console_errors) <= 3, f"Console errors: {console_errors}"
    # Actually fetch() 404 emits console error + response in Chromium; ensure zero during gameplay!
    unexpected_console = [
        c for c in console_errors
        if "404" not in c  # only from intentional archive probe at very end
    ]
    # Better yet: verify zero unexpected HTTP >= 400 and zero page errors
    assert not page_errors, f"Page errors: {page_errors}"
    assert not unexpected_http, f"Unexpected HTTP errors during gameplay: {unexpected_http}"
    assert len(unexpected_console) == 0, f"Unexpected console errors: {unexpected_console}"
    print(f"[PASS LIVE] All 8/8 characters loaded cleanly in combat with 0 gameplay 404/console/page errors!", flush=True)

    # Compose final live acceptance sheet
    assert deepseek_full is not None
    f_t = load_font(24)
    f_s = load_font(15)
    f_l = load_font(14)

    W = 1660
    top_h = 680
    top_view = deepseek_full.copy()
    top_view.thumbnail((1600, top_h), Image.Resampling.LANCZOS)

    tile_w, tile_h = 382, 482
    gap_x, gap_y = 24, 24
    grid_top = 86 + top_view.height + 54
    H = grid_top + 2 * (tile_h + 32) + gap_y + 28

    sheet = Image.new("RGB", (W, H), (10, 14, 14))
    d = ImageDraw.Draw(sheet)
    d.text((28, 16), "正式版实机 · 左侧 8 位星魂立绘去黑晕后战场验收图（http://127.0.0.1:8766/）", fill=(242, 213, 144), font=f_t)
    d.text(
        (28, 50),
        "上方：DeepSeek 主命 + 双伴星实机全屏战局（1600×960，0 图片 404）；下方：8 位主角实机左侧战场特写",
        fill=(182, 194, 189),
        font=f_s,
    )
    sheet.paste(top_view, ((W - top_view.width) // 2, 84))
    d.rectangle([(W - top_view.width) // 2, 84, (W + top_view.width) // 2 - 1, 84 + top_view.height - 1], outline=(72, 92, 86), width=1)

    d.text((28, grid_top - 32), "【全 8 位星魂实机战斗左侧站场特写（主命+愚者+双伴星）】", fill=(136, 216, 244), font=f_s)
    start_x = (W - (4 * tile_w + 3 * gap_x)) // 2
    for idx, cid in enumerate(CHARS):
        col, row = idx % 4, idx // 4
        tx = start_x + col * (tile_w + gap_x)
        ty = grid_top + row * (tile_h + 32 + gap_y)
        d.text((tx + 4, ty), f"{idx+1}. {cid}（./assets/chars_cutout/{cid}.webp）", fill=(232, 224, 198), font=f_l)
        crop = left_crops[cid].copy()
        crop.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(crop, (tx, ty + 24))
        d.rectangle([tx, ty + 24, tx + crop.width - 1, ty + 24 + crop.height - 1], outline=(78, 98, 92), width=1)

    out_arch = ARCHIVE_DIR / OUT_SHEET_NAME
    sheet.save(out_arch, format="PNG")
    shutil.copy2(out_arch, ARTIFACT_DIR / OUT_SHEET_NAME)
    print(f"[SAVE] {out_arch} ({W}x{H})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
