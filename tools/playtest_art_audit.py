from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import Page, sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8766/"
OUT_ROOT = ROOT / "美术审查" / "实机巡检修正_20261123"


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
    page.wait_for_timeout(320)


DOM_AUDIT_JS = r"""() => {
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

    const pendingFadeImgs = [...document.querySelectorAll('img.img-fade-pending')]
        .filter(isVisible)
        .map(im => ({ src: im.getAttribute('src') || '', opacity: getComputedStyle(im).opacity }));

    const horizOverflow = document.documentElement.scrollWidth > vw + 2;
    const vertOverflow = document.documentElement.scrollHeight > vh + 2;

    const pairs = [
        ['gptBar_vs_enemies', '.chatgpt-suit-bar', '.enemies-arena [data-enemy-uid]:not(.dead)'],
        ['gptBar_vs_enemyStage', '.chatgpt-suit-bar', '.enemy-entity:not(.dead) .enemy-card-stage'],
        ['gptBar_vs_enemyVitals', '.chatgpt-suit-bar', '.enemy-entity:not(.dead) .enemy-vitals-wrap'],
        ['gptBar_vs_enemyIntent', '.chatgpt-suit-bar', '.enemy-entity:not(.dead) .intent-twin-banner'],
        ['gptBar_vs_foolHud', '.chatgpt-suit-bar', '.fool-hud-wrap'],
        ['gptBar_vs_foolImg', '.chatgpt-suit-bar', '.fool-actor-img'],
        ['gptBar_vs_shrine', '.chatgpt-suit-bar', '.shrine-col'],
        ['gptBar_vs_hand', '.chatgpt-suit-bar', '.hand-slot > .card.in-hand'],
        ['gptBar_vs_celestial', '.chatgpt-suit-bar', '.celestial-bar'],
        ['gptBar_vs_banners', '.chatgpt-suit-bar', '.banners'],
        ['shrine_vs_foolActor', '.shrine-col', '.player-actor-fool'],
        ['shrine_vs_foolImg', '.shrine-col', '.fool-actor-img'],
        ['shrine_vs_foolHud', '.shrine-col', '.fool-hud'],
        ['shrine_vs_spirits', '.shrine-col', '.spirit-actor'],
        ['shrine_vs_celestial', '.shrine-col', '.celestial-bar'],
        ['shrine_vs_gptBar', '.shrine-col', '.chatgpt-suit-bar'],
        ['spirits_vs_enemies', '.spirit-actor', '.enemy-entity:not(.dead)'],
        ['foolImg_vs_enemyStage', '.fool-actor-img', '.enemy-entity:not(.dead) .enemy-card-stage'],
        ['enemyVitals_vs_hand', '.enemy-entity:not(.dead) .enemy-vitals-wrap', '.hand-slot > .card.in-hand'],
        ['enemyVitals_vs_bottomDeck', '.enemy-entity:not(.dead) .enemy-vitals-wrap', '.bottom-deck'],
        ['enemyIntent_vs_stageTopBar', '.enemy-entity:not(.dead) .intent-twin-banner', '.stage-top-bar'],
        ['enemyIntent_vs_celestial', '.enemy-entity:not(.dead) .intent-twin-banner', '.celestial-bar'],
        ['enemyIntent_vs_gptBar', '.enemy-entity:not(.dead) .intent-twin-banner', '.chatgpt-suit-bar'],
        ['foolHud_vs_hand', '.fool-hud', '.hand-slot > .card.in-hand'],
        ['foolHud_vs_bottomDeck', '.fool-hud', '.bottom-deck'],
        ['inspectPop_vs_foolHud', '.inspect-stage > *', '.fool-hud'],
        ['inspectPop_vs_shrine', '.inspect-stage > *', '.shrine-col'],
        ['inspectPop_vs_enemies', '.inspect-stage > *', '.enemy-entity:not(.dead)'],
        ['inspectPop_vs_modalTitle', '.inspect-stage > *', 'dialog[open] .modal-title'],
        ['inspectPop_vs_modalActions', '.inspect-stage > *', 'dialog[open] .modal-actions button'],
    ];

    const overlaps = {};
    for (const [name, selA, selB] of pairs) {
        const aEls = [...document.querySelectorAll(selA)].filter(isVisible);
        const bEls = [...document.querySelectorAll(selB)].filter(isVisible);
        let total = 0;
        const details = [];
        for (const a of aEls) {
            const ra = a.getBoundingClientRect();
            for (const b of bEls) {
                if (a === b || a.contains(b) || b.contains(a)) continue;
                const rb = b.getBoundingClientRect();
                const area = overlapArea(ra, rb);
                if (area > 0) {
                    total += area;
                    details.push({ area, a: rectObj(ra), b: rectObj(rb) });
                }
            }
        }
        if (total > 0) {
            overlaps[name] = { total, hits: details.slice(0, 6) };
        }
    }

    const outOfBounds = [];
    const oobSels = [
        '.shrine-col', '.stage-top-bar', '.chatgpt-suit-bar', '.fool-hud-wrap',
        '.fool-actor-img', '.spirit-actor', '.enemies-arena', '.bottom-deck',
        '.center-panel', '.event-theater', '.reward-stage-panel', '.shop-panel',
        '.inspect-stage', 'dialog[open]'
    ];
    for (const sel of oobSels) {
        for (const el of document.querySelectorAll(sel)) {
            if (!isVisible(el)) continue;
            if (el.closest('.map-scroll')) continue;
            if (openDialog && !el.closest('dialog[open]') && !el.closest('#card-inspect-pop')) continue;
            const r = el.getBoundingClientRect();
            const insideScrollable = !!el.closest('.modal-body, .codex-body');
            const outX = r.left < -2 || r.right > vw + 2;
            const outY = !insideScrollable && (r.top < -2 || r.bottom > vh + 2);
            if (outX || outY) {
                outOfBounds.push({ sel, cls: el.className, rect: rectObj(r), vw, vh });
            }
        }
    }

    const spiritMeta = [...document.querySelectorAll('.spirit-actor, .player-actor-fool, .shrine-col, .chatgpt-suit-bar, .stage-top-bar')]
        .filter(isVisible)
        .map(el => {
            const img = el.querySelector('img');
            const st = img ? getComputedStyle(img) : getComputedStyle(el);
            return {
                cls: el.className,
                actor: el.getAttribute('data-player-actor') || '',
                rect: rectObj(el.getBoundingClientRect()),
                imgRect: img ? rectObj(img.getBoundingClientRect()) : null,
                opacity: st.opacity,
                filter: st.filter,
            };
        });

    const clippedTexts = [];
    for (const el of document.querySelectorAll('h1,h2,h3,p,span,div,button')) {
        if (!isVisible(el) || el.closest('.hand-slot > .card.in-hand')) continue;
        const st = getComputedStyle(el);
        const isClip = st.overflowX === 'hidden' || st.overflowX === 'clip' || st.overflowY === 'hidden' || st.overflowY === 'clip' || st.textOverflow === 'ellipsis';
        if (!isClip) continue;
        const hasDirectText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
        if (!hasDirectText && !el.matches('.s2-name, .s2-desc, .destiny-passive, .comp-summary')) continue;
        if ((el.scrollWidth > el.clientWidth + 3 && el.clientWidth > 0) || (el.scrollHeight > el.clientHeight + 3 && el.clientHeight > 0)) {
            const txt = el.textContent.trim().replace(/\s+/g, ' ').slice(0, 50);
            if (txt) clippedTexts.push({ cls: el.className, text: txt, sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight });
        }
    }

    return {
        vw, vh,
        screen: document.querySelector('[class*="screen-"]')?.className || '',
        horizOverflow, vertOverflow,
        brokenImgs, pendingFadeImgs,
        overlaps,
        outOfBounds,
        spiritMeta,
        clippedTexts: clippedTexts.slice(0, 20),
    };
}"""


