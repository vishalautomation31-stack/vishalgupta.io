"""Swap Codex's do-over art (Shared Brain ...\\site-art-redo\\) into assets/pages/ for tools/build.py.

    python tools/prepare_redo_art.py [SRC]

Writing: notebook close-up + page corners. Resources: tighter shelf, tools at shelf scale, hero close-ups.
About: the joined panorama. Prints what it wrote and what it is still waiting for.

After running this, run tools/upscale_art.py: it replaces the image files written here with the 2x upscaled ones.
"""
import json
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Shared Brain\Jobs\2026-10-31-strategy-vishal-personal-site\site-art-redo")
OUT = REPO / "assets" / "pages"
R = (810, 1600, 1710, 2500)   # the notebook region in the 2560 desk painting (prompt-codex-pages-redo.md, A1)


def jpg(src, dst, size, q=84):
    Image.open(src).convert("RGB").resize(size, Image.LANCZOS).save(dst, quality=q, optimize=True, progressive=True)


def webp(src, dst, size):
    Image.open(src).convert("RGBA").resize(size, Image.LANCZOS).save(dst, quality=86, method=6)


def quad(corners, n=2560, inset=0.08):
    """Page corners in close-up px -> fractions, pulled in toward the middle so the text keeps a margin."""
    pts = [(x / n, y / n) for x, y in corners]
    cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
    return [[x + (cx - x) * inset * 2, y + (cy - y) * inset * 2] for x, y in pts]


def writing():
    d, o = SRC / "writing", OUT / "writing"
    jpg(d / "notebook-close.png", o / "notebook.jpg", (2048, 2048))
    for f, dst in (("writing-lit.png", "lit.jpg"), ("writing-ambient.png", "ambient.jpg")):
        if (d / f).exists():                       # Codex may re-export the desk with R restored
            jpg(d / f, o / dst, (1600, 1600))
    pages = json.loads((d / "notebook-pages.json").read_text(encoding="utf-8"))
    safe = (pages.get("text_safe") or {}).get("right")
    right = safe or pages.get("right") or pages.get("right_page") or pages["pages"]["right"]
    corners = right.get("corners", right) if isinstance(right, dict) else right
    corners = [[c["x"], c["y"]] if isinstance(c, dict) else c for c in corners]
    cx = sum(c[0] for c in corners) / 4 / 2560; cy = sum(c[1] for c in corners) / 4 / 2560
    geo = json.loads((o / "geometry.json").read_text(encoding="utf-8"))
    geo.update({"notebook": {"x": R[0] / 2560, "y": R[1] / 2560, "w": (R[2] - R[0]) / 2560, "h": (R[3] - R[1]) / 2560},
                "page": quad(corners, inset=0.02 if safe else 0.08), "focus": [round(cx, 4), round(cy, 4)],
                "zoom": 3.4, "zoomTall": 4.6})
    (o / "geometry.json").write_text(json.dumps(geo, indent=1), encoding="utf-8")
    print("writing: notebook close-up and right page placed")


def resources():
    d, o = SRC / "resources", OUT / "resources"
    W, H = Image.open(d / "shelf-close-bg.png").size
    jpg(d / "shelf-close-bg.png", o / "shelf.jpg", (1920, round(1920 * H / W)))
    boxes = json.loads((d / "shelf-close.json").read_text(encoding="utf-8"))
    objs = {}
    for name in ("booklet", "kit", "magnifier"):
        webp(d / f"obj-{name}-shelf.png", o / f"{name}.webp", (1920, round(1920 * H / W)))
        webp(d / f"obj-{name}-hero.png", o / f"{name}-hero.webp", (1536, 1536))
        x0, y0, x1, y1 = Image.open(d / f"obj-{name}-shelf.png").getbbox()
        objs[name] = {"cx": (x0 + x1) / 2 / W, "cy": (y0 + y1) / 2 / H, "w": (x1 - x0) / W}
        hx0, _, hx1, _ = Image.open(d / f"obj-{name}-hero.png").getbbox()
        objs[name]["fill"] = (hx1 - hx0) / Image.open(d / f"obj-{name}-hero.png").width
    fill = sum(v["fill"] for v in objs.values()) / 3
    (o / "geometry.json").write_text(json.dumps({"aspect": H / W, "objects": objs, "overview": {"u": 0.5, "v": 0.5},
                                                 "heroFill": round(fill, 3)}, indent=1), encoding="utf-8")
    print(f"resources: shelf and three tools; hero fill {fill:.2f} (boxes file read: {bool(boxes)})")


def about():
    d, o = SRC / "about", OUT / "about"
    jpg(d / "panorama.png", o / "panorama.jpg", (6400, 1600), q=80)
    geo = json.loads((o / "geometry.json").read_text(encoding="utf-8"))
    tints = geo["tints"]
    if isinstance(tints, dict):
        tints = [tints[k] for k in ("geneva", "egypt", "india", "old-city")]
    geo.update({"places": 4, "tints": tints, "fit": {"w": 0.82, "h": 0.9}})
    (o / "geometry.json").write_text(json.dumps(geo, indent=1), encoding="utf-8")
    print("about: panorama in")


if __name__ == "__main__":
    for step in (writing, resources, about):
        try:
            step()
        except FileNotFoundError as e:
            print(f"{step.__name__}: waiting for {Path(e.filename).name}")
