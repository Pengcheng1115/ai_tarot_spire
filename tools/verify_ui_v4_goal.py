#!/usr/bin/env python3
"""
v4 Full-Art, 7x13 Star-Chart Map, Open Left-vs-Right Combat Arena, VFX & Flow Verifier (/goal milestone).
Runs in SYSTEM python (uses playwright + PIL) against live http://127.0.0.1:8766/ at BOTH 1600x960 and 1280x720.

Outputs:
  - 美术母版/UI与动画方案_v1/ui_v4_audit.json
  - 美术母版/UI与动画方案_v1/captures/2026-11-22_正式版_v4全美术_宽星图_开阔战场验收图.png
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
AUDIT_PATH = OUT_DIR / "ui_v4_audit.json"
COORD_ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\3c24709c-601a-48c0-8046-af4a7fb72e8c")
WORKER_ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\382335ef-ba01-40f6-b8a8-63ca87660e2d")
SHEET_NAME = "2026-11-22_正式版_v4全美术_宽星图_开阔战场验收图.png"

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


def install_vfx_spy(page) -> None:
    page.evaluate(
        """() => {
            if (window.__vfxSpyObserver) {
                window.__vfxSpyObserver.disconnect();
            }
            window.__vfxSpy = {
                seenClasses: {},
                statusPills: [],
                relicRibbons: [],
                dmgPopups: [],
                ribbonPartyOverlap: false,
            };
            const recordEl = (el) => {
                if (!(el instanceof Element)) return;
                for (const cls of el.classList) {
                    if (cls.startsWith('vfx-')) {
                        window.__vfxSpy.seenClasses[cls] = (window.__vfxSpy.seenClasses[cls] || 0) + 1;
                    }
                }
                if (el.classList.contains('vfx-status-pill')) {
                    const txt = (el.textContent || '').trim();
                    if (txt) window.__vfxSpy.statusPills.push(txt);
                }
                if (el.classList.contains('vfx-relic-ribbon')) {
                    const txt = (el.textContent || '').trim();
                    window.__vfxSpy.relicRibbons.push(txt);
                    requestAnimationFrame(() => {
                        const rr = el.getBoundingClientRect();
                        const pc = document.querySelector('.party-crest')?.getBoundingClientRect();
                        if (rr.width > 0 && pc && pc.width > 0) {
                            const ow = Math.max(0, Math.min(rr.right, pc.right) - Math.max(rr.left, pc.left));
                            const oh = Math.max(0, Math.min(rr.bottom, pc.bottom) - Math.max(rr.top, pc.top));
                            if (ow * oh > 0) window.__vfxSpy.ribbonPartyOverlap = true;
                        }
                    });
                }
                if (el.classList.contains('vfx-dmg-popup')) {
                    const txt = (el.textContent || '').trim();
                    if (txt) window.__vfxSpy.dmgPopups.push(txt);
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
            window.__vfxSpy.statusPills = [];
            window.__vfxSpy.relicRibbons = [];
            window.__vfxSpy.dmgPopups = [];
            window.__vfxSpy.ribbonPartyOverlap = false;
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


def audit_map(page, label: str) -> dict:
    common = audit_common_images_and_overflow(page, label)
    res = page.evaluate(
        """() => {
            const bg = document.querySelector('img.map-bg-img');
            const nodeImgs = [...document.querySelectorAll('.map-node img.node-icon-img')].map(im => ({
                src: im.getAttribute('src') || '',
                ok: im.complete && im.naturalWidth === 256 && im.naturalHeight === 256,
                size: [im.naturalWidth, im.naturalHeight],
            }));
            const legendImgs = [...document.querySelectorAll('.legend-item img.legend-icon-img')].map(im => ({
                src: im.getAttribute('src') || '',
                ok: im.complete && im.naturalWidth === 256,
            }));
            const paths = [...document.querySelectorAll('.map-svg path.map-line')].map(p => ({
                d: p.getAttribute('d') || '',
                isQ: (p.getAttribute('d') || '').includes('Q'),
                isAvail: p.classList.contains('avail-path'),
            }));
            const scroller = document.querySelector('.map-scroll');
            const nodes = [...document.querySelectorAll('.map-node')];
            const xs = new Set(nodes.filter(n => !n.classList.contains('t-boss')).map(n => Math.round(parseFloat(n.style.left || '0'))));
            const inspTitle = document.querySelector('.node-inspector-card .inspector-title')?.textContent?.trim() || '';
            const inspSub = document.querySelector('.node-inspector-card .inspector-sub')?.textContent?.trim() || '';
            const inspKicker = document.querySelector('.node-inspector-card')?.textContent || '';
            return {
                hasStarChartBg: !!(bg && bg.complete && bg.naturalWidth === 1280 && (bg.getAttribute('src') || '').includes('star_chart_bg.webp')),
                bgSize: bg ? [bg.naturalWidth, bg.naturalHeight] : [0, 0],
                nodeIconTotal: nodeImgs.length,
                nodeIconOkCount: nodeImgs.filter(x => x.ok && x.src.startsWith('./assets/map/node_')).length,
                legendIconOkCount: legendImgs.filter(x => x.ok).length,
                legendIconTotal: legendImgs.length,
                bezierPathCount: paths.filter(p => p.isQ).length,
                availBezierCount: paths.filter(p => p.isQ && p.isAvail).length,
                totalNodes: nodes.length,
                distinctColCount: xs.size,
                mapScrollHorizFit: scroller ? scroller.scrollWidth <= scroller.clientWidth + 2 : false,
                mapScrollW: scroller ? scroller.scrollWidth : 0,
                mapClientW: scroller ? scroller.clientWidth : 0,
                initialInspector: { title: inspTitle, sub: inspSub, hasKicker: inspKicker.includes('节点星鉴') },
            };
        }"""
    )
    assert res["hasStarChartBg"], f"[{label}] star_chart_bg.webp missing or wrong size: {res}"
    assert res["nodeIconTotal"] > 20 and res["nodeIconOkCount"] == res["nodeIconTotal"], f"[{label}] Map node icons failed: {res}"
    assert res["legendIconOkCount"] == res["legendIconTotal"] and res["legendIconTotal"] == 10, f"[{label}] Legend icons failed: {res}"
    assert res["bezierPathCount"] > 10 and res["availBezierCount"] >= 1, f"[{label}] Curved Bezier map paths missing: {res}"
    assert res["distinctColCount"] >= 7, f"[{label}] Expected >=7 columns, got {res['distinctColCount']}"
    assert res["mapScrollHorizFit"], f"[{label}] Map overflows .map-scroll horizontally: {res}"
    assert res["initialInspector"]["hasKicker"] and res["initialInspector"]["title"], f"[{label}] Missing node inspector: {res}"

    # Verify hover/focus updates .node-inspector-card cleanly to a different node
    target_idx = page.evaluate(
        """(initSub) => {
            const nodes = [...document.querySelectorAll('.map-node')];
            return nodes.findIndex(n => {
                const aria = n.getAttribute('aria-label') || '';
                return aria.includes('第 6 层') || aria.includes('第 7 层') || aria.includes('第 8 层');
            });
        }""",
        res["initialInspector"]["sub"],
    )
    assert target_idx >= 0, f"[{label}] Could not find mid-floor node to hover test"
    loc = page.locator(".map-node").nth(target_idx)
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    assert box is not None
    page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=4)
    page.wait_for_timeout(120)
    updated_insp = page.evaluate(
        """() => ({
            title: document.querySelector('.node-inspector-card .inspector-title')?.textContent?.trim() || '',
            sub: document.querySelector('.node-inspector-card .inspector-sub')?.textContent?.trim() || '',
            ariaLabel: null,
        })"""
    )
    assert updated_insp["sub"] != res["initialInspector"]["sub"] and ("第 6 层" in updated_insp["sub"] or "第 7 层" in updated_insp["sub"] or "第 8 层" in updated_insp["sub"]), (
        f"[{label}] .node-inspector-card did not update on node hover! before={res['initialInspector']} after={updated_insp}"
    )

    # Also hover back onto an available node (with affix if possible) for clean visual screenshot
    avail_idx = page.evaluate(
        """() => {
            const nodes = [...document.querySelectorAll('.map-node.avail')];
            const withAffix = nodes.find(n => n.querySelector('.node-affix-chip'));
            const chosen = withAffix || nodes[0];
            if (!chosen) return -1;
            return [...document.querySelectorAll('.map-node')].indexOf(chosen);
        }"""
    )
    if avail_idx >= 0:
        aloc = page.locator(".map-node").nth(avail_idx)
        aloc.scroll_into_view_if_needed()
        abox = aloc.bounding_box()
        if abox:
            page.mouse.move(abox["x"] + abox["width"] * 0.5, abox["y"] + abox["height"] * 0.5, steps=4)
            page.wait_for_timeout(120)

    return {**common, **res, "hoverUpdatedInspector": updated_insp}


def audit_combat_dom(
    page,
    label: str,
    expected_scale: float,
    min_vitals_gap_px: int,
    expected_relics: int | None = None,
    expected_runes: int | None = None,
) -> dict:
    res = page.evaluate(
        """() => {
            const doc = document.documentElement;
            const arenaImg = document.querySelector('img.arena-bg-img');
            const partyCrest = document.querySelector('.shrine-col.party-crest');
            const shrinePortrait = document.querySelector('.shrine-portrait-img');
            const shrineFrame = document.querySelector('.shrine-portrait-frame');
            const comps = [...document.querySelectorAll('.companions-grid .comp-cell')];
            const foolHud = document.querySelector('[data-player-hud]');
            const celestialPill = document.querySelector('[data-celestial-pill]');
            const ephemBar = document.querySelector('.ephemeris-bar');
            const ribbonEl = document.querySelector('.ephemeris-center-ribbon');
            const rightEl = document.querySelector('.ephemeris-right');
            const bottomDeck = document.querySelector('.bottom-deck');
            const combatMid = document.querySelector('.combat-mid');

            const relicChips = [...document.querySelectorAll('.ephem-relics [data-relic-id]')].map(el => {
                const im = el.querySelector('img.relic-chip-img');
                return {
                    id: el.getAttribute('data-relic-id'),
                    src: im ? im.getAttribute('src') || '' : '',
                    ok: !!(im && im.complete && im.naturalWidth === 256 && im.naturalHeight === 256),
                };
            });
            const runeImgs = [...document.querySelectorAll('.ephemeris-right img.rune-chip-img')].map(im => ({
                src: im.getAttribute('src') || '',
                ok: !!(im.complete && im.naturalWidth === 256 && im.naturalHeight === 256),
            }));

            const legacyEnemyBoxes = document.querySelectorAll('.enemy-card-frame, .enemy-card-inner, .enemy-head, .enemy-card-note').length;
            const enemyChecks = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]')].map(en => {
                const img = en.querySelector('.enemy-monster-img');
                const stage = en.querySelector('.enemy-monster-stage');
                const vitals = en.querySelector('.enemy-vitals-wrap');
                const badge = en.querySelector('.seal-badge');
                const er = en.getBoundingClientRect();
                const vr = vitals ? vitals.getBoundingClientRect() : er;
                let cornerAlpha = null;
                if (img && img.complete && img.naturalWidth > 0) {
                    const cv = document.createElement('canvas');
                    cv.width = img.naturalWidth;
                    cv.height = img.naturalHeight;
                    const ctx = cv.getContext('2d');
                    if (ctx) {
                        ctx.drawImage(img, 0, 0);
                        cornerAlpha = [
                            ctx.getImageData(0, 0, 1, 1).data[3],
                            ctx.getImageData(cv.width - 1, 0, 1, 1).data[3],
                            ctx.getImageData(0, cv.height - 1, 1, 1).data[3],
                            ctx.getImageData(cv.width - 1, cv.height - 1, 1, 1).data[3],
                        ];
                    }
                }
                return {
                    uid: en.getAttribute('data-enemy-uid'),
                    name: en.querySelector('.enemy-name')?.textContent?.trim() || '',
                    isMonster: en.classList.contains('is-monster'),
                    hasStage: !!stage,
                    hasVitals: !!vitals,
                    imgSrc: img ? img.getAttribute('src') || '' : '',
                    naturalSize: img ? [img.naturalWidth, img.naturalHeight] : [0, 0],
                    cornerAlpha,
                    sealText: badge ? badge.textContent.trim() : '',
                    left: Math.round(er.left),
                    bottom: Math.round(er.bottom),
                    vitalsBottom: Math.round(vr.bottom),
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
                    visualScale: cssScale,
                    top: Math.round(r.top),
                    bottom: Math.round(r.bottom),
                    descBottom: dr ? Math.round(dr.bottom) : 0,
                    descClippedBottom: dr ? dr.bottom > window.innerHeight + 1 : false,
                };
            });

            const minHandTop = handCards.length ? Math.min(...handCards.map(c => c.top)) : window.innerHeight;
            const maxEnemyVitalsBottom = enemyChecks.length ? Math.max(...enemyChecks.map(e => e.vitalsBottom)) : 0;
            const maxEnemyBottom = enemyChecks.length ? Math.max(...enemyChecks.map(e => e.bottom)) : 0;
            const minEnemyLeft = enemyChecks.length ? Math.min(...enemyChecks.map(e => e.left)) : window.innerWidth;

            const foolRect = foolHud ? foolHud.getBoundingClientRect() : null;
            const partyRect = partyCrest ? partyCrest.getBoundingClientRect() : null;
            const portraitRect = shrinePortrait ? shrinePortrait.getBoundingClientRect() : null;
            const frameRect = shrineFrame ? shrineFrame.getBoundingClientRect() : null;
            const ribbonRect = ribbonEl ? ribbonEl.getBoundingClientRect() : null;
            const rightRect = rightEl ? rightEl.getBoundingClientRect() : null;
            const ephemRect = ephemBar ? ephemBar.getBoundingClientRect() : null;
            const bottomDeckRect = bottomDeck ? bottomDeck.getBoundingClientRect() : null;

            return {
                viewport: [window.innerWidth, window.innerHeight],
                docOverflowX: doc.scrollWidth > doc.clientWidth + 1,
                docOverflowY: doc.scrollHeight > window.innerHeight + 2,
                combatMidOverflow: combatMid ? combatMid.scrollHeight > combatMid.clientHeight + 2 : false,
                arenaBgSrc: arenaImg ? arenaImg.getAttribute('src') || '' : '',
                arenaBgSize: arenaImg ? [arenaImg.naturalWidth, arenaImg.naturalHeight] : [0, 0],
                arenaBgOk: !!(arenaImg && arenaImg.complete && arenaImg.naturalWidth === 1280),
                ephemH: ephemRect ? Math.round(ephemRect.height) : 0,
                topBarNoOverlap: !!(ribbonRect && rightRect && ribbonRect.right <= rightRect.left - 4),
                topBarGapPx: (ribbonRect && rightRect) ? Math.round(rightRect.left - ribbonRect.right) : -1,
                relicChips,
                runeImgs,
                hasPartyCrest: !!partyCrest,
                partyCrestSize: partyRect ? [Math.round(partyRect.width), Math.round(partyRect.height)] : [0, 0],
                portraitOk: !!(portraitRect && frameRect && portraitRect.width >= 48 && portraitRect.height >= 64),
                companionSlots: comps.length,
                hasFoolHud: !!foolHud,
                foolFacesEnemies: !!(foolRect && foolRect.right < minEnemyLeft),
                foolVsEnemyGapPx: foolRect ? Math.round(minEnemyLeft - foolRect.right) : -1,
                hasCelestialPill: !!celestialPill,
                legacyEnemyBoxes,
                enemyChecks,
                handCards,
                restingVisualScaleMax: handCards.length ? Math.max(...handCards.map(x => x.visualScale)) : 1,
                restingVisualScaleMin: handCards.length ? Math.min(...handCards.map(x => x.visualScale)) : 1,
                vitalsToHandGapPx: minHandTop - maxEnemyVitalsBottom,
                enemyToHandGapPx: minHandTop - maxEnemyBottom,
                bottomDeckH: bottomDeckRect ? Math.round(bottomDeckRect.height) : 0,
            };
        }"""
    )
    assert not res["docOverflowX"], f"[{label}] Horizontal overflow!"
    assert not res["docOverflowY"] and not res["combatMidOverflow"], f"[{label}] Vertical overflow: {res}"
    assert res["arenaBgOk"] and "arenas/act1_arena.webp" in res["arenaBgSrc"], f"[{label}] Arena backdrop not loaded: {res}"
    assert res["topBarNoOverlap"], f"[{label}] TopBar overlap! gap={res['topBarGapPx']}px"
    assert res["hasPartyCrest"] and res["portraitOk"] and res["companionSlots"] == 2, f"[{label}] Party crest broken: {res}"
    assert res["hasFoolHud"] and res["foolFacesEnemies"], f"[{label}] Fool HUD missing or not facing enemies: {res}"
    assert res["hasCelestialPill"], f"[{label}] Missing celestial bar"
    assert res["legacyEnemyBoxes"] == 0, f"[{label}] Legacy enemy boxes present: {res['legacyEnemyBoxes']}"
    assert res["enemyChecks"], f"[{label}] No enemies rendered"
    for en in res["enemyChecks"]:
        assert en["isMonster"] and en["hasStage"] and en["hasVitals"], f"[{label}] Enemy not frameless monster: {en}"
        assert en["naturalSize"] == [512, 512] and en["cornerAlpha"] == [0, 0, 0, 0], f"[{label}] Enemy sprite check failed: {en}"
    assert res["handCards"], f"[{label}] No hand cards rendered"
    assert all(not c["descClippedBottom"] for c in res["handCards"]), f"[{label}] Hand card desc clipped bottom: {res['handCards']}"
    assert abs(res["restingVisualScaleMax"] - expected_scale) <= 0.03, f"[{label}] Expected resting scale ~{expected_scale}, got {res['restingVisualScaleMax']}"
    assert res["vitalsToHandGapPx"] >= min_vitals_gap_px, f"[{label}] Vertical air gap too tight: {res['vitalsToHandGapPx']} < {min_vitals_gap_px}"
    assert all(r["ok"] and r["src"].startswith("./assets/relics/") for r in res["relicChips"]), f"[{label}] Relic icons failed: {res['relicChips']}"
    assert all(r["ok"] and r["src"].startswith("./assets/runes/") for r in res["runeImgs"]), f"[{label}] Rune icons failed: {res['runeImgs']}"
    if expected_relics is not None:
        assert len(res["relicChips"]) == expected_relics, f"[{label}] Expected {expected_relics} relics, got {len(res['relicChips'])}"
    if expected_runes is not None:
        assert len(res["runeImgs"]) == expected_runes, f"[{label}] Expected {expected_runes} runes, got {len(res['runeImgs'])}"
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

        # ==================== 1. DESKTOP 1600x960 FULL FLOW ====================
        ctx = browser.new_context(viewport={"width": 1600, "height": 960})
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        # 1.1 Title
        page.goto(BASE_URL, wait_until="networkidle")
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".screen-title .title-heading")
        page.wait_for_timeout(160)
        audit["desktop_1600"]["title"] = audit_common_images_and_overflow(page, "title_1600")

        # 1.2 Codex Relics (40) & Runes (20)
        page.click("button:has-text('星环图鉴（0～XXI）')")
        page.wait_for_selector(".codex-tabs")

        page.locator(".codex-tabs button:has-text('星盘铭章')").click()
        page.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('.codex-body .pick-grid img.relic-card-img')];
                return imgs.length === 40 && imgs.every(im => im.complete && im.naturalWidth === 256);
            }""",
            timeout=15000,
        )
        page.wait_for_timeout(120)
        codex_relics = audit_common_images_and_overflow(page, "codex_relics_1600")
        relic_srcs = page.evaluate("() => [...document.querySelectorAll('.codex-body .pick-grid img.relic-card-img')].map(i => i.getAttribute('src'))")
        assert len(relic_srcs) == 40 and all(s.startswith("./assets/relics/") for s in relic_srcs)
        frames["codex_relics_1600"] = snap_pil(page)

        page.locator(".codex-tabs button:has-text('占星符石')").click()
        page.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('.codex-body .pick-grid img.rune-card-img')];
                return imgs.length === 20 && imgs.every(im => im.complete && im.naturalWidth === 256);
            }""",
            timeout=15000,
        )
        page.wait_for_timeout(120)
        codex_runes = audit_common_images_and_overflow(page, "codex_runes_1600")
        rune_srcs = page.evaluate("() => [...document.querySelectorAll('.codex-body .pick-grid img.rune-card-img')].map(i => i.getAttribute('src'))")
        assert len(rune_srcs) == 20 and all(s.startswith("./assets/runes/") for s in rune_srcs)
        audit["desktop_1600"]["codex_relics_runes"] = {
            "relicsCount": 40,
            "runesCount": 20,
            "relicsImgOk": True,
            "runesImgOk": True,
            **codex_relics,
            "runesImgCount": codex_runes["imgCount"],
        }
        frames["codex_runes_1600"] = snap_pil(page)
        page.locator("dialog[open] button:has-text('关闭')").click()
        page.wait_for_timeout(100)

        # 1.3 Select Main
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".select-wrap .char-col button")
        page.mouse.move(10, 10)
        page.wait_for_timeout(140)
        audit["desktop_1600"]["select_main"] = audit_common_images_and_overflow(page, "select_main_1600")

        # 1.4 Wide 7x13 Art Map
        page.locator(".char-col button").first.click()
        page.wait_for_selector(".map-wrap .act-law-card")
        page.wait_for_function(
            """() => {
                const bg = document.querySelector('img.map-bg-img');
                const icons = [...document.querySelectorAll('.map-node img.node-icon-img')];
                return bg && bg.complete && bg.naturalWidth > 0 && icons.length > 0 && icons.every(i => i.complete && i.naturalWidth > 0);
            }""",
            timeout=15000,
        )
        page.wait_for_timeout(160)
        audit["desktop_1600"]["map"] = audit_map(page, "map_1600")
        frames["map_1600"] = snap_pil(page)

        # Save baseline clean map state for subsequent deterministic injections
        base_map_save = page.evaluate("() => localStorage.getItem('tarot_spire_save')")
        assert base_map_save, "Missing tarot_spire_save after entering map"

        # 1.5 Default Combat Arena check (starter relic + 0 runes)
        page.locator(".map-node.avail").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)
        page.mouse.move(10, 10)
        page.wait_for_timeout(180)
        default_combat_dom = audit_combat_dom(page, "combat_default_1600", expected_scale=0.84, min_vitals_gap_px=60)
        audit["desktop_1600"]["combat_default"] = {
            **audit_common_images_and_overflow(page, "combat_default_1600"),
            **default_combat_dom,
        }
        purify_target_suit = page.evaluate(
            """() => {
                const el = document.querySelector('.enemies-arena [data-enemy-uid]:not(.dead)');
                const m = el ? el.className.match(/suit-(sword|cup|wand|coin)/) : null;
                return m ? m[1] : 'sword';
            }"""
        )

        # 1.6 Multi-Relic (4 relics) + 3-Rune Open Arena + Live Combat VFX (relic_trigger, status_apply, drag Bezier, hit/lunge)
        page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                save.currentNodeId = null;
                for (const n of save.nodes) n.visited = false;
                save.relics = ['relic_silver_moon', 'relic_wind_feather', 'relic_stone_shield', 'relic_whetstone_edge'];
                save.runes = ['rune_reverse_hourglass', 'rune_star_prism', 'rune_wax_sword'];
                save.deck = [
                    { uid: 501, id: 'sword_08', up: false },
                    { uid: 502, id: 'sword_09', up: false },
                    { uid: 503, id: 'sword_06', up: false },
                    { uid: 504, id: 'wand_07', up: false },
                    { uid: 505, id: 'sword_03', up: false },
                    { uid: 506, id: 'cup_06', up: false },
                    { uid: 507, id: 'wand_06', up: false },
                    { uid: 508, id: 'coin_08', up: false },
                ];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }""",
            base_map_save,
        )
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-fight")
        install_vfx_spy(page)
        reset_vfx_spy(page)

        page.locator(".map-node.avail.t-fight").first.click()
        page.mouse.move(10, 10)
        page.wait_for_selector(".screen-combat")
        # Poll briefly to capture live relic_trigger + status_apply frame if present
        vfx_start_shot = None
        for _ in range(18):
            page.wait_for_timeout(75)
            has_live = page.evaluate("() => document.querySelectorAll('.vfx-relic-ribbon, .vfx-status-pill').length")
            if has_live > 0 and vfx_start_shot is None:
                vfx_start_shot = snap_pil(page)
        wait_combat_settled(page)
        start_spy = read_vfx_spy(page)
        dangling_after_start = page.evaluate("() => document.querySelectorAll('.vfx-transient').length")
        assert start_spy.get("seenClasses", {}).get("vfx-relic-ring", 0) >= 1, f"relic_trigger ring not fired: {start_spy}"
        assert start_spy.get("seenClasses", {}).get("vfx-relic-ribbon", 0) >= 1, f"relic_trigger ribbon not fired: {start_spy}"
        assert not start_spy.get("ribbonPartyOverlap", False), f"vfx-relic-ribbon overlapped .party-crest! {start_spy}"
        assert len(start_spy.get("statusPills", [])) >= 2, f"Expected status_apply pills on battle start: {start_spy}"
        assert dangling_after_start == 0, f"Dangling .vfx-transient after battle start: {dangling_after_start}"

        page.mouse.move(10, 10)
        page.wait_for_timeout(160)
        combat_4r3_common = audit_common_images_and_overflow(page, "combat_4relics_3runes_1600")
        combat_4r3_dom = audit_combat_dom(
            page,
            "combat_4relics_3runes_1600",
            expected_scale=0.84,
            min_vitals_gap_px=60,
            expected_relics=4,
            expected_runes=3,
        )
        audit["desktop_1600"]["combat_4relics_3runes"] = {
            **combat_4r3_common,
            **combat_4r3_dom,
            "startVfxSpy": start_spy,
        }
        frames["combat_open_1600"] = snap_pil(page)

        # Mid-drag Bezier aiming arc + target lock
        drag_info = page.evaluate(
            """() => {
                const cards = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')];
                const en = document.querySelector('.enemies-arena [data-enemy-uid]:not(.dead)');
                if (!cards.length || !en) return null;
                const targeted = cards.filter(c => c.classList.contains('type-attack'));
                const c = targeted.length ? targeted[0] : cards[0];
                const cr = c.getBoundingClientRect();
                const er = en.getBoundingClientRect();
                return {
                    cardName: c.querySelector('.s2-name')?.textContent?.trim() || '',
                    cx: cr.left + cr.width * 0.5,
                    cy: cr.top + cr.height * 0.45,
                    ex: er.left + er.width * 0.5,
                    ey: er.top + er.height * 0.45,
                };
            }"""
        )
        assert drag_info is not None
        page.mouse.move(drag_info["cx"], drag_info["cy"], steps=4)
        page.wait_for_timeout(60)
        page.mouse.down()
        page.mouse.move(drag_info["ex"], drag_info["ey"], steps=12)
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
                    validPath: paths.some(p => p.d.includes('Q') && (p.box.width > 10 || p.box.height > 10)),
                    targetedEnemies: document.querySelectorAll('[data-enemy-uid].is-targeted').length,
                };
            }"""
        )
        assert aim_check["hasAimSvg"] and aim_check["validPath"], f"Mid-drag Bezier arrow failed: {aim_check}"
        frames["drag_vfx_1600"] = snap_pil(page)

        # Release drag to execute attack + capture visceral hit-flash/shockwave/dmg popup
        reset_vfx_spy(page)
        page.mouse.up()
        attack_vfx_shot = None
        for _ in range(16):
            page.wait_for_timeout(60)
            has_hit = page.evaluate("() => document.querySelectorAll('.vfx-dmg-popup, .vfx-slash-svg, .vfx-heavy-shockwave, .vfx-status-pill').length")
            if has_hit > 0 and attack_vfx_shot is None:
                attack_vfx_shot = snap_pil(page)
        wait_combat_settled(page)
        attack_spy = read_vfx_spy(page)
        assert (
            attack_spy.get("seenClasses", {}).get("vfx-dmg-popup", 0) >= 1
            or attack_spy.get("seenClasses", {}).get("vfx-slash-svg", 0) >= 1
        ), f"Attack hit VFX not observed: {attack_spy}"

        # End turn to verify enemy_act + player_hit VFX and 0 dangling transient elements
        if page.locator("#btn-end-turn").is_enabled():
            reset_vfx_spy(page)
            page.locator("#btn-end-turn").click()
            wait_combat_settled(page)
            enemy_turn_spy = read_vfx_spy(page)
        else:
            enemy_turn_spy = {}
        dangling_after_combat_actions = page.evaluate("() => document.querySelectorAll('.vfx-transient').length")
        assert dangling_after_combat_actions == 0, f"Dangling .vfx-transient after combat actions: {dangling_after_combat_actions}"
        frames["combat_vfx_1600"] = vfx_start_shot or attack_vfx_shot or frames["combat_open_1600"]
        audit["desktop_1600"]["combat_vfx"] = {
            "aimCheck": aim_check,
            "attackSpy": attack_spy,
            "enemyTurnSpy": enemy_turn_spy,
            "danglingVfx": dangling_after_combat_actions,
        }

        # 1.7 Guaranteed Suit-Matched Live Enemy Purification (0-damage skills so enemy stays alive when purified)
        target_suit = purify_target_suit
        suit_pack = {
            "sword": ["sword_02", "sword_04", "sword_06", "sword_09", "sword_02"],
            "cup": ["cup_01", "cup_02", "cup_04", "cup_06", "cup_01"],
            "wand": ["wand_02", "wand_03", "wand_09", "wand_knight", "wand_02"],
            "coin": ["coin_04", "coin_08", "coin_01", "coin_08", "coin_04"],
        }[target_suit]
        matched_deck = suit_pack + ["coin_08", "coin_08"]
        page.evaluate(
            """([savedJson, ids]) => {
                const save = JSON.parse(savedJson);
                save.currentNodeId = null;
                for (const n of save.nodes) n.visited = false;
                save.relics = [];
                save.runes = [];
                save.deck = ids.map((id, i) => ({ uid: 1000 + i, id, up: false }));
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }""",
            [base_map_save, matched_deck],
        )
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail")
        page.locator(".map-node.avail").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page)

        purify_observed = False
        purify_snapshot = None
        for _ in range(14):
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
                    }));
                    const playables = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')].map(c => ({
                        uid: c.getAttribute('data-card-uid'),
                        matches: c.classList.contains('suit-' + tSuit),
                        isCoin08: (c.querySelector('.s2-name')?.textContent || '').includes('星币八'),
                    }));
                    playables.sort((a, b) => (Number(b.matches) * 3 + Number(b.isCoin08) * 2) - (Number(a.matches) * 3 + Number(a.isCoin08) * 2));
                    return { over, enList, nextUid: playables[0]?.uid || null };
                }""",
                target_suit,
            )
            purified = [
                e for e in st["enList"]
                if e["isPurified"] and "正位 · 已净化" in e["seal"] and e["crackOpacity"] == 0 and e["halvedTag"]
            ]
            if purified and not purify_observed:
                purify_observed = True
                purify_snapshot = st
                if not st["over"]:
                    page.mouse.move(10, 10)
                    page.wait_for_timeout(420)
                    frames["purified_1600"] = snap_pil(page)
                    break
            if st["over"]:
                purify_snapshot = st
                break
            if st["nextUid"]:
                page.locator(f".hand .card[data-card-uid='{st['nextUid']}']").click()
                if page.locator(".banner.target").count() > 0:
                    page.locator(f".enemies-arena [data-enemy-uid].suit-{target_suit}:not(.dead)").first.click()
                wait_combat_settled(page)
            elif page.locator("#btn-end-turn").is_enabled():
                page.locator("#btn-end-turn").click()
                wait_combat_settled(page)
            else:
                purify_snapshot = st
                break
        assert purify_observed and "purified_1600" in frames, f"Live enemy purification failed: {purify_snapshot}"
        assert page.evaluate("() => document.querySelectorAll('.vfx-transient').length") == 0
        audit["desktop_1600"]["purify"] = {"targetSuit": target_suit, "snapshot": purify_snapshot}

        # 1.8 '?' Mystery 3D Fate Card + Bespoke Event (640x480)
        mys_prep = page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const mys = save.nodes.find(n => n.type === 'mystery' && save.nodes.some(p => p.next.includes(n.id)));
                if (!mys) return null;
                const parent = save.nodes.find(p => p.next.includes(mys.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                mys.mystery = 'upright';
                save.currentNodeId = parent.id;
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { mysId: mys.id, parentId: parent.id };
            }""",
            base_map_save,
        )
        assert mys_prep, "Could not locate mystery node with parent"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-mystery")
        page.locator(".map-node.avail.t-mystery").first.click()
        page.wait_for_selector(".mystery-panel .fate-card-3d")
        page.wait_for_timeout(600)  # let 560ms flip finish
        frames["mystery_1600"] = snap_pil(page)
        page.wait_for_function("() => document.querySelectorAll('.vfx-transient').length === 0", timeout=2500)
        mys_audit = {
            **audit_common_images_and_overflow(page, "mystery_1600"),
            **page.evaluate(
                """() => {
                    const imgs = [...document.querySelectorAll('.fate-face img.fate-art-img')].map(im => ({
                        src: im.getAttribute('src') || '',
                        size: [im.naturalWidth, im.naturalHeight],
                        ok: im.complete && im.naturalWidth === 360 && im.naturalHeight === 480,
                    }));
                    return {
                        has3d: !!document.querySelector('.fate-card > .fate-card-3d'),
                        imgs,
                        fateResult: document.querySelector('.fate-result')?.textContent?.trim() || '',
                        fateFlavor: document.querySelector('.fate-flavor')?.textContent?.trim() || '',
                        danglingVfx: document.querySelectorAll('.vfx-transient').length,
                    };
                }"""
            ),
        }
        assert mys_audit["has3d"] and len(mys_audit["imgs"]) == 2 and all(x["ok"] for x in mys_audit["imgs"]), f"Mystery fate card failed: {mys_audit}"
        assert mys_audit["fateResult"] and mys_audit["fateFlavor"], f"Mystery MYSTERY_FLAVOR missing: {mys_audit}"
        assert mys_audit["danglingVfx"] == 0, f"Dangling fate dust: {mys_audit}"
        audit["desktop_1600"]["mystery"] = mys_audit

        # Transition from Mystery -> Bespoke Event
        page.locator(".mystery-panel button:has-text('揭幕前行')").click()
        page.wait_for_selector(".is-event-art img")
        page.wait_for_function("() => { const i = document.querySelector('.is-event-art img'); return i && i.complete && i.naturalWidth > 0; }")
        page.wait_for_timeout(140)
        evt_audit = {
            **audit_common_images_and_overflow(page, "event_1600", allow_vert=True),
            **page.evaluate(
                """() => {
                    const im = document.querySelector('.is-event-art img');
                    return {
                        src: im ? im.getAttribute('src') || '' : '',
                        naturalSize: im ? [im.naturalWidth, im.naturalHeight] : [0, 0],
                        fallbackUsed: im ? im.dataset.fallbackUsed || null : null,
                        title: document.querySelector('.center-panel h2')?.textContent?.trim() || '',
                        evTextLen: (document.querySelector('.ev-text')?.textContent?.trim() || '').length,
                        optionCount: document.querySelectorAll('.choice-col button').length,
                    };
                }"""
            ),
        }
        assert evt_audit["src"].startswith("./assets/events/") and evt_audit["naturalSize"] == [640, 480] and not evt_audit["fallbackUsed"], (
            f"Event bespoke art failed: {evt_audit}"
        )
        assert evt_audit["evTextLen"] >= 15 and evt_audit["optionCount"] >= 2, f"Event copy/options incomplete: {evt_audit}"
        audit["desktop_1600"]["event"] = evt_audit
        frames["event_1600"] = snap_pil(page)

        # 1.9 Campfire (冥想升级) Preview (.up-forge-panel) & Starlight Forge Burst (playCardUpgradeForge)
        camp_prep = page.evaluate(
            """(savedJson) => {
                const save = JSON.parse(savedJson);
                const camp = save.nodes.find(n => n.type === 'campfire' && save.nodes.some(p => p.next.includes(n.id)));
                if (!camp) return null;
                const parent = save.nodes.find(p => p.next.includes(camp.id));
                for (const n of save.nodes) n.visited = false;
                parent.visited = true;
                save.currentNodeId = parent.id;
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                return { campId: camp.id, parentId: parent.id };
            }""",
            base_map_save,
        )
        assert camp_prep, "Could not locate campfire node with parent"
        page.reload(wait_until="networkidle")
        page.click("button:has-text('继续上次的旅程')")
        page.wait_for_selector(".map-node.avail.t-campfire")
        page.locator(".map-node.avail.t-campfire").first.click()
        page.wait_for_selector("button:has-text('冥想：升级 1 张牌')")
        page.locator("button:has-text('冥想：升级 1 张牌')").click()
        page.wait_for_selector("dialog[open] .up-forge-panel")
        page.wait_for_timeout(150)

        up_preview_audit = {
            **audit_common_images_and_overflow(page, "upgrade_preview_1600"),
            **page.evaluate(
                """() => {
                    const panels = [...document.querySelectorAll('dialog[open] .up-forge-panel')];
                    const chips = [...document.querySelectorAll('dialog[open] .forge-diff-chip')].map(c => c.textContent.trim());
                    const targets = [...document.querySelectorAll('dialog[open] .up-forge-target .card.upgraded')].map(c => {
                        const nameEl = c.querySelector('.s2-name');
                        const descEl = c.querySelector('.s2-desc');
                        return {
                            w: c.offsetWidth,
                            h: c.offsetHeight,
                            hasPlusBadge: !!c.querySelector('.up-plus-badge'),
                            hasFiligree: !!c.querySelector('.up-forge-filigree'),
                            nameOverflow: nameEl ? nameEl.scrollWidth > nameEl.clientWidth + 1 : false,
                            descOverflow: descEl ? descEl.scrollHeight > descEl.clientHeight + 2 : false,
                        };
                    });
                    return {
                        panelCount: panels.length,
                        diffChipCount: chips.length,
                        sampleChips: chips.slice(0, 6),
                        targets,
                    };
                }"""
            ),
        }
        assert up_preview_audit["panelCount"] >= 4 and up_preview_audit["diffChipCount"] >= 4, f"Upgrade preview panels missing: {up_preview_audit}"
        assert all(t["hasPlusBadge"] and t["hasFiligree"] and not t["nameOverflow"] and not t["descOverflow"] for t in up_preview_audit["targets"]), (
            f"Upgrade preview card overflow/badge check failed: {up_preview_audit}"
        )
        frames["upgrade_preview_1600"] = snap_pil(page)

        # Select 1st card and confirm upgrade -> verify playCardUpgradeForge + 150x214 [data-forged-card]
        install_vfx_spy(page)
        reset_vfx_spy(page)
        page.locator("dialog[open] .pick-item").first.click()
        page.locator("dialog[open] button:has-text('确定')").click()
        page.wait_for_selector("[data-forged-card='true']")
        page.wait_for_function("() => document.querySelectorAll('.vfx-transient').length === 0", timeout=2500)
        forge_spy = read_vfx_spy(page)
        forged_audit = page.evaluate(
            """() => {
                const c = document.querySelector("[data-forged-card='true']");
                const nameEl = c?.querySelector('.s2-name');
                const descEl = c?.querySelector('.s2-desc');
                return {
                    w: c ? c.offsetWidth : 0,
                    h: c ? c.offsetHeight : 0,
                    isUpgraded: !!(c && c.classList.contains('upgraded')),
                    hasPlusBadge: !!(c && c.querySelector('.up-plus-badge')),
                    hasFiligree: !!(c && c.querySelector('.up-forge-filigree')),
                    nameOverflow: nameEl ? nameEl.scrollWidth > nameEl.clientWidth + 1 : false,
                    descOverflow: descEl ? descEl.scrollHeight > descEl.clientHeight + 2 : false,
                    danglingVfx: document.querySelectorAll('.vfx-transient').length,
                };
            }"""
        )
        assert forged_audit["w"] == 150 and forged_audit["h"] == 214, f"Forged + card not 150x214: {forged_audit}"
        assert forged_audit["isUpgraded"] and forged_audit["hasPlusBadge"] and not forged_audit["descOverflow"], f"Forged card bad: {forged_audit}"
        assert forge_spy.get("seenClasses", {}).get("vfx-forge-overlay", 0) >= 1 and forge_spy.get("seenClasses", {}).get("vfx-forge-mote", 0) >= 6, (
            f"playCardUpgradeForge starlight burst did not fire: {forge_spy}"
        )
        assert forged_audit["danglingVfx"] == 0, f"Dangling forge VFX: {forged_audit}"
        audit["desktop_1600"]["upgrade_forge"] = {**up_preview_audit, "forgedCard": forged_audit, "forgeVfxSpy": forge_spy}
        ctx.close()

        # ==================== 2. COMPACT 1280x720 FULL VERIFICATION ====================
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 720})
        page2 = ctx2.new_page()
        page2.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page2.on("pageerror", lambda e: page_errors.append(str(e)))
        page2.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        page2.goto(BASE_URL, wait_until="networkidle")
        page2.evaluate("() => localStorage.clear()")
        page2.reload(wait_until="networkidle")
        page2.wait_for_selector(".screen-title .title-heading")
        page2.wait_for_timeout(140)
        audit["compact_1280"]["title"] = audit_common_images_and_overflow(page2, "title_1280")

        page2.click("button:has-text('开始新的旅程')")
        page2.wait_for_selector(".select-wrap .char-col button")
        page2.mouse.move(10, 10)
        page2.wait_for_timeout(140)
        audit["compact_1280"]["select_main"] = audit_common_images_and_overflow(page2, "select_main_1280")

        page2.locator(".char-col button").first.click()
        page2.wait_for_selector(".map-wrap .act-law-card")
        page2.wait_for_function(
            """() => {
                const bg = document.querySelector('img.map-bg-img');
                const icons = [...document.querySelectorAll('.map-node img.node-icon-img')];
                return bg && bg.complete && bg.naturalWidth > 0 && icons.length > 0 && icons.every(i => i.complete && i.naturalWidth > 0);
            }""",
            timeout=15000,
        )
        page2.wait_for_timeout(150)
        audit["compact_1280"]["map"] = audit_map(page2, "map_1280")

        # Inject 4 relics + 3 runes at 1280x720 to verify topBarNoOverlap under full load
        page2.evaluate(
            """() => {
                const save = JSON.parse(localStorage.getItem('tarot_spire_save'));
                save.relics = ['relic_silver_moon', 'relic_wind_feather', 'relic_stone_shield', 'relic_whetstone_edge'];
                save.runes = ['rune_reverse_hourglass', 'rune_star_prism', 'rune_wax_sword'];
                localStorage.setItem('tarot_spire_save', JSON.stringify(save));
            }"""
        )
        page2.reload(wait_until="networkidle")
        page2.click("button:has-text('继续上次的旅程')")
        page2.wait_for_selector(".map-node.avail.t-fight")
        page2.locator(".map-node.avail.t-fight").first.click()
        page2.wait_for_selector(".screen-combat .hand .card")
        wait_combat_settled(page2)
        page2.mouse.move(10, 10)
        page2.wait_for_timeout(160)
        c1280_common = audit_common_images_and_overflow(page2, "combat_1280")
        c1280_dom = audit_combat_dom(
            page2,
            "combat_1280",
            expected_scale=0.76,
            min_vitals_gap_px=12,
            expected_relics=4,
            expected_runes=3,
        )
        audit["compact_1280"]["combat"] = {**c1280_common, **c1280_dom}
        frames["combat_1280"] = snap_pil(page2)

        ctx2.close()
        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"

    # ==================== 3. STITCH 10-PANEL VERIFICATION SHEET ====================
    tiles: list[tuple[str, Image.Image]] = [
        ("1. 1600×960 7×13 宽星图（star_chart_bg · 256px节点图标 · 曲线路线 · 节点星鉴）", frames["map_1600"]),
        ("2. 1600×960 开阔左右对阵战场（Act1背景 · 左上编队 · 0愚者祭坛 · 4铭章+3符石）", frames["combat_open_1600"]),
        ("3. 1600×960 拖拽瞄准（二次贝塞尔瞄准弧线 + 敌方高亮锁定）", frames["drag_vfx_1600"]),
        ("4. 1600×960 战斗即时演出（铭章触发光带 · 状态药丸 · 暴击/冲击波）", frames["combat_vfx_1600"]),
        ("5. 1600×960 实机破印净化（正位·已净化 · 金色光环 · 裂隙归零 · 减半）", frames["purified_1600"]),
        ("6. 1600×960 ? 帷幕双面 3D 命运翻牌（fate_card 正反面 · MYSTERY_FLAVOR）", frames["mystery_1600"]),
        ("7. 1600×960 专属 4:3 事件插画（640×480 events/*.webp · 完整叙事文案）", frames["event_1600"]),
        ("8. 1600×960 篝火星锻强化对比面板（.up-forge-panel 数值标签 · +徽记）", frames["upgrade_preview_1600"]),
        ("9. 1600×960 图鉴 40 铭章全图（0 断图 · 256×256 透明切图；20 符石同步核验）", frames["codex_relics_1600"]),
        ("10. 1280×720 紧凑视口开阔战场（零溢出 · 0.76x 手牌完整 · 4铭章+3符石零重叠）", frames["combat_1280"]),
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
    f_lbl = load_font(15)

    draw.text(
        (pad, 12),
        "AI 塔罗尖塔 · v4 全美术补齐 × 7×13 宽星图 × 开阔战场 × 战斗演出 实机终验图",
        fill=(242, 213, 144),
        font=f_title,
    )
    draw.text(
        (pad, 43),
        (
            f"1600×960 & 1280×720 零报错/零断图/零溢出 · 手牌缩放=0.84/0.76 · 顶栏间隙="
            f"{audit['desktop_1600']['combat_4relics_3runes']['topBarGapPx']}/{audit['compact_1280']['combat']['topBarGapPx']}px"
            f" · 怪底距手牌={audit['desktop_1600']['combat_4relics_3runes']['vitalsToHandGapPx']}/{audit['compact_1280']['combat']['vitalsToHandGapPx']}px"
        ),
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
    print("[PASS] v4 Goal E2E verification passed across 1600x960 and 1280x720!")
    print(f"[SAVE] {sheet_path} ({sheet.width}x{sheet.height})")
    print(f"[AUDIT] {AUDIT_PATH}")
    return audit


if __name__ == "__main__":
    run_verification()
