"""About's window frame: repaint the thin inner edge of the opening as clean dark wood.

    python tools/clean_frame_edge.py

Codex's frame (window-frame.png) carries stray coloured pixels along the inside edge of the opening; at
phone size they read as a line of specks over the sky. This rewrites a narrow ring around the opening
(about 0.3% of the frame's width) as a solid, slightly darkened wood colour taken from just outside the
ring, so the opening gets a clean inner shadow line. Works on the upscaled master and rewrites
assets/pages/about/frame.webp. Run it after tools/upscale_art.py.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
MASTER = Path(r"C:\Shared Brain\Jobs\2026-10-31-strategy-vishal-personal-site\site-art-upscaled\about\window-frame.png")
OUT = REPO / "assets" / "pages" / "about" / "frame.webp"


def grow(mask: Image.Image, px: int) -> Image.Image:
    """Dilate a binary L mask by about px pixels."""
    out = mask
    while px > 0:
        k = min(px, 7) * 2 + 1
        out = out.filter(ImageFilter.MaxFilter(k))
        px -= (k - 1) // 2
    return out


def main() -> None:
    im = Image.open(MASTER).convert("RGBA")
    w = im.width
    a = np.asarray(im.getchannel("A"))
    hole = Image.fromarray(((a < 8) * 255).astype("uint8"))
    ring_px, src_px = max(4, round(w * 0.003)), max(10, round(w * 0.008))
    ring = np.asarray(grow(hole, ring_px)) > 0
    outer = np.asarray(grow(hole, src_px)) > 0
    hole_b = np.asarray(hole) > 0
    ring_only = ring & ~hole_b                         # the thin edge to repaint
    src = outer & ~ring & (a > 250)                    # solid wood just outside it
    rgba = np.asarray(im).astype(np.float32).copy()
    # wood colour per pixel: blur the solid wood outward over the ring, then darken it a little for an inner shadow
    src_rgb = np.where(src[..., None], rgba[..., :3], 0)
    blur = lambda arr, r: np.asarray(Image.fromarray(arr.astype("uint8")).filter(ImageFilter.GaussianBlur(r)), np.float32)
    num = np.stack([blur(src_rgb[..., c], src_px) for c in range(3)], -1)
    den = blur(src.astype(np.float32) * 255, src_px)[..., None] / 255.0
    wood = num / np.maximum(den, 1e-3) * 0.72
    rgba[ring_only, :3] = wood[ring_only]
    rgba[ring_only, 3] = 255
    out = Image.fromarray(np.clip(rgba, 0, 255).astype("uint8"), "RGBA")
    out.save(MASTER.with_name("window-frame-clean.png"), optimize=True)
    out.resize((2048, round(2048 * out.height / out.width)), Image.LANCZOS).save(OUT, quality=86, method=6)
    print(f"ring {ring_px} px repainted ({int(ring_only.sum())} pixels); wrote {OUT.relative_to(REPO)} and {MASTER.with_name('window-frame-clean.png').name}")


if __name__ == "__main__":
    main()
