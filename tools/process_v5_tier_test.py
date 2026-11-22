#!/usr/bin/env python3
"""
v5 Tiered Art Pilot Post-Processor & Comparison Sheet Composer.
- Public RWS-guided woodcuts (sword_03, sword_06, sword_09) -> v5_<id>.png (600x856) + v5_<id>.webp (450x642)
- Special Rare Anime card (deepseek_c08) -> vibrant upper 73% preserved, bottom 73%-90% fade to #08090e -> v5_deepseek_c08.png/.webp
- Composes Deliverable 1 comparison image into both V5_DIR and Artifact Dir.
Does NOT overwrite or delete any existing files in v3, v4, or prototype/public/assets/cards/.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
sys.path.insert(0, str(ROOT / "tools"))
import import_flow_batch as ifb  # noqa: E402

V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
V5_RAW = V5_DIR / "raw"
V5_ASSETS = V5_DIR / "assets"
V5_CAPTURES = V5_DIR / "captures"
V5_WEBP = ROOT / "prototype" / "public" / "assets" / "cards_v5_test"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")

RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
V4_RAW = ROOT / "美术母版" / "卡牌风格方案_v4" / "raw"
V3_ASSETS = ROOT / "美术母版" / "卡牌风格方案_v3" / "assets"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite"

COMPARISON_NAME = "2026-11-21_v5_宝剑三六九_韦特原画vs旧A版vs新版对比图.png"


def load_cjk_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
    ]
    for fp in candidates:
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def fit_tile(path: Path, tw: int, th: int, bg: tuple[int, int, int] = (14, 15, 22)) -> Image.Image:
    im = Image.open(path).convert("RGB")
    contained = ImageOps.contain(im, (tw, th), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (tw, th), bg)
    x0 = (tw - contained.width) // 2
    y0 = (th - contained.height) // 2
    canvas.paste(contained, (x0, y0))
    return canvas


def process_cards() -> dict[str, Path]:
    V5_ASSETS.mkdir(parents=True, exist_ok=True)
    V5_WEBP.mkdir(parents=True, exist_ok=True)
    V5_CAPTURES.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, Path] = {}

    for cid in ("sword_03", "sword_06", "sword_09"):
        raw_p = V5_RAW / f"v5_raw_{cid}.png"
        if not raw_p.is_file():
            raise FileNotFoundError(f"Missing raw image: {raw_p}")
        master = ifb.process_raw_image(raw_p, suit="sword")
        out_png = V5_ASSETS / f"v5_{cid}.png"
        out_webp = V5_WEBP / f"v5_{cid}.webp"
        master.save(out_png, format="PNG")
        master.convert("RGB").resize((ifb.WW, ifb.WH), Image.Resampling.LANCZOS).save(
            out_webp, format="WEBP", quality=92, method=6
        )
        outputs[cid] = out_png
        print(f"[OK] Public {cid}: {out_png.name} ({master.size}) & {out_webp.name} ({ifb.WW}x{ifb.WH})")

    ds_raw = V5_RAW / "v5_raw_deepseek_c08.png"
    if not ds_raw.is_file():
        raise FileNotFoundError(f"Missing raw image: {ds_raw}")
    ds_src = Image.open(ds_raw).convert("RGBA")
    # Preserve full symmetrical Art Nouveau gold filigree corners by scaling proportionally to CW width (600x804)
    # and extending the lower bottom edge seamlessly into #08090e below the 0.73..0.90 bottom obsidian fade.
    fit_h = int(round(ds_src.height * (ifb.CW / ds_src.width)))
    ds_scaled = ds_src.resize((ifb.CW, fit_h), Image.Resampling.LANCZOS)
    ds_master = Image.new("RGBA", (ifb.CW, ifb.CH), (*ifb.OBS, 255))
    ds_master.paste(ds_scaled, (0, 0))
    fade_end_ratio = min(0.92, (fit_h - 6) / ifb.CH)
    ds_master = ifb.bottom_obsidian_fade(ds_master, fade_start=0.73, fade_end=fade_end_ratio)
    ds_png = V5_ASSETS / "v5_deepseek_c08.png"
    ds_webp = V5_WEBP / "v5_deepseek_c08.webp"
    ds_master.save(ds_png, format="PNG")
    ds_master.convert("RGB").resize((ifb.WW, ifb.WH), Image.Resampling.LANCZOS).save(
        ds_webp, format="WEBP", quality=92, method=6
    )
    outputs["deepseek_c08"] = ds_png
    print(f"[OK] Special deepseek_c08: {ds_png.name} ({ds_master.size}) & {ds_webp.name} ({ifb.WW}x{ifb.WH})")
    return outputs


def compose_comparison(outputs: dict[str, Path]) -> Path:
    tw, th = 310, 442
    col_gap = 22
    row_gap = 38
    label_h = 34
    row_head_h = 34
    pad_x = 34
    top_pad = 78
    bottom_pad = 28

    rows = [
        {
            "title": "1. 宝剑三 · sword_03（公共牌 · 暴雨寒云中两剑穿心）",
            "cols": [
                ("韦特 1909 原画 (Swords03)", RWS_RAW / "Swords03.png"),
                ("旧 A 版 (v4 单剑漩涡)", V4_RAW / "raw_sword_03.png"),
                ("v5 新版 (韦特构图 + A版木刻)", outputs["sword_03"]),
            ],
        },
        {
            "title": "2. 宝剑六 · sword_06（公共牌 · 渡船载披斗篷旅人离岸）",
            "cols": [
                ("韦特 1909 原画 (Swords06)", RWS_RAW / "Swords06.png"),
                ("旧 A 版 (v4 船头插剑)", V4_RAW / "raw_sword_06.png"),
                ("v5 新版 (韦特构图 + A版木刻)", outputs["sword_06"]),
            ],
        },
        {
            "title": "3. 宝剑九 · sword_09（公共牌 · 深夜床畔捂脸惊醒）",
            "cols": [
                ("韦特 1909 原画 (Swords09)", RWS_RAW / "Swords09.png"),
                ("旧 A 版 (v4 枕上单剑)", V4_RAW / "raw_sword_09.png"),
                ("v5 新版 (韦特构图 + A版木刻)", outputs["sword_09"]),
            ],
        },
        {
            "title": "4. 希望满溢 · deepseek_c08（特殊稀有大招 · 满版亮色二次元）",
            "cols": [
                ("标准人设参考 (ref_deepseek_mini)", REF_LITE / "ref_deepseek_mini.jpg"),
                ("旧版木刻方案 (v3a_ds_hope)", V3_ASSETS / "v3a_ds_hope.png"),
                ("v5 新版 (亮色二次元 + 长相还原)", outputs["deepseek_c08"]),
            ],
        },
    ]

    for r in rows:
        for _, p in r["cols"]:
            if not p.is_file():
                raise FileNotFoundError(f"Missing comparison panel input: {p}")

    cw = pad_x * 2 + 3 * tw + 2 * col_gap
    row_block_h = row_head_h + label_h + th
    ch = top_pad + len(rows) * row_block_h + (len(rows) - 1) * row_gap + bottom_pad

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_title = load_cjk_font(24)
    f_sub = load_cjk_font(15)
    f_row = load_cjk_font(18)
    f_col = load_cjk_font(14)

    draw.text((pad_x, 18), "v5 分层美术测试对比图：韦特原画 / 旧 A 版 / v5 新版（及特殊大招亮色二次元）", fill=(240, 212, 143), font=f_title)
    draw.text((pad_x, 48), "公共牌保持 style_anchor_woodcut_master 哑光木刻并采用韦特 1909 构图（不按数字画剑）；特殊大招切换满版亮色二次元且忠于标准人设", fill=(176, 168, 152), font=f_sub)

    y = top_pad
    for r in rows:
        draw.text((pad_x, y), r["title"], fill=(238, 231, 216), font=f_row)
        y_labels = y + row_head_h
        y_img = y_labels + label_h
        for c_idx, (label, img_p) in enumerate(r["cols"]):
            x = pad_x + c_idx * (tw + col_gap)
            draw.text((x + 4, y_labels + 4), label, fill=(214, 178, 103) if c_idx == 2 else (172, 168, 158), font=f_col)
            tile = fit_tile(img_p, tw, th)
            canvas.paste(tile, (x, y_img))
            border_col = (240, 212, 143) if c_idx == 2 else (92, 82, 64)
            draw.rectangle([x, y_img, x + tw - 1, y_img + th - 1], outline=border_col, width=2 if c_idx == 2 else 1)
        y += row_block_h + row_gap

    out_v5 = V5_DIR / COMPARISON_NAME
    canvas.save(out_v5, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    out_art = ARTIFACT_DIR / COMPARISON_NAME
    shutil.copy2(out_v5, out_art)
    print(f"[OK] Comparison saved: {out_v5} ({canvas.size}) & {out_art}")
    return out_v5


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    outputs = process_cards()
    compose_comparison(outputs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
