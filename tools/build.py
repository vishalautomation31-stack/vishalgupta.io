"""Build the inner pages of vishalgupta.io from content/*.yaml, content/writing/*.md and each page's art geometry.

    python tools/build.py          # writes fixed/, writing/, resources/, about/ (and writing/<slug>/ for pieces hosted here)
    python tools/build.py --dev    # writes the same pages into _dev/ on the stand-in art in assets/pages-dev/ (git-ignored)

Home (index.html) is hand-made and not touched by this script.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

import markdown
import yaml

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parent.parent
DEV = "--dev" in sys.argv
OUT = REPO / "_dev" if DEV else REPO
ART = "assets/pages-dev" if DEV else "assets/pages"
C = REPO / "content"

site = yaml.safe_load((C / "site.yaml").read_text(encoding="utf-8"))
BOOK = site.get("booking_url") or site["linkedin"]
BASE = site.get("base_url", "https://vishalgupta.io/").rstrip("/") + "/"
PAGES = [("", "Home")] + [(n["path"], n["label"]) for n in site["nav"]]   # the site map, in menu order
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Manrope:wght@400;500;600;700;800&display=swap">')


def load(name):
    return yaml.safe_load((C / name).read_text(encoding="utf-8"))


def geometry(page):
    return json.loads((REPO / ART / page / "geometry.json").read_text(encoding="utf-8"))


def pct(f):
    return f"{f * 100:.3f}%"


def ext(url):
    return ' target="_blank" rel="noopener"' if url.startswith("http") else ""


def stamp(path):
    """Content hash for cache busting, so a phone never runs yesterday's script against today's page."""
    import hashlib
    return hashlib.sha1((REPO / path).read_bytes()).hexdigest()[:8]


def share_tags(title, desc, path, image):
    """What a link shows when it is pasted into LinkedIn, WhatsApp or X: title, line, picture and address."""
    url = BASE + path
    return (f'<meta property="og:title" content="{escape(title)}">\n'
            f'<meta property="og:description" content="{escape(desc)}">\n'
            f'<meta property="og:type" content="website">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{BASE}{image}">\n'
            '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
            f'<link rel="canonical" href="{url}">')


def person_ld():
    """Who this site is about, for search and AI engines. Every fact here is already said on the pages."""
    return ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "Person", "name": "Vishal Gupta", "url": BASE,
        "sameAs": [site["linkedin"]],
        "address": {"@type": "PostalAddress", "addressLocality": "Ahmedabad", "addressCountry": "IN"},
        "alumniOf": {"@type": "CollegeOrUniversity", "name": "Geneva Business School"},
        "worksFor": [{"@type": "Organization", "name": "The Morning Beer", "url": "https://www.themorningbeer.com/"},
                     {"@type": "Organization", "name": "MorningLabs AI", "url": "https://morninglabsai.com/", "sameAs": [site["medium"]]}],
    }) + '</script>')


def foot(prefix):
    """Every page ends with the whole site map and where else to find him."""
    links = "".join(f'<a href="{prefix}{p or "./"}">{escape(label)}</a>' for p, label in PAGES)
    links += f'<a href="{site["linkedin"]}" target="_blank" rel="noopener">LinkedIn</a><a href="{site["medium"]}" target="_blank" rel="noopener">Medium</a>'
    return f'<footer><nav aria-label="Site">{links}</nav><p>&copy; 2026 Vishal Gupta</p></footer>'


def write(rel, *, title, desc, page, stage, main, data, after_main=False, extra_head=""):
    depth = rel.count("/")                      # fixed/index.html -> 1
    nav_root = "../" * depth
    root = "../" * (depth + (1 if DEV else 0))  # css, js and art live at the repo root
    nav = "".join(
        f'<a class="link" href="{nav_root}{n["path"]}"{" aria-current=\"page\"" if rel.startswith(n["path"]) else ""}>{escape(n["label"])}</a>'
        for n in site["nav"])
    path = rel[:-len("index.html")] if rel.endswith("index.html") else rel
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
{share_tags(title, desc, path, f"assets/share/{page}.jpg")}
<meta name="theme-color" content="#F7F7F2">
<link rel="icon" href="data:,">
{extra_head}
{FONTS}
<link rel="stylesheet" href="{root}css/site.css?v={stamp('css/site.css')}">
</head>
<body data-page="{page}">
<a class="skip" href="#main">Skip to content</a>
{"" if after_main else stage.replace("{art}", root + ART + "/" + page)}
<header class="top">
  <a class="name" href="{nav_root or './'}">Vishal Gupta</a>
  <nav aria-label="Pages"><span class="links" id="menu">{nav}</span><button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu</button><a class="btn small" href="{BOOK}" target="_blank" rel="noopener">Book a free call</a></nav>
</header>
<main id="main" tabindex="-1">
{main}
</main>
{stage.replace("{art}", root + ART + "/" + page) if after_main else ""}
<script type="application/json" id="page-data">{json.dumps(data).replace("{art}", root + ART + "/" + page)}</script>
<script src="{root}js/stage.js?v={stamp('js/stage.js')}"></script>
<script src="{root}js/pages.js?v={stamp('js/pages.js')}"></script>
</body>
</html>
"""
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return rel


