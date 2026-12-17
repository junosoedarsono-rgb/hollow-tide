#!/usr/bin/env python3
"""
HOLLOW TIDE - Season 1, Episode 1 - automatic video renderer.

Runs on GitHub Actions (or locally). It draws every frame in code, makes the
voiceover with free text-to-speech, mixes in generated ambient sound, and
writes a vertical 9:16 MP4 to ./output/HollowTide_S1E1.mp4

Edit the CONFIG and STORY sections to change names, lines, or timing.
"""
import asyncio
import math
import os
import random
import shutil
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# =====================================================================
# CONFIG
# =====================================================================
HERO = "Bill"
PET = "Liong"
VOICE = os.environ.get("VOICE", "en-US-AndrewNeural")   # free Microsoft Edge voice
RATE = os.environ.get("RATE", "+0%")                      # e.g. "+6%" to speak faster
CAPTIONS = os.environ.get("CAPTIONS", "1") == "1"         # burned-in subtitles
QUICK = os.environ.get("QUICK") == "1"                    # tiny fast test render
PREVIEW = os.environ.get("PREVIEW") == "1"                # only save still frames

FPS = int(os.environ.get("FPS", 8 if QUICK else 24))
W, H = (360, 640) if QUICK else (720, 1280)               # internal render size
OUT_W, OUT_H = (540, 960) if QUICK else (1080, 1920)      # final video size
S = W / 720.0
SR = 44100
LEAD, TAIL = 0.4, 0.7        # seconds of breathing room around each voice line
HZ = 0.60                    # horizon height (fraction of frame)

OUT = Path("output")
TMP = Path("work")
OUT.mkdir(exist_ok=True)
TMP.mkdir(exist_ok=True)

# =====================================================================
# STORY  (voiceover, minimum shot length, on-screen key words)
# key lines are (text, start_fraction, end_fraction) of the shot
# =====================================================================
SHOTS = [
    dict(id=1, min=10,
         text="My grandfather disappeared eleven years ago. Last night, a lawyer handed me a rusted key "
              "and one sentence: the ferry is yours. The Marigold sits at the end of Pier Nine, rusted "
              "and sagging. But the key fits.",
         keys=[("11 YEARS MISSING", .04, .50), ("THE MARIGOLD", .62, .97)]),
    dict(id=2, min=14,
         text=f"I turned it, and hundreds of glass lanterns lit along the walls, each glowing a different "
              f"shade of amber. Then something small hopped onto my shoe. An otter, with a lantern burning "
              f"at the tip of its tail. His name is {PET}. I don't know how I know.",
         keys=[(PET.upper(), .74, .98)]),
    dict(id=3, min=10,
         text="Then the clock struck two. The water went still as glass, and a line of quiet people "
              "appeared on the pier.",
         keys=[("2:00 AM \u2013 4:00 AM", .25, .92)]),
    dict(id=4, min=20,
         text="An old man stepped aboard first. He didn't pay with money. He whispered about the day his "
              "daughter learned to ride a bike, and the memory slipped from his lips like light. It floated "
              "into an empty lantern, and the lantern glowed warm. He smiled. Then he forgot why he'd come. "
              "That's the fare. A memory. Every passenger pays one.",
         keys=[("FARE: ONE MEMORY", .42, .95)]),
    dict(id=5, min=16,
         text=f"Then {PET}'s tail flared bright. At the end of the pier stood a tall figure in a grey coat, "
              f"a paper lantern where its face should be, a black ledger in its hands. The Toll Collector "
              f"said my grandfather's name. Then it said mine. Next to my name was a number, and a date. "
              f"Tonight.",
         keys=[("THE TOLL COLLECTOR", .22, .55), ("YOUR NAME. TONIGHT.", .78, 1.0)]),
    dict(id=6, min=10,
         text=f"Now the gangplank is creaking. {PET} is shaking. And I have maybe a minute to decide.",
         keys=[]),
    dict(id=7, min=9,
         text=f"What should {HERO} do? Comment A or B. If you like stories like this, follow for the next "
              f"episode, and share this with a friend.",
         keys=[]),
]
CHOICE_A = "Pay with a memory"
CHOICE_B = "Cast off and run"

# =====================================================================
# SMALL HELPERS
# =====================================================================
AMBER = (255, 176, 70)
MISTCOL = np.array([74, 132, 138], np.float32)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def seg(p, a, b):
    return smooth((p - a) / (b - a))


def dip(p, c, w):
    return max(0.0, 1 - abs(p - c) / w)


def mix_col(a, b, t):
    t = clamp(t)
    return tuple(int(lerp(a[i], b[i], t)) for i in range(3))


@lru_cache(None)
def F(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, int(size))
    try:
        return ImageFont.load_default(int(size))
    except TypeError:
        return ImageFont.load_default()


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


# =====================================================================
# BACKGROUNDS, MIST, GRAIN
# =====================================================================
def make_bg(kind):
    ys = np.arange(H, dtype=np.float32)[:, None] / H
    if kind == "harbor":
        top, bot = np.array((4, 16, 24), np.float32), np.array((18, 70, 78), np.float32)
        sky = top + (bot - top) * (np.clip(ys / HZ, 0, 1) ** 1.6)[..., None]
        wt = np.clip((ys - HZ) / (1 - HZ), 0, 1)
        w0, w1 = np.array((11, 46, 54), np.float32), np.array((3, 13, 19), np.float32)
        wat = w0 + (w1 - w0) * wt[..., None]
        col = np.where((ys < HZ)[..., None], sky, wat)
    elif kind == "interior":
        a, b = np.array((12, 40, 46), np.float32), np.array((5, 16, 20), np.float32)
        wall = a + (b - a) * np.clip(ys / 0.66, 0, 1)[..., None]
        f0, f1 = np.array((20, 26, 26), np.float32), np.array((6, 10, 12), np.float32)
        floor = f0 + (f1 - f0) * np.clip((ys - 0.66) / 0.34, 0, 1)[..., None]
        col = np.where((ys < 0.66)[..., None], wall, floor)
    else:
        a, b = np.array((9, 24, 30), np.float32), np.array((3, 9, 13), np.float32)
        col = a + (b - a) * ys[..., None]
    return np.clip(np.broadcast_to(col, (H, W, 3)), 0, 255).astype(np.uint8)


BG = {k: make_bg(k) for k in ("harbor", "interior", "dark")}


def make_mist(seed):
    rng = np.random.default_rng(seed)
    acc = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(4):
        gh, gw = 3 * 2 ** o, 4 * 2 ** o
        g = rng.random((gh, gw)).astype(np.float32)
        g[:, -1] = g[:, 0]  # wrap horizontally so it loops
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
    acc /= tot
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    ys = np.arange(H, dtype=np.float32)[:, None] / H
    prof = np.exp(-((ys - 0.64) / 0.26) ** 2)
    return (acc ** 1.4 * prof).astype(np.float32)


