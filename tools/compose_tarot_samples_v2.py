"""
将 v2 标准人设版（参照 @ZipZipPipe / 上善无形 社区公认形象）的 8 张无字 3:4 原画
统一合成为 800x1200 (2:3) 塔罗样张单卡，并输出「3行 × 4列」对照总览图：
Row 1: 社区标准原设对照
Row 2: 方向 1（X 星魂发光二次元虚影）
Row 3: 方向 2（P5R 重墨波普 + 背后星象虚影，原创黑青紫橙金配色无红 UI）
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
REF_DIR = ROOT / "美术母版" / "标准人设参考"
RAW_DIR = ROOT / "美术母版" / "候选样张_v2" / "raw"
OUT_DIR = ROOT / "美术母版" / "候选样张_v2"

CARD_W, CARD_H = 800, 1200

SPECS = [
    # --- 方向 1 ---
    {
        "raw": "v2_style1_deepseek_mini.png",
        "out": "style1_deepseek_XVII.png",
        "style": 1,
        "roman": "XVII",
        "sub": "DEEPSEEK  ·  THE STAR",
        "accent": (76, 201, 240),
    },
    {
        "raw": "v2_style1_gpt.png",
        "out": "style1_gpt_I.png",
        "style": 1,
        "roman": "I",
        "sub": "CHATGPT  ·  THE MAGICIAN",
        "accent": (196, 181, 253),
    },
    {
        "raw": "v2_style1_claude.png",
        "out": "style1_claude_II.png",
        "style": 1,
        "roman": "II",
        "sub": "CLAUDE  ·  THE PRIESTESS",
        "accent": (212, 175, 55),
    },
    {
        "raw": "v2_style1_gemini.png",
        "out": "style1_gemini_VI.png",
        "style": 1,
        "roman": "VI",
        "sub": "GEMINI  ·  THE LOVERS",
        "accent": (167, 139, 250),
    },
    # --- 方向 2 ---
    {
        "raw": "v2_style2_deepseek.png",
        "out": "style2_deepseek_XVII.png",
        "style": 2,
        "roman": "XVII",
        "sub": "DEEPSEEK  ·  鲸鱼娘",
        "accent": (76, 201, 240),
    },
    {
        "raw": "v2_style2_gpt.png",
        "out": "style2_gpt_I.png",
        "style": 2,
        "roman": "I",
        "sub": "CHATGPT  ·  白龙御姐",
        "accent": (196, 181, 253),
    },
    {
        "raw": "v2_style2_claude.png",
        "out": "style2_claude_II.png",
        "style": 2,
        "roman": "II",
        "sub": "CLAUDE  ·  橙发大小姐",
        "accent": (232, 122, 61),
    },
    {
        "raw": "v2_style2_gemini.png",
        "out": "style2_gemini_VI.png",
        "style": 2,
        "roman": "VI",
        "sub": "GEMINI  ·  星芒猫娘",
        "accent": (167, 139, 250),
    },
]

REF_SPECS = [
    {"file": "ref_deepseek_chibi.png", "label": "社区标准原设 · DeepSeek 缩小版鲸鱼娘", "sub": "Q版三头身 · 鲸耳鳍 · 经典女仆"},
    {"file": "ref_gpt.png", "label": "社区标准原设 · ChatGPT 白龙御姐", "sub": "白长卷发 · 白龙角翼尾 · 蓝云团"},
    {"file": "ref_claude.png", "label": "社区标准原设 · Claude 橙发大小姐", "sub": "暖橙直发 · 黑白橙维多利亚裙 · 捧书"},
    {"file": "ref_gemini.png", "label": "社区标准原设 · Gemini 星芒猫娘", "sub": "蓝紫粉发 · 猫耳猫尾 · 粉金异色瞳"},
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        path = Path(p)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


FONT_ROMAN_LG = load_font([r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf"], 62)
FONT_ROMAN_P5 = load_font([r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 64)
FONT_CN_BOLD = load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 22)
FONT_CN_REF_SUB = load_font([r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"], 18)
FONT_SUB_SERIF = load_font([r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\msyh.ttc"], 18)
FONT_HEADER = load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 36)
FONT_ROW_TITLE = load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 28)
FONT_COL_TITLE = load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 26)


def fit_top_image(raw_path: Path, target_w: int = CARD_W) -> Image.Image:
    im = Image.open(raw_path).convert("RGBA")
    new_h = int(round(im.height * target_w / im.width))
    return im.resize((target_w, new_h), Image.Resampling.LANCZOS)


def draw_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill) -> None:
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    draw.polygon(pts, fill=fill)


def compose_style1(raw_path: Path, spec: dict) -> Image.Image:
    base_bg = (11, 13, 20, 255)
    gold = (200, 164, 93, 255)
    gold_soft = (200, 164, 93, 140)
    canvas = Image.new("RGBA", (CARD_W, CARD_H), base_bg)

    art = fit_top_image(raw_path)
    canvas.alpha_composite(art, (0, 0))

    fade_overlay = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    fade_draw = ImageDraw.Draw(fade_overlay)
    y_start, y_end = 965, min(art.height, 1085)
    for y in range(y_start, CARD_H):
        if y <= y_end:
            alpha = int(255 * ((y - y_start) / max(1, (y_end - y_start))) ** 1.35)
        else:
            alpha = 255
        fade_draw.line([(0, y), (CARD_W, y)], fill=(11, 13, 20, alpha))
    canvas = Image.alpha_composite(canvas, fade_overlay)

    draw = ImageDraw.Draw(canvas)
    draw.rectangle([4, 4, CARD_W - 5, CARD_H - 5], outline=gold, width=2)

    div_y = 1058
    draw.line([(48, div_y), (CARD_W // 2 - 22, div_y)], fill=gold_soft, width=2)
    draw.line([(CARD_W // 2 + 22, div_y), (CARD_W - 48, div_y)], fill=gold_soft, width=2)
    draw_diamond(draw, CARD_W // 2, div_y, 7, gold)

    draw.text((CARD_W // 2, 1082), spec["sub"], font=FONT_SUB_SERIF, fill=(196, 198, 210, 235), anchor="mm")
    draw.text((CARD_W // 2, 1138), spec["roman"], font=FONT_ROMAN_LG, fill=gold, anchor="mm")
    return canvas.convert("RGB")


def compose_style2(raw_path: Path, spec: dict) -> Image.Image:
    base_bg = (13, 15, 20, 255)
    white = (248, 250, 252, 255)
    accent = (*spec["accent"], 255)

    canvas = Image.new("RGBA", (CARD_W, CARD_H), base_bg)
    art = fit_top_image(raw_path)
    canvas.alpha_composite(art, (0, 0))

    draw = ImageDraw.Draw(canvas)
    plate_poly = [(0, 1032), (CARD_W, 1062), (CARD_W, CARD_H), (0, CARD_H)]
    draw.polygon(plate_poly, fill=(13, 15, 20, 248))

    draw.line([(0, 1024), (CARD_W, 1054)], fill=accent, width=4)
    draw.line([(0, 1032), (CARD_W, 1062)], fill=white, width=5)

    draw.rectangle([3, 3, CARD_W - 4, CARD_H - 4], outline=(24, 28, 36, 255), width=6)
    draw.rectangle([6, 6, CARD_W - 7, CARD_H - 7], outline=accent, width=2)

    badge_poly = [
        (CARD_W - 140, CARD_H - 18),
        (CARD_W - 10, CARD_H - 18),
        (CARD_W - 10, CARD_H - 10),
        (CARD_W - 148, CARD_H - 10),
    ]
    draw.polygon(badge_poly, fill=accent)

    roman_x, roman_y = 160, 1124
    draw.text((roman_x + 5, roman_y + 5), spec["roman"], font=FONT_ROMAN_P5, fill=accent, anchor="mm")
    draw.text((roman_x, roman_y), spec["roman"], font=FONT_ROMAN_P5, fill=white, anchor="mm")

    draw.line([(295, 1086), (275, 1166)], fill=accent, width=4)

    tag_poly = [(316, 1094), (748, 1102), (734, 1152), (304, 1144)]
    draw.polygon(tag_poly, fill=white)
    draw.text((524, 1122), spec["sub"], font=FONT_CN_BOLD, fill=(13, 15, 20, 255), anchor="mm")

    return canvas.convert("RGB")


def compose_ref_panel(ref_spec: dict) -> Image.Image:
    """将社区标准立绘完整等比缩放到 800x1200 深灰底展板上，底部留轻量识别铭牌。"""
    panel = Image.new("RGBA", (CARD_W, CARD_H), (18, 21, 32, 255))
    im = Image.open(REF_DIR / ref_spec["file"]).convert("RGBA")

    max_w, max_h = 760, 1055
    scale = min(max_w / im.width, max_h / im.height)
    new_w = int(round(im.width * scale))
    new_h = int(round(im.height * scale))
    resized = im.resize((new_w, new_h), Image.Resampling.LANCZOS)

    x = (CARD_W - new_w) // 2
    y = 16 + (max_h - new_h) // 2
    panel.alpha_composite(resized, (x, y))

    draw = ImageDraw.Draw(panel)
    draw.rectangle([2, 2, CARD_W - 3, CARD_H - 3], outline=(58, 68, 92, 255), width=2)
    draw.line([(36, 1090), (CARD_W - 36, 1090)], fill=(74, 86, 115, 220), width=2)
    draw.text((CARD_W // 2, 1124), ref_spec["label"], font=FONT_CN_BOLD, fill=(230, 234, 244, 255), anchor="mm")
    draw.text((CARD_W // 2, 1162), ref_spec["sub"], font=FONT_CN_REF_SUB, fill=(160, 170, 192, 240), anchor="mm")
    return panel.convert("RGB")


def build_overview(ref_panels: list[Image.Image], cards: dict[str, Image.Image]) -> Path:
    pad_x = 56
    pad_y = 48
    gap_x = 42
    top_banner_h = 128
    col_header_h = 54
    row_header_h = 56
    row_gap = 52

    total_w = pad_x * 2 + CARD_W * 4 + gap_x * 3
    total_h = (
        top_banner_h
        + col_header_h
        + (row_header_h + CARD_H) * 3
        + row_gap * 2
        + pad_y
    )

    board = Image.new("RGB", (total_w, total_h), (10, 11, 16))
    draw = ImageDraw.Draw(board)

    draw.text(
        (total_w // 2, 48),
        "拟人 AI × 塔罗尖塔 v2 · 社区标准人设 1:1 还原与双画风对照总览（3×4）",
        font=FONT_HEADER,
        fill=(244, 240, 232),
        anchor="mm",
    )
    draw.text(
        (total_w // 2, 94),
        "第 1 行：@ZipZipPipe / 上善无形 标准原设（无裁切）  |  第 2 行：方向 1（星魂发光虚影）  |  第 3 行：方向 2（P5R 重墨波普 + 背后星象）",
        font=FONT_CN_BOLD,
        fill=(165, 174, 190),
        anchor="mm",
    )

    col_titles = [
        "DeepSeek · XVII 星星（鲸鱼娘）",
        "ChatGPT · I 魔术师（白龙御姐）",
        "Claude · II 女祭司（橙发大小姐）",
        "Gemini · VI 恋人（星芒猫娘）",
    ]
    for col_idx, title in enumerate(col_titles):
        cx = pad_x + col_idx * (CARD_W + gap_x) + CARD_W // 2
        draw.text((cx, top_banner_h + 24), title, font=FONT_COL_TITLE, fill=(224, 196, 128), anchor="mm")

    rows = [
        (
            "第 1 行 · 社区公认标准原设对照（1:1 视觉锚点，未裁切）",
            (168, 184, 212),
            ref_panels,
        ),
        (
            "第 2 行 · 方向 1（X 星魂式 · 半透明星光虚影 + 星座线条消散 + 古铜金典雅铭牌）",
            (200, 164, 93),
            [
                cards["style1_deepseek_XVII.png"],
                cards["style1_gpt_I.png"],
                cards["style1_claude_II.png"],
                cards["style1_gemini_VI.png"],
            ],
        ),
        (
            "第 3 行 · 方向 2（P5R 重墨波普 + 背后巨型星象虚影 + 原创黑金青紫橙斜切铭牌，零红色抄袭）",
            (76, 201, 240),
            [
                cards["style2_deepseek_XVII.png"],
                cards["style2_gpt_I.png"],
                cards["style2_claude_II.png"],
                cards["style2_gemini_VI.png"],
            ],
        ),
    ]

    cur_y = top_banner_h + col_header_h
    for title, color, row_imgs in rows:
        draw.text((pad_x, cur_y + 22), title, font=FONT_ROW_TITLE, fill=color, anchor="lm")
        card_y = cur_y + row_header_h
        for col_idx, im in enumerate(row_imgs):
            x = pad_x + col_idx * (CARD_W + gap_x)
            board.paste(im, (x, card_y))
        cur_y = card_y + CARD_H + row_gap

    scaled = board.resize(
        (int(round(board.width * 0.75)), int(round(board.height * 0.75))),
        Image.Resampling.LANCZOS,
    )
    overview_path = OUT_DIR / "2026-11-19_标准人设双画风对比总览_v2.png"
    scaled.save(overview_path, optimize=True)
    return overview_path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cards = {}
    for spec in SPECS:
        raw_path = RAW_DIR / spec["raw"]
        card_img = compose_style1(raw_path, spec) if spec["style"] == 1 else compose_style2(raw_path, spec)
        out_path = OUT_DIR / spec["out"]
        card_img.save(out_path, optimize=True)
        cards[spec["out"]] = card_img
        print(f"[OK] {out_path.name} -> {card_img.size}")

    ref_panels = [compose_ref_panel(r) for r in REF_SPECS]
    overview_path = build_overview(ref_panels, cards)
    with Image.open(overview_path) as ov:
        print(f"[OK] Overview -> {overview_path} | size={ov.size}")


if __name__ == "__main__":
    main()
