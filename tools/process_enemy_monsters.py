#!/usr/bin/env python3
"""
Post-Processor & Cutout Pipeline for 24 Enemy Monster Sprites.
Runs in SYSTEM python (uses PIL + numpy; rembg/cv2 are NOT used).

Pipeline:
1. Read raw 1:1 PNGs from 美术母版/敌人怪物立绘_v1/raw/<id>.png
2. Flood-fill exterior pure-white backdrop with morphological barrier closing (seals 1-2px ink gaps)
3. Flood-fill large enclosed pure-white interior gaps (arm/leg/ring cutouts) bounded by dark ink
4. Remove tiny detached stray specks (< 45 px) far from main silhouette
5. 1px edge trim + slight feather + #141918 edge color decontamination (eliminates white halo/fringe)
6. Tight crop -> bottom-center alignment -> pad to 512x512 transparent RGBA WebP
   under prototype/public/assets/enemies/<id>.webp
7. Assert all 24 WebPs exist, size == (512, 512), corners alpha == 0, occupancy in [22%, 78%]
8. Stitch all 24 transparent WebPs over #0c1211 obsidian background grid into
   美术母版/敌人怪物立绘_v1/2026-11-21_24敌人透明怪物立绘总览.png
"""

from __future__ import annotations

import argparse
from collections import deque
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_DIR = ROOT / "美术母版" / "敌人怪物立绘_v1"
RAW_DIR = OUT_DIR / "raw"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
WEBP_DIR = ROOT / "prototype" / "public" / "assets" / "enemies"
OVERVIEW_PATH = OUT_DIR / "2026-11-21_24敌人透明怪物立绘总览.png"
AUDIT_PATH = OUT_DIR / "enemy_monsters_cutout_audit.json"

TARGET_SIZE = 512
DECONTAM_RGB = np.array([20.0, 25.0, 24.0], dtype=np.float32)  # #141918
OBSIDIAN_BG = (12, 18, 17)  # #0c1211

MONSTER_ORDER = [
    # 3 Bosses
    ("act1_boss_death", "XIII 逆位死神", "boss", "cup"),
    ("act2_boss_tower", "XVI 逆位高塔", "boss", "wand"),
    ("act3_boss_world", "XXI 逆位世界", "boss", "coin"),
    # 9 Elites
    ("act1_elite_chariot", "逆位战车·脱缰", "elite", "cup"),
    ("act1_elite_emperor", "逆位皇帝·独断", "elite", "wand"),
    ("act1_elite_knight", "逆位骑士", "elite", "sword"),
    ("act2_elite_chariot", "逆位战车·狂奔", "elite", "cup"),
    ("act2_elite_emperor", "逆位皇帝·铁律", "elite", "wand"),
    ("act2_elite_queen", "逆位王后", "elite", "sword"),
    ("act3_elite_chariot", "逆位战车·失控", "elite", "cup"),
    ("act3_elite_emperor", "逆位皇帝·暴政", "elite", "wand"),
    ("act3_elite_king", "逆位国王", "elite", "sword"),
    # 12 Normals
    ("act1_norm_sword", "Act1 宝剑小怪", "normal", "sword"),
    ("act1_norm_cup", "Act1 圣杯小怪", "normal", "cup"),
    ("act1_norm_wand", "Act1 权杖小怪", "normal", "wand"),
    ("act1_norm_coin", "Act1 星币小怪", "normal", "coin"),
    ("act2_norm_sword", "Act2 宝剑小怪", "normal", "sword"),
    ("act2_norm_cup", "Act2 圣杯小怪", "normal", "cup"),
    ("act2_norm_wand", "Act2 权杖小怪", "normal", "wand"),
    ("act2_norm_coin", "Act2 星币小怪", "normal", "coin"),
    ("act3_norm_sword", "Act3 宝剑小怪", "normal", "sword"),
    ("act3_norm_cup", "Act3 圣杯小怪", "normal", "cup"),
    ("act3_norm_wand", "Act3 权杖小怪", "normal", "wand"),
    ("act3_norm_coin", "Act3 星币小怪", "normal", "coin"),
]

