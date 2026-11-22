#!/usr/bin/env python3
"""
v3 Full E2E UI, Frameless Monster, Sunken Hand, 7x13 Map, VFX & Flow Verifier.
Tests live http://127.0.0.1:8766/ at both 1600x960 and 1280x720 using system Chrome.
Outputs:
  - 美术母版/UI与动画方案_v1/ui_v3_audit.json
  - 美术母版/UI与动画方案_v1/captures/2026-11-21_正式版_v3空间优化_去框怪物_大分支地图验收图.png
  - coordinator brain copy
  - worker brain copy
"""

from __future__ import annotations

import io
import json
import shutil
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_DIR = ROOT / "美术母版" / "UI与动画方案_v1"
CAPTURES_DIR = OUT_DIR / "captures"
AUDIT_PATH = OUT_DIR / "ui_v3_audit.json"
COORD_ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\3c24709c-601a-48c0-8046-af4a7fb72e8c")
WORKER_ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\e28d0b51-343f-42bc-a896-8775977b9fd6")
SHEET_NAME = "2026-11-21_正式版_v3空间优化_去框怪物_大分支地图验收图.png"

BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def snap_pil(page) -> Image.Image:
    raw = page.screenshot()
    return Image.open(io.BytesIO(raw)).convert("RGB")


def audit_common_images_and_overflow(page, label: str, allow_vert: bool = False) -> dict:
    info = page.evaluate(
        """() => {
            const doc = document.documentElement;
            const imgs = [...document.querySelectorAll('img')].map(im => ({
                cls: im.className,
                src: im.getAttribute('src') || '',
                complete: im.complete,
                w: im.naturalWidth,
                h: im.naturalHeight,
                visible: im.offsetParent !== null || im.getBoundingClientRect().width > 0,
            }));
            const broken = imgs.filter(x => !x.complete || x.w <= 0);
            return {
                viewportW: window.innerWidth,
                viewportH: window.innerHeight,
                scrollW: doc.scrollWidth,
                clientW: doc.clientWidth,
                scrollH: doc.scrollHeight,
                clientH: doc.clientHeight,
                horizOverflow: doc.scrollWidth > doc.clientWidth + 1,
                vertOverflow: doc.scrollHeight > window.innerHeight + 2,
                imgCount: imgs.length,
                brokenImgs: broken,
            };
        }"""
    )
    assert not info["brokenImgs"], f"[{label}] Broken images detected: {info['brokenImgs']}"
    assert not info["horizOverflow"], f"[{label}] Horizontal overflow: {info['scrollW']} > {info['clientW']}"
    if not allow_vert:
        assert not info["vertOverflow"], f"[{label}] Vertical overflow: {info['scrollH']} > {info['viewportH']}"
    return info


