#!/usr/bin/env python3
"""News of Thursday 3 December 2026, drawn as one image.

Reads the day's stories from news.json (shipped in this repository) and
renders a newspaper front page to /output/entry.png. Standard library only,
no network, no clock, no randomness: two runs write identical bytes.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py
Grader: python3 -P -s /bot/main.py  (MAKEFUN_OUTPUT_DIR=/output)
"""

import json
import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

NAVY = (16, 35, 63)
WHITE = (255, 255, 255)
INK = (24, 24, 28)
GREY = (110, 116, 124)
LIGHT = (238, 240, 243)
GOLD = (201, 162, 39)


def hex_rgb(text):
    text = text.lstrip("#")
    return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))


# 5x7 bitmap font, uppercase plus digits and punctuation. Each glyph is
# seven rows of five bits, written as strings so the shapes stay readable.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}

CHAR_W = 6  # 5 glyph columns + 1 spacing column, times the scale


class Canvas:
    """An RGB pixel buffer with tiny drawing helpers."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour * (width * height))

    def set(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.pixels[i:i + len(row)] = row

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, colour)

    def line(self, x0, y0, x1, y1, colour, thick=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = round(x0 + (x1 - x0) * s / steps)
            y = round(y0 + (y1 - y0) * s / steps)
            for dx in range(thick):
                for dy in range(thick):
                    self.set(x + dx, y + dy, colour)

    def poly(self, points, colour):
        """Fill a polygon with a scanline fill (points in order)."""
        if not points:
            return
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set(x, y, colour)

    def star(self, cx, cy, r, colour):
        import math
        outer = []
        inner = []
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5
            outer.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            a2 = a + math.pi / 5
            inner.append((cx + r * 0.42 * math.cos(a2),
                          cy + r * 0.42 * math.sin(a2)))
        pts = []
        for k in range(5):
            pts.append(outer[k])
            pts.append(inner[k])
        self.poly([(round(x), round(y)) for x, y in pts], colour)

    def text_width(self, text, scale):
        return sum(CHAR_W * scale for ch in text.upper()) - scale

    def draw_text(self, x, y, text, scale, colour):
        cx = x
        for ch in text.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, colour)
            cx += CHAR_W * scale
        return cx

    def wrap(self, text, scale, max_width):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        lines = []
        for raw in text.upper().split("\n"):
            line = ""
            for word in raw.split(" "):
                trial = (line + " " + word).strip()
                if self.text_width(trial, scale) <= max_width:
                    line = trial
                else:
                    if line:
                        lines.append(line)
                    line = word
            if line:
                lines.append(line)
        return lines


def png_bytes(canvas):
    """Encode the canvas as a deterministic PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        raw.extend(canvas.pixels[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.width, canvas.height,
                       8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------- icons

def draw_icon(canvas, name, x, y, size, accent):
    """A small pictogram for one story, drawn on an accent square."""
    canvas.rect(x, y, size, size, accent)
    cx = x + size // 2
    cy = y + size // 2
    if name == "star":
        canvas.star(cx, cy, size * 9 // 20, GOLD)
        canvas.star(x + size // 5, y + size // 5, size // 10, WHITE)
        canvas.star(x + size * 4 // 5, y + size // 5, size // 10, WHITE)
    elif name == "parliament":
        band = size // 3
        canvas.rect(x, y, size, band, (255, 153, 51))
        canvas.rect(x, y + band, size, band, WHITE)
        canvas.rect(x, y + 2 * band, size, band, (19, 136, 8))
        canvas.disc(cx, cy, size // 6, NAVY)
        canvas.disc(cx, cy, size // 10, WHITE)
    elif name == "storm":
        canvas.disc(cx - size // 5, cy - size // 12, size // 5, WHITE)
        canvas.disc(cx + size // 6, cy - size // 6, size // 4, WHITE)
        canvas.disc(cx + size // 5, cy + size // 12, size // 6, WHITE)
        canvas.rect(cx - size // 3, cy - size // 12, size * 2 // 3,
                    size // 6, WHITE)
        for i, dx in enumerate((-size // 4, 0, size // 4)):
            canvas.line(cx + dx, cy + size // 4, cx + dx - size // 16,
                        cy + size * 7 // 16, (165, 205, 235), 3)
    elif name == "boat":
        canvas.line(x + size // 8, y + size * 3 // 4,
                    x + size * 7 // 8, y + size * 3 // 4, WHITE, 3)
        canvas.line(x + size // 4, y + size * 5 // 6,
                    x + size * 3 // 4, y + size * 5 // 6, WHITE, 3)
        canvas.poly([(x + size // 5, y + size * 7 // 12),
                     (x + size * 4 // 5, y + size * 7 // 12),
                     (x + size * 7 // 10, y + size * 3 // 4),
                     (x + size * 3 // 10, y + size * 3 // 4)], WHITE)
        canvas.poly([(cx, y + size // 6), (cx, y + size // 2),
                     (cx + size // 4, y + size // 2)], GOLD)
        canvas.line(cx, y + size // 6, cx, y + size // 2, INK, 2)
    elif name == "rocket":
        canvas.poly([(cx, y + size // 8),
                     (cx + size // 6, y + size * 3 // 8),
                     (cx - size // 6, y + size * 3 // 8)], WHITE)
        canvas.rect(cx - size // 6, y + size * 3 // 8,
                    size // 3, size // 4, WHITE)
        canvas.disc(cx, y + size // 2, size // 10, accent)
        canvas.poly([(cx - size // 6, y + size * 5 // 8),
                     (cx - size // 3, y + size * 3 // 4),
                     (cx - size // 6, y + size * 5 // 8)], WHITE)
        canvas.poly([(cx + size // 6, y + size * 5 // 8),
                     (cx + size // 3, y + size * 3 // 4),
                     (cx + size // 6, y + size * 5 // 8)], WHITE)
        canvas.poly([(cx - size // 12, y + size * 5 // 8),
                     (cx + size // 12, y + size * 5 // 8),
                     (cx, y + size * 7 // 8)], GOLD)
    elif name == "buildings":
        canvas.rect(x + size // 6, y + size // 3, size // 4,
                    size * 7 // 12, WHITE)
        canvas.rect(x + size * 7 // 12, y + size // 5, size // 4,
                    size * 3 // 4, (220, 224, 230))
        canvas.line(x + size * 7 // 12, y + size // 5,
                    x + size * 5 // 6, y + size * 2 // 5, accent, 4)
        canvas.line(x + size * 5 // 6, y + size * 2 // 5,
                    x + size * 7 // 12, y + size * 3 // 5, accent, 4)
        for wy in (size // 2, size * 2 // 3, size * 5 // 6):
            canvas.rect(x + size // 4, y + wy, size // 12, size // 12, accent)
    else:
        canvas.star(cx, cy, size * 9 // 20, WHITE)


# ---------------------------------------------------------------- layout

def story_block(canvas, story, x, y, w, icon, headline_scale, deck_scale,
                deck_lines, deck_mode="below"):
    """One story: icon, tag, headline, deck. Returns bottom y."""
    accent = hex_rgb(story["accent"])
    canvas.draw_text(x + icon + 16, y, story["tag"], 2, accent)
    hx = x + icon + 16
    hy = y + 22
    hw = w - icon - 16
    lines = canvas.wrap(story["headline"], headline_scale, hw)
    yy = hy
    for line in lines:
        canvas.draw_text(hx, yy, line, headline_scale, INK)
        yy += 7 * headline_scale + 4
    if deck_mode == "right":
        dx, dw = hx, hw
        dy = yy + 4
    else:
        dx, dw = x, w
        dy = max(yy + 4, y + icon + 6)
    deck = canvas.wrap(story["deck"], deck_scale, dw)[:deck_lines]
    for line in deck:
        canvas.draw_text(dx, dy, line, deck_scale, (64, 64, 70))
        dy += 7 * deck_scale + 3
    return dy


def render(data):
    canvas = Canvas(WIDTH, HEIGHT, WHITE)
    # Header band.
    canvas.rect(0, 0, WIDTH, 148, NAVY)
    canvas.rect(0, 148, WIDTH, 4, GOLD)
    canvas.draw_text(32, 26, data["kicker"], 2, GOLD)
    canvas.draw_text(32, 56, data["date"], 6, WHITE)
    canvas.draw_text(32, 116, data["subline"], 2, (190, 198, 210))

    # Lead story.
    lead = data["lead"]
    draw_icon(canvas, lead["icon"], 32, 176, 168, hex_rgb(lead["accent"]))
    story_block(canvas, lead, 32, 176, 960, 168, 6, 3, 3, "right")
    canvas.rect(32, 392, 960, 2, LIGHT)

    # Grid of four stories, two rows of two.
    grid = data["grid"]
    positions = [(32, 412), (512, 412), (32, 624), (512, 624)]
    for story, (gx, gy) in zip(grid, positions):
        draw_icon(canvas, story["icon"], gx, gy, 92,
                  hex_rgb(story["accent"]))
        story_block(canvas, story, gx, gy, 480, 92, 4, 2, 3)
    canvas.rect(32, 612, 960, 2, LIGHT)

    # Bottom story, full width.
    bottom = data["bottom"]
    draw_icon(canvas, bottom["icon"], 32, 856, 64,
              hex_rgb(bottom["accent"]))
    accent = hex_rgb(bottom["accent"])
    canvas.draw_text(112, 856, bottom["tag"], 2, accent)
    canvas.draw_text(112, 880, bottom["headline"], 4, INK)
    canvas.draw_text(112, 916, bottom["deck"], 2, (64, 64, 70))

    # Footer band: ticker + sources.
    canvas.rect(0, 940, WIDTH, 84, NAVY)
    ticker = canvas.wrap(data["ticker"], 2, 960)
    yy = 954
    for line in ticker[:2]:
        canvas.draw_text(32, yy, line, 2, WHITE)
        yy += 7 * 2 + 4
    canvas.draw_text(32, 996, data["sources"], 2, GOLD)
    return canvas


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "news.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    canvas = render(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(canvas))
    os.chmod(path, 0o644)
    size = os.path.getsize(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, WIDTH, HEIGHT))
    if size > 1048576:
        print("ERROR: over the 1 MiB limit", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
