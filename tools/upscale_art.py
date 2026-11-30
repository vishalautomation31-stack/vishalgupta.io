"""Sharper paintings: every painting on the site, upscaled 2x from its real detail with Real-ESRGAN.

    python tools/upscale_art.py --exe <path to realesrgan-ncnn-vulkan.exe> [--only fixed,writing,resources,about,home]

Why: Codex's generator paints about 1254 px of real detail; the 2560 masters are enlargements of that, so retina
screens drew the paintings soft. Each master is brought back to about its real size, then upscaled 2x with the
realesr-animevideov3 model ("Faithful": sharper edges, the painted texture kept; Vishal's pick, 30 Nov 2026).
Run it after tools/prepare_pages_art.py and tools/prepare_redo_art.py, which still write the geometry files.

Upscaled masters go to the job folder's site-art-upscaled/ (JPEG q95; PNG where there is transparency).
Site files go to assets/pages/<page>/ and assets/ (Home's plates). Geometry is in fractions, so nothing else moves.
The tool itself is not in the repo: Real-ESRGAN ncnn-vulkan v0.2.5.0 (github.com/xinntao/Real-ESRGAN).
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
JOB = Path(r"C:\Shared Brain\Jobs\2026-10-31-strategy-vishal-personal-site")
MASTERS = JOB / "site-art-upscaled"
PAGES = REPO / "assets" / "pages"


def upscale(exe: Path, im: Image.Image, native_w: int) -> Image.Image:
    """Bring `im` back to about its real width, then 2x with the Faithful model. RGB only."""
    w, h = im.size
    small = im.convert("RGB").resize((native_w, round(native_w * h / w)), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as t:
        src, dst = Path(t) / "in.png", Path(t) / "out.png"
        small.save(src)
        subprocess.run([str(exe), "-i", str(src), "-o", str(dst), "-n", "realesr-animevideov3", "-s", "2",
                        "-t", "1280", "-m", str(exe.parent / "models")], check=True, capture_output=True)
        return Image.open(dst).convert("RGB").copy()


def upscale_rgba(exe: Path, im: Image.Image, native_w: int) -> Image.Image:
    """Transparency: bleed the edge colours outward first (no dark fringe), upscale the colour with the model
    and the alpha with Lanczos, then join them again."""
    im = im.convert("RGBA")
    rgb, a = im.convert("RGB"), im.getchannel("A")
    soft_a = a.filter(ImageFilter.GaussianBlur(24))
    pre = Image.composite(rgb, Image.new("RGB", im.size, (0, 0, 0)), a).filter(ImageFilter.GaussianBlur(24))
    # filled = blurred premultiplied colour / blurred alpha, used only where the painting is transparent
    import numpy as np
    P, S = np.asarray(pre, dtype=np.float32), np.asarray(soft_a, dtype=np.float32)[..., None] / 255.0
    filled = np.clip(P / np.maximum(S, 1e-3), 0, 255)
    A = np.asarray(a, dtype=np.float32)[..., None] / 255.0
    bleed = Image.fromarray((np.asarray(rgb, dtype=np.float32) * A + filled * (1 - A)).astype("uint8"))
    up = upscale(exe, bleed, native_w)
    up.putalpha(a.resize((native_w * 2, round(native_w * 2 * im.height / im.width)), Image.LANCZOS))
    return up


def keep(im: Image.Image, rel: str) -> None:
    p = MASTERS / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if im.mode == "RGBA":
        im.save(p.with_suffix(".png"), optimize=True)
    else:
        im.save(p.with_suffix(".jpg"), quality=95)


def jpg(im: Image.Image, dst: Path, width: int, q: int) -> None:
    im.convert("RGB").resize((width, round(width * im.height / im.width)), Image.LANCZOS).save(dst, quality=q, optimize=True, progressive=True)
    print(f"  {dst.relative_to(REPO)}  {width} px  {dst.stat().st_size // 1024} KB")


def webp(im: Image.Image, dst: Path, width: int, q: int = 86) -> None:
    im.resize((width, round(width * im.height / im.width)), Image.LANCZOS).save(dst, quality=q, method=6)
    print(f"  {dst.relative_to(REPO)}  {width} px  {dst.stat().st_size // 1024} KB")


def fixed(exe):
    src = JOB / "site-art-pages" / "fixed"
    for name, out in (("fixed-dark", "dark"), ("fixed-lit", "lit")):
        up = upscale(exe, Image.open(src / f"{name}.png"), 1280)
        keep(up, f"fixed/{name}")
        jpg(up, PAGES / "fixed" / f"{out}.jpg", 2560, 82)          # wide and retina screens
        jpg(up, PAGES / "fixed" / f"{out}-1280.jpg", 1280, 82)     # phones, where the city spans the width


def writing(exe):
    src = JOB / "site-art-redo" / "writing"
    for name, out in (("writing-ambient", "ambient"), ("writing-lit", "lit")):
        up = upscale(exe, Image.open(src / f"{name}.png"), 1280)
        keep(up, f"writing/{name}")
        jpg(up, PAGES / "writing" / f"{out}.jpg", 2560, 80)
    up = upscale(exe, Image.open(src / "notebook-close.png"), 1280)
    keep(up, "writing/notebook-close")
    jpg(up, PAGES / "writing" / "notebook.jpg", 2560, 82)


def resources(exe):
    src = JOB / "site-art-redo" / "resources"
    up = upscale(exe, Image.open(src / "shelf-close-bg.png"), 1920)
    keep(up, "resources/shelf-close-bg")
    jpg(up, PAGES / "resources" / "shelf.jpg", 3200, 80)
    # the tools at shelf scale are reductions of the large hero paintings, so they already hold this detail
    for name in ("booklet", "kit", "magnifier"):
        webp(Image.open(src / f"obj-{name}-shelf.png").convert("RGBA"), PAGES / "resources" / f"{name}.webp", 3200)


def about(exe):
    up = upscale(exe, Image.open(JOB / "site-art-redo" / "about" / "panorama.png"), 5120)
    keep(up, "about/panorama")
    jpg(up, PAGES / "about" / "panorama.jpg", 8192, 78)
    fr = upscale_rgba(exe, Image.open(JOB / "site-art-pages" / "about" / "window-frame.png"), 1280)
    keep(fr, "about/window-frame")
    webp(fr, PAGES / "about" / "frame.webp", 2048)


def home(exe):
    for i in range(1, 6):
        up = upscale(exe, Image.open(JOB / "site-art" / f"P{i}.png"), 1280)
        keep(up, f"home/P{i}")
        jpg(up, REPO / "assets" / f"P{i}.jpg", 2304, 80)       # wide screens
        jpg(up, REPO / "assets" / f"P{i}-m.jpg", 1792, 78)     # phones and portrait tablets


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--only", default="fixed,writing,resources,about,home")
    args = ap.parse_args()
    exe = Path(args.exe)
    for name in args.only.split(","):
        print(name)
        {"fixed": fixed, "writing": writing, "resources": resources, "about": about, "home": home}[name](exe)
