#!/usr/bin/env python3
"""
Generate 256x256 square head/bust WebP avatars for all 8 characters from chars/<id>.png (448x600).
Also builds a 4x2 preview sheet for visual inspection.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CHARS_DIR = ROOT / "prototype" / "public" / "assets" / "chars"
AVATAR_DIR = ROOT / "prototype" / "public" / "assets" / "chars_avatar"
PREVIEW_PATH = ROOT / "美术审查" / "构图修正_20261123" / "avatars_8_preview.png"

# (char_id, cx, cy, square_side) calibrated on 448x600 source portraits for crisp 64x64 & 34x34 legibility
CROP_SPECS: list[tuple[str, int, int, int]] = [
    ("chatgpt", 211, 103, 178),
    ("claude", 224, 88, 160),
    ("deepseek", 220, 122, 184),
    ("gemini", 220, 100, 170),
    ("glm", 218, 90, 164),
    ("grok", 256, 112, 140),
    ("kimi", 215, 89, 158),
    ("qwen", 228, 90, 158),
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def main() -> int:
    AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)

    tiles: list[tuple[str, Image.Image]] = []
    for cid, cx, cy, side in CROP_SPECS:
        src = CHARS_DIR / f"{cid}.png"
        if not src.is_file():
            src = CHARS_DIR / f"{cid}.webp"
        im = Image.open(src).convert("RGB")
        w, h = im.size
        half = side // 2
        x0 = max(0, min(w - side, cx - half))
        y0 = max(0, min(h - side, cy - half))
        crop = im.crop((x0, y0, x0 + side, y0 + side)).resize((256, 256), Image.Resampling.LANCZOS)
        out_wp = AVATAR_DIR / f"{cid}.webp"
        crop.save(out_wp, format="WEBP", quality=92, method=6)
        print(f"[AVATAR] {cid:10} box=({x0},{y0},{x0+side},{y0+side}) -> {out_wp.name} ({out_wp.stat().st_size//1024}KB)")
        tiles.append((cid, crop))

    cols, rows = 4, 2
    cw = 1220
    canvas = Image.new("RGB", (cw, 840), (11, 16, 15))
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(22)
    f_lbl = load_font(16)
    draw.text((28, 16), "8 位星魂高清头像裁切预览（256×256 WebP + 64×64 主命框 & 34×34 伴星/地图框模拟）", fill=(242, 213, 144), font=f_t)
    for idx, (cid, crop) in enumerate(tiles):
        c, r = idx % cols, idx // cols
        px = 28 + c * 295
        py = 62 + r * 384
        draw.rectangle([px, py, px + 278, py + 368], fill=(16, 24, 22), outline=(92, 82, 58), width=1)
        draw.text((px + 12, py + 8), cid, fill=(242, 213, 144), font=f_lbl)
        canvas.paste(crop, (px + 11, py + 34))
        sm64 = crop.resize((64, 64), Image.Resampling.LANCZOS)
        sm34 = crop.resize((34, 34), Image.Resampling.LANCZOS)
        canvas.paste(sm64, (px + 12, py + 298))
        draw.rectangle([px + 12, py + 298, px + 76, py + 362], outline=(214, 178, 103), width=1)
        canvas.paste(sm34, (px + 92, py + 313))
        draw.rectangle([px + 92, py + 313, px + 126, py + 347], outline=(99, 216, 203), width=1)

    canvas.save(PREVIEW_PATH, format="PNG")
    print(f"[PREVIEW] {PREVIEW_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
