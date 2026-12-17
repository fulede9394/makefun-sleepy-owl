#!/usr/bin/env python3
"""Sleepy owl barista pouring a crooked-heart latte.

Pure-stdlib storybook illustration: shapes are scanline-filled on a
2048x2048 canvas, box-downsampled to 1024x1024, and written as a
hand-rolled PNG (zlib + struct). No third-party packages.
"""
import math
import os
import struct
import zlib

S = 2                # supersample factor
W = H = 1024 * S     # working canvas


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))


# palette -------------------------------------------------------------
CREAM   = C("f7e8cf")
WALL    = C("f2d7ae")
WALL_D  = C("e8c491")
ARCH    = C("fbeed3")
WOOD    = C("a06a3f")
WOOD_D  = C("7d4f2a")
WOOD_L  = C("bd8854")
BROWN   = C("8a5a33")
BROWN_D = C("65401f")
BROWN_L = C("a97a4b")
FACE    = C("f6e3c2")
BELLY   = C("f9ecd4")
INK     = C("3a2415")
TEAL    = C("2e7d74")
TEAL_D  = C("1f5a53")
TEAL_L  = C("4aa398")
PINK    = C("f2a49b")
ORANGE  = C("e8873a")
STEEL   = C("c9d2d8")
STEEL_D = C("93a3ad")
STEEL_L = C("eef3f6")
MUG     = C("c4503c")
MUG_D   = C("9c3a2a")
MUG_L   = C("e0705a")
COFFEE  = C("5a3418")
COFFEE_L = C("7a4a24")
FOAM    = C("fff6e8")
WHITE   = C("ffffff")
GOLD    = C("f4b942")
LAMP    = C("ffd98a")
GREEN   = C("6d9e57")
GREEN_D = C("4c7a3c")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(col)

    def blend(self, x, y, col, a):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - a) + col[k] * a)

    def span(self, y, x0, x1, col, a=1.0):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        if a >= 1.0:
            i = (y * W + x0) * 3
            self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
        else:
            for x in range(x0, x1 + 1):
                self.blend(x, y, col, a)

    # shapes, coordinates in 1024-space ------------------------------
    def rect(self, x, y, w, h, col, a=1.0):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S, col, a)

    def ellipse(self, cx, cy, rx, ry, col, a=1.0, rot=0.0):
        cr, sr = math.cos(rot), math.sin(rot)
        ext = math.hypot(rx, ry)
        y0, y1 = int((cy - ext) * S), int((cy + ext) * S)
        for yy in range(y0, y1 + 1):
            dy = yy / S - cy
            # scan x extent analytically per row for rotated ellipse
            # solve quadratic in dx
            A = (cr / rx) ** 2 + (sr / ry) ** 2
            B = 2 * dy * cr * sr * (1 / rx ** 2 - 1 / ry ** 2)
            Cc = dy * dy * ((sr / rx) ** 2 + (cr / ry) ** 2) - 1
            disc = B * B - 4 * A * Cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            xa = cx + (-B - sq) / (2 * A)
            xb = cx + (-B + sq) / (2 * A)
            self.span(yy, xa * S, xb * S, col, a)

    def circle(self, cx, cy, r, col, a=1.0):
        self.ellipse(cx, cy, r, r, col, a)

    def poly(self, pts, col, a=1.0):
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys) * S), int(max(ys) * S)
        n = len(pts)
        for yy in range(y0, y1 + 1):
            y = yy / S
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i] * S, xs[i + 1] * S, col, a)

    def capsule(self, x1, y1, x2, y2, r, col, a=1.0):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col, a)

    def curve(self, pts, r, col, a=1.0, taper=0.0):
        """Thick polyline through pts (Catmull-Rom smoothed)."""
        P = [pts[0]] + list(pts) + [pts[-1]]
        samples = []
        for i in range(len(P) - 3):
            p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
            seg = max(4, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 3))
            for j in range(seg):
                t = j / seg; t2 = t * t; t3 = t2 * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                samples.append((x, y))
        samples.append(pts[-1])
        n = len(samples)
        for i, (x, y) in enumerate(samples):
            rr = r * (1 - taper * i / max(1, n - 1))
            self.circle(x, y, rr, col, a)

    def heart(self, cx, cy, size, col, rot=0.0, squash=1.0, a=1.0):
        pts = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            x = 16 * math.sin(t) ** 3
            y = (13 * math.cos(t) - 5 * math.cos(2 * t)
                 - 2 * math.cos(3 * t) - math.cos(4 * t))
            x *= size / 34.0
            y = -y * size / 34.0 * squash
            xr = x * math.cos(rot) - y * math.sin(rot)
            yr = x * math.sin(rot) + y * math.cos(rot)
            pts.append((cx + xr, cy + yr))
        self.poly(pts, col, a)


