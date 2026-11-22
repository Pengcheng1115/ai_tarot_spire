"""
Build redesigned character deck card masters (v3) in unified Rider-Waite-Smith x P5R woodcut astral style:
- Variant alpha (v3a_*): Pure dark-cosmic woodcut assimilation (deep #090a10 obsidian ground, high-contrast black ink,
  suit-tinted atmospheric highlights, zero cel-shading or cream borders).
- Variant beta (v3b_*): Optional gilded tarot-plate halo / star-orbit prestige treatment for rare ultimates.
Also builds side-by-side reference & before/after comparison sheet for the visual recognition gate.
"""

from __future__ import annotations

import shutil
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
RAW_V3 = ROOT / "美术母版" / "卡牌风格方案_v3" / "raw"
ASSETS_V3 = ROOT / "美术母版" / "卡牌风格方案_v3" / "assets"
OUT_V3 = ROOT / "美术母版" / "卡牌风格方案_v3"
WEB_ASSETS = ROOT / "美术母版" / "动态卡面实验" / "web_demo" / "card_styles" / "assets"
ASSETS_V2 = ROOT / "美术母版" / "卡牌风格方案_v2" / "assets"
REF_DIR = ROOT / "美术母版" / "标准人设参考"

ASSETS_V3.mkdir(parents=True, exist_ok=True)
WEB_ASSETS.mkdir(parents=True, exist_ok=True)

CW, CH = 600, 856
OBS = (8, 9, 14)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def bottom_obsidian_fade(im: Image.Image, fade_start: float = 0.72, fade_end: float = 0.87) -> Image.Image:
    """Apply smooth bottom fade into #08090e so Layout 1A rule text sits cleanly without cropping focus."""
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    h, w, _ = arr.shape
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - fade_start) / max(1e-4, fade_end - fade_start), 0.0, 1.0)
    # Ease-in-out curve for crisp bottom chamber readability
    t = t * t * (3.0 - 2.0 * t)
    target = np.array([OBS[0], OBS[1], OBS[2]], dtype=np.float32)
    arr[..., :3] = arr[..., :3] * (1.0 - t[..., None]) + target * t[..., None]
    arr[..., 3] = 255.0
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def harmonize_woodcut_dark(im: Image.Image, suit_tint: tuple[int, int, int], spark_seed: int | None = None) -> Image.Image:
    """Pull near-black floor cleanly toward #090a10 and subtly blend corners into dark astral obsidian."""
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    h, w, _ = arr.shape
    rgb = arr[..., :3]
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0

    # Gently pull very dark tones down toward #090a10 to prevent muddy dark gray boxes
    dark_t = np.clip((0.14 - lum) / 0.14, 0.0, 1.0)
    target_obs = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    rgb = rgb * (1.0 - dark_t[..., None] * 0.65) + target_obs * (dark_t[..., None] * 0.65)

    # Top subtle vignette so top Cost octagon and Roman zenith pill stay high-contrast
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    top_vig = np.clip((0.075 - yy) / 0.075, 0.0, 1.0) * 0.36
    side_vig = np.clip((np.abs(xx - 0.5) - 0.44) / 0.06, 0.0, 1.0) * 0.32
    vig = np.clip(top_vig + side_vig, 0.0, 0.45)
    rgb = rgb * (1.0 - vig[..., None]) + target_obs * vig[..., None]

    arr[..., :3] = np.clip(rgb, 0.0, 255.0)
    out = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    out = bottom_obsidian_fade(out, fade_start=0.71, fade_end=0.86)

    if spark_seed is not None:
        rng = np.random.default_rng(spark_seed)
        sp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sp)
        for _ in range(28):
            sx = int(rng.integers(24, w - 24))
            sy = int(rng.integers(45, int(h * 0.68)))
            r = int(rng.integers(1, 3))
            alpha = int(rng.integers(110, 210))
            col = (*suit_tint, alpha)
            if r >= 2:
                sd.line([(sx - r - 2, sy), (sx + r + 2, sy)], fill=col, width=1)
                sd.line([(sx, sy - r - 2), (sx, sy + r + 2)], fill=col, width=1)
            else:
                sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
        out = Image.alpha_composite(out, sp)

    return out


def build_grok_axe(beta: bool = False) -> Image.Image:
    raw = Image.open(RAW_V3 / "raw_grok_c01_axe.png").convert("RGBA")
    w, h = raw.size  # 896x1200 -> trim 28px each side (3.1%) to hit exact 600:856 preserving cuff & blade
    cropped = raw.crop((28, 0, w - 28, h)).resize((CW, CH), Image.Resampling.LANCZOS)
    return harmonize_woodcut_dark(
        cropped,
        suit_tint=(244, 198, 128),
        spark_seed=9101 if beta else None,
    )


