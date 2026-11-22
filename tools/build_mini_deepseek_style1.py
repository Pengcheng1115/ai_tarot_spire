"""
基于社区公认缩小版 DeepSeek（@ZipZipPipe `ref_deepseek_chibi.png`），
生成与另三位主角完全统一、零白边、膝下星尘消散的「方向 1 · 星魂发光虚影」原画：
`美术母版/候选样张_v2/raw/v2_style1_deepseek_mini.png` (896x1200)
并更新 `style1_deepseek_XVII.png` 与对比总览图。
"""

import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
REF_CHIBI = ROOT / "美术母版" / "标准人设参考" / "ref_deepseek_chibi.png"
OUT_RAW = ROOT / "美术母版" / "候选样张_v2" / "raw" / "v2_style1_deepseek_mini.png"
V2_DIR = ROOT / "美术母版" / "候选样张_v2"


def flood_exterior_mask(white_mask: np.ndarray) -> np.ndarray:
    """从四条图像边向内 4-邻域泛洪标记所有外部纯白背景，内部围裙/高光/白袜不受影响。"""
    h, w = white_mask.shape
    bg = np.zeros((h, w), dtype=bool)
    bg[0, :] = white_mask[0, :]
    bg[-1, :] = white_mask[-1, :]
    bg[:, 0] |= white_mask[:, 0]
    bg[:, -1] |= white_mask[:, -1]

    # 矢量化行列传播：单次同时覆盖水平整段并向邻行蔓延，几十轮即可完全收敛
    for _ in range(max(h, w)):
        prev = bg.copy()
        # 向上、下、左、右传播
        bg[1:, :] |= bg[:-1, :] & white_mask[1:, :]
        bg[:-1, :] |= bg[1:, :] & white_mask[:-1, :]
        bg[:, 1:] |= bg[:, :-1] & white_mask[:, 1:]
        bg[:, :-1] |= bg[:, 1:] & white_mask[:, :-1]
        if np.array_equal(bg, prev):
            break
    return bg


def extract_clean_fg(src_path: Path) -> Image.Image:
    """抠出缩小版 DeepSeek 本体：外缘去白边去溢色，保留内部白围裙与白花边 100% 不透明。"""
    im = Image.open(src_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)

    # 仅视几乎无彩度的明亮近白像素为背景候选
    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)
    white_cand = (c_min > 236.0) & ((c_max - c_min) < 20.0)
    bg_ext = flood_exterior_mask(white_cand)

    # 同步处理“发丝与手臂之间的完全封闭小纯白镂空”（面积极小且极其纯白，避开脸部高光、围裙/领口/白袜区域）
    h, w = bg_ext.shape
    yy, xx = np.mgrid[0:h, 0:w]
    pure_white = (c_min > 240.0) & ((c_max - c_min) < 14.0)
    # 脸颊/眼睛/鼻尖 + 围裙+胸口白衬衣+白袜核心区保护，绝不镂空本体
    face_protect_hole = (((xx - w * 0.49) / (w * 0.14)) ** 2 + ((yy - h * 0.28) / (h * 0.10)) ** 2) <= 1.0
    garment_protect = (
        face_protect_hole
        | ((xx > w * 0.34) & (xx < w * 0.66) & (yy > h * 0.34) & (yy < h * 0.78))
        | ((xx > w * 0.35) & (xx < w * 0.63) & (yy > h * 0.77) & (yy < h * 0.94))
    )
    bg_mask = bg_ext | (pure_white & (~garment_protect))

    fg_bin = (~bg_mask).astype(np.uint8) * 255
    # 轻微向内收缩 1px 并做 1.5px 柔和羽化
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=1.1))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    # 内部高置信区拉回 1.0，防止半透孔洞
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid * 0.95), 0.0, 1.0)

    # 边缘色彩去白边净化（向深海青蓝去溢色）
    decontam = np.array([28.0, 56.0, 108.0], dtype=np.float32)
    edge_blend = np.clip((0.94 - alpha) / 0.94, 0.0, 1.0) ** 1.25
    rgb = arr * (1.0 - edge_blend[..., None] * 0.85) + decontam * (edge_blend[..., None] * 0.85)

    # 裁出紧致前景包围盒
    ys, xs = np.where(alpha > 0.04)
    y0, y1 = max(0, int(ys.min()) - 6), min(h, int(ys.max()) + 6)
    x0, x1 = max(0, int(xs.min()) - 6), min(w, int(xs.max()) + 6)

    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))


