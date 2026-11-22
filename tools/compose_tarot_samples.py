"""
将 Flow / Gemini 生成的 6 张无字 3:4 二次元原画统一合成为 800x1200 (2:3) 塔罗样式单卡，
并生成双画风对比总览图。
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
RAW_DIR = ROOT / "美术母版" / "候选样张" / "raw"
OUT_DIR = ROOT / "美术母版" / "候选样张"

CARD_W, CARD_H = 800, 1200

SPECS = [
    {
        "raw": "card_1_style1_deepseek.png",
        "out": "style1_deepseek_XVII.png",
        "style": 1,
        "roman": "XVII",
        "sub": "DEEPSEEK  ·  THE STAR",
        "accent": (76, 201, 240),
    },
    {
        "raw": "card_2_style1_claude.png",
        "out": "style1_claude_II.png",
        "style": 1,
        "roman": "II",
        "sub": "CLAUDE  ·  THE PRIESTESS",
        "accent": (212, 175, 55),
    },
    {
        "raw": "card_3_style1_altman.png",
        "out": "style1_altman_XIX.png",
        "style": 1,
        "roman": "XIX",
        "sub": "ALTMAN  ·  THE FALSE SUN",
        "accent": (212, 175, 55),
    },
    {
        "raw": "card_1_style2_deepseek.png",
        "out": "style2_deepseek_XVII.png",
        "style": 2,
        "roman": "XVII",
        "sub": "DEEPSEEK  ·  鲸鱼娘",
        "accent": (76, 201, 240),  # 电光青
    },
    {
        "raw": "card_2_style2_claude.png",
        "out": "style2_claude_II.png",
        "style": 2,
        "roman": "II",
        "sub": "CLAUDE  ·  圣女大小姐",
        "accent": (224, 179, 84),  # 琥珀烫金
    },
    {
        "raw": "card_3_style2_altman.png",
        "out": "style2_altman_XIX.png",
        "style": 2,
        "roman": "XIX",
        "sub": "ALTMAN  ·  画饼教皇",
        "accent": (224, 179, 84),  # 琥珀烫金
    },
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        path = Path(p)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


FONT_ROMAN_LG = load_font(
    [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf"], 62
)
FONT_ROMAN_P5 = load_font(
    [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 64
)
FONT_CN_BOLD = load_font(
    [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 22
)
FONT_SUB_SERIF = load_font(
    [r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\msyh.ttc"], 18
)
FONT_HEADER = load_font(
    [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 34
)
FONT_ROW_TITLE = load_font(
    [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 28
)
FONT_COL_TITLE = load_font(
    [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"], 26
)


def fit_top_image(raw_path: Path, target_w: int = CARD_W) -> Image.Image:
    im = Image.open(raw_path).convert("RGBA")
    new_h = int(round(im.height * target_w / im.width))
    return im.resize((target_w, new_h), Image.Resampling.LANCZOS)


def draw_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill):
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    draw.polygon(pts, fill=fill)


def compose_style1(spec: dict) -> Image.Image:
    base_bg = (11, 13, 20, 255)  # #0B0D14
    gold = (200, 164, 93, 255)   # #C8A45D
    gold_soft = (200, 164, 93, 140)
    canvas = Image.new("RGBA", (CARD_W, CARD_H), base_bg)

    art = fit_top_image(RAW_DIR / spec["raw"])
    canvas.alpha_composite(art, (0, 0))

    # 底部柔和暗夜渐变过渡 (y=980..1075)，使原图无缝融入铭牌区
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
    # 仅最外围统一细金框，不与原图内框冲突
    draw.rectangle([4, 4, CARD_W - 5, CARD_H - 5], outline=gold, width=2)

    # 底栏天体细分割线 + 中央星芒菱形
    div_y = 1058
    draw.line([(48, div_y), (CARD_W // 2 - 22, div_y)], fill=gold_soft, width=2)
    draw.line([(CARD_W // 2 + 22, div_y), (CARD_W - 48, div_y)], fill=gold_soft, width=2)
    draw_diamond(draw, CARD_W // 2, div_y, 7, gold)

    # 居中角色/阿卡纳英文副标 + 古典大号罗马数字
    draw.text(
        (CARD_W // 2, 1082),
        spec["sub"],
        font=FONT_SUB_SERIF,
        fill=(196, 198, 210, 235),
        anchor="mm",
    )
    draw.text(
        (CARD_W // 2, 1138),
        spec["roman"],
        font=FONT_ROMAN_LG,
        fill=gold,
        anchor="mm",
    )
    return canvas.convert("RGB")


def compose_style2(spec: dict) -> Image.Image:
    base_bg = (13, 15, 20, 255)  # #0D0F14
    white = (248, 250, 252, 255)
    accent = (*spec["accent"], 255)

    canvas = Image.new("RGBA", (CARD_W, CARD_H), base_bg)
    art = fit_top_image(RAW_DIR / spec["raw"])
    canvas.alpha_composite(art, (0, 0))

    draw = ImageDraw.Draw(canvas)

    # 底部斜切不规则硬边黑曜石铭牌（绝不出现红色 UI）
    # 左侧切角略高 (y=1032) 斜向右侧 (y=1062)
    plate_poly = [(0, 1032), (CARD_W, 1062), (CARD_W, CARD_H), (0, CARD_H)]
    draw.polygon(plate_poly, fill=(13, 15, 20, 248))

    # 平行斜切装饰条：上方细高亮线 + 紧贴其下的 5px 纯白切线
    draw.line([(0, 1024), (CARD_W, 1054)], fill=accent, width=4)
    draw.line([(0, 1032), (CARD_W, 1062)], fill=white, width=5)

    # 外框硬朗直角线
    draw.rectangle([3, 3, CARD_W - 4, CARD_H - 4], outline=(24, 28, 36, 255), width=6)
    draw.rectangle([6, 6, CARD_W - 7, CARD_H - 7], outline=accent, width=2)

    # 右下角小斜角装饰块
    badge_poly = [(CARD_W - 140, CARD_H - 18), (CARD_W - 10, CARD_H - 18), (CARD_W - 10, CARD_H - 10), (CARD_W - 148, CARD_H - 10)]
    draw.polygon(badge_poly, fill=accent)

    # 铭牌左侧排印硬阴影罗马数字，右侧排印高反差斜切块 + 角色标题
    roman_x, roman_y = 160, 1124
    # 左下方高光色硬阴影 + 偏移黑影 + 纯白主体字
    draw.text((roman_x + 5, roman_y + 5), spec["roman"], font=FONT_ROMAN_P5, fill=accent, anchor="mm")
    draw.text((roman_x, roman_y), spec["roman"], font=FONT_ROMAN_P5, fill=white, anchor="mm")

    # 竖向小斜分割线
    draw.line([(295, 1086), (275, 1166)], fill=accent, width=4)

    # 右侧角色代号色块与大字标题
    tag_poly = [(316, 1094), (748, 1102), (734, 1152), (304, 1144)]
    draw.polygon(tag_poly, fill=white)
    draw.text((524, 1122), spec["sub"], font=FONT_CN_BOLD, fill=(13, 15, 20, 255), anchor="mm")

    return canvas.convert("RGB")


def build_overview(cards: dict[str, Image.Image]) -> Path:
    pad_x = 56
    pad_y = 48
    gap_x = 46
    top_banner_h = 120
    col_header_h = 54
    row_header_h = 58
    row_gap = 54

    total_w = pad_x * 2 + CARD_W * 3 + gap_x * 2
    total_h = (
        top_banner_h
        + col_header_h
        + row_header_h
        + CARD_H
        + row_gap
        + row_header_h
        + CARD_H
        + pad_y
    )

    board = Image.new("RGB", (total_w, total_h), (10, 11, 16))
    draw = ImageDraw.Draw(board)

    # 顶栏总标题
    draw.text(
        (total_w // 2, 48),
        "拟人 AI × 塔罗尖塔 · 双画风母版对比总览（2:3 实卡排印）",
        font=FONT_HEADER,
        fill=(244, 240, 232),
        anchor="mm",
    )
    draw.text(
        (total_w // 2, 92),
        "上排：方向 1（X 星魂发光二次元虚影）   |   下排：方向 2（P5R 重墨波普赛璐珞 + 背后星象虚影，原创黑金青配色无红框）",
        font=FONT_CN_BOLD,
        fill=(165, 174, 190),
        anchor="mm",
    )

    col_titles = [
        "主角代表 1 · DeepSeek 鲸鱼娘（XVII 星星）",
        "主角代表 2 · Claude 大小姐修女（II 女祭司）",
        "恶搞 Boss 代表 · 画饼教皇奥特曼（XIX 虚假太阳）",
    ]
    for col_idx, title in enumerate(col_titles):
        cx = pad_x + col_idx * (CARD_W + gap_x) + CARD_W // 2
        draw.text((cx, top_banner_h + 24), title, font=FONT_COL_TITLE, fill=(224, 196, 128), anchor="mm")

    # 第一行：方向 1
    r1_title_y = top_banner_h + col_header_h + 22
    draw.text(
        (pad_x, r1_title_y),
        "方向 1：X 星魂式 · 半透明二次元星光虚影 + 星座线条消散 + 古铜金典雅铭牌",
        font=FONT_ROW_TITLE,
        fill=(200, 164, 93),
        anchor="lm",
    )
    r1_card_y = top_banner_h + col_header_h + row_header_h
    s1_keys = ["style1_deepseek_XVII.png", "style1_claude_II.png", "style1_altman_XIX.png"]
    for idx, k in enumerate(s1_keys):
        x = pad_x + idx * (CARD_W + gap_x)
        board.paste(cards[k], (x, r1_card_y))

    # 第二行：方向 2
    r2_title_y = r1_card_y + CARD_H + row_gap + 22
    draw.text(
        (pad_x, r2_title_y),
        "方向 2：P5R 重墨潮酷波普 + 背后星象虚影 + 斜切硬阴影铭牌（原创黑金青撞色）",
        font=FONT_ROW_TITLE,
        fill=(76, 201, 240),
        anchor="lm",
    )
    r2_card_y = r1_card_y + CARD_H + row_gap + row_header_h
    s2_keys = ["style2_deepseek_XVII.png", "style2_claude_II.png", "style2_altman_XIX.png"]
    for idx, k in enumerate(s2_keys):
        x = pad_x + idx * (CARD_W + gap_x)
        board.paste(cards[k], (x, r2_card_y))

    overview_path = OUT_DIR / "2026-11-19_双画风母版对比总览.png"
    board.save(overview_path, optimize=True)
    return overview_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cards = {}
    for spec in SPECS:
        card_img = compose_style1(spec) if spec["style"] == 1 else compose_style2(spec)
        out_path = OUT_DIR / spec["out"]
        card_img.save(out_path, optimize=True)
        cards[spec["out"]] = card_img
        print(f"[OK] {out_path.name} -> {card_img.size}")

    overview_path = build_overview(cards)
    print(f"[OK] Overview -> {overview_path}")


if __name__ == "__main__":
    main()
