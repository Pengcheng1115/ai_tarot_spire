"""
为 4 张方向 1 主角星魂原画准备：
1. web_demo 静态底图与 4 通道精确控制遮罩 (448x600 RGBA):
   - R: 人物与星象星光前景 Alpha (2.5D 深空/前景视差分离)
   - G: 星座连线与高光节律遮罩 (局部高通 + 亮度，驱动星流脉冲)
   - B: 脸部保护安全微风权重 (脸区与边缘强制为 0.0，发尾/裙摆/兽尾/光雾为 1.0)
   - A: 膝下星尘消散带权重 (y=0.62..0.90 驱动上升星尘粒子)
2. 9:16 适配 Google Flow Veo / Omni 的无缝黑底关键帧 (upload_9x16/*.jpg)
3. 缩小版 DeepSeek 方向 1 卡面动态 WebP 预览图 (preview_mini_deepseek_XVII.webp)
"""

import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
RAW_DIR = ROOT / "美术母版" / "候选样张_v2" / "raw"
V2_DIR = ROOT / "美术母版" / "候选样张_v2"
EXP_DIR = ROOT / "美术母版" / "动态卡面实验"
ASSETS_DIR = EXP_DIR / "web_demo" / "assets"
UPLOAD_916_DIR = EXP_DIR / "upload_9x16"
PROTO_CHARS_DIR = ROOT / "prototype" / "public" / "assets" / "chars"

MASK_W, MASK_H = 448, 600