def audit_combat_dom(page, label: str, max_bottom_deck_h: int) -> dict:
    res = page.evaluate(
        """() => {
            const doc = document.documentElement;
            const shrineCol = document.querySelector('.shrine-col');
            const shrinePortrait = document.querySelector('.shrine-portrait-img');
            const shrineFrame = document.querySelector('.shrine-portrait-frame');
            const comps = [...document.querySelectorAll('.companions-grid .comp-cell')];
            const foolHud = document.querySelector('[data-player-hud]');
            const celestialPill = document.querySelector('[data-celestial-pill]');
            const drawPile = document.querySelector('[data-pile="draw"]');
            const discardPile = document.querySelector('[data-pile="discard"]');
            const exhaustPile = document.querySelector('[data-pile="exhaust"]');
            const chainCompass = document.querySelector('[data-chain-compass]');
            const endBtn = document.getElementById('btn-end-turn');
            const energyOrb = document.querySelector('.energy-star-core');
            const bottomDeck = document.querySelector('.bottom-deck');

            const legacyEnemyBoxes = document.querySelectorAll('.enemy-card-frame, .enemy-card-inner, .enemy-head, .enemy-card-note').length;

            const enemyChecks = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]')].map(en => {
                const img = en.querySelector('.enemy-monster-img');
                const stage = en.querySelector('.enemy-monster-stage');
                const pillar = en.querySelector('.purify-pillar');
                const badge = en.querySelector('.seal-badge');
                const crack = en.querySelector('.enemy-crack-seal');
                const aura = en.querySelector('.monster-aura-ring');
                const vitals = en.querySelector('.enemy-vitals-wrap');

                let cornerAlpha = null;
                let centerAlpha = null;
                if (img && img.complete && img.naturalWidth > 0) {
                    const cv = document.createElement('canvas');
                    cv.width = img.naturalWidth;
                    cv.height = img.naturalHeight;
                    const ctx = cv.getContext('2d');
                    if (ctx) {
                        ctx.drawImage(img, 0, 0);
                        const tl = ctx.getImageData(0, 0, 1, 1).data[3];
                        const tr = ctx.getImageData(cv.width - 1, 0, 1, 1).data[3];
                        const bl = ctx.getImageData(0, cv.height - 1, 1, 1).data[3];
                        const br = ctx.getImageData(cv.width - 1, cv.height - 1, 1, 1).data[3];
                        const mid = ctx.getImageData(Math.floor(cv.width / 2), Math.floor(cv.height / 2), 1, 1).data[3];
                        cornerAlpha = [tl, tr, bl, br];
                        centerAlpha = mid;
                    }
                }

                const crackOp = crack ? parseFloat(getComputedStyle(crack).opacity) : 0;
                const crackVisible = !!(crack && getComputedStyle(crack).display !== 'none' && crackOp > 0.05);
                const suitClass = pillar?.querySelector('.suit-badge')?.className || '';
                const suitMatch = suitClass.match(/suit-(sword|cup|wand|coin)/);
                return {
                    uid: en.getAttribute('data-enemy-uid'),
                    name: en.querySelector('.enemy-name')?.textContent?.trim() || '',
                    isMonster: en.classList.contains('is-monster'),
                    hasStage: !!stage,
                    hasAura: !!aura,
                    hasVitals: !!vitals,
                    imgSrc: img ? (img.getAttribute('src') || '') : '',
                    naturalSize: img ? [img.naturalWidth, img.naturalHeight] : [0, 0],
                    cornerAlpha,
                    centerAlpha,
                    purifiedClass: en.classList.contains('is-purified'),
                    sealText: badge ? badge.textContent.trim() : '',
                    crackOpacity: crackOp,
                    hasCrackSvg: crackVisible,
                    hasInlinePillar: !!(pillar && pillar.classList.contains('is-inline')),
                    suit: suitMatch ? suitMatch[1] : 'none',
                };
            });

            const handCards = [...document.querySelectorAll('.hand-slot > .card.in-hand')].map(c => {
                const r = c.getBoundingClientRect();
                const descEl = c.querySelector('.s2-desc');
                const dr = descEl ? descEl.getBoundingClientRect() : null;
                const tf = getComputedStyle(c).transform;
                let cssScale = 1;
                if (tf && tf !== 'none') {
                    const m = new DOMMatrixReadOnly(tf);
                    cssScale = +(Math.hypot(m.m11, m.m12, m.m13)).toFixed(3);
                }
                return {
                    uid: c.getAttribute('data-card-uid'),
                    offsetW: c.offsetWidth,
                    offsetH: c.offsetHeight,
                    visualW: +r.width.toFixed(2),
                    visualH: +r.height.toFixed(2),
                    visualScale: cssScale,
                    top: Math.round(r.top),
                    bottom: Math.round(r.bottom),
                    descBottom: dr ? Math.round(dr.bottom) : 0,
                    descClippedBottom: dr ? dr.bottom > window.innerHeight + 1 : false,
                };
            });

            const shrineRect = shrineCol ? shrineCol.getBoundingClientRect() : null;
            const portraitRect = shrinePortrait ? shrinePortrait.getBoundingClientRect() : null;
            const frameRect = shrineFrame ? shrineFrame.getBoundingClientRect() : null;
            const shrineOverflow = shrineCol ? (shrineCol.scrollHeight > shrineCol.clientHeight + 2) : true;
            const combatMid = document.querySelector('.combat-mid');
            const combatMidOverflow = combatMid ? (combatMid.scrollHeight > combatMid.clientHeight + 2) : false;
            const tableEl = document.querySelector('.table');
            const tableScrollH = tableEl ? tableEl.scrollHeight : doc.scrollHeight;
            const combatVertOverflow = doc.scrollHeight > window.innerHeight + 2 || combatMidOverflow;

            const ribbonEl = document.querySelector('.ephemeris-center-ribbon');
            const rightEl = document.querySelector('.ephemeris-right');
            const ribbonRect = ribbonEl ? ribbonEl.getBoundingClientRect() : null;
            const rightRect = rightEl ? rightEl.getBoundingClientRect() : null;
            const topBarNoOverlap = !!(ribbonRect && rightRect && ribbonRect.right <= rightRect.left - 4);
            const bottomDeckRect = bottomDeck ? bottomDeck.getBoundingClientRect() : null;

            return {
                viewport: [window.innerWidth, window.innerHeight],
                docOverflowX: doc.scrollWidth > doc.clientWidth + 1,
                docOverflowY: doc.scrollHeight > window.innerHeight + 2,
                combatVertOverflow,
                combatMidOverflow,
                tableScrollH,
                shrineOverflow,
                topBarNoOverlap,
                topBarGapPx: (ribbonRect && rightRect) ? Math.round(rightRect.left - ribbonRect.right) : -1,
                leftRailW: shrineRect ? Math.round(shrineRect.width) : 0,
                bottomDeckH: bottomDeckRect ? Math.round(bottomDeckRect.height) : 0,
                portraitRect: portraitRect ? { w: Math.round(portraitRect.width), h: Math.round(portraitRect.height) } : null,
                portraitOk: !!(portraitRect && frameRect && portraitRect.width >= 48 && portraitRect.height >= 64 && portraitRect.top >= frameRect.top - 2 && portraitRect.bottom <= frameRect.bottom + 2),
                companionSlots: comps.length,
                hasFoolHud: !!foolHud,
                hasCelestialPill: !!celestialPill,
                hasGoldenTriangle: !!(drawPile && energyOrb && discardPile && exhaustPile && chainCompass && endBtn),
                endBtnInView: !!(endBtn && endBtn.getBoundingClientRect().bottom <= window.innerHeight + 2 && endBtn.getBoundingClientRect().right <= window.innerWidth + 2),
                legacyEnemyBoxes,
                enemyChecks,
                handCards,
                restingVisualScaleMax: handCards.length ? Math.max(...handCards.map(x => x.visualScale)) : 1,
            };
        }"""
    )
    assert not res["docOverflowX"], f"[{label}] Combat horizontal overflow!"
    assert not res["docOverflowY"] and not res["combatVertOverflow"], f"[{label}] Combat vertical overflow: {res}"
    assert not res["shrineOverflow"], f"[{label}] Left shrine rail overflowed: {res}"
    assert res["topBarNoOverlap"], f"[{label}] Ephemeris center ribbon overlaps top-right rune strip: gap={res['topBarGapPx']}px"
    assert res["bottomDeckH"] <= max_bottom_deck_h, f"[{label}] Bottom deck too tall: {res['bottomDeckH']} > {max_bottom_deck_h}"
    assert res["legacyEnemyBoxes"] == 0, f"[{label}] Legacy enemy card frames still present: {res['legacyEnemyBoxes']}"
    assert res["portraitOk"], f"[{label}] Main shrine portrait broken/clipped: {res}"
    assert res["companionSlots"] == 2, f"[{label}] Expected 2 companion slots, got {res['companionSlots']}"
    assert res["hasFoolHud"], f"[{label}] Missing 0 Fool HUD"
    assert res["hasCelestialPill"], f"[{label}] Missing celestial bar"
    assert res["hasGoldenTriangle"] and res["endBtnInView"], f"[{label}] Bottom golden triangle incomplete/clipped: {res}"
    assert res["restingVisualScaleMax"] < 0.90, f"[{label}] Sunken hand scale >= 0.90: {res['restingVisualScaleMax']}"
    clipped_cards = [c for c in res["handCards"] if c["descClippedBottom"]]
    assert not clipped_cards, f"[{label}] Sunken hand card .s2-desc text clipped below viewport: {clipped_cards}"
    assert res["enemyChecks"], f"[{label}] No enemies rendered"
    for en in res["enemyChecks"]:
        assert en["isMonster"] and en["hasStage"] and en["hasInlinePillar"], f"[{label}] Enemy missing frameless monster DOM: {en}"
        assert en["imgSrc"].startswith("./assets/enemies/"), f"[{label}] Enemy imgSrc not in ./assets/enemies/: {en}"
        assert en["naturalSize"] == [512, 512], f"[{label}] Enemy naturalSize != [512, 512]: {en}"
        assert en["cornerAlpha"] == [0, 0, 0, 0], f"[{label}] Enemy PNG/WebP corners not transparent: {en}"
    return res


