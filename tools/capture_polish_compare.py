#!/usr/bin/env python3
"""
Polish Comparison Capture & Collage Builder:
  --phase before  : Capture current (pre-polish) screenshots at 1600x900 + Altar 1280x720/1920x1080
  --phase after   : Capture post-polish screenshots at 1600x900 + Altar 1280x720/1920x1080
  --phase collage : Build 3 side-by-side comparison PNGs in 美术审查/构图修正_20261123/
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import Page, sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_BASE = ROOT / "美术审查" / "构图修正_20261123"
TMP_DIR = OUT_BASE / "polish_tmp"
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

CAPTURES: list[tuple[str, int, int, str, str]] = [
    ("act1_1enemy", 1600, 900, "?dev=1&screen=combat_normal", ".screen-combat .enemy-monster-img"),
    (
        "act1_3enemy",
        1600,
        900,
        "?prod_preview=deepseek_c09,deepseek_c08,deepseek_c01,basic_cup_guard,basic_sword_strike&enc=enc_act1_trio",
        ".screen-combat .enemy-monster-img",
    ),
    ("act2_elite", 1600, 900, "?dev=1&screen=combat_elite", ".screen-combat .enemy-monster-img"),
    (
        "act3_3enemy",
        1600,
        900,
        "?prod_preview=deepseek_c09,deepseek_c08,deepseek_c01,basic_cup_guard,basic_sword_strike&enc=enc_act3_trio",
        ".screen-combat .enemy-monster-img",
    ),
    ("act3_boss", 1600, 900, "?dev=1&screen=combat_boss", ".screen-combat .enemy-monster-img"),
    ("map", 1600, 900, "?dev=1&screen=map", ".screen-map .map-node"),
    ("altar_1600", 1600, 900, "?dev=1&screen=altar", ".screen-altar .center-panel"),
    ("altar_1280", 1280, 720, "?dev=1&screen=altar", ".screen-altar .center-panel"),
    ("altar_1920", 1920, 1080, "?dev=1&screen=altar", ".screen-altar .center-panel"),
]


def wait_ready(page: Page) -> None:
    page.wait_for_function(
        """() => {
            const imgs = [...document.querySelectorAll('img')].filter(im => {
                const st = getComputedStyle(im);
                return st.display !== 'none' && st.visibility !== 'hidden';
            });
            return imgs.every(im => im.complete && im.naturalWidth > 0) && document.querySelectorAll('img.img-fade-pending').length === 0;
        }""",
        timeout=20000,
    )
    page.evaluate(
        "() => Promise.all([...document.querySelectorAll('img')].map(im => im.decode ? im.decode().catch(() => {}) : Promise.resolve()))"
    )
    page.wait_for_timeout(300)


def measure_page(page: Page, name: str) -> dict[str, Any]:
    return page.evaluate(
        """(nm) => {
            const vw = window.innerWidth;
            const vh = window.innerHeight;
            const broken = [...document.querySelectorAll('img')]
                .filter(im => getComputedStyle(im).display !== 'none' && (!im.complete || im.naturalWidth === 0)).length;
            const res = {
                vw, vh,
                docScrollW: document.documentElement.scrollWidth,
                docScrollH: document.documentElement.scrollHeight,
                horizOverflow: document.documentElement.scrollWidth > vw + 2,
                vertOverflow: document.documentElement.scrollHeight > vh + 2,
                brokenImgs: broken,
            };
            if (nm.startsWith('altar_')) {
                const p = document.querySelector('.screen-altar .center-panel');
                const topbar = document.querySelector('.topbar');
                if (p) {
                    const r = p.getBoundingClientRect();
                    const tbH = topbar ? Math.round(topbar.getBoundingClientRect().height) : 0;
                    res.panel = {
                        top: Math.round(r.top),
                        bottom: Math.round(r.bottom),
                        w: Math.round(r.width),
                        h: Math.round(r.height),
                        topPct: Math.round((r.top / vh) * 1000) / 10,
                        bottomPct: Math.round((r.bottom / vh) * 1000) / 10,
                        hPct: Math.round((r.height / vh) * 1000) / 10,
                        scrollH: p.scrollHeight,
                        clientH: p.clientHeight,
                        scrollW: p.scrollWidth,
                        clientW: p.clientWidth,
                        topbarH: tbH,
                        openScenePct: Math.round(((r.top - tbH) / (vh - tbH)) * 1000) / 10,
                    };
                }
            }
            return res;
        }""",
        name,
    )


def run_capture(phase: str) -> int:
    phase_dir = TMP_DIR / phase
    phase_dir.mkdir(parents=True, exist_ok=True)
    metrics: dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        grouped: dict[tuple[int, int], list[tuple[str, str, str]]] = {}
        for nm, vw, vh, qs, wait_sel in CAPTURES:
            grouped.setdefault((vw, vh), []).append((nm, qs, wait_sel))

        for (vw, vh), items in grouped.items():
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
            page = ctx.new_page()
            errs: list[str] = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("response", lambda r: errs.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            for nm, qs, wait_sel in items:
                page.goto(f"{BASE_URL}{qs}", wait_until="networkidle", timeout=30000)
                page.wait_for_selector(wait_sel, timeout=15000)
                wait_ready(page)
                page.screenshot(path=str(phase_dir / f"{nm}.png"), full_page=False)
                m = measure_page(page, nm)
                metrics[nm] = m
                extra = f" panel={m['panel']}" if "panel" in m else ""
                print(f"[{phase}] {nm:13s} ({vw}x{vh}) ovf=({m['horizOverflow']},{m['vertOverflow']}) broken={m['brokenImgs']}{extra}")
                if nm == "map":
                    page.evaluate("() => { const s=document.querySelector('.map-scroll'); if(s) s.scrollTop=0; }")
                    page.wait_for_timeout(160)
                    page.screenshot(path=str(phase_dir / "map_top.png"), full_page=False)
                    metrics["map_top"] = measure_page(page, "map_top")
                    print(f"[{phase}] {'map_top':13s} ({vw}x{vh}) ovf=({metrics['map_top']['horizOverflow']},{metrics['map_top']['vertOverflow']})")

            if errs:
                raise RuntimeError(f"[{phase}][{vw}x{vh}] Runtime/HTTP errors: {errs}")
            ctx.close()
        browser.close()

    (TMP_DIR / f"{phase}_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def load_font(size: int, bold: bool = False):
    paths = (
        (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf")
        if bold
        else (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf")
    )
    for fp in paths:
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def open_rgb(path: Path) -> Image.Image:
    if not path.is_file():
        raise FileNotFoundError(f"Missing file: {path}")
    return Image.open(path).convert("RGB")


def paste_panel(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    img: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    label: str,
    accent: tuple[int, int, int],
    font_lbl: Any,
) -> None:
    hdr_h = 30
    draw.rectangle([x, y, x + w - 1, y + hdr_h - 1], fill=(18, 25, 24))
    draw.text((x + 10, y + 5), label, fill=accent, font=font_lbl)
    resized = img.resize((w, h), Image.Resampling.LANCZOS)
    canvas.paste(resized, (x, y + hdr_h))
    draw.rectangle([x, y, x + w - 1, y + hdr_h + h - 1], outline=accent, width=2)


BG = (10, 14, 14)
GOLD = (242, 213, 144)
MUTED = (176, 188, 184)
BEFORE_ACC = (232, 118, 102)
AFTER_ACC = (110, 235, 198)


def build_collages() -> int:
    bm = json.loads((TMP_DIR / "before_metrics.json").read_text(encoding="utf-8"))
    am = json.loads((TMP_DIR / "after_metrics.json").read_text(encoding="utf-8"))
    f_t = load_font(26, True)
    f_s = load_font(15)
    f_l = load_font(15, True)

    # Sheet 07: Enemy Rim & Backlight (1600x900) - 5 rows x 2 cols
    rows_07 = [
        ("act1_1enemy", "第 1 幕 · 单敌（逆位圣杯二）"),
        ("act1_3enemy", "第 1 幕 · 三敌（星币/圣杯/权杖同场）"),
        ("act2_elite", "第 2 幕 · 精英战"),
        ("act3_3enemy", "第 3 幕 · 三敌暗背景"),
        ("act3_boss", "第 3 幕 · Boss（逆位世界）"),
    ]
    tw, th = 760, 428
    hdr_h, pad_x, top_y, gap_x, gap_y = 30, 28, 82, 24, 22
    cw = pad_x * 2 + tw * 2 + gap_x
    ch = top_y + len(rows_07) * (hdr_h + th + gap_y) + 12
    c07 = Image.new("RGB", (cw, ch), BG)
    d07 = ImageDraw.Draw(c07)
    d07.text((pad_x, 14), "07 · 收尾微调：敌人轮廓光与背光前后对比（1600×900）", fill=GOLD, font=f_t)
    d07.text((pad_x, 48), "亮度和饱和度降低约 35%–40%、扩散范围收窄，去除权杖/星币/Boss 的霓虹贴纸感，保留 1–3 幕暗底剪影分离度", fill=MUTED, font=f_s)
    for idx, (k, lbl) in enumerate(rows_07):
        py = top_y + idx * (hdr_h + th + gap_y)
        paste_panel(c07, d07, open_rgb(TMP_DIR / "before" / f"{k}.png"), pad_x, py, tw, th, f"微调前 · {lbl}", BEFORE_ACC, f_l)
        paste_panel(c07, d07, open_rgb(TMP_DIR / "after" / f"{k}.png"), pad_x + tw + gap_x, py, tw, th, f"微调后 · {lbl}", AFTER_ACC, f_l)
    p07 = OUT_BASE / "07_收尾微调_敌人轮廓光对比_1600x900.png"
    c07.save(p07, format="PNG")

    # Sheet 08: Map Background Darkening (1600x900) - 2 rows x 2 cols
    rows_08 = [
        ("map", "第 1–6 层 · 起始与可前往路径视图"),
        ("map_top", "第 8–13 层 + Boss 区 · 顶部全景视图"),
    ]
    cw8 = pad_x * 2 + tw * 2 + gap_x
    ch8 = top_y + len(rows_08) * (hdr_h + th + gap_y) + 12
    c08 = Image.new("RGB", (cw8, ch8), BG)
    d08 = ImageDraw.Draw(c08)
    d08.text((pad_x, 14), "08 · 收尾微调：地图星图底图压暗前后对比（1600×900）", fill=GOLD, font=f_t)
    d08.text((pad_x, 48), "底图整体压暗约 30% 并降低金/青线条饱和度（opacity: 0.84 · brightness(0.98) · saturate(0.84)），节点、路径与标签成为唯一视觉焦点", fill=MUTED, font=f_s)
    for idx, (k, lbl) in enumerate(rows_08):
        py = top_y + idx * (hdr_h + th + gap_y)
        paste_panel(c08, d08, open_rgb(TMP_DIR / "before" / f"{k}.png"), pad_x, py, tw, th, f"微调前 · {lbl}", BEFORE_ACC, f_l)
        paste_panel(c08, d08, open_rgb(TMP_DIR / "after" / f"{k}.png"), pad_x + tw + gap_x, py, tw, th, f"微调后 · {lbl}", AFTER_ACC, f_l)
    p08 = OUT_BASE / "08_收尾微调_地图底图对比_1600x900.png"
    c08.save(p08, format="PNG")

    # Sheet 09: Altar Panel (1600x900 & 1280x720) - 2 rows x 2 cols
    bp16, ap16 = bm["altar_1600"]["panel"], am["altar_1600"]["panel"]
    bp12, ap12 = bm["altar_1280"]["panel"], am["altar_1280"]["panel"]
    cw9 = pad_x * 2 + tw * 2 + gap_x
    ch9 = top_y + 2 * (hdr_h + th + gap_y) + 12
    c09 = Image.new("RGB", (cw9, ch9), BG)
    d09 = ImageDraw.Draw(c09)
    d09.text((pad_x, 14), "09 · 收尾微调：星坛面板压缩露出场景对比（1600×900 & 1280×720）", fill=GOLD, font=f_t)
    d09.text((pad_x, 48), "1280×720 改为左右双栏底贴横条，完整露出上方浑天仪与交叉钥匙；1600×900 与 1920×1080 保持原布局无退化", fill=MUTED, font=f_s)
    paste_panel(
        c09, d09, open_rgb(TMP_DIR / "before" / "altar_1600.png"),
        pad_x, top_y, tw, th,
        f"微调前 · 1600×900 星坛 | 面板高 {bp16['h']}px (上方留白 {bp16['openScenePct']}%)", BEFORE_ACC, f_l,
    )
    paste_panel(
        c09, d09, open_rgb(TMP_DIR / "after" / "altar_1600.png"),
        pad_x + tw + gap_x, top_y, tw, th,
        f"微调后 · 1600×900 星坛 | 面板高 {ap16['h']}px (保持不变，上方留白 {ap16['openScenePct']}%)", AFTER_ACC, f_l,
    )
    ry2 = top_y + hdr_h + th + gap_y
    paste_panel(
        c09, d09, open_rgb(TMP_DIR / "before" / "altar_1280.png"),
        pad_x, ry2, tw, th,
        f"微调前 · 1280×720 星坛 | 面板 y={bp12['topPct']}%–{bp12['bottomPct']}% (上方仅露 {bp12['openScenePct']}%)", BEFORE_ACC, f_l,
    )
    paste_panel(
        c09, d09, open_rgb(TMP_DIR / "after" / "altar_1280.png"),
        pad_x + tw + gap_x, ry2, tw, th,
        f"微调后 · 1280×720 星坛 | 面板 y={ap12['topPct']}%–{ap12['bottomPct']}% (上方完整露出 {ap12['openScenePct']}%)", AFTER_ACC, f_l,
    )
    p09 = OUT_BASE / "09_收尾微调_星坛面板对比_1600与1280.png"
    c09.save(p09, format="PNG")

    for p in (p07, p08, p09):
        with Image.open(p) as im:
            print(f"[COLLAGE] {p.name:40s} {im.size[0]}x{im.size[1]} ({p.stat().st_size // 1024}KB)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after", "collage"], required=True)
    args = parser.parse_args()
    if args.phase == "collage":
        return build_collages()
    return run_capture(args.phase)


if __name__ == "__main__":
    raise SystemExit(main())
