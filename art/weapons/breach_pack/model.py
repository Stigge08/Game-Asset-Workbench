"""Breach pack: three blocks of explosive in canvas on a sticky sheet, with a fuse box. Millimetres; the origin is the
middle of its back, up points out from the wall, forward up along it. Made with kit.py."""
import math

from kit import curve

UP = (0, 1, 0)
STRAPS = (-82, 82)


def bump(x, w):
    return max(0.0, 1 - (x / w) ** 2)


def canvas(k, i, l):
    """One filled canvas block: fuller between the straps, pressed in under them, with sewn edges and folded ends."""
    b = k.box(f"block{i}", -126, 126, 8, 60, 30.5, "canvas", left=l, ch=8, r=8, segs=4)
    if k.hi:                                                                # fine enough to bend: goes into the baked relief
        m = b.modifiers.new("fine", "SUBSURF")
        m.subdivision_type, m.levels = "SIMPLE", 3
        k._apply(b, m)
    for v in b.data.vertices:
        f, u, s = -v.co.y * 1000, v.co.z * 1000, v.co.x * 1000 - l
        press = max(math.exp(-((f - c) / 17) ** 2) for c in STRAPS)
        fold = 0.4 * math.sin(f * 0.21 + 2.1 * i + 0.05 * s) * math.exp(-((abs(f) - 106) / 16) ** 2)       # gathers beside the ends
        top = max(0.0, (u - 34) / 26)
        v.co.z += 0.001 * top * (1.7 * bump(s, 31) * bump(f, 122) * (1 - press) - 1.2 * press + fold)
        v.co.x += 0.001 * (1 if s > 0 else -1) * (0.9 * bump(u - 34, 26) * (1 - press) if abs(s) > 26 else 0)
    if not k.hi:
        return
    for s in (-1, 1):                                                       # sewn seam along the top edges, with its stitches
        for n in range(30):
            f = -116 + n * 8
            if min(abs(f - c) for c in STRAPS) > 19:
                press = max(math.exp(-((f - c) / 17) ** 2) for c in STRAPS)
                h = 60 + 1.7 * bump(20, 31) * bump(f, 122) * (1 - press) - 1.2 * press
                k.box(f"stitch{i}{s}{n}", f - 2.4, f + 2.4, h - 0.8, h + 0.6, 0.55, "thread", left=l + s * 20, ch=0.2)
        end = lambda n, h, sec, mat: k.sweep(n, [(s * 124.5, 0, l), (s * (126 + h), 0, l)], sec, mat, up=(0, 1, 0))      # noqa: E731  a flat shape on the end of the block
        end(f"tuck{i}{s}", 0.5, [(-26, 13), (26, 13), (9, 33), (-9, 33)], "canvas")                                        # folded like a parcel: the lower flap goes up first,
        end(f"flap{i}{s}", 1.2, [(-26, 55), (-10, 25), (10, 25), (26, 55)], "canvas")                                       # the upper one comes down over it and is sewn on
        for n in range(4):
            end(f"flap_stitch{i}{s}{n}", 1.5, [(-7.4 + n * 4.4, 27), (-5.0 + n * 4.4, 27), (-5.0 + n * 4.4, 28), (-7.4 + n * 4.4, 28)], "thread")


