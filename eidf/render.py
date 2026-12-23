from datetime import date
from html import escape
import json
import os
from pathlib import Path
import shutil
from urllib.parse import urlparse

from PIL import Image

from .ansi import stylesheet as ansi_stylesheet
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
        "research": "Research", "about": "About", "legal": "Legal", "contact": "Contact",
        "other": "العربية", "search": "Search the research", "empty": "No research found.",
        "copyright": "All rights reserved.", "language": "English",
    },
    "ar": {
        "research": "الأبحاث", "about": "من نحن", "legal": "قانوني", "contact": "تواصل معنا",
        "other": "English", "search": "ابحث في الأبحاث", "empty": "لا توجد أبحاث.",
        "copyright": "جميع الحقوق محفوظة.", "language": "العربية",
    },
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
    (OUTPUT / "assets").mkdir(parents=True, exist_ok=True)
    for folder in ("css", "js", "fonts"):
        shutil.copytree(STATIC_ROOT / folder, OUTPUT / "assets" / folder, dirs_exist_ok=True)
    image_root = OUTPUT / "assets" / "images"
    image_root.mkdir(parents=True, exist_ok=True)
    for image in (STATIC_ROOT / "images").iterdir():
        if image.name == "logo.png":
            with Image.open(image) as logo:
                logo.resize((512, 512)).save(image_root / image.name)
        else:
            shutil.copy2(image, image_root / image.name)
    shutil.copy2(STATIC_ROOT / "ascii-art.ans", OUTPUT / "assets" / "ascii-art.ans")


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
    alternative = alternatives.get(other, other + "/")
    active = {
        "research": ' aria-current="page"' if route == lang + "/" else "",
        "about": ' aria-current="page"' if route == lang + "/about/" else "",
        "legal": ' aria-current="page"' if route == lang + "/legal/" else "",
        "contact": ' aria-current="page"' if route == lang + "/contact/" else "",
    }
    logo = escape(BASE_PATH + "assets/images/logo.png")
    direction = "rtl" if lang == "ar" else "ltr"
    return (
        '<nav class="site-nav">'
        f'<a class="nav-brand" href="{escape(BASE_PATH + lang + "/")}">'
        f'<img src="{logo}" alt="" width="32" height="32"><span>EIDF</span></a>'
        '<div class="nav-links">'
        f'<a href="{escape(BASE_PATH + lang + "/")}"{active["research"]}>{labels["research"]}</a>'
        f'<a href="{escape(BASE_PATH + lang + "/about/")}"{active["about"]}>{labels["about"]}</a>'
        f'<a href="{escape(BASE_PATH + lang + "/legal/")}"{active["legal"]}>{labels["legal"]}</a>'
        f'<a href="{escape(BASE_PATH + lang + "/contact/")}"{active["contact"]}>{labels["contact"]}</a>'
        f'<a class="language-switch" href="{escape(BASE_PATH + alternative)}" lang="{other}" dir="{direction}">'
        '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/>'
        '<path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg>'
        f'<span>{labels["other"]}</span></a></div></nav>'
    )


def _card(document, root=False, alternatives=None):
    alternatives = alternatives or {}
    route = _route(document)
    image = document.image
    thumbnail = ""
    card_class = " no-thumbnail" if not image else ""
    if image:
        thumbnail = (
            f'<a class="research-thumb" href="{escape(BASE_PATH + route)}" tabindex="-1" aria-hidden="true">'
            f'<img src="{escape(_asset_url(image))}" alt="" loading="lazy"></a>'
        )
    published = (
        f'<time class="research-date" datetime="{escape(document.date)}">{escape(document.date)}</time>'
        if document.date else ""
    )
    language_label = (
        f'<span class="research-date">{NAV[document.lang]["language"]}</span>' if root else ""
    )
    search_text = escape((document.title + " " + document.description + " " + document.plain).casefold(), quote=True)
    return _template("card.html", {
        "card_class": card_class,
        "search_text": search_text,
        "thumbnail": thumbnail,
        "href": escape(BASE_PATH + route, quote=True),
        "card_lang": document.lang,
        "card_direction": "rtl" if document.lang == "ar" else "ltr",
        "heading": escape(document.title),
        "language_label": language_label,
        "published": published,
        "description": escape(document.description),
    })


def _page(lang, route, title, description, main, node, alternatives, image="", search=False):
    canonical_url = canonical(SITE_URL, route)
    image_url = _absolute_asset(image) or SITE_URL + "assets/images/logo.png"
    jsonld = serialize_schema(node, SITE_URL)
    feeds = "".join(
        f'<link rel="alternate" type="application/rss+xml" title="{escape(feed_title, quote=True)}" '
        f'href="{escape(BASE_PATH + feed_path, quote=True)}">'
        for feed_title, feed_path in (
            ("EIDF Research (English)", "en/rss.xml"),
            ("EIDF Research (Arabic)", "ar/rss.xml"),
            ("EIDF Research (All languages)", "rss.xml"),
        )
    )
    html = _template("base.html", {
        "lang": lang,
        "direction": "rtl" if lang == "ar" else "ltr",
        "title": escape(title),
        "description": escape(description, quote=True),
        "canonical": escape(canonical_url, quote=True),
        "hreflang": alternate_links(SITE_URL, alternatives),
        "feeds": feeds,
        "logo": escape(BASE_PATH + "assets/images/logo.png", quote=True),
        "stylesheet": escape(BASE_PATH + "assets/css/site.css", quote=True),
        "inline_styles": f"<style>{ansi_stylesheet()}</style>" if ansi_stylesheet() else "",
        "image": escape(image_url, quote=True),
        "jsonld": jsonld,
        "navigation": _navigation(lang, route, alternatives),
        "main": main,
        "note": escape(INTRODUCTIONS[lang][2]),
        "year": str(date.today().year),
        "organization": escape(ORGANIZATIONS[lang]),
        "copyright": escape(NAV[lang]["copyright"]),
        "script": f'<script src="{escape(BASE_PATH + "assets/js/search.js", quote=True)}" defer></script>' if search else "",
    })
    _write(route + "index.html", html)


