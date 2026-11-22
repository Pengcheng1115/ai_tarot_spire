"""
生成卡牌「阿卡纳虚影 + 罗马编号 + 描述」3 套原创美术方案的 10 张高精底图 (600x856，超采样 2400x3424 矢量化 + 1200x1712 星雾合成)：
1. 星魂多色辉光组 (供 方案 A 无界星幕 / 方案 B 星盘分舱 共用):
   - astral_deepseek_rare.png   (deepseek_c08 希望满溢 · 角色稀有 · XVII 星星)
   - astral_grok_common.png     (grok_c01 恶魔斩斧 · 角色起始 · XV 恶魔法器特写 + 暗影轮廓)
   - astral_sword3.png          (sword_03 宝剑三·裂风 · 公共攻击 · III)
   - astral_wand2.png           (wand_02 权杖二·持盈 · 公共技能 · II)
   - astral_chariot.png         (legend_chariot 战车·正位 · 传说攻击 · VII 战车)
2. 黑金铜版单色蚀刻组 (供 方案 C 黑金铜版·巨号罗马叠印 专用):
   - etch_deepseek_rare.png / etch_grok_common.png / etch_sword3.png / etch_wand2.png / etch_chariot.png

同时输出至:
- 美术母版/卡牌风格方案_v1/assets/
- 美术母版/动态卡面实验/web_demo/card_styles/assets/
"""

from pathlib import Path
import math
import shutil
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import build_all8_style1_v3 as v3  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
OUT_MASTER = ROOT / "美术母版" / "卡牌风格方案_v1" / "assets"
OUT_WEB = ROOT / "美术母版" / "动态卡面实验" / "web_demo" / "card_styles" / "assets"

SW, SH = 1200, 1712
HDW, HDH = 2400, 3424  # 2x 超采样抗锯齿绘制画布
OW, OH = 600, 856


def poly_pts(cx: float, cy: float, pts: list[tuple[float, float]], angle_deg: float, scale: float = 1.0) -> list[tuple[float, float]]:
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    return [(cx + (x * ca - y * sa) * scale, cy + (x * sa + y * ca) * scale) for x, y in pts]


def add_glow_hd(base: Image.Image, draw_fn_2x, blur_r: float = 14.0, strength: float = 0.88) -> Image.Image:
    """在 2400x3424 超采样层绘制后抗锯齿缩回 1200x1712 并叠加柔和辉光，彻底杜绝锯齿。"""
    hd = Image.new("RGBA", (HDW, HDH), (0, 0, 0, 0))
    draw_fn_2x(ImageDraw.Draw(hd))
    layer = hd.resize((SW, SH), Image.Resampling.LANCZOS)
    if blur_r > 0:
        glow = layer.filter(ImageFilter.GaussianBlur(blur_r))
        if strength != 1.0:
            arr = np.asarray(glow, dtype=np.float32)
            arr[..., 3] = np.clip(arr[..., 3] * strength, 0, 255)
            glow = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
        out = Image.alpha_composite(base, glow)
        return Image.alpha_composite(out, layer)
    return Image.alpha_composite(base, layer)


def draw_star_spike(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_main: float, r_diag: float, col: tuple[int, int, int, int]) -> None:
    core = r_main * 0.14
    pts_main = [
        (cx, cy - r_main), (cx + core, cy - core),
        (cx + r_main, cy), (cx + core, cy + core),
        (cx, cy + r_main), (cx - core, cy + core),
        (cx - r_main, cy), (cx - core, cy - core),
    ]
    draw.polygon(pts_main, fill=col)
    if r_diag > 0:
        d = r_diag * 0.707
        c = r_diag * 0.10
        pts_d = [
            (cx + d, cy - d), (cx + c, cy),
            (cx + d, cy + d), (cx, cy + c),
            (cx - d, cy + d), (cx - c, cy),
            (cx - d, cy - d), (cx, cy - c),
        ]
        draw.polygon(pts_d, fill=col)


def draw_tapered_ribbon(
    d: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    max_half_w: float,
    col: tuple[int, int, int, int],
) -> None:
    """绘制两端收尖、线条丝滑的流光弧带（输入坐标为 2x 超采样像素）。"""
    n = len(pts)
    if n < 3:
        return
    left_side: list[tuple[float, float]] = []
    right_side: list[tuple[float, float]] = []
    for i, (px, py) in enumerate(pts):
        t = i / (n - 1)
        w = max_half_w * math.sin(math.pi * t) ** 0.85
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        norm = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / norm, tx / norm
        left_side.append((px + nx * w, py + ny * w))
        right_side.append((px - nx * w, py - ny * w))
    d.polygon(left_side + list(reversed(right_side)), fill=col)


