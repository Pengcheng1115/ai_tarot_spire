"""Capture deterministic 1920x1080 live gameplay frames and Art Director diagnostic sheets.

Usage:
  python tools/capture_art_director_1080p.py --round round0_baseline
  python tools/capture_art_director_1080p.py --round round1_after --before 美术审查/round0_baseline
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PROTOTYPE_DIR = ROOT / "prototype"
BENCH_SEL_DIR = ROOT / "美术标杆" / "已选标杆"
INTERNAL_DIR = ROOT / "美术标杆" / "内部标杆"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8766/"

SCENE_SPECS: list[tuple[str, str, str, str]] = [
    ("01_title.png", "标题主界面", "14_rw1909_00_Fool.png", "外部标杆 #14 经典愚者构图与神秘感"),
    ("02_select_main.png", "缔结主命 · 选人界面", "03_sts2_03.jpg", "外部标杆 #03 破框人物气场与面板层级"),
    ("03_map.png", "第 1 幕 星图路径与悬停预亮", "01_sts2_01.jpg", "外部标杆 #01 节点/氛围配色对齐"),
    ("04_combat_act1.png", "第 1 幕 双敌战斗（常规对峙）", "01_sts2_01.jpg", "外部标杆 #01 战斗布局/敌我距离/卡面尺寸"),
    ("05_combat_act3_multi.png", "第 3 幕 主命+双伴星+7状态 战斗", "01_sts2_01.jpg", "外部标杆 #01 左阵层次/AI后置虚化/敌方景深"),
    ("06_combat_hover.png", "战斗中悬停手牌检视", "内部03_正式版193卡_卡面版式与混排.png", "内部标杆 03 卡框可读性与零遮挡"),
    ("07_event.png", "命运事件选择界面", "05_sts2_05.jpg", "外部标杆 #05 事件大特写融入与选项层级"),
    ("08_shop.png", "皇后秘境商店", "内部03_正式版193卡_卡面版式与混排.png", "内部标杆 03 鎏金货架卡面混排"),
    ("09_reward.png", "战后单屏战利品选牌", "内部03_正式版193卡_卡面版式与混排.png", "内部标杆 03 选牌版式与页面留白"),
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def ensure_vite_running() -> subprocess.Popen[bytes] | None:
    try:
        with urllib.request.urlopen(BASE_URL, timeout=2) as resp:
            if resp.status == 200:
                return None
    except Exception:
        pass
    proc = subprocess.Popen(
        ["npm.cmd", "run", "dev", "--", "--host", "127.0.0.1", "--port", "8766"],
        cwd=str(PROTOTYPE_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(BASE_URL, timeout=2) as resp:
                if resp.status == 200:
                    return proc
        except Exception:
            continue
    proc.kill()
    raise RuntimeError("Vite server on 127.0.0.1:8766 failed to respond 200.")


def resolve_bench_path(fname: str) -> Path:
    if fname.startswith("内部"):
        p = INTERNAL_DIR / fname
    else:
        p = BENCH_SEL_DIR / fname
    if not p.exists():
        raise FileNotFoundError(f"Missing benchmark image: {p}")
    return p


def wait_imgs_loaded(page) -> None:
    page.wait_for_function(
        """() => {
            const imgs = [...document.querySelectorAll('img')];
            return imgs.every(im => im.complete && im.naturalWidth > 0);
        }""",
        timeout=15000,
    )


def wait_combat_settled(page, timeout_ms: int = 12000) -> str:
    start = time.time()
    while (time.time() - start) * 1000 < timeout_ms:
        state = page.evaluate(
            """() => {
                if (document.querySelector('.reward-stage-panel')) return 'reward';
                const transient = document.querySelectorAll('.vfx-transient, .actor-anim-lunge, .actor-anim-hit').length;
                if (!document.querySelector('.screen-combat')) return 'other';
                if (transient > 0) return 'animating';
                return 'idle';
            }"""
        )
        if state in ("reward", "idle", "other"):
            page.wait_for_timeout(120)
            return state
        page.wait_for_timeout(60)
    return "timeout"


def collect_screen_audit(page, label: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    data = page.evaluate(
        """() => {
            const imgs = [...document.querySelectorAll('img')];
            const brokenImgs = imgs.filter(im => !im.complete || im.naturalWidth === 0).map(im => im.getAttribute('src') || '');
            const scrollW = document.documentElement.scrollWidth;
            const clientW = document.documentElement.clientWidth;
            const scrollH = document.documentElement.scrollHeight;
            const clientH = document.documentElement.clientHeight;
            return {
                viewport: [window.innerWidth, window.innerHeight],
                scrollW,
                clientW,
                scrollH,
                clientH,
                horizOverflow: scrollW > clientW + 1,
                vertOverflow: scrollH > clientH + 1,
                imgCount: imgs.length,
                brokenImgs,
            };
        }"""
    )
    if extra:
        data.update(extra)
    assert not data["brokenImgs"], f"[{label}] Broken imgs: {data['brokenImgs']}"
    assert not data["horizOverflow"], f"[{label}] Horiz overflow: {data['scrollW']} > {data['clientW']}"
    assert not data["vertOverflow"], f"[{label}] Vert overflow: {data['scrollH']} > {data['clientH']}"
    return data


def collect_combat_metrics(page) -> dict[str, Any]:
    return page.evaluate(
        """() => {
            const foolEl = document.querySelector('[data-player-actor="fool"]');
            const foolImg = foolEl?.querySelector('img.fool-actor-img');
            const foolRect = foolImg?.getBoundingClientRect() || foolEl?.getBoundingClientRect();
            const spirits = [...document.querySelectorAll('[data-player-actor="main"], [data-player-actor^="comp-"]')].map(el => {
                const im = el.querySelector('img');
                const r = (im || el).getBoundingClientRect();
                const cs = getComputedStyle(el);
                const imCs = im ? getComputedStyle(im) : cs;
                return {
                    actor: el.getAttribute('data-player-actor'),
                    rect: { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right) },
                    zIndex: cs.zIndex,
                    opacity: parseFloat(imCs.opacity || cs.opacity || '1'),
                    filter: imCs.filter || cs.filter || 'none',
                    isBehindFoolX: foolRect ? (r.left + r.width * 0.5) < (foolRect.left + foolRect.width * 0.5) + 12 : null,
                };
            });
            const enemies = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]:not(.dead)')].map(el => {
                const r = el.getBoundingClientRect();
                return {
                    uid: el.getAttribute('data-enemy-uid'),
                    left: Math.round(r.left),
                    right: Math.round(r.right),
                    top: Math.round(r.top),
                    bottom: Math.round(r.bottom),
                    w: Math.round(r.width),
                    h: Math.round(r.height),
                };
            });
            const minEnemyLeft = enemies.length ? Math.min(...enemies.map(e => e.left)) : 0;
            const bottomDeck = document.querySelector('.bottom-deck');
            const bottomDeckRect = bottomDeck ? bottomDeck.getBoundingClientRect() : null;
            const handCards = [...document.querySelectorAll('.hand-slot > .card.in-hand')].map(c => {
                const tr = getComputedStyle(c).transform;
                let scale = 1;
                const m = tr.match(/matrix\\(([^)]+)\\)/);
                if (m) {
                    const p = m[1].split(',').map(Number);
                    scale = Math.round(Math.hypot(p[0], p[1]) * 1000) / 1000;
                }
                const r = c.getBoundingClientRect();
                const desc = c.querySelector('.s2-desc-box');
                const dr = desc ? desc.getBoundingClientRect() : null;
                return {
                    uid: c.getAttribute('data-card-uid'),
                    scale,
                    renderedH: Math.round(r.height),
                    top: Math.round(r.top),
                    bottom: Math.round(r.bottom),
                    descClippedBottom: desc ? (desc.scrollHeight > desc.clientHeight + 3 || (dr ? dr.bottom > window.innerHeight : false)) : false,
                };
            });
            const handTop = handCards.length ? Math.min(...handCards.map(c => c.top)) : 1080;
            const maxEnemyBottom = enemies.length ? Math.max(...enemies.map(e => e.bottom)) : 0;
            const pop = document.querySelector('#card-inspect-pop');
            let inspectOverlapEnemy = 0;
            if (pop && pop.matches(':popover-open')) {
                const boxes = [...pop.querySelectorAll('.inspect-kw-card, .inspect-tarot-card, .card-zoomed')]
                    .filter(el => getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden')
                    .map(el => el.getBoundingClientRect());
                for (const br of boxes) {
                    for (const er of enemies) {
                        const ox = Math.max(0, Math.min(br.right, er.right) - Math.max(br.left, er.left));
                        const oy = Math.max(0, Math.min(br.bottom, er.bottom) - Math.max(br.top, er.top));
                        inspectOverlapEnemy += ox * oy;
                    }
                }
            }
            const shrineEl = document.querySelector('.shrine-col.party-crest');
            const shrineRect = shrineEl ? shrineEl.getBoundingClientRect() : null;
            let shrineOverlapArea = 0;
            if (shrineRect) {
                const leftBoxes = [...document.querySelectorAll('[data-player-actor], [data-player-hud]')].map(el => {
                    const im = el.querySelector('img');
                    return (im || el).getBoundingClientRect();
                });
                for (const lb of leftBoxes) {
                    const ox = Math.max(0, Math.min(shrineRect.right, lb.right) - Math.max(shrineRect.left, lb.left));
                    const oy = Math.max(0, Math.min(shrineRect.bottom, lb.bottom) - Math.max(shrineRect.top, lb.top));
                    shrineOverlapArea += ox * oy;
                }
            }
            return {
                foolRect: foolRect ? { x: Math.round(foolRect.left), y: Math.round(foolRect.top), w: Math.round(foolRect.width), h: Math.round(foolRect.height), right: Math.round(foolRect.right) } : null,
                foolGapPx: foolRect && enemies.length ? Math.round(minEnemyLeft - foolRect.right) : -1,
                arenaSpanRatio: foolRect && enemies.length ? Math.round(((minEnemyLeft - foolRect.right) / window.innerWidth) * 1000) / 1000 : 0,
                shrineOverlapArea: Math.round(shrineOverlapArea),
                spirits,
                enemies,
                bottomDeckH: bottomDeckRect ? Math.round(bottomDeckRect.height) : 0,
                handScale: handCards.length ? handCards[0].scale : 0,
                handRenderedH: handCards.length ? handCards[0].renderedH : 0,
                handDescClipped: handCards.some(c => c.descClippedBottom),
                vitalsToHandGapPx: Math.round(handTop - maxEnemyBottom),
                inspectOverlapEnemy: Math.round(inspectOverlapEnemy),
            };
        }"""
    )


def make_comparison_rows(
    title: str,
    rows: list[tuple[str, Path, str, Path]],
    before_dir: Path | None,
    out_path: Path,
) -> None:
    title_f = load_font(28, bold=True)
    sub_f = load_font(16)
    col_f = load_font(18, bold=True)

    is_three_up = before_dir is not None
    panel_w, panel_h = (760, 428) if is_three_up else (900, 506)
    pad = 22
    row_head_h = 34
    col_head_h = 28
    top_h = 84
    cols = 3 if is_three_up else 2

    total_w = pad * (cols + 1) + panel_w * cols
    row_h = row_head_h + col_head_h + panel_h + 16
    total_h = top_h + len(rows) * (row_h + pad) + pad

    canvas = Image.new("RGB", (total_w, total_h), (10, 12, 17))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 14), title, font=title_f, fill=(242, 214, 142))
    mode_desc = "三图同机位并排复审：左=修复前(Round 0) | 中=当前(修复后) | 右=锁定标杆" if is_three_up else "基线差距对比：左=当前 1920×1080 实机画面 | 右=锁定参考标杆"
    draw.text((pad, 52), mode_desc, font=sub_f, fill=(176, 188, 204))

    for r_idx, (row_title, after_path, bench_label, bench_path) in enumerate(rows):
        y0 = top_h + r_idx * (row_h + pad)
        draw.text((pad, y0), row_title, font=col_f, fill=(228, 200, 132))
        y_col = y0 + row_head_h
        y_img = y_col + col_head_h

        if is_three_up:
            before_path = before_dir / "raw" / after_path.name
            if not before_path.exists():
                before_path = before_dir / "raw" / "04_combat_act1.png"
            items = [
                (f"修复前 ({before_dir.name})", before_path, (186, 146, 132)),
                ("当前实机 (After)", after_path, (132, 224, 178)),
                (bench_label, bench_path, (242, 210, 130)),
            ]
        else:
            items = [
                ("当前实机 (1920×1080 Baseline)", after_path, (152, 204, 232)),
                (bench_label, bench_path, (242, 210, 130)),
            ]

        for c_idx, (lbl, pth, tint) in enumerate(items):
            x = pad + c_idx * (panel_w + pad)
            draw.text((x + 4, y_col), lbl, font=sub_f, fill=tint)
            draw.rectangle([x, y_img, x + panel_w, y_img + panel_h], fill=(16, 19, 25), outline=(120, 98, 56), width=2)
            with Image.open(pth) as im:
                rgb = im.convert("RGB")
                fitted = ImageOps.contain(rgb, (panel_w - 6, panel_h - 6), method=Image.Resampling.LANCZOS)
            ix = x + (panel_w - fitted.width) // 2
            iy = y_img + (panel_h - fitted.height) // 2
            canvas.paste(fitted, (ix, iy))

    canvas.save(out_path, optimize=True)


def make_grid_diagnostics(raw_dir: Path, out_dir: Path, round_name: str) -> None:
    title_f = load_font(26, bold=True)
    sub_f = load_font(15)
    cap_f = load_font(16, bold=True)

    # 1. diag_grayscale.png (3x3 L -> RGB)
    gw, gh, pad, top_h, cap_h = 600, 338, 18, 76, 30
    g_canvas = Image.new("RGB", (pad * 4 + gw * 3, top_h + pad * 4 + (gh + cap_h) * 3), (11, 13, 18))
    gd = ImageDraw.Draw(g_canvas)
    gd.text((pad, 14), f"明暗层次灰度诊断图（{round_name} · 9 场景纯灰度）", font=title_f, fill=(238, 212, 148))
    gd.text((pad, 48), "检查重点：明暗对比是否能一眼分辨愚者主角、后置星魂、敌方与选项焦距，禁止主体陷进背景里", font=sub_f, fill=(176, 186, 200))

    # 2. diag_quarter_scale.png (exact 480x270 = 1/4 of 1920x1080)
    qw, qh = 480, 270
    q_canvas = Image.new("RGB", (pad * 4 + qw * 3, top_h + pad * 4 + (qh + cap_h) * 3), (11, 13, 18))
    qd = ImageDraw.Draw(q_canvas)
    qd.text((pad, 14), f"1/4 缩小轮廓可读性诊断图（{round_name} · 480×270 原比例缩图）", font=title_f, fill=(238, 212, 148))
    qd.text((pad, 48), "检查重点：缩小 1/4 后角色/怪物剪影轮廓、卡牌大意图和主按钮是否仍一目了然", font=sub_f, fill=(176, 186, 200))

    for idx, (fname, label, _, _) in enumerate(SCENE_SPECS):
        r, c = divmod(idx, 3)
        with Image.open(raw_dir / fname) as im:
            rgb = im.convert("RGB")
            gray_rgb = rgb.convert("L").convert("RGB").resize((gw, gh), Image.Resampling.LANCZOS)
            quarter_rgb = rgb.resize((qw, qh), Image.Resampling.LANCZOS)

        gx = pad + c * (gw + pad)
        gy = top_h + pad + r * (gh + cap_h + pad)
        g_canvas.paste(gray_rgb, (gx, gy))
        gd.rectangle([gx, gy, gx + gw, gy + gh], outline=(102, 88, 58), width=1)
        gd.text((gx + 4, gy + gh + 5), f"{idx+1}. {label}", font=cap_f, fill=(224, 210, 172))

        qx = pad + c * (qw + pad)
        qy = top_h + pad + r * (qh + cap_h + pad)
        q_canvas.paste(quarter_rgb, (qx, qy))
        qd.rectangle([qx, qy, qx + qw, qy + qh], outline=(102, 88, 58), width=1)
        qd.text((qx + 4, qy + qh + 5), f"{idx+1}. {label}", font=cap_f, fill=(224, 210, 172))

    g_canvas.save(out_dir / "diag_grayscale.png", optimize=True)
    q_canvas.save(out_dir / "diag_quarter_scale.png", optimize=True)

    # 3. diag_same_category_10up.png (3 rows x 10 cols of real production assets)
    assets_root = PROTOTYPE_DIR / "public" / "assets"
    row_specs: list[tuple[str, list[Path]]] = [
        (
            "同类对比 Row 1 · 10 张哑光木刻公共/角色普通牌（检查线宽与三色阶统一性）",
            [
                assets_root / "cards" / f"{k}.webp"
                for k in ["sword_01", "sword_02", "sword_03", "sword_04", "sword_05", "sword_06", "cup_02", "wand_02", "coin_01", "gemini_c01"]
            ],
        ),
        (
            "同类对比 Row 2 · 10 张亮色二次元大招 & 传说卡（检查人物占窗比例与发色/笔触统一性）",
            [
                assets_root / "cards" / f"{k}.webp"
                for k in ["deepseek_c08", "gemini_c08", "claude_c08", "chatgpt_c08", "kimi_c08", "glm_c08", "grok_c08", "qwen_c08", "legend_chariot", "legend_death"]
            ],
        ),
        (
            "同类对比 Row 3 · 10 个站场单位去底对比：愚者主体 + 4 AI 星魂 + 5 敌方怪物（检查轮廓断层与亮度统一性）",
            [
                assets_root / "player" / "fool_idle.webp",
                assets_root / "chars_cutout" / "gemini.webp",
                assets_root / "chars_cutout" / "claude.webp",
                assets_root / "chars_cutout" / "deepseek.webp",
                assets_root / "chars_cutout" / "kimi.webp",
                assets_root / "enemies" / "act1_norm_sword.webp",
                assets_root / "enemies" / "act1_boss_death.webp",
                assets_root / "enemies" / "act2_boss_tower.webp",
                assets_root / "enemies" / "act3_elite_emperor.webp",
                assets_root / "enemies" / "act3_boss_world.webp",
            ],
        ),
    ]

    cw, ch = 176, 180
    cpad, row_gap = 12, 34
    left_m = 20
    c_canvas = Image.new("RGB", (left_m * 2 + 10 * cw + 9 * cpad, top_h + 3 * (row_gap + ch + 26) + 20), (11, 13, 18))
    cd = ImageDraw.Draw(c_canvas)
    cd.text((left_m, 14), f"同类素材 10 张并排一致性诊断（{round_name}）", font=title_f, fill=(238, 212, 148))
    cd.text((left_m, 48), "重点核查：愚者 vs 星魂 vs 怪物的描边粗细、光影方向、明度差及同品类之间是否格格不入", font=sub_f, fill=(176, 186, 200))

    name_f = load_font(12)
    y_cur = top_h + 12
    for row_title, items in row_specs:
        cd.text((left_m, y_cur), row_title, font=cap_f, fill=(214, 188, 124))
        y_box = y_cur + 26
        for idx, pth in enumerate(items):
            if not pth.exists():
                raise FileNotFoundError(f"Missing 10-up asset: {pth}")
            x = left_m + idx * (cw + cpad)
            # Composite onto arena-toned swatch (#151a20) so alpha cutouts show real contrast
            cd.rectangle([x, y_box, x + cw, y_box + ch], fill=(21, 26, 32), outline=(88, 78, 56), width=1)
            with Image.open(pth) as im:
                rgba = im.convert("RGBA")
                fitted = ImageOps.contain(rgba, (cw - 8, ch - 8), method=Image.Resampling.LANCZOS)
                bg = Image.new("RGBA", fitted.size, (21, 26, 32, 255))
                comp = Image.alpha_composite(bg, fitted).convert("RGB")
            c_canvas.paste(comp, (x + (cw - comp.width) // 2, y_box + (ch - comp.height) // 2))
            cd.text((x + 2, y_box + ch + 3), pth.stem[:20], font=name_f, fill=(182, 192, 205))
        y_cur = y_box + ch + row_gap

    c_canvas.save(out_dir / "diag_same_category_10up.png", optimize=True)


def run_capture(round_name: str, before_dir: Path | None) -> None:
    out_dir = ROOT / "美术审查" / round_name
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    started_vite = ensure_vite_running()
    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []
    metrics: dict[str, Any] = {"round": round_name, "viewport": [1920, 1080], "screens": {}}

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME_EXE, headless=True)
            ctx = browser.new_context(viewport={"width": 1920, "height": 1080})
            page = ctx.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            # 1. Title screen (fixed Date.now for deterministic mainOffer)
            page.goto(BASE_URL, wait_until="networkidle")
            page.evaluate("() => { localStorage.clear(); localStorage.setItem('tarot_spire_muted', '0'); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".screen-title .title-heading")
            wait_imgs_loaded(page)
            page.wait_for_timeout(180)
            page.screenshot(path=str(raw_dir / "01_title.png"))
            metrics["screens"]["01_title"] = collect_screen_audit(page, "01_title")

            # Freeze Date.now for deterministic mainOffer & run creation
            page.evaluate(
                """() => {
                    window.__origDateNow = Date.now;
                    Date.now = () => 1700000123456;
                }"""
            )

            # 2. Select Main
            page.click("button:has-text('开始新的旅程')")
            page.wait_for_selector(".select-wrap button:has-text('缔结主命')")
            wait_imgs_loaded(page)
            page.mouse.move(20, 20)
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "02_select_main.png"))
            metrics["screens"]["02_select_main"] = collect_screen_audit(page, "02_select_main")

            # 3. Map (Act 1) + preview path glow on unvisited node
            page.locator(".select-wrap button:has-text('缔结主命')").first.click()
            page.wait_for_selector(".map-wrap .act-law-card")
            wait_imgs_loaded(page)
            page.evaluate("() => { if (window.__origDateNow) Date.now = window.__origDateNow; }")
            page.wait_for_timeout(180)
            hover_box = page.evaluate(
                """() => {
                    const node = [...document.querySelectorAll('.map-node:not(.visited):not(.avail)')]
                        .find(n => (parseInt(n.getAttribute('data-floor') || '0', 10) >= 3));
                    if (!node) return null;
                    node.scrollIntoView({ block: 'center', inline: 'center' });
                    const r = node.getBoundingClientRect();
                    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
                }"""
            )
            if hover_box:
                page.mouse.move(hover_box["x"], hover_box["y"])
                page.wait_for_timeout(160)
            page.screenshot(path=str(raw_dir / "03_map.png"))
            metrics["screens"]["03_map"] = collect_screen_audit(page, "03_map")

            base_map_save = page.evaluate("() => localStorage.getItem('tarot_spire_save')")
            assert base_map_save, "Missing tarot_spire_save"

            # 4. Act 1 Multi-Enemy Combat (deterministic floor >= 4 encounter)
            page.evaluate(
                """(savedJson) => {
                    const save = JSON.parse(savedJson);
                    const fight = save.nodes.find(n => n.type === 'fight' && n.floor >= 4 && save.nodes.some(p => p.next.includes(n.id)));
                    const parent = save.nodes.find(p => p.next.includes(fight.id));
                    for (const n of save.nodes) n.visited = false;
                    parent.visited = true;
                    save.currentNodeId = parent.id;
                    save.act = 1;
                    save.rng = 101;
                    save.companions = [{ id: 'claude', resonance: false }];
                    save.relics = ['relic_wind_feather', 'relic_whetstone_edge'];
                    save.runes = ['rune_wax_sword', null, null];
                    save.deck = [
                        { uid: 801, id: 'sword_03', up: true },
                        { uid: 802, id: 'sword_09', up: true },
                        { uid: 803, id: 'legend_tower', up: true },
                        { uid: 804, id: 'sword_01', up: true },
                        { uid: 805, id: 'legend_chariot', up: true },
                    ];
                    localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                }""",
                base_map_save,
            )
            page.reload(wait_until="networkidle")
            page.click("button:has-text('继续上次的旅程')")
            page.wait_for_selector(".map-node.avail.t-fight")
            page.locator(".map-node.avail.t-fight").first.click()
            page.wait_for_selector(".screen-combat .hand .card")
            wait_combat_settled(page)
            wait_imgs_loaded(page)
            page.mouse.move(20, 20)
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "04_combat_act1.png"))
            metrics["screens"]["04_combat_act1"] = collect_screen_audit(
                page, "04_combat_act1", collect_combat_metrics(page)
            )

            # Finish this Act 1 fight for deterministic 09_reward.png capture!
            for _ in range(55):
                st = wait_combat_settled(page)
                if st == "reward" or page.locator(".reward-stage-panel").count() > 0:
                    break
                if page.locator(".banner.target").count() > 0 and page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").count() > 0:
                    page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
                    page.wait_for_timeout(120)
                    continue
                uid = page.evaluate(
                    """() => {
                        const c = document.querySelector('.hand-slot > .card.in-hand:not(.unplayable)');
                        return c ? c.getAttribute('data-card-uid') : null;
                    }"""
                )
                if uid:
                    page.locator(f".hand .card[data-card-uid='{uid}']").click()
                    page.wait_for_timeout(120)
                    if page.locator(".banner.target").count() > 0 and page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").count() > 0:
                        page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
                elif page.locator("#btn-end-turn").count() > 0 and page.locator("#btn-end-turn").is_enabled():
                    page.locator("#btn-end-turn").click()
                page.wait_for_timeout(180)
            page.wait_for_selector(".reward-stage-panel", timeout=15000)
            page.wait_for_selector(".reward-stage-panel")
            wait_imgs_loaded(page)
            page.mouse.move(20, 20)
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "09_reward.png"))
            metrics["screens"]["09_reward"] = collect_screen_audit(page, "09_reward")

            # 5 & 6. Act 3 Multi-Spirit + 7 Statuses Combat + Compact Hover
            page.evaluate(
                """(savedJson) => {
                    const save = JSON.parse(savedJson);
                    const elite = save.nodes.find(n => n.type === 'elite' && save.nodes.some(p => p.next.includes(n.id)));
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
                        { id: 'kimi', resonance: false },
                    ];
                    save.relics = [
                        'relic_wind_feather', 'relic_stone_shield', 'relic_whetstone_edge',
                        'relic_mist_bell', 'relic_tide_conch', 'relic_verdict_seal',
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
                }""",
                base_map_save,
            )
            page.reload(wait_until="networkidle")
            page.click("button:has-text('继续上次的旅程')")
            page.wait_for_selector(".map-node.avail.t-elite")
            page.locator(".map-node.avail.t-elite").first.click()
            page.wait_for_selector(".screen-combat .hand .card")
            wait_combat_settled(page)
            cup_uid = page.evaluate(
                """() => {
                    const c = [...document.querySelectorAll('.hand-slot > .card.in-hand')].find(x => (x.querySelector('.s2-name')?.textContent || '').includes('圣杯二'));
                    return c ? c.getAttribute('data-card-uid') : null;
                }"""
            )
            if cup_uid:
                page.locator(f".hand .card[data-card-uid='{cup_uid}']").click()
                wait_combat_settled(page)
            page.mouse.move(20, 20)
            page.keyboard.press("e")
            wait_combat_settled(page)
            page.locator(".ephemeris-right .rune-chip-btn").first.click()
            wait_combat_settled(page)
            sw01_uid = page.evaluate(
                """() => {
                    const c = [...document.querySelectorAll('.hand-slot > .card.in-hand')].find(x => (x.querySelector('.s2-name')?.textContent || '').includes('宝剑王牌'));
                    return c ? c.getAttribute('data-card-uid') : null;
                }"""
            )
            if sw01_uid:
                page.locator(f".hand .card[data-card-uid='{sw01_uid}']").click()
                wait_combat_settled(page)
            wait_imgs_loaded(page)
            page.mouse.move(20, 20)
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "05_combat_act3_multi.png"))
            metrics["screens"]["05_combat_act3_multi"] = collect_screen_audit(
                page, "05_combat_act3_multi", collect_combat_metrics(page)
            )

            # Hover 2nd card in hand (or 1st visible card)
            hover_pt = page.evaluate(
                """() => {
                    const c = document.querySelector('.hand-slot > .card.in-hand');
                    if (!c) return null;
                    const r = c.getBoundingClientRect();
                    return { x: r.left + r.width * 0.5, y: r.top + r.height * 0.45 };
                }"""
            )
            assert hover_pt
            page.mouse.move(hover_pt["x"], hover_pt["y"])
            page.wait_for_selector("#card-inspect-pop:popover-open")
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "06_combat_hover.png"))
            metrics["screens"]["06_combat_hover"] = collect_screen_audit(
                page, "06_combat_hover", collect_combat_metrics(page)
            )

            # 7. Event screen (mystery upright -> 揭幕前行 -> event)
            page.evaluate(
                """(savedJson) => {
                    const save = JSON.parse(savedJson);
                    const mys = save.nodes.find(n => n.type === 'mystery' && save.nodes.some(p => p.next.includes(n.id)));
                    const parent = save.nodes.find(p => p.next.includes(mys.id));
                    for (const n of save.nodes) n.visited = false;
                    parent.visited = true;
                    mys.mystery = 'upright';
                    save.rng = 4242;
                    save.currentNodeId = parent.id;
                    localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                }""",
                base_map_save,
            )
            page.reload(wait_until="networkidle")
            page.click("button:has-text('继续上次的旅程')")
            page.wait_for_selector(".map-node.avail.t-mystery")
            page.locator(".map-node.avail.t-mystery").first.click()
            page.wait_for_selector(".mystery-panel button:has-text('揭幕前行')")
            page.wait_for_timeout(580)
            page.locator(".mystery-panel button:has-text('揭幕前行')").click()
            page.wait_for_selector(".ev-text")
            page.wait_for_selector(".choice-col button")
            wait_imgs_loaded(page)
            page.mouse.move(20, 20)
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "07_event.png"))
            metrics["screens"]["07_event"] = collect_screen_audit(page, "07_event")

            # 8. Shop screen (Empress Shop)
            page.evaluate(
                """(savedJson) => {
                    const save = JSON.parse(savedJson);
                    const shop = save.nodes.find(n => n.type === 'shop' && save.nodes.some(p => p.next.includes(n.id)));
                    const parent = save.nodes.find(p => p.next.includes(shop.id));
                    for (const n of save.nodes) n.visited = false;
                    parent.visited = true;
                    save.currentNodeId = parent.id;
                    save.gold = 420;
                    localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                }""",
                base_map_save,
            )
            page.reload(wait_until="networkidle")
            page.click("button:has-text('继续上次的旅程')")
            page.wait_for_selector(".map-node.avail.t-shop")
            page.locator(".map-node.avail.t-shop").first.click()
            page.wait_for_selector(".shop-panel .shop-shelf")
            wait_imgs_loaded(page)
            page.mouse.move(20, 20)
            page.wait_for_timeout(200)
            page.screenshot(path=str(raw_dir / "08_shop.png"))
            metrics["screens"]["08_shop"] = collect_screen_audit(page, "08_shop")

            # 9. ChatGPT inline suit bar & fast zero-modal card play responsiveness check
            page.evaluate(
                """(savedJson) => {
                    const save = JSON.parse(savedJson);
                    const fight = save.nodes.find(n => n.type === 'fight' && save.nodes.some(p => p.next.includes(n.id)));
                    const parent = save.nodes.find(p => p.next.includes(fight.id));
                    for (const n of save.nodes) n.visited = false;
                    parent.visited = true;
                    save.currentNodeId = parent.id;
                    save.mainId = 'chatgpt';
                    save.act = 1;
                    save.rng = 202;
                    save.companions = [{ id: 'claude', resonance: false }];
                    save.deck = [
                        { uid: 901, id: 'chatgpt_c01', up: false },
                        { uid: 902, id: 'chatgpt_c02', up: false },
                        { uid: 903, id: 'sword_03', up: false },
                        { uid: 904, id: 'cup_02', up: false },
                        { uid: 905, id: 'coin_01', up: false },
                    ];
                    localStorage.setItem('tarot_spire_save', JSON.stringify(save));
                }""",
                base_map_save,
            )
            page.reload(wait_until="networkidle")
            page.click("button:has-text('继续上次的旅程')")
            page.wait_for_selector(".map-node.avail.t-fight")
            page.locator(".map-node.avail.t-fight").first.click()
            page.wait_for_selector(".screen-combat .hand .card")
            wait_combat_settled(page)
            wait_imgs_loaded(page)
            has_suit_bar = page.locator(".chatgpt-suit-bar").count() > 0
            page.mouse.move(20, 20)
            page.wait_for_timeout(160)
            page.screenshot(path=str(raw_dir / "04b_combat_chatgpt_suitbar.png"))
            metrics["screens"]["04b_combat_chatgpt_suitbar"] = collect_screen_audit(
                page,
                "04b_combat_chatgpt_suitbar",
                {**collect_combat_metrics(page), "hasChatgptSuitBar": has_suit_bar},
            )
            if has_suit_bar:
                # Click suit pill 'cup' -> play non-targeted or targeted card quickly and measure input unlock latency
                cup_pill = page.locator(".chatgpt-suit-bar button:has-text('圣杯')").first
                if cup_pill.count() > 0:
                    cup_pill.click()
                    page.wait_for_timeout(40)
                c_uid = page.evaluate(
                    """() => {
                        const c = [...document.querySelectorAll('.hand-slot > .card.in-hand:not(.unplayable)')][0];
                        return c ? c.getAttribute('data-card-uid') : null;
                    }"""
                )
                if c_uid:
                    t0 = time.perf_counter()
                    page.locator(f".hand .card[data-card-uid='{c_uid}']").click()
                    if page.locator(".banner.target").count() > 0:
                        page.locator(".enemies-arena [data-enemy-uid]:not(.dead)").first.click()
                    page.wait_for_function(
                        "() => { const b = document.querySelector('#btn-end-turn'); return !!b && !b.disabled; }",
                        timeout=3000,
                    )
                    unlock_ms = round((time.perf_counter() - t0) * 1000, 1)
                    no_modal = page.locator("dialog[open], .overlay .modal").count() == 0
                    metrics["screens"]["04b_combat_chatgpt_suitbar"]["cardPlayUnlockMs"] = unlock_ms
                    metrics["screens"]["04b_combat_chatgpt_suitbar"]["zeroModalPlay"] = no_modal

            browser.close()
    finally:
        if started_vite is not None:
            started_vite.kill()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"

    # Build side-by-side / 3-up comparison sheets
    make_comparison_rows(
        f"对比分组 1 · 战斗布局、我方避让 UI、新日系愚者与 GPT 快捷栏（{round_name} vs #01 / 内部03）",
        [
            ("第 1 幕常规多敌战 vs 外部标杆 #01（我方右移避左上/拉近合理交战距）", raw_dir / "04_combat_act1.png", "标杆 #01 (STS2 战斗)", resolve_bench_path("01_sts2_01.jpg")),
            ("第 3 幕主命+双伴星战 vs 外部标杆 #01（星魂零遮挡+日系愚者融牌桌）", raw_dir / "05_combat_act3_multi.png", "标杆 #01 (STS2 战斗)", resolve_bench_path("01_sts2_01.jpg")),
            ("ChatGPT 内联花色快捷栏 vs 外部标杆 #01（首牌零弹窗换色+手牌预览）", raw_dir / "04b_combat_chatgpt_suitbar.png", "标杆 #01 (STS2 战斗)", resolve_bench_path("01_sts2_01.jpg")),
            ("战斗悬停手牌状态 vs 内部标杆 03（卡面尺寸与零遮挡）", raw_dir / "06_combat_hover.png", "内部标杆 03 (193 卡混排)", resolve_bench_path("内部03_正式版193卡_卡面版式与混排.png")),
        ],
        before_dir,
        out_dir / "compare_01_combat.png",
    )
    make_comparison_rows(
        f"对比分组 2 · 缔结主命选人与命运事件（{round_name} vs #03 / #05）",
        [
            ("缔结主命选人页 vs 外部标杆 #03（破框主角气场与面板层级）", raw_dir / "02_select_main.png", "标杆 #03 (STS2 角色页)", resolve_bench_path("03_sts2_03.jpg")),
            ("命运事件选择页 vs 外部标杆 #05（大特写融入与选项层级）", raw_dir / "07_event.png", "标杆 #05 (STS2 事件选择)", resolve_bench_path("05_sts2_05.jpg")),
        ],
        before_dir,
        out_dir / "compare_02_select_event.png",
    )
    make_comparison_rows(
        f"对比分组 3 · 标题 / 星图 / 商店 / 单屏战利品（{round_name} vs #14 / #01 / 内部03）",
        [
            ("第 1 幕星图路径 vs 标杆 #01", raw_dir / "03_map.png", "标杆 #01 (STS2)", resolve_bench_path("01_sts2_01.jpg")),
            ("皇后秘境商店 vs 内部标杆 03", raw_dir / "08_shop.png", "内部标杆 03", resolve_bench_path("内部03_正式版193卡_卡面版式与混排.png")),
            ("单屏战利品结算 vs 内部标杆 03", raw_dir / "09_reward.png", "内部标杆 03", resolve_bench_path("内部03_正式版193卡_卡面版式与混排.png")),
            ("标题书页主视觉 vs 标杆 #14（0 愚者典藏意象）", raw_dir / "01_title.png", "标杆 #14 (1909 愚者)", resolve_bench_path("14_rw1909_00_Fool.png")),
        ],
        before_dir,
        out_dir / "compare_03_map_shop_reward_title.png",
    )

    make_grid_diagnostics(raw_dir, out_dir, round_name)
    metrics["consoleErrors"] = console_errors
    metrics["pageErrors"] = page_errors
    metrics["httpErrors"] = http_errors
    (out_dir / "metrics_1080p.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK round={round_name} screens={len(metrics['screens'])} dir={out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", required=True)
    parser.add_argument("--before", default="")
    args = parser.parse_args()
    before_path = (ROOT / args.before) if args.before else None
    if before_path is not None and not before_path.exists():
        raise FileNotFoundError(f"--before dir not found: {before_path}")
    run_capture(args.round, before_path)


if __name__ == "__main__":
    main()