# Optional per-sprite tuning overrides if visual inspection requires adjustments
PER_SPRITE_OVERRIDES: dict[str, dict] = {
    "act1_norm_cup": {"keep_largest_only": True},
    "act2_norm_wand": {"keep_largest_only": True},
    "act3_norm_cup": {"keep_largest_only": True},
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


def flood_exterior_mask(passable: np.ndarray) -> np.ndarray:
    """Flood-fill from all 4 outer image borders across passable background pixels."""
    h, w = passable.shape
    bg = np.zeros((h, w), dtype=bool)
    bg[0, :] = passable[0, :]
    bg[-1, :] = passable[-1, :]
    bg[:, 0] |= passable[:, 0]
    bg[:, -1] |= passable[:, -1]

    while True:
        prev = bg.copy()
        bg[1:, :] |= bg[:-1, :] & passable[1:, :]
        bg[:-1, :] |= bg[1:, :] & passable[:-1, :]
        bg[:, 1:] |= bg[:, :-1] & passable[:, 1:]
        bg[:, :-1] |= bg[:, 1:] & passable[:, :-1]
        if np.array_equal(bg, prev):
            break
    return bg


def find_enclosed_holes(
    arr: np.ndarray,
    c_min: np.ndarray,
    c_max: np.ndarray,
    bg_ext: np.ndarray,
    min_hole_area: int = 8,
) -> np.ndarray:
    """Identify enclosed pure-white gaps inside limbs/rings/tatters while protecting shaded pale parts."""
    h, w = c_min.shape
    hole_cand = (c_min > 238.0) & ((c_max - c_min) < 18.0) & (~bg_ext)
    dark_ink = c_max < 115.0
    # Dilate dark_ink by 2px so AA grey transition pixels right against black outlines still count as dark-rimmed
    ink_halo = np.asarray(
        Image.fromarray(dark_ink.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(5)),
        dtype=np.uint8,
    ) > 127

    visited = np.zeros((h, w), dtype=bool)
    holes_mask = np.zeros((h, w), dtype=bool)

    ys_h, xs_h = np.where(hole_cand)
    for y_start, x_start in zip(ys_h.tolist(), xs_h.tolist()):
        if visited[y_start, x_start]:
            continue
        q = deque([(y_start, x_start)])
        visited[y_start, x_start] = True
        comp: list[tuple[int, int]] = [(y_start, x_start)]
        border_pts: set[tuple[int, int]] = set()
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w:
                    if not visited[ny, nx] and hole_cand[ny, nx]:
                        visited[ny, nx] = True
                        q.append((ny, nx))
                        comp.append((ny, nx))
                    elif not hole_cand[ny, nx] and not bg_ext[ny, nx]:
                        border_pts.add((ny, nx))

        if len(comp) < min_hole_area:
            continue

        # Verify the enclosed region is genuinely flat bright white and rimmed by dark ink (within 2px AA halo)
        comp_arr = np.array(comp, dtype=np.int32)
        vals = c_min[comp_arr[:, 0], comp_arr[:, 1]]
        if float(np.median(vals)) < 248.0:
            continue
        if border_pts:
            b_arr = np.array(list(border_pts), dtype=np.int32)
            ink_ratio = float(ink_halo[b_arr[:, 0], b_arr[:, 1]].mean())
            req_ink = 0.65 if len(comp) < 120 else 0.45
            if ink_ratio < req_ink:
                continue
        for cy, cx in comp:
            holes_mask[cy, cx] = True

    return holes_mask


def remove_stray_specks(
    fg_mask: np.ndarray,
    min_speck_area: int = 55,
    keep_largest_only: bool = False,
) -> tuple[np.ndarray, int]:
    """Remove tiny disconnected stray specks (or all non-main islands if keep_largest_only) cleanly."""
    h, w = fg_mask.shape
    visited = np.zeros((h, w), dtype=bool)
    comps: list[list[tuple[int, int]]] = []

    ys, xs = np.where(fg_mask)
    for y_start, x_start in zip(ys.tolist(), xs.tolist()):
        if visited[y_start, x_start]:
            continue
        q = deque([(y_start, x_start)])
        visited[y_start, x_start] = True
        comp = [(y_start, x_start)]
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and fg_mask[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
                    comp.append((ny, nx))
        comps.append(comp)

    clean = np.zeros((h, w), dtype=bool)
    removed_count = 0
    if not comps:
        return clean, 0

    largest_idx = max(range(len(comps)), key=lambda i: len(comps[i]))
    for idx, comp in enumerate(comps):
        keep = (idx == largest_idx) if keep_largest_only else (len(comp) >= min_speck_area)
        if keep:
            for cy, cx in comp:
                clean[cy, cx] = True
        else:
            removed_count += 1
    return clean, removed_count


def process_single_monster(mid: str, src_path: Path, out_webp: Path, out_png: Path) -> dict:
    cfg = PER_SPRITE_OVERRIDES.get(mid, {})
    im0 = Image.open(src_path).convert("RGB")
    norm_size = 1024
    if im0.size != (norm_size, norm_size):
        im = im0.resize((norm_size, norm_size), Image.Resampling.LANCZOS)
    else:
        im = im0

    arr = np.asarray(im, dtype=np.float32)
    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)

    white_thr = float(cfg.get("white_thr", 232.0))
    chroma_thr = float(cfg.get("chroma_thr", 24.0))
    white_cand = (c_min > white_thr) & ((c_max - c_min) < chroma_thr)

    # Seal 1-2px tiny ink gaps via morphological close on foreground barrier before exterior flood
    barrier_u8 = (~white_cand).astype(np.uint8) * 255
    barrier_closed = (
        Image.fromarray(barrier_u8, mode="L")
        .filter(ImageFilter.MaxFilter(5))
        .filter(ImageFilter.MinFilter(5))
    )
    closed_white = np.asarray(barrier_closed, dtype=np.uint8) < 128

    bg_ext = flood_exterior_mask(closed_white)
    # Absorb 1-2px bright anti-aliased fringe immediately bordering exterior white background
    aa_cand = (c_min > 205.0) & ((c_max - c_min) < 26.0)
    bg_expand1 = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand1) > 127) & aa_cand)

    # Flood enclosed pure-white gaps (between legs, inside rings/arms/tatters)
    holes_mask = find_enclosed_holes(
        arr,
        c_min,
        c_max,
        bg_ext,
        min_hole_area=int(cfg.get("min_hole_area", 8)),
    )

    bg_mask = bg_ext | holes_mask
    bg_expand_holes = Image.fromarray(bg_mask.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_mask = bg_mask | ((np.asarray(bg_expand_holes) > 127) & aa_cand)
    fg_raw = ~bg_mask
    fg_clean, specks_removed = remove_stray_specks(
        fg_raw,
        min_speck_area=int(cfg.get("min_speck_area", 55)),
        keep_largest_only=bool(cfg.get("keep_largest_only", False)),
    )

    fg_bin = fg_clean.astype(np.uint8) * 255
    # Trim 1px outer anti-aliasing fringe and feather gently for crisp cutout
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.85))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    # Dark #141918 edge color decontamination on semi-transparent boundary and pale 1px rim
    edge_blend = np.clip((0.96 - alpha) / 0.96, 0.0, 1.0) ** 1.15
    rgb = arr * (1.0 - edge_blend[..., None] * 0.92) + DECONTAM_RGB * (edge_blend[..., None] * 0.92)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise RuntimeError(f"{mid}: Foreground mask is empty!")

    y0, y1 = max(0, int(ys.min()) - 2), min(norm_size, int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(norm_size, int(xs.max()) + 3)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    # Scale with bottom-center alignment inside 512x512 preserving safe transparent margins
    max_w = int(cfg.get("max_w", 472))
    max_h = int(cfg.get("max_h", 468))
    bottom_margin = int(cfg.get("bottom_margin", 16))

    cw, ch = cropped.size
    scale = min(max_w / cw, max_h / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (TARGET_SIZE, TARGET_SIZE), (0, 0, 0, 0))
    px = (TARGET_SIZE - nw) // 2
    py = TARGET_SIZE - bottom_margin - nh
    if py < 12:
        py = max(8, (TARGET_SIZE - nh) // 2)
    canvas.paste(resized, (px, py))

    # Ensure outer 2px border is strictly alpha == 0
    out_arr = np.asarray(canvas).copy()
    out_arr[:2, :, 3] = 0
    out_arr[-2:, :, 3] = 0
    out_arr[:, :2, 3] = 0
    out_arr[:, -2:, 3] = 0
    final_im = Image.fromarray(out_arr, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=93, method=6)

    # Reload final WebP to verify actual encoded output metrics
    with Image.open(out_webp) as chk:
        chk_rgba = chk.convert("RGBA")
        w_arr = np.asarray(chk_rgba)
        w_alpha = w_arr[:, :, 3]
        corners = [
            int(w_alpha[0, 0]),
            int(w_alpha[0, -1]),
            int(w_alpha[-1, 0]),
            int(w_alpha[-1, -1]),
        ]
        occupancy = float((w_alpha > 16).mean())
        semitrans = (w_alpha > 16) & (w_alpha < 215)
        edge_luma = (
            float((0.299 * w_arr[:, :, 0] + 0.587 * w_arr[:, :, 1] + 0.114 * w_arr[:, :, 2])[semitrans].mean())
            if semitrans.any()
            else 0.0
        )
        white_edge_ratio = (
            float(((w_arr[:, :, 0] > 210) & (w_arr[:, :, 1] > 210) & (w_arr[:, :, 2] > 210) & semitrans).sum())
            / max(1, int(semitrans.sum()))
        )

        return {
            "id": mid,
            "size": list(chk_rgba.size),
            "mode": chk.mode,
            "bytes": out_webp.stat().st_size,
            "crop_box": [x0, y0, x1, y1],
            "placed_box": [px, py, px + nw, py + nh],
            "corners_alpha": corners,
            "occupancy": round(occupancy, 4),
            "occupancy_pct": round(occupancy * 100.0, 2),
            "specks_removed": specks_removed,
            "holes_pixels": int(holes_mask.sum()),
            "edge_mean_luma": round(edge_luma, 2),
            "white_edge_ratio": round(white_edge_ratio, 4),
            "webp_path": str(out_webp),
        }


def compose_overview_sheet(records: list[dict]) -> Path:
    cols = 6
    rows = (len(MONSTER_ORDER) + cols - 1) // cols
    tile_sz = 280
    hdr_h = 34
    cell_w, cell_h = tile_sz, tile_sz + hdr_h
    pad_x, pad_top, pad_bot = 32, 92, 32
    gap_x, gap_y = 18, 20

    w = pad_x * 2 + cols * cell_w + (cols - 1) * gap_x
    h = pad_top + rows * cell_h + (rows - 1) * gap_y + pad_bot

    sheet = Image.new("RGBA", (w, h), OBSIDIAN_BG + (255,))
    draw = ImageDraw.Draw(sheet)
    f_title = load_cjk_font(26)
    f_sub = load_cjk_font(15)
    f_lbl = load_cjk_font(13)

    rec_by_id = {r["id"]: r for r in records}
    ok_cnt = sum(1 for r in records if r["size"] == [512, 512] and max(r["corners_alpha"]) == 0 and 0.22 <= r["occupancy"] <= 0.78)
    draw.text(
        (pad_x, 20),
        "AI 塔罗尖塔 · 24 敌人透明立绘总览（黑曜深底 #0c1211 去白边核验）",
        fill=(242, 213, 144, 255),
        font=f_title,
    )
    draw.text(
        (pad_x, 56),
        f"实产 {len(records)}/24 张 512×512 RGBA WebP | 占比合格 {ok_cnt}/{len(records)} (目标 22%–78%) | 右下角标注占位占比与半透边缘亮度",
        fill=(182, 194, 189, 255),
        font=f_sub,
    )

    suit_colors = {
        "sword": (124, 212, 239, 255),
        "cup": (99, 216, 203, 255),
        "wand": (239, 160, 94, 255),
        "coin": (184, 204, 110, 255),
    }

    for idx, (mid, title, tier, suit) in enumerate(MONSTER_ORDER):
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (cell_w + gap_x)
        y = pad_top + row * (cell_h + gap_y)

        # Draw cell frame
        box_col = (214, 178, 103, 180) if tier == "boss" else ((150, 128, 92, 140) if tier == "elite" else (58, 76, 72, 160))
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], fill=(12, 18, 17, 255), outline=box_col, width=2 if tier == "boss" else 1)

        rec = rec_by_id.get(mid)
        lbl_col = suit_colors.get(suit, (230, 224, 210, 255))
        draw.text((x + 8, y + 7), f"{idx+1:02d}. {title} ({mid})", fill=lbl_col, font=f_lbl)

        webp_p = WEBP_DIR / f"{mid}.webp"
        if webp_p.is_file():
            with Image.open(webp_p) as sim:
                sprite = sim.convert("RGBA").resize((tile_sz - 8, tile_sz - 8), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sprite, (x + 4, y + hdr_h + 4))
        if rec:
            occ_ok = 0.22 <= rec["occupancy"] <= 0.78
            meta_col = (140, 224, 168, 255) if occ_ok else (246, 124, 114, 255)
            draw.text(
                (x + 8, y + cell_h - 20),
                f"occ {rec['occupancy_pct']:.1f}% | edgeY {rec['edge_mean_luma']:.0f}",
                fill=meta_col,
                font=f_lbl,
            )

    OVERVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OVERVIEW_PATH, format="PNG")
    return OVERVIEW_PATH


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--ids", default="", help="Optional comma-separated monster IDs to process")
    parser.add_argument("--partial-ok", action="store_true", help="Allow fewer than 24 sprites without assertion failure")
    args = parser.parse_args()

    selected = {x.strip() for x in args.ids.split(",") if x.strip()}
    targets = [m for m in MONSTER_ORDER if not selected or m[0] in selected]

    records: list[dict] = []
    failures: list[str] = []

    for mid, title, tier, suit in targets:
        src = RAW_DIR / f"{mid}.png"
        if not src.is_file():
            if args.partial_ok or selected:
                print(f"[SKIP missing raw] {mid}")
                continue
            failures.append(f"Missing raw PNG: {src}")
            continue
        out_webp = WEBP_DIR / f"{mid}.webp"
        out_png = CUTOUT_PNG_DIR / f"{mid}.png"
        rec = process_single_monster(mid, src, out_webp, out_png)
        records.append(rec)
        ok_size = rec["size"] == [512, 512]
        ok_corners = max(rec["corners_alpha"]) == 0
        ok_occ = 0.22 <= rec["occupancy"] <= 0.78
        flag = "OK" if (ok_size and ok_corners and ok_occ) else "WARN"
        print(
            f"[{flag}] {mid:20s} -> 512x512 WebP ({rec['bytes']//1024:3d} KB) | "
            f"occ={rec['occupancy_pct']:5.2f}% | corners={rec['corners_alpha']} | "
            f"edgeLuma={rec['edge_mean_luma']:5.1f} | specks={rec['specks_removed']} | holes={rec['holes_pixels']}"
        )
        if not ok_size:
            failures.append(f"{mid}: size {rec['size']} != [512, 512]")
        if not ok_corners:
            failures.append(f"{mid}: corners alpha {rec['corners_alpha']} != [0,0,0,0]")
        if not ok_occ:
            failures.append(f"{mid}: occupancy {rec['occupancy_pct']}% outside [22%, 78%]")

    if not selected and not args.partial_ok:
        assert len(records) == 24, f"Expected 24 processed WebPs, got {len(records)}"

    # Include all existing processed records if running subset or building sheet
    all_records = records
    if selected:
        all_records = []
        for mid, _, _, _ in MONSTER_ORDER:
            wp = WEBP_DIR / f"{mid}.webp"
            if wp.is_file():
                with Image.open(wp) as chk:
                    arr = np.asarray(chk.convert("RGBA"))
                    a = arr[:, :, 3]
                    occ = float((a > 16).mean())
                    semitrans = (a > 16) & (a < 215)
                    eluma = float((0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])[semitrans].mean()) if semitrans.any() else 0.0
                    all_records.append({
                        "id": mid,
                        "size": list(chk.size),
                        "corners_alpha": [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])],
                        "occupancy": round(occ, 4),
                        "occupancy_pct": round(occ * 100.0, 2),
                        "edge_mean_luma": round(eluma, 2),
                    })

    sheet_path = compose_overview_sheet(all_records)
    audit = {
        "total_processed": len(records),
        "failures": failures,
        "overview_sheet": str(sheet_path),
        "records": records,
    }
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[SHEET] {sheet_path}")
    print(f"[AUDIT] {AUDIT_PATH} | failures={len(failures)}")
    if failures and not args.partial_ok:
        for f in failures:
            print("  FAIL:", f)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
