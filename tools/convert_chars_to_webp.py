#!/usr/bin/env python3
"""
Convert prototype/public/assets/chars/*.png to WebP (quality=90, method=6),
after archiving originals to 美术母版/_archive_build_cleanup/chars_png_backup_20261123/
and verifying byte-for-byte SHA256 integrity.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
CHARS_DIR = ROOT / "prototype" / "public" / "assets" / "chars"
BACKUP_DIR = ROOT / "美术母版" / "_archive_build_cleanup" / "chars_png_backup_20261123"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    pngs = sorted(CHARS_DIR.glob("*.png"))
    if not pngs:
        raise FileNotFoundError(f"No PNG files found in {CHARS_DIR}")

    manifest: dict[str, dict[str, object]] = {}
    total_before = 0
    total_after = 0

    for src in pngs:
        src_hash = sha256_of(src)
        bak = BACKUP_DIR / src.name
        shutil.copy2(src, bak)
        bak_hash = sha256_of(bak)
        if bak_hash != src_hash:
            raise RuntimeError(f"Backup SHA256 mismatch for {src.name}: {bak_hash} != {src_hash}")

        dst = CHARS_DIR / f"{src.stem}.webp"
        with Image.open(src) as im:
            im.save(dst, "WEBP", quality=90, method=6)

        src_sz = src.stat().st_size
        dst_sz = dst.stat().st_size
        total_before += src_sz
        total_after += dst_sz
        manifest[src.stem] = {
            "png_name": src.name,
            "png_bytes": src_sz,
            "png_sha256": src_hash,
            "backup_path": str(bak),
            "webp_name": dst.name,
            "webp_bytes": dst_sz,
        }
        print(
            f"[CHAR->WEBP] {src.name:14s} {src_sz // 1024:4d}KB -> {dst.name:15s} {dst_sz // 1024:3d}KB  sha256={src_hash[:12]}..."
        )

    (BACKUP_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    pct = (1.0 - total_after / total_before) * 100.0 if total_before else 0.0
    print(
        f"[SUMMARY] count={len(pngs)}  before={total_before / 1024:.1f}KB -> after={total_after / 1024:.1f}KB  (-{pct:.1f}%)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
