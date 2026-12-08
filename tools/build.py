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



def smarten(html):
    """Curly quotes in visible text only (8 Dec audit: typewriter marks read as unedited).
    Tags, scripts, styles and comments are left alone; escaped quotes in text are curled too."""
    parts = re.split(r"(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<[^>]+>)", html, flags=re.S | re.I)
    out = []
    for part in parts:
        if part.startswith("<"):
            out.append(part)
            continue
        t = part.replace("&#x27;", "'").replace("&#39;", "'").replace("&quot;", '"')
        t = re.sub(r"(?<=\w)'", "\u2019", t)
        t = re.sub(r"'(?=\w)", "\u2018", t)
        res = []
        for i, ch in enumerate(t):
            if ch == '"':
                prev = t[i - 1] if i > 0 else " "
                res.append("\u201c" if prev.isspace() or prev in "([" else "\u201d")
            else:
                res.append(ch)
        out.append("".join(res))
    return "".join(out)


def write(rel, *, title, desc, page, stage, main, data, after_main=False, extra_head="", scripts=()):
    depth = rel.count("/")                      # fixed/index.html -> 1
    nav_root = "../" * depth
    root = "../" * (depth + (1 if DEV else 0))  # css, js and art live at the repo root
    nav = "".join(
        f'<a class="link" href="{nav_root}{n["path"]}"{" aria-current=\"page\"" if rel.startswith(n["path"]) else ""}>{escape(n["label"])}</a>'
        for n in site["nav"])
    path = rel[:-len("index.html")] if rel.endswith("index.html") else rel
    main = main.replace("{root}", root)
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
{share_tags(title, desc, path, f"assets/share/{page}.jpg" if (REPO / f"assets/share/{page}.jpg").exists() else "assets/og.jpg")}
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
  <nav aria-label="Pages"><span class="links" id="menu">{nav}</span><button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu</button><a class="btn small" {book_link(nav_root)}>Book a free call</a></nav>
