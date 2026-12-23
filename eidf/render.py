from datetime import date
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlparse

from PIL import Image

from .ansi import stylesheet as ansi_stylesheet
from .art import render_art
from .content import IMAGE_SUFFIXES, discover
from .seo import alternate_links, canonical, serialize_schema, write_hashes, write_site_metadata


SITE_URL = (os.environ.get("SITE_URL") or "https://egyptdigitalrights.github.io/").rstrip("/") + "/"
BASE_PATH = "/" + urlparse(SITE_URL).path.strip("/") + "/" if urlparse(SITE_URL).path.strip("/") else "/"
OUTPUT = Path("dist")
INDEXNOW_KEY = "7f3c9a1e5b2d48c6a0e4f917d3b85c21"
ORGANIZATIONS = {
    "en": "Egyptian Initiative for Digital Freedom",
    "ar": "المبادرة المصرية للحرية الرقمية",
}
NAV = {
    "en": {
        "home": "Home", "research": "Research", "about": "About", "legal": "Legal", "contact": "Contact",
        "other": "العربية", "search": "Search research", "empty": "No research matches your search.",
        "copyright": "All rights reserved.", "language": "English", "toc": "Contents",
        "minutes": "min read", "theme": "Switch light or dark theme", "results": "results",
        "latest": "Latest research", "skip": "Skip to content",
    },
    "ar": {
        "home": "الرئيسية", "research": "الأبحاث", "about": "من نحن", "legal": "قانوني", "contact": "تواصل معنا",
        "other": "English", "search": "ابحث في الأبحاث", "empty": "لا توجد أبحاث مطابقة لبحثك.",
        "copyright": "جميع الحقوق محفوظة.", "language": "العربية", "toc": "المحتويات",
        "minutes": "دقيقة قراءة", "theme": "التبديل بين الوضع الفاتح والداكن", "results": "نتيجة",
        "latest": "أحدث الأبحاث", "skip": "انتقل إلى المحتوى",
    },
}
FREEDOM = {
    "en": (
        "Why freedom of expression matters",
        "Everyone should be able to hold and share an opinion, online and offline, without fear for their safety. "
        "Coordinated inauthentic behaviour, harassment campaigns, and people or agencies that work to silence others "
        "distort public debate and put individuals at risk. Documenting these practices is one way to protect the "
        "right to speak.",
    ),
    "ar": (
        "لماذا تهمنا حرية التعبير",
        "من حق كل إنسان أن يعتنق رأيه ويعبّر عنه، على الإنترنت وخارجه، دون خوف على سلامته. "
        "فالسلوك الزائف المنسق وحملات المضايقة، والأشخاص أو الجهات التي تسعى إلى إسكات الآخرين، "
        "تشوّه النقاش العام وتعرّض الأفراد للخطر. وتوثيق هذه الممارسات أحد سبل حماية الحق في التعبير.",
    ),
}
INTRODUCTIONS = {
    "en": (
        ORGANIZATIONS["en"],
        "Independent research and documentation on digital freedom in Egypt.",
        "EIDF is an independent project, not affiliated with any government, party, religious or armed group, company or organisation.",
    ),
    "ar": (
        ORGANIZATIONS["ar"],
        "أبحاث وتوثيق مستقل حول الحرية الرقمية في مصر.",
        "المبادرة مشروع مستقل، لا يتبع أي حكومة أو حزب أو جماعة دينية أو مسلحة أو شركة أو منظمة.",
    ),
}
TEMPLATE_ROOT = Path(__file__).resolve().parent.parent / "theme" / "templates"
STATIC_ROOT = Path(__file__).resolve().parent.parent / "theme" / "static"
ARTS = []


def _write(path, text):
    target = OUTPUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, "utf-8")


def _template(name, values):
    text = (TEMPLATE_ROOT / name).read_text("utf-8")
    for key, value in values.items():
        text = text.replace("{{ " + key + " }}", value)
    return text


def _route(document):
    if document.kind == "page":
        return f"{document.lang}/{document.slug}/"
    return f"{document.lang}/research/{document.slug}/"


def _asset_url(asset):
    if not asset:
        return ""
    if urlparse(asset).scheme or asset.startswith("//"):
        return asset
    return asset if asset.startswith(BASE_PATH) else BASE_PATH + asset.lstrip("/")


def _absolute_asset(asset):
    if not asset:
        return ""
    if urlparse(asset).scheme or asset.startswith("//"):
        return asset
    return SITE_URL + asset.removeprefix(BASE_PATH).lstrip("/")


