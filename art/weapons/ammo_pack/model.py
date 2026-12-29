"""Ammo pack: three loaded magazines standing in a sand-coloured carrier. Millimetres; the origin is the middle of its
back, forward points out from the body it hangs on, up is up. Made with kit.py."""
from kit import curve

MAGS = (-39, 0, 39)


def build(k):
    k.box("back", 0, 5, -44, 30, 60, "strap", ch=1.5)
    k.box("floor", 3, 40, -44, -36, 59, "canvas", ch=3, segs=3)
    for i, l in enumerate(MAGS):
        # one sleeve per magazine, higher at the back than in front
        s = k.prism(f"sleeve{i}", [(3, -43, 3), (36, -43, 6), (41, -36, 6), (41, 8, 4), (3, 16, 2)], 18.6, "canvas", left=l, ch=4.0, segs=4)
        if k.hi:
            m = s.modifiers.new("fine", "SUBSURF")
            m.subdivision_type, m.levels = "SIMPLE", 2
            k._apply(s, m)
        k.box(f"hem{i}", 38.6, 42.4, 0, 6.5, 17.4, "strap", left=l, ch=0.8)
        # magazine: ribbed steel body, feed lips, the two top rounds
        k.prism(f"mag{i}", [(9, 0), (34, 0), (34, 38, 2), (9, 41, 2)], 12.4, "metal", left=l, ch=1.4)
        for s_ in (-1, 1):
            k.box(f"lip{i}{s_}", 11, 29, 39, 45.5, 2.2, "metal", left=l + s_ * 8.6, ch=0.8)
        k.lathe(f"round{i}", [(9.5, 0), (9.5, 5.2), (11, 5.6), (24, 5.4), (28, 3.9), (31, 3.8)], "brass", 44.5, l + 1.5, segs=(24, 10))
        k.lathe(f"tip{i}", [(30.4, 3.6), (36, 2.6), (40, 0)], "copper", 44.5, l + 1.5, segs=(24, 10))
        for f in (16, 26):
            k.box(f"rib{i}{f}", f - 2, f + 2, 10, 36, 13.1, "metal", left=l, ch=0.6) if k.hi else None
        k.sweep(f"tie{i}", curve([(41, 2, l), (43, 14, l), (41.5, 30, l), (36.4, 38, l)], k.seg(5, 2)), [(-5, -0.9), (5, -0.9), (5, 0.9), (-5, 0.9)], "strap", up=(1, 0, 0), smooth=45)
    # yellow band with the sign for rounds, all the way across the front
    k.box("band", 39, 43.2, -30, -10, 57, "yellow", ch=1.0)
    for i, l in enumerate((-9, 0, 9)):
        k.prism(f"mark{i}", [(42.4, -27.5), (43.9, -27.5), (43.9, -12.5), (42.4, -12.5)], 2.6, "ink", left=l, ch=0.3)
    if k.hi:
        for s in (-1, 1):
            for n in range(27):
                k.box(f"st{s}{n}", 42.9, 43.7, -20 + s * 8.6 - 0.4, -20 + s * 8.6 + 0.4, 1.3, "thread", left=-52 + n * 4, ch=0.15)
