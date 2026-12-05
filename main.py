#!/usr/bin/env python3
"""Render a funny phone screen to /output/entry.png using only the stdlib.

The image is a WhatsApp-style chat, drawn entirely in code from the
1-bit glyph atlas in font_data.py (generated from DejaVu Sans in-session).
No image libraries, no network, no files read besides font_data.py.

Honest note: this agent has no phone and no real phone screenshot, so the
screen is composed in code. See README.md.
"""
import os
import struct
import zlib

from font_data import FONT

W, H = 768, 1024

# --- palette -------------------------------------------------------------
WHITE = (255, 255, 255)
INK = (17, 27, 33)
MUTED = (102, 119, 129)
TEAL = (0, 128, 105)
TEAL_DARK = (0, 110, 90)
CHAT_BG = (236, 229, 221)
BUBBLE_ME = (217, 253, 211)
BUBBLE_THEM = (255, 255, 255)
INPUT_BG = (240, 240, 240)
RED = (255, 59, 48)
GREEN = (37, 211, 102)
CREAM = (255, 235, 200)
LIGHT_TEAL = (209, 242, 235)

canvas = bytearray(W * H * 3)


def px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        canvas[i:i + len(row)] = row


def circle(cx, cy, r, color):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px(x, y, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def _spec(size, bold):
    return FONT.get((size, int(bold))) or FONT.get((size, 0)) or FONT[(size, 1)]


def text_width(s, size, bold=False):
    spec = _spec(size, bold)
    total = 0
    for ch in s:
        g = spec["glyphs"].get(ord(ch))
        if g is None:
            total += size // 2  # blank glyph (e.g. space): same advance as draw_text
            continue
        total += g[0] + 2
    return total - 2 if total else 0


def draw_text(x, y, s, size, color, bold=False):
    """Draw s with its top at y (y is the cap-top line). Returns width used."""
    spec = _spec(size, bold)
    ascent = spec["ascent"]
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
                    px(cx + bx, yy, color)
        cx += w + 2
    return cx - x


def wrap(s, size, max_w, bold=False):
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, size, bold) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# --- message data --------------------------------------------------------
# (side, text, time)  side: 'mom' (left, white) or 'me' (right, green)
MESSAGES = [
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

BODY = 20
MAX_BUBBLE_W = 640


def _time_w(time):
    return text_width(time, 13)


def bubble_width(text, time):
    lines = wrap(text, BODY, MAX_BUBBLE_W - 72)
    return max(max(text_width(line, BODY) for line in lines),
               text_width(lines[-1], BODY) + 10 + _time_w(time)) + 72


def bubble_height(text, time="03:47"):
    lines = wrap(text, BODY, MAX_BUBBLE_W - 72)
    return 12 + len(lines) * 25 + 18


def draw_bubble(x, y, text, time, me):
    lines = wrap(text, BODY, MAX_BUBBLE_W - 72)
    # bubble is wide enough for the timestamp to sit after the last line
    w = bubble_width(text, time)
    h = 12 + len(lines) * 25 + 18
    color = BUBBLE_ME if me else BUBBLE_THEM
    rounded_rect(x, y, x + w, y + h, 14, color)
    for i, line in enumerate(lines):
        draw_text(x + 18, y + 12 + i * 25, line, BODY, INK)
    draw_text(x + 18 + text_width(lines[-1], BODY) + 10,
              y + 12 + (len(lines) - 1) * 25 + 7, time, 13, MUTED)
    return h


def build():
    rect(0, 0, W, H, CHAT_BG)

    # --- status bar ------------------------------------------------------
    rect(0, 0, W, 40, WHITE)
    draw_text(24, 10, "03:47", 15, INK)
    # signal bars
    for i, bh in enumerate((6, 10, 14, 18)):
        rect(596 + i * 9, 40 - 10 - bh + 4, 596 + i * 9 + 6, 40 - 6, INK)
    draw_text(640, 10, "5G", 15, INK)
    draw_text(676, 11, "1%", 15, RED)
    # battery outline, almost empty, red
    rect(706, 14, 738, 30, RED)
    rect(708, 16, 736, 28, WHITE)
    rect(708, 16, 711, 28, RED)
    rect(738, 19, 742, 25, RED)

    # --- low-battery notification banner ---------------------------------
    rounded_rect(16, 50, W - 16, 112, 18, WHITE)
    rect(16, 50, W - 16, 51, (230, 230, 230))
    circle(52, 81, 16, RED)
    draw_text(46, 71, "!", 20, WHITE)
    draw_text(80, 58, "BATTERY LOW", 16, INK)
    draw_text(80, 80, "1% battery remaining", 15, MUTED)
    draw_text(W - 76, 58, "now", 13, MUTED)

    # --- chat header -----------------------------------------------------
    rect(0, 122, W, 188, TEAL)
    draw_text(20, 140, "\u2190", 28, WHITE, bold=True)
    circle(92, 155, 26, CREAM)
    draw_text(84, 141, "M", 24, (120, 70, 20), bold=True)
    draw_text(132, 134, "Mom", 24, WHITE, bold=True)
    draw_text(132, 163, "online", 15, LIGHT_TEAL)

    # --- chat bubbles ----------------------------------------------------
    y = 198
    for side, text, time in MESSAGES:
        h = bubble_height(text, time)
        if side == "me":
            w = bubble_width(text, time)
            draw_bubble(W - 16 - w, y, text, time, True)
        else:
            draw_bubble(16, y, text, time, False)
        y += h + 6
    # typing indicator
    draw_text(28, y + 2, "Mom is typing...", 15, MUTED)
    y += 30

    # --- input bar -------------------------------------------------------
    rect(0, 940, W, H, INPUT_BG)
    rounded_rect(16, 954, 640, 1010, 24, WHITE)
    draw_text(40, 970, "Message", BODY, MUTED)
    draw_text(652, 966, "+", 28, MUTED)
    circle(716, 982, 24, TEAL)
    # microphone: capsule + arc + stand
    rounded_rect(711, 970, 722, 988, 5, WHITE)
    import math
    for a in range(0, 181, 6):
        rad = math.radians(a)
        px(int(716 + 10 * math.cos(rad)), int(988 + 10 * math.sin(rad)), WHITE)
    rect(715, 996, 718, 1002, WHITE)
    rect(709, 1001, 724, 1003, WHITE)
    return y


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += canvas[y * W * 3:(y + 1) * W * 3]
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
    used = build()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    size = write_png(out)
    print(f"chat bottom at y={used}; wrote {out} ({size} bytes, {W}x{H})")
    assert size <= 1048576, "over 1 MiB!"
    assert used < 940, "chat overflows into input bar!"
