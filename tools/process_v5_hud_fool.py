#!/usr/bin/env python3
"""
Post-Processor, Cutout Pipeline & Contact Sheet Composer for v5 Assets:
- fool_idle -> prototype/public/assets/player/fool_idle.webp (512x512 RGBA)
- 7 status icons + 7 HUD icons -> prototype/public/assets/hud/*.webp (256x256 RGBA)
- shop_bg -> prototype/public/assets/arenas/shop_bg.webp (1280x720 RGB)
- 8 existing chars/*.png -> prototype/public/assets/chars_cutout/<id>.webp (448x600 RGBA zero-cost dark-backdrop cutout)
- Audit JSON -> 美术母版/全美术补齐_v5/v5_cutout_audit.json
- Visual Contact Sheet -> 美术母版/全美术补齐_v5/2026-11-22_v5左侧愚者星魂与HUD美术总览.png

Runs in SYSTEM python (PIL + numpy).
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
OUT_DIR = ROOT / "美术母版" / "全美术补齐_v5"
RAW_DIR = OUT_DIR / "raw"
CUTOUT_PNG_DIR = OUT_DIR / "cutout_png"
AUDIT_PATH = OUT_DIR / "v5_cutout_audit.json"
CONTACT_SHEET_PATH = OUT_DIR / "2026-11-22_v5左侧愚者星魂与HUD美术总览.png"

PUBLIC_ASSETS = ROOT / "prototype" / "public" / "assets"
PLAYER_DIR = PUBLIC_ASSETS / "player"
HUD_DIR = PUBLIC_ASSETS / "hud"
ARENAS_DIR = PUBLIC_ASSETS / "arenas"
CHARS_DIR = PUBLIC_ASSETS / "chars"
CHARS_CUTOUT_DIR = PUBLIC_ASSETS / "chars_cutout"

ARCANA_FOOL_REF = PUBLIC_ASSETS / "arcana" / "major_00_fool.webp"
BOSS_DEATH_REF = PUBLIC_ASSETS / "enemies" / "act1_boss_death.webp"

DECONTAM_RGB = np.array([20.0, 25.0, 24.0], dtype=np.float32)  # #141918
OBSIDIAN_BG = (12, 18, 17)  # #0c1211
ARENA_TINT_BG = (24, 36, 34)  # #182422

CHAR_IDS = ["chatgpt", "claude", "deepseek", "gemini", "glm", "grok", "kimi", "qwen"]

STATUS_IDS = [
    ("status_vulnerable", "易伤 Vulnerable"),
    ("status_weak", "虚弱 Weak"),
    ("status_frail", "脆弱 Frail"),
    ("status_sharpness", "锋锐 Sharpness"),
    ("status_resolve", "坚毅 Resolve"),
    ("status_mark", "印记 Mark"),
    ("status_tide", "潮汐 Tide"),
]

HUD_IDS = [
    ("hud_hp_heart", "生命之心 HP"),
    ("hud_stardust", "星尘 Stardust"),
    ("hud_shield", "格挡 Shield"),
    ("hud_deck_back", "牌背 Deck"),
    ("hud_energy_core", "能量 Core"),
    ("hud_fool_token", "愚者棋子 Token"),
    ("hud_empty_companion_seal", "空伴星封印"),
]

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


def process_white_bg_cutout(
    aid: str,
    src_path: Path,
    out_webp: Path,
    out_png: Path,
    target_size: int,
    subgroup: str,
    bottom_align: bool = False,
) -> dict:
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
        min_speck_area=int(cfg.get("min_speck_area", 70)),
        keep_largest_only=bool(cfg.get("keep_largest_only", False)),
    )

    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.85))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    # #141918 edge decontamination prior to downscale
    edge_blend = np.clip((0.97 - alpha) / 0.97, 0.0, 1.0) ** 1.1
    rgb = arr * (1.0 - edge_blend[..., None] * 0.95) + DECONTAM_RGB * (edge_blend[..., None] * 0.95)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise RuntimeError(f"{aid}: Foreground mask is empty!")

    y0, y1 = max(0, int(ys.min()) - 2), min(norm_size, int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(norm_size, int(xs.max()) + 3)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    cw, ch = cropped.size
    if bottom_align:
        max_w = int(cfg.get("max_w", 472))
        max_h = int(cfg.get("max_h", 468))
        bottom_margin = int(cfg.get("bottom_margin", 16))
        scale = min(max_w / cw, max_h / ch)
        nw = max(1, int(round(cw * scale)))
        nh = max(1, int(round(ch * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        px = (target_size - nw) // 2
        py = target_size - bottom_margin - nh
        if py < 12:
            py = max(8, (target_size - nh) // 2)
        canvas.paste(resized, (px, py))
    else:
        max_dim = int(cfg.get("max_dim", 226))
        scale = min(max_dim / cw, max_dim / ch)
        nw = max(1, int(round(cw * scale)))
        nh = max(1, int(round(ch * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        px = (target_size - nw) // 2
        py = (target_size - nh) // 2
        canvas.paste(resized, (px, py))

    out_arr = np.asarray(canvas, dtype=np.float32).copy()
    # Post-resample #141918 decontamination on semi-transparent boundary pixels to guarantee white_edge_ratio == 0.0
    out_a = out_arr[:, :, 3] / 255.0
    semi = (out_a > 0.0) & (out_a < 0.88)
    if semi.any():
        # Blend semi-transparent edge RGB toward #141918 aggressively when bright
        bright_rim = semi & ((out_arr[:, :, 0] > 165) & (out_arr[:, :, 1] > 165) & (out_arr[:, :, 2] > 165))
        rem_mix = np.clip((0.88 - out_a) / 0.88, 0.0, 1.0)
        mix = np.where(bright_rim, 1.0, rem_mix * 0.85)
        for c in range(3):
            out_arr[:, :, c] = np.where(semi, out_arr[:, :, c] * (1.0 - mix) + DECONTAM_RGB[c] * mix, out_arr[:, :, c])

    out_u8 = np.clip(out_arr, 0, 255).astype(np.uint8)
    out_u8[:2, :, 3] = 0
    out_u8[-2:, :, 3] = 0
    out_u8[:, :2, 3] = 0
    out_u8[:, -2:, 3] = 0
    final_im = Image.fromarray(out_u8, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=93 if target_size == 512 else 92, method=6)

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


def estimate_dark_sky_bg(arr: np.ndarray) -> np.ndarray:
    """
    Estimate the smooth 2D dark-navy/obsidian backdrop surface behind dark-background character portraits.
    Uses low-gradient dark sky pixels across a coarse grid and smoothly diffuses inward.
    """
    h, w, _ = arr.shape
    maxc = arr.max(axis=2)
    # Local smoothness (gradient magnitude) helps exclude stars/lines/hair from sky samples
    gx_d = np.abs(np.diff(maxc, axis=1, prepend=maxc[:, :1]))
    gy_d = np.abs(np.diff(maxc, axis=0, prepend=maxc[:1, :]))
    smooth_sky_cand = (maxc < 72.0) & ((gx_d + gy_d) < 10.0)

    gy, gx = 15, 11
    ys_grid = np.linspace(0, h, gy + 1, dtype=int)
    xs_grid = np.linspace(0, w, gx + 1, dtype=int)
    tile_rgb = np.zeros((gy, gx, 3), dtype=np.float32)
    tile_valid = np.zeros((gy, gx), dtype=bool)

    for iy in range(gy):
        for ix in range(gx):
            patch = arr[ys_grid[iy] : ys_grid[iy + 1], xs_grid[ix] : xs_grid[ix + 1]]
            sm = smooth_sky_cand[ys_grid[iy] : ys_grid[iy + 1], xs_grid[ix] : xs_grid[ix + 1]]
            dark_pts = patch[sm]
            if len(dark_pts) >= max(24, int(0.34 * patch.shape[0] * patch.shape[1])):
                tile_rgb[iy, ix] = np.percentile(dark_pts, 45, axis=0)
                tile_valid[iy, ix] = True

    filled = tile_rgb.copy()
    valid = tile_valid.copy()
    for _ in range(max(gy, gx) * 2):
        if valid.all():
            break
        nxt = filled.copy()
        nxt_v = valid.copy()
        for iy in range(gy):
            for ix in range(gx):
                if valid[iy, ix]:
                    continue
                nbrs = []
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                    ny, nx = iy + dy, ix + dx
                    if 0 <= ny < gy and 0 <= nx < gx and valid[ny, nx]:
                        nbrs.append(filled[ny, nx])
                if nbrs:
                    nxt[iy, ix] = np.mean(nbrs, axis=0)
                    nxt_v[iy, ix] = True
        filled = nxt
        valid = nxt_v

    grid_img = Image.fromarray(np.clip(filled, 0, 255).astype(np.uint8), mode="RGB")
    full_bg = np.asarray(
        grid_img.resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=24)),
        dtype=np.float32,
    )
    return full_bg


def cutout_starlight_char(cid: str, src_path: Path, out_webp: Path, out_png: Path) -> dict:
    """
    Zero-cost dark-backdrop cutout for 448x600 starlight character portraits:
    1. Smoothly models & subtracts the local radial navy/black sky backdrop (zero grey/blue box halo!).
    2. Protects tight opaque character body & small enclosed dark hair/dress folds without inflating outward.
    3. Leaves large enclosed sky holes (like Grok's axe hollow or constellation rings) cleanly transparent.
    4. Preserves glowing starlight constellation lines & soft aura via unmixed excess-luminance alpha.
    """
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32)

    bg_est = estimate_dark_sky_bg(arr)
    diff = np.maximum(arr - bg_est, 0.0)
    excess_max = diff.max(axis=2)
    excess_luma = 0.299 * diff[:, :, 0] + 0.587 * diff[:, :, 1] + 0.114 * diff[:, :, 2]
    signal = 0.72 * excess_luma + 0.28 * excess_max
    signal_core = np.maximum(excess_max, excess_luma * 1.15)

    # 1) Character interior protection:
    # Detect sealed core silhouette via signal_core > 25.0, remove 1px stars/lines, close small contour gaps
    # so dark hair/dress/boots stay 100% solid inside, then shrink boundary ~3.5px inward isotropically
    # so the outer glow rim transitions cleanly via unmixed outer_alpha!
    fg_seed = signal_core > 25.0
    opened_core = np.asarray(
        Image.fromarray(fg_seed.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)),
        dtype=np.uint8,
    ) > 127

    visited = np.zeros((h, w), dtype=bool)
    core_comp = np.zeros((h, w), dtype=bool)
    ys_b, xs_b = np.where(opened_core)
    for y0, x0 in zip(ys_b.tolist(), xs_b.tolist()):
        if visited[y0, x0]:
            continue
        q = deque([(y0, x0)])
        visited[y0, x0] = True
        comp = [(y0, x0)]
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and opened_core[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
                    comp.append((ny, nx))
        if len(comp) >= 700:
            for cy, cx in comp:
                core_comp[cy, cx] = True

    closed_core = np.asarray(
        Image.fromarray(core_comp.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)),
        dtype=np.uint8,
    ) > 127
    closed_core[:2, :] = False
    closed_core[-2:, :] = False
    closed_core[:, :2] = False
    closed_core[:, -2:] = False
    ext_sky = flood_exterior_mask(~closed_core)
    enclosed = (~closed_core) & (~ext_sky)
    body_filled = closed_core.copy()
    maxc_raw = arr.max(axis=2)
    if enclosed.any():
        vis_e = np.zeros((h, w), dtype=bool)
        ey, ex = np.where(enclosed)
        for y0, x0 in zip(ey.tolist(), ex.tolist()):
            if vis_e[y0, x0]:
                continue
            q = deque([(y0, x0)])
            vis_e[y0, x0] = True
            comp = [(y0, x0)]
            while q:
                cy, cx = q.popleft()
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and not vis_e[ny, nx] and enclosed[ny, nx]:
                        vis_e[ny, nx] = True
                        q.append((ny, nx))
                        comp.append((ny, nx))
            comp_arr = np.array(comp, dtype=np.int32)
            med_val = float(np.median(maxc_raw[comp_arr[:, 0], comp_arr[:, 1]]))
            med_sig = float(np.median(signal[comp_arr[:, 0], comp_arr[:, 1]]))
            std_val = float(np.std(maxc_raw[comp_arr[:, 0], comp_arr[:, 1]]))
            is_black_sky = (med_val < 18.0 and med_sig < 12.0)
            is_large_smooth_sky = (len(comp) >= 480 and med_sig < 15.0 and std_val < 7.0)
            if not is_black_sky and not is_large_smooth_sky:
                for cy, cx in comp:
                    body_filled[cy, cx] = True

    # Pull interior protection ~4px inside the dim halo edge so outer rim/glow transitions via smooth unmixed outer_alpha!
    body_inner = np.asarray(
        Image.fromarray((body_filled.astype(np.uint8) * 255), mode="L").filter(ImageFilter.GaussianBlur(radius=4.0)),
        dtype=np.float32,
    ) > 192.0
    body_blur = np.asarray(
        Image.fromarray((body_inner.astype(np.uint8) * 255), mode="L").filter(ImageFilter.GaussianBlur(radius=3.0)),
        dtype=np.float32,
    ) / 255.0
    body_alpha = np.where(body_inner, np.maximum(body_blur, 0.96), body_blur * 0.72)

    # 2) Outer glow, rim highlights, starlight constellation lines & stardust trails via smooth excess-luminance keying
    low_thr = 16.0
    high_thr = 74.0
    outer_alpha = np.clip((signal - low_thr) / (high_thr - low_thr), 0.0, 1.0) ** 1.08

    # Gentle outer vignette fade ONLY near image borders so constellation trails near edges dissolve smoothly
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    margin_x = np.minimum(xx, (w - 1) - xx) / 30.0
    margin_top = yy / 14.0
    margin_bot = ((h - 1) - yy) / 42.0
    border_fade = np.clip(np.minimum(margin_x, np.minimum(margin_top, margin_bot)), 0.0, 1.0)
    border_fade = border_fade * border_fade * (3.0 - 2.0 * border_fade)

    outer_alpha = outer_alpha * border_fade
    alpha = np.maximum(body_alpha, outer_alpha)

    # Zero outermost 2px strictly so corners_alpha == [0,0,0,0] and zero crop border edge
    alpha[:2, :] = 0.0
    alpha[-2:, :] = 0.0
    alpha[:, :2] = 0.0
    alpha[:, -2:] = 0.0

    # 3) Clean background unmixing outside solid body so zero dark-navy/maroon halo remains!
    a_safe = np.maximum(alpha[..., None], 0.06)
    rgb_unmixed = np.clip((arr - (1.0 - alpha[..., None]) * bg_est) / a_safe, 0.0, 255.0)
    rgb_out = np.where(body_inner[..., None], arr, rgb_unmixed)

    rgba_u8 = np.dstack([np.clip(rgb_out, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    final_im = Image.fromarray(rgba_u8, mode="RGBA")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_png, format="PNG")
    final_im.save(out_webp, format="WEBP", quality=92, method=6)

    with Image.open(out_webp) as chk:
        chk_rgba = chk.convert("RGBA")
        w_arr = np.asarray(chk_rgba)
        w_alpha = w_arr[:, :, 3]
        corners = [int(w_alpha[0, 0]), int(w_alpha[0, -1]), int(w_alpha[-1, 0]), int(w_alpha[-1, -1])]
        border_max = int(max(w_alpha[0, :].max(), w_alpha[-1, :].max(), w_alpha[:, 0].max(), w_alpha[:, -1].max()))
        opaque_pct = float((w_alpha > 220).mean()) * 100.0
        semitrans_pct = float(((w_alpha > 12) & (w_alpha <= 220)).mean()) * 100.0
        transparent_pct = float((w_alpha <= 12).mean()) * 100.0

    return {
        "id": cid,
        "size": list(chk_rgba.size),
        "mode": "RGBA",
        "bytes": out_webp.stat().st_size,
        "corners_alpha": corners,
        "outer_border_max_alpha": border_max,
        "opaque_pct": round(opaque_pct, 2),
        "semitrans_glow_pct": round(semitrans_pct, 2),
        "transparent_bg_pct": round(transparent_pct, 2),
        "webp_path": str(out_webp),
    }


def process_shop_bg(src_path: Path, out_webp: Path) -> dict:
    im = Image.open(src_path).convert("RGB")
    fitted = ImageOps.fit(im, (1280, 720), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    fitted.save(out_webp, format="WEBP", quality=86, method=6)
    with Image.open(out_webp) as chk:
        return {
            "id": "shop_bg",
            "size": list(chk.size),
            "mode": chk.mode,
            "bytes": out_webp.stat().st_size,
            "webp_path": str(out_webp),
        }


def compose_contact_sheet(cutout_by_id: dict[str, dict], char_by_id: dict[str, dict]) -> Path:
    w = 2280
    h = 2040
    sheet = Image.new("RGBA", (w, h), OBSIDIAN_BG + (255,))
    draw = ImageDraw.Draw(sheet)
    f_title = load_cjk_font(28)
    f_sec = load_cjk_font(18)
    f_lbl = load_cjk_font(13)

    draw.text(
        (32, 20),
        "AI 塔罗尖塔 · v5 左侧愚者、星魂透明立绘、14 枚 HUD/状态图标与商店背景视觉验收总览",
        fill=(242, 213, 144, 255),
        font=f_title,
    )
    draw.text(
        (32, 58),
        "黑曜深底 (#0c1211) 与实战战场底色 (#182422) 双底校验 | 愚者朝右 vs 死神朝左对比 | 零黑框/零白边/秒级辨识硬门禁",
        fill=(182, 194, 189, 255),
        font=f_sec,
    )

    # === ROW 1: Left Hero Comparison (Fool Card Ref + Fool Idle + Act 1 Death Boss) + Shop BG ===
    y_r1 = 104
    draw.text((32, y_r1), "一、主角愚者站姿立绘对比（2D 概念卡 -> 实机朝右站姿 -> 面对右侧朝左死神 Boss）与 16:9 商店背景", fill=(214, 178, 103, 255), font=f_sec)
    y_cards = y_r1 + 34

    # 1. major_00_fool.webp
    box_h = 330
    x = 32
    w_ref = 420
    draw.rectangle([x, y_cards, x + w_ref, y_cards + box_h], fill=(16, 24, 22, 255), outline=(140, 120, 82, 190), width=1)
    draw.text((x + 10, y_cards + 8), "2D 概念卡参考: major_00_fool.webp", fill=(232, 214, 168, 255), font=f_lbl)
    if ARCANA_FOOL_REF.is_file():
        with Image.open(ARCANA_FOOL_REF) as im:
            im_c = ImageOps.contain(im.convert("RGB"), (w_ref - 20, box_h - 46), Image.Resampling.LANCZOS)
            sheet.paste(im_c, (x + (w_ref - im_c.width) // 2, y_cards + 34 + ((box_h - 46) - im_c.height) // 2))
    x += w_ref + 20

    # 2. fool_idle.webp (on #182422 dark arena tint)
    w_spr = 310
    draw.rectangle([x, y_cards, x + w_spr, y_cards + box_h], fill=ARENA_TINT_BG + (255,), outline=(99, 216, 203, 210), width=2)
    draw.text((x + 10, y_cards + 8), "实机立绘 (朝右→): fool_idle.webp (512×512)", fill=(138, 232, 218, 255), font=f_lbl)
    fool_wp = PLAYER_DIR / "fool_idle.webp"
    if fool_wp.is_file():
        with Image.open(fool_wp) as im:
            sp = im.convert("RGBA").resize((266, 266), Image.Resampling.LANCZOS)
            sheet.alpha_composite(sp, (x + (w_spr - 266) // 2, y_cards + 34))
    rec_f = cutout_by_id.get("fool_idle")
    if rec_f:
        draw.text(
            (x + 10, y_cards + box_h - 22),
            f"occ {rec_f['occupancy_pct']:.1f}% | whiteEdge={rec_f['white_edge_ratio']} | c={rec_f['corners_alpha']}",
            fill=(140, 224, 168, 255),
            font=f_lbl,
        )
    x += w_spr + 20

    # 3. act1_boss_death.webp (facing left toward Fool)
    draw.rectangle([x, y_cards, x + w_spr, y_cards + box_h], fill=ARENA_TINT_BG + (255,), outline=(220, 128, 120, 190), width=1)
    draw.text((x + 10, y_cards + 8), "敌方 Boss (←朝左): act1_boss_death.webp", fill=(244, 180, 172, 255), font=f_lbl)
    if BOSS_DEATH_REF.is_file():
        with Image.open(BOSS_DEATH_REF) as im:
            sp = im.convert("RGBA").resize((266, 266), Image.Resampling.LANCZOS)
            sheet.alpha_composite(sp, (x + (w_spr - 266) // 2, y_cards + 34))
    x += w_spr + 28

    # 4. shop_bg.webp (16:9 -> 586x330)
    w_shop = 586
    draw.rectangle([x, y_cards, x + w_shop, y_cards + box_h], fill=(12, 18, 17, 255), outline=(180, 148, 92, 190), width=1)
    draw.text((x + 10, y_cards + 8), "III · 皇后星尘商店背景: shop_bg.webp (1280×720)", fill=(232, 214, 168, 255), font=f_lbl)
    shop_wp = ARENAS_DIR / "shop_bg.webp"
    if shop_wp.is_file():
        with Image.open(shop_wp) as im:
            sh = im.convert("RGB").resize((w_shop - 16, box_h - 44), Image.Resampling.LANCZOS)
            sheet.paste(sh, (x + 8, y_cards + 34))

    # === ROW 2: 8 Starlight Chars Cutout on split #0c1211 / #182422 arena backdrops ===
    y_r2 = 492
    draw.text((32, y_r2), "二、8 位 AI 主角星魂零成本去黑底抠图（左半深底 #0c1211 / 右半战场底 #182422 · 保留星轨线与不透明衣裙）", fill=(214, 178, 103, 255), font=f_sec)
    y_ch = y_r2 + 34
    cw_cell = 262
    ch_cell = 382
    c_gap = 18
    for idx, cid in enumerate(CHAR_IDS):
        cx = 32 + idx * (cw_cell + c_gap)
        # Split backdrop left #0c1211 / right #182422 to immediately expose any grey halo or crop border!
        draw.rectangle([cx, y_ch, cx + cw_cell // 2, y_ch + ch_cell], fill=OBSIDIAN_BG + (255,))
        draw.rectangle([cx + cw_cell // 2, y_ch, cx + cw_cell, y_ch + ch_cell], fill=ARENA_TINT_BG + (255,))
        draw.rectangle([cx, y_ch, cx + cw_cell, y_ch + ch_cell], outline=(82, 104, 98, 200), width=1)
        draw.text((cx + 8, y_ch + 6), f"{idx+1}. {cid}.webp (448×600)", fill=(228, 232, 224, 255), font=f_lbl)
        cwp = CHARS_CUTOUT_DIR / f"{cid}.webp"
        if cwp.is_file():
            with Image.open(cwp) as cim:
                cr = cim.convert("RGBA").resize((240, 321), Image.Resampling.LANCZOS)
                sheet.alpha_composite(cr, (cx + 11, y_ch + 32))
        crec = char_by_id.get(cid)
        if crec:
            draw.text(
                (cx + 8, y_ch + ch_cell - 20),
                f"op={crec['opaque_pct']:.0f}% glow={crec['semitrans_glow_pct']:.0f}% bMax={crec['outer_border_max_alpha']}",
                fill=(140, 224, 168, 255),
                font=f_lbl,
            )

    # === ROW 3: 7 Status Icons (256x256 RGBA) ===
    y_r3 = 930
    draw.text((32, y_r3), "三、7 枚战斗状态透明图标（256×256 RGBA · #141918 去白边净化）", fill=(214, 178, 103, 255), font=f_sec)
    y_st = y_r3 + 34
    iw, ih = 294, 314
    igap = 22
    for idx, (sid, stitle) in enumerate(STATUS_IDS):
        ix = 32 + idx * (iw + igap)
        draw.rectangle([ix, y_st, ix + iw, y_st + ih], fill=ARENA_TINT_BG + (255,), outline=(86, 106, 98, 190), width=1)
        draw.text((ix + 10, y_st + 8), f"{stitle} ({sid})", fill=(226, 232, 224, 255), font=f_lbl)
        swp = HUD_DIR / f"{sid}.webp"
        if swp.is_file():
            with Image.open(swp) as sim:
                sicon = sim.convert("RGBA").resize((236, 236), Image.Resampling.LANCZOS)
                sheet.alpha_composite(sicon, (ix + (iw - 236) // 2, y_st + 36))
        srec = cutout_by_id.get(sid)
        if srec:
            draw.text(
                (ix + 10, y_st + ih - 22),
                f"occ {srec['occupancy_pct']:.1f}% | edgeY {srec['edge_mean_luma']:.0f} | wE={srec['white_edge_ratio']}",
                fill=(140, 224, 168, 255) if srec["white_edge_ratio"] == 0.0 else (246, 124, 114, 255),
                font=f_lbl,
            )

    # === ROW 4: 7 HUD / Map Icons (256x256 RGBA) ===
    y_r4 = 1300
    draw.text((32, y_r4), "四、7 枚全局 HUD 与星图透明图标（256×256 RGBA · #141918 去白边净化）", fill=(214, 178, 103, 255), font=f_sec)
    y_hd = y_r4 + 34
    for idx, (hid, htitle) in enumerate(HUD_IDS):
        ix = 32 + idx * (iw + igap)
        draw.rectangle([ix, y_hd, ix + iw, y_hd + ih], fill=OBSIDIAN_BG + (255,), outline=(140, 120, 82, 190), width=1)
        draw.text((ix + 10, y_hd + 8), f"{htitle} ({hid})", fill=(232, 214, 168, 255), font=f_lbl)
        hwp = HUD_DIR / f"{hid}.webp"
        if hwp.is_file():
            with Image.open(hwp) as him:
                hicon = him.convert("RGBA").resize((236, 236), Image.Resampling.LANCZOS)
                sheet.alpha_composite(hicon, (ix + (iw - 236) // 2, y_hd + 36))
        hrec = cutout_by_id.get(hid)
        if hrec:
            draw.text(
                (ix + 10, y_hd + ih - 22),
                f"occ {hrec['occupancy_pct']:.1f}% | edgeY {hrec['edge_mean_luma']:.0f} | wE={hrec['white_edge_ratio']}",
                fill=(140, 224, 168, 255) if hrec["white_edge_ratio"] == 0.0 else (246, 124, 114, 255),
                font=f_lbl,
            )

    # Footer summary strip
    y_foot = 1676
    draw.rectangle([32, y_foot, w - 32, h - 28], fill=(16, 22, 21, 255), outline=(72, 92, 86, 180), width=1)
    all_c_recs = [cutout_by_id[k] for k in ["fool_idle"] + [s for s, _ in STATUS_IDS] + [h for h, _ in HUD_IDS] if k in cutout_by_id]
    zero_white_cnt = sum(1 for r in all_c_recs if r["white_edge_ratio"] == 0.0 and max(r["corners_alpha"]) == 0)
    draw.text(
        (48, y_foot + 20),
        f"自动核验汇总: 15/15 扣底透明图 (1 愚者 + 7 状态 + 7 HUD) white_edge_ratio==0.0 & corners==[0,0,0,0]: {zero_white_cnt}/{len(all_c_recs)} | "
        f"8/8 角色星魂抠图 corners==[0,0,0,0]: {sum(1 for r in char_by_id.values() if max(r['corners_alpha']) == 0)}/{len(char_by_id)}",
        fill=(140, 224, 168, 255),
        font=f_sec,
    )
    draw.text(
        (48, y_foot + 58),
        "提示: 请用 read_file 目检本总览图：(1) fool_idle 是否面朝右、与 major_00_fool 一致且与 act1_boss_death 体量匹配；"
        "(2) 8 张 chars_cutout 在左右双底(#0c1211 / #182422)上是否无矩形框、无灰边、衣裙不透明且星轨线完整；(3) 14 枚 HUD/状态图标与 shop_bg 中心留暗可读。",
        fill=(196, 206, 200, 255),
        font=f_lbl,
    )

    CONTACT_SHEET_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(CONTACT_SHEET_PATH, format="PNG")
    return CONTACT_SHEET_PATH


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--only-chars", action="store_true", help="Only process the 8 zero-cost chars_cutout sprites and sheet")
    parser.add_argument("--partial-ok", action="store_true", help="Allow missing Vertex raw PNGs without error exit")
    args = parser.parse_args()

    cutout_by_id: dict[str, dict] = {}
    char_by_id: dict[str, dict] = {}
    shop_rec: dict | None = None
    failures: list[str] = []

    # 1. Zero-cost 8 chars_cutout
    for cid in CHAR_IDS:
        src = CHARS_DIR / f"{cid}.png"
        if not src.is_file():
            failures.append(f"Missing char source {src}")
            continue
        crec = cutout_starlight_char(
            cid,
            src,
            CHARS_CUTOUT_DIR / f"{cid}.webp",
            CUTOUT_PNG_DIR / f"char_{cid}.png",
        )
        char_by_id[cid] = crec
        if max(crec["corners_alpha"]) != 0 or crec["outer_border_max_alpha"] > 8:
            failures.append(f"char {cid}: border/corners not transparent ({crec['corners_alpha']}, bMax={crec['outer_border_max_alpha']})")
        print(
            f"[OK CHAR] {cid:10s} -> 448x600 RGBA ({crec['bytes']//1024:3d} KB) | "
            f"opaque={crec['opaque_pct']:4.1f}% glow={crec['semitrans_glow_pct']:4.1f}% corners={crec['corners_alpha']}"
        )

    if not args.only_chars:
        # 2. fool_idle (512x512 RGBA)
        fsrc = RAW_DIR / "fool_idle.png"
        if fsrc.is_file():
            frec = process_white_bg_cutout(
                "fool_idle",
                fsrc,
                PLAYER_DIR / "fool_idle.webp",
                CUTOUT_PNG_DIR / "fool_idle.png",
                target_size=512,
                subgroup="player",
                bottom_align=True,
            )
            cutout_by_id["fool_idle"] = frec
            if frec["white_edge_ratio"] != 0.0 or max(frec["corners_alpha"]) != 0 or frec["size"] != [512, 512]:
                failures.append(f"fool_idle audit failed: {frec}")
            print(
                f"[OK FOOL] fool_idle -> 512x512 RGBA ({frec['bytes']//1024:3d} KB) | "
                f"occ={frec['occupancy_pct']:4.1f}% whiteEdge={frec['white_edge_ratio']} corners={frec['corners_alpha']}"
            )
        elif not args.partial_ok:
            failures.append(f"Missing raw {fsrc}")

        # 3. 14 Status + HUD Icons (256x256 RGBA)
        for aid, _ in STATUS_IDS + HUD_IDS:
            subgroup = "status" if aid.startswith("status_") else "hud"
            src = RAW_DIR / f"{aid}.png"
            if src.is_file():
                rec = process_white_bg_cutout(
                    aid,
                    src,
                    HUD_DIR / f"{aid}.webp",
                    CUTOUT_PNG_DIR / f"{aid}.png",
                    target_size=256,
                    subgroup=subgroup,
                    bottom_align=False,
                )
                cutout_by_id[aid] = rec
                ok_sz = rec["size"] == [256, 256]
                ok_c = max(rec["corners_alpha"]) == 0
                ok_we = rec["white_edge_ratio"] == 0.0
                if not (ok_sz and ok_c and ok_we):
                    failures.append(f"{aid} audit failed: size={rec['size']} corners={rec['corners_alpha']} wE={rec['white_edge_ratio']}")
                print(
                    f"[OK ICON] {aid:26s} -> 256x256 RGBA ({rec['bytes']//1024:2d} KB) | "
                    f"occ={rec['occupancy_pct']:4.1f}% edgeY={rec['edge_mean_luma']:4.1f} whiteEdge={rec['white_edge_ratio']}"
                )
            elif not args.partial_ok:
                failures.append(f"Missing raw {src}")

        # 4. shop_bg (1280x720 WebP)
        ssrc = RAW_DIR / "shop_bg.png"
        if ssrc.is_file():
            shop_rec = process_shop_bg(ssrc, ARENAS_DIR / "shop_bg.webp")
            print(f"[OK SHOP] shop_bg -> 1280x720 WebP ({shop_rec['bytes']//1024:3d} KB)")
        elif not args.partial_ok:
            failures.append(f"Missing raw {ssrc}")

    sheet_path = compose_contact_sheet(cutout_by_id, char_by_id)
    print(f"[SHEET] {sheet_path}")

    audit = {
        "only_chars": args.only_chars,
        "char_cutouts_total": len(char_by_id),
        "white_bg_cutouts_total": len(cutout_by_id),
        "shop_bg": shop_rec,
        "failures": failures,
        "contact_sheet": str(sheet_path),
        "char_cutout_records": [char_by_id[c] for c in CHAR_IDS if c in char_by_id],
        "white_bg_cutout_records": list(cutout_by_id.values()),
    }
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[AUDIT] {AUDIT_PATH} | failures={len(failures)}")
    if failures:
        for f in failures:
            print("  FAIL:", f)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
