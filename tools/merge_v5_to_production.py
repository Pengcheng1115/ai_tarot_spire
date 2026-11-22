#!/usr/bin/env python3
"""
v5 Plan III -> Production Merger (0 extra Vertex cost, non-destructive backup).
Runs in SYSTEM python (uses PIL + numpy).
1. Adopts deepseek_c12 (attempt2 from raw_v5_43/rejected/v5_43_deepseek_c12_rej_attempt2.png)
   -> copies to raw_v5_43/v5_43_deepseek_c12.png
   -> processes non-destructive 4:3 800x600 PNG + 480x360 WebP
   -> updates v5_plan3_generation_report.json cleanly
2. Moves old non-underscore *.webp from prototype/public/assets/cards/ to _trash/legacy_cards_backup_20261121/
   (preserves all 8 _arcana_*.webp)
3. Populates 193 playable cards into prototype/public/assets/cards/<id>.webp
   (20 from cards_v5_test/v5_<id>.webp + 173 from cards_v5_43/v5_43_<id>.webp)
4. Populates 10 Major Arcana gallery cards into prototype/public/assets/arcana/<major>.webp
5. Verifies exact counts and (480, 360) dimensions via PIL.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA_DIR = ROOT / "data"
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
RAW_43 = V5_DIR / "raw_v5_43"
ASSETS_43 = V5_DIR / "assets_v5_43"
WEBP_43 = ROOT / "prototype" / "public" / "assets" / "cards_v5_43"
WEBP_B1 = ROOT / "prototype" / "public" / "assets" / "cards_v5_test"
REPORT_PATH = V5_DIR / "v5_plan3_generation_report.json"

FORMAL_CARDS_DIR = ROOT / "prototype" / "public" / "assets" / "cards"
FORMAL_ARCANA_DIR = ROOT / "prototype" / "public" / "assets" / "arcana"
BACKUP_DIR = ROOT / "_trash" / "legacy_cards_backup_20261121"

MASTER_W, MASTER_H = 800, 600
WEBP_W, WEBP_H = 480, 360

BATCH1_20_IDS = frozenset({
    "cup_01", "cup_05", "cup_03", "cup_queen",
    "wand_01", "wand_03", "wand_06", "wand_queen",
    "coin_01", "coin_08", "coin_03", "coin_king",
    "chatgpt_c08", "claude_c08", "gemini_c08",
    "legend_chariot", "legend_death",
    "claude_c01", "gemini_c01", "qwen_c01",
})

MAJOR_ARCANA_IDS = (
    "major_00_fool",
    "major_02_priestess",
    "major_03_empress",
    "major_05_hierophant",
    "major_09_hermit",
    "major_12_hanged",
    "major_14_temperance",
    "major_19_sun",
    "major_20_judgment",
    "major_21_world",
)


def subtle_woodcut_obsidian_pull(im: Image.Image) -> Image.Image:
    """Light shadow-floor pull toward #090a10 for A-tier woodcut only; zero bottom fade."""
    arr = np.asarray(im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    weight = np.clip((24.0 - luma) / 24.0, 0.0, 1.0) * 0.45
    target = np.array([9.0, 10.0, 16.0], dtype=np.float32)
    out = arr * (1.0 - weight[:, :, None]) + target[None, None, :] * weight[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def adopt_deepseek_c12() -> None:
    rej_src = RAW_43 / "rejected" / "v5_43_deepseek_c12_rej_attempt2.png"
    if not rej_src.is_file():
        raise FileNotFoundError(f"Missing deepseek_c12 attempt2 source: {rej_src}")

    raw_dst = RAW_43 / "v5_43_deepseek_c12.png"
    if not raw_dst.is_file():
        shutil.copy2(rej_src, raw_dst)
        print(f"[ADOPT] Copied {rej_src.name} -> {raw_dst.name}")
    else:
        print(f"[ADOPT] {raw_dst.name} already exists, keeping existing file.")

    src = Image.open(raw_dst).convert("RGB")
    master = ImageOps.fit(src, (MASTER_W, MASTER_H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.48))
    master = subtle_woodcut_obsidian_pull(master)

    ASSETS_43.mkdir(parents=True, exist_ok=True)
    WEBP_43.mkdir(parents=True, exist_ok=True)
    out_png = ASSETS_43 / "v5_43_deepseek_c12.png"
    out_webp = WEBP_43 / "v5_43_deepseek_c12.webp"
    master.save(out_png, format="PNG")
    master.resize((WEBP_W, WEBP_H), Image.Resampling.LANCZOS).save(
        out_webp, format="WEBP", quality=92, method=6
    )
    print(f"[POST] deepseek_c12 -> {out_png.name} (800x600) & {out_webp.name} (480x360)")

    # Update v5_plan3_generation_report.json cleanly preserving exact spent_usd
    rep = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    found = False
    for rec in rep.get("results", []):
        if rec.get("card_id") == "deepseek_c12":
            rec["status"] = "adopted_manual_attempt2"
            rec["path"] = str(raw_dst)
            rec["bytes"] = raw_dst.stat().st_size
            found = True
            break
    if not found:
        raise RuntimeError("deepseek_c12 record missing in v5_plan3_generation_report.json")

    rep["cards_generated"] = 183
    rep["cards_qa_failed"] = 0
    rep["cards_remaining_ungenerated"] = 0
    rep["qa_failed_cards"] = []
    if "B6" in rep.get("batch_stats", {}):
        rep["batch_stats"]["B6"]["generated"] = 30
        rep["batch_stats"]["B6"]["qa_failed"] = 0
    REPORT_PATH.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[REPORT] Updated {REPORT_PATH.name}: cards_generated=183, cards_qa_failed=0, spent_usd={rep.get('spent_usd')}")


def backup_legacy_cards() -> int:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    FORMAL_CARDS_DIR.mkdir(parents=True, exist_ok=True)
    moved = 0
    for f in sorted(FORMAL_CARDS_DIR.glob("*.webp")):
        if f.name.startswith("_"):
            continue
        dst = BACKUP_DIR / f.name
        if not dst.exists():
            shutil.move(str(f), str(dst))
        else:
            # Backup already contains this filename; move only if different or store under subdir
            alt = BACKUP_DIR / f"{f.stem}_replaced{f.suffix}"
            if not alt.exists():
                shutil.move(str(f), str(alt))
            else:
                raise FileExistsError(f"Backup conflict for {f.name} in {BACKUP_DIR}")
        moved += 1
    print(f"[BACKUP] Moved {moved} legacy non-underscore WebP files to {BACKUP_DIR}")
    return moved


def load_all_193_ids() -> list[str]:
    pub = json.loads((DATA_DIR / "cards_public.json").read_text(encoding="utf-8"))
    misc = json.loads((DATA_DIR / "cards_misc.json").read_text(encoding="utf-8"))
    ids: list[str] = [c["id"] for c in pub] + [c["id"] for c in misc]
    for cp in sorted((DATA_DIR / "characters").glob("*.json")):
        cd = json.loads(cp.read_text(encoding="utf-8"))
        ids.extend(c["id"] for c in cd["cards"])
    assert len(ids) == 193 and len(set(ids)) == 193, f"Expected 193 unique playable IDs, got {len(ids)} / {len(set(ids))}"
    return sorted(ids)


def populate_formal_assets(ids_193: list[str]) -> None:
    FORMAL_CARDS_DIR.mkdir(parents=True, exist_ok=True)
    FORMAL_ARCANA_DIR.mkdir(parents=True, exist_ok=True)

    b1_cnt = 0
    b43_cnt = 0
    for cid in ids_193:
        if cid in BATCH1_20_IDS:
            src = WEBP_B1 / f"v5_{cid}.webp"
            b1_cnt += 1
        else:
            src = WEBP_43 / f"v5_43_{cid}.webp"
            b43_cnt += 1
        if not src.is_file():
            raise FileNotFoundError(f"Missing source WebP for {cid}: {src}")
        dst = FORMAL_CARDS_DIR / f"{cid}.webp"
        shutil.copy2(src, dst)

    print(f"[MERGE] Copied {b1_cnt} batch1 + {b43_cnt} plan3 = {b1_cnt + b43_cnt} cards to {FORMAL_CARDS_DIR}")

    for mid in MAJOR_ARCANA_IDS:
        src = WEBP_43 / f"v5_43_{mid}.webp"
        if not src.is_file():
            raise FileNotFoundError(f"Missing Major Arcana WebP for {mid}: {src}")
        dst = FORMAL_ARCANA_DIR / f"{mid}.webp"
        shutil.copy2(src, dst)

    print(f"[MERGE] Copied {len(MAJOR_ARCANA_IDS)} Major Arcana files to {FORMAL_ARCANA_DIR}")


def verify_formal_assets(ids_193: list[str]) -> None:
    arcana_backplates = sorted(FORMAL_CARDS_DIR.glob("_arcana_*.webp"))
    assert len(arcana_backplates) == 8, f"Expected 8 _arcana_*.webp backplates, found {len(arcana_backplates)}"

    for cid in ids_193:
        p = FORMAL_CARDS_DIR / f"{cid}.webp"
        assert p.is_file(), f"Missing formal card WebP: {p}"
        with Image.open(p) as im:
            assert im.size == (WEBP_W, WEBP_H), f"{p.name} size={im.size} expected={(WEBP_W, WEBP_H)}"

    for mid in MAJOR_ARCANA_IDS:
        p = FORMAL_ARCANA_DIR / f"{mid}.webp"
        assert p.is_file(), f"Missing formal arcana WebP: {p}"
        with Image.open(p) as im:
            assert im.size == (WEBP_W, WEBP_H), f"{p.name} size={im.size} expected={(WEBP_W, WEBP_H)}"

    total_cards_files = len(list(FORMAL_CARDS_DIR.glob("*.webp")))
    assert total_cards_files == 201, f"Expected 201 *.webp (193 cards + 8 backplates), found {total_cards_files}"
    print(f"[VERIFY] OK: {len(ids_193)} cards (480x360) + {len(arcana_backplates)} _arcana backplates + {len(MAJOR_ARCANA_IDS)} arcana gallery (480x360) = 203 new assets verified!")


def main() -> int:
    adopt_deepseek_c12()
    backup_legacy_cards()
    ids_193 = load_all_193_ids()
    populate_formal_assets(ids_193)
    verify_formal_assets(ids_193)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