def make_cosmic_bg(top_tint: tuple[int, int, int], mid_tint: tuple[int, int, int], seed: int, star_col: tuple[int, int, int], wisp_tint: tuple[int, int, int]) -> Image.Image:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    base = np.zeros((SH, SW, 4), dtype=np.float32)
    base[..., 0] = 9.0
    base[..., 1] = 10.0
    base[..., 2] = 15.0
    base[..., 3] = 255.0

    # 软频域星云雾气纹理，打破纯平渐变，带来深空体积层次
    low_n1 = np.asarray(Image.fromarray((rng.random((24, 18)) * 255).astype(np.uint8), "L").resize((SW, SH), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    low_n2 = np.asarray(Image.fromarray((rng.random((48, 36)) * 255).astype(np.uint8), "L").resize((SW, SH), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    neb_field = np.clip(low_n1 * 0.65 + low_n2 * 0.35 - 0.35, 0.0, 0.65)

    aura_top = np.exp(-(((xx - SW * 0.50) / 420.0) ** 2 + ((yy - SH * 0.28) / 400.0) ** 2))
    aura_mid = np.exp(-(((xx - SW * 0.50) / 510.0) ** 2 + ((yy - SH * 0.43) / 450.0) ** 2))
    bot_fade = np.clip((SH * 0.84 - yy) / (SH * 0.24), 0.0, 1.0)
    radial_core = np.exp(-(((xx - SW * 0.50) / 460.0) ** 2 + ((yy - SH * 0.35) / 420.0) ** 2))
    for c in range(3):
        base[..., c] += (aura_top * top_tint[c] + aura_mid * mid_tint[c] + neb_field * radial_core * wisp_tint[c]) * bot_fade

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGBA")
    star_lay = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_lay)
    sr, sg, sb = star_col
    for _ in range(215):
        sx = float(rng.uniform(32, SW - 32))
        sy = float(rng.uniform(36, SH * 0.72))
        a_scale = max(0.1, 1.0 - max(0.0, (sy - SH * 0.48) / (SH * 0.26)))
        al = int(rng.integers(75, 215) * a_scale)
        col = (sr, sg, sb, al) if rng.random() < 0.6 else (240, 214, 152, al)
        if rng.random() < 0.16:
            v3.draw_four_point_star(sd, sx, sy, float(rng.uniform(5.0, 12.0)), col)
        else:
            rad = float(rng.uniform(1.0, 2.5))
            sd.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=col)

    return Image.alpha_composite(img, star_lay)


def build_copperplate_etch(
    subject_rgba: Image.Image,
    accent: tuple[int, int, int],
    seed: int,
    ring_cx: float,
    ring_cy: float,
    ink_ref_rgba: Image.Image | None = None,
) -> Image.Image:
    """
    黑金铜版单色蚀刻：哑光深黑曜 (#09090C) 上叠加金属金 + 微弱花色微光的轮廓蚀刻、DoG 高光线与 45° 铜版阴影排线。
    """
    arr = np.asarray(subject_rgba, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3] / 255.0
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0

    lum_u8 = np.clip(lum * 255.0, 0, 255).astype(np.uint8)
    b_near = np.asarray(Image.fromarray(lum_u8, "L").filter(ImageFilter.GaussianBlur(1.1)), dtype=np.float32) / 255.0
    b_far = np.asarray(Image.fromarray(lum_u8, "L").filter(ImageFilter.GaussianBlur(3.4)), dtype=np.float32) / 255.0
    dog = np.clip((b_near - b_far) * 6.5, 0.0, 1.0)

    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(alpha, axis=1, prepend=alpha[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :])) + np.abs(np.diff(alpha, axis=0, prepend=alpha[:1, :]))
    grad = np.clip((gx + gy) * 3.8, 0.0, 1.0) * (alpha > 0.08)

    line_strength = np.clip(np.maximum(grad, dog * (alpha > 0.12)) * 1.15, 0.0, 1.0)

    if ink_ref_rgba is not None:
        r_arr = np.asarray(ink_ref_rgba, dtype=np.float32)
        ra = r_arr[..., 3] / 255.0
        rlum = (r_arr[..., 0] * 0.299 + r_arr[..., 1] * 0.587 + r_arr[..., 2] * 0.114) / 255.0
        rlum_u8 = np.clip(rlum * 255.0, 0, 255).astype(np.uint8)
        r_blur = np.asarray(Image.fromarray(rlum_u8, "L").filter(ImageFilter.GaussianBlur(3.6)), dtype=np.float32) / 255.0
        dark_ink = np.clip((r_blur - rlum) * 7.2, 0.0, 1.0) * (ra > 0.20)
        agx = np.abs(np.diff(ra, axis=1, prepend=ra[:, :1]))
        agy = np.abs(np.diff(ra, axis=0, prepend=ra[:1, :]))
        rim = np.clip((agx + agy) * 4.0, 0.0, 1.0)
        line_strength = np.clip(np.maximum(line_strength * 0.85, np.maximum(dark_ink, rim)), 0.0, 1.0)

    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    hatch_wave = 0.5 + 0.5 * np.cos((xx + yy) * 0.52)
    hatch = np.clip((hatch_wave - 0.55) / 0.45, 0.0, 1.0)
    mid_band = np.clip(1.0 - np.abs(lum - 0.36) * 2.4, 0.0, 1.0) * alpha
    etch_val = np.clip(line_strength + hatch * mid_band * 0.28 + lum * alpha * 0.16, 0.0, 1.0)

    bot_fade = np.clip((SH * 0.80 - yy) / (SH * 0.22), 0.0, 1.0)
    etch_val *= bot_fade

    gold = np.array([232.0, 198.0, 128.0], dtype=np.float32)
    acc = np.array(accent, dtype=np.float32)
    foil_col = gold * 0.78 + acc * 0.22

    bg = np.zeros((SH, SW, 4), dtype=np.float32)
    bg[..., 0] = 9.0
    bg[..., 1] = 9.0
    bg[..., 2] = 12.0
    bg[..., 3] = 255.0

    dist2 = ((xx - ring_cx) / 420.0) ** 2 + ((yy - ring_cy) / 420.0) ** 2
    vign = np.exp(-dist2 * 1.4) * bot_fade
    for c in range(3):
        bg[..., c] += vign * foil_col[c] * 0.09 + etch_val * foil_col[c] * 0.96

    out = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGBA")

    def draw_etch_bg(d: ImageDraw.ImageDraw) -> None:
        fr, fg_c, fb = int(foil_col[0]), int(foil_col[1]), int(foil_col[2])
        rx, ry = ring_cx * 2, ring_cy * 2
        d.ellipse([rx - 760, ry - 760, rx + 760, ry + 760], outline=(fr, fg_c, fb, 46), width=3)
        d.ellipse([rx - 640, ry - 640, rx + 640, ry + 640], outline=(fr, fg_c, fb, 32), width=2)
        rng = np.random.default_rng(seed + 77)
        for _ in range(95):
            sx = float(rng.uniform(88, HDW - 88))
            sy = float(rng.uniform(104, HDH * 0.70))
            v3.draw_four_point_star(d, sx, sy, float(rng.uniform(8.0, 17.0)), (fr, fg_c, fb, int(rng.integers(75, 165))))

    return add_glow_hd(out, draw_etch_bg, blur_r=0.0)


def extract_deepseek_chibi_clean() -> Image.Image:
    src_path = ROOT / "美术母版" / "标准人设参考" / "ref_deepseek_chibi.png"
    im = Image.open(src_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)
    white_cand = (c_min > 236.0) & ((c_max - c_min) < 20.0)
    bar_u8 = (~white_cand).astype(np.uint8) * 255
    bar_cl = Image.fromarray(bar_u8, "L").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    bg_ext = v3.flood_exterior_mask(np.asarray(bar_cl) < 128)
    fg_u8 = (~bg_ext).astype(np.uint8) * 255
    alpha = np.asarray(Image.fromarray(fg_u8, "L").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32)
    rgba = np.dstack([arr, alpha]).astype(np.uint8)
    ys, xs = np.where(alpha > 15)
    return Image.fromarray(rgba, mode="RGBA").crop((max(0, int(xs.min()) - 4), max(0, int(ys.min()) - 4), min(im.width, int(xs.max()) + 4), min(im.height, int(ys.max()) + 4)))


def make_deepseek_pair() -> tuple[Image.Image, Image.Image]:
    """角色稀有·能力牌 XVII 希望满溢：小 DeepSeek 星魂立绘 + 头顶八芒主星与七星倾泻星雨。"""
    bg = make_cosmic_bg((18, 52, 86), (12, 34, 58), seed=4101, star_col=(145, 226, 255), wisp_tint=(28, 72, 112))

    raw_ds = Image.open(ROOT / "美术母版" / "候选样张_v2" / "raw" / "v2_style1_deepseek_mini.png").convert("RGBA")
    target_w = 880
    target_h = int(round(raw_ds.height * target_w / raw_ds.width))
    ds_res = raw_ds.resize((target_w, target_h), Image.Resampling.LANCZOS)

    yy_r, xx_r = np.mgrid[0:target_h, 0:target_w].astype(np.float32)
    ds_arr = np.asarray(ds_res, dtype=np.float32)
    lum = (ds_arr[..., 0] * 0.299 + ds_arr[..., 1] * 0.587 + ds_arr[..., 2] * 0.114) / 255.0
    mask_x = np.clip(np.minimum(xx_r, target_w - 1 - xx_r) / 110.0, 0.0, 1.0)
    mask_top = np.clip(yy_r / 90.0, 0.0, 1.0)
    mask_bot = np.clip((target_h * 0.88 - yy_r) / (target_h * 0.24), 0.0, 1.0)
    lum_keep = np.clip((lum - 0.09) / 0.22, 0.0, 1.0)
    blend_a = np.clip((lum_keep * 0.92 + 0.18) * mask_x * mask_top * mask_bot, 0.0, 1.0)
    face_d = np.exp(-(((xx_r - target_w * 0.50) / 180.0) ** 2 + ((yy_r - target_h * 0.30) / 190.0) ** 2))
    blend_a = np.clip(np.maximum(blend_a, face_d * mask_bot), 0.0, 1.0)
    ds_arr[..., 3] = blend_a * 255.0
    ds_feather = Image.fromarray(ds_arr.astype(np.uint8), mode="RGBA")

    canvas = bg.copy()
    canvas.alpha_composite(ds_feather, ((SW - target_w) // 2, 165))

    def draw_stars_2x(d: ImageDraw.ImageDraw) -> None:
        d.arc([360, 200, 2040, 1240], 195, 345, fill=(118, 224, 255, 118), width=4)
        d.arc([460, 260, 1940, 1160], 200, 340, fill=(242, 214, 152, 88), width=3)
        draw_star_spike(d, 1200, 276, 144, 68, (248, 228, 174, 245))
        draw_star_spike(d, 1200, 276, 76, 36, (255, 255, 255, 255))
        companions = [(580, 430, 52), (784, 344, 44), (984, 396, 56), (1416, 396, 56), (1616, 344, 44), (1820, 430, 52), (1200, 464, 44)]
        for i in range(len(companions) - 1):
            x1, y1, _ = companions[i]
            x2, y2, _ = companions[i + 1]
            if i != 5:
                d.line([(x1, y1), (x2, y2)], fill=(140, 228, 255, 98), width=3)
        for sx, sy, sr in companions:
            draw_star_spike(d, sx, sy, sr, sr * 0.45, (186, 240, 255, 235))
            d.line([(sx, sy + sr * 0.4), (1200 + (sx - 1200) * 0.85, sy + 480)], fill=(120, 220, 255, 86), width=4)

    canvas = add_glow_hd(canvas, draw_stars_2x, blur_r=14.0, strength=0.85)

    ds_clean = extract_deepseek_chibi_clean()
    ch_w = 720
    ch_h = int(round(ds_clean.height * ch_w / ds_clean.width))
    ds_ch_scaled = ds_clean.resize((ch_w, ch_h), Image.Resampling.LANCZOS)
    etch_src = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    etch_src.alpha_composite(ds_ch_scaled, ((SW - ch_w) // 2 + 6, 210))

    stars_hd = Image.new("RGBA", (HDW, HDH), (0, 0, 0, 0))
    draw_stars_2x(ImageDraw.Draw(stars_hd))
    etch_subj = Image.alpha_composite(etch_src, stars_hd.resize((SW, SH), Image.Resampling.LANCZOS))
    etch_img = build_copperplate_etch(etch_subj, (118, 216, 255), seed=4101, ring_cx=600, ring_cy=500, ink_ref_rgba=etch_src)
    return canvas, etch_img


def make_grok_common_pair() -> tuple[Image.Image, Image.Image]:
    """
    角色起始·攻击牌 XV 恶魔斩斧：
    100% 干净提取 @ZipZipPipe 官方巨大 X 战斧头 + 程序精雕无缝黑金长柄与尾刺（零衣服毛边漏出），
    背景压暗隐约叠加 Grok 双马尾恶魔轮廓剪影标记所属角色。
    """
    bg = make_cosmic_bg((64, 24, 28), (44, 18, 22), seed=4202, star_col=(246, 150, 126), wisp_tint=(92, 28, 36))
    spec = dict(v3.NEW_CHARS[0])
    fg_grok = v3.extract_clean_fg_norm(spec)

    # 1. 背景极暗剪影：展示 Grok 双马尾/头冠轮廓作为归属暗标
    gh = 1140
    gw = int(round(fg_grok.width * gh / fg_grok.height))
    sil_im = fg_grok.resize((gw, gh), Image.Resampling.LANCZOS)
    s_arr = np.asarray(sil_im, dtype=np.float32)
    sa = (s_arr[..., 3] / 255.0) * 0.28
    yy_s, _ = np.mgrid[0:gh, 0:gw].astype(np.float32)
    sa *= np.clip((gh * 0.80 - yy_s) / (gh * 0.26), 0.0, 1.0)
    slum = (s_arr[..., 0] * 0.3 + s_arr[..., 1] * 0.5 + s_arr[..., 2] * 0.2) / 255.0
    s_rgb = np.zeros_like(s_arr[..., :3])
    s_rgb[..., 0] = 188.0 * (0.45 + 0.55 * slum)
    s_rgb[..., 1] = 82.0 * (0.45 + 0.55 * slum)
    s_rgb[..., 2] = 82.0 * (0.45 + 0.55 * slum)
    sil_out = Image.fromarray(np.dstack([s_rgb, sa * 255.0]).astype(np.uint8), mode="RGBA").filter(ImageFilter.GaussianBlur(1.4))

    canvas = bg.copy()
    canvas.alpha_composite(sil_out, (325, 76))

    # 2. 严格只提取无头发、无袖口的纯净 X 巨斧头与金属接柄环 (ny < 0.275 右侧避让头发，中轴接环至 ny=0.312)
    fw, fh = fg_grok.size
    yy_g, xx_g = np.mgrid[0:fh, 0:fw].astype(np.float32)
    nx, ny = xx_g / fw, yy_g / fh
    g_arr = np.asarray(fg_grok, dtype=np.float32)
    ga = g_arr[..., 3] / 255.0

    # 右上方头发侵入边界切线：ny<0.18 允许到 nx<0.415；ny=0.18..0.265 沿斜线收缩至 nx<0.315；下方保留纯中央连接颈
    right_cut = np.where(ny < 0.18, 0.415, 0.415 - (ny - 0.18) * (0.125 / 0.085))
    pure_head = (ny < 0.268) & (nx < right_cut)
    left_tip = (ny >= 0.268) & (ny < 0.345) & (nx < 0.165)
    collar_neck = (ny >= 0.260) & (ny <= 0.314) & (nx >= 0.204) & (nx <= 0.270)
    axe_mask = ga * (pure_head | left_tip | collar_neck).astype(np.float32)

    axe_rgba = g_arr.copy()
    axe_rgba[..., 3] = axe_mask * 255.0
    ays, axs = np.where(axe_mask > 0.15)
    x0, y0, x1, y1 = max(0, int(axs.min()) - 4), max(0, int(ays.min()) - 4), min(fw, int(axs.max()) + 4), min(fh, int(ays.max()) + 4)
    axe_head_crop = Image.fromarray(axe_rgba[y0:y1, x0:x1].astype(np.uint8), mode="RGBA")

    # 接环底端中心在裁剪画布上的相对坐标，用于精准对齐下延程序雕花战斧长柄
    socket_cx_rel = (0.237 * fw - x0) / max(1, x1 - x0)
    socket_cy_rel = (0.305 * fh - y0) / max(1, y1 - y0)

    # 统一在透明合成层放置放大巨斧头并无缝接出金属黑金斧柄
    head_w = 510
    head_h = int(round(axe_head_crop.height * head_w / axe_head_crop.width))
    head_scaled = axe_head_crop.resize((head_w, head_h), Image.Resampling.LANCZOS)

    # 先摆正放置于临时画布再整体微斜 (-11°)，保证长柄与斧头绝对共线无错位
    temp = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    px0, py0 = 330, 128
    sock_x = px0 + head_w * socket_cx_rel
    sock_y = py0 + head_h * socket_cy_rel

    # 用 2x 超采样绘制无缝黑金长柄与恶魔矛尾刺 (略右倾约 5.5° 匹配官方原设握柄倾角)
    haft_hd = Image.new("RGBA", (HDW, HDH), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haft_hd)
    sx2, sy2 = sock_x * 2, sock_y * 2
    haft_ang = -5.2  # 匹配 ref_grok 斧柄略向右下方延伸的角度
    haft_pts = poly_pts(sx2, sy2, [(-15, -16), (15, -16), (12, 860), (-12, 860)], haft_ang)
    haft_rim = poly_pts(sx2, sy2, [(-14, -16), (-4, -16), (-3, 860), (-11, 860)], haft_ang)
    haft_mid = poly_pts(sx2, sy2, [(2, 0), (8, 0), (6, 840), (2, 840)], haft_ang)
    hd.polygon(haft_pts, fill=(38, 22, 26, 255), outline=(236, 188, 126, 255))
    hd.polygon(haft_rim, fill=(238, 194, 134, 245))
    hd.polygon(haft_mid, fill=(138, 52, 56, 230))
    # 长柄金属箍环与底部矛尖
    for yr, rw in ((14, 26), (190, 21), (520, 20), (840, 25)):
        collar = poly_pts(sx2, sy2, [(-rw, yr - 10), (rw, yr - 10), (rw, yr + 10), (-rw, yr + 10)], haft_ang)
        hd.polygon(collar, fill=(244, 204, 138, 255), outline=(255, 238, 198, 255))
    spike = poly_pts(sx2, sy2, [(-18, 848), (18, 848), (0, 995)], haft_ang)
    spike_l = poly_pts(sx2, sy2, [(-18, 848), (0, 848), (0, 995)], haft_ang)
    hd.polygon(spike, fill=(84, 34, 38, 255), outline=(244, 202, 136, 255))
    hd.polygon(spike_l, fill=(248, 214, 152, 240))

    temp.alpha_composite(haft_hd.resize((SW, SH), Image.Resampling.LANCZOS))
    temp.alpha_composite(head_scaled, (px0, py0))

    # 整体略向左上倾斜 8° 营造劈砍动态
    axe_tilted = temp.rotate(-8, center=(590, 440), resample=Image.Resampling.BICUBIC)

    la = np.asarray(axe_tilted, dtype=np.float32)
    lrgb, lalpha = la[..., :3], la[..., 3] / 255.0
    llum = (lrgb[..., 0] * 0.299 + lrgb[..., 1] * 0.587 + lrgb[..., 2] * 0.114) / 255.0
    gx = np.abs(np.diff(llum, axis=1, prepend=llum[:, :1])) + np.abs(np.diff(lalpha, axis=1, prepend=lalpha[:, :1]))
    gy = np.abs(np.diff(llum, axis=0, prepend=llum[:1, :])) + np.abs(np.diff(lalpha, axis=0, prepend=lalpha[:1, :]))
    edge = np.clip((gx + gy) * 3.8, 0.0, 1.0) * (lalpha > 0.08)

    yy_f, _ = np.mgrid[0:SH, 0:SW].astype(np.float32)
    bot_fade = np.clip((SH * 0.74 - yy_f) / (SH * 0.14), 0.0, 1.0)
    fire_col = np.array([248.0, 142.0, 104.0], dtype=np.float32)
    gold_col = np.array([244.0, 206.0, 132.0], dtype=np.float32)
    lrgb = np.clip(lrgb * 1.06 + fire_col * (edge[..., None] * 0.68) + gold_col * (edge[..., None] * 0.34), 0, 255)
    lalpha = np.clip(lalpha * bot_fade, 0.0, 1.0)
    axe_final = Image.fromarray(np.dstack([lrgb, lalpha * 255.0]).astype(np.uint8), mode="RGBA")

    def draw_slash_2x(d: ImageDraw.ImageDraw) -> None:
        # 丝滑渐变收尖挥砍斩击弧
        arc1 = [(1200 + 880 * math.cos(math.radians(a)), 1120 + 620 * math.sin(math.radians(a))) for a in range(195, 346, 3)]
        arc2 = [(1200 + 820 * math.cos(math.radians(a)), 1140 + 575 * math.sin(math.radians(a))) for a in range(202, 338, 3)]
        draw_tapered_ribbon(d, arc1, 18.0, (244, 122, 92, 185))
        draw_tapered_ribbon(d, arc2, 8.0, (255, 224, 162, 235))
        # 断裂金色星链
        links = [(440, 1480), (620, 1365), (810, 1255), (1560, 740), (1735, 625), (1910, 515)]
        for i in (0, 1, 3, 4):
            d.line([links[i], links[i + 1]], fill=(242, 202, 130, 195), width=6)
        for lx, ly in links:
            d.ellipse([lx - 18, ly - 18, lx + 18, ly + 18], outline=(248, 212, 146, 235), width=5)

    canvas = add_glow_hd(canvas, draw_slash_2x, blur_r=14.0, strength=0.82)
    halo_a = Image.fromarray(np.clip(lalpha * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(15))
    h_arr = np.zeros((SH, SW, 4), dtype=np.float32)
    h_arr[..., 0], h_arr[..., 1], h_arr[..., 2] = 236.0, 108.0, 92.0
    h_arr[..., 3] = np.clip((np.asarray(halo_a, dtype=np.float32) / 255.0 - lalpha * 0.5) * 160.0, 0, 160)
    canvas = Image.alpha_composite(canvas, Image.fromarray(h_arr.astype(np.uint8), mode="RGBA"))
    canvas = Image.alpha_composite(canvas, axe_final)

    slash_hd = Image.new("RGBA", (HDW, HDH), (0, 0, 0, 0))
    draw_slash_2x(ImageDraw.Draw(slash_hd))
    etch_sub = Image.alpha_composite(slash_hd.resize((SW, SH), Image.Resampling.LANCZOS), axe_final)
    etch_img = build_copperplate_etch(etch_sub, (242, 126, 102), seed=4202, ring_cx=585, ring_cy=460, ink_ref_rgba=axe_final)
    return canvas, etch_img


def draw_astral_sword_2x(d: ImageDraw.ImageDraw, cx: float, cy: float, angle_deg: float, length: float, scale_w: float, is_hero: bool) -> None:
    l_blade = length * 0.72
    l_grip = length * 0.22
    w_base = 34.0 * scale_w

    left_bevel = poly_pts(cx, cy, [(0, -l_blade), (-w_base, -l_blade * 0.14), (-w_base, 0), (0, 0)], angle_deg)
    right_bevel = poly_pts(cx, cy, [(0, -l_blade), (0, 0), (w_base, 0), (w_base, -l_blade * 0.14)], angle_deg)
    ridge = poly_pts(cx, cy, [(0, -l_blade + 8), (0, -8)], angle_deg)

    l_col = (224, 248, 255, 245) if is_hero else (176, 224, 248, 212)
    r_col = (54, 128, 184, 245) if is_hero else (36, 94, 142, 212)
    rim_col = (255, 255, 255, 255) if is_hero else (206, 242, 255, 225)

    d.polygon(left_bevel, fill=l_col)
    d.polygon(right_bevel, fill=r_col)
    d.line(poly_pts(cx, cy, [(-w_base, 0), (-w_base, -l_blade * 0.14), (0, -l_blade), (w_base, -l_blade * 0.14), (w_base, 0)], angle_deg), fill=rim_col, width=5 if is_hero else 4)
    d.line(ridge, fill=rim_col, width=5)

    guard = poly_pts(cx, cy, [
        (-168 * scale_w, -36 * scale_w), (-48 * scale_w, -12 * scale_w), (0, -34 * scale_w),
        (48 * scale_w, -12 * scale_w), (168 * scale_w, -36 * scale_w), (102 * scale_w, 24 * scale_w),
        (0, 32 * scale_w), (-102 * scale_w, 24 * scale_w)
    ], angle_deg)
    d.polygon(guard, fill=(214, 188, 124, 245), outline=(255, 244, 210, 255))

    grip = poly_pts(cx, cy, [(-18 * scale_w, 28 * scale_w), (18 * scale_w, 28 * scale_w), (14 * scale_w, l_grip), (-14 * scale_w, l_grip)], angle_deg)
    d.polygon(grip, fill=(32, 46, 68, 250), outline=(196, 174, 120, 230))
    px, py = poly_pts(cx, cy, [(0, l_grip + 34 * scale_w)], angle_deg)[0]
    pr = 38 * scale_w
    d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(22, 34, 54, 245), outline=(238, 206, 138, 255), width=5)
    draw_star_spike(d, px, py, pr * 0.85, 0, (186, 242, 255, 240))
    draw_star_spike(d, *poly_pts(cx, cy, [(0, 0)], angle_deg)[0], 42 * scale_w, 18 * scale_w, (168, 240, 255, 245))


def make_sword3_pair() -> tuple[Image.Image, Image.Image]:
    """公共小阿卡纳 III 宝剑三·裂风：三柄银青星芒细剑 + 丝滑收尖裂空疾风带（2x 抗锯齿）。"""
    bg = make_cosmic_bg((16, 48, 72), (12, 32, 48), seed=4303, star_col=(145, 222, 248), wisp_tint=(38, 96, 134))

    def draw_wind_aura_2x(d: ImageDraw.ImageDraw) -> None:
        # 2x 超大羽翼疾风气旋飘带，表现“裂风”与空灵星魂氛围
        cx, cy = 1200, 960
        d.ellipse([cx - 640, cy - 640, cx + 640, cy + 640], outline=(126, 214, 248, 125), width=5)
        d.ellipse([cx - 520, cy - 520, cx + 520, cy + 520], outline=(234, 206, 142, 98), width=3)

        # 三层丝滑收尖疾风弧带
        rib1 = [(1200 + 890 * math.cos(math.radians(a)), 960 + 470 * math.sin(math.radians(a))) for a in range(155, 345, 3)]
        rib2 = [(1200 + 810 * math.cos(math.radians(a)), 980 + 410 * math.sin(math.radians(a))) for a in range(168, 336, 3)]
        rib3 = [(1200 + 930 * math.cos(math.radians(a)), 1080 + 510 * math.sin(math.radians(a))) for a in range(195, 390, 3)]
        draw_tapered_ribbon(d, rib1, 20.0, (128, 222, 252, 165))
        draw_tapered_ribbon(d, rib2, 9.0, (242, 252, 255, 225))
        draw_tapered_ribbon(d, rib3, 14.0, (98, 188, 228, 135))

        pts = [(1200, 260), (610, 570), (830, 1590), (1570, 1590), (1790, 570), (1200, 260)]
        d.line(pts, fill=(164, 234, 255, 118), width=4)
        for p in pts[:-1]:
            draw_star_spike(d, p[0], p[1], 36, 16, (242, 224, 174, 235))

    def draw_swords_2x(d: ImageDraw.ImageDraw) -> None:
        draw_astral_sword_2x(d, 1040, 1350, -24, 1180, 0.92, False)
        draw_astral_sword_2x(d, 1360, 1350, 24, 1180, 0.92, False)
        draw_astral_sword_2x(d, 1200, 1450, 0, 1520, 1.12, True)
        draw_star_spike(d, 1200, 890, 116, 54, (240, 252, 255, 250))

    subj = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    subj = add_glow_hd(subj, draw_wind_aura_2x, blur_r=15.0, strength=0.88)
    subj = add_glow_hd(subj, draw_swords_2x, blur_r=15.0, strength=0.95)

    arr = np.asarray(subj, dtype=np.float32)
    yy, _ = np.mgrid[0:SH, 0:SW].astype(np.float32)
    arr[..., 3] *= np.clip((SH * 0.78 - yy) / (SH * 0.16), 0.0, 1.0)
    subj_clean = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    canvas = Image.alpha_composite(bg, subj_clean)
    etch_img = build_copperplate_etch(subj_clean, (142, 224, 255), seed=4303, ring_cx=600, ring_cy=480)
    return canvas, etch_img


def draw_astral_wand_2x(d: ImageDraw.ImageDraw, cx: float, cy: float, angle_deg: float, length: float) -> None:
    l_top = length * 0.66
    l_bot = length * 0.34
    shaft = poly_pts(cx, cy, [(-22, -l_top), (22, -l_top), (12, l_bot), (-12, l_bot)], angle_deg)
    shaft_hi = poly_pts(cx, cy, [(-20, -l_top), (-4, -l_top), (-3, l_bot), (-10, l_bot)], angle_deg)
    d.polygon(shaft, fill=(92, 52, 26, 250), outline=(244, 198, 122, 255))
    d.polygon(shaft_hi, fill=(224, 152, 74, 240))

    for y_band in (-l_top * 0.72, -l_top * 0.18, l_bot * 0.45):
        band = poly_pts(cx, cy, [(-30, y_band - 11), (30, y_band - 11), (30, y_band + 11), (-30, y_band + 11)], angle_deg)
        d.polygon(band, fill=(246, 206, 130, 255), outline=(255, 238, 194, 255))

    top_pt = poly_pts(cx, cy, [(0, -l_top - 64)], angle_deg)[0]
    cradle = poly_pts(cx, cy, [
        (-74, -l_top - 84), (-32, -l_top - 24), (0, -l_top - 8), (32, -l_top - 24), (74, -l_top - 84),
        (44, -l_top + 12), (0, -l_top + 28), (-44, -l_top + 12)
    ], angle_deg)
    d.polygon(cradle, fill=(228, 174, 92, 250), outline=(255, 236, 182, 255))
    gem = poly_pts(cx, cy, [(0, -l_top - 168), (48, -l_top - 72), (0, -l_top + 8), (-48, -l_top - 72)], angle_deg)
    d.polygon(gem, fill=(255, 198, 96, 250), outline=(255, 248, 224, 255))
    draw_star_spike(d, top_pt[0], top_pt[1], 88, 40, (255, 234, 172, 245))


def make_wand2_pair() -> tuple[Image.Image, Image.Image]:
    """公共小阿卡纳 II 权杖二·持盈：双柄燃金星杖 + 升腾火莲丝带 + 日炎星印（2x 抗锯齿 + 飘逸火光虚影）。"""
    bg = make_cosmic_bg((82, 40, 16), (52, 26, 10), seed=4404, star_col=(252, 188, 108), wisp_tint=(136, 62, 24))

    def draw_flame_wisps_2x(d: ImageDraw.ImageDraw) -> None:
        cx, cy = 1200, 830
        d.ellipse([cx - 420, cy - 420, cx + 420, cy + 420], outline=(248, 176, 94, 160), width=7)
        d.ellipse([cx - 330, cy - 330, cx + 330, cy + 330], outline=(255, 224, 150, 130), width=4)
        for deg in range(0, 360, 15):
            r = math.radians(deg)
            r0 = 336 if deg % 30 else 312
            r1 = 410
            d.line([(cx + math.cos(r) * r0, cy + math.sin(r) * r0), (cx + math.cos(r) * r1, cy + math.sin(r) * r1)], fill=(252, 206, 134, 165), width=4)
        sq1 = poly_pts(cx, cy, [(-224, -224), (224, -224), (224, 224), (-224, 224)], 0)
        sq2 = poly_pts(cx, cy, [(-224, -224), (224, -224), (224, 224), (-224, 224)], 45)
        d.polygon(sq1, outline=(252, 186, 102, 155), width=3)
        d.polygon(sq2, outline=(255, 226, 158, 195), width=3)

        # 左右对称升腾丝滑金橙火光飘带（营造蓄势流火灵韵）
        for sign in (-1, 1):
            wisp1 = [
                (cx + sign * (120 + 260 * math.sin(t * 2.2) + 180 * t), 1560 - t * 1240)
                for t in [i / 28.0 for i in range(29)]
            ]
            wisp2 = [
                (cx + sign * (60 + 180 * math.cos(t * 2.8) + 110 * t), 1460 - t * 1160)
                for t in [i / 26.0 for i in range(27)]
            ]
            draw_tapered_ribbon(d, wisp1, 22.0, (246, 146, 68, 155))
            draw_tapered_ribbon(d, wisp2, 12.0, (255, 218, 142, 190))

        arch = [(1200 + 720 * math.cos(math.radians(a)), 1420 + 480 * math.sin(math.radians(a))) for a in range(195, 346, 4)]
        draw_tapered_ribbon(d, arch, 14.0, (252, 192, 104, 175))
        draw_star_spike(d, cx, cy, 176, 84, (255, 214, 136, 245))
        draw_star_spike(d, cx, cy, 92, 44, (255, 250, 232, 255))

    def draw_wands_2x(d: ImageDraw.ImageDraw) -> None:
        draw_astral_wand_2x(d, 890, 1190, -16, 1360)
        draw_astral_wand_2x(d, 1510, 1190, 16, 1360)

    subj = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    subj = add_glow_hd(subj, draw_flame_wisps_2x, blur_r=18.0, strength=0.92)
    subj = add_glow_hd(subj, draw_wands_2x, blur_r=14.0, strength=0.92)

    arr = np.asarray(subj, dtype=np.float32)
    yy, _ = np.mgrid[0:SH, 0:SW].astype(np.float32)
    arr[..., 3] *= np.clip((SH * 0.78 - yy) / (SH * 0.16), 0.0, 1.0)
    subj_clean = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    canvas = Image.alpha_composite(bg, subj_clean)
    etch_img = build_copperplate_etch(subj_clean, (248, 176, 98), seed=4404, ring_cx=600, ring_cy=445)
    return canvas, etch_img


def draw_crescent_2x(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, fill_col: tuple[int, int, int, int]) -> None:
    pts_outer, pts_inner = [], []
    dx = r * 0.42
    for i in range(44):
        ang = math.radians(-90 + 180 * i / 43)
        pts_outer.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        pts_inner.append((cx + dx + math.cos(ang) * (r * 0.78), cy + math.sin(ang) * (r * 0.86)))
    d.polygon(pts_outer + list(reversed(pts_inner)), fill=fill_col)


def draw_chariot_wheel_2x(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float) -> None:
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(244, 214, 146, 240), width=11)
    d.ellipse([cx - r * 0.80, cy - r * 0.80, cx + r * 0.80, cy + r * 0.80], outline=(196, 168, 108, 195), width=4)
    for k in range(8):
        ang = math.radians(k * 45)
        d.line([(cx, cy), (cx + math.cos(ang) * r * 0.92, cy + math.sin(ang) * r * 0.92)], fill=(238, 206, 138, 220), width=7)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(252, 232, 178, 255), outline=(255, 255, 255, 255), width=4)


def make_chariot_pair() -> tuple[Image.Image, Image.Image]:
    """正位传说卡 VII 战车·正位：星空华盖、黄道星环、展翼星光护卫虚影（左银右金双极）与双星战车轮。"""
    bg = make_cosmic_bg((74, 56, 22), (42, 32, 18), seed=4505, star_col=(246, 222, 158), wisp_tint=(118, 92, 42))

    def draw_wings_and_veil_2x(d: ImageDraw.ImageDraw) -> None:
        # 背后宏伟对称光翼羽丝，左冷银月辉、右暖黄金芒，展现“正位传说”的史诗虚影层次
        for sign in (-1, 1):
            col_main = (196, 224, 255, 135) if sign < 0 else (246, 210, 128, 145)
            col_rim = (240, 248, 255, 165) if sign < 0 else (255, 238, 188, 175)
            for layer_i in range(4):
                y0 = 760 + layer_i * 150
                span_x = 840 - layer_i * 95
                wing = [
                    (1200 + sign * (t * span_x), y0 - 210 * math.sin(math.pi * t * 0.72) + 80 * t * t)
                    for t in [k / 24.0 for k in range(25)]
                ]
                draw_tapered_ribbon(d, wing, 28.0 - layer_i * 4.5, col_main)
                draw_tapered_ribbon(d, wing[:18], 10.0, col_rim)

    def draw_architecture_2x(d: ImageDraw.ImageDraw) -> None:
        cx, cy = 1200, 980
        # 星空华盖
        canopy = [(420, 590), (550, 390), (1200, 236), (1850, 390), (1980, 590), (1890, 630), (1680, 490), (1200, 390), (720, 490), (510, 630)]
        d.polygon(canopy, fill=(24, 26, 42, 200))
        d.line(canopy + [canopy[0]], fill=(246, 218, 152, 230), width=5)
        d.line([(490, 570), (1200, 344), (1910, 570)], fill=(252, 230, 174, 220), width=5)
        d.line([(470, 620), (470, 1620)], fill=(214, 184, 118, 115), width=4)
        d.line([(1930, 620), (1930, 1620)], fill=(214, 184, 118, 115), width=4)
        draw_star_spike(d, 1200, 240, 112, 52, (255, 240, 196, 255))
        for kx in (660, 830, 1010, 1390, 1570, 1740):
            ky = 450 - int(90 * math.exp(-((kx - 1200) / 440) ** 2))
            draw_star_spike(d, kx, ky, 22, 10, (242, 222, 168, 230))

        # 黄道双星环
        d.ellipse([cx - 500, cy - 500, cx + 500, cy + 500], outline=(244, 212, 142, 195), width=7)
        d.ellipse([cx - 410, cy - 410, cx + 410, cy + 410], outline=(210, 226, 255, 140), width=4)
        for deg in range(0, 360, 15):
            r = math.radians(deg)
            r0 = 420 if deg % 30 else 384
            d.line([(cx + math.cos(r) * r0, cy + math.sin(r) * r0), (cx + math.cos(r) * 492, cy + math.sin(r) * 492)], fill=(246, 216, 152, 175), width=4)

        # 中轴白金战车矛（分左右高光暗面，更有立体感）
        d.polygon([(1200, 428), (1240, 588), (1216, 1530), (1200, 1530)], fill=(198, 164, 96, 250))
        d.polygon([(1200, 428), (1200, 1530), (1184, 1530), (1160, 588)], fill=(252, 232, 178, 255))
        d.line([(1200, 428), (1200, 1530)], fill=(255, 252, 240, 255), width=4)

        d.polygon([(1200, 830), (1312, 980), (1200, 1150), (1088, 980)], fill=(24, 28, 46, 240))
        d.line([(1200, 830), (1312, 980), (1200, 1150), (1088, 980), (1200, 830)], fill=(252, 224, 160, 255), width=5)
        draw_star_spike(d, 1200, 980, 84, 36, (255, 246, 214, 255))

        # 左银月 / 右金阳肩印
        draw_crescent_2x(d, 710, 910, 104, (206, 226, 255, 240))
        d.ellipse([1604, 824, 1776, 996], fill=(242, 186, 86, 180), outline=(252, 212, 126, 245), width=6)
        draw_star_spike(d, 1690, 910, 72, 32, (255, 240, 198, 245))

        d.line([(660, 1490), (1740, 1490)], fill=(242, 208, 140, 235), width=11)
        draw_chariot_wheel_2x(d, 820, 1490, 184)
        draw_chariot_wheel_2x(d, 1580, 1490, 184)

    subj = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    subj = add_glow_hd(subj, draw_wings_and_veil_2x, blur_r=16.0, strength=0.82)
    subj = add_glow_hd(subj, draw_architecture_2x, blur_r=14.0, strength=0.88)

    arr = np.asarray(subj, dtype=np.float32)
    yy, _ = np.mgrid[0:SH, 0:SW].astype(np.float32)
    arr[..., 3] *= np.clip((SH * 0.80 - yy) / (SH * 0.16), 0.0, 1.0)
    subj_clean = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    canvas = Image.alpha_composite(bg, subj_clean)
    etch_img = build_copperplate_etch(subj_clean, (246, 216, 142), seed=4505, ring_cx=600, ring_cy=490)
    return canvas, etch_img


def main() -> None:
    OUT_MASTER.mkdir(parents=True, exist_ok=True)
    OUT_WEB.mkdir(parents=True, exist_ok=True)

    builders = [
        ("deepseek_rare", make_deepseek_pair),
        ("grok_common", make_grok_common_pair),
        ("sword3", make_sword3_pair),
        ("wand2", make_wand2_pair),
        ("chariot", make_chariot_pair),
    ]

    for key, fn in builders:
        astral_hi, etch_hi = fn()
        astral_out = astral_hi.convert("RGB").resize((OW, OH), Image.Resampling.LANCZOS)
        etch_out = etch_hi.convert("RGB").resize((OW, OH), Image.Resampling.LANCZOS)

        p1 = OUT_MASTER / f"astral_{key}.png"
        p2 = OUT_MASTER / f"etch_{key}.png"
        astral_out.save(p1, optimize=True)
        etch_out.save(p2, optimize=True)

        shutil.copy2(p1, OUT_WEB / p1.name)
        shutil.copy2(p2, OUT_WEB / p2.name)
        print(f"[OK] {key}: {p1.name} ({p1.stat().st_size} B), {p2.name} ({p2.stat().st_size} B)")


if __name__ == "__main__":
    main()
