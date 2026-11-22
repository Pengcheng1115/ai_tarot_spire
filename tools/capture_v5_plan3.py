#!/usr/bin/env python3
"""
v5 Plan III Live Chrome 150x214 Verifier & Capturer.
Runs in SYSTEM python (uses playwright + PIL).
Uses ?v5test=batch_all&cards=id1,id2,... against already-running :8766 (or temporary Vite if needed).
Outputs batch hand sheets to 美术母版/卡牌风格方案_v5_分层测试/captures/ and DOM audit to v5_plan3_dom_audit.json.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan3_manifest import ROOT, V5_DIR, build_all_jobs  # noqa: E402

CAPTURES_DIR = V5_DIR / "captures"
WEBP_43 = ROOT / "prototype" / "public" / "assets" / "cards_v5_43"
AUDIT_JSON = V5_DIR / "v5_plan3_dom_audit.json"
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


def build_special_holo_set() -> set[str]:
    """Matches isSpecialHoloCard(def) in prototype/src/ui/cards.ts."""
    special: set[str] = set()
    misc = json.loads((ROOT / "data/cards_misc.json").read_text(encoding="utf-8"))
    for m in misc:
        if m.get("pool") == "legend" or m.get("rarity") == "legend":
            special.add(m["id"])
    for cp in sorted((ROOT / "data/characters").glob("*.json")):
        cd = json.loads(cp.read_text(encoding="utf-8"))
        for c in cd["cards"]:
            if c.get("rarity") in ("rare", "legend"):
                special.add(c["id"])
    return special


def wait_for_cards(page, ids: list[str]) -> None:
    url = f"{BASE_URL}?v5test=batch_all&cards={quote(','.join(ids))}"
    page.goto(url, wait_until="networkidle", timeout=30000)
    n = len(ids)
    page.wait_for_function(
        f"""() => {{
            const cards = [...document.querySelectorAll('.hand .card')];
            if (cards.length !== {n}) return false;
            const imgs = [...document.querySelectorAll('.hand .card img.s2-art')];
            return imgs.length === {n} && imgs.every(im => im.complete && im.naturalWidth > 0);
        }}""",
        timeout=15000,
    )
    page.wait_for_timeout(180)


def collect_dom_audit(page, expected_ids: list[str]) -> list[dict]:
    raw = page.evaluate(
        """() => {
            const cards = [...document.querySelectorAll('.hand .card')];
            return cards.map((el, idx) => {
                const nameEl = el.querySelector('.s2-name');
                const descEl = el.querySelector('.s2-desc');
                const frameEl = el.querySelector('.s2-art-frame');
                const artEl = el.querySelector('img.s2-art');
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
                    naturalSize: artEl ? [artEl.naturalWidth, artEl.naturalHeight] : [0, 0],
                    isSpecialHolo: el.classList.contains('is-special-holo'),
                    holoNodes: el.querySelectorAll('.holo-gold-edge, .holo-foil, .holo-sheen').length,
                };
            });
        }"""
    )
    for idx, cid in enumerate(expected_ids):
        raw[idx]["card_id"] = cid
    return raw


def load_existing_audit() -> dict:
    if AUDIT_JSON.is_file():
        try:
            data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"viewport": "1600x960", "batches": {}}


def verify_batch(bname: str, jobs: list[dict], special_holo: set[str], page, console_errors: list[str], page_errors: list[str], http_errors: list[str]) -> dict | None:
    playable_ids = [
        j["card_id"] for j in jobs
        if not j["card_id"].startswith("major_") and (WEBP_43 / f"v5_43_{j['card_id']}.webp").is_file()
    ]
    if not playable_ids:
        print(f"[CAPTURE] {bname}: no playable generated WebP cards found, skipping.", flush=True)
        return None

    chunks = [playable_ids[i:i + 6] for i in range(0, len(playable_ids), 6)]
    tiles: dict[str, Image.Image] = {}
    table_img: Image.Image | None = None
    batch_records: list[dict] = []

    for c_idx, chunk in enumerate(chunks):
        wait_for_cards(page, chunk)
        dom = collect_dom_audit(page, chunk)
        for rec in dom:
            cid = rec["card_id"]
            assert rec["offsetW"] == 150 and rec["offsetH"] == 214, f"{bname}/{cid} size={rec['offsetW']}x{rec['offsetH']}"
            assert rec["artFrameH"] == 98, f"{bname}/{cid} artFrameH={rec['artFrameH']}"
            assert rec["descFontPx"] >= 10.0, f"{bname}/{cid} descFontPx={rec['descFontPx']}"
            assert rec["nameOverflow"] is False, f"{bname}/{cid} nameOverflow=True ({rec['name']})"
            assert rec["naturalSize"] == [480, 360], f"{bname}/{cid} naturalSize={rec['naturalSize']}"
            assert f"v5_43_{cid}.webp" in (rec["src"] or ""), f"{bname}/{cid} src={rec['src']}"
            exp_holo = cid in special_holo
            assert rec["isSpecialHolo"] is exp_holo, f"{bname}/{cid} isSpecialHolo={rec['isSpecialHolo']} expected={exp_holo}"
            if exp_holo:
                assert rec["holoNodes"] >= 3, f"{bname}/{cid} holoNodes={rec['holoNodes']}"
            batch_records.append(rec)

        if c_idx == 0:
            raw_shot = page.screenshot()
            table_img = Image.open(io.BytesIO(raw_shot)).convert("RGB").crop((0, 360, 1600, 960))

        page.add_style_tag(
            content=(
                ".hand { gap: 14px !important; align-items: flex-end !important; } "
                ".hand .card { transform: none !important; margin: 0 !important; transition: none !important; }"
            )
        )
        page.wait_for_timeout(80)
        loc = page.locator(".hand .card")
        for idx, cid in enumerate(chunk):
            tile_bytes = loc.nth(idx).screenshot()
            tiles[cid] = Image.open(io.BytesIO(tile_bytes)).convert("RGB")

    assert table_img is not None
    # Compose 150x214 live hand sheet for batch
    cols = 5 if len(playable_ids) <= 15 else 6
    rows = (len(playable_ids) + cols - 1) // cols
    tw, th = 150, 214
    col_gap = 128 if cols == 5 else 88
    row_gap = 32
    pad_x = (1600 - (cols * tw + (cols - 1) * col_gap)) // 2
    header_h = 84
    grid_top = header_h + table_img.height + 44
    cw = 1600
    ch = grid_top + rows * (th + 22 + row_gap) + 28

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(22)
    f_s = load_font(14)
    f_c = load_font(12)

    draw.text((28, 16), f"v5 方案 III · {bname} 实机手牌校验图（150×214 原尺寸 1:1 Chrome 实机渲染）", fill=(240, 212, 143), font=f_t)
    draw.text(
        (28, 48),
        f"共校验 {len(playable_ids)} 张牌桌卡 | 98px 画窗 · 10px 描边关键词 · 480×360 WebP · 0 控制台/HTTP 报错",
        fill=(178, 174, 160),
        font=f_s,
    )
    canvas.paste(table_img, (0, header_h))
    draw.rectangle([0, header_h, 1599, header_h + table_img.height - 1], outline=(64, 68, 86), width=1)
    draw.text((pad_x, grid_top - 26), "【150×214 原寸实机单卡全集】", fill=(136, 216, 244), font=f_s)

    for idx, cid in enumerate(playable_ids):
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (tw + col_gap)
        y = grid_top + row * (th + 22 + row_gap)
        draw.text((x, y), f"{idx+1:02d}. {cid}", fill=(224, 214, 184), font=f_c)
        canvas.paste(tiles[cid], (x, y + 18))

    out_sheet = CAPTURES_DIR / f"{bname}_实机手牌图.png"
    canvas.save(out_sheet, format="PNG")
    # Also save live table strip for consolidated summary
    table_out = CAPTURES_DIR / f"_{bname}_table_strip.png"
    table_img.save(table_out, format="PNG")
    print(f"[CAPTURE] Saved {out_sheet} ({canvas.size[0]}x{canvas.size[1]}), cards={len(playable_ids)}", flush=True)

    return {
        "cards_verified": len(playable_ids),
        "sheet_path": str(out_sheet),
        "table_strip_path": str(table_out),
        "records": batch_records,
    }


def compose_summary_tables(audit_data: dict) -> Path | None:
    batches = audit_data.get("batches", {})
    strips: list[tuple[str, Path]] = []
    for bname in ("B2", "B3", "B4", "B5", "B6", "B7", "B8"):
        binfo = batches.get(bname)
        if binfo and binfo.get("table_strip_path"):
            p = Path(binfo["table_strip_path"])
            if p.is_file():
                strips.append((bname, p))
    if not strips:
        return None

    strip_w, strip_h = 1600, 600
    header_h = 76
    block_h = 30 + strip_h + 16
    cw = 1640
    ch = header_h + len(strips) * block_h + 20
    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(22)
    f_s = load_font(14)

    total_cards = sum(b.get("cards_verified", 0) for b in batches.values())
    draw.text((20, 14), f"v5 方案 III · 全量牌桌 150×214 实机手牌汇总图（共核验 {total_cards} 张牌桌实机卡）", fill=(240, 212, 143), font=f_t)
    draw.text((20, 46), "每行展示各批首组 6 张 150×214 实机扇面手牌桌面（1600×960 桌面视口，0 报错）", fill=(178, 174, 160), font=f_s)

    for idx, (bname, sp) in enumerate(strips):
        y = header_h + idx * block_h
        cnt = batches[bname].get("cards_verified", 0)
        draw.text((20, y), f"{bname} 实机手牌桌（本批共 {cnt} 张牌桌卡通过 150×214 DOM + 图片校验）", fill=(136, 216, 244), font=f_s)
        im = Image.open(sp).convert("RGB")
        canvas.paste(im, (20, y + 24))
        draw.rectangle([20, y + 24, 20 + strip_w - 1, y + 24 + strip_h - 1], outline=(64, 68, 86), width=1)

    out_sum = CAPTURES_DIR / "Plan3_全量实机手牌汇总图.png"
    canvas.save(out_sum, format="PNG")
    print(f"[CAPTURE] Saved consolidated summary: {out_sum} ({canvas.size[0]}x{canvas.size[1]})", flush=True)
    return out_sum


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="ALL", help="Comma-separated batch names or ALL")
    args = parser.parse_args()

    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    all_batches = build_all_jobs()
    if args.batch.upper() == "ALL":
        selected = list(all_batches.keys())
    else:
        selected = [b.strip().upper() for b in args.batch.split(",") if b.strip()]

    special_holo = build_special_holo_set()
    audit_data = load_existing_audit()
    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXE)
        context = browser.new_context(viewport={"width": 1600, "height": 960}, device_scale_factor=1)
        page = context.new_page()
        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on("response", lambda res: http_errors.append(f"{res.status} {res.url}") if res.status >= 400 else None)

        for bname in selected:
            res = verify_batch(bname, all_batches[bname], special_holo, page, console_errors, page_errors, http_errors)
            if res is not None:
                audit_data.setdefault("batches", {})[bname] = res

        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not http_errors, f"HTTP errors: {http_errors}"

    audit_data["console_errors"] = console_errors
    audit_data["page_errors"] = page_errors
    audit_data["http_errors"] = http_errors
    sum_path = compose_summary_tables(audit_data)
    if sum_path:
        audit_data["summary_sheet"] = str(sum_path)

    AUDIT_JSON.write_text(json.dumps(audit_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[CAPTURE] Updated {AUDIT_JSON}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