def _article(document, documents):
    route = _route(document)
    counterparts = [
        item for item in documents
        if item.kind == document.kind and item.slug == document.slug and item.lang != document.lang
    ]
    alternatives = {item.lang: _route(item) for item in counterparts}
    alternatives[document.lang] = route
    translation = canonical(SITE_URL, _route(counterparts[0])) if counterparts else ""
    image = _asset_url(document.image)
    metadata = []
    if document.date:
        metadata.append(f'<time datetime="{escape(document.date)}">{escape(document.date)}</time>')
    if document.author:
        metadata.append(f"<span>{escape(document.author)}</span>")
    metadata_html = f'<div class="article-meta">{"".join(metadata)}</div>' if metadata else ""
    cover = (
        f'<img class="article-cover" src="{escape(image, quote=True)}" alt="" fetchpriority="high">'
        if image and image not in document.body else ""
    )
    main = _template("article.html", {
        "heading": escape(document.title),
        "metadata": metadata_html,
        "cover": cover,
        "body": document.body,
    })
    node = {
        "@type": {"about": "AboutPage", "contact": "ContactPage", "legal": "WebPage"}.get(
            document.slug, "ScholarlyArticle" if document.kind == "research" else "WebPage"
        ),
        "@id": canonical(SITE_URL, route) + "#article",
        "url": canonical(SITE_URL, route),
        "headline": document.title,
        "description": document.description,
        "inLanguage": document.lang,
        "publisher": {"@id": SITE_URL + "#org"},
        "author": {"@type": "Person", "name": document.author} if document.author else {"@id": SITE_URL + "#org"},
    }
    if document.kind == "research":
        node["image"] = _absolute_asset(image) if image else SITE_URL + "assets/images/logo.png"
    if translation:
        node["workTranslation" if document.lang == "en" else "translationOfWork"] = {
            "@id": translation + "#article"
        }
    if document.date:
        node["datePublished"] = document.date
    _page(
        document.lang, route, document.title + " | EIDF", document.description,
        main, node, alternatives, image,
    )
    _write(route + "index.md", f"# {document.title}\n\n{document.raw}")


def _home(lang, documents, root=False):
    labels = NAV[lang]
    research = sorted(
        (item for item in documents if item.kind == "research" and (root or item.lang == lang)),
        key=lambda item: item.date,
        reverse=True,
    )
    route = "" if root else lang + "/"
    alternatives = {"en": "en/", "ar": "ar/"}
    cards = "".join(_card(item, root=root) for item in research)
    empty_hidden = " hidden" if research else ""
    language_links = (
        f'<p class="home-languages"><a href="{escape(BASE_PATH + "en/")}">English</a>'
        f'<a href="{escape(BASE_PATH + "ar/")}">العربية</a></p>'
        if root else ""
    )
    main = _template("home.html", {
        "logo": escape(BASE_PATH + "assets/images/logo.png", quote=True),
        "heading": escape(ORGANIZATIONS[lang]),
        "language_links": language_links,
        "introduction": escape(INTRODUCTIONS[lang][1]),
        "search_label": escape("Search research in English or Arabic" if root else labels["search"]),
        "section_title": escape("Research" if root else labels["research"]),
        "cards": cards,
        "empty_hidden": empty_hidden,
        "empty_text": escape("No research found." if root else labels["empty"]),
    })
    node = {
        "@type": "CollectionPage" if not root else "WebSite",
        "url": canonical(SITE_URL, route),
        "name": ORGANIZATIONS[lang],
        "inLanguage": lang,
        "alternateName": ORGANIZATIONS["ar"] if lang == "en" else ORGANIZATIONS["en"],
    }
    _page(
        lang, route, ORGANIZATIONS[lang], INTRODUCTIONS[lang][1],
        main, node, alternatives, search=True,
    )


def build(content_root=Path("content")):
    global OUTPUT
    shutil.rmtree(OUTPUT, ignore_errors=True)
    OUTPUT.mkdir(parents=True)
    documents = discover(content_root, BASE_PATH)
    _copy_static()
    _copy_research_images(documents)
    for document in documents:
        _article(document, documents)
    _home("en", documents)
    _home("ar", documents)
    _home("en", documents, root=True)
    page_routes = [_route(document) for document in documents] + ["en/", "ar/", ""]
    write_site_metadata(
        OUTPUT, documents, page_routes, _route, SITE_URL, INTRODUCTIONS, INDEXNOW_KEY
    )
    write_hashes(OUTPUT, page_routes, SITE_URL)
    print(f"{len(page_routes)} pages")
