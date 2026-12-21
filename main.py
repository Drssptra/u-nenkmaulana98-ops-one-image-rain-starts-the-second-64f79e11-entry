#!/usr/bin/env python3
"""One Image: Rain Starts the Second the Laundry Goes Out.

Pure-stdlib flat illustration, rendered at 2x and box-downsampled to
1024x1024 for clean edges. No PIL, no network, deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
RW, RH = W * SS, H * SS

# ---------------------------------------------------------------- palette
INK      = (38, 44, 66)     # outline navy
SKY_SUN  = (126, 206, 244)  # sunny sky (left)
SKY_MID  = (150, 190, 214)
SKY_GREY = (112, 126, 150)  # storm sky (right)
SUN      = (255, 201, 60)
SUN_CORE = (255, 228, 120)
CLOUD_D  = (62, 72, 99)
CLOUD_M  = (82, 95, 124)
CLOUD_L  = (104, 118, 148)
GRASS_S  = (96, 186, 92)
GRASS_D  = (62, 142, 84)
GRASS_W  = (52, 116, 86)    # wet grass
FENCE    = (196, 158, 112)
FENCE_D  = (168, 128, 84)
WHITE    = (252, 252, 248)
WET_SPOT = (128, 168, 208)
DROP     = (64, 156, 240)
DROP_HI  = (205, 238, 255)
RED      = (232, 72, 72)
TEAL     = (28, 168, 168)
YELLOW   = (250, 190, 60)
PINK     = (244, 140, 170)
SKIN     = (244, 183, 140)
HAIR     = (92, 52, 36)
PANTS    = (64, 92, 168)
BASKET   = (222, 164, 92)
BASKET_D = (184, 126, 62)
CAT      = (240, 144, 64)

buf = bytearray(RW * RH * 3)


def _fill_span(y, x0, x1, col):
    if y < 0 or y >= RH:
        return
    x0 = max(0, x0)
    x1 = min(RW - 1, x1)
    if x1 < x0:
        return
    i = (y * RW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    x0, x1 = int(x * SS), int((x + w) * SS) - 1
    for yy in range(int(y * SS), int((y + h) * SS)):
        _fill_span(yy, x0, x1, col)


def ellipse(cx, cy, rx, ry, col):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _fill_span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _fill_span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col)


def line(x1, y1, x2, y2, w, col):
    """Thick capsule line."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    circle(x1, y1, w / 2, col)
    circle(x2, y2, w / 2, col)


def outline_poly(pts, col, w=6):
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        line(x1, y1, x2, y2, w, col)


def shape(pts, col, w=6):
    poly(pts, col)
    outline_poly(pts, INK, w)


def disc(cx, cy, rx, ry, col, w=6):
    ellipse(cx, cy, rx + w / 2, ry + w / 2, INK)
    ellipse(cx, cy, rx, ry, col)


def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = max(8, int(abs(a1 - a0) / 8))
    prev = None
    for i in range(steps + 1):
        rad = math.radians(a0 + (a1 - a0) * i / steps)
        pt = (cx + rx * math.cos(rad), cy + ry * math.sin(rad))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], w, col)
        prev = pt


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------- scene
def sky():
    # horizontal gradient: sunny left -> storm grey right, warmer near sun
    for x in range(0, W, 4):
        t = x / W
        if t < 0.45:
            col = lerp(SKY_SUN, SKY_MID, t / 0.45)
        else:
            col = lerp(SKY_MID, SKY_GREY, (t - 0.45) / 0.55)
        rect(x, 0, 4, 790, col)
    # sun glow + rays, top-left, still shining on its half
    for r, col in ((150, (255, 240, 180)), (118, (255, 232, 150))):
        ellipse(150, 138, r, r, col)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        line(150 + 92 * math.cos(rad), 138 + 92 * math.sin(rad),
             150 + 128 * math.cos(rad), 138 + 128 * math.sin(rad), 13, SUN)
    disc(150, 138, 76, 76, SUN, 7)
    circle(150, 138, 58, SUN_CORE)
    # cheerful sun face, oblivious
    circle(128, 128, 7, INK)
    circle(172, 128, 7, INK)
    arc(150, 138, 34, 27, 18, 162, 8, INK)  # smile
    ellipse(112, 152, 12, 8, (255, 170, 110))
    ellipse(188, 152, 12, 8, (255, 170, 110))
    # one small innocent white cloud on the sunny side
    for cx, cy, rx, ry in ((330, 120, 62, 34), (380, 104, 52, 40),
                            (282, 108, 44, 30)):
        ellipse(cx, cy, rx, ry, WHITE)
    rect(272, 108, 162, 34, WHITE)


