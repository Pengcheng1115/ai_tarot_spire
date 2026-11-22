#!/usr/bin/env python3
"""
Preprocess RWS 1909 reference images to mask out suit-object arrays (Hard Rule #2)
before sending to Vertex AI, preserving only character posture, emotion, and setting.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
REFS_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "refs"


def mask_swords_09() -> Path:
    src = RWS_RAW / "Swords09.png"
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8).copy()
    h, w, _ = arr.shape

    obs = np.array([9, 10, 16], dtype=np.uint8)

    # 1. Strip white paper margin & top Roman border
    pad_x = int(w * 0.055)
    pad_top = int(h * 0.045)
    pad_bot = int(h * 0.045)
    arr[:pad_top, :] = obs
    arr[h - pad_bot :, :] = obs
    arr[:, :pad_x] = obs
    arr[:, w - pad_x :] = obs

    # 2. Mask top wall completely above the bowed figure's head (y < 44.5% of height)
    top_cut = int(h * 0.445)
    arr[:top_cut, :] = obs

    # 3. Mask out ALL horizontal blade traces/outlines in y = 44.5%..63.5%
    # Keep only the seated sleeper (white nightshirt, warm skin/hair) against pure #090a10 obsidian void.
    y0, y1 = top_cut, int(h * 0.635)
    band = arr[y0:y1, :, :]
    r = band[:, :, 0].astype(np.int16)
    g = band[:, :, 1].astype(np.int16)
    b = band[:, :, 2].astype(np.int16)
    xx = np.arange(w)[None, :]
    yy = np.arange(y0, y1)[:, None]
    warm_skin_or_hair = (r - b > 22) & (r > 70)
    bright_shirt = (r > 155) & (g > 150) & (b > 140) & (b - r < 8)
    is_sleeper_core = (xx >= int(w * 0.36)) & (xx <= int(w * 0.74)) & (warm_skin_or_hair | bright_shirt)
    # Dilate keeper mask slightly so black ink contour lines around the sleeper remain crisp
    from PIL import ImageFilter
    keep_img = Image.fromarray((is_sleeper_core.astype(np.uint8) * 255), mode="L").filter(ImageFilter.MaxFilter(11))
    keep_mask = np.asarray(keep_img) > 0
    # Preserve pillow bottom corner around y > 0.60*h on left
    keep_mask |= (yy >= int(h * 0.60)) & (xx < int(w * 0.36))
    band[~keep_mask] = obs
    arr[y0:y1, :, :] = band

    REFS_DIR.mkdir(parents=True, exist_ok=True)
    out = REFS_DIR / "v5_ref_sword_09_masked.png"
    Image.fromarray(arr, mode="RGB").save(out, format="PNG")
    print(f"[OK] Masked Swords09 ref saved: {out} ({w}x{h})")
    return out


def mask_swords_04() -> Path:
    """Mask out the 3 vertical hanging wall swords box (upper right) and lower slab horizontal sword on Swords04."""
    src = RWS_RAW / "Swords04.png"
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8).copy()
    h, w, _ = arr.shape

    obs = np.array([9, 10, 16], dtype=np.uint8)

    # 1. Strip white paper margin & Roman IV top edge
    arr[: int(h * 0.045), :] = obs
    arr[int(h * 0.955) :, :] = obs
    arr[:, : int(w * 0.055)] = obs
    arr[:, int(w * 0.945) :] = obs

    # 2. Wipe upper-right rectangular box containing the 3 vertical swords (x >= 38%, y <= 55.5%)
    arr[: int(h * 0.555), int(w * 0.38) :] = obs

    # 3. Also darken lower slab sword graphic (y >= 80%) softly so only empty carved stone slab remains for new bas-relief
    arr[int(h * 0.805) :, :] = obs

    REFS_DIR.mkdir(parents=True, exist_ok=True)
    out = REFS_DIR / "v5_ref_sword_04_masked.png"
    Image.fromarray(arr, mode="RGB").save(out, format="PNG")
    print(f"[OK] Masked Swords04 ref saved: {out} ({w}x{h})")
    return out


if __name__ == "__main__":
    mask_swords_09()
    mask_swords_04()
