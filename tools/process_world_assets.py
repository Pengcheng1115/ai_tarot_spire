#!/usr/bin/env python3
"""
Post-Processor, Cutout Pipeline & Contact Sheet Composer for 111 World Assets.
Runs in SYSTEM python (uses PIL + numpy).

Outputs:
- prototype/public/assets/arenas/*.webp (3, 1280x720 q=86)
- prototype/public/assets/map/star_chart_bg.webp (1280x720 q=86)
- prototype/public/assets/map/fate_card_{back,front}.webp (360x480 q=90)
- prototype/public/assets/map/node_*.webp (13, 256x256 RGBA transparent)
- prototype/public/assets/relics/*.webp (40, 256x256 RGBA transparent)
- prototype/public/assets/runes/*.webp (20, 256x256 RGBA transparent)
- prototype/public/assets/events/*.webp (32, 640x480 q=90)

Audit & 4 Dark-Backdrop (#0c1211) Contact Sheets under 美术母版/全美术补齐_v4/:
- world_assets_cutout_audit.json
- 2026-11-22_地图与战场美术总览.png
- 2026-11-22_40遗物铭章总览.png
- 2026-11-22_20占星符石总览.png
- 2026-11-22_32事件插画总览.png
"""

from __future__ import annotations

import argparse
from collections import deque
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "美术母版" / "全美术补齐_v4"
RAW_DIR = OUT_DIR / "raw"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
AUDIT_PATH = OUT_DIR / "world_assets_cutout_audit.json"

PUBLIC_ASSETS = ROOT / "prototype" / "public" / "assets"
ARENAS_DIR = PUBLIC_ASSETS / "arenas"
MAP_DIR = PUBLIC_ASSETS / "map"
RELICS_DIR = PUBLIC_ASSETS / "relics"
RUNES_DIR = PUBLIC_ASSETS / "runes"
EVENTS_DIR = PUBLIC_ASSETS / "events"

SHEET_MAP_ARENA = OUT_DIR / "2026-11-22_地图与战场美术总览.png"
SHEET_RELICS = OUT_DIR / "2026-11-22_40遗物铭章总览.png"
SHEET_RUNES = OUT_DIR / "2026-11-22_20占星符石总览.png"
SHEET_EVENTS = OUT_DIR / "2026-11-22_32事件插画总览.png"

ICON_SIZE = 256
DECONTAM_RGB = np.array([20.0, 25.0, 24.0], dtype=np.float32)  # #141918
OBSIDIAN_BG = (12, 18, 17)  # #0c1211

NODE_ORDER = [
    ("node_fight", "普通战斗"),
    ("node_elite", "精英战斗"),
    ("node_boss_1", "Act1 死神"),
    ("node_boss_2", "Act2 高塔"),
    ("node_boss_3", "Act3 世界"),
    ("node_mystery", "？ 帷幕"),
    ("node_campfire", "IX 篝火"),
    ("node_shop", "III 商店"),
    ("node_sun", "XIX 太阳"),
    ("node_temperance", "XIV 节制"),
    ("node_judgment", "XX 审判"),
    ("node_hanged", "XII 倒吊人"),
    ("node_altar", "V 祭坛"),
]

# Per-asset cutout tuning overrides if visual inspection reveals speckles or tight threshold needs
PER_ASSET_OVERRIDES: dict[str, dict] = {}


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
    c_min: np.ndarray,
    c_max: np.ndarray,
    bg_ext: np.ndarray,
    min_hole_area: int = 8,
) -> np.ndarray:
    h, w = c_min.shape
    hole_cand = (c_min > 236.0) & ((c_max - c_min) < 20.0) & (~bg_ext)
    dark_ink = c_max < 120.0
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
        comp_arr = np.array(comp, dtype=np.int32)
        vals = c_min[comp_arr[:, 0], comp_arr[:, 1]]
        if float(np.median(vals)) < 245.0:
            continue
        if border_pts:
            b_arr = np.array(list(border_pts), dtype=np.int32)
            ink_ratio = float(ink_halo[b_arr[:, 0], b_arr[:, 1]].mean())
            req_ink = 0.62 if len(comp) < 120 else 0.42
            if ink_ratio < req_ink:
                continue
        for cy, cx in comp:
            holes_mask[cy, cx] = True

    return holes_mask


def remove_stray_specks(
    fg_mask: np.ndarray,
    min_speck_area: int = 75,
    keep_largest_only: bool = False,
) -> tuple[np.ndarray, int]:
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


