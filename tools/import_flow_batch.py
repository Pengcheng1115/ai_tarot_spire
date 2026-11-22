#!/usr/bin/env python3
"""
Batch importer for Google Flow character woodcut raw outputs -> Variant alpha (600x856 PNG) & prototype WebP (450x642).

Supports:
  - --raw-dir       Directory containing raw_<card_id>.png (defaults to 美术母版/卡牌风格方案_v3/raw)
  - --assets-dir    Output directory for v3a_<card_id>.png (600x856)
  - --webp-dir      Output directory for <card_id>.webp (450x642)
  - --sync-registry Scan --webp-dir/*.webp (excluding _arcana_*) and update COMPLETED_CARD_ART_IDS in card_art_registry.ts
  - --dry-run       Inspect planned conversions and registry sync without writing any files
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA_DIR = ROOT / "data"
DEFAULT_RAW_DIR = ROOT / "美术母版" / "卡牌风格方案_v3" / "raw"
DEFAULT_ASSETS_DIR = ROOT / "美术母版" / "卡牌风格方案_v3" / "assets"
DEFAULT_WEBP_DIR = ROOT / "prototype" / "public" / "assets" / "cards"
DEFAULT_REGISTRY_PATH = ROOT / "prototype" / "src" / "engine" / "card_art_registry.ts"

CW, CH = 600, 856
WW, WH = 450, 642
OBS = (8, 9, 14)

SUIT_TINTS: dict[str, tuple[int, int, int]] = {
    "sword": (124, 212, 239),
    "cup": (130, 224, 255),
    "wand": (239, 160, 94),
    "coin": (244, 198, 128),
    "none": (236, 208, 132),
}

LEGACY_RAW_ALIASES: dict[str, str] = {
    "grok_c01_axe": "grok_c01",
    "deepseek_c01_tail": "deepseek_c01",
    "deepseek_c08_hope": "deepseek_c08",
}


def load_cards_index(data_dir: Path) -> dict[str, dict]:
    """Load all card definitions keyed by card_id from public, misc, and character JSON files."""
    index: dict[str, dict] = {}
    for filename in ("cards_public.json", "cards_misc.json"):
        path = data_dir / filename
        if path.is_file():
            for card in json.loads(path.read_text(encoding="utf-8")):
                index[card["id"]] = card
    char_dir = data_dir / "characters"
    if char_dir.is_dir():
        for path in sorted(char_dir.glob("*.json")):
            ch = json.loads(path.read_text(encoding="utf-8"))
            for card in ch.get("cards", []):
                if not card.get("owner"):
                    card["owner"] = ch["id"]
                index[card["id"]] = card
    return index


def resolve_card_id_from_raw(raw_path: Path, cards_index: dict[str, dict]) -> str | None:
    """Resolve raw_<card_id>.png (or known legacy alias) to a valid card ID."""
    stem = raw_path.stem
    if not stem.startswith("raw_"):
        return None
    candidate = stem[4:]
    if candidate in cards_index:
        return candidate
    if candidate in LEGACY_RAW_ALIASES and LEGACY_RAW_ALIASES[candidate] in cards_index:
        return LEGACY_RAW_ALIASES[candidate]
    # Support optional descriptive suffix raw_<card_id>_<tag>.png via longest prefix match
    best: str | None = None
    for cid in cards_index:
        if candidate.startswith(f"{cid}_"):
            if best is None or len(cid) > len(best):
                best = cid
    return best


def bottom_obsidian_fade(im: Image.Image, fade_start: float = 0.71, fade_end: float = 0.86) -> Image.Image:
    """Apply smooth bottom fade into #08090e so Layout 1A rule text sits cleanly without hard boxes."""
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    h, _, _ = arr.shape
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - fade_start) / max(1e-4, fade_end - fade_start), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    target = np.array([OBS[0], OBS[1], OBS[2]], dtype=np.float32)
    arr[..., :3] = arr[..., :3] * (1.0 - t[..., None]) + target * t[..., None]
    arr[..., 3] = 255.0
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def harmonize_woodcut_dark(
    im: Image.Image,
    suit_tint: tuple[int, int, int],
    spark_seed: int | None = None,
) -> Image.Image:
    """Pull near-black floor cleanly toward #090a10 and apply subtle top/side vignette + bottom obsidian fade."""
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    h, w, _ = arr.shape
    rgb = arr[..., :3]
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0

    dark_t = np.clip((0.14 - lum) / 0.14, 0.0, 1.0)
    target_obs = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    rgb = rgb * (1.0 - dark_t[..., None] * 0.65) + target_obs * (dark_t[..., None] * 0.65)

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    top_vig = np.clip((0.075 - yy) / 0.075, 0.0, 1.0) * 0.36
    side_vig = np.clip((np.abs(xx - 0.5) - 0.44) / 0.06, 0.0, 1.0) * 0.32
    vig = np.clip(top_vig + side_vig, 0.0, 0.45)
    rgb = rgb * (1.0 - vig[..., None]) + target_obs * vig[..., None]

    arr[..., :3] = np.clip(rgb, 0.0, 255.0)
    out = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    out = bottom_obsidian_fade(out, fade_start=0.71, fade_end=0.86)

    if spark_seed is not None:
        rng = np.random.default_rng(spark_seed)
        sp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sp)
        for _ in range(28):
            sx = int(rng.integers(24, w - 24))
            sy = int(rng.integers(45, int(h * 0.68)))
            r = int(rng.integers(1, 3))
            alpha = int(rng.integers(110, 210))
            col = (*suit_tint, alpha)
            if r >= 2:
                sd.line([(sx - r - 2, sy), (sx + r + 2, sy)], fill=col, width=1)
                sd.line([(sx, sy - r - 2), (sx, sy + r + 2)], fill=col, width=1)
            else:
                sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
        out = Image.alpha_composite(out, sp)

    return out


