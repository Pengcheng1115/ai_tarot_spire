#!/usr/bin/env python3
"""
Post-process Vertex AI 4 pilot raw outputs -> 600x856 #08090e-harmonized PNGs
and compose the Flow vs Vertex consistency & before/after visual verification sheet.
Does NOT touch prototype/ (:8766).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import import_flow_batch as ifb  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V4 = ROOT / "美术母版" / "卡牌风格方案_v4"
V4_RAW = V4 / "raw"
V4_ASSETS = V4 / "assets"
WEB_ASSETS = ROOT / "美术母版" / "动态卡面实验" / "web_demo" / "card_styles" / "assets"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite"
ART_OUT = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")

PILOT_CARDS = [
    ("sword_10", "sword", "v4_sword_10.png"),
    ("chatgpt_c01", "wand", "v4_chatgpt_c01.png"),
    ("kimi_c01", "cup", "v4_kimi_c01.png"),
    ("chatgpt_c08", "wand", "v4_chatgpt_c08.png"),
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for p in [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def crop_white_matte_fit(im: Image.Image, tw: int, th: int, bg=(14, 16, 24)) -> Image.Image:
    """Trim pure-white outer padding from 2D character sheets and fit onto a dark slate card frame."""
    rgb = im.convert("RGB")
    arr_bbox = ImageOps.invert(rgb.point(lambda x: 255 if x > 246 else 0)).getbbox()
    if arr_bbox:
        rgb = rgb.crop(arr_bbox)
    rgba = rgb.convert("RGBA")
    pad = 8
    sc = min((tw - pad * 2) / rgba.width, (th - pad * 2) / rgba.height)
    nw, nh = max(1, int(round(rgba.width * sc))), max(1, int(round(rgba.height * sc)))
    rs = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
    card = Image.new("RGBA", (tw, th), (*bg, 255))
    card.alpha_composite(rs, ((tw - nw) // 2, (th - nh) // 2))
    return card


def fit_card(im: Image.Image, tw: int, th: int, bg=(10, 11, 16)) -> Image.Image:
    rgba = im.convert("RGBA")
    sc = min(tw / rgba.width, th / rgba.height)
    nw, nh = max(1, int(round(rgba.width * sc))), max(1, int(round(rgba.height * sc)))
    rs = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (tw, th), (*bg, 255))
    canvas.alpha_composite(rs, ((tw - nw) // 2, (th - nh) // 2))
    return canvas


def main() -> int:
    V4_ASSETS.mkdir(parents=True, exist_ok=True)
    WEB_ASSETS.mkdir(parents=True, exist_ok=True)

    processed: dict[str, Image.Image] = {}
    for cid, suit, out_name in PILOT_CARDS:
        raw_path = V4_RAW / f"raw_{cid}.png"
        out_im = ifb.process_raw_image(raw_path, suit=suit)
        out_path = V4_ASSETS / out_name
        out_im.save(out_path)
        shutil.copy2(out_path, WEB_ASSETS / out_name)
        processed[cid] = out_im
        print(f"[OK] {out_name}: {out_im.size}, {out_path.stat().st_size} B")

    # Build comparison canvas (1552 x 990)
    W, H = 1552, 990
    mx = 36
    sheet = Image.new("RGBA", (W, H), (14, 12, 10, 255))
    d = ImageDraw.Draw(sheet)

    f_title = load_font(24, bold=True)
    f_sub = load_font(14, bold=False)
    f_sec = load_font(16, bold=True)
    f_cap = load_font(13, bold=True)
    f_note = load_font(12, bold=False)

    d.text(
        (mx, 22),
        "Vertex AI (gemini-nano-banana-2.1) 4 卡试产 × Flow 木刻同源一致性对照与痛点修复验收",
        fill=(240, 212, 143, 255),
        font=f_title,
    )
    d.text(
        (mx, 56),
        "同源模型验证：原生 896×1200 (1K 3:4) 实产 4 卡约 $0.14 · 统一过 #08090e 木刻后处理管线 · 视觉辨识门禁直观对照",
        fill=(196, 186, 166, 255),
        font=f_sub,
    )

    # Top Row: 3 Flow benchmarks + divider + 4 Vertex pilots (total 7 cards)
    d.text(
        (mx, 94),
        "上排 · 跨通道笔触与色温一致性直比（左 3 张 Flow 实产基准 vs 右 4 张 Vertex API 全自动实产）",
        fill=(124, 212, 239, 255),
        font=f_sec,
    )

    cw1, ch1 = 192, 274
    gap1 = 18
    extra_div = 20
    top_y = 126
    top_specs = [
        (WEB_ASSETS / "v3a_grok_axe.png", "Flow 基准 · 恶魔斩斧", "粗墨三阶+X巨斧基准", False),
        (V4_ASSETS / "v4_grok_c08.png", "Flow 基准 · 魔鬼终约", "Ø圆环+X斧劈契约", False),
        (WEB_ASSETS / "v3a_ds_hope.png", "Flow 基准 · 希望满溢", "P5R 稀有大招同系", False),
        (processed["sword_10"], "Vertex · 宝剑十·终裁", "去数数: 单柄巨剑劈碑", True),
        (processed["chatgpt_c01"], "Vertex · 燃星法印", "OpenAI六瓣结+小蓝云+>", True),
        (processed["kimi_c01"], "Vertex · 月影涟漪", "新月黑三角棱镜+琴键银笛", True),
        (processed["chatgpt_c08"], "Vertex · 万象真言", "双垫图: GPT人设+六瓣星盘", True),
    ]

    x = mx
    for idx, (src, title, note, is_v) in enumerate(top_specs):
        if idx == 3:
            vx = x - gap1 // 2 + extra_div // 2
            d.line([(vx, top_y - 4), (vx, top_y + ch1 + 48)], fill=(212, 168, 72, 180), width=2)
            x += extra_div
        im = src if isinstance(src, Image.Image) else Image.open(src)
        thumb = fit_card(im, cw1, ch1)
        sheet.alpha_composite(thumb, (x, top_y))
        border_col = (124, 212, 239, 235) if is_v else (212, 168, 72, 200)
        d.rectangle([x, top_y, x + cw1 - 1, top_y + ch1 - 1], outline=border_col, width=2)
        d.text((x, top_y + ch1 + 7), title, fill=(240, 212, 143, 255) if not is_v else (124, 212, 239, 255), font=f_cap)
        d.text((x, top_y + ch1 + 27), note, fill=(192, 185, 174, 255), font=f_note)
        x += cw1 + gap1

    # Bottom Row: 4 Before/Ref -> After comparison pods
    sec2_y = 478
    d.text(
        (mx, sec2_y),
        "下排 · 视觉辨识硬门禁与三大痛点修复对照（左：旧版缺陷 / @ZipZipPipe 2D 原设   →   右：Vertex API 木刻实产）",
        fill=(240, 212, 143, 255),
        font=f_sec,
    )

    pod_y = 514
    pod_w = 352
    pod_gap = 24
    pw, ph = 152, 217
    pairs = [
        (
            "痛点1 修复：公共牌去数数化",
            WEB_ASSETS / "sword_10.webp",
            "旧 · 10 把竖剑排队",
            processed["sword_10"],
            "新 · 单柄断罪巨剑劈碑",
            "罗马字仅作序阶，小图一眼辨大招",
        ),
        (
            "痛点2 修复：招式牌注入 AI 图腾",
            WEB_ASSETS / "_arcana_chatgpt.webp",
            "旧 · 无 AI 元素底板",
            processed["chatgpt_c01"],
            "新 · 六瓣结+小蓝云",
            "古法炼金风转译 OpenAI 彩蛋，零塑料感",
        ),
        (
            "痛点3 验证：稀有人物双垫图还原",
            REF_LITE / "ref_gpt.jpg",
            "2D 原设 · 白龙角翼",
            processed["chatgpt_c08"],
            "新 · GPT 万象真言",
            "白发龙角翼+小蓝云+六瓣星盘全还原",
        ),
        (
            "痛点3 验证：Kimi AI 图腾木刻化",
            REF_LITE / "ref_kimi.jpg",
            "2D 原设 · 棱镜琴键",
            processed["kimi_c01"],
            "新 · Kimi 月影涟漪",
            "新月黑三角棱镜+五线谱琴键银笛+K牌",
        ),
    ]

    for i, (pod_head, left_src, left_lbl, right_im, right_lbl, verdict_txt) in enumerate(pairs):
        px = mx + i * (pod_w + pod_gap)
        pod_h = 336
        d.rounded_rectangle(
            [px, pod_y, px + pod_w - 1, pod_y + pod_h],
            radius=10,
            fill=(20, 19, 25, 255),
            outline=(70, 62, 52, 220),
            width=1,
        )
        d.text((px + 12, pod_y + 10), pod_head, fill=(240, 212, 143, 255), font=f_cap)

        ly = pod_y + 38
        lx = px + 12
        rx = px + 12 + pw + 24

        lim_raw = Image.open(left_src)
        if left_src.suffix.lower() in (".jpg", ".jpeg"):
            lthumb = crop_white_matte_fit(lim_raw, pw, ph)
        else:
            lthumb = fit_card(lim_raw, pw, ph)
        rthumb = fit_card(right_im, pw, ph)

        sheet.alpha_composite(lthumb, (lx, ly))
        sheet.alpha_composite(rthumb, (rx, ly))
        d.rectangle([lx, ly, lx + pw - 1, ly + ph - 1], outline=(110, 96, 82, 200), width=1)
        d.rectangle([rx, ly, rx + pw - 1, ly + ph - 1], outline=(124, 212, 239, 220), width=2)
        d.text((lx + pw + 5, ly + ph // 2 - 12), "→", fill=(240, 212, 143, 255), font=f_sec)

        d.text((lx, ly + ph + 8), left_lbl, fill=(180, 174, 165, 255), font=f_note)
        d.text((rx, ly + ph + 8), right_lbl, fill=(124, 212, 239, 255), font=f_note)
        d.text((px + 12, ly + ph + 32), f"判断：{verdict_txt}", fill=(176, 224, 178, 255), font=f_note)

    d.text(
        (mx, H - 56),
        "提示词/管线：tools/generate_vertex_cards.py -> tools/import_flow_batch.py (process_raw_image 600×856 #08090e 统一后处理)，尚未改动 :8766 实机原型。",
        fill=(166, 160, 148, 255),
        font=f_note,
    )

    out_v4 = V4 / "2026-11-20_Vertex_API四卡实产与Flow木刻一致性对比图.png"
    out_art = ART_OUT / "2026-11-20_Vertex_API四卡实产与Flow木刻一致性对比图.png"
    sheet.save(out_v4)
    shutil.copy2(out_v4, out_art)
    print(f"[OK] Sheet saved: {out_v4} ({sheet.size})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
