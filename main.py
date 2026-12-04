#!/usr/bin/env python3
"""news-image-20261204 -- "Sum up 4 December's world news in one image".

A newspaper poster, 1024x1024, drawn entirely with the Python standard
library.  Hand-rolled PNG encoder (signature / IHDR / IDAT / IEND),
a hand-drawn 5x7 bitmap font, and a small 2-D drawing layer on top of a
plain RGB bytearray canvas.

Deterministic by construction: no clock, no randomness, fixed zlib
compression level, fixed iteration order.  Two runs produce byte-identical
output.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- canvas

W, H = 1024, 1024

PAPER = (247, 242, 231)
PANEL = (255, 253, 247)
INK = (22, 22, 22)
SOFT = (64, 60, 52)
RED = (178, 34, 34)
RULE = (150, 142, 126)
LIGHT = (214, 206, 188)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        x = 0
        y = r
        d = 3 - 2 * r
        while x <= y:
            for px, py in ((cx + x, cy + y), (cx - x, cy + y),
                           (cx + x, cy - y), (cx - x, cy - y),
                           (cx + y, cy + x), (cx - y, cy + x),
                           (cx + y, cy - x), (cx - y, cy - x)):
                self.set(px, py, c)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def polyline(self, points, c):
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            self.line(ax, ay, bx, by, c)


# ------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank.
# Written fresh for this entry.

FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "00100", "00000", "00000", "00000", "00000"),
    ':': ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    ';': ("00000", "00100", "00000", "00000", "00110", "00110", "01000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '(': ("00011", "00100", "01000", "01000", "01000", "00100", "00011"),
    ')': ("11000", "00100", "00010", "00010", "00010", "00100", "11000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '=': ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '*': ("00000", "01010", "01110", "11111", "01110", "01010", "00000"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '@': ("01110", "10001", "10111", "10101", "10111", "10000", "01110"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
}

UNKNOWN = FONT['?']


def text_width(s, scale):
    return len(s) * 6 * scale - scale if s else 0


def draw_text(cv, x, y, s, scale, color):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, UNKNOWN)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    cv.fill_rect(cx + col * scale, y + row * scale,
                                 scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(cv, cx, y, s, scale, color):
    draw_text(cv, cx - text_width(s, scale) // 2, y, s, scale, color)


def wrap_text(s, max_width, scale):
    """Greedy word wrap; returns a list of lines fitting max_width px."""
    s = s.upper()
    lines = []
    for paragraph in s.split('\n'):
        words = paragraph.split(' ')
        cur = ''
        for word in words:
            trial = word if not cur else cur + ' ' + word
            if text_width(trial, scale) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


# --------------------------------------------------------------- emblems
# One small geometric motif per story, drawn inside a centred box.

def emblem(cv, kind, cx, cy, w, h):
    if kind == 0:  # diplomacy: a quad of squares, the fourth stepping out
        s = 30
        gap = 10
        step = 16  # extra gap before the square that leaves the group
        total = 4 * s + 3 * gap + step
        x0 = cx - total // 2
        y0 = cy - s // 2
        for i in range(3):
            cv.fill_rect(x0 + i * (s + gap), y0, s, s, INK)
        cv.rect(x0 + 3 * (s + gap) + step, y0, s, s, RED, 3)
    elif kind == 1:  # humanitarian: globe with a cross of aid
        cv.circle(cx, cy, 28, INK)
        cv.fill_rect(cx - 28, cy - 2, 56, 4, RED)
        cv.fill_rect(cx - 2, cy - 28, 4, 56, RED)
    elif kind == 2:  # war: warning triangle with a blast mark
        top = (cx, cy - 30)
        left = (cx - 30, cy + 24)
        right = (cx + 30, cy + 24)
        cv.polyline([top, left, right, top], RED)
        cv.fill_rect(cx - 2, cy - 12, 4, 20, INK)
        cv.fill_rect(cx - 2, cy + 12, 4, 4, INK)
    elif kind == 3:  # tech: a chip with pins
        cv.rect(cx - 26, cy - 18, 52, 36, INK, 3)
        cv.fill_rect(cx - 12, cy - 8, 24, 16, RED)
        for i in range(3):
            px = cx - 18 + i * 18
            cv.fill_rect(px, cy - 26, 4, 8, INK)
            cv.fill_rect(px, cy + 18, 4, 8, INK)
        for i in range(2):
            py = cy - 9 + i * 18
            cv.fill_rect(cx - 34, py, 8, 4, INK)
            cv.fill_rect(cx + 26, py, 8, 4, INK)
    elif kind == 4:  # sport: a chessboard
        cell = 8
        n = 8
        x0 = cx - n * cell // 2
        y0 = cy - n * cell // 2
        cv.rect(x0 - 2, y0 - 2, n * cell + 4, n * cell + 4, INK, 2)
        for r in range(n):
            for c in range(n):
                if (r + c) % 2 == 0:
                    cv.fill_rect(x0 + c * cell, y0 + r * cell,
                                 cell, cell, INK)
    elif kind == 5:  # nature: a seismograph trace with an epicentre dot
        pts = [(cx - 46, cy + 4), (cx - 30, cy + 4), (cx - 22, cy - 18),
               (cx - 12, cy + 20), (cx - 2, cy - 26), (cx + 8, cy + 16),
               (cx + 16, cy - 8), (cx + 26, cy + 4), (cx + 46, cy + 4)]
        cv.polyline(pts, RED)
        cv.fill_rect(cx - 3, cy - 3, 6, 6, INK)


# ---------------------------------------------------------------- stories

STORIES = [
    ("DIPLOMACY",
     "UAE quits the Sudan Quad",
     "The United Arab Emirates withdraws from the international Quad "
     "grouping working on the Sudan conflict, citing differences over "
     "the approach to peace.",
     "JAGRAN JOSH"),
    ("HUMANITARIAN",
     "UN seeks $2.8bn to stop famine",
     "UN chief Antonio Guterres appeals for $2.8 billion to tackle the "
     "growing risk of famine and malnutrition in the Horn of Africa.",
     "JAGRAN JOSH"),
    ("WAR",
     "Kyiv mall hit on third day of strikes",
     "Moscow bombards Kyiv for a third straight day; a shopping-centre "
     "strike kills at least five people.",
     "JOYOFGREEN.EU"),
    ("TECH",
     "Nvidia chief grilled in US Senate",
     "Nvidia CEO Jensen Huang faces a public grilling in the US Senate, "
     "as the Justice Department subpoenas the chipmaker in a "
     "chip-smuggling probe.",
     "THE DAILY JAGRAN"),
    ("SPORT",
     "Gukesh draws Game 7",
     "Defending world champion D Gukesh draws the seventh game against "
     "Uzbekistan's Javokhir Sindarov at the World Chess Championship "
     "in Geneva.",
     "JAGRAN JOSH"),
    ("NATURE",
     "Magnitude 5.5 quake hits Turkey",
     "A magnitude 5.5 earthquake strikes Turkey's central Corum "
     "province, the disaster management authority says.",
     "JAGRAN JOSH"),
]

TICKER = ("Strongest El Nino on record set to peak in Dec-Jan, says UN - "
          "Nepal flood toll rises to 5,366 - Bad Bunny tops Spotify 2026 "
          "with nearly 20bn streams")


# ---------------------------------------------------------------- layout

def draw_panel(cv, x, y, w, h, idx, story):
    kicker, headline, summary, source = story
    cv.fill_rect(x, y, w, h, PANEL)
    cv.rect(x, y, w, h, INK, 2)
    pad = 16
    inner = w - 2 * pad

    # kicker + red rule
    draw_text(cv, x + pad, y + 14, kicker, 2, RED)
    cv.fill_rect(x + pad, y + 36, inner, 2, RED)

    # emblem strip
    emblem(cv, idx, x + w // 2, y + 74, inner, 64)

    # headline, scale 3
    hy = y + 118
    for line in wrap_text(headline, inner, 3):
        draw_text(cv, x + pad, hy, line, 3, INK)
        hy += 24

    # summary, scale 2
    sy = hy + 10
    for line in wrap_text(summary, inner, 2):
        draw_text(cv, x + pad, sy, line, 2, SOFT)
        sy += 17

    # source tag, bottom of panel
    draw_text(cv, x + pad, y + h - 26, "SRC: " + source, 2, RULE)


def draw_poster():
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    draw_text_centered(cv, W // 2, 26, "THE WORLD IN ONE IMAGE", 5, INK)
    cv.fill_rect(60, 72, W - 120, 2, INK)
    draw_text_centered(cv, W // 2, 82, "FRIDAY, 4 DECEMBER 2026", 3, RED)
    draw_text_centered(cv, W // 2, 112, "SIX STORIES - ONE PAGE - NO NOISE",
                       2, SOFT)
    cv.fill_rect(20, 138, W - 40, 3, INK)
    cv.fill_rect(20, 144, W - 40, 1, INK)

    # ---- story grid, 3 x 2
    margin = 21
    gap = 14
    pw = (W - 2 * margin - 2 * gap) // 3
    ph = 352
    gy = 156
    for i, story in enumerate(STORIES):
        col = i % 3
        row = i // 3
        px = margin + col * (pw + gap)
        py = gy + row * (ph + gap)
        draw_panel(cv, px, py, pw, ph, i, story)

    # ---- footer ticker
    fy = gy + 2 * ph + gap + 16  # 892
    cv.fill_rect(20, fy, W - 40, 3, INK)
    label = "ALSO: "
    lx = 20
    draw_text(cv, lx, fy + 16, label, 2, RED)
    tx = lx + text_width(label, 2) + 8
    first_w = W - 20 - tx
    lines = wrap_text(TICKER, first_w, 2)
    # re-wrap the remainder for full-width lines after the first
    rest_lines = []
    if lines:
        first = lines[0]
        rest = ' '.join(lines[1:])
        rest_lines = wrap_text(rest, W - 40, 2) if rest else []
        draw_text(cv, tx, fy + 16, first, 2, INK)
        ly = fy + 16 + 17
        for line in rest_lines:
            draw_text(cv, 20, ly, line, 2, INK)
            ly += 17
    else:
        ly = fy + 33

    # ---- colophon
    draw_text_centered(cv, W // 2, 972, "4 DECEMBER 2026 - SIX STORIES, ONE PAGE",
                       2, SOFT)
    return cv


# ------------------------------------------------------------ PNG writer

def chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        start = y * cv.w * 3
        raw += cv.px[start:start + cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output/entry.png")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = draw_poster()
    write_png(cv, path)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
