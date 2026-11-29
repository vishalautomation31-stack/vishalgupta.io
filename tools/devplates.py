"""INTERNAL stand-in art for building the inner pages before Codex's paintings land. Never shown to Vishal,
never published: writes into assets/pages-dev/ (git-ignored), used only by `python tools/build.py --dev`."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(__file__).resolve().parent.parent / "assets" / "pages-dev"


def save_geo(page, geo):
    (OUT / page).mkdir(parents=True, exist_ok=True)
    (OUT / page / "geometry.json").write_text(json.dumps(geo, indent=1), encoding="utf-8")


def label(d, xy, text, fill):
    d.text(xy, text, fill=fill)


# fixed: a dark city of rectangles; nine windows light in the second plate.
N = 1600
wins = [(0.20, 0.42), (0.33, 0.58), (0.44, 0.38), (0.56, 0.62), (0.66, 0.44), (0.30, 0.70), (0.72, 0.68), (0.16, 0.56), (0.84, 0.50)]
dark = Image.new("RGB", (N, N), (38, 40, 78)); lit = dark.copy()
dd, dl = ImageDraw.Draw(dark), ImageDraw.Draw(lit)
for g in range(0, N, 80):
    for x in (dd, dl):
        x.line([(g, 0), (g, N)], fill=(48, 50, 92)); x.line([(0, g), (N, g)], fill=(48, 50, 92))
geo_w = []
for i, (cx, cy) in enumerate(wins):
    w, h = 0.035, 0.07
    box = [(cx - w / 2) * N, (cy - h / 2) * N, (cx + w / 2) * N, (cy + h / 2) * N]
    dd.rectangle(box, fill=(60, 52, 70)); dl.rectangle(box, fill=(255, 196, 120))
    label(dd, (box[0], box[3] + 4), f"W{i + 1}", (120, 120, 170)); label(dl, (box[0], box[3] + 4), f"W{i + 1}", (120, 120, 170))
    geo_w.append({"x": cx - w / 2, "y": cy - h / 2, "w": w, "h": h})
desk = [0.47 * N, 0.47 * N, 0.53 * N, 0.53 * N]
dd.rectangle(desk, fill=(255, 210, 150)); dl.rectangle(desk, fill=(255, 210, 150))
(OUT / "fixed").mkdir(parents=True, exist_ok=True)
dark.save(OUT / "fixed" / "dark.jpg", quality=85); lit.save(OUT / "fixed" / "lit.jpg", quality=85)
save_geo("fixed", {"windows": geo_w, "overview": {"u": 0.5, "v": 0.54}, "zoom": 1.65})

# writing: the same shapes, night blue and lamp warm.
amb = Image.new("RGB", (N, N), (26, 28, 52)); warm = Image.new("RGB", (N, N), (120, 88, 60))
for im, (desk_c, book_c, lamp_c) in ((amb, ((44, 40, 60), (70, 72, 104), (60, 60, 90))), (warm, ((178, 120, 70), (250, 236, 210), (255, 220, 160)))):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0.62 * N, N, N], fill=desk_c)
    d.rectangle([0.40 * N, 0.66 * N, 0.62 * N, 0.78 * N], fill=book_c)
    d.ellipse([0.70 * N, 0.40 * N, 0.80 * N, 0.48 * N], fill=lamp_c)
    label(d, (0.42 * N, 0.70 * N), "notebook", (90, 90, 120))
(OUT / "writing").mkdir(parents=True, exist_ok=True)
amb.save(OUT / "writing" / "ambient.jpg", quality=85); warm.save(OUT / "writing" / "lit.jpg", quality=85)
save_geo("writing", {"rest": {"cx": 0.51, "cy": 0.72}, "radius": 0.2, "overview": {"u": 0.55, "v": 0.6}})

# resources: a shelf, three objects as separate transparent layers.
W, H = 1920, 1080
shelf = Image.new("RGB", (W, H), (214, 196, 160)); d = ImageDraw.Draw(shelf)
d.rectangle([0, 0.62 * H, W, 0.67 * H], fill=(120, 82, 50))
objs = {"booklet": (0.30, (240, 236, 220)), "kit": (0.52, (150, 110, 60)), "magnifier": (0.72, (90, 110, 140))}
geo_o = {}
(OUT / "resources").mkdir(parents=True, exist_ok=True)
for name, (cx, col) in objs.items():
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    w, h = 0.10, 0.16
    box = [(cx - w / 2) * W, (0.62 - h) * H, (cx + w / 2) * W, 0.62 * H]
    dl.rectangle(box, fill=col + (255,)); label(dl, (box[0] + 6, box[1] + 6), name, (40, 40, 40, 255))
    layer.save(OUT / "resources" / f"{name}.webp", lossless=True)
    geo_o[name] = {"x": cx - w / 2, "y": 0.62 - h, "w": w, "h": h}
shelf.save(OUT / "resources" / "shelf.jpg", quality=85)
save_geo("resources", {"aspect": H / W, "objects": geo_o, "overview": {"u": 0.52, "v": 0.5}, "zoom": 1.35})

# about: a frame with a hole, four flat views.
frame = Image.new("RGBA", (N, N), (120, 80, 50, 255)); d = ImageDraw.Draw(frame)
d.rectangle([0.30 * N, 0.22 * N, 0.78 * N, 0.70 * N], fill=(0, 0, 0, 0))
(OUT / "about").mkdir(parents=True, exist_ok=True)
frame.save(OUT / "about" / "frame.webp", lossless=True)
views = {"geneva": (120, 160, 220), "egypt": (220, 170, 100), "india": (230, 210, 160), "old-city": (200, 170, 200)}
for name, col in views.items():
    im = Image.new("RGB", (N, N), col); label(ImageDraw.Draw(im), (0.36 * N, 0.40 * N), name, (30, 30, 30))
    im.save(OUT / "about" / f"{name}.jpg", quality=85)
save_geo("about", {"views": list(views), "tints": {"geneva": "rgba(150,185,255,.35)", "egypt": "rgba(255,180,110,.35)",
                                                   "india": "rgba(255,225,170,.3)", "old-city": "rgba(255,195,165,.3)"},
                   "overview": {"u": 0.54, "v": 0.46}})
print("stand-in art written to", OUT)
