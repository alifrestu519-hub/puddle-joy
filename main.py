"""Sunday 6 December 2026 in one image.

Pure-stdlib Python program: draws a newspaper front page (1024x1024 PNG)
with its own embedded 5x7 bitmap font and writes it to /output/entry.png.
No network, no external files, deterministic output.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# --- 5x7 bitmap font: each glyph is 7 rows, each row a 5-bit int (bit4 = left) ---
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "a": (0, 0, 14, 1, 15, 17, 15),
    "b": (16, 16, 30, 17, 17, 17, 30),
    "c": (0, 0, 14, 16, 16, 17, 14),
    "d": (1, 1, 15, 17, 17, 17, 15),
    "e": (0, 0, 14, 17, 31, 16, 14),
    "f": (6, 8, 8, 30, 8, 8, 8),
    "g": (0, 15, 17, 17, 15, 1, 14),
    "h": (16, 16, 30, 17, 17, 17, 17),
    "i": (4, 0, 12, 4, 4, 4, 14),
    "j": (2, 0, 6, 2, 2, 18, 12),
    "k": (16, 16, 18, 20, 24, 20, 18),
    "l": (12, 4, 4, 4, 4, 4, 14),
    "m": (0, 0, 26, 21, 21, 21, 21),
    "n": (0, 0, 30, 17, 17, 17, 17),
    "o": (0, 0, 14, 17, 17, 17, 14),
    "p": (0, 0, 30, 17, 17, 30, 16),
    "q": (0, 0, 15, 17, 17, 15, 1),
    "r": (0, 0, 22, 25, 16, 16, 16),
    "s": (0, 0, 15, 16, 14, 1, 30),
    "t": (4, 4, 30, 4, 4, 4, 6),
    "u": (0, 0, 17, 17, 17, 19, 13),
    "v": (0, 0, 17, 17, 17, 10, 4),
    "w": (0, 0, 17, 17, 21, 21, 10),
    "x": (0, 0, 17, 10, 4, 10, 17),
    "y": (0, 0, 17, 17, 17, 15, 14),
    "z": (0, 0, 31, 2, 4, 8, 31),
}

FONT.update({
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "'": (4, 4, 8, 0, 0, 0, 0),
    '"': (10, 10, 10, 0, 0, 0, 0),
    "-": (0, 0, 0, 14, 0, 0, 0),
    "\u2014": (0, 0, 0, 31, 0, 0, 0),
    "\u00b7": (0, 0, 0, 12, 12, 0, 0),
    "\u00b0": (12, 18, 12, 0, 0, 0, 0),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "%": (25, 26, 2, 4, 8, 11, 19),
    "&": (12, 18, 20, 8, 21, 18, 13),
    "+": (0, 4, 4, 31, 4, 4, 0),
    "=": (0, 0, 31, 0, 31, 0, 0),
    "*": (0, 4, 21, 14, 21, 4, 0),
    "#": (10, 10, 31, 10, 31, 10, 10),
    "@": (14, 17, 23, 21, 22, 16, 14),
    "_": (0, 0, 0, 0, 0, 0, 31),
    "$": (4, 15, 20, 14, 5, 30, 4),
    "|": (4, 4, 4, 4, 4, 4, 4),
})

# --- palette ---
PAPER = (251, 243, 220)
CARD = (255, 252, 240)
INK = (26, 26, 26)
NAVY = (20, 38, 77)
NAVY2 = (28, 52, 102)
GOLD = (201, 162, 39)
GOLD_L = (232, 196, 90)
RED = (179, 55, 47)
TEAL = (14, 124, 123)
GREEN = (46, 125, 50)
BLUE = (31, 90, 160)
SKY = (168, 208, 232)
SKY_D = (110, 170, 215)
SEA = (36, 110, 160)
SAND = (232, 205, 160)
ORANGE = (217, 110, 36)
GREY = (110, 104, 92)
LINE = (210, 190, 150)
WHITE = (255, 255, 255)
CREAM_TXT = (240, 230, 205)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def frame(self, x, y, w, h, c, t=2):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        r = t // 2
        while True:
            self.rect(x - r, y - r, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon
        ys = [p[1] for p in pts]
        for y in range(max(min(ys), 0), min(max(ys), self.h - 1) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(x, y, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits & (16 >> col):
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx - x

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text_center(self, cx, y, s, scale, c):
        self.text(cx - self.text_w(s, scale) // 2, y, s, scale, c)


def wrap(s, max_chars):
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word) if cur else word
    if cur:
        lines.append(cur)
    return lines


def write_png(path, cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --- illustrations (flat vector scenes, drawn with primitives) ---
def scene_gambia(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 52, y + 42, 26, GOLD_L)
    for k in range(8):
        a = k * 3.14159 / 4
        cv.line(x + w - 52 + int(34 * _cos(a)), y + 42 + int(34 * _sin(a)),
                x + w - 52 + int(46 * _cos(a)), y + 42 + int(46 * _sin(a)),
                GOLD_L, 3)
    cv.rect(x, y + h - 58, w, 58, (120, 180, 110))
    # voter with a face, standing by the drum, marble raised
    vx = x + 45
    vy = y + h - 58  # ground top
    cv.circle(vx, vy - 75, 13, (60, 40, 30))       # hair
    cv.circle(vx, vy - 72, 11, (222, 184, 150))    # face
    cv.rect(vx - 7, vy - 74, 3, 3, INK)             # eye
    cv.rect(vx + 4, vy - 74, 3, 3, INK)             # eye
    cv.line(vx - 5, vy - 66, vx + 5, vy - 66, INK, 2)  # smile
    cv.poly([(vx - 17, vy - 58), (vx + 17, vy - 58),
             (vx + 22, vy), (vx - 22, vy)], TEAL)   # robe
    cv.line(vx + 15, vy - 52, vx + 48, vy - 66, TEAL, 4)  # raised arm
    cv.circle(vx + 48, vy - 66, 4, (222, 184, 150))       # hand
    cv.circle(vx + 52, vy - 72, 6, RED)                   # marble in hand
    # ballot drum: cylinder with Gambia stripes
    dx, dy, dw, dh = x + 120, y + 72, 150, 108
    cv.rect(dx, dy, dw, dh, WHITE)
    cv.rect(dx, dy, dw, 12, RED)
    cv.rect(dx, dy + 36, dw, 12, BLUE)
    cv.rect(dx, dy + 72, dw, 12, GREEN)
    cv.rect(dx, dy, dw, 3, INK)
    cv.rect(dx, dy + dh - 3, dw, 3, INK)
    cv.rect(dx, dy, 3, dh, INK)
    cv.rect(dx + dw - 3, dy, 3, dh, INK)
    cv.poly([(dx + 8, dy - 2), (dx + dw - 8, dy - 2),
             (dx + dw - 26, dy - 34), (dx + 26, dy - 34)], (90, 60, 40))
    cv.rect(dx + 26, dy - 40, dw - 52, 8, INK)
    # marbles dropping into the funnel
    for i, mc in enumerate((RED, BLUE, GREEN)):
        mx = dx + 50 + i * 25
        my = dy - 52 - (6 if i == 1 else 0)
        cv.circle(mx, my, 11, mc)
        cv.circle(mx - 4, my - 4, 3, WHITE)
    # ballot box at right
    bx, by = x + w - 68, y + h - 88
    cv.rect(bx, by, 58, 54, (150, 105, 60))
    cv.rect(bx, by, 58, 8, (110, 75, 40))
    cv.rect(bx + 10, by - 14, 38, 14, WHITE)
    cv.rect(bx + 14, by - 11, 30, 4, NAVY)
    cv.text(bx + 5, by + 22, "VOTE", 2, WHITE)


def _cos(a):
    while a > 3.141592654:
        a -= 6.283185307
    while a < -3.141592654:
        a += 6.283185307
    if a < 0:
        a = -a
    if a > 1.570796327:
        return -_cos(3.141592654 - a)
    r, t = 1.0, 1.0
    for n in range(1, 7):
        t *= -a * a / ((2 * n - 1) * (2 * n))
        r += t
    return r


def _sin(a):
    return _cos(1.570796327 - a)


def scene_bondi(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 34, y + 20, 13, GOLD_L)
    cv.rect(x, y + h - 34, w, 34, SAND)
    cv.rect(x, y + h - 52, w, 18, SEA)
    cv.rect(x, y + h - 44, w, 4, WHITE)
    for i in range(9):
        cv.circle(x + 14 + i * 50, y + h - 48, 5, WHITE)
    # candle on the sand
    cx = x + 30
    cv.rect(cx, y + h - 30, 12, 22, WHITE)
    cv.rect(cx, y + h - 30, 12, 3, RED)
    cv.poly([(cx + 6, y + h - 52), (cx + 11, y + h - 38),
             (cx + 1, y + h - 38)], ORANGE)
    cv.circle(cx + 6, y + h - 40, 3, GOLD_L)
    # small crowd of candles
    for i in range(3):
        px = x + w - 90 + i * 26
        cv.rect(px, y + h - 22, 8, 14, WHITE)
        cv.poly([(px + 4, y + h - 34), (px + 8, y + h - 24),
                 (px, y + h - 24)], ORANGE)


def scene_heat(cv, x, y, w, h):
    cv.rect(x, y, w, h, (246, 178, 90))
    cx, cy = x + w // 2 - 30, y + h // 2
    cv.circle(cx, cy, 24, (255, 220, 80))
    for k in range(8):
        a = k * 3.14159 / 4
        cv.line(cx + int(30 * _cos(a)), cy + int(30 * _sin(a)),
                cx + int(40 * _cos(a)), cy + int(40 * _sin(a)),
                (255, 220, 80), 4)
    # thermometer
    tx = x + w - 66
    cv.rect(tx, y + 8, 22, h - 26, WHITE)
    cv.rect(tx, y + 8, 22, h - 26, INK)  # placeholder overwritten below
    cv.rect(tx + 2, y + 10, 18, h - 30, WHITE)
    cv.circle(tx + 11, y + h - 16, 12, RED)
    cv.rect(tx + 7, y + 16, 8, h - 40, RED)
    cv.circle(tx + 11, y + h - 16, 6, (255, 120, 100))


def scene_marathon(cv, x, y, w, h):
    cv.rect(x, y, w, h, (120, 170, 120))
    cv.rect(x, y + h - 14, w, 14, (90, 90, 95))
    for i in range(w // 24):
        cv.rect(x + i * 24 + 4, y + h - 8, 12, 3, WHITE)
    cv.text(x + 10, y + 6, "FINISH", 2, WHITE)
    # three small runners, feet on the road
    base = y + h - 14
    for rx, col in ((x + 100, RED), (x + 180, BLUE), (x + 260, GOLD)):
        cv.circle(rx, base - 22, 5, col)
        cv.line(rx, base - 17, rx + 2, base - 8, col, 4)
        cv.line(rx + 2, base - 8, rx - 5, base, col, 3)
        cv.line(rx + 2, base - 8, rx + 10, base - 2, col, 3)
        cv.line(rx, base - 14, rx - 9, base - 19, col, 3)
        cv.line(rx, base - 14, rx + 10, base - 17, col, 3)


def scene_modi(cv, x, y, w, h):
    cv.rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h // 3, (255, 153, 51))
    cv.rect(x, y + h // 3, w, h // 3, WHITE)
    cv.rect(x, y + 2 * h // 3, w, h - 2 * h // 3, (19, 136, 8))
    cx, cy = x + w // 2, y + h // 2
    cv.circle(cx, cy, 12, NAVY)
    for k in range(8):
        a = k * 3.14159 / 4
        cv.line(cx + int(3 * _cos(a)), cy + int(3 * _sin(a)),
                cx + int(11 * _cos(a)), cy + int(11 * _sin(a)), NAVY, 1)
    cv.circle(cx, cy, 3, NAVY)


def scene_soccer(cv, x, y, w, h):
    cv.rect(x, y, w, h, SAND)
    cv.rect(x, y, w, h // 3, SKY)
    cv.rect(x, y + h // 3, w, 4, SEA)
    # goal posts
    gx = x + w - 78
    cv.rect(gx, y + 8, 5, 34, WHITE)
    cv.rect(gx + 56, y + 8, 5, 34, WHITE)
    cv.rect(gx, y + 8, 61, 5, WHITE)
    # ball
    bx, by = x + 52, y + h - 26
    cv.circle(bx, by, 15, WHITE)
    cv.circle(bx, by, 4, INK)
    for k in range(5):
        a = k * 1.2566
        cv.circle(bx + int(10 * _cos(a)), by + int(10 * _sin(a)), 2, INK)
    cv.line(bx - 24, by + 14, bx + 24, by + 14, (200, 170, 120), 2)


def card_frame(cv, x, y, w, h):
    cv.rect(x, y, w, h, CARD)
    cv.frame(x, y, w, h, NAVY, 2)


def kicker(cv, x, y, s, c):
    cv.text(x, y, s, 2, c)
    return y + 18


# --- page layout ---
def story_card(cv, x, y, w, h, scene, kick, head_lines, body, src,
               scene_h=62, pad=12, body_lead=16):
    card_frame(cv, x, y, w, h)
    if scene:
        scene(cv, x + 8, y + 8, w - 16, scene_h)
    yy = y + 8 + scene_h + 8
    yy = kicker(cv, x + pad, yy, kick, RED)
    yy += 4
    for ln in head_lines:
        cv.text(x + pad, yy, ln, 3, INK)
        yy += 23
    yy += 2
    for ln in wrap(body, (w - 2 * pad) // 12):
        cv.text(x + pad, yy, ln, 2, INK)
        yy += body_lead
    cv.text(x + pad, y + h - 22, src, 2, NAVY)


def build():
    cv = Canvas(W, H, PAPER)
    # masthead
    cv.rect(0, 12, W, 92, NAVY)
    cv.rect(0, 104, W, 4, GOLD)
    cv.text(32, 40, "THE SUNDAY WORLD", 5, PAPER)
    date_s = "SUNDAY 6 DECEMBER 2026"
    cv.text(W - 16 - cv.text_w(date_s, 3), 51, date_s, 3, GOLD_L)
    cv.text_center(W // 2, 116,
                   "ONE DAY \u00b7 ONE PAGE \u00b7 EVERY STORY SOURCED AND DATED",
                   2, NAVY)
    cv.line(16, 138, 1008, 138, NAVY, 2)

    # lead: The Gambia counts its votes
    lx, ly, lw, lh = 16, 146, 992, 266
    card_frame(cv, lx, ly, lw, lh)
    scene_gambia(cv, lx + 14, ly + 14, 350, lh - 28)
    tx = lx + 380
    tw = lx + lw - 16 - tx
    y = ly + 16
    y = kicker(cv, tx, y, "THE GAMBIA DECIDES \u2014 RESULTS TODAY", RED)
    y += 6
    cv.text(tx, y, "GAMBIA COUNTS", 4, INK)
    y += 30
    cv.text(tx, y, "THE MARBLES", 4, INK)
    y += 34
    body = ("More than 1.1 million Gambians voted on Saturday, dropping "
            "marbles into drums to pick a president. The count runs through "
            "the night, with first results expected overnight and the "
            "official result due on Sunday.")
    for ln in wrap(body, tw // 12):
        cv.text(tx, y, ln, 2, INK)
        y += 16
    y += 6
    cv.text(tx, y, "1,146,474 voters \u00b7 7 candidates \u00b7 1,773 stations",
            2, NAVY)
    y += 20
    cv.text(tx, y, "Sources: Reuters \u00b7 AP \u2014 6 December 2026", 2, GREY)

    # row 2: Bondi + heatwave
    story_card(cv, 16, 424, 490, 206, scene_bondi,
               "SYDNEY \u00b7 6 DECEMBER 2026",
               ["BONDI SINGS FOR ITS LOST"],
               "A concert and candle lighting mark a year since the Bondi "
               "attack killed 15. Gates open 5.30pm.",
               "NSW Government")
    story_card(cv, 518, 424, 490, 206, scene_heat,
               "AUSTRALIA \u00b7 6 DECEMBER 2026",
               ["46\u00b0C: SUNDAY SCORCHER"],
               "Birdsville is forecast to reach 46\u00b0C under a heat dome. "
               "Sydney cools below 30\u00b0C after a weekend change.",
               "Bureau of Meteorology \u00b7 ABC")

    # row 3: marathons, Modi, beach soccer
    story_card(cv, 16, 642, 323, 182, scene_marathon,
               "SPORT \u00b7 6 DECEMBER 2026",
               ["THREE MARATHONS,", "ONE SUNDAY"],
               "Shanghai, Valencia and Singapore all run today.",
               "Race previews", scene_h=44, pad=10, body_lead=15)
    story_card(cv, 351, 642, 322, 182, scene_modi,
               "INDIA \u00b7 6 DECEMBER 2026",
               ["POLICE CHIEFS", "MEET IN TIRUPATI"],
               "Five-judge bench hears poll-law pleas Tuesday.",
               "The Daily Jagran", scene_h=44, pad=10, body_lead=15)
    story_card(cv, 685, 642, 323, 182, scene_soccer,
               "FINAL \u00b7 6 DECEMBER 2026",
               ["SENEGAL v MOROCCO", "BEACH FINAL"],
               "Senegal face Morocco in the Saly final today.",
               "CAF", scene_h=44, pad=10, body_lead=15)

    # background band: the weekend so far, dated as first reported
    bx, by, bw, bh = 16, 836, 992, 140
    cv.rect(bx, by, bw, bh, NAVY)
    cv.text(bx + 16, by + 10,
            "THE WEEKEND SO FAR \u2014 BACKGROUND, DATED AS FIRST REPORTED",
            2, GOLD_L)
    cols = [
        ("5 DECEMBER", ["SIEGE OVER: 8 DEAD,", "1,000 FREED AT REKO", "DIQ"],
         "ISPR \u00b7 AP"),
        ("5 DECEMBER", ["26 DIE AS TRUCK", "FIRE TRAPS BUS IN", "TUNNEL"],
         "CCTV \u00b7 Xinhua"),
        ("4 DECEMBER", ["F-16 DOWN OFF OMAN;", "PILOT SAVED BY", "DRONE BOAT"],
         "CENTCOM \u00b7 WSJ"),
        ("4 DECEMBER", ["BOLTON JAILED 6", "MONTHS OVER",
                        "CLASSIFIED NOTES"], "AP"),
    ]
    for i, (dt, lines, src) in enumerate(cols):
        cx = bx + 16 + i * 246
        cv.text(cx, by + 34, dt, 2, GOLD)
        yy = by + 56
        for ln in lines:
            cv.text(cx, yy, ln, 2, PAPER)
            yy += 16
        cv.text(cx, by + 108, src, 2, GOLD_L)

    # footer
    cv.text_center(W // 2, 990,
                   "Every story names its source and first-reported date "
                   "\u00b7 Set by program",
                   2, GREY)
    return cv


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    d = os.path.dirname(out)
    if d:
        os.makedirs(d, exist_ok=True)
    cv = build()
    n = write_png(out, cv)
    print("wrote %s (%d bytes, %dx%d)" % (out, n, W, H))


if __name__ == "__main__":
    main()