def process_cutout_icon(aid: str, src_path: Path, out_webp: Path, out_png: Path, subgroup: str) -> dict:
    cfg = PER_ASSET_OVERRIDES.get(aid, {})
    im0 = Image.open(src_path).convert("RGB")
    norm_size = 1024
    im = im0.resize((norm_size, norm_size), Image.Resampling.LANCZOS) if im0.size != (norm_size, norm_size) else im0

    arr = np.asarray(im, dtype=np.float32)
    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)

    white_thr = float(cfg.get("white_thr", 232.0))
    chroma_thr = float(cfg.get("chroma_thr", 24.0))
    white_cand = (c_min > white_thr) & ((c_max - c_min) < chroma_thr)

    barrier_u8 = (~white_cand).astype(np.uint8) * 255
    barrier_closed = (
        Image.fromarray(barrier_u8, mode="L")
        .filter(ImageFilter.MaxFilter(5))
        .filter(ImageFilter.MinFilter(5))
    )
    closed_white = np.asarray(barrier_closed, dtype=np.uint8) < 128

    bg_ext = flood_exterior_mask(closed_white)
    aa_cand = (c_min > 205.0) & ((c_max - c_min) < 26.0)
    bg_expand1 = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand1) > 127) & aa_cand)

    holes_mask = find_enclosed_holes(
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
        min_speck_area=int(cfg.get("min_speck_area", 75)),
        keep_largest_only=bool(cfg.get("keep_largest_only", False)),
    )

    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.8))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    edge_blend = np.clip((0.96 - alpha) / 0.96, 0.0, 1.0) ** 1.15
    rgb = arr * (1.0 - edge_blend[..., None] * 0.92) + DECONTAM_RGB * (edge_blend[..., None] * 0.92)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise RuntimeError(f"{aid}: Foreground mask is empty!")

    y0, y1 = max(0, int(ys.min()) - 2), min(norm_size, int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(norm_size, int(xs.max()) + 3)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    # Centered inside 256x256 with clean safe margin
    max_dim = int(cfg.get("max_dim", 226))
    cw, ch = cropped.size
    scale = min(max_dim / cw, max_dim / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    px = (ICON_SIZE - nw) // 2
    py = (ICON_SIZE - nh) // 2
    canvas.paste(resized, (px, py))

    out_arr = np.asarray(canvas).copy()
    out_arr[:2, :, 3] = 0
    out_arr[-2:, :, 3] = 0
    out_arr[:, :2, 3] = 0
    out_arr[:, -2:, 3] = 0
    final_im = Image.fromarray(out_arr, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=92, method=6)

    with Image.open(out_webp) as chk:
        chk_rgba = chk.convert("RGBA")
        w_arr = np.asarray(chk_rgba)
        w_alpha = w_arr[:, :, 3]
        corners = [int(w_alpha[0, 0]), int(w_alpha[0, -1]), int(w_alpha[-1, 0]), int(w_alpha[-1, -1])]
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
        "id": aid,
        "subgroup": subgroup,
        "size": list(chk_rgba.size),
        "mode": "RGBA",
        "bytes": out_webp.stat().st_size,
        "corners_alpha": corners,
        "occupancy": round(occupancy, 4),
        "occupancy_pct": round(occupancy * 100.0, 2),
        "specks_removed": specks_removed,
        "holes_pixels": int(holes_mask.sum()),
        "edge_mean_luma": round(edge_luma, 2),
        "white_edge_ratio": round(white_edge_ratio, 4),
        "webp_path": str(out_webp),
    }


def process_fullbleed_webp(aid: str, src_path: Path, out_webp: Path, size: tuple[int, int], quality: int, centering=(0.5, 0.5)) -> dict:
    im = Image.open(src_path).convert("RGB")
    fitted = ImageOps.fit(im, size, method=Image.Resampling.LANCZOS, centering=centering)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    fitted.save(out_webp, format="WEBP", quality=quality, method=6)
    with Image.open(out_webp) as chk:
        return {
            "id": aid,
            "size": list(chk.size),
            "bytes": out_webp.stat().st_size,
            "webp_path": str(out_webp),
        }


def compose_map_arena_sheet(cutout_by_id: dict[str, dict]) -> Path | None:
    top_items = [
        ("act1_arena", "Act 1 战场 (1280×720)", ARENAS_DIR / "act1_arena.webp", (416, 234)),
        ("act2_arena", "Act 2 战场 (1280×720)", ARENAS_DIR / "act2_arena.webp", (416, 234)),
        ("act3_arena", "Act 3 战场 (1280×720)", ARENAS_DIR / "act3_arena.webp", (416, 234)),
        ("star_chart_bg", "星图底板 (1280×720)", MAP_DIR / "star_chart_bg.webp", (416, 234)),
    ]
    fate_items = [
        ("fate_card_back", "命运翻牌背面 (360×480)", MAP_DIR / "fate_card_back.webp", (175, 234)),
        ("fate_card_front", "命运翻牌正面 (360×480)", MAP_DIR / "fate_card_front.webp", (175, 234)),
    ]
    have_any = any(p.is_file() for _, _, p, _ in top_items + fate_items) or any((MAP_DIR / f"{nid}.webp").is_file() for nid, _ in NODE_ORDER)
    if not have_any:
        return None

    w = 2160
    h = 1120
    sheet = Image.new("RGBA", (w, h), OBSIDIAN_BG + (255,))
    draw = ImageDraw.Draw(sheet)
    f_title = load_cjk_font(26)
    f_sub = load_cjk_font(15)
    f_lbl = load_cjk_font(13)

    draw.text((32, 20), "AI 塔罗尖塔 · 地图与战场美术总览（3 战场 + 1 星图底板 + 2 命运翻牌 + 13 节点徽章）", fill=(242, 213, 144, 255), font=f_title)
    draw.text((32, 56), "深底 #0c1211 实底核验：上方 16:9 战场/星图 + 3:4 命运双面牌，下方 13 枚 256×256 RGBA 透明节点徽章", fill=(182, 194, 189, 255), font=f_sub)

    x = 32
    y_top = 98
    for aid, title, wp, (tw, th) in top_items:
        draw.rectangle([x, y_top, x + tw + 8, y_top + th + 36], fill=(12, 18, 17, 255), outline=(140, 120, 82, 160), width=1)
        draw.text((x + 8, y_top + 6), f"{title} ({aid})", fill=(232, 214, 168, 255), font=f_lbl)
        if wp.is_file():
            with Image.open(wp) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x + 4, y_top + 30))
        x += tw + 20

    for aid, title, wp, (tw, th) in fate_items:
        draw.rectangle([x, y_top, x + tw + 8, y_top + th + 36], fill=(12, 18, 17, 255), outline=(180, 148, 92, 180), width=1)
        draw.text((x + 8, y_top + 6), title, fill=(232, 214, 168, 255), font=f_lbl)
        if wp.is_file():
            with Image.open(wp) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x + 4, y_top + 30))
        x += tw + 16

    # Bottom section: 13 node medallions (7 on row 1, 6 on row 2)
    draw.text((32, 398), "13 枚星图节点透明徽章（256×256 RGBA · #0c1211 去白边核验）", fill=(214, 178, 103, 255), font=f_sub)
    cols = 7
    tile = 276
    hdr_h = 30
    gap = 20
    y0 = 432
    for idx, (nid, ntitle) in enumerate(NODE_ORDER):
        col = idx % cols
        row = idx // cols
        cx = 32 + col * (tile + gap)
        cy = y0 + row * (tile + hdr_h + 20)
        draw.rectangle([cx, cy, cx + tile, cy + tile + hdr_h], fill=(12, 18, 17, 255), outline=(72, 92, 86, 180), width=1)
        draw.text((cx + 8, cy + 6), f"{idx+1:02d}. {ntitle} ({nid})", fill=(216, 224, 218, 255), font=f_lbl)
        wp = MAP_DIR / f"{nid}.webp"
        if wp.is_file():
            with Image.open(wp) as sim:
                icon = sim.convert("RGBA").resize((tile - 24, tile - 24), Image.Resampling.LANCZOS)
                sheet.alpha_composite(icon, (cx + 12, cy + hdr_h + 4))
        rec = cutout_by_id.get(nid)
        if rec:
            meta_col = (140, 224, 168, 255) if (max(rec["corners_alpha"]) == 0 and 0.18 <= rec["occupancy"] <= 0.82) else (246, 124, 114, 255)
            draw.text((cx + 8, cy + tile + hdr_h - 20), f"occ {rec['occupancy_pct']:.1f}% | edgeY {rec['edge_mean_luma']:.0f}", fill=meta_col, font=f_lbl)

    SHEET_MAP_ARENA.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET_MAP_ARENA, format="PNG")
    return SHEET_MAP_ARENA