def build(k):
    k.box("sheet", -142, 142, 0.6, 9, 114, "rubber", ch=2.5, r=14)
    k.box("foam", -136, 136, 0, 4, 108, "foam", ch=0.8, r=10)
    for i, l in enumerate((-64, 0, 64)):
        canvas(k, i, l)
        k.box(f"label{i}", -40, 40, 60.4, 63.4, 18, "sand", left=l, ch=0.6, r=4) if i != 1 else None
    for i, f in enumerate(STRAPS):                                          # one band over everything, sewn to the sheet on both sides
        half = [(10.2, 111), (10.8, 102), (15, 98.4), (32, 97.6), (50, 97.4), (58.5, 94), (63.0, 86), (63.4, 66), (62.6, 40), (62.6, 20)]
        path = curve([(f, u, -l) for u, l in half] + [(f, 62.4, 0)] + [(f, u, l) for u, l in half[::-1]], k.seg(4, 1))
        k.sweep(f"strap{i}", path, [(-1.3, -14), (1.3, -14), (1.3, 14), (-1.3, 14)], "strap", up=(1, 0, 0), smooth=45)
        k.box(f"buckle{i}", f - 18, f + 18, 62.4, 68.4, 13, "steel", left=64, ch=1.6, r=4)
        k.box(f"buckle_bar{i}", f - 14, f + 14, 67.6, 70, 3, "strap", left=64, ch=0.8)
        if k.hi:
            for s in (-1, 1):
                for a, b in ((-9, -9), (-9, 9), (9, -9), (9, 9)):
                    k.box(f"tack{i}{s}{a}{b}", f + a - 3, f + a + 3, 11.0, 12.6, 0.6, "thread", left=s * 106 + b * 0.35, ch=0.2)
    # carrying handle at the top: wide enough for a gloved hand
    k.sweep("loop", curve([(130, 9, -52), (156, 14, -52), (176, 18, -44), (184, 19, -24), (185, 19, 0), (184, 19, 24), (176, 18, 44), (156, 14, 52), (130, 9, 52)], k.seg(5, 2)), [(-9, -1.8), (9, -1.8), (9, 1.8), (-9, 1.8)], "strap", smooth=45)
    k.sweep("loop_grip", [(184.2, 19, -30), (185, 19, 0), (184.2, 19, 30)], [(-10.5, -4), (10.5, -4), (10.5, 4), (-10.5, 4)], "rubber", ch=2.4)
    for s in (-1, 1):
        k.box(f"loop_plate{s}", 116, 138, 8.6, 13, 12, "steel", left=s * 52, ch=1, r=3)
    # fuse box: arming key, lamp, aerial, two wires to the outer blocks
    k.box("fuse_box", -50, 50, 57, 81, 38, "black_plastic", ch=3, r=8, segs=3)
    k.box("fuse_lid", -45, 17, 80, 83.4, 33, "olive", ch=1.2, r=6)
    k.lathe("key_ring", [(80, 0), (80, 11), (83.6, 11), (84.6, 10), (84.6, 0)], "steel", 0, -17, segs=(28, 12), d=UP, at=33)
    k.box("key", 23, 43, 83.6, 89, 2.4, "red", left=-17, ch=0.8, r=2)
    k.lathe("lamp_rim", [(80, 0), (80, 8), (84, 8), (84, 5.6), (82.6, 5.6)], "steel", 0, 21, segs=(24, 10), d=UP, at=33)
    k.lathe("lamp", [(82, 5.4), (84.5, 5.0), (86.6, 2.6), (87, 0)], "lamp", 0, 21, segs=(20, 8), d=UP, at=33)
    if k.hi:
        for i, (f, l) in enumerate(((-40, -28), (-40, 28), (12, -28), (12, 28))):
            k.lathe(f"screw{i}", [(80.4, 3.0), (84.2, 3.0), (84.7, 2.4), (84.7, 0)], "steel", 0, l, segs=(16, 6), d=UP, at=f)
    for s, m in ((-1, "red"), (1, "sand")):                                 # each wire ends in a detonator cap pushed into its block
        k.sweep(f"wire{s}", curve([(-46, 71, s * 18), (-60, 69, s * 24), (-68, 68, s * 38), (-64, 71, s * 52), (-56, 74, s * 60), (-50, 72, s * 64)], k.seg(5, 3)), k.ring(1.9, (10, 5)), m, smooth=60)
        k.lathe(f"cap_collar{s}", [(0, 0), (0, 7), (4, 7), (5, 6), (5, 0)], "black_plastic", 60, s * 64, segs=(20, 8), d=UP, at=-50)
        k.lathe(f"cap{s}", [(4, 3.8), (12, 3.8), (13.5, 2.6), (13.5, 0)], "steel", 60, s * 64, segs=(18, 8), d=UP, at=-50)
    k.lathe("aerial_foot", [(0, 0), (0, 4), (9, 3.4), (11, 2.2), (11, 0)], "black_plastic", 74, 32, segs=(16, 8), at=48)
    k.sweep("aerial", [(58, 74, 32), (82, 69.6, 32), (122, 67.5, 32)], k.ring(1.6, (8, 5)), "black_plastic", smooth=60)
    k.box("aerial_clip", 76, 88, 63, 72.4, 4, "steel", left=32, ch=0.8, r=2)
    if k.hi:
        k.top_text("THIS SIDE OUT", -14, 0, 83.5, 5.0)
        k.top_text("1.5 KG", 0, 64, 63.5, 7.5, "ink_dark")
        k.top_text("1.5 KG", 0, -64, 63.5, 7.5, "ink_dark")