MIST_A, MIST_B = make_mist(11), make_mist(23)

_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx / W - 0.5) * 1.1) ** 2 + ((_yy / H - 0.5) * 0.8) ** 2)
VIG = (1 - 1.15 * _r ** 2).clip(0.25, 1)[..., None].astype(np.float32)
_grng = np.random.default_rng(5)
GRAIN = [_grng.normal(0, 1.8, (H, W, 1)).astype(np.float32) for _ in range(6)]


def apply_mist(a, mist_map, speed, t, k):
    m = np.roll(mist_map, int(speed * t * S), axis=1)
    a += (MISTCOL - a) * (m * k)[..., None]


# =====================================================================
# LIGHTS (glow layer)
# =====================================================================
class Lights:
    def __init__(self):
        self.items = []

    def add(self, x, y, r, col, k=1.0, reflect=False):
        self.items.append((x, y, r, col, k, None))
        hy = HZ * H
        if reflect and y < hy:
            self.items.append((x, hy + (hy - y) * 0.85, r * 0.55, col, k * 0.5, r * 1.6))


def apply_glow(a, L):
    if not L.items:
        return
    gw, gh = W // 4, H // 4
    g = Image.new("RGB", (gw, gh))
    dg = ImageDraw.Draw(g)
    for x, y, r, col, k, ry in L.items:
        rx = max(1.0, r / 4)
        rr = max(1.0, (ry if ry else r) / 4)
        c = tuple(int(min(255, v * min(k, 1.7))) for v in col)
        dg.ellipse((x / 4 - rx, y / 4 - rr, x / 4 + rx, y / 4 + rr), fill=c)
    t1 = np.asarray(g.filter(ImageFilter.GaussianBlur(1.6 + 1.2 * S)), np.float32)
    t2 = np.asarray(g.filter(ImageFilter.GaussianBlur(4 + 6 * S)), np.float32)
    mixg = np.clip(t1 * 0.6 + t2 * 0.55, 0, 255).astype(np.uint8)
    big = np.asarray(Image.fromarray(mixg).resize((W, H), Image.BILINEAR), np.float32)
    a[:] = 255 - (255 - a) * (255 - big) / 255


# =====================================================================
# FRAME CONTEXT
# =====================================================================
class Ctx:
    def __init__(self, kind, t, p, dur):
        self.img = Image.fromarray(BG[kind])
        self.d = ImageDraw.Draw(self.img)
        self.L = Lights()
        self.t, self.p, self.dur = t, p, dur

    def mid_mist(self, k=1.0):
        a = np.asarray(self.img, np.float32)
        apply_mist(a, MIST_A, 16, self.t, 0.55 * k)
        self.img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        self.d = ImageDraw.Draw(self.img)


# =====================================================================
# DRAWING PRIMITIVES
# =====================================================================
_rr = random.Random(5)
RIPPLES = [(_rr.random(), _rr.random() ** 1.7, _rr.random(), _rr.random() * 6.28) for _ in range(75)]
_rr = random.Random(9)
RAIN = [(_rr.random(), _rr.random(), _rr.random()) for _ in range(120)]


def draw_water(c, calm):
    d, t = c.d, c.t
    hy = HZ * H
    for fx, u, fl, ph in RIPPLES:
        y = hy + 6 * S + u * (H - hy)
        x = fx * W
        ln = (24 + fl * 100) * (0.4 + u) * S
        amp = (1 - calm) * (2 + 6 * u) * S
        yy = y + math.sin(t * 1.3 + ph) * amp * 0.5
        xx = x + math.sin(t * 0.5 + ph) * 12 * S * (1 - calm)
        sh = int(lerp(26, 62, fl))
        d.line((xx, yy, xx + ln, yy), fill=(sh - 12, sh + 28, sh + 36), width=max(1, int(1.6 * S)))


def rain(c):
    d, t = c.d, c.t
    for fx, fy, fs in RAIN:
        sp = (0.9 + fs * 0.8) * H * 0.9
        y = (fy * H + t * sp) % (H + 40) - 20
        x = (fx * W - t * sp * 0.10) % W
        ln = (14 + fs * 22) * S
        d.line((x, y, x - ln * 0.1, y + ln), fill=(66, 108, 116), width=1)


def lantern_grid(c, x0, y0, x1, y1, cols, rows, lit, seed=3, dark=(), special=None, reflect=False, gk=1.0):
    rng = random.Random(seed)
    d = c.d
    sz = min((x1 - x0) / cols, (y1 - y0) / rows) * 0.34
    pos = {}
    for r in range(rows):
        for q in range(cols):
            x = lerp(x0, x1, (q + .5) / cols) + (rng.random() - .5) * sz * .6
            y = lerp(y0, y1, (r + .5) / rows) + (rng.random() - .5) * sz * .6
            th = (1 - r / max(1, rows - 1)) * 0.72 + rng.random() * 0.28
            warm = rng.random()
            col = (255, int(lerp(140, 205, warm)), int(lerp(45, 120, warm)))
            k = clamp((lit - th) / 0.10)
            if (r, q) in dark:
                k = 0.0
            if special and (r, q) == special[0]:
                k = special[1]
            pos[(r, q)] = (x, y)
            d.line((x, y - sz * 1.5, x, y - sz * .8), fill=(30, 46, 50), width=1)
            d.rounded_rectangle((x - sz * .55, y - sz * .8, x + sz * .55, y + sz * .8), radius=sz * .4,
                                fill=mix_col((16, 38, 44), col, k * .95), outline=(46, 78, 82))
            if k > .05:
                c.L.add(x, y, sz * 1.9, col, .5 * k * gk, reflect=reflect)
    return pos


def draw_ferry(c, cx, by, w, lit, seed=3):
    d = c.d
    h = w * .34
    d.polygon([(cx - w / 2, by - h * .30), (cx + w / 2, by - h * .34), (cx + w * .42, by + h * .02),
               (cx - w * .44, by + h * .04)], fill=(10, 22, 27))
    d.rectangle((cx - w * .30, by - h * .82, cx + w * .28, by - h * .30), fill=(14, 31, 36))
    d.polygon([(cx - w * .34, by - h * .82), (cx + w * .32, by - h * .82), (cx + w * .26, by - h * .95),
               (cx - w * .28, by - h * .95)], fill=(8, 18, 22))
    d.rectangle((cx + w * .08, by - h * 1.25, cx + w * .16, by - h * .95), fill=(10, 22, 27))
    d.line((cx - w / 2, by - h * .30, cx + w / 2, by - h * .34), fill=(32, 56, 62), width=max(1, int(w * .008)))
    return lantern_grid(c, cx - w * .27, by - h * .76, cx + w * .25, by - h * .02, 12, 7, lit, seed, reflect=True)