def _copy_static():
    for folder in ("css", "js", "fonts"):
        shutil.copytree(STATIC_ROOT / folder, OUTPUT / "assets" / folder, dirs_exist_ok=True)
    images = OUTPUT / "assets" / "images"
    images.mkdir(parents=True, exist_ok=True)
    with Image.open(STATIC_ROOT / "images" / "logo.png") as logo:
        logo.resize((512, 512)).save(images / "logo.png", optimize=True)
        logo.resize((192, 192)).save(images / "logo-192.webp")
    art_root = OUTPUT / "assets" / "art"
    art_root.mkdir(parents=True, exist_ok=True)
    ARTS.clear()
    # Any folder under theme/static whose name starts with "assets" (any case, stray spaces allowed).
    sources = sorted(
        (p for p in STATIC_ROOT.rglob("*.ans") if p.parent.name.strip().lower().startswith("assets")),
        key=lambda p: (p.stem != "ascii-art", p.stem.lower()),
    )
    for source in sources:
        name = source.stem.lower()
        width, height = render_art(source, art_root / f"{name}.webp")
        title = source.stem.replace("-ascii", "").replace("-", " ")
        ARTS.append({"src": f"{BASE_PATH}assets/art/{name}.webp", "w": width, "h": height,
                     "alt": "ASCII art" if "ascii" in title else f"ASCII art: {title}"})


def _copy_research_images(documents):
    copied = set()
    for document in documents:
        if document.kind != "research":
            continue
        root = document.source.parent
        for image in root.rglob("*"):
            if image.is_file() and image.suffix.lower() in IMAGE_SUFFIXES:
                relative = image.relative_to(root)
                target = OUTPUT / "assets" / "research" / document.slug / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                key = (image, target)
                if key not in copied:
                    shutil.copy2(image, target)
                    copied.add(key)


def _navigation(lang, route, alternatives):
    labels = NAV[lang]
    other = "ar" if lang == "en" else "en"
    links = "".join(
        f'<a href="{BASE_PATH}{path}"{" aria-current=" + chr(34) + "page" + chr(34) if route == path else ""}>{labels[key]}</a>'
        for key, path in (("home", f"{lang}/"), ("research", f"{lang}/research/"), ("about", f"{lang}/about/"),
                          ("legal", f"{lang}/legal/"), ("contact", f"{lang}/contact/"))
    )
    return (
        f'<a class="skip" href="#main">{labels["skip"]}</a><nav class="site-nav">'
        f'<a class="nav-brand" href="{BASE_PATH}{lang}/"><img src="{BASE_PATH}assets/images/logo-192.webp" '
        'alt="" width="40" height="40"><span>EIDF</span></a>'
        f'<div class="nav-links">{links}'
        f'<a class="language-switch" href="{BASE_PATH}{alternatives.get(other, other + "/")}" lang="{other}" '
        f'hreflang="{other}">{labels["other"]}</a>'
        f'<button type="button" id="theme" aria-label="{labels["theme"]}" title="{labels["theme"]}">◐</button></div></nav>'
    )


def _card(document, root=False):
    href = escape(BASE_PATH + _route(document))
    thumbnail = ""
    if document.image:
        thumbnail = (f'<a class="research-thumb" href="{href}" tabindex="-1" aria-hidden="true">'
                     f'<img src="{escape(_asset_url(document.image))}" alt="" loading="lazy" width="320" height="200"></a>')
    published = f'<time datetime="{document.date}">{document.date}</time>' if document.date else ""
    language = f'<span>{NAV[document.lang]["language"]}</span>' if root else ""
    return _template("card.html", {
        "card_class": "" if document.image else " no-thumbnail",
        "thumbnail": thumbnail,
        "href": href,
        "card_lang": document.lang,
        "card_direction": "rtl" if document.lang == "ar" else "ltr",
        "heading": escape(document.title),
        "meta": language + published,
        "description": escape(document.description),
    })


