#!/usr/bin/env python3
"""
HOLLOW TIDE - Season 1, Episode 3 - "Hollow Things Drift"
(Episode 2 vote result: B "Confront the Collector" won with 67%.)

Reuses the drawing engine in render_episode.py (keep that file in the repo).
Output: output/HollowTide_S1E3.mp4
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import render_episode as E
from render_episode import (W, H, S, HZ, AMBER, SR, lerp, clamp, smooth, seg, dip, mix_col,
                            harbor_far, draw_person, draw_otter, draw_collector, lantern_grid, rain)

HERO, PET = E.HERO, E.PET
VOTE_TITLE = "EPISODE 2 VOTE RESULT"
VOTE_ROWS = (("A", "Open the lantern", 33, (110, 140, 146)),
             ("B", "Confront the Collector", 67, (255, 176, 70)))

SHOTS3 = [
    dict(id=1, min=11, vote=True,
         text="Sixty-seven percent of you said confront it. So I did. I climbed onto the rail of the "
              "Marigold and shouted across the black water: where is my grandfather? My voice came back "
              "to me thin and strange.",
         keys=[]),
    dict(id=2, min=13,
         text="The Collector's paper lantern brightened. It crossed the water without making a ripple, "
              "and stopped at the stern, close enough that I could smell warm paper. Your grandfather "
              "did not vanish, it said. He made a bargain.",
         keys=[("HE DID NOT VANISH", .55, .97)]),
    dict(id=3, min=13,
         text="To keep the Marigold sailing, he gave the tide every memory he had. Every birthday. "
              "Every storm. Every song he knew. Slowly, he became hollow. And hollow things drift.",
         keys=[("HE BECAME HOLLOW", .62, 1.0)]),
    dict(id=4, min=14,
         text="I asked about the lantern with my face. The Collector said it was the one memory he "
              "refused to pay. He kept it for you. He wanted to remember who you would become.",
         keys=[("HIS LAST MEMORY", .42, .95)]),
    dict(id=5, min=18,
         text=f"Then {PET} barked. Out in the mist, something floated past the ferry. An old man, "
              f"standing perfectly still on the water, with a dark, empty lantern hanging at his chest. "
              f"He turned his head toward me. And he didn't know my name.",
         keys=[("HE DOESN'T KNOW YOU", .66, 1.0)]),
    dict(id=6, min=13,
         text="The Collector held out a pen. Ten fares, and the tide gives him back. Or I could reach "
              "for him now, and risk the water taking us both. The rope was already in my hands.",
         keys=[("10 FARES. OR THE WATER.", .50, 1.0)]),
    dict(id=7, min=9, choice=True,
         text=f"What should {HERO} do? Comment A or B. If you like stories like this, follow for the next "
              f"episode, and share this with a friend.",
         keys=[]),
]
E.CHOICE_A = "Pull him aboard"
E.CHOICE_B = "Take the pen"


def k_harbor(p): return "harbor"
def k_s3(p): return "interior"
def k_s4(p): return "dark"


def bill(c, x, y, h, **kw):
    draw_person(c, x, y, h, coat=(20, 40, 52), hair=(8, 8, 12), rim=(165, 108, 54),
                rimside=kw.pop("rimside", 1), **kw)


def glass_lantern(c, cx, cy, rx, ry, fill_k, flicker=1.0):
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


def older_face(c, cx2, cy2, rx2, ry2):
    d = c.d
    d.ellipse((cx2 - rx2 * .55, cy2 + ry2 * .25, cx2 + rx2 * .55, cy2 + ry2 * 1.1), fill=(60, 34, 20))
    d.ellipse((cx2 - rx2 * .32, cy2 - ry2 * .62, cx2 + rx2 * .32, cy2 + ry2 * .28), fill=(110, 66, 40))
    d.pieslice((cx2 - rx2 * .34, cy2 - ry2 * .66, cx2 + rx2 * .34, cy2 + ry2 * .1), 180, 360, fill=(40, 26, 18))
    for ex in (-.12, .12):
        d.ellipse((cx2 + rx2 * ex - 7 * S, cy2 - ry2 * .2 - 4 * S, cx2 + rx2 * ex + 7 * S, cy2 - ry2 * .2 + 4 * S), fill=(30, 20, 14))
    d.line((cx2 - rx2 * .14, cy2 + ry2 * .12, cx2 + rx2 * .14, cy2 + ry2 * .10), fill=(40, 24, 16), width=max(1, int(3 * S)))


def deck(c):
    d = c.d
    d.polygon([(0, .86 * H), (W, .86 * H), (W, H), (0, H)], fill=(18, 22, 22))
    for i in range(0, 9):
        x = i * W / 8
        d.rectangle((x - 5 * S, .70 * H, x + 5 * S, .86 * H), fill=(9, 15, 17))
    d.line((0, .72 * H, W, .72 * H), fill=(30, 52, 56), width=max(1, int(3 * S)))


def scene1(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.5, ferry_w=0, moon=True)
    gx, gy = .22 * W, HZ * H - 4 * S
    c.L.add(gx, gy, 60 * S, (255, 150, 60), .9, reflect=True)
    d.ellipse((gx - 5 * S, gy - 7 * S, gx + 5 * S, gy + 7 * S), fill=(255, 190, 110))
    for sp in (.30, .50):                                          # echo rings from the shout
        age = (p - sp) * c.dur
        if 0 < age < 4:
            rx = age / 4 * .9 * W
            d.ellipse((.5 * W - rx, .66 * H - rx * .12, .5 * W + rx, .66 * H + rx * .12),
                      outline=mix_col((130, 200, 200), (10, 44, 52), age / 4), width=max(1, int(2 * S)))
    c.mid_mist()
    deck(c)
    bill(c, .42 * W, 1.0 * H, .58 * H, hand=(.07, -.80))
    draw_otter(c, .72 * W, .99 * H, .22 * W, t, facing=-1)
    rain(c)
    e = smooth(p)
    return dict(cam=(lerp(.5 * W, .44 * W, e), lerp(.66 * H, .55 * H, e), lerp(1.0, 1.35, e)))


def scene2(c):
    t, p = c.t, c.p
    harbor_far(c, calm=.8, ferry_w=0, moon=True)
    u = seg(p, .05, .78)
    x = lerp(.22 * W, .52 * W, u)
    y = lerp(HZ * H + .02 * H, .86 * H, u ** 1.4)
    h = lerp(.10 * H, .66 * H, u ** 1.4)
    if u < .5:
        draw_collector(c, x, y, h, t)
        c.mid_mist()
    else:
        c.mid_mist()
        draw_collector(c, x, y, h, t)
    c.L.add(x, y - h * .9, h * .18, (255, 150, 60), .6, reflect=True)
    deck(c)
    bill(c, .16 * W, 1.0 * H, .52 * H)
    rain(c)
    return dict(cam=(lerp(.45 * W, .50 * W, u), lerp(.62 * H, .50 * H, u), lerp(1.0, 1.25, u)))


def scene3(c):
    t, p = c.t, c.p
    d = c.d
    lit = 1.3 - 1.15 * seg(p, .15, .95)
    lantern_grid(c, .04 * W, .07 * H, .96 * W, .56 * H, 6, 8, lit, seed=8, gk=.7)
    for i in range(1, 9):
        y = lerp(.66 * H, H, (i / 9) ** 1.6)
        d.line((0, y, W, y), fill=(8, 12, 14), width=max(1, int(2 * S)))
    c.mid_mist(.35)
    a = 1 - seg(p, .45, .95)                                       # the old man fades away
    bg = (12, 30, 36)
    draw_person(c, .5 * W, .93 * H, .62 * H, coat=mix_col(bg, (52, 56, 60), a), hair=mix_col(bg, (190, 190, 190), a),
                skin=mix_col(bg, (126, 96, 82), a), rim=mix_col(bg, (150, 100, 52), a), rimside=1, hand=(.17, -.40), cane=True)
    rng = random.Random(3)
    for i in range(18):                                            # memories drifting up like light
        px = rng.uniform(.05, .95) * W
        py0 = rng.uniform(.2, .9) * H
        sp = rng.uniform(.04, .10) * H
        y = (py0 - t * sp) % H
        r = rng.uniform(2, 5) * S
        d.ellipse((px - r, y - r, px + r, y + r), fill=(255, 226, 150))
        c.L.add(px, y, r * 5, (255, 210, 120), .5)
    return dict(cam=(.5 * W, lerp(.52 * H, .46 * H, smooth(p)), lerp(1.0, 1.25, smooth(p))))


def scene4(c):
    t, p = c.t, c.p
    cx, cy, rx, ry = .5 * W, .48 * H, .30 * W, .22 * H
    glass_lantern(c, cx, cy, rx, ry, 1.0, .92 + .08 * math.sin(t * 7))
    older_face(c, cx, cy + ry * .05, rx * 1.2, ry * 1.2)
    c.L.add(0, .50 * H, .30 * W, (255, 150, 60), .30 * seg(p, .4, .8))
    c.mid_mist(.25)
    return dict(cam=(.5 * W, .48 * H, lerp(1.0, 1.15, smooth(p))), mist=.4)


def scene5(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.9, ferry_w=0, moon=True)
    x = lerp(.05 * W, .95 * W, smooth(p))
    y, h = HZ * H + .10 * H, .26 * H
    draw_person(c, x, y, h, coat=(66, 78, 82), hair=(200, 204, 204), skin=(120, 130, 128), rim=(120, 170, 175), rimside=1)
    lx, ly = x, y - h * .55
    d.rounded_rectangle((lx - 8 * S, ly - 11 * S, lx + 8 * S, ly + 11 * S), radius=4 * S, fill=(8, 16, 18), outline=(90, 120, 120))
    c.L.add(x, y - h * .6, h * .45, (120, 170, 175), .35)
    c.mid_mist(1.5)
    deck(c)
    bill(c, .20 * W, 1.0 * H, .58 * H, hand=(.15, -.50))
    draw_otter(c, .72 * W, .99 * H, .24 * W, t, facing=-1, jitter=1.0, flare=.4 * abs(math.sin(t * 4)))
    return dict(cam=(lerp(.35 * W, .65 * W, smooth(p)), .60 * H, 1.35), mist=1.3)


def scene6(c):
    t, p = c.t, c.p
    d = c.d
    harbor_far(c, calm=.8, ferry_w=0, moon=True)
    ox = lerp(.40 * W, .65 * W, p)                                 # the old man, far on the water
    draw_person(c, ox, HZ * H + .12 * H, .20 * H, coat=(66, 78, 82), hair=(200, 204, 204), skin=(120, 130, 128), rim=(120, 170, 175))
    c.L.add(ox, HZ * H + .02 * H, 40 * S, (120, 170, 175), .35)
    c.mid_mist(1.0)
    deck(c)
    cx, cy, ch = .78 * W, 1.0 * H, .80 * H
    draw_collector(c, cx, cy, ch, t)
    sh = cy - ch * .80
    px, py = .50 * W, .60 * H
    d.line((cx - ch * .10, sh + ch * .03, px, py), fill=(88, 94, 98), width=max(2, int(ch * .04)))
    d.ellipse((px - 6 * S, py - 6 * S, px + 6 * S, py + 6 * S), fill=(120, 126, 130))
    d.line((px, py, px - 26 * S, py + 4 * S), fill=(20, 20, 24), width=max(2, int(4 * S)))
    c.L.add(px - 26 * S, py + 4 * S, 30 * S, (255, 40, 30), .8 + .2 * math.sin(t * 8))
    bill(c, .20 * W, 1.02 * H, .62 * H, hand=(.18, -.38))
    d.line((.20 * W + .18 * .62 * H, 1.02 * H - .38 * .62 * H, .38 * W, .96 * H), fill=(120, 96, 64), width=max(2, int(5 * S)))
    draw_otter(c, .46 * W, .99 * H, .20 * W, t, facing=1, jitter=.6)
    return dict(cam=(lerp(.5 * W, .50 * W, p), lerp(.62 * H, .58 * H, p), lerp(1.0, 1.3, smooth(p))))


E.SHOTS[:] = SHOTS3
_orig_scenes = dict(E.SCENES)
E.SCENES.clear()
E.SCENES.update({1: (scene1, k_harbor), 2: (scene2, k_harbor), 3: (scene3, k_s3), 4: (scene4, k_s4),
                 5: (scene5, k_harbor), 6: (scene6, k_harbor), 7: _orig_scenes[7]})

# ---- overlays: S1 E3 label + vote-result card in front of the video ----
_orig_text_c = E.text_c


def _text_c(d, xy, txt, *a, **k):
    _orig_text_c(d, xy, txt.replace("S1 E1", "S1 E3"), *a, **k)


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


# ---- sound ----
def build_music3(total, starts, durs):
    rng = np.random.default_rng(13)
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
    E.place(buf, st[1] + du[1] * .30, E.sweep(1.5, 900, 300), .07)
    E.place(buf, st[1] + du[1] * .50, E.sweep(1.5, 900, 300), .06)
    n2 = int(du[2] * SR)
    E.place(buf, st[2], (np.sin(2 * np.pi * 44 * np.arange(n2) / SR) * np.sin(np.pi * np.arange(n2) / n2)).astype(np.float32), .10)
    for k, f in enumerate((880, 784, 659, 587, 523, 440, 392, 330)):   # lanterns going out
        E.place(buf, st[3] + du[3] * .20 + k * .55, E.chime(f, 1.6), .08)
    E.place(buf, st[4] + du[4] * .10, E.chime(659, 3.0), .12)
    E.place(buf, st[4] + du[4] * .45, E.sweep(du[4] * .4, 400, 1200), .06)
    for k in range(int(du[5] / .9)):
        E.place(buf, st[5] + k * .9, E.thump(), .24)
        E.place(buf, st[5] + k * .9 + .22, E.thump(), .14)
    E.place(buf, st[5] + du[5] * .62, E.creak(rng, .8), .18)
    n6 = int(du[6] * SR)
    E.place(buf, st[6], (np.sin(2 * np.pi * 49 * np.arange(n6) / SR) * np.sin(np.pi * np.arange(n6) / n6)).astype(np.float32), .10)
    E.place(buf, st[6] + du[6] * .50, E.creak(rng, .6), .20)
    for k in range(int(du[6] / .7)):
        E.place(buf, st[6] + k * .7, E.thump(), .26)
    E.place(buf, st[7], E.chime(523, 3.0), .09)
    return buf


E.build_music = build_music3

if __name__ == "__main__":
    E.main()
    out = E.OUT
    if (out / "HollowTide_S1E1.mp4").exists():
        (out / "HollowTide_S1E1.mp4").rename(out / "HollowTide_S1E3.mp4")
    if (out / "cover.png").exists():
        (out / "cover.png").rename(out / "cover_ep3.png")
    if (out / "HollowTide_S1E3.mp4").exists():
        print("Episode 3 ready: output/HollowTide_S1E3.mp4")