def build_ds_tail(beta: bool = False) -> Image.Image:
    raw = Image.open(RAW_V3 / "raw_deepseek_c01_tail.png").convert("RGBA")
    # Crop 6px top & 4px sides to scrub tiny hairline paper edge before fitting onto obsidian base
    clean = raw.crop((4, 6, raw.width - 4, raw.height))
    scaled = clean.resize((CW, int(round(CW * clean.height / clean.width))), Image.Resampling.LANCZOS)  # ~600x802
    canvas = Image.new("RGBA", (CW, CH), (*OBS, 255))
    canvas.alpha_composite(scaled, (0, 14))
    return harmonize_woodcut_dark(
        canvas,
        suit_tint=(140, 226, 255),
        spark_seed=9202 if beta else None,
    )


def _prep_ds_hope_crop() -> Image.Image:
    raw = Image.open(RAW_V3 / "raw_deepseek_c08_hope.png").convert("RGB")
    # Remove outer paper border without slicing central star zenith tip (starts y >= 4)
    cropped = raw.crop((20, 4, raw.width - 20, raw.height - 4))
    arr = np.asarray(cropped, dtype=np.uint8).copy()
    ch, cw, _ = arr.shape
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    sat = arr.max(axis=2).astype(np.float32) - arr.min(axis=2).astype(np.float32)
    yy, xx = np.mgrid[0:ch, 0:cw]
    # Scrub outer side paper margins and the entire top cream margin bar (leaving black star spire completely intact)
    edge_frame = (
        ((xx < 12) | (xx >= cw - 12)) & (lum > 150.0)
    ) | (
        (yy < 16) & (lum > 160.0) & (sat < 48.0)
    )
    arr[edge_frame] = np.array([9, 10, 16], dtype=np.uint8)
    return Image.fromarray(arr, mode="RGB")


def build_ds_hope_alpha() -> Image.Image:
    """Variant alpha: convert outer cream sky wedges cleanly up to black-ink silhouette via BFS flood-fill (zero aura blobs)."""
    cropped = _prep_ds_hope_crop()
    arr = np.asarray(cropped, dtype=np.float32)
    ch, cw, _ = arr.shape
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    sat = arr.max(axis=2) - arr.min(axis=2)

    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    nx, ny = xx / cw, yy / ch

    # Tight INTERIOR-only character safety guards (never extending past her ink silhouette into outer sky!)
    face_in = (((nx - 0.50) / 0.065) ** 2 + ((ny - 0.30) / 0.055) ** 2) < 1.0
    torso_in = (((nx - 0.50) / 0.055) ** 2 + ((ny - 0.48) / 0.085) ** 2) < 1.0
    apron_in = (((nx - 0.50) / 0.085) ** 2 + ((ny - 0.62) / 0.105) ** 2) < 1.0
    socks_in = (nx > 0.42) & (nx < 0.58) & (ny > 0.74) & (ny < 0.87)
    protect = face_in | torso_in | apron_in | socks_in

    # Dilated black-ink lines seal head, fingers, sleeves, and ruffled dress cleanly from outer sky
    ink_u8 = (lum < 120.0).astype(np.uint8) * 255
    barrier = np.asarray(Image.fromarray(ink_u8, "L").filter(ImageFilter.MaxFilter(3)), dtype=np.uint8) > 127

    cream_sky = (lum > 180.0) & (sat < 62.0) & (~protect) & (~barrier)

    # Seed ONLY from unmistakable outer sky coordinates & upper sky ray gaps well away from DeepSeek interior
    visited = np.zeros((ch, cw), dtype=bool)
    q = deque()
    for sx in range(18, cw - 18, 12):
        for sy in range(24, int(ch * 0.76), 12):
            nx_s, ny_s = sx / cw, sy / ch
            # Never seed inside character torso/head/apron bounding zone
            in_char_zone = (0.28 < nx_s < 0.72 and 0.21 < ny_s < 0.88) or (0.14 < nx_s < 0.86 and 0.31 < ny_s < 0.43)
            if (not in_char_zone) and cream_sky[sy, sx] and not visited[sy, sx]:
                visited[sy, sx] = True
                q.append((sy, sx))
    # Also seed specific outer pockets between her arms and waist/skirt
    for rx, ry in [(0.34, 0.49), (0.66, 0.49), (0.31, 0.58), (0.69, 0.58), (0.26, 0.65), (0.74, 0.65)]:
        sx, sy = int(cw * rx), int(ch * ry)
        if cream_sky[sy, sx] and not visited[sy, sx]:
            visited[sy, sx] = True
            q.append((sy, sx))

    while q:
        y, x = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny_, nx_ = y + dy, x + dx
            if 0 <= ny_ < ch and 0 <= nx_ < cw and not visited[ny_, nx_] and cream_sky[ny_, nx_]:
                visited[ny_, nx_] = True
                q.append((ny_, nx_))

    mask_f = np.asarray(
        Image.fromarray(visited.astype(np.uint8) * 255, "L").filter(ImageFilter.GaussianBlur(0.8)),
        dtype=np.float32,
    ) / 255.0
    mask_f = np.where(protect | barrier, 0.0, mask_f)

    star_glow = np.exp(-(((nx - 0.50) / 0.34) ** 2 + ((ny - 0.16) / 0.22) ** 2))
    sky_r = 11.0 + star_glow * 14.0 + (1.0 - ny) * 8.0
    sky_g = 22.0 + star_glow * 26.0 + (1.0 - ny) * 14.0
    sky_b = 42.0 + star_glow * 40.0 + (1.0 - ny) * 22.0
    sky_col = np.stack([sky_r, sky_g, sky_b], axis=2)

    out_rgb = arr * (1.0 - mask_f[..., None]) + sky_col * mask_f[..., None]
    out_im = Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    scaled = out_im.resize((CW, int(round(CW * ch / cw))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CW, CH), (*OBS, 255))
    canvas.alpha_composite(scaled, (0, 10))
    return harmonize_woodcut_dark(canvas, suit_tint=(130, 224, 255), spark_seed=None)