def cover_crop_to_master(im: Image.Image) -> Image.Image:
    """Cleanly trim any tiny outer paper margin and cover-crop to exact 600:856 card aspect ratio."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    target_ratio = CW / CH
    src_ratio = w / h

    if abs(src_ratio - target_ratio) < 1e-3:
        cropped = rgba
    elif src_ratio > target_ratio:
        crop_w = int(round(h * target_ratio))
        x0 = max(0, (w - crop_w) // 2)
        cropped = rgba.crop((x0, 0, x0 + crop_w, h))
    else:
        crop_h = int(round(w / target_ratio))
        # Bias slightly toward top so upper focal art is preserved above the bottom fade
        y0 = max(0, int(round((h - crop_h) * 0.25)))
        cropped = rgba.crop((0, y0, w, y0 + crop_h))

    return cropped.resize((CW, CH), Image.Resampling.LANCZOS)


def process_raw_image(raw_path: Path, suit: str) -> Image.Image:
    """Convert raw Flow image into 600x856 Variant alpha master."""
    im = Image.open(raw_path)
    master = cover_crop_to_master(im)
    tint = SUIT_TINTS.get(suit, SUIT_TINTS["none"])
    return harmonize_woodcut_dark(master, suit_tint=tint, spark_seed=None)


def sync_registry_file(webp_dir: Path, registry_path: Path, dry_run: bool = False) -> list[str]:
    """Scan webp_dir for <id>.webp (excluding _arcana_*) and update COMPLETED_CARD_ART_IDS in card_art_registry.ts."""
    if webp_dir.is_dir():
        ids = sorted(
            p.stem
            for p in webp_dir.glob("*.webp")
            if not p.stem.startswith("_arcana_")
        )
    else:
        ids = []

    items_block = "\n".join(f"  '{cid}'," for cid in ids)
    new_set_stmt = (
        "export const COMPLETED_CARD_ART_IDS: ReadonlySet<string> = new Set([\n"
        + (f"{items_block}\n" if items_block else "")
        + "]);"
    )

    if registry_path.is_file():
        existing = registry_path.read_text(encoding="utf-8")
        pattern = re.compile(
            r"export const COMPLETED_CARD_ART_IDS(?:\s*:\s*[^=]+)?\s*=\s*new Set\(\[[\s\S]*?\]\);",
            re.MULTILINE,
        )
        if pattern.search(existing):
            updated = pattern.sub(new_set_stmt, existing, count=1)
        else:
            updated = f"{new_set_stmt}\n\n{existing}"
    else:
        updated = (
            "// 卡面美术注册表：列出所有已定稿并落盘到 public/assets/cards/<id>.webp 的卡面 ID\n"
            "// 待绘角色卡按 def.owner 诚实回退至 _arcana_<owner>.webp 低对比暗金蚀刻底板\n\n"
            f"{new_set_stmt}\n\n"
            "export interface CardArtInfo {\n"
            "  src: string;\n"
            "  isArcanaPending: boolean;\n"
            "}\n\n"
            "export function resolveCardArt(id: string, owner: string | null): CardArtInfo {\n"
            "  if (COMPLETED_CARD_ART_IDS.has(id)) {\n"
            "    return {\n"
            "      src: `./assets/cards/${id}.webp`,\n"
            "      isArcanaPending: false,\n"
            "    };\n"
            "  }\n"
            "  if (owner) {\n"
            "    return {\n"
            "      src: `./assets/cards/_arcana_${owner}.webp`,\n"
            "      isArcanaPending: true,\n"
            "    };\n"
            "  }\n"
            "  return {\n"
            "    src: '',\n"
            "    isArcanaPending: true,\n"
            "  };\n"
            "}\n"
        )

    if not dry_run:
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        registry_path.write_text(updated, encoding="utf-8")

    return ids


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="将 Google Flow 产出的 raw_<card_id>.png 批量转为版 α 600x856 PNG 与 450x642 WebP，并可同步 card_art_registry.ts。",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="待入库的 Flow 原图目录（扫描 raw_<card_id>.png，默认: 美术母版/卡牌风格方案_v3/raw）",
    )
    parser.add_argument(
        "--assets-dir",
        type=Path,
        default=DEFAULT_ASSETS_DIR,
        help="版 α 母版图输出目录（默认: 美术母版/卡牌风格方案_v3/assets）",
    )
    parser.add_argument(
        "--webp-dir",
        type=Path,
        default=DEFAULT_WEBP_DIR,
        help="实机 WebP 卡图输出目录（默认: prototype/public/assets/cards）",
    )
    parser.add_argument(
        "--registry-path",
        type=Path,
        default=DEFAULT_REGISTRY_PATH,
        help="card_art_registry.ts 路径（默认: prototype/src/engine/card_art_registry.ts）",
    )
    parser.add_argument(
        "--card-ids",
        nargs="*",
        default=None,
        help="可选仅处理指定卡牌 ID（如 grok_c08 deepseek_c02）",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="覆盖已存在的 v3a_<card_id>.png 与 <card_id>.webp",
    )
    parser.add_argument(
        "--webp-quality",
        type=int,
        default=92,
        help="WebP 压缩质量（默认 92）",
    )
    parser.add_argument(
        "--sync-registry",
        action="store_true",
        help="扫描 --webp-dir 现存 *.webp（排除 _arcana_*）写入 card_art_registry.ts",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅预览将转换的卡图与注册表变更，不实际写盘",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    args = parse_args(argv)
    cards_index = load_cards_index(DATA_DIR)
    filter_ids = set(args.card_ids) if args.card_ids else None

    if not args.raw_dir.is_dir():
        print(f"[WARN] raw-dir 不存在: {args.raw_dir}")
        raw_files: list[Path] = []
    else:
        raw_files = sorted(
            p for p in args.raw_dir.iterdir()
            if p.is_file() and p.name.startswith("raw_") and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        )

    converted = 0
    skipped = 0
    unmatched: list[str] = []

    if not args.dry_run:
        args.assets_dir.mkdir(parents=True, exist_ok=True)
        args.webp_dir.mkdir(parents=True, exist_ok=True)

    for raw_path in raw_files:
        card_id = resolve_card_id_from_raw(raw_path, cards_index)
        if not card_id:
            unmatched.append(raw_path.name)
            continue
        if filter_ids is not None and card_id not in filter_ids:
            continue

        out_png = args.assets_dir / f"v3a_{card_id}.png"
        out_webp = args.webp_dir / f"{card_id}.webp"

        if not args.overwrite and (out_webp.is_file() or (out_png.is_file() and out_webp.is_file())):
            skipped += 1
            print(f"[SKIP] {raw_path.name} -> {card_id} (目标已存在)")
            continue

        suit = cards_index[card_id].get("suit", "none")
        if args.dry_run:
            print(f"[DRY-RUN] {raw_path.name} -> {out_png.name} ({CW}x{CH}) & {out_webp.name} ({WW}x{WH}), suit={suit}")
            converted += 1
            continue

        v3a_im = process_raw_image(raw_path, suit=suit)
        v3a_im.save(out_png, format="PNG")
        webp_im = v3a_im.convert("RGB").resize((WW, WH), Image.Resampling.LANCZOS)
        webp_im.save(out_webp, format="WEBP", quality=args.webp_quality, method=6)
        converted += 1
        print(f"[OK] {raw_path.name} -> {out_png.name} ({CW}x{CH}) & {out_webp.name} ({WW}x{WH})")

    if args.sync_registry:
        ids = sync_registry_file(args.webp_dir, args.registry_path, dry_run=args.dry_run)
        prefix = "[DRY-RUN] " if args.dry_run else "[OK] "
        print(f"{prefix}sync-registry: {len(ids)} COMPLETED_CARD_ART_IDS -> {args.registry_path}")

    print(
        f"[SUMMARY] scanned={len(raw_files)}, converted={converted}, skipped={skipped}, unmatched={len(unmatched)}"
    )
    if unmatched:
        print(f"[UNMATCHED] {unmatched}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
