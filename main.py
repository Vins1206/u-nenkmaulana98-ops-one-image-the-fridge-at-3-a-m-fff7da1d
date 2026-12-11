#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one deterministic 1024x1024 PNG, pure stdlib.

Story in one frame: the milk carton, on night guard with a flashlight,
has just caught the cake. The cake has a huge bite missing, frosting
crumbs all over its face, both hands up — and it is still trying to
look innocent. A wall clock over the fridge reads exactly 3:00.
No text anywhere: the food tells it.
"""
import math
import os
import struct
import sys
import zlib

SS = 2                      # supersample factor for smooth edges
W = H = 1024
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)


CLIP_OUT = []      # circles (cx, cy, r) in 1024-space cut out of spans
CLIP_IN = None     # optional (x0, y0, x1, y1) rect spans must stay inside


def _span(y, x0, x1, rgb, alpha=255):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    if CLIP_IN is not None:
        x0 = max(x0, int(CLIP_IN[0] * SS)); x1 = min(x1, int(CLIP_IN[2] * SS))
        if y < CLIP_IN[1] * SS or y > CLIP_IN[3] * SS or x1 < x0:
            return
    if CLIP_OUT:
        cy = y / SS
        spans = [(x0, x1)]
        for ccx, ccy, cr in CLIP_OUT:
            dy = cy - ccy
            if abs(dy) >= cr:
                continue
            dx = math.sqrt(cr * cr - dy * dy)
            ex0, ex1 = (ccx - dx) * SS, (ccx + dx) * SS
            kept = []
            for a, b in spans:
                if ex1 < a or ex0 > b:
                    kept.append((a, b))
                else:
                    if ex0 > a:
                        kept.append((a, int(ex0) - 1))
                    if ex1 < b:
                        kept.append((int(ex1) + 1, b))
            spans = kept
        for a, b in spans:
            if b >= a:
                _span_raw(y, a, b, rgb, alpha)
        return
    _span_raw(y, x0, x1, rgb, alpha)


def _span_raw(y, x0, x1, rgb, alpha=255):
    r, g, b = rgb
    base = (y * CW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        canvas[base:base + n * 3] = bytes((r, g, b)) * n
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        for i in range(base, base + n * 3, 3):
            canvas[i] = int(canvas[i] * ia + r * a)
            canvas[i + 1] = int(canvas[i + 1] * ia + g * a)
            canvas[i + 2] = int(canvas[i + 2] * ia + b * a)


def rect(x, y, w, h, rgb, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, rgb, alpha)


def rrect(x, y, w, h, rad, rgb, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        cy = yy / SS
        dy = 0.0
        if cy < y + rad:
            dy = (y + rad) - cy
        elif cy > y + h - rad:
            dy = cy - (y + h - rad)
        inset = 0.0
        if dy > 0:
            inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy))
        _span(yy, (x + inset) * SS, (x + w - inset) * SS - 1, rgb, alpha)


def ellipse(cx, cy, rx, ry, rgb, alpha=255):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - dx) * SS, (cx + dx) * SS - 1, rgb, alpha)


def circle(cx, cy, r, rgb, alpha=255):
    ellipse(cx, cy, r, r, rgb, alpha)


def poly(points, rgb, alpha=255):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        cy = yy / SS
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= cy < y2) or (y2 <= cy < y1):
                nodes.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i] * SS, nodes[i + 1] * SS - 1, rgb, alpha)


def line(x1, y1, x2, y2, width, rgb, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb, alpha)


def arc(cx, cy, r, a0, a1, width, rgb, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    px = py = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if px is not None:
            line(px, py, x, y, width, rgb, alpha)
        px, py = x, y


def gradient(x, y, w, h, top, bottom):
    for i in range(int(h)):
        t = i / max(1, h - 1)
        rgb = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        rect(x, y + i, w, 1.2, rgb)


# palette
INK = (38, 30, 46)
CREAM = (255, 248, 232)
PINK = (244, 114, 152)
PINK_D = (214, 72, 116)
CHOCO = (110, 62, 44)
MILK_BLUE = (58, 124, 214)
CHEESE = (250, 190, 60)
CRUST = (222, 150, 78)

# ---------------------------------------------------------------- kitchen
gradient(0, 0, W, H, (10, 14, 38), (24, 22, 52))
for sx, sy, sr in [(70, 90, 3), (950, 70, 3), (60, 300, 2), (965, 330, 2),
                   (90, 620, 2), (945, 600, 3), (55, 850, 2), (960, 880, 2)]:
    circle(sx, sy, sr, (190, 205, 255), 150)
rect(0, 962, W, 62, (14, 14, 34))                      # floor

# ---------------------------------------------------------------- fridge
rrect(96, 52, 832, 922, 34, (46, 88, 96))              # outer shell
rrect(96, 52, 832, 922, 34, (0, 0, 0), 0)
gradient(138, 94, 748, 838, (238, 250, 244), (196, 228, 222))
# open door edges
poly([(96, 90), (138, 94), (138, 932), (96, 940)], (62, 112, 120))
poly([(928, 90), (886, 94), (886, 932), (928, 940)], (62, 112, 120))
for dy in (250, 480, 710):                             # door shelves + jars
    rect(102, dy, 30, 8, (140, 190, 196))
    rrect(106, dy - 46, 22, 46, 6, (214, 120, 90))
    rect(892, dy, 30, 8, (140, 190, 196))
    rrect(896, dy - 52, 22, 52, 6, (120, 180, 110))
# fridge light + cold glow
poly([(430, 118), (594, 118), (760, 660), (264, 660)], (255, 244, 180), 46)
rrect(448, 102, 128, 22, 10, (255, 240, 170))
rrect(448, 102, 128, 22, 10, (255, 252, 220), 120)
# shelves
for sy in (352, 652, 884):
    rect(150, sy, 724, 12, (168, 205, 200))
    rect(150, sy, 724, 4, (226, 244, 240))

# secret party bunting strung under the fridge light
for i in range(9):
    bx = 190 + i * 80
    sag = 26 * math.sin(math.pi * i / 8)
    poly([(bx, 148 + sag), (bx + 44, 154 + sag), (bx + 22, 192 + sag)],
         [(244, 114, 152), (250, 190, 60), (90, 160, 230)][i % 3], 215)
for i in range(8):
    x1, x2 = 190 + i * 80, 190 + (i + 1) * 80
    line(x1, 148 + 26 * math.sin(math.pi * i / 8),
         x2, 148 + 26 * math.sin(math.pi * (i + 1) / 8), 4, (120, 140, 150))

# top shelf: sleepy background food (small, quiet)
for i, ex in enumerate(range(396, 530, 34)):           # eggs in a tray
    ellipse(ex, 322, 15, 20, (252, 244, 224))
    line(ex - 6, 318, ex - 1, 321, 3, INK)             # closed eyes
    line(ex + 2, 321, ex + 7, 318, 3, INK)
rect(378, 334, 168, 18, (196, 170, 150))
rrect(700, 252, 74, 100, 12, (150, 196, 120))          # pickle jar
rect(694, 238, 86, 20, (90, 140, 80))
for px in (718, 742, 762):
    rrect(px, 272, 14, 66, 7, (86, 150, 74))
rrect(800, 282, 58, 70, 10, (240, 170, 90))            # jam jar
rect(796, 268, 66, 18, (200, 70, 70))

# bottom shelf: dark sleeping bottles
for bx, bc in [(210, (90, 130, 170)), (300, (150, 90, 110)),
               (690, (100, 160, 120)), (782, (170, 140, 80))]:
    rrect(bx, 740, 56, 144, 14, bc)
    rect(bx + 18, 706, 20, 40, bc)
    rect(bx + 14, 696, 28, 14, INK)
ellipse(512, 856, 120, 30, (120, 160, 190))            # big bowl
ellipse(512, 844, 120, 26, (170, 205, 230))
for gx, gy in [(452, 832), (500, 820), (548, 830), (476, 842), (528, 844)]:
    circle(gx, gy, 22, (110, 190, 110))                # salad in the bowl
line(566, 824, 606, 776, 13, (246, 226, 200))          # drumstick bone
circle(612, 770, 13, (246, 226, 200))
circle(596, 758, 12, (246, 226, 200))
ellipse(548, 812, 34, 26, (196, 110, 66))              # drumstick meat

# flashlight beam (behind the cake, lands on it)
poly([(372, 470), (454, 416), (454, 556)], (255, 214, 92), 155)
poly([(372, 470), (454, 442), (454, 524)], (255, 240, 176), 150)

# shadows on the main shelf
ellipse(262, 656, 78, 13, (60, 90, 90), 90)
ellipse(592, 660, 168, 16, (60, 90, 90), 90)
ellipse(812, 656, 72, 13, (60, 90, 90), 90)

# ---------------------------------------------------------------- milk guard
mx, my = 196, 300                                      # carton body
poly([(mx, my + 52), (mx + 66, my), (mx + 132, my + 52)], MILK_BLUE)  # gable
poly([(mx + 66, my), (mx + 96, my + 26), (mx + 132, my + 52)], (44, 96, 176))
rrect(mx, my + 48, 132, 304, 8, (250, 252, 255))
rect(mx, my + 48, 132, 26, MILK_BLUE)
circle(mx + 66, my + 216, 42, MILK_BLUE)               # label badge
poly([(mx + 66, my + 186), (mx + 86, my + 222), (mx + 46, my + 222)],
     (255, 255, 255))                                  # milk drop on label
ellipse(mx + 66, my + 226, 20, 16, (255, 255, 255))
# stern face, eyes locked on the cake
line(mx + 24, my + 102, mx + 56, my + 116, 8, INK)     # brows angled down
line(mx + 108, my + 102, mx + 76, my + 116, 8, INK)
for ex in (mx + 42, mx + 90):
    circle(ex + 5, my + 136, 8, INK)
line(mx + 48, my + 166, mx + 84, my + 166, 6, INK)     # flat unimpressed mouth
# stick arms + flashlight aimed at the cake
line(mx + 128, my + 204, mx + 150, my + 172, 13, INK)
poly([(mx + 142, my + 152), (mx + 172, my + 158), (mx + 172, my + 184),
      (mx + 142, my + 190)], (52, 56, 72))             # flashlight body
ellipse(mx + 174, my + 171, 7, 14, (255, 240, 170))    # lens
line(mx + 4, my + 210, mx - 34, my + 248, 13, INK)     # other arm akimbo
line(mx - 34, my + 248, mx + 12, my + 288, 13, INK)
ellipse(mx + 34, my + 358, 26, 10, INK)                # feet
ellipse(mx + 100, my + 358, 26, 10, INK)

# ---------------------------------------------------------------- the cake
cx0, cy0, cw_, ch_ = 452, 392, 292, 260                # body
# raised arms first (behind body edges): both hands up in surrender
line(cx0 + 26, cy0 + 96, cx0 - 44, cy0 + 6, 17, PINK_D)
circle(cx0 - 48, cy0, 15, PINK)
line(cx0 + cw_ - 62, cy0 + 60, cx0 + cw_ - 48, cy0 - 30, 17, PINK_D)
circle(cx0 + cw_ - 47, cy0 - 36, 15, PINK)
# THE BITE: the cake body is drawn with bite circles clipped out of it,
# so the missing chunk shows the real fridge behind — no painted patch.
BITE = [(cx0 + cw_ - 2, cy0 + 34, 54), (cx0 + cw_ - 48, cy0 + 12, 40),
        (cx0 + cw_ + 4, cy0 + 88, 42)]
CLIP_OUT[:] = BITE
rrect(cx0, cy0, cw_, ch_, 26, PINK)                    # frosting body
rect(cx0, cy0 + 96, cw_, 34, CREAM)                    # cream layer
rect(cx0, cy0 + 130, cw_, 30, CHOCO)                   # sponge layer
rect(cx0, cy0 + 160, cw_, 30, CREAM)
ellipse(cx0 + cw_ / 2, cy0 + 6, cw_ / 2, 42, (255, 160, 190))  # top
for dx in range(18, int(cw_) - 10, 42):                # frosting drips
    ellipse(cx0 + dx, cy0 + 44 + (dx % 3) * 8, 15, 26, (255, 160, 190))
CLIP_OUT[:] = []
# pale sponge crescent along the cut: sponge circles clipped to the cake
# rect and cut by outward-shifted bite circles
CLIP_IN = (cx0, cy0 - 8, cx0 + cw_, cy0 + ch_)
CLIP_OUT[:] = [(bx + 15, by - 11, br) for bx, by, br in BITE]
for bx, by, br in BITE:
    circle(bx, by, br, (248, 214, 150))
CLIP_OUT[:] = []
CLIP_IN = None
# cherry, knocked sideways
line(cx0 + 88, cy0 - 34, cx0 + 116, cy0 - 62, 6, (90, 60, 40))
circle(cx0 + 82, cy0 - 22, 27, (220, 40, 70))
circle(cx0 + 72, cy0 - 32, 8, (255, 150, 170))
# guilty face: eyes darting toward the milk, tiny "o" mouth
for ex in (cx0 + 104, cx0 + 176):
    circle(ex, cy0 + 78, 21, (255, 255, 255))
    circle(ex - 9, cy0 + 76, 9, INK)
    circle(ex - 12, cy0 + 72, 3, (255, 255, 255))
line(cx0 + 84, cy0 + 56, cx0 + 120, cy0 + 44, 7, INK)  # worried brows
line(cx0 + 196, cy0 + 56, cx0 + 160, cy0 + 44, 7, INK)
ellipse(cx0 + 140, cy0 + 122, 13, 16, (120, 40, 60))   # o mouth
circle(cx0 + 66, cy0 + 112, 17, (255, 140, 160), 170)  # blush
circle(cx0 + 214, cy0 + 112, 17, (255, 140, 160), 170)
# frosting crumbs all over its face and front — the evidence
for px, py, pr in [(cx0 + 118, cy0 + 108, 7), (cx0 + 158, cy0 + 104, 6),
                   (cx0 + 136, cy0 + 146, 8), (cx0 + 96, cy0 + 140, 6),
                   (cx0 + 186, cy0 + 138, 7), (cx0 + 150, cy0 + 196, 7),
                   (cx0 + 108, cy0 + 222, 6), (cx0 + 206, cy0 + 210, 8)]:
    circle(px, py, pr, (255, 214, 150))
ellipse(cx0 + 70, cy0 + ch_ + 8, 30, 11, INK)          # feet
ellipse(cx0 + cw_ - 70, cy0 + ch_ + 8, 30, 11, INK)

# ---------------------------------------------------------------- pizza witness
px0, py0 = 756, 428
line(px0 + 30, py0 + 120, px0 - 34, py0 + 88, 14, CHEESE)   # pointing arm
circle(px0 - 40, py0 + 86, 12, CHEESE)
poly([(px0, py0 + 30), (px0 + 118, py0 + 30), (px0 + 59, py0 + 224)], CHEESE)
rrect(px0 - 6, py0, 130, 38, 18, CRUST)                # crust band on top
for ox in (14, 46, 78, 106):
    circle(px0 + ox, py0 + 16, 13, (238, 176, 102))
for ox, oy in [(38, 132), (86, 122), (59, 172)]:
    circle(px0 + ox, py0 + oy, 15, (198, 62, 52))
    circle(px0 + ox - 4, py0 + oy - 4, 5, (232, 110, 96))
for ex in (px0 + 42, px0 + 76):                        # shocked eyes at cake
    circle(ex, py0 + 52, 11, (255, 255, 255))
    circle(ex - 5, py0 + 52, 5, INK)
ellipse(px0 + 59, py0 + 84, 8, 11, (120, 50, 30))      # gasp (under pepperoni row)
ellipse(px0 + 34, py0 + 230, 22, 9, INK)
ellipse(px0 + 86, py0 + 230, 22, 9, INK)

# frosting footprints fleeing across the shelf + dropped fork
for i, fx in enumerate(range(580, 850, 54)):
    fy = 672 + (i % 2) * 18
    ellipse(fx, fy, 16, 8, PINK_D, 220)                # sole
    ellipse(fx + 15, fy - 6, 7, 5, PINK_D, 220)        # toe
line(430, 700, 516, 684, 9, (150, 162, 180))           # fork handle
for t in range(4):
    line(516, 684, 542, 672 + t * 8, 5, (150, 162, 180))
circle(446, 696, 11, PINK)                             # frosting on the fork

# party confetti frozen mid-air — the secret night life, interrupted
for i, (fx, fy) in enumerate([(250, 250), (360, 220), (640, 240), (760, 300),
                              (300, 620), (820, 600), (560, 300), (430, 640)]):
    circle(fx, fy, 6, [(244, 114, 152), (250, 190, 60),
                       (90, 160, 230)][i % 3], 200)

# cold mist at the bottom of the fridge
for mxp, myp, mr in [(300, 906, 90), (512, 920, 120), (724, 906, 90)]:
    ellipse(mxp, myp, mr, 26, (255, 255, 255), 70)

# ---------------------------------------------------------------- clock: 3:00
ccx, ccy, cr = 512, 66, 56
circle(ccx, ccy, cr + 8, (30, 44, 66))
circle(ccx, ccy, cr, (255, 252, 240))
for k in range(12):
    a = k * math.pi / 6
    r1 = cr - (16 if k % 3 == 0 else 10)
    line(ccx + r1 * math.cos(a), ccy + r1 * math.sin(a),
         ccx + (cr - 4) * math.cos(a), ccy + (cr - 4) * math.sin(a),
         5 if k % 3 == 0 else 3, INK)
line(ccx, ccy, ccx, ccy - 40, 8, INK)                  # minute hand: 12
line(ccx, ccy, ccx + 30, ccy, 9, (220, 60, 70))        # hour hand: 3
circle(ccx, ccy, 7, INK)
# crescent moon in the top-left sky
circle(56, 58, 24, (255, 226, 130))
circle(72, 48, 20, (11, 15, 40))

# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            o = (y * W + x) * 3
            for c in range(3):
                s = 0
                for dy in range(SS):
                    row = ((y * SS + dy) * CW + x * SS) * 3 + c
                    for dx in range(SS):
                        s += canvas[row + dx * 3]
                out[o + c] = s // (SS * SS)
    return bytes(out)


def write_png(path, raw):
    stride = W * 3
    scan = b"".join(b"\x00" + raw[y * stride:(y + 1) * stride]
                    for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = "/output/entry.png"
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    size = write_png(path, downsample())
    assert size <= 1024 * 1024, size
    print(path, W, H, size)


if __name__ == "__main__":
    main()