def wait_combat_settled(page, timeout_ms: int = 9000) -> None:
    deadline = time.monotonic() + timeout_ms / 1000.0
    while time.monotonic() < deadline:
        res = page.evaluate(
            """() => {
                const btn = document.getElementById('btn-end-turn');
                const overlayTitle = document.querySelector('.overlay .modal .modal-title')?.textContent?.trim() || '';
                if (overlayTitle) return 'over';
                const dlg = document.querySelector('dialog[open]');
                const title = dlg?.querySelector('.modal-title')?.textContent?.trim() || '';
                if (title.includes('战斗胜利') || title.includes('倒下了')) return 'over';
                if (dlg) {
                    if (dlg.querySelector('.suit-choice .suit-btn')) return 'pick_suit';
                    const okBtn = [...dlg.querySelectorAll('button')].find(b => b.textContent.includes('确定'));
                    if (okBtn && okBtn.disabled && dlg.querySelector('.pick-item:not(.sel)')) return 'pick_item';
                    if (okBtn && !okBtn.disabled) return 'confirm_choice';
                }
                if (btn && !btn.disabled) return 'ready';
                return 'wait';
            }"""
        )
        if res in ("over", "ready"):
            page.wait_for_timeout(120)
            return
        if res == "pick_suit":
            page.locator("dialog[open] .suit-choice .suit-btn").first.click()
        elif res == "pick_item":
            page.locator("dialog[open] .pick-item:not(.sel)").first.click()
        elif res == "confirm_choice":
            page.locator("dialog[open] button:has-text('确定')").first.click()
        page.wait_for_timeout(80)
    raise TimeoutError(f"Combat did not settle within {timeout_ms}ms")


def check_hover_sunken_hand(page, label: str) -> dict:
    page.mouse.move(10, 10)
    page.wait_for_timeout(140)
    target = page.evaluate(
        """() => {
            const slots = [...document.querySelectorAll('.hand-slot')];
            const mid = slots[Math.floor(slots.length / 2)];
            if (!mid) return null;
            const c = mid.querySelector('.card.in-hand');
            if (!c) return null;
            const r = c.getBoundingClientRect();
            return {
                uid: c.getAttribute('data-card-uid'),
                restTop: r.top,
                restScale: +(r.width / Math.max(1, c.offsetWidth)).toFixed(3),
                cx: r.left + r.width * 0.5,
                cy: r.top + r.height * 0.45,
            };
        }"""
    )
    assert target is not None, f"[{label}] Missing center hand slot"
    page.mouse.move(target["cx"], target["cy"], steps=6)
    page.wait_for_timeout(280)
    res = page.evaluate(
        """(uid) => {
            const c = document.querySelector(`.hand-slot > .card.in-hand[data-card-uid="${uid}"]`);
            const slot = c ? c.closest('.hand-slot') : null;
            const pop = document.getElementById('card-inspect-pop');
            const enemies = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]')].map(e => e.getBoundingClientRect());
            const rectOverlap = (a, b) => {
                const w = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
                const h = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
                return w * h;
            };
            const cr = c ? c.getBoundingClientRect() : null;
            const popOpen = !!(pop && pop.matches(':popover-open'));
            const stage = popOpen ? pop.querySelector('.inspect-stage') : null;
            const sr = stage ? stage.getBoundingClientRect() : null;
            let enemyOverlap = 0;
            for (const er of enemies) {
                if (cr) enemyOverlap += rectOverlap(cr, er);
                if (sr) enemyOverlap += rectOverlap(sr, er);
            }
            const tf = c ? getComputedStyle(c).transform : '';
            let raisedScale = 1;
            if (tf && tf !== 'none') {
                const m = new DOMMatrixReadOnly(tf);
                raisedScale = +(Math.hypot(m.m11, m.m12, m.m13)).toFixed(3);
            }
            return {
                isRaised: !!(slot && slot.classList.contains('is-raised')),
                raisedTop: cr ? Math.round(cr.top) : 0,
                raisedScale,
                popOpen,
                enemyOverlapArea: Math.round(enemyOverlap),
            };
        }""",
        target["uid"],
    )
    assert res["isRaised"], f"[{label}] Hovered sunken card did not get .is-raised: {res}"
    assert res["raisedScale"] >= 0.98, f"[{label}] Raised card scale < 0.98: {res}"
    assert res["raisedTop"] < target["restTop"] - 20, f"[{label}] Raised card did not rise cleanly: {res} vs {target}"
    assert res["popOpen"], f"[{label}] Hover 2x inspect popover did not open!"
    assert res["enemyOverlapArea"] == 0, f"[{label}] Raised card / 2x inspect overlapped enemy! area={res['enemyOverlapArea']}"
    return {**target, **res}


