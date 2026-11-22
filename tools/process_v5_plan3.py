#!/usr/bin/env python3
"""
v5 Plan III Post-Processor & Overview Sheet Composer.
Runs in SYSTEM python (uses PIL + numpy).
- Converts raw_v5_43/v5_43_<id>.png -> 800x600 master PNG (assets_v5_43/) + 480x360 WebP (prototype/public/assets/cards_v5_43/)
- Applies subtle_woodcut_obsidian_pull ONLY to A-tier woodcut cards (zero bottom fade, zero darkening on anime cards)
- Never overwrites cards_v5_test/ or formal prototype/public/assets/cards/
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan3_manifest import CHAR_REFS, ROOT, RWS_RAW, V5_DIR, build_all_jobs  # noqa: E402

RAW_43 = V5_DIR / "raw_v5_43"
ASSETS_43 = V5_DIR / "assets_v5_43"
WEBP_43 = ROOT / "prototype" / "public" / "assets" / "cards_v5_43"

MASTER_W, MASTER_H = 800, 600
WEBP_W, WEBP_H = 480, 360

WOODCUT_CATS = {"public_woodcut", "char_common_woodcut", "misc_woodcut"}

BORDER_COLORS = {
    "public_woodcut": ((240, 212, 143), (186, 152, 86)),
    "char_common_woodcut": ((166, 200, 224), (110, 142, 166)),
    "misc_woodcut": ((196, 182, 154), (144, 130, 104)),
    "anime_ult": ((124, 216, 245), (90, 188, 228)),
    "anime_legend": ((244, 194, 114), (218, 164, 72)),
}

OVERVIEW_FILENAMES = {
    "B2": "B2_宝剑14与DeepSeek大招总览.png",
    "B3": "B3_杯杖币余下30张总览.png",
    "B4": "B4_余下特殊牌14张总览.png",
    "B5": "B5_B7_角色普卡总览_B5.png",
    "B6": "B5_B7_角色普卡总览_B6.png",
    "B7": "B5_B7_角色普卡总览_B7.png",
    "B8": "B8_杂项与大阿卡纳总览.png",
}


def load_cjk_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def subtle_woodcut_obsidian_pull(im: Image.Image) -> Image.Image:
    """Light shadow-floor pull toward #090a10 for A-tier woodcut only; zero bottom fade."""
    arr = np.asarray(im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    weight = np.clip((24.0 - luma) / 24.0, 0.0, 1.0) * 0.45
    target = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    out = arr * (1.0 - weight[:, :, None]) + target[None, None, :] * weight[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def fit_tile(path: Path, tw: int, th: int, bg: tuple[int, int, int] = (14, 16, 24)) -> Image.Image:
    im = Image.open(path).convert("RGB")
    contained = ImageOps.contain(im, (tw, th), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (tw, th), bg)
    canvas.paste(contained, ((tw - contained.width) // 2, (th - contained.height) // 2))
    return canvas


def process_jobs(jobs: list[dict]) -> int:
    ASSETS_43.mkdir(parents=True, exist_ok=True)
    WEBP_43.mkdir(parents=True, exist_ok=True)
    count = 0
    for j in jobs:
        cid = j["card_id"]
        raw_p = RAW_43 / f"v5_43_{cid}.png"
        if not raw_p.is_file() or raw_p.stat().st_size < 10_000:
            continue
        src = Image.open(raw_p).convert("RGB")
        master = ImageOps.fit(src, (MASTER_W, MASTER_H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.48))
        if j["category"] in WOODCUT_CATS:
            master = subtle_woodcut_obsidian_pull(master)
        out_png = ASSETS_43 / f"v5_43_{cid}.png"
        out_webp = WEBP_43 / f"v5_43_{cid}.webp"
        master.save(out_png, format="PNG")
        master.resize((WEBP_W, WEBP_H), Image.Resampling.LANCZOS).save(
            out_webp, format="WEBP", quality=92, method=6
        )
        count += 1
    print(f"[POST] Processed {count}/{len(jobs)} cards -> assets_v5_43/ & cards_v5_43/", flush=True)
    return count


def get_compare_pairs(bname: str, existing_jobs: list[dict]) -> list[tuple[str, Path, Path]]:
    pairs: list[tuple[str, Path, Path]] = []
    by_id = {j["card_id"]: j for j in existing_jobs}
    if bname == "B2":
        check = [
            ("RWS01 vs 宝剑A", RWS_RAW / "Swords01.png", "sword_01"),
            ("RWS03 vs 宝剑3", RWS_RAW / "Swords03.png", "sword_03"),
            ("RWS06 vs 宝剑6", RWS_RAW / "Swords06.png", "sword_06"),
            ("RWS09 vs 宝剑9", RWS_RAW / "Swords09.png", "sword_09"),
            ("DeepSeek小 vs 大招", CHAR_REFS["deepseek"], "deepseek_c08"),
        ]
        for lbl, refp, cid in check:
            ap = ASSETS_43 / f"v5_43_{cid}.png"
            if refp.is_file() and ap.is_file():
                pairs.append((lbl, refp, ap))
    elif bname == "B4":
        for j in existing_jobs:
            cid = j["card_id"]
            ap = ASSETS_43 / f"v5_43_{cid}.png"
            if not ap.is_file():
                continue
            refp = j.get("extra_ref")
            if refp and Path(refp).is_file():
                pairs.append((f"{cid}", Path(refp), ap))
    elif bname == "B8":
        for j in existing_jobs:
            cid = j["card_id"]
            if cid.startswith("major_"):
                ap = ASSETS_43 / f"v5_43_{cid}.png"
                refp = j.get("extra_ref")
                if ap.is_file() and refp and Path(refp).is_file():
                    pairs.append((j["name"], Path(refp), ap))
    return pairs


def compose_batch_overview(bname: str, jobs: list[dict]) -> Path | None:
    existing = [j for j in jobs if (ASSETS_43 / f"v5_43_{j['card_id']}.png").is_file()]
    if not existing:
        print(f"[OVERVIEW] {bname}: no assets available, skipping.", flush=True)
        return None

    cols = 5 if len(existing) <= 15 else 6
    if bname == "B8":
        cols = 5
    rows = (len(existing) + cols - 1) // cols
    tw, th = (312, 234) if cols == 5 else (280, 210)
    col_gap, row_gap = 16, 22
    pad_x, top_y = 28, 84
    block_h = 24 + th

    grid_w = cols * tw + (cols - 1) * col_gap
    grid_h = rows * block_h + (rows - 1) * row_gap

    pairs = get_compare_pairs(bname, existing)
    comp_h = 0
    pair_cols = 5
    pair_rows = 0
    if pairs:
        pair_cols = min(len(pairs), 5) if bname in ("B2", "B8") else 7
        pair_rows = (len(pairs) + pair_cols - 1) // pair_cols
        comp_h = 44 + pair_rows * (22 + 150 + 16) + 20

    cw = pad_x * 2 + grid_w
    ch = top_y + grid_h + 28 + comp_h

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_cjk_font(22)
    f_s = load_cjk_font(14)
    f_c = load_cjk_font(12)

    titles = {
        "B2": "v5 方案 III · B2 总览：宝剑全套 14 张（原生 4:3 重绘）+ 小 DeepSeek 大招",
        "B3": "v5 方案 III · B3 总览：余下公共小阿卡纳 30 张（圣杯10 + 权杖10 + 星币10）",
        "B4": "v5 方案 III · B4 总览：余下 12 张角色稀有大招 + 皇帝/高塔正位传说",
        "B5": "v5 方案 III · B5 总览：角色普卡 Part 1（A 档纯器物木刻图腾 · 严禁人物）",
        "B6": "v5 方案 III · B6 总览：角色普卡 Part 2（A 档纯器物木刻图腾 · 严禁人物）",
        "B7": "v5 方案 III · B7 总览：角色普卡 Part 3（A 档纯器物木刻图腾 · 严禁人物）",
        "B8": "v5 方案 III · B8 总览：21 杂项木刻 + 10 大阿卡纳亮色二次元 + 4 旧版 c01 重绘",
    }
    draw.text((pad_x, 16), titles[bname], fill=(240, 212, 143), font=f_t)
    draw.text(
        (pad_x, 48),
        f"本批实产 {len(existing)}/{len(jobs)} 张 | 800x600 原生 4:3 无黑渐隐母版 | 仅渲染已通过或已产卡面",
        fill=(178, 174, 160),
        font=f_s,
    )

    for idx, j in enumerate(existing):
        cid = j["card_id"]
        fp = ASSETS_43 / f"v5_43_{cid}.png"
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (tw + col_gap)
        y = top_y + row * (block_h + row_gap)
        txt_col, box_col = BORDER_COLORS[j["category"]]
        label = f"{idx+1:02d}. {j['name']} ({cid})"
        draw.text((x + 2, y), label[:30], fill=txt_col, font=f_c)
        tile = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(tile, (x, y + 20))
        draw.rectangle([x, y + 20, x + tw - 1, y + 20 + th - 1], outline=box_col, width=2)

    if pairs:
        comp_top = top_y + grid_h + 24
        draw.line([(pad_x, comp_top - 10), (cw - pad_x, comp_top - 10)], fill=(54, 58, 76), width=1)
        draw.text((pad_x, comp_top), "【人设 / RWS 原画 并排核验对比】（左：参考图 ｜ 右：4:3 成品）", fill=(136, 216, 244), font=f_s)
        pair_gap = 12
        pair_w = (grid_w - (pair_cols - 1) * pair_gap) // pair_cols
        sub_w = (pair_w - 4) // 2
        sub_h = 150
        for idx, (lbl, refp, ap) in enumerate(pairs):
            pr = idx // pair_cols
            pc = idx % pair_cols
            px = pad_x + pc * (pair_w + pair_gap)
            py = comp_top + 28 + pr * (22 + sub_h + 16)
            draw.text((px + 2, py), lbl[:24], fill=(224, 218, 206), font=f_c)
            canvas.paste(fit_tile(refp, sub_w, sub_h), (px, py + 20))
            canvas.paste(fit_tile(ap, sub_w, sub_h), (px + sub_w + 4, py + 20))
            draw.rectangle([px, py + 20, px + sub_w - 1, py + 20 + sub_h - 1], outline=(98, 106, 130), width=1)
            draw.rectangle([px + sub_w + 4, py + 20, px + sub_w * 2 + 3, py + 20 + sub_h - 1], outline=(124, 216, 245), width=2)

    out_path = V5_DIR / OVERVIEW_FILENAMES[bname]
    canvas.save(out_path, format="PNG")
    print(f"[OVERVIEW] Saved {out_path} ({canvas.size[0]}x{canvas.size[1]})", flush=True)
    return out_path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="ALL", help="Comma-separated batch names or ALL")
    args = parser.parse_args()

    all_batches = build_all_jobs()
    if args.batch.upper() == "ALL":
        selected = list(all_batches.keys())
    else:
        selected = [b.strip().upper() for b in args.batch.split(",") if b.strip()]

    for bname in selected:
        jobs = all_batches[bname]
        process_jobs(jobs)
        compose_batch_overview(bname, jobs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
