#!/usr/bin/env python3
"""
Build v4 style-consistency & AI-motif comparison assets without altering prototype/ (:8766):
1. Process newly exported raw_grok_c08_pact.png -> 600x856 v4_grok_c08.png (版 α dark obsidian bottom fade
   + unified 3-tone woodcut black floor) into 美术母版/卡牌风格方案_v4/assets/ and web_demo/card_styles/assets/.
2. Compose 2026-11-20_v4_公共牌去数数与角色AI图腾新旧对照图.png showing:
   - Public cards problem proof ("宝剑九=9把 / 宝剑十=10把" literal counting vs locked P5R woodcut target)
   - Character AI totem integration proof (@ZipZipPipe + AI Easter eggs -> v4_grok_c08 Ø/X pact + ChatGPT/Kimi style anchor target).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import build_char_cards_v3_woodcut as v3c  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V4 = ROOT / "美术母版" / "卡牌风格方案_v4"
V4_RAW = V4 / "raw"
V4_ASSETS = V4 / "assets"
V3_ASSETS = ROOT / "美术母版" / "卡牌风格方案_v3" / "assets"
WEB_ASSETS = ROOT / "美术母版" / "动态卡面实验" / "web_demo" / "card_styles" / "assets"
PUB_CARDS = ROOT / "prototype" / "public" / "assets" / "cards"
REF_LITE = ROOT / "美术母版" / "标准人设参考" / "upload_lite"
ART_OUT = Path(r"C:\Users\82362\.gemini\antigravity\brain\b98c9811-bfeb-4199-944d-20769f0b0d8e")

CW, CH = 600, 856


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for path in [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def build_v4_grok_c08() -> Image.Image:
    raw = Image.open(V4_RAW / "raw_grok_c08_pact.png").convert("RGBA")
    w, h = raw.size  # 896x1200 -> trim 28px sides to hit 600:856 preserving hair/wings/axe tip
    cropped = raw.crop((28, 0, w - 28, h)).resize((CW, CH), Image.Resampling.LANCZOS)
    return v3c.harmonize_woodcut_dark(cropped, suit_tint=(242, 188, 118), spark_seed=None)


def fit_thumb(im: Image.Image, tw: int, th: int, bg: tuple[int, int, int] = (10, 11, 16)) -> Image.Image:
    im = im.convert("RGBA")
    sc = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (tw, th), (*bg, 255))
    canvas.alpha_composite(rs, ((tw - nw) // 2, (th - nh) // 2))
    return canvas


def build_v4_diagnosis_sheet() -> Path:
    V4_ASSETS.mkdir(parents=True, exist_ok=True)
    WEB_ASSETS.mkdir(parents=True, exist_ok=True)

    grok_pact = build_v4_grok_c08()
    p_asset = V4_ASSETS / "v4_grok_c08.png"
    grok_pact.save(p_asset)
    shutil.copy2(p_asset, WEB_ASSETS / "v4_grok_c08.png")
    print(f"[OK] {p_asset.name}: {grok_pact.size}, {p_asset.stat().st_size} B")

    pw, ph = 228, 325
    cols = 5
    gap_x = 24
    mx = 36
    W = mx * 2 + cols * pw + (cols - 1) * gap_x
    H = 980

    sheet = Image.new("RGBA", (W, H), (14, 12, 10, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(23, bold=True)
    f_sub = load_font(14, bold=False)
    f_row = load_font(16, bold=True)
    f_cap = load_font(13, bold=True)
    f_note = load_font(12, bold=False)

    d.text(
        (mx, 22),
        "v4 卡面诊断与统一规范实证：去“数数型”公共牌 × 炼金木刻 AI 图腾 × 四重画风锁",
        fill=(240, 212, 143, 255),
        font=f_title,
    )
    d.text(
        (mx, 54),
        "如实反馈：Flow 第 1 轮在剑十垫图提交时触发 reCAPTCHA 报错已立即停手；下图用已成图 grok_c08 与实机图鉴对照，确认改造标准",
        fill=(196, 186, 166, 255),
        font=f_sub,
    )

    sw09 = Image.open(PUB_CARDS / "sword_09.webp")
    sw10 = Image.open(PUB_CARDS / "sword_10.webp")
    cu08 = Image.open(PUB_CARDS / "cup_08.webp")
    wd10 = Image.open(PUB_CARDS / "wand_10.webp")
    anchor = Image.open(V4 / "style_anchor_woodcut_master.jpg")

    ref_grok = Image.open(REF_LITE / "ref_grok.jpg")
    old_grok_v2 = Image.open(ROOT / "美术母版" / "卡牌风格方案_v2" / "assets" / "v2_grok_cutin.png")
    arc_gpt = Image.open(PUB_CARDS / "_arcana_chatgpt.webp")
    ref_gpt = Image.open(REF_LITE / "ref_gpt.jpg")
    ref_kimi = Image.open(REF_LITE / "ref_kimi.jpg")

    # Side-by-side upper-body crop of ref_gpt (left) and ref_kimi (right) matching the AI Easter eggs note
    gk_panel = Image.new("RGBA", (pw, ph), (244, 244, 247, 255))
    half_w = pw // 2
    g_upper = ref_gpt.crop((0, 0, ref_gpt.width, int(ref_gpt.height * 0.62))).convert("RGBA")
    k_upper = ref_kimi.crop((0, 0, ref_kimi.width, int(ref_kimi.height * 0.62))).convert("RGBA")
    gk_panel.alpha_composite(fit_thumb(g_upper, half_w - 2, ph, (244, 244, 247)), (0, 0))
    gk_panel.alpha_composite(fit_thumb(k_upper, pw - half_w - 2, ph, (244, 244, 247)), (half_w + 2, 0))

    rows = [
        (
            "问题 1 · 公共牌痛点：1909 韦特“数字牌按数凑物” + 细钢笔画风割裂 -> 改为统一垫图木刻单焦点场面",
            [
                (fit_thumb(sw09, pw, ph), "问题样张：宝剑九（9把排排站）", "罗马字应是序号，不是要画9把剑", (236, 138, 122, 255)),
                (fit_thumb(sw10, pw, ph), "问题样张：宝剑十（10把竖插）", "全凭人数剑，缺少「终裁」招式张力", (236, 138, 122, 255)),
                (fit_thumb(cu08, pw, ph), "问题样张：圣杯八（摆满8个杯）", "数字牌普遍像点数图鉴且墨线偏细", (236, 138, 122, 255)),
                (fit_thumb(wd10, pw, ph), "问题样张：权杖十（扛10根棍）", "小卡 150px 下多根重复物象糊成一团", (236, 138, 122, 255)),
                (fit_thumb(anchor, pw, ph), "v4 锁定：Flow 统一样风母版", "公共+角色共用此四宫格粗墨+暗底画笔", (134, 218, 245, 255)),
            ],
        ),
        (
            "问题 2 · 角色专属牌痛点：补入「AI 产品彩蛋图腾 + @ZipZipPipe 人设」古法木刻化（中为本次实机新成图 grok_c08）",
            [
                (fit_thumb(ref_grok, pw, ph, (244, 244, 247)), "锚点：Grok 原设与 Ø/X 符号", "金双马尾+X巨斧+裙链双环 Ø 徽记", (214, 198, 166, 255)),
                (fit_thumb(old_grok_v2, pw, ph), "被否旧版 v2（赛璐璐硬贴）", "与木刻割裂，缺少完整动势契约感", (236, 138, 122, 255)),
                (fit_thumb(grok_pact, pw, ph), "v4 新成图：grok_c08 魔鬼终约", "带出 Ø 环徽记 + X 战斧劈碎契约！", (244, 214, 146, 255)),
                (fit_thumb(arc_gpt, pw, ph), "现状痛点：_arcana_chatgpt", "只见古典魔术师，完全看不出 ChatGPT", (236, 138, 122, 255)),
                (gk_panel, "v4 拟加 AI 彩蛋：GPT / Kimi", "OpenAI六瓣结+小蓝云 / Moonshot彩虹棱镜", (134, 218, 245, 255)),
            ],
        ),
    ]

    y_cur = 92
    for row_title, items in rows:
        d.text((mx, y_cur), row_title, fill=(214, 178, 103, 255), font=f_row)
        y_img = y_cur + 28
        for idx, (thumb, cap, note, cap_col) in enumerate(items):
            x = mx + idx * (pw + gap_x)
            sheet.alpha_composite(thumb, (x, y_img))
            is_hi = cap_col[0] > 235 and cap_col[1] > 200
            border_col = (240, 212, 143, 230) if is_hi else (130, 120, 104, 155)
            d.rectangle([x, y_img, x + pw - 1, y_img + ph - 1], outline=border_col, width=2 if is_hi else 1)
            d.text((x, y_img + ph + 7), cap, fill=cap_col, font=f_cap)
            d.text((x, y_img + ph + 26), note, fill=(176, 166, 148, 255), font=f_note)
        y_cur += ph + 94

    out1 = V4 / "2026-11-20_v4_公共牌去数数与角色AI图腾新旧对照图.png"
    out2 = ART_OUT / "2026-11-20_v4_公共牌去数数与角色AI图腾新旧对照图.png"
    sheet.save(out1)
    shutil.copy2(out1, out2)
    print(f"[OK] {out1.name}: {sheet.size}, {out1.stat().st_size} B")
    return out2


if __name__ == "__main__":
    build_v4_diagnosis_sheet()
