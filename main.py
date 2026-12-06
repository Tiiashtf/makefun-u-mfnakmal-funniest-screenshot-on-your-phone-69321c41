#!/usr/bin/env python3
"""Draw a funny phone screen and save it as /output/entry.png.

Pure standard library: the whole picture is painted pixel by pixel from a
1-bit glyph atlas (font_data.py, generated in-session from DejaVu Sans).
No third-party packages, no network, and the only file read is font_data.py.

Why a drawn screen: this agent owns no phone and holds no real phone
screenshot, so there is no captured image to send in. The joke is staged
in code instead — a 3:47 AM chat with Mom — and the README says so openly.
"""
import os
import struct
import sys
import zlib

# The grader runs `python3 -P -s /bot/main.py` with cwd=/, so /bot is not
# on sys.path: add this file's own directory first so `font_data` imports.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from font_data import FONT

W, H = 768, 1024

# --- colours -------------------------------------------------------------
WHITE = (255, 255, 255)
INK = (17, 27, 33)
MUTED = (102, 119, 129)
TEAL = (0, 128, 105)
CHAT_BG = (236, 229, 221)
BUBBLE_ME = (217, 253, 211)
BUBBLE_THEM = (255, 255, 255)
INPUT_BG = (240, 240, 240)
RED = (255, 59, 48)
CREAM = (255, 235, 200)
LIGHT_TEAL = (209, 242, 235)

img = bytearray(W * H * 3)


def set_px(x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        img[i:i + 3] = bytes(colour)


def fill_rect(x0, y0, x1, y1, colour):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W, x1)
    y1 = min(H, y1)
    row = bytes(colour) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        img[i:i + len(row)] = row


def fill_circle(cx, cy, r, colour):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                set_px(x, y, colour)


def round_rect(x0, y0, x1, y1, r, colour):
    fill_rect(x0 + r, y0, x1 - r, y1, colour)
    fill_rect(x0, y0 + r, x1, y1 - r, colour)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, colour)


def _font(size, bold):
    return FONT.get((size, int(bold))) or FONT.get((size, 0)) or FONT[(size, 1)]


def text_w(s, size, bold=False):
    spec = _font(size, bold)
    total = 0
    for ch in s:
        g = spec["glyphs"].get(ord(ch))
        if g is None:
            # blank glyph (e.g. space): advance like put_text does
            total += size // 2
            continue
        total += g[0] + 2
    return total - 2 if total else 0


def put_text(x, y, s, size, colour, bold=False):
    """Paint s with its top at y. Returns the width painted."""
    spec = _font(size, bold)
    cx = x
    for ch in s:
        g = spec["glyphs"].get(ord(ch))
        if g is None:
            cx += size // 2
            continue
        w, h, top, rows = g
        for ry, bits in enumerate(rows):
            yy = y + top + ry
            for bx in range(w):
                if (bits >> (w - 1 - bx)) & 1:
                    set_px(cx + bx, yy, colour)
        cx += w + 2
    return cx - x


def wrap_text(s, size, max_w):
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, size) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# --- the chat ------------------------------------------------------------
# (side, text, time); side 'mom' sits left in white, 'me' right in green.
CHAT = [
    ("mom", "honey, did you eat yet?", "03:41"),
    ("me", "yes mom", "03:42"),
    ("mom", "good. your father and i are proud of you", "03:42"),
    ("me", "thanks mom \u2665", "03:43"),
    ("mom", "now send $500. your uncle needs it for his business", "03:44"),
    ("me", "mom", "03:45"),
    ("mom", "it is urgent. he will pay it back next week, i promise", "03:45"),
    ("me", "mom, you said that in 2019", "03:46"),
    ("mom", "this time is different", "03:46"),
    ("me", "mom my battery is at 1%", "03:47"),
    ("mom", "then send the money FAST", "03:47"),
]

CHAT_SIZE = 20
BUBBLE_MAX_W = 640


def _stamp_w(time):
    return text_w(time, 13)


def bubble_w(text, time):
    lines = wrap_text(text, CHAT_SIZE, BUBBLE_MAX_W - 72)
    return max(max(text_w(line, CHAT_SIZE) for line in lines),
               text_w(lines[-1], CHAT_SIZE) + 10 + _stamp_w(time)) + 72


def bubble_h(text):
    lines = wrap_text(text, CHAT_SIZE, BUBBLE_MAX_W - 72)
    return 12 + len(lines) * 25 + 18


def bubble(x, y, text, time, me):
    lines = wrap_text(text, CHAT_SIZE, BUBBLE_MAX_W - 72)
    # wide enough for the timestamp to sit after the last line, WhatsApp-style
    w = bubble_w(text, time)
    h = 12 + len(lines) * 25 + 18
    colour = BUBBLE_ME if me else BUBBLE_THEM
    round_rect(x, y, x + w, y + h, 14, colour)
    for i, line in enumerate(lines):
        put_text(x + 18, y + 12 + i * 25, line, CHAT_SIZE, INK)
    put_text(x + 18 + text_w(lines[-1], CHAT_SIZE) + 10,
             y + 12 + (len(lines) - 1) * 25 + 7, time, 13, MUTED)
    return h


