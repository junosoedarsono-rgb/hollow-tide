#!/usr/bin/env python3
"""
HOLLOW TIDE - Season 1, Episode 2 - "The Fare" (vote result: A won with 67%).

This file reuses the drawing engine in render_episode.py (keep both files in
the repo). It opens with the vote result, continues the story, and ends with a
new A/B choice. Output: output/HollowTide_S1E2.mp4
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

import render_episode as E
from render_episode import (W, H, S, HZ, AMBER, SR, Ctx, lerp, clamp, smooth, seg, dip, mix_col,
                            harbor_far, draw_pier, draw_person, draw_otter, draw_collector,
                            draw_ferry, lantern_grid, rain, text_c, F)

# =====================================================================
# STORY
# =====================================================================
HERO, PET = E.HERO, E.PET
VOTE_PCT_A = 67

SHOTS2 = [
    dict(id=1, min=11, vote=True,
         text=f"Sixty-seven percent of you said pay. So I did. I stepped forward and told the Toll "
              f"Collector I would give it a memory. My hands were shaking, but my voice wasn't.",
         keys=[]),
    dict(id=2, min=16,
         text="I chose the day my grandfather taught me to tie a ferry knot. Over, under, and around the "
              "post. I whispered it, and the memory left me like breath on cold glass. A new lantern lit "
              "on the wall. Inside it, a little boy was laughing. I knew he was me. I just couldn't "
              "remember why.",
         keys=[("FARE PAID: ONE MEMORY", .45, .95)]),
    dict(id=3, min=18,
         text="The Toll Collector bowed its paper head. One fare, it said. Paid. Then it showed me the "
              "rest of the page. Eleven years of empty lines. Eleven years of fares nobody paid. My "
              "grandfather's debt, written in black ink, with my name at the bottom.",
         keys=[("10 FARES REMAIN", .66, 1.0)]),
    dict(id=4, min=14,
         text="Ten fares remain, the Collector said, before sunrise. Its voice sounded like paper in the "
              "wind. Then the Marigold's engine woke by itself. The ropes slipped free. We were leaving "
              "the pier, and nobody was touching the wheel.",
         keys=[("BEFORE SUNRISE", .50, .95)]),
    dict(id=5, min=18,
         text=f"{PET} raced along the wall of lanterns, tail glowing, and stopped at one near the stern. "
              f"It was dark, but someone had scratched two words into the glass, in handwriting I knew. "
              f"Don't pay. Too late for that. Then the lantern beside it flickered, and showed me a face. "
              f"My face, older, tired, and afraid.",
         keys=[("DON'T PAY", .46, .72)]),
    dict(id=6, min=10,
         text=f"Behind us, the Collector's light followed across the water. Ahead, the old lantern "
              f"waited. {PET} looked up at me. And I had only seconds to decide.",
         keys=[]),
    dict(id=7, min=9, choice=True,
         text=f"What should {HERO} do? Comment A or B. If you like stories like this, follow for the next "
              f"episode, and share this with a friend.",
         keys=[]),
]
E.CHOICE_A = "Open the lantern"
E.CHOICE_B = "Confront the Collector"


# =====================================================================
# SCENES
# =====================================================================
def k_harbor(p): return "harbor"
def k_s2(p): return "interior" if p < .66 else "dark"
def k_s3(p): return "harbor" if p < .32 else "dark"
def k_s5(p): return "interior" if p < .55 else "dark"


def bez(pts, u):
    return tuple((1 - u) ** 3 * pts[0][i] + 3 * (1 - u) ** 2 * u * pts[1][i] +
                 3 * (1 - u) * u ** 2 * pts[2][i] + u ** 3 * pts[3][i] for i in (0, 1))


def bill(c, x, y, h, **kw):
    draw_person(c, x, y, h, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54),
                rimside=kw.pop("rimside", 1), **kw)


def glass_lantern(c, cx, cy, rx, ry, fill_k, flicker=1.0):
    """Big close-up lantern: glass body, cap and cord."""
    d = c.d
    d.line((cx, cy - ry * 1.5, cx, cy - ry), fill=(30, 46, 50), width=max(2, int(4 * S)))
    d.rectangle((cx - rx * .35, cy - ry * 1.12, cx + rx * .35, cy - ry * .94), fill=(60, 50, 34))
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(14, 30, 34), outline=(70, 100, 100), width=max(2, int(4 * S)))
    if fill_k > 0:
        for i in range(10):
            u = i / 9
            col = mix_col((255, 214, 130), (210, 110, 40), u)
            col = mix_col((14, 30, 34), col, fill_k)
            d.ellipse((cx - rx * (1 - u * .9) * .96, cy - ry * (1 - u * .9) * .96,
                       cx + rx * (1 - u * .9) * .96, cy + ry * (1 - u * .9) * .96), fill=col)
        c.L.add(cx, cy, rx * 1.1, (255, 190, 100), .9 * fill_k * flicker)


def scene1(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.1, ferry_x=.82, ferry_w=.40, lit=1.2)
    c.mid_mist()
    vx, vy = .62 * W, HZ * H + 6 * S
    draw_pier(c, vx, vy)
    draw_collector(c, .64 * W, .70 * H, .34 * H, t, open_k=.5)
    bx, by, bh = .28 * W, 1.0 * H, .56 * H
    bill(c, bx, by, bh, hand=(.20, -.52))
    draw_otter(c, .50 * W, .985 * H, .20 * W, t, facing=1)
    hx0, hy0 = bx + .20 * bh, by - .52 * bh                       # memory orb leaves his hand
    u = seg(p, .45, .85)
    hx, hy = lerp(hx0, .60 * W, u), lerp(hy0, .70 * H - .46 * .34 * H, u) - math.sin(math.pi * u) * .04 * H
    r = (9 + 4 * math.sin(t * 6)) * S
    c.d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=(255, 230, 160))
    c.L.add(hx, hy, 46 * S, (255, 214, 130), 1.0)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .46 * W, e), lerp(.62 * H, .56 * H, e), lerp(1.0, 1.4, e)))


def scene2(c):
    t, p = c.t, c.p
    d = c.d
    if p < .66:
        tq = seg(p, .50, .64)
        pos = lantern_grid(c, .04 * W, .07 * H, .96 * W, .56 * H, 6, 8, 1.3, seed=8,
                           dark={(1, 1), (4, 3), (6, 0), (3, 5)}, special=((2, 4), tq), gk=.7)
        for i in range(1, 9):
            y = lerp(.66 * H, H, (i / 9) ** 1.6)
            d.line((0, y, W, y), fill=(8, 12, 14), width=max(1, int(2 * S)))
        c.mid_mist(.35)
        bx, by, bh = .28 * W, .92 * H, .54 * H
        bill(c, bx, by, bh, hand=(.17, -.40))
        draw_otter(c, .50 * W, .945 * H, .20 * W, t, facing=1)
        mouth = (bx + .01 * bh, by - .845 * bh)
        tgt = pos[(2, 4)]
        ctrl = (mouth, (mouth[0] + .10 * W, mouth[1] - .12 * H), (tgt[0] - .20 * W, tgt[1] + .16 * H), tgt)
        q = seg(p, .14, .52)
        if 0 < q < 1:
            for j in range(36):
                x, y = bez(ctrl, q * j / 35)
                r = (2 + 6 * (j / 35)) * S
                d.ellipse((x - r, y - r, x + r, y + r), fill=mix_col((120, 90, 40), (255, 226, 150), j / 35))
                if j % 4 == 0:
                    c.L.add(x, y, r * 4, (255, 210, 120), .7 * (j / 35))
            hx, hy = bez(ctrl, q)
            c.L.add(hx, hy, 26 * S, (255, 230, 160), .9)
        return dict(cam=(lerp(.5 * W, .60 * W, smooth(p / .66)), lerp(.60 * H, .38 * H, smooth(p / .66)),
                         lerp(1.0, 1.35, smooth(p / .66))), bright=1 - dip(p, .66, .03) * .9)
    u = (p - .66) / .34
    cx, cy, rx, ry = .5 * W, .46 * H, .30 * W, .21 * H
    glass_lantern(c, cx, cy, rx, ry, 1.0, .9 + .1 * math.sin(t * 9))
    d = c.d
    bob = abs(math.sin(t * 5)) * 10 * S                           # laughing boy silhouette
    fx, fy = cx, cy + ry * .55 - bob
    col = (70, 34, 12)
    d.ellipse((fx - 30 * S, fy - 150 * S, fx + 30 * S, fy - 90 * S), fill=col)
    d.polygon([(fx - 36 * S, fy - 88 * S), (fx + 36 * S, fy - 88 * S), (fx + 28 * S, fy - 10 * S), (fx - 28 * S, fy - 10 * S)], fill=col)
    d.line((fx - 34 * S, fy - 80 * S, fx - 78 * S, fy - 140 * S - bob), fill=col, width=int(16 * S))
    d.line((fx + 34 * S, fy - 80 * S, fx + 78 * S, fy - 140 * S - bob), fill=col, width=int(16 * S))
    d.rectangle((fx - 24 * S, fy - 10 * S, fx - 6 * S, fy + 52 * S), fill=col)
    d.rectangle((fx + 6 * S, fy - 10 * S, fx + 24 * S, fy + 52 * S), fill=col)
    c.mid_mist(.25)
    return dict(cam=(.5 * W, .47 * H, lerp(1.0, 1.15, u)), bright=1 - dip(p, .66, .03) * .9, mist=.4)


def scene3(c):
    t, p = c.t, c.p
    d = c.d
    if p < .32:
        harbor_far(c, calm=.9, ferry_w=0, moon=True)
        c.mid_mist()
        draw_collector(c, .5 * W, .96 * H, .84 * H, t, open_k=.0)
        return dict(cam=(.5 * W, .45 * H, lerp(1.0, 1.15, p / .32)), bright=1 - dip(p, .32, .03) * .9)
    u = (p - .32) / .68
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
    paid = seg(p, .42, .52)
    for r in range(11):                                           # 11 fares: 1 paid, 10 open
        cx, cy, rr = .70 * W, (.345 + r * .032) * H, .017 * W
        if r == 0:
            col = mix_col((132, 124, 106), (255, 190, 90), paid)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col, outline=(30, 24, 20), width=max(1, int(3 * S)))
            c.L.add(cx, cy, 34 * S, AMBER, .9 * paid)
        else:
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(30, 24, 20), width=max(1, int(3 * S)))
    red = seg(p, .78, .92)
    if red > 0:
        pts = [(.58 * W, .72 * H), (.66 * W, .735 * H), (.74 * W, .715 * H), (.82 * W, .73 * H)]
        d.line(pts[:2 + int(red * 2)], fill=(170, 30, 28), width=max(2, int(5 * S)))
        c.L.add(.70 * W, .725 * H, .22 * W, (255, 40, 30), .8 * red)
    c.mid_mist(.3)
    return dict(cam=(.5 * W, lerp(.46 * H, .55 * H, u), lerp(1.0, 1.25, u)), bright=1 - dip(p, .32, .03) * .9, mist=.4)


def scene4(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.4, ferry_w=0, moon=True)
    d = c.d
    vx, vy = .10 * W, HZ * H + 8 * S
    e = smooth(p)
    w = lerp(1.15, .80, e) * W
    cx = lerp(.55 * W, .70 * W, e)
    by = lerp(.80 * H, .72 * H, e)
    draw_ferry(c, cx, by, w, 1.2)
    ha, hr = cx + w * .38, w * .05                                  # ship's wheel turning by itself
    hy = by - w * .34 * .45
    d.ellipse((ha - hr, hy - hr, ha + hr, hy + hr), outline=(200, 150, 70), width=max(1, int(3 * S)))
    for k in range(8):
        a = t * 1.2 + k * math.pi / 4
        d.line((ha, hy, ha + math.cos(a) * hr * 1.3, hy + math.sin(a) * hr * 1.3), fill=(200, 150, 70), width=max(1, int(2 * S)))
    for k in range(6):                                              # wake lines
        yy = by + (6 + k * 9) * S
        d.line((cx - w * .55 - k * 14 * S, yy, cx - w * .3, yy), fill=(60, 120, 130), width=max(1, int(2 * S)))
    c.mid_mist()
    draw_pier(c, vx, vy)
    draw_collector(c, vx + .01 * W, vy + .03 * H, .20 * H, t)
    if p < .36:                                                     # ropes slip free
        sag = (p / .36) * 70 * S
        d.line([(cx - w * .45, by - w * .34 * .2), ((cx - w * .45 + .20 * W) / 2, by + sag), (.20 * W, vy + .10 * H)],
               fill=(120, 96, 64), width=max(1, int(3 * S)))
    rain(c)
    return dict(cam=(lerp(.45 * W, .58 * W, e), .58 * H, lerp(1.0, 1.15, e)))


def scene5(c):
    t, p = c.t, c.p
    d = c.d
    if p < .55:
        lantern_grid(c, .04 * W, .07 * H, .96 * W, .56 * H, 6, 8, 1.3, seed=15, dark={(3, 4)}, gk=.7)
        for i in range(1, 9):
            y = lerp(.66 * H, H, (i / 9) ** 1.6)
            d.line((0, y, W, y), fill=(8, 12, 14), width=max(1, int(2 * S)))
        c.mid_mist(.35)
        run = seg(p, .02, .42)
        lx = lerp(-.05 * W, .74 * W, run)
        lg = lerp(.20 * W, .36 * W, seg(p, .1, .5))
        bill(c, lg, .95 * H, .56 * H)
        draw_otter(c, lx, .93 * H, .22 * W, t * (1 + 1.5 * (1 - run)), facing=1, flare=.4 * (1 - run))
        tx, ty = .04 * W + (4.5 / 6) * .92 * W, .07 * H + (3.5 / 8) * .49 * H    # scratches on the dark lantern
        for k in range(5):
            d.line((tx - 12 * S + k * 4 * S, ty - 12 * S, tx + 12 * S - k * 3 * S, ty + 12 * S - k * 2 * S), fill=(150, 176, 176), width=1)
        return dict(cam=(lerp(.40 * W, .66 * W, run), lerp(.62 * H, .45 * H, seg(p, .3, .55)), 1.3),
                    bright=1 - dip(p, .55, .03) * .9)
    u = (p - .55) / .45
    lx, ly, rx, ry = .28 * W, .50 * H, .19 * W, .14 * H
    glass_lantern(c, lx, ly, rx, ry, 0.0)
    for k in range(9):                                              # scratched marks (abstract)
        d.line((lx - rx * .6 + k * rx * .15, ly - ry * .5 + (k % 3) * ry * .3, lx - rx * .35 + k * rx * .15, ly + ry * .2 + (k % 2) * ry * .3),
               fill=(160, 184, 184), width=max(1, int(2 * S)))
    fl = .55 + .45 * abs(math.sin(t * 11)) * (1 if (int(t * 6) % 3) else .3)
    rx2, ry2, cx2, cy2 = .20 * W, .16 * H, .72 * W, .50 * H
    glass_lantern(c, cx2, cy2, rx2, ry2, .85, fl)
    skin = (110, 66, 40)
    d.ellipse((cx2 - rx2 * .55, cy2 + ry2 * .25, cx2 + rx2 * .55, cy2 + ry2 * 1.1), fill=(60, 34, 20))
    d.ellipse((cx2 - rx2 * .32, cy2 - ry2 * .62, cx2 + rx2 * .32, cy2 + ry2 * .28), fill=skin)
    d.pieslice((cx2 - rx2 * .34, cy2 - ry2 * .66, cx2 + rx2 * .34, cy2 + ry2 * .1), 180, 360, fill=(40, 26, 18))
    for ex in (-.12, .12):
        d.ellipse((cx2 + rx2 * ex - 7 * S, cy2 - ry2 * .2 - 4 * S, cx2 + rx2 * ex + 7 * S, cy2 - ry2 * .2 + 4 * S), fill=(30, 20, 14))
    d.line((cx2 - rx2 * .14, cy2 + ry2 * .12, cx2 + rx2 * .14, cy2 + ry2 * .10), fill=(40, 24, 16), width=max(1, int(3 * S)))
    c.mid_mist(.2)
    return dict(cam=(lerp(.5 * W, .62 * W, u), .5 * H, lerp(1.0, 1.25, u)), bright=1 - dip(p, .55, .03) * .9, mist=.4)


def scene6(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.6, ferry_w=0, moon=True)
    gx, gy = .20 * W, HZ * H - 4 * S
    c.L.add(gx, gy, lerp(40, 90, p) * S, (255, 150, 60), .9 + .1 * math.sin(t * 9), reflect=True)
    d.ellipse((gx - 5 * S, gy - 7 * S, gx + 5 * S, gy + 7 * S), fill=(255, 190, 110))
    c.mid_mist()
    d.polygon([(0, .86 * H), (W, .86 * H), (W, H), (0, H)], fill=(18, 22, 22))
    for i in range(0, 9):
        x = i * W / 8
        d.rectangle((x - 5 * S, .70 * H, x + 5 * S, .86 * H), fill=(9, 15, 17))
    d.line((0, .72 * H, W, .72 * H), fill=(30, 52, 56), width=max(1, int(3 * S)))
    bill(c, .40 * W, 1.0 * H, .58 * H, hand=(.15, -.50))
    draw_otter(c, .70 * W, .99 * H, .22 * W, t, facing=-1, flare=.3)
    lx, ly = .84 * W, .52 * H                                      # the dark lantern waiting
    d.line((lx, .30 * H, lx, ly - 28 * S), fill=(30, 46, 50), width=max(1, int(2 * S)))
    d.rounded_rectangle((lx - 22 * S, ly - 28 * S, lx + 22 * S, ly + 28 * S), radius=10 * S, fill=(14, 28, 32), outline=(70, 100, 100))
    c.L.add(lx, ly, 40 * S, AMBER, .35 + .25 * math.sin(t * 3))
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .52 * W, e), lerp(.62 * H, .66 * H, e), lerp(1.0, 1.3, e)), bright=1 - seg(p, .94, 1.0) * .0)


E.SHOTS[:] = SHOTS2
_orig_scenes = dict(E.SCENES)
E.SCENES.clear()
E.SCENES.update({1: (scene1, k_harbor), 2: (scene2, k_s2), 3: (scene3, k_s3), 4: (scene4, k_harbor),
                 5: (scene5, k_s5), 6: (scene6, k_harbor), 7: _orig_scenes[7]})


# =====================================================================
# OVERLAYS: brand label S1 E2 + the vote-result card in front of the video
# =====================================================================
_orig_text_c = E.text_c


def _text_c(d, xy, txt, *a, **k):
    _orig_text_c(d, xy, txt.replace("S1 E1", "S1 E2"), *a, **k)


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
    _orig_text_c(d, (W / 2, y0 + .035 * H), "EPISODE 1 VOTE RESULT", 28 * S, (255, 236, 200, int(255 * a)),
                 (0, 0, 0, int(200 * a)), max(1, int(2 * S)))
    grow = seg(t, .5, 1.9)
    rows = (("A", "Pay with a memory", VOTE_PCT_A, (255, 176, 70)), ("B", "Cast off and run", 100 - VOTE_PCT_A, (110, 140, 146)))
    for i, (lab, name, pct, col) in enumerate(rows):
        yy = y0 + (.095 + .075 * i) * H
        _orig_text_c(d, (x0 + .05 * W, yy), lab, 30 * S, col + (int(255 * a),), (0, 0, 0, 0), 0)
        tx0, tx1, bh = x0 + .10 * W, x1 - .05 * W, .028 * H
        d.rounded_rectangle((tx0, yy - bh, tx1, yy + bh), radius=bh, fill=(255, 255, 255, int(40 * a)))
        fw = (tx1 - tx0) * pct / 100 * grow
        if fw > 2 * bh:
            d.rounded_rectangle((tx0, yy - bh, tx0 + fw, yy + bh), radius=bh, fill=col + (int(235 * a),))
        _orig_text_c(d, (tx0 + 22 * S + 40 * S, yy), f"{int(pct * grow)}%", 26 * S, (10, 24, 28, int(255 * a)) if i == 0 else (240, 240, 235, int(255 * a)),
                     (0, 0, 0, 0), 0)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


E.overlay = _overlay


# =====================================================================
# SOUND
# =====================================================================
def build_music2(total, starts, durs):
    rng = np.random.default_rng(11)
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
    E.place(buf, st[1] + .1, E.bell(330.0), .20)
    E.place(buf, st[2] + du[2] * .14, E.sweep(du[2] * .38, 500, 1900), .08)
    E.place(buf, st[2] + du[2] * .66, E.chime(988, 2.5), .14)
    E.place(buf, st[3] + du[3] * .34, E.creak(rng, .5), .20)
    E.place(buf, st[3] + du[3] * .44, E.thump(), .25)
    E.place(buf, st[3] + du[3] * .80, E.bell(196.0), .20)
    n4 = int(du[4] * SR)
    sw = np.sin(2 * np.pi * 41 * np.arange(n4) / SR) * np.sin(np.pi * np.arange(n4) / n4)
    E.place(buf, st[4], sw.astype(np.float32), .10)
    E.place(buf, st[4] + du[4] * .3, E.creak(rng, .8), .20)
    for k in range(10):
        E.place(buf, st[5] + du[5] * .08 + k * .35, E.chime(rng.choice(pent), 1.0), .05)
    E.place(buf, st[5] + du[5] * .58, E.sweep(1.6, 1500, 400), .10)
    for k in range(int(du[6] / .9)):
        E.place(buf, st[6] + k * .9, E.thump(), .26)
        E.place(buf, st[6] + k * .9 + .22, E.thump(), .16)
    E.place(buf, st[7], E.chime(523, 3.0), .09)
    return buf


E.build_music = build_music2

if __name__ == "__main__":
    E.main()
    out = E.OUT
    if (out / "HollowTide_S1E1.mp4").exists():
        (out / "HollowTide_S1E1.mp4").rename(out / "HollowTide_S1E2.mp4")
    if (out / "cover.png").exists():
        (out / "cover.png").rename(out / "cover_ep2.png")
    if (out / "HollowTide_S1E2.mp4").exists():
        print("Episode 2 ready: output/HollowTide_S1E2.mp4")
