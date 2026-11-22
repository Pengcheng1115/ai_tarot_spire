#!/usr/bin/env python3
"""
v5 Comprehensive Dual-Resolution E2E UI, Interactivity, Balance & Art Verifier.
Runs in SYSTEM python (uses playwright + PIL) against live http://127.0.0.1:8766/ at BOTH 1600x960 and 1280x720.

Outputs:
  - 美术母版/UI与动画方案_v1/ui_v5_audit.json
  - 美术母版/UI与动画方案_v1/captures/2026-11-22_正式版_v5左阵动画_瘦身手牌_商店平衡验收图.png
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
AUDIT_PATH = OUT_DIR / "ui_v5_audit.json"
WORKER_ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\37cc9583-aa2a-46b9-b237-1852ba558341")
SHEET_NAME = "2026-11-22_正式版_v5左阵动画_瘦身手牌_商店平衡验收图.png"

BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

EXPECTED_HUD_ICONS = [
    "hud_hp_heart.webp",
    "hud_stardust.webp",
    "hud_shield.webp",
    "hud_deck_back.webp",
    "hud_energy_core.webp",
]

ALL_STATUS_FILES = [
    "status_vulnerable.webp",
    "status_weak.webp",
    "status_frail.webp",
    "status_sharpness.webp",
    "status_resolve.webp",
    "status_mark.webp",
    "status_tide.webp",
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


def snap_pil(page) -> Image.Image:
    raw = page.screenshot()
    return Image.open(io.BytesIO(raw)).convert("RGB")


def install_vfx_spy(page) -> None:
    page.evaluate(
        """() => {
            if (window.__vfxSpyObserver) {
                window.__vfxSpyObserver.disconnect();
            }
            window.__vfxSpy = {
                seenClasses: {},
                dmgPopups: [],
                statusPills: [],
            };
            const recordEl = (el) => {
                if (!(el instanceof Element)) return;
                for (const cls of el.classList) {
                    if (cls.startsWith('vfx-')) {
                        window.__vfxSpy.seenClasses[cls] = (window.__vfxSpy.seenClasses[cls] || 0) + 1;
                    }
                }
                if (el.classList.contains('vfx-dmg-popup')) {
                    const txt = (el.textContent || '').trim();
                    if (txt) window.__vfxSpy.dmgPopups.push(txt);
                }
                if (el.classList.contains('vfx-status-pill')) {
                    const txt = (el.textContent || '').trim();
                    if (txt) window.__vfxSpy.statusPills.push(txt);
                }
            };
            const obs = new MutationObserver((muts) => {
                for (const m of muts) {
                    for (const node of m.addedNodes) {
                        if (node instanceof Element) {
                            recordEl(node);
                            node.querySelectorAll('[class*="vfx-"]').forEach(recordEl);
                        }
                    }
                }
            });
            obs.observe(document.body, { childList: true, subtree: true });
            window.__vfxSpyObserver = obs;
        }"""
    )


def reset_vfx_spy(page) -> None:
    page.evaluate(
        """() => {
            if (!window.__vfxSpy) return;
            window.__vfxSpy.seenClasses = {};
            window.__vfxSpy.dmgPopups = [];
            window.__vfxSpy.statusPills = [];
        }"""
    )


def read_vfx_spy(page) -> dict:
    return page.evaluate("() => window.__vfxSpy || {}")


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
    assert not info["brokenImgs"], f"[{label}] Broken images: {info['brokenImgs']}"
    assert not info["horizOverflow"], f"[{label}] Horizontal overflow: {info['scrollW']} > {info['clientW']}"
    if not allow_vert:
        assert not info["vertOverflow"], f"[{label}] Vertical overflow: {info['scrollH']} > {info['viewportH']}"
    return info


def wait_combat_settled(page, timeout_ms: int = 12000) -> str:
    deadline = time.monotonic() + timeout_ms / 1000.0
    while time.monotonic() < deadline:
        res = page.evaluate(
            """() => {
                if (document.querySelector('.screen-reward .reward-stage-panel')) return 'reward';
                const overlayTitle = document.querySelector('.overlay .modal .modal-title')?.textContent?.trim() || '';
                if (overlayTitle) return 'over';
                const dlg = document.querySelector('dialog[open]');
                if (dlg) {
                    if (dlg.querySelector('.suit-choice .suit-btn')) return 'pick_suit';
                    const okBtn = [...dlg.querySelectorAll('button')].find(b => b.textContent.includes('确定'));
                    if (okBtn && okBtn.disabled && dlg.querySelector('.pick-item:not(.sel)')) return 'pick_item';
                    if (okBtn && !okBtn.disabled) return 'confirm_choice';
                }
                const btn = document.getElementById('btn-end-turn');
                if (btn && !btn.disabled) return 'ready';
                return 'wait';
            }"""
        )
        if res in ("ready", "reward", "over"):
            page.wait_for_timeout(120)
            return res
        if res == "pick_suit":
            page.locator("dialog[open] .suit-choice .suit-btn").first.click()
        elif res == "pick_item":
            page.locator("dialog[open] .pick-item:not(.sel)").first.click()
        elif res == "confirm_choice":
            page.locator("dialog[open] button:has-text('确定')").first.click()
        page.wait_for_timeout(80)
    raise TimeoutError(f"Combat did not settle within {timeout_ms}ms")


def audit_map_v5(page, label: str) -> dict:
    common = audit_common_images_and_overflow(page, label)
    res = page.evaluate(
        """() => {
            const bg = document.querySelector('img.map-bg-img');
            const bgOpacity = bg ? parseFloat(getComputedStyle(bg).opacity) : 0;
            const shopNodes = document.querySelectorAll('.map-node.t-shop').length;
            const foolTokens = [...document.querySelectorAll('img.fool-token-img')].map(im => ({
                src: im.getAttribute('src') || '',
                ok: im.complete && im.naturalWidth === 256 && im.naturalHeight === 256,
            }));
            const bossCrest = document.querySelector('.map-node.t-boss .boss-crest-badge')?.textContent?.trim() || '';
            const centerBtn = document.querySelector('.map-center-btn');
            const centerBtnText = centerBtn ? centerBtn.textContent.trim() : '';
            const emptySeals = [...document.querySelectorAll('img.mini-empty-seal')].map(im => ({
                src: im.getAttribute('src') || '',
                ok: im.complete && im.naturalWidth === 256,
            }));
            const scroller = document.querySelector('.map-scroll');
            const paths = [...document.querySelectorAll('.map-svg path.map-line')];
            const availPaths = paths.filter(p => p.classList.contains('avail-path')).length;
            return {
                hasStarChartBg: !!(bg && bg.complete && bg.naturalWidth === 1280 && (bg.getAttribute('src') || '').includes('star_chart_bg.webp')),
                bgOpacity,
                shopNodesCount: shopNodes,
                foolTokens,
                bossCrest,
                hasCenterBtn: !!centerBtn && centerBtnText.includes('回到当前位置'),
                emptySeals,
                mapScrollHorizFit: scroller ? scroller.scrollWidth <= scroller.clientWidth + 2 : false,
                bezierPaths: paths.filter(p => (p.getAttribute('d') || '').includes('Q')).length,
                availPaths,
            };
        }"""
    )
    assert res["hasStarChartBg"] and res["bgOpacity"] >= 0.85, f"[{label}] star_chart_bg opacity/load check failed: {res}"
    assert res["shopNodesCount"] == 3, f"[{label}] Expected 3 shops on Act 1 map, got {res['shopNodesCount']}"
    assert len(res["foolTokens"]) >= 1 and all(t["ok"] and "hud_fool_token" in t["src"] for t in res["foolTokens"]), f"[{label}] hud_fool_token failed: {res}"
    assert res["bossCrest"] and "BOSS" in res["bossCrest"], f"[{label}] Boss crest missing: {res}"
    assert res["hasCenterBtn"], f"[{label}] 回到当前位置 button missing: {res}"
    assert res["mapScrollHorizFit"], f"[{label}] Map horizontal scroll overflow: {res}"
    assert res["bezierPaths"] > 10 and res["availPaths"] >= 1, f"[{label}] Map paths missing: {res}"

    # Hover an unvisited reachable node at floor 4..8 and confirm .preview-path + .preview-node light up
    hover_idx = page.evaluate(
        """() => {
            const nodes = [...document.querySelectorAll('.map-node:not(.visited)')];
            const cand = nodes.find(n => {
                const aria = n.getAttribute('aria-label') || '';
                return aria.includes('第 4 层') || aria.includes('第 5 层') || aria.includes('第 6 层');
            }) || nodes.find(n => n.classList.contains('t-shop'));
            if (!cand) return -1;
            return [...document.querySelectorAll('.map-node')].indexOf(cand);
        }"""
    )
    assert hover_idx >= 0, f"[{label}] Could not locate unvisited target node for path preview"
    loc = page.locator(".map-node").nth(hover_idx)
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    assert box is not None
    page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=4)
    page.wait_for_timeout(160)
    preview_counts = page.evaluate(
        """() => ({
            previewPaths: document.querySelectorAll('.map-line.preview-path').length,
            previewNodes: document.querySelectorAll('.map-node.preview-node').length,
            inspectorSub: document.querySelector('.node-inspector-card .inspector-sub')?.textContent?.trim() || '',
        })"""
    )
    assert preview_counts["previewPaths"] >= 1 and preview_counts["previewNodes"] >= 1, (
        f"[{label}] Hovering unvisited node did not illuminate .preview-path / .preview-node: {preview_counts}"
    )

    # Keep screenshot while preview is active if caller wants, then test clear + center button
    preview_shot = snap_pil(page)
    page.mouse.move(8, 8)
    page.wait_for_timeout(100)
    cleared = page.evaluate("() => document.querySelectorAll('.map-line.preview-path').length")
    assert cleared == 0, f"[{label}] .preview-path did not clear on leave: {cleared}"

    # Test 回到当前位置 button
    page.evaluate("() => { const s = document.querySelector('.map-scroll'); if (s) s.scrollTop = 0; }")
    page.locator(".map-center-btn").click()
    page.wait_for_timeout(260)
    scrolled_top = page.evaluate("() => document.querySelector('.map-scroll')?.scrollTop || 0")
    assert scrolled_top > 100, f"[{label}] 回到当前位置 did not scroll map back down: scrollTop={scrolled_top}"

    return {**common, **res, "previewCheck": preview_counts, "scrolledTopAfterCenter": scrolled_top}, preview_shot


def audit_combat_v5(
    page,
    label: str,
    expected_scale: float,
    expected_comp_count: int = 0,
    check_all_7_statuses: bool = False,
) -> dict:
    common = audit_common_images_and_overflow(page, label)
    res = page.evaluate(
        """(expCompCount) => {
            const arenaBg = document.querySelector('img.arena-bg-img');
            const bottomDeck = document.querySelector('.bottom-deck');
            const bottomDeckRect = bottomDeck ? bottomDeck.getBoundingClientRect() : null;
            const foolEl = document.querySelector('[data-player-actor="fool"]');
            const foolImg = foolEl?.querySelector('img.fool-actor-img');
            const foolRect = foolEl ? foolEl.getBoundingClientRect() : null;
            const foolImgRect = foolImg ? foolImg.getBoundingClientRect() : null;
            const mainSpirit = document.querySelector('[data-player-actor="main"]');
            const mainImg = mainSpirit?.querySelector('img.spirit-actor-img');

            const inspectTransparentBorder = (imgEl) => {
                if (!imgEl || !imgEl.complete || imgEl.naturalWidth <= 0) return null;
                const cv = document.createElement('canvas');
                cv.width = imgEl.naturalWidth;
                cv.height = imgEl.naturalHeight;
                const ctx = cv.getContext('2d');
                if (!ctx) return null;
                ctx.drawImage(imgEl, 0, 0);
                const w = cv.width, h = cv.height;
                const corners = [
                    ctx.getImageData(0, 0, 1, 1).data[3],
                    ctx.getImageData(w - 1, 0, 1, 1).data[3],
                    ctx.getImageData(0, h - 1, 1, 1).data[3],
                    ctx.getImageData(w - 1, h - 1, 1, 1).data[3],
                ];
                let outerBorderMax = 0;
                const topRow = ctx.getImageData(0, 0, w, 1).data;
                const botRow = ctx.getImageData(0, h - 1, w, 1).data;
                for (let x = 0; x < w; x++) {
                    outerBorderMax = Math.max(outerBorderMax, topRow[x * 4 + 3], botRow[x * 4 + 3]);
                }
                const leftCol = ctx.getImageData(0, 0, 1, h).data;
                const rightCol = ctx.getImageData(w - 1, 0, 1, h).data;
                for (let y = 0; y < h; y++) {
                    outerBorderMax = Math.max(outerBorderMax, leftCol[y * 4 + 3], rightCol[y * 4 + 3]);
                }
                return {
                    src: imgEl.getAttribute('src') || '',
                    naturalSize: [w, h],
                    corners,
                    outerBorderMax,
                };
            };

            const compActors = [];
            for (let i = 0; i < expCompCount; i++) {
                const el = document.querySelector(`[data-player-actor="comp-${i}"]`);
                const im = el?.querySelector('img.spirit-actor-img');
                const r = im ? im.getBoundingClientRect() : null;
                compActors.push({
                    idx: i,
                    present: !!el,
                    renderedSize: r ? [Math.round(r.width), Math.round(r.height)] : [0, 0],
                    cutout: inspectTransparentBorder(im),
                });
            }

            const enemies = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]')].map(en => {
                const r = en.getBoundingClientRect();
                const im = en.querySelector('.enemy-monster-img');
                const vitals = en.querySelector('.enemy-vitals-wrap');
                const vr = vitals ? vitals.getBoundingClientRect() : r;
                return {
                    uid: en.getAttribute('data-enemy-uid'),
                    name: en.querySelector('.enemy-name')?.textContent?.trim() || '',
                    left: Math.round(r.left),
                    bottom: Math.round(r.bottom),
                    vitalsBottom: Math.round(vr.bottom),
                    imgOk: !!(im && im.complete && im.naturalWidth === 512),
                };
            });
            const minEnemyLeft = enemies.length ? Math.min(...enemies.map(e => e.left)) : window.innerWidth;
            const maxEnemyVitalsBottom = enemies.length ? Math.max(...enemies.map(e => e.vitalsBottom)) : 0;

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
                    name: c.querySelector('.s2-name')?.textContent?.trim() || '',
                    offsetW: c.offsetWidth,
                    offsetH: c.offsetHeight,
                    scale: cssScale,
                    top: Math.round(r.top),
                    bottom: Math.round(r.bottom),
                    descClippedBottom: dr ? dr.bottom > window.innerHeight + 1 : false,
                    buffedCount: c.querySelectorAll('.stat-live.is-buffed').length,
                    nerfedCount: c.querySelectorAll('.stat-live.is-nerfed').length,
                };
            });

            const allImgs = [...document.querySelectorAll('img')].map(im => ({
                src: im.getAttribute('src') || '',
                ok: im.complete && im.naturalWidth > 0,
                size: [im.naturalWidth, im.naturalHeight],
            }));

            const statusImgs = [...document.querySelectorAll('.status-row img.status-ico-img')].map(im => ({
                src: im.getAttribute('src') || '',
                alt: im.getAttribute('alt') || '',
                ok: im.complete && im.naturalWidth === 256 && im.naturalHeight === 256,
            }));

            const ribbonRect = document.querySelector('.ephemeris-center-ribbon')?.getBoundingClientRect();
            const rightRect = document.querySelector('.ephemeris-right')?.getBoundingClientRect();
            const minHandTop = handCards.length ? Math.min(...handCards.map(c => c.top)) : window.innerHeight;

            return {
                arenaBgOk: !!(arenaBg && arenaBg.complete && arenaBg.naturalWidth === 1280),
                arenaBgSrc: arenaBg ? arenaBg.getAttribute('src') || '' : '',
                bottomDeckH: bottomDeckRect ? Math.round(bottomDeckRect.height) : 0,
                foolPresent: !!foolEl,
                foolHeightPx: foolImgRect ? Math.round(foolImgRect.height) : 0,
                foolFacesRight: !!(foolRect && foolRect.right < minEnemyLeft),
                foolGapPx: foolRect ? Math.round(minEnemyLeft - foolRect.right) : -1,
                foolCutout: inspectTransparentBorder(foolImg),
                mainSpiritPresent: !!mainSpirit,
                mainSpiritCutout: inspectTransparentBorder(mainImg),
                compActors,
                hudSrcsPresent: allImgs.filter(x => x.ok).map(x => x.src),
                statusImgs,
                handCards,
                scaleMax: handCards.length ? Math.max(...handCards.map(c => c.scale)) : 1,
                scaleMin: handCards.length ? Math.min(...handCards.map(c => c.scale)) : 1,
                vitalsToHandGapPx: minHandTop - maxEnemyVitalsBottom,
                topBarNoOverlap: !!(ribbonRect && rightRect && ribbonRect.right <= rightRect.left - 4),
                topBarGapPx: (ribbonRect && rightRect) ? Math.round(rightRect.left - ribbonRect.right) : -1,
                enemies,
            };
        }""",
        expected_comp_count,
    )
    assert res["arenaBgOk"], f"[{label}] Arena bg failed: {res['arenaBgSrc']}"
    assert res["bottomDeckH"] <= 164, f"[{label}] .bottom-deck too tall: {res['bottomDeckH']}px > 164px"
    assert res["foolPresent"] and res["foolHeightPx"] >= 145 and res["foolFacesRight"], f"[{label}] Fool actor failed: {res}"
    assert res["foolCutout"] and res["foolCutout"]["corners"] == [0, 0, 0, 0], f"[{label}] Fool cutout bad: {res['foolCutout']}"
    assert res["mainSpiritPresent"] and res["mainSpiritCutout"], f"[{label}] Main spirit missing"
    assert res["mainSpiritCutout"]["corners"] == [0, 0, 0, 0] and res["mainSpiritCutout"]["outerBorderMax"] == 0, (
        f"[{label}] Main spirit black border artifact: {res['mainSpiritCutout']}"
    )
    for ca in res["compActors"]:
        assert ca["present"] and ca["cutout"], f"[{label}] Companion comp-{ca['idx']} missing: {ca}"
        assert ca["cutout"]["corners"] == [0, 0, 0, 0] and ca["cutout"]["outerBorderMax"] == 0, (
            f"[{label}] Companion comp-{ca['idx']} rectangular border artifact: {ca['cutout']}"
        )
    for hud_name in EXPECTED_HUD_ICONS:
        assert any(hud_name in s for s in res["hudSrcsPresent"]), f"[{label}] Missing HUD icon {hud_name} in {res['hudSrcsPresent']}"
    assert res["topBarNoOverlap"], f"[{label}] Topbar overlap: {res['topBarGapPx']}px"
    assert res["handCards"], f"[{label}] No hand cards"
    assert all(c["offsetW"] == 150 and c["offsetH"] == 214 for c in res["handCards"]), f"[{label}] Hand card box changed from 150x214: {res['handCards']}"
    assert all(not c["descClippedBottom"] for c in res["handCards"]), f"[{label}] Card desc clipped at bottom: {res['handCards']}"
    assert abs(res["scaleMax"] - expected_scale) <= 0.03, f"[{label}] Expected resting scale {expected_scale}, got {res['scaleMax']}"
    assert res["vitalsToHandGapPx"] >= 12, f"[{label}] Enemy vitals too close to hand: {res['vitalsToHandGapPx']}px"
    if check_all_7_statuses:
        assert all(st["ok"] for st in res["statusImgs"]), f"[{label}] Some status icons invalid: {res['statusImgs']}"
        seen_status_files = {Path(st["src"]).name for st in res["statusImgs"]}
        missing_st = set(ALL_STATUS_FILES) - seen_status_files
        assert not missing_st, f"[{label}] Missing rendered status icons in live combat: {missing_st} (seen={seen_status_files})"
    return {**common, **res}


def audit_compact_hover(page, label: str) -> tuple[dict, Image.Image]:
    page.mouse.move(10, 10)
    page.wait_for_timeout(120)
    card_idx = page.evaluate(
        """() => {
            const cards = [...document.querySelectorAll('.hand-slot > .card.in-hand')];
            const idx = cards.findIndex(c => c.querySelector('.stat-live'));
            return idx >= 0 ? idx : Math.min(1, cards.length - 1);
        }"""
    )
    assert card_idx >= 0
    box = page.locator(".hand-slot > .card.in-hand").nth(card_idx).bounding_box()
    assert box is not None
    page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=6)
    page.wait_for_timeout(250)  # > 150ms dwell, < 280ms
    hover_info = page.evaluate(
        """() => {
            const pop = document.getElementById('card-inspect-pop');
            if (!pop) return { open: false };
            const isOpen = pop.matches(':popover-open');
            const isCompact = pop.classList.contains('is-compact-hand-inspect');
            const zoomed = pop.querySelector('.card-zoomed');
            const zoomedHidden = !zoomed || getComputedStyle(zoomed).display === 'none' || zoomed.getBoundingClientRect().width === 0;
            const kwCol = pop.querySelector('.inspect-kw-col');
            const kwRect = kwCol ? kwCol.getBoundingClientRect() : null;
            const enemies = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]:not(.dead)')].map(e => e.getBoundingClientRect());
            let enemyOverlapArea = 0;
            if (kwRect) {
                for (const er of enemies) {
                    const ow = Math.max(0, Math.min(kwRect.right, er.right) - Math.max(kwRect.left, er.left));
                    const oh = Math.max(0, Math.min(kwRect.bottom, er.bottom) - Math.max(kwRect.top, er.top));
                    enemyOverlapArea += ow * oh;
                }
            }
            const hasLoreTip = !!pop.querySelector('.kw-tip-box.is-lore-tip');
            return {
                open: isOpen,
                isCompact,
                zoomedHidden,
                hasLoreTip,
                kwRect: kwRect ? { left: Math.round(kwRect.left), top: Math.round(kwRect.top), width: Math.round(kwRect.width), height: Math.round(kwRect.height) } : null,
                enemyOverlapArea: Math.round(enemyOverlapArea),
                sourceOpacity: parseFloat(getComputedStyle(document.querySelectorAll('.hand-slot > .card.in-hand')[0]).opacity),
            };
        }"""
    )
    assert hover_info["open"] and hover_info["isCompact"], f"[{label}] Compact hand inspect popover failed: {hover_info}"
    assert hover_info["zoomedHidden"], f"[{label}] .card-zoomed NOT hidden in compact hand inspect: {hover_info}"
    assert hover_info["hasLoreTip"], f"[{label}] Tarot upright lore missing in compact hand inspect: {hover_info}"
    assert hover_info["enemyOverlapArea"] == 0, f"[{label}] Compact inspect covers enemy! overlap={hover_info}"
    shot = snap_pil(page)
    page.mouse.move(10, 10)
    page.wait_for_timeout(160)
    return hover_info, shot


def run_verification() -> dict:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    WORKER_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    frames: dict[str, Image.Image] = {}
    audit: dict = {"desktop_1600": {}, "compact_1280": {}}

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE, headless=True)

        # ==================== 1. DESKTOP 1600x960 FULL v5 VERIFICATION ====================
        ctx = browser.new_context(viewport={"width": 1600, "height": 960})
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        # 1.1 Title & Select Main
        page.goto(BASE_URL, wait_until="networkidle")
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".screen-title .title-heading")
        page.wait_for_timeout(150)
        audit["desktop_1600"]["title"] = audit_common_images_and_overflow(page, "title_1600")

        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".select-wrap .char-col button")
        page.mouse.move(10, 10)
        page.wait_for_timeout(150)
        audit["desktop_1600"]["select_main"] = audit_common_images_and_overflow(page, "select_main_1600")

        # 1.2 Map (7x13, opacity >= 0.85, 3 shops, fool token, Boss crest, 回到当前位置, path hover preview)
        page.locator(".char-col button").first.click()
        page.wait_for_selector(".map-wrap .act-law-card")
        page.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('img')];
                return imgs.length > 0 && imgs.every(im => im.complete && im.naturalWidth > 0);
            }""",
            timeout=15000,
        )
        page.wait_for_timeout(160)
        map_audit, frames["map_1600"] = audit_map_v5(page, "map_1600")
        audit["desktop_1600"]["map"] = map_audit

        base_map_save = page.evaluate("() => localStorage.getItem('tarot_spire_save')")
        assert base_map_save, "Missing tarot_spire_save"

        # 1.3 Audio Mute Toggle Persistence + Empress Shop (shop_bg + velvet shelf + discounted tag + 查看当前牌组)
        shop_prep = page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const shop = save.nodes.find(n => n.type === 'shop' && save.nodes.some(p => p.next.includes(n.id)));
                if (!shop) return null;
                const parent = save.nodes.find(p => p.next.includes(shop.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                save.gold = 420;
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { shopId: shop.id, parentId: parent.id };
            }""",
            base_map_save,
        )
        assert shop_prep, "Could not locate shop node with parent"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector("[data-sfx-toggle='true']")

        # Verify SFX toggle & persistence across reload
        sfx_btn = page.locator("[data-sfx-toggle='true']").first
        assert page.evaluate("() => localStorage.getItem('tarot_spire_muted')") in (None, "0")
        sfx_btn.click()
        page.wait_for_timeout(80)
        muted_ls = page.evaluate("() => localStorage.getItem('tarot_spire_muted')")
        assert muted_ls == "1", f"Expected tarot_spire_muted='1', got {muted_ls}"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector("[data-sfx-toggle='true']")
        persisted_muted = page.evaluate(
            """() => {
                const b = document.querySelector("[data-sfx-toggle='true']");
                return {
                    ls: localStorage.getItem('tarot_spire_muted'),
                    cls: b ? b.classList.contains('is-muted') : false,
                    text: b ? b.textContent.trim() : '',
                };
            }"""
        )
        assert persisted_muted["ls"] == "1" and persisted_muted["cls"] and "静音" in persisted_muted["text"], (
            f"SFX mute did not persist across reload: {persisted_muted}"
        )
        page.locator("[data-sfx-toggle='true']").first.click()
        assert page.evaluate("() => localStorage.getItem('tarot_spire_muted')") == "0"

        # Enter Empress Shop
        page.wait_for_selector(".map-node.avail.t-shop")
        page.locator(".map-node.avail.t-shop").first.click()
        page.wait_for_selector(".shop-panel .shop-shelf")
        page.wait_for_function(
            """() => {
                const bg = document.querySelector('img.shop-bg-img');
                return bg && bg.complete && bg.naturalWidth === 1280;
            }""",
            timeout=10000,
        )
        page.wait_for_timeout(160)
        shop_audit = {
            **audit_common_images_and_overflow(page, "shop_1600"),
            **page.evaluate(
                """() => {
                    const bg = document.querySelector('img.shop-bg-img');
                    const shelves = document.querySelectorAll('.shop-shelf').length;
                    const saleTags = [...document.querySelectorAll('.shop-sale-tag')].map(el => el.textContent.trim());
                    const deckBtn = [...document.querySelectorAll('button')].find(b => b.textContent.includes('查看当前牌组'));
                    return {
                        shopBgOk: !!(bg && bg.complete && bg.naturalWidth === 1280 && (bg.getAttribute('src') || '').includes('shop_bg.webp')),
                        shelves,
                        saleTags,
                        hasDeckBtn: !!deckBtn,
                        stardustBadge: document.querySelector('.shop-stardust-badge')?.textContent?.trim() || '',
                    };
                }"""
            ),
        }
        assert shop_audit["shopBgOk"] and shop_audit["shelves"] >= 4, f"Shop background/shelves failed: {shop_audit}"
        assert shop_audit["saleTags"] == ["半价特惠"], f"Discounted card tag missing: {shop_audit}"
        assert shop_audit["hasDeckBtn"], f"Shop 查看当前牌组 button missing: {shop_audit}"
        frames["shop_1600"] = snap_pil(page)

        # Test 查看当前牌组 modal + purchasing discounted card
        page.locator("button:has-text('查看当前牌组')").click()
        page.wait_for_selector("dialog[open] .pick-grid .card")
        page.locator("dialog[open] button:has-text('关闭')").click()
        page.locator(".shop-item.is-discounted button").click()
        page.wait_for_timeout(100)
        sold_txt = page.locator(".shop-item.is-discounted button").text_content()
        assert sold_txt == "已售", f"Shop purchase did not mark discounted card sold: {sold_txt}"
        audit["desktop_1600"]["shop"] = {**shop_audit, "sfxMutePersistence": persisted_muted, "purchasedDiscounted": True}

        # 1.4 Hierophant Altar (NO 免费领悟, HAS 以牌易牌 + buy buttons)
        altar_prep = page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const altar = save.nodes.find(n => n.type === 'altar' && save.nodes.some(p => p.next.includes(n.id)));
                if (!altar) return null;
                const parent = save.nodes.find(p => p.next.includes(altar.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                save.gold = 350;
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { altarId: altar.id, parentId: parent.id };
            }""",
            base_map_save,
        )
        assert altar_prep, "Could not locate altar node with parent"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-altar")
        page.locator(".map-node.avail.t-altar").first.click()
        page.wait_for_selector(".altar-free-banner")
        page.wait_for_timeout(160)
        altar_audit = {
            **audit_common_images_and_overflow(page, "altar_1600", allow_vert=True),
            **page.evaluate(
                """() => {
                    const txt = document.body.innerText;
                    const tradeBtn = [...document.querySelectorAll('button')].find(b => b.textContent.includes('以牌易牌'));
                    const buyBtns = [...document.querySelectorAll('.altar-cards button')].map(b => b.textContent.trim());
                    return {
                        hasOldFreeText: txt.includes('免费领悟'),
                        hasTradeBtn: !!tradeBtn,
                        buyBtns,
                        panelScrollH: document.querySelector('.center-panel')?.scrollHeight || 0,
                    };
                }"""
            ),
        }
        assert not altar_audit["hasOldFreeText"], f"Old '免费领悟' still present on Altar! {altar_audit}"
        assert altar_audit["hasTradeBtn"] and len(altar_audit["buyBtns"]) >= 2 and all("购买" in x for x in altar_audit["buyBtns"]), (
            f"Altar trade/buy buttons incomplete: {altar_audit}"
        )
        frames["altar_1600"] = snap_pil(page)
        page.locator(".altar-cards button").first.click()
        page.wait_for_timeout(100)
        assert page.locator(".altar-cards button").first.text_content() == "已请出"
        audit["desktop_1600"]["altar"] = altar_audit

        # 1.5 Act 3 Multi-Companion Arena + ALL 7 Status Icons + Live Buff/Nerf Preview + Compact Hover
        # Seed rng=1 picks enc_act3_elite_emperor (sequence m1 applies frail=2 to player on Turn 1 end!)
        elite_prep = page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const elite = save.nodes.find(n => n.type === 'elite' && save.nodes.some(p => p.next.includes(n.id)));
                if (!elite) return null;
                const parent = save.nodes.find(p => p.next.includes(elite.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                save.act = 3;
                save.rng = 1;
                save.lastEliteEnc = null;
                save.bossesBeaten = 2;
                save.companions = [
                    { id: 'claude', resonance: false },
                    { id: 'gemini', resonance: false },
                ];
                save.relics = [
                    'relic_wind_feather',
                    'relic_stone_shield',
                    'relic_whetstone_edge',
                    'relic_mist_bell',
                    'relic_tide_conch',
                    'relic_verdict_seal',
                ];
                save.runes = ['rune_twilight_opal', 'rune_star_prism', 'rune_wax_sword'];
                save.hp = 75;
                save.maxHp = 75;
                save.deck = [
                    { uid: 701, id: 'cup_02', up: false },
                    { uid: 702, id: 'sword_02', up: false },
                    { uid: 703, id: 'sword_03', up: false },
                    { uid: 704, id: 'wand_02', up: false },
                    { uid: 705, id: 'sword_01', up: false },
                ];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { eliteId: elite.id };
            }""",
            base_map_save,
        )
        assert elite_prep, "Could not locate elite node with parent"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-elite")
        page.locator(".map-node.avail.t-elite").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)

        # Turn 1: play cup_02 so Emperor forbids cup next turn (not sword/wand), then press 'E' to end turn -> Emperor applies frail 2!
        cup_uid = page.evaluate(
            """() => {
                const c = [...document.querySelectorAll('.hand-slot > .card.in-hand')].find(x => (x.querySelector('.s2-name')?.textContent || '').includes('圣杯二'));
                return c ? c.getAttribute('data-card-uid') : null;
            }"""
        )
        assert cup_uid, "cup_02 missing from 5-card Turn 1 hand"
        page.locator(f".hand .card[data-card-uid='{cup_uid}']").click()
        wait_combat_settled(page)

        # Test keyboard 'E' end-turn hotkey
        page.mouse.move(10, 10)
        page.keyboard.press("e")
        wait_combat_settled(page)
        turn_label = page.locator(".ephem-meta").text_content() or ""
        assert "回合 2" in turn_label, f"Keyboard 'E' did not advance to Turn 2: {turn_label}"

        # Turn 2: activate rune_twilight_opal (vulnerable + weak on Emperor) and play sword_02 #1 if needed?
        # Wait: sword_02 stays in hand for nerfed block preview? No, playing cup_02 left sword_02, sword_03, wand_02, sword_01 in hand.
        # Playing sword_01 triggers relic_verdict_seal -> mark: 1 on Emperor, leaving sword_02 (block nerfed!) & sword_03 (dmg buffed!) in hand!
        page.locator(".ephemeris-right .rune-chip-btn").first.click()
        wait_combat_settled(page)
        sword01_uid = page.evaluate(
            """() => {
                const c = [...document.querySelectorAll('.hand-slot > .card.in-hand')].find(x => (x.querySelector('.s2-name')?.textContent || '').includes('宝剑王牌'));
                return c ? c.getAttribute('data-card-uid') : null;
            }"""
        )
        assert sword01_uid, "sword_01 missing on Turn 2"
        page.locator(f".hand .card[data-card-uid='{sword01_uid}']").click()
        wait_combat_settled(page)
        page.mouse.move(10, 10)
        page.wait_for_timeout(180)

        # Audit ALL 7 status icons + Act 3 Fool + Main + comp-0 + comp-1 + buffed & nerfed live previews
        combat_7st_audit = audit_combat_v5(
            page,
            "combat_act3_7statuses_1600",
            expected_scale=0.76,
            expected_comp_count=2,
            check_all_7_statuses=True,
        )
        live_badges = page.evaluate(
            """() => ({
                buffed: [...document.querySelectorAll('.hand .stat-live.is-buffed')].map(el => el.textContent.trim()),
                nerfed: [...document.querySelectorAll('.hand .stat-live.is-nerfed')].map(el => el.textContent.trim()),
            })"""
        )
        assert len(live_badges["buffed"]) >= 1 and len(live_badges["nerfed"]) >= 1, (
            f"Expected both .stat-live.is-buffed and .stat-live.is-nerfed in live hand: {live_badges}"
        )
        frames["combat_spirits_7st_1600"] = snap_pil(page)

        hover_1600, frames["compact_hover_live_1600"] = audit_compact_hover(page, "compact_hover_1600")
        audit["desktop_1600"]["combat_act3_spirits_7statuses"] = {
            **combat_7st_audit,
            "livePreviewBadges": live_badges,
            "compactHover": hover_1600,
            "hotkeyEndTurnVerified": True,
        }

        # 1.6 Multi-Enemy Act 1: Hotkey '1', Right-Click Cancel (click-target & drag-aim), onTargetHoverChange, Impact VFX, -35% Purify, and Single-Screen Reward!
        fight_prep = page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const fight = save.nodes.find(n => n.type === 'fight' && n.floor >= 4 && save.nodes.some(p => p.next.includes(n.id)));
                if (!fight) return null;
                const parent = save.nodes.find(p => p.next.includes(fight.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                save.act = 1;
                save.rng = 101;
                save.relics = ['relic_wind_feather', 'relic_whetstone_edge'];
                save.runes = [null, null, null];
                save.deck = [
                    { uid: 801, id: 'sword_03', up: true },
                    { uid: 802, id: 'sword_09', up: true },
                    { uid: 803, id: 'legend_tower', up: true },
                    { uid: 804, id: 'sword_01', up: true },
                    { uid: 805, id: 'legend_chariot', up: true },
                ];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { fightId: fight.id };
            }""",
            base_map_save,
        )
        assert fight_prep, "Could not locate floor>=4 fight node"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-fight")
        page.locator(".map-node.avail.t-fight").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)
        install_vfx_spy(page)

        enemy_count = page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").count()
        assert enemy_count >= 2, f"Expected >=2 enemies on floor>=4 standard fight, got {enemy_count}"

        # 1.6a Hotkey '1' activates targeting -> Right-click cancels targeting
        page.keyboard.press("1")
        page.wait_for_timeout(120)
        assert page.locator(".banner.target").count() == 1 and page.locator(".hand .card.selected").count() == 1, (
            "Hotkey '1' did not enter targeting mode on targeted attack card"
        )
        page.mouse.click(520, 320, button="right")
        page.wait_for_timeout(120)
        assert page.locator(".banner.target").count() == 0 and page.locator(".hand .card.selected").count() == 0, (
            "Right-click did not cancel click-targeting mode!"
        )

        # 1.6b Mid-drag Bezier aim -> Right-click cancels drag aim without playing card
        drag_pts = page.evaluate(
            """() => {
                const c = document.querySelector('.hand-slot > .card.in-hand.type-attack:not(.unplayable)');
                const en = document.querySelector('.enemies-arena [data-enemy-uid]:not(.dead)');
                if (!c || !en) return null;
                const cr = c.getBoundingClientRect();
                const er = en.getBoundingClientRect();
                return {
                    handLen: document.querySelectorAll('.hand-slot > .card.in-hand').length,
                    cx: cr.left + cr.width * 0.5,
                    cy: cr.top + cr.height * 0.45,
                    ex: er.left + er.width * 0.5,
                    ey: er.top + er.height * 0.45,
                };
            }"""
        )
        assert drag_pts
        page.mouse.move(drag_pts["cx"], drag_pts["cy"], steps=4)
        page.wait_for_timeout(60)
        page.mouse.down(button="left")
        page.mouse.move(drag_pts["ex"], drag_pts["ey"], steps=10)
        page.wait_for_timeout(100)
        assert page.locator("#combat-aim-svg path").count() >= 1, "Bezier aim arc missing during drag"
        # Right-click while dragging (within <800ms of 1.6a cancel) must cancel immediately on press
        page.mouse.down(button="right")
        page.wait_for_timeout(40)
        assert page.locator("#combat-aim-svg path").count() == 0, "Right-click press during drag aim did not cancel immediately!"
        page.mouse.up(button="right")
        page.mouse.up(button="left")
        page.wait_for_timeout(140)
        after_rc_hand = page.locator(".hand-slot > .card.in-hand").count()
        assert after_rc_hand == drag_pts["handLen"] and page.locator("#combat-aim-svg path").count() == 0, (
            f"Right-click during drag aim failed to cancel! hand={after_rc_hand} vs {drag_pts['handLen']}"
        )

        # 1.6c Real drag aim capture + release for Impact VFX
        page.mouse.move(drag_pts["cx"], drag_pts["cy"], steps=4)
        page.wait_for_timeout(60)
        page.mouse.down(button="left")
        page.mouse.move(drag_pts["ex"], drag_pts["ey"], steps=10)
        page.wait_for_timeout(120)
        frames["drag_aim_1600"] = snap_pil(page)
        reset_vfx_spy(page)
        page.mouse.up(button="left")
        impact_shot = None
        for _ in range(18):
            page.wait_for_timeout(55)
            has_fx = page.evaluate("() => document.querySelectorAll('.vfx-slash-svg, .vfx-dmg-popup, .vfx-heavy-shockwave, .vfx-speed-line').length")
            if has_fx > 0 and impact_shot is None:
                impact_shot = snap_pil(page)
        wait_combat_settled(page)
        impact_spy = read_vfx_spy(page)
        assert (
            impact_spy.get("seenClasses", {}).get("vfx-dmg-popup", 0) >= 1
            or impact_spy.get("seenClasses", {}).get("vfx-slash-svg", 0) >= 1
        ), f"Impact VFX not observed: {impact_spy}"
        frames["impact_vfx_1600"] = impact_shot or snap_pil(page)

        # Finish remaining fight to test AUTOMATIC transition into Single-Screen Reward (.reward-stage-panel)
        for _ in range(12):
            state = wait_combat_settled(page)
            if state == "reward":
                break
            played = page.evaluate(
                """() => {
                    const c = document.querySelector('.hand-slot > .card.in-hand:not(.unplayable)');
                    return c ? c.getAttribute('data-card-uid') : null;
                }"""
            )
            if played:
                page.locator(f".hand .card[data-card-uid='{played}']").click()
                page.wait_for_timeout(80)
                if page.locator(".banner.target").count() > 0:
                    page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
            elif page.locator("#btn-end-turn").is_enabled():
                page.locator("#btn-end-turn").click()
        assert wait_combat_settled(page) == "reward", "Combat victory did not auto-transition to single-screen reward!"
        page.wait_for_selector(".reward-stage-panel")
        page.wait_for_timeout(160)
        reward_audit = {
            **audit_common_images_and_overflow(page, "reward_1600"),
            **page.evaluate(
                """() => ({
                    hasOverlayModal: !!document.querySelector('.overlay .modal'),
                    autoGoldText: document.querySelector('.auto-gold-chip')?.textContent?.trim() || '',
                    inlineCardCount: document.querySelectorAll('.reward-stage-panel .reward-pick-card').length,
                    notes: [...document.querySelectorAll('.reward-notes .rw-note')].map(n => n.textContent.trim()),
                    hasContinueBtn: !![...document.querySelectorAll('button')].find(b => b.textContent.includes('继续旅程')),
                })"""
            ),
        }
        assert not reward_audit["hasOverlayModal"], "Unexpected modal overlay in single-screen reward"
        assert "已自动收入" in reward_audit["autoGoldText"] and reward_audit["inlineCardCount"] == 3 and reward_audit["hasContinueBtn"], (
            f"Single-screen reward assertions failed: {reward_audit}"
        )
        frames["reward_1600"] = snap_pil(page)

        # Pick 1st inline reward card -> click 继续旅程 -> returns to map
        page.locator(".reward-stage-panel .reward-pick-card").first.click()
        page.wait_for_timeout(100)
        assert "已收入" in (page.locator(".reward-stage-section .tray-row-tag").first.text_content() or "")
        page.locator("button:has-text('继续旅程')").click()
        page.wait_for_selector(".map-wrap .act-law-card")

        # 1.7 Live Enemy Purification (-35% tag + purify probability note on reward!)
        page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const fight = save.nodes.find(n => n.type === 'fight' && n.floor === 1);
                for (const n of save.nodes) n.visited = false;
                save.currentNodeId = null;
                save.act = 1;
                save.rng = 33;
                save.relics = [];
                save.runes = [];
                // Pure 0-dmg skills across all 4 suits so we reliably purify Turn 1 regardless of enemy suit, then finish with tower
                save.deck = [
                    { uid: 901, id: 'sword_02', up: false },
                    { uid: 902, id: 'sword_04', up: false },
                    { uid: 903, id: 'sword_06', up: false },
                    { uid: 904, id: 'cup_01', up: false },
                    { uid: 905, id: 'cup_02', up: false },
                    { uid: 906, id: 'cup_04', up: false },
                    { uid: 907, id: 'wand_02', up: false },
                    { uid: 908, id: 'wand_03', up: false },
                    { uid: 909, id: 'wand_09', up: false },
                    { uid: 910, id: 'coin_01', up: false },
                    { uid: 911, id: 'coin_04', up: false },
                    { uid: 912, id: 'coin_08', up: false },
                    { uid: 913, id: 'legend_tower', up: true },
                    { uid: 914, id: 'legend_chariot', up: true },
                    { uid: 915, id: 'sword_03', up: true },
                ];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return fight ? fight.id : null;
            }""",
            base_map_save,
        )
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-fight")
        page.locator(".map-node.avail.t-fight").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)

        purify_tag_seen = False
        purify_snapshot = None
        for _ in range(18):
            st = page.evaluate(
                """() => {
                    const enList = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]:not(.dead)')].map(en => {
                        const m = en.className.match(/suit-(sword|cup|wand|coin)/);
                        return {
                            uid: en.getAttribute('data-enemy-uid'),
                            suit: m ? m[1] : 'sword',
                            name: en.querySelector('.enemy-name')?.textContent?.trim() || '',
                            seal: en.querySelector('.seal-badge')?.textContent?.trim() || '',
                            isPurified: en.classList.contains('is-purified'),
                            tagText: en.querySelector('.intent-halved-tag')?.textContent?.trim() || '',
                        };
                    });
                    const targetSuit = enList[0]?.suit || 'sword';
                    const playables = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')].map(c => ({
                        uid: c.getAttribute('data-card-uid'),
                        matches: c.classList.contains('suit-' + targetSuit),
                        isAttack: c.classList.contains('type-attack'),
                    }));
                    playables.sort((a, b) => (Number(b.matches) * 5 - Number(b.isAttack) * 10) - (Number(a.matches) * 5 - Number(a.isAttack) * 10));
                    return { enList, targetSuit, nextUid: playables[0]?.uid || null, nextIsAttack: playables[0]?.isAttack || false };
                }"""
            )
            pur = [e for e in st["enList"] if e["isPurified"] and "正位 · 已净化" in e["seal"] and e["tagText"] == "-35%"]
            if pur:
                purify_tag_seen = True
                purify_snapshot = pur
                page.mouse.move(10, 10)
                page.wait_for_timeout(320)
                frames["purified_1600"] = snap_pil(page)
                break
            if st["nextUid"] and not st["nextIsAttack"]:
                page.locator(f".hand .card[data-card-uid='{st['nextUid']}']").click()
                page.wait_for_timeout(60)
                if page.locator(".banner.target").count() > 0:
                    page.locator(f".enemies-arena [data-enemy-uid].suit-{st['targetSuit']}:not(.dead)").first.click()
                wait_combat_settled(page)
            elif page.locator("#btn-end-turn").is_enabled():
                page.locator("#btn-end-turn").click()
                wait_combat_settled(page)
        assert purify_tag_seen, f"Live enemy -35% purification not observed: {purify_snapshot}"

        # Now win the purified battle (or verify purify probability note on reward) by playing cards to kill
        reward_after_purify_notes = []
        for _ in range(18):
            state = wait_combat_settled(page)
            if state == "reward":
                reward_after_purify_notes = page.evaluate(
                    "() => [...document.querySelectorAll('.reward-notes .rw-note')].map(n => n.textContent.trim())"
                )
                break
            uid = page.evaluate(
                """() => {
                    const cards = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')];
                    const dmg = cards.find(c => c.classList.contains('type-attack')) || cards[0];
                    return dmg ? dmg.getAttribute('data-card-uid') : null;
                }"""
            )
            if uid:
                page.locator(f".hand .card[data-card-uid='{uid}']").click()
                page.wait_for_timeout(60)
                if page.locator(".banner.target").count() > 0:
                    page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
            elif page.locator("#btn-end-turn").is_enabled():
                page.locator("#btn-end-turn").click()
        audit["desktop_1600"]["interactivity_and_purify"] = {
            "hotkey1RightClickCancel": True,
            "dragRightClickCancel": True,
            "impactVfx": impact_spy,
            "purifiedTag": purify_snapshot,
            "reward": reward_audit,
            "purifiedRewardNotes": reward_after_purify_notes,
        }
        ctx.close()

        # ==================== 2. COMPACT 1280x720 VERIFICATION ====================
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 720})
        page2 = ctx2.new_page()
        page2.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page2.on("pageerror", lambda e: page_errors.append(str(e)))
        page2.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        page2.goto(BASE_URL, wait_until="networkidle")
        page2.evaluate("() => localStorage.clear()")
        page2.reload(wait_until="networkidle")
        page2.wait_for_selector(".screen-title .title-heading")
        audit["compact_1280"]["title"] = audit_common_images_and_overflow(page2, "title_1280")

        page2.click("button:has-text('开始新的旅程')")
        page2.wait_for_selector(".select-wrap .char-col button")
        audit["compact_1280"]["select_main"] = audit_common_images_and_overflow(page2, "select_main_1280")

        page2.locator(".char-col button").first.click()
        page2.wait_for_selector(".map-wrap .act-law-card")
        page2.wait_for_function(
            "() => [...document.querySelectorAll('img')].every(im => im.complete && im.naturalWidth > 0)",
            timeout=15000,
        )
        page2.wait_for_timeout(150)
        map_1280, _ = audit_map_v5(page2, "map_1280")
        audit["compact_1280"]["map"] = map_1280
        base_1280_save = page2.evaluate("() => localStorage.getItem('tarot_spire_save')")

        # Shop 1280x720 vertical & horizontal overflow check
        page2.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const shop = save.nodes.find(n => n.type === 'shop' && save.nodes.some(p => p.next.includes(n.id)));
                const parent = save.nodes.find(p => p.next.includes(shop.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }""",
            base_1280_save,
        )
        page2.reload(wait_until="networkidle")
        page2.click("button:has-text('继续上次的旅程')")
        page2.wait_for_selector(".map-node.avail.t-shop")
        page2.locator(".map-node.avail.t-shop").first.click()
        page2.wait_for_selector(".shop-panel .shop-shelf")
        page2.wait_for_timeout(140)
        audit["compact_1280"]["shop"] = audit_common_images_and_overflow(page2, "shop_1280")

        # Act 2 companion + 4 relics + 3 runes at 1280x720
        page2.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                save.act = 2;
                save.companions = [{ id: 'claude', resonance: false }];
                save.relics = ['relic_silver_moon', 'relic_wind_feather', 'relic_stone_shield', 'relic_whetstone_edge'];
                save.runes = ['rune_reverse_hourglass', 'rune_star_prism', 'rune_wax_sword'];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }""",
            base_1280_save,
        )
        page2.reload(wait_until="networkidle")
        page2.click("button:has-text('继续上次的旅程')")
        page2.wait_for_selector(".map-node.avail.t-fight")
        page2.locator(".map-node.avail.t-fight").first.click()
        page2.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page2)
        page2.mouse.move(10, 10)
        page2.wait_for_timeout(180)
        c1280 = audit_combat_v5(page2, "combat_1280", expected_scale=0.68, expected_comp_count=1, check_all_7_statuses=False)
        hover_1280, _ = audit_compact_hover(page2, "combat_hover_1280")
        audit["compact_1280"]["combat"] = {**c1280, "compactHover": hover_1280}
        frames["combat_1280"] = snap_pil(page2)

        ctx2.close()
        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"

    # ==================== 3. STITCH 10-PANEL CONTACT SHEET ====================
    tiles: list[tuple[str, Image.Image]] = [
        ("1. 1600×960 星图与路径预览（opacity=0.9 · 3 商店 · 愚者基座 · .preview-path/.preview-node · Boss 徽标）", frames["map_1600"]),
        ("2. 1600×960 左阵新愚者 + 后置虚化星魂 + 全 7 枚状态图标 + 0.76× 手牌", frames["combat_spirits_7st_1600"]),
        ("3. 1600×960 非遮挡紧凑悬停卡（隐藏2×放大大卡 · 零遮挡敌方）+ 实时绿增/红减数值", frames["compact_hover_live_1600"]),
        ("4. 1600×960 拖拽贝塞尔瞄准弧线 + 敌方目标锁定（支持右键瞬时取消）", frames["drag_aim_1600"]),
        ("5. 1600×960 攻击演武顿帧斩击特效（愚者前冲 · 斩击光轨 · 震屏 · 伤害跳字）", frames["impact_vfx_1600"]),
        ("6. 1600×960 敌方净化正位（正位·已净化 · 意图减益标记更新为 -35%）", frames["purified_1600"]),
        ("7. 1600×960 皇后秘境商店（shop_bg 背景 · 深翠丝绒货架 · 半价特惠 · 查看牌组）", frames["shop_1600"]),
        ("8. 1600×960 教皇星坛（移除免费领悟 · 保留以牌易牌与星尘购牌）", frames["altar_1600"]),
        ("9. 1600×960 战后自动跳转单屏结算（行内三选一卡牌 · 净化/星尘一目了然 · 继续旅程）", frames["reward_1600"]),
        ("10. 1280×720 紧凑视口第 2 幕伴星战场（bottom-deck 136px · 0.68× 手牌 · 愚者>=145px · 零溢出）", frames["combat_1280"]),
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
    f_title = load_font(22)
    f_sub = load_font(14)
    f_lbl = load_font(14)

    draw.text(
        (pad, 12),
        "AI 塔罗尖塔 · v5 左侧愚者星魂演武 × 瘦身手牌悬停 × 商店星坛平衡 × 音效交互 实机终验图",
        fill=(242, 213, 144),
        font=f_title,
    )
    draw.text(
        (pad, 43),
        (
            f"1600×960 & 1280×720 零报错/零断图/零溢出 · bottom-deck="
            f"{audit['desktop_1600']['combat_act3_spirits_7statuses']['bottomDeckH']}/{audit['compact_1280']['combat']['bottomDeckH']}px"
            f" · 手牌缩放={audit['desktop_1600']['combat_act3_spirits_7statuses']['scaleMax']}/{audit['compact_1280']['combat']['scaleMax']} · 愚者高={audit['desktop_1600']['combat_act3_spirits_7statuses']['foolHeightPx']}/{audit['compact_1280']['combat']['foolHeightPx']}px"
        ),
        fill=(206, 200, 184),
        font=f_sub,
    )

    for idx, (caption, im) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = title_bar_h + r * (hdr_h + cell_h + pad)
        draw.rectangle([x, y, x + cell_w - 1, y + hdr_h + cell_h - 1], outline=(145, 118, 66), fill=(16, 23, 21))
        draw.text((x + 10, y + 8), caption, fill=(242, 235, 224), font=f_lbl)
        fitted = im.resize((cell_w - 4, cell_h - 4), Image.Resampling.LANCZOS)
        sheet.paste(fitted, (x + 2, y + hdr_h + 2))

    sheet_path = CAPTURES_DIR / SHEET_NAME
    sheet.save(sheet_path)
    shutil.copy2(sheet_path, WORKER_ARTIFACT_DIR / SHEET_NAME)

    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[PASS] v5 Upgrade E2E verification passed across 1600x960 and 1280x720!")
    print(f"[SAVE] {sheet_path} ({sheet.width}x{sheet.height})")
    print(f"[COPY] {WORKER_ARTIFACT_DIR / SHEET_NAME}")
    print(f"[AUDIT] {AUDIT_PATH}")
    return audit


if __name__ == "__main__":
    run_verification()
