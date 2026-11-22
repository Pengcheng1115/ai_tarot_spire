#!/usr/bin/env python3
"""
v5 Step 2 — Non-Destructive 4:3 Post-Processor & 20-Card Batch-1 Overview Composer.
Runs in SYSTEM python (uses PIL + numpy).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
V5_RAW = V5_DIR / "raw"
V5_ASSETS = V5_DIR / "assets"
V5_WEBP = ROOT / "prototype" / "public" / "assets" / "cards_v5_test"
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
CHAR_REF = ROOT / "美术母版" / "标准人设参考" / "upload_lite"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\9326c94e-2073-4601-9fd6-df5e9d67ca53")

MASTER_W, MASTER_H = 800, 600   # 4:3
WEBP_W, WEBP_H = 480, 360       # 4:3

OVERVIEW_NAME = "2026-11-21_v5_batch1_第一批20张总览图.png"

ITEMS: list[tuple[str, str, str, str]] = [
    # (card_id, label, group_type, outline_key)
    ("cup_01", "圣杯王牌 · cup_01 [木刻A]", "woodcut", "public"),
    ("cup_05", "圣杯五 · cup_05 [木刻A]", "woodcut", "public"),
    ("cup_03", "圣杯三 · cup_03 [木刻A]", "woodcut", "public"),
    ("cup_queen", "圣杯王后 · cup_queen [木刻A]", "woodcut", "public"),
    ("wand_01", "权杖王牌 · wand_01 [木刻A]", "woodcut", "public"),
    ("wand_03", "权杖三 · wand_03 [木刻A]", "woodcut", "public"),
    ("wand_06", "权杖六 · wand_06 [木刻A]", "woodcut", "public"),
    ("wand_queen", "权杖王后 · wand_queen [木刻A]", "woodcut", "public"),
    ("coin_01", "星币王牌 · coin_01 [木刻A]", "woodcut", "public"),
    ("coin_08", "星币八 · coin_08 [木刻A]", "woodcut", "public"),
    ("coin_03", "星币三 · coin_03 [木刻A]", "woodcut", "public"),
    ("coin_king", "星币国王 · coin_king [木刻A]", "woodcut", "public"),
    ("claude_c01", "Claude普卡 · claude_c01 [器物A]", "woodcut", "char_common"),
    ("gemini_c01", "Gemini普卡 · gemini_c01 [器物A]", "woodcut", "char_common"),
    ("qwen_c01", "Qwen普卡 · qwen_c01 [器物A]", "woodcut", "char_common"),
    ("chatgpt_c08", "ChatGPT大招 · chatgpt_c08 [光影B]", "anime", "special"),
    ("claude_c08", "Claude大招 · claude_c08 [光影B]", "anime", "special"),
    ("gemini_c08", "Gemini大招 · gemini_c08 [光影B]", "anime", "special"),
    ("legend_chariot", "传奇·战车正位 · legend_chariot [B]", "anime", "legend"),
    ("legend_death", "传奇·死神正位 · legend_death [B]", "anime", "legend"),
]

BORDER_COLORS = {
    "public": ((240, 212, 143), (186, 152, 86)),
    "char_common": ((166, 200, 224), (110, 142, 166)),
    "special": ((124, 216, 245), (90, 188, 228)),
    "legend": ((244, 194, 114), (218, 164, 72)),
}

COMPARE_PAIRS: list[tuple[str, Path, str]] = [
    ("GPT参考 vs 万象真言", CHAR_REF / "ref_gpt.jpg", "chatgpt_c08"),
    ("Claude参考 vs 千页壁垒", CHAR_REF / "ref_claude.jpg", "claude_c08"),
    ("Gemini参考 vs 终曲双星落", CHAR_REF / "ref_gemini.jpg", "gemini_c08"),
    ("RWS 07 vs 战车传奇", RWS_RAW / "07_Chariot.png", "legend_chariot"),
    ("RWS 13 vs 死神传奇", RWS_RAW / "13_Death.png", "legend_death"),
]


def load_cjk_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def subtle_woodcut_obsidian_pull(im: Image.Image) -> Image.Image:
    """
    Very light non-destructive shadow floor pull for A-tier woodcut cards:
    nudges only deep shadows (luma <= 24) gently toward #090a10 (9,10,16),
    keeping all midtones, highlights, linework, and 4:3 framing untouched.
    ZERO bottom fade or black bar!
    """
    arr = np.asarray(im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    weight = np.clip((24.0 - luma) / 24.0, 0.0, 1.0) * 0.45
    target = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    out = arr * (1.0 - weight[:, :, None]) + target[None, None, :] * weight[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def fit_tile(path: Path, tw: int, th: int, bg: tuple[int, int, int] = (14, 16, 24)) -> Image.Image:
    im = Image.open(path).convert("RGB")
    contained = ImageOps.contain(im, (tw, th), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (tw, th), bg)
    canvas.paste(contained, ((tw - contained.width) // 2, (th - contained.height) // 2))
    return canvas


def process_all_20() -> None:
    V5_ASSETS.mkdir(parents=True, exist_ok=True)
    V5_WEBP.mkdir(parents=True, exist_ok=True)

    for cid, _label, gtype, _key in ITEMS:
        raw_p = V5_RAW / f"v5_raw_{cid}.png"
        if not raw_p.is_file():
            raise FileNotFoundError(f"Missing generated raw file: {raw_p}")
        src = Image.open(raw_p).convert("RGB")
        # Native 4:3 minimal-trim cover fit to exact 800x600 (preserves top/side integrity)
        master = ImageOps.fit(src, (MASTER_W, MASTER_H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.48))
        if gtype == "woodcut":
            master = subtle_woodcut_obsidian_pull(master)

        out_png = V5_ASSETS / f"v5_{cid}.png"
        out_webp = V5_WEBP / f"v5_{cid}.webp"
        master.save(out_png, format="PNG")
        master.resize((WEBP_W, WEBP_H), Image.Resampling.LANCZOS).save(
            out_webp, format="WEBP", quality=92, method=6
        )
        print(f"[OK] {cid} ({src.size[0]}x{src.size[1]} -> {MASTER_W}x{MASTER_H} & {WEBP_W}x{WEBP_H}, {gtype})", flush=True)


def compose_overview() -> Path:
    tw, th = 312, 234  # exact 4:3
    cols, rows = 5, 4
    col_gap, row_gap = 18, 24
    pad_x, top_y = 28, 86
    block_h = 26 + th

    grid_w = cols * tw + (cols - 1) * col_gap
    grid_h = rows * block_h + (rows - 1) * row_gap

    # Comparison strip at bottom: 5 pairs across the same width
    pair_gap = 14
    pair_w = (grid_w - 4 * pair_gap) // 5  # ~312
    sub_w = (pair_w - 6) // 2
    sub_h = 166
    comp_top = top_y + grid_h + 44
    ch = comp_top + 36 + sub_h + 30
    cw = pad_x * 2 + grid_w

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_cjk_font(22)
    f_s = load_cjk_font(14)
    f_c = load_cjk_font(13)

    draw.text((pad_x, 16), "v5 第一批 20 张原生 4:3 横幅总览图（无底部黑渐隐、全完整主体构图）", fill=(240, 212, 143), font=f_t)
    draw.text(
        (pad_x, 48),
        "金框: 12 张公牌木刻A档 (0-3落地器物/对标剑3&6) | 蓝灰框: 3 张角色普卡木刻A档 (纯器物无人) | 冰蓝框: 3 张角色大招光影B档 | 琥珀金框: 2 张传奇正位动漫B档",
        fill=(178, 174, 160),
        font=f_s,
    )

    for idx, (cid, label, _gtype, okey) in enumerate(ITEMS):
        fp = V5_ASSETS / f"v5_{cid}.png"
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (tw + col_gap)
        y = top_y + row * (block_h + row_gap)
        txt_col, box_col = BORDER_COLORS[okey]
        draw.text((x + 2, y), label, fill=txt_col, font=f_c)
        tile = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(tile, (x, y + 22))
        draw.rectangle([x, y + 22, x + tw - 1, y + 22 + th - 1], outline=box_col, width=2)

    draw.line([(pad_x, comp_top - 16), (cw - pad_x, comp_top - 16)], fill=(54, 58, 76), width=1)
    draw.text(
        (pad_x, comp_top - 4),
        "【人设还原 & 韦特→动漫重绘 并排核验条】（左：原始参考图 ｜ 右：本批新生成 4:3 成品）",
        fill=(136, 216, 244),
        font=f_s,
    )

    for idx, (title, ref_path, cid) in enumerate(COMPARE_PAIRS):
        px = pad_x + idx * (pair_w + pair_gap)
        py = comp_top + 24
        draw.text((px + 2, py), title, fill=(224, 218, 206), font=f_c)
        left_tile = fit_tile(ref_path, sub_w, sub_h)
        right_tile = fit_tile(V5_ASSETS / f"v5_{cid}.png", sub_w, sub_h)
        canvas.paste(left_tile, (px, py + 22))
        canvas.paste(right_tile, (px + sub_w + 6, py + 22))
        draw.rectangle([px, py + 22, px + sub_w - 1, py + 22 + sub_h - 1], outline=(98, 106, 130), width=1)
        draw.rectangle([px + sub_w + 6, py + 22, px + sub_w * 2 + 5, py + 22 + sub_h - 1], outline=(124, 216, 245), width=2)

    out_v5 = V5_DIR / OVERVIEW_NAME
    canvas.save(out_v5, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_v5, ARTIFACT_DIR / OVERVIEW_NAME)
    print(f"[OK] Overview saved: {out_v5} ({canvas.size[0]}x{canvas.size[1]})", flush=True)
    return out_v5


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    process_all_20()
    compose_overview()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
