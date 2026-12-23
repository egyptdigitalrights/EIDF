import re
from html import escape


ANSI_RE = re.compile(r"(?:\x1b|\\x1b|\\033)\[([0-9;]*)m")
BASE_COLORS = ("000000", "aa0000", "00aa00", "aa5500", "0000aa", "aa00aa", "00aaaa", "aaaaaa")
STYLES = {}


def _color(code):
    if code < 8:
        return "#" + BASE_COLORS[code]
    if code < 16:
        colors = ("555555", "ff5555", "55ff55", "ffff55", "5555ff", "ff55ff", "55ffff", "ffffff")
        return "#" + colors[code - 8]
    if code < 232:
        n = code - 16
        levels = (0, 95, 135, 175, 215, 255)
        return "#{:02x}{:02x}{:02x}".format(levels[n // 36], levels[(n // 6) % 6], levels[n % 6])
    value = 8 + (code - 232) * 10
    return "#{:02x}{:02x}{:02x}".format(value, value, value)


def render_ansi(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    foreground = background = None
    bold = False
    output = []
    cursor = 0
    active = ""

    def append_segment(segment):
        if segment:
            safe = escape(segment)
            output.append(f'<span class="{active}">{safe}</span>' if active else safe)

    for match in ANSI_RE.finditer(text):
        append_segment(text[cursor:match.start()])
        codes = [int(code or "0") for code in match.group(1).split(";")]
        index = 0
        while index < len(codes):
            code = codes[index]
            if code == 0:
                foreground = background = None
                bold = False
            elif code == 1:
                bold = True
            elif code == 22:
                bold = False
            elif code == 39:
                foreground = None
            elif code == 49:
                background = None
            elif 30 <= code <= 37:
                foreground = _color(code - 30)
            elif 40 <= code <= 47:
                background = _color(code - 40)
            elif 90 <= code <= 97:
                foreground = _color(code - 90 + 8)
            elif 100 <= code <= 107:
                background = _color(code - 100 + 8)
            elif code in (38, 48) and index + 1 < len(codes):
                is_foreground = code == 38
                mode = codes[index + 1]
                color = None
                if mode == 5 and index + 2 < len(codes) and 0 <= codes[index + 2] <= 255:
                    color = _color(codes[index + 2])
                    index += 2
                elif mode == 2 and index + 4 < len(codes) and all(
                    0 <= value <= 255 for value in codes[index + 2:index + 5]
                ):
                    color = "#{:02x}{:02x}{:02x}".format(*codes[index + 2:index + 5])
                    index += 4
                if color:
                    if is_foreground:
                        foreground = color
                    else:
                        background = color
            index += 1
        active = _style_class(foreground, background, bold)
        cursor = match.end()
    append_segment(text[cursor:])
    return "".join(output)


def _style_class(foreground, background, bold):
    if foreground is None and background is None and not bold:
        return ""
    key = (foreground, background, bold)
    if key not in STYLES:
        name = f"ansi-{len(STYLES)}"
        rules = []
        if foreground:
            rules.append(f"color:{foreground}")
        if background:
            rules.append(f"background-color:{background}")
        if bold:
            rules.append("font-weight:700")
        STYLES[key] = (name, ";".join(rules))
    return STYLES[key][0]


def stylesheet():
    return "".join(
        f".ansi-art .{name}{{{rules}}}" for name, rules in STYLES.values()
    )


def render_block(match):
    return f'<pre class="ansi-art">{render_ansi(match.group(1))}</pre>'