def draw_pier(c, vx, vy):
    d = c.d
    nl, nr = -0.25 * W, 1.25 * W
    fl, fr = vx - 0.03 * W, vx + 0.03 * W
    d.polygon([(fl, vy), (fr, vy), (nr, H), (nl, H)], fill=(23, 30, 31))
    for k in range(1, 19):
        tt = (k / 19) ** 2.2
        y = lerp(vy, H, tt)
        d.line((lerp(fl, nl, tt), y, lerp(fr, nr, tt), y), fill=(11, 16, 18), width=max(1, int(tt * 4 * S)))
    for j in range(1, 6):
        u = j / 6
        d.line((lerp(fl, fr, u), vy, lerp(nl, nr, u), H), fill=(14, 19, 21), width=1)
    d.line((fl, vy, nl, H), fill=(44, 76, 82), width=max(1, int(2 * S)))
    d.line((fr, vy, nr, H), fill=(44, 76, 82), width=max(1, int(2 * S)))
    for k in range(1, 9):
        tt = (k / 9) ** 2
        y = lerp(vy, H, tt)
        ph = (0.03 + 0.18 * tt) * H
        pw = max(1, 7 * tt * S * 2)
        for xe in (lerp(fl, nl, tt), lerp(fr, nr, tt)):
            d.rectangle((xe - pw / 2, y - ph, xe + pw / 2, y), fill=(9, 15, 17))


def lamp(c, x, y, h):
    d = c.d
    d.line((x, y, x, y - h), fill=(9, 15, 17), width=max(2, int(7 * S)))
    d.rectangle((x - 9 * S, y - h - 22 * S, x + 9 * S, y - h), fill=(255, 205, 120))
    d.polygon([(x - 14 * S, y - h - 22 * S), (x + 14 * S, y - h - 22 * S), (x, y - h - 36 * S)], fill=(9, 15, 17))
    c.L.add(x, y - h - 10 * S, 95 * S, AMBER, .75)


def harbor_far(c, calm, ferry_x=0.72, ferry_w=0.5, lit=0.0, moon=True):
    d = c.d
    if moon:
        mx, my, mr = 0.22 * W, 0.17 * H, 0.05 * W
        d.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(176, 208, 204))
        c.L.add(mx, my, mr * 2.6, (110, 170, 170), 0.4, reflect=True)
    d.polygon([(0, HZ * H), (0, .55 * H), (.15 * W, .57 * H), (.30 * W, .545 * H), (.50 * W, .575 * H),
               (.70 * W, .56 * H), (W, .575 * H), (W, HZ * H)], fill=(8, 26, 32))
    draw_water(c, calm)
    if ferry_w > 0:
        draw_ferry(c, ferry_x * W, (HZ + .012) * H, ferry_w * W, lit)


def draw_key(c, x, y, size, ang, col):
    d = c.d
    dx, dy = math.cos(ang), math.sin(ang)
    x2, y2 = x + dx * size * 2.2, y + dy * size * 2.2
    d.line((x, y, x2, y2), fill=col, width=max(1, int(size * .28)))
    r = size * .55
    d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=max(1, int(size * .25)))
    nx, ny = -dy, dx
    for k in (0.0, 0.3):
        px, py = x2 - dx * size * (.15 + k), y2 - dy * size * (.15 + k)
        d.line((px, py, px + nx * size * .5, py + ny * size * .5), fill=col, width=max(1, int(size * .22)))


def draw_person(c, x, y, h, coat, hair=None, skin=(118, 86, 70), rim=None, rimside=1,
                hood=False, hand=None, cane=False, hat=False):
    d = c.d
    legc = tuple(int(v * .35) for v in coat)
    hr = h * .07
    sh = y - h * .78
    hy = y - h * .875
    d.rectangle((x - h * .07, y - h * .30, x - h * .015, y), fill=legc)
    d.rectangle((x + h * .015, y - h * .30, x + h * .07, y), fill=legc)
    d.ellipse((x - h * .095, y - h * .022, x - h * .005, y + h * .012), fill=(5, 8, 10))
    d.ellipse((x + h * .005, y - h * .022, x + h * .095, y + h * .012), fill=(5, 8, 10))
    d.polygon([(x - h * .13, sh), (x + h * .13, sh), (x + h * .19, y - h * .22), (x - h * .19, y - h * .22)], fill=coat)
    aw = max(2, int(h * .045))
    d.line((x - h * .13, sh + h * .02, x - h * .17, sh + h * .34), fill=coat, width=aw)
    if hand:
        hx2, hy2 = x + h * hand[0], y + h * hand[1]
        d.line((x + h * .13, sh + h * .02, hx2, hy2), fill=coat, width=aw)
        d.ellipse((hx2 - h * .022, hy2 - h * .022, hx2 + h * .022, hy2 + h * .022), fill=skin)
    else:
        d.line((x + h * .13, sh + h * .02, x + h * .17, sh + h * .34), fill=coat, width=aw)
    if cane and hand:
        d.line((hx2, hy2, hx2 + h * .01, y), fill=(60, 44, 30), width=max(1, int(h * .015)))
    d.ellipse((x - hr, hy - hr * 1.15, x + hr, hy + hr * 1.15), fill=coat if hood else skin)
    if hood:
        d.pieslice((x - hr * 1.3, hy - hr * 1.4, x + hr * 1.3, hy + hr * 1.2), 180, 360, fill=coat)
    if hair:
        d.pieslice((x - hr * 1.08, hy - hr * 1.25, x + hr * 1.08, hy + hr * 1.05), 180, 360, fill=hair)
    if hat:
        d.rectangle((x - hr * 1.5, hy - hr * 1.0, x + hr * 1.5, hy - hr * .8), fill=legc)
        d.rectangle((x - hr * .9, hy - hr * 1.8, x + hr * .9, hy - hr * .9), fill=legc)
    if rim:
        w = max(1, int(h * .012))
        d.line((x + rimside * h * .13, sh, x + rimside * h * .16, sh + h * .30), fill=rim, width=w)
        if rimside > 0:
            d.arc((x - hr, hy - hr * 1.15, x + hr, hy + hr * 1.15), -70, 70, fill=rim, width=w)
        else:
            d.arc((x - hr, hy - hr * 1.15, x + hr, hy + hr * 1.15), 110, 250, fill=rim, width=w)


