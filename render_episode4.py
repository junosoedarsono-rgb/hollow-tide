    q#!/usr/bin/env python3
"""
HOLLOW TIDE - Season 1, Episode 4 - "The Eleventh Time"
(Episode 3 vote result: B "Take the pen" won with 67%.)

Reuses the engine in render_episode.py (keep that file in the repo), and upgrades it:
  - characters now breathe, blink, show expressions and sway
  - otter has whiskers, ear twitches and a swaying tail
  - gentle handheld camera drift, drifting light motes, moonlight shimmer on the water
  - background sound is about half as loud as before (still audible)
Output: output/HollowTide_S1E4.mp4
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import render_episode as E
from render_episode import (W, H, S, HZ, AMBER, SR, lerp, clamp, smooth, seg, dip, mix_col,
                            lantern_grid, rain, draw_key)

HERO, PET = E.HERO, E.PET
MUSIC_LEVEL = 0.45          # 1.0 = Episode 1-3 loudness. Raise (0.6) or lower (0.3) to taste.
VOTE_TITLE = "EPISODE 3 VOTE RESULT"
VOTE_ROWS = (("A", "Pull him aboard", 33, (110, 140, 146)),
             ("B", "Take the pen", 67, (255, 176, 70)))

SHOTS4 = [
    dict(id=1, min=11, vote=True,
         text="Sixty-seven percent of you said take the pen. So I took it. It was cold, and lighter than "
              "it should be. The Collector turned the ledger toward me, and I pressed the tip to the page.",
         keys=[]),
    dict(id=2, min=15,
         text="The ink came out red, and it moved before my hand did. A name wrote itself across the page. "
              "My name, in my own handwriting. And I knew that handwriting. It was the same as the two "
              "words scratched into the lantern.",
         keys=[("SAME HANDWRITING", .62, 1.0)]),
    dict(id=3, min=10,
         text="The Toll Collector began to tremble. This is the eleventh time, it said. And its voice, I "
              "realized, was not a stranger's. It was mine. Older. Worn thin.",
         keys=[("THE ELEVENTH TIME", .38, .95)]),
    dict(id=4, min=12,
         text="Slowly, it raised both hands and lifted the paper lantern from its shoulders. Underneath, "
              "there was no flame. There was a face. My face, older, tired, and wet with tears.",
         keys=[("HE IS YOU", .66, 1.0)]),
    dict(id=5, min=17,
         text="Every fare made me emptier, he said. Every memory I gave the tide, I became more of this. "
              "A coat, a lantern, a ledger. I scratched those words into the glass so you would never "
              "hold this pen. And you took it anyway.",
         keys=[("I TRIED TO WARN YOU", .64, 1.0)]),
    dict(id=6, min=15,
         text=f"Behind him, the horizon was turning grey. Dawn was coming. In the mist, my grandfather was "
              f"still drifting. The pen shook in my fingers, and {PET} pressed against my leg, as if he "
              f"already knew which choice would cost the most.",
         keys=[]),
    dict(id=7, min=9, choice=True,
         text=f"What should {HERO} do? Comment A or B. If you like stories like this, follow for the next "
              f"episode, and share this with a friend.",
         keys=[]),
]
E.CHOICE_A = "Throw the pen away"
E.CHOICE_B = "Sign it anyway"


# =====================================================================
# UPGRADED CHARACTERS
# =====================================================================
def person4(c, x, y, h, coat, hair=None, skin=(118, 86, 70), rim=None, rimside=1, hood=False,
            hand=None, cane=False, hat=False, mood="neutral", look=0.0, seed=0.0):
    d, t = c.d, c.t
    br = math.sin(t * 1.8 + seed)
    sway = math.sin(t * .9 + seed) * h * .004
    hs = math.sin(t * 1.3 + seed) * h * .010
    legc = tuple(int(v * .35) for v in coat)
    hr = h * .07
    sh = y - h * .78 - br * h * .003
    hx = x + sway * 1.5 + look * h * .012
    hy = y - h * .875 - br * h * .004
    d.rectangle((x - h * .07, y - h * .30, x - h * .015, y), fill=legc)
    d.rectangle((x + h * .015, y - h * .30, x + h * .07, y), fill=legc)
    d.ellipse((x - h * .095, y - h * .022, x - h * .005, y + h * .012), fill=(5, 8, 10))
    d.ellipse((x + h * .005, y - h * .022, x + h * .095, y + h * .012), fill=(5, 8, 10))
    d.polygon([(x - h * .13 + sway, sh), (x + h * .13 + sway, sh), (x + h * .19 + hs, y - h * .22),
               (x - h * .19 + hs * .6, y - h * .22)], fill=coat)
    if rim:
        soft = mix_col(coat, rim, .38)
        e0 = (x + rimside * h * .13 + sway, sh)
        e1 = (x + rimside * h * .19 + (hs if rimside > 0 else hs * .6), y - h * .22)
        d.line((e0, e1), fill=soft, width=max(1, int(h * .005)))
    aw = max(2, int(h * .045))
    d.line((x - h * .13 + sway, sh + h * .02, x - h * .17 + sway * 2, sh + h * .34 + br * h * .004), fill=coat, width=aw)
    hx2 = hy2 = None
    if hand:
        hx2 = x + h * hand[0] + math.sin(t * 1.1 + seed) * h * .004
        hy2 = y + h * hand[1] + math.sin(t * 1.4 + seed) * h * .004
        d.line((x + h * .13 + sway, sh + h * .02, hx2, hy2), fill=coat, width=aw)
        d.ellipse((hx2 - h * .022, hy2 - h * .022, hx2 + h * .022, hy2 + h * .022), fill=skin)
    else:
        d.line((x + h * .13 + sway, sh + h * .02, x + h * .17 + sway * 2, sh + h * .34 + br * h * .004), fill=coat, width=aw)
    if cane and hand:
        d.line((hx2, hy2, hx2 + h * .01, y), fill=(60, 44, 30), width=max(1, int(h * .015)))
    d.ellipse((hx - hr, hy - hr * 1.15, hx + hr, hy + hr * 1.15), fill=coat if hood else skin)
    if hood:
        d.pieslice((hx - hr * 1.3, hy - hr * 1.4, hx + hr * 1.3, hy + hr * 1.2), 180, 360, fill=coat)
    if hair:
        d.pieslice((hx - hr * 1.08, hy - hr * 1.25, hx + hr * 1.08, hy + hr * 1.05), 180, 360, fill=hair)
        d.polygon([(hx - hr * 1.0, hy - hr * .2), (hx - hr * .2, hy - hr * .75), (hx + hr * .6, hy - hr * .55),
                   (hx + hr * 1.0, hy - hr * .2), (hx + hr * 1.0, hy - hr * .9), (hx - hr * 1.0, hy - hr * .9)], fill=hair)
    if hat:
        d.rectangle((hx - hr * 1.5, hy - hr * 1.0, hx + hr * 1.5, hy - hr * .8), fill=legc)
        d.rectangle((hx - hr * .9, hy - hr * 1.8, hx + hr * .9, hy - hr * .9), fill=legc)
    if not hood and skin != coat and not hat:                        # face
        ey, ex = hy + hr * .02, hr * .38
        blink = ((t + seed * 1.7) % 3.8) < .13
        lw = max(1, int(h * .005))
        shift = {"worried": -hr * .16, "shout": -hr * .08, "neutral": 0.0, "stern": hr * .12}.get(mood, 0.0)
        for sg in (-1, 1):
            ecx = hx + sg * ex + look * hr * .15
            if blink:
                d.line((ecx - hr * .13, ey, ecx + hr * .13, ey), fill=(20, 12, 12), width=lw)
            else:
                d.ellipse((ecx - hr * .11, ey - hr * .13, ecx + hr * .11, ey + hr * .13), fill=(18, 12, 12))
            d.line((hx + sg * (ex + hr * .24), ey - hr * .34, hx + sg * (ex - hr * .20), ey - hr * .34 + shift),
                   fill=(26, 18, 14), width=lw + 1)
        my = hy + hr * .52
        if mood == "shout":
            d.ellipse((hx - hr * .2, my - hr * .1, hx + hr * .2, my + hr * .26), fill=(30, 12, 12))
        elif mood == "worried":
            d.arc((hx - hr * .22, my - hr * .02, hx + hr * .22, my + hr * .3), 200, 340, fill=(60, 30, 28), width=lw)
        else:
            d.line((hx - hr * .2, my, hx + hr * .2, my), fill=(60, 30, 28), width=lw)
    if rim:
        w = max(1, int(h * .008))
        if rimside > 0:
            d.arc((hx - hr, hy - hr * 1.15, hx + hr, hy + hr * 1.15), -70, 70, fill=rim, width=w)
        else:
            d.arc((hx - hr, hy - hr * 1.15, hx + hr, hy + hr * 1.15), 110, 250, fill=rim, width=w)


def otter4(c, x, y, s, t, facing=1, jitter=0.0, flare=0.0):
    d = c.d
    x += math.sin(t * 38) * jitter * s * .02
    y -= abs(math.sin(t * 2.4)) * s * .012
    f = facing
    fur, fur2 = (64, 50, 42), (98, 76, 60)
    sx, sy = x - f * s * .40, y - s * .12
    ex, ey = x - f * s * .78, y - s * .60 + math.sin(t * 2.6) * s * .03
    cx_, cy_ = x - f * s * .85 + math.sin(t * 2.0) * s * .04, y - s * .10 + math.sin(t * 2.6) * s * .05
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
    pulse = .85 + .15 * math.sin(t * 5) + .05 * math.sin(t * 13)
    c.L.add(tip[0], tip[1], s * .32 * (1 + flare), AMBER, (.9 + flare * .7) * pulse)
    br = math.sin(t * 3.2) * s * .006
    d.ellipse((x - s * .5, y - s * .30 - br, x + s * .40, y), fill=fur)
    d.ellipse((x - s * .38, y - s * .14, x + s * .30, y + s * .005), fill=fur2)
    hx, hy = x + f * s * .42, y - s * .30 - br
    d.ellipse((hx - s * .17, hy - s * .15, hx + s * .17, hy + s * .15), fill=fur)
    d.ellipse((hx + f * s * .08 - s * .10, hy, hx + f * s * .08 + s * .10, hy + s * .12), fill=fur2)
    d.ellipse((hx + f * s * .14 - s * .03, hy + s * .005, hx + f * s * .14 + s * .03, hy + s * .045), fill=(10, 8, 8))
    blink = (t % 3.1) < .12
    if blink:
        d.line((hx + f * s * .03 - s * .022, hy - s * .03, hx + f * s * .03 + s * .022, hy - s * .03), fill=(8, 6, 6), width=1)
    else:
        d.ellipse((hx + f * s * .03 - s * .022, hy - s * .05, hx + f * s * .03 + s * .022, hy - s * .01), fill=(8, 6, 6))
    for k in (-1, 0, 1):                                              # whiskers
        d.line((hx + f * s * .15, hy + s * .03, hx + f * s * .28, hy + s * (.0 + k * .03)), fill=(190, 180, 160), width=1)
    tw = max(0.0, math.sin(t * 1.7)) ** 8 * s * .02                   # ear twitch
    d.ellipse((hx - f * s * .06 - s * .05, hy - s * .19 - tw, hx - f * s * .06 + s * .05, hy - s * .11 - tw), fill=fur)


def face4(c, cx, cy, r, t, tears=0.0):
    """Older Bill: grey at the temples, tired, trembling."""
    d = c.d
    lw = max(1, int(r * .06))
    d.ellipse((cx - r * .95, cy - r * 1.15, cx + r * .95, cy + r * 1.15), fill=(120, 84, 64))
    d.pieslice((cx - r * 1.05, cy - r * 1.25, cx + r * 1.05, cy + r * 1.0), 180, 360, fill=(36, 30, 30))
    for sg in (-1, 1):
        d.polygon([(cx + sg * r * .95, cy - r * .5), (cx + sg * r * .62, cy - r * .7), (cx + sg * r * .8, cy + r * .1)], fill=(150, 146, 140))
    blink = (t % 3.4) < .14
    for sg in (-1, 1):
        ex, ey = cx + sg * r * .40, cy - r * .02
        if blink:
            d.line((ex - r * .2, ey, ex + r * .2, ey), fill=(24, 14, 12), width=lw)
        else:
            d.ellipse((ex - r * .2, ey - r * .12, ex + r * .2, ey + r * .12), fill=(214, 196, 178))
            d.ellipse((ex - r * .09, ey - r * .10, ex + r * .09, ey + r * .10), fill=(40, 24, 16))
            d.ellipse((ex + r * .01, ey - r * .09, ex + r * .06, ey - r * .04), fill=(255, 236, 200))
        d.line((cx + sg * r * .66, ey - r * .26, cx + sg * r * .16, ey - r * .40), fill=(30, 22, 20), width=lw + 1)
        d.arc((ex - r * .22, ey, ex + r * .22, ey + r * .3), 20, 160, fill=(90, 56, 44), width=lw)
        if tears > 0:
            x0 = ex + sg * r * .06
            n = int(r * .9 * tears)
            d.line((x0, ey + r * .14, x0 + sg * r * .02, ey + r * .14 + n), fill=(190, 220, 230), width=max(1, lw))
            drip = ey + r * .14 + n
            d.ellipse((x0 - r * .04, drip - r * .04, x0 + r * .04, drip + r * .06), fill=(230, 240, 245))
            c.L.add(x0, drip, r * .3, (190, 220, 235), .25 * tears)
    d.line((cx, cy - r * .1, cx - r * .05, cy + r * .4), fill=(96, 60, 46), width=lw)
    my = cy + r * .72 + math.sin(t * 14) * r * .012
    d.arc((cx - r * .25, my - r * .04, cx + r * .25, my + r * .26), 200, 340, fill=(70, 36, 32), width=lw + 1)


def collector4(c, x, y, h, t, lift=0.0, tremble=0.0, open_k=0.0, ledger_y=.58):
    d = c.d
    x += math.sin(t * 38) * tremble * h * .003
    coat, shade = (88, 94, 98), (54, 60, 64)
    sw = math.sin(t * .8) * h * .004
    hm = math.sin(t * 1.2) * h * .01
    sh = y - h * .80
    d.polygon([(x - h * .10 + sw, sh), (x + h * .10 + sw, sh), (x + h * .17 + hm, y), (x - h * .17 + hm, y)], fill=coat)
    d.polygon([(x + sw, sh), (x + h * .10 + sw, sh), (x + h * .17 + hm, y), (x + hm, y)], fill=shade)
    d.polygon([(x - h * .11, sh), (x + h * .11, sh), (x + h * .06, sh - h * .05), (x - h * .06, sh - h * .05)], fill=shade)
    hy = y - h * .90
    rx, ry = h * .062, h * .085
    if lift > 0:
        face4(c, x, hy, h * .07, t, tears=seg(lift, .5, 1.0))
        c.L.add(x, hy, min(h * .25, 90 * S), (255, 170, 90), .35 * lift)
    ly = hy - lift * h * .34
    fa = 1 - lift * .85
    fl = (.82 + .12 * math.sin(t * (17 + 14 * tremble)) + .06 * math.sin(t * 5.3)) * fa
    d.line((x, ly - ry, x, ly - ry - h * .03), fill=(30, 30, 30), width=2)
    col = (min(255, int(250 * fl + 5)), int(170 * fl), int(90 * fl))
    d.ellipse((x - rx, ly - ry, x + rx, ly + ry), fill=col)
    rib = (int(col[0] * .6), int(col[1] * .5), int(col[2] * .4))
    for kk in (.4, .75):
        d.ellipse((x - rx * kk, ly - ry, x + rx * kk, ly + ry), outline=rib, width=1)
    for yy in (-.45, 0.0, .45):
        d.line((x - rx * .85, ly + ry * yy, x + rx * .85, ly + ry * yy), fill=rib, width=1)
    c.L.add(x, ly, min(h * .26, 105 * S), (255, 150, 60), fl * .7)
    lx, ly2 = x, y - h * ledger_y + lift * h * .10
    lw, lh = h * .085, h * .11
    pg = mix_col((8, 8, 10), (125, 118, 100), open_k)
    d.rectangle((lx - lw, ly2 - lh / 2, lx, ly2 + lh / 2), fill=pg, outline=(4, 4, 6))
    d.rectangle((lx, ly2 - lh / 2, lx + lw, ly2 + lh / 2), fill=pg, outline=(4, 4, 6))
    aw = max(2, int(h * .04))
    d.line((x - h * .10, sh + h * .03, lx - lw, ly2), fill=coat, width=aw)
    d.line((x + h * .10, sh + h * .03, lx + lw, ly2), fill=coat, width=aw)
    if open_k > 0:
        c.L.add(lx + lw * .5, ly2, min(lw * 1.6, 60 * S), (255, 40, 30), .7 * open_k)


# swap the upgraded characters into the shared engine (also upgrades the end-card scene)
draw_person, draw_otter = person4, otter4
E.draw_person, E.draw_otter = person4, otter4


# =====================================================================
# WORLD EXTRAS: moonlight shimmer, drifting motes, camera drift
# =====================================================================
_orig_harbor_far = E.harbor_far


def harbor_far(c, **kw):
    _orig_harbor_far(c, **kw)
    d, t = c.d, c.t
    mx, hy = .22 * W, HZ * H
    for k in range(16):                                             # moon path on the water
        u = (k + 1) / 17
        y = hy + 8 * S + u * (.30 * H)
        ln = (20 + 70 * u) * S * (0.6 + .4 * math.sin(t * 2.0 + k * 1.7))
        xx = mx + math.sin(t * .9 + k * 2.3) * (6 + 22 * u) * S
        v = int(lerp(150, 70, u))
        d.line((xx - ln / 2, y, xx + ln / 2, y), fill=(v - 40, v + 20, v + 24), width=max(1, int(2 * S)))


MOTES = [(random.Random(i).random(), random.Random(i + 99).random(), random.Random(i + 7).random()) for i in range(28)]


def motes(c, k=1.0):
    d, t = c.d, c.t
    for i, (fx, fy, fs) in enumerate(MOTES):
        x = (fx * W + math.sin(t * (.3 + fs * .4) + i) * 30 * S + t * 6 * S * (fs - .3)) % W
        y = (fy * H - t * (4 + fs * 8) * S) % H
        tw = .5 + .5 * math.sin(t * (1.5 + fs * 2) + i * 2)
        r = (1.2 + fs * 2.0) * S
        col = mix_col((20, 50, 56), (230, 220, 170), tw * k)
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        if i % 5 == 0:
            c.L.add(x, y, r * 7, (255, 220, 150), .25 * tw * k)


def wrap(fn, motes_k=1.0):
    def inner(c):
        ex = fn(c)
        t = c.t
        cx, cy, z = ex["cam"]
        ex["cam"] = (cx + math.sin(t * .8) * 3 * S + math.sin(t * 2.1) * 1.2 * S,
                     cy + math.sin(t * .6 + 1) * 2.5 * S, max(1.0, z * (1 + math.sin(t * .45) * .004)))
        if motes_k > 0:
            motes(c, motes_k)
        return ex
    return inner


# =====================================================================
# SCENES
# =====================================================================
def k_harbor(p): return "harbor"
def k_s2(p): return "dark"
def k_s5(p): return "harbor" if p < .52 else "dark"


def bill4(c, x, y, h, **kw):
    kw.setdefault("seed", 0.0)
    person4(c, x, y, h, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54), rimside=kw.pop("rimside", 1), **kw)


def deck(c):
    d = c.d
    d.polygon([(0, .86 * H), (W, .86 * H), (W, H), (0, H)], fill=(18, 22, 22))
    for i in range(0, 9):
        x = i * W / 8
        d.rectangle((x - 5 * S, .70 * H, x + 5 * S, .86 * H), fill=(9, 15, 17))
    d.line((0, .72 * H, W, .72 * H), fill=(30, 52, 56), width=max(1, int(3 * S)))


def glass_lantern(c, cx, cy, rx, ry, fill_k=0.0):
    d = c.d
    d.line((cx, cy - ry * 1.5, cx, cy - ry), fill=(30, 46, 50), width=max(2, int(4 * S)))
    d.rectangle((cx - rx * .35, cy - ry * 1.12, cx + rx * .35, cy - ry * .94), fill=(60, 50, 34))
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(14, 30, 34), outline=(70, 100, 100), width=max(2, int(4 * S)))


def scribble(x0, y0, w, h, n=160):
    pts = []
    for i in range(n):
        u = i / (n - 1)
        pts.append((x0 + u * w, y0 + h * (.5 + .28 * math.sin(u * 19) + .18 * math.sin(u * 41 + 1.3) + .08 * math.sin(u * 83))))
    return pts


def draw_scribble(c, pts, q, col, width):
    k = max(2, int(len(pts) * q))
    c.d.line(pts[:k], fill=col, width=width)
    return pts[k - 1]


def scene1(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.5, ferry_w=0, moon=True)
    c.mid_mist()
    deck(c)
    collector4(c, .72 * W, 1.0 * H, .86 * H, t, open_k=.85, ledger_y=.50)
    bx, by, bh = .22 * W, 1.02 * H, .64 * H
    reach = seg(p, .35, .80)
    bill4(c, bx, by, bh, hand=(lerp(.17, .40, reach), lerp(-.50, -.70, reach)), mood="worried")
    hx = bx + bh * lerp(.17, .40, reach)
    hy = by + bh * lerp(-.50, -.70, reach)
    c.d.line((hx, hy, hx + 26 * S, hy - 22 * S), fill=(18, 18, 22), width=max(2, int(5 * S)))
    c.L.add(hx, hy, 26 * S, (255, 50, 36), .25 + .7 * reach)
    draw_otter(c, .46 * W, .99 * H, .20 * W, t, facing=1)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .50 * W, e), lerp(.60 * H, .62 * H, e), lerp(1.0, 1.45, e)))


def scene2(c):
    t, p = c.t, c.p
    d = c.d
    ph = (p < .56)
    pts = scribble(.16 * W, .42 * H, .68 * W, .14 * H)
    if ph:                                                         # the ledger page writes itself
        d.rectangle((.06 * W, .27 * H, .94 * W, .74 * H), fill=(6, 6, 8))
        d.polygon([(.10 * W, .30 * H), (.50 * W, .32 * H), (.50 * W, .71 * H), (.10 * W, .69 * H)], fill=(122, 114, 98))
        d.polygon([(.50 * W, .32 * H), (.90 * W, .30 * H), (.90 * W, .69 * H), (.50 * W, .71 * H)], fill=(132, 124, 106))
        d.line((.5 * W, .32 * H, .5 * W, .71 * H), fill=(30, 26, 22), width=int(4 * S))
        rng = random.Random(21)
        for r in range(13):
            y = (.35 + r * .024) * H
            x = .14 * W
            while x < .46 * W:
                ln = rng.uniform(.01, .05) * W
                d.line((x, y, min(x + ln, .46 * W), y), fill=(40, 34, 30), width=max(1, int(3 * S)))
                x += ln + rng.uniform(.01, .03) * W
        q = seg(p, .08, .50)
        pts2 = scribble(.54 * W, .45 * H, .34 * W, .12 * H)
        tip = draw_scribble(c, pts2, q, (176, 30, 28), max(2, int(5 * S)))
        d.line((tip[0], tip[1], tip[0] + 40 * S, tip[1] - 34 * S), fill=(16, 16, 20), width=max(2, int(6 * S)))
        c.L.add(tip[0], tip[1], 40 * S, (255, 50, 36), .9)
        c.L.add(.72 * W, .50 * H, .20 * W, (255, 40, 30), .45 * q)
        c.mid_mist(.3)
        return dict(cam=(.5 * W, .50 * H, lerp(1.0, 1.25, p / .56)), bright=1 - dip(p, .56, .03) * .9, mist=.4)
    u = (p - .56) / .44
    glass_lantern(c, .5 * W, .48 * H, .30 * W, .22 * H)
    q = seg(p, .62, .90)
    tip = draw_scribble(c, scribble(.28 * W, .42 * H, .44 * W, .10 * H), q, (170, 196, 196), max(2, int(4 * S)))
    c.L.add(tip[0], tip[1], 30 * S, (170, 200, 200), .5)
    c.L.add(.5 * W, .48 * H, .3 * W, (120, 170, 175), .18)
    c.mid_mist(.25)
    return dict(cam=(.5 * W, .48 * H, lerp(1.0, 1.15, u)), bright=1 - dip(p, .56, .03) * .9, mist=.4)


def scene3(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.7, ferry_w=0, moon=True)
    c.mid_mist()
    deck(c)
    trem = .4 + .6 * smooth(p)
    collector4(c, .62 * W, 1.0 * H, .90 * H, t, tremble=trem, open_k=.2)
    bill4(c, .18 * W, 1.02 * H, .58 * H, mood="worried", look=1.0, seed=1.3)
    draw_otter(c, .40 * W, .99 * H, .18 * W, t, facing=1, jitter=.5)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .58 * W, e), lerp(.62 * H, .42 * H, e), lerp(1.0, 1.5, e)))


def scene4(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.8, ferry_w=0, moon=True)
    c.mid_mist(.8)
    lift = seg(p, .22, .62)
    collector4(c, .5 * W, 1.02 * H, .92 * H, t, lift=lift, tremble=.5 * (1 - seg(p, .6, .8)), open_k=.1, ledger_y=.52)
    z = lerp(1.1, 2.3, seg(p, .15, .70))
    cy = lerp(.52 * H, .24 * H, seg(p, .15, .70))
    return dict(cam=(.5 * W, cy, z), mist=.8)


def scene5(c):
    t, p = c.t, c.p
    d = c.d
    if p < .52:
        harbor_far(c, calm=.6, ferry_w=0, moon=True)
        c.mid_mist()
        deck(c)
        u = seg(p, .15, .85)                                       # raincoat turns into the Collector's coat
        coat = mix_col((20, 40, 52), (88, 94, 98), u)
        draw_person(c, .5 * W, 1.02 * H, lerp(.62, .86, u) * H, coat=coat, hair=(150, 148, 142), rim=(165, 108, 54),
                    rimside=1, mood="worried", seed=2.0, hand=(.17, -.45))
        hh = lerp(.62, .86, u) * H
        hxx, hyy = .5 * W, 1.02 * H - .875 * hh
        if u > 0:
            rx, ry = hh * .062, hh * .085
            col = mix_col((20, 40, 52), (240, 170, 90), u)
            d.ellipse((hxx - rx * 1.2, hyy - ry * 1.25, hxx + rx * 1.2, hyy + ry * 1.25), fill=col)
            c.L.add(hxx, hyy, hh * .3, (255, 150, 60), .9 * u)
        rain(c)
        return dict(cam=(.5 * W, lerp(.62 * H, .45 * H, smooth(p / .52)), lerp(1.0, 1.35, smooth(p / .52))),
                    bright=1 - dip(p, .52, .03) * .9)
    u = (p - .52) / .48
    glass_lantern(c, .5 * W, .46 * H, .30 * W, .22 * H)
    pts = scribble(.28 * W, .42 * H, .44 * W, .10 * H)
    q = seg(p, .56, .80)
    draw_scribble(c, pts, q, (170, 196, 196), max(2, int(4 * S)))
    kx, ky = pts[max(1, int(len(pts) * q)) - 1]
    sleeve_a = (kx + 130 * S, ky + 120 * S)
    d.line((kx, ky, sleeve_a[0], sleeve_a[1]), fill=(88, 94, 98), width=int(56 * S))
    d.ellipse((kx - 24 * S, ky - 24 * S, kx + 24 * S, ky + 24 * S), fill=(120, 84, 64))
    draw_key(c, kx, ky, 30 * S, math.radians(-135), (150, 96, 58))
    c.L.add(kx, ky, 40 * S, (255, 210, 150), .4)
    c.L.add(.5 * W, .46 * H, .3 * W, (120, 170, 175), .16)
    c.mid_mist(.25)
    return dict(cam=(.5 * W, .46 * H, lerp(1.0, 1.18, u)), bright=1 - dip(p, .52, .03) * .9, mist=.4)


def scene6(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.7, ferry_w=0, moon=True)
    dawn = .10 + .28 * smooth(p)
    c.L.add(.5 * W, HZ * H, .6 * W, (150, 170, 180), dawn)
    gx = lerp(.25 * W, .75 * W, p)                                  # grandfather drifting
    draw_person(c, gx, HZ * H + .12 * H, .20 * H, coat=(66, 78, 82), hair=(200, 204, 204), skin=(120, 130, 128), rim=(120, 170, 175))
    c.L.add(gx, HZ * H + .02 * H, 40 * S, (120, 170, 175), .35)
    c.mid_mist(1.1)
    deck(c)
    collector4(c, .80 * W, 1.02 * H, .86 * H, t, lift=1.0, open_k=0.0, ledger_y=.50)
    bx, by, bh = .28 * W, 1.02 * H, .64 * H
    bill4(c, bx, by, bh, hand=(.18, -.50), mood="worried", look=1.0, seed=.7)
    px, py = bx + .18 * bh + math.sin(t * 25) * 2 * S, by - .50 * bh
    d.line((px, py, px + 22 * S, py - 20 * S), fill=(18, 18, 22), width=max(2, int(5 * S)))
    c.L.add(px, py, 24 * S, (255, 50, 36), .5)
    draw_otter(c, .52 * W, .99 * H, .20 * W, t, facing=-1, jitter=.7)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .46 * W, e), lerp(.62 * H, .66 * H, e), lerp(1.0, 1.3, e)))


E.SHOTS[:] = SHOTS4
_orig_scenes = dict(E.SCENES)
E.SCENES.clear()
E.SCENES.update({1: (wrap(scene1), k_harbor), 2: (wrap(scene2, .5), k_s2), 3: (wrap(scene3), k_harbor),
                 4: (wrap(scene4, .6), k_harbor), 5: (wrap(scene5, .6), k_s5), 6: (wrap(scene6), k_harbor),
                 7: (wrap(_orig_scenes[7][0]), _orig_scenes[7][1])})

# ---- overlays: S1 E4 label + vote-result card in front of the video ----
_orig_text_c = E.text_c


def _text_c(d, xy, txt, *a, **k):
    _orig_text_c(d, xy, txt.replace("S1 E1", "S1 E4"), *a, **k)


E.text_c = _text_c
_orig_overlay = E.overlay


def _overlay(img, shot, t, p, dur):
    img = _orig_overlay(img, shot, t, p, dur)
    if not shot.get("vote"):
        return img
    a = clamp(min((t - .2) / .4, (6.2 - t) / .5))
    if a <= 0:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, x1, y0, y1 = .07 * W, .93 * W, .235 * H, .475 * H
    d.rounded_rectangle((x0, y0, x1, y1), radius=24 * S, fill=(6, 26, 32, int(230 * a)),
                        outline=(255, 176, 70, int(240 * a)), width=max(2, int(3 * S)))
    _orig_text_c(d, (W / 2, y0 + .035 * H), VOTE_TITLE, 28 * S, (255, 236, 200, int(255 * a)),
                 (0, 0, 0, int(200 * a)), max(1, int(2 * S)))
    grow = seg(t, .5, 1.9)
    for i, (lab, name, pct, col) in enumerate(VOTE_ROWS):
        yy = y0 + (.095 + .075 * i) * H
        _orig_text_c(d, (x0 + .05 * W, yy), lab, 30 * S, col + (int(255 * a),), (0, 0, 0, 0), 0)
        tx0, tx1, bh = x0 + .10 * W, x1 - .05 * W, .028 * H
        d.rounded_rectangle((tx0, yy - bh, tx1, yy + bh), radius=bh, fill=(255, 255, 255, int(40 * a)))
        fw = (tx1 - tx0) * pct / 100 * grow
        if fw > 2 * bh:
            d.rounded_rectangle((tx0, yy - bh, tx0 + fw, yy + bh), radius=bh, fill=col + (int(235 * a),))
        win = pct >= 50
        _orig_text_c(d, (tx0 + 62 * S, yy), f"{int(pct * grow)}%", 26 * S,
                     (10, 24, 28, int(255 * a)) if win else (240, 240, 235, int(255 * a)), (0, 0, 0, 0), 0)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


E.overlay = _overlay


# =====================================================================
# SOUND (about half as loud as Episodes 1-3)
# =====================================================================
def build_music4(total, starts, durs):
    rng = np.random.default_rng(17)
    N = int((total + 1.5) * SR)
    t = np.arange(N) / SR
    buf = np.zeros(N, np.float32)
    for i, f in enumerate((55.0, 82.41, 110.0, 164.81)):
        buf += (np.sin(2 * np.pi * f * t + i) * (.6 + .4 * np.sin(2 * np.pi * (.05 + .013 * i) * t + i)) * .03).astype(np.float32)
    nl = N // 22 + 2
    sea = np.interp(np.arange(N) / 22, np.arange(nl), rng.normal(size=nl))
    buf += (sea * .045 * (.6 + .4 * np.sin(2 * np.pi * .09 * t))).astype(np.float32)
    st, du = dict(zip(range(1, 8), starts)), dict(zip(range(1, 8), durs))
    E.place(buf, st[1] + .1, E.bell(330.0), .20)
    E.place(buf, st[1] + du[1] * .62, E.thump(), .18)
    for k in range(7):                                             # ink scratching
        E.place(buf, st[2] + du[2] * .12 + k * .42, E.creak(rng, .35), .14)
    E.place(buf, st[2] + du[2] * .58, E.chime(988, 2.0), .12)
    n3 = int(du[3] * SR)
    E.place(buf, st[3], (np.sin(2 * np.pi * 44 * np.arange(n3) / SR) * np.sin(np.pi * np.arange(n3) / n3)).astype(np.float32), .10)
    E.place(buf, st[3] + du[3] * .45, E.bell(196.0), .20)
    E.place(buf, st[4] + du[4] * .45, E.sweep(2.2, 300, 1100), .08)
    E.place(buf, st[4] + du[4] * .68, E.bell(247.0, 6.0), .22)
    for k, f in enumerate((880, 784, 659, 587, 523, 440, 392, 330)):
        E.place(buf, st[5] + du[5] * .08 + k * .6, E.chime(f, 1.6), .07)
    E.place(buf, st[5] + du[5] * .60, E.creak(rng, .6), .16)
    for k in range(int(du[6] / .8)):
        gain = .18 + .12 * (k / max(1, du[6] / .8))
        E.place(buf, st[6] + k * .8, E.thump(), gain)
        E.place(buf, st[6] + k * .8 + .2, E.thump(), gain * .6)
    n6 = int(du[6] * SR)
    E.place(buf, st[6], (np.sin(2 * np.pi * 52 * np.arange(n6) / SR) * np.sin(np.pi * np.arange(n6) / n6)).astype(np.float32), .08)
    E.place(buf, st[7], E.chime(523, 3.0), .09)
    return buf * MUSIC_LEVEL


E.build_music = build_music4

if __name__ == "__main__":
    E.main()
    out = E.OUT
    if (out / "HollowTide_S1E1.mp4").exists():
        (out / "HollowTide_S1E1.mp4").rename(out / "HollowTide_S1E4.mp4")
    if (out / "cover.png").exists():
        (out / "cover.png").rename(out / "cover_ep4.png")
    if (out / "HollowTide_S1E4.mp4").exists():
        print("Episode 4 ready: output/HollowTide_S1E4.mp4")
