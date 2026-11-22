#!/usr/bin/env python3
"""
v5.4 Complete 14-Sword Post-Processor & Overview Composer.
Converts ONLY the 9 newly generated Sword raw PNGs:
  sword_01, sword_02, sword_05, sword_07, sword_10, sword_page, sword_knight, sword_queen, sword_king
to assets/v5_<id>.png (600x856) + prototype/public/assets/cards_v5_test/v5_<id>.webp (450x642),
and composes the 14-Sword Overview Sheet (Ace -> King):
  2026-11-21_v5r4_宝剑整套14张总览图_王牌至国王.png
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

NEW_IDS = (
    "sword_01",
    "sword_02",
    "sword_05",
    "sword_07",
    "sword_10",
    "sword_page",
    "sword_knight",
    "sword_queen",
    "sword_king",
)

OVERVIEW_ITEMS: list[tuple[str, str, bool]] = [
    ("I · 王牌 (云中握冠剑·唯一器物主)", "v5_sword_01.png", True),
    ("II · 宝剑二 (海岸蒙眼抱双剑)", "v5_sword_02.png", True),
    ("III · 宝剑三 (两剑穿心·已定稿)", "v5_sword_03.png", False),
    ("IV · 宝剑四 (石棺墓雕·已定稿)", "v5_sword_04_tomb.png", False),
    ("V · 宝剑五 (胜利捡剑·<=2把)", "v5_sword_05.png", True),
    ("VI · 宝剑六 (渡船插剑·已定稿标杆)", "v5_sword_06.png", False),
    ("VII · 宝剑七 (窃贼抱布包剑束)", "v5_sword_07.png", True),
    ("VIII · 宝剑八 (剑影牢笼·已定稿)", "v5_sword_08_cage.png", False),
    ("IX · 宝剑九 (窗棂剑影·已定稿)", "v5_sword_09_shadow.png", False),
    ("X · 宝剑十 (黎明孤断剑·无血腥)", "v5_sword_10.png", True),
    ("PAGE · 宝剑侍从 (风坡举剑张望)", "v5_sword_page.png", True),
    ("KNIGHT · 宝剑骑士 (策马剑指前方)", "v5_sword_knight.png", True),
    ("QUEEN · 宝剑王后 (云座一手竖剑)", "v5_sword_queen.png", True),
    ("KING · 宝剑国王 (王座身前立剑)", "v5_sword_king.png", True),
]

OVERVIEW_NAME = "2026-11-21_v5r4_宝剑整套14张总览图_王牌至国王.png"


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


def process_new_9() -> None:
    V5_ASSETS.mkdir(parents=True, exist_ok=True)
    V5_WEBP.mkdir(parents=True, exist_ok=True)
    for cid in NEW_IDS:
        raw_p = V5_RAW / f"v5_raw_{cid}.png"
        if not raw_p.is_file():
            raise FileNotFoundError(f"Missing generated raw file: {raw_p}")
        master = ifb.process_raw_image(raw_p, suit="sword")
        out_png = V5_ASSETS / f"v5_{cid}.png"
        out_webp = V5_WEBP / f"v5_{cid}.webp"
        master.save(out_png, format="PNG")
        master.convert("RGB").resize((ifb.WW, ifb.WH), Image.Resampling.LANCZOS).save(
            out_webp, format="WEBP", quality=92, method=6
        )
        print(f"[OK] Processed {cid}: {out_png.name} & {out_webp.name}")


def compose_overview() -> Path:
    tw, th = 246, 350
    col_gap = 18
    row_gap = 28
    pad_x = 30
    top_y = 84
    cols = 5
    rows = 3

    cw = pad_x * 2 + cols * tw + (cols - 1) * col_gap
    block_h = 26 + th
    ch = top_y + rows * block_h + (rows - 1) * row_gap + 28

    canvas = Image.new("RGB", (cw, ch), (9, 10, 16))
    draw = ImageDraw.Draw(canvas)
    f_t = load_cjk_font(22)
    f_s = load_cjk_font(14)
    f_c = load_cjk_font(13)

    draw.text((pad_x, 16), "v5.4 宝剑整套 14 张定稿总览图（按 王牌 → 2～10 → 侍从/骑士/王后/国王 排序）", fill=(240, 212, 143), font=f_t)
    draw.text((pad_x, 46), "金框标注：本轮新绘 9 张（对齐宝剑 3/6 粗黑木刻三色阶，零悬浮阵列、零漩涡油画感）；青灰框标注：先前已定稿 5 张（3/4/6/8/9）", fill=(176, 168, 152), font=f_s)

    for idx, (label, fname, is_new) in enumerate(OVERVIEW_ITEMS):
        fp = V5_ASSETS / fname
        if not fp.is_file():
            raise FileNotFoundError(f"Missing processed asset for overview: {fp}")
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (tw + col_gap)
        y = top_y + row * (block_h + row_gap)
        txt_col = (240, 212, 143) if is_new else (124, 212, 239)
        box_col = (214, 178, 103) if is_new else (92, 118, 132)
        draw.text((x + 2, y), label, fill=txt_col, font=f_c)
        tile = fit_tile(fp, tw, th)
        canvas.paste(tile, (x, y + 22))
        draw.rectangle([x, y + 22, x + tw - 1, y + 22 + th - 1], outline=box_col, width=2 if is_new else 1)

    out_v5 = V5_DIR / OVERVIEW_NAME
    canvas.save(out_v5, format="PNG")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_v5, ARTIFACT_DIR / OVERVIEW_NAME)
    print(f"[OK] Overview saved: {out_v5} ({canvas.size})")
    return out_v5


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    process_new_9()
    compose_overview()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
