#!/usr/bin/env python3
"""
v5 Tiered Art & Real-Time Holographic Foil Playwright Verifier + Capturer.
Produces:
  - Deliverable 2: 2026-11-21_v5_150x214实机牌桌特殊牌与公共牌混排图.png
  - Deliverable 3A: 2026-11-21_v5_特殊牌实时镭射多角度截图对照.png
  - Deliverable 3B: v5_特殊牌实时镭射3D倾斜实录.webm
"""

from __future__ import annotations

import json
import math
import shutil
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CAPTURES_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "captures"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")
URL = "http://127.0.0.1:8766/?v5test=1"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

FFMPEG_EXE = r"C:\Users\82362\.agent-reach\tools\ffmpeg\bin\ffmpeg.exe"
DELIV_2_NAME = "2026-11-21_v5_150x214实机牌桌特殊牌与公共牌混排图.png"
DELIV_3A_NAME = "2026-11-21_v5_特殊牌实时镭射多角度截图对照.png"
DELIV_3B_NAME = "v5_特殊牌实时镭射3D倾斜实录.webm"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def wait_for_v5_tabletop(page) -> None:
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


def collect_dom_audit(page) -> dict:
    return page.evaluate(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            return cards.map((el, idx) => {
                const cs = getComputedStyle(el);
                const chamber = el.querySelector('.s1-chamber');
                const name = el.querySelector('.s1-name');
                const desc = el.querySelector('.s1-desc-1a');
                const art = el.querySelector('img.s1-art');
                return {
                    idx,
                    name: name ? name.textContent.trim() : '',
                    width: parseFloat(cs.width),
                    height: parseFloat(cs.height),
                    isSpecialHolo: el.classList.contains('is-special-holo'),
                    holoNodes: el.querySelectorAll('.holo-foil, .holo-sheen, .holo-gold-edge').length,
                    src: art ? art.getAttribute('src') : '',
                    naturalSize: art ? [art.naturalWidth, art.naturalHeight] : [0, 0],
                    chamberH: chamber ? chamber.offsetHeight : 0,
                    nameOverflow: name ? name.scrollWidth > name.clientWidth + 1 : false,
                    descOverflow: desc ? desc.scrollHeight > desc.clientHeight + 2 : false,
                    borderColor: cs.borderColor,
                };
            });
        }"""
    )


def crop_card_view(full_shot: Path, box: dict, pad_x: int = 58, pad_top: int = 54, pad_bot: int = 40) -> Image.Image:
    im = Image.open(full_shot).convert("RGB")
    x0 = max(0, int(round(box["x"] - pad_x)))
    y0 = max(0, int(round(box["y"] - pad_top)))
    x1 = min(im.width, int(round(box["x"] + box["width"] + pad_x)))
    y1 = min(im.height, int(round(box["y"] + box["height"] + pad_bot)))
    return im.crop((x0, y0, x1, y1))


def capture_stills_and_audit(p) -> dict:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = CAPTURES_DIR / "_tmp_shots"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    browser = p.chromium.launch(executable_path=CHROME_EXE, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    page = context.new_page()

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    wait_for_v5_tabletop(page)
    audit = collect_dom_audit(page)
    print("[AUDIT] Hand cards:", json.dumps(audit, ensure_ascii=False), flush=True)

    # Assert strict layout invariants
    assert len(audit) == 6, f"Expected 6 hand cards, got {len(audit)}"
    for item in audit:
        assert abs(item["width"] - 150.0) < 0.6 and abs(item["height"] - 214.0) < 0.6, f"Bad card dimensions: {item}"
        assert item["naturalSize"][0] > 0, f"Broken image on {item}"
        assert not item["nameOverflow"] and not item["descOverflow"], f"Text overflow on {item}"
    assert [c["isSpecialHolo"] for c in audit] == [False, False, True, False, False, True], audit
    assert [c["holoNodes"] for c in audit] == [0, 0, 3, 0, 0, 3], audit

    # Deliverable 2: Neutral 150x214 live tabletop capture
    page.mouse.move(20, 20)
    page.wait_for_timeout(160)
    d2_path = CAPTURES_DIR / DELIV_2_NAME
    page.screenshot(path=str(d2_path))
    shutil.copy2(d2_path, ARTIFACT_DIR / DELIV_2_NAME)
    print(f"[OK] Deliverable 2 saved: {d2_path}", flush=True)

    # Deliverable 3A: 6-angle multi-state grid (5 on deepseek_c08 + 1 matte sword_06 control)
    ds_loc = page.locator(".hand .card").nth(2)
    sw6_loc = page.locator(".hand .card").nth(1)

    ds_rest_box = ds_loc.bounding_box()
    page.mouse.move(20, 20)
    page.wait_for_timeout(140)
    shot0 = tmp_dir / "s0.png"
    page.screenshot(path=str(shot0))
    panels = [{
        "label": "1. deepseek_c08 静置态（无偏斜 / 亮度参考）",
        "sub": "mx=50% my=50% | transform=2D rest",
        "crop": crop_card_view(shot0, ds_rest_box),
    }]

    # Hover center first so hover lift stabilizes, then capture 4 distinct tilt angles
    page.mouse.move(ds_rest_box["x"] + ds_rest_box["width"] * 0.5, ds_rest_box["y"] + ds_rest_box["height"] * 0.35, steps=6)
    page.wait_for_timeout(200)
    ds_lift_box = ds_loc.bounding_box()

    angles = [
        ("2. 左上角斜扫（右倾左亮 · 金边左上反光）", 0.14, 0.18),
        ("3. 右上角斜扫（左倾右亮 · 虹彩斜向迁移）", 0.86, 0.18),
        ("4. 左下角斜扫（上仰视 · 底部文字零干扰）", 0.16, 0.78),
        ("5. 右下角斜扫（下俯视 · 面部弱化不糊脸）", 0.86, 0.78),
    ]
    angle_telemetry = []
    for i, (label, fx, fy) in enumerate(angles, start=1):
        tx = ds_lift_box["x"] + ds_lift_box["width"] * fx
        ty = ds_lift_box["y"] + ds_lift_box["height"] * fy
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
        angle_telemetry.append(tel)
        assert "matrix3d" in tel["transform"], f"Expected matrix3d 3D tilt, got {tel}"
        shot_p = tmp_dir / f"s{i}.png"
        page.screenshot(path=str(shot_p))
        box_now = ds_loc.bounding_box()
        panels.append({
            "label": label,
            "sub": f"rx={tel['rx']} ry={tel['ry']} | mx={tel['mx']} my={tel['my']} | ang={tel['ang']}",
            "crop": crop_card_view(shot_p, box_now),
        })

    # Panel 6: Control on matte sword_06
    sw6_rest = sw6_loc.bounding_box()
    page.mouse.move(sw6_rest["x"] + sw6_rest["width"] * 0.80, sw6_rest["y"] + sw6_rest["height"] * 0.24, steps=10)
    page.wait_for_timeout(200)
    sw6_lift = sw6_loc.bounding_box()
    sw6_tel = sw6_loc.evaluate(
        """(el) => ({
            rx: el.style.getPropertyValue('--rx'),
            isHolo: el.classList.contains('is-special-holo'),
            holoCount: el.querySelectorAll('.holo-foil, .holo-sheen, .holo-gold-edge').length,
            transform: getComputedStyle(el).transform
        })"""
    )
    assert not sw6_tel["isHolo"] and sw6_tel["holoCount"] == 0 and "matrix3d" not in sw6_tel["transform"], sw6_tel
    shot5 = tmp_dir / "s5.png"
    page.screenshot(path=str(shot5))
    panels.append({
        "label": "6. 对照组：宝剑六公共牌（纯哑光 · 零倾斜/零镭射）",
        "sub": f"isSpecialHolo={sw6_tel['isHolo']} | holoNodes={sw6_tel['holoCount']} | matrix=2D",
        "crop": crop_card_view(shot5, sw6_lift),
    })

    # Compose 3x2 grid for Deliverable 3A
    # Notice device_scale_factor=2 means screenshot pixels are 2x CSS coords! Wait: let's crop using CSS coords * scale (2x)
    # Re-crop accurately from saved PNGs with scale=2!
    fixed_panels = []
    # Re-open exact shots with scale=2 multiplier
    scale = 2
    boxes_for_scale = [ds_rest_box] + [ds_lift_box] * 4 + [sw6_lift]
    for p_info, sh_idx, bx in zip(panels, range(6), boxes_for_scale):
        raw_sh = tmp_dir / f"s{sh_idx}.png"
        im = Image.open(raw_sh).convert("RGB")
        px0 = max(0, int(round((bx["x"] - 44) * scale)))
        py0 = max(0, int(round((bx["y"] - 16) * scale)))
        px1 = min(im.width, int(round((bx["x"] + bx["width"] + 44) * scale)))
        py1 = min(im.height, int(round((bx["y"] + bx["height"] + 20) * scale)))
        fixed_panels.append({
            "label": p_info["label"],
            "sub": p_info["sub"],
            "img": im.crop((px0, py0, px1, py1)).resize((390, 444), Image.Resampling.LANCZOS),
        })

    cw = 3 * 390 + 2 * 24 + 56
    ch = 84 + 2 * (444 + 52) + 28 + 24
    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(22)
    f_lbl = load_font(15)
    f_sub = load_font(12)

    draw.text((28, 16), "v5 特殊牌实时 3D 倾斜 × 虹彩镭射 × 局部金边反光 · 多角度实机对照（含公共牌哑光对照）", fill=(240, 212, 143), font=f_title)
    draw.text((28, 46), "特殊牌（deepseek_c08）随指针实时 matrix3d 倾斜，虹彩/扫光/金边角向流转；人物面部区弱化且底部文字区零覆盖，宝剑六公共牌保持纯哑光", fill=(176, 168, 152), font=f_sub)

    for idx, p_info in enumerate(fixed_panels):
        col = idx % 3
        row = idx // 3
        x = 28 + col * (390 + 24)
        y = 84 + row * (444 + 52 + 24)
        draw.text((x + 2, y), p_info["label"], fill=(240, 212, 143) if idx != 5 else (124, 212, 239), font=f_lbl)
        draw.text((x + 2, y + 22), p_info["sub"], fill=(166, 158, 144), font=f_sub)
        canvas.paste(p_info["img"], (x, y + 44))
        draw.rectangle([x, y + 44, x + 389, y + 44 + 443], outline=(214, 178, 103) if idx != 5 else (92, 82, 64), width=2)

    d3a_path = CAPTURES_DIR / DELIV_3A_NAME
    canvas.save(d3a_path, format="PNG")
    shutil.copy2(d3a_path, ARTIFACT_DIR / DELIV_3A_NAME)
    print(f"[OK] Deliverable 3A saved: {d3a_path} ({canvas.size})", flush=True)

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"

    context.close()
    browser.close()
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return {"audit": audit, "angle_telemetry": angle_telemetry, "matte_control": sw6_tel}


def capture_webm_video(p) -> Path:
    import subprocess

    vid_tmp = CAPTURES_DIR / "_tmp_vid"
    shutil.rmtree(vid_tmp, ignore_errors=True)
    vid_tmp.mkdir(parents=True, exist_ok=True)

    browser = p.chromium.launch(executable_path=CHROME_EXE, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    page = context.new_page()
    wait_for_v5_tabletop(page)

    frame_idx = 0

    def snap(count: int = 1):
        nonlocal frame_idx
        raw_jpg = page.screenshot(type="jpeg", quality=92)
        for _ in range(count):
            (vid_tmp / f"frame_{frame_idx:04d}.jpg").write_bytes(raw_jpg)
            frame_idx += 1

    # 1. Rest hold (12 frames = 0.6s)
    page.mouse.move(30, 30)
    page.wait_for_timeout(120)
    snap(12)

    # 2. Hover onto deepseek_c08 center so lift stabilizes (6 frames)
    ds_loc = page.locator(".hand .card").nth(2)
    box = ds_loc.bounding_box()
    cx0, cy0 = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.45
    for k in range(6):
        u = (k + 1) / 6
        page.mouse.move(30 + (cx0 - 30) * u, 30 + (cy0 - 30) * u)
        page.wait_for_timeout(32)
        snap(1)
    page.wait_for_timeout(160)
    bx = ds_loc.bounding_box()

    # 3. Smooth figure-8 & diagonal sweeps over deepseek_c08 (~84 frames = 4.2s at 20fps)
    total_steps = 84
    for k in range(total_steps):
        t = (k / total_steps) * 2.0 * math.pi
        fx = 0.5 + 0.37 * math.sin(t)
        fy = 0.46 + 0.31 * math.sin(2.0 * t)
        page.mouse.move(bx["x"] + bx["width"] * fx, bx["y"] + bx["height"] * fy)
        page.wait_for_timeout(35)
        snap(1)

    # 4. Sweep over matte sword_06 (~24 frames = 1.2s contrast)
    sw6 = page.locator(".hand .card").nth(1).bounding_box()
    for k in range(24):
        u = k / 23
        page.mouse.move(sw6["x"] + sw6["width"] * (0.20 + 0.62 * u), sw6["y"] + sw6["height"] * (0.26 + 0.48 * u))
        page.wait_for_timeout(40)
        snap(1)

    # 5. Glide onto special legend_chariot (~26 frames = 1.3s tilt demo)
    leg = page.locator(".hand .card").nth(5).bounding_box()
    for k in range(26):
        u = k / 25
        page.mouse.move(leg["x"] + leg["width"] * (0.18 + 0.66 * u), leg["y"] + leg["height"] * (0.22 + 0.54 * u))
        page.wait_for_timeout(40)
        snap(1)

    # 6. Return to neutral rest (10 frames = 0.5s) -> Total ~162 frames / 20fps = ~8.1s
    page.mouse.move(30, 30)
    page.wait_for_timeout(180)
    snap(10)

    context.close()
    browser.close()

    out_vid = CAPTURES_DIR / DELIV_3B_NAME
    if out_vid.exists():
        out_vid.unlink()
    subprocess.run(
        [
            FFMPEG_EXE, "-y",
            "-framerate", "20",
            "-i", str(vid_tmp / "frame_%04d.jpg"),
            "-c:v", "libvpx-vp9",
            "-pix_fmt", "yuv420p",
            "-crf", "24",
            "-b:v", "0",
            str(out_vid),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    shutil.copy2(out_vid, ARTIFACT_DIR / DELIV_3B_NAME)
    shutil.rmtree(vid_tmp, ignore_errors=True)
    print(f"[OK] Deliverable 3B WebM saved: {out_vid} ({frame_idx} frames @ 20fps = {frame_idx / 20:.1f}s, {out_vid.stat().st_size} bytes)", flush=True)
    return out_vid


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with sync_playwright() as p:
        res = capture_stills_and_audit(p)
        vid = capture_webm_video(p)
        print("[DONE] Video bytes:", vid.stat().st_size, "Telemetry count:", len(res["angle_telemetry"]), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
