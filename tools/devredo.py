"""INTERNAL stand-ins for the do-overs, cut from Codex's current paintings, until site-art-redo lands.
Writes assets/pages-dev/<page>/ (git-ignored) for `python tools/build.py --dev`. Never published."""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
SRC = Path(r"C:\Shared Brain\Jobs\2026-10-31-strategy-vishal-personal-site\site-art-pages")
OUT = REPO / "assets" / "pages-dev"

# Writing: the desk pair as live, plus the notebook region R cut out as the close-up.
w = OUT / "writing"; w.mkdir(parents=True, exist_ok=True)
for f in ("ambient.jpg", "lit.jpg"):
    shutil.copy2(REPO / "assets" / "pages" / "writing" / f, w / f)
R = (810, 1600, 1710, 2500)
Image.open(SRC / "writing" / "writing-lit.png").convert("RGB").crop(R).resize((2048, 2048), Image.LANCZOS).save(w / "notebook.jpg", quality=84)
(w / "geometry.json").write_text(json.dumps({
    "overview": {"u": 0.5, "v": 0.6},
    "notebook": {"x": R[0] / 2560, "y": R[1] / 2560, "w": (R[2] - R[0]) / 2560, "h": (R[3] - R[1]) / 2560},
    "page": [[0.585, 0.43], [0.92, 0.44], [0.94, 0.665], [0.59, 0.67]],     # right page text area, fractions of the close-up
    "focus": [0.76, 0.55], "zoom": 3.0}, indent=1), encoding="utf-8")

# Resources: a tighter cut of the shelf, the same cut of each tool, and each tool alone as a stand-in hero.
r = OUT / "resources"; r.mkdir(parents=True, exist_ok=True)
C = (560, 700, 3280, 2230)                                   # 2720 x 1530 = 16:9
bg = Image.open(SRC / "resources" / "shelf-bg.png").convert("RGB").crop(C).resize((1920, 1080), Image.LANCZOS)
bg.save(r / "shelf.jpg", quality=84)
objs = {}
for name in ("booklet", "kit", "magnifier"):
    o = Image.open(SRC / "resources" / f"obj-{name}.png").convert("RGBA")
    o.crop(C).resize((1920, 1080), Image.LANCZOS).save(r / f"{name}.webp", quality=86)
    x0, y0, x1, y1 = o.getbbox()
    objs[name] = {"cx": ((x0 + x1) / 2 - C[0]) / (C[2] - C[0]), "cy": ((y0 + y1) / 2 - C[1]) / (C[3] - C[1]), "w": (x1 - x0) / (C[2] - C[0])}
    piece = o.crop((x0, y0, x1, y1))
    s = 2048 * 0.8 / piece.width
    piece = piece.resize((int(piece.width * s), int(piece.height * s)), Image.LANCZOS)
    hero = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    hero.alpha_composite(piece, ((2048 - piece.width) // 2, (2048 - piece.height) // 2))
    hero.resize((1024, 1024), Image.LANCZOS).save(r / f"{name}-hero.webp", quality=86)
(r / "geometry.json").write_text(json.dumps({"aspect": 1080 / 1920, "objects": objs, "overview": {"u": 0.5, "v": 0.5}, "heroFill": 0.8}, indent=1), encoding="utf-8")

# About: the four views side by side (hard joins) as the stand-in panorama, the same frame.
a = OUT / "about"; a.mkdir(parents=True, exist_ok=True)
views = ["view-1-geneva.png", "view-2-egypt.png", "view-3-india.png", "view-4-old-city.png"]
pano = Image.new("RGB", (1280 * 4, 1280))
for i, f in enumerate(views):
    pano.paste(Image.open(SRC / "about" / f).convert("RGB").resize((1280, 1280), Image.LANCZOS), (i * 1280, 0))
pano.save(a / "panorama.jpg", quality=84)
shutil.copy2(REPO / "assets" / "pages" / "about" / "frame.webp", a / "frame.webp")
geo = json.loads((REPO / "assets" / "pages" / "about" / "geometry.json").read_text(encoding="utf-8"))
(a / "geometry.json").write_text(json.dumps({"places": 4, "tints": [geo["tints"][k] for k in ("geneva", "egypt", "india", "old-city")],
                                             "overview": geo["overview"]}, indent=1), encoding="utf-8")
print("do-over stand-ins written to", OUT)