FOOT = foot("../")


def end_block(line, cls="stop"):
    return (f'<section class="{cls}" data-sec="end"><div class="block"><p class="display">{escape(line)}</p>'
            f'<div class="cta"><a class="btn" href="{BOOK}" target="_blank" rel="noopener">Book a free call</a></div>{FOOT}</div></section>')


def build_fixed():
    f, g = load("fixed.yaml"), geometry("fixed")
    wins, layers = g["windows"], []
    for i, (e, w) in enumerate(zip(f["entries"], wins)):
        px, py = w["w"] * 0.45, w["h"] * 0.35                      # lit area reaches a little past the frame
        X, Y, Dw, Dh = w["x"] - px, w["y"] - py, w["w"] + 2 * px, w["h"] + 2 * py
        layers.append(
            f'<div class="win-lit" style="left:{pct(X)};top:{pct(Y)};width:{pct(Dw)};height:{pct(Dh)};'
            f'background-size:{100 / Dw:.3f}% {100 / Dh:.3f}%;'
            f'background-position:{X / (1 - Dw) * 100:.3f}% {Y / (1 - Dh) * 100:.3f}%"></div>'
            f'<div class="win-glow" style="left:{pct(w["x"] - w["w"])};top:{pct(w["y"] - w["h"] * 0.7)};width:{pct(w["w"] * 3)};height:{pct(w["h"] * 2.4)}"></div>'
            f'<a class="win-hit" href="#{e["id"]}" tabindex="-1" style="left:{pct(w["x"] - 0.012)};top:{pct(w["y"] - 0.012)};'
            f'width:{pct(w["w"] + 0.024)};height:{pct(w["h"] + 0.024)}"></a>')
    stage = ('<div class="stage" aria-hidden="true" style="--stage-bg:#2a2b4d"><div class="plate" id="plate">'
             '<img src="{art}/dark.jpg" srcset="{art}/dark-1280.jpg 1280w, {art}/dark.jpg 2560w" '
             'sizes="(max-width: 760px) 100vw, (max-aspect-ratio: 4/5) 100vw, 72vw" alt="" width="2560" height="2560" decoding="async" fetchpriority="high">'
             + "".join(layers) + '</div><div class="scrim"></div></div>')
    parts = [f'<section class="stop" data-sec="intro"><div class="block"><h1>{escape(f["h1"])}</h1><p class="lede">{escape(f["lede"])}</p></div></section>']
    n = len(f["entries"])
    for i, e in enumerate(f["entries"]):
        rows = "".join(f'<p><span class="lab">{escape(r["label"])}</span>{r["text"]}</p>' for r in e["rows"])
        parts.append(f'<section class="stop fix" data-sec="fix" data-win="{i}" id="{e["id"]}"><div class="block">'
                     f'<h2><span class="n" aria-hidden="true">{i + 1:02d}/{n:02d}</span>{escape(e["title"])}</h2><p class="problem">{e["problem"]}</p>{rows}</div></section>')
    parts.append(end_block(f["end"]))
    data = {"windows": [{"cx": w["x"] + w["w"] / 2, "cy": w["y"] + w["h"] / 2} for w in wins],
            "overview": g["overview"], "zoom": g.get("zoom", 1.08), "zoomTall": g.get("zoomTall", 1.25),
            "lit": {"small": "{art}/lit-1280.jpg", "big": "{art}/lit.jpg"}}   # pages.js picks one by screen
    return write("fixed/index.html", title="What I've fixed · Vishal Gupta", desc=f["lede"], page="fixed",
                 stage=stage, main="\n".join(parts), data=data)


def pieces():
    out = []
    for p in sorted((C / "writing").glob("*.md")):
        if p.name.startswith("_"):
            continue
        text = p.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.S)
        meta, body = yaml.safe_load(m.group(1)), m.group(2).strip()
        meta["slug"], meta["body"] = p.stem, body
        out.append(meta)
    return sorted(out, key=lambda x: str(x["date"]), reverse=True)


