#!/usr/bin/env python3
"""
v5.2 Round-2 Post-Processor & Sword-9 4-Way Comparison Composer.
Outputs:
  - assets/v5_sword_09_v2.png (600x856) + cards_v5_test/v5_sword_09_v2.webp (450x642)
  - assets/v5_deepseek_c08_bust.png (600x856) + cards_v5_test/v5_deepseek_c08_bust.webp (450x642)
  - 2026-11-21_v5r2_宝剑九_韦特原画vs旧A版vs五剑v5vs两剑新版.png (Deliverable A)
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
V5_WEBP = ROOT / "prototype" / "public" / "assets" / "cards_v5_test"
ARTIFACT_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")

RWS_SW09 = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw" / "Swords09.png"
V4_SW09 = ROOT / "美术母版" / "卡牌风格方案_v4" / "raw" / "raw_sword_09.png"
V5_SW09_OLD = V5_ASSETS / "v5_sword_09.png"

COMP_NAME = "2026-11-21_v5r2_宝剑九_韦特原画vs旧A版vs五剑v5vs两剑新版.png"


def load_cjk_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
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
    canvas.paste(contained, ((tw - contained.width) // 2, (th - contained.height) // 2))
    return canvas


def process_assets() -> tuple[Path, Path]:
    V5_ASSETS.mkdir(parents=True, exist_ok=True)
    V5_WEBP.mkdir(parents=True, exist_ok=True)

    sw9_raw = V5_RAW / "v5_raw_sword_09_v2.png"
    if not sw9_raw.is_file():
        raise FileNotFoundError(f"Missing raw: {sw9_raw}")
    sw9_m = ifb.process_raw_image(sw9_raw, suit="sword")
    sw9_png = V5_ASSETS / "v5_sword_09_v2.png"
    sw9_webp = V5_WEBP / "v5_sword_09_v2.webp"
    sw9_m.save(sw9_png, format="PNG")
    sw9_m.convert("RGB").resize((ifb.WW, ifb.WH), Image.Resampling.LANCZOS).save(sw9_webp, format="WEBP", quality=92, method=6)
    print(f"[OK] Public sword_09_v2: {sw9_png.name} & {sw9_webp.name}")

    ds_raw = V5_RAW / "v5_raw_deepseek_c08_bust.png"
    if not ds_raw.is_file():
        raise FileNotFoundError(f"Missing raw: {ds_raw}")
    ds_src = Image.open(ds_raw).convert("RGBA")
    fit_h = int(round(ds_src.height * (ifb.CW / ds_src.width)))
    ds_scaled = ds_src.resize((ifb.CW, fit_h), Image.Resampling.LANCZOS)
    ds_m = Image.new("RGBA", (ifb.CW, ifb.CH), (*ifb.OBS, 255))
    ds_m.paste(ds_scaled, (0, 0))
    fade_end_ratio = min(0.92, (fit_h - 6) / ifb.CH)
    ds_m = ifb.bottom_obsidian_fade(ds_m, fade_start=0.73, fade_end=fade_end_ratio)
    ds_png = V5_ASSETS / "v5_deepseek_c08_bust.png"
    ds_webp = V5_WEBP / "v5_deepseek_c08_bust.webp"
    ds_m.save(ds_png, format="PNG")
    ds_m.convert("RGB").resize((ifb.WW, ifb.WH), Image.Resampling.LANCZOS).save(ds_webp, format="WEBP", quality=92, method=6)
    print(f"[OK] Special deepseek_c08_bust: {ds_png.name} & {ds_webp.name}")

    return sw9_png, ds_png


def compose_sword9_comparison(sw9_new: Path) -> Path:
    tw, th = 290, 414
    gap = 20
    pad_x = 30
    top_y = 92
    cw = pad_x * 2 + 4 * tw + 3 * gap
    ch = top_y + 38 + th + 34

    cols = [
        ("1. 韦特 1909 原画 (9剑 · 堆砌参考)", RWS_SW09, (172, 168, 158), (92, 82, 64)),
        ("2. 旧 A 版 (枕上单剑 · 缺场景)", V4_SW09, (172, 168, 158), (92, 82, 64)),
        ("3. v5 初版 (壁挂 5 剑 · 超标作废)", V5_SW09_OLD, (214, 128, 108), (168, 86, 72)),
        ("4. v5.2 新版 (严格 <=2 剑 · 自动计数通过)", sw9_new, (240, 212, 143), (240, 212, 143)),
    ]
    for _, p, _, _ in cols:
        if not p.is_file():
            raise FileNotFoundError(f"Missing sword_09 comp input: {p}")

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_cjk_font(22)
    f_s = load_cjk_font(14)
    f_c = load_cjk_font(14)

    draw.text((pad_x, 16), "宝剑九（sword_09）新旧对比：韦特 9 剑 / 旧 A 版单剑 / v5 初版 5 剑 / v5.2 最多 2 剑硬规则新版", fill=(240, 212, 143), font=f_t)
    draw.text((pad_x, 48), "经遮罩去剑预处理 + 提示词硬限 <=2 把剑 + 生成后视觉模型自动计数检验：保留“深夜床畔捂脸惊醒”叙事且杜绝数量堆砌", fill=(176, 168, 152), font=f_s)

    for idx, (lbl, p, txt_col, box_col) in enumerate(cols):
        x = pad_x + idx * (tw + gap)
        draw.text((x + 2, top_y), lbl, fill=txt_col, font=f_c)
        tile = fit_tile(p, tw, th)
        canvas.paste(tile, (x, top_y + 28))
        draw.rectangle([x, top_y + 28, x + tw - 1, top_y + 28 + th - 1], outline=box_col, width=2 if idx >= 2 else 1)

    out_v5 = V5_DIR / COMP_NAME
    canvas.save(out_v5, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_v5, ARTIFACT_DIR / COMP_NAME)
    print(f"[OK] Deliverable A saved: {out_v5} ({canvas.size})")
    return out_v5


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sw9_new, _ = process_assets()
    compose_sword9_comparison(sw9_new)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
