"""
批量生成「版 α（深空暗底 #08090e 底部渐隐 + 顶部微暗角 + P5R×RWS 木刻三阶星魂）」全套卡面 WebP (450×642)：
1. 56 张公共小阿卡纳 (sword_*, cup_*, wand_*, coin_*)
2. 4 张正位传说牌 (legend_chariot, legend_emperor, legend_death, legend_tower)
3. 21 张杂项局部木刻特写 (basic_* 4 + status_* 6 + curse_* 6 + *_token 5)
4. 8 张大阿卡纳低对比暗金蚀刻底板 (_arcana_{chatgpt,gemini,claude,qwen,glm,grok,deepseek,kimi})
5. 3 张已定稿 Flow/P5R 角色版 α 样张转码 (grok_c01, deepseek_c01, deepseek_c08)
6. 生成 9×9 总览拼接校验图：美术母版/卡牌风格方案_v3/2026-11-20_全81张韦特公共传说杂项木刻总览.png
"""

from __future__ import annotations

from collections import deque
import concurrent.futures
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
V3_ASSETS = ROOT / "美术母版" / "卡牌风格方案_v3" / "assets"
V3_OUT = ROOT / "美术母版" / "卡牌风格方案_v3"
CARDS_OUT = ROOT / "prototype" / "public" / "assets" / "cards"
DATA_DIR = ROOT / "data"

SW, SH = 1200, 1712
CW, CH = 600, 856
FW, FH = 450, 642
OBS = (8, 9, 14)

SUIT_PALETTES = {
    "sword": {
        "suit_col": (48, 128, 178),
        "accent_col": (142, 224, 255),
        "gold_col": (244, 214, 150),
        "bg_tints": ((16, 46, 70), (10, 30, 46), (30, 80, 114)),
        "ruby_boost": 0.48,
    },
    "cup": {
        "suit_col": (44, 156, 152),
        "accent_col": (132, 228, 224),
        "gold_col": (246, 218, 152),
        "bg_tints": ((14, 54, 60), (10, 36, 46), (24, 80, 86)),
        "ruby_boost": 0.42,
    },
    "wand": {
        "suit_col": (168, 84, 34),
        "accent_col": (250, 178, 98),
        "gold_col": (248, 218, 148),
        "bg_tints": ((68, 34, 14), (42, 20, 9), (104, 50, 20)),
        "ruby_boost": 0.45,
    },
    "coin": {
        "suit_col": (164, 128, 54),
        "accent_col": (236, 202, 116),
        "gold_col": (252, 230, 166),
        "bg_tints": ((54, 42, 18), (34, 26, 12), (82, 62, 26)),
        "ruby_boost": 0.45,
    },
    "legend": {
        "suit_col": (128, 92, 36),
        "accent_col": (204, 162, 86),
        "gold_col": (242, 210, 138),
        "bg_tints": ((46, 34, 14), (26, 18, 10), (76, 56, 24)),
        "ruby_boost": 0.42,
        "hi_mix": 0.0,
        "hi_scale": 0.90,
    },
    "status": {
        "suit_col": (148, 44, 36),
        "accent_col": (236, 108, 78),
        "gold_col": (226, 162, 106),
        "bg_tints": ((62, 18, 16), (38, 12, 12), (94, 30, 24)),
        "ruby_boost": 0.58,
    },
    "status_cold": {
        "suit_col": (118, 52, 62),
        "accent_col": (184, 152, 188),
        "gold_col": (222, 174, 134),
        "bg_tints": ((44, 20, 28), (28, 14, 22), (72, 34, 46)),
        "ruby_boost": 0.45,
    },
    "curse": {
        "suit_col": (84, 46, 118),
        "accent_col": (182, 124, 222),
        "gold_col": (204, 168, 128),
        "bg_tints": ((36, 18, 54), (20, 12, 34), (58, 28, 84)),
        "ruby_boost": 0.36,
    },
}

# Exact sky modes verified per card across all 56 minor + 4 legend cards
CARD_SKY_MODES = {
    # Swords
    "Swords01.png": "gray", "Swords02.png": "blue", "Swords03.png": "storm",
    "Swords04.png": "gray", "Swords05.png": "blue", "Swords06.png": "gray",
    "Swords07.png": "yellow", "Swords08.png": "gray", "Swords09.png": "black",
    "Swords10.png": "black", "Swords11.png": "blue", "Swords12.png": "blue",
    "Swords13.png": "blue", "Swords14.png": "blue",
    # Cups
    "Cups01.png": "gray", "Cups02.png": "blue", "Cups03.png": "blue",
    "Cups04.png": "blue", "Cups05.png": "gray", "Cups06.png": "blue",
    "Cups07.png": "blue", "Cups08.png": "blue", "Cups09.png": "yellow",
    "Cups10.png": "blue", "Cups11.png": "gray", "Cups12.png": "blue",
    "Cups13.png": "blue", "Cups14.png": "gray",
    # Wands
    "Wands01.png": "gray", "Wands02.png": "gray", "Wands03.png": "yellow",
    "Wands04.png": "yellow", "Wands05.png": "blue", "Wands06.png": "blue",
    "Wands07.png": "blue", "Wands08.png": "blue", "Wands09.png": "blue",
    "Wands10.png": "blue", "Wands11.png": "blue", "Wands12.png": "blue",
    "Wands13.png": "blue", "Wands14.png": "blue",
    # Pents
    "Pents01.png": "gray", "Pents02.png": "blue", "Pents03.png": "gray",
    "Pents04.png": "gray", "Pents05.png": "black", "Pents06.png": "gray",
    "Pents07.png": "gray", "Pents08.png": "gray", "Pents09.png": "yellow",
    "Pents10.png": "gray", "Pents11.png": "yellow", "Pents12.png": "yellow",
    "Pents13.png": "yellow", "Pents14.png": "yellow",
    # Legends
    "04_Emperor.png": "orange", "07_Chariot.png": "yellow",
    "13_Death.png": "gray", "16_Tower.png": "black",
}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def draw_four_point_star(
    draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: tuple[int, int, int, int]
) -> None:
    inner = r * 0.24
    pts = [
        (cx, cy - r), (cx + inner, cy - inner),
        (cx + r, cy), (cx + inner, cy + inner),
        (cx, cy + r), (cx - inner, cy + inner),
        (cx - r, cy), (cx - inner, cy - inner),
    ]
    draw.polygon(pts, fill=color)