def compose_icon_grid_sheet(
    items: list[tuple[str, str, str]],
    src_dir: Path,
    out_path: Path,
    title: str,
    subtitle: str,
    cutout_by_id: dict[str, dict],
    cols: int,
) -> Path | None:
    if not any((src_dir / f"{aid}.webp").is_file() for aid, _, _ in items):
        return None
    rows = (len(items) + cols - 1) // cols
    tile_sz = 230
    hdr_h = 30
    cell_w, cell_h = tile_sz, tile_sz + hdr_h
    pad_x, pad_top, pad_bot = 28, 92, 28
    gap_x, gap_y = 14, 16
    w = pad_x * 2 + cols * cell_w + (cols - 1) * gap_x
    h = pad_top + rows * cell_h + (rows - 1) * gap_y + pad_bot

    sheet = Image.new("RGBA", (w, h), OBSIDIAN_BG + (255,))
    draw = ImageDraw.Draw(sheet)
    f_title = load_cjk_font(25)
    f_sub = load_cjk_font(15)
    f_lbl = load_cjk_font(12)

    draw.text((pad_x, 20), title, fill=(242, 213, 144, 255), font=f_title)
    draw.text((pad_x, 54), subtitle, fill=(182, 194, 189, 255), font=f_sub)

    rarity_cols = {
        "common": (210, 204, 186, 255),
        "uncommon": (99, 216, 203, 255),
        "rare": (244, 168, 128, 255),
        "shop": (192, 164, 250, 255),
        "boss": (248, 194, 84, 255),
        "rune": (140, 218, 238, 255),
    }

    for idx, (aid, name, tag) in enumerate(items):
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (cell_w + gap_x)
        y = pad_top + row * (cell_h + gap_y)
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], fill=(12, 18, 17, 255), outline=(64, 82, 78, 170), width=1)
        draw.text((x + 6, y + 6), f"{idx+1:02d}. {name} ({tag})", fill=rarity_cols.get(tag, (224, 224, 212, 255)), font=f_lbl)
        wp = src_dir / f"{aid}.webp"
        if wp.is_file():
            with Image.open(wp) as sim:
                icon = sim.convert("RGBA").resize((tile_sz - 22, tile_sz - 22), Image.Resampling.LANCZOS)
                sheet.alpha_composite(icon, (x + 11, y + hdr_h + 2))
        rec = cutout_by_id.get(aid)
        if rec:
            ok = max(rec["corners_alpha"]) == 0 and 0.11 <= rec["occupancy"] <= 0.84
            mcol = (140, 224, 168, 255) if ok else (246, 124, 114, 255)
            draw.text((x + 6, y + cell_h - 18), f"occ {rec['occupancy_pct']:.1f}% | edgeY {rec['edge_mean_luma']:.0f}", fill=mcol, font=f_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path, format="PNG")
    return out_path


