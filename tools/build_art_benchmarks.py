"""Build Step 2 Art Benchmarks (3 internal + 13 external Steam + 3 Rider-Waite 1909 -> 16 candidates sheet).

Strictly saves external reference screenshots ONLY under `美术标杆/候选/` for private visual comparison.
Never copies any external benchmark image into `prototype/` or passes them to image generation.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "美术标杆"
INTERNAL_DIR = BENCH_DIR / "内部标杆"
CANDIDATE_DIR = BENCH_DIR / "候选"
PROTOTYPE_DIR = ROOT / "prototype"

INTERNAL_SOURCES: list[tuple[str, Path, str]] = [
    (
        "内部01_宝剑六_哑光木刻公共牌.png",
        ROOT / "美术母版/卡牌风格方案_v5_分层测试/assets_v5_43/v5_43_sword_06.png",
        "宝剑 6 定稿（粗黑木刻线 + 三色阶平涂 + 场景叙事标杆）",
    ),
    (
        "内部02_DeepSeek大招_亮色二次元特殊牌.png",
        ROOT / "美术母版/卡牌风格方案_v5_分层测试/assets_v5_43/v5_43_deepseek_c08.png",
        "DeepSeek 稀有大招（亮色二次元胸像 >=60% + 四角金纹标杆）",
    ),
    (
        "内部03_正式版193卡_卡面版式与混排.png",
        ROOT / "美术母版/卡牌风格方案_v5_分层测试/captures/2026-11-21_正式版_193全卡合入实机验收图.png",
        "193 卡实机牌桌（杀戮尖塔式框体 + 哑光/镭射混排标杆）",
    ),
]

STEAM_SOURCES: dict[str, int] = {
    "Slay the Spire 2": 2868840,
    "Inscryption": 1092790,
    "Cultist Simulator": 718670,
}

RIDER_WAITE_REFS: list[tuple[str, Path, str]] = [
    (
        "14_rw1909_00_Fool.png",
        ROOT / "美术母版/韦特1909公共领域母版/raw/00_Fool.png",
        "Rider-Waite 1909 · 0 愚者（构图与视觉符号参考）",
    ),
    (
        "15_rw1909_13_Death.png",
        ROOT / "美术母版/韦特1909公共领域母版/raw/13_Death.png",
        "Rider-Waite 1909 · XIII 死神（剪影与留白戏剧性参考）",
    ),
    (
        "16_rw1909_17_Star.png",
        ROOT / "美术母版/韦特1909公共领域母版/raw/17_Star.png",
        "Rider-Waite 1909 · XVII 星星（夜空星象与前景比例参考）",
    ),
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def fetch_json(url: str, retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as err:
            last_err = err
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def download_file(url: str, dst: Path, retries: int = 3) -> None:
    if dst.exists() and dst.stat().st_size > 10_000:
        return
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = resp.read()
            if len(data) < 5_000:
                raise RuntimeError(f"Downloaded payload too small ({len(data)} bytes) for {url}")
            dst.write_bytes(data)
            return
        except Exception as err:
            last_err = err
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to download {url}: {last_err}")


def build_internal_benchmarks() -> list[dict[str, Any]]:
    INTERNAL_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    for name, src, note in INTERNAL_SOURCES:
        if not src.exists():
            raise FileNotFoundError(f"Missing internal benchmark source: {src}")
        dst = INTERNAL_DIR / name
        shutil.copy2(src, dst)
        with Image.open(dst) as img:
            w, h = img.size
        records.append(
            {
                "name": name,
                "path": dst.relative_to(ROOT).as_posix(),
                "source": src.relative_to(ROOT).as_posix(),
                "size": [w, h],
                "note": note,
            }
        )

    # Render 3-up overview sheet
    card_w, card_h = 620, 460
    pad = 24
    header_h = 84
    canvas_w = pad * 4 + card_w * 3
    canvas_h = header_h + pad * 2 + card_h
    sheet = Image.new("RGB", (canvas_w, canvas_h), (12, 14, 19))
    draw = ImageDraw.Draw(sheet)
    title_font = load_font(28, bold=True)
    sub_font = load_font(16)
    label_font = load_font(18, bold=True)
    desc_font = load_font(14)

    draw.text((pad, 16), "《AI 塔罗尖塔》内部标杆总览（来自历史已通过定稿资产）", font=title_font, fill=(238, 212, 148))
    draw.text((pad, 52), "仅作画风/版式锚点对照：左=木刻公共牌，中=二次元特殊大招，右=193 卡混排牌桌", font=sub_font, fill=(176, 185, 198))

    for i, rec in enumerate(records):
        x = pad + i * (card_w + pad)
        y = header_h + pad
        draw.rectangle([x, y, x + card_w, y + card_h], fill=(20, 23, 30), outline=(170, 138, 72), width=2)
        with Image.open(ROOT / rec["path"]) as im:
            rgb = im.convert("RGB")
            fitted = ImageOps.contain(rgb, (card_w - 20, card_h - 84), method=Image.Resampling.LANCZOS)
        ix = x + (card_w - fitted.width) // 2
        iy = y + 12 + (card_h - 84 - fitted.height) // 2
        sheet.paste(fitted, (ix, iy))
        draw.text((x + 12, y + card_h - 62), rec["name"], font=label_font, fill=(242, 224, 174))
        draw.text((x + 12, y + card_h - 34), rec["note"], font=desc_font, fill=(180, 192, 206))

    overview_path = BENCH_DIR / "内部标杆总览.png"
    sheet.save(overview_path, optimize=True)
    return records


def build_candidates(sts_idx: list[int], ins_idx: list[int], cult_idx: list[int]) -> list[dict[str, Any]]:
    CANDIDATE_DIR.mkdir(parents=True, exist_ok=True)
    # Remove previously staged numbered candidates so cleanly refreshed
    for old in CANDIDATE_DIR.iterdir():
        if old.is_file() and old.name[:2].isdigit():
            old.unlink()

    steam_shots: dict[str, list[str]] = {}
    for game, appid in STEAM_SOURCES.items():
        payload = fetch_json(f"https://store.steampowered.com/api/appdetails?appids={appid}")
        entry = payload.get(str(appid), {})
        if not entry.get("success"):
            raise RuntimeError(f"Steam appdetails failed for {game} ({appid})")
        shots = [s["path_full"] for s in entry["data"].get("screenshots", []) if s.get("path_full")]
        steam_shots[game] = shots

    plan_items: list[tuple[int, str, str, str]] = []
    slot = 1
    for j, idx in enumerate(sts_idx, 1):
        shots = steam_shots["Slay the Spire 2"]
        url = shots[idx]
        plan_items.append((slot, f"{slot:02d}_sts2_{j:02d}.jpg", f"杀戮尖塔 2 · 官方图#{idx+1}", url))
        slot += 1
    for j, idx in enumerate(ins_idx, 1):
        shots = steam_shots["Inscryption"]
        url = shots[idx]
        plan_items.append((slot, f"{slot:02d}_inscryption_{j:02d}.jpg", f"Inscryption · 官方图#{idx+1}", url))
        slot += 1
    for j, idx in enumerate(cult_idx, 1):
        shots = steam_shots["Cultist Simulator"]
        url = shots[idx]
        plan_items.append((slot, f"{slot:02d}_cultist_{j:02d}.jpg", f"Cultist Sim · 官方图#{idx+1}", url))
        slot += 1

    records: list[dict[str, Any]] = []
    for num, fname, title, url in plan_items:
        dst = CANDIDATE_DIR / fname
        download_file(url, dst)
        with Image.open(dst) as img:
            w, h = img.size
        records.append(
            {
                "id": f"#{num:02d}",
                "filename": fname,
                "path": dst.relative_to(ROOT).as_posix(),
                "title": title,
                "origin": url,
                "size": [w, h],
            }
        )

    for fname, src, title in RIDER_WAITE_REFS:
        if not src.exists():
            raise FileNotFoundError(f"Missing Rider-Waite reference: {src}")
        dst = CANDIDATE_DIR / fname
        shutil.copy2(src, dst)
        num = int(fname[:2])
        with Image.open(dst) as img:
            w, h = img.size
        records.append(
            {
                "id": f"#{num:02d}",
                "filename": fname,
                "path": dst.relative_to(ROOT).as_posix(),
                "title": title,
                "origin": "Rider-Waite 1909 (Public Domain)",
                "size": [w, h],
            }
        )

    # Guard: confirm NO benchmark leaked into prototype/
    leaked = [p for p in PROTOTYPE_DIR.rglob("*") if "sts2_" in p.name or "inscryption_" in p.name or "cultist_" in p.name]
    if leaked:
        raise RuntimeError(f"Safety check failed: external files found in prototype/: {leaked}")

    # Render 4x4 numbered contact sheet
    cols, rows = 4, 4
    cell_w, cell_h = 620, 412
    pad = 20
    header_h = 92
    canvas_w = pad * (cols + 1) + cell_w * cols
    canvas_h = header_h + pad * (rows + 1) + cell_h * rows
    canvas = Image.new("RGB", (canvas_w, canvas_h), (10, 12, 17))
    draw = ImageDraw.Draw(canvas)

    h1_font = load_font(30, bold=True)
    h2_font = load_font(17)
    badge_font = load_font(22, bold=True)
    cap_font = load_font(16, bold=True)
    sub_font = load_font(13)

    draw.text((pad, 14), "《AI 塔罗尖塔》外部参考标杆 · 16 张编号候选总览图", font=h1_font, fill=(242, 214, 142))
    draw.text(
        (pad, 54),
        "私人视觉标杆对比用（不进游戏、不作为生图输入）｜ 请从中挑选 3~5 张编号并注明想学的维度（布局 / 光影 / 配色 / 比例 / 神秘感）",
        font=h2_font,
        fill=(182, 194, 208),
    )

    img_box_h = 336
    for idx, rec in enumerate(records):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + pad)
        draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(18, 21, 28), outline=(145, 118, 62), width=2)

        with Image.open(ROOT / rec["path"]) as im:
            rgb = im.convert("RGB")
            fitted = ImageOps.contain(rgb, (cell_w - 16, img_box_h), method=Image.Resampling.LANCZOS)
        ix = x + (cell_w - fitted.width) // 2
        iy = y + 8 + (img_box_h - fitted.height) // 2
        canvas.paste(fitted, (ix, iy))

        # High-contrast numbered badge
        bx0, by0, bx1, by1 = x + 12, y + 12, x + 82, y + 48
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=(14, 16, 22), outline=(244, 204, 110), width=2)
        draw.text((bx0 + 12, by0 + 5), rec["id"], font=badge_font, fill=(250, 226, 152))

        draw.text((x + 12, y + img_box_h + 14), rec["title"], font=cap_font, fill=(238, 224, 186))
        draw.text((x + 12, y + img_box_h + 42), f"{rec['filename']}  ({rec['size'][0]}×{rec['size'][1]})", font=sub_font, fill=(145, 158, 175))

    sheet_path = BENCH_DIR / "候选总览.png"
    canvas.save(sheet_path, optimize=True)
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sts", nargs=5, type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument("--ins", nargs=4, type=int, default=[0, 1, 2, 3])
    parser.add_argument("--cult", nargs=4, type=int, default=[0, 1, 2, 3])
    args = parser.parse_args()

    internal = build_internal_benchmarks()
    candidates = build_candidates(args.sts, args.ins, args.cult)

    manifest = {
        "internal": internal,
        "candidates": candidates,
    }
    (BENCH_DIR / "候选清单.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK internal={len(internal)} candidates={len(candidates)}")


if __name__ == "__main__":
    main()
