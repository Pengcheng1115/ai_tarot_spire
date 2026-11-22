#!/usr/bin/env python3
"""
Zero-Cost Clean Cutout Pipeline (v2.2) for All 8 Starlight Character Portraits:
  prototype/public/assets/chars_cutout/{chatgpt,claude,deepseek,gemini,glm,grok,kimi,qwen}.webp

Unified White-BG Master Pipeline:
  All 8 portraits are synthesized cleanly at 896x1200 RGBA from their identical-pose
  official @ZipZipPipe white-background masters (美术母版/标准人设参考/ref_*),
  omitting paint_backdrop(), wide hazy aura blur, grainy bottom boot holes,
  and 200+ scattered background star specks.
  - glm, grok, qwen: verified PASS configs preserved unchanged.
  - kimi: inter-ankle ROI narrowed to preserve white sock instep on front Mary-Jane shoe.
  - deepseek: strict ROI-only inter-leg gap, smooth uniform socks/astral sheen, 0 stray specks.
  - chatgpt, claude, gemini: switched from flattened dark-sky v2_style1_*.png onto their
    3072x5504 white-BG ref_{gpt,claude,gemini}.png masters, eliminating dark backdrop crusts,
    humps, star rings, and ragged bottom fringes while preserving floating slime / 4-point stars.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
REF_DIR = ROOT / "美术母版" / "标准人设参考"
ARCHIVE_DIR = ROOT / "美术母版" / "_archive_build_cleanup"
BACKUP_DIR = ARCHIVE_DIR / "chars_cutout_backup_20261122"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\cd59e12d-816e-4782-8b76-336765d75735")

OUT_DIR = ROOT / "prototype" / "public" / "assets" / "chars_cutout"
OUT_PNG_DIR = ARCHIVE_DIR / "chars_cutout_v2_png"

RAW_W, RAW_H = 896, 1200
FINAL_W, FINAL_H = 448, 600
DECONTAM_DARK = np.array([20.0, 25.0, 24.0], dtype=np.float32)  # #141918

ALL_CHARS = ["chatgpt", "claude", "deepseek", "gemini", "glm", "grok", "kimi", "qwen"]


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


def connected_components_mask(mask: np.ndarray) -> tuple[np.ndarray, list[dict]]:
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    comps: list[dict] = []
    cur = 0
    ys, xs = np.where(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if labels[y0, x0] != 0:
            continue
        cur += 1
        q = deque([(y0, x0)])
        labels[y0, x0] = cur
        cnt = 0
        ymin = ymax = y0
        xmin = xmax = x0
        while q:
            cy, cx = q.popleft()
            cnt += 1
            if cy < ymin: ymin = cy
            if cy > ymax: ymax = cy
            if cx < xmin: xmin = cx
            if cx > xmax: xmax = cx
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and labels[ny, nx] == 0 and mask[ny, nx]:
                    labels[ny, nx] = cur
                    q.append((ny, nx))
        comps.append({"id": cur, "area": cnt, "bbox": (xmin, ymin, xmax, ymax)})
    return labels, comps


def draw_four_point_star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: tuple[int, int, int, int]) -> None:
    inner = r * 0.26
    pts = [
        (cx, cy - r),
        (cx + inner, cy - inner),
        (cx + r, cy),
        (cx + inner, cy + inner),
        (cx, cy + r),
        (cx - inner, cy + inner),
        (cx - r, cy),
        (cx - inner, cy - inner),
    ]
    draw.polygon(pts, fill=color)


ADULT_SPECS = [
    {
        "id": "chatgpt",
        "src": REF_DIR / "ref_gpt.png",
        "seed": 3001,
        "target_h": 985,
        "paste_y": 36,
        "offset_x": 0,
        "strip_floor_shadow": (0.915, 175.0, 20.0),
        "face": (0.495, 0.175, 0.105, 0.080),
        "shield_box": (0.28, 0.12, 0.72, 0.90),
        "keep_extra_fg_min_area": 2000,  # Preserves 7790px floating blue slime, drops grey motion streaks
        "hole_mode": "rois",
        "hole_rois": [
            (190, 425, 250, 505),    # left arm/hair/wing gap
            (550, 888, 698, 1208),   # lower-right skirt & curving tail gap
            (78, 1166, 146, 1212),   # lower-left tail-curl gap 1
            (178, 1118, 220, 1202),  # lower-left tail-curl gap 2
        ],
        "hole_min_area": 100,
        "white_thr": 243.0,
        "chroma_thr": 14.0,
        "edge_decontam": (24.0, 30.0, 44.0),
        "accent_col": (168, 226, 255),
        "gold_col": (246, 214, 146),
        "constellations": [
            [(0.18, 0.14), (0.29, 0.27), (0.15, 0.42), (0.25, 0.56)],
            [(0.69, 0.13), (0.83, 0.24), (0.87, 0.41), (0.76, 0.58)],
            [(0.32, 0.65), (0.49, 0.73), (0.68, 0.67), (0.80, 0.78)],
        ],
    },
    {
        "id": "claude",
        "src": REF_DIR / "ref_claude.png",
        "seed": 3002,
        "target_h": 985,
        "paste_y": 34,
        "offset_x": 0,
        "strip_floor_shadow": (0.950, 190.0, 18.0),
        "face": (0.495, 0.170, 0.105, 0.080),
        "shield_box": (0.28, 0.10, 0.74, 0.99),  # Protects cream blouse, skirt, book, lace-up boots
        "keep_extra_fg_min_area": None,
        "hole_mode": "auto",
        "hole_cmin_thr": 248.0,
        "hole_chroma_thr": 8.0,
        "hole_min_area": 80,
        "white_thr": 243.0,
        "chroma_thr": 14.0,
        "edge_decontam": (36.0, 26.0, 22.0),
        "accent_col": (248, 192, 128),
        "gold_col": (246, 216, 148),
        "constellations": [
            [(0.17, 0.19), (0.28, 0.31), (0.16, 0.48), (0.24, 0.64)],
            [(0.68, 0.18), (0.83, 0.29), (0.88, 0.47), (0.78, 0.65)],
            [(0.33, 0.66), (0.49, 0.74), (0.66, 0.68), (0.77, 0.78)],
        ],
    },
    {
        "id": "gemini",
        "src": REF_DIR / "ref_gemini.png",
        "seed": 3003,
        "target_h": 985,
        "paste_y": 34,
        "offset_x": 0,
        "face": (0.500, 0.185, 0.105, 0.080),
        "shield_box": (0.27, 0.14, 0.70, 0.85),  # Protects cuffs, underskirt, white leg-warmers
        "keep_extra_fg_min_area": 2000,  # Preserves both large 4-point floating stars
        "hole_mode": "auto_plus_rois",
        "hole_cmin_thr": 248.0,
        "hole_chroma_thr": 8.0,
        "hole_rois": [
            (440, 895, 490, 985),  # inter-thigh enclosed gap
        ],
        "hole_min_area": 80,
        "white_thr": 243.0,
        "chroma_thr": 14.0,
        "edge_decontam": (28.0, 24.0, 48.0),
        "accent_col": (186, 178, 255),
        "gold_col": (244, 214, 154),
        "constellations": [
            [(0.16, 0.18), (0.28, 0.30), (0.14, 0.47), (0.22, 0.64)],
            [(0.68, 0.16), (0.84, 0.28), (0.88, 0.47), (0.78, 0.66)],
            [(0.31, 0.66), (0.48, 0.74), (0.66, 0.68), (0.79, 0.78)],
        ],
    },
    {
        "id": "grok",
        "src": REF_DIR / "ref_grok.jpg",
        "seed": 3101,
        "target_h": 985,
        "paste_y": 36,
        "offset_x": -4,
        "face": (0.565, 0.195, 0.105, 0.085),
        "shield_box": (0.45, 0.25, 0.56, 0.78),
        "keep_extra_fg_min_area": None,
        "hole_mode": "auto",
        "hole_min_area": 45,
        "white_thr": 236.0,
        "chroma_thr": 18.0,
        "edge_decontam": (28.0, 20.0, 24.0),
        "accent_col": (246, 150, 126),
        "gold_col": (242, 206, 138),
        "constellations": [
            [(0.18, 0.12), (0.31, 0.24), (0.14, 0.34), (0.28, 0.44)],
            [(0.64, 0.10), (0.81, 0.18), (0.86, 0.36), (0.74, 0.56)],
            [(0.34, 0.62), (0.48, 0.72), (0.67, 0.66), (0.79, 0.76)],
        ],
    },
    {
        "id": "kimi",
        "src": REF_DIR / "ref_kimi.jpg",
        "seed": 3202,
        "target_h": 990,
        "paste_y": 32,
        "offset_x": 0,
        "strip_floor_shadow": True,
        "face": (0.505, 0.148, 0.110, 0.080),
        "shield_box": (0.25, 0.14, 0.76, 0.84),
        "keep_extra_fg_min_area": None,
        "hole_mode": "rois",
        "hole_rois": [
            (474, 1330, 514, 1450),  # Narrowed inter-ankle gap (preserves front shoe white sock instep!)
            (85, 682, 154, 756),     # outer left hair loop gap
        ],
        "hole_min_area": 100,
        "white_thr": 243.0,
        "chroma_thr": 14.0,
        "edge_decontam": (22.0, 30.0, 48.0),
        "accent_col": (176, 224, 255),
        "gold_col": (242, 218, 166),
        "constellations": [
            [(0.20, 0.24), (0.33, 0.31), (0.26, 0.49), (0.17, 0.64)],
            [(0.69, 0.20), (0.85, 0.32), (0.89, 0.50), (0.77, 0.66)],
            [(0.34, 0.66), (0.49, 0.74), (0.64, 0.68), (0.73, 0.78)],
        ],
    },
    {
        "id": "glm",
        "src": REF_DIR / "ref_glm.jpg",
        "seed": 3303,
        "target_h": 990,
        "paste_y": 34,
        "offset_x": 0,
        "face": (0.525, 0.165, 0.105, 0.080),
        "shield_box": (0.26, 0.15, 0.74, 0.86),
        "keep_extra_fg_min_area": None,
        "hole_mode": "rois",
        "hole_rois": [
            (224, 680, 266, 800),
            (742, 676, 788, 794),
        ],
        "hole_min_area": 100,
        "white_thr": 243.0,
        "chroma_thr": 14.0,
        "edge_decontam": (24.0, 34.0, 50.0),
        "accent_col": (172, 218, 255),
        "gold_col": (244, 214, 152),
        "constellations": [
            [(0.22, 0.26), (0.34, 0.38), (0.23, 0.56), (0.18, 0.71)],
            [(0.66, 0.22), (0.78, 0.34), (0.84, 0.54), (0.90, 0.72)],
            [(0.32, 0.68), (0.50, 0.75), (0.68, 0.69), (0.81, 0.79)],
        ],
    },
    {
        "id": "qwen",
        "src": REF_DIR / "ref_qwen.jpg",
        "seed": 3404,
        "target_h": 990,
        "paste_y": 34,
        "offset_x": 2,
        "face": (0.520, 0.155, 0.105, 0.080),
        "shield_box": (0.22, 0.14, 0.78, 0.88),
        "keep_extra_fg_min_area": None,
        "hole_mode": "rois",
        "hole_rois": [
            (434, 1394, 470, 1468),
        ],
        "hole_min_area": 100,
        "white_thr": 244.0,
        "chroma_thr": 13.0,
        "edge_decontam": (30.0, 28.0, 56.0),
        "accent_col": (198, 188, 255),
        "gold_col": (246, 214, 146),
        "constellations": [
            [(0.18, 0.22), (0.29, 0.34), (0.19, 0.52), (0.13, 0.70)],
            [(0.68, 0.18), (0.82, 0.29), (0.88, 0.48), (0.82, 0.68)],
            [(0.30, 0.67), (0.49, 0.75), (0.67, 0.68), (0.76, 0.79)],
        ],
    },
]


def extract_clean_white_bg_fg(spec: dict) -> Image.Image:
    im0 = Image.open(spec["src"]).convert("RGB")
    norm_h = 1600
    norm_w = int(round(im0.width * norm_h / im0.height))
    im = im0.resize((norm_w, norm_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)

    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)
    white_cand = (c_min > spec["white_thr"]) & ((c_max - c_min) < spec["chroma_thr"])

    sfs = spec.get("strip_floor_shadow")
    if sfs:
        y_frac, cmin_thr, ch_thr = (0.935, 196.0, 18.0) if sfs is True else sfs
        yy_raw = np.arange(norm_h, dtype=np.float32)[:, None]
        floor_shadow = (yy_raw >= norm_h * y_frac) & (c_min > cmin_thr) & ((c_max - c_min) < ch_thr)
        white_cand = white_cand | floor_shadow

    barrier_u8 = (~white_cand).astype(np.uint8) * 255
    barrier_closed = (
        Image.fromarray(barrier_u8, mode="L")
        .filter(ImageFilter.MaxFilter(5))
        .filter(ImageFilter.MinFilter(5))
    )
    closed_white = np.asarray(barrier_closed, dtype=np.uint8) < 128

    bg_ext = flood_exterior_mask(closed_white)
    aa_cand = (c_min > 210.0) & ((c_max - c_min) < 22.0)
    bg_expand = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand) > 127) & aa_cand)

    yy, xx = np.mgrid[0:norm_h, 0:norm_w]
    sx0, sy0, sx1, sy1 = spec["shield_box"]
    fcx, fcy, frx, fry = spec["face"]
    face_zone = (((xx / norm_w - fcx) / (frx * 1.25)) ** 2 + ((yy / norm_h - fcy) / (fry * 1.30)) ** 2) <= 1.0
    torso_zone = (
        (xx >= norm_w * sx0)
        & (xx <= norm_w * sx1)
        & (yy >= norm_h * sy0)
        & (yy <= norm_h * sy1)
    )
    protected = face_zone | torso_zone

    holes_mask = np.zeros((norm_h, norm_w), dtype=bool)
    h_mode = spec["hole_mode"]
    h_cmin = float(spec.get("hole_cmin_thr", 243.0))
    h_ch = float(spec.get("hole_chroma_thr", 12.0))

    if h_mode in ("auto", "auto_plus_rois"):
        hole_cand = (c_min > h_cmin) & ((c_max - c_min) < h_ch) & (~bg_ext) & (~protected)
        labels, comps = connected_components_mask(hole_cand)
        for comp in comps:
            if comp["area"] >= spec["hole_min_area"]:
                holes_mask |= (labels == comp["id"])

    if h_mode in ("rois", "auto_plus_rois"):
        roi_mask = np.zeros((norm_h, norm_w), dtype=bool)
        for rx0, ry0, rx1, ry1 in spec.get("hole_rois", []):
            roi_mask[max(0, ry0):min(norm_h, ry1), max(0, rx0):min(norm_w, rx1)] = True
        r_cmin = 248.0 if h_mode == "rois" else h_cmin
        r_ch = 8.0 if h_mode == "rois" else h_ch
        hole_cand_r = roi_mask & (c_min > r_cmin) & ((c_max - c_min) < r_ch) & (~bg_ext)
        labels_r, comps_r = connected_components_mask(hole_cand_r)
        for comp in comps_r:
            if comp["area"] >= spec["hole_min_area"]:
                holes_mask |= (labels_r == comp["id"])

    if holes_mask.any():
        h_exp = np.asarray(Image.fromarray(holes_mask.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))) > 127
        holes_mask |= (h_exp & aa_cand & (~protected if h_mode == "auto" else True))

    bg_mask = bg_ext | holes_mask
    fg_raw = ~bg_mask
    fg_labels, fg_comps = connected_components_mask(fg_raw)
    fg_comps.sort(key=lambda c: -c["area"])

    extra_min = spec.get("keep_extra_fg_min_area")
    if extra_min is None:
        fg_clean = (fg_labels == fg_comps[0]["id"])
    else:
        keep_ids = [fg_comps[0]["id"]] + [c["id"] for c in fg_comps[1:] if c["area"] >= int(extra_min)]
        fg_clean = np.isin(fg_labels, keep_ids)

    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.95))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid), 0.0, 1.0)

    decontam = np.array(spec["edge_decontam"], dtype=np.float32)
    edge_blend = np.clip((0.94 - alpha) / 0.94, 0.0, 1.0) ** 1.15
    rgb = arr * (1.0 - edge_blend[..., None] * 0.90) + decontam * (edge_blend[..., None] * 0.90)

    ys, xs = np.where(alpha > 0.04)
    y0, y1 = max(0, int(ys.min()) - 6), min(norm_h, int(ys.max()) + 6)
    x0, x1 = max(0, int(xs.min()) - 6), min(norm_w, int(xs.max()) + 6)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    cw, ch = max(1, x1 - x0), max(1, y1 - y0)
    spec["_crop_face"] = (
        (fcx * norm_w - x0) / cw,
        (fcy * norm_h - y0) / ch,
        (frx * norm_w) / cw,
        (fry * norm_h) / ch,
    )
    return cropped


def render_clean_adult(spec: dict) -> Image.Image:
    fg = extract_clean_white_bg_fg(spec)
    th = spec["target_h"]
    tw = int(round(fg.width * th / fg.height))
    if tw > RAW_W - 44:
        scale = (RAW_W - 44) / tw
        tw = int(round(tw * scale))
        th = int(round(th * scale))
    fg_scaled = fg.resize((tw, th), Image.Resampling.LANCZOS)
    paste_x = (RAW_W - tw) // 2 + spec["offset_x"]
    paste_y = spec["paste_y"]

    layer = Image.new("RGBA", (RAW_W, RAW_H), (0, 0, 0, 0))
    layer.paste(fg_scaled, (paste_x, paste_y))

    arr = np.asarray(layer, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3] / 255.0

    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(alpha, axis=1, prepend=alpha[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :])) + np.abs(np.diff(alpha, axis=0, prepend=alpha[:1, :]))
    edge = np.clip((gx + gy) * 3.0, 0.0, 1.0) * (alpha > 0.25)

    yy, xx = np.mgrid[0:RAW_H, 0:RAW_W].astype(np.float32)
    fh, fw = fg_scaled.height, fg_scaled.width
    cfx, cfy, cfrx, cfry = spec["_crop_face"]
    face_cx = paste_x + fw * cfx
    face_cy = paste_y + fh * cfy
    fdist = np.sqrt(((xx - face_cx) / (fw * cfrx * 1.35)) ** 2 + ((yy - face_cy) / (fh * cfry * 1.45)) ** 2)
    face_protect = np.clip(1.0 - (fdist - 0.52) * 1.35, 0.0, 1.0)

    cmax = rgb.max(axis=2)
    cmin = rgb.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-3)
    bright_neutral = np.clip((lum - 0.58) / 0.40, 0.0, 1.0) * np.clip(1.0 - sat * 3.2, 0.0, 1.0) * (1.0 - face_protect)
    cosmic_veil = np.array([124.0, 140.0, 174.0], dtype=np.float32)
    graded_rgb = rgb * (1.0 - bright_neutral[..., None] * 0.34) + cosmic_veil * (bright_neutral[..., None] * 0.34)

    accent = np.array(spec["accent_col"], dtype=np.float32)
    gold = np.array(spec["gold_col"], dtype=np.float32)
    blend_cool = (1.0 - face_protect) * 0.11
    graded_rgb = graded_rgb * (1.0 - blend_cool[..., None]) + accent * blend_cool[..., None]

    yy_mix = np.clip(yy / RAW_H, 0.0, 1.0)[..., None]
    edge_col = accent * (1.0 - yy_mix * 0.42) + gold * (yy_mix * 0.42)
    graded_rgb = np.clip(graded_rgb + edge_col * (edge[..., None] * 0.52 * (1.0 - face_protect[..., None] * 0.65)), 0, 255)

    cloth_alpha = 0.92 - bright_neutral * 0.06
    body_alpha = np.clip(cloth_alpha + 0.08 * face_protect + 0.08 * edge, 0.0, 1.0)
    final_alpha = np.clip(alpha * body_alpha, 0.0, 1.0)

    semi = (final_alpha > 0.02) & (final_alpha < 0.85)
    if semi.any():
        bright_rim = semi & ((graded_rgb[:, :, 0] > 160) & (graded_rgb[:, :, 1] > 160) & (graded_rgb[:, :, 2] > 160))
        mix = np.where(bright_rim, 0.92, np.clip((0.85 - final_alpha) / 0.85, 0.0, 1.0) * 0.65)
        for c in range(3):
            graded_rgb[:, :, c] = np.where(semi, graded_rgb[:, :, c] * (1.0 - mix) + DECONTAM_DARK[c] * mix, graded_rgb[:, :, c])

    body_img = Image.fromarray(np.dstack([np.clip(graded_rgb, 0, 255), np.clip(final_alpha * 255.0, 0, 255)]).astype(np.uint8), mode="RGBA")

    constellation = Image.new("RGBA", (RAW_W, RAW_H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(constellation)
    ar, ag, ab = spec["accent_col"]
    gr, gg, gb = spec["gold_col"]
    for chain in spec["constellations"]:
        pts = [(px * RAW_W, py * RAW_H) for px, py in chain]
        for i in range(len(pts) - 1):
            dc.line([pts[i], pts[i + 1]], fill=(ar, ag, ab, 210), width=3)
        for pt in pts:
            draw_four_point_star(dc, pt[0], pt[1], 7.5, (gr, gg, gb, 245))
            dc.ellipse([pt[0] - 2.3, pt[1] - 2.3, pt[0] + 2.3, pt[1] + 2.3], fill=(255, 255, 255, 255))

    return Image.alpha_composite(body_img, constellation)


def render_clean_deepseek() -> Image.Image:
    """Cleanly render chibi DeepSeek: strict ROI-only inter-leg gap, smooth uniform white socks/astral sheen, 0 stray specks."""
    src_path = REF_DIR / "ref_deepseek_chibi.png"
    im = Image.open(src_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape  # 720x1280

    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)
    white_cand = (c_min > 236.0) & ((c_max - c_min) < 20.0)

    barrier_u8 = (~white_cand).astype(np.uint8) * 255
    barrier_closed = Image.fromarray(barrier_u8, mode="L").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    closed_white = np.asarray(barrier_closed, dtype=np.uint8) < 128

    bg_ext = flood_exterior_mask(closed_white)
    aa_cand = (c_min > 208.0) & ((c_max - c_min) < 24.0)
    bg_expand = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand) > 127) & aa_cand)

    # Punch ONLY the 2 exact enclosed background pockets (natural flood up to ink contours, no rectangular box!):
    # 1) Full curved inter-leg pocket between thighs/calves/ankles & bottom skirt lace (~8411 px, y >= 880)
    # 2) Top ahoge hair loop interior (~3298 px, y <= 200)
    # Never touch her white frilled headband (y ~ 112..148 small comps <500px) or white socks/apron!
    pw_cand = (~bg_ext) & (c_min > 243.0) & ((c_max - c_min) < 12.0)
    h_labels, h_comps = connected_components_mask(pw_cand)
    holes_mask = np.zeros((h, w), dtype=bool)
    for comp in h_comps:
        _, cy0, _, cy1 = comp["bbox"]
        if comp["area"] >= 2000 and (cy0 >= 880 or cy1 <= 200):
            holes_mask |= (h_labels == comp["id"])
    if holes_mask.any():
        h_exp = np.asarray(Image.fromarray(holes_mask.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))) > 127
        holes_mask |= (h_exp & aa_cand)

    bg_mask = bg_ext | holes_mask
    fg_raw = ~bg_mask
    fg_labels, fg_comps = connected_components_mask(fg_raw)
    fg_comps.sort(key=lambda c: -c["area"])
    fg_clean = (fg_labels == fg_comps[0]["id"])  # Main figure only

    fg_bin = fg_clean.astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=0.95))
    alpha0 = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha0 = np.clip(np.maximum(alpha0, inner_solid), 0.0, 1.0)

    decontam = np.array([20.0, 32.0, 54.0], dtype=np.float32)
    edge_blend = np.clip((0.94 - alpha0) / 0.94, 0.0, 1.0) ** 1.15
    rgb0 = arr * (1.0 - edge_blend[..., None] * 0.90) + decontam * (edge_blend[..., None] * 0.90)

    ys, xs = np.where(alpha0 > 0.04)
    y0, y1 = max(0, int(ys.min()) - 6), min(h, int(ys.max()) + 6)
    x0, x1 = max(0, int(xs.min()) - 6), min(w, int(xs.max()) + 6)
    rgba0 = np.dstack([np.clip(rgb0, 0, 255), np.clip(alpha0 * 255.0, 0, 255)]).astype(np.uint8)
    fg = Image.fromarray(rgba0, mode="RGBA").crop((x0, y0, x1, y1))

    target_h = 915
    target_w = int(round(fg.width * target_h / fg.height))
    fg_scaled = fg.resize((target_w, target_h), Image.Resampling.LANCZOS)
    paste_x = (RAW_W - target_w) // 2 + 8
    paste_y = 88

    layer = Image.new("RGBA", (RAW_W, RAW_H), (0, 0, 0, 0))
    layer.paste(fg_scaled, (paste_x, paste_y))

    arr_l = np.asarray(layer, dtype=np.float32)
    rgb = arr_l[..., :3]
    alpha = arr_l[..., 3] / 255.0

    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(alpha, axis=1, prepend=alpha[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :])) + np.abs(np.diff(alpha, axis=0, prepend=alpha[:1, :]))
    edge = np.clip((gx + gy) * 3.0, 0.0, 1.0) * (alpha > 0.25)

    yy, xx = np.mgrid[0:RAW_H, 0:RAW_W].astype(np.float32)
    fh, fw = fg_scaled.height, fg_scaled.width
    face_cx = paste_x + fw * 0.48
    face_cy = paste_y + fh * 0.31
    face_dist = np.sqrt(((xx - face_cx) / (fw * 0.23)) ** 2 + ((yy - face_cy) / (fh * 0.17)) ** 2)
    face_protect = np.clip(1.0 - (face_dist - 0.55) * 1.4, 0.0, 1.0)

    cmax = rgb.max(axis=2)
    cmin = rgb.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-3)
    bright_neutral = np.clip((lum - 0.58) / 0.40, 0.0, 1.0) * np.clip(1.0 - sat * 3.2, 0.0, 1.0) * (1.0 - face_protect)
    cosmic_veil = np.array([128.0, 168.0, 212.0], dtype=np.float32)
    graded_rgb = rgb * (1.0 - bright_neutral[..., None] * 0.28) + cosmic_veil * (bright_neutral[..., None] * 0.28)

    spirit_tint = np.array([150.0, 224.0, 255.0], dtype=np.float32)
    gold_tint = np.array([242.0, 214.0, 150.0], dtype=np.float32)
    blend_cool = (1.0 - face_protect) * 0.11
    graded_rgb = graded_rgb * (1.0 - blend_cool[..., None]) + spirit_tint * blend_cool[..., None]

    yy_mix = np.clip(yy / RAW_H, 0.0, 1.0)[..., None]
    edge_col = spirit_tint * (1.0 - yy_mix * 0.45) + gold_tint * (yy_mix * 0.45)
    graded_rgb = np.clip(graded_rgb + edge_col * (edge[..., None] * 0.50 * (1.0 - face_protect[..., None] * 0.6)), 0, 255)

    # Smooth uniform astral alpha cleanly down to her shoes (no mid-shin charcoal band!)
    body_alpha = np.clip(0.91 - bright_neutral * 0.06 + 0.09 * face_protect + 0.08 * edge, 0.0, 1.0)
    final_alpha = np.clip(alpha * body_alpha, 0.0, 1.0)

    semi = (final_alpha > 0.02) & (final_alpha < 0.85)
    if semi.any():
        bright_rim = semi & ((graded_rgb[:, :, 0] > 160) & (graded_rgb[:, :, 1] > 160) & (graded_rgb[:, :, 2] > 160))
        mix = np.where(bright_rim, 0.90, np.clip((0.85 - final_alpha) / 0.85, 0.0, 1.0) * 0.60)
        for c in range(3):
            graded_rgb[:, :, c] = np.where(semi, graded_rgb[:, :, c] * (1.0 - mix) + DECONTAM_DARK[c] * mix, graded_rgb[:, :, c])

    body_img = Image.fromarray(np.dstack([np.clip(graded_rgb, 0, 255), np.clip(final_alpha * 255.0, 0, 255)]).astype(np.uint8), mode="RGBA")

    const_on_body = Image.new("RGBA", (RAW_W, RAW_H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(const_on_body)

    def pt(rx: float, ry: float) -> tuple[float, float]:
        return (paste_x + fw * rx, paste_y + fh * ry)

    chain_whale_tail = [pt(0.68, 0.74), pt(0.84, 0.68), pt(0.92, 0.56), pt(0.85, 0.50)]
    chain_skirt = [pt(0.28, 0.64), pt(0.42, 0.56), pt(0.56, 0.65), pt(0.71, 0.71), pt(0.47, 0.76), pt(0.32, 0.72)]
    chain_hair = [pt(0.21, 0.37), pt(0.16, 0.49), pt(0.24, 0.56), pt(0.36, 0.48)]

    for chain in (chain_whale_tail, chain_skirt, chain_hair):
        for i in range(len(chain) - 1):
            dc.line([chain[i], chain[i + 1]], fill=(165, 232, 255, 200), width=3)
        for p in chain:
            draw_four_point_star(dc, p[0], p[1], 7.0, (248, 224, 162, 240))
            dc.ellipse([p[0] - 2.2, p[1] - 2.2, p[0] + 2.2, p[1] + 2.2], fill=(255, 255, 255, 255))

    # Strict inner body silhouette mask (MinFilter(3) prevents edge stars from detaching!)
    cb_arr = np.asarray(const_on_body, dtype=np.float32)
    body_support = np.asarray(
        Image.fromarray((final_alpha > 0.35).astype(np.uint8) * 255, mode="L"),
        dtype=np.float32,
    ) / 255.0
    cb_arr[:, :, 3] *= body_support
    const_clipped = Image.fromarray(np.clip(cb_arr, 0, 255).astype(np.uint8), mode="RGBA")
    combined = Image.alpha_composite(body_img, const_clipped)

    # Single crisp floating cyan diamond droplet above raised hand
    orb_layer = Image.new("RGBA", (RAW_W, RAW_H), (0, 0, 0, 0))
    do = ImageDraw.Draw(orb_layer)
    orb_x, orb_y = pt(0.85, 0.24)
    drop_pts = [
        (orb_x, orb_y - 16),
        (orb_x + 9, orb_y - 2),
        (orb_x + 10, orb_y + 7),
        (orb_x, orb_y + 13),
        (orb_x - 10, orb_y + 7),
        (orb_x - 9, orb_y - 2),
    ]
    do.polygon(drop_pts, fill=(135, 235, 255, 250), outline=(235, 250, 255, 255))
    draw_four_point_star(do, orb_x, orb_y + 2, 13.0, (255, 244, 210, 235))
    return Image.alpha_composite(combined, orb_layer)


def save_final_cutout(cid: str, hi_rgba: Image.Image) -> dict:
    OUT_PNG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    hi_rgba.save(OUT_PNG_DIR / f"{cid}_896x1200.png", format="PNG")
    lo = hi_rgba.resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
    lo_arr = np.asarray(lo, dtype=np.uint8).copy()
    lo_arr[:2, :, 3] = 0
    lo_arr[-2:, :, 3] = 0
    lo_arr[:, :2, 3] = 0
    lo_arr[:, -2:, 3] = 0

    # Sweep detached specks < 120px at 448x600 (preserving deepseek's single cyan diamond droplet at ~x=280..360, y=110..195)
    m = lo_arr[:, :, 3] > 8
    lbls, comps = connected_components_mask(m)
    drop_ids: list[int] = []
    for c in comps:
        if c["area"] >= 120:
            continue
        if cid == "deepseek":
            bx0, by0, bx1, by1 = c["bbox"]
            cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
            if c["area"] >= 35 and 260 <= cx <= 360 and 110 <= cy <= 200:
                continue
        drop_ids.append(c["id"])
    if drop_ids:
        drop_mask = np.isin(lbls, drop_ids)
        lo_arr[drop_mask, 3] = 0

    lo_clean = Image.fromarray(lo_arr, mode="RGBA")
    lo_clean.save(OUT_PNG_DIR / f"{cid}_448x600.png", format="PNG")
    out_webp = OUT_DIR / f"{cid}.webp"
    lo_clean.save(out_webp, format="WEBP", quality=92, method=6)

    chk = np.asarray(Image.open(out_webp).convert("RGBA"))
    a = chk[:, :, 3]
    corners = [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])]
    border_max = int(max(a[0, :].max(), a[-1, :].max(), a[:, 0].max(), a[:, -1].max()))
    _, comps_final = connected_components_mask(a > 8)
    small_specks = sum(1 for c in comps_final if c["area"] < 150)

    bak_webp = BACKUP_DIR / f"{cid}.webp"
    bak_arr = np.asarray(Image.open(bak_webp).convert("RGBA"))
    _, bak_comps = connected_components_mask(bak_arr[:, :, 3] > 8)
    bak_small = sum(1 for c in bak_comps if c["area"] < 150)

    return {
        "id": cid,
        "size": [chk.shape[1], chk.shape[0]],
        "bytes_before": bak_webp.stat().st_size,
        "bytes_after": out_webp.stat().st_size,
        "comps_before": len(bak_comps),
        "comps_after": len(comps_final),
        "small_before": bak_small,
        "small_after": small_specks,
        "corners": corners,
        "border_max": border_max,
    }


def compose_comparison_sheets(stats: list[dict]) -> tuple[Path, Path]:
    f_title = load_cjk_font(26)
    f_sec = load_cjk_font(16)
    f_lbl = load_cjk_font(13)

    cell_im_w, cell_im_h = 240, 321
    pair_gap = 6
    card_w = cell_im_w * 2 + pair_gap + 20
    card_h = cell_im_h + 74
    margin_x, margin_y = 28, 92
    gap_x, gap_y = 24, 24

    W = margin_x * 2 + 4 * card_w + 3 * gap_x
    H = margin_y + 2 * card_h + gap_y + 36
    sheet = Image.new("RGBA", (W, H), (14, 18, 20, 255))
    d = ImageDraw.Draw(sheet)

    d.text((28, 18), "AI 塔罗尖塔 · 8 张星魂立绘零成本抠图清理前后对比（左半深战底 #182422 / 右半浅灰板 #5a6872 显影检验）", fill=(242, 213, 144, 255), font=f_title)
    d.text((28, 54), "每组左侧为原图备份 (BEFORE)，右侧为清理后实机图 (AFTER) | 检查目标：无深蓝/黑椭圆底晕、无游离碎点、无黑鞋/衣裙破洞", fill=(185, 198, 202, 255), font=f_sec)

    for idx, st in enumerate(stats):
        cid = st["id"]
        col = idx % 4
        row = idx // 4
        cx = margin_x + col * (card_w + gap_x)
        cy = margin_y + row * (card_h + gap_y)

        d.rectangle([cx, cy, cx + card_w, cy + card_h], fill=(20, 25, 28, 255), outline=(88, 104, 110, 220), width=1)
        d.text(
            (cx + 10, cy + 7),
            f"{idx+1}. {cid}   连通域: {st['comps_before']}→{st['comps_after']} | 碎点(<150px): {st['small_before']}→{st['small_after']} | {st['bytes_before']//1024}→{st['bytes_after']//1024}KB",
            fill=(232, 236, 228, 255),
            font=f_lbl,
        )

        iy = cy + 32
        bx = cx + 10
        ax = bx + cell_im_w + pair_gap

        d.rectangle([bx, iy, bx + cell_im_w // 2, iy + cell_im_h], fill=(24, 36, 34, 255))
        d.rectangle([bx + cell_im_w // 2, iy, bx + cell_im_w, iy + cell_im_h], fill=(90, 104, 114, 255))
        d.rectangle([ax, iy, ax + cell_im_w // 2, iy + cell_im_h], fill=(24, 36, 34, 255))
        d.rectangle([ax + cell_im_w // 2, iy, ax + cell_im_w, iy + cell_im_h], fill=(90, 104, 114, 255))

        im_bef = Image.open(BACKUP_DIR / f"{cid}.webp").convert("RGBA").resize((cell_im_w, cell_im_h), Image.Resampling.LANCZOS)
        im_aft = Image.open(OUT_DIR / f"{cid}.webp").convert("RGBA").resize((cell_im_w, cell_im_h), Image.Resampling.LANCZOS)
        sheet.alpha_composite(im_bef, (bx, iy))
        sheet.alpha_composite(im_aft, (ax, iy))

        d.text((bx + 6, iy + cell_im_h + 8), "BEFORE（原备份）", fill=(236, 150, 138, 255), font=f_lbl)
        d.text((ax + 6, iy + cell_im_h + 8), f"AFTER（清理后 · corners={st['corners']}）", fill=(144, 230, 174, 255), font=f_lbl)

    sheet_path = ARCHIVE_DIR / "2026-11-22_chars_cutout_8角色前后对比图.png"
    sheet.convert("RGB").save(sheet_path, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet_path, ARTIFACT_DIR / sheet_path.name)

    zoom_specs = [
        ("deepseek 小腿袜/腿间/鲸尾", "deepseek", (50, 260, 400, 560)),
        ("chatgpt 蓝灵/裙尾空隙/高跟", "chatgpt", (45, 70, 410, 555)),
        ("claude 发间环/书角/系带靴", "claude", (50, 60, 410, 550)),
        ("gemini 发间/飘带/脚套靴", "gemini", (45, 65, 410, 550)),
        ("glm 衣袖/狐尾/靴底", "glm", (60, 190, 395, 550)),
        ("grok 发腰空隙/巨斧/战靴", "grok", (55, 130, 395, 550)),
        ("kimi 前鞋面袜口/披风/鞋底", "kimi", (55, 190, 395, 550)),
        ("qwen 汉服袖摆/折扇/鞋尖", "qwen", (55, 190, 395, 550)),
    ]
    z_w, z_h = 260, 240
    zc_w = z_w * 2 + 18
    zc_h = z_h + 44
    zW = 28 * 2 + 4 * zc_w + 3 * 20
    zH = 84 + 2 * zc_h + 24 + 24
    zsheet = Image.new("RGBA", (zW, zH), (14, 18, 20, 255))
    zd = ImageDraw.Draw(zsheet)
    zd.text((28, 16), "关键部位 1:1 放大核查（全浅灰底 #5a6872 显影 · 左侧 BEFORE vs 右侧 AFTER）", fill=(242, 213, 144, 255), font=f_title)
    zd.text((28, 48), "全 8 位白底母版统一重切：重点确认无黑晕、无发间/裙尾白孔残留、kimi 鞋面及 deepseek 腿袜完整", fill=(185, 198, 202, 255), font=f_sec)

    for idx, (label, cid, box) in enumerate(zoom_specs):
        col = idx % 4
        row = idx // 4
        zx = 28 + col * (zc_w + 20)
        zy = 84 + row * (zc_h + 24)
        zd.rectangle([zx, zy, zx + zc_w, zy + zc_h], fill=(20, 25, 28, 255), outline=(88, 104, 110, 220), width=1)
        zd.text((zx + 8, zy + 6), label, fill=(232, 236, 228, 255), font=f_lbl)
        im_b = Image.open(BACKUP_DIR / f"{cid}.webp").convert("RGBA").crop(box)
        im_a = Image.open(OUT_DIR / f"{cid}.webp").convert("RGBA").crop(box)
        im_b.thumbnail((z_w, z_h), Image.Resampling.LANCZOS)
        im_a.thumbnail((z_w, z_h), Image.Resampling.LANCZOS)
        iy = zy + 30
        zd.rectangle([zx + 6, iy, zx + 6 + z_w, iy + z_h], fill=(90, 104, 114, 255))
        zd.rectangle([zx + 12 + z_w, iy, zx + 12 + z_w * 2, iy + z_h], fill=(90, 104, 114, 255))
        zsheet.alpha_composite(im_b, (zx + 6 + (z_w - im_b.width) // 2, iy + (z_h - im_b.height) // 2))
        zsheet.alpha_composite(im_a, (zx + 12 + z_w + (z_w - im_a.width) // 2, iy + (z_h - im_a.height) // 2))

    zoom_path = ARCHIVE_DIR / "2026-11-22_chars_cutout_细节放大核查.png"
    zsheet.convert("RGB").save(zoom_path, format="PNG")
    shutil.copy2(zoom_path, ARTIFACT_DIR / zoom_path.name)
    return sheet_path, zoom_path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    stats: list[dict] = []
    for spec in ADULT_SPECS:
        cid = spec["id"]
        hi = render_clean_adult(spec)
        st = save_final_cutout(cid, hi)
        stats.append(st)
        print(f"[Unified] {cid:9s} comps:{st['comps_before']}->{st['comps_after']} small:{st['small_before']}->{st['small_after']} corners={st['corners']} bMax={st['border_max']} {st['bytes_before']//1024}->{st['bytes_after']//1024}KB")

    hi_ds = render_clean_deepseek()
    st_ds = save_final_cutout("deepseek", hi_ds)
    stats.append(st_ds)
    print(f"[Unified] {'deepseek':9s} comps:{st_ds['comps_before']}->{st_ds['comps_after']} small:{st_ds['small_before']}->{st_ds['small_after']} corners={st_ds['corners']} bMax={st_ds['border_max']} {st_ds['bytes_before']//1024}->{st_ds['bytes_after']//1024}KB")

    stats_by_id = {s["id"]: s for s in stats}
    ordered = [stats_by_id[c] for c in ALL_CHARS]
    sheet_path, zoom_path = compose_comparison_sheets(ordered)
    print(f"[SHEET] {sheet_path}")
    print(f"[ZOOM]  {zoom_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