def build_writing():
    w, g = load("writing/_page.yaml"), geometry("writing")
    items = []
    for p in pieces():
        href = p["url"] if p.get("url") else f'{p["slug"]}/'
        items.append(f'<li><a href="{href}"{ext(href)}><span class="t">{escape(p["title"])}</span>'
                     f'<span class="w">{escape(p.get("where") or "Here")} · {escape(p.get("shown", ""))}</span></a></li>')
        if p["body"] and not p.get("url"):
            build_post(p)
    nb = g["notebook"]
    # The painting comes after the words in reading order: the pieces on the notebook page are the real list.
    stage = ('<div class="stage" style="--stage-bg:#151629"><div class="plate" id="plate">'
             '<img src="{art}/ambient.jpg" alt="" width="2560" height="2560" decoding="async" fetchpriority="high">'
             '<img class="layer lamp" src="{art}/lit.jpg" alt="" width="2560" height="2560" decoding="async">'
             f'<div class="nb" style="left:{pct(nb["x"])};top:{pct(nb["y"])};width:{pct(nb["w"])};height:{pct(nb["h"])}">'
             '<img class="nb-img" src="{art}/notebook.jpg" alt="" decoding="async">'
             f'<div class="sheet"><ul aria-label="{escape(w["h1"])}">{"".join(items)}</ul>'
             f'<a class="more" href="{site["medium"]}" target="_blank" rel="noopener">{escape(w["more"])}</a></div>'
             '</div></div><div class="scrim"></div></div>')
    main = (f'<section class="stop" data-sec="intro"><div class="block"><h1>{escape(w["h1"])}</h1><p class="lede">{escape(w["lede"])}</p></div></section>'
            '<section class="stop" data-sec="list" aria-hidden="true"></section>'
            # only the footer here: a closing line would sit over the notebook page on phones
            f'<section class="stop fit" data-sec="end"><div class="block">{FOOT}</div></section>')
    data = {"overview": g["overview"], "notebook": nb, "page": g["page"], "focus": g["focus"], "zoom": g["zoom"], "zoomTall": g.get("zoomTall", g["zoom"])}
    return write("writing/index.html", title="Writing · Vishal Gupta", desc=w["lede"], page="writing",
                 stage=stage, main=main, data=data, after_main=True)


def build_post(p):
    body = markdown.markdown(p["body"], extensions=["extra", "smarty"])
    main = (f'<section class="stop fit" data-sec="post"><div class="block"><p class="lab">{escape(p.get("shown", ""))}</p>'
            f'<h1>{escape(p["title"])}</h1><div class="post">{body}</div>{foot("../../")}</div></section>')
    write(f'writing/{p["slug"]}/index.html', title=f'{p["title"]} · Vishal Gupta', desc=p.get("summary", p["title"]),
          page="writing", stage=('<div class="stage" aria-hidden="true" style="--stage-bg:#151629"><div class="plate" id="plate">'
                                 '<img src="{art}/ambient.jpg" alt=""><img class="layer lamp-lit" src="{art}/lit.jpg" alt=""></div>'
                                 '<div class="scrim"></div></div>').replace("{art}", "{art}"),
          main=main, data={"rest": geometry("writing")["rest"], "radius": 0.2, "overview": geometry("writing")["overview"], "zoom": 1})


def build_resources():
    r, g = load("resources.yaml"), geometry("resources")
    objs = "".join(f'<img class="obj layer" data-obj="{name}" src="{{art}}/{name}.webp" alt="" decoding="async">' for name in g["objects"])
    heroes = "".join(f'<img class="hero" data-obj="{name}" src="{{art}}/{name}-hero.webp" alt="" decoding="async">' for name in g["objects"])
    stage = ('<div class="stage" aria-hidden="true" style="--stage-bg:#cbb8d8"><div class="plate" id="plate">'
             '<img src="{art}/shelf.jpg" alt="" width="3200" height="1800" decoding="async" fetchpriority="high">'
             + objs + '</div><div class="scrim"></div>' + heroes + '</div>')
    parts = [f'<section class="stop" data-sec="intro"><div class="block"><h1>{escape(r["h1"])}</h1><p class="lede">{escape(r["lede"])}</p></div></section>']
    for it in r["items"]:
        parts.append(f'<section class="stop res" data-sec="res" data-obj="{it["object"]}" id="{it["id"]}"><div class="block">'
                     f'<h2 class="t">{escape(it["title"])}</h2><p>{escape(it["text"])}</p>'
                     f'<a class="go" href="{it["url"]}" target="_blank" rel="noopener">{escape(it["where"])}</a></div></section>')
    parts.append(end_block("Got something that isn't anyone's job?"))
    data = {"aspect": g["aspect"], "overview": g["overview"], "objects": g["objects"], "heroFill": g.get("heroFill", 0.8)}
    return write("resources/index.html", title="Resources · Vishal Gupta", desc=r["lede"], page="resources",
                 stage=stage, main="\n".join(parts), data=data)