def capture(page: Page, label: str, out_path: Path, results: dict[str, Any]) -> dict[str, Any]:
    wait_images_ready(page)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(out_path), full_page=False)
    metrics = page.evaluate(DOM_AUDIT_JS)
    results[label] = metrics
    ov_summary = ", ".join(f"{k}={v['total']}" for k, v in metrics["overlaps"].items()) or "none"
    oob_cnt = len(metrics["outOfBounds"])
    print(f"  [{label}] {metrics['vw']}x{metrics['vh']} | overlaps: {ov_summary} | oob={oob_cnt} | broken={len(metrics['brokenImgs'])} fadePending={len(metrics['pendingFadeImgs'])}")
    return metrics


def make_sheet(items: list[tuple[str, Path]], out_path: Path, cols: int = 2, tile_w: int = 860, tile_h: int = 484) -> None:
    if not items:
        return
    pad = 18
    hdr = 34
    rows = (len(items) + cols - 1) // cols
    canvas_w = pad + cols * (tile_w + pad)
    canvas_h = pad + rows * (tile_h + hdr + pad)
    sheet = Image.new("RGB", (canvas_w, canvas_h), (14, 18, 17))
    draw = ImageDraw.Draw(sheet)
    font = load_font(17)
    for idx, (caption, img_path) in enumerate(items):
        if not img_path.is_file():
            continue
        r = idx // cols
        c = idx % cols
        x = pad + c * (tile_w + pad)
        y = pad + r * (tile_h + hdr + pad)
        draw.rectangle([x - 1, y - 1, x + tile_w, y + hdr + tile_h], outline=(110, 92, 54), width=1)
        draw.rectangle([x, y, x + tile_w - 1, y + hdr - 1], fill=(22, 28, 26))
        draw.text((x + 10, y + 6), caption, fill=(242, 213, 144), font=font)
        with Image.open(img_path) as im:
            rgb = im.convert("RGB")
            rgb.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
            px = x + (tile_w - rgb.width) // 2
            py = y + hdr + (tile_h - rgb.height) // 2
            sheet.paste(rgb, (px, py))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)
    print(f"[Sheet saved] {out_path} ({sheet.width}x{sheet.height}, {len(items)} tiles)")


