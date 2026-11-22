#!/usr/bin/env python3
"""
Automated verification, DOM/asset audit, and comparison sheet generator for
AI Tarot Spire UI & Card Animation Proposals (Plan A vs Plan B vs Legacy).
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
PROTO_DIR = ROOT / "prototype"
OUT_ROOT = ROOT / "美术母版" / "UI与动画方案_v1"
CAPTURES_DIR = OUT_ROOT / "captures"
AUDIT_JSON = OUT_ROOT / "ui_proposals_audit.json"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\3c24709c-601a-48c0-8046-af4a7fb72e8c")
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

BASE_URL = "http://127.0.0.1:8766"
LEGACY_CARDS = "sword_03,cup_06,deepseek_c08,wand_06,coin_08,legend_chariot"

SHEET_COMBAT = "2026-11-21_UI对比_旧版vs方案A_vs方案B_战斗牌桌.png"
SHEET_NODES = "2026-11-21_UI对比_方案A_vs方案B_标题与大阿卡纳节点.png"
SHEET_ANIM = "2026-11-21_卡牌动画_5关键帧实拍总览.png"


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]
    )
    for fp in candidates:
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1.2):
            return True
    except OSError:
        return False


def wait_images_ready(page) -> None:
    page.wait_for_function(
        """() => {
            const imgs = [...document.querySelectorAll('img')];
            const visible = imgs.filter(im => {
                const s = getComputedStyle(im);
                return s.display !== 'none' && s.visibility !== 'hidden';
            });
            return visible.length > 0 && visible.every(im => im.complete && im.naturalWidth > 0);
        }""",
        timeout=15000,
    )
    page.wait_for_timeout(180)


def audit_proposal_view(page, url: str, view: str, check_combat_metrics: bool) -> dict:
    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    def on_console(msg):
        if msg.type == "error":
            console_errors.append(msg.text)

    def on_pageerror(err):
        page_errors.append(str(err))

    def on_response(resp):
        if resp.status >= 400 and "favicon" not in resp.url:
            http_errors.append(f"{resp.status} {resp.url}")

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("response", on_response)

    try:
        page.goto(url, wait_until="networkidle", timeout=20000)
        wait_images_ready(page)
        metrics = page.evaluate(
            """({view, checkCombat}) => {
                const doc = document.documentElement;
                const imgs = [...document.querySelectorAll('img')];
                const broken = imgs
                    .filter(im => !im.complete || im.naturalWidth === 0)
                    .map(im => im.getAttribute('src'));
                const res = {
                    view,
                    clientW: doc.clientWidth,
                    scrollW: doc.scrollWidth,
                    clientH: doc.clientHeight,
                    scrollH: doc.scrollHeight,
                    overflowX: doc.scrollWidth > doc.clientWidth + 1,
                    overflowY: doc.scrollHeight > doc.clientHeight + 1,
                    imgCount: imgs.length,
                    brokenImages: broken,
                };
                if (checkCombat) {
                    const cards = [...document.querySelectorAll('.hand .card, .hand-fan .card, [data-card-id].card')];
                    const holoCards = cards.filter(c => c.classList.contains('is-special-holo'));
                    const holoNodesTotal = holoCards.reduce((acc, c) => acc + c.querySelectorAll('.holo-gold-edge, .holo-foil, .holo-sheen').length, 0);
                    const matteHoloLeak = cards
                        .filter(c => !c.classList.contains('is-special-holo'))
                        .reduce((acc, c) => acc + c.querySelectorAll('.holo-gold-edge, .holo-foil, .holo-sheen').length, 0);
                    const enemies = [...document.querySelectorAll('.enemy-entity, .enemy-unit, .enemy-card, [data-enemy-id]')];
                    const enemyArtLoaded = enemies.filter(en => {
                        const im = en.querySelector('img');
                        return im && im.complete && im.naturalWidth > 0 && (im.getAttribute('src') || '').includes('.webp');
                    }).length;
                    const cardDims = cards.map(c => [Math.round(c.offsetWidth), Math.round(c.offsetHeight)]);
                    const hasDemoFn = typeof window.__demoAnim === 'function' && typeof window.__setView === 'function';
                    res.handCardCount = cards.length;
                    res.holoCount = holoCards.length;
                    res.holoNodesTotal = holoNodesTotal;
                    res.matteHoloLeak = matteHoloLeak;
                    res.cardDims = cardDims;
                    res.enemyCount = enemies.length;
                    res.enemyArtLoaded = enemyArtLoaded;
                    res.hasDemoApi = hasDemoFn;
                }
                return res;
            }""",
            {"view": view, "checkCombat": check_combat_metrics},
        )
    finally:
        page.remove_listener("console", on_console)
        page.remove_listener("pageerror", on_pageerror)
        page.remove_listener("response", on_response)

    metrics["consoleErrors"] = console_errors
    metrics["pageErrors"] = page_errors
    metrics["httpErrors"] = http_errors
    return metrics


def make_header_panel(title: str, subtitle: str, width: int, height: int = 86) -> Image.Image:
    im = Image.new("RGB", (width, height), (11, 13, 16))
    d = ImageDraw.Draw(im)
    f_title = load_font(30, bold=True)
    f_sub = load_font(18, bold=False)
    d.text((28, 12), title, fill=(242, 213, 144), font=f_title)
    d.text((28, 50), subtitle, fill=(195, 190, 178), font=f_sub)
    d.line([(0, height - 2), (width, height - 2)], fill=(96, 78, 46), width=2)
    return im


def resize_cover_width(img: Image.Image, target_w: int) -> Image.Image:
    w, h = img.size
    if w == target_w:
        return img
    target_h = round(h * (target_w / w))
    return img.resize((target_w, target_h), Image.Resampling.LANCZOS)


def annotate_panel(img: Image.Image, badge: str, caption: str, accent=(214, 178, 103)) -> Image.Image:
    bar_h = 54
    out = Image.new("RGB", (img.width, img.height + bar_h), (10, 12, 16))
    out.paste(img, (0, bar_h))
    d = ImageDraw.Draw(out)
    f_badge = load_font(22, bold=True)
    f_cap = load_font(18, bold=False)
    pad_x = 16
    d.rectangle([(0, bar_h - 2), (out.width, bar_h)], fill=accent)
    d.text((pad_x, 12), badge, fill=accent, font=f_badge)
    bbox = d.textbbox((pad_x, 12), badge, font=f_badge)
    d.text((bbox[2] + 18, 15), caption, fill=(235, 230, 220), font=f_cap)
    return out


def build_combat_comparison(legacy_p: Path, a_p: Path, b_p: Path, out_p: Path) -> None:
    leg = resize_cover_width(Image.open(legacy_p).convert("RGB"), 1600)
    a_im = resize_cover_width(Image.open(a_p).convert("RGB"), 1160)
    b_im = resize_cover_width(Image.open(b_p).convert("RGB"), 1160)

    leg_ann = annotate_panel(
        leg,
        "旧版原型（现行基线）",
        "三栏硬框分隔 · 敌方为纯色花色图标 · 战斗日志常驻占右侧空间",
        accent=(188, 152, 110),
    )
    a_ann = annotate_panel(
        a_im,
        "方案 A · 黑曜星仪占卜密室",
        "暗墨幽翠黑曜绒面 + 同心黄铜星仪 · 拆掉三栏分隔 · 180°真实逆位敌牌 + 底部弧形星轨 · 左侧黄铜神龛",
        accent=(230, 194, 114),
    )
    b_ann = annotate_panel(
        b_im,
        "方案 B · 羊皮星典午夜祭坛",
        "午夜靛蓝星图 + 斜切八角古卷浮板 · 黄金三角左下主控台(能量+主命) · 右侧完全清空 + 敌牌竖向净化柱",
        accent=(140, 206, 232),
    )

    gap = 24
    margin = 24
    canvas_w = max(2320 + gap + margin * 2, 1600 + margin * 2)
    header = make_header_panel(
        "《AI 塔罗尖塔》战斗牌桌 UI 双版原创设计对比（1600×960 实机截图 · 同卡同手牌）",
        "上：旧版基线实机  ｜  下左：方案 A「黑曜星仪」  ｜  下右：方案 B「羊皮星典」 （全部锁定已定稿 150×214 卡面规范）",
        canvas_w,
    )
    top_x = (canvas_w - leg_ann.width) // 2
    row2_y = header.height + margin + leg_ann.height + gap
    row2_x1 = (canvas_w - (a_ann.width + gap + b_ann.width)) // 2
    row2_x2 = row2_x1 + a_ann.width + gap
    canvas_h = row2_y + max(a_ann.height, b_ann.height) + margin

    canvas = Image.new("RGB", (canvas_w, canvas_h), (8, 10, 13))
    canvas.paste(header, (0, 0))
    canvas.paste(leg_ann, (top_x, header.height + margin))
    canvas.paste(a_ann, (row2_x1, row2_y))
    canvas.paste(b_ann, (row2_x2, row2_y))
    canvas.save(out_p, quality=95)


def build_nodes_comparison(a_t: Path, b_t: Path, a_n: Path, b_n: Path, out_p: Path) -> None:
    w_cell = 1140
    im_at = annotate_panel(resize_cover_width(Image.open(a_t).convert("RGB"), w_cell), "方案 A · 标题页", "黑曜星仪神龛：0 · 愚者大阿卡纳居中 + 弧形逆位等级拨盘", (230, 194, 114))
    im_bt = annotate_panel(resize_cover_width(Image.open(b_t).convert("RGB"), w_cell), "方案 B · 标题页", "翻开的午夜星典双页：左页愚者镶金框引言 · 右页逆位等级符阶", (140, 206, 232))
    im_an = annotate_panel(resize_cover_width(Image.open(a_n).convert("RGB"), w_cell), "方案 A · 星图与节点", "黑曜同心星图路径 + 隐士篝火 / 皇后商店 / 女祭司帷幕 实景卡片", (230, 194, 114))
    im_bn = annotate_panel(resize_cover_width(Image.open(b_n).convert("RGB"), w_cell), "方案 B · 星图与节点", "午夜星座卷轴路径 + 斜切八角古卷节点档案", (140, 206, 232))

    margin = 24
    gap = 22
    canvas_w = margin * 2 + w_cell * 2 + gap
    header = make_header_panel(
        "《AI 塔罗尖塔》标题主视觉 & 大阿卡纳节点视图对比（方案 A vs 方案 B）",
        "左列：方案 A「黑曜星仪 · 占卜密室」  ｜  右列：方案 B「羊皮星典 · 午夜祭坛」",
        canvas_w,
    )
    y1 = header.height + margin
    y2 = y1 + max(im_at.height, im_bt.height) + gap
    canvas_h = y2 + max(im_an.height, im_bn.height) + margin

    canvas = Image.new("RGB", (canvas_w, canvas_h), (8, 10, 13))
    canvas.paste(header, (0, 0))
    canvas.paste(im_at, (margin, y1))
    canvas.paste(im_bt, (margin + w_cell + gap, y1))
    canvas.paste(im_an, (margin, y2))
    canvas.paste(im_bn, (margin + w_cell + gap, y2))
    canvas.save(out_p, quality=95)


def build_anim_sheet(frames: list[tuple[str, str, Path]], out_p: Path) -> None:
    w_cell = 1140
    margin = 24
    gap = 20
    annotated = [
        annotate_panel(resize_cover_width(Image.open(p).convert("RGB"), w_cell), title, cap, (240, 202, 118))
        for title, cap, p in frames
    ]
    canvas_w = margin * 2 + w_cell * 2 + gap
    header = make_header_panel(
        "《AI 塔罗尖塔》卡牌战斗动画 5 大核心关键帧实拍总览（方案 A 实机交互引擎）",
        "WAAPI 弧线发牌 + SVG 贝塞尔拖拽瞄准箭矢 + 刀光打击顿帧飘字 + 逆位 3D 翻正位净化 + 星魂切入横幅",
        canvas_w,
    )
    y = header.height + margin
    rows = [
        annotated[0:2],
        annotated[2:4],
        [annotated[4]],
    ]
    row_heights = [max(im.height for im in r) for r in rows]
    canvas_h = y + sum(row_heights) + gap * 2 + margin

    canvas = Image.new("RGB", (canvas_w, canvas_h), (8, 10, 13))
    canvas.paste(header, (0, 0))
    cur_y = y
    for idx, r in enumerate(rows):
        if len(r) == 2:
            canvas.paste(r[0], (margin, cur_y))
            canvas.paste(r[1], (margin + w_cell + gap, cur_y))
        else:
            x_center = (canvas_w - r[0].width) // 2
            canvas.paste(r[0], (x_center, cur_y))
        cur_y += row_heights[idx] + gap
    canvas.save(out_p, quality=95)


def main() -> None:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    raw_dir = CAPTURES_DIR / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    dev_proc = None
    if not is_port_open("127.0.0.1", 8766):
        dev_proc = subprocess.Popen(
            ["npx.cmd", "vite", "--host", "127.0.0.1", "--port", "8766"],
            cwd=str(PROTO_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(40):
            if is_port_open("127.0.0.1", 8766):
                break
            time.sleep(0.25)
        if not is_port_open("127.0.0.1", 8766):
            raise RuntimeError("Failed to start Vite dev server on 127.0.0.1:8766")

    audit_report: dict = {"proposals": {}, "animations": {}}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROME_EXE if Path(CHROME_EXE).is_file() else None,
                headless=True,
            )
            context = browser.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1)
            page = context.new_page()

            # 1. Legacy baseline combat screenshot with identical 6 cards
            legacy_url = f"{BASE_URL}/?prod_preview={quote(LEGACY_CARDS)}"
            page.goto(legacy_url, wait_until="networkidle", timeout=20000)
            page.wait_for_function(
                """() => {
                    const cards = [...document.querySelectorAll('.hand .card')];
                    const imgs = [...document.querySelectorAll('.hand .card img.s2-art')];
                    return cards.length === 6 && imgs.length === 6 && imgs.every(im => im.complete && im.naturalWidth > 0);
                }""",
                timeout=15000,
            )
            page.wait_for_timeout(200)
            legacy_png = raw_dir / "legacy_combat.png"
            page.screenshot(path=str(legacy_png))

            # 2. Audit and capture Plan A & Plan B across all 3 views
            for key, filename in [("plan_a", "design_a.html"), ("plan_b", "design_b.html")]:
                audit_report["proposals"][key] = {}
                for view in ("combat", "title", "nodes"):
                    url = f"{BASE_URL}/ui_proposals/{filename}?view={view}&clean=1"
                    metrics = audit_proposal_view(page, url, view, check_combat_metrics=(view == "combat"))
                    shot_path = raw_dir / f"{key}_{view}.png"
                    page.screenshot(path=str(shot_path))
                    audit_report["proposals"][key][view] = metrics

                    # Extra sanity check on purify interaction in combat for both designs
                    if view == "combat":
                        page.evaluate("window.__demoAnim('purify')")
                        page.wait_for_timeout(900)
                        purify_state = page.evaluate(
                            """() => {
                                const en = document.querySelector('.enemy-entity, .enemy-unit, .enemy-card, [data-enemy-id]');
                                if (!en) return null;
                                return {
                                    text: en.innerText,
                                    hasUprightClass: en.classList.contains('is-purified') || en.classList.contains('is-upright') || en.classList.contains('upright') || !!en.querySelector('.is-purified, .is-upright, .upright'),
                                };
                            }"""
                        )
                        audit_report["proposals"][key]["purify_check"] = purify_state

            # 3. Capture 5 animation keyframes on Plan A (clean combat view)
            a_combat_url = f"{BASE_URL}/ui_proposals/design_a.html?view=combat&clean=1"
            page.goto(a_combat_url, wait_until="networkidle", timeout=20000)
            wait_images_ready(page)

            # Frame 1: Deal in mid-flight
            page.evaluate("window.__demoAnim('deal', { holdProgress: 0.48 })")
            page.wait_for_timeout(120)
            f1 = raw_dir / "anim_1_deal.png"
            page.screenshot(path=str(f1))
            deal_info = page.evaluate("() => document.querySelectorAll('.hand-fan .card, .hand .card').length")

            # Frame 2: Drag/Aim Bezier arrow locked onto Enemy 1
            page.evaluate("window.__demoAnim('reset'); window.__demoAnim('aim');")
            page.wait_for_timeout(160)
            f2 = raw_dir / "anim_2_aim.png"
            page.screenshot(path=str(f2))
            aim_info = page.evaluate(
                """() => {
                    const p = document.querySelector('#aim-overlay path.aim-path-core, #aim-arrow-path, .aim-path');
                    return p ? { d: p.getAttribute('d') || '', stroke: getComputedStyle(p).stroke } : null;
                }"""
            )

            # Frame 3: Attack slash + floating damage numbers (-4 / -4)
            page.evaluate("window.__demoAnim('reset'); window.__demoAnim('attack', { holdAtSlash: true });")
            page.wait_for_timeout(140)
            f3 = raw_dir / "anim_3_attack.png"
            page.screenshot(path=str(f3))
            atk_info = page.evaluate(
                """() => ({
                    slashVisible: !!document.querySelector('#enemy-1-fx .slash-svg, .slash-overlay.active'),
                    dmgText: [...document.querySelectorAll('#enemy-1-fx .dmg-popup, .dmg-float, .float-num')].map(el => el.textContent?.trim()),
                })"""
            )

            # Frame 4: Purify 3D upright flip + shockwave
            page.evaluate("window.__demoAnim('reset'); window.__demoAnim('purify', { holdShockwave: true });")
            page.wait_for_timeout(780)
            f4 = raw_dir / "anim_4_purify.png"
            page.screenshot(path=str(f4))
            pur_info = page.evaluate(
                """() => {
                    const en = document.querySelector('#enemy-1');
                    return en ? {
                        isPurified: en.classList.contains('is-purified'),
                        hasShockwave: !!en.querySelector('.purify-shockwave'),
                        text: en.innerText.replace(/\\s+/g, ' ').slice(0, 140),
                    } : null;
                }"""
            )

            # Frame 5: Star-Soul Cut-in Banner for deepseek_c08
            page.evaluate("window.__demoAnim('reset'); window.__demoAnim('ultimate', { holdBanner: true });")
            page.wait_for_timeout(140)
            f5 = raw_dir / "anim_5_ultimate.png"
            page.screenshot(path=str(f5))
            ult_info = page.evaluate(
                """() => {
                    const b = document.querySelector('#cutin-layer.is-visible, .cutin-banner, .star-cutin');
                    return b ? { visible: getComputedStyle(b).opacity, text: b.textContent?.replace(/\\s+/g, ' ').trim() } : null;
                }"""
            )

            # Bonus test: enemy_turn runs cleanly without error
            page.evaluate("window.__demoAnim('reset'); window.__demoAnim('enemy_turn');")
            page.wait_for_timeout(450)

            audit_report["animations"] = {
                "deal_cards": deal_info,
                "aim": aim_info,
                "attack": atk_info,
                "purify": pur_info,
                "ultimate": ult_info,
            }

            browser.close()

        # Compose 3 high-res comparison sheets
        p_combat = CAPTURES_DIR / SHEET_COMBAT
        p_nodes = CAPTURES_DIR / SHEET_NODES
        p_anim = CAPTURES_DIR / SHEET_ANIM

        build_combat_comparison(
            raw_dir / "legacy_combat.png",
            raw_dir / "plan_a_combat.png",
            raw_dir / "plan_b_combat.png",
            p_combat,
        )
        build_nodes_comparison(
            raw_dir / "plan_a_title.png",
            raw_dir / "plan_b_title.png",
            raw_dir / "plan_a_nodes.png",
            raw_dir / "plan_b_nodes.png",
            p_nodes,
        )
        build_anim_sheet(
            [
                ("① 回合发牌 · 弧线飞入", "WAAPI 从抽牌堆逐张带倾角飞入手牌扇形（冻结于 48% 飞行关键帧）", raw_dir / "anim_1_deal.png"),
                ("② 拖拽瞄准 · 贝塞尔箭矢", "悬停物理让位 + 实时 SVG 二次贝塞尔弯弧箭矢锁定「逆位圣杯二」", raw_dir / "anim_2_aim.png"),
                ("③ 攻击打击 · 刀光顿帧飘字", "「宝剑三·裂风」双段斜斩刀光 + 敌牌受击震动 + -4 / -4 伤害跳字", raw_dir / "anim_3_attack.png"),
                ("④ 逆位净化 · 3D 翻正位", "水元素星轨集满 2/2 触发 3D Y轴 180°->0° 翻转回正位 + 意图减半", raw_dir / "anim_4_purify.png"),
                ("⑤ 稀有大招 · 星魂切入横幅", "打出特殊全息牌「希望满溢」唤出 小 DeepSeek · XVII 星星 斜轨立绘横幅", raw_dir / "anim_5_ultimate.png"),
            ],
            p_anim,
        )

        # Copy sheets to conversation artifacts folder
        for sp in (p_combat, p_nodes, p_anim):
            shutil.copy2(sp, ARTIFACT_DIR / sp.name)

        AUDIT_JSON.write_text(json.dumps(audit_report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("OK: sheets generated and audit saved to", AUDIT_JSON)
    finally:
        if dev_proc is not None:
            dev_proc.terminate()


if __name__ == "__main__":
    main()