def draw_otter(c, x, y, s, t, facing=1, jitter=0.0, flare=0.0):
    d = c.d
    x += math.sin(t * 38) * jitter * s * .02
    f = facing
    fur, fur2 = (64, 50, 42), (98, 76, 60)
    sx, sy = x - f * s * .40, y - s * .12
    ex, ey = x - f * s * .78, y - s * .60
    cx_, cy_ = x - f * s * .85, y - s * .10
    pts = []
    for i in range(14):
        u = i / 13
        pts.append(((1 - u) ** 2 * sx + 2 * (1 - u) * u * cx_ + u * u * ex,
                    (1 - u) ** 2 * sy + 2 * (1 - u) * u * cy_ + u * u * ey))
    for i in range(13):
        d.line((pts[i], pts[i + 1]), fill=fur, width=max(2, int(s * .075 * (1 - i / 22))))
    tip = pts[-1]
    r = s * .07
    d.ellipse((tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r), fill=(255, 218, 150))
    pulse = .85 + .15 * math.sin(t * 5)
    c.L.add(tip[0], tip[1], s * .32 * (1 + flare), AMBER, (.9 + flare * .7) * pulse)
    d.ellipse((x - s * .5, y - s * .30, x + s * .40, y), fill=fur)
    d.ellipse((x - s * .38, y - s * .14, x + s * .30, y + s * .005), fill=fur2)
    hx, hy = x + f * s * .42, y - s * .30
    d.ellipse((hx - s * .17, hy - s * .15, hx + s * .17, hy + s * .15), fill=fur)
    d.ellipse((hx + f * s * .08 - s * .10, hy, hx + f * s * .08 + s * .10, hy + s * .12), fill=fur2)
    d.ellipse((hx + f * s * .14 - s * .03, hy + s * .005, hx + f * s * .14 + s * .03, hy + s * .045), fill=(10, 8, 8))
    d.ellipse((hx + f * s * .03 - s * .022, hy - s * .05, hx + f * s * .03 + s * .022, hy - s * .01), fill=(8, 6, 6))
    d.ellipse((hx - f * s * .06 - s * .05, hy - s * .19, hx - f * s * .06 + s * .05, hy - s * .11), fill=fur)


def draw_collector(c, x, y, h, t, open_k=0.0):
    d = c.d
    coat, shade = (88, 94, 98), (54, 60, 64)
    sh = y - h * .80
    d.polygon([(x - h * .10, sh), (x + h * .10, sh), (x + h * .17, y), (x - h * .17, y)], fill=coat)
    d.polygon([(x, sh), (x + h * .10, sh), (x + h * .17, y), (x, y)], fill=shade)
    d.polygon([(x - h * .11, sh), (x + h * .11, sh), (x + h * .06, sh - h * .05), (x - h * .06, sh - h * .05)], fill=shade)
    hy = y - h * .90
    rx, ry = h * .062, h * .085
    fl = .82 + .12 * math.sin(t * 17) + .06 * math.sin(t * 5.3)
    d.line((x, hy - ry, x, hy - ry - h * .03), fill=(30, 30, 30), width=2)
    col = (min(255, int(250 * fl + 5)), int(170 * fl), int(90 * fl))
    d.ellipse((x - rx, hy - ry, x + rx, hy + ry), fill=col)
    rib = (int(col[0] * .6), int(col[1] * .5), int(col[2] * .4))
    for kk in (.4, .75):
        d.ellipse((x - rx * kk, hy - ry, x + rx * kk, hy + ry), outline=rib, width=1)
    for yy in (-.45, 0.0, .45):
        d.line((x - rx * .85, hy + ry * yy, x + rx * .85, hy + ry * yy), fill=rib, width=1)
    c.L.add(x, hy, h * .26, (255, 150, 60), fl * .85)
    lx, ly = x, y - h * .58
    lw, lh = h * .085, h * .11
    pg = mix_col((8, 8, 10), (125, 118, 100), open_k)
    d.rectangle((lx - lw, ly - lh / 2, lx, ly + lh / 2), fill=pg, outline=(4, 4, 6))
    d.rectangle((lx, ly - lh / 2, lx + lw, ly + lh / 2), fill=pg, outline=(4, 4, 6))
    aw = max(2, int(h * .04))
    d.line((x - h * .10, sh + h * .03, lx - lw, ly), fill=coat, width=aw)
    d.line((x + h * .10, sh + h * .03, lx + lw, ly), fill=coat, width=aw)
    if open_k > 0:
        d.line((lx + lw * .2, ly, lx + lw * .8, ly), fill=(170, 30, 28), width=max(1, int(h * .006)))
        c.L.add(lx + lw * .5, ly, lw * 1.6, (255, 40, 30), .8 * open_k)


# =====================================================================
# SCENES - each returns a dict: cam=(cx, cy, zoom), optional bright, mist
# =====================================================================
def kind1(p): return "harbor"
def kind2(p): return "dark" if p < .30 else "harbor"
def kind3(p): return "harbor"
def kind4(p): return "interior"
def kind5(p): return "harbor" if p < .72 else "dark"
def kind6(p): return "harbor" if p < .66 else "dark"
def kind7(p): return "harbor"


def scene1(c):
    t, p = c.t, c.p
    harbor_far(c, calm=0.0, ferry_x=.72, ferry_w=.50, lit=0.0)
    c.mid_mist()
    draw_pier(c, .72 * W, HZ * H + 4 * S)
    lamp(c, .14 * W, .90 * H, .34 * H)
    bx, by, bh = .40 * W, .99 * H, .52 * H
    by += math.sin(t * 1.6) * 2 * S
    draw_person(c, bx, by, bh, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54), rimside=-1, hand=(.17, -.52))
    kx, ky = bx + .17 * bh, by - .52 * bh
    draw_key(c, kx, ky, bh * .09, -.6, (150, 100, 62))
    c.L.add(kx, ky, bh * .07, AMBER, .3)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, bx + .04 * W, e), lerp(.60 * H, by - .60 * bh, e), lerp(1.0, 1.5, e)))


def scene2(c):
    t, p = c.t, c.p
    if p < .30:                                           # close-up: key in the lock
        d = c.d
        for i in range(0, 9):
            x = i * W / 8
            d.rectangle((x, 0, x + W / 8 - 3, H), fill=(18 + i % 2 * 3, 26, 28))
        lx, ly, lr = .5 * W, .46 * H, .17 * W
        d.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=(92, 70, 34), outline=(58, 44, 22), width=int(6 * S))
        d.ellipse((lx - lr * .8, ly - lr * .8, lx + lr * .8, ly + lr * .8), outline=(150, 118, 58), width=int(3 * S))
        d.ellipse((lx - 16 * S, ly - 22 * S, lx + 16 * S, ly + 6 * S), fill=(6, 8, 8))
        d.polygon([(lx - 9 * S, ly), (lx + 9 * S, ly), (lx + 14 * S, ly + 40 * S), (lx - 14 * S, ly + 40 * S)], fill=(6, 8, 8))
        ang = lerp(math.radians(200), math.radians(110), seg(p, .08, .24))
        ks = 50 * S
        kx, ky = lx - math.cos(ang) * ks * 2.2, ly - 6 * S - math.sin(ang) * ks * 2.2
        draw_key(c, kx, ky, ks, ang, (150, 96, 58))
        c.L.add(lx, ly, lr * .7, AMBER, .22 + .5 * dip(p, .25, .03))
        c.mid_mist(.35)
        return dict(cam=(.5 * W, .46 * H, lerp(1.0, 1.15, p / .3)), bright=1 - dip(p, .30, .03) * .9, mist=.5)
    lit = seg(p, .34, .66)
    harbor_far(c, calm=.2, ferry_w=0, moon=True)
    draw_ferry(c, .5 * W, .80 * H, 1.7 * W, lit)
    c.mid_mist(.8)
    draw_pier(c, .5 * W, .84 * H)
    bx, by, bh = .36 * W, .985 * H, .55 * H
    draw_person(c, bx, by, bh, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54), rimside=1)
    if p > .70:
        u = seg(p, .70, .86)
        draw_otter(c, lerp(.95 * W, .45 * W, u), by - .22 * H * math.sin(math.pi * u), .20 * W, t, facing=-1,
                   flare=.3 * (1 - u))
    rain(c)
    cy = lerp(.80 * H, .42 * H, seg(p, .30, .62))
    cy = lerp(cy, .82 * H, seg(p, .62, .80))
    return dict(cam=(.5 * W, cy, 1.25 + .2 * seg(p, .80, 1.0)), bright=1 - dip(p, .30, .03) * .9)