def draw_four_point_star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: tuple[int, int, int, int]) -> None:
    inner = r * 0.24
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


def paint_cosmos_backdrop(w: int, h: int, cx: float, cy: float, seed: int = 2026) -> Image.Image:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # 基底 #0B0D14 + 深空青紫星云渐变
    base = np.zeros((h, w, 4), dtype=np.float32)
    base[..., 0] = 11.0
    base[..., 1] = 13.0
    base[..., 2] = 20.0
    base[..., 3] = 255.0

    # 柔和人物身后青蓝-淡金星魂光环
    dist2 = ((xx - cx) / 260.0) ** 2 + ((yy - cy) / 360.0) ** 2
    aura_cyan = np.exp(-dist2 * 1.15)
    base[..., 0] += aura_cyan * 16.0
    base[..., 1] += aura_cyan * 54.0
    base[..., 2] += aura_cyan * 92.0

    # 左上/右中淡星云条带（保持底端 15% 纯净黑曜石底）
    nebula_1 = np.exp(-(((xx - w * 0.25) / 240.0) ** 2 + ((yy - h * 0.28) / 210.0) ** 2))
    nebula_2 = np.exp(-(((xx - w * 0.78) / 260.0) ** 2 + ((yy - h * 0.45) / 230.0) ** 2))
    fade_bot = np.clip((h * 0.90 - yy) / (h * 0.16), 0.0, 1.0)
    neb = (nebula_1 * 0.65 + nebula_2 * 0.75) * fade_bot
    base[..., 0] += neb * 14.0
    base[..., 1] += neb * 32.0
    base[..., 2] += neb * 54.0

    bg_img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGBA")
    star_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(star_layer)

    # 约 210 颗随机远处微星（避免落在底端 12% 铭牌区）
    for _ in range(210):
        sx = float(rng.uniform(18, w - 18))
        sy = float(rng.uniform(22, h * 0.87))
        br = int(rng.integers(90, 235))
        tint = (br, min(255, br + 15), 255, int(rng.integers(90, 210))) if rng.random() < 0.7 else (255, 228, 175, int(rng.integers(90, 200)))
        if rng.random() < 0.14:
            draw_four_point_star(d, sx, sy, float(rng.uniform(4.5, 9.5)), tint)
        else:
            rad = float(rng.uniform(0.6, 1.9))
            d.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=tint)

    return Image.alpha_composite(bg_img, star_layer)


