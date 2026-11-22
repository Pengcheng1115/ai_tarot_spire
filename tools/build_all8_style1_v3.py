"""
基于 @ZipZipPipe 官方正常比例原画，程序化生成新增 4 位主角（Grok / Kimi / 智谱 GLM / 千问 Qwen）的
「方向 1 · 星魂发光二次元虚影」无框原画 (896x1200)，与前 4 位对齐并排印全 8 张 v3 正式主卡 (800x1200)：
- 严格遵循《设计总纲》第 11 节：Claude 改为 VIII 力量；卡面底框「中文牌名放大、罗马数字缩小」
- 输出目录：
  - 无框原画: 美术母版/候选样张_v2/raw/v3_style1_{grok,kimi,glm,qwen}.png
  - 8 张 v3 主卡与对照总览: 美术母版/正式角色主卡_v3/
"""

from collections import deque
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
REF_DIR = ROOT / "美术母版" / "标准人设参考"
RAW_DIR = ROOT / "美术母版" / "候选样张_v2" / "raw"
V3_DIR = ROOT / "美术母版" / "正式角色主卡_v3"

CARD_W, CARD_H = 800, 1200
RAW_W, RAW_H = 896, 1200

NEW_CHARS = [
    {
        "id": "grok",
        "src": REF_DIR / "ref_grok.jpg",
        "raw_out": RAW_DIR / "v3_style1_grok.png",
        "seed": 3101,
        "target_h": 985,
        "paste_y": 36,
        "offset_x": -4,
        "face": (0.565, 0.195, 0.105, 0.085),
        "shield_box": (0.37, 0.23, 0.72, 0.86),
        "edge_decontam": (42.0, 26.0, 38.0),
        "aura_col": (228, 102, 96),
        "accent_col": (246, 150, 126),
        "gold_col": (242, 206, 138),
        "nebula_tint": (36.0, 18.0, 32.0),
        "constellations": [
            [(0.18, 0.12), (0.31, 0.24), (0.14, 0.34), (0.28, 0.44)],
            [(0.64, 0.10), (0.81, 0.18), (0.86, 0.36), (0.74, 0.56)],
            [(0.34, 0.62), (0.48, 0.72), (0.67, 0.66), (0.79, 0.76)],
        ],
    },
    {
        "id": "kimi",
        "src": REF_DIR / "ref_kimi.jpg",
        "raw_out": RAW_DIR / "v3_style1_kimi.png",
        "seed": 3202,
        "target_h": 990,
        "paste_y": 32,
        "offset_x": 0,
        "strip_floor_shadow": True,
        "face": (0.505, 0.148, 0.110, 0.080),
        "shield_box": (0.29, 0.15, 0.72, 0.86),
        "edge_decontam": (24.0, 38.0, 82.0),
        "aura_col": (118, 198, 255),
        "accent_col": (176, 224, 255),
        "gold_col": (242, 218, 166),
        "nebula_tint": (18.0, 40.0, 74.0),
        "constellations": [
            [(0.20, 0.24), (0.33, 0.31), (0.26, 0.49), (0.17, 0.64)],
            [(0.69, 0.20), (0.85, 0.32), (0.89, 0.50), (0.77, 0.66)],
            [(0.34, 0.66), (0.49, 0.74), (0.64, 0.68), (0.73, 0.78)],
        ],
    },
    {
        "id": "glm",
        "src": REF_DIR / "ref_glm.jpg",
        "raw_out": RAW_DIR / "v3_style1_glm.png",
        "seed": 3303,
        "target_h": 990,
        "paste_y": 34,
        "offset_x": 0,
        "face": (0.525, 0.165, 0.105, 0.080),
        "shield_box": (0.32, 0.16, 0.68, 0.86),
        "edge_decontam": (28.0, 44.0, 76.0),
        "aura_col": (132, 194, 248),
        "accent_col": (172, 218, 255),
        "gold_col": (244, 214, 152),
        "nebula_tint": (20.0, 42.0, 68.0),
        "constellations": [
            [(0.22, 0.26), (0.34, 0.38), (0.23, 0.56), (0.18, 0.71)],
            [(0.66, 0.22), (0.78, 0.34), (0.84, 0.54), (0.90, 0.72)],
            [(0.32, 0.68), (0.50, 0.75), (0.68, 0.69), (0.81, 0.79)],
        ],
    },
    {
        "id": "qwen",
        "src": REF_DIR / "ref_qwen.jpg",
        "raw_out": RAW_DIR / "v3_style1_qwen.png",
        "seed": 3404,
        "target_h": 990,
        "paste_y": 34,
        "offset_x": 2,
        "face": (0.520, 0.155, 0.105, 0.080),
        "shield_box": (0.28, 0.15, 0.71, 0.86),
        "edge_decontam": (38.0, 32.0, 88.0),
        "aura_col": (156, 148, 255),
        "accent_col": (198, 188, 255),
        "gold_col": (246, 214, 146),
        "nebula_tint": (30.0, 26.0, 72.0),
        "constellations": [
            [(0.18, 0.22), (0.29, 0.34), (0.19, 0.52), (0.13, 0.70)],
            [(0.68, 0.18), (0.82, 0.29), (0.88, 0.48), (0.82, 0.68)],
            [(0.30, 0.67), (0.49, 0.75), (0.67, 0.68), (0.76, 0.79)],
        ],
    },
]

