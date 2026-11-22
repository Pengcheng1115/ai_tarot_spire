"""
「方案 1 无界星幕 · P5R 木刻块面 × 方向 1 星魂虚影」统一画风生成脚本 (v2)
输出 6 张跨类别 600x856 底图（超采样 1200x1712 合成）：
1. v2_deepseek_rare.png  : 角色稀有《希望满溢》(XVII 星星) — RWS 17 星星八星木刻天象 + 小 DeepSeek 全身星魂
2. v2_grok_cutin.png     : 角色起始《恶魔斩斧》(XV 恶魔) — RWS 15 恶魔角翼五芒星锁链 + P5R 风黑金斜切虎牙眼神分镜 + X 巨斧
3. v2_sword3.png         : 公共攻击《宝剑三·裂风》(III) — RWS Swords03 三剑穿心木刻版画重绘
4. v2_wand2.png          : 公共技能《权杖二·持盈》(II) — RWS Wands02 持球远眺木刻版画重绘
5. v2_cup_queen.png      : 公共宫廷稀有《圣杯王后·潮汐女主》(Queen) — RWS Cups13 圣杯王后木刻版画重绘
6. v2_chariot.png        : 正位传说《战车·正位》(VII) — RWS 07 战车星空华盖双狮战车木刻版画重绘

同时输出至：
- 美术母版/卡牌风格方案_v2/assets/
- 美术母版/动态卡面实验/web_demo/card_styles/assets/
"""

from collections import deque
from pathlib import Path
import shutil
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import build_all8_style1_v3 as v3  # noqa: E402
import build_card_style_candidates as csc  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
OUT_V2 = ROOT / "美术母版" / "卡牌风格方案_v2" / "assets"
OUT_WEB = ROOT / "美术母版" / "动态卡面实验" / "web_demo" / "card_styles" / "assets"

SW, SH = 1200, 1712
OW, OH = 600, 856


