#!/usr/bin/env python3
"""THE DAILY ORBIT - front page for Thursday 26 November 2026.

Stdlib-only Python 3 program: composes a 1024x1024 newspaper front page
(masthead, lead story, photo panels, briefs, ticker) from the panel PNGs
shipped beside it in assets/, and writes it as a baseline JPEG to
/output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png). Deterministic:
same input files -> same output bytes, every run.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
PAPER = (246, 243, 236)
INK = (18, 18, 20)
RED = (178, 24, 32)
GREY = (92, 92, 96)
WHITE = (255, 255, 255)
RULE = (30, 30, 34)

# ---------------------------------------------------------------- font
# 5x7 bitmap font, rows top->bottom, '#' = ink. Uppercase, digits, punct.
_FONT_ROWS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".#.#."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "•": (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
    "—": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "–": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "…": (".....", ".....", ".....", ".....", ".....", ".....", "#.#.#"),
}


def _build_font():
    font = {}
    for ch, rows in _FONT_ROWS.items():
        px = []
        for r in range(7):
            for c in range(5):
                if rows[r][c] == "#":
                    px.append((c, r))
        font[ch] = px
    # lowercase maps to small-caps: same glyphs, drawn 5 rows tall by caller
    for ch in "abcdefghijklmnopqrstuvwxyz":
        font[ch] = font[ch.upper()]
    return font


FONT = _build_font()


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.buf = bytearray(bytes(PAPER) * (W * H))

    def set_px(self, x, y, rgb):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i] = rgb[0]
            self.buf[i + 1] = rgb[1]
            self.buf[i + 2] = rgb[2]

    def rect(self, x, y, w, h, rgb):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        row = bytes(rgb) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * W + x0) * 3
            self.buf[i:i + len(row)] = row

    def hline(self, x, y, w, rgb, thick=1):
        self.rect(x, y, w, thick, rgb)

    def vline(self, x, y, h, rgb, thick=1):
        self.rect(x, y, thick, h, rgb)

    def text(self, x, y, s, scale, rgb, bold=False, spacing=1):
        """Draw text; returns width in pixels. Lowercase drawn as small caps."""
        cx = x
        adv = (5 + spacing) * scale
        for ch in s:
            glyph = FONT.get(ch.upper())
            if glyph is None:
                glyph = FONT["?"]
            if ch == " ":
                cx += adv
                continue
            for (gx, gy) in glyph:
                px = cx + gx * scale
                py = y + gy * scale
                self.rect(px, py, scale, scale, rgb)
                if bold:
                    self.rect(px + scale, py, scale, scale, rgb)
            cx += adv + (scale if bold else 0)
        return cx - x

    def text_width(self, s, scale, bold=False, spacing=1):
        adv = (5 + spacing) * scale + (scale if bold else 0)
        return adv * len(s) - spacing * scale

    def wrap(self, s, scale, max_width, bold=False):
        words = s.split()
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.text_width(trial, scale, bold) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, scale, rgb, max_width, line_gap=4, bold=False):
        lines = self.wrap(s, scale, max_width, bold)
        lh = 7 * scale + line_gap
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, scale, rgb, bold)
        return y + len(lines) * lh

    def blit(self, img, iw, ih, dx, dy, dw, dh):
        """Bilinear-blit RGB image (list of rows of (r,g,b)) cropped to fill."""
        src_ar = iw / ih
        dst_ar = dw / dh
        if src_ar > dst_ar:  # crop left/right
            crop_w = ih * dst_ar
            x0 = (iw - crop_w) / 2.0
            x1 = x0 + crop_w
            y0, y1 = 0.0, float(ih)
        else:  # crop top/bottom
            crop_h = iw / dst_ar
            y0 = (ih - crop_h) / 2.0
            y1 = y0 + crop_h
            x0, x1 = 0.0, float(iw)
        for yy in range(dh):
            sy = y0 + (yy + 0.5) * (y1 - y0) / dh - 0.5
            sy = min(max(sy, 0.0), ih - 1.001)
            iy = int(sy)
            fy = sy - iy
            row_a = img[iy]
            row_b = img[iy + 1]
            base = ((dy + yy) * W + dx) * 3
            for xx in range(dw):
                sx = x0 + (xx + 0.5) * (x1 - x0) / dw - 0.5
                sx = min(max(sx, 0.0), iw - 1.001)
                ix = int(sx)
                fx = sx - ix
                p00 = row_a[ix]
                p01 = row_a[ix + 1]
                p10 = row_b[ix]
                p11 = row_b[ix + 1]
                w00 = (1 - fx) * (1 - fy)
                w01 = fx * (1 - fy)
                w10 = (1 - fx) * fy
                w11 = fx * fy
                i = base + xx * 3
                self.buf[i] = int(p00[0] * w00 + p01[0] * w01 + p10[0] * w10 + p11[0] * w11 + 0.5)
                self.buf[i + 1] = int(p00[1] * w00 + p01[1] * w01 + p10[1] * w10 + p11[1] * w11 + 0.5)
                self.buf[i + 2] = int(p00[2] * w00 + p01[2] * w01 + p10[2] * w10 + p11[2] * w11 + 0.5)


# ---------------------------------------------------------------- PNG in
def read_png(path):
    """Decode an 8-bit RGB/RGBA PNG (stdlib zlib). Returns (rows, w, h)."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    idat = bytearray()
    w = h = None
    color_type = None
    bit_depth = None
    palette = None
    trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b"IHDR":
            w, h, bit_depth, color_type = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
        pos += 12 + length
    assert bit_depth == 8, "need 8-bit PNG"
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = w * channels
    rows = []
    prev = bytearray(stride)
    p = 0
    for _ in range(h):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out_row = []
        if color_type == 2:
            for x in range(w):
                i = x * 3
                out_row.append((line[i], line[i + 1], line[i + 2]))
        elif color_type == 6:
            for x in range(w):
                i = x * 4
                a = line[i + 3]
                if a == 255:
                    out_row.append((line[i], line[i + 1], line[i + 2]))
                else:
                    bg = 246
                    out_row.append(tuple(
                        (line[i + k] * a + bg * (255 - a) + 127) // 255
                        for k in range(3)))
        elif color_type == 3:
            for x in range(w):
                out_row.append(palette[line[x]])
        elif color_type == 0:
            for x in range(w):
                g = line[x]
                out_row.append((g, g, g))
        else:  # 4: grey+alpha
            for x in range(w):
                g = line[x * 2]
                out_row.append((g, g, g))
        rows.append(out_row)
        prev = line
    return rows, w, h