CARDS = {
    "deepseek": {
        "proto_id": "deepseek",
        "raw": "v2_style1_deepseek_mini.png",
        "face": (0.49, 0.31, 0.21, 0.18),  # Q 版头部占比更大，扩大脸部零形变锁定区
        "keyframe_916": "frame_deepseek_mini_9x16.jpg",
    },
    "gpt": {
        "proto_id": "chatgpt",
        "raw": "v2_style1_gpt.png",
        "face": (0.50, 0.23, 0.15, 0.13),
        "keyframe_916": "frame_gpt_9x16.jpg",
    },
    "claude": {
        "proto_id": "claude",
        "raw": "v2_style1_claude.png",
        "face": (0.50, 0.23, 0.15, 0.13),
        "keyframe_916": "frame_claude_9x16.jpg",
    },
    "gemini": {
        "proto_id": "gemini",
        "raw": "v2_style1_gemini.png",
        "face": (0.50, 0.23, 0.15, 0.13),
        "keyframe_916": "frame_gemini_9x16.jpg",
    },
    "grok": {
        "proto_id": "grok",
        "raw": "v3_style1_grok.png",
        "face": (0.535, 0.19, 0.125, 0.10),
        "keyframe_916": "frame_grok_9x16.jpg",
    },
    "kimi": {
        "proto_id": "kimi",
        "raw": "v3_style1_kimi.png",
        "face": (0.485, 0.14, 0.135, 0.10),
        "keyframe_916": "frame_kimi_9x16.jpg",
    },
    "glm": {
        "proto_id": "glm",
        "raw": "v3_style1_glm.png",
        "face": (0.505, 0.155, 0.135, 0.10),
        "keyframe_916": "frame_glm_9x16.jpg",
    },
    "qwen": {
        "proto_id": "qwen",
        "raw": "v3_style1_qwen.png",
        "face": (0.51, 0.148, 0.135, 0.10),
        "keyframe_916": "frame_qwen_9x16.jpg",
    },
}


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, (edge1 - edge0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def build_control_mask(raw_path: Path, face_box: tuple[float, float, float, float]) -> Image.Image:
    im = Image.open(raw_path).convert("RGB").resize((MASK_W, MASK_H), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)

    # 1. R: 人物与星魂雾气前景分割 (#0B0D14 背景色差距离 + 柔和膨胀)
    bg = np.array([11.0, 13.0, 20.0], dtype=np.float32)
    dist = np.sqrt(np.sum((arr - bg) ** 2, axis=2))
    r_core = smoothstep(14.0, 68.0, dist)
    r_blur = np.asarray(
        Image.fromarray((r_core * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(4.5)),
        dtype=np.float32,
    ) / 255.0
    yy, xx = np.mgrid[0:MASK_H, 0:MASK_W].astype(np.float32)
    uy = yy / MASK_H
    ux = xx / MASK_W
    # 排除底部 12% 铭牌暗区避免误把星点当主体
    r_mask = np.clip(np.maximum(r_core, r_blur * 0.85), 0.0, 1.0) * (1.0 - smoothstep(0.84, 0.94, uy))

    # 2. G: 星座连线与高光节律 (局部高通 + 高亮度)
    lum = (arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114) / 255.0
    lum_blur = np.asarray(
        Image.fromarray(np.clip(lum * 255.0, 0, 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(5.0)),
        dtype=np.float32,
    ) / 255.0
    high_pass = np.clip((lum - lum_blur) * 4.8, 0.0, 1.0)
    bright_nodes = smoothstep(0.66, 0.95, lum)
    g_mask = np.clip(np.maximum(high_pass, bright_nodes * 0.95) * np.clip(r_mask * 1.4, 0.15, 1.0), 0.0, 1.0)

    # 3. B: 脸部零畸变安全微风权重 (椭圆脸部锁定为 0.0, 外缘 4% 锁定为 0.0)
    fcx, fcy, frx, fry = face_box
    fdist = np.sqrt(((ux - fcx) / frx) ** 2 + ((uy - fcy) / fry) ** 2)
    face_unlock = smoothstep(0.78, 1.35, fdist)
    edge_guard = (
        smoothstep(0.02, 0.07, ux)
        * smoothstep(0.02, 0.07, 1.0 - ux)
        * smoothstep(0.02, 0.07, uy)
        * smoothstep(0.03, 0.10, 0.96 - uy)
    )
    sway_base = 0.28 + 0.72 * smoothstep(0.32, 0.86, uy)
    b_mask = np.clip(r_mask * face_unlock * edge_guard * sway_base, 0.0, 1.0)

    # 4. A: 膝下消散星尘区权重
    dissolve_band = smoothstep(0.56, 0.70, uy) * (1.0 - smoothstep(0.84, 0.93, uy))
    a_mask = np.clip(dissolve_band * np.maximum(r_mask, 0.25), 0.0, 1.0)

    rgba = np.dstack([r_mask, g_mask, b_mask, a_mask])
    return Image.fromarray(np.clip(rgba * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def build_9x16_keyframe(raw_path: Path, out_path: Path) -> None:
    """将 3:4 原画无接缝镶嵌至 900x1600 (9:16) #0B0D14 黑色画布，供 Flow Veo 首尾同帧生视频。"""
    canvas = Image.new("RGBA", (900, 1600), (11, 13, 20, 255))
    im = Image.open(raw_path).convert("RGBA").resize((900, 1205), Image.Resampling.LANCZOS)

    # 上下各 36px 柔滑淡入 #0B0D14 消除硬边界
    alpha = Image.new("L", (900, 1205), 255)
    alpha_arr = np.asarray(alpha, dtype=np.float32).copy()
    for y in range(36):
        a = int(255 * (y / 36.0))
        alpha_arr[y, :] = a
        alpha_arr[1204 - y, :] = a
    im.putalpha(Image.fromarray(alpha_arr.astype(np.uint8), mode="L"))
    canvas.alpha_composite(im, (0, 60))
    canvas.convert("RGB").save(out_path, format="JPEG", quality=92, optimize=True)


def export_mini_deepseek_webp() -> Path:
    """用 Python + NumPy 渲染 24 帧 400x600 无缝循环动态 WebP（视差 + 微风 + 星座光脉 + 上升星尘 + 塔罗外框）。"""
    import math

    w, h = 400, 600
    card_bg_im = Image.open(ASSETS_DIR / "deepseek.png").convert("RGB").resize((w, int(round(1200 * w / 896))), Image.Resampling.LANCZOS)
    base_rgb = np.zeros((h, w, 3), dtype=np.float32)
    base_rgb[:, :] = np.array([11.0, 13.0, 20.0], dtype=np.float32)
    ch = min(h, card_bg_im.height)
    base_rgb[:ch, :w] = np.asarray(card_bg_im, dtype=np.float32)[:ch, :w]

    # 底部柔和融合成体暗区用于铭牌
    for y in range(478, h):
        t = min(1.0, (y - 478) / 56.0) ** 1.3
        base_rgb[y] = base_rgb[y] * (1.0 - t) + np.array([11.0, 13.0, 20.0]) * t

    mask_im = Image.open(ASSETS_DIR / "mask_deepseek.png").convert("RGBA").resize((w, h), Image.Resampling.BILINEAR)
    mask = np.asarray(mask_im, dtype=np.float32) / 255.0
    m_char, m_glow, m_sway, m_dissolve = mask[..., 0], mask[..., 1], mask[..., 2], mask[..., 3]

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ux = xx / w
    uy = yy / h

    # 预构建塔罗框叠加层
    frame_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    df = ImageDraw.Draw(frame_overlay)
    gold = (200, 164, 93, 255)
    df.rectangle([2, 2, w - 3, h - 3], outline=gold, width=2)
    div_y = 529
    df.line([(24, div_y), (w // 2 - 12, div_y)], fill=(200, 164, 93, 150), width=1)
    df.line([(w // 2 + 12, div_y), (w - 24, div_y)], fill=(200, 164, 93, 150), width=1)
    df.polygon([(w // 2, div_y - 4), (w // 2 + 4, div_y), (w // 2, div_y + 4), (w // 2 - 4, div_y)], fill=gold)

    f_sub = ImageFont.truetype(r"C:\Windows\Fonts\georgia.ttf", 10) if Path(r"C:\Windows\Fonts\georgia.ttf").exists() else ImageFont.load_default()
    f_rom = ImageFont.truetype(r"C:\Windows\Fonts\georgiab.ttf", 31) if Path(r"C:\Windows\Fonts\georgiab.ttf").exists() else ImageFont.load_default()
    df.text((w // 2, 541), "DEEPSEEK  ·  THE STAR", font=f_sub, fill=(196, 198, 210, 235), anchor="mm")
    df.text((w // 2, 569), "XVII", font=f_rom, fill=gold, anchor="mm")

    rng = np.random.default_rng(108)
    n_parts = 48
    p_x = rng.uniform(0.18, 0.82, n_parts)
    p_y0 = rng.uniform(0.62, 0.88, n_parts)
    p_spd = rng.integers(1, 3, n_parts)  # 整数循环周期保证首尾完全无缝衔接
    p_sz = rng.uniform(1.2, 2.8, n_parts)
    p_col = [(130, 234, 255) if i % 2 == 0 else (246, 224, 158) for i in range(n_parts)]

    frames: list[Image.Image] = []
    n_frames = 24
    for i in range(n_frames):
        phase = 2.0 * math.pi * (i / n_frames)

        # 1. 温和 2.5D 深空视差 + 零重力发丝/裙摆/鲸尾微风（保护脸部 m_sway=0）
        px_shift = math.sin(phase) * 3.5
        py_shift = math.cos(phase) * 2.0
        sway_dx = np.sin(uy * 11.0 - phase) * (2.6 * m_sway)
        sway_dy = np.cos(ux * 9.0 + phase) * (1.2 * m_sway)

        sample_x = np.clip(xx - px_shift * m_char + sway_dx, 0, w - 1)
        sample_y = np.clip(yy - py_shift * m_char + sway_dy, 0, h - 1)
        sx0 = np.floor(sample_x).astype(np.int32)
        sy0 = np.floor(sample_y).astype(np.int32)
        sx1 = np.minimum(sx0 + 1, w - 1)
        sy1 = np.minimum(sy0 + 1, h - 1)
        fx = (sample_x - sx0)[..., None]
        fy = (sample_y - sy0)[..., None]

        warped = (
            base_rgb[sy0, sx0] * (1.0 - fx) * (1.0 - fy)
            + base_rgb[sy0, sx1] * fx * (1.0 - fy)
            + base_rgb[sy1, sx0] * (1.0 - fx) * fy
            + base_rgb[sy1, sx1] * fx * fy
        )

        # 2. 星座脉动光波 + 柔和星箔斜掠高光
        wave = 0.5 + 0.5 * np.sin((ux * 4.0 - uy * 5.0) * math.pi + phase)
        foil = np.exp(-(((ux - 0.5 - 0.35 * math.sin(phase)) + (uy - 0.45) * 0.45) ** 2) / 0.032)
        glow_boost = (wave ** 2.0) * m_glow * 0.48 + foil * m_char * 0.14
        warped[..., 0] += glow_boost * 145.0
        warped[..., 1] += glow_boost * 225.0
        warped[..., 2] += glow_boost * 255.0

        frame_rgba = Image.fromarray(np.clip(warped, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

        # 3. 上升星尘粒子（整数周期推进实现完美首尾循环）
        p_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dp = ImageDraw.Draw(p_layer)
        for k in range(n_parts):
            t_p = ((i / n_frames) * p_spd[k] + (k * 0.17)) % 1.0
            cur_y = (p_y0[k] - t_p * 0.24) * h
            cur_x = (p_x[k] + math.sin(phase + k) * 0.015) * w
            fade = math.sin(math.pi * t_p)
            al = int(215 * fade)
            r = p_sz[k]
            dp.ellipse([cur_x - r, cur_y - r, cur_x + r, cur_y + r], fill=(*p_col[k], al))

        composed = Image.alpha_composite(frame_rgba, p_layer)
        composed = Image.alpha_composite(composed, frame_overlay).convert("RGB")
        frames.append(composed)

    webp_path = EXP_DIR / "preview_mini_deepseek_XVII.webp"
    frames[0].save(
        webp_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=66,
        loop=0,
        quality=84,
        method=4,
    )
    return webp_path


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_916_DIR.mkdir(parents=True, exist_ok=True)
    PROTO_CHARS_DIR.mkdir(parents=True, exist_ok=True)

    for cid, cfg in CARDS.items():
        raw_path = RAW_DIR / cfg["raw"]
        dst_art = ASSETS_DIR / f"{cid}.png"
        shutil.copy2(raw_path, dst_art)

        # 导出 448x600 高清立绘供 Vite 可玩原型直接加载 (精确对齐 3:4 宽高比防 CLS)
        with Image.open(raw_path) as im_raw:
            proto_im = im_raw.convert("RGB").resize((MASK_W, MASK_H), Image.Resampling.LANCZOS)
            dst_proto = PROTO_CHARS_DIR / f"{cfg['proto_id']}.png"
            proto_im.save(dst_proto, optimize=True)

        mask = build_control_mask(raw_path, cfg["face"])
        dst_mask = ASSETS_DIR / f"mask_{cid}.png"
        mask.save(dst_mask, optimize=True)

        dst_916 = UPLOAD_916_DIR / cfg["keyframe_916"]
        build_9x16_keyframe(raw_path, dst_916)
        print(f"[OK] {cid}: proto={dst_proto.name} ({proto_im.size}, {dst_proto.stat().st_size}B), mask={dst_mask.name}, 9x16={dst_916.name}")

    webp_path = export_mini_deepseek_webp()
    print(f"[OK] Animated WebP -> {webp_path} ({webp_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