def crop_rws_inner(
    path: Path,
    crop_box: tuple[float, float, float, float],
    erase_numeral_box: tuple[float, float, float, float] | None = None,
    erase_sig_box: tuple[float, float, float, float] | None = None,
) -> Image.Image:
    """净裁切 RWS1909 外边框及英文标题，按指定坐标抹去原顶罗马字与右下角签名。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = int(w * crop_box[0]), int(h * crop_box[1]), int(w * crop_box[2]), int(h * crop_box[3])
    arr = np.asarray(im, dtype=np.uint8).copy()

    def fill_box_with_median_bg(box_rel):
        bx0, by0, bx1, by1 = int(w * box_rel[0]), int(h * box_rel[1]), int(w * box_rel[2]), int(h * box_rel[3])
        patch = arr[max(0, by0 - 4):min(h, by1 + 4), max(0, bx0 - 18):min(w, bx0 - 2)]
        bg_col = np.median(patch.reshape(-1, 3), axis=0).astype(np.uint8) if len(patch) else np.array([210, 210, 210], dtype=np.uint8)
        arr[by0:by1, bx0:bx1] = bg_col

    if erase_numeral_box is not None:
        fill_box_with_median_bg(erase_numeral_box)
    if erase_sig_box is not None:
        fill_box_with_median_bg(erase_sig_box)

    return Image.fromarray(arr[y0:y1, x0:x1], mode="RGB")


def strip_sky_mask(rgb_arr: np.ndarray, mode: str) -> np.ndarray:
    """用黑墨轮廓屏障法从顶部与上侧外缘泛洪剥离旧版天空，返回 True 表示天空背景。"""
    h, w, _ = rgb_arr.shape
    smooth = np.asarray(Image.fromarray(rgb_arr, "RGB").filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.9)), dtype=np.float32)
    lum = (smooth[..., 0] * 0.299 + smooth[..., 1] * 0.587 + smooth[..., 2] * 0.114) / 255.0
    r, g, b = smooth[..., 0], smooth[..., 1], smooth[..., 2]
    sat = (smooth.max(axis=2) - smooth.min(axis=2)) / (smooth.max(axis=2) + 1e-3)

    ink_barrier = lum < 0.36
    barrier_u8 = ink_barrier.astype(np.uint8) * 255
    barrier_closed = np.asarray(Image.fromarray(barrier_u8, "L").filter(ImageFilter.MaxFilter(3)), dtype=np.uint8) > 127

    if mode == "yellow":
        sky_cand = ((lum > 0.62) & ((r - b) > 35.0)) | ((lum > 0.80) & (sat < 0.25))
    elif mode == "blue":
        sky_cand = ((lum > 0.56) & (b > r - 12.0) & (sat < 0.50)) | ((lum > 0.80) & (sat < 0.20))
    elif mode == "gray":
        sky_cand = (lum > 0.60) & (sat < 0.17)
    elif mode == "storm":
        # 宝剑三：直接清除所有浅灰背景区，保留红心、三剑与锐利暗云丝线
        sky_cand = (lum > 0.56) & (sat < 0.15)
        passable = sky_cand & (~ink_barrier)
        return passable
    elif mode == "black":
        return lum < 0.12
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
    sky = sky | (sky_dil & (~ink_barrier) & (lum > 0.52))
    return sky


def stylize_rws_to_astral_woodcut(
    src_path: Path,
    crop_box: tuple[float, float, float, float],
    sky_mode: str,
    suit_col: tuple[int, int, int],
    accent_col: tuple[int, int, int],
    gold_col: tuple[int, int, int],
    bg_tints: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]],
    seed: int,
    target_w: int = 860,
    paste_y: int = 128,
    erase_numeral_box: tuple[float, float, float, float] | None = None,
    erase_sig_box: tuple[float, float, float, float] | None = None,
    dissolve_range: tuple[float, float] = (0.56, 0.76),
    feather_sides: bool = True,
    ruby_boost: float = 0.48,
) -> Image.Image:
    """
    将 1909 韦特木刻原画转换为「P5R 高对比三阶版画墨线 × 方向 1 深空星魂」统一风格。
    """
    cropped = crop_rws_inner(src_path, crop_box, erase_numeral_box=erase_numeral_box, erase_sig_box=erase_sig_box)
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

    sc = np.array(suit_col, dtype=np.float32)
    ac = np.array(accent_col, dtype=np.float32)
    gc = np.array(gold_col, dtype=np.float32)

    shadow_rgb = sc * 0.42 + np.array([14.0, 18.0, 30.0], dtype=np.float32)
    mid_rgb = ac * 0.72 + gc * 0.28
    hi_rgb = gc * 0.85 + np.array([255.0, 248.0, 228.0], dtype=np.float32) * 0.15

    cel_rgb = (
        shadow_rgb * (1.0 - step1[..., None])
        + mid_rgb * (step1[..., None] * (1.0 - step2[..., None]))
        + hi_rgb * (step2[..., None])
    )
    warm_red = np.clip((arr[..., 0] - arr[..., 2] - 32.0) / 96.0, 0.0, 1.0) * (1.0 - ink)
    ruby_gold = np.array([224.0, 96.0, 88.0], dtype=np.float32)
    cel_rgb = cel_rgb * (1.0 - warm_red[..., None] * ruby_boost) + ruby_gold * (warm_red[..., None] * ruby_boost)

    ink_col = np.array([10.0, 12.0, 20.0], dtype=np.float32)
    out_rgb = cel_rgb * (1.0 - ink[..., None] * 0.92) + ink_col * (ink[..., None] * 0.92)

    ink_gx = np.abs(np.diff(ink, axis=1, prepend=ink[:, :1]))
    ink_gy = np.abs(np.diff(ink, axis=0, prepend=ink[:1, :]))
    rim_line = np.clip((ink_gx + ink_gy) * 1.9, 0.0, 1.0) * (~sky_mask)
    out_rgb = np.clip(out_rgb + (gc * 0.55 + ac * 0.45) * rim_line[..., None] * 0.72, 0, 255)

    alpha = (~sky_mask).astype(np.float32)
    if sky_mode == "storm":
        # 保留中心核心范围内的部分雨丝，渐隐最外缘孤立碎云线
        ch, cw = alpha.shape
        cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        radial_keep = np.exp(-(((cxx - cw * 0.5) / (cw * 0.40)) ** 2 + ((cyy - ch * 0.48) / (ch * 0.40)) ** 2))
        heart_or_sword = (arr[..., 0] - arr[..., 2] > 28) | ((arr[..., 2] > arr[..., 0] + 10) & (lum_s > 0.42))
        ink_only = (~heart_or_sword) & sky_mask & (lum_raw < 0.35)
        alpha = np.where(ink_only, np.clip(radial_keep * 0.42, 0, 0.42), alpha)
        alpha = np.where((~heart_or_sword) & (cyy < ch * 0.16), 0.0, alpha)

    if feather_sides:
        ch, cw = alpha.shape
        _, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        side_mask = np.clip(np.minimum(cxx, cw - 1 - cxx) / (cw * 0.07), 0.0, 1.0)
        alpha *= side_mask

    alpha_sm = np.asarray(Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32) / 255.0
    fg_rgba = Image.fromarray(np.dstack([out_rgb, np.clip(alpha_sm * 244.0, 0, 255)]).astype(np.uint8), mode="RGBA")

    tw = target_w
    th = int(round(fg_rgba.height * tw / fg_rgba.width))
    fg_scaled = fg_rgba.resize((tw, th), Image.Resampling.LANCZOS)

    layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    px = (SW - tw) // 2
    layer.alpha_composite(fg_scaled, (px, paste_y))

    la = np.asarray(layer, dtype=np.float32)
    la_a = la[..., 3] / 255.0
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    rng = np.random.default_rng(seed)
    noise_lo = np.asarray(Image.fromarray((rng.random((SH // 14, SW // 14)) * 255).astype(np.uint8), "L").resize((SW, SH), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    noise_hi = rng.random((SH, SW)).astype(np.float32)

    dy0, dy1 = SH * dissolve_range[0], SH * dissolve_range[1]
    y_prog = np.clip((yy - dy0) / max(1.0, dy1 - dy0), 0.0, 1.0)
    dissolve = np.clip(1.0 - (y_prog ** 1.1) * 1.18 + (noise_lo - 0.5) * 0.45 * y_prog + (noise_hi - 0.5) * 0.22 * y_prog, 0.0, 1.0)
    bot_guard = np.clip((SH * 0.78 - yy) / (SH * 0.08), 0.0, 1.0)
    final_a = la_a * dissolve * bot_guard
    la[..., 3] = np.clip(final_a * 255.0, 0, 255)
    body_final = Image.fromarray(la.astype(np.uint8), mode="RGBA")

    bg = csc.make_cosmic_bg(bg_tints[0], bg_tints[1], seed=seed, star_col=accent_col, wisp_tint=bg_tints[2])

    def draw_astrolabe_bg(d: ImageDraw.ImageDraw) -> None:
        cx, cy = SW, 980
        d.ellipse([cx - 720, cy - 720, cx + 720, cy + 720], outline=(*gold_col, 72), width=3)
        d.ellipse([cx - 560, cy - 560, cx + 560, cy + 560], outline=(*accent_col, 55), width=2)

    bg = csc.add_glow_hd(bg, draw_astrolabe_bg, blur_r=0.0)

    aura_mask = Image.fromarray(np.clip(final_a * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(14))
    aura_a = np.asarray(aura_mask, dtype=np.float32) / 255.0
    aura_arr = np.zeros((SH, SW, 4), dtype=np.float32)
    aura_arr[..., 0], aura_arr[..., 1], aura_arr[..., 2] = accent_col
    aura_arr[..., 3] = np.clip((aura_a - final_a * 0.5) * 138.0, 0, 138)

    out = Image.alpha_composite(bg, Image.fromarray(aura_arr.astype(np.uint8), mode="RGBA"))
    out = Image.alpha_composite(out, body_final)

    sparks = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sparks)
    ys_e, xs_e = np.where((final_a > 0.14) & (y_prog > 0.06) & (yy < SH * 0.76))
    if len(ys_e) > 0:
        idx = rng.choice(len(ys_e), size=min(240, len(ys_e)), replace=False)
        for ii in idx:
            sx = float(xs_e[ii]) + float(rng.uniform(-16, 16))
            sy = float(ys_e[ii]) + float(rng.uniform(-10, 34))
            if sy > SH * 0.78:
                continue
            r = float(rng.uniform(1.2, 3.6))
            col = (*gold_col, int(rng.integers(140, 240))) if rng.random() < 0.55 else (*accent_col, int(rng.integers(140, 240)))
            if rng.random() < 0.22:
                v3.draw_four_point_star(sd, sx, sy, r * 2.8, col)
            else:
                sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)

    return Image.alpha_composite(out, sparks)


def make_v2_deepseek_rare() -> Image.Image:
    """《希望满溢》角色稀有：RWS 17 星星干净八芒星群木刻天象底层 + @ZipZipPipe 小 DeepSeek 全身星魂。"""
    # 只擦去顶部正中 XVII 字样 (y1=0.060)，完整保留中央大八芒星顶尖；底部延至 0.39 保留全部 7 颗小白星
    cropped = crop_rws_inner(RWS_RAW / "rws_17_star.png", (0.06, 0.036, 0.94, 0.39), erase_numeral_box=(0.40, 0.025, 0.60, 0.060))
    arr = np.asarray(cropped.filter(ImageFilter.MedianFilter(3)), dtype=np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = (r * 0.299 + g * 0.587 + b * 0.114) / 255.0
    ch, cw, _ = arr.shape
    cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)

    sky = (b > r + 14.0) & (lum > 0.45)
    # 精准剔除右下侧孤立树枝/朱鹮与底部正中跪地少女头肩/山丘，完整保留 7 颗小白星与中央金星
    tree_zone = (cxx > cw * 0.83) & (cyy > ch * 0.70)
    woman_zone = (cxx > cw * 0.26) & (cxx < cw * 0.72) & (cyy > ch * 0.84)
    ink = lum < 0.32
    star_col = np.where(ink[..., None], np.array([10.0, 14.0, 26.0]), np.where(((r - b) > 35)[..., None], np.array([250.0, 224.0, 152.0]), np.array([176.0, 236.0, 255.0])))
    fade_bot = np.clip((ch * 0.98 - cyy) / (ch * 0.08), 0.0, 1.0)
    star_a = np.where((~sky) & (~tree_zone) & (~woman_zone), 230.0 * fade_bot, 0.0)
    sh_sc = int(round(920 * ch / cw * 0.86))
    star_rgba = Image.fromarray(np.dstack([star_col, star_a]).astype(np.uint8), mode="RGBA").resize((920, sh_sc), Image.Resampling.LANCZOS)
    # 在中央八芒星顶锐角补全清晰金边尖角，彻底杜绝平头裁切
    sd_tip = ImageDraw.Draw(star_rgba)
    sd_tip.polygon([(460, 12), (455, 39), (465, 39)], fill=(250, 224, 152, 235), outline=(10, 14, 26, 235))

    bg = csc.make_cosmic_bg((18, 52, 86), (12, 34, 58), seed=5101, star_col=(145, 226, 255), wisp_tint=(28, 72, 112))
    star_lay = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    star_lay.alpha_composite(star_rgba, ((SW - 920) // 2, 108))
    # 给中央主星补一抹干净星尖与星芒高光，确保顶角锐利对称
    def draw_zenith_flare_2x(d: ImageDraw.ImageDraw) -> None:
        csc.draw_star_spike(d, 1200, 294, 86, 38, (252, 234, 178, 225))

    s_arr = np.asarray(star_lay, dtype=np.float32)
    s_arr[..., 3] *= 0.68
    bg = Image.alpha_composite(bg, Image.fromarray(s_arr.astype(np.uint8), mode="RGBA"))
    bg = csc.add_glow_hd(bg, draw_zenith_flare_2x, blur_r=12.0, strength=0.72)

    raw_ds = Image.open(ROOT / "美术母版" / "候选样张_v2" / "raw" / "v2_style1_deepseek_mini.png").convert("RGBA")
    tw = 860
    th = int(round(raw_ds.height * tw / raw_ds.width))
    ds_res = raw_ds.resize((tw, th), Image.Resampling.LANCZOS)
    yy_r, xx_r = np.mgrid[0:th, 0:tw].astype(np.float32)
    d_arr = np.asarray(ds_res, dtype=np.float32)
    dlum = (d_arr[..., 0] * 0.299 + d_arr[..., 1] * 0.587 + d_arr[..., 2] * 0.114) / 255.0
    face_d = np.exp(-(((xx_r - tw * 0.50) / 165.0) ** 2 + ((yy_r - th * 0.30) / 170.0) ** 2))
    gx = np.abs(np.diff(dlum, axis=1, prepend=dlum[:, :1]))
    gy = np.abs(np.diff(dlum, axis=0, prepend=dlum[:1, :]))
    crisp = np.clip((gx + gy) * 2.2, 0.0, 1.0) * (1.0 - face_d * 0.85)
    d_arr[..., :3] = np.clip(d_arr[..., :3] + np.array([135.0, 215.0, 255.0]) * crisp[..., None] * 0.32, 0, 255)

    mask_x = np.clip(np.minimum(xx_r, tw - 1 - xx_r) / 100.0, 0.0, 1.0)
    mask_top = np.clip(yy_r / 80.0, 0.0, 1.0)
    mask_bot = np.clip((th * 0.88 - yy_r) / (th * 0.24), 0.0, 1.0)
    blend_a = np.clip((np.clip((dlum - 0.09) / 0.22, 0.0, 1.0) * 0.92 + 0.16) * mask_x * mask_top * mask_bot, 0.0, 1.0)
    d_arr[..., 3] = np.clip(np.maximum(blend_a, face_d * mask_bot) * 255.0, 0, 255)

    bg.alpha_composite(Image.fromarray(d_arr.astype(np.uint8), mode="RGBA"), ((SW - tw) // 2, 175))
    return bg


def make_v2_grok_cutin() -> Image.Image:
    """
    《恶魔斩斧》角色起始：
    P5R 版画灵感黑金斜切分镜 (Cut-In) + RWS 15 恶魔顶部角翼/倒五芒星 + 中下部纯净祭坛铁链（已彻底排除旁侧人物裸体），
    分镜窗内完整清晰露出 Grok 笑眼、虎牙与小王冠 + 巨型 X 战斧前景横劈。
    """
    dev_crop = crop_rws_inner(RWS_RAW / "rws_15_devil.png", (0.06, 0.048, 0.94, 0.88), erase_numeral_box=(0.40, 0.035, 0.60, 0.105))
    d_arr = np.asarray(dev_crop.filter(ImageFilter.MedianFilter(3)), dtype=np.float32)
    dlum = (d_arr[..., 0] * 0.299 + d_arr[..., 1] * 0.587 + d_arr[..., 2] * 0.114) / 255.0
    dw, dh = dev_crop.size
    dyy, dxx = np.mgrid[0:dh, 0:dw].astype(np.float32)
    # 只提取顶部角翼+倒五芒星 (y < 0.30) 与中央铁链圆环 (0.31 < x < 0.69, 0.72 < y < 0.87)
    upper_motif = (dyy < dh * 0.30) & (dlum > 0.16)
    center_chain = (dxx >= dw * 0.31) & (dxx <= dw * 0.69) & (dyy >= dh * 0.72) & (dyy <= dh * 0.86) & (dlum > 0.24)
    motif_zone = upper_motif | center_chain
    dev_col = np.zeros((dh, dw, 4), dtype=np.float32)
    dev_col[..., 0], dev_col[..., 1], dev_col[..., 2] = 228.0, 122.0, 102.0
    dev_col[..., 3] = np.where(motif_zone, np.clip((dlum - 0.16) / 0.55, 0.0, 1.0) * 105.0, 0.0)
    dev_im = Image.fromarray(dev_col.astype(np.uint8), mode="RGBA").resize((940, 1050), Image.Resampling.LANCZOS)

    bg = csc.make_cosmic_bg((68, 22, 26), (44, 16, 20), seed=5202, star_col=(246, 150, 126), wisp_tint=(92, 28, 36))
    bg.alpha_composite(dev_im, ((SW - 940) // 2, 105))

    spec = dict(v3.NEW_CHARS[0])
    fg_grok = v3.extract_clean_fg_norm(spec)
    gw, gh = fg_grok.size
    # Grok 头部及双马尾延伸裁剪，右边延伸出画布边缘、左边羽化隐入战斧后方，同时洗掉发丝领口间的封闭浅白孔洞
    face_box = (int(gw * 0.37), int(gh * 0.085), int(gw * 0.86), int(gh * 0.36))
    fw_cut = 720
    fh_cut = int(round(fw_cut * (face_box[3] - face_box[1]) / (face_box[2] - face_box[0])))
    face_crop = fg_grok.crop(face_box).resize((fw_cut, fh_cut), Image.Resampling.LANCZOS)
    fc_arr = np.asarray(face_crop, dtype=np.float32)
    fyy, fxx = np.mgrid[0:fh_cut, 0:fw_cut].astype(np.float32)
    # 保护面容中心（眼鼻唇肤色高光），剔除两侧高领外露的纯白封闭隙
    eye_focus = np.exp(-(((fxx - fw_cut * 0.49) / 145.0) ** 2 + ((fyy - fh_cut * 0.56) / 110.0) ** 2))
    face_shield = (((fxx - fw_cut * 0.49) / 82.0) ** 2 + ((fyy - fh_cut * 0.52) / 72.0) ** 2) < 1.0
    fc_min, fc_max = fc_arr[..., :3].min(axis=2), fc_arr[..., :3].max(axis=2)
    white_gap = (fc_min > 230.0) & ((fc_max - fc_min) < 18.0) & (fyy > fh_cut * 0.54) & (~face_shield)
    fc_arr[..., 3] = np.where(white_gap, 0.0, fc_arr[..., 3])
    # 左侧柔和羽化融进斜带，避免出现垂直方框边；面部保留高光、外围双马尾与衣领压暗融入黑金星魂色调
    left_feather = np.clip(fxx / 95.0, 0.0, 1.0)
    fc_arr[..., 3] *= left_feather
    flum = (fc_arr[..., 0] * 0.299 + fc_arr[..., 1] * 0.587 + fc_arr[..., 2] * 0.114) / 255.0
    fgx = np.abs(np.diff(flum, axis=1, prepend=flum[:, :1]))
    fgy = np.abs(np.diff(flum, axis=0, prepend=flum[:1, :]))
    f_edge = np.clip((fgx + fgy) * 2.2, 0.0, 1.0) * (1.0 - eye_focus * 0.72)
    mood = 0.88 + 0.12 * eye_focus
    fc_arr[..., :3] = np.clip(
        fc_arr[..., :3] * mood[..., None] + np.array([244.0, 206.0, 134.0]) * f_edge[..., None] * 0.28,
        0.0,
        255.0,
    )
    face_crop = Image.fromarray(fc_arr.astype(np.uint8), mode="RGBA")

    # P5R 斜切星轨分镜窗 (-7° 斜带，高度足够完整容纳王冠、蓝眼与虎牙笑脸)
    cutin_mask = Image.new("L", (SW, SH), 0)
    md = ImageDraw.Draw(cutin_mask)
    band_pts = [(0, 290), (SW, 165), (SW, 625), (0, 750)]
    md.polygon(band_pts, fill=255)
    cutin_bg = Image.new("RGBA", (SW, SH), (28, 12, 18, 236))
    cutin_bg.putalpha(cutin_mask)
    bg = Image.alpha_composite(bg, cutin_bg)

    # 人物延伸铺满斜带中右段
    f_layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    f_layer.alpha_composite(face_crop, (490, 152))
    fa = np.asarray(f_layer, dtype=np.float32)
    fa[..., 3] = (fa[..., 3] / 255.0) * (np.asarray(cutin_mask, dtype=np.float32) / 255.0) * 250.0
    bg = Image.alpha_composite(bg, Image.fromarray(fa.astype(np.uint8), mode="RGBA"))

    def draw_cutin_rails_2x(d: ImageDraw.ImageDraw) -> None:
        d.line([(0, 580), (csc.HDW, 330)], fill=(244, 206, 134, 245), width=7)
        d.line([(0, 598), (csc.HDW, 348)], fill=(238, 118, 96, 168), width=3)
        d.line([(0, 1500), (csc.HDW, 1250)], fill=(244, 206, 134, 245), width=7)
        d.line([(0, 1482), (csc.HDW, 1232)], fill=(238, 118, 96, 168), width=3)

    bg = csc.add_glow_hd(bg, draw_cutin_rails_2x, blur_r=10.0, strength=0.80)

    # 巨型 X 战斧靠左倾斜横劈突破斜带
    yy_g, xx_g = np.mgrid[0:gh, 0:gw].astype(np.float32)
    nx, ny = xx_g / gw, yy_g / gh
    g_arr = np.asarray(fg_grok, dtype=np.float32)
    ga = g_arr[..., 3] / 255.0
    right_cut = np.where(ny < 0.18, 0.415, 0.415 - (ny - 0.18) * (0.125 / 0.085))
    axe_mask = ga * ((ny < 0.268) & (nx < right_cut) | (ny >= 0.268) & (ny < 0.345) & (nx < 0.165) | (ny >= 0.260) & (ny <= 0.314) & (nx >= 0.204) & (nx <= 0.270)).astype(np.float32)
    axe_rgba = g_arr.copy()
    axe_rgba[..., 3] = axe_mask * 255.0
    ays, axs = np.where(axe_mask > 0.15)
    ax0, ay0, ax1, ay1 = max(0, int(axs.min()) - 4), max(0, int(ays.min()) - 4), min(gw, int(axs.max()) + 4), min(gh, int(ays.max()) + 4)
    axe_head = Image.fromarray(axe_rgba[ay0:ay1, ax0:ax1].astype(np.uint8), mode="RGBA")
    sx_rel = (0.237 * gw - ax0) / max(1, ax1 - ax0)
    sy_rel = (0.305 * gh - ay0) / max(1, ay1 - ay0)

    head_w = 450
    head_h = int(round(axe_head.height * head_w / axe_head.width))
    head_sc = axe_head.resize((head_w, head_h), Image.Resampling.LANCZOS)

    temp = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    px0, py0 = 135, 132
    sx2, sy2 = (px0 + head_w * sx_rel) * 2, (py0 + head_h * sy_rel) * 2
    haft_hd = Image.new("RGBA", (SW * 2, SH * 2), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haft_hd)
    ang = -5.2
    hd.polygon(csc.poly_pts(sx2, sy2, [(-15, -16), (15, -16), (12, 820), (-12, 820)], ang), fill=(38, 22, 26, 255), outline=(244, 204, 136, 255))
    hd.polygon(csc.poly_pts(sx2, sy2, [(-14, -16), (-4, -16), (-3, 820), (-11, 820)], ang), fill=(242, 200, 140, 245))
    spike = csc.poly_pts(sx2, sy2, [(-18, 808), (18, 808), (0, 945)], ang)
    hd.polygon(spike, fill=(84, 34, 38, 255), outline=(244, 202, 136, 255))
    temp.alpha_composite(haft_hd.resize((SW, SH), Image.Resampling.LANCZOS))
    temp.alpha_composite(head_sc, (px0, py0))

    axe_tilted = temp.rotate(-14, center=(340, 440), resample=Image.Resampling.BICUBIC)
    aa = np.asarray(axe_tilted, dtype=np.float32)
    yy_f, _ = np.mgrid[0:SH, 0:SW].astype(np.float32)
    aa[..., 3] *= np.clip((SH * 0.74 - yy_f) / (SH * 0.14), 0.0, 1.0)
    axe_final = Image.fromarray(aa.astype(np.uint8), mode="RGBA")

    aura = Image.fromarray(aa[..., 3].astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(14))
    au_arr = np.zeros((SH, SW, 4), dtype=np.float32)
    au_arr[..., 0], au_arr[..., 1], au_arr[..., 2] = 242.0, 118.0, 98.0
    au_arr[..., 3] = np.clip((np.asarray(aura, dtype=np.float32) - aa[..., 3] * 0.5) * 0.65, 0, 155)
    bg = Image.alpha_composite(bg, Image.fromarray(au_arr.astype(np.uint8), mode="RGBA"))
    return Image.alpha_composite(bg, axe_final)


def main() -> None:
    OUT_V2.mkdir(parents=True, exist_ok=True)
    OUT_WEB.mkdir(parents=True, exist_ok=True)

    jobs = {
        "v2_deepseek_rare.png": make_v2_deepseek_rare(),
        "v2_grok_cutin.png": make_v2_grok_cutin(),
        "v2_sword3.png": stylize_rws_to_astral_woodcut(
            RWS_RAW / "rws_swords_03.png",
            crop_box=(0.055, 0.036, 0.945, 0.955),
            sky_mode="storm",
            suit_col=(48, 128, 178),
            accent_col=(142, 224, 255),
            gold_col=(244, 214, 150),
            bg_tints=((18, 52, 78), (12, 34, 52), (34, 92, 128)),
            seed=5303,
            target_w=780,
            paste_y=120,
            erase_numeral_box=(0.40, 0.025, 0.58, 0.088),
            erase_sig_box=(0.76, 0.81, 0.94, 0.94),
            dissolve_range=(0.60, 0.78),
            feather_sides=True,
            ruby_boost=0.82,
        ),
        "v2_wand2.png": stylize_rws_to_astral_woodcut(
            RWS_RAW / "rws_wands_02.png",
            crop_box=(0.055, 0.036, 0.945, 0.955),
            sky_mode="gray",
            suit_col=(168, 84, 34),
            accent_col=(250, 178, 98),
            gold_col=(248, 218, 148),
            bg_tints=((78, 38, 16), (48, 24, 10), (122, 58, 22)),
            seed=5404,
            target_w=760,
            paste_y=102,
            erase_numeral_box=(0.42, 0.025, 0.58, 0.082),
            erase_sig_box=(0.82, 0.80, 0.95, 0.94),
            dissolve_range=(0.56, 0.76),
            feather_sides=True,
        ),
        "v2_cup_queen.png": stylize_rws_to_astral_woodcut(
            RWS_RAW / "rws_cups_queen.png",
            crop_box=(0.055, 0.036, 0.945, 0.896),
            sky_mode="blue",
            suit_col=(44, 156, 152),
            accent_col=(132, 228, 224),
            gold_col=(246, 218, 152),
            bg_tints=((16, 62, 68), (12, 42, 52), (28, 92, 98)),
            seed=5505,
            target_w=810,
            paste_y=118,
            dissolve_range=(0.58, 0.76),
            feather_sides=True,
        ),
        "v2_chariot.png": stylize_rws_to_astral_woodcut(
            RWS_RAW / "rws_07_chariot.png",
            crop_box=(0.055, 0.036, 0.945, 0.896),
            sky_mode="yellow",
            suit_col=(186, 146, 68),
            accent_col=(246, 218, 146),
            gold_col=(252, 232, 174),
            bg_tints=((68, 52, 22), (40, 30, 16), (112, 86, 38)),
            seed=5606,
            target_w=810,
            paste_y=112,
            erase_numeral_box=(0.41, 0.030, 0.59, 0.074),
            dissolve_range=(0.58, 0.76),
            feather_sides=True,
        ),
    }

    for name, img in jobs.items():
        out_im = img.convert("RGB").resize((OW, OH), Image.Resampling.LANCZOS)
        p_out = OUT_V2 / name
        out_im.save(p_out, optimize=True)
        shutil.copy2(p_out, OUT_WEB / name)
        print(f"[OK] {name}: {out_im.size}, {p_out.stat().st_size} B")


if __name__ == "__main__":
    main()
