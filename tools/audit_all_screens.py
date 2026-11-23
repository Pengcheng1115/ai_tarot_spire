#!/usr/bin/env python3
"""
Full-UI Automated Playwright Screenshot & DOM Audit Tool.
Captures all 21 required screens + extra sub-states at 1920x1080 and 1280x720,
runs comprehensive DOM checks (overflow/clipping, overlap, out-of-bounds,
button clickability, broken images, console/HTTP errors, debug/English strings),
and builds 3x7 overview contact sheets for both resolutions.

Usage:
  python tools/audit_all_screens.py --phase before
  python tools/audit_all_screens.py --phase after
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.sync_api import Page, sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_BASE = ROOT / "美术审查" / "全界面检查_20261123"
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

VIEWPORTS = [
    ("1920x1080", 1920, 1080),
    ("1280x720", 1280, 720),
]

SCREENS_21: list[tuple[str, str]] = [
    ("01_title", "01 标题（无 ?dev=1 默认态）"),
    ("02_select_main", "02 选主命"),
    ("03_map", "03 地图"),
    ("04_combat_normal", "04 普通战"),
    ("05_combat_elite", "05 精英战"),
    ("06_combat_boss", "06 Boss 战"),
    ("07_combat_hover", "07 手牌悬停放大 + 关键词弹框"),
    ("08_reward", "08 战斗奖励选牌"),
    ("09_shop", "09 商店"),
    ("10_campfire", "10 篝火（休息/升级）"),
    ("11_event", "11 事件（？）"),
    ("12_sun", "12 太阳宝箱"),
    ("13_temperance", "13 节制"),
    ("14_judgment", "14 审判"),
    ("15_hanged", "15 倒吊人"),
    ("16_altar", "16 星坛"),
    ("17_companion", "17 换幕/伴星选择"),
    ("18_ending_win", "18 胜利结局"),
    ("19_ending_lose", "19 失败结局"),
    ("20_codex", "20 星环图鉴"),
    ("21_ascension", "21 逆位等级选择"),
]

ENGLISH_WHITELIST = {
    "DeepSeek", "Claude", "ChatGPT", "Gemini", "Grok", "GLM", "Kimi", "Qwen",
    "Boss", "Esc",
    "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "XIII",
    "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI",
}

DEBUG_WORDS = [
    "测试选项", "原型测试", "正式版卡面预览", "TODO", "FIXME", "DEBUG",
    "undefined", "NaN", "[object", "待绘", "placeholder",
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


def wait_images_ready(page: Page, timeout: int = 15000) -> None:
    page.wait_for_function(
        """() => {
            const imgs = [...document.querySelectorAll('img')].filter(im => {
                const st = getComputedStyle(im);
                return st.display !== 'none' && st.visibility !== 'hidden';
            });
            return imgs.every(im => im.complete && im.naturalWidth > 0)
                && document.querySelectorAll('img.img-fade-pending').length === 0;
        }""",
        timeout=timeout,
    )
    page.evaluate(
        "() => Promise.all([...document.querySelectorAll('img')].map(im => im.decode ? im.decode().catch(() => {}) : Promise.resolve()))"
    )
    page.wait_for_timeout(240)


DOM_AUDIT_JS = """(opts) => {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const openDialog = document.querySelector('dialog[open]');

    const isVisible = (el) => {
        if (!el || !el.isConnected) return false;
        const st = getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
        const r = el.getBoundingClientRect();
        return r.width > 0.5 && r.height > 0.5;
    };

    const rectObj = (r) => ({
        left: Math.round(r.left), top: Math.round(r.top),
        right: Math.round(r.right), bottom: Math.round(r.bottom),
        w: Math.round(r.width), h: Math.round(r.height),
    });

    const overlapArea = (a, b) => {
        const ox = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
        const oy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
        return Math.round(ox * oy);
    };

    const brokenImgs = [...document.querySelectorAll('img')]
        .filter(im => isVisible(im) && (!im.complete || im.naturalWidth === 0))
        .map(im => ({ src: im.getAttribute('src') || '', cls: im.className }));

    const horizOverflow = document.documentElement.scrollWidth > vw + 2;
    const vertOverflow = document.documentElement.scrollHeight > vh + 2;

    // Text clipping / truncation
    const clippedTexts = [];
    const textEls = [...document.querySelectorAll(
        'h1,h2,h3,h4,p,span,div,b,strong,button,summary,label,blockquote,aside'
    )];
    for (const el of textEls) {
        if (!isVisible(el)) continue;
        // Skip full-card / container wrappers that just hold other elements unless they have direct text or ellipsis
        const hasDirectText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
        const st = getComputedStyle(el);
        const isClippedOverflow = (st.overflowX === 'hidden' || st.overflowX === 'clip' || st.overflowY === 'hidden' || st.overflowY === 'clip' || st.textOverflow === 'ellipsis');
        if (!hasDirectText && !el.matches('.s2-name, .s2-desc, .destiny-passive, .comp-summary, .ev-text, .relic-name, .rune-slot-name, .rune-chip-name')) continue;
        if (el.closest('.hand-slot > .card.in-hand')) {
            // Hand cards are CSS-transformed, check unscaled overflow carefully
            if (!el.matches('.s2-name, .s2-desc')) continue;
        }
        if (!isClippedOverflow) continue;
        // Ignore intentionally multi-line line-clamped elements? No, report if desc/name actually clips!
        const sw = el.scrollWidth, cw = el.clientWidth;
        const sh = el.scrollHeight, ch = el.clientHeight;
        if ((sw > cw + 3 && cw > 0) || (sh > ch + 3 && ch > 0)) {
            const txt = el.textContent.trim().replace(/\\s+/g, ' ').slice(0, 60);
            if (!txt) continue;
            clippedTexts.push({
                cls: el.className || el.tagName,
                text: txt,
                sw, cw, sh, ch,
                lineClamp: st.webkitLineClamp || st.lineClamp || '',
                textOverflow: st.textOverflow,
            });
        }
    }

    // Out of bounds for key visible panels/buttons/cards
    const outOfBounds = [];
    const checkSelectors = [
        '.grimoire-spread', '.spread-page', '.title-cta-row .btn', '.title-cta-row .end-turn-wrap',
        '.asc-rune-row', '.asc-rule-readout',
        '.select-wrap', '.select-stage', '.select-roster-card', '.select-main-confirm',
        '.topbar', '.ephemeris-bar', '.shrine-col', '.fool-hud-wrap', '.enemies-arena',
        '.bottom-deck', '.end-turn-wrap', '.chain-compass', '.chatgpt-suit-bar',
        '.center-panel', '.event-theater', '.reward-stage-panel', '.shop-panel',
        '.inspect-stage', '.inspect-kw-col', '.card-zoomed', 'dialog[open]'
    ];
    for (const sel of checkSelectors) {
        for (const el of document.querySelectorAll(sel)) {
            if (!isVisible(el)) continue;
            if (el.closest('.map-scroll')) continue;
            // Inside scrollable dialog body, allow y > vh only if body itself scrolls? Actually check dialog[open] vs viewport!
            if (openDialog && !el.closest('dialog[open]') && !el.closest('#card-inspect-pop')) continue;
            const r = el.getBoundingClientRect();
            // Skip elements inside scrollable modal-body/center-panel unless horizontally outside
            const insideScrollable = !!el.closest('.modal-body, .codex-body');
            const outX = r.left < -2 || r.right > vw + 2;
            const outY = !insideScrollable && (r.top < -2 || r.bottom > vh + 2);
            if (outX || outY) {
                outOfBounds.push({
                    sel,
                    cls: el.className,
                    rect: rectObj(r),
                    vw, vh,
                });
            }
        }
    }

    // Overlap checks for key UI pairs
    const overlaps = [];
    const checkPair = (name, selA, selB, minArea = 36) => {
        const aEls = [...document.querySelectorAll(selA)].filter(isVisible);
        const bEls = [...document.querySelectorAll(selB)].filter(isVisible);
        for (const a of aEls) {
            const ra = a.getBoundingClientRect();
            for (const b of bEls) {
                if (a === b || a.contains(b) || b.contains(a)) continue;
                const rb = b.getBoundingClientRect();
                const area = overlapArea(ra, rb);
                if (area >= minArea) {
                    overlaps.push({ pair: name, area, a: rectObj(ra), b: rectObj(rb) });
                }
            }
        }
    };
    checkPair('shrine_vs_player', '.shrine-col', '.arena-player-zone');
    checkPair('shrine_vs_stage_top', '.shrine-col', '.celestial-bar');
    checkPair('player_vs_enemies', '.arena-player-zone', '.enemies-arena');
    checkPair('enemies_vs_bottom_deck', '.enemies-arena', '.bottom-deck');
    checkPair('enemies_vs_hand', '.enemies-arena', '.hand-slot > .card.in-hand');
    checkPair('fool_hud_vs_bottom_deck', '.fool-hud-wrap', '.bottom-deck');
    checkPair('ephem_center_vs_right', '.ephemeris-center-ribbon', '.ephemeris-right');
    checkPair('deck_left_vs_hand', '.deck-left-hub', '.hand-slot > .card.in-hand');
    checkPair('hand_vs_deck_right', '.hand-slot > .card.in-hand', '.deck-right-hub');
    checkPair('select_info_vs_hero_img', '.select-stage-info', '.select-breakout-art');
    checkPair('inspect_kw_vs_enemy', '.inspect-kw-col', '.enemies-arena [data-enemy-uid]:not(.dead)');
    checkPair('inspect_kw_vs_hud', '.inspect-kw-col', '.fool-hud-wrap');
    checkPair('inspect_vs_codex_bar', '.inspect-stage', '.codex-bar');
    checkPair('inspect_vs_modal_title', '.inspect-stage', 'dialog[open] .modal-title');

    // Button clickability
    const unclickableButtons = [];
    const btnScope = openDialog || document;
    const btns = [...btnScope.querySelectorAll('button, [role="button"], summary')];
    for (const btn of btns) {
        if (!isVisible(btn)) continue;
        if (btn.disabled || btn.getAttribute('aria-disabled') === 'true') continue;
        if (btn.closest('.map-scroll')) continue; // map nodes scroll inside map-scroll
        const r = btn.getBoundingClientRect();
        const cx = r.left + r.width / 2;
        const cy = r.top + r.height / 2;
        if (cx < 0 || cx > vw || cy < 0 || cy > vh) {
            // If inside scrollable modal-body, only flag if completely clipped horizontally or modal itself overflows
            if (!btn.closest('.modal-body, .codex-body, .center-panel')) {
                unclickableButtons.push({
                    text: btn.textContent.trim().slice(0, 40),
                    cls: btn.className,
                    reason: 'out_of_viewport',
                    rect: rectObj(r),
                });
            }
            continue;
        }
        const hit = document.elementFromPoint(cx, cy);
        if (!hit || (!btn.contains(hit) && !hit.contains(btn))) {
            unclickableButtons.push({
                text: btn.textContent.trim().slice(0, 40),
                cls: btn.className,
                reason: 'occluded',
                hitCls: hit ? (hit.className || hit.tagName) : 'null',
                rect: rectObj(r),
            });
        }
    }

    // Visible text for debug & English scan
    const scopeEl = openDialog || document.body;
    const bodyText = scopeEl.innerText || '';
    const popEl = document.getElementById('card-inspect-pop');
    const popText = (popEl && popEl.matches(':popover-open')) ? (popEl.innerText || '') : '';
    const combinedText = (bodyText + '\\n' + popText).trim();

    return {
        vw, vh,
        docScrollW: document.documentElement.scrollWidth,
        docScrollH: document.documentElement.scrollHeight,
        horizOverflow,
        vertOverflow,
        hasDevDrawer: !!document.querySelector('.title-dev-details'),
        brokenImgs,
        clippedTexts: clippedTexts.slice(0, 30),
        outOfBounds: outOfBounds.slice(0, 20),
        overlaps: overlaps.slice(0, 20),
        unclickableButtons: unclickableButtons.slice(0, 20),
        combinedText,
    };
}"""


def analyze_text_issues(text: str, allow_dev_drawer: bool) -> dict[str, Any]:
    found_debug: list[str] = []
    for kw in DEBUG_WORDS:
        if allow_dev_drawer and kw in ("测试选项", "原型测试"):
            continue
        if kw in text:
            found_debug.append(kw)

    en_tokens = sorted({
        tok for tok in re.findall(r"[A-Za-z]{2,}", text)
        if tok not in ENGLISH_WHITELIST
    })
    return {"debug_strings": found_debug, "english_tokens": en_tokens}


def audit_current_view(page: Page, name: str, out_png: Path, allow_dev_drawer: bool = False) -> dict[str, Any]:
    wait_images_ready(page)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(out_png), full_page=False)
    dom = page.evaluate(DOM_AUDIT_JS, {"name": name})
    txt_issues = analyze_text_issues(dom.pop("combinedText", ""), allow_dev_drawer)
    dom["debug_strings"] = txt_issues["debug_strings"]
    dom["english_tokens"] = txt_issues["english_tokens"]
    dom["screenshot"] = str(out_png.relative_to(ROOT)).replace("\\", "/")
    return dom


def run_viewport_audit(phase_dir: Path, vp_name: str, vw: int, vh: int) -> dict[str, Any]:
    vp_dir = phase_dir / vp_name
    extra_dir = vp_dir / "extra"
    vp_dir.mkdir(parents=True, exist_ok=True)
    extra_dir.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []
    screens_audit: dict[str, Any] = {}
    extra_audit: dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        context = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
        page = context.new_page()
        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        # Clear localStorage initially
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.evaluate("() => localStorage.clear()")

        # 01_title (default URL without ?dev=1)
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector(".screen-title .title-heading")
        screens_audit["01_title"] = audit_current_view(page, "01_title", vp_dir / "01_title.png", allow_dev_drawer=False)

        # extra_title_dev (?dev=1 shows 测试选项, and checkbox unlocks asc 0..10)
        page.goto(f"{BASE_URL}?dev=1", wait_until="networkidle", timeout=30000)
        page.wait_for_selector(".title-dev-details")
        page.click(".title-dev-summary")
        page.wait_for_timeout(120)
        page.click(".title-dev-details input[type='checkbox']")
        page.wait_for_timeout(120)
        page.locator(".asc-rune-btn").nth(10).click()
        page.wait_for_timeout(120)
        extra_audit["extra_title_dev"] = audit_current_view(page, "extra_title_dev", extra_dir / "extra_title_dev.png", allow_dev_drawer=True)
        # Clear LS_ALL for subsequent tests
        page.evaluate("() => localStorage.clear()")

        # 21_ascension (without ?dev=1, with LS_ASC = 10)
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.evaluate("() => localStorage.setItem('tarot_spire_asc_unlocked', '10')")
        page.reload(wait_until="networkidle", timeout=30000)
        page.locator(".asc-rune-btn").nth(10).click()
        page.wait_for_timeout(120)
        screens_audit["21_ascension"] = audit_current_view(page, "21_ascension", vp_dir / "21_ascension.png", allow_dev_drawer=False)

        # 20_codex (click 星环图鉴 from title)
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.click("button:has-text('星环图鉴（0～XXI）')")
        page.wait_for_selector("dialog[open] .codex-wrap")
        page.locator(".arcana-ring-grid .arcana-cell").nth(17).click()  # XVII 星星 小 DeepSeek
        page.wait_for_timeout(200)
        screens_audit["20_codex"] = audit_current_view(page, "20_codex", vp_dir / "20_codex.png")

        # Extra Codex tabs
        for tab_idx, tab_key in [(0, "ring0"), (1, "public"), (2, "misc"), (3, "relics"), (4, "runes")]:
            page.mouse.move(8, 8)
            page.wait_for_timeout(80)
            if tab_idx == 0:
                page.locator(".arcana-ring-grid .arcana-cell").nth(0).click()
            else:
                page.locator(".codex-tabs button").nth(tab_idx).click()
            page.wait_for_timeout(220)
            if tab_key == "public":
                cbox = page.locator(".codex-body .pick-grid .card").first.bounding_box()
                if cbox:
                    page.mouse.move(cbox["x"] + cbox["width"] * 0.5, cbox["y"] + cbox["height"] * 0.5, steps=4)
                    page.wait_for_timeout(240)
            extra_audit[f"extra_codex_{tab_key}"] = audit_current_view(
                page, f"extra_codex_{tab_key}", extra_dir / f"extra_codex_{tab_key}.png"
            )
        page.mouse.move(8, 8)
        page.locator("dialog[open] button:has-text('关闭')").click()
        page.wait_for_timeout(120)

        # 02_select_main (from title click 开始新的旅程)
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".screen-select_main .select-stage")
        screens_audit["02_select_main"] = audit_current_view(page, "02_select_main", vp_dir / "02_select_main.png")

        # extra_title_continue: enter map via real button to persist LS_SAVE, then return to title
        page.click(".select-main-confirm")
        page.wait_for_selector(".screen-map .map-node")
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector("button:has-text('继续上次的旅程')")
        extra_audit["extra_title_continue"] = audit_current_view(page, "extra_title_continue", extra_dir / "extra_title_continue.png")
        page.evaluate("() => localStorage.clear()")

        # Direct dev screens
        dev_direct: list[tuple[str, str, str]] = [
            ("03_map", "map", ".screen-map .map-node"),
            ("04_combat_normal", "combat_normal", ".screen-combat .hand .card"),
            ("05_combat_elite", "combat_elite", ".screen-combat .hand .card"),
            ("06_combat_boss", "combat_boss", ".screen-combat .hand .card"),
            ("08_reward", "reward", ".screen-reward .reward-stage-panel"),
            ("09_shop", "shop", ".screen-shop .shop-panel"),
            ("10_campfire", "campfire", ".screen-campfire .center-panel"),
            ("11_event", "event", ".screen-event .event-theater"),
            ("12_sun", "sun", ".screen-sun .center-panel"),
            ("13_temperance", "temperance", ".screen-temperance .center-panel"),
            ("14_judgment", "judgment", ".screen-judgment .center-panel"),
            ("15_hanged", "hanged", ".screen-hanged .center-panel"),
            ("16_altar", "altar", ".screen-altar .center-panel"),
            ("17_companion", "companion", ".screen-companion .char-row"),
            ("18_ending_win", "ending_win", ".screen-ending .center-panel"),
            ("19_ending_lose", "ending_lose", ".screen-ending .center-panel"),
        ]

        for scr_key, param, wait_sel in dev_direct:
            page.goto(f"{BASE_URL}?dev=1&screen={param}", wait_until="networkidle", timeout=30000)
            page.wait_for_selector(wait_sel, timeout=15000)
            if param.startswith("combat_"):
                page.wait_for_function(
                    "() => document.querySelectorAll('.hand .card').length >= 4 && document.querySelectorAll('.enemy-monster-img').length >= 1",
                    timeout=15000,
                )
            elif param == "map":
                page.wait_for_function(
                    "() => { const bg = document.querySelector('img.map-bg-img'); return bg && bg.complete && bg.naturalWidth > 0; }",
                    timeout=15000,
                )
            page.wait_for_timeout(280)
            screens_audit[scr_key] = audit_current_view(page, scr_key, vp_dir / f"{scr_key}.png")

        # 07_combat_hover: combat_normal + hover 1st card (deepseek_c09 with multiple keywords)
        page.goto(f"{BASE_URL}?dev=1&screen=combat_normal", wait_until="networkidle", timeout=30000)
        page.wait_for_function("() => document.querySelectorAll('.hand .card').length === 5", timeout=15000)
        wait_images_ready(page)
        page.mouse.move(10, 10)
        page.wait_for_timeout(120)
        box = page.locator(".hand .card").nth(0).bounding_box()
        assert box is not None, "Hover card bounding box missing"
        page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=6)
        page.wait_for_function(
            """() => {
                const p = document.getElementById('card-inspect-pop');
                return !!(p && p.matches(':popover-open') && p.querySelectorAll('.kw-tip-box').length >= 2);
            }""",
            timeout=5000,
        )
        page.wait_for_timeout(220)
        screens_audit["07_combat_hover"] = audit_current_view(page, "07_combat_hover", vp_dir / "07_combat_hover.png")

        # extra_mystery
        page.goto(f"{BASE_URL}?dev=1&screen=mystery", wait_until="networkidle", timeout=30000)
        page.wait_for_selector(".screen-mystery .fate-card")
        page.wait_for_timeout(900)  # allow flip animation to settle
        extra_audit["extra_mystery"] = audit_current_view(page, "extra_mystery", extra_dir / "extra_mystery.png")

        # extra_campfire_upgrade (click 冥想：升级 1 张牌 -> upgradePreview modal)
        page.goto(f"{BASE_URL}?dev=1&screen=campfire", wait_until="networkidle", timeout=30000)
        page.wait_for_selector("button:has-text('冥想：升级 1 张牌')")
        page.click("button:has-text('冥想：升级 1 张牌')")
        page.wait_for_selector("dialog[open] .up-forge-panel")
        extra_audit["extra_campfire_upgrade"] = audit_current_view(page, "extra_campfire_upgrade", extra_dir / "extra_campfire_upgrade.png")

        # extra_scry_modal (combat_boss with comp2=kimi -> scry 3 modal + hover card 1)
        page.goto(f"{BASE_URL}?dev=1&screen=combat_boss&comp2=kimi", wait_until="networkidle", timeout=30000)
        page.wait_for_selector("dialog[open] .pick-item .card", timeout=15000)
        wait_images_ready(page)
        sbox = page.locator("dialog[open] .pick-item .card").first.bounding_box()
        if sbox:
            page.mouse.move(sbox["x"] + sbox["width"] * 0.5, sbox["y"] + sbox["height"] * 0.5, steps=5)
            page.wait_for_timeout(240)
        extra_audit["extra_scry_modal"] = audit_current_view(page, "extra_scry_modal", extra_dir / "extra_scry_modal.png")

        browser.close()

    return {
        "viewport": vp_name,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "http_errors": http_errors,
        "screens": screens_audit,
        "extra": extra_audit,
    }


def compose_overview(phase_dir: Path, vp_name: str, phase: str) -> Path:
    vp_dir = phase_dir / vp_name
    cols, rows = 3, 7
    tile_w, tile_h = 560, 315
    label_h = 28
    pad_x, top_y, gap_x, gap_y = 28, 78, 18, 18
    cw = pad_x * 2 + cols * tile_w + (cols - 1) * gap_x
    ch = top_y + rows * (label_h + tile_h + gap_y) + 16

    canvas = Image.new("RGB", (cw, ch), (10, 14, 14))
    d = ImageDraw.Draw(canvas)
    f_title = load_font(26)
    f_sub = load_font(15)
    f_lbl = load_font(15)

    tag = "修复前（Before）" if phase == "before" else "全界面总览"
    d.text((pad_x, 14), f"《AI 塔罗尖塔》全界面巡检总览 · {vp_name}（{tag} · 21 个实机界面）", fill=(242, 213, 144), font=f_title)
    d.text((pad_x, 48), f"分辨率 {vp_name} · 按 3 列 × 7 行拼版展示，原图存于 美术审查/全界面检查_20261123/{phase}/{vp_name}/", fill=(176, 188, 184), font=f_sub)

    for idx, (key, label) in enumerate(SCREENS_21):
        c = idx % cols
        r = idx // cols
        x = pad_x + c * (tile_w + gap_x)
        y = top_y + r * (label_h + tile_h + gap_y)
        d.text((x + 2, y + 3), label, fill=(214, 224, 218), font=f_lbl)
        img_path = vp_dir / f"{key}.png"
        if img_path.is_file():
            im = ImageOps.contain(Image.open(img_path).convert("RGB"), (tile_w, tile_h), Image.Resampling.LANCZOS)
            box = Image.new("RGB", (tile_w, tile_h), (16, 22, 22))
            box.paste(im, ((tile_w - im.width) // 2, (tile_h - im.height) // 2))
            canvas.paste(box, (x, y + label_h))
        d.rectangle([x, y + label_h, x + tile_w - 1, y + label_h + tile_h - 1], outline=(82, 96, 92), width=1)

    if phase == "after":
        out_name = f"全界面总览_{vp_name}.png"
    else:
        out_name = f"before_全界面总览_{vp_name}.png"
    out_path = OUT_BASE / out_name
    canvas.save(out_path, format="PNG")
    return out_path


def summarize_issues(audit: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for vp_name, vp_data in audit["viewports"].items():
        if vp_data["console_errors"] or vp_data["page_errors"] or vp_data["http_errors"]:
            lines.append(
                f"[{vp_name}] ERRORS: console={vp_data['console_errors']} page={vp_data['page_errors']} http={vp_data['http_errors']}"
            )
        for group_name in ("screens", "extra"):
            for skey, sdata in vp_data[group_name].items():
                probs = []
                if sdata["brokenImgs"]:
                    probs.append(f"brokenImgs={len(sdata['brokenImgs'])}:{sdata['brokenImgs'][:2]}")
                if sdata["horizOverflow"]:
                    probs.append(f"horizOverflow({sdata['docScrollW']}>{sdata['vw']})")
                if sdata["vertOverflow"]:
                    probs.append(f"vertOverflow({sdata['docScrollH']}>{sdata['vh']})")
                if sdata["clippedTexts"]:
                    probs.append(f"clippedTexts={len(sdata['clippedTexts'])}:{[(x['cls'], x['text'][:20], x['sw'], x['cw'], x['sh'], x['ch']) for x in sdata['clippedTexts'][:3]]}")
                if sdata["outOfBounds"]:
                    probs.append(f"outOfBounds={len(sdata['outOfBounds'])}:{[(x['sel'], x['rect']) for x in sdata['outOfBounds'][:3]]}")
                if sdata["overlaps"]:
                    probs.append(f"overlaps={len(sdata['overlaps'])}:{[(x['pair'], x['area']) for x in sdata['overlaps'][:3]]}")
                if sdata["unclickableButtons"]:
                    probs.append(f"unclickable={len(sdata['unclickableButtons'])}:{sdata['unclickableButtons'][:2]}")
                if sdata["debug_strings"]:
                    probs.append(f"debug={sdata['debug_strings']}")
                if sdata["english_tokens"]:
                    probs.append(f"english={sdata['english_tokens']}")
                if skey == "01_title" and sdata.get("hasDevDrawer"):
                    probs.append("hasDevDrawer=True on default title!")
                if probs:
                    lines.append(f"  {vp_name} / {skey}: " + " | ".join(probs))
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after"], required=True)
    args = parser.parse_args()

    OUT_BASE.mkdir(parents=True, exist_ok=True)
    phase_dir = OUT_BASE / args.phase
    phase_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, Any] = {"phase": args.phase, "viewports": {}}
    overviews: list[str] = []
    for vp_name, vw, vh in VIEWPORTS:
        print(f"[AUDIT] Running {args.phase} at {vp_name}...", flush=True)
        results["viewports"][vp_name] = run_viewport_audit(phase_dir, vp_name, vw, vh)
        ov = compose_overview(phase_dir, vp_name, args.phase)
        overviews.append(str(ov))
        print(f"[OVERVIEW] Saved {ov}", flush=True)

    audit_path = OUT_BASE / f"audit_{args.phase}.json"
    audit_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[JSON] Saved {audit_path}", flush=True)

    summary = summarize_issues(results)
    print(f"\n=== DOM Audit Summary ({args.phase}) ===", flush=True)
    if not summary:
        print("  0 DOM flags detected!", flush=True)
    else:
        for ln in summary:
            print(ln, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