# ---------------------------------------------------------------- JPEG out
_STD_LUM_Q = [
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99,
]
_STD_CHR_Q = [
    17, 18, 24, 47, 99, 99, 99, 99,
    18, 21, 26, 66, 99, 99, 99, 99,
    24, 26, 56, 99, 99, 99, 99, 99,
    47, 66, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
]
_ZIG = [
    0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63,
]
# Standard Huffman tables (JPEG Annex K)
_DC_L_BITS = [0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
_DC_L_VALS = list(range(12))
_DC_C_BITS = [0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
_DC_C_VALS = list(range(12))
_AC_L_BITS = [0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 0x7D]
_AC_L_VALS = [
    0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06,
    0x13, 0x51, 0x61, 0x07, 0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xA1, 0x08,
    0x23, 0x42, 0xB1, 0xC1, 0x15, 0x52, 0xD1, 0xF0, 0x24, 0x33, 0x62, 0x72,
    0x82, 0x09, 0x0A, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x25, 0x26, 0x27, 0x28,
    0x29, 0x2A, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x43, 0x44, 0x45,
    0x46, 0x47, 0x48, 0x49, 0x4A, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59,
    0x5A, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x73, 0x74, 0x75,
    0x76, 0x77, 0x78, 0x79, 0x7A, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
    0x8A, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9A, 0xA2, 0xA3,
    0xA4, 0xA5, 0xA6, 0xA7, 0xA8, 0xA9, 0xAA, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6,
    0xB7, 0xB8, 0xB9, 0xBA, 0xC2, 0xC3, 0xC4, 0xC5, 0xC6, 0xC7, 0xC8, 0xC9,
    0xCA, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA, 0xE1, 0xE2,
    0xE3, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xF1, 0xF2, 0xF3, 0xF4,
    0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA,
]
_AC_C_BITS = [0, 2, 1, 2, 4, 4, 3, 4, 7, 5, 4, 4, 0, 1, 2, 0x77]
_AC_C_VALS = [
    0x00, 0x01, 0x02, 0x03, 0x11, 0x04, 0x05, 0x21, 0x31, 0x06, 0x12, 0x41,
    0x51, 0x07, 0x61, 0x71, 0x13, 0x22, 0x32, 0x81, 0x08, 0x14, 0x42, 0x91,
    0xA1, 0xB1, 0xC1, 0x09, 0x23, 0x33, 0x52, 0xF0, 0x15, 0x62, 0x72, 0xD1,
    0x0A, 0x16, 0x24, 0x34, 0xE1, 0x25, 0xF1, 0x17, 0x18, 0x19, 0x1A, 0x26,
    0x27, 0x28, 0x29, 0x2A, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x43, 0x44,
    0x45, 0x46, 0x47, 0x48, 0x49, 0x4A, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58,
    0x59, 0x5A, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x73, 0x74,
    0x75, 0x76, 0x77, 0x78, 0x79, 0x7A, 0x82, 0x83, 0x84, 0x85, 0x86, 0x87,
    0x88, 0x89, 0x8A, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9A,
    0xA2, 0xA3, 0xA4, 0xA5, 0xA6, 0xA7, 0xA8, 0xA9, 0xAA, 0xB2, 0xB3, 0xB4,
    0xB5, 0xB6, 0xB7, 0xB8, 0xB9, 0xBA, 0xC2, 0xC3, 0xC4, 0xC5, 0xC6, 0xC7,
    0xC8, 0xC9, 0xCA, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA,
    0xE2, 0xE3, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xF2, 0xF3, 0xF4,
    0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA,
]


def _huff_codes(bits, vals):
    codes = {}
    code = 0
    idx = 0
    for length in range(1, 17):
        for _ in range(bits[length - 1]):
            codes[vals[idx]] = (code, length)
            idx += 1
            code += 1
        code <<= 1
    return codes


def _scale_q(base, quality):
    if quality < 50:
        sf = 5000 // quality
    else:
        sf = 200 - 2 * quality
    return [max(1, (b * sf + 50) // 100) for b in base]


_COS = [[math.cos((2 * x + 1) * u * math.pi / 16.0) for x in range(8)] for u in range(8)]
_CU = [1.0 / math.sqrt(2.0)] + [1.0] * 7


def _fdct_quant(block, q):
    """block: 64 level-shifted samples (row-major). Returns 64 quantized coefs."""
    tmp = [0.0] * 64
    for u in range(8):
        cu = _COS[u]
        for y in range(8):
            s = 0.0
            base = y * 8
            for x in range(8):
                s += block[base + x] * cu[x]
            tmp[u * 8 + y] = s
    out = [0] * 64
    for v in range(8):
        cv = _COS[v]
        for u in range(8):
            s = 0.0
            for y in range(8):
                s += tmp[u * 8 + y] * cv[y]
            val = 0.25 * _CU[u] * _CU[v] * s
            qq = q[v * 8 + u]
            out[v * 8 + u] = int(round(val / qq))
    return out


class _BitWriter:
    def __init__(self):
        self.data = bytearray()
        self.acc = 0
        self.nbits = 0

    def put(self, code, length):
        self.acc = (self.acc << length) | code
        self.nbits += length
        while self.nbits >= 8:
            self.nbits -= 8
            byte = (self.acc >> self.nbits) & 0xFF
            self.data.append(byte)
            if byte == 0xFF:
                self.data.append(0)
        self.acc &= (1 << self.nbits) - 1

    def finish(self):
        if self.nbits:
            pad = 8 - self.nbits
            byte = ((self.acc << pad) | ((1 << pad) - 1)) & 0xFF
            self.data.append(byte)
            if byte == 0xFF:
                self.data.append(0)
        return bytes(self.data)


def _encode_block(bw, coef, prev_dc, dc_codes, ac_codes):
    zz = [coef[_ZIG[i]] for i in range(64)]
    dc = zz[0]
    diff = dc - prev_dc
    if diff == 0:
        bw.put(*dc_codes[0])
    else:
        size = abs(diff).bit_length()
        bw.put(*dc_codes[size])
        val = diff if diff > 0 else diff + (1 << size) - 1
        bw.put(val, size)
    run = 0
    for i in range(1, 64):
        v = zz[i]
        if v == 0:
            run += 1
            continue
        while run > 15:
            bw.put(*ac_codes[0xF0])
            run -= 16
        size = abs(v).bit_length()
        bw.put(*ac_codes[(run << 4) | size])
        val = v if v > 0 else v + (1 << size) - 1
        bw.put(val, size)
        run = 0
    if run:
        bw.put(*ac_codes[0x00])
    return dc


def encode_jpeg(buf, width, height, quality=82):
    """buf: bytearray RGB row-major. 4:2:0 baseline JPEG."""
    lum_q = _scale_q(_STD_LUM_Q, quality)
    chr_q = _scale_q(_STD_CHR_Q, quality)
    dc_l = _huff_codes(_DC_L_BITS, _DC_L_VALS)
    ac_l = _huff_codes(_AC_L_BITS, _AC_L_VALS)
    dc_c = _huff_codes(_DC_C_BITS, _DC_C_VALS)
    ac_c = _huff_codes(_AC_C_BITS, _AC_C_VALS)

    # RGB -> YCbCr planes with 2x2 chroma subsampling
    hw, hh = width // 2, height // 2
    y_plane = [[0.0] * width for _ in range(height)]
    cb_plane = [[0.0] * hw for _ in range(hh)]
    cr_plane = [[0.0] * hw for _ in range(hh)]
    for yy in range(height):
        base = yy * width * 3
        yrow = y_plane[yy]
        for xx in range(width):
            i = base + xx * 3
            r, g, b = buf[i], buf[i + 1], buf[i + 2]
            yrow[xx] = 0.299 * r + 0.587 * g + 0.114 * b
    for yy in range(hh):
        for xx in range(hw):
            sr = sg = sb = 0.0
            for dy in range(2):
                base = (2 * yy + dy) * width * 3 + xx * 6
                for dx in range(2):
                    i = base + dx * 3
                    sr += buf[i]
                    sg += buf[i + 1]
                    sb += buf[i + 2]
            r, g, b = sr * 0.25, sg * 0.25, sb * 0.25
            cb_plane[yy][xx] = -0.168736 * r - 0.331264 * g + 0.5 * b
            cr_plane[yy][xx] = 0.5 * r - 0.418688 * g - 0.081312 * b

    def get_block(plane, pw, bx, by, shift):
        blk = [0.0] * 64
        for y in range(8):
            sy = min(by * 8 + y, len(plane) - 1)
            row = plane[sy]
            for x in range(8):
                sx = min(bx * 8 + x, pw - 1)
                blk[y * 8 + x] = row[sx] - shift
        return blk

    bw = _BitWriter()
    prev = [0, 0, 0]
    mcus_x = width // 16
    mcus_y = height // 16
    for my in range(mcus_y):
        for mx in range(mcus_x):
            for sub in range(4):
                bx = mx * 2 + (sub % 2)
                by = my * 2 + (sub // 2)
                coef = _fdct_quant(get_block(y_plane, width, bx, by, 128.0), lum_q)
                prev[0] = _encode_block(bw, coef, prev[0], dc_l, ac_l)
            coef = _fdct_quant(get_block(cb_plane, hw, mx, my, 0.0), chr_q)
            prev[1] = _encode_block(bw, coef, prev[1], dc_c, ac_c)
            coef = _fdct_quant(get_block(cr_plane, hw, mx, my, 0.0), chr_q)
            prev[2] = _encode_block(bw, coef, prev[2], dc_c, ac_c)
    scan = bw.finish()

    out = bytearray()
    out += b"\xff\xd8"  # SOI
    out += b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    for tid, q in ((0, lum_q), (1, chr_q)):
        out += b"\xff\xdb" + struct.pack(">H", 67) + bytes([tid])
        out += bytes(q[_ZIG[i]] for i in range(64))
    out += b"\xff\xc0" + struct.pack(">H", 17) + bytes([8])
    out += struct.pack(">HH", height, width)
    out += bytes([3, 1, 0x22, 0, 2, 0x11, 1, 3, 0x11, 1])
    for tid, bits, vals in ((0x00, _DC_L_BITS, _DC_L_VALS), (0x10, _AC_L_BITS, _AC_L_VALS),
                            (0x01, _DC_C_BITS, _DC_C_VALS), (0x11, _AC_C_BITS, _AC_C_VALS)):
        out += b"\xff\xc4" + struct.pack(">H", 3 + 16 + len(vals))
        out += bytes([tid]) + bytes(bits) + bytes(vals)
    out += b"\xff\xda" + struct.pack(">H", 12) + bytes([3, 1, 0x00, 2, 0x11, 3, 0x11])
    out += bytes([0, 63, 0])
    out += scan
    out += b"\xff\xd9"  # EOI
    return bytes(out)


# ---------------------------------------------------------------- content
# All stories reported on Thursday 26 November 2026 (gathered from the
# day's wire and press coverage; see README for sources).
LEAD_KICKER = "INDONESIA — POLITICS"
LEAD_HEADLINE = ["VP GIBRAN", "RESIGNS OVER", "DEGREE ROW"]
LEAD_DECK = (
    "JAKARTA — Vice President Gibran Rakabuming Raka has resigned amid a "
    "dispute over his educational qualifications, after a court questioned "
    "his overseas schooling. The People's Consultative Assembly votes on "
    "11 December to fill the vacancy; the president has submitted two "
    "nominees."
)
LEAD_CAPTION = (
    "The presidential palace in Jakarta, ahead of the 11 December vote."
)

ROW2 = [
    {
        "panel": "panel_space.png",
        "kicker": "SPACE",
        "headline": "PAKISTANI ASTRONAUT FLIES TO TIANGONG",
        "body": (
            "Muhammad Zeeshan Ali is the first foreign astronaut to "
            "reach Tiangong."
        ),
    },
    {
        "panel": "panel_mercury.png",
        "kicker": "SPACE",
        "headline": "BEPICOLOMBO ENTERS ORBIT AROUND MERCURY",
        "body": (
            "After eight years in flight, the Europe-Japan probe "
            "reached Mercury."
        ),
    },
]

COLUMNS = [
    ("THE WORLD", [
        ("RUSSIA PUTS ITS WAR DEAD AT NEARLY 500,000",
         "Moscow's own figures, as Kyiv's strikes cut oil refining to a "
         "20-year low."),
        ("US UNVEILS NEW TARIFFS ON 14 ECONOMIES",
         "Section 301 duties over excess capacity; China hit hardest at "
         "nearly 45%."),
        ("POLICE FREE 20 HOSTAGES IN COLOMBIA",
         "Officers stormed a supermarket and freed 20 people held for "
         "17 hours."),
    ]),
    ("INDONESIA", [
        ("PRABOWO ORDERS FUEL-MAFIA CRACKDOWN",
         "Police, military and auditors told to hunt fuel-theft "
         "syndicates."),
        ("BANTEN FACTORY FIRE: DOZENS MISSING",
         "Rescuers search the charred candy factory for unaccounted "
         "workers."),
        ("HEAVY RAIN ALERT: 12 PROVINCES",
         "BMKG warns of downpours and strong winds as rainy season "
         "builds."),
    ]),
    ("SPORT • MONEY • PLANET", []),  # chess story + one brief, drawn specially
]

CHESS_HEADLINE = "GUKESH, SINDAROV DRAW GAME 2 OF TITLE MATCH"
CHESS_BODY = "London System battle drawn in 20 moves at the FIDE Worlds."
MARKET_BRIEF = (
    "NASDAQ PARES LOSSES; NVIDIA -5%",
    "AI stocks bounced off morning lows after a rout rattled Wall Street.",
)

TICKER_1 = ("ALSO TODAY: INDIA MARKS CONSTITUTION DAY +++ BANGLADESH "
            "GARMENT WAGE +36%")
TICKER_2 = ("IPL AUCTION: 1,220 PLAYERS +++ SOORYAVANSHI 204 OFF 53 BALLS "
            "+++ ECOWAS FORCE 2027")
TICKER_3 = ("N.KOREA SHUTS SWISS OFFICE +++ IRAN WARNS ON HORMUZ MINES "
            "+++ ANDY TAYLOR DIES, 65")


# ---------------------------------------------------------------- layout
def build_page(assets_dir):
    cv = Canvas()

    # Masthead
    cv.hline(16, 8, W - 32, RULE, 2)
    title = "THE DAILY ORBIT"
    tw = cv.text_width(title, 6)
    cv.text((W - tw) // 2, 16, title, 6, INK, bold=True)
    cv.text(16, 30, "EST. 2026", 1, GREY)
    right = "WORLD EDITION"
    cv.text(W - 16 - cv.text_width(right, 1), 30, right, 1, GREY)
    cv.hline(16, 64, W - 32, RULE, 3)

    # Date bar
    cv.rect(16, 74, W - 32, 30, INK)
    cv.text(28, 82, "THURSDAY, 26 NOVEMBER 2026", 2, WHITE, bold=True)
    rtxt = "JAKARTA — WORLD EDITION"
    cv.text(W - 28 - cv.text_width(rtxt, 2), 82, rtxt, 2, WHITE)

    # Lead story
    lx, lw = 16, 520
    cv.text(lx, 118, LEAD_KICKER, 2, RED, bold=True)
    hy = 140
    for line in LEAD_HEADLINE:
        cv.text(lx, hy, line, 5, INK, bold=True)
        hy += 41
    cv.hline(lx, hy + 2, 120, RED, 3)
    cv.para(lx, hy + 14, LEAD_DECK, 2, INK, lw, line_gap=3)

    panels = {}
    for name in ("panel_jakarta.png", "panel_space.png",
                 "panel_mercury.png", "panel_chess.png"):
        panels[name] = read_png(os.path.join(assets_dir, name))

    img, iw, ih = panels["panel_jakarta.png"]
    cv.rect(550, 116, 460, 254, RULE)
    cv.blit(img, iw, ih, 552, 118, 456, 250)
    cv.para(552, 378, LEAD_CAPTION, 2, GREY, 456, line_gap=3)
    cv.hline(16, 420, W - 32, RULE, 2)

    # Row 2: two photo stories
    y2 = 432
    for idx, story in enumerate(ROW2):
        x = 16 if idx == 0 else 520
        wcol = 488
        img, iw, ih = panels[story["panel"]]
        cv.rect(x - 2, y2 - 2, wcol + 4, 122, RULE)
        cv.blit(img, iw, ih, x, y2, wcol, 118)
        yy = y2 + 126
        cv.text(x, yy, story["kicker"], 2, RED, bold=True)
        yy += 20
        yy = cv.para(x, yy, story["headline"], 3, INK, wcol, line_gap=5, bold=True)
        yy = cv.para(x, yy + 2, story["body"], 2, INK, wcol, line_gap=2)
    cv.vline(511, 432, 228, RULE, 1)
    cv.hline(16, 672, W - 32, RULE, 2)

    # Row 3: three brief columns
    y3 = 684
    col_x = [16, 352, 688]
    col_w = [320, 320, 320]
    for ci, (header, briefs) in enumerate(COLUMNS):
        x, wcol = col_x[ci], col_w[ci]
        cv.rect(x, y3, wcol, 22, INK)
        cv.text(x + 8, y3 + 4, header, 2, WHITE, bold=True)
        yy = y3 + 32
        if ci == 2:
            img, iw, ih = panels["panel_chess.png"]
            cv.rect(x - 2, yy - 2, wcol + 4, 88, RULE)
            cv.blit(img, iw, ih, x, yy, wcol, 84)
            yy += 92
            yy = cv.para(x, yy, CHESS_HEADLINE, 2, INK, wcol, line_gap=1, bold=True)
            yy = cv.para(x, yy + 1, CHESS_BODY, 2, INK, wcol, line_gap=1)
            yy += 6
            briefs = [MARKET_BRIEF]
        for head, body in briefs:
            yy = cv.para(x, yy, head, 2, INK, wcol, line_gap=1, bold=True)
            yy = cv.para(x, yy + 1, body, 2, GREY, wcol, line_gap=1)
            yy += 6
        if ci < 2:
            cv.vline(x + wcol + 8, y3, 262, RULE, 1)

    # Footer ticker
    cv.hline(16, 966, W - 32, RULE, 2)
    cv.text(16, 974, TICKER_1, 2, INK)
    cv.text(16, 990, TICKER_2, 2, INK)
    cv.text(16, 1006, TICKER_3, 2, INK)
    return cv


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    assets = os.path.join(here, "assets")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build_page(assets)
    data = encode_jpeg(cv.buf, W, H, quality=82)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)
    print("wrote entry.png:", len(data), "bytes (JPEG, 1024x1024)")


if __name__ == "__main__":
    sys.exit(main())
