#!/usr/bin/env python3
"""
v5 Production 193-Card & 10-Arcana Live Chrome Verifier.
Runs in SYSTEM python (uses playwright + PIL).
Tests strictly WITHOUT ?v5test= against formal production routes on http://127.0.0.1:8766/:
  Pass A: All 193 playable cards via ?prod_preview=id1..id6 (zero _arcana_, zero cards_v5_,
          480x360 WebP, objectPosition 50% 50%, 150x214, artFrameH=98, descFontPx>=10,
          nameOverflow=false, descOverflow=false, exact 20 special holo vs 173 matte).
  Pass B: Zero-param official title -> Codex (0愚者, XXI世界, IV皇帝, 传说与特殊 tab matte verification)
          -> New Run -> Act 1 Battle -> hover 2x inspect popover verification.
Outputs:
  - captures/2026-11-21_正式版_193全卡合入实机验收图.png (+ brain copy)
  - captures/2026-11-21_正式版_星环图鉴与杂项哑光核验.png (+ brain copy)
  - v5_production_193_audit.json
"""

from __future__ import annotations

import io
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA_DIR = ROOT / "data"
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
CAPTURES_DIR = V5_DIR / "captures"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\9326c94e-2073-4601-9fd6-df5e9d67ca53")
AUDIT_JSON = V5_DIR / "v5_production_193_audit.json"
BASE_URL = "http://127.0.0.1:8766/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

SHEET_PROD = "2026-11-21_正式版_193全卡合入实机验收图.png"
SHEET_CODEX = "2026-11-21_正式版_星环图鉴与杂项哑光核验.png"