def scene3(c):
    t, p = c.t, c.p
    calm = seg(p, .10, .30)
    harbor_far(c, calm=calm, ferry_x=.66, ferry_w=.46, lit=1.2)
    vx, vy = .62 * W, HZ * H + 6 * S
    for s_p in (.18, .38):                                # rings from the two strikes
        age = (p - s_p) * c.dur
        if 0 < age < 4.5:
            rx = age / 4.5 * .85 * W
            col = mix_col((130, 200, 200), (10, 44, 52), age / 4.5)
            c.d.ellipse((vx - rx, .67 * H - rx * .14, vx + rx, .67 * H + rx * .14), outline=col, width=max(1, int(2 * S)))
    c.mid_mist()
    draw_pier(c, vx, vy)
    cxk, cyk, cr = .16 * W, .30 * H, .085 * W
    d = c.d
    d.rectangle((cxk - cr * .09, cyk, cxk + cr * .09, cyk + cr * 5.6), fill=(8, 15, 18))
    d.ellipse((cxk - cr * 1.15, cyk - cr * 1.15, cxk + cr * 1.15, cyk + cr * 1.15), fill=(30, 52, 56))
    d.ellipse((cxk - cr, cyk - cr, cxk + cr, cyk + cr), fill=(232, 212, 164))
    for i in range(12):
        a = i * math.pi / 6
        d.line((cxk + math.sin(a) * cr * .82, cyk - math.cos(a) * cr * .82,
                cxk + math.sin(a) * cr * .95, cyk - math.cos(a) * cr * .95), fill=(60, 44, 30), width=max(1, int(2 * S)))
    d.line((cxk, cyk, cxk, cyk - cr * .85), fill=(40, 30, 24), width=max(1, int(3 * S)))
    a2 = math.radians(60)
    d.line((cxk, cyk, cxk + math.sin(a2) * cr * .55, cyk - math.cos(a2) * cr * .55), fill=(40, 30, 24), width=max(2, int(4 * S)))
    pulse = max(dip(p, .18, .04), dip(p, .38, .04))
    c.L.add(cxk, cyk, cr * 2.0, (240, 190, 110), .45 + .5 * pulse, reflect=False)
    rng = random.Random(4)
    n = 9
    for i in range(n):
        q = .15 + .80 * (i / (n - 1))
        x = lerp(vx, .42 * W, q ** 1.2) + rng.uniform(-.02, .02) * W
        y = lerp(vy + .02 * H, .93 * H, q ** 1.7)
        h = lerp(.05 * H, .46 * H, q ** 1.7) * rng.uniform(.93, 1.06)
        a = clamp((p - (.34 + i * .05)) / .06)
        if a <= 0:
            continue
        coat = mix_col((14, 40, 48), (10 + rng.randint(0, 8), 20 + rng.randint(0, 8), 26 + rng.randint(0, 8)), a)
        draw_person(c, x, y, h, coat=coat, skin=coat, hood=rng.random() < .5, hat=rng.random() < .4,
                    rim=mix_col((14, 40, 48), (70, 100, 104), a), rimside=-1)
    return dict(cam=(lerp(.5 * W, .40 * W, smooth(p)), lerp(.55 * H, .50 * H, smooth(p)), lerp(1.0, 1.22, smooth(p))))


def scene4(c):
    t, p = c.t, c.p
    d = c.d
    tq = seg(p, .62, .82)
    pos = lantern_grid(c, .04 * W, .07 * H, .96 * W, .56 * H, 6, 8, 1.3, seed=8, dark={(1, 1), (4, 3), (6, 0), (3, 5)},
                       special=((2, 4), tq), gk=.7)
    for i in range(1, 9):
        y = lerp(.66 * H, H, (i / 9) ** 1.6)
        d.line((0, y, W, y), fill=(8, 12, 14), width=max(1, int(2 * S)))
    c.mid_mist(.35)
    ox, oy, oh = .28 * W, .90 * H, .50 * H
    draw_person(c, ox, oy, oh, coat=(48, 52, 56), hair=(150, 150, 150), skin=(126, 96, 82), rim=(150, 100, 52),
                rimside=1, hand=(.17, -.40), cane=True)
    draw_person(c, .73 * W, .94 * H, .56 * H, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54), rimside=-1)
    draw_otter(c, .54 * W, .945 * H, .20 * W, t, facing=1)
    mouth = (ox + .01 * oh, oy - .845 * oh)
    tgt = pos[(2, 4)]
    q = seg(p, .22, .62)
    if 0 < q < 1:
        c1 = (mouth[0] + .10 * W, mouth[1] - .12 * H)
        c2 = (tgt[0] - .20 * W, tgt[1] + .16 * H)

        def bez(u):
            return tuple((1 - u) ** 3 * mouth[i] + 3 * (1 - u) ** 2 * u * c1[i] + 3 * (1 - u) * u ** 2 * c2[i] + u ** 3 * tgt[i] for i in (0, 1))
        for j in range(36):
            u = q * j / 35
            x, y = bez(u)
            r = (2 + 6 * (j / 35)) * S
            d.ellipse((x - r, y - r, x + r, y + r), fill=mix_col((120, 90, 40), (255, 226, 150), j / 35))
            if j % 4 == 0:
                c.L.add(x, y, r * 4, (255, 210, 120), .7 * (j / 35))
        hx, hy = bez(q)
        c.L.add(hx, hy, 26 * S, (255, 230, 160), .9)
    return dict(cam=(lerp(.5 * W, .62 * W, smooth(p)), lerp(.58 * H, .38 * H, smooth(p)), lerp(1.0, 1.35, smooth(p))))