def build_ds_hope_beta() -> Image.Image:
    """Variant beta: keep warm antique tarot starburst beams cleanly right up to black ink + dark vignette edges."""
    cropped = _prep_ds_hope_crop()
    arr = np.asarray(cropped, dtype=np.float32)
    ch, cw, _ = arr.shape
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    nx, ny = xx / cw, yy / ch
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    sat = arr.max(axis=2) - arr.min(axis=2)

    face_in = (((nx - 0.50) / 0.065) ** 2 + ((ny - 0.30) / 0.055) ** 2) < 1.0
    apron_in = (((nx - 0.50) / 0.085) ** 2 + ((ny - 0.62) / 0.105) ** 2) < 1.0
    socks_in = (nx > 0.42) & (nx < 0.58) & (ny > 0.74) & (ny < 0.87)
    protect = face_in | apron_in | socks_in

    # Warm only pixels outside interior character shields evenly (no spotlight halo edges)
    warm_mask = np.where((~protect) & (lum > 180.0) & (sat < 55.0), 1.0, 0.0)
    warm_col = arr.copy()
    warm_col[..., 0] *= 0.94
    warm_col[..., 1] *= 0.86
    warm_col[..., 2] *= 0.70
    arr = arr * (1.0 - warm_mask[..., None]) + warm_col * warm_mask[..., None]

    corner_dist = np.hypot((nx - 0.5) * 1.15, (ny - 0.42) * 0.95)
    vig = np.clip((corner_dist - 0.46) / 0.32, 0.0, 1.0) * 0.78
    arr = arr * (1.0 - vig[..., None]) + np.array([9.0, 10.0, 16.0], dtype=np.float32) * vig[..., None]

    out_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    scaled = out_im.resize((CW, int(round(CW * ch / cw))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CW, CH), (*OBS, 255))
    canvas.alpha_composite(scaled, (0, 10))
    return harmonize_woodcut_dark(canvas, suit_tint=(246, 212, 136), spark_seed=9303)


