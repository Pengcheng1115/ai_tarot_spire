#!/usr/bin/env python3
"""
Composition & Loading Benchmark Capture Tool (Before / After).
Captures screenshots and geometric DOM metrics across 1920x1080, 1600x900, and 1280x720,
plus throttled cold-cache loading first-frame & ready-time measurements.

Usage:
  python -u tools/capture_composition_baseline.py --phase before
  python -u tools/capture_composition_baseline.py --phase after
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import Page, sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_BASE = ROOT / "美术审查" / "构图修正_20261123"
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

VIEWPORTS: list[tuple[str, int, int]] = [
    ("1920x1080", 1920, 1080),
    ("1600x900", 1600, 900),
    ("1280x720", 1280, 720),
]

SCREENS: list[tuple[str, str, str]] = [
    ("combat_1enemy", "?dev=1&screen=combat_normal", ".screen-combat .hand .card"),
    (
        "combat_2enemy",
        "?prod_preview=deepseek_c09,deepseek_c08,deepseek_c01,basic_cup_guard,basic_sword_strike&enc=enc_act1_sorrow",
        ".screen-combat .hand .card",
    ),
    (
        "combat_3enemy",
        "?prod_preview=deepseek_c09,deepseek_c08,deepseek_c01,basic_cup_guard,basic_sword_strike&enc=enc_act1_trio",
        ".screen-combat .hand .card",
    ),
    ("combat_elite", "?dev=1&screen=combat_elite", ".screen-combat .hand .card"),
    ("combat_boss", "?dev=1&screen=combat_boss", ".screen-combat .hand .card"),
    ("companion", "?dev=1&screen=companion", ".screen-companion .char-row"),
    ("campfire", "?dev=1&screen=campfire", ".screen-campfire .center-panel"),
    ("sun", "?dev=1&screen=sun", ".screen-sun .center-panel"),
    ("temperance", "?dev=1&screen=temperance", ".screen-temperance .center-panel"),
    ("judgment", "?dev=1&screen=judgment", ".screen-judgment .center-panel"),
    ("hanged", "?dev=1&screen=hanged", ".screen-hanged .center-panel"),
    ("altar", "?dev=1&screen=altar", ".screen-altar .center-panel"),
    ("reward", "?dev=1&screen=reward", ".screen-reward .reward-stage-panel"),
    ("map", "?dev=1&screen=map", ".screen-map .map-node"),
]


def wait_images_ready(page: Page, timeout: int = 20000) -> None:
    page.wait_for_function(
        """() => {
            const imgs = [...document.querySelectorAll('img')].filter(im => {
                const st = getComputedStyle(im);
                return st.display !== 'none' && st.visibility !== 'hidden';
            });
            return imgs.every(im => im.complete && im.naturalWidth > 0) && document.querySelectorAll('img.img-fade-pending').length === 0;
        }""",
        timeout=timeout,
    )
    page.evaluate(
        "() => Promise.all([...document.querySelectorAll('img')].map(im => im.decode ? im.decode().catch(() => {}) : Promise.resolve()))"
    )
    page.wait_for_timeout(320)


METRICS_JS = """() => {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const isVis = (el) => {
        if (!el || !el.isConnected) return false;
        const st = getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
        const r = el.getBoundingClientRect();
        return r.width > 0.5 && r.height > 0.5;
    };
    const rObj = (el) => {
        const r = el.getBoundingClientRect();
        return {
            left: Math.round(r.left), top: Math.round(r.top),
            right: Math.round(r.right), bottom: Math.round(r.bottom),
            w: Math.round(r.width), h: Math.round(r.height),
            hPct: Math.round((r.height / vh) * 1000) / 10,
        };
    };
    const overlapArea = (a, b) => {
        const ox = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
        const oy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
        return Math.round(ox * oy);
    };

    const brokenImgs = [...document.querySelectorAll('img')]
        .filter(im => isVis(im) && (!im.complete || im.naturalWidth === 0))
        .map(im => im.getAttribute('src') || '');

    const foolImg = document.querySelector('.fool-actor-img');
    const enemyImgs = [...document.querySelectorAll('.enemy-monster-img')].filter(isVis);
    const companionArts = [...document.querySelectorAll('.companion-breakout-art, .screen-companion .char-art-img')].filter(isVis);
    const rewardCards = [...document.querySelectorAll('.reward-stage-panel .reward-pick-card .card')].filter(isVis);
    const mapNodes = [...document.querySelectorAll('.map-node')].filter(isVis);

    const overlaps = [];
    const checkPair = (name, selA, selB, minArea = 25) => {
        const aEls = [...document.querySelectorAll(selA)].filter(isVis);
        const bEls = [...document.querySelectorAll(selB)].filter(isVis);
        for (const a of aEls) {
            const ra = a.getBoundingClientRect();
            for (const b of bEls) {
                if (a === b || a.contains(b) || b.contains(a)) continue;
                const rb = b.getBoundingClientRect();
                const area = overlapArea(ra, rb);
                if (area >= minArea) overlaps.push({ pair: name, area });
            }
        }
    };
    checkPair('shrine_vs_player', '.shrine-col', '.arena-player-zone');
    checkPair('player_vs_enemies', '.arena-player-zone', '.enemies-arena');
    checkPair('fool_vs_hand', '.player-actor-fool', '.hand-slot > .card.in-hand');
    checkPair('enemies_vs_hand', '.enemy-monster-stage', '.hand-slot > .card.in-hand');
    checkPair('enemies_vs_bottom_deck', '.enemy-vitals-wrap', '.bottom-deck');
    checkPair('enemy_entities_overlap', '.enemy-entity', '.enemy-entity');
    checkPair('companion_cols_overlap', '.companion-hero-col', '.companion-hero-col');

    return {
        vw, vh,
        docScrollW: document.documentElement.scrollWidth,
        docScrollH: document.documentElement.scrollHeight,
        horizOverflow: document.documentElement.scrollWidth > vw + 2,
        vertOverflow: document.documentElement.scrollHeight > vh + 2,
        brokenImgs,
        overlaps,
        foolRect: foolImg && isVis(foolImg) ? rObj(foolImg) : null,
        enemyRects: enemyImgs.map(rObj),
        companionArtRects: companionArts.map(rObj),
        rewardCardRects: rewardCards.map(rObj),
        mapNodeCount: mapNodes.length,
    };
}"""


def capture_loading_benchmark(phase_dir: Path) -> dict[str, Any]:
    """Simulate realistic slower network (1.8 Mbps, 100ms RTT) on cold browser contexts."""
    metrics: dict[str, Any] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)

        # 1. Cold start -> Title -> Select Main -> Map (wait 3s for preload in After) -> Fight first-frame
        ctx1 = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page1 = ctx1.new_page()
        cdp1 = ctx1.new_cdp_session(page1)
        cdp1.send("Network.enable")
        cdp1.send(
            "Network.emulateNetworkConditions",
            {"offline": False, "latency": 100, "downloadThroughput": 225 * 1024, "uploadThroughput": 125 * 1024},
        )
        page1.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
        page1.wait_for_selector("button:has-text('开始新的旅程')", timeout=20000)
        page1.wait_for_timeout(1200)
        page1.click("button:has-text('开始新的旅程')")
        page1.wait_for_selector(".select-main-confirm", timeout=20000)
        page1.wait_for_timeout(800)
        page1.click(".select-main-confirm")
        page1.wait_for_selector(".screen-map .map-node.avail", timeout=20000)
        # Allow player ~2.6s on map looking at routes (where preloading runs in After)
        page1.wait_for_timeout(2600)

        t_click = time.perf_counter()
        page1.locator(".screen-map .map-node.avail").first.click()
        page1.wait_for_selector(".screen-combat", timeout=15000)
        page1.wait_for_timeout(120)
        t_firstframe = (time.perf_counter() - t_click) * 1000
        ff_stats = page1.evaluate(
            """() => {
                const imgs = [...document.querySelectorAll('img')];
                const pending = imgs.filter(im => !im.complete || im.naturalWidth === 0).map(im => im.getAttribute('src'));
                return { totalImgs: imgs.length, pendingCount: pending.length, pending };
            }"""
        )
        page1.screenshot(path=str(phase_dir / "loading_combat_firstframe.png"), full_page=False)

        page1.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('img')];
                return imgs.length > 0 && imgs.every(im => im.complete && im.naturalWidth > 0);
            }""",
            timeout=30000,
        )
        t_combat_ready = (time.perf_counter() - t_click) * 1000
        metrics["combat_flow"] = {
            "firstframe_ms": round(t_firstframe, 1),
            "firstframe_total_imgs": ff_stats["totalImgs"],
            "firstframe_unloaded_count": ff_stats["pendingCount"],
            "firstframe_unloaded_srcs": ff_stats["pending"],
            "all_ready_ms": round(t_combat_ready, 1),
        }
        ctx1.close()

        # 2. Companion screen: cold context vs map-warmed (navigate title -> map -> jump companion or direct ?dev=1&screen=companion)
        ctx2 = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page2 = ctx2.new_page()
        cdp2 = ctx2.new_cdp_session(page2)
        cdp2.send("Network.enable")
        cdp2.send(
            "Network.emulateNetworkConditions",
            {"offline": False, "latency": 100, "downloadThroughput": 225 * 1024, "uploadThroughput": 125 * 1024},
        )
        # First warm via map if preload exists in app (simulate normal run where player reaches companion from map/boss)
        page2.goto(f"{BASE_URL}?dev=1&screen=map", wait_until="load", timeout=30000)
        page2.wait_for_timeout(2400)
        t_comp = time.perf_counter()
        page2.goto(f"{BASE_URL}?dev=1&screen=companion", wait_until="domcontentloaded", timeout=30000)
        page2.wait_for_selector(".screen-companion", timeout=15000)
        page2.wait_for_timeout(120)
        t_comp_ff = (time.perf_counter() - t_comp) * 1000
        comp_ff = page2.evaluate(
            """() => {
                const imgs = [...document.querySelectorAll('.screen-companion img')];
                const pending = imgs.filter(im => !im.complete || im.naturalWidth === 0).map(im => im.getAttribute('src'));
                return { totalImgs: imgs.length, pendingCount: pending.length, pending };
            }"""
        )
        page2.screenshot(path=str(phase_dir / "loading_companion_firstframe.png"), full_page=False)
        page2.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('.screen-companion img')];
                return imgs.length > 0 && imgs.every(im => im.complete && im.naturalWidth > 0);
            }""",
            timeout=30000,
        )
        t_comp_ready = (time.perf_counter() - t_comp) * 1000
        metrics["companion_flow"] = {
            "firstframe_ms": round(t_comp_ff, 1),
            "firstframe_total_imgs": comp_ff["totalImgs"],
            "firstframe_unloaded_count": comp_ff["pendingCount"],
            "firstframe_unloaded_srcs": comp_ff["pending"],
            "all_ready_ms": round(t_comp_ready, 1),
        }
        ctx2.close()
        browser.close()

    (phase_dir / "loading_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after"], required=True)
    args = parser.parse_args()

    phase_dir = OUT_BASE / args.phase
    phase_dir.mkdir(parents=True, exist_ok=True)
    all_metrics: dict[str, Any] = {"phase": args.phase, "viewports": {}}

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        for vp_name, vw, vh in VIEWPORTS:
            vp_dir = phase_dir / vp_name
            vp_dir.mkdir(parents=True, exist_ok=True)
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
            page = ctx.new_page()
            console_errs: list[str] = []
            page_errs: list[str] = []
            http_errs: list[str] = []
            page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errs.append(str(e)))
            page.on("response", lambda r: http_errs.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            scr_metrics: dict[str, Any] = {}
            for name, qs, wait_sel in SCREENS:
                page.goto(f"{BASE_URL}{qs}", wait_until="networkidle", timeout=30000)
                page.wait_for_selector(wait_sel, timeout=15000)
                if "combat" in name:
                    page.wait_for_function(
                        "() => document.querySelectorAll('.hand .card').length >= 4 && document.querySelectorAll('.enemy-monster-img').length >= 1",
                        timeout=15000,
                    )
                wait_images_ready(page)
                page.screenshot(path=str(vp_dir / f"{name}.png"), full_page=False)
                scr_metrics[name] = page.evaluate(METRICS_JS)
                print(f"[{args.phase}][{vp_name}] {name}: broken={len(scr_metrics[name]['brokenImgs'])} overlaps={len(scr_metrics[name]['overlaps'])} ovf=({scr_metrics[name]['horizOverflow']},{scr_metrics[name]['vertOverflow']})", flush=True)

            all_metrics["viewports"][vp_name] = {
                "console_errors": console_errs,
                "page_errors": page_errs,
                "http_errors": http_errs,
                "screens": scr_metrics,
            }
            ctx.close()
        browser.close()

    loading = capture_loading_benchmark(phase_dir)
    all_metrics["loading"] = loading
    (phase_dir / "metrics.json").write_text(json.dumps(all_metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Saved {phase_dir / 'metrics.json'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
