#!/usr/bin/env python3
"""
Build the 5 before/after comparison collages (plus verify 03_6张节点场景图总览.png)
in 美术审查/构图修正_20261123/ using verified metrics.json & loading_metrics.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
BASE = ROOT / "美术审查" / "构图修正_20261123"
BEFORE_DIR = BASE / "before"
AFTER_DIR = BASE / "after"

BG_DARK = (10, 14, 14)
CARD_BG = (16, 23, 22)
GOLD = (242, 213, 144)
TEAL = (99, 216, 203)
MUTED = (176, 188, 184)
BEFORE_ACC = (232, 118, 102)
AFTER_ACC = (110, 235, 198)
BORDER = (86, 78, 56)


def load_font(size: int, bold: bool = False):
    paths = (
        (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf")
        if bold
        else (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf")
    )
    for fp in paths:
        p = Path(fp)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def open_rgb(path: Path) -> Image.Image:
    if not path.is_file():
        raise FileNotFoundError(f"Missing screenshot: {path}")
    return Image.open(path).convert("RGB")


def paste_panel(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    img: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    label: str,
    accent: tuple[int, int, int],
    font_lbl: Any,
) -> None:
    hdr_h = 30
    draw.rectangle([x, y, x + w - 1, y + hdr_h - 1], fill=(18, 25, 24))
    draw.text((x + 10, y + 5), label, fill=accent, font=font_lbl)
    resized = img.resize((w, h), Image.Resampling.LANCZOS)
    canvas.paste(resized, (x, y + hdr_h))
    draw.rectangle([x, y, x + w - 1, y + hdr_h + h - 1], outline=accent, width=2)


def build_01_combat(bm: dict[str, Any], am: dict[str, Any]) -> Path:
    rows = [
        ("combat_1enemy", "1 敌遭遇 · 常规战"),
        ("combat_2enemy", "2 敌遭遇 · 双敌战"),
        ("combat_3enemy", "3 敌遭遇 · 三敌战"),
    ]
    tw, th = 820, 461
    hdr_h = 30
    pad_x, top_y, gap_x, gap_y = 32, 86, 28, 28
    cw = pad_x * 2 + tw * 2 + gap_x
    ch = top_y + len(rows) * (hdr_h + th + gap_y) + 12

    canvas = Image.new("RGB", (cw, ch), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(28, True)
    f_s = load_font(16)
    f_l = load_font(16, True)

    draw.text((pad_x, 16), "01 · 战斗画面前后对比（单敌 / 双敌 / 三敌 · 1920×1080）", fill=GOLD, font=f_t)
    draw.text((pad_x, 52), "第 1–3 项：角色/敌人缩放至 35–40%+ 屏高并落足光环；去除立牌黑框改地面透视法阵+接触投影；暗底轮廓背光与边缘光分离", fill=MUTED, font=f_s)

    b_scr = bm["viewports"]["1920x1080"]["screens"]
    a_scr = am["viewports"]["1920x1080"]["screens"]
    for idx, (key, title) in enumerate(rows):
        py = top_y + idx * (hdr_h + th + gap_y)
        bf = b_scr[key]["foolRect"]["hPct"]
        be = [e["hPct"] for e in b_scr[key]["enemyRects"]]
        af = a_scr[key]["foolRect"]["hPct"]
        ae = [e["hPct"] for e in a_scr[key]["enemyRects"]]
        b_im = open_rgb(BEFORE_DIR / "1920x1080" / f"{key}.png")
        a_im = open_rgb(AFTER_DIR / "1920x1080" / f"{key}.png")
        paste_panel(canvas, draw, b_im, pad_x, py, tw, th, f"修正前 · {title} | 愚者 {bf}% · 敌 {be}%", BEFORE_ACC, f_l)
        paste_panel(canvas, draw, a_im, pad_x + tw + gap_x, py, tw, th, f"修正后 · {title} | 愚者 {af}% · 敌 {ae}%", AFTER_ACC, f_l)

    out = BASE / "01_战斗画面前后对比_单双三敌.png"
    canvas.save(out, format="PNG")
    return out


def build_02_avatars_companion(bm: dict[str, Any], am: dict[str, Any]) -> Path:
    tw, th = 820, 461
    zoom_w, zoom_h = 396, 330
    hdr_h = 30
    pad_x, top_y, gap_x, gap_y = 32, 86, 28, 28
    cw = pad_x * 2 + tw * 2 + gap_x
    ch = top_y + (hdr_h + zoom_h + gap_y) + (hdr_h + th + gap_y) + 12

    canvas = Image.new("RGB", (cw, ch), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(28, True)
    f_s = load_font(16)
    f_l = load_font(16, True)

    draw.text((pad_x, 16), "02 · 角色头像裁切 & 选伴星界面前后对比（1920×1080）", fill=GOLD, font=f_t)
    draw.text((pad_x, 52), "第 4 项：战斗左侧圣龛/地图侧栏小头像改为 256×256 高清半身/面部特写 | 第 5 项：选伴星由 96px 缩略图改为三列破框大立绘（55.5% 屏高）", fill=MUTED, font=f_s)

    # Row 1: 4 cropped avatar zones (Combat Before, Combat After, Map Before, Map After)
    b_combat = open_rgb(BEFORE_DIR / "1920x1080" / "combat_1enemy.png").crop((8, 42, 290, 290))
    a_combat = open_rgb(AFTER_DIR / "1920x1080" / "combat_1enemy.png").crop((8, 42, 290, 290))
    b_map = open_rgb(BEFORE_DIR / "1920x1080" / "map.png").crop((8, 578, 312, 818))
    a_map = open_rgb(AFTER_DIR / "1920x1080" / "map.png").crop((8, 578, 312, 818))

    z_gap = 20
    # Total width = tw*2 + gap_x = 1668 -> 4 cols of 402px with 20px gap -> 402*4 + 20*3 = 1668
    zw = (cw - pad_x * 2 - z_gap * 3) // 4
    paste_panel(canvas, draw, b_combat, pad_x + 0 * (zw + z_gap), top_y, zw, zoom_h, "修正前 · 战斗左上小头像（全身缩微）", BEFORE_ACC, f_l)
    paste_panel(canvas, draw, a_combat, pad_x + 1 * (zw + z_gap), top_y, zw, zoom_h, "修正后 · 战斗左上高清头像特写", AFTER_ACC, f_l)
    paste_panel(canvas, draw, b_map, pad_x + 2 * (zw + z_gap), top_y, zw, zoom_h, "修正前 · 地图侧栏小头像", BEFORE_ACC, f_l)
    paste_panel(canvas, draw, a_map, pad_x + 3 * (zw + z_gap), top_y, zw, zoom_h, "修正后 · 地图侧栏高清头像特写", AFTER_ACC, f_l)

    # Row 2: Companion select full 1920x1080 before/after
    ry = top_y + hdr_h + zoom_h + gap_y
    bc_h = [r["hPct"] for r in bm["viewports"]["1920x1080"]["screens"]["companion"]["companionArtRects"]]
    ac_h = [r["hPct"] for r in am["viewports"]["1920x1080"]["screens"]["companion"]["companionArtRects"]]
    paste_panel(
        canvas, draw, open_rgb(BEFORE_DIR / "1920x1080" / "companion.png"),
        pad_x, ry, tw, th, f"修正前 · 选伴星界面 | 单人立绘高度 {bc_h}%", BEFORE_ACC, f_l
    )
    paste_panel(
        canvas, draw, open_rgb(AFTER_DIR / "1920x1080" / "companion.png"),
        pad_x + tw + gap_x, ry, tw, th, f"修正后 · 三列破框大立绘舞台 | 单人立绘高度 {ac_h}%", AFTER_ACC, f_l
    )

    out = BASE / "02_头像与选伴星前后对比.png"
    canvas.save(out, format="PNG")
    return out


def build_04_node_screens() -> Path:
    nodes = [
        ("campfire", "IX 隐士 · 篝火"),
        ("sun", "XIX 太阳 · 宝箱"),
        ("temperance", "XIV 节制 · 删改"),
        ("judgment", "XX 审判 · 升级"),
        ("hanged", "XII 倒吊人 · 献祭"),
        ("altar", "V 教皇 · 星坛"),
    ]
    # 3 rows x 4 cols (Pair 0 | Pair 1 per row)
    tw, th = 560, 315
    hdr_h = 28
    in_gap = 12
    pair_gap = 36
    pad_x, top_y, gap_y = 28, 84, 24
    pair_w = tw * 2 + in_gap
    cw = pad_x * 2 + pair_w * 2 + pair_gap
    ch = top_y + 3 * (hdr_h + th + gap_y) + 12

    canvas = Image.new("RGB", (cw, ch), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(28, True)
    f_s = load_font(16)
    f_l = load_font(15, True)

    draw.text((pad_x, 16), "04 · 6 个节点界面前后对比（去小图框 -> 全屏场景图 + 半透明磨砂面板 · 1920×1080）", fill=GOLD, font=f_t)
    draw.text((pad_x, 52), "第 6 项实机效果：每组左侧为修正前小窗黑底卡片，右侧为 Vertex 2K 全屏哥特版画场景背景 + 中下偏置半透明悬浮 UI", fill=MUTED, font=f_s)

    for idx, (key, title) in enumerate(nodes):
        col_pair = idx % 2
        row = idx // 2
        px = pad_x + col_pair * (pair_w + pair_gap)
        py = top_y + row * (hdr_h + th + gap_y)
        paste_panel(canvas, draw, open_rgb(BEFORE_DIR / "1920x1080" / f"{key}.png"), px, py, tw, th, f"修正前 · {title}", BEFORE_ACC, f_l)
        paste_panel(canvas, draw, open_rgb(AFTER_DIR / "1920x1080" / f"{key}.png"), px + tw + in_gap, py, tw, th, f"修正后 · {title}", AFTER_ACC, f_l)

    out = BASE / "04_6个节点界面前后对比.png"
    canvas.save(out, format="PNG")
    return out


def build_05_reward_map(bm: dict[str, Any], am: dict[str, Any]) -> Path:
    tw, th = 820, 461
    hdr_h = 30
    pad_x, top_y, gap_x, gap_y = 32, 86, 28, 28
    cw = pad_x * 2 + tw * 2 + gap_x
    ch = top_y + 3 * (hdr_h + th + gap_y) + 12

    canvas = Image.new("RGB", (cw, ch), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(28, True)
    f_s = load_font(16)
    f_l = load_font(16, True)

    draw.text((pad_x, 16), "05 · 战利品放大 & 地图修复前后对比", fill=GOLD, font=f_t)
    draw.text((pad_x, 52), "第 7 项：战利品候选卡放大约 1.6 倍并在 1280×720 完整一屏容纳 | 第 8 项：修复黑底并提亮星图、节点放大 1.3 倍、强化已走/可前往路线", fill=MUTED, font=f_s)

    br1080 = [(r["w"], r["h"]) for r in bm["viewports"]["1920x1080"]["screens"]["reward"]["rewardCardRects"][:3]]
    ar1080 = [(r["w"], r["h"]) for r in am["viewports"]["1920x1080"]["screens"]["reward"]["rewardCardRects"][:3]]
    br720 = [(r["w"], r["h"]) for r in bm["viewports"]["1280x720"]["screens"]["reward"]["rewardCardRects"][:3]]
    ar720 = [(r["w"], r["h"]) for r in am["viewports"]["1280x720"]["screens"]["reward"]["rewardCardRects"][:3]]

    rows = [
        ("1920x1080", "reward.png", f"修正前 · 战利品 (1920×1080) | 卡尺 {br1080}", f"修正后 · 战利品 ~1.64× (1920×1080) | 卡尺 {ar1080}"),
        ("1280x720", "reward.png", f"修正前 · 战利品 (1280×720) | 卡尺 {br720}", f"修正后 · 战利品 ~1.56× 单屏无滚条 (1280×720) | 卡尺 {ar720}"),
        ("1920x1080", "map.png", "修正前 · 星图地图 (1920×1080) | 底部背景黑块不可见·小节点", "修正后 · 星图地图 (1920×1080) | 全程亮星图·1.3×节点·高对比路线"),
    ]
    for idx, (vp, fn, b_lbl, a_lbl) in enumerate(rows):
        py = top_y + idx * (hdr_h + th + gap_y)
        paste_panel(canvas, draw, open_rgb(BEFORE_DIR / vp / fn), pad_x, py, tw, th, b_lbl, BEFORE_ACC, f_l)
        paste_panel(canvas, draw, open_rgb(AFTER_DIR / vp / fn), pad_x + tw + gap_x, py, tw, th, a_lbl, AFTER_ACC, f_l)

    out = BASE / "05_战利品与地图前后对比.png"
    canvas.save(out, format="PNG")
    return out


def build_06_loading(bl: dict[str, Any], al: dict[str, Any]) -> Path:
    tw, th = 820, 461
    hdr_h = 30
    pad_x, top_y, gap_x, gap_y = 32, 86, 28, 28
    cw = pad_x * 2 + tw * 2 + gap_x
    ch = top_y + 2 * (hdr_h + th + gap_y) + 12

    canvas = Image.new("RGB", (cw, ch), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_t = load_font(28, True)
    f_s = load_font(16)
    f_l = load_font(15, True)

    draw.text((pad_x, 16), "06 · 弱网冷缓存加载首帧前后对比（1.8 Mbps / 225 KB/s + 100ms RTT）", fill=GOLD, font=f_t)
    draw.text((pad_x, 52), "第 9 项：chars 原图转 WebP (-83.1% 体积) + 地图按层智能预加载 + 未就绪图片隐藏平滑淡入（无空黑框/碎裂图标）", fill=MUTED, font=f_s)

    bc = bl["combat_flow"]
    ac = al["combat_flow"]
    bcp = bl["companion_flow"]
    acp = al["companion_flow"]

    paste_panel(
        canvas, draw, open_rgb(BEFORE_DIR / "loading_combat_firstframe.png"),
        pad_x, top_y, tw, th,
        f"修正前 · 战斗首帧 | 未就绪 {bc['firstframe_unloaded_count']}/{bc['firstframe_total_imgs']} (含舞台/敌人/全部手牌) | 全就绪 {bc['all_ready_ms']}ms",
        BEFORE_ACC, f_l,
    )
    paste_panel(
        canvas, draw, open_rgb(AFTER_DIR / "loading_combat_firstframe.png"),
        pad_x + tw + gap_x, top_y, tw, th,
        f"修正后 · 战斗首帧 | 未就绪 {ac['firstframe_unloaded_count']}/{ac['firstframe_total_imgs']} | 全就绪 {ac['all_ready_ms']}ms",
        AFTER_ACC, f_l,
    )

    ry = top_y + hdr_h + th + gap_y
    paste_panel(
        canvas, draw, open_rgb(BEFORE_DIR / "loading_companion_firstframe.png"),
        pad_x, ry, tw, th,
        f"修正前 · 选伴星首帧 | 未就绪 {bcp['firstframe_unloaded_count']}/{bcp['firstframe_total_imgs']} | 全就绪 {bcp['all_ready_ms']}ms",
        BEFORE_ACC, f_l,
    )
    paste_panel(
        canvas, draw, open_rgb(AFTER_DIR / "loading_companion_firstframe.png"),
        pad_x + tw + gap_x, ry, tw, th,
        f"修正后 · 选伴星首帧 | 未就绪 {acp['firstframe_unloaded_count']}/{acp['firstframe_total_imgs']} | 全就绪 {acp['all_ready_ms']}ms",
        AFTER_ACC, f_l,
    )

    out = BASE / "06_加载首帧前后对比.png"
    canvas.save(out, format="PNG")
    return out


def main() -> int:
    bm = json.loads((BEFORE_DIR / "metrics.json").read_text(encoding="utf-8"))
    am = json.loads((AFTER_DIR / "metrics.json").read_text(encoding="utf-8"))
    bl = json.loads((BEFORE_DIR / "loading_metrics.json").read_text(encoding="utf-8"))
    al = json.loads((AFTER_DIR / "loading_metrics.json").read_text(encoding="utf-8"))

    p1 = build_01_combat(bm, am)
    p2 = build_02_avatars_companion(bm, am)
    p3 = BASE / "03_6张节点场景图总览.png"
    if not p3.is_file():
        raise FileNotFoundError(f"Missing overview sheet: {p3}")
    p4 = build_04_node_screens()
    p5 = build_05_reward_map(bm, am)
    p6 = build_06_loading(bl, al)

    for p in (p1, p2, p3, p4, p5, p6):
        with Image.open(p) as im:
            print(f"[COLLAGE] {p.name:36s} {im.size[0]}x{im.size[1]}  ({p.stat().st_size // 1024}KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