def scene5(c):
    t, p = c.t, c.p
    if p < .72:
        harbor_far(c, calm=.9, ferry_x=.80, ferry_w=.40, lit=1.2)
        c.mid_mist()
        vx, vy = .62 * W, HZ * H + 6 * S
        draw_pier(c, vx, vy)
        draw_collector(c, vx, vy + .02 * H, .17 * H, t, open_k=seg(p, .40, .55))
        bx, by, bh = .30 * W, 1.0 * H, .52 * H
        draw_person(c, bx, by, bh, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54), rimside=1)
        flare = 1.6 * dip(p, .04, .10)
        draw_otter(c, .56 * W, .985 * H, .20 * W, t, facing=1, flare=flare)
        pan = seg(p, .14, .42)
        z = lerp(1.5, 2.2, pan) + .5 * seg(p, .45, .70)
        cx = lerp(.36 * W, vx, pan)
        cy = lerp(.78 * H, vy - .03 * H, pan)
        return dict(cam=(cx, cy, z), bright=1 - dip(p, .72, .03) * .9)
    d = c.d
    u = (p - .72) / .28
    d.rectangle((.06 * W, .27 * H, .94 * W, .70 * H), fill=(6, 6, 8))
    d.polygon([(.10 * W, .30 * H), (.50 * W, .32 * H), (.50 * W, .67 * H), (.10 * W, .65 * H)], fill=(122, 114, 98))
    d.polygon([(.50 * W, .32 * H), (.90 * W, .30 * H), (.90 * W, .65 * H), (.50 * W, .67 * H)], fill=(132, 124, 106))
    d.line((.5 * W, .32 * H, .5 * W, .67 * H), fill=(30, 26, 22), width=int(4 * S))
    rng = random.Random(12)
    rows = int(lerp(2, 12, clamp(u * 1.6)))
    for side, x0 in ((0, .14 * W), (1, .54 * W)):
        for r in range(12):
            if r >= rows:
                break
            y = (.35 + r * .022) * H + side * 4 * S
            x = x0
            red = side == 1 and r == 6
            while x < x0 + .32 * W:
                ln = rng.uniform(.01, .05) * W
                d.line((x, y, min(x + ln, x0 + .32 * W), y + rng.uniform(-2, 2) * S),
                       fill=(170, 30, 28) if red else (40, 34, 30), width=max(1, int(3 * S)))
                x += ln + rng.uniform(.01, .03) * W
    c.L.add(.70 * W, .485 * H, .20 * W, (255, 40, 30), .8)
    c.mid_mist(.3)
    return dict(cam=(.5 * W, .48 * H, lerp(1.0, 1.25, u)), bright=1 - dip(p, .72, .03) * .9, mist=.4)


def scene6(c):
    t, p = c.t, c.p
    if p < .66:
        d = c.d
        harbor_far(c, calm=.6, ferry_w=0, moon=True)
        c.mid_mist()
        q = seg(p, .04, .60)
        creak = max(dip(p, .20, .02), dip(p, .35, .02), dip(p, .50, .02), dip(p, .60, .02)) * 6 * S
        d.polygon([(.22 * W, H), (.78 * W, H), (.545 * W, .58 * H + creak), (.455 * W, .58 * H + creak)], fill=(44, 33, 28))
        for i in range(1, 12):
            tt = (i / 12) ** 1.8
            y = lerp(.58 * H, H, tt)
            d.line((lerp(.455 * W, .22 * W, tt), y, lerp(.545 * W, .78 * W, tt), y), fill=(20, 14, 12), width=max(1, int(3 * tt * S)))
        d.line((.20 * W, .74 * H, .45 * W, .575 * H), fill=(90, 74, 60), width=max(1, int(3 * S)))
        d.line((.80 * W, .74 * H, .55 * W, .575 * H), fill=(90, 74, 60), width=max(1, int(3 * S)))
        y = lerp(.585 * H, .80 * H, q) + abs(math.sin(q * 8 * math.pi)) * 5 * S
        h = lerp(.17 * H, .60 * H, q ** 1.3)
        draw_collector(c, .5 * W + math.sin(t * 1.5) * 3 * S, y, h, t, open_k=.0)
        draw_person(c, .12 * W, 1.03 * H, .72 * H, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54), rimside=1,
                    hand=(.20, -.55))
        d.rectangle((.02 * W, .64 * H, .08 * W, H), fill=(9, 15, 17))
        draw_otter(c, .80 * W, .97 * H, .30 * W, t, facing=-1, jitter=1.0, flare=.5 + .5 * math.sin(t * 6))
        return dict(cam=(.5 * W, .62 * H, 1.15 + .1 * seg(p, .5, .66)), bright=1 - dip(p, .66, .03) * .9)
    d = c.d
    u = (p - .66) / .34
    d.rectangle((0, .30 * H, W, .72 * H), fill=(104, 76, 64))
    d.polygon([(.55 * W, .30 * H), (W, .30 * H), (W, .72 * H), (.7 * W, .72 * H)], fill=(150, 104, 74))
    d.polygon([(0, .30 * H), (W, .30 * H), (W, .38 * H), (.7 * W, .36 * H), (.4 * W, .395 * H), (.15 * W, .37 * H), (0, .40 * H)], fill=(9, 9, 12))
    for ex in (.28 * W, .72 * W):
        ey = .50 * H
        blink = dip(p, .80, .02)
        d.ellipse((ex - .11 * W, ey - .034 * H, ex + .11 * W, ey + .034 * H), fill=(212, 206, 194))
        d.ellipse((ex - .036 * W, ey - .036 * W, ex + .036 * W, ey + .036 * W), fill=(66, 38, 26))
        d.ellipse((ex - .017 * W, ey - .017 * W, ex + .017 * W, ey + .017 * W), fill=(5, 5, 7))
        d.ellipse((ex + .008 * W, ey - .026 * W, ex + .026 * W, ey - .010 * W), fill=(255, 210, 130))
        d.arc((ex - .115 * W, ey - .05 * H, ex + .115 * W, ey + .05 * H), 200, 340, fill=(20, 14, 14), width=int(7 * S))
        if blink > 0:
            d.rectangle((ex - .12 * W, ey - .04 * H, ex + .12 * W, ey - .04 * H + blink * .08 * H), fill=(104, 76, 64))
    d.line((.19 * W, .445 * H, .40 * W, .415 * H), fill=(12, 8, 10), width=int(13 * S))
    d.line((.81 * W, .445 * H, .60 * W, .415 * H), fill=(12, 8, 10), width=int(13 * S))
    d.line((.5 * W, .46 * H, .49 * W, .60 * H), fill=(70, 50, 44), width=int(5 * S))
    c.L.add(.92 * W, .50 * H, .30 * W, AMBER, .30)
    c.L.add(.72 * W - 20 * S, .50 * H, 40 * S, AMBER, .2)
    c.mid_mist(.4)
    fade = 1 - dip(p, .66, .03) * .9
    fade *= 1 - seg(p, .90, 1.0)
    return dict(cam=(.5 * W, .5 * H, lerp(1.0, 1.12, u)), bright=fade, mist=1 + 1.5 * seg(p, .85, 1))