def start_real_run_as_hero(page: Page, hero_id: str) -> bool:
    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    page.evaluate("() => localStorage.clear()")
    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    for attempt in range(28):
        page.wait_for_selector("button:has-text('开始新的旅程')")
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".screen-select_main .select-roster-card", timeout=10000)
        btn = page.locator(f".select-roster-card[data-char-id='{hero_id}']")
        if btn.count() > 0:
            btn.first.click()
            page.wait_for_timeout(120)
            return True
        page.click("button:has-text('返回')")
        page.wait_for_timeout(25)
    return False


def play_cards_on_current_turn(page: Page, frames_dir: Path, prefix: str, results: dict[str, Any], capture_target_shot: bool = False) -> None:
    target_captured = not capture_target_shot
    for step in range(8):
        if page.locator(".screen-combat").count() == 0:
            return
        playable_idx = page.evaluate("""() => {
            const slots = [...document.querySelectorAll('.hand .hand-slot > .card.in-hand')];
            return slots.findIndex(el => !el.classList.contains('unplayable'));
        }""")
        if playable_idx < 0:
            break
        card_loc = page.locator(".hand .hand-slot > .card.in-hand").nth(playable_idx)
        box = card_loc.bounding_box()
        if not box:
            break
        page.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
        page.wait_for_timeout(220)
        # Check if targeting mode engaged
        if page.locator(".banner.target").count() > 0:
            if not target_captured:
                capture(page, f"{prefix}_targeting", frames_dir / f"{prefix}_targeting.png", results)
                target_captured = True
            alive_enemy = page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first
            if alive_enemy.count() > 0:
                alive_enemy.click()
                page.wait_for_timeout(450)
            else:
                break
        else:
            page.wait_for_timeout(380)


def finish_combat_by_playing(page: Page, max_turns: int = 8) -> str:
    for _turn in range(max_turns):
        if page.locator(".screen-reward, .screen-ending, .screen-companion, .screen-map").count() > 0:
            break
        for _play in range(6):
            if page.locator(".screen-combat").count() == 0:
                break
            playable_idx = page.evaluate("""() => {
                const slots = [...document.querySelectorAll('.hand .hand-slot > .card.in-hand')];
                return slots.findIndex(el => !el.classList.contains('unplayable'));
            }""")
            if playable_idx < 0:
                break
            box = page.locator(".hand .hand-slot > .card.in-hand").nth(playable_idx).bounding_box()
            if not box:
                break
            page.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
            page.wait_for_timeout(160)
            if page.locator(".banner.target").count() > 0:
                en = page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first
                if en.count() > 0:
                    en.click()
            page.wait_for_timeout(320)
        if page.locator(".screen-combat #btn-end-turn").count() == 0:
            break
        btn = page.locator("#btn-end-turn")
        if btn.is_disabled():
            page.wait_for_timeout(400)
        if page.locator("#btn-end-turn").count() > 0 and not btn.is_disabled():
            btn.click()
            page.wait_for_timeout(950)
    if page.locator(".screen-reward").count() > 0:
        return "reward"
    if page.locator(".screen-ending").count() > 0:
        return "ending"
    if page.locator(".screen-companion").count() > 0:
        return "companion"
    if page.locator(".screen-map").count() > 0:
        return "map"
    return "combat"