def _page(lang, route, title, description, main, nodes, alternatives, image="", extra_head=""):
    canonical_url = canonical(SITE_URL, route)
    image_url = _absolute_asset(image) or SITE_URL + "assets/images/logo.png"
    feeds = "".join(
        f'<link rel="alternate" type="application/rss+xml" title="{name}" href="{BASE_PATH}{path}">'
        for name, path in (("EIDF Research (English)", "en/rss.xml"), ("EIDF Research (Arabic)", "ar/rss.xml"),
                           ("EIDF Research (All languages)", "rss.xml"))
    )
    verification = "".join(
        f'<meta name="{name}" content="{escape(os.environ[variable])}">'
        for name, variable in (("google-site-verification", "GOOGLE_SITE_VERIFICATION"),
                               ("msvalidate.01", "BING_SITE_VERIFICATION"),
                               ("yandex-verification", "YANDEX_SITE_VERIFICATION"))
        if os.environ.get(variable)
    )
    footer_title, footer_text = FREEDOM[lang]
    html = _template("base.html", {
        "lang": lang,
        "direction": "rtl" if lang == "ar" else "ltr",
        "locale": "ar_EG" if lang == "ar" else "en_US",
        "title": escape(title),
        "description": escape(description),
        "canonical": escape(canonical_url),
        "hreflang": alternate_links(SITE_URL, alternatives),
        "feeds": feeds,
        "head": verification + extra_head,
        "base": BASE_PATH,
        "inline_styles": f"<style>{ansi_stylesheet()}</style>" if ansi_stylesheet() else "",
        "image": escape(image_url),
        "jsonld": serialize_schema(nodes, SITE_URL),
        "navigation": _navigation(lang, route, alternatives),
        "main": main,
        "footer_title": footer_title,
        "footer_text": footer_text,
        "note": escape(INTRODUCTIONS[lang][2]),
        "year": str(date.today().year),
        "organization": escape(ORGANIZATIONS[lang]),
        "copyright": escape(NAV[lang]["copyright"]),
    })
    _write(route + "index.html", html)


def _crumbs(lang, items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": position, "name": name, "item": canonical(SITE_URL, route)}
        for position, (name, route) in enumerate([(NAV[lang]["home"], f"{lang}/"), *items], 1)
    ]}


def _article(document, documents):
    route, lang, labels = _route(document), document.lang, NAV[document.lang]
    url = canonical(SITE_URL, route)
    research = document.kind == "research"
    counterparts = [d for d in documents
                    if (d.kind, d.slug) == (document.kind, document.slug) and d.lang != lang]
    alternatives = {d.lang: _route(d) for d in [*counterparts, document]}
    if "en" in alternatives:
        alternatives["x-default"] = alternatives["en"]
    image = _asset_url(document.image)
    words = len(document.plain.split())
    metadata = []
    if document.date:
        metadata.append(f'<time datetime="{document.date}">{document.date}</time>')
    if research:
        metadata.append(f"<span>{escape(document.author or ORGANIZATIONS[lang])}</span>")
        metadata.append(f"<span>{max(1, round(words / 220))} {labels['minutes']}</span>")
    cover = ""
    if image and image not in document.body:
        cover = (f'<img class="article-cover" src="{escape(image)}" alt="{escape(document.title)}" fetchpriority="high">')
    if document.slug == "about" and not research:
        cover = (f'<img class="about-logo" src="{BASE_PATH}assets/images/logo-192.webp" '
                 f'alt="{escape(ORGANIZATIONS[lang])}" width="160" height="160">')
    headings = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', document.body, re.S)
    toc = ""
    if research and len(headings) > 2:
        toc = (f'<details class="toc"><summary>{labels["toc"]}</summary><ul>'
               + "".join(f'<li><a href="#{i}">{re.sub("<[^>]+>", "", h)}</a></li>' for i, h in headings)
               + "</ul></details>")
    main = _template("article.html", {
        "heading": escape(document.title),
        "metadata": f'<div class="article-meta">{"".join(metadata)}</div>' if metadata else "",
        "cover": cover,
        "toc": toc,
        "body": document.body,
    })
    node = {
        "@type": "ScholarlyArticle" if research else
                 {"about": "AboutPage", "contact": "ContactPage"}.get(document.slug, "WebPage"),
        "@id": url + "#article",
        "url": url,
        "mainEntityOfPage": url,
        "name": document.title,
        "headline": document.title,
        "description": document.description,
        "inLanguage": lang,
        "isPartOf": {"@id": SITE_URL + "#website"},
        "publisher": {"@id": SITE_URL + "#org"},
        "author": {"@type": "Person", "name": document.author} if document.author else {"@id": SITE_URL + "#org"},
        "isAccessibleForFree": True,
    }
    if research:
        node["image"] = _absolute_asset(image) or SITE_URL + "assets/images/logo.png"
        node["wordCount"] = words
    if counterparts:
        node["workTranslation" if lang == "en" else "translationOfWork"] = {
            "@id": canonical(SITE_URL, _route(counterparts[0])) + "#article"}
    if document.date:
        node["datePublished"] = node["dateModified"] = document.date
    trail = ([(labels["research"], f"{lang}/research/")] if research else []) + [(document.title, route)]
    head = f'<link rel="alternate" type="text/markdown" href="{BASE_PATH}{route}index.md">'
    if research:
        # Highwire tags: read by Google Scholar and other academic crawlers.
        citation = {"title": document.title, "author": document.author or ORGANIZATIONS[lang],
                    "publication_date": document.date.replace("-", "/"), "language": lang}
        head += "".join(f'<meta name="citation_{k}" content="{escape(v)}">' for k, v in citation.items() if v)
    _page(lang, route, document.title + " | EIDF", document.description, main,
          [node, _crumbs(lang, trail)], alternatives, image, head)
    heading = "" if re.match(r"\s*#\s", document.raw) else f"# {document.title}\n\n"
    _write(route + "index.md", heading + document.raw)