def scene7(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.7, ferry_x=.5, ferry_w=.62, lit=1.2)
    c.mid_mist()
    draw_pier(c, .5 * W, HZ * H + 6 * S)
    draw_person(c, .46 * W, .985 * H, .44 * H, coat=(20, 40, 52), hair=(8, 8, 12), rim=(140, 96, 52), rimside=1)
    draw_otter(c, .64 * W, .985 * H, .15 * W, t, facing=1)
    return dict(cam=(.5 * W, .55 * H, lerp(1.0, 1.06, p)))


SCENES = {1: (scene1, kind1), 2: (scene2, kind2), 3: (scene3, kind3), 4: (scene4, kind4),
          5: (scene5, kind5), 6: (scene6, kind6), 7: (scene7, kind7)}

# =====================================================================
# OVERLAYS: key words, captions, choice card
# =====================================================================
def text_c(d, xy, txt, size, fill, stroke=(0, 0, 0, 255), sw=3):
    f = F(size)
    try:
        d.text(xy, txt, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)
    except Exception:
        w = d.textlength(txt, font=f)
        d.text((xy[0] - w / 2, xy[1] - size / 2), txt, font=f, fill=fill)


def wrap(d, txt, f, maxw):
    lines, cur = [], ""
    for w in txt.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def overlay(img, shot, t, p, dur):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fade = clamp(min(t / .25, (dur - t) / .25))
    text_c(d, (W / 2, .150 * H), f"HOLLOW TIDE  \u00b7  S1 E1", 22 * S, (190, 226, 222, int(150 * fade)),
           (0, 0, 0, int(120 * fade)), 2)
    for txt, a, b in shot["keys"]:
        al = min((p - a) / (.25 / dur), (b - p) / (.25 / dur), 1)
        if al > 0:
            text_c(d, (W / 2, .205 * H), txt, 46 * S, (255, 236, 200, int(255 * al)), (0, 0, 0, int(230 * al)), max(2, int(3 * S)))
    if CAPTIONS:
        for cs, ce, ctxt in shot["caps"]:
            if cs <= t < ce:
                f = F(33 * S)
                lines = wrap(d, ctxt, f, .84 * W)
                lh = 33 * S * 1.3
                tot = lh * len(lines)
                y0 = .66 * H - tot / 2
                mw = max(d.textlength(l, font=f) for l in lines)
                d.rounded_rectangle((W / 2 - mw / 2 - 18 * S, y0 - 10 * S, W / 2 + mw / 2 + 18 * S, y0 + tot + 6 * S),
                                    radius=16 * S, fill=(0, 0, 0, int(120 * fade)))
                for i, l in enumerate(lines):
                    text_c(d, (W / 2, y0 + lh * (i + .5)), l, 33 * S, (246, 244, 236, 255), (0, 0, 0, 255), max(1, int(2 * S)))
    if shot["id"] == 7:
        a_t = seg(p, .06, .20)
        if a_t > 0:
            text_c(d, (W / 2, .295 * H), f"WHAT SHOULD {HERO.upper()} DO?", 40 * S, (255, 236, 200, int(255 * a_t)),
                   (0, 0, 0, int(230 * a_t)), max(2, int(3 * S)))
        for i, (letter, label, a0) in enumerate((("A", CHOICE_A, .16), ("B", CHOICE_B, .30))):
            al = seg(p, a0, a0 + .14)
            if al <= 0:
                continue
            cy = (.385 + i * .105) * H + (1 - al) * 24 * S
            d.rounded_rectangle((.09 * W, cy - .04 * H, .91 * W, cy + .04 * H), radius=22 * S,
                                fill=(10, 36, 42, int(220 * al)), outline=(255, 176, 70, int(240 * al)), width=max(2, int(3 * S)))
            r = .032 * H
            d.ellipse((.13 * W, cy - r, .13 * W + 2 * r, cy + r), fill=(255, 176, 70, int(255 * al)))
            text_c(d, (.13 * W + r, cy), letter, 40 * S, (10, 24, 28, int(255 * al)), (0, 0, 0, 0), 0)
            text_c(d, (.13 * W + 2 * r + .06 * W + (.91 * W - .13 * W - 2 * r - .06 * W) / 2 - .03 * W, cy), label, 30 * S,
                   (250, 240, 220, int(255 * al)), (0, 0, 0, int(200 * al)), max(1, int(2 * S)))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def make_caps(text, adur):
    words = text.split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 7 or (w[-1] in ".?!" and len(cur) >= 3):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    weights = [sum(len(w) + 2 for w in ch) for ch in chunks]
    tot = float(sum(weights))
    out, t0 = [], LEAD
    for ch, wgt in zip(chunks, weights):
        span = adur * wgt / tot
        out.append((t0, t0 + span, " ".join(ch)))
        t0 += span
    return out


# =====================================================================
# RENDER ONE FRAME
# =====================================================================
def render_frame(shot, t, p, dur, gidx):
    fn, kfn = SCENES[shot["id"]]
    c = Ctx(kfn(p), t, p, dur)
    ex = fn(c)
    a = np.asarray(c.img, np.float32)
    apply_mist(a, MIST_B, -24, t, 0.34 * ex.get("mist", 1.0))
    apply_glow(a, c.L)
    a *= VIG
    a += GRAIN[gidx % len(GRAIN)]
    bright = ex.get("bright", 1.0) * clamp(min(t / .25, (dur - t) / .25))
    a *= bright
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    cx, cy, z = ex["cam"]
    cw, ch = W / z, H / z
    x0, y0 = clamp(cx - cw / 2, 0, W - cw), clamp(cy - ch / 2, 0, H - ch)
    im = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    return overlay(im, shot, t, p, dur)


# =====================================================================
# VOICEOVER
# =====================================================================
def read_wav(path):
    with wave.open(str(path), "rb") as w:
        n, ch, raw = w.getnframes(), w.getnchannels(), None
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    return a.reshape(-1, ch).mean(1) if ch > 1 else a


async def _edge(text, path):
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate=RATE, pitch="-2Hz").save(str(path))


def make_voice(shot):
    i = shot["id"]
    mp3, wav = TMP / f"vo_{i}.mp3", TMP / f"vo_{i}.wav"
    for attempt in range(3):
        try:
            asyncio.run(_edge(shot["text"], mp3))
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", "-ar", SR, wav])
            a = read_wav(wav)
            if len(a) > SR:
                return a
        except Exception as e:
            print(f"  [voice] edge-tts attempt {attempt + 1} failed: {e}", file=sys.stderr)
    if shutil.which("espeak-ng"):
        try:
            raw = TMP / f"esp_{i}.wav"
            run(["espeak-ng", "-v", "en-us+m3", "-s", "148", "-w", raw, shot["text"]])
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-ac", "1", "-ar", SR, wav])
            print(f"  [voice] shot {i}: using espeak-ng fallback voice", file=sys.stderr)
            return read_wav(wav)
        except Exception as e:
            print(f"  [voice] espeak failed: {e}", file=sys.stderr)
    print(f"  [voice] shot {i}: NO VOICE, using silence", file=sys.stderr)
    return np.zeros(int(len(shot["text"].split()) / 2.5 * SR), np.float32)