def run_audit(phase: str) -> int:
    phase_dir = OUT_ROOT / phase
    frames_dir = phase_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {}
    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    run1_tiles: list[tuple[str, Path]] = []
    matrix_tiles: list[tuple[str, Path]] = []
    spirit_tiles: list[tuple[str, Path]] = []
    node_tiles: list[tuple[str, Path]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)

        # ---------------- RUN 1: Real Playthrough as ChatGPT at 1600x900 ----------------
        print("\n=== RUN 1: Real Playthrough (ChatGPT, 1600x900) ===")
        ctx1 = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
        page1 = ctx1.new_page()
        page1.on("console", lambda m: console_errors.append(f"r1 [{m.type}] {m.text}") if m.type == "error" else None)
        page1.on("pageerror", lambda e: page_errors.append(f"r1 {e}"))
        page1.on("response", lambda r: http_errors.append(f"r1 {r.status} {r.url}") if r.status >= 400 else None)

        found_gpt = start_real_run_as_hero(page1, "chatgpt")
        print(f"  Offered chatgpt via real UI: {found_gpt}")
        # Check instant arrive opacity + settled select_main
        p_r1_sel = frames_dir / "r1_01_select_main_chatgpt.png"
        capture(page1, "r1_01_select_main_chatgpt", p_r1_sel, results)
        run1_tiles.append(("R1 Select Main (ChatGPT 1600)", p_r1_sel))

        page1.click(".select-main-confirm")
        page1.wait_for_selector(".screen-map .map-node.avail", timeout=10000)
        p_r1_map = frames_dir / "r1_02_map_f1.png"
        capture(page1, "r1_02_map_f1", p_r1_map, results)

        # Enter first combat
        page1.locator(".screen-map .map-node.avail").first.click()
        page1.wait_for_selector(".screen-combat .hand .card", timeout=15000)
        p_r1_c1 = frames_dir / "r1_03_combat_f1_t1.png"
        capture(page1, "r1_03_combat_f1_t1", p_r1_c1, results)
        run1_tiles.append(("R1 Floor1 T1 ChatGPT SuitBar (1600)", p_r1_c1))

        # Test suit bar Q hotkey & click pill
        if page1.locator("button[data-chatgpt-suit='sword']").count() > 0:
            page1.click("button[data-chatgpt-suit='sword']")
            page1.wait_for_timeout(120)
            page1.keyboard.press("q")
            page1.wait_for_timeout(120)

        # Play cards including targeting capture
        play_cards_on_current_turn(page1, frames_dir, "r1_04", results, capture_target_shot=True)
        if (frames_dir / "r1_04_targeting.png").is_file():
            run1_tiles.append(("R1 Targeting + SuitBar (1600)", frames_dir / "r1_04_targeting.png"))
        p_r1_post = frames_dir / "r1_05_after_plays_t1.png"
        capture(page1, "r1_05_after_plays_t1", p_r1_post, results)

        # End turn -> capture Turn 2
        if page1.locator(".screen-combat #btn-end-turn").count() > 0 and not page1.locator("#btn-end-turn").is_disabled():
            page1.click("#btn-end-turn")
            page1.wait_for_timeout(950)
        if page1.locator(".screen-combat").count() > 0:
            p_r1_t2 = frames_dir / "r1_06_combat_t2.png"
            capture(page1, "r1_06_combat_t2", p_r1_t2, results)
            run1_tiles.append(("R1 Combat Turn 2 (1600)", p_r1_t2))

        outcome1 = finish_combat_by_playing(page1, max_turns=9)
        print(f"  R1 Combat 1 outcome: {outcome1}")
        if outcome1 == "reward":
            p_r1_rew = frames_dir / "r1_07_reward.png"
            capture(page1, "r1_07_reward", p_r1_rew, results)
            run1_tiles.append(("R1 Reward (1600)", p_r1_rew))
            # Pick a card if offered, then continue to map
            pick_btn = page1.locator(".reward-card-pick-btn, .reward-inline-cards .pick-item, .reward-card-scale-box .card").first
            if pick_btn.count() > 0:
                pick_btn.click()
                page1.wait_for_timeout(200)
            cont_btn = page1.locator(".reward-continue-btn, button:has-text('继续旅程'), button:has-text('返回星图')").first
            if cont_btn.count() > 0:
                cont_btn.click()
                page1.wait_for_timeout(400)
        if page1.locator(".screen-map .map-node.avail").count() > 0:
            page1.locator(".screen-map .map-node.avail").first.click()
            page1.wait_for_timeout(600)
            p_r1_f2 = frames_dir / "r1_08_floor2_node.png"
            capture(page1, "r1_08_floor2_node", p_r1_f2, results)
            run1_tiles.append(("R1 Floor 2 Node (1600)", p_r1_f2))
        ctx1.close()

        # ---------------- RUN 2: Real Playthrough as Claude at 1280x720 + Modals/Hover ----------------
        print("\n=== RUN 2: Real Playthrough (Claude, 1280x720) ===")
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page2 = ctx2.new_page()
        page2.on("console", lambda m: console_errors.append(f"r2 [{m.type}] {m.text}") if m.type == "error" else None)
        page2.on("pageerror", lambda e: page_errors.append(f"r2 {e}"))
        page2.on("response", lambda r: http_errors.append(f"r2 {r.status} {r.url}") if r.status >= 400 else None)

        found_claude = start_real_run_as_hero(page2, "claude")
        print(f"  Offered claude via real UI: {found_claude}")
        page2.click(".select-main-confirm")
        page2.wait_for_selector(".screen-map .map-node.avail", timeout=10000)
        page2.locator(".screen-map .map-node.avail").first.click()
        page2.mouse.move(4, 4)
        page2.wait_for_selector(".screen-combat .hand .card", timeout=15000)
        page2.mouse.move(4, 4)
        page2.wait_for_timeout(180)
        p_r2_c1 = frames_dir / "r2_01_claude_t1_720p.png"
        capture(page2, "r2_01_claude_t1_720p", p_r2_c1, results)
        run1_tiles.append(("R2 Claude 0-Comp Combat (1280)", p_r2_c1))

        # Hover leftmost hand card
        page2.mouse.move(10, 10)
        page2.wait_for_timeout(100)
        b0 = page2.locator(".hand .hand-slot > .card.in-hand").nth(0).bounding_box()
        if b0:
            page2.mouse.move(b0["x"] + b0["width"] * 0.5, b0["y"] + b0["height"] * 0.5, steps=6)
            page2.wait_for_timeout(320)
            p_r2_h0 = frames_dir / "r2_02_hover_left_720p.png"
            capture(page2, "r2_02_hover_left_720p", p_r2_h0, results)
            run1_tiles.append(("R2 Hover Leftmost Card (1280)", p_r2_h0))
        page2.mouse.move(10, 10)
        page2.wait_for_timeout(120)

        # Open Draw Pile modal and deliberately test card hover placement inside modal
        page2.click("button[data-pile='draw']")
        page2.wait_for_selector("dialog[open]", timeout=5000)
        mc = page2.locator("dialog[open] .pick-grid .card").first.bounding_box()
        if mc:
            page2.mouse.move(mc["x"] + mc["width"] * 0.5, mc["y"] + mc["height"] * 0.5, steps=5)
            page2.wait_for_timeout(260)
        p_r2_draw = frames_dir / "r2_03_draw_modal_720p.png"
        capture(page2, "r2_03_draw_modal_720p", p_r2_draw, results)
        page2.mouse.move(4, 4)
        page2.wait_for_timeout(80)
        page2.locator("dialog[open] button:has-text('关闭')").click()
        page2.wait_for_timeout(120)

        # Open Log Drawer
        page2.click("button[popovertarget='combat-log-drawer']")
        page2.wait_for_timeout(200)
        p_r2_log = frames_dir / "r2_04_log_drawer_720p.png"
        capture(page2, "r2_04_log_drawer_720p", p_r2_log, results)
        page2.click("button[popovertarget='combat-log-drawer']")
        page2.wait_for_timeout(120)

        outcome2 = finish_combat_by_playing(page2, max_turns=9)
        print(f"  R2 Combat 1 outcome: {outcome2}")
        if outcome2 == "reward":
            p_r2_rew = frames_dir / "r2_05_reward_720p.png"
            capture(page2, "r2_05_reward_720p", p_r2_rew, results)
        ctx2.close()

        # ---------------- MATRIX A: ChatGPT Suit Bar & Overlap Stress Test across 3 Resolutions ----------------
        print("\n=== MATRIX A: ChatGPT Suit Bar & Overlaps (1920 / 1600 / 1280) ===")
        for vw, vh in [(1920, 1080), (1600, 900), (1280, 720)]:
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
            pg = ctx.new_page()
            pg.on("console", lambda m, tag=f"mA_{vw}": console_errors.append(f"{tag} [{m.type}] {m.text}") if m.type == "error" else None)
            pg.on("pageerror", lambda e, tag=f"mA_{vw}": page_errors.append(f"{tag} {e}"))
            pg.on("response", lambda r, tag=f"mA_{vw}": http_errors.append(f"{tag} {r.status} {r.url}") if r.status >= 400 else None)

            scenarios = [
                (f"gpt_1e_{vw}", f"{BASE_URL}?dev=1&screen=combat_normal&main=chatgpt&enc=enc_act1_cup_two"),
                (f"gpt_2e_{vw}", f"{BASE_URL}?dev=1&screen=combat_normal&main=chatgpt&enc=enc_act1_aces"),
                (f"gpt_3e_{vw}", f"{BASE_URL}?dev=1&screen=combat_normal&main=chatgpt&enc=enc_act1_trio"),
                (f"gpt_boss_{vw}", f"{BASE_URL}?dev=1&screen=combat_boss&main=chatgpt"),
            ]
            for lbl, url in scenarios:
                pg.goto(url, wait_until="networkidle", timeout=30000)
                pg.wait_for_function("() => document.querySelectorAll('.hand .card').length >= 4 && document.querySelectorAll('.enemy-monster-img').length >= 1", timeout=15000)
                out_p = frames_dir / f"{lbl}.png"
                capture(pg, lbl, out_p, results)
                if lbl.endswith(f"_3e_{vw}") or lbl.endswith(f"_boss_{vw}"):
                    matrix_tiles.append((f"{lbl}", out_p))
            ctx.close()

        # ---------------- MATRIX B: Fool + Spirits (All 8 Chars 1-comp + 2-comp combos) ----------------
        print("\n=== MATRIX B: Fool & Spirit Silhouettes (All 8 Characters) ===")
        for vw, vh in [(1600, 900), (1280, 720)]:
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
            pg = ctx.new_page()
            pg.on("console", lambda m, tag=f"mB_{vw}": console_errors.append(f"{tag} [{m.type}] {m.text}") if m.type == "error" else None)
            pg.on("pageerror", lambda e, tag=f"mB_{vw}": page_errors.append(f"{tag} {e}"))
            pg.on("response", lambda r, tag=f"mB_{vw}": http_errors.append(f"{tag} {r.status} {r.url}") if r.status >= 400 else None)

            chars = ["chatgpt", "claude", "deepseek", "gemini", "glm", "grok", "kimi", "qwen"] if vw == 1600 else ["chatgpt", "claude", "deepseek", "grok"]
            for ch in chars:
                pg.mouse.move(4, 4)
                url = f"{BASE_URL}?dev=1&screen=combat_normal&main={ch}&enc=enc_act1_trio"
                pg.goto(url, wait_until="networkidle", timeout=30000)
                pg.wait_for_function("() => document.querySelectorAll('.spirit-actor-img').length >= 2", timeout=15000)
                pg.mouse.move(4, 4)
                pg.wait_for_timeout(120)
                if pg.locator("dialog[open]").count() > 0:
                    if vw == 1600 and ch == "qwen":
                        sc = pg.locator("dialog[open] .pick-grid .card").first.bounding_box()
                        if sc:
                            pg.mouse.move(sc["x"] + sc["width"] * 0.5, sc["y"] + sc["height"] * 0.5, steps=4)
                            pg.wait_for_timeout(240)
                        capture(pg, f"scry_hover_{ch}_{vw}", frames_dir / f"scry_hover_{ch}_{vw}.png", results)
                        pg.mouse.move(4, 4)
                    pg.locator("dialog[open] button.primary").first.click()
                    pg.wait_for_timeout(180)
                lbl = f"spirit1c_{ch}_{vw}"
                out_p = frames_dir / f"{lbl}.png"
                capture(pg, lbl, out_p, results)
                if vw == 1600:
                    spirit_tiles.append((f"1-Comp {ch} ({vw})", out_p))

            # 2-Companion Boss cases (Claude/DeepSeek/Grok tall+short mix)
            for ch, c2 in [("deepseek", "claude"), ("claude", "kimi"), ("chatgpt", "claude")]:
                pg.mouse.move(4, 4)
                url = f"{BASE_URL}?dev=1&screen=combat_boss&main={ch}&comp2={c2}"
                pg.goto(url, wait_until="networkidle", timeout=30000)
                pg.wait_for_function("() => document.querySelectorAll('.spirit-actor-img').length >= 3", timeout=15000)
                pg.mouse.move(4, 4)
                pg.wait_for_timeout(120)
                if pg.locator("dialog[open]").count() > 0:
                    pg.locator("dialog[open] button.primary").first.click()
                    pg.wait_for_timeout(180)
                lbl = f"spirit2c_{ch}_{c2}_{vw}"
                out_p = frames_dir / f"{lbl}.png"
                capture(pg, lbl, out_p, results)
                spirit_tiles.append((f"2-Comp {ch}+gemini+{c2} ({vw})", out_p))
            ctx.close()

        # ---------------- MATRIX C: Nodes, Companion Select, Codex, Endings at 1280x720 ----------------
        print("\n=== MATRIX C: Non-Combat Screens & Popups (1280x720) ===")
        ctx3 = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page3 = ctx3.new_page()
        page3.on("console", lambda m: console_errors.append(f"mC [{m.type}] {m.text}") if m.type == "error" else None)
        page3.on("pageerror", lambda e: page_errors.append(f"mC {e}"))
        page3.on("response", lambda r: http_errors.append(f"mC {r.status} {r.url}") if r.status >= 400 else None)

        for scr_name, url, sel in [
            ("node_map_720p", f"{BASE_URL}?dev=1&screen=map", ".screen-map .map-node"),
            ("node_shop_720p", f"{BASE_URL}?dev=1&screen=shop", ".screen-shop .shop-panel"),
            ("node_event_720p", f"{BASE_URL}?dev=1&screen=event", ".screen-event .event-theater"),
            ("node_campfire_720p", f"{BASE_URL}?dev=1&screen=campfire", ".screen-campfire .center-panel"),
            ("node_altar_720p", f"{BASE_URL}?dev=1&screen=altar", ".screen-altar .center-panel"),
            ("node_companion_720p", f"{BASE_URL}?dev=1&screen=companion", ".screen-companion .char-row"),
            ("node_mystery_720p", f"{BASE_URL}?dev=1&screen=mystery", ".screen-mystery .fate-card"),
            ("node_judgment_720p", f"{BASE_URL}?dev=1&screen=judgment", ".screen-judgment .center-panel"),
            ("node_hanged_720p", f"{BASE_URL}?dev=1&screen=hanged", ".screen-hanged .center-panel"),
            ("node_ending_win_720p", f"{BASE_URL}?dev=1&screen=ending_win", ".screen-ending .center-panel"),
        ]:
            page3.goto(url, wait_until="networkidle", timeout=30000)
            page3.wait_for_selector(sel, timeout=15000)
            if "mystery" in scr_name:
                page3.wait_for_timeout(850)
            out_p = frames_dir / f"{scr_name}.png"
            capture(page3, scr_name, out_p, results)
            node_tiles.append((scr_name, out_p))
        ctx3.close()
        browser.close()

    # Build 4 collage sheets
    make_sheet(run1_tiles, phase_dir / "sheet1_run1_run2_playtest.png", cols=2, tile_w=840, tile_h=473)
    make_sheet(matrix_tiles, phase_dir / "sheet2_chatgpt_overlap_matrix.png", cols=2, tile_w=840, tile_h=473)
    make_sheet(spirit_tiles, phase_dir / "sheet3_spirits_8chars_0_1_2comp.png", cols=3, tile_w=600, tile_h=338)
    make_sheet(node_tiles, phase_dir / "sheet4_nodes_and_modals_720p.png", cols=2, tile_w=840, tile_h=473)

    if phase == "after":
        b_dir = OUT_ROOT / "before" / "frames"
        ui_pairs = [
            ("Before: 1920 ChatGPT 3-Enemy", b_dir / "gpt_3e_1920.png"),
            ("After: 1920 ChatGPT 3-Enemy", frames_dir / "gpt_3e_1920.png"),
            ("Before: 1600 ChatGPT 3-Enemy", b_dir / "gpt_3e_1600.png"),
            ("After: 1600 ChatGPT 3-Enemy", frames_dir / "gpt_3e_1600.png"),
            ("Before: 1280 ChatGPT 3-Enemy", b_dir / "gpt_3e_1280.png"),
            ("After: 1280 ChatGPT 3-Enemy", frames_dir / "gpt_3e_1280.png"),
            ("Before: 1600 Targeting + SuitBar", b_dir / "r1_04_targeting.png"),
            ("After: 1600 Targeting (SuitBar Auto-Hidden)", frames_dir / "r1_04_targeting.png"),
            ("Before: 1280 ChatGPT Boss", b_dir / "gpt_boss_1280.png"),
            ("After: 1280 ChatGPT Boss", frames_dir / "gpt_boss_1280.png"),
        ]
        make_sheet(ui_pairs, OUT_ROOT / "01_UI遮挡修复前后对比_三分辨率.png", cols=2, tile_w=840, tile_h=473)

        sp_pairs = [
            ("Before: 2-Comp deepseek+gemini+claude (1600)", b_dir / "spirit2c_deepseek_claude_1600.png"),
            ("After: 2-Comp deepseek+gemini+claude (1600)", frames_dir / "spirit2c_deepseek_claude_1600.png"),
            ("Before: 2-Comp chatgpt+gemini+claude (1280)", b_dir / "spirit2c_chatgpt_claude_1280.png"),
            ("After: 2-Comp chatgpt+gemini+claude (1280)", frames_dir / "spirit2c_chatgpt_claude_1280.png"),
            ("Before: 1-Comp grok+gemini (1600)", b_dir / "spirit1c_grok_1600.png"),
            ("After: 1-Comp grok+gemini (1600)", frames_dir / "spirit1c_grok_1600.png"),
            ("Before: 1-Comp chatgpt+gemini (1600)", b_dir / "spirit1c_chatgpt_1600.png"),
            ("After: 1-Comp chatgpt+gemini (1600)", frames_dir / "spirit1c_chatgpt_1600.png"),
            ("Before: 0-Comp claude (1280)", b_dir / "r2_01_claude_t1_720p.png"),
            ("After: 0-Comp claude (1280)", frames_dir / "r2_01_claude_t1_720p.png"),
        ]
        make_sheet(sp_pairs, OUT_ROOT / "02_愚者星魂虚影重做前后对比_0_1_2伴星与多角色.png", cols=2, tile_w=840, tile_h=473)

        node_pairs = [
            ("Before: R2 Hover Left 720p", b_dir / "r2_02_hover_left_720p.png"),
            ("After: R2 Hover Left 720p", frames_dir / "r2_02_hover_left_720p.png"),
            ("Before: Draw Pile Modal Hover 720p", b_dir / "r2_03_draw_modal_720p.png"),
            ("After: Draw Pile Modal Hover 720p", frames_dir / "r2_03_draw_modal_720p.png"),
            ("Before: Altar 720p", b_dir / "node_altar_720p.png"),
            ("After: Altar 720p", frames_dir / "node_altar_720p.png"),
            ("Before: Hanged 720p", b_dir / "node_hanged_720p.png"),
            ("After: Hanged 720p", frames_dir / "node_hanged_720p.png"),
            ("Before: Map 720p", b_dir / "node_map_720p.png"),
            ("After: Map 720p", frames_dir / "node_map_720p.png"),
            ("Before: Companion 720p", b_dir / "node_companion_720p.png"),
            ("After: Companion 720p", frames_dir / "node_companion_720p.png"),
        ]
        make_sheet(node_pairs, OUT_ROOT / "03_多轮实机游玩与节点优化前后对比.png", cols=2, tile_w=840, tile_h=473)

    summary = {
        "phase": phase,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "console_errors": console_errors,
        "page_errors": page_errors,
        "http_errors": http_errors,
        "frames": results,
    }
    report_path = phase_dir / f"audit_{phase}.json"
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[Report written] {report_path}")
    print(f"Console errors: {len(console_errors)}, Page errors: {len(page_errors)}, HTTP>=400: {len(http_errors)}")
    return 0 if not console_errors and not page_errors and not http_errors else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after"], default="before")
    args = parser.parse_args()
    return run_audit(args.phase)


if __name__ == "__main__":
    sys.exit(main())
