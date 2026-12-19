from pathlib import Path

from rich.text import Text

# WAYANG - 6 huruf bubble tebal (terbaca jelas), 6 baris
WAYANG_BUBBLE = [
    "██╗    ██╗ █████╗ ██╗   ██╗ █████╗ ███╗   ██╗ ██████╗ ",
    "██║    ██║██╔══██╗╚██╗ ██╔╝██╔══██╗████╗  ██║██╔════╝ ",
    "██║ █╗ ██║███████║ ╚████╔╝ ███████║██╔██╗ ██║██║  ███╗",
    "██║███╗██║██╔══██║  ╚██╔╝  ██╔══██║██║╚██╗██║██║   ██║",
    "╚███╔███╔╝██║  ██║   ██║   ██║  ██║██║ ╚████║╚██████╔╝",
    " ╚══╝╚══╝ ╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝ ",
]

_BRAILLE_MAP = [
    (0x01, 0, 0), (0x02, 0, 1), (0x04, 0, 2), (0x40, 0, 3),
    (0x08, 1, 0), (0x10, 1, 1), (0x20, 1, 2), (0x80, 1, 3),
]

_GOLD_DARK = (140, 100, 10)
_GOLD = (205, 160, 30)
_GOLD_HOT = (255, 215, 0)
_GOLD_LIGHT = (255, 240, 160)

_BUBBLE_OUTLINE = "#4a0812"
_BUBBLE_DARK = "#c81e3a"
_BUBBLE = "#ff4560"
_BUBBLE_HOT = "#ff8fa3"
_WHITE = "#ffffff"


def _hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def banner_text() -> Text:
    """WAYANG bubble: outline tebal, isi merah-pink, highlight putih di baris atas."""
    out = Text()
    _total = len(WAYANG_BUBBLE)
    for i, line in enumerate(WAYANG_BUBBLE):
        # outline kiri-kanan
        out.append("▓", style=f"bold {_BUBBLE_OUTLINE}")
        # baris paling atas: highlight putih; tengah: merah-pink; bawah: merah tua
        if i == 0:
            style = f"bold {_WHITE}"
        elif i == 1:
            style = f"bold {_BUBBLE_HOT}"
        elif i in (2, 3):
            style = f"bold {_BUBBLE}"
        else:
            style = f"bold {_BUBBLE_DARK}"
        out.append(line, style=style)
        out.append("▓\n", style=f"bold {_BUBBLE_OUTLINE}")
    return out


def image_to_braille_color(path: str, width: int = 56, threshold: int = 125) -> Text:
    try:
        from PIL import Image
    except ImportError:
        return Text("")
    p = Path(path).expanduser()
    if not p.is_file():
        return Text("")

    try:
        img = Image.open(p).convert("L")
    except Exception:
        return ""
    px_w = max(4, width * 2)
    px_h = max(8, int(img.height * px_w / img.width))
    px_w = (px_w // 2) * 2
    px_h = (px_h // 4) * 4
    img = img.resize((px_w, px_h))
    px = img.load()

    text = Text()
    for y in range(0, px_h, 4):
        for x in range(0, px_w, 2):
            bits = 0
            lums = []
            for bit, dx, dy in _BRAILLE_MAP:
                v = px[x + dx, y + dy]
                if v < threshold:
                    bits |= bit
                    lums.append(v)
            if bits == 0:
                text.append(" ")
                continue
            avg = sum(lums) / len(lums)
            t = 1.0 - (avg / max(1, threshold))
            if t > 0.75:
                color = _GOLD_LIGHT
            elif t > 0.5:
                color = _GOLD_HOT
            elif t > 0.25:
                color = _GOLD
            else:
                color = _GOLD_DARK
            text.append(chr(0x2800 + bits), style=_hex(color))
        text.append("\n")
    return text


def image_to_braille(path: str, width: int = 56, invert: bool = False, threshold: int = 125) -> str:
    return image_to_braille_color(path, width=width, threshold=threshold).plain


def image_to_neofetch(path: str, width: int = 56, threshold: int = 125) -> Text:
    return image_to_braille_color(path, width=width, threshold=threshold)