ALL8_CARDS = [
    {"id": "chatgpt", "roman": "I", "cn": "魔 术 师", "en": "CHATGPT · THE MAGICIAN", "raw": "v2_style1_gpt.png", "ref": "ref_gpt.png", "out": "card_I_chatgpt.png", "sub": "白龙角 · 炽金星芒 · 咏唱"},
    {"id": "gemini", "roman": "VI", "cn": "恋 人", "en": "GEMINI · THE LOVERS", "raw": "v2_style1_gemini.png", "ref": "ref_gemini.png", "out": "card_VI_gemini.png", "sub": "猫耳异色瞳 · 双生连击"},
    {"id": "claude", "roman": "VIII", "cn": "力 量", "en": "CLAUDE · STRENGTH", "raw": "v2_style1_claude.png", "ref": "ref_claude.png", "out": "card_VIII_claude.png", "sub": "橙发硬壳典籍 · 以柔蓄势"},
    {"id": "qwen", "roman": "X", "cn": "命 运 之 轮", "en": "QWEN · WHEEL OF FORTUNE", "raw": "v3_style1_qwen.png", "ref": "ref_qwen.jpg", "out": "card_X_qwen.png", "sub": "蓝紫国风折扇 · 占卜星币"},
    {"id": "glm", "roman": "XI", "cn": "正 义", "en": "GLM · JUSTICE", "raw": "v3_style1_glm.png", "ref": "ref_glm.jpg", "out": "card_XI_glm.png", "sub": "黑长直 Z 典 · 印记裁决"},
    {"id": "grok", "roman": "XV", "cn": "恶 魔", "en": "GROK · THE DEVIL", "raw": "v3_style1_grok.png", "ref": "ref_grok.jpg", "out": "card_XV_grok.png", "sub": "金发蝠翼巨斧 · 魔鬼契约"},
    {"id": "deepseek", "roman": "XVII", "cn": "星 星", "en": "DEEPSEEK · THE STAR", "raw": "v2_style1_deepseek_mini.png", "ref": "ref_deepseek_chibi.png", "out": "card_XVII_deepseek.png", "sub": "缩小版鲸鱼娘 · 回流涌泉"},
    {"id": "kimi", "roman": "XVIII", "cn": "月 亮", "en": "KIMI · THE MOON", "raw": "v3_style1_kimi.png", "ref": "ref_kimi.jpg", "out": "card_XVIII_kimi.png", "sub": "银白长发星月 · 满月潮汐"},
]