def storm_cloud():
    # big dark cloud rolling in from the right, parked over the laundry
    blobs = [(560, 196, 120, 74), (680, 150, 150, 96), (830, 128, 168, 104),
             (960, 168, 130, 88), (760, 208, 190, 80), (620, 232, 120, 56),
             (900, 226, 150, 62)]
    for cx, cy, rx, ry in blobs:
        ellipse(cx, cy, rx + 5, ry + 5, INK)
    for cx, cy, rx, ry in blobs:
        ellipse(cx, cy, rx, ry, CLOUD_D)
    for cx, cy, rx, ry in [(680, 132, 120, 70), (845, 108, 130, 72),
                           (560, 182, 84, 48)]:
        ellipse(cx, cy, rx, ry, CLOUD_M)
    ellipse(720, 108, 92, 44, CLOUD_L)
    ellipse(880, 92, 80, 38, CLOUD_L)
    # sly face: half-lidded eyes glancing down-left at the shirt, smirk
    for ex in (700, 812):
        ellipse(ex, 196, 30, 24, WHITE)
        circle(ex - 9, 206, 11, INK)          # pupils aimed at the laundry
        circle(ex - 13, 201, 4, WHITE)
        rect(ex - 32, 168, 64, 16, CLOUD_D)   # heavy eyelid
        line(ex - 32, 186, ex + 32, 182, 7, INK)
    line(664, 158, 726, 172, 9, INK)          # smug brows
    line(850, 158, 788, 172, 9, INK)
    arc(748, 216, 54, 34, 8, 128, 10, INK)    # crooked grin, deeper right
    ellipse(640, 240, 20, 12, (96, 108, 140))
    ellipse(880, 240, 20, 12, (96, 108, 140))


def yard():
    # fence
    rect(0, 648, W, 128, FENCE_D)
    for x in range(-10, W, 64):
        shape([(x, 776), (x, 648), (x + 28, 622), (x + 56, 648),
               (x + 56, 776)], FENCE, 5)
    rect(0, 684, W, 14, FENCE_D)
    rect(0, 736, W, 14, FENCE_D)
    # grass: sunny left, wet-dark right
    for x in range(0, W, 4):
        t = x / W
        col = lerp(GRASS_S, GRASS_W, max(0.0, (t - 0.35) / 0.65))
        rect(x, 776, 4, H - 776, col)
    rect(0, 776, W, 10, GRASS_D)
    # grass tufts + flowers on the dry side
    tufts = [(60, 830), (150, 900), (300, 850), (430, 940), (560, 870),
             (700, 950), (850, 880), (960, 940), (210, 970), (640, 820)]
    for x, y in tufts:
        for d in (-14, 0, 14):
            line(x, y, x + d, y - 30, 6, GRASS_D)
    for x, y, col in [(96, 872, PINK), (250, 820, YELLOW), (380, 896, PINK),
                      (120, 950, WHITE), (330, 962, YELLOW)]:
        for a in range(0, 360, 72):
            rad = math.radians(a)
            circle(x + 11 * math.cos(rad), y + 11 * math.sin(rad), 9, col)
        circle(x, y, 7, SUN)
    # the first puddle, already forming under the line
    ellipse(742, 952, 150, 30, (86, 140, 196))
    ellipse(742, 946, 118, 20, (120, 178, 226))
    ellipse(700, 944, 34, 7, DROP_HI)
    for x, y, r in ((660, 950, 18), (800, 958, 24), (742, 938, 13)):
        arc(x, y, r, r * 0.32, 0, 360, 4, DROP_HI)


