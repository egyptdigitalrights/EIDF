from dataclasses import dataclass
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urlparse
import re
import sys

import bleach
import markdown
from markdown.extensions.toc import slugify_unicode

from .ansi import render_block


LANGUAGES = {"en", "ar"}
ALLOWED_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6", "p", "br", "hr", "strong", "b", "em", "i",
    "u", "s", "del", "blockquote", "pre", "code", "ul", "ol", "li", "a", "img",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td", "caption", "details",
    "summary", "sup", "sub", "dl", "dt", "dd", "abbr", "span",
}
IMAGE_SUFFIXES = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}


@dataclass(frozen=True)
class Document:
    slug: str
    lang: str
    kind: str
    title: str
    description: str
    body: str
    plain: str
    raw: str
    date: str = ""
    author: str = ""
    image: str = ""
    draft: bool = False
    source: Path = Path()


def _frontmatter(path):
    text = path.read_text("utf-8-sig")
    match = re.match(r"---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not match:
        return {}, text
    fields = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator:
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields, text[match.end():]


def _asset_reference(path, slug, kind, base_path):
    parsed = urlparse(path)
    if parsed.scheme or parsed.netloc or path.startswith(("/", "#", "data:")):
        return path
    source = Path(path)
    output = (slug + "/" + source.as_posix()) if kind == "research" else source.as_posix()
    prefix = f"{base_path}assets/research/" if kind == "research" else f"{base_path}assets/images/"
    return prefix + output


def _render_markdown(text, source, slug, kind, base_path):
    ansi = []

    def replace_ansi(match):
        marker = f"EIDFANSIBLOCK{len(ansi)}TOKEN"
        ansi.append(render_block(match))
        return f"\n\n{marker}\n\n"

    text = re.sub(r"^```ansi[ \t]*\r?\n(.*?)^```[ \t]*$", replace_ansi, text, flags=re.M | re.S | re.I)
    body = markdown.markdown(
        text, extensions=["extra", "toc"], extension_configs={"toc": {"slugify": slugify_unicode}}
    )
    for index, block in enumerate(ansi):
        body = body.replace(f"<p>EIDFANSIBLOCK{index}TOKEN</p>", block)

    def rewrite_image(match):
        url = match.group(1)
        parsed = urlparse(url)
        if parsed.scheme or parsed.netloc or url.startswith(("/", "data:")):
            return match.group(0)
        image = (source.parent / parsed.path).resolve()
        if not image.is_file():
            raise ValueError(f"{source}: image not found: {parsed.path}")
        relative = image.relative_to(source.parent.resolve()).as_posix()
        return f'src="{_asset_reference(relative, slug, kind, base_path)}"'

    body = re.sub(r'src="([^"]+)"', rewrite_image, body)
    safe = bleach.clean(
        body,
        tags=ALLOWED_TAGS,
        attributes={
            "*": ["id", "class", "title"],
            "a": ["href", "title", "rel"],
            "img": ["src", "alt", "title", "width", "height", "loading"],
            "th": ["align", "colspan", "rowspan"],
            "td": ["align", "colspan", "rowspan"],
            "abbr": ["title"],
        },
        protocols={"http", "https", "mailto"},
        strip=True,
    )
    plain = unescape(" ".join(re.sub(r"<[^>]+>", " ", safe).split()))
    return safe, plain


MONTHS = (
    "january february march april may june july august september october november december",
    "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر",
)


def _derive(fields, text):
    """Fill missing research metadata from the Markdown itself; frontmatter wins."""
    fields = dict(fields)
    title = re.match(r"\s*#[ \t]+(.+?)[ \t]*\n", text)
    if title:
        fields.setdefault("title", title.group(1))
        text = text[title.end():]
    if not fields.get("description"):
        section = re.search(r"^##[ \t]+(?:Abstract|الملخص)[ \t]*\n+(.+)$", text, re.M)
        first = section or re.search(r"^(?![#>*|!\-\s`<])(.+)$", text, re.M)
        if first:
            summary = re.sub(r"[*_`]|\[\^[^\]]*\]|\]\([^)]*\)|\[", "", first.group(1)).strip()
            if len(summary) > 160:
                summary = summary[:157].rsplit(" ", 1)[0] + "…"
            fields["description"] = summary
    if not fields.get("date"):
        for names in MONTHS:
            months = names.split()
            found = re.search(rf"(\d{{1,2}}) ({'|'.join(months)}) (\d{{4}})", text[:1500], re.I)
            if found:
                number = months.index(found.group(2).lower()) + 1
                fields["date"] = f"{found.group(3)}-{number:02d}-{int(found.group(1)):02d}"
    return fields, text


def load(path, base_path="/"):
    path = Path(path)
    fields, text = _frontmatter(path)
    name = re.search(r"(?:^|[-_.])(en|ar)$", path.stem)
    if path.parent.name == "pages" or (
        path.parent.name == "content" and not (path.parent / "pages").is_dir()
    ):
        kind = "page"
        slug, separator, lang = path.stem.rpartition(".")
        if not separator:
            raise ValueError(f"{path}: page filename must end in .en.md or .ar.md")
    else:
        kind = "research"
        slug = path.parent.name.lower()
        lang = name.group(1) if name else path.stem
        if path.parent.parent.name == "research":
            fields, text = _derive(fields, text)
    if lang not in LANGUAGES:
        raise ValueError(f"{path}: language must be en or ar")
    title = fields.get("title", "").strip()
    description = fields.get("description", "").strip()
    if not title:
        raise ValueError(f'{path}: missing required frontmatter field "title"')
    if not description:
        raise ValueError(f'{path}: missing required frontmatter field "description"')
    draft_value = fields.get("draft", "false").lower()
    if draft_value not in {"", "true", "false"}:
        raise ValueError(f"{path}: draft must be true or false")
    published = fields.get("date", "").strip()
    if published:
        try:
            date.fromisoformat(published)
        except ValueError as exc:
            raise ValueError(f"{path}: date must use YYYY-MM-DD") from exc
    body, plain = _render_markdown(text, path, slug, kind, base_path)
    image = fields.get("image", "").strip()
    if image:
        parsed = urlparse(image)
        if not parsed.scheme and not parsed.netloc:
            image_path = (path.parent / parsed.path).resolve()
            if not image_path.is_file():
                raise ValueError(f"{path}: image not found: {parsed.path}")
            image = _asset_reference(
                image_path.relative_to(path.parent.resolve()).as_posix(), slug, kind, base_path
            )
    else:
        cover = re.search(r'<img[^>]+src="([^"]+)"', body)
        image = cover.group(1) if cover else ""
        if not image and kind == "research":
            files = sorted(p for p in path.parent.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES and p.stat().st_size > 100)
            if files:
                image = _asset_reference(files[0].name, slug, kind, base_path)
    return Document(
        slug=slug,
        lang=lang,
        kind=kind,
        title=title,
        description=description,
        body=body,
        plain=plain,
        raw=text,
        date=published,
        author=fields.get("author", "").strip(),
        image=image,
        draft=draft_value == "true",
        source=path,
    )


def discover(content_root=Path("content"), base_path="/"):
    root = Path(content_root)
    pages_dir = root / "pages"
    paths = (
        sorted(pages_dir.glob("*.*.md"))
        if pages_dir.is_dir()
        else sorted(path for path in root.glob("*.*.md") if not path.name.startswith("_"))
    )
    for directory in sorted((root / "research").iterdir()) if (root / "research").is_dir() else ():
        if directory.is_dir() and not directory.name.startswith("_"):
            # en.md, anything-en.md or anything.en.md (same for ar)
            paths.extend(sorted(p for p in directory.glob("*.md") if re.search(r"(?:^|[-_.])(en|ar)$", p.stem)))
    documents = [document for path in paths for document in [load(path, base_path)] if not document.draft]
    seen = set()
    for document in documents:
        key = (document.kind, document.slug, document.lang)
        if key in seen:
            raise ValueError(f"duplicate content page: {document.kind}/{document.slug}/{document.lang}")
        seen.add(key)
    langs_by_slug = {}
    for document in documents:
        langs_by_slug.setdefault((document.kind, document.slug), set()).add(document.lang)
    for (kind, slug), languages in langs_by_slug.items():
        if kind == "research" and languages != LANGUAGES:
            print(f"Warning: research/{slug} is missing a language counterpart", file=sys.stderr)
    return documents
