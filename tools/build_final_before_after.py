"""Generate final root deliverable 美术前后对比总览.png (7 core 3-up rows: Baseline/Before | Round 4 Final | Benchmark)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
R0 = ROOT / "美术审查" / "round0_baseline" / "raw"
R2 = ROOT / "美术审查" / "round2_after" / "raw"
R3 = ROOT / "美术审查" / "round3_playtest_fix" / "raw"
R4 = ROOT / "美术审查" / "round4_v8_gothic_polish" / "raw"
BENCH = ROOT / "美术标杆" / "已选标杆"
FOOL_V8_DIR = ROOT / "美术母版" / "全美术补齐_v8_愚者暗黑塔罗"
LEGEND_BACKUP = ROOT / "美术母版" / "全美术补齐_v8_传说牌与木刻精修" / "backup"
PROD_CARDS = ROOT / "prototype" / "public" / "assets" / "cards"
CHARS_DIR = ROOT / "prototype" / "public" / "assets" / "chars"


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_fool_panel(src: Path, size: tuple[int, int]) -> Image.Image:
    """Create composite preview of Fool asset with 1/4 scale & pure silhouette on #141918."""
    w, h = size
    panel = Image.new("RGB", (w, h), (16, 21, 22))
    draw = ImageDraw.Draw(panel)
    with Image.open(src) as im:
        rgba = im.convert("RGBA")
    big = ImageOps.contain(rgba, (int(w * 0.56), h - 24), method=Image.Resampling.LANCZOS)
    bg1 = Image.new("RGBA", big.size, (16, 21, 22, 255))
    panel.paste(Image.alpha_composite(bg1, big).convert("RGB"), (24, (h - big.height) // 2))

    # 1/4 scale & pure silhouette preview on right half
    q = rgba.resize((128, 128), Image.Resampling.LANCZOS)
    q_bg = Image.new("RGBA", q.size, (22, 28, 28, 255))
    qx = int(w * 0.60)
    qy = (h - 128) // 2
    panel.paste(Image.alpha_composite(q_bg, q).convert("RGB"), (qx, qy))
    draw.rectangle([qx - 1, qy - 1, qx + 128, qy + 128], outline=(96, 86, 58), width=1)

    alpha = q.getchannel("A")
    sil = Image.new("RGB", (128, 128), (22, 28, 28))
    fg = Image.new("RGB", (128, 128), (234, 212, 158))
    sil.paste(fg, (0, 0), alpha)
    sx = qx + 144
    if sx + 128 < w - 8:
        panel.paste(sil, (sx, qy))
        draw.rectangle([sx - 1, qy - 1, sx + 128, qy + 128], outline=(96, 86, 58), width=1)

    f = load_font(14)
    draw.text((qx, qy - 22), "1/4 缩略", font=f, fill=(182, 194, 206))
    if sx + 128 < w - 8:
        draw.text((sx, qy - 22), "1/4 纯剪影", font=f, fill=(242, 214, 142))
    return panel


def build_grid_panel(paths: list[Path], size: tuple[int, int]) -> Image.Image:
    """Arrange 4 card illustrations cleanly into a 2x2 showcase cell."""
    w, h = size
    panel = Image.new("RGB", (w, h), (13, 16, 22))
    gap = 8
    cw = (w - gap * 3) // 2
    ch = (h - gap * 3) // 2
    for idx, p in enumerate(paths[:4]):
        r, c = divmod(idx, 2)
        px = gap + c * (cw + gap)
        py = gap + r * (ch + gap)
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            fitted = ImageOps.contain(rgb, (cw, ch), method=Image.Resampling.LANCZOS)
        panel.paste(fitted, (px + (cw - fitted.width) // 2, py + (ch - fitted.height) // 2))
    return panel


def build_ref_duo_panel(size: tuple[int, int]) -> Image.Image:
    """Show the 2 internal style anchors (sword_06 obsidian + claude painterly gothic)."""
    w, h = size
    panel = Image.new("RGB", (w, h), (13, 16, 22))
    draw = ImageDraw.Draw(panel)
    f = load_font(15, bold=True)
    refs = [
        ("内部锚点 1 · 宝剑六（黑曜古铜暗调）", PROD_CARDS / "sword_06.webp"),
        ("内部锚点 2 · Claude（复古厚涂星光）", CHARS_DIR / "claude.png"),
    ]
    cw = (w - 24) // 2
    for idx, (label, p) in enumerate(refs):
        x0 = 8 + idx * (cw + 8)
        draw.text((x0 + 4, 6), label, font=f, fill=(214, 194, 142))
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            fitted = ImageOps.contain(rgb, (cw - 8, h - 38), method=Image.Resampling.LANCZOS)
        panel.paste(fitted, (x0 + (cw - fitted.width) // 2, 32 + (h - 38 - fitted.height) // 2))
    return panel


def main() -> None:
    legend_ids = ["legend_chariot.webp", "legend_emperor.webp", "legend_death.webp", "legend_tower.webp"]
    rows = [
        (
            "1. 第 1 幕常规多敌战：左阵避让零遮挡 + 敌阵微外退（适中张力距）+ 暗黑愚者 v8 放大 + 血条满宽",
            ("image", R0 / "04_combat_act1.png", "修复前 (Round 0 基线)"),
            ("image", R4 / "04_combat_act1.png", "修复后 (Round 4 终版)"),
            "标杆 #01（杀戮尖塔 2 战斗）",
            ("image", BENCH / "01_sts2_01.jpg"),
        ),
        (
            "2. 第 3 幕主命+双伴星 Boss 战：Boss 微外退平衡右空域 + comp-1 脱开法杖环 + 皇帝禁令赤红封条",
            ("image", R0 / "05_combat_act3_multi.png", "修复前 (Round 0 基线)"),
            ("image", R4 / "05_combat_act3_multi.png", "修复后 (Round 4 终版)"),
            "标杆 #01（杀戮尖塔 2 战斗）",
            ("image", BENCH / "01_sts2_01.jpg"),
        ),
        (
            "3. ChatGPT「万象启示」内联花色栏：切角黑金快捷条 + 悬停避让 + [Q] 零弹窗顺滑打出 (<=220ms)",
            ("image", R2 / "04_combat_act1.png", "修复前 (Round 2 · 无快捷花色栏/美漫愚者)"),
            ("image", R4 / "04b_combat_chatgpt_suitbar.png", "修复后 (Round 4 · 内联花色栏+暗黑愚者 v8)"),
            "标杆 #01（杀戮尖塔 2 战斗）",
            ("image", BENCH / "01_sts2_01.jpg"),
        ),
        (
            "4. 缔结主命选人页：单角破框大舞台 + 脚底星盘光环 + XVIII 完整水印 + 唯一确认键",
            ("image", R0 / "02_select_main.png", "修复前 (Round 0 基线)"),
            ("image", R4 / "02_select_main.png", "修复后 (Round 4 终版)"),
            "标杆 #03（杀戮尖塔 2 角色页）",
            ("image", BENCH / "03_sts2_03.jpg"),
        ),
        (
            "5. 命运事件选择页：<4% 小方窗弹窗 -> 全屏暖烛漫反射底景 + 无硬框大图 + 语义图标选项",
            ("image", R0 / "07_event.png", "修复前 (Round 0 基线)"),
            ("image", R4 / "07_event.png", "修复后 (Round 4 终版)"),
            "标杆 #05（杀戮尖塔 2 事件选择）",
            ("image", BENCH / "05_sts2_05.jpg"),
        ),
        (
            "6. 主角「0 · 愚者」去二次元重塑（v7 高光二游 -> v8 暗黑哥特半写实 Cand 3 · $0.235）：黑曜铜版厚涂",
            ("fool", FOOL_V8_DIR / "fool_idle_v7_backup.webp", "修复前 (Round 3 · v7 高光二游版)"),
            ("fool", ROOT / "prototype/public/assets/player/fool_idle.webp", "修复后 (Round 4 · v8 暗黑哥特半写实版)"),
            "标杆 #14（1909 韦特愚者意象）",
            ("image", BENCH / "14_rw1909_00_Fool.png"),
        ),
        (
            "7. 传说 4 牌暗黑哥特近景重绘（战车/皇帝/死神/高塔 · $0.303）：去金角框/去远景小人/高辨识近景",
            ("grid", [LEGEND_BACKUP / x for x in legend_ids], "重绘前（旧版金角框 / 写实远景小人）"),
            ("grid", [PROD_CARDS / x for x in legend_ids], "重绘后（v8 暗黑哥特无边框强主体近景）"),
            "内部锚点对照（宝剑六 + Claude 复古厚涂）",
            ("ref_duo", None),
        ),
    ]

    pw, ph = 780, 439
    pad = 22
    top_h = 92
    row_head = 32
    col_head = 26
    row_total = row_head + col_head + ph + 14
    canvas = Image.new("RGB", (pad * 4 + pw * 3, top_h + len(rows) * (row_total + pad) + pad), (10, 12, 17))
    draw = ImageDraw.Draw(canvas)

    f_h1 = load_font(30, bold=True)
    f_h2 = load_font(16)
    f_row = load_font(18, bold=True)
    f_col = load_font(15, bold=True)

    draw.text((pad, 14), "《AI 塔罗尖塔》美术与交互全流程（Round 0 -> Round 4）实机前后对比总览", font=f_h1, fill=(242, 214, 142))
    draw.text(
        (pad, 54),
        "基准 1920×1080 实机对比 · 左=修复前对照 | 中=终版 Round 4（敌阵微外退 + 暗黑愚者 v8 + 传说 4 牌 API 重绘 + 3 木刻精修，本次 API $0.538） | 右=标杆/锚点",
        font=f_h2,
        fill=(184, 196, 210),
    )

    for idx, (rtitle, left_spec, mid_spec, b_lbl, b_spec) in enumerate(rows):
        y0 = top_h + idx * (row_total + pad)
        draw.text((pad, y0), rtitle, font=f_row, fill=(232, 204, 136))
        y_col = y0 + row_head
        y_img = y_col + col_head

        cols_data = [
            (left_spec[2], (left_spec[0], left_spec[1]), (192, 146, 132)),
            (mid_spec[2], (mid_spec[0], mid_spec[1]), (132, 224, 178)),
            (b_lbl, b_spec, (242, 210, 130)),
        ]
        for ci, (lbl, spec, tint) in enumerate(cols_data):
            x = pad + ci * (pw + pad)
            draw.text((x + 4, y_col), lbl, font=f_col, fill=tint)
            draw.rectangle([x, y_img, x + pw, y_img + ph], fill=(16, 19, 25), outline=(125, 102, 58), width=2)
            kind, pth = spec
            if kind == "fool":
                panel_im = build_fool_panel(pth, (pw - 6, ph - 6))
                canvas.paste(panel_im, (x + 3, y_img + 3))
            elif kind == "grid":
                panel_im = build_grid_panel(pth, (pw - 6, ph - 6))
                canvas.paste(panel_im, (x + 3, y_img + 3))
            elif kind == "ref_duo":
                panel_im = build_ref_duo_panel((pw - 6, ph - 6))
                canvas.paste(panel_im, (x + 3, y_img + 3))
            else:
                with Image.open(pth) as im:
                    rgb = im.convert("RGB")
                    fitted = ImageOps.contain(rgb, (pw - 6, ph - 6), method=Image.Resampling.LANCZOS)
                canvas.paste(fitted, (x + (pw - fitted.width) // 2, y_img + (ph - fitted.height) // 2))

    out = ROOT / "美术前后对比总览.png"
    canvas.save(out, optimize=True)
    print(f"SAVED {out} ({canvas.width}x{canvas.height})")


if __name__ == "__main__":
    main()