def line_y(x):
    """Sagging clothesline height at x (poles at 84 and 946, y=352)."""
    t = (x - 84) / (946 - 84)
    return 352 + 46 * 4 * t * (1 - t)


def pin(x, col):
    y = line_y(x)
    rect(x - 7, y - 16, 14, 34, col)
    outline_poly([(x - 7, y - 16), (x + 7, y - 16), (x + 7, y + 18),
                  (x - 7, y + 18)], INK, 4)


def laundry():
    # poles
    for px in (84, 946):
        rect(px - 11, 330, 22, 470, (120, 84, 52))
        outline_poly([(px - 11, 330), (px + 11, 330), (px + 11, 800),
                      (px - 11, 800)], INK, 5)
        line(px - 52, 366, px + 52, 366, 14, (120, 84, 52))
        circle(px, 330, 15, RED)
        circle(px, 330, 15, RED)
        ellipse(px, 330, 15, 15, RED)
    # the line itself (behind garments' tops, pins drawn after)
    pts = [(84 + i * 20, line_y(84 + i * 20)) for i in range(44)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        line(x1, y1, x2, y2, 6, INK)

    # striped towel, left, still bone dry in the sun
    tx, tw = 128, 150
    ty = line_y(tx + tw / 2) - 6
    shape([(tx, ty), (tx + tw, ty - 8), (tx + tw - 6, ty + 216),
           (tx + 8, ty + 226)], TEAL, 6)
    for i, col in enumerate((WHITE, YELLOW, WHITE, PINK)):
        yy = ty + 34 + i * 48
        poly([(tx + 4, yy), (tx + tw - 4, yy - 6), (tx + tw - 5, yy + 22),
              (tx + 5, yy + 28)], col)

    # THE white shirt, center stage
    sx, sy = 452, line_y(545) - 4          # shoulder line
    shirt = [(sx + 22, sy), (sx + 66, sy - 14), (sx + 122, sy - 14),
             (sx + 168, sy), (sx + 228, sy + 74), (sx + 168, sy + 116),
             (sx + 168, sy + 268), (sx + 22, sy + 268), (sx + 22, sy + 116),
             (sx - 38, sy + 74)]
    shape(shirt, WHITE, 7)
    # collar + buttons + pocket
    for a in range(0, 181, 12):
        rad = math.radians(a)
        circle(sx + 94 + 30 * math.cos(rad), sy - 12 + 24 * math.sin(rad),
               5, (196, 208, 224))
    for i in range(4):
        circle(sx + 94, sy + 52 + i * 52, 6, (170, 186, 208))
    rect(sx + 112, sy + 84, 40, 44, (238, 244, 250))
    outline_poly([(sx + 112, sy + 84), (sx + 152, sy + 84),
                  (sx + 152, sy + 128), (sx + 112, sy + 128)], (170, 186, 208), 4)
    # first wet spots: the shirt is dry except where drops already landed
    for cx, cy, rx, ry in ((sx + 52, sy + 44, 34, 26), (sx + 140, sy + 30, 26, 20),
                           (sx + 96, sy + 96, 20, 15), (sx + 34, sy + 118, 16, 12)):
        ellipse(cx, cy, rx, ry, WET_SPOT)
        ellipse(cx - rx // 3, cy - ry // 3, rx // 2, ry // 2, (196, 218, 238))

    # red dress, right, under the cloud
    dx, dy = 712, line_y(782) - 6
    shape([(dx + 34, dy), (dx + 106, dy), (dx + 92, dy + 84),
           (dx + 140, dy + 238), (dx, dy + 238), (dx + 48, dy + 84)], RED, 6)
    for cx, cy in ((dx + 52, dy + 140), (dx + 96, dy + 176), (dx + 70, dy + 208)):
        circle(cx, cy, 10, (255, 214, 214))
    line(dx + 48, dy + 84, dx + 92, dy + 84, 10, YELLOW)

    # trousers + socks at the far right end
    px, py = 862, line_y(900) - 4
    shape([(px, py), (px + 84, py), (px + 80, py + 196), (px + 48, py + 196),
           (px + 42, py + 84), (px + 36, py + 196), (px + 4, py + 196)],
          PANTS, 6)
    rect(px, py, 84, 22, (48, 70, 132))
    for x, col in ((150, RED), (256, YELLOW),
                   (486, RED), (604, YELLOW), (748, TEAL), (816, PINK),
                   (878, YELLOW), (930, RED)):
        pin(x, col)


def raindrop(cx, cy, s):
    pts = [(cx, cy - s * 1.7)]
    for a in range(-60, 241, 15):
        rad = math.radians(a)
        pts.append((cx + s * math.cos(rad), cy + s * math.sin(rad)))
    shape(pts, DROP, 6)
    ellipse(cx - s * 0.36, cy + s * 0.28, s * 0.22, s * 0.38, DROP_HI)


def splash(cx, cy, s):
    for a in (-64, -34, -8, 20, 48, 72):
        rad = math.radians(a - 90)
        x2, y2 = cx + s * math.cos(rad), cy + s * math.sin(rad)
        line(cx, cy, x2, y2, 6, DROP)
        circle(x2, y2, 7, DROP)
        circle(x2 - 2, y2 - 2, 3, DROP_HI)
    ellipse(cx, cy + 2, s * 0.55, s * 0.16, DROP)


def rain():
    # thin streaks only under the cloud (right half)
    streaks = [(560, 300), (620, 330), (688, 292), (760, 322), (826, 288),
               (892, 330), (952, 296), (592, 420), (724, 452), (856, 428),
               (930, 470), (660, 520), (800, 540), (910, 580)]
    for x, y in streaks:
        line(x, y, x - 14, y + 52, 6, (150, 200, 240))
    # the first FAT drops, aimed at the white shirt
    raindrop(505, 322, 30)      # about to hit the left shoulder
    raindrop(592, 288, 26)      # next one already coming
    raindrop(548, 252, 20)
    raindrop(660, 318, 24)
    raindrop(448, 286, 17)
    raindrop(742, 300, 21)
    raindrop(858, 326, 18)
    # splash crowns where drops just landed on the shirt
    splash(504, 424, 34)
    splash(592, 410, 27)


def owner():
    # sprinting in from the sunny side, basket in one hand, reaching with
    # the other, eyes locked on the cloud. One slipper already lost.
    # trailing leg (back, toe-off) and driving leg (front, bent)
    line(318, 742, 238, 826, 40, PANTS)          # back thigh
    line(238, 826, 196, 916, 34, PANTS)          # back shin
    line(336, 748, 428, 812, 40, PANTS)          # front thigh
    line(428, 812, 404, 916, 34, PANTS)          # front shin
    # slipper on front foot; the other flying off behind
    ellipse(416, 928, 40, 16, RED)
    outline_poly([(378, 928), (454, 928)], INK, 5)
    ellipse(196, 928, 36, 15, RED)
    disc(74, 638, 40, 17, RED, 5)                 # lost slipper, mid-flight
    arc(74, 634, 22, 13, 180, 360, 8, (176, 44, 44))
    for i in range(3):                            # motion lines behind it
        line(14, 618 + i * 22, 30, 624 + i * 22, 6, INK)
    # torso leaning into the sprint (mustard top)
    shape([(282, 588), (372, 566), (398, 742), (300, 762)], YELLOW, 7)
    line(296, 730, 392, 712, 12, (224, 156, 40))
    # reaching arm toward the shirt hem
    line(366, 596, 452, 548, 34, YELLOW)          # sleeve
    line(446, 550, 528, 512, 26, SKIN)            # forearm
    circle(536, 510, 19, SKIN)                    # hand, fingers splayed
    for a in (-50, -18, 14, 46):
        rad = math.radians(a)
        line(536, 510, 536 + 34 * math.cos(rad), 510 + 34 * math.sin(rad),
             9, SKIN)
    # basket arm swung back
    line(292, 606, 216, 668, 34, YELLOW)
    line(222, 664, 176, 724, 26, SKIN)
    circle(172, 730, 17, SKIN)
    # laundry basket (empty - everything is already on the line!)
    shape([(86, 742), (262, 742), (238, 862), (112, 862)], BASKET, 7)
    for i in range(5):
        x = 108 + i * 34
        line(x, 752, x - 6 + i * 3, 852, 9, BASKET_D)
    line(96, 792, 252, 792, 9, BASKET_D)
    line(104, 828, 244, 828, 9, BASKET_D)
    rect(78, 728, 192, 24, BASKET_D)
    outline_poly([(78, 728), (270, 728), (270, 752), (78, 752)], INK, 5)
    arc(174, 736, 84, 54, 180, 360, 11, BASKET_D)  # handle up to her hand
    # one sock escaping the basket
    shape([(226, 700), (254, 700), (254, 736), (272, 752), (272, 772),
           (226, 772)], PINK, 5)
    # head: betrayed. Eyes up at the cloud, mouth open.
    disc(330, 500, 74, 80, SKIN, 7)
    # hair: swept-back cap above the brows + bun flying back
    ellipse(318, 438, 80, 46, HAIR)
    ellipse(330, 462, 72, 26, SKIN)               # forehead clears the eyes
    rect(248, 428, 34, 96, HAIR)
    ellipse(238, 428, 34, 34, HAIR)
    circle(238, 428, 13, (122, 74, 50))
    arc(330, 452, 74, 34, 180, 352, 12, HAIR)      # hairline sweep
    # raised, angled brows
    line(316, 478, 356, 464, 10, HAIR)
    line(368, 462, 404, 472, 10, HAIR)
    # wide eyes, pupils up-right at the cloud
    for ex in (338, 388):
        ellipse(ex, 502, 21, 25, WHITE)
        outline_poly([(ex - 21, 502), (ex, 477), (ex + 21, 502)], INK, 4)
        circle(ex + 8, 490, 10, INK)
        circle(ex + 12, 486, 4, WHITE)
    # nose + open betrayed mouth + cheek
    line(372, 512, 364, 532, 7, (214, 142, 102))
    ellipse(366, 556, 20, 26, (146, 44, 52))
    ellipse(366, 568, 13, 12, (232, 110, 120))
    ellipse(316, 540, 16, 11, (248, 158, 140))
    # sweat / shock marks
    for x, y in ((428, 446), (452, 486), (420, 404)):
        line(x, y, x + 22, y - 22, 7, INK)
    ellipse(382, 588, 20, 13, (214, 156, 44))     # wet spot on her shoulder
    # wet footprints trailing in from the right puddle side
    for x, y in ((486, 962), (548, 930), (612, 966)):
        ellipse(x, y, 26, 11, (74, 120, 92))


def cat():
    # cat fleeing the first drops, tail up, ears flat
    disc(884, 884, 58, 34, CAT, 5)
    disc(946, 856, 30, 30, CAT, 5)
    shape([(926, 838), (918, 806), (944, 824)], CAT, 4)
    shape([(950, 826), (962, 798), (972, 830)], CAT, 4)
    circle(956, 852, 6, INK)                      # wide eye
    ellipse(972, 866, 8, 6, PINK)                 # nose
    line(830, 872, 772, 800, 16, CAT)             # tail up
    circle(768, 794, 12, CAT)
    for x1, y1, x2, y2 in ((856, 908, 826, 950), (896, 912, 906, 954),
                           (926, 904, 962, 938)):
        line(x1, y1, x2, y2, 15, CAT)
    for x in (862, 892, 918):                     # stripes
        line(x, 856, x - 4, 884, 8, (206, 104, 40))
    raindrop(856, 664, 15)                        # drop chasing the cat


def birds():
    for x, y, s in ((392, 210, 26), (452, 168, 20)):
        line(x - s, y, x, y - s * 0.55, 7, INK)
        line(x, y - s * 0.55, x + s, y, 7, INK)


def render():
    sky()
    birds()
    yard()
    laundry()
    storm_cloud()      # cloud overlaps line top-right: it owns that sky
    rain()
    owner()
    cat()


# ---------------------------------------------------------------- PNG out
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * RW * 3
        r1 = (2 * y + 1) * RW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5]) >> 2
    return out


def write_png(path, px):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    render()
    px = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, px)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        size = write_png(path, px)
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
