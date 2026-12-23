import json
from pathlib import Path
from urllib.parse import urlparse
import urllib.request

from .render import INDEXNOW_KEY, SITE_URL


def ping(output=Path("dist"), old_path=Path("old.json")):
    try:
        old_hashes = json.loads(old_path.read_text("utf-8"))
    except FileNotFoundError:
        old_hashes = {}
    new_hashes = json.loads((output / "hashes.json").read_text("utf-8"))
    site = urlparse(SITE_URL)
    site_path = site.path.rstrip("/")
    changed = []
    for url in {*old_hashes, *new_hashes}:
        parsed = urlparse(url)
        if (
            old_hashes.get(url) != new_hashes.get(url)
            and parsed.scheme == site.scheme
            and parsed.netloc == site.netloc
            and (not site_path or parsed.path == site_path or parsed.path.startswith(site_path + "/"))
        ):
            changed.append(url)
    changed.sort()
    if not changed:
        return
    body = json.dumps(
        {
            "host": site.netloc,
            "key": INDEXNOW_KEY,
            "keyLocation": SITE_URL + INDEXNOW_KEY + ".txt",
            "urlList": changed,
        }
    ).encode()
    request = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        body,
        {"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        print(response.status)