KEY_FOCUS_IDS = [
    "deepseek_c12",
    "gemini_c14",
    "qwen_c14",
    "status_mist",
    "curse_omen",
    "coin_token",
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


def load_193_and_special_20() -> tuple[list[str], set[str]]:
    pub = json.loads((DATA_DIR / "cards_public.json").read_text(encoding="utf-8"))
    misc = json.loads((DATA_DIR / "cards_misc.json").read_text(encoding="utf-8"))
    all_ids: list[str] = [c["id"] for c in pub] + [c["id"] for c in misc]
    special_20: set[str] = {c["id"] for c in misc if c.get("pool") == "legend" or c.get("rarity") == "legend"}
    for cp in sorted((DATA_DIR / "characters").glob("*.json")):
        cd = json.loads(cp.read_text(encoding="utf-8"))
        for c in cd["cards"]:
            all_ids.append(c["id"])
            if c.get("rarity") in ("rare", "legend"):
                special_20.add(c["id"])
    assert len(all_ids) == 193 and len(set(all_ids)) == 193
    assert len(special_20) == 20, f"Expected exact 20 special holo cards, got {len(special_20)}"
    return all_ids, special_20


def wait_hand_ready(page, n: int) -> None:
    page.wait_for_function(
        f"""() => {{
            const cards = [...document.querySelectorAll('.hand .card')];
            if (cards.length !== {n}) return false;
            const imgs = [...document.querySelectorAll('.hand .card img.s2-art')];
            return imgs.length === {n} && imgs.every(im => im.complete && im.naturalWidth > 0);
        }}""",
        timeout=15000,
    )
    page.wait_for_timeout(140)


def audit_hand_dom(page, expected_ids: list[str] | None = None) -> list[dict]:
    res = page.evaluate(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            return cards.map((el, idx) => {
                const nameEl = el.querySelector('.s2-name');
                const descEl = el.querySelector('.s2-desc');
                const frameEl = el.querySelector('.s2-art-frame');
                const artEl = el.querySelector('img.s2-art');
                const artStyle = artEl ? getComputedStyle(artEl) : null;
                return {
                    idx,
                    name: nameEl ? nameEl.textContent.trim() : '',
                    offsetW: el.offsetWidth,
                    offsetH: el.offsetHeight,
                    artFrameH: frameEl ? frameEl.offsetHeight : 0,
                    descFontPx: descEl ? parseFloat(getComputedStyle(descEl).fontSize) : 0,
                    nameOverflow: nameEl ? nameEl.scrollWidth > nameEl.clientWidth + 1 : false,
                    descOverflow: descEl ? descEl.scrollHeight > descEl.clientHeight + 2 : false,
                    src: artEl ? artEl.getAttribute('src') : '',
                    isArcanaPending: artEl ? artEl.classList.contains('is-arcana-pending') : false,
                    naturalSize: artEl ? [artEl.naturalWidth, artEl.naturalHeight] : [0, 0],
                    objectPosition: artStyle ? artStyle.objectPosition : '',
                    isSpecialHolo: el.classList.contains('is-special-holo'),
                    holoNodes: el.querySelectorAll('.holo-gold-edge, .holo-foil, .holo-sheen').length,
                };
            });
        }"""
    )
    if expected_ids is not None:
        for i, cid in enumerate(expected_ids):
            res[i]["card_id"] = cid
    return res


def run_verification() -> int:
    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    all_ids, special_20 = load_193_and_special_20()
    chunks = [all_ids[i:i + 6] for i in range(0, len(all_ids), 6)]

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    pass_a_records: list[dict] = []
    focus_tiles: dict[str, Image.Image] = {}

    codex_shots: dict[str, Image.Image] = {}
    codex_checks: dict = {}
    battle_audit: list[dict] = []
    battle_hover_img: Image.Image | None = None

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        context = browser.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1)
        page = context.new_page()

        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on("response", lambda res: http_errors.append(f"{res.status} {res.url}") if res.status >= 400 else None)

        # ---------------- PASS A: All 193 formal routes via ?prod_preview ----------------
        for c_idx, chunk in enumerate(chunks):
            url = f"{BASE_URL}?prod_preview={quote(','.join(chunk))}"
            page.goto(url, wait_until="networkidle", timeout=30000)
            wait_hand_ready(page, len(chunk))
            dom = audit_hand_dom(page, chunk)

            for rec in dom:
                cid = rec["card_id"]
                expected_src = f"./assets/cards/{cid}.webp"
                assert rec["src"] == expected_src, f"PassA/{cid} src={rec['src']} expected={expected_src}"
                assert rec["isArcanaPending"] is False, f"PassA/{cid} isArcanaPending=True"
                assert rec["naturalSize"] == [480, 360], f"PassA/{cid} naturalSize={rec['naturalSize']}"
                assert rec["objectPosition"] == "50% 50%", f"PassA/{cid} objectPosition={rec['objectPosition']}"
                assert rec["offsetW"] == 150 and rec["offsetH"] == 214, f"PassA/{cid} size={rec['offsetW']}x{rec['offsetH']}"
                assert rec["artFrameH"] == 98, f"PassA/{cid} artFrameH={rec['artFrameH']}"
                assert rec["descFontPx"] >= 10.0, f"PassA/{cid} descFontPx={rec['descFontPx']}"
                assert rec["nameOverflow"] is False, f"PassA/{cid} nameOverflow=True ({rec['name']})"
                assert rec["descOverflow"] is False, f"PassA/{cid} descOverflow=True ({rec['name']})"
                exp_holo = cid in special_20
                assert rec["isSpecialHolo"] is exp_holo, f"PassA/{cid} isSpecialHolo={rec['isSpecialHolo']} exp={exp_holo}"
                if exp_holo:
                    assert rec["holoNodes"] >= 3, f"PassA/{cid} holoNodes={rec['holoNodes']}"
                else:
                    assert rec["holoNodes"] == 0, f"PassA/{cid} unexpected holoNodes={rec['holoNodes']}"
                pass_a_records.append(rec)

            # Capture crisp 1:1 150x214 tiles for focus cards
            needed_idx = [(idx, cid) for idx, cid in enumerate(chunk) if cid in KEY_FOCUS_IDS and cid not in focus_tiles]
            if needed_idx:
                page.add_style_tag(
                    content=(
                        ".hand { gap: 14px !important; align-items: flex-end !important; } "
                        ".hand .card { transform: none !important; margin: 0 !important; transition: none !important; }"
                    )
                )
                page.wait_for_timeout(80)
                loc = page.locator(".hand .card")
                for idx, cid in needed_idx:
                    b = loc.nth(idx).screenshot()
                    focus_tiles[cid] = Image.open(io.BytesIO(b)).convert("RGB")

        assert len(pass_a_records) == 193, f"Expected 193 verified cards in Pass A, got {len(pass_a_records)}"
        assert set(focus_tiles.keys()) == set(KEY_FOCUS_IDS), f"Missing focus tiles: {set(KEY_FOCUS_IDS) - set(focus_tiles.keys())}"
        print("[PASS A] All 193/193 formal ./assets/cards/<id>.webp cards passed DOM + pixel checks!", flush=True)

        # ---------------- PASS B: Zero-param Official Entry -> Codex -> Act 1 Combat ----------------
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector("button:has-text('星环图鉴（0～XXI）')")
        page.click("button:has-text('星环图鉴（0～XXI）')")
        page.wait_for_selector(".codex-wrap")

        def check_codex_arcana(idx: int, key: str, expected_src_part: str) -> None:
            page.locator(".arcana-ring-grid .arcana-cell").nth(idx).click()
            page.wait_for_function(
                """() => {
                    const im = document.querySelector('.codex-arcana-img');
                    return im && im.complete && im.naturalWidth > 0;
                }""",
                timeout=10000,
            )
            page.wait_for_timeout(120)
            info = page.evaluate(
                """() => {
                    const im = document.querySelector('.codex-arcana-img');
                    const card = document.querySelector('.codex-arcana-meta .card');
                    return {
                        src: im ? im.getAttribute('src') : '',
                        naturalSize: im ? [im.naturalWidth, im.naturalHeight] : [0, 0],
                        hasLegendCard: !!card,
                        legendIsHolo: card ? card.classList.contains('is-special-holo') : null,
                    };
                }"""
            )
            assert expected_src_part in (info["src"] or ""), f"Codex {key} src={info['src']}"
            assert info["naturalSize"] == [480, 360], f"Codex {key} naturalSize={info['naturalSize']}"
            codex_checks[key] = info
            dlg_shot = page.locator("dialog[open] .modal-box, dialog[open]").first.screenshot()
            codex_shots[key] = Image.open(io.BytesIO(dlg_shot)).convert("RGB")

        check_codex_arcana(0, "0_fool", "./assets/arcana/major_00_fool.webp")
        check_codex_arcana(21, "21_world", "./assets/arcana/major_21_world.webp")
        check_codex_arcana(4, "04_emperor", "./assets/cards/legend_emperor.webp")
        assert codex_checks["04_emperor"]["hasLegendCard"] and codex_checks["04_emperor"]["legendIsHolo"], "Emperor legend card missing holo"

        # Check "传说与特殊" tab matte fix
        page.locator(".codex-tabs button:has-text('传说与特殊')").click()
        page.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('.codex-body .pick-grid .card img.s2-art')];
                return imgs.length === 25 && imgs.every(im => im.complete && im.naturalWidth > 0);
            }""",
            timeout=10000,
        )
        page.wait_for_timeout(150)
        misc_audit = page.evaluate(
            """() => {
                return [...document.querySelectorAll('.codex-body .pick-grid .card')].map(el => {
                    const nm = el.querySelector('.s2-name')?.textContent?.trim() || '';
                    const im = el.querySelector('img.s2-art');
                    return {
                        name: nm,
                        src: im ? im.getAttribute('src') : '',
                        naturalSize: im ? [im.naturalWidth, im.naturalHeight] : [0, 0],
                        isSpecialHolo: el.classList.contains('is-special-holo'),
                        holoNodes: el.querySelectorAll('.holo-gold-edge, .holo-foil, .holo-sheen').length,
                    };
                });
            }"""
        )
        assert len(misc_audit) == 25, f"Expected 25 misc cards in tab, got {len(misc_audit)}"
        holo_names = [x["name"] for x in misc_audit if x["isSpecialHolo"]]
        matte_bad = [x for x in misc_audit if not x["name"].endswith("正位") and (x["isSpecialHolo"] or x["holoNodes"] > 0)]
        assert len(holo_names) == 4 and all(n.endswith("正位") for n in holo_names), f"Unexpected holo misc cards: {holo_names}"
        assert not matte_bad, f"Non-legend misc cards still have holo: {matte_bad}"
        assert all(x["naturalSize"] == [480, 360] and x["src"].startswith("./assets/cards/") for x in misc_audit), "Misc img check failed"
        codex_checks["misc_tab"] = {"total": 25, "holo_names": holo_names, "matte_non_legend": 21}

        misc_dlg_shot = page.locator("dialog[open] .modal-box, dialog[open]").first.screenshot()
        codex_shots["misc_tab"] = Image.open(io.BytesIO(misc_dlg_shot)).convert("RGB")
        page.locator("dialog[open] button:has-text('关闭')").click()

        # Start real official run -> select main -> enter Act 1 combat -> hover 2x inspect
        page.click("button:has-text('开始新的旅程')")
        page.wait_for_selector(".char-col button")
        page.locator(".char-col button").first.click()
        page.wait_for_selector(".map-node.avail")
        page.locator(".map-node.avail").first.click()
        page.wait_for_selector(".screen-combat .hand .card")
        page.wait_for_function(
            """() => {
                const imgs = [...document.querySelectorAll('.hand .card img.s2-art')];
                return imgs.length > 0 && imgs.every(im => im.complete && im.naturalWidth > 0);
            }""",
            timeout=15000,
        )
        page.wait_for_timeout(180)
        battle_audit = audit_hand_dom(page)
        assert len(battle_audit) >= 4
        for b in battle_audit:
            assert b["src"].startswith("./assets/cards/") and not b["isArcanaPending"], f"Real battle non-formal art: {b}"
            assert b["naturalSize"] == [480, 360] and b["objectPosition"] == "50% 50%", f"Real battle geometry: {b}"
            assert b["offsetW"] == 150 and b["offsetH"] == 214, f"Real battle card size: {b}"

        # Hover 2nd card in live battle cleanly using real mouse coordinates so Top-Layer zoom doesn't trip hit-test
        page.mouse.move(10, 10)
        page.wait_for_timeout(120)
        box = page.locator(".hand .card").nth(1).bounding_box()
        assert box is not None, "Live battle 2nd card missing bounding_box"
        page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=6)
        page.wait_for_timeout(280)
        pop_open = page.evaluate(
            """() => {
                const p = document.getElementById('card-inspect-pop');
                return !!(p && p.matches(':popover-open'));
            }"""
        )
        assert pop_open, "Hover 2x inspect popover did not open in real battle!"
        battle_raw = page.screenshot()
        battle_hover_img = Image.open(io.BytesIO(battle_raw)).convert("RGB")

        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"
    print("[PASS B] Real entry -> Codex (0, XXI, IV, 25 misc matte check) -> Act 1 combat + hover 2x passed with 0 errors!", flush=True)

    # ---------------- Compose Sheet 1: Codex & Matte Verification ----------------
    f_t = load_font(22)
    f_s = load_font(14)
    f_c = load_font(13)

    cw1, ch1 = 1660, 1220
    c1 = Image.new("RGB", (cw1, ch1), (9, 10, 16))
    d1 = ImageDraw.Draw(c1)
    d1.text((28, 16), "正式版 · 星环图鉴（0～XXI 接入 10 张大阿卡纳原画）& 杂项卡修复哑光核验", fill=(240, 212, 143), font=f_t)
    d1.text(
        (28, 48),
        "无参数实机打开 http://127.0.0.1:8766/ 点击「星环图鉴」实拍 | 大阿卡纳 ./assets/arcana/*.webp (480x360) + 杂项 21 张非传说严格无全息",
        fill=(178, 174, 160),
        font=f_s,
    )
    codex_panels = [
        ("0 · 愚者（大阿卡纳图鉴新原画）", "0_fool"),
        ("XXI · 世界（最终节点大阿卡纳新原画）", "21_world"),
        ("IV · 皇帝（原画 + 传说全息卡牌联动）", "04_emperor"),
        ("传说与特殊页签（仅 4 张正位传说带镭射，21 张状态/诅咒/衍生/基础全部哑光）", "misc_tab"),
    ]
    pw, ph = 790, 520
    for idx, (lbl, k) in enumerate(codex_panels):
        col, row = idx % 2, idx // 2
        px = 28 + col * (pw + 24)
        py = 86 + row * (ph + 42)
        d1.text((px, py), lbl, fill=(136, 216, 244), font=f_c)
        im = codex_shots[k].copy()
        im.thumbnail((pw, ph), Image.Resampling.LANCZOS)
        canvas_box = Image.new("RGB", (pw, ph), (14, 16, 24))
        canvas_box.paste(im, ((pw - im.width) // 2, (ph - im.height) // 2))
        c1.paste(canvas_box, (px, py + 22))
        d1.rectangle([px, py + 22, px + pw - 1, py + 22 + ph - 1], outline=(76, 82, 104), width=1)

    out_codex_cap = CAPTURES_DIR / SHEET_CODEX
    c1.save(out_codex_cap, format="PNG")
    shutil.copy2(out_codex_cap, ARTIFACT_DIR / SHEET_CODEX)
    print(f"[SAVE] {out_codex_cap} ({cw1}x{ch1})", flush=True)

    # ---------------- Compose Sheet 2: Production 193 Verification ----------------
    assert battle_hover_img is not None
    # Keep informative top battle view (1600x760 crop centered on enemies+hand+hover)
    b_crop = battle_hover_img.crop((0, 140, 1600, 960))  # 1600x820
    cw2 = 1600
    focus_top = 84 + b_crop.height + 52
    ch2 = focus_top + 214 + 66
    c2 = Image.new("RGB", (cw2, ch2), (9, 10, 16))
    d2 = ImageDraw.Draw(c2)
    d2.text((28, 16), "正式版 · 193 张牌桌全卡原生 4:3 合入实机验收图（零 fallback · 零省略号 · 精准分层镭射）", fill=(240, 212, 143), font=f_t)
    d2.text(
        (28, 48),
        "上方：正式入口零参数首局第 1 幕实机牌桌（含悬停 2× 放大详情框）；下方：6 张重点复核卡 1:1 150×214 实机单卡截图",
        fill=(178, 174, 160),
        font=f_s,
    )
    c2.paste(b_crop, (0, 84))
    d2.rectangle([0, 84, cw2 - 1, 84 + b_crop.height - 1], outline=(64, 68, 86), width=1)

    d2.text(
        (28, focus_top - 30),
        "【1:1 150×214 重点验收：deepseek_c12 采纳 ｜ gemini_c14 & qwen_c14 文案消省略号 ｜ status/curse/token 杂项恢复哑光】",
        fill=(136, 216, 244),
        font=f_s,
    )
    focus_labels = {
        "deepseek_c12": "deepseek_c12 · 采纳attempt2",
        "gemini_c14": "gemini_c14 · 精简无省略",
        "qwen_c14": "qwen_c14 · 精简无省略",
        "status_mist": "status_mist · 哑光0闪光",
        "curse_omen": "curse_omen · 哑光0闪光",
        "coin_token": "coin_token · 哑光0闪光",
    }
    gap = 104
    start_x = (cw2 - (6 * 150 + 5 * gap)) // 2
    for idx, cid in enumerate(KEY_FOCUS_IDS):
        x = start_x + idx * (150 + gap)
        d2.text((x - 6, focus_top), focus_labels[cid], fill=(226, 218, 192), font=f_c)
        c2.paste(focus_tiles[cid], (x, focus_top + 22))

    out_prod_cap = CAPTURES_DIR / SHEET_PROD
    c2.save(out_prod_cap, format="PNG")
    shutil.copy2(out_prod_cap, ARTIFACT_DIR / SHEET_PROD)
    print(f"[SAVE] {out_prod_cap} ({cw2}x{ch2})", flush=True)

    AUDIT_JSON.write_text(
        json.dumps(
            {
                "viewport": "1600x960",
                "console_errors": console_errors,
                "page_errors": page_errors,
                "http_errors": http_errors,
                "pass_a_total_verified": len(pass_a_records),
                "pass_a_special_holo_count": sum(1 for r in pass_a_records if r["isSpecialHolo"]),
                "pass_a_matte_count": sum(1 for r in pass_a_records if not r["isSpecialHolo"]),
                "pass_a_desc_overflow_count": sum(1 for r in pass_a_records if r["descOverflow"]),
                "pass_a_name_overflow_count": sum(1 for r in pass_a_records if r["nameOverflow"]),
                "pass_b_codex": codex_checks,
                "pass_b_battle_hand": battle_audit,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[AUDIT] Saved {AUDIT_JSON}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(run_verification())
