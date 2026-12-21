#!/usr/bin/env python3
"""
HOLLOW TIDE - Season 1, Episode 5 - "What the Sea Keeps"
(Episode 4 vote result: A "Throw the pen away" won with 80%.)

Needs render_episode.py AND render_episode4.py in the repo (it reuses their engine and
the upgraded characters). Output: output/HollowTide_S1E5.mp4
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import render_episode as E
import render_episode4 as P
from render_episode import W, H, S, HZ, AMBER, SR, lerp, clamp, smooth, seg, dip, mix_col, lantern_grid, rain, draw_ferry
from render_episode4 import person4, otter4, face4, collector4, bill4, deck, wrap, k_harbor, harbor_far

HERO, PET = E.HERO, E.PET

P.VOTE_TITLE = "EPISODE 4 VOTE RESULT"
P.VOTE_ROWS = (("A", "Throw the pen away", 80, (255, 176, 70)),
               ("B", "Sign it anyway", 20, (110, 140, 146)))

SHOTS5 = [
    dict(id=1, min=11, vote=True,
         text="Eighty percent of you said throw the pen away. So I did. It spun across the grey water and "
              "sank without a sound. Then the red ink bloomed beneath the surface, like a flower opening "
              "in the dark.",
         keys=[]),
    dict(id=2, min=13,
         text="The Collector stared at its hands. The ledger was fading, line by line, until the page was "
              "empty. Eleven times, it whispered. Nobody ever threw it. And for the first time, the older "
              "me smiled.",
         keys=[("NOBODY EVER THREW IT", .40, .95)]),
    dict(id=3, min=15,
         text="Then his coat began to fall apart like ash. Light slipped out of the paper lantern, drifting "
              "toward me, and every piece of it was a memory. My first day at school. A rainy bus ride. My "
              "grandfather's laugh. He was giving them all back.",
         keys=[("HE GAVE THEM BACK", .60, 1.0)]),
    dict(id=4, min=10,
         text="I should have felt relief. But the sea went completely silent. A debt does not disappear "
              "when you tear the page. It only changes hands.",
         keys=[("DEBT CHANGES HANDS", .50, 1.0)]),
    dict(id=5, min=17,
         text=f"Under us, the black water began to rise. One by one, the lanterns on the Marigold went out. "
              f"{PET} pressed his glowing tail against my leg, the last light on the whole ship. And far "
              f"ahead, my grandfather turned and walked toward us, across the water.",
         keys=[("HE WALKS TOWARD YOU", .72, 1.0)]),
    dict(id=6, min=12,
         text="The sky behind him was turning gold. Sunrise was close. The tide wanted its fare, and I "
              "finally knew who it was waiting for. I had seconds to decide how to meet it.",
         keys=[("SUNRISE", .60, .98)]),
    dict(id=7, min=9, choice=True,
         text=f"What should {HERO} do? Comment A or B. If you like stories like this, follow for the next "
              f"episode, and share this with a friend.",
         keys=[]),
]
E.CHOICE_A = "Dive into the tide"
E.CHOICE_B = "Raise the lantern"
_end_scene = dict(E.SCENES)[7]            # end-card scene (already upgraded by Episode 4)


# =====================================================================
# HELPERS
# =====================================================================
def dawn(c, k):
    for rr, kk, col in ((1.0, .14, (255, 170, 100)), (.75, .16, (255, 184, 104)), (.52, .16, (255, 200, 130)),
                        (.32, .16, (255, 222, 160))):
        c.L.add(.5 * W, HZ * H - 10 * S, rr * W, col, k * kk * 3.0)


def fade_draw(c, a, fn):
    """Draw something with fn() and make it semi-transparent (a = 1 solid, 0 gone)."""
    before = c.img.copy()
    n = len(c.L.items)
    fn()
    if a < 1:
        a = max(0.0, a)
        c.img = Image.blend(before, c.img, a)
        c.d = ImageDraw.Draw(c.img)
        c.L.items[n:] = [(x, y, r, col, k * a, ry) for x, y, r, col, k, ry in c.L.items[n:]]


def ink_bloom(c, x, y, age):
    if age <= 0:
        return
    d = c.d
    a = smooth(age / 3.0)
    for k in range(7):
        ang = k * math.pi * 2 / 7 + age * .35
        r = (12 + 60 * a) * S
        px, py = x + math.cos(ang) * r, y + math.sin(ang) * r * .28
        pr = (8 + 26 * a) * S
        d.ellipse((px - pr, py - pr * .35, px + pr, py + pr * .35), fill=mix_col((10, 44, 52), (150, 24, 24), .9 - .4 * a))
    c.L.add(x, y, 70 * S * (.4 + a), (255, 40, 30), .5 * (1 - a * .5))


def old_man(c, x, y, h, t):
    person4(c, x, y, h, coat=(66, 78, 82), hair=(200, 204, 204), skin=(120, 130, 128), rim=(150, 190, 190),
            rimside=1, seed=4.0)
    d = c.d
    lx, ly = x, y - h * .55
    d.rounded_rectangle((lx - h * .03, ly - h * .045, lx + h * .03, ly + h * .045), radius=h * .015,
                        fill=(8, 16, 18), outline=(100, 130, 130))
    c.L.add(x, y - h * .6, h * .22, (140, 190, 190), .22)


# =====================================================================
# SCENES
# =====================================================================
def k_s2(p): return "dark" if p < .5 else "harbor"
def k_s5(p): return "interior" if p < .58 else "harbor"


def scene1(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.55, ferry_w=0, moon=True)
    dawn(c, .16)
    c.mid_mist()
    deck(c)
    collector4(c, .82 * W, 1.0 * H, .86 * H, t, open_k=.3, ledger_y=.5)
    bx, by, bh = .24 * W, 1.02 * H, .64 * H
    th = seg(p, .28, .42) * (1 - seg(p, .46, .62))
    hand = (.17 + .13 * th, -.50 - .45 * th)
    bill4(c, bx, by, bh, hand=hand, mood="worried")
    hx, hy = bx + bh * hand[0], by + bh * hand[1]
    sx, sy = .62 * W, .665 * H
    q = seg(p, .34, .62)
    if p < .34:
        d.line((hx, hy, hx + 22 * S, hy - 20 * S), fill=(18, 18, 22), width=max(2, int(5 * S)))
        c.L.add(hx, hy, 22 * S, (255, 50, 36), .35)
    elif q < 1:
        x0, y0 = bx + bh * .30, by - bh * .95
        x = lerp(x0, sx, q)
        y = lerp(y0, sy, q) - math.sin(math.pi * q) * .20 * H
        a = t * 18
        d.line((x, y, x + math.cos(a) * 24 * S, y + math.sin(a) * 24 * S), fill=(18, 18, 22), width=max(2, int(5 * S)))
        c.L.add(x, y, 28 * S, (255, 50, 36), .8)
    ink_bloom(c, sx, sy, (p - .62) * c.dur)
    draw_otter = otter4
    draw_otter(c, .48 * W, .99 * H, .20 * W, t, facing=1)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .60 * W, seg(p, .25, .7)), .62 * H, lerp(1.0, 1.35, e)))


def scene2(c):
    t, p = c.t, c.p
    d = c.d
    if p < .5:                                                       # ledger empties line by line
        f = smooth(p / .5)
        d.rectangle((.06 * W, .27 * H, .94 * W, .74 * H), fill=(6, 6, 8))
        d.polygon([(.10 * W, .30 * H), (.50 * W, .32 * H), (.50 * W, .71 * H), (.10 * W, .69 * H)], fill=(122, 114, 98))
        d.polygon([(.50 * W, .32 * H), (.90 * W, .30 * H), (.90 * W, .69 * H), (.50 * W, .71 * H)], fill=(132, 124, 106))
        d.line((.5 * W, .32 * H, .5 * W, .71 * H), fill=(30, 26, 22), width=int(4 * S))
        rng = random.Random(21)
        dead = int(f * 13)
        for r in range(13):
            y = (.35 + r * .024) * H
            x = .14 * W
            while x < .46 * W:
                ln = rng.uniform(.01, .05) * W
                if r >= dead:
                    d.line((x, y, min(x + ln, .46 * W), y), fill=(40, 34, 30), width=max(1, int(3 * S)))
                x += ln + rng.uniform(.01, .03) * W
        for k in range(10):
            if k >= int(f * 10):
                cx, cy, rr = .70 * W, (.38 + k * .032) * H, .017 * W
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(30, 24, 20), width=max(1, int(3 * S)))
        c.L.add(.5 * W, .5 * H, .35 * W, (200, 170, 120), .12 * (1 - f))
        c.mid_mist(.3)
        return dict(cam=(.5 * W, .50 * H, lerp(1.0, 1.2, p / .5)), bright=1 - dip(p, .5, .03) * .9, mist=.4)
    u = (p - .5) / .5
    harbor_far(c, calm=.8, ferry_w=0, moon=True)
    dawn(c, .30)
    c.mid_mist(.8)
    hh, y = .92 * H, 1.02 * H
    collector4(c, .5 * W, y, hh, t, lift=1.0, open_k=0, ledger_y=.5)
    cx, cy, r = .5 * W, y - .9 * hh, hh * .07                        # turn the frown into a smile
    skin = (120, 84, 64)
    d = c.d
    d.rectangle((cx - r * .45, cy + r * .58, cx + r * .45, cy + r * 1.0), fill=skin)
    d.arc((cx - r * .3, cy + r * .5, cx + r * .3, cy + r * .95), 20, 160, fill=(70, 36, 32), width=max(1, int(r * .07)))
    return dict(cam=(.5 * W, .255 * H, lerp(1.9, 2.3, smooth(u))), bright=1 - dip(p, .5, .03) * .9, mist=.8)


def scene3(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.8, ferry_w=0, moon=False)
    dawn(c, .3 + .2 * p)
    c.mid_mist(.8)
    deck(c)
    a = 1 - seg(p, .10, .88)
    fade_draw(c, a, lambda: collector4(c, .66 * W, 1.0 * H, .88 * H, t, lift=1.0, open_k=0, ledger_y=.5))
    bx, by, bh = .24 * W, 1.02 * H, .62 * H
    bill4(c, bx, by, bh, mood="worried" if p < .5 else "neutral", look=1.0, seed=1.3)
    ex, ey = bx + .02 * W, by - .55 * bh
    arrive = 0.0
    for i in range(14):
        q = seg(p, .10 + i * .05, .38 + i * .05)
        if 0 < q < 1:
            sx = .66 * W + math.sin(i * 2.1) * .05 * W
            sy = .22 * H + (i % 5) * .04 * H
            x, y = lerp(sx, ex, q), lerp(sy, ey, q) - math.sin(math.pi * q) * .10 * H
            r = (5 + 3 * math.sin(i)) * S
            c.d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 232, 170))
            c.L.add(x, y, r * 6, (255, 210, 130), .7)
            arrive += q ** 6 * .12
    c.L.add(ex, ey, 70 * S, (255, 214, 140), min(.8, arrive))
    otter4(c, .46 * W, .99 * H, .18 * W, t, facing=-1)
    return dict(cam=(lerp(.5 * W, .42 * W, smooth(p)), lerp(.62 * H, .56 * H, smooth(p)), lerp(1.0, 1.3, smooth(p))))


def scene4(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=1.0, ferry_w=0, moon=True)
    dawn(c, .25)
    draw_ferry(c, .5 * W, .74 * H, 1.5 * W, lerp(1.3, .9, p))
    for k in range(8):                                               # torn pages drifting on the water
        fx = (.12 + .11 * k) * W + math.sin(t * .4 + k) * 8 * S
        fy = (.80 + (k % 3) * .045) * H + math.sin(t * .6 + k * 2) * 3 * S
        a, sz = k * .9 + t * .05, (16 + (k % 3) * 6) * S
        pts = [(fx + math.cos(a + o) * sz, fy + math.sin(a + o) * sz * .4) for o in (0, 1.7, 3.3, 4.6)]
        d.polygon(pts, fill=(176, 168, 150))
        d.ellipse((fx - 3 * S, fy - 2 * S, fx + 3 * S, fy + 2 * S), fill=(150, 26, 24))
    c.mid_mist(.9)
    return dict(cam=(.5 * W, lerp(.66 * H, .60 * H, smooth(p)), lerp(1.45, 1.0, smooth(p))), mist=.9)


def scene5(c):
    t, p = c.t, c.p
    d = c.d
    if p < .58:
        lit = 1.3 - 1.3 * seg(p, .05, .50)
        lantern_grid(c, .04 * W, .07 * H, .96 * W, .56 * H, 6, 8, lit, seed=8, gk=.7)
        for i in range(1, 9):
            y = lerp(.66 * H, H, (i / 9) ** 1.6)
            d.line((0, y, W, y), fill=(8, 12, 14), width=max(1, int(2 * S)))
        c.mid_mist(.35)
        bill4(c, .32 * W, .98 * H, .60 * H, mood="worried", look=.5, seed=.4, hand=(.17, -.40))
        lvl = lerp(1.04 * H, .74 * H, seg(p, .10, .55))              # black water rising
        pts = [(x, lvl + math.sin(x * .02 + t * 2) * 6 * S) for x in range(0, int(W) + 31, 30)]
        d.polygon(pts + [(W, H), (0, H)], fill=(4, 12, 16))
        d.line(pts, fill=(60, 110, 116), width=max(1, int(2 * S)))
        otter4(c, .62 * W, min(.98 * H, lvl + .03 * H), .22 * W, t, facing=-1, flare=.3)
        return dict(cam=(.5 * W, lerp(.62 * H, .70 * H, p / .58), 1.15), bright=1 - dip(p, .58, .03) * .9)
    u = (p - .58) / .42
    harbor_far(c, calm=.9, ferry_w=0, moon=False)
    dawn(c, .25 + .30 * u)
    c.mid_mist(1.0)
    q = u ** 1.3
    old_man(c, .5 * W + math.sin(t * .5) * 4 * S, lerp(HZ * H + .03 * H, .82 * H, q), lerp(.10 * H, .55 * H, q), t)
    return dict(cam=(.5 * W, lerp(.60 * H, .55 * H, u), lerp(1.2, 1.1, u)), bright=1 - dip(p, .58, .03) * .9)


def scene6(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.8, ferry_w=0, moon=False)
    dawn(c, .40 + .35 * p)
    hg = lerp(.02, .15, smooth(p)) * H                              # the tide gathers behind him
    pts = []
    for x in range(0, int(W) + 21, 20):
        bump = math.exp(-((x - .5 * W) / (.5 * W)) ** 2)
        pts.append((x, HZ * H - hg * (.55 + .45 * math.sin(x * .012 + t * .4)) * bump))
    d.polygon(pts + [(W, HZ * H + 6 * S), (0, HZ * H + 6 * S)], fill=(5, 20, 26))
    d.line(pts, fill=(255, 190, 110), width=max(1, int(2 * S)))
    old_man(c, .5 * W, lerp(.78 * H, .72 * H, p), .38 * H, t)
    c.mid_mist(.9)
    deck(c)
    bill4(c, .28 * W, 1.02 * H, .64 * H, mood="neutral", look=1.0, seed=.7)
    otter4(c, .52 * W, .99 * H, .20 * W, t, facing=-1, flare=.4)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .46 * W, e), lerp(.62 * H, .62 * H, e), lerp(1.0, 1.3, e)))


E.SHOTS[:] = SHOTS5
E.SCENES.clear()
E.SCENES.update({1: (wrap(scene1), k_harbor), 2: (wrap(scene2, .5), k_s2), 3: (wrap(scene3), k_harbor),
                 4: (wrap(scene4, .6), k_harbor), 5: (wrap(scene5, .6), k_s5), 6: (wrap(scene6), k_harbor),
                 7: _end_scene})

_prev_text_c = E.text_c


def _text_c(d, xy, txt, *a, **k):
    _prev_text_c(d, xy, txt.replace("S1 E1", "S1 E5"), *a, **k)


E.text_c = _text_c


# =====================================================================
# SOUND (same quiet level as Episode 4)
# =====================================================================
def build_music5(total, starts, durs):
    rng = np.random.default_rng(19)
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
    E.place(buf, st[1] + du[1] * .62, E.sweep(.9, 1200, 200), .12)             # splash
    E.place(buf, st[1] + du[1] * .66, E.chime(740, 2.5), .10)
    for k in range(5):                                                       # paper fading
        E.place(buf, st[2] + du[2] * .08 + k * .5, E.creak(rng, .3), .10)
    E.place(buf, st[2] + du[2] * .60, E.chime(659, 3.0), .12)
    for k, f in enumerate((392, 440, 523, 587, 659, 784, 880, 988)):          # memories returning
        E.place(buf, st[3] + du[3] * .12 + k * .7, E.chime(f, 1.8), .08)
    n4 = int(du[4] * SR)
    E.place(buf, st[4], (np.sin(2 * np.pi * 38 * np.arange(n4) / SR) * np.sin(np.pi * np.arange(n4) / n4)).astype(np.float32), .12)
    for k, f in enumerate((880, 784, 659, 587, 523, 440, 392, 330)):          # lanterns going out
        E.place(buf, st[5] + du[5] * .06 + k * .55, E.chime(f, 1.4), .07)
    for k in range(int(du[5] / .9)):
        E.place(buf, st[5] + k * .9, E.thump(), .20)
        E.place(buf, st[5] + k * .9 + .22, E.thump(), .12)
    E.place(buf, st[5] + du[5] * .30, E.creak(rng, .9), .14)
    n6 = int(du[6] * SR)
    E.place(buf, st[6], (np.sin(2 * np.pi * 52 * np.arange(n6) / SR) * np.sin(np.pi * np.arange(n6) / n6)).astype(np.float32), .10)
    E.place(buf, st[6] + du[6] * .5, E.bell(247.0, 6.0), .20)
    E.place(buf, st[7], E.chime(523, 3.0), .09)
    return buf * P.MUSIC_LEVEL


E.build_music = build_music5

if __name__ == "__main__":
    E.main()
    out = E.OUT
    if (out / "HollowTide_S1E1.mp4").exists():
        (out / "HollowTide_S1E1.mp4").rename(out / "HollowTide_S1E5.mp4")
    if (out / "cover.png").exists():
        (out / "cover.png").rename(out / "cover_ep5.png")
    if (out / "HollowTide_S1E5.mp4").exists():
        print("Episode 5 ready: output/HollowTide_S1E5.mp4")