def make_cosmic_bg(
    top_tint: tuple[int, int, int],
    mid_tint: tuple[int, int, int],
    seed: int,
    star_col: tuple[int, int, int],
    wisp_tint: tuple[int, int, int],
    star_count: int = 190,
) -> Image.Image:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    base = np.zeros((SH, SW, 4), dtype=np.float32)
    base[..., 0] = 8.0
    base[..., 1] = 9.0
    base[..., 2] = 14.0
    base[..., 3] = 255.0

    low_n1 = np.asarray(
        Image.fromarray((rng.random((24, 18)) * 255).astype(np.uint8), "L").resize((SW, SH), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    low_n2 = np.asarray(
        Image.fromarray((rng.random((48, 36)) * 255).astype(np.uint8), "L").resize((SW, SH), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    neb_field = np.clip(low_n1 * 0.65 + low_n2 * 0.35 - 0.35, 0.0, 0.65)

    aura_top = np.exp(-(((xx - SW * 0.50) / 410.0) ** 2 + ((yy - SH * 0.29) / 390.0) ** 2))
    aura_mid = np.exp(-(((xx - SW * 0.50) / 490.0) ** 2 + ((yy - SH * 0.42) / 430.0) ** 2))
    top_guard = np.clip((yy - SH * 0.03) / (SH * 0.09), 0.25, 1.0)
    bot_fade = np.clip((SH * 0.80 - yy) / (SH * 0.22), 0.0, 1.0)
    radial_core = np.exp(-(((xx - SW * 0.50) / 440.0) ** 2 + ((yy - SH * 0.36) / 400.0) ** 2))
    for c in range(3):
        base[..., c] += (
            aura_top * top_tint[c] + aura_mid * mid_tint[c] + neb_field * radial_core * wisp_tint[c]
        ) * bot_fade * top_guard

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGBA")
    star_lay = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_lay)
    sr, sg, sb = star_col
    for _ in range(star_count):
        sx = float(rng.uniform(36, SW - 36))
        sy = float(rng.uniform(44, SH * 0.70))
        a_scale = max(0.08, 1.0 - max(0.0, (sy - SH * 0.46) / (SH * 0.25)))
        al = int(rng.integers(70, 205) * a_scale)
        col = (sr, sg, sb, al) if rng.random() < 0.6 else (240, 214, 152, al)
        if rng.random() < 0.16:
            draw_four_point_star(sd, sx, sy, float(rng.uniform(4.5, 10.5)), col)
        else:
            rad = float(rng.uniform(1.0, 2.3))
            sd.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=col)

    return Image.alpha_composite(img, star_lay)


def bottom_obsidian_fade(im: Image.Image, fade_start: float = 0.70, fade_end: float = 0.85) -> Image.Image:
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    h, _, _ = arr.shape
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - fade_start) / max(1e-4, fade_end - fade_start), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    target = np.array([OBS[0], OBS[1], OBS[2]], dtype=np.float32)
    arr[..., :3] = arr[..., :3] * (1.0 - t[..., None]) + target * t[..., None]
    arr[..., 3] = 255.0
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def harmonize_woodcut_dark(
    im: Image.Image,
    fade_start: float = 0.70,
    fade_end: float = 0.85,
) -> Image.Image:
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    h, w, _ = arr.shape
    rgb = arr[..., :3]
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0

    dark_t = np.clip((0.14 - lum) / 0.14, 0.0, 1.0)
    target_obs = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    rgb = rgb * (1.0 - dark_t[..., None] * 0.65) + target_obs * (dark_t[..., None] * 0.65)

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    top_vig = np.clip((0.085 - yy) / 0.085, 0.0, 1.0) * 0.42
    side_vig = np.clip((np.abs(xx - 0.5) - 0.43) / 0.07, 0.0, 1.0) * 0.36
    vig = np.clip(top_vig + side_vig, 0.0, 0.52)
    rgb = rgb * (1.0 - vig[..., None]) + target_obs * vig[..., None]

    arr[..., :3] = np.clip(rgb, 0.0, 255.0)
    out = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    return bottom_obsidian_fade(out, fade_start=fade_start, fade_end=fade_end)


def crop_rws_inner(
    path: Path,
    crop_box: tuple[float, float, float, float],
    erase_numeral_box: tuple[float, float, float, float] | None = None,
    erase_mode: str = "median",
    erase_sig_box: tuple[float, float, float, float] | None = None,
) -> Image.Image:
    """净裁切 RWS1909 外边框及英文标题，并擦除顶部罗马字/底部签名。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = int(w * crop_box[0]), int(h * crop_box[1]), int(w * crop_box[2]), int(h * crop_box[3])
    arr = np.asarray(im, dtype=np.uint8).copy()

    def clear_box(box_rel: tuple[float, float, float, float], mode: str) -> None:
        bx0, by0, bx1, by1 = int(w * box_rel[0]), int(h * box_rel[1]), int(w * box_rel[2]), int(h * box_rel[3])
        bx0, by0 = max(0, bx0), max(0, by0)
        bx1, by1 = min(w, bx1), min(h, by1)
        if mode == "white_on_black":
            sub = arr[by0:by1, bx0:bx1].astype(np.float32)
            lum = (sub[..., 0] * 0.299 + sub[..., 1] * 0.587 + sub[..., 2] * 0.114) / 255.0
            mask = lum > 0.22
            sub[mask] = np.array([0.0, 0.0, 0.0], dtype=np.float32)
            arr[by0:by1, bx0:bx1] = sub.astype(np.uint8)
        elif mode == "ink_only":
            # For numerals near lines/foliage/rays (e.g. Pents03, Pents05, Cups04, 10_Wheel, 17_Star, 18_Moon),
            # sample sky color and replace dilated dark ink + gray AA halo while preserving saturated artwork.
            patch_l = arr[max(0, by0):min(h, by1), max(0, bx0 - 24):max(1, bx0 - 4)]
            patch_r = arr[max(0, by0):min(h, by1), min(w - 1, bx1 + 4):min(w, bx1 + 24)]
            patches = [p.reshape(-1, 3) for p in (patch_l, patch_r) if p.size > 0]
            comb = np.vstack(patches) if patches else np.array([[210, 210, 210]], dtype=np.uint8)
            lum_p = comb[:, 0] * 0.299 + comb[:, 1] * 0.587 + comb[:, 2] * 0.114
            blue_p = comb[(comb[:, 2].astype(np.int16) - comb[:, 0].astype(np.int16) > 12) & (lum_p > 130)]
            light_p = blue_p if len(blue_p) >= 8 else comb[lum_p > 110]
            bg_col = np.median(light_p if len(light_p) else comb, axis=0).astype(np.uint8)
            sub = arr[by0:by1, bx0:bx1].copy()
            sub_f = sub.astype(np.float32)
            sub_lum = sub_f[..., 0] * 0.299 + sub_f[..., 1] * 0.587 + sub_f[..., 2] * 0.114
            sat_diff = sub_f.max(axis=2) - sub_f.min(axis=2)
            dark = (sub_lum < 175.0) & (sat_diff < 52.0)
            dark_dil = np.asarray(
                Image.fromarray(dark.astype(np.uint8) * 255, "L").filter(ImageFilter.MaxFilter(3)),
                dtype=np.uint8,
            ) > 127
            dark_final = dark_dil & (sat_diff < 65.0) & (sub_lum < 205.0)
            sub[dark_final] = bg_col
            arr[by0:by1, bx0:bx1] = sub
        elif mode == "right_median":
            patch = arr[max(0, by0):min(h, by1), min(w - 1, bx1 + 4):min(w, bx1 + 28)]
            bg_col = np.median(patch.reshape(-1, 3), axis=0).astype(np.uint8) if patch.size else np.array([210, 210, 210], dtype=np.uint8)
            arr[by0:by1, bx0:bx1] = bg_col
        else:
            patch = arr[max(0, by0):min(h, by1), max(0, bx0 - 24):max(1, bx0 - 4)]
            bg_col = np.median(patch.reshape(-1, 3), axis=0).astype(np.uint8) if patch.size else np.array([210, 210, 210], dtype=np.uint8)
            arr[by0:by1, bx0:bx1] = bg_col

    if erase_numeral_box is not None:
        clear_box(erase_numeral_box, erase_mode)
    if erase_sig_box is not None:
        clear_box(erase_sig_box, "median")

    return Image.fromarray(arr[y0:y1, x0:x1], mode="RGB")


def strip_sky_mask(rgb_arr: np.ndarray, mode: str) -> np.ndarray:
    """用黑墨轮廓屏障法从顶部与上侧外缘泛洪剥离旧版天空，返回 True 表示天空背景。"""
    h, w, _ = rgb_arr.shape
    smooth = np.asarray(
        Image.fromarray(rgb_arr, "RGB").filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.8)),
        dtype=np.float32,
    )
    lum = (smooth[..., 0] * 0.299 + smooth[..., 1] * 0.587 + smooth[..., 2] * 0.114) / 255.0
    r, g, b = smooth[..., 0], smooth[..., 1], smooth[..., 2]
    sat = (smooth.max(axis=2) - smooth.min(axis=2)) / (smooth.max(axis=2) + 1e-3)

    if mode == "none":
        return np.zeros((h, w), dtype=bool)

    if mode == "black_and_cloud":
        # Flood-fill both pitch-black sky and light-gray smoke clouds from outer boundary
        sky_cand = (lum < 0.15) | ((lum > 0.54) & (sat < 0.15))
        sky = np.zeros((h, w), dtype=bool)
        q = deque()
        for x in range(w):
            for y in (0, 1, 2, h - 2, h - 1):
                if sky_cand[y, x] and not sky[y, x]:
                    sky[y, x] = True
                    q.append((y, x))
        for y in range(h):
            for x in (0, 1, w - 2, w - 1):
                if sky_cand[y, x] and not sky[y, x]:
                    sky[y, x] = True
                    q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not sky[ny, nx] and sky_cand[ny, nx]:
                    sky[ny, nx] = True
                    q.append((ny, nx))
        sky_er = np.asarray(Image.fromarray(sky.astype(np.uint8) * 255, "L").filter(ImageFilter.MinFilter(3)), dtype=np.uint8) > 127
        return sky_er

    if mode == "black":
        # Flood-fill pitch-black night sky ONLY from outer border, keeping 2px ink edges of interior figures intact
        sky_cand = lum < 0.15
        sky = np.zeros((h, w), dtype=bool)
        q = deque()
        for x in range(w):
            for y in (0, 1, 2):
                if sky_cand[y, x] and not sky[y, x]:
                    sky[y, x] = True
                    q.append((y, x))
        for y in range(int(h * 0.68)):
            for x in (0, 1, w - 2, w - 1):
                if sky_cand[y, x] and not sky[y, x]:
                    sky[y, x] = True
                    q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not sky[ny, nx] and sky_cand[ny, nx]:
                    sky[ny, nx] = True
                    q.append((ny, nx))
        # Erode slightly so outer black ink contours of towers/swords/windows stay crisp
        sky_er = np.asarray(Image.fromarray(sky.astype(np.uint8) * 255, "L").filter(ImageFilter.MinFilter(5)), dtype=np.uint8) > 127
        return sky_er

    if mode == "storm":
        sky_cand = (lum > 0.56) & (sat < 0.15)
        ink_barrier = lum < 0.36
        return sky_cand & (~ink_barrier)

    ink_barrier = lum < 0.36
    barrier_u8 = ink_barrier.astype(np.uint8) * 255
    barrier_closed = np.asarray(Image.fromarray(barrier_u8, "L").filter(ImageFilter.MaxFilter(3)), dtype=np.uint8) > 127

    if mode == "yellow":
        sky_cand = ((lum > 0.60) & ((r - b) > 32.0)) | ((lum > 0.80) & (sat < 0.25))
    elif mode == "orange":
        sky_cand = ((r - b) > 70.0) & (r > 145.0) & (g < 150.0)
    elif mode == "blue":
        sky_cand = ((lum > 0.45) & (b > r - 12.0) & (sat < 0.55)) | ((lum > 0.80) & (sat < 0.20))
    elif mode == "gray":
        sky_cand = (lum > 0.56) & (sat < 0.19)
    elif mode == "death_gray":
        sky_cand = (lum > 0.50) & (sat < 0.28)
    else:
        sky_cand = lum > 0.68

    passable = sky_cand & (~barrier_closed)
    sky = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, 1, 2):
            if passable[y, x] and not sky[y, x]:
                sky[y, x] = True
                q.append((y, x))
    for y in range(int(h * 0.65)):
        for x in (0, 1, w - 2, w - 1):
            if passable[y, x] and not sky[y, x]:
                sky[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not sky[ny, nx] and passable[ny, nx]:
                sky[ny, nx] = True
                q.append((ny, nx))

    sky_dil = np.asarray(Image.fromarray(sky.astype(np.uint8) * 255, "L").filter(ImageFilter.MaxFilter(5)), dtype=np.uint8) > 127
    return sky | (sky_dil & (~ink_barrier) & (lum > 0.48))


def stylize_rws_crop(
    cropped: Image.Image,
    sky_mode: str,
    palette: dict,
    seed: int,
    target_w: int = 840,
    max_h: int | None = None,
    paste_y: int | None = 94,
    dissolve_range: tuple[float, float] = (0.58, 0.78),
    feather_sides: bool = True,
    feather_tb: bool = False,
    feather_side_frac: float = 0.075,
    feather_tb_frac: float = 0.10,
    wide_oval: bool = False,
    circle_mask: bool = False,
    radial_oval: bool = False,
    ruby_boost_override: float | None = None,
    rotate_deg: float = 0.0,
    ring_style: str = "standard",
) -> Image.Image:
    """将裁切后的 RWS 1909 木刻原画转为 600×856 版 α 底图（超采样 1200×1712 合成 + 暗化调和）。"""
    c_arr = np.asarray(cropped, dtype=np.uint8)
    sky_mask = strip_sky_mask(c_arr, sky_mode)

    smooth_im = cropped.filter(ImageFilter.MedianFilter(3))
    arr = np.asarray(smooth_im, dtype=np.float32)
    raw_arr = np.asarray(cropped, dtype=np.float32)
    lum_s = (arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114) / 255.0
    lum_raw = (raw_arr[..., 0] * 0.299 + raw_arr[..., 1] * 0.587 + raw_arr[..., 2] * 0.114) / 255.0

    ink = np.clip((0.36 - lum_raw) / 0.22, 0.0, 1.0)
    step1 = np.clip((lum_s - 0.30) / 0.16, 0.0, 1.0)
    step2 = np.clip((lum_s - 0.62) / 0.16, 0.0, 1.0)

    sc = np.array(palette["suit_col"], dtype=np.float32)
    ac = np.array(palette["accent_col"], dtype=np.float32)
    gc = np.array(palette["gold_col"], dtype=np.float32)

    hi_mix = float(palette.get("hi_mix", 0.15))
    hi_scale = float(palette.get("hi_scale", 1.0))
    shadow_rgb = sc * 0.42 + np.array([14.0, 18.0, 30.0], dtype=np.float32)
    mid_rgb = ac * 0.72 + gc * 0.28
    hi_rgb = (gc * (1.0 - hi_mix) + np.array([255.0, 248.0, 228.0], dtype=np.float32) * hi_mix) * hi_scale

    cel_rgb = (
        shadow_rgb * (1.0 - step1[..., None])
        + mid_rgb * (step1[..., None] * (1.0 - step2[..., None]))
        + hi_rgb * (step2[..., None])
    )
    warm_red = np.clip((arr[..., 0] - arr[..., 2] - 32.0) / 96.0, 0.0, 1.0) * (1.0 - ink)
    ruby_gold = np.array([224.0, 96.0, 88.0], dtype=np.float32)
    rb = float(ruby_boost_override if ruby_boost_override is not None else palette.get("ruby_boost", 0.48))
    cel_rgb = cel_rgb * (1.0 - warm_red[..., None] * rb) + ruby_gold * (warm_red[..., None] * rb)

    ink_col = np.array([10.0, 12.0, 20.0], dtype=np.float32)
    out_rgb = cel_rgb * (1.0 - ink[..., None] * 0.92) + ink_col * (ink[..., None] * 0.92)

    ink_gx = np.abs(np.diff(ink, axis=1, prepend=ink[:, :1]))
    ink_gy = np.abs(np.diff(ink, axis=0, prepend=ink[:1, :]))
    rim_line = np.clip((ink_gx + ink_gy) * 1.9, 0.0, 1.0) * (~sky_mask)
    out_rgb = np.clip(out_rgb + (gc * 0.55 + ac * 0.45) * rim_line[..., None] * 0.72, 0, 255)

    alpha = (~sky_mask).astype(np.float32)
    ch, cw = alpha.shape
    cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)

    if sky_mode == "storm":
        radial_keep = np.exp(-(((cxx - cw * 0.5) / (cw * 0.40)) ** 2 + ((cyy - ch * 0.48) / (ch * 0.40)) ** 2))
        heart_or_sword = (arr[..., 0] - arr[..., 2] > 28) | ((arr[..., 2] > arr[..., 0] + 10) & (lum_s > 0.42))
        ink_only = (~heart_or_sword) & sky_mask & (lum_raw < 0.35)
        alpha = np.where(ink_only, np.clip(radial_keep * 0.42, 0, 0.42), alpha)
        alpha = np.where((~heart_or_sword) & (cyy < ch * 0.16), 0.0, alpha)

    if circle_mask:
        r_dist = np.hypot((cxx - cw * 0.5) / (cw * 0.48), (cyy - ch * 0.5) / (ch * 0.48))
        alpha *= np.clip((1.0 - r_dist) / 0.10, 0.0, 1.0)
    elif radial_oval:
        r_dist = np.hypot((cxx - cw * 0.5) / (cw * 0.50), (cyy - ch * 0.5) / (ch * 0.50))
        alpha *= np.clip((1.0 - r_dist) / 0.30, 0.0, 1.0)
    else:
        if feather_sides:
            side_mask = np.clip(np.minimum(cxx, cw - 1 - cxx) / (cw * feather_side_frac), 0.0, 1.0)
            alpha *= side_mask
        if feather_tb:
            tb_mask = np.clip(np.minimum(cyy, ch - 1 - cyy) / (ch * feather_tb_frac), 0.0, 1.0)
            alpha *= tb_mask
        if wide_oval:
            r_dist = np.hypot((cxx - cw * 0.5) / (cw * 0.50), (cyy - ch * 0.48) / (ch * 0.50))
            alpha *= np.clip((1.0 - r_dist) / 0.28, 0.0, 1.0)

    alpha_sm = np.asarray(
        Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8)),
        dtype=np.float32,
    ) / 255.0
    fg_rgba = Image.fromarray(np.dstack([out_rgb, np.clip(alpha_sm * 246.0, 0, 255)]).astype(np.uint8), mode="RGBA")

    if abs(rotate_deg) > 0.1:
        fg_rgba = fg_rgba.rotate(rotate_deg, expand=True, resample=Image.Resampling.BICUBIC)

    if max_h is not None:
        scale = min(target_w / fg_rgba.width, max_h / fg_rgba.height)
        tw = max(1, int(round(fg_rgba.width * scale)))
        th = max(1, int(round(fg_rgba.height * scale)))
    else:
        tw = target_w
        th = max(1, int(round(fg_rgba.height * tw / fg_rgba.width)))
    fg_scaled = fg_rgba.resize((tw, th), Image.Resampling.LANCZOS)

    layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    px = (SW - tw) // 2
    if paste_y is None:
        # Center inside upper art window (y = 120 .. 1180)
        py = max(110, int(round(SH * 0.39 - th * 0.5)))
        if py + th > int(SH * 0.74):
            py = max(96, int(SH * 0.74) - th)
    else:
        py = paste_y
    layer.alpha_composite(fg_scaled, (px, py))

    la = np.asarray(layer, dtype=np.float32)
    la_a = la[..., 3] / 255.0
    yy, _ = np.mgrid[0:SH, 0:SW].astype(np.float32)
    rng = np.random.default_rng(seed)
    noise_lo = np.asarray(
        Image.fromarray((rng.random((SH // 14, SW // 14)) * 255).astype(np.uint8), "L").resize((SW, SH), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    noise_hi = rng.random((SH, SW)).astype(np.float32)

    dy0, dy1 = SH * dissolve_range[0], SH * dissolve_range[1]
    y_prog = np.clip((yy - dy0) / max(1.0, dy1 - dy0), 0.0, 1.0)
    dissolve = np.clip(1.0 - (y_prog ** 1.1) * 1.15 + (noise_lo - 0.5) * 0.42 * y_prog + (noise_hi - 0.5) * 0.20 * y_prog, 0.0, 1.0)
    bot_guard = np.clip((SH * 0.79 - yy) / (SH * 0.08), 0.0, 1.0)
    final_a = la_a * dissolve * bot_guard
    la[..., 3] = np.clip(final_a * 255.0, 0, 255)
    body_final = Image.fromarray(la.astype(np.uint8), mode="RGBA")

    bg_tints = palette["bg_tints"]
    bg = make_cosmic_bg(bg_tints[0], bg_tints[1], seed=seed, star_col=palette["accent_col"], wisp_tint=bg_tints[2])

    ring_layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring_layer)
    rcx, rcy = (SW // 2, 700) if ring_style in ("legend", "emblem") else (SW, 980)
    gold_col = palette["gold_col"]
    acc_col = palette["accent_col"]
    if ring_style == "legend":
        rd.ellipse([rcx - 510, rcy - 510, rcx + 510, rcy + 510], outline=(*gold_col, 96), width=4)
        rd.ellipse([rcx - 440, rcy - 440, rcx + 440, rcy + 440], outline=(*acc_col, 68), width=2)
    elif ring_style == "emblem":
        rd.ellipse([rcx - 390, rcy - 390, rcx + 390, rcy + 390], outline=(*gold_col, 80), width=3)
        rd.ellipse([rcx - 310, rcy - 310, rcx + 310, rcy + 310], outline=(*acc_col, 52), width=2)
    else:
        rd.ellipse([rcx - 720, rcy - 720, rcx + 720, rcy + 720], outline=(*gold_col, 68), width=3)
        rd.ellipse([rcx - 560, rcy - 560, rcx + 560, rcy + 560], outline=(*acc_col, 50), width=2)
    bg = Image.alpha_composite(bg, ring_layer)

    aura_mask = Image.fromarray(np.clip(final_a * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(14))
    aura_a = np.asarray(aura_mask, dtype=np.float32) / 255.0
    aura_arr = np.zeros((SH, SW, 4), dtype=np.float32)
    aura_arr[..., 0], aura_arr[..., 1], aura_arr[..., 2] = acc_col
    aura_arr[..., 3] = np.clip((aura_a - final_a * 0.5) * 134.0, 0, 134)

    out = Image.alpha_composite(bg, Image.fromarray(aura_arr.astype(np.uint8), mode="RGBA"))
    out = Image.alpha_composite(out, body_final)

    sparks = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sparks)
    ys_e, xs_e = np.where((final_a > 0.14) & (y_prog > 0.06) & (yy < SH * 0.76))
    if len(ys_e) > 0:
        idx = rng.choice(len(ys_e), size=min(220, len(ys_e)), replace=False)
        for ii in idx:
            sx = float(xs_e[ii]) + float(rng.uniform(-16, 16))
            sy = float(ys_e[ii]) + float(rng.uniform(-10, 32))
            if sy > SH * 0.77:
                continue
            r = float(rng.uniform(1.2, 3.4))
            col = (*gold_col, int(rng.integers(140, 235))) if rng.random() < 0.55 else (*acc_col, int(rng.integers(140, 235)))
            if rng.random() < 0.22:
                draw_four_point_star(sd, sx, sy, r * 2.6, col)
            else:
                sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)

    composed = Image.alpha_composite(out, sparks)
    mid_im = composed.resize((CW, CH), Image.Resampling.LANCZOS)
    return harmonize_woodcut_dark(mid_im, fade_start=0.70, fade_end=0.85)


def build_special_cover_card(kind: str, seed: int) -> Image.Image:
    """用真实 RWS 1909 Cover_Rare.png 纹饰底版生成 blank_token（镀金空白牌）或 curse_oblivion（炭紫灰烬残页）。"""
    raw = Image.open(RWS_RAW / "Cover_Rare.png").convert("RGB")
    w, h = raw.size
    crop = raw.crop((int(w * 0.14), int(h * 0.10), int(w * 0.86), int(h * 0.82)))
    cw, ch = 740, 960
    crop = crop.resize((cw, ch), Image.Resampling.LANCZOS)
    arr = np.asarray(crop, dtype=np.float32)
    lum = (arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114) / 255.0

    # Extract high-contrast woodcut pattern from the Cover_Rare rosette lattice
    pattern = np.clip((lum - 0.36) / 0.48, 0.0, 1.0)

    if kind == "blank_token":
        card_rgba = np.zeros((ch, cw, 4), dtype=np.float32)
        base_col = np.array([28.0, 24.0, 18.0], dtype=np.float32)
        gold_etch = np.array([154.0, 128.0, 76.0], dtype=np.float32)
        # Subtle muted center so it reads as an empty parchment/obsidian blank tarot card
        cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        center_quiet = np.exp(-(((cxx - cw * 0.5) / (cw * 0.28)) ** 2 + ((cyy - ch * 0.48) / (ch * 0.28)) ** 2))
        pat_vis = pattern * (0.42 - 0.26 * center_quiet)
        card_rgba[..., :3] = base_col * (1.0 - pat_vis[..., None]) + gold_etch * pat_vis[..., None]
        card_rgba[..., 3] = 242.0
        card_im = Image.fromarray(np.clip(card_rgba, 0, 255).astype(np.uint8), mode="RGBA")
        cd = ImageDraw.Draw(card_im)
        cd.rectangle([16, 16, cw - 17, ch - 17], outline=(232, 198, 124, 240), width=6)
        cd.rectangle([34, 34, cw - 35, ch - 35], outline=(182, 150, 92, 185), width=2)
        # Subtle 0-arcana star medallion in the blank center
        cx, cy = cw // 2, int(ch * 0.47)
        cd.ellipse([cx - 96, cy - 96, cx + 96, cy + 96], outline=(228, 194, 124, 145), width=3)
        cd.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], outline=(212, 180, 118, 110), width=2)
        draw_four_point_star(cd, cx, cy, 42, (238, 212, 148, 180))

        bg = make_cosmic_bg((34, 30, 22), (22, 18, 14), seed=seed, star_col=(236, 210, 148), wisp_tint=(56, 46, 28))
        # Feather bottom of blank card cleanly before obsidian fade
        ca = np.asarray(card_im, dtype=np.float32)
        ca[..., 3] *= np.clip((ch * 0.94 - cyy) / (ch * 0.14), 0.0, 1.0)
        card_im = Image.fromarray(ca.astype(np.uint8), mode="RGBA")
        bg.alpha_composite(card_im, ((SW - cw) // 2, 120))
    else:
        # curse_oblivion: tattered ash-eroded tarot fragment in deep violet charcoal
        rng = np.random.default_rng(seed)
        card_rgba = np.zeros((ch, cw, 4), dtype=np.float32)
        dark_ash = np.array([18.0, 12.0, 26.0], dtype=np.float32)
        violet_ink = np.array([148.0, 102.0, 186.0], dtype=np.float32)
        card_rgba[..., :3] = dark_ash * (1.0 - pattern[..., None] * 0.72) + violet_ink * (pattern[..., None] * 0.72)

        n_lo = np.asarray(
            Image.fromarray((rng.random((20, 16)) * 255).astype(np.uint8), "L").resize((cw, ch), Image.Resampling.BICUBIC),
            dtype=np.float32,
        ) / 255.0
        n_hi = rng.random((ch, cw)).astype(np.float32)
        cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        edge_dist = np.minimum(np.minimum(cxx, cw - 1 - cxx) / (cw * 0.22), np.minimum(cyy, ch - 1 - cyy) / (ch * 0.22))
        erode = edge_dist + (n_lo - 0.45) * 0.65 + (n_hi - 0.5) * 0.22
        alpha = np.clip((erode - 0.18) / 0.24, 0.0, 1.0)
        # Elliptical radial fade to eliminate any subtle tilted-rectangle contour
        r_dist = np.hypot((cxx - cw * 0.5) / (cw * 0.46), (cyy - ch * 0.5) / (ch * 0.46))
        alpha *= np.clip((1.0 - r_dist) / 0.38, 0.0, 1.0)
        # Ember violet glow along burning torn edge
        ember = np.clip(1.0 - np.abs(erode - 0.28) * 6.0, 0.0, 1.0)
        card_rgba[..., :3] = np.clip(card_rgba[..., :3] + np.array([196.0, 126.0, 232.0]) * ember[..., None] * 0.65, 0, 255)
        card_rgba[..., 3] = alpha * 244.0

        card_im = Image.fromarray(card_rgba.astype(np.uint8), mode="RGBA").rotate(-7, expand=True, resample=Image.Resampling.BICUBIC)
        pal = SUIT_PALETTES["curse"]
        bg = make_cosmic_bg(*pal["bg_tints"][:2], seed=seed, star_col=pal["accent_col"], wisp_tint=pal["bg_tints"][2])
        bg.alpha_composite(card_im, ((SW - card_im.width) // 2, 105))

        # Drifting ash flecks
        sp = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sp)
        for _ in range(140):
            sx = float(rng.uniform(160, SW - 160))
            sy = float(rng.uniform(120, SH * 0.74))
            r = float(rng.uniform(1.4, 3.8))
            sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(176, 120, 214, int(rng.integers(90, 200))))
        bg = Image.alpha_composite(bg, sp)

    mid_im = bg.resize((CW, CH), Image.Resampling.LANCZOS)
    return harmonize_woodcut_dark(mid_im, fade_start=0.70, fade_end=0.85)


def build_arcana_plate(src_file: str, erase_box: tuple[float, float, float, float], erase_mode: str, seed: int) -> Image.Image:
    """生成低对比暗金铜版蚀刻大阿卡纳底板 (_arcana_*.webp)，供待绘角色卡诚实背景使用。"""
    cropped = crop_rws_inner(
        RWS_RAW / src_file,
        crop_box=(0.056, 0.042, 0.944, 0.888),
        erase_numeral_box=erase_box,
        erase_mode=erase_mode,
    )
    sw_s = 880
    sh_s = int(round(sw_s * cropped.height / cropped.width))
    scaled = cropped.resize((sw_s, sh_s), Image.Resampling.LANCZOS)

    # Compute DoG, gradient, and ink edges directly on the artwork before pasting onto obsidian
    # so the top/side paste edges never create artificial horizontal/vertical bright lines!
    s_arr = np.asarray(scaled, dtype=np.float32)
    s_lum = (s_arr[..., 0] * 0.299 + s_arr[..., 1] * 0.587 + s_arr[..., 2] * 0.114) / 255.0
    s_lum_u8 = np.clip(s_lum * 255.0, 0, 255).astype(np.uint8)
    b_near = np.asarray(Image.fromarray(s_lum_u8, "L").filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32) / 255.0
    b_far = np.asarray(Image.fromarray(s_lum_u8, "L").filter(ImageFilter.GaussianBlur(3.2)), dtype=np.float32) / 255.0
    s_dog = np.clip((b_near - b_far) * 5.8, 0.0, 1.0)
    gx = np.abs(np.diff(s_lum, axis=1, prepend=s_lum[:, :1]))
    gy = np.abs(np.diff(s_lum, axis=0, prepend=s_lum[:1, :]))
    s_grad = np.clip((gx + gy) * 3.6, 0.0, 1.0)
    s_ink = np.clip((0.36 - s_lum) / 0.22, 0.0, 1.0)
    ink_gx = np.abs(np.diff(s_ink, axis=1, prepend=s_ink[:, :1]))
    ink_gy = np.abs(np.diff(s_ink, axis=0, prepend=s_ink[:1, :]))
    s_line = np.clip(np.maximum(s_grad, np.maximum(s_dog, (ink_gx + ink_gy) * 1.4)), 0.0, 1.0)

    line_strength = np.zeros((SH, SW), dtype=np.float32)
    lum = np.zeros((SH, SW), dtype=np.float32)
    ink_edge = np.ones((SH, SW), dtype=np.float32)
    px0 = (SW - sw_s) // 2
    py0 = 92
    py1 = min(SH, py0 + sh_s)
    copy_h = py1 - py0
    line_strength[py0:py1, px0:px0 + sw_s] = s_line[:copy_h]
    lum[py0:py1, px0:px0 + sw_s] = s_lum[:copy_h]
    ink_edge[py0:py1, px0:px0 + sw_s] = s_ink[:copy_h]

    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    hatch = np.clip((0.5 + 0.5 * np.cos((xx + yy) * 0.52) - 0.52) / 0.48, 0.0, 1.0)
    side_fade = np.clip(np.minimum(xx - px0 - 12.0, px0 + sw_s - 12.0 - xx) / 100.0, 0.0, 1.0)
    top_fade = np.clip((yy - (py0 + 8.0)) / 95.0, 0.0, 1.0)
    bot_fade = np.clip((SH * 0.78 - yy) / (SH * 0.20), 0.0, 1.0)
    mask = side_fade * top_fade * bot_fade

    # Low-contrast (~28%-32% dark antique gold etching over #08090e obsidian)
    etch_val = np.clip(line_strength * 0.85 + hatch * (1.0 - ink_edge) * 0.14 + lum * 0.10, 0.0, 1.0) * mask
    gold_foil = np.array([156.0, 128.0, 74.0], dtype=np.float32)
    out = np.zeros((SH, SW, 4), dtype=np.float32)
    out[..., 0] = 8.0 + etch_val * gold_foil[0] * 0.68
    out[..., 1] = 9.0 + etch_val * gold_foil[1] * 0.68
    out[..., 2] = 14.0 + etch_val * gold_foil[2] * 0.68
    out[..., 3] = 255.0

    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGBA")
    ring = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([SW // 2 - 430, 680 - 430, SW // 2 + 430, 680 + 430], outline=(186, 152, 88, 36), width=2)
    rd.ellipse([SW // 2 - 340, 680 - 340, SW // 2 + 340, 680 + 340], outline=(186, 152, 88, 24), width=2)
    im = Image.alpha_composite(im, ring)

    mid_im = im.resize((CW, CH), Image.Resampling.LANCZOS)
    return harmonize_woodcut_dark(mid_im, fade_start=0.70, fade_end=0.85)


def build_jobs() -> list[dict]:
    jobs: list[dict] = []

    # 1. 56 张公共小阿卡纳
    suit_prefix_map = {"sword": "Swords", "cup": "Cups", "wand": "Wands", "coin": "Pents"}
    rank_to_num = {
        "A": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "10": 10,
        "page": 11, "knight": 12, "queen": 13, "king": 14,
    }
    pub_cards = json.loads((DATA_DIR / "cards_public.json").read_text(encoding="utf-8"))
    for idx, card in enumerate(pub_cards):
        cid = card["id"]
        suit = card["suit"]
        num = rank_to_num[card["rank"]]
        src_file = f"{suit_prefix_map[suit]}{num:02d}.png"
        is_numeral = 2 <= num <= 10
        y1 = 0.935 if is_numeral else 0.888
        erase_box = (0.38, 0.024, 0.62, 0.080) if is_numeral else None
        erase_mode = "median"
        if src_file in ("Swords09.png", "Swords10.png"):
            erase_mode = "white_on_black"
            erase_box = (0.38, 0.024, 0.62, 0.074)
        elif src_file in ("Swords04.png", "Cups04.png", "Pents03.png", "Pents05.png", "Wands09.png", "Wands10.png"):
            erase_mode = "ink_only"
            if src_file == "Pents03.png":
                erase_box = (0.450, 0.028, 0.550, 0.072)
            elif src_file == "Pents05.png":
                erase_box = (0.455, 0.028, 0.545, 0.065)
            elif src_file == "Swords04.png":
                erase_box = (0.43, 0.028, 0.56, 0.068)
            elif src_file == "Cups04.png":
                erase_box = (0.440, 0.028, 0.555, 0.076)
            elif src_file in ("Wands09.png", "Wands10.png"):
                erase_box = (0.42, 0.024, 0.58, 0.073)
        elif src_file == "Wands06.png":
            erase_box = (0.41, 0.024, 0.555, 0.080)
        elif src_file == "Cups08.png":
            erase_box = (0.38, 0.024, 0.62, 0.088)
        elif src_file == "Pents06.png":
            erase_box = (0.42, 0.024, 0.58, 0.063)

        jobs.append({
            "kind": "full_rws",
            "id": cid,
            "src": src_file,
            "crop_box": (0.056, 0.036, 0.944, y1),
            "erase_box": erase_box,
            "erase_mode": erase_mode,
            "sky_mode": CARD_SKY_MODES[src_file],
            "palette": suit,
            "seed": 6100 + idx,
            "target_w": 830,
            "paste_y": 96,
            "ruby_boost_override": 0.82 if cid == "sword_03" else None,
            "ring_style": "legend" if card["rarity"] == "rare" else "standard",
            "quality": 90,
        })

    # 2. 4 张正位传说牌（深沉古铜暗金×柔和宽椭圆融入 #08090e，无直方框切边）
    legend_specs = [
        ("legend_chariot", "07_Chariot.png", (0.42, 0.026, 0.58, 0.074), "median", "yellow", 6301),
        ("legend_emperor", "04_Emperor.png", (0.42, 0.026, 0.58, 0.078), "median", "orange", 6302),
        ("legend_death", "13_Death.png", (0.41, 0.026, 0.59, 0.076), "white_on_black", "death_gray", 6303),
        ("legend_tower", "16_Tower.png", (0.40, 0.026, 0.60, 0.078), "right_median", "black_and_cloud", 6304),
    ]
    for cid, src, ebox, emode, smode, seed in legend_specs:
        jobs.append({
            "kind": "full_rws",
            "id": cid,
            "src": src,
            "crop_box": (0.056, 0.036, 0.944, 0.888),
            "erase_box": ebox,
            "erase_mode": emode,
            "sky_mode": smode,
            "palette": "legend",
            "seed": seed,
            "target_w": 960,
            "paste_y": 84,
            "dissolve_range": (0.53, 0.73),
            "feather_tb": True,
            "feather_side_frac": 0.18,
            "feather_tb_frac": 0.14,
            "wide_oval": True,
            "ruby_boost_override": None,
            "ring_style": "legend",
            "quality": 90,
        })

    # 3. 21 张杂项局部木刻特写 (tuple: cid, src, cbox, smode, pal, seed, tw, mh, cmask, oval, ebox, rot)
    misc_specs = [
        # 4 基础牌
        ("basic_sword_strike", "Swords01.png", (0.16, 0.04, 0.84, 0.69), "gray", "sword", 6401, 820, 920, False, True, False, 0.0),
        ("basic_wand_strike", "Wands01.png", (0.16, 0.04, 0.84, 0.72), "gray", "wand", 6402, 820, 920, False, True, False, 0.0),
        ("basic_cup_guard", "Cups01.png", (0.18, 0.04, 0.82, 0.69), "gray", "cup", 6403, 820, 920, False, True, False, 0.0),
        ("basic_coin_guard", "Pents01.png", (0.18, 0.14, 0.84, 0.66), "gray", "coin", 6404, 840, 880, False, True, False, 0.0),
        # 6 状态牌（偏锈红暗焰木刻）
        ("status_mist", "Cups07.png", (0.29, 0.13, 0.71, 0.47), "blue", "status", 6501, 800, 880, False, True, False, 0.0),
        ("status_scorch", "16_Tower.png", (0.30, 0.18, 0.66, 0.48), "black", "status", 6502, 820, 860, False, True, False, 0.0),
        ("status_rust", "10_Wheel_of_Fortune.png", (0.21, 0.30, 0.79, 0.72), "none", "status", 6503, 760, 760, True, False, False, 0.0),
        ("status_crack", "16_Tower.png", (0.43, 0.05, 0.92, 0.40), "black_and_cloud", "status", 6504, 820, 860, False, True, (0.44, 0.032, 0.56, 0.074), 0.0),
        ("status_chills", "Cups08.png", (0.08, 0.13, 0.46, 0.86), "blue", "status_cold", 6505, 680, 960, False, True, False, 0.0),
        ("status_splinter", "Swords09.png", (0.08, 0.09, 0.86, 0.45), "black", "status", 6506, 860, 820, False, True, False, -18.0),
        # 6 诅咒牌（偏深紫炭黑木刻）
        ("curse_confusion", "09_Hermit.png", (0.06, 0.11, 0.28, 0.39), "blue", "curse", 6601, 660, 860, False, True, False, -8.0),
        ("curse_obsession", "Pents04.png", (0.28, 0.47, 0.72, 0.66), "gray", "curse", 6602, 820, 820, False, True, False, 0.0),
        ("curse_fetter", "15_Devil.png", (0.35, 0.72, 0.65, 0.84), "none", "curse", 6603, 860, 760, False, True, False, 0.0),
        ("curse_decay", "13_Death.png", (0.45, 0.10, 0.86, 0.275), "gray", "curse", 6604, 820, 780, False, True, False, 0.0),
        ("curse_omen", "18_Moon.png", (0.22, 0.08, 0.78, 0.46), "blue", "curse", 6605, 780, 820, False, True, False, 0.0),
        # 4 衍生图标牌
        ("coin_token", "Pents06.png", (0.7357, 0.0577, 0.9392, 0.1798), "gray", "coin", 6701, 680, 680, True, False, False, 0.0),
        ("sword_token", "Swords01.png", (0.26, 0.04, 0.74, 0.46), "gray", "sword", 6702, 720, 820, False, True, False, -16.0),
        ("cup_token", "Cups04.png", (0.06, 0.27, 0.52, 0.63), "blue", "cup", 6703, 760, 840, False, True, False, 0.0),
        ("wand_token", "Wands01.png", (0.31, 0.05, 0.58, 0.43), "gray", "wand", 6704, 680, 840, False, True, False, 14.0),
    ]
    for cid, src, cbox, smode, pal, seed, tw, mh, cmask, oval, ebox_or_false, rot in misc_specs:
        ebox = ebox_or_false if isinstance(ebox_or_false, tuple) else None
        jobs.append({
            "kind": "detail_rws",
            "id": cid,
            "src": src,
            "crop_box": cbox,
            "erase_box": ebox,
            "erase_mode": "median",
            "sky_mode": smode,
            "palette": pal,
            "seed": seed,
            "target_w": tw,
            "max_h": mh,
            "circle_mask": cmask,
            "radial_oval": oval,
            "rotate_deg": rot,
            "ring_style": "emblem",
            "quality": 90,
        })

    jobs.append({"kind": "special_cover", "id": "curse_oblivion", "seed": 6606, "quality": 90})
    jobs.append({"kind": "special_cover", "id": "blank_token", "seed": 6705, "quality": 90})

    # 4. 8 张大阿卡纳暗纹底板
    arcana_specs = [
        ("_arcana_chatgpt", "01_Magician.png", (0.44, 0.024, 0.56, 0.076), "median", 6801),
        ("_arcana_gemini", "06_Lovers.png", (0.41, 0.024, 0.59, 0.076), "median", 6802),
        ("_arcana_claude", "08_Strength.png", (0.40, 0.024, 0.60, 0.080), "median", 6803),
        ("_arcana_qwen", "10_Wheel_of_Fortune.png", (0.442, 0.024, 0.535, 0.073), "ink_only", 6804),
        ("_arcana_glm", "11_Justice.png", (0.40, 0.024, 0.60, 0.080), "median", 6805),
        ("_arcana_grok", "15_Devil.png", (0.42, 0.024, 0.58, 0.065), "white_on_black", 6806),
        ("_arcana_deepseek", "17_Star.png", (0.40, 0.024, 0.60, 0.063), "ink_only", 6807),
        ("_arcana_kimi", "18_Moon.png", (0.40, 0.024, 0.60, 0.071), "ink_only", 6808),
    ]
    for cid, src, ebox, emode, seed in arcana_specs:
        jobs.append({
            "kind": "arcana_plate",
            "id": cid,
            "src": src,
            "erase_box": ebox,
            "erase_mode": emode,
            "seed": seed,
            "quality": 90,
        })

    return jobs


def run_job(job: dict) -> tuple[str, int]:
    CARDS_OUT.mkdir(parents=True, exist_ok=True)
    cid = job["id"]
    kind = job["kind"]
    if kind == "full_rws":
        cropped = crop_rws_inner(
            RWS_RAW / job["src"],
            crop_box=job["crop_box"],
            erase_numeral_box=job["erase_box"],
            erase_mode=job["erase_mode"],
        )
        im = stylize_rws_crop(
            cropped,
            sky_mode=job["sky_mode"],
            palette=SUIT_PALETTES[job["palette"]],
            seed=job["seed"],
            target_w=job["target_w"],
            paste_y=job["paste_y"],
            dissolve_range=job.get("dissolve_range", (0.58, 0.78)),
            feather_tb=job.get("feather_tb", False),
            feather_side_frac=job.get("feather_side_frac", 0.075),
            feather_tb_frac=job.get("feather_tb_frac", 0.10),
            wide_oval=job.get("wide_oval", False),
            ruby_boost_override=job.get("ruby_boost_override"),
            ring_style=job["ring_style"],
        )
    elif kind == "detail_rws":
        cropped = crop_rws_inner(
            RWS_RAW / job["src"],
            crop_box=job["crop_box"],
            erase_numeral_box=job["erase_box"],
            erase_mode=job["erase_mode"],
        )
        im = stylize_rws_crop(
            cropped,
            sky_mode=job["sky_mode"],
            palette=SUIT_PALETTES[job["palette"]],
            seed=job["seed"],
            target_w=job["target_w"],
            max_h=job["max_h"],
            paste_y=None,
            dissolve_range=(0.60, 0.79),
            feather_sides=not job["circle_mask"],
            feather_tb=not job["circle_mask"] and not job["radial_oval"],
            circle_mask=job["circle_mask"],
            radial_oval=job["radial_oval"],
            rotate_deg=job["rotate_deg"],
            ring_style="emblem",
        )
    elif kind == "special_cover":
        im = build_special_cover_card(cid, seed=job["seed"])
    elif kind == "arcana_plate":
        im = build_arcana_plate(job["src"], job["erase_box"], job["erase_mode"], seed=job["seed"])
    else:
        raise ValueError(f"Unknown job kind: {kind}")

    out_webp = im.convert("RGB").resize((FW, FH), Image.Resampling.LANCZOS)
    dst = CARDS_OUT / f"{cid}.webp"
    out_webp.save(dst, format="WEBP", quality=job["quality"], method=6)
    return cid, dst.stat().st_size


def transcode_finalized_chars() -> list[tuple[str, int]]:
    mapping = [
        ("grok_c01", V3_ASSETS / "v3a_grok_axe.png"),
        ("deepseek_c01", V3_ASSETS / "v3a_ds_tail.png"),
        ("deepseek_c08", V3_ASSETS / "v3a_ds_hope.png"),
    ]
    res = []
    for cid, src in mapping:
        im = Image.open(src).convert("RGBA")
        im = bottom_obsidian_fade(im, fade_start=0.70, fade_end=0.85)
        out_webp = im.convert("RGB").resize((FW, FH), Image.Resampling.LANCZOS)
        dst = CARDS_OUT / f"{cid}.webp"
        out_webp.save(dst, format="WEBP", quality=92, method=6)
        res.append((cid, dst.stat().st_size))
    return res


def build_overview_9x9() -> Path:
    """生成 9×9 总览拼接校验图：81 张韦特派生牌（公共 56 + 传说 4 + 基础 4 + 状态 6 + 诅咒 6 + 衍生 5），带中文牌名标签。"""
    pub_cards = json.loads((DATA_DIR / "cards_public.json").read_text(encoding="utf-8"))
    misc_cards = json.loads((DATA_DIR / "cards_misc.json").read_text(encoding="utf-8"))
    ordered = [(c["id"], c["name"], c.get("suit", "none"), c.get("pool", "public")) for c in pub_cards]
    ordered += [(c["id"], c["name"], c.get("suit", "none"), c.get("pool", "misc")) for c in misc_cards]
    assert len(ordered) == 81, f"Expected 81 RWS-derived cards, got {len(ordered)}"

    tw, th = 190, 271  # exact 450:642 aspect
    label_h = 34
    cols, rows = 9, 9
    pad_x, pad_y = 14, 14
    margin_x, margin_y = 32, 86
    W = margin_x * 2 + cols * tw + (cols - 1) * pad_x
    H = margin_y + rows * (th + label_h + pad_y) + 28

    sheet = Image.new("RGB", (W, H), (10, 11, 16))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(26, bold=True)
    f_sub = load_font(14, bold=False)
    f_name = load_font(12, bold=True)
    f_id = load_font(10, bold=False)

    d.text((margin_x, 20), "全 81 张韦特 1909 公共 / 传说 / 杂项木刻版 α 总览校验图 (9×9)", fill=(242, 214, 146), font=f_title)
    d.text((margin_x, 54), "统一 450×642 WebP · 裁除白边与英文标题 · 擦除旧罗马字 · 底部 #08090e 渐隐暗底", fill=(182, 174, 158), font=f_sub)

    border_colors = {
        "sword": (124, 198, 232),
        "cup": (106, 208, 196),
        "wand": (228, 146, 86),
        "coin": (214, 182, 102),
        "legend": (244, 210, 126),
        "status": (214, 96, 82),
        "curse": (168, 114, 206),
        "token": (184, 192, 208),
        "basic": (176, 172, 164),
    }

    for i, (cid, cname, suit, pool) in enumerate(ordered):
        col = i % cols
        row = i // cols
        x = margin_x + col * (tw + pad_x)
        y = margin_y + row * (th + label_h + pad_y)
        p = CARDS_OUT / f"{cid}.webp"
        thumb = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        bcol = border_colors.get(pool if pool in border_colors else suit, (150, 140, 120))
        d.rectangle([x, y, x + tw - 1, y + th - 1], outline=bcol, width=1)
        d.text((x + 2, y + th + 3), cname, fill=(238, 232, 220), font=f_name)
        d.text((x + 2, y + th + 19), cid, fill=(142, 138, 130), font=f_id)

    V3_OUT.mkdir(parents=True, exist_ok=True)
    out_path = V3_OUT / "2026-11-20_全81张韦特公共传说杂项木刻总览.png"
    sheet.save(out_path, optimize=True)
    return out_path


def main() -> None:
    jobs = build_jobs()
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        for cid, sz in ex.map(run_job, jobs):
            results.append((cid, sz))

    char_res = transcode_finalized_chars()
    overview = build_overview_9x9()

    print(f"[OK] RWS+Arcana WebPs: {len(results)} files")
    print(f"[OK] Finalized Char WebPs: {len(char_res)} files -> {[r[0] for r in char_res]}")
    print(f"[OK] Total WebPs written: {len(results) + len(char_res)}")
    print(f"[OK] 9x9 overview: {overview} ({overview.stat().st_size} B)")


if __name__ == "__main__":
    main()