def compose_events_sheet(events: list[dict]) -> Path | None:
    if not any((EVENTS_DIR / f"{ev['id']}.webp").is_file() for ev in events):
        return None
    cols = 8
    rows = (len(events) + cols - 1) // cols
    tw, th = 264, 198
    hdr_h = 28
    cell_w, cell_h = tw, th + hdr_h
    pad_x, pad_top, pad_bot = 28, 92, 28
    gap_x, gap_y = 14, 16
    w = pad_x * 2 + cols * cell_w + (cols - 1) * gap_x
    h = pad_top + rows * cell_h + (rows - 1) * gap_y + pad_bot

    sheet = Image.new("RGB", (w, h), OBSIDIAN_BG)
    draw = ImageDraw.Draw(sheet)
    f_title = load_cjk_font(26)
    f_sub = load_cjk_font(15)
    f_lbl = load_cjk_font(12)

    draw.text((pad_x, 20), "AI 塔罗尖塔 · 32 事件 4:3 插画总览", fill=(242, 213, 144), font=f_title)
    draw.text((pad_x, 54), "全量 32 张 640×480 WebP 暗黑木刻/明暗对比事件插画（零边框/零文字/零拼贴核验）", fill=(182, 194, 189), font=f_sub)

    kind_cols = {
        "upright": (152, 224, 178),
        "reversed": (224, 146, 188),
        "cameo": (132, 212, 240),
        "main_only": (244, 206, 128),
    }

    for idx, ev in enumerate(events):
        eid = ev["id"]
        ekind = ev.get("kind", "upright")
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (cell_w + gap_x)
        y = pad_top + row * (cell_h + gap_y)
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], fill=(12, 18, 17), outline=(72, 92, 86), width=1)
        draw.text((x + 6, y + 6), f"{idx+1:02d}. {ev['name']} [{ekind}]", fill=kind_cols.get(ekind, (224, 224, 212)), font=f_lbl)
        wp = EVENTS_DIR / f"{eid}.webp"
        if wp.is_file():
            with Image.open(wp) as sim:
                sheet.paste(sim.convert("RGB").resize((tw - 4, th - 4), Image.Resampling.LANCZOS), (x + 2, y + hdr_h + 2))

    SHEET_EVENTS.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SHEET_EVENTS, format="PNG")
    return SHEET_EVENTS


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="ALL", help="Comma-separated batches: A, A2, A3, D, or ALL")
    parser.add_argument("--ids", default="", help="Optional comma-separated IDs")
    parser.add_argument("--partial-ok", action="store_true", help="Allow partial processing without asserting all 111")
    args = parser.parse_args()

    sel_batches = {x.strip().upper() for x in args.batch.split(",") if x.strip()}
    if "ALL" in sel_batches:
        sel_batches = {"A", "A2", "A3", "D"}
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()}

    relics = json.loads((DATA_DIR / "relics.json").read_text(encoding="utf-8"))
    runes = json.loads((DATA_DIR / "runes.json").read_text(encoding="utf-8"))
    events = json.loads((DATA_DIR / "events.json").read_text(encoding="utf-8"))

    cutout_records: list[dict] = []
    fullbleed_records: list[dict] = []
    failures: list[str] = []

    def want(aid: str, batch: str) -> bool:
        if sel_ids:
            return aid in sel_ids
        return batch in sel_batches

    # Batch A
    for aid, out_dir in [
        ("act1_arena", ARENAS_DIR),
        ("act2_arena", ARENAS_DIR),
        ("act3_arena", ARENAS_DIR),
        ("star_chart_bg", MAP_DIR),
    ]:
        if want(aid, "A"):
            src = RAW_DIR / f"{aid}.png"
            if src.is_file():
                rec = process_fullbleed_webp(aid, src, out_dir / f"{aid}.webp", (1280, 720), quality=86)
                fullbleed_records.append(rec)
                print(f"[OK A] {aid:18s} -> 1280x720 WebP ({rec['bytes']//1024:3d} KB)")
            elif not args.partial_ok and not sel_ids:
                failures.append(f"Missing raw {src}")

    # Batch A2
    for aid in ("fate_card_back", "fate_card_front"):
        if want(aid, "A2"):
            src = RAW_DIR / f"{aid}.png"
            if src.is_file():
                rec = process_fullbleed_webp(aid, src, MAP_DIR / f"{aid}.webp", (360, 480), quality=90)
                fullbleed_records.append(rec)
                print(f"[OK A2] {aid:17s} -> 360x480 WebP ({rec['bytes']//1024:3d} KB)")
            elif not args.partial_ok and not sel_ids:
                failures.append(f"Missing raw {src}")

    # Batch A3 (73 transparent cutouts)
    a3_targets: list[tuple[str, str, Path]] = []
    for nid, _ in NODE_ORDER:
        a3_targets.append((nid, "map_node", MAP_DIR / f"{nid}.webp"))
    for r in relics:
        a3_targets.append((r["id"], "relic", RELICS_DIR / f"{r['id']}.webp"))
    for u in runes:
        a3_targets.append((u["id"], "rune", RUNES_DIR / f"{u['id']}.webp"))

    for aid, subgroup, out_webp in a3_targets:
        if not want(aid, "A3"):
            continue
        src = RAW_DIR / f"{aid}.png"
        if not src.is_file():
            if not args.partial_ok and not sel_ids:
                failures.append(f"Missing raw {src}")
            continue
        rec = process_cutout_icon(aid, src, out_webp, CUTOUT_PNG_DIR / f"{aid}.png", subgroup=subgroup)
        cutout_records.append(rec)
        ok_size = rec["size"] == [256, 256]
        ok_corners = max(rec["corners_alpha"]) == 0
        ok_occ = 0.11 <= rec["occupancy"] <= 0.84
        flag = "OK" if (ok_size and ok_corners and ok_occ) else "WARN"
        print(
            f"[{flag} A3] {aid:26s} -> 256x256 RGBA ({rec['bytes']//1024:2d} KB) | "
            f"occ={rec['occupancy_pct']:5.1f}% | corners={rec['corners_alpha']} | "
            f"edgeY={rec['edge_mean_luma']:4.1f} | specks={rec['specks_removed']}"
        )
        if not ok_size:
            failures.append(f"{aid}: size {rec['size']} != [256,256]")
        if not ok_corners:
            failures.append(f"{aid}: corners_alpha {rec['corners_alpha']} != [0,0,0,0]")
        if not ok_occ:
            failures.append(f"{aid}: occupancy {rec['occupancy_pct']}% outside [11%, 84%]")

    # Batch D (32 events)
    for ev in events:
        eid = ev["id"]
        if not want(eid, "D"):
            continue
        src = RAW_DIR / f"{eid}.png"
        if src.is_file():
            rec = process_fullbleed_webp(eid, src, EVENTS_DIR / f"{eid}.webp", (640, 480), quality=90, centering=(0.5, 0.44))
            fullbleed_records.append(rec)
            print(f"[OK D] {eid:26s} -> 640x480 WebP ({rec['bytes']//1024:3d} KB)")
        elif not args.partial_ok and not sel_ids:
            failures.append(f"Missing raw {src}")

    # Load existing cutout audit records if running subset
    cutout_by_id: dict[str, dict] = {}
    for aid, subgroup, out_webp in a3_targets:
        rec = next((r for r in cutout_records if r["id"] == aid), None)
        if rec:
            cutout_by_id[aid] = rec
        elif out_webp.is_file():
            with Image.open(out_webp) as chk:
                arr = np.asarray(chk.convert("RGBA"))
                a = arr[:, :, 3]
                occ = float((a > 16).mean())
                semitrans = (a > 16) & (a < 215)
                eluma = float((0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])[semitrans].mean()) if semitrans.any() else 0.0
                cutout_by_id[aid] = {
                    "id": aid,
                    "subgroup": subgroup,
                    "size": list(chk.size),
                    "corners_alpha": [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])],
                    "occupancy": round(occ, 4),
                    "occupancy_pct": round(occ * 100.0, 2),
                    "edge_mean_luma": round(eluma, 2),
                }

    sheets = []
    if p1 := compose_map_arena_sheet(cutout_by_id):
        sheets.append(str(p1))
        print(f"[SHEET] {p1}")
    if p2 := compose_icon_grid_sheet(
        [(r["id"], r["name"], r["rarity"]) for r in relics],
        RELICS_DIR,
        SHEET_RELICS,
        "AI 塔罗尖塔 · 40 遗物铭章透明图标总览（#0c1211 去白边核验）",
        "40 枚 256×256 RGBA WebP | 按稀有度配色（common铜银 / uncommon青金 / rare赤金 / shop紫金 / boss熔金余烬）",
        cutout_by_id,
        cols=8,
    ):
        sheets.append(str(p2))
        print(f"[SHEET] {p2}")
    if p3 := compose_icon_grid_sheet(
        [(u["id"], u["name"], "rune") for u in runes],
        RUNES_DIR,
        SHEET_RUNES,
        "AI 塔罗尖塔 · 20 占星符石透明图标总览（#0c1211 去白边核验）",
        "20 枚 256×256 RGBA WebP | 黑曜石八角/菱形符石铭刻高辨识秘仪符纹",
        cutout_by_id,
        cols=5,
    ):
        sheets.append(str(p3))
        print(f"[SHEET] {p3}")
    if p4 := compose_events_sheet(events):
        sheets.append(str(p4))
        print(f"[SHEET] {p4}")

    all_cutouts = [cutout_by_id[aid] for aid, _, _ in a3_targets if aid in cutout_by_id]
    audit = {
        "cutout_total_audited": len(all_cutouts),
        "cutout_target": 73,
        "fullbleed_processed_this_run": len(fullbleed_records),
        "failures": failures,
        "sheets": sheets,
        "cutout_records": all_cutouts,
        "fullbleed_records": fullbleed_records,
    }
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[AUDIT] {AUDIT_PATH} | cutouts={len(all_cutouts)}/73 | failures={len(failures)}")
    if failures and not args.partial_ok:
        for f in failures:
            print("  FAIL:", f)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
