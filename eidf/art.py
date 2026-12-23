"""Render ANSI artwork to small WebP images at build time (no heavy HTML, no client work)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .ansi import ANSI_RE, _color

CELL_W, CELL_H = 8, 16
PLATE = "#0b0e14"


def render_art(source, target):
    text = Path(source).read_text("utf-8", errors="replace").replace("\r", "")
    rows, row, color, cursor = [], [], "#cccccc", 0

    def feed(chunk):
        nonlocal row
        for char in chunk:
            if char == "\n":
                rows.append(row)
                row = []
            else:
                row.append((char, color))

    for match in ANSI_RE.finditer(text):
        feed(text[cursor:match.start()])
        codes = [int(c or 0) for c in match.group(1).split(";")]
        if codes[:2] == [38, 2] and len(codes) >= 5:
            color = "#%02x%02x%02x" % tuple(codes[2:5])
        elif codes[:2] == [38, 5] and len(codes) >= 3:
            color = _color(codes[2])
        elif codes[0] in (0, 39):
            color = "#cccccc"
        elif 30 <= codes[-1] <= 37:
            color = _color(codes[-1] - 30)
        cursor = match.end()
    feed(text[cursor:] + "\n")
    while rows and not rows[-1]:
        rows.pop()
    width = max(map(len, rows)) * CELL_W
    image = Image.new("RGB", (width, len(rows) * CELL_H), PLATE)
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(size=13)
    for y, line in enumerate(rows):
        for x, (char, fill) in enumerate(line):
            if char != " ":
                draw.text((x * CELL_W, y * CELL_H), char, font=font, fill=fill)
    image.save(target, "WEBP", quality=78, method=6)
    return image.size
