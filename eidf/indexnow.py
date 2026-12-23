import json
from pathlib import Path
import urllib.request

from .render import INDEXNOW_KEY, SITE_URL


def ping(output=Path("dist"), old_path=Path("old.json")):
    try:
        old_hashes = json.loads(old_path.read_text("utf-8"))
    except FileNotFoundError:
        old_hashes = {}
    new_hashes = json.loads((output / "hashes.json").read_text("utf-8"))
    changed = [
        url for url in {*old_hashes, *new_hashes}
        if old_hashes.get(url) != new_hashes.get(url) and url.startswith(SITE_URL)
    ]
    if not changed:
        return
    body = json.dumps(
        {
            "host": SITE_URL.split("/")[2],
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
