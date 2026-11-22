#!/usr/bin/env python3
"""
v5.3 Swords Redesign Post-Processor & 6-Card Comparison Composer.
Outputs:
  - assets/v5_sword_{09_shadow,04_tomb,08_cage}.png (600x856)
  - prototype/public/assets/cards_v5_test/v5_sword_{09_shadow,04_tomb,08_cage}.webp (450x642)
  - Deliverable 1: 2026-11-21_v5r3_宝剑重设计对比图_9影4墓8笼_对比3与6及9v2.png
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

COMP_NAME = "2026-11-21_v5r3_宝剑重设计对比图_9影4墓8笼_对比3与6及9v2.png"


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


def process_assets() -> dict[str, Path]:
    V5_ASSETS.mkdir(parents=True, exist_ok=True)
    V5_WEBP.mkdir(parents=True, exist_ok=True)
    outs: dict[str, Path] = {}
    for key in ("sword_09_shadow", "sword_04_tomb", "sword_08_cage"):
        raw_p = V5_RAW / f"v5_raw_{key}.png"
        if not raw_p.is_file():
            raise FileNotFoundError(f"Missing raw asset: {raw_p}")
        master = ifb.process_raw_image(raw_p, suit="sword")
        out_png = V5_ASSETS / f"v5_{key}.png"
        out_webp = V5_WEBP / f"v5_{key}.webp"
        master.save(out_png, format="PNG")
        master.convert("RGB").resize((ifb.WW, ifb.WH), Image.Resampling.LANCZOS).save(
            out_webp, format="WEBP", quality=92, method=6
        )
        outs[key] = out_png
        print(f"[OK] Processed {key}: {out_png.name} & {out_webp.name}")
    return outs


def compose_comparison(outs: dict[str, Path]) -> Path:
    tw, th = 330, 470
    col_gap = 24
    row_gap = 36
    pad_x = 32
    top_y = 88

    panels = [
        ("基准 A · 宝剑三（v5 保留 · 2 剑穿心）", V5_ASSETS / "v5_sword_03.png", (124, 212, 239), (92, 82, 64)),
        ("基准 B · 宝剑六（v5 标杆 · 船首插剑）", V5_ASSETS / "v5_sword_06.png", (124, 212, 239), (92, 82, 64)),
        ("对照旧版 · 宝剑九 v2（问题：2 剑悬浮如贴纸）", V5_ASSETS / "v5_sword_09_v2.png", (214, 128, 108), (168, 86, 72)),
        ("测试 1 · 宝剑九（月光窗棂剑影 · 0 实体剑）", outs["sword_09_shadow"], (240, 212, 143), (240, 212, 143)),
        ("测试 2 · 宝剑四（骑士墓盖浮雕 · 0 实体剑）", outs["sword_04_tomb"], (240, 212, 143), (240, 212, 143)),
        ("测试 3 · 宝剑八（蒙眼地面剑影牢笼 · 0 实体剑）", outs["sword_08_cage"], (240, 212, 143), (240, 212, 143)),
    ]
    for _, p, _, _ in panels:
        if not p.is_file():
            raise FileNotFoundError(f"Missing panel image: {p}")

    cw = pad_x * 2 + 3 * tw + 2 * col_gap
    block_h = 30 + th
    ch = top_y + 2 * block_h + row_gap + 32

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_cjk_font(22)
    f_s = load_cjk_font(14)
    f_c = load_cjk_font(14)

    draw.text((pad_x, 16), "宝剑牌重设计测试（0 实体剑 · 影子/浮雕隐喻）对比：保留 3/6 + 淘汰悬浮 9v2 + 新 9/4/8", fill=(240, 212, 143), font=f_t)
    draw.text((pad_x, 48), "上排：宝剑 3/6（保留）及上版悬浮剑九 v2；下排：本轮 3 张零实体剑测试（月光窗影、石碑浅浮雕、地面剑影牢笼）", fill=(176, 168, 152), font=f_s)

    for idx, (lbl, p, txt_col, box_col) in enumerate(panels):
        col = idx % 3
        row = idx // 3
        x = pad_x + col * (tw + col_gap)
        y = top_y + row * (block_h + row_gap)
        draw.text((x + 2, y), lbl, fill=txt_col, font=f_c)
        tile = fit_tile(p, tw, th)
        canvas.paste(tile, (x, y + 26))
        draw.rectangle([x, y + 26, x + tw - 1, y + 26 + th - 1], outline=box_col, width=2 if row == 1 else 1)

    out_v5 = V5_DIR / COMP_NAME
    canvas.save(out_v5, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_v5, ARTIFACT_DIR / COMP_NAME)
    print(f"[OK] Deliverable 1 saved: {out_v5} ({canvas.size})")
    return out_v5


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    outs = process_assets()
    compose_comparison(outs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