def gradient(cv, top, bottom):
    for yy in range(H):
        t = yy / H
        col = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        cv.span(yy, 0, W - 1, col)


def draw():
    cv = Canvas()
    gradient(cv, CREAM, WALL)

    # cafe arch window behind
    cv.ellipse(512, 430, 400, 400, ARCH)
    cv.rect(112, 430, 800, 330, ARCH)
    cv.ellipse(512, 430, 372, 372, C("fdf3dc"))
    cv.rect(140, 430, 744, 330, C("fdf3dc"))
    # sun glow + window mullions
    cv.circle(790, 210, 120, LAMP, a=0.35)
    cv.circle(790, 210, 74, LAMP, a=0.5)
    for x in (300, 512, 724):
        cv.rect(x - 5, 90, 10, 660, WALL_D, a=0.55)
    cv.rect(140, 420, 744, 10, WALL_D, a=0.55)

    # hanging lamps
    for lx, ly in ((196, 128), (828, 108)):
        cv.capsule(lx, 0, lx, ly - 34, 3, BROWN_D)
        cv.poly([(lx - 46, ly), (lx + 46, ly), (lx + 20, ly - 44),
                 (lx - 20, ly - 44)], TEAL)
        cv.ellipse(lx, ly + 4, 40, 12, LAMP)
        cv.circle(lx, ly + 16, 66, LAMP, a=0.18)

    # shelf with cups, left
    cv.rect(56, 392, 210, 14, WOOD)
    for i, ccol in enumerate((MUG, TEAL, GOLD)):
        x = 84 + i * 62
        cv.poly([(x, 356), (x + 42, 356), (x + 36, 392), (x + 6, 392)], ccol)
        cv.ellipse(x + 21, 356, 21, 6, WHITE, a=0.85)
    # plant, right
    cv.poly([(872, 392), (936, 392), (926, 448), (882, 448)], MUG)
    cv.rect(864, 380, 80, 16, MUG_D)
    for ang, ln in ((-0.9, 84), (-0.45, 104), (0.0, 116), (0.45, 100), (0.9, 80)):
        ex = 904 + math.sin(ang) * ln
        ey = 384 - math.cos(ang) * ln
        cv.curve([(904, 384), ((904 + ex) / 2, (384 + ey) / 2 - 8), (ex, ey)],
                 7, GREEN_D)
        cv.ellipse(ex, ey, 17, 10, GREEN, rot=ang)

    # counter
    cv.rect(0, 760, 1024, 264, WOOD)
    cv.rect(0, 760, 1024, 26, WOOD_L)
    cv.rect(0, 786, 1024, 8, WOOD_D)
    for x in range(40, 1024, 128):
        cv.rect(x, 820, 6, 204, WOOD_D, a=0.35)
    cv.ellipse(512, 792, 430, 30, BROWN_D, a=0.18)

    # ---------------------------------------------------------- owl
    # tail feathers peeking left
    for i, dy in enumerate((-26, 0, 26)):
        cv.ellipse(196, 690 + dy, 74, 24, BROWN_D, rot=0.5 + i * 0.12)
    # body
    cv.ellipse(400, 520, 196, 252, BROWN)
    cv.ellipse(400, 520, 196, 252, BROWN_L, a=0.0)
    # ruffled side feathers
    for (x, y, r, rot) in ((216, 430, 44, -0.7), (208, 520, 48, -0.4),
                           (224, 612, 44, -0.15), (586, 440, 42, 0.7),
                           (592, 540, 46, 0.4)):
        cv.ellipse(x, y, r, r * 0.55, BROWN_D, rot=rot)
    # ear tufts (one flopped = ruffled/sleepy)
    cv.poly([(268, 300), (300, 196), (356, 282)], BROWN_D)
    cv.poly([(446, 282), (522, 224), (534, 316)], BROWN_D)
    cv.poly([(286, 292), (306, 232), (338, 284)], BROWN)
    # stray head feathers
    cv.curve([(392, 272), (386, 226), (356, 204)], 9, BROWN_D)
    cv.curve([(424, 270), (438, 228), (472, 214)], 9, BROWN_D)
    # face disc
    cv.ellipse(400, 410, 158, 148, FACE)
    cv.ellipse(400, 452, 120, 104, BELLY)
    # brow shading
    cv.ellipse(330, 344, 62, 34, BROWN_L, a=0.55, rot=-0.25)
    cv.ellipse(472, 344, 62, 34, BROWN_L, a=0.55, rot=0.25)

    # eyes: left wide & earnest, right half-shut
    cv.circle(330, 408, 46, WHITE)
    cv.circle(330, 412, 27, INK)
    cv.circle(340, 400, 10, WHITE)
    cv.circle(320, 424, 5, WHITE)
    # right eye: mostly lid, sleepy slit + lashes
    cv.circle(472, 408, 46, WHITE)
    cv.ellipse(472, 392, 47, 40, BROWN_L)
    cv.ellipse(472, 428, 30, 13, INK)
    cv.circle(482, 424, 5, WHITE)
    cv.curve([(428, 416), (472, 434), (516, 414)], 6, INK)
    for dx in (-30, -10, 12, 32):
        cv.capsule(472 + dx, 428, 472 + dx * 1.15, 446, 4, INK)
    # droopy left lid line too (tired)
    cv.curve([(286, 384), (330, 368), (374, 386)], 6, BROWN_D)
    # beak: small open triangle, concentrating
    cv.poly([(382, 452), (420, 452), (401, 486)], ORANGE)
    cv.poly([(390, 452), (412, 452), (401, 472)], C("c96a24"))
    # blush
    cv.ellipse(282, 474, 34, 19, PINK, a=0.75)
    cv.ellipse(520, 474, 34, 19, PINK, a=0.75)
    # sleepy Zzz
    for (zx, zy, zs) in ((588, 300, 15), (628, 256, 20), (678, 202, 27)):
        cv.capsule(zx - zs, zy - zs, zx + zs, zy - zs, zs * 0.22, TEAL_D)
        cv.capsule(zx + zs, zy - zs, zx - zs, zy + zs, zs * 0.22, TEAL_D)
        cv.capsule(zx - zs, zy + zs, zx + zs, zy + zs, zs * 0.22, TEAL_D)

    # apron
    cv.poly([(300, 566), (500, 566), (548, 786), (252, 786)], TEAL)
    cv.poly([(300, 566), (500, 566), (512, 640), (288, 640)], TEAL_L, a=0.5)
    cv.capsule(322, 572, 356, 522, 11, TEAL_D)   # neck straps
    cv.capsule(478, 572, 446, 522, 11, TEAL_D)
    cv.rect(252, 700, 296, 14, TEAL_D)           # waist band
    # pocket with stitched heart
    cv.poly([(352, 664), (448, 664), (440, 744), (360, 744)], TEAL_D)
    cv.heart(400, 702, 52, PINK)
    # name tag
    cv.rect(452, 592, 64, 34, FOAM)
    cv.circle(484, 609, 9, GOLD)

    # left wing resting on counter
    cv.ellipse(238, 668, 52, 108, BROWN_D, rot=0.35)
    cv.ellipse(238, 668, 34, 84, BROWN, rot=0.35)
    # feet
    for fx in (330, 470):
        for toe in (-22, 0, 22):
            cv.capsule(fx + toe, 784, fx + toe * 1.5, 806, 9, ORANGE)

    # right wing reaching to pitcher
    cv.curve([(548, 600), (622, 580), (668, 540)], 40, BROWN_D)
    cv.curve([(548, 600), (622, 580), (668, 540)], 26, BROWN)
    for i in range(3):  # wingtip feathers gripping
        cv.ellipse(676 + i * 14, 528 + i * 16, 26, 12, BROWN_D, rot=0.7)

    # ------------------------------------------------------- pitcher
    # tilted steel milk pitcher, spout toward mug
    cv.poly([(664, 470), (796, 512), (772, 636), (664, 612)], STEEL)
    cv.poly([(664, 470), (796, 512), (788, 556), (668, 528)], STEEL_L)
    cv.poly([(748, 620), (772, 636), (664, 612), (664, 580)], STEEL_D, a=0.7)
    # spout lip
    cv.poly([(796, 512), (836, 540), (792, 562)], STEEL_D)
    cv.ellipse(730, 491, 68, 17, STEEL_D, rot=0.3)
    cv.ellipse(730, 488, 56, 12, FOAM, rot=0.3)
    # handle
    cv.curve([(668, 500), (616, 524), (622, 588), (666, 600)], 11, STEEL_D)
    cv.circle(716, 566, 17, GOLD)  # little badge on pitcher
    cv.heart(716, 566, 22, WHITE)

    # milk stream: wobbly thin curve from spout to mug surface
    cv.curve([(828, 548), (838, 620), (824, 700), (836, 772)], 8, FOAM)
    cv.curve([(828, 548), (838, 620), (824, 700), (836, 772)], 4, WHITE)
    cv.circle(820, 660, 7, FOAM)
    cv.circle(848, 716, 6, FOAM)

    # ----------------------------------------------------------- mug
    # big foreground mug, bottom right
    cv.ellipse(716, 952, 216, 34, BROWN_D, a=0.25)      # shadow
    cv.poly([(540, 800), (892, 800), (856, 972), (576, 972)], MUG)
    cv.poly([(540, 800), (640, 800), (622, 972), (576, 972)], MUG_L, a=0.65)
    cv.poly([(816, 800), (892, 800), (856, 972), (800, 972)], MUG_D, a=0.8)
    # handle
    cv.curve([(888, 838), (968, 856), (966, 926), (862, 944)], 22, MUG_D)
    cv.curve([(888, 838), (968, 856), (966, 926), (862, 944)], 13, MUG)
    # rim + coffee surface
    cv.ellipse(716, 800, 178, 58, MUG_D)
    cv.ellipse(716, 798, 164, 50, COFFEE)
    cv.ellipse(660, 790, 90, 30, COFFEE_L, a=0.8)
    # THE crooked heart: rotated, one lobe fat, tip bent off-centre
    cv.heart(724, 802, 196, FOAM, rot=0.22, squash=0.66)
    cv.circle(650, 776, 26, FOAM)          # oversized left lobe
    cv.ellipse(800, 816, 30, 14, FOAM, rot=0.5)
    cv.circle(806, 826, 11, FOAM)          # stray drip of foam
    cv.circle(614, 818, 9, FOAM)
    # mug decoration: tiny sleepy face
    cv.curve([(646, 892), (664, 900), (682, 892)], 5, FOAM)
    cv.curve([(736, 892), (754, 900), (772, 892)], 5, FOAM)
    cv.ellipse(709, 916, 12, 8, FOAM)
    # steam curls
    for sx in (620, 716, 806):
        cv.curve([(sx, 742), (sx - 22, 700), (sx + 20, 664), (sx - 8, 622)],
                 8, WHITE, a=0.55)
    # sparkles of pride
    for (sx, sy, sr) in ((560, 724, 20), (908, 742, 16), (862, 640, 13)):
        cv.poly([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
                 (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
                 (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
                 (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)], GOLD)

    # scattered coffee beans on counter
    for (bx, by, rot) in ((120, 852, 0.4), (176, 892, -0.3), (96, 930, 0.9),
                          (470, 900, 0.2), (524, 946, -0.6)):
        cv.ellipse(bx, by, 22, 15, COFFEE, rot=rot)
        cv.capsule(bx - 14 * math.cos(rot), by - 14 * math.sin(rot),
                   bx + 14 * math.cos(rot), by + 14 * math.sin(rot),
                   3, COFFEE_L)
    # saucer under mug
    cv.ellipse(716, 976, 196, 24, FOAM)
    cv.ellipse(716, 972, 196, 24, C("e9d9bd"))

    # soft vignette
    for yy in range(H):
        for xx in (0, W - 1):
            pass
    return cv


def downsample(cv):
    out = bytearray(1024 * 1024 * 3)
    px = cv.px
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    rgb = downsample(draw())
    n = write_png(os.path.join(out_dir, "entry.png"), rgb)
    print(f"entry.png written: {n} bytes, 1024x1024")


if __name__ == "__main__":
    main()