def stylize_astral_chibi(fg_scaled: Image.Image, target_w: int, target_h: int, paste_x: int, paste_y: int) -> Image.Image:
    """将抠出的 Q 版 DeepSeek 转化为星魂发光半透明形态 + 膝下星尘消散 + 星座连线 + 星芒水滴。"""
    w, h = target_w, target_h
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(fg_scaled, (paste_x, paste_y))

    arr = np.asarray(layer, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3] / 255.0

    # 1. 计算边缘 & 线条高光（Sobel 梯度），生成星魂外发光与描边高光
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(alpha, axis=1, prepend=alpha[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :])) + np.abs(np.diff(alpha, axis=0, prepend=alpha[:1, :]))
    edge = np.clip((gx + gy) * 3.4, 0.0, 1.0) * (alpha > 0.08)

    # 柔和星魂外光晕（青蓝 + 银金）
    aura_mask = Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(15))
    aura_a = np.asarray(aura_mask, dtype=np.float32) / 255.0
    aura_layer = np.zeros((h, w, 4), dtype=np.float32)
    aura_layer[..., 0] = 110.0
    aura_layer[..., 1] = 220.0
    aura_layer[..., 2] = 255.0
    aura_layer[..., 3] = np.clip((aura_a - alpha * 0.55) * 145.0, 0.0, 145.0)

    # 2. 冷银星魂色调映射：保留清晰 Q 版五官脸颊与蓝眼，礼服与外廓适度半透融合星空
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # 脸部焦点中心（基于缩放后贴图范围定位）
    fh, fw = fg_scaled.height, fg_scaled.width
    face_cx = paste_x + fw * 0.48
    face_cy = paste_y + fh * 0.31
    face_dist = np.sqrt(((xx - face_cx) / (fw * 0.23)) ** 2 + ((yy - face_cy) / (fh * 0.17)) ** 2)
    face_protect = np.clip(1.0 - (face_dist - 0.55) * 1.4, 0.0, 1.0)

    # 冷调星辉微调 + 边缘青银色发光叠加
    graded_rgb = rgb.copy()
    # 非脸部区域微微提青银光雾，高对比维持轮廓可读性
    spirit_tint = np.array([150.0, 224.0, 255.0], dtype=np.float32)
    gold_tint = np.array([242.0, 214.0, 150.0], dtype=np.float32)
    blend_cool = (1.0 - face_protect) * 0.14
    graded_rgb = graded_rgb * (1.0 - blend_cool[..., None]) + spirit_tint * blend_cool[..., None]

    # 沿轮廓线叠加银青+碎金边光
    yy_mix = np.clip(yy / h, 0.0, 1.0)[..., None]
    edge_col = spirit_tint * (1.0 - yy_mix * 0.45) + gold_tint * (yy_mix * 0.45)
    graded_rgb = np.clip(graded_rgb + edge_col * (edge[..., None] * 0.62 * (1.0 - face_protect[..., None] * 0.6)), 0, 255)

    # 3. 膝下星尘消散遮罩：从约全身 74% 处柔和消散到底端 98%
    rng = np.random.default_rng(77)
    noise_lo = np.asarray(
        Image.fromarray((rng.random((h // 10, w // 10)) * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    noise_hi = rng.random((h, w)).astype(np.float32)
    dissolve_y0 = paste_y + fh * 0.72
    dissolve_y1 = paste_y + fh * 0.99
    y_prog = np.clip((yy - dissolve_y0) / max(1.0, (dissolve_y1 - dissolve_y0)), 0.0, 1.0)

    # 在脸与胸以上保留 0.96 实感，裙摆/鱼尾 0.84 半透，脚踝与鞋彻底化为星尘颗粒
    body_alpha = 0.84 + 0.14 * face_protect + 0.12 * edge
    dissolve_mask = np.clip(1.0 - (y_prog ** 1.15) * 1.15 + (noise_lo - 0.5) * 0.42 * y_prog + (noise_hi - 0.5) * 0.24 * y_prog, 0.0, 1.0)
    final_alpha = np.clip(alpha * body_alpha * dissolve_mask, 0.0, 1.0)

    # 底部留出纯暗星夜用于塔罗铭牌 (y >= 1028 强制淡出)
    bot_guard = np.clip((1036.0 - yy) / 56.0, 0.0, 1.0)
    final_alpha *= bot_guard

    body_img = Image.fromarray(
        np.dstack([np.clip(graded_rgb, 0, 255), np.clip(final_alpha * 255.0, 0, 255)]).astype(np.uint8),
        mode="RGBA",
    )
    aura_img = Image.fromarray(aura_layer.astype(np.uint8), mode="RGBA")
    combined = Image.alpha_composite(aura_img, body_img)

    # 4. 绘制覆盖在人物身周与鲸尾/裙摆上的星象连线、星芒节点、消散星尘粒子与掌心星芒水滴
    constellation = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(constellation)

    # 星座几何节点（跟随缩放体坐标）
    def pt(rx: float, ry: float) -> tuple[float, float]:
        return (paste_x + fw * rx, paste_y + fh * ry)

    chain_whale_tail = [pt(0.68, 0.74), pt(0.84, 0.68), pt(0.92, 0.56), pt(0.85, 0.50)]
    chain_skirt = [pt(0.28, 0.64), pt(0.42, 0.56), pt(0.56, 0.65), pt(0.71, 0.71), pt(0.47, 0.76), pt(0.32, 0.72)]
    chain_hair = [pt(0.21, 0.37), pt(0.16, 0.49), pt(0.24, 0.56), pt(0.36, 0.48)]

    for chain in (chain_whale_tail, chain_skirt, chain_hair):
        for i in range(len(chain) - 1):
            dc.line([chain[i], chain[i + 1]], fill=(165, 232, 255, 165), width=2)
        for p in chain:
            draw_four_point_star(dc, p[0], p[1], 7.0, (248, 224, 162, 230))
            dc.ellipse([p[0] - 2.2, p[1] - 2.2, p[0] + 2.2, p[1] + 2.2], fill=(255, 255, 255, 255))

    # 在消散区间撒入发光的青银与碎金星尘粒子
    ys_emit, xs_emit = np.where((alpha > 0.15) & (y_prog > 0.08) & (yy < 1020))
    if len(ys_emit) > 0:
        sample_idx = rng.choice(len(ys_emit), size=min(260, len(ys_emit)), replace=False)
        for idx in sample_idx:
            px = float(xs_emit[idx]) + float(rng.uniform(-12, 12))
            py = float(ys_emit[idx]) + float(rng.uniform(-8, 28))
            if py > 1030:
                continue
            r = float(rng.uniform(0.9, 3.2))
            col = (255, 230, 168, int(rng.integers(140, 245))) if rng.random() < 0.55 else (130, 232, 255, int(rng.integers(140, 245)))
            if rng.random() < 0.18:
                draw_four_point_star(dc, px, py, r * 2.6, col)
            else:
                dc.ellipse([px - r, py - r, px + r, py + r], fill=col)

    # 掌心上方（右侧举手上方）悬浮的小巧发光星芒水滴（契合 XVII · 星星）
    orb_x, orb_y = pt(0.85, 0.24)
    orb_glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    do = ImageDraw.Draw(orb_glow)
    for rad, al in [(34, 38), (22, 75), (14, 130)]:
        do.ellipse([orb_x - rad, orb_y - rad, orb_x + rad, orb_y + rad], fill=(88, 224, 255, al))
    orb_glow = orb_glow.filter(ImageFilter.GaussianBlur(7))
    combined = Image.alpha_composite(combined, orb_glow)

    # 水滴实体轮廓 + 内部高光 + 小星芒
    drop_pts = [
        (orb_x, orb_y - 16),
        (orb_x + 9, orb_y - 2),
        (orb_x + 10, orb_y + 7),
        (orb_x, orb_y + 13),
        (orb_x - 10, orb_y + 7),
        (orb_x - 9, orb_y - 2),
    ]
    dc.polygon(drop_pts, fill=(135, 235, 255, 235), outline=(235, 250, 255, 255))
    draw_four_point_star(dc, orb_x, orb_y + 2, 13.0, (255, 244, 210, 210))
    draw_four_point_star(dc, orb_x - 18, orb_y - 14, 5.5, (180, 242, 255, 210))

    return Image.alpha_composite(combined, constellation)


def main() -> None:
    OUT_RAW.parent.mkdir(parents=True, exist_ok=True)
    fg = extract_clean_fg(REF_CHIBI)

    # 等比缩放到 915px 高，保持 2.5~3 头身饱满构图并给底部铭牌留足 15% 暗夜空间
    target_h = 915
    target_w = int(round(fg.width * target_h / fg.height))
    fg_scaled = fg.resize((target_w, target_h), Image.Resampling.LANCZOS)

    canvas_w, canvas_h = 896, 1200
    paste_x = (canvas_w - target_w) // 2 + 8
    paste_y = 88

    bg = paint_cosmos_backdrop(canvas_w, canvas_h, cx=canvas_w * 0.49, cy=canvas_h * 0.43)
    astral_fg = stylize_astral_chibi(fg_scaled, canvas_w, canvas_h, paste_x, paste_y)
    final_im = Image.alpha_composite(bg, astral_fg).convert("RGB")
    final_im.save(OUT_RAW, optimize=True)
    print(f"[OK] Generated Mini DeepSeek Style 1 raw -> {OUT_RAW} | size={final_im.size}")

    # 备份成体版单卡，保留存档
    adult_src = V2_DIR / "style1_deepseek_XVII.png"
    adult_bak = V2_DIR / "style1_deepseek_adult_XVII.png"
    if adult_src.exists() and not adult_bak.exists():
        shutil.copy2(adult_src, adult_bak)
        print(f"[OK] Backed up adult DeepSeek Style 1 -> {adult_bak.name}")


if __name__ == "__main__":
    main()
