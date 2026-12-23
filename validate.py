from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import os
import json
import sys
import xml.etree.ElementTree as ET


ROOT = Path("dist")
SITE_URL = (os.environ.get("SITE_URL") or "https://egyptdigitalrights.github.io/").rstrip("/")


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.ids = set()
        self.duplicate_ids = set()
        self.schema = []
        self.reading_schema = False
        self.remote_requests = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        element_id = values.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicate_ids.add(element_id)
            self.ids.add(element_id)
        for name in ("href", "src"):
            if name in values:
                self.urls.append(values[name])
                parsed = urlparse(values[name])
                if parsed.scheme and parsed.netloc and (
                    (tag == "script" and name == "src")
                    or (tag == "link" and name == "href" and values.get("rel") == "stylesheet")
                ):
                    self.remote_requests.append(values[name])
        self.reading_schema = (
            tag == "script" and values.get("type") == "application/ld+json"
        )

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading_schema = False

    def handle_data(self, data):
        if self.reading_schema:
            self.schema.append(data)


def resolve_local_url(url, source):
    parsed = urlparse(url)
    if parsed.scheme or parsed.netloc or url.startswith(("mailto:", "tel:", "data:", "#")):
        return None
    path = parsed.path
    if path.startswith("/"):
        site_path = urlparse(SITE_URL).path.rstrip("/")
        if site_path and path.startswith(site_path + "/"):
            path = path[len(site_path):]
        elif site_path and path == site_path:
            path = "/"
        return ROOT / path.lstrip("/")
    return source.parent / path


def check_html_files(errors):
    for page in ROOT.rglob("*.html"):
        text = page.read_text("utf-8")
        if not text.lower().startswith("<!doctype html>"):
            errors.append(f"{page}: missing HTML5 doctype")
        parser = PageParser()
        parser.feed(text)
        for url in parser.remote_requests:
            errors.append(f"{page}: third-party request in page markup {url}")
        if not parser.schema:
            errors.append(f"{page}: missing schema.org JSON-LD")
        for schema in parser.schema:
            try:
                json.loads(schema)
            except json.JSONDecodeError as exc:
                errors.append(f"{page}: invalid schema.org JSON-LD: {exc}")
        for duplicate_id in parser.duplicate_ids:
            errors.append(f"{page}: duplicate id {duplicate_id!r}")
        for url in parser.urls:
            target = resolve_local_url(url, page)
            if target is None:
                continue
            if urlparse(url).path.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                errors.append(f"{page}: broken local link {url}")


def check_xml_files(errors):
    for name in ("sitemap.xml", "rss.xml"):
        path = ROOT / name
        if not path.exists():
            errors.append(f"missing {path}")
            continue
        try:
            ET.parse(path)
        except ET.ParseError as exc:
            errors.append(f"{path}: invalid XML: {exc}")
    for path in sorted((ROOT / "ar").glob("*.xml")) + sorted((ROOT / "en").glob("*.xml")):
        try:
            ET.parse(path)
        except ET.ParseError as exc:
            errors.append(f"{path}: invalid XML: {exc}")
    robots = ROOT / "robots.txt"
    if not robots.exists():
        errors.append(f"missing {robots}")
    elif f"Sitemap: {SITE_URL}/sitemap.xml" not in robots.read_text("utf-8"):
        errors.append(f"{robots}: missing sitemap declaration")


def main():
    errors = []
    if not ROOT.is_dir():
        errors.append("dist directory was not generated")
    else:
        check_html_files(errors)
        check_xml_files(errors)
    if errors:
        print("Validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("Validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