def fit_thumb(im: Image.Image, w: int, h: int, dark_bg: tuple[int, int, int] = (14, 15, 22)) -> Image.Image:
    im = im.convert("RGBA")
    scale = min(w / im.width, h / im.height)
    nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (w, h), (*dark_bg, 255))
    canvas.alpha_composite(rs, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def build_reference_gate_sheet() -> None:
    """Build side-by-side 视觉辨识硬门禁 sheet comparing @ZipZipPipe refs -> rejected v2 -> new v3 woodcuts."""
    pw, ph = 240, 342
    cols = 5
    gap_x = 24
    margin_x = 34
    W = margin_x * 2 + cols * pw + (cols - 1) * gap_x
    H = 965

    sheet = Image.new("RGBA", (W, H), (14, 12, 10, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(24, bold=True)
    f_sub = load_font(14, bold=False)
    f_row = load_font(16, bold=True)
    f_cap = load_font(13, bold=True)
    f_note = load_font(12, bold=False)

    d.text((margin_x, 22), "角色牌重设计 · @ZipZipPipe 原设还原与新旧木刻同化对照（视觉辨识硬门禁）", fill=(240, 212, 143, 255), font=f_title)
    d.text((margin_x, 56), "严格对照：普通攻防改为「杀戮尖塔式武器/招式木刻」，仅高稀有度大招保留人物并以 Flow P5R 版画重绘", fill=(194, 184, 165, 255), font=f_sub)

    ref_ds = Image.open(REF_DIR / "ref_deepseek_chibi.png")
    ref_grok = Image.open(REF_DIR / "ref_grok.jpg")
    old_ds = Image.open(ASSETS_V2 / "v2_deepseek_rare.png")
    old_grok = Image.open(ASSETS_V2 / "v2_grok_cutin.png")
    new_ds_a = Image.open(ASSETS_V3 / "v3a_ds_hope.png")
    new_ds_b = Image.open(ASSETS_V3 / "v3b_ds_hope.png")
    new_ds_tail = Image.open(ASSETS_V3 / "v3a_ds_tail.png")
    new_grok_axe = Image.open(ASSETS_V3 / "v3a_grok_axe.png")
    pub_sword3 = Image.open(ASSETS_V2 / "v2_sword3.png")
    leg_chariot = Image.open(ASSETS_V2 / "v2_chariot.png")

    rows = [
        (
            "小 DeepSeek（XVII 星星）",
            [
                (fit_thumb(ref_ds, pw, ph, (245, 245, 248)), "@ZipZipPipe 社区原设锚点", "蓝白女仆+鲸耳+小蓝鲸+鲸尾"),
                (fit_thumb(old_ds, pw, ph), "旧版 v2（被否：站桩抠图）", "纯赛璐璐硬贴，与木刻割裂"),
                (fit_thumb(new_ds_a, pw, ph), "新版 α《希望满溢》推荐", "P5R 粗墨重绘 + 暗蓝深空底"),
                (fit_thumb(new_ds_b, pw, ph), "新版 β《希望满溢》备选", "保留暖金塔罗刻线放射光幕"),
                (fit_thumb(new_ds_tail, pw, ph), "新版招式《鲸尾拍水》", "裙摆与鲸尾击浪特写，无大头"),
            ],
        ),
        (
            "Grok（XV 恶魔）& 同台塔罗校验",
            [
                (fit_thumb(ref_grok, pw, ph, (245, 245, 248)), "@ZipZipPipe Grok 原设", "暗金 X 战斧与黑红蕾丝袖口"),
                (fit_thumb(old_grok, pw, ph), "旧版 v2（被否：斜框截头）", "人物头肩硬拼巨斧显生硬"),
                (fit_thumb(new_grok_axe, pw, ph), "新版招式《恶魔斩斧》", "蕾丝袖口持巨斧劈斩锁链特写"),
                (fit_thumb(pub_sword3, pw, ph), "参照：公共《宝剑三·裂风》", "同屏检验墨线密度与色彩饱和"),
                (fit_thumb(leg_chariot, pw, ph), "参照：传说《战车·正位》", "同屏检验 P5R/韦特版画一致性"),
            ],
        ),
    ]

    y_cur = 96
    for row_title, items in rows:
        d.text((margin_x, y_cur), row_title, fill=(214, 178, 103, 255), font=f_row)
        y_img = y_cur + 28
        for idx, (thumb, cap, note) in enumerate(items):
            x = margin_x + idx * (pw + gap_x)
            sheet.alpha_composite(thumb, (x, y_img))
            border_col = (240, 212, 143, 210) if "新版" in cap else (140, 128, 108, 150)
            d.rectangle([x, y_img, x + pw - 1, y_img + ph - 1], outline=border_col, width=2 if "新版" in cap else 1)
            cap_col = (240, 212, 143, 255) if "新版" in cap else ((238, 134, 118, 255) if "被否" in cap else (238, 231, 216, 255))
            d.text((x, y_img + ph + 7), cap, fill=cap_col, font=f_cap)
            d.text((x, y_img + ph + 26), note, fill=(168, 158, 142, 255), font=f_note)
        y_cur += ph + 86

    out_path = OUT_V3 / "2026-11-20_角色牌重设计_原设对照与新旧跃升母版图.png"
    sheet.save(out_path)
    print(f"[OK] {out_path.name}: {sheet.size}, {out_path.stat().st_size} B")


def main() -> None:
    outputs = {
        "v3a_grok_axe.png": build_grok_axe(beta=False),
        "v3b_grok_axe.png": build_grok_axe(beta=True),
        "v3a_ds_tail.png": build_ds_tail(beta=False),
        "v3b_ds_tail.png": build_ds_tail(beta=True),
        "v3a_ds_hope.png": build_ds_hope_alpha(),
        "v3b_ds_hope.png": build_ds_hope_beta(),
    }

    for name, im in outputs.items():
        p1 = ASSETS_V3 / name
        p2 = WEB_ASSETS / name
        im.save(p1)
        shutil.copy2(p1, p2)
        print(f"[OK] {name}: {im.size}, {p1.stat().st_size} B")

    build_reference_gate_sheet()


if __name__ == "__main__":
    main()
