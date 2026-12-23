from datetime import datetime, timezone
from html import escape
import json
import hashlib


def canonical(site_url, route):
    return site_url + route


def structured_data(document, route, site_url, image_url="", translation=""):
    organization = {
        "@type": "ResearchOrganization",
        "@id": site_url + "#org",
        "name": "Egyptian Initiative for Digital Freedom",
        "alternateName": ["EIDF", "المبادرة المصرية للحرية الرقمية"],
        "url": site_url,
        "logo": site_url + "assets/images/logo.png",
    }
    if document is None:
        node = {
            "@type": "WebSite",
            "url": canonical(site_url, route),
            "name": organization["name"],
            "alternateName": organization["alternateName"][1],
        }
    else:
        page_type = {
            "about": "AboutPage",
            "contact": "ContactPage",
            "legal": "WebPage",
        }.get(document.slug, "ScholarlyArticle" if document.kind == "research" else "WebPage")
        node = {
            "@type": page_type,
            "@id": canonical(site_url, route) + "#article",
            "url": canonical(site_url, route),
            "headline": document.title,
            "description": document.description,
            "inLanguage": document.lang,
            "publisher": {"@id": site_url + "#org"},
            "author": (
                {"@type": "Person", "name": document.author}
                if document.author
                else {"@id": site_url + "#org"}
            ),
        }
        if document.kind == "research" and image_url:
            node["image"] = image_url
        if translation:
            node["workTranslation" if document.lang == "en" else "translationOfWork"] = {
                "@id": translation + "#article"
            }
        if document.date:
            node["datePublished"] = document.date
    return json.dumps(
        {"@context": "https://schema.org", "@graph": [organization, node]},
        ensure_ascii=False,
    ).replace("<", "\\u003c")


def serialize_schema(node, site_url):
    organization = {
        "@type": "ResearchOrganization",
        "@id": site_url + "#org",
        "name": "Egyptian Initiative for Digital Freedom",
        "alternateName": ["EIDF", "المبادرة المصرية للحرية الرقمية"],
        "url": site_url,
        "logo": site_url + "assets/images/logo.png",
    }
    return json.dumps(
        {"@context": "https://schema.org", "@graph": [organization, node]},
        ensure_ascii=False,
    ).replace("<", "\\u003c")


def alternate_links(site_url, alternatives):
    return "".join(
        f'<link rel="alternate" hreflang="{escape(lang)}" href="{escape(canonical(site_url, route))}">'
        for lang, route in alternatives.items()
    )


def write_feeds(output, documents, route_for, site_url, introductions):
    for lang in ("en", "ar"):
        posts = sorted(
            (document for document in documents if document.kind == "research" and document.lang == lang),
            key=lambda document: document.date,
            reverse=True,
        )
        items = []
        for document in posts:
            link = canonical(site_url, route_for(document))
            published = ""
            if document.date:
                timestamp = datetime.strptime(document.date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                published = f"<pubDate>{timestamp.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>"
            items.append(
                f"<item><title>{escape(document.title)}</title><link>{escape(link)}</link>"
                f"<description>{escape(document.description)}</description>{published}"
                f"<guid>{escape(link)}</guid></item>"
            )
        rss = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<rss version="2.0"><channel><title>{escape(introductions[lang][0])}</title>'
            f'<link>{escape(canonical(site_url, lang + "/"))}</link>'
            f'<description>{escape(introductions[lang][1])}</description>'
            f'{"".join(items)}</channel></rss>'
        )
        (output / lang / "rss.xml").write_text(rss, "utf-8")


def write_site_metadata(output, documents, routes, route_for, site_url, introductions, key):
    urls = []
    for route in routes:
        item = f"<url><loc>{escape(canonical(site_url, route))}</loc>"
        document = next(
            (entry for entry in documents if route_for(entry) == route and entry.date),
            None,
        )
        if document:
            item += f"<lastmod>{escape(document.date)}</lastmod>"
        urls.append(item + "</url>")
    (output / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(urls)
        + "</urlset>",
        "utf-8",
    )
    (output / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site_url}sitemap.xml\n", "utf-8"
    )
    links = "".join(
        f"- [{document.title}]({canonical(site_url, route_for(document))}index.md): "
        f"{document.description}\n"
        for document in documents
    )
    (output / "llms.txt").write_text(
        "# Egyptian Initiative for Digital Freedom\n\n" + links, "utf-8"
    )
    (output / f"{key}.txt").write_text(key, "utf-8")
    write_feeds(output, documents, route_for, site_url, introductions)


def write_hashes(output, pages, site_url):
    hashes = {
        canonical(site_url, route): hashlib.sha256(
            (output / route / "index.html").read_bytes()
        ).hexdigest()
        for route in pages
    }
    (output / "hashes.json").write_text(json.dumps(hashes), "utf-8")