# =====================================================================
# SOUND DESIGN (all synthesized)
# =====================================================================
def place(buf, start, sig, gain=1.0):
    i = int(start * SR)
    if i >= len(buf):
        return
    e = min(len(buf), i + len(sig))
    buf[i:e] += sig[:e - i] * gain


def bell(f=392.0, dur=5.0):
    t = np.arange(int(SR * dur)) / SR
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (2.4 / m ** .5)) for m, a in [(1, 1), (2.76, .55), (5.4, .3), (8.93, .18)])
    return (s / np.max(np.abs(s))).astype(np.float32)


def chime(f, dur=1.4):
    t = np.arange(int(SR * dur)) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) * (1 - np.exp(-t * 200))).astype(np.float32)


def sweep(dur, f0, f1):
    n = int(SR * dur)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * u) / SR
    return (np.sin(ph) * np.sin(np.pi * u) ** 2).astype(np.float32)


def thump(dur=.5):
    t = np.arange(int(SR * dur)) / SR
    return (np.sin(2 * np.pi * 58 * t) * np.exp(-t * 11)).astype(np.float32)


def creak(rng, dur=.7):
    n = int(SR * dur)
    low = np.interp(np.arange(n) / 30, np.arange(n // 30 + 2), rng.normal(size=n // 30 + 2))
    t = np.arange(n) / SR
    return (low * np.sin(np.pi * t / dur) * (0.5 + .5 * np.sin(2 * np.pi * 7 * t)) * .5).astype(np.float32)


def build_music(total, starts, durs):
    rng = np.random.default_rng(7)
    N = int((total + 1.5) * SR)
    t = np.arange(N) / SR
    buf = np.zeros(N, np.float32)
    for i, f in enumerate((55.0, 82.41, 110.0, 164.81)):
        buf += (np.sin(2 * np.pi * f * t + i) * (.6 + .4 * np.sin(2 * np.pi * (.05 + .013 * i) * t + i)) * .03).astype(np.float32)
    nl = N // 22 + 2
    sea = np.interp(np.arange(N) / 22, np.arange(nl), rng.normal(size=nl))
    buf += (sea * .045 * (.6 + .4 * np.sin(2 * np.pi * .09 * t))).astype(np.float32)
    st, du = dict(zip(range(1, 8), starts)), dict(zip(range(1, 8), durs))
    pent = [392, 440, 523, 587, 659, 784, 880]
    for k in range(int(du[2] * .34 / .26)):                       # lanterns lighting
        place(buf, st[2] + du[2] * .34 + k * .26, chime(rng.choice(pent)), .10)
    place(buf, st[3] + du[3] * .18, bell(), .22)                   # two strikes
    place(buf, st[3] + du[3] * .38, bell(), .22)
    place(buf, st[4] + du[4] * .22, sweep(du[4] * .40, 500, 1900), .08)   # memory ribbon
    place(buf, st[4] + du[4] * .64, chime(988, 2.5), .14)
    sw = np.sin(2 * np.pi * 49 * np.arange(int(du[5] * SR)) / SR) * np.sin(np.pi * np.arange(int(du[5] * SR)) / (du[5] * SR))
    place(buf, st[5], sw.astype(np.float32), .08)                  # ominous swell
    for fr in (.20, .35, .50, .60):                                # gangplank
        place(buf, st[6] + du[6] * fr, creak(rng), .22)
    for k in range(int(du[6] / .9)):                               # heartbeat
        place(buf, st[6] + k * .9, thump(), .26)
        place(buf, st[6] + k * .9 + .22, thump(), .16)
    place(buf, st[7], chime(523, 3.0), .09)
    return buf


def write_mix(voice, music, path, total):
    v = voice / (np.max(np.abs(voice)) + 1e-6) * .88
    m = np.zeros_like(music)
    m[:len(v)] += v[:len(m)]
    mix = m + music
    n = len(mix)
    fo = int(1.4 * SR)
    mix[int(total * SR):] *= 0
    end = int(total * SR)
    mix[max(0, end - fo):end] *= np.linspace(1, 0, min(fo, end))
    mix = mix / max(1.0, np.max(np.abs(mix)) / .95)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


# =====================================================================
# MAIN
# =====================================================================
def main():
    print(f"Rendering {W}x{H} -> {OUT_W}x{OUT_H} @ {FPS}fps")
    for s in SHOTS:
        print(f"Voice for shot {s['id']}...")
        a = make_voice(s)
        s["audio"] = a
        s["adur"] = len(a) / SR
        s["dur"] = max(s["min"], s["adur"] + LEAD + TAIL)
        s["caps"] = make_caps(s["text"], s["adur"])
        s["nf"] = int(round(s["dur"] * FPS))
    starts, acc = [], 0.0
    for s in SHOTS:
        starts.append(acc)
        acc += s["nf"] / FPS
    total = acc
    durs = [s["nf"] / FPS for s in SHOTS]
    print(f"Total length: {total:.1f}s", "(over 120s - try RATE=+6%)" if total > 120 else "")

    if PREVIEW:
        for s in SHOTS:
            for fr in (.25, .55, .9):
                t = s["dur"] * fr
                render_frame(s, t, fr, s["dur"], 0).save(OUT / f"preview_s{s['id']}_{int(fr * 100)}.png")
        print("Preview stills saved to ./output")
        return

    voice = np.zeros(int((total + 1.5) * SR), np.float32)
    for s, st in zip(SHOTS, starts):
        place(voice, st + LEAD, s["audio"])
    write_mix(voice, build_music(total, starts, durs), TMP / "mix.wav", total)

    mp4 = OUT / "HollowTide_S1E1.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(TMP / "mix.wav"),
           "-vf", f"scale={OUT_W}:{OUT_H}:flags=lanczos,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "9M", "-bufsize", "18M", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", str(mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    g = 0
    for s in SHOTS:
        print(f"Shot {s['id']}: {s['nf']} frames ({s['nf'] / FPS:.1f}s)", flush=True)
        for f in range(s["nf"]):
            t, p = f / FPS, f / s["nf"]
            im = render_frame(s, t, p, s["nf"] / FPS, g)
            if s["id"] == 1 and f == s["nf"] // 2:
                im.save(OUT / "cover.png")
            proc.stdin.write(im.tobytes())
            g += 1
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("ffmpeg failed")
    print(f"Done: {mp4}  ({mp4.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