def load_font(candidates: list[str], size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    for p in candidates:
        path = Path(p)
        if path.exists():
            f = ImageFont.truetype(str(path), size=size)
            if weight is not None:
                try:
                    f.set_variation_by_axes([weight])
                except Exception:
                    pass
            return f
    return ImageFont.load_default()


FONT_CN_TITLE = load_font(
    [r"C:\Windows\Fonts\NotoSerifSC-VF.ttf", r"C:\Windows\Fonts\STZHONGS.TTF", r"C:\Windows\Fonts\msyhbd.ttc"],
    54,
    weight=700,
)
FONT_SUB_EN = load_font([r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\msyh.ttc"], 17)
FONT_HDR = load_font([r"C:\Windows\Fonts\NotoSansSC-VF.ttf", r"C:\Windows\Fonts\msyhbd.ttc"], 34, weight=700)
FONT_COL = load_font([r"C:\Windows\Fonts\NotoSansSC-VF.ttf", r"C:\Windows\Fonts\msyhbd.ttc"], 22, weight=700)
FONT_SUB_CN = load_font([r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"], 18)


def flood_exterior_mask(passable: np.ndarray) -> np.ndarray:
    """从四边向内泛洪标记可通行外部背景。"""
    h, w = passable.shape
    bg = np.zeros((h, w), dtype=bool)
    bg[0, :] = passable[0, :]
    bg[-1, :] = passable[-1, :]
    bg[:, 0] |= passable[:, 0]
    bg[:, -1] |= passable[:, -1]

    for _ in range(max(h, w)):
        prev = bg.copy()
        bg[1:, :] |= bg[:-1, :] & passable[1:, :]
        bg[:-1, :] |= bg[1:, :] & passable[:-1, :]
        bg[:, 1:] |= bg[:, :-1] & passable[:, 1:]
        bg[:, :-1] |= bg[:, 1:] & passable[:, :-1]
        if np.array_equal(bg, prev):
            break
    return bg


def extract_clean_fg_norm(spec: dict) -> Image.Image:
    """归一化高度至 1600px 后执行屏障闭运算 + 外域泛洪 + 大面积内部封闭镂空抠图。"""
    im0 = Image.open(spec["src"]).convert("RGB")
    norm_h = 1600
    norm_w = int(round(im0.width * norm_h / im0.height))
    im = im0.resize((norm_w, norm_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)

    c_min = arr.min(axis=2)
    c_max = arr.max(axis=2)
    white_cand = (c_min > 234.0) & ((c_max - c_min) < 22.0)
    if spec.get("strip_floor_shadow"):
        yy_raw = np.arange(norm_h, dtype=np.float32)[:, None]
        floor_shadow = (yy_raw >= norm_h * 0.935) & (c_min > 190.0) & ((c_max - c_min) < 20.0)
        white_cand = white_cand | floor_shadow

    # 先对非纯白前景屏障做形态学闭运算，封死发梢或领口 1~2px 细微缺口，防止漏入白发/白裙
    barrier_u8 = (~white_cand).astype(np.uint8) * 255
    barrier_closed = Image.fromarray(barrier_u8, mode="L").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    closed_white = np.asarray(barrier_closed, dtype=np.uint8) < 128

    bg_ext = flood_exterior_mask(closed_white)
    # 同时吸纳紧贴外部白底的 1~2px 柔和抗锯齿亮白边
    bg_expand = Image.fromarray(bg_ext.astype(np.uint8) * 255, mode="L").filter(ImageFilter.MaxFilter(3))
    bg_ext = bg_ext | ((np.asarray(bg_expand) > 127) & white_cand)

    # 精确识别未连通外边的大块封闭纯白背景孔（如巨斧刃内 X 镂空、手提包带间空隙），严密避开脸与躯干核心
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

    hole_cand = (c_min > 243.0) & ((c_max - c_min) < 12.0) & (~bg_ext) & (~protected)
    visited = np.zeros((norm_h, norm_w), dtype=bool)
    holes_mask = np.zeros((norm_h, norm_w), dtype=bool)
    ys_h, xs_h = np.where(hole_cand)
    for y_start, x_start in zip(ys_h.tolist(), xs_h.tolist()):
        if visited[y_start, x_start]:
            continue
        q = deque([(y_start, x_start)])
        visited[y_start, x_start] = True
        comp = [(y_start, x_start)]
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < norm_h and 0 <= nx < norm_w and not visited[ny, nx] and hole_cand[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
                    comp.append((ny, nx))
        if len(comp) >= 180:
            for cy, cx in comp:
                holes_mask[cy, cx] = True

    bg_mask = bg_ext | holes_mask
    fg_bin = (~bg_mask).astype(np.uint8) * 255
    eroded = Image.fromarray(fg_bin, mode="L").filter(ImageFilter.MinFilter(3))
    feathered = eroded.filter(ImageFilter.GaussianBlur(radius=1.05))
    alpha = np.asarray(feathered, dtype=np.float32) / 255.0
    inner_solid = np.asarray(eroded, dtype=np.float32) / 255.0
    alpha = np.clip(np.maximum(alpha, inner_solid * 0.96), 0.0, 1.0)

    decontam = np.array(spec["edge_decontam"], dtype=np.float32)
    edge_blend = np.clip((0.92 - alpha) / 0.92, 0.0, 1.0) ** 1.25
    rgb = arr * (1.0 - edge_blend[..., None] * 0.85) + decontam * (edge_blend[..., None] * 0.85)

    ys, xs = np.where(alpha > 0.04)
    y0, y1 = max(0, int(ys.min()) - 6), min(norm_h, int(ys.max()) + 6)
    x0, x1 = max(0, int(xs.min()) - 6), min(norm_w, int(xs.max()) + 6)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
    cropped = Image.fromarray(rgba, mode="RGBA").crop((x0, y0, x1, y1))

    # 换算面心到裁剪后包围盒的相对坐标，后续放大构图可直接对齐
    cw, ch = max(1, x1 - x0), max(1, y1 - y0)
    spec["_crop_face"] = (
        (fcx * norm_w - x0) / cw,
        (fcy * norm_h - y0) / ch,
        (frx * norm_w) / cw,
        (fry * norm_h) / ch,
    )
    return cropped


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


def paint_backdrop(spec: dict) -> Image.Image:
    rng = np.random.default_rng(spec["seed"])
    w, h = RAW_W, RAW_H
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    base = np.zeros((h, w, 4), dtype=np.float32)
    base[..., 0] = 11.0
    base[..., 1] = 13.0
    base[..., 2] = 20.0
    base[..., 3] = 255.0

    nt = spec["nebula_tint"]
    dist2 = ((xx - w * 0.50) / 290.0) ** 2 + ((yy - h * 0.42) / 380.0) ** 2
    aura = np.exp(-dist2 * 1.15)
    base[..., 0] += aura * nt[0]
    base[..., 1] += aura * nt[1]
    base[..., 2] += aura * nt[2]

    neb1 = np.exp(-(((xx - w * 0.24) / 240.0) ** 2 + ((yy - h * 0.28) / 210.0) ** 2))
    neb2 = np.exp(-(((xx - w * 0.78) / 260.0) ** 2 + ((yy - h * 0.46) / 230.0) ** 2))
    fade_bot = np.clip((h * 0.90 - yy) / (h * 0.16), 0.0, 1.0)
    neb = (neb1 * 0.65 + neb2 * 0.75) * fade_bot
    base[..., 0] += neb * (nt[0] * 0.72)
    base[..., 1] += neb * (nt[1] * 0.72)
    base[..., 2] += neb * (nt[2] * 0.72)

    bg_img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGBA")
    star_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(star_layer)

    ar, ag, ab = spec["accent_col"]
    gr, gg, gb = spec["gold_col"]
    for _ in range(220):
        sx = float(rng.uniform(18, w - 18))
        sy = float(rng.uniform(22, h * 0.87))
        al = int(rng.integers(95, 220))
        tint = (min(255, ar + 30), min(255, ag + 30), min(255, ab + 30), al) if rng.random() < 0.65 else (gr, gg, gb, al)
        if rng.random() < 0.14:
            draw_four_point_star(d, sx, sy, float(rng.uniform(4.0, 9.0)), tint)
        else:
            rad = float(rng.uniform(0.6, 1.9))
            d.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=tint)

    # 背景精细星象几何细圈（贴合方向 1 塔罗星轨感）
    orb_cx, orb_cy = w * 0.50, h * 0.34
    d.ellipse([orb_cx - 260, orb_cy - 260, orb_cx + 260, orb_cy + 260], outline=(gr, gg, gb, 48), width=1)
    d.ellipse([orb_cx - 210, orb_cy - 210, orb_cx + 210, orb_cy + 210], outline=(ar, ag, ab, 42), width=1)
    return Image.alpha_composite(bg_img, star_layer)


def stylize_astral_adult(fg_scaled: Image.Image, paste_x: int, paste_y: int, spec: dict) -> Image.Image:
    w, h = RAW_W, RAW_H
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(fg_scaled, (paste_x, paste_y))

    arr = np.asarray(layer, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3] / 255.0

    # 1. 线稿梯度高光与角色主题色外发光
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(alpha, axis=1, prepend=alpha[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :])) + np.abs(np.diff(alpha, axis=0, prepend=alpha[:1, :]))
    edge = np.clip((gx + gy) * 3.3, 0.0, 1.0) * (alpha > 0.08)

    aura_mask = Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(14))
    aura_a = np.asarray(aura_mask, dtype=np.float32) / 255.0
    aura_layer = np.zeros((h, w, 4), dtype=np.float32)
    aura_layer[..., 0], aura_layer[..., 1], aura_layer[..., 2] = spec["aura_col"]
    aura_layer[..., 3] = np.clip((aura_a - alpha * 0.55) * 145.0, 0.0, 145.0)

    # 2. 面部清晰保护（眼睛与五官保持 97%+ 实感与原色，非脸部高亮纯白布料柔和压暗融成半透星玻）
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fh, fw = fg_scaled.height, fg_scaled.width
    cfx, cfy, cfrx, cfry = spec["_crop_face"]
    face_cx = paste_x + fw * cfx
    face_cy = paste_y + fh * cfy
    fdist = np.sqrt(((xx - face_cx) / (fw * cfrx * 1.35)) ** 2 + ((yy - face_cy) / (fh * cfry * 1.45)) ** 2)
    face_protect = np.clip(1.0 - (fdist - 0.52) * 1.35, 0.0, 1.0)

    cmax = rgb.max(axis=2)
    cmin = rgb.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-3)
    # 针对大面积高亮低饱和纯白服饰/发尾：微降亮度至透光银夜星纱，避免贴图感，保留彩发与标志色彩
    bright_neutral = np.clip((lum - 0.58) / 0.40, 0.0, 1.0) * np.clip(1.0 - sat * 3.2, 0.0, 1.0) * (1.0 - face_protect)
    cosmic_veil = np.array([118.0, 134.0, 168.0], dtype=np.float32)
    graded_rgb = rgb * (1.0 - bright_neutral[..., None] * 0.42) + cosmic_veil * (bright_neutral[..., None] * 0.42)

    accent = np.array(spec["accent_col"], dtype=np.float32)
    gold = np.array(spec["gold_col"], dtype=np.float32)
    blend_cool = (1.0 - face_protect) * 0.14
    graded_rgb = graded_rgb * (1.0 - blend_cool[..., None]) + accent * blend_cool[..., None]

    # 沿轮廓线叠加星银与主题金发光描边
    yy_mix = np.clip(yy / h, 0.0, 1.0)[..., None]
    edge_col = accent * (1.0 - yy_mix * 0.42) + gold * (yy_mix * 0.42)
    graded_rgb = np.clip(graded_rgb + edge_col * (edge[..., None] * 0.72 * (1.0 - face_protect[..., None] * 0.65)), 0, 255)

    # 3. 膝下星尘消散 + 底端留黑护栏
    rng = np.random.default_rng(spec["seed"] + 99)
    noise_lo = np.asarray(
        Image.fromarray((rng.random((h // 10, w // 10)) * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    noise_hi = rng.random((h, w)).astype(np.float32)
    dissolve_y0 = paste_y + fh * 0.72
    dissolve_y1 = paste_y + fh * 0.99
    y_prog = np.clip((yy - dissolve_y0) / max(1.0, (dissolve_y1 - dissolve_y0)), 0.0, 1.0)

    # 非脸部区域透光 0.76~0.88，高光线条拉回 0.95，足踝下化作星尘
    cloth_alpha = 0.80 - bright_neutral * 0.14
    body_alpha = np.clip(cloth_alpha + 0.18 * face_protect + 0.14 * edge, 0.0, 1.0)
    dissolve_mask = np.clip(1.0 - (y_prog ** 1.15) * 1.16 + (noise_lo - 0.5) * 0.42 * y_prog + (noise_hi - 0.5) * 0.24 * y_prog, 0.0, 1.0)
    final_alpha = np.clip(alpha * body_alpha * dissolve_mask, 0.0, 1.0)
    bot_guard = np.clip((1036.0 - yy) / 56.0, 0.0, 1.0)
    final_alpha *= bot_guard

    body_img = Image.fromarray(np.dstack([np.clip(graded_rgb, 0, 255), np.clip(final_alpha * 255.0, 0, 255)]).astype(np.uint8), mode="RGBA")
    combined = Image.alpha_composite(Image.fromarray(aura_layer.astype(np.uint8), mode="RGBA"), body_img)

    # 4. 星座连线 + 消散发光星尘微粒
    constellation = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(constellation)
    ar, ag, ab = spec["accent_col"]
    gr, gg, gb = spec["gold_col"]

    for chain in spec["constellations"]:
        pts = [(px * w, py * h) for px, py in chain]
        for i in range(len(pts) - 1):
            dc.line([pts[i], pts[i + 1]], fill=(ar, ag, ab, 158), width=2)
        for pt in pts:
            draw_four_point_star(dc, pt[0], pt[1], 7.0, (gr, gg, gb, 232))
            dc.ellipse([pt[0] - 2.1, pt[1] - 2.1, pt[0] + 2.1, pt[1] + 2.1], fill=(255, 255, 255, 255))

    ys_emit, xs_emit = np.where((alpha > 0.15) & (y_prog > 0.08) & (yy < 1020))
    if len(ys_emit) > 0:
        sample_idx = rng.choice(len(ys_emit), size=min(280, len(ys_emit)), replace=False)
        for idx in sample_idx:
            px = float(xs_emit[idx]) + float(rng.uniform(-12, 12))
            py = float(ys_emit[idx]) + float(rng.uniform(-8, 28))
            if py > 1030:
                continue
            r = float(rng.uniform(0.9, 3.2))
            col = (gr, gg, gb, int(rng.integers(145, 245))) if rng.random() < 0.55 else (ar, ag, ab, int(rng.integers(145, 245)))
            if rng.random() < 0.18:
                draw_four_point_star(dc, px, py, r * 2.5, col)
            else:
                dc.ellipse([px - r, py - r, px + r, py + r], fill=col)

    return Image.alpha_composite(combined, constellation)


def compose_v3_card(spec: dict) -> Image.Image:
    """排印 800x1200 v3 正式主卡：放大中文大阿卡纳牌名、缩小罗马数字位置标识。"""
    base_bg = (11, 13, 20, 255)
    gold = (200, 164, 93, 255)
    gold_title = (218, 184, 114, 255)
    gold_soft = (200, 164, 93, 145)

    canvas = Image.new("RGBA", (CARD_W, CARD_H), base_bg)
    raw_im = Image.open(RAW_DIR / spec["raw"]).convert("RGBA")
    new_h = int(round(raw_im.height * CARD_W / raw_im.width))
    art = raw_im.resize((CARD_W, new_h), Image.Resampling.LANCZOS)
    canvas.alpha_composite(art, (0, 0))

    fade_overlay = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade_overlay)
    y_start, y_end = 955, min(art.height, 1072)
    for y in range(y_start, CARD_H):
        alpha = int(255 * ((y - y_start) / max(1, (y_end - y_start))) ** 1.35) if y <= y_end else 255
        fd.line([(0, y), (CARD_W, y)], fill=(11, 13, 20, alpha))
    canvas = Image.alpha_composite(canvas, fade_overlay)

    draw = ImageDraw.Draw(canvas)
    draw.rectangle([4, 4, CARD_W - 5, CARD_H - 5], outline=gold, width=2)

    div_y = 1044
    draw.line([(48, div_y), (CARD_W // 2 - 22, div_y)], fill=gold_soft, width=2)
    draw.line([(CARD_W // 2 + 22, div_y), (CARD_W - 48, div_y)], fill=gold_soft, width=2)
    draw.polygon([(CARD_W // 2, div_y - 7), (CARD_W // 2 + 7, div_y), (CARD_W // 2, div_y + 7), (CARD_W // 2 - 7, div_y)], fill=gold)

    top_sub = f"{spec['roman']}  ·  {spec['en']}"
    draw.text((CARD_W // 2, 1074), top_sub, font=FONT_SUB_EN, fill=(196, 198, 210, 232), anchor="mm")
    draw.text((CARD_W // 2, 1134), spec["cn"], font=FONT_CN_TITLE, fill=gold_title, anchor="mm")
    return canvas.convert("RGB")


def compose_ref_tile(ref_file: str, title: str, sub: str) -> Image.Image:
    panel = Image.new("RGBA", (CARD_W, CARD_H), (18, 21, 32, 255))
    im = Image.open(REF_DIR / ref_file).convert("RGBA")
    max_w, max_h = 760, 1045
    scale = min(max_w / im.width, max_h / im.height)
    nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
    panel.alpha_composite(im.resize((nw, nh), Image.Resampling.LANCZOS), ((CARD_W - nw) // 2, 18 + (max_h - nh) // 2))
    d = ImageDraw.Draw(panel)
    d.rectangle([2, 2, CARD_W - 3, CARD_H - 3], outline=(62, 72, 98, 255), width=2)
    d.line([(36, 1085), (CARD_W - 36, 1085)], fill=(80, 92, 122, 220), width=2)
    d.text((CARD_W // 2, 1122), title, font=FONT_COL, fill=(232, 236, 246, 255), anchor="mm")
    d.text((CARD_W // 2, 1162), sub, font=FONT_SUB_CN, fill=(166, 176, 196, 245), anchor="mm")
    return panel.convert("RGB")


def build_overview(cards_map: dict[str, Image.Image]) -> Path:
    """生成 4×4 对照总览（上下两半各 4 列：奇数行标准原设、偶数行 v3 正式星魂主卡）。"""
    pad_x, pad_y = 48, 48
    gap_x, row_gap = 36, 44
    hdr_h = 128
    label_h = 46

    total_w = pad_x * 2 + CARD_W * 4 + gap_x * 3
    total_h = hdr_h + (label_h + CARD_H) * 4 + row_gap * 3 + pad_y
    board = Image.new("RGB", (total_w, total_h), (10, 11, 16))
    d = ImageDraw.Draw(board)

    d.text(
        (total_w // 2, 46),
        "拟人 AI × 塔罗尖塔 v3 · 全八位主角 @ZipZipPipe 原设与方向 1 星魂定稿总览",
        font=FONT_HDR,
        fill=(244, 240, 232),
        anchor="mm",
    )
    d.text(
        (total_w // 2, 94),
        "严格遵循 0～XXI 站点编号（Claude 改版 VIII 力量、DeepSeek 用缩小版），中文大阿卡纳牌名放大、罗马数字缩小",
        font=FONT_SUB_CN,
        fill=(172, 180, 196),
        anchor="mm",
    )

    groups = [
        ("第一组 原设对照（I ChatGPT / VI Gemini / VIII Claude / X 千问）", (166, 184, 214), ALL8_CARDS[:4], True),
        ("第一组 方向 1 星魂定稿（v3 中文大标题 + 小罗马数字）", (212, 180, 110), ALL8_CARDS[:4], False),
        ("第二组 原设对照（XI 智谱 GLM / XV Grok / XVII 小 DeepSeek / XVIII Kimi）", (166, 184, 214), ALL8_CARDS[4:], True),
        ("第二组 方向 1 星魂定稿（v3 中文大标题 + 小罗马数字）", (212, 180, 110), ALL8_CARDS[4:], False),
    ]

    cur_y = hdr_h
    for title, col, items, is_ref in groups:
        d.text((pad_x, cur_y + 20), title, font=FONT_COL, fill=col, anchor="lm")
        img_y = cur_y + label_h
        for i, sp in enumerate(items):
            x = pad_x + i * (CARD_W + gap_x)
            tile = compose_ref_tile(sp["ref"], f"原设 · {sp['en']}", sp["sub"]) if is_ref else cards_map[sp["out"]]
            board.paste(tile, (x, img_y))
        cur_y = img_y + CARD_H + row_gap

    out = V3_DIR / "2026-11-20_全八位主角标准原设与星魂定稿总览_v3.png"
    scaled = board.resize((int(round(board.width * 0.68)), int(round(board.height * 0.68))), Image.Resampling.LANCZOS)
    scaled.save(out, optimize=True)
    return out


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    V3_DIR.mkdir(parents=True, exist_ok=True)

    for sp in NEW_CHARS:
        fg = extract_clean_fg_norm(sp)
        th = sp["target_h"]
        tw = int(round(fg.width * th / fg.height))
        if tw > RAW_W - 44:
            scale = (RAW_W - 44) / tw
            tw = int(round(tw * scale))
            th = int(round(th * scale))
        fg_scaled = fg.resize((tw, th), Image.Resampling.LANCZOS)
        paste_x = (RAW_W - tw) // 2 + sp["offset_x"]
        paste_y = sp["paste_y"]

        bg = paint_backdrop(sp)
        astral = stylize_astral_adult(fg_scaled, paste_x, paste_y, sp)
        final_raw = Image.alpha_composite(bg, astral).convert("RGB")
        final_raw.save(sp["raw_out"], optimize=True)
        print(f"[RAW] {sp['id']} -> {sp['raw_out'].name} | size={final_raw.size} | crop_face={sp['_crop_face']}")

    cards_map = {}
    for sp in ALL8_CARDS:
        card_im = compose_v3_card(sp)
        out_p = V3_DIR / sp["out"]
        card_im.save(out_p, optimize=True)
        cards_map[sp["out"]] = card_im
        print(f"[CARD] {out_p.name} -> {card_im.size}")

    ov = build_overview(cards_map)
    with Image.open(ov) as oim:
        print(f"[OVERVIEW] {ov.name} | size={oim.size} | bytes={ov.stat().st_size}")


if __name__ == "__main__":
    main()