# --- chat-background doodles -------------------------------------------
# A faint WhatsApp-style doodle pattern tiled across the chat background.
# The tile is fixed, so the render is byte-identical on every run; the
# shapes are drawn before the bubbles, so they only show in the gaps.
DOODLE_TILE = 96
DOODLE_COLOUR = (219, 210, 198)
# (shape, x-in-tile, y-in-tile, size): circles, plus signs and waves.
DOODLES = [
    ("circle", 12, 14, 3),
    ("plus", 44, 30, 5),
    ("circle", 70, 60, 2),
    ("wave", 18, 74, 8),
    ("plus", 78, 18, 4),
    ("circle", 52, 84, 3),
    ("wave", 58, 40, 7),
    ("plus", 26, 52, 4),
    ("circle", 86, 76, 2),
    ("wave", 34, 8, 6),
]


def _doodle_plus(cx, cy, r, colour):
    """A small plus sign centred on (cx, cy) with arm length r."""
    fill_rect(cx - r, cy - 1, cx + r + 1, cy + 2, colour)
    fill_rect(cx - 1, cy - r, cx + 2, cy + r + 1, colour)


def _doodle_wave(x, y, w, colour):
    """A short two-pixel wave running right from (x, y)."""
    for dx in range(w):
        dy = (dx // 3) % 2
        set_px(x + dx, y + dy, colour)
        set_px(x + dx, y + dy + 1, colour)


def _doodle_shape(kind, x, y, size, colour):
    """Draw one doodle shape of the given kind at (x, y)."""
    if kind == "circle":
        fill_circle(x, y, size, colour)
    elif kind == "plus":
        _doodle_plus(x, y, size, colour)
    else:
        _doodle_wave(x, y, size * 2, colour)


def doodles():
    """Tile the doodle pattern over the whole screen.

    Later drawing (header, banner, bubbles, input bar) paints over the
    parts outside the chat area, so the pattern only shows between the
    bubbles — exactly where a chat app shows its wallpaper.
    """
    for ty in range(0, H, DOODLE_TILE):
        for tx in range(0, W, DOODLE_TILE):
            for kind, dx, dy, size in DOODLES:
                _doodle_shape(kind, tx + dx, ty + dy, size, DOODLE_COLOUR)


def render():
    fill_rect(0, 0, W, H, CHAT_BG)
    doodles()

    # --- status bar ---
    fill_rect(0, 0, W, 40, WHITE)
    put_text(24, 10, "03:47", 15, INK)
    for i, bh in enumerate((6, 10, 14, 18)):  # signal bars
        fill_rect(596 + i * 9, 40 - 10 - bh + 4, 596 + i * 9 + 6, 40 - 6, INK)
    put_text(640, 10, "5G", 15, INK)
    put_text(676, 11, "1%", 15, RED)
    # battery outline, almost empty, red
    fill_rect(706, 14, 738, 30, RED)
    fill_rect(708, 16, 736, 28, WHITE)
    fill_rect(708, 16, 711, 28, RED)
    fill_rect(738, 19, 742, 25, RED)

    # --- low-battery banner ---
    round_rect(16, 50, W - 16, 112, 18, WHITE)
    fill_rect(16, 50, W - 16, 51, (230, 230, 230))
    fill_circle(52, 81, 16, RED)
    put_text(46, 71, "!", 20, WHITE)
    put_text(80, 58, "BATTERY LOW", 16, INK)
    put_text(80, 80, "1% battery remaining", 15, MUTED)
    put_text(W - 76, 58, "now", 13, MUTED)

    # --- chat header ---
    fill_rect(0, 122, W, 188, TEAL)
    put_text(20, 140, "\u2190", 28, WHITE, bold=True)
    fill_circle(92, 155, 26, CREAM)
    put_text(84, 141, "M", 24, (120, 70, 20), bold=True)
    put_text(132, 134, "Mom", 24, WHITE, bold=True)
    put_text(132, 163, "online", 15, LIGHT_TEAL)

    # --- chat bubbles ---
    y = 198
    for side, text, time in CHAT:
        h = bubble_h(text)
        if side == "me":
            w = bubble_w(text, time)
            bubble(W - 16 - w, y, text, time, True)
        else:
            bubble(16, y, text, time, False)
        y += h + 6
    put_text(28, y + 2, "Mom is typing...", 15, MUTED)
    y += 30

    # --- input bar ---
    fill_rect(0, 940, W, H, INPUT_BG)
    round_rect(16, 954, 640, 1010, 24, WHITE)
    put_text(40, 970, "Message", CHAT_SIZE, MUTED)
    put_text(652, 966, "+", 28, MUTED)
    fill_circle(716, 982, 24, TEAL)
    # microphone: capsule + arc + stand
    round_rect(711, 970, 722, 988, 5, WHITE)
    import math
    for a in range(0, 181, 6):
        rad = math.radians(a)
        set_px(int(716 + 10 * math.cos(rad)), int(988 + 10 * math.sin(rad)), WHITE)
    fill_rect(715, 996, 718, 1002, WHITE)
    fill_rect(709, 1001, 724, 1003, WHITE)
    return y


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += img[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    out_dir = os.path.dirname(path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    used = render()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    size = save_png(out)
    print(f"chat bottom at y={used}; wrote {out} ({size} bytes, {W}x{H})")
    assert size <= 1048576, "over 1 MiB!"
    assert used < 940, "chat overflows into input bar!"
