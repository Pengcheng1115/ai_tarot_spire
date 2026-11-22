#!/usr/bin/env python3
"""
Build 12 high-resolution visual QA contact sheets in 美术母版/卡牌风格方案_v4/qa_sheets/
for all 56 public cards (4 suits x 14) and all 112 character cards (8 chars x [Slot 0 2D ref + 14 cards]).
Also composes two complete overview montages in the artifact dir after QA.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA = ROOT / "data"
V4 = ROOT / "美术母版" / "卡牌风格方案_v4"
V4_ASSETS = V4 / "assets"
V3_ASSETS = ROOT / "美术母版" / "卡牌风格方案_v3" / "assets"
WEBPS = ROOT / "prototype" / "public" / "assets" / "cards"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite"
QA_DIR = V4 / "qa_sheets"
ART_DIR = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")

CHAR_REFS = {
    "chatgpt": "ref_gpt.jpg",
    "claude": "ref_claude.jpg",
    "deepseek": "ref_deepseek_mini.jpg",
    "gemini": "ref_gemini.jpg",
    "glm": "ref_glm.jpg",
    "grok": "ref_grok.jpg",
    "kimi": "ref_kimi.jpg",
    "qwen": "ref_qwen.jpg",
}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for p in [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def find_card_image(card_id: str) -> Path:
    for p in (
        V4_ASSETS / f"v3a_{card_id}.png",
        V4_ASSETS / f"v4_{card_id}.png",
        V3_ASSETS / f"v3a_{card_id}.png",
        WEBPS / f"{card_id}.webp",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError(f"Card asset missing for {card_id}")


def crop_white_matte(im: Image.Image, tw: int, th: int, bg=(14, 16, 24)) -> Image.Image:
    rgb = im.convert("RGB")
    bbox = ImageOps.invert(rgb.point(lambda x: 255 if x > 245 else 0)).getbbox()
    if bbox:
        rgb = rgb.crop(bbox)
    rgba = rgb.convert("RGBA")
    pad = 8
    sc = min((tw - pad * 2) / rgba.width, (th - pad * 2) / rgba.height)
    nw, nh = max(1, int(round(rgba.width * sc))), max(1, int(round(rgba.height * sc)))
    rs = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (tw, th), (*bg, 255))
    out.alpha_composite(rs, ((tw - nw) // 2, (th - nh) // 2))
    return out


def render_sheet(title: str, subtitle: str, slots: list[dict], out_path: Path) -> Path:
    cols = 5
    cw, ch = 240, 342
    gx, gy = 18, 52
    mx, top_y = 28, 86
    rows = (len(slots) + cols - 1) // cols
    W = mx * 2 + cols * cw + (cols - 1) * gx
    H = top_y + rows * (ch + gy) + 20

    canvas = Image.new("RGBA", (W, H), (12, 11, 14, 255))
    d = ImageDraw.Draw(canvas)
    f_title = load_font(22, bold=True)
    f_sub = load_font(13, bold=False)
    f_cap = load_font(13, bold=True)
    f_tag = load_font(11, bold=False)

    d.text((mx, 18), title, fill=(240, 212, 143, 255), font=f_title)
    d.text((mx, 48), subtitle, fill=(186, 180, 168, 255), font=f_sub)

    for idx, sl in enumerate(slots):
        r, c = divmod(idx, cols)
        x = mx + c * (cw + gx)
        y = top_y + r * (ch + gy)

        im = Image.open(sl["path"])
        if sl.get("is_ref"):
            thumb = crop_white_matte(im, cw, ch)
            border_col = (240, 212, 143, 255)
            cap_col = (240, 212, 143, 255)
        else:
            thumb = im.convert("RGBA").resize((cw, ch), Image.Resampling.LANCZOS)
            border_col = (224, 178, 82, 230) if sl.get("is_rare") else (92, 108, 128, 200)
            cap_col = (240, 212, 143, 255) if sl.get("is_rare") else (225, 222, 215, 255)

        canvas.alpha_composite(thumb, (x, y))
        d.rectangle([x, y, x + cw - 1, y + ch - 1], outline=border_col, width=2)
        d.text((x, y + ch + 5), sl["line1"], fill=cap_col, font=f_cap)
        d.text((x, y + ch + 24), sl["line2"], fill=(168, 164, 156, 255), font=f_tag)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return out_path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pub = json.loads((DATA / "cards_public.json").read_text(encoding="utf-8"))
    built = []

    for suit in ("sword", "cup", "wand", "coin"):
        cards = [c for c in pub if c.get("suit") == suit]
        slots = [
            {
                "path": find_card_image(c["id"]),
                "line1": f"{c['id']} · {c['name']}",
                "line2": f"{c.get('type','')} | {c.get('rarity','')} | {c.get('text','')[:22]}",
                "is_rare": False,
                "is_ref": False,
            }
            for c in cards
        ]
        out = QA_DIR / f"qa_public_{suit}.png"
        render_sheet(
            f"QA Sheet · 公共牌 {suit.upper()}（共 {len(cards)} 张 · 去数数木刻检验）",
            "核对：01-10 不按数字堆物品数、无残字/罗马字、无白边、统一 P5R×RWS 粗墨木刻与 #08090e 暗底",
            slots,
            out,
        )
        built.append(str(out))
        print(f"[OK] {out.name}: {len(cards)} cards")

    for p in sorted((DATA / "characters").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        owner = d["id"]
        slots = [
            {
                "path": REF_LITE / CHAR_REFS[owner],
                "line1": f"REF · {d['name']} ({owner})",
                "line2": f"大阿卡纳 {d.get('arcana','')} · 标准人设基准",
                "is_ref": True,
                "is_rare": False,
            }
        ]
        for c in d["cards"]:
            is_rare = (c.get("rarity") == "rare")
            slots.append(
                {
                    "path": find_card_image(c["id"]),
                    "line1": f"{c['id']} · {c['name']}",
                    "line2": f"{'【稀有大招】' if is_rare else '招式木刻'} | {c.get('type','')} | {c.get('text','')[:18]}",
                    "is_rare": is_rare,
                    "is_ref": False,
                }
            )
        out = QA_DIR / f"qa_char_{owner}.png"
        render_sheet(
            f"QA Sheet · {d['name']} ({owner} · {d.get('arcana','')}) 共 14 张",
            "Slot 0 为原设锚点；普通招式严禁人脸且必含 AI 炼金图腾；金色边框 c08/c14 稀有大招必对照原设一眼可辨",
            slots,
            out,
        )
        built.append(str(out))
        print(f"[OK] {out.name}: 1 ref + {len(d['cards'])} cards")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
