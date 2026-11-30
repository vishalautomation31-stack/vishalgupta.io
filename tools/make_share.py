"""Link-preview pictures (1200 x 630) for the inner pages, cut from each page's own painting. No new art, no text.

    python tools/make_share.py

Writes assets/share/<page>.jpg. Home keeps assets/og.jpg. Re-run after new art lands.
"""
import json
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
ART = REPO / "assets" / "pages"
OUT = REPO / "assets" / "share"
W, H = 1200, 630


def cut(im, cx, cy, width):
    """A 1200 x 630 window of the painting centred at (cx, cy) in fractions, `width` of the painting wide."""
    iw, ih = im.size
    w = width * iw
    h = w * H / W
    x0 = min(max(0, cx * iw - w / 2), iw - w)
    y0 = min(max(0, cy * ih - h / 2), ih - h)
    return im.crop((round(x0), round(y0), round(x0 + w), round(y0 + h))).resize((W, H), Image.LANCZOS)


def save(page, im):
    OUT.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(OUT / f"{page}.jpg", quality=84, optimize=True, progressive=True)
    print(f"{page}: assets/share/{page}.jpg")


def fixed():
    # the city at dusk with every window lit: the page's last frame
    save("fixed", cut(Image.open(ART / "fixed" / "lit.jpg"), 0.5, 0.42, 0.92))


def writing():
    # the desk with the lamp on
    g = json.loads((ART / "writing" / "geometry.json").read_text(encoding="utf-8"))
    nb = g["notebook"]
    save("writing", cut(Image.open(ART / "writing" / "lit.jpg"), 0.55, nb["y"] - 0.03, 0.9))


def resources():
    shelf = Image.open(ART / "resources" / "shelf.jpg").convert("RGBA")
    for name in ("booklet", "kit", "magnifier"):
        shelf.alpha_composite(Image.open(ART / "resources" / f"{name}.webp").convert("RGBA").resize(shelf.size, Image.LANCZOS))
    save("resources", cut(shelf, 0.5, 0.5, 1.0))


def about():
    # the window on the wall, looking out at Geneva: frame over the first place of the panorama
    frame = Image.open(ART / "about" / "frame.webp").convert("RGBA")
    pano = Image.open(ART / "about" / "panorama.jpg").convert("RGBA")
    places = json.loads((ART / "about" / "geometry.json").read_text(encoding="utf-8"))["places"]
    view = pano.crop((0, 0, pano.width // places, pano.height)).resize(frame.size, Image.LANCZOS)
    wall = Image.new("RGBA", (round(frame.width * 1.9), frame.height), (150, 142, 181, 255))
    x = (wall.width - frame.width) // 2
    wall.alpha_composite(view, (x, 0))
    wall.alpha_composite(frame, (x, 0))
    save("about", cut(wall, 0.5, 0.46, frame.width / wall.width * 0.98))


if __name__ == "__main__":
    for step in (fixed, writing, resources, about):
        step()
