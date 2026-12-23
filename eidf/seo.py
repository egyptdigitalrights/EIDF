from datetime import datetime, timezone
from html import escape
import json
import hashlib


def canonical(site_url, route):
    return site_url + route


def serialize_schema(nodes, site_url):
    names = ["EIDF", "المبادرة المصرية للحرية الرقمية"]
    organization = {
        "@type": "ResearchOrganization", "@id": site_url + "#org",
        "name": "Egyptian Initiative for Digital Freedom", "alternateName": names, "url": site_url,
        "logo": {"@type": "ImageObject", "url": site_url + "assets/images/logo.png", "width": 512, "height": 512},
        "sameAs": ["https://github.com/egyptdigitalrights"],
    }
    website = {
        "@type": "WebSite", "@id": site_url + "#website", "url": site_url,
        "name": organization["name"], "alternateName": names,
        "inLanguage": ["en", "ar"], "publisher": {"@id": site_url + "#org"},
    }
    return json.dumps(
        {"@context": "https://schema.org", "@graph": [organization, website, *nodes]},
        ensure_ascii=False,
    ).replace("<", "\\u003c")


def alternate_links(site_url, alternatives):
    return "".join(
        f'<link rel="alternate" hreflang="{escape(lang)}" href="{escape(canonical(site_url, route))}">'
        for lang, route in alternatives.items()
    )


def write_feeds(output, documents, route_for, site_url, introductions):
    def write_feed(path, posts, title, channel_link, description, language=""):
        posts = sorted(posts, key=lambda document: document.date or "", reverse=True)
        items = []
        for document in posts:
            item_link = canonical(site_url, route_for(document))
            published = ""
            if document.date:
                timestamp = datetime.strptime(document.date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                published = f"<pubDate>{timestamp.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>"
            items.append(
                f"<item><title>{escape(document.title)}</title><link>{escape(item_link)}</link>"
                f"<description>{escape(document.description)}</description>{published}"
                f"<guid>{escape(item_link)}</guid></item>"
            )
        rss = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f'<atom:link href="{escape(site_url + path)}" rel="self" type="application/rss+xml"/>'
            f'<title>{escape(title)}</title>'
            f'<link>{escape(channel_link)}</link>'
            f'<description>{escape(description)}</description>{language}'
            f'{"".join(items)}</channel></rss>'
        )
        target = output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rss, "utf-8")

    research = [document for document in documents if document.kind == "research"]
    for lang in ("en", "ar"):
        write_feed(
            f"{lang}/rss.xml",
            (document for document in research if document.lang == lang),
            introductions[lang][0],
            canonical(site_url, lang + "/"),
            introductions[lang][1],
            f"<language>{lang}</language>",
        )
    write_feed(
        "rss.xml",
        research,
        introductions["en"][0] + " - Research",
        site_url,
        introductions["en"][1],
    )


def write_site_metadata(output, documents, routes, route_for, site_url, introductions, key):
    by_route = {route_for(d): d for d in documents}
    urls = []
    for route in routes:
        document = by_route.get(route)
        item = f"<url><loc>{escape(canonical(site_url, route))}</loc>"
        if document and document.date:
            item += f"<lastmod>{document.date}</lastmod>"
        lang, _, rest = route.partition("/")
        pair = {code: f"{code}/{rest}" for code in ("en", "ar")} if lang in ("en", "ar") else {}
        if pair and all(value in routes for value in pair.values()):
            item += "".join(
                f'<xhtml:link rel="alternate" hreflang="{code}" href="{escape(canonical(site_url, value))}"/>'
                for code, value in pair.items())
        urls.append(item + "</url>")
    (output / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        + "".join(urls) + "</urlset>",
        "utf-8",
    )
    agents = ("*", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
              "PerplexityBot", "Google-Extended", "Applebot-Extended", "CCBot")
    (output / "robots.txt").write_text(
        "".join(f"User-agent: {agent}\n" for agent in agents)
        + f"Allow: /\n\nSitemap: {site_url}sitemap.xml\n", "utf-8"
    )
    (output / "llms-full.txt").write_text("\n\n".join(
        f"# {d.title}\n\nSource: {canonical(site_url, route_for(d))}\nLanguage: {d.lang}\n\n{d.raw.strip()}"
        for d in documents) + "\n", "utf-8")

    def section(title, kind):
        return f"## {title}\n\n" + "".join(
            f"- [{d.title}]({canonical(site_url, route_for(d))}index.md): {d.description}\n"
            for d in documents if d.kind == kind) + "\n"

    (output / "llms.txt").write_text(
        "# Egyptian Initiative for Digital Freedom\n\n"
        f"> {introductions['en'][1]} {introductions['en'][2]}\n\n"
        + section("Research", "research") + section("About", "page")
        + f"## Optional\n\n- [Full text]({site_url}llms-full.txt)\n- [Sitemap]({site_url}sitemap.xml)\n",
        "utf-8",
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