def _hero():
    if not ARTS:
        return ""
    first = ARTS[0]
    return (f'<img class="hero-art" src="{first["src"]}" alt="{escape(first["alt"])}" width="{first["w"]}" '
            f'height="{first["h"]}" fetchpriority="high" data-arts="{escape(json.dumps(ARTS))}">')


def _listing(lang, documents, route, root=False):
    """Home (root, en/, ar/) and research index pages."""
    labels = NAV[lang]
    is_index = route.endswith("research/")
    research = sorted((d for d in documents if d.kind == "research" and (root or d.lang == lang)),
                      key=lambda d: d.date, reverse=True)
    indexes = [f"{BASE_PATH}{code}/search-index.json" for code in (("en", "ar") if root else (lang,))]
    heading = labels["research"] if is_index else ORGANIZATIONS[lang]
    language_links = (f'<p class="home-languages"><a href="{BASE_PATH}en/">English</a>'
                      f'<a href="{BASE_PATH}ar/" lang="ar">العربية</a></p>') if root else ""
    main = _template("home.html", {
        "hero": "" if is_index else _hero(),
        "indexes": " ".join(indexes),
        "results": labels["results"],
        "search_label": "Search research in English or Arabic" if root else labels["search"],
        "heading": escape(heading),
        "language_links": language_links,
        "introduction": escape(INTRODUCTIONS[lang][1]),
        "section_title": labels["latest"],
        "cards": "".join(_card(d, root) for d in research),
        "empty_text": labels["empty"],
    })
    if is_index:
        alternatives = {"en": "en/research/", "ar": "ar/research/", "x-default": "en/research/"}
        title = f"{heading} | EIDF"
    else:
        alternatives = {"en": "en/", "ar": "ar/", "x-default": ""}
        title = ORGANIZATIONS[lang]
    url = canonical(SITE_URL, route)
    node = {
        "@type": "CollectionPage", "@id": url + "#page", "url": url, "name": heading, "inLanguage": lang,
        "description": INTRODUCTIONS[lang][1], "isPartOf": {"@id": SITE_URL + "#website"},
        "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i, "url": canonical(SITE_URL, _route(d)), "name": d.title}
            for i, d in enumerate(research, 1)]},
    }
    nodes = [node] + ([_crumbs(lang, [(heading, route)])] if is_index else [])
    _page(lang, route, title, INTRODUCTIONS[lang][1], main, nodes, alternatives)


def build(content_root=Path("content")):
    global OUTPUT
    shutil.rmtree(OUTPUT, ignore_errors=True)
    OUTPUT.mkdir(parents=True)
    documents = discover(content_root, BASE_PATH)
    _copy_static()
    _copy_research_images(documents)
    for document in documents:
        _article(document, documents)
    listings = ["", "en/", "ar/", "en/research/", "ar/research/"]
    for route in listings:
        _listing("ar" if route.startswith("ar") else "en", documents, route, root=not route)
    for lang in ("en", "ar"):
        _write(f"{lang}/search-index.json", json.dumps([
            {"u": BASE_PATH + _route(d), "t": f"{d.title} {d.description} {d.plain}"}
            for d in documents if d.kind == "research" and d.lang == lang], ensure_ascii=False))
    page_routes = [_route(d) for d in documents] + listings
    write_site_metadata(OUTPUT, documents, page_routes, _route, SITE_URL, INTRODUCTIONS, INDEXNOW_KEY)
    _write("404.html", f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Page not found | EIDF</title><meta name="robots" content="noindex">
<link rel="stylesheet" href="{BASE_PATH}assets/css/site.css">
<script type="application/ld+json">{serialize_schema([], SITE_URL)}</script></head>
<body><main><h1>Page not found</h1><p><a href="{BASE_PATH}">Home</a> · <a href="{BASE_PATH}ar/" lang="ar">الرئيسية</a></p></main></body></html>''')
    write_hashes(OUTPUT, page_routes, SITE_URL)
    print(f"{len(page_routes)} pages")