def run_verification() -> dict:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    COORD_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    WORKER_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    frames: dict[str, Image.Image] = {}
    audit: dict = {"desktop_1600": {}, "compact_1280": {}}

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE, headless=True)

        # ==================== 1. DESKTOP 1600x960 FLOW ====================
        ctx = browser.new_context(viewport={"width": 1600, "height": 960})
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        page.goto(BASE_URL, wait_until="networkidle")
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".screen-title .title-heading")
        page.wait_for_timeout(160)
        title_common = audit_common_images_and_overflow(page, "title_1600")
        title_meta = page.evaluate(
            """() => ({
                spreadPages: document.querySelectorAll('.spread-page').length,
                ascButtons: document.querySelectorAll('.asc-rune-btn').length,
                heading: document.querySelector('.title-heading')?.textContent?.trim() || '',
            })"""
        )
        assert title_meta["spreadPages"] == 2 and title_meta["ascButtons"] == 11
        audit["desktop_1600"]["title"] = {**title_common, **title_meta}

        # Streamlined select_main
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".select-wrap .char-col button")
        page.mouse.move(10, 10)
        page.wait_for_timeout(160)
        sel_common = audit_common_images_and_overflow(page, "select_main_1600")
        sel_meta = page.evaluate(
            """() => ({
                charCols: document.querySelectorAll('.select-wrap .char-col').length,
                hasArcanaStrip: document.querySelectorAll('.select-wrap .arcana-strip').length > 0,
                hasCodexBtn: !![...document.querySelectorAll('.select-wrap button')].find(b => b.textContent.includes('星环图鉴')),
                scrollH: document.documentElement.scrollHeight,
                innerH: window.innerHeight,
            })"""
        )
        assert sel_meta["charCols"] == 3 and not sel_meta["hasArcanaStrip"] and sel_meta["hasCodexBtn"]
        assert sel_meta["scrollH"] <= sel_meta["innerH"] + 2, f"select_main 1600 overflow: {sel_meta}"
        audit["desktop_1600"]["select_main"] = {**sel_common, **sel_meta}
        frames["select_main_1600"] = snap_pil(page)

        # Pick main -> Wide 7x13 Map
        page.locator(".char-col button").first.click()
        page.wait_for_selector(".map-wrap .act-law-card")
        page.wait_for_timeout(180)
        map_common = audit_common_images_and_overflow(page, "map_1600")
        map_meta = page.evaluate(
            """() => {
                const lawEl = document.querySelector('.act-law-card');
                const chips = [...document.querySelectorAll('.node-affix-chip')].map(el => el.textContent.trim());
                const scroller = document.querySelector('.map-scroll');
                const nodes = [...document.querySelectorAll('.map-node')];
                const xs = new Set(nodes.filter(n => !n.classList.contains('t-boss')).map(n => Math.round(parseFloat(n.style.left || '0'))));
                return {
                    lawText: lawEl ? lawEl.textContent.replace(/\\s+/g, ' ').trim() : '',
                    affixCount: chips.length,
                    totalNodes: nodes.length,
                    distinctColCount: xs.size,
                    availCount: document.querySelectorAll('.map-node.avail').length,
                    mapScrollHorizFit: scroller ? scroller.scrollWidth <= scroller.clientWidth + 2 : false,
                    mapScrollW: scroller ? scroller.scrollWidth : 0,
                    mapClientW: scroller ? scroller.clientWidth : 0,
                };
            }"""
        )
        assert "第 1 幕天象" in map_meta["lawText"], f"Missing Act 1 Celestial Law: {map_meta}"
        assert map_meta["affixCount"] >= 1, f"Expected >=1 node affix chip: {map_meta}"
        assert map_meta["distinctColCount"] >= 7, f"Expected 7-col map, got {map_meta['distinctColCount']}"
        assert map_meta["mapScrollHorizFit"], f"7-col map overflows .map-scroll horizontally: {map_meta}"
        audit["desktop_1600"]["map"] = {**map_common, **map_meta}
        frames["map_1600"] = snap_pil(page)

        # Enter Act 1 Combat
        page.locator(".map-node.avail").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)
        page.mouse.move(10, 10)
        page.wait_for_timeout(180)

        combat_common = audit_common_images_and_overflow(page, "combat_1600")
        combat_dom = audit_combat_dom(page, "combat_1600", max_bottom_deck_h=195)
        assert any(e["sealText"] == "逆位" and e["hasCrackSvg"] for e in combat_dom["enemyChecks"]), (
            f"Expected reversed enemy with visible crack halo at battle start: {combat_dom['enemyChecks']}"
        )
        audit["desktop_1600"]["combat_start"] = {**combat_common, **combat_dom}
        frames["combat_1600"] = snap_pil(page)

        # Hover sunken hand -> 2x inspect check
        hover_res = check_hover_sunken_hand(page, "hover_1600")
        audit["desktop_1600"]["hover_inspect"] = hover_res
        frames["hover_inspect_1600"] = snap_pil(page)

        # Drag card aiming Bezier arrow check (prefer targeted attack card to verify enemy .is-targeted lock)
        page.mouse.move(10, 10)
        page.wait_for_timeout(140)
        drag_info = page.evaluate(
            """() => {
                const cards = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')];
                const en = document.querySelector('.enemies-arena [data-enemy-uid]:not(.dead)');
                if (!cards.length || !en) return null;
                const targetedCards = cards.filter(c => c.classList.contains('type-attack'));
                const c = targetedCards.length ? targetedCards[0] : cards[Math.floor(cards.length / 2)];
                const cr = c.getBoundingClientRect();
                const er = en.getBoundingClientRect();
                const cx = cr.left + cr.width * 0.5;
                const cy = cr.top + cr.height * 0.45;
                const hit = document.elementFromPoint(cx, cy);
                return {
                    cardUid: c.getAttribute('data-card-uid'),
                    cardName: c.querySelector('.s2-name')?.textContent?.trim() || '',
                    isAttack: c.classList.contains('type-attack'),
                    hitMatchesCard: !!(hit && c.closest('.hand-slot')?.contains(hit)),
                    cx, cy,
                    ex: er.left + er.width * 0.5,
                    ey: er.top + er.height * 0.45,
                };
            }"""
        )
        assert drag_info is not None and drag_info["hitMatchesCard"], f"Playable card not hit-testable: {drag_info}"
        page.mouse.move(drag_info["cx"], drag_info["cy"], steps=4)
        page.wait_for_timeout(60)
        page.mouse.down()
        page.mouse.move(drag_info["ex"], drag_info["ey"], steps=14)
        page.wait_for_timeout(120)
        aim_check = page.evaluate(
            """() => {
                const svg = document.getElementById('combat-aim-svg');
                const paths = svg ? [...svg.querySelectorAll('path')].map(p => ({
                    d: p.getAttribute('d') || '',
                    box: p.getBoundingClientRect().toJSON(),
                })) : [];
                return {
                    hasAimSvg: !!svg,
                    pathCount: paths.length,
                    validPath: paths.some(p => p.d.includes('Q') && (p.box.width > 10 || p.box.height > 10)),
                    targetedEnemies: document.querySelectorAll('[data-enemy-uid].is-targeted').length,
                };
            }"""
        )
        assert aim_check["hasAimSvg"] and aim_check["validPath"], f"Aim SVG Bezier arrow failed: {aim_check}"
        audit["desktop_1600"]["drag_aim"] = {**drag_info, **aim_check}
        frames["drag_aim_1600"] = snap_pil(page)
        page.mouse.up()
        wait_combat_settled(page)

        # Finish Floor 1 fight cleanly (smartly prefer matching suits to see if organic purify occurs)
        purify_observed = False
        purify_snapshot: dict | None = None
        for _step in range(36):
            st = page.evaluate(
                """() => {
                    const over = !!document.querySelector('.modal-title');
                    const purified = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]')].map(en => ({
                        name: en.querySelector('.enemy-name')?.textContent?.trim() || '',
                        seal: en.querySelector('.seal-badge')?.textContent?.trim() || '',
                        isPurified: en.classList.contains('is-purified'),
                        halvedTag: !!en.querySelector('.intent-halved-tag'),
                        crackOpacity: parseFloat(getComputedStyle(en.querySelector('.enemy-crack-seal')).opacity),
                    }));
                    const targetEn = document.querySelector('.enemies-arena [data-enemy-uid]:not(.dead):not(.is-purified)');
                    const firstSuitEl = targetEn?.querySelector('.purify-pillar .suit-badge');
                    const targetSuit = firstSuitEl?.className.match(/suit-(sword|cup|wand|coin)/)?.[1] || '';
                    const playables = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')].map(c => ({
                        uid: c.getAttribute('data-card-uid'),
                        matches: targetSuit ? c.classList.contains('suit-' + targetSuit) : false,
                        isSkill: c.classList.contains('type-skill') || c.classList.contains('type-power'),
                    }));
                    playables.sort((a, b) => (Number(b.matches) * 2 + Number(b.isSkill)) - (Number(a.matches) * 2 + Number(a.isSkill)));
                    return { over, purified, nextUid: playables[0]?.uid || null };
                }"""
            )
            if not purify_observed and any(e["isPurified"] and "正位 · 已净化" in e["seal"] and e["crackOpacity"] == 0 for e in st["purified"]):
                purify_observed = True
                purify_snapshot = st
                if not st["over"]:
                    page.mouse.move(10, 10)
                    page.wait_for_timeout(450)
                    frames["purified_1600"] = snap_pil(page)
            if st["over"]:
                break
            if st["nextUid"]:
                page.locator(f".hand .card[data-card-uid='{st['nextUid']}']").click()
                if page.locator(".banner.target").count() > 0:
                    page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
                wait_combat_settled(page)
                page.wait_for_timeout(120)
            elif page.locator("#btn-end-turn").is_enabled():
                page.locator("#btn-end-turn").click()
                wait_combat_settled(page)
                page.wait_for_timeout(120)
            else:
                break

        # Verify Silent Auto-Gold Reward Tray & Spacious 3-Card Pick Modal
        assert page.locator("button:has-text('领取奖励')").count() > 0, "Combat did not reach victory reward modal"
        page.locator("button:has-text('领取奖励')").click()
        page.wait_for_selector(".reward-tray-panel")
        page.wait_for_timeout(160)
        reward_audit = page.evaluate(
            """() => {
                const autoGold = document.querySelector('.auto-gold-chip')?.textContent?.trim() || '';
                const rows = [...document.querySelectorAll('.reward-tray-row')].map(r => r.textContent.replace(/\\s+/g, ' ').trim());
                const manualGold = rows.some(r => r.includes('星尘') && r.includes('领取'));
                return {
                    autoGold,
                    rowCount: rows.length,
                    rows,
                    manualGold,
                    hasCardChoiceRow: rows.some(r => r.includes('三选一')),
                };
            }"""
        )
        assert "已自动收入" in reward_audit["autoGold"] and not reward_audit["manualGold"], f"Auto-gold check failed: {reward_audit}"
        assert reward_audit["hasCardChoiceRow"], f"Missing 3-card pick tray row: {reward_audit}"
        audit_common_images_and_overflow(page, "reward_tray_1600")
        frames["reward_tray_1600"] = snap_pil(page)

        # Open Spacious 3-Card Pick Modal
        page.locator("button.reward-tray-row:has-text('三选一')").click()
        page.wait_for_selector(".rw-cards.pick-stage-cards .pickable")
        page.wait_for_timeout(140)
        pick_modal_audit = page.evaluate(
            """() => {
                const box = document.querySelector('.rw-cards.pick-stage-cards');
                const cs = box ? getComputedStyle(box) : null;
                const gap = cs ? parseFloat(cs.columnGap || cs.gap || '0') : 0;
                const picks = [...document.querySelectorAll('.rw-cards.pick-stage-cards .pickable .card')].length;
                const skipBtns = [...document.querySelectorAll('dialog[open] button')].filter(b => b.textContent.trim() === '跳过').length;
                return { gap, picks, skipBtns };
            }"""
        )
        assert pick_modal_audit["gap"] >= 24, f"Pick modal gap < 24px: {pick_modal_audit}"
        assert pick_modal_audit["picks"] == 3 and pick_modal_audit["skipBtns"] == 1, f"Pick modal structure bad: {pick_modal_audit}"
        audit["desktop_1600"]["reward"] = {**reward_audit, "pick_modal": pick_modal_audit}
        frames["reward_pick_1600"] = snap_pil(page)

        # Pick 1st card and continue to Map
        page.locator(".rw-cards.pick-stage-cards .pickable").first.click()
        page.wait_for_timeout(120)
        page.locator("button.reward-continue-btn").click()
        page.wait_for_selector(".map-wrap")
        page.wait_for_timeout(120)

        # Test V Hierophant Altar Free Blessing Mode by positioning save cleanly on Altar's parent node
        altar_prep = page.evaluate(
            """() => {
                const raw = localStorage.getItem('tarot_spire_save');
                if (!raw) return false;
                const save = JSON.parse(raw);
                const altar = save.nodes.find(n => n.type === 'altar');
                if (!altar) return false;
                const parent = save.nodes.find(n => n.next.includes(altar.id));
                if (!parent) return false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { altarId: altar.id, parentId: parent.id };
            }"""
        )
        assert altar_prep, "Could not locate Altar node on generated map"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-altar")
        page.locator(".map-node.avail.t-altar").first.click()
        page.wait_for_selector(".altar-free-banner")
        page.mouse.move(10, 10)
        page.wait_for_timeout(180)
        altar_audit = audit_common_images_and_overflow(page, "altar_1600", allow_vert=True)
        altar_dom = page.evaluate(
            """() => ({
                hasFreeLearn: !![...document.querySelectorAll('.altar-free-banner button')].find(b => b.textContent.includes('免费领悟')),
                hasTrade: !![...document.querySelectorAll('.altar-free-banner button')].find(b => b.textContent.includes('以牌易牌')),
                altarCards: document.querySelectorAll('.altar-cards .shop-item').length,
            })"""
        )
        assert altar_dom["hasFreeLearn"] and altar_dom["hasTrade"] and altar_dom["altarCards"] >= 1, f"Altar free banner failed: {altar_dom}"
        frames["altar_1600"] = snap_pil(page)
        # Execute free learn blessing to verify freeUsed transition
        page.locator(".altar-free-banner button:has-text('免费领悟')").click()
        page.wait_for_selector("dialog[open] .pick-item")
        page.locator("dialog[open] .pick-item").first.click()
        page.locator("dialog[open] button:has-text('免费领悟')").click()
        page.wait_for_selector(".altar-free-used")
        audit["desktop_1600"]["altar"] = {**altar_audit, **altar_dom, "freeUsedConfirmed": True}

        # Guaranteed Suit-Matched Combat Verification:
        # Tests 4-suit VFX (sword/cup/wand/coin), chain_up, power card, exhaust card, enemy kill, AND live purification!
        # Step 1: Jump to a floor 1 fight with fixed save to read enemy suit, then reload same node with suit-matched deck
        page.evaluate(
            """() => {
                const raw = localStorage.getItem('tarot_spire_save');
                const save = JSON.parse(raw);
                save.currentNodeId = null;
                for (const n of save.nodes) { n.visited = false; }
                save.hp = save.maxHp;
                save.gold = 120;
                // First enter with base 5 cards to discover the exact enemy suit for this seed
                save.deck = [
                    { uid: 901, id: 'sword_03', up: false },
                    { uid: 902, id: 'cup_06', up: false },
                    { uid: 903, id: 'wand_06', up: false },
                    { uid: 904, id: 'coin_08', up: false },
                    { uid: 905, id: 'deepseek_c08', up: false },
                ];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }"""
        )
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-fight")
        # Save exact pre-fight snapshot before clicking node
        pre_fight_save = page.evaluate("() => localStorage.getItem('tarot_spire_save')")
        page.locator(".map-node.avail.t-fight").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)

        target_suit = page.evaluate(
            """() => {
                const el = document.querySelector('.enemies-arena [data-enemy-uid]:not(.dead)');
                if (!el) return 'sword';
                const m = el.className.match(/suit-(sword|cup|wand|coin)/);
                return m ? m[1] : 'sword';
            }"""
        )

        # Build an 8-card deterministic suit-matched + 4-suit + exhaust + power deck
        suit_pack = {
            "sword": ["sword_01", "sword_03", "sword_02"],
            "cup": ["cup_01", "cup_02", "cup_06"],
            "wand": ["wand_01", "wand_06", "wand_03"],
            "coin": ["coin_01", "coin_08", "coin_03"],
        }[target_suit]
        matched_deck_ids = suit_pack + ["coin_08", "cup_06", "wand_06", "sword_03", "deepseek_c08"]

        # Inject suit-matched deck & reload pre-fight save, re-entering the EXACT same floor 1 fight
        page.evaluate(
            """([savedJson, ids]) => {
                const save = JSON.parse(savedJson);
                save.deck = ids.map((id, i) => ({ uid: 1000 + i, id, up: false }));
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }""",
            [pre_fight_save, matched_deck_ids],
        )
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-fight")
        page.locator(".map-node.avail.t-fight").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)

        vfx_plays = 0
        for _pstep in range(16):
            st = page.evaluate(
                """(tSuit) => {
                    const over = !!document.querySelector('.modal-title');
                    const enList = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]')].map(en => ({
                        uid: en.getAttribute('data-enemy-uid'),
                        name: en.querySelector('.enemy-name')?.textContent?.trim() || '',
                        seal: en.querySelector('.seal-badge')?.textContent?.trim() || '',
                        isPurified: en.classList.contains('is-purified'),
                        halvedTag: !!en.querySelector('.intent-halved-tag'),
                        crackOpacity: parseFloat(getComputedStyle(en.querySelector('.enemy-crack-seal')).opacity),
                        ringBorder: getComputedStyle(en.querySelector('.monster-aura-ring')).borderColor,
                        dead: en.classList.contains('dead'),
                    }));
                    const playables = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')].map(c => ({
                        uid: c.getAttribute('data-card-uid'),
                        matches: c.classList.contains('suit-' + tSuit),
                        isCoin08: (c.querySelector('.s2-name')?.textContent || '').includes('星币八'),
                    }));
                    // Play coin_08 (exhaust+energy+draw) or matching suit cards first to guarantee 1-turn purification!
                    playables.sort((a, b) => (Number(b.matches) * 3 + Number(b.isCoin08) * 2) - (Number(a.matches) * 3 + Number(a.isCoin08) * 2));
                    return { over, enList, nextUid: playables[0]?.uid || null };
                }""",
                target_suit,
            )
            purified_list = [
                e for e in st["enList"]
                if e["isPurified"] and "正位 · 已净化" in e["seal"] and e["crackOpacity"] == 0 and e["halvedTag"]
            ]
            if purified_list and not purify_observed:
                purify_observed = True
                purify_snapshot = st
                if not st["over"]:
                    page.mouse.move(10, 10)
                    page.wait_for_timeout(450)
                    frames["purified_1600"] = snap_pil(page)
            if st["over"]:
                break
            if st["nextUid"]:
                page.locator(f".hand .card[data-card-uid='{st['nextUid']}']").click()
                if page.locator(".banner.target").count() > 0:
                    page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
                wait_combat_settled(page)
                vfx_plays += 1
                page.wait_for_timeout(120)
            elif page.locator("#btn-end-turn").is_enabled():
                page.locator("#btn-end-turn").click()
                wait_combat_settled(page)
                page.wait_for_timeout(120)
            else:
                break

        dangling_vfx = page.evaluate("() => document.querySelectorAll('.vfx-transient').length")
        assert purify_observed, f"Failed to trigger & observe live enemy purification! Last snapshot: {purify_snapshot}"
        assert dangling_vfx == 0, f"Found {dangling_vfx} dangling .vfx-transient elements!"
        audit["desktop_1600"]["purify_and_vfx"] = {
            "targetSuit": target_suit,
            "purify_observed": purify_observed,
            "vfx_cards_played": vfx_plays,
            "dangling_vfx": dangling_vfx,
            "snapshot": purify_snapshot,
        }
        ctx.close()

        # ==================== 2. COMPACT 1280x720 VIEWPORT FLOW ====================
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 720})
        page2 = ctx2.new_page()
        page2.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page2.on("pageerror", lambda e: page_errors.append(str(e)))
        page2.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        page2.goto(BASE_URL, wait_until="networkidle")
        page2.evaluate("() => localStorage.clear()")
        page2.reload(wait_until="networkidle")
        page2.wait_for_selector(".screen-title .title-heading")
        page2.wait_for_timeout(150)
        audit["compact_1280"]["title"] = audit_common_images_and_overflow(page2, "title_1280")

        page2.click("button:has-text('开始新的旅程')")
        page2.wait_for_selector(".select-wrap .char-col button")
        page2.wait_for_timeout(140)
        sel1280 = audit_common_images_and_overflow(page2, "select_main_1280")
        audit["compact_1280"]["select_main"] = sel1280

        page2.locator(".char-col button").first.click()
        page2.wait_for_selector(".map-wrap .act-law-card")
        page2.wait_for_timeout(150)
        map1280 = audit_common_images_and_overflow(page2, "map_1280")
        map1280_fit = page2.evaluate(
            """() => {
                const scroller = document.querySelector('.map-scroll');
                return {
                    mapScrollHorizFit: scroller ? scroller.scrollWidth <= scroller.clientWidth + 2 : false,
                    mapScrollW: scroller ? scroller.scrollWidth : 0,
                    mapClientW: scroller ? scroller.clientWidth : 0,
                };
            }"""
        )
        assert map1280_fit["mapScrollHorizFit"], f"1280x720 7-col map overflows .map-scroll horizontally: {map1280_fit}"
        audit["compact_1280"]["map"] = {**map1280, **map1280_fit}

        page2.locator(".map-node.avail").first.click()
        page2.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page2)
        page2.mouse.move(10, 10)
        page2.wait_for_timeout(180)
        c1280_common = audit_common_images_and_overflow(page2, "combat_1280")
        c1280_dom = audit_combat_dom(page2, "combat_1280", max_bottom_deck_h=180)
        audit["compact_1280"]["combat"] = {**c1280_common, **c1280_dom}
        frames["combat_1280"] = snap_pil(page2)

        ctx2.close()
        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"

    # ==================== 3. STITCH 10-PANEL VERIFICATION SHEET ====================
    tiles: list[tuple[str, Image.Image]] = [
        ("1. 1600×960 战斗牌桌（去框透明怪物 · 逆位红环 · 232px左栏 · 184px底栏）", frames["combat_1600"]),
        ("2. 1600×960 下沉手牌悬停抬起 + 2× 详情放大（0遮挡敌方）", frames["hover_inspect_1600"]),
        ("3. 1600×960 拖拽瞄准（二次贝塞尔瞄准弧线 + 敌方高亮锁定）", frames["drag_aim_1600"]),
        ("4. 1600×960 实机破印净化（正位·已净化 + 金色光环 + 裂隙归零 + 减半）", frames["purified_1600"]),
        ("5. 1600×960 大分支星图（7列×13层 + 天象法则 + 节点词缀芯片）", frames["map_1600"]),
        ("6. 1600×960 缔结主命精简页（单屏零星环条 · 紧凑三角色卡）", frames["select_main_1600"]),
        ("7. 1600×960 杀戮尖塔战利品托盘（静默自动入账星尘 + 战利品条目）", frames["reward_tray_1600"]),
        ("8. 1600×960 宽松三选一选牌弹窗（gap>=24px · 居中大卡面）", frames["reward_pick_1600"]),
        ("9. 1600×960 V 教皇星坛（免费领悟 / 以牌易牌双模免费赐福）", frames["altar_1600"]),
        ("10. 1280×720 紧凑视口战斗（零溢出 · 170px底栏 · 0.80x下沉手牌）", frames["combat_1280"]),
    ]

    cell_w, cell_h = 780, 468
    hdr_h = 36
    title_bar_h = 68
    pad = 16
    cols = 2
    rows = 5
    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = title_bar_h + rows * (hdr_h + cell_h + pad) + pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), (10, 14, 13))
    draw = ImageDraw.Draw(sheet)
    f_title = load_font(23)
    f_sub = load_font(14)
    f_lbl = load_font(16)

    draw.text(
        (pad, 12),
        "AI 塔罗尖塔 · v3 空间优化 · 去框透明怪物 · 7×13 大分支星图 · 全流程实机验收图",
        fill=(242, 213, 144),
        font=f_title,
    )
    draw.text(
        (pad, 43),
        f"1600×960 & 1280×720 实机零溢出/零报错/零断图 · 底栏={audit['desktop_1600']['combat_start']['bottomDeckH']}/{audit['compact_1280']['combat']['bottomDeckH']}px · 7列地图横向免滚 · 实机净化正位触发",
        fill=(206, 200, 184),
        font=f_sub,
    )

    for idx, (caption, im) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = title_bar_h + r * (hdr_h + cell_h + pad)
        draw.rectangle([x, y, x + cell_w - 1, y + hdr_h + cell_h - 1], outline=(145, 118, 66), fill=(16, 23, 21))
        draw.text((x + 12, y + 8), caption, fill=(242, 235, 224), font=f_lbl)
        fitted = im.resize((cell_w - 4, cell_h - 4), Image.Resampling.LANCZOS)
        sheet.paste(fitted, (x + 2, y + hdr_h + 2))

    sheet_path = CAPTURES_DIR / SHEET_NAME
    sheet.save(sheet_path)
    shutil.copy2(sheet_path, COORD_ARTIFACT_DIR / SHEET_NAME)
    shutil.copy2(sheet_path, WORKER_ARTIFACT_DIR / SHEET_NAME)

    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[PASS] v3 Full UI + Frameless Monsters + Map + VFX + Flow verification passed!")
    print(f"[SAVE] {sheet_path} ({sheet.width}x{sheet.height})")
    print(f"[AUDIT] {AUDIT_PATH}")
    return audit


if __name__ == "__main__":
    run_verification()