def build_about():
    a, g = load("about.yaml"), geometry("about")
    short = {e["id"]: e.get("short", e["title"]) for e in load("fixed.yaml")["entries"]}
    stage = ('<div class="stage" aria-hidden="true" style="--stage-bg:#968eb5"><div class="plate" id="plate">'
             f'<div class="pano" style="width:{g["places"] * 100}%"><img src="{{art}}/panorama.jpg" alt="" decoding="async" fetchpriority="high"></div>'
             '<img class="layer" src="{art}/frame.webp" alt="" decoding="async">'
             '<div class="layer frame-tint" style="-webkit-mask-image:url({art}/frame.webp);mask-image:url({art}/frame.webp);'
             '-webkit-mask-size:100% 100%;mask-size:100% 100%"></div>'
             '</div><div class="scrim"></div></div>')
    parts = []
    for i, b in enumerate(a["beats"]):
        h1 = f'<h1>{escape(a["h1"])}</h1>' if i == 0 else ""
        cls = "lede" if i == 0 else "display-s"
        parts.append(f'<section class="stop" data-sec="beat" data-view="{b["view"]}"><div class="block">{h1}<p class="{cls}">{escape(b["text"])}</p></div></section>')
    def see(ids):
        links = [f'<a href="../fixed/#{s}">{escape(short[s])}</a>' for s in ids]
        return "See " + (", ".join(links[:-1]) + " and " + links[-1] if len(links) > 1 else links[0]) + "."
    know = "".join(f'<li>{escape(k["text"])} {see(k["see"])}</li>' for k in a["know"])
    how = "".join(f"<li>{escape(h)}</li>" for h in a["how"])
    parts.append(f'<section class="stop" data-sec="know" data-view="{a["beats"][-1]["view"]}"><div class="block">'
                 f'<h2 class="lab">{escape(a["know_title"])}</h2><ul class="know">{know}</ul>'
                 f'<h2 class="lab">{escape(a["how_title"])}</h2><ul class="how">{how}</ul>'
                 f'<p class="close">{escape(a["close"])}</p>'
                 f'<div class="cta"><a class="btn" href="{BOOK}" target="_blank" rel="noopener">Book a free call</a>'
                 f'<a class="btn quiet" href="../fixed/">See what I&#39;ve fixed</a></div>{FOOT}</div></section>')
    data = {"places": g["places"], "tints": g["tints"], "overview": g["overview"], "fit": g.get("fit", {"w": 0.82, "h": 0.9})}
    return write("about/index.html", title="About · Vishal Gupta", desc=a["beats"][0]["text"], page="about",
                 stage=stage, main="\n".join(parts), data=data, extra_head=person_ld())


def build_home_head():
    """Home is hand-made; only the block between its seo markers is written here, so the address lives in one place."""
    home = REPO / "index.html"
    s = home.read_text(encoding="utf-8")
    start, end = "<!-- seo:start -->", "<!-- seo:end -->"
    if start not in s:
        return None
    title = re.search(r"<title>(.*?)</title>", s).group(1)
    desc = re.search(r'<meta name="description" content="(.*?)">', s).group(1)
    block = f"{start}\n{share_tags(title, desc, '', 'assets/og.jpg')}\n{person_ld()}\n{end}"
    s = re.sub(re.escape(start) + r".*?" + re.escape(end), lambda m: block, s, flags=re.S)
    home.write_text(s, encoding="utf-8")
    return "index.html (head)"


def build_sitemap():
    """sitemap.xml lists every page at the address the site is served from; robots.txt points to it."""
    import datetime
    today = datetime.date.today().isoformat()
    urls = "".join(f"  <url><loc>{BASE}{p}</loc><lastmod>{today}</lastmod></url>\n" for p, _ in PAGES)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + urls + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    return "sitemap.xml, robots.txt"


if __name__ == "__main__":
    built = [build_fixed(), build_writing(), build_resources(), build_about(), build_sitemap()]
    if not DEV:
        built.append(build_home_head())
    print(("DEV build into _dev/: " if DEV else "built: ") + ", ".join(b for b in built if b))
