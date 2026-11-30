"""Turn Codex's page art (Shared Brain ...\\site-art-pages\\) into assets/pages/<page>/ for tools/build.py.

    python tools/prepare_pages_art.py [SRC]

Writes JPG plates (1600 px square, or 1920 x 1080 for the shelf), WebP layers with transparency, and one
geometry.json per page in fractions of the plate. Checks each matched pair (dark/lit, ambient/lit) for
geometry drift and prints the figures.

After running this, run tools/upscale_art.py: it replaces the image files written here with the 2x upscaled ones.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Shared Brain\Jobs\2026-10-31-strategy-vishal-personal-site\site-art-pages")
OUT = REPO / "assets" / "pages"


def rect_list(obj):
    """Accept {"W1": {x,y,w,h}, ...} or [{x,y,w,h}, ...] or {"windows": [...]}; return a list in W1..Wn order."""
    if isinstance(obj, dict) and "windows" in obj:
        obj = obj["windows"]
    if isinstance(obj, dict):
        keys = sorted((k for k in obj if k.upper().startswith("W") and k[1:].isdigit()), key=lambda k: int(k[1:]))
        return [obj[k] for k in keys]
    return list(obj)


def frac(r, W, H):
    if isinstance(r, (list, tuple)):
        x, y, w, h = r
    else:
        x, y, w, h = r["x"], r["y"], r.get("w", r.get("width")), r.get("h", r.get("height"))
    return {"x": x / W, "y": y / H, "w": w / W, "h": h / H}


def jpg(src, dst, size):
    Image.open(src).convert("RGB").resize(size, Image.LANCZOS).save(dst, quality=84, optimize=True, progressive=True)


def webp(src, dst, size):
    Image.open(src).convert("RGBA").resize(size, Image.LANCZOS).save(dst, quality=86, method=6)


def drift(a, b):
    """Mean difference between two plates' edges: matched pairs should share geometry, so edges line up."""
    ea = Image.open(a).convert("L").resize((640, 640)).filter(__import__("PIL.ImageFilter", fromlist=["FIND_EDGES"]).FIND_EDGES)
    eb = Image.open(b).convert("L").resize((640, 640)).filter(__import__("PIL.ImageFilter", fromlist=["FIND_EDGES"]).FIND_EDGES)
    return ImageStat.Stat(ImageChops.difference(ea, eb)).mean[0]


def save(page, geo):
    (OUT / page / "geometry.json").write_text(json.dumps(geo, indent=1), encoding="utf-8")


def fixed():
    d, o = SRC / "fixed", OUT / "fixed"; o.mkdir(parents=True, exist_ok=True)
    W, H = Image.open(d / "fixed-dark.png").size
    jpg(d / "fixed-dark.png", o / "dark.jpg", (2048, 2048)); jpg(d / "fixed-lit.png", o / "lit.jpg", (2048, 2048))
    wins = [frac(r, W, H) for r in rect_list(json.loads((d / "fixed-windows.json").read_text(encoding="utf-8")))][:9]
    xs = [w["x"] for w in wins] + [w["x"] + w["w"] for w in wins]; ys = [w["y"] for w in wins] + [w["y"] + w["h"] for w in wins]
    save("fixed", {"windows": wins, "overview": {"u": (min(xs) + max(xs)) / 2, "v": (min(ys) + max(ys)) / 2}, "zoom": 1.08, "zoomTall": 1.25})
    print(f"fixed: {len(wins)} windows; dark/lit edge drift {drift(d / 'fixed-dark.png', d / 'fixed-lit.png'):.2f}")


def writing():
    d, o = SRC / "writing", OUT / "writing"; o.mkdir(parents=True, exist_ok=True)
    W, H = Image.open(d / "writing-ambient.png").size
    jpg(d / "writing-ambient.png", o / "ambient.jpg", (1600, 1600)); jpg(d / "writing-lit.png", o / "lit.jpg", (1600, 1600))
    rest = json.loads((d / "writing-rest.json").read_text(encoding="utf-8"))
    rest = rest.get("rest") or rest.get("notebook_centre") or rest
    cx, cy = (rest["x"], rest["y"]) if "x" in rest else (rest["cx"], rest["cy"])
    if cx > 1 or cy > 1:
        cx, cy = cx / W, cy / H
    save("writing", {"rest": {"cx": cx, "cy": cy}, "radius": 0.2, "overview": {"u": cx, "v": min(0.62, cy)}})
    print(f"writing: rest at {cx:.3f},{cy:.3f}; ambient/lit edge drift {drift(d / 'writing-ambient.png', d / 'writing-lit.png'):.2f}")


def resources():
    d, o = SRC / "resources", OUT / "resources"; o.mkdir(parents=True, exist_ok=True)
    W, H = Image.open(d / "shelf-bg.png").size
    jpg(d / "shelf-bg.png", o / "shelf.jpg", (1920, round(1920 * H / W)))
    boxes = json.loads((d / "shelf-objects.json").read_text(encoding="utf-8"))
    boxes = boxes.get("objects", boxes)
    objs = {}
    for name in ("booklet", "kit", "magnifier"):
        webp(d / f"obj-{name}.png", o / f"{name}.webp", (1920, round(1920 * H / W)))
        if isinstance(boxes, list):
            box = next(b for b in boxes if name in str(b.get("id", b.get("file", ""))))
        else:
            box = boxes[next(k for k in boxes if name in k)]
        objs[name] = frac(box, W, H)
    save("resources", {"aspect": H / W, "objects": objs, "overview": {"u": 0.5, "v": 0.5}, "zoom": 1.35})
    print(f"resources: {', '.join(objs)}")


def about():
    d, o = SRC / "about", OUT / "about"; o.mkdir(parents=True, exist_ok=True)
    W, H = Image.open(d / "window-frame.png").size
    webp(d / "window-frame.png", o / "frame.webp", (1600, 1600))
    names = {"view-1-geneva.png": "geneva", "view-2-egypt.png": "egypt", "view-3-india.png": "india", "view-4-old-city.png": "old-city"}
    for f, n in names.items():
        jpg(d / f, o / f"{n}.jpg", (1600, 1600))
    g = json.loads((d / "window-geometry.json").read_text(encoding="utf-8"))
    op = frac(g.get("opening", g), W, H)
    save("about", {"views": list(names.values()),
                   "tints": {"geneva": "rgba(150,185,255,.30)", "egypt": "rgba(255,180,110,.30)",
                             "india": "rgba(255,225,170,.26)", "old-city": "rgba(255,195,165,.26)"},
                   "overview": {"u": op["x"] + op["w"] / 2, "v": op["y"] + op["h"] / 2}})
    print(f"about: opening {op}")


if __name__ == "__main__":
    for step in (fixed, writing, resources, about):
        try:
            step()
        except FileNotFoundError as e:
            print(f"{step.__name__}: waiting for {Path(e.filename).name}")