</header>
<main id="main" tabindex="-1">
{main}
</main>
{stage.replace("{art}", root + ART + "/" + page) if after_main else ""}
<script type="application/json" id="page-data">{json.dumps(data).replace("{art}", root + ART + "/" + page)}</script>
<script src="{root}js/stage.js?v={stamp('js/stage.js')}"></script>
<script src="{root}js/pages.js?v={stamp('js/pages.js')}"></script>{"".join(f'<script src="{root}js/{js}?v={stamp("js/" + js)}"></script>' for js in scripts)}
</body>
</html>
"""
    head, body = html.split("<body", 1)
    html = head + smarten("<body" + body)
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return rel


FOOT = foot("../")


def book_link(prefix):
    """Every "Book a free call" goes to our own booking screen once its Google Sheet script is live; LinkedIn until then."""
    if site.get("booking_endpoint"):
        return f'href="{prefix}book/"'
    return f'href="{site["linkedin"]}" target="_blank" rel="noopener"'


def chapter(inner, cls="", id_="", attrs=""):
    """A chapter: the words on paper, over the painting. attrs can make it a camera section too (Resources)."""
    return (f'<section class="chapter{(" " + cls) if cls else ""}"{f" id={chr(34)}{id_}{chr(34)}" if id_ else ""}'
            f'{(" " + attrs) if attrs else ""}><div class="read">{inner}</div></section>')


def window(sec, attrs=""):
    """A window between chapters: nothing on it, so the painting and its motion show through."""
    return f'<section class="stop window" data-sec="{sec}" aria-hidden="true"{(" " + attrs) if attrs else ""}></section>'


def end_block(line):
    return chapter(f'<p class="display">{escape(line)}</p>'
                   f'<div class="cta"><a class="btn" {book_link("../")}>Book a free call</a></div>{FOOT}', cls="end")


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
    stage = ('<div class="stage" aria-hidden="true" style="--stage-bg:#3a414b"><div class="plate" id="plate">'
             '<img src="{art}/dark.jpg" srcset="{art}/dark-1280.jpg 1280w, {art}/dark.jpg 2560w" '
             'sizes="(max-width: 760px) 100vw, (max-aspect-ratio: 4/5) 100vw, 72vw" alt="" width="2560" height="2560" decoding="async" fetchpriority="high">'
             + "".join(layers) + '</div><div class="scrim"></div></div>')
    parts = [f'<section class="stop" data-sec="intro"><div class="block"><h1>{escape(f["h1"])}</h1><p class="lede">{escape(f["lede"])}</p></div></section>']
    n = len(f["entries"])

    def story(i, e):
        rows = "".join(f'<p><span class="lab">{escape(r["label"])}</span>{r["text"]}</p>' for r in e["rows"])
        if e.get("shot"):   # 8 Dec: a real screen of our own build (his pick: our own builds only)
            sh = e["shot"]
            rows += (f'<figure class="shot"><img src="{{root}}assets/work/{sh["file"]}" alt="{escape(sh["alt"])}" '
                     f'width="{sh["w"]}" height="{sh["h"]}" loading="lazy" decoding="async">'
                     f'<figcaption>{escape(sh["caption"])}</figcaption></figure>')
        return (f'<article class="fix" id="{e["id"]}"><h3><span class="n" aria-hidden="true">{i + 1:02d}/{n:02d}</span>{escape(e["title"])}</h3>'
                f'<p class="problem">{e["problem"]}</p>{rows}</article>')
    clients = [(i, e) for i, e in enumerate(f["entries"]) if not e.get("own") and not e.get("before")]
    before = [(i, e) for i, e in enumerate(f["entries"]) if e.get("before")]
    ours = [(i, e) for i, e in enumerate(f["entries"]) if e.get("own")]
    # Two chapters, each followed by a window onto the city with more of its windows lit.
    parts.append(chapter('<h2>Work for clients</h2>' + "".join(story(i, e) for i, e in clients), cls="fixes"))
    parts.append(window("win", f'data-lit="{len(clients)}"'))
    parts.append(chapter('<h2>Our own work</h2>' + "".join(story(i, e) for i, e in ours)
                         + ((f'<h2 class="h2-next">{escape(f["before_title"])}</h2><p class="problem">{escape(f["before_note"])}</p>'
                             + "".join(story(i, e) for i, e in before)) if before else ""), cls="fixes"))
    parts.append(window("win", f'data-lit="{n}"'))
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
    items, plain = [], []
    for p in pieces():
        href = p["url"] if p.get("url") else f'{p["slug"]}/'
        # on the notebook page (a picture of the list, so out of the reading order) and as the real list below it
        items.append(f'<li><a href="{href}"{ext(href)} tabindex="-1"><span class="t">{escape(p["title"])}</span>'
                     f'<span class="w">{escape(p.get("where") or "Here")} · {escape(p.get("shown", ""))}</span></a></li>')
        plain.append(f'<li><a href="{href}"{ext(href)}><span class="t">{escape(p["title"])}</span>'
                     f'<span class="w">{escape(p.get("where") or "Here")} · {escape(p.get("shown", ""))}</span></a></li>')
        if p["body"] and not p.get("url"):
            build_post(p)
    nb = g["notebook"]
    # The painting comes after the words in reading order: the pieces on the notebook page are the real list.
    stage = ('<div class="stage" style="--stage-bg:#1e2228"><div class="plate" id="plate">'
             '<img src="{art}/ambient.jpg" alt="" width="2560" height="2560" decoding="async" fetchpriority="high">'
             '<img class="layer lamp" src="{art}/lit.jpg" alt="" width="2560" height="2560" decoding="async">'
             f'<div class="nb" style="left:{pct(nb["x"])};top:{pct(nb["y"])};width:{pct(nb["w"])};height:{pct(nb["h"])}">'
             '<img class="nb-img" src="{art}/notebook.jpg" alt="" decoding="async">'
             f'<div class="sheet" aria-hidden="true"><ul>{"".join(items)}</ul>'
             f'<a class="more" href="{site["medium"]}" target="_blank" rel="noopener" tabindex="-1">{escape(w["more"])}</a></div>'
             '</div></div><div class="scrim"></div></div>')
    main = (f'<section class="stop" data-sec="intro"><div class="block"><h1>{escape(w["h1"])}</h1><p class="lede">{escape(w["lede"])}</p></div></section>'
            + window("list", 'data-tall="1"')
            + chapter(f'<h2>Every piece</h2><ul class="pieces">{"".join(plain)}</ul>'
                      f'<a class="more" href="{site["medium"]}" target="_blank" rel="noopener">{escape(w["more"])}</a>{FOOT}', cls="end"))
    data = {"overview": g["overview"], "notebook": nb, "page": g["page"], "focus": g["focus"], "zoom": g["zoom"], "zoomTall": g.get("zoomTall", g["zoom"])}
    return write("writing/index.html", title="Writing · Vishal Gupta", desc=w["lede"], page="writing",
                 stage=stage, main=main, data=data, after_main=True)


def build_post(p):
    body = markdown.markdown(p["body"], extensions=["extra", "smarty"])
    main = (f'<section class="stop fit" data-sec="post"><div class="block"><p class="lab">{escape(p.get("shown", ""))}</p>'
            f'<h1>{escape(p["title"])}</h1><div class="post">{body}</div>{foot("../../")}</div></section>')
    write(f'writing/{p["slug"]}/index.html', title=f'{p["title"]} · Vishal Gupta', desc=p.get("summary", p["title"]),
          page="writing", stage=('<div class="stage" aria-hidden="true" style="--stage-bg:#1e2228"><div class="plate" id="plate">'
                                 '<img src="{art}/ambient.jpg" alt=""><img class="layer lamp-lit" src="{art}/lit.jpg" alt=""></div>'
                                 '<div class="scrim"></div></div>').replace("{art}", "{art}"),
          main=main, data={"rest": geometry("writing")["rest"], "radius": 0.2, "overview": geometry("writing")["overview"], "zoom": 1})


def build_resources():
    r, g = load("resources.yaml"), geometry("resources")
    objs = "".join(f'<img class="obj layer" data-obj="{name}" src="{{art}}/{name}.webp" alt="" decoding="async">' for name in g["objects"])
    heroes = "".join(f'<img class="hero" data-obj="{name}" src="{{art}}/{name}-hero.webp" alt="" decoding="async">' for name in g["objects"])
    stage = ('<div class="stage" aria-hidden="true" style="--stage-bg:#c3c9d2"><div class="plate" id="plate">'
             '<img src="{art}/shelf.jpg" alt="" width="3200" height="1800" decoding="async" fetchpriority="high">'
             + objs + '</div><div class="scrim"></div>' + heroes + '</div>')
    parts = [f'<section class="stop" data-sec="intro"><div class="block"><h1>{escape(r["h1"])}</h1><p class="lede">{escape(r["lede"])}</p></div></section>']
    for it in r["items"]:
        # the words on paper, then a window where that tool comes off the shelf
        # the words move the camera to their tool, so the window right after them shows it coming off the shelf
        parts.append(chapter(f'<h2 class="t">{escape(it["title"])}</h2><p>{escape(it["text"])}</p>'
                             f'<a class="go" href="{it["url"]}" target="_blank" rel="noopener">{escape(it["where"])}</a>', cls="res", id_=it["id"],
                             attrs=f'data-sec="res" data-obj="{it["object"]}"'))
        parts.append('<section class="stop window" aria-hidden="true"></section>')
    parts.append(end_block("Got something that isn't anyone's job?"))
    data = {"aspect": g["aspect"], "overview": g["overview"], "objects": g["objects"], "heroFill": g.get("heroFill", 0.8)}
    return write("resources/index.html", title="Resources · Vishal Gupta", desc=r["lede"], page="resources",
                 stage=stage, main="\n".join(parts), data=data)


def build_about():
    a, g = load("about.yaml"), geometry("about")
    short = {e["id"]: e.get("short", e["title"]) for e in load("fixed.yaml")["entries"]}
    stage = ('<div class="stage" aria-hidden="true" style="--stage-bg:#9da5b0;background-image:url({art}/wall.jpg);background-size:auto 100%;background-repeat:repeat-x;background-position:center"><div class="plate" id="plate">'
             f'<div class="pano" style="width:{g["places"] * 100}%"><img src="{{art}}/panorama.jpg" alt="" decoding="async" fetchpriority="high"></div>'
             '<img class="layer" src="{art}/frame.webp" alt="" decoding="async">'
             '<div class="layer frame-tint" style="-webkit-mask-image:url({art}/frame.webp);mask-image:url({art}/frame.webp);'
             '-webkit-mask-size:100% 100%;mask-size:100% 100%"></div>'
             '</div><div class="scrim"></div></div>')
    beats = a["beats"]
    # The hero opens on Geneva; the whole story then reads as one chapter in ordinary type, and the windows
    # between the chapters carry the view on through Egypt, India and the old city.
    parts = [f'<section class="stop" data-sec="intro" data-view="{beats[0]["view"]}"><div class="block"><h1>{escape(a["h1"])}</h1>'
             f'<p class="lede">{escape(beats[0]["text"])}</p></div></section>']
    parts.append(chapter("".join(f"<p>{escape(b['text'])}</p>" for b in beats[1:]), cls="story"))
    def see(ids):
        links = [f'<a href="../fixed/#{s}">{escape(short[s])}</a>' for s in ids]
        return "See " + (", ".join(links[:-1]) + " and " + links[-1] if len(links) > 1 else links[0]) + "."
    know = "".join(f'<li>{escape(k["text"])} {see(k["see"])}</li>' for k in a["know"])
    how = "".join(f"<li>{escape(h)}</li>" for h in a["how"])
    # one window, after the story ends in Ahmedabad: the view travels on to the old city behind the paper
    parts.append(window("view", f'data-view="{beats[-1]["view"]}"'))
    parts.append(chapter(f'<h2>{escape(a["know_title"].rstrip("."))}</h2><ul class="know">{know}</ul>'
                         f'<h2 class="h2-next">{escape(a["how_title"].rstrip("."))}</h2><ul class="how">{how}</ul>'
                         + (f'<p class="close">{escape(a["close"])}</p>' if a.get("close") else "")
                         + f'<div class="cta"><a class="btn" {book_link("../")}>Book a free call</a>'
                         f'<a class="btn quiet" href="../fixed/">See what I&#39;ve fixed</a></div>{FOOT}', cls="end"))
    data = {"places": g["places"], "tints": g["tints"], "overview": g["overview"], "fit": g.get("fit", {"w": 0.82, "h": 0.9})}
    return write("about/index.html", title="About · Vishal Gupta", desc=a["beats"][0]["text"], page="about",
                 stage=stage, main="\n".join(parts), data=data, extra_head=person_ld())


def build_book():
    """Our own booking screen (his ask, 30 Nov): a day and a time in India time, a name and a WhatsApp number or
    email; the request lands in his Google Sheet. Linked from every button only once booking_endpoint is set."""
    endpoint = site.get("booking_endpoint", "")
    form = (
        f'<form id="bookform" class="book" data-endpoint="{escape(endpoint)}" data-fallback="{site["linkedin"]}" novalidate>'
        '<fieldset><legend class="lab">Day</legend><div class="days" id="days"></div></fieldset>'
        '<fieldset><legend class="lab">Time, India</legend><div class="times" id="times"></div><p class="tz" id="tz" aria-live="polite"></p></fieldset>'
        '<fieldset><legend class="lab">You</legend>'
        '<label>Your name<input name="name" required autocomplete="name"></label>'
        '<label>Your business<input name="business" autocomplete="organization" placeholder="What you sell, and where"></label>'
        '<label>WhatsApp number or email<input name="contact" required autocomplete="email"></label>'
        '<label>What would you like to sort out? <span class="opt">Optional</span><textarea name="topic" rows="3"></textarea></label>'
        '<label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>'
        '</fieldset>'
        '<button class="btn" type="submit">Book the call</button>'
        '<p class="msg" id="msg" role="status" aria-live="polite"></p></form>'
        '<div class="done" id="done" tabindex="-1" hidden><h2>Done.</h2>'
        '<p>See you on <b data-when></b>.</p><p>I will confirm on <span data-who></span> within a day.</p>'
        f'<p data-unsure hidden>If you do not hear from me by then, <a href="{site["linkedin"]}" target="_blank" rel="noopener">message me on LinkedIn</a>.</p>'
        '<p><a class="btn quiet" data-cal target="_blank" rel="noopener">Add it to your calendar</a></p></div>')
    main = ('<section class="book-hero" aria-hidden="true"></section>'
            + chapter('<h1>Book a free call</h1><p class="lede">Pick a day and a time. I check bookings every day and confirm on WhatsApp or email.</p>'
                      + form + FOOT, cls="end book-ch"))
    return write("book/index.html", title="Book a free call · Vishal Gupta",
                 desc="Pick a day and a time for a free call with Vishal Gupta. India time, every day, 10 am to 8 pm.",
                 page="book", stage="", main=main, data={}, scripts=("book.js",))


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
    s = re.sub(r"bookingUrl: '[^']*'", "bookingUrl: '" + ("book/" if site.get("booking_endpoint") else "") + "'", s)
    s = re.sub(re.escape(start) + r".*?" + re.escape(end), lambda m: block, s, flags=re.S)
    home.write_text(s, encoding="utf-8")
    return "index.html (head)"


def build_sitemap():
    """sitemap.xml lists every page at the address the site is served from; robots.txt points to it."""
    import datetime
    today = datetime.date.today().isoformat()
    pages = PAGES + ([("book/", "Book a free call")] if site.get("booking_endpoint") else [])
    urls = "".join(f"  <url><loc>{BASE}{p}</loc><lastmod>{today}</lastmod></url>\n" for p, _ in pages)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + urls + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    return "sitemap.xml, robots.txt"


if __name__ == "__main__":
    built = [build_fixed(), build_writing(), build_resources(), build_about(), build_book(), build_sitemap()]
    if not DEV:
        built.append(build_home_head())
    print(("DEV build into _dev/: " if DEV else "built: ") + ", ".join(b for b in built if b))
