"""Blue-grey dusk: take the violet wash out of the paintings (his pick, 8 Dec 2026 dialog).

The paintings were lit with violet shadows; three cold readers read that as borrowed "AI violet".
This turns the violet-to-pink band (235 to 345 degrees, fading to nothing at 215 and 5) toward
slate blue at the same lightness, blending in RGB so no hue passes through magenta. True blues
(Geneva's lake, the sky) and the warm lamp and wood colours are left alone. Nothing is generated.

Runs once: it writes assets/.regraded-dusk and refuses to run again, because a second pass would
shift colours twice. The violet originals stay in git history (commit 6f12caf and earlier).

Usage: python tools/regrade_dusk.py            regrade every painting in place
       python tools/regrade_dusk.py --colour #968eb5   print the regraded value of one colour
       python tools/regrade_dusk.py --wall      only (re)make the About wall tile from frame.webp
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
A = REPO / "assets"
MARK = A / ".regraded-dusk"

TARGET, KEEP_S, V_FAC = 214.0, 0.50, 0.97
CENTRE, FULL, FADE = 290.0, 55.0, 75.0

FILES = (
    [f"P{i}.jpg" for i in range(1, 6)] + [f"P{i}-m.jpg" for i in range(1, 6)] + ["og.jpg"]
    + ["pages/about/panorama.jpg", "pages/about/frame.webp"]
    + ["pages/fixed/" + n for n in ("dark.jpg", "dark-1280.jpg", "lit.jpg", "lit-1280.jpg")]
    + ["pages/resources/" + n for n in ("shelf.jpg", "booklet.webp", "booklet-hero.webp", "kit.webp",
                                         "kit-hero.webp", "magnifier.webp", "magnifier-hero.webp")]
    + ["pages/writing/" + n for n in ("ambient.jpg", "lit.jpg", "notebook.jpg")]
)


def regrade_rgb(rgb):
    """rgb: uint8 array (h, w, 3). Returns the regraded uint8 array."""
    hsv = np.asarray(Image.fromarray(rgb, "RGB").convert("HSV")).astype(np.float32)
    h = hsv[..., 0] * 360.0 / 255.0
    s = hsv[..., 1] / 255.0
    v = hsv[..., 2] / 255.0
    d = np.abs(((h - CENTRE + 180.0) % 360.0) - 180.0)
    w = np.clip((FADE - d) / (FADE - FULL), 0.0, 1.0) * np.clip((s - 0.02) / 0.06, 0.0, 1.0)
    hsv_t = np.stack([np.full_like(h, TARGET) * 255.0 / 360.0, s * KEEP_S * 255.0,
                      np.clip(v * V_FAC, 0.0, 1.0) * 255.0], axis=2)
    t = np.asarray(Image.fromarray(hsv_t.round().clip(0, 255).astype(np.uint8), "HSV").convert("RGB")).astype(np.float32)
    out = rgb.astype(np.float32) * (1.0 - w[..., None]) + t * w[..., None]
    return out.round().clip(0, 255).astype(np.uint8)


def colour(hexcode):
    c = np.array([[[int(hexcode[i:i + 2], 16) for i in (1, 3, 5)]]], dtype=np.uint8)
    r = regrade_rgb(c)[0, 0]
    return "#%02x%02x%02x" % tuple(int(x) for x in r)


def do_file(rel):
    p = A / rel
    im = Image.open(p)
    if im.mode == "RGBA":
        arr = np.asarray(im)
        rgb = regrade_rgb(np.ascontiguousarray(arr[..., :3]))
        out = Image.fromarray(np.dstack([rgb, arr[..., 3]]), "RGBA")
    else:
        out = Image.fromarray(regrade_rgb(np.asarray(im.convert("RGB"))), "RGB")
    before = p.stat().st_size
    if p.suffix == ".webp":
        out.save(p, "WEBP", quality=90, method=6)
    else:
        out.save(p, "JPEG", quality=86, optimize=True, progressive=True)
    print(f"{rel}: {before // 1024} KB -> {p.stat().st_size // 1024} KB")


def wall():
    """About: the stage showed a flat lavender fill beside the window on wide screens (8 Dec audit).
    This cuts the plain wall from the left edge of frame.webp and mirrors it into a tile that repeats
    sideways without a seam, so the wall carries on past the painting instead of a flat panel."""
    fr = Image.open(A / "pages/about/frame.webp").convert("RGB")
    w, h = fr.size
    strip = fr.crop((0, 0, int(w * 0.10), h))
    tile = Image.new("RGB", (strip.width * 2, h))
    tile.paste(strip, (0, 0))
    tile.paste(strip.transpose(Image.FLIP_LEFT_RIGHT), (strip.width, 0))
    tile = tile.resize((tile.width // 2, h // 2), Image.LANCZOS)
    tile.save(A / "pages/about/wall.jpg", "JPEG", quality=84, optimize=True, progressive=True)
    print("pages/about/wall.jpg", tile.size)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--colour":
        for c in sys.argv[2:]:
            print(c, "->", colour(c))
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "--wall":
        wall()
        sys.exit(0)
    if MARK.exists():
        sys.exit("Already regraded (assets/.regraded-dusk). Restore the originals from git before running again.")
    for rel in FILES:
        do_file(rel)
    wall()
    MARK.write_text("Blue-grey dusk regrade applied 2026-12-08 by tools/regrade_dusk.py\n", encoding="utf-8")
