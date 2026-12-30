"""Medpack: a padded green pouch with a white cross. Millimetres; the origin is the middle of its back, forward points
out from the body it hangs on, up is up. Made with kit.py."""
from kit import curve, fillet


def puff(k, o, f0, f1, amount):
    """Fill a pouch: its front swells between the seams."""
    for v in o.data.vertices:
        f, u, l = -v.co.y * 1000, v.co.z * 1000, v.co.x * 1000
        t = max(0.0, (f - f0) / (f1 - f0))
        b = max(0.0, 1 - (l / 60) ** 4) * max(0.0, 1 - (u / 45) ** 4)
        v.co.y -= 0.001 * amount * t * b


def fine(k, o, hi=3, lo=1):
    m = o.modifiers.new("fine", "SUBSURF")
    m.subdivision_type, m.levels = "SIMPLE", k.seg(hi, lo)
    k._apply(o, m)


def build(k):
    k.box("back", 0, 5, -39, 39, 54, "strap", ch=1.5)
    for s in (-1, 1):                                                        # belt loops on the back
        k.box(f"loop{s}", -3.4, 2, -30, 30, 9, "strap", left=s * 27, ch=0.9)
        for u in (-24, 24):
            k.box(f"bar{s}{u}", -4.2, 0, u - 2, u + 2, 8, "white", left=s * 27, ch=0.5) if k.hi else None
    body = k.box("body", 3, 38, -43, 43, 58, "green", ch=9, segs=5)
    fine(k, body)
    puff(k, body, 10, 38, 3.0)
    # zip all round, with its pull on the right
    loop = fillet([(-43.6, -58.6, 10), (43.6, -58.6, 10), (43.6, 58.6, 10), (-43.6, 58.6, 10)], k.seg(6, 3))
    k.sweep("zip", [(17, u, l) for u, l in loop], [(-0.9, -4), (0.9, -4), (0.9, 4), (-0.9, 4)], "strap", closed=True, up=(1, 0, 0), smooth=50)
    if k.hi:
        k.sweep("zip_teeth", [(17, u * 1.008, l * 1.008) for u, l in loop], [(-0.8, -1.1), (0.8, -1.1), (0.8, 1.1), (-0.8, 1.1)], "steel", closed=True, up=(1, 0, 0), smooth=50)
    k.box("zip_pull", 14, 20, 8, 26, 1.6, "white", left=-60.5, ch=0.6)
    # patch with the cross: flat on the swollen front
    k.box("patch", 36, 41.4, -33, 33, 33, "patch", ch=1.0)
    cross = [(-8.5, -25), (8.5, -25), (8.5, -8.5), (25, -8.5), (25, 8.5), (8.5, 8.5), (8.5, 25), (-8.5, 25), (-8.5, 8.5), (-25, 8.5), (-25, -8.5), (-8.5, -8.5)]
    k.sweep("cross", [(40.6, 0, 0), (42.6, 0, 0)], cross, "white", ch=0.4)
    # side tabs hold the lid, carrying loop on top
    for s in (-1, 1):
        k.box(f"tab{s}", 34, 40.6, -9, 9, 9, "strap", left=s * 45, ch=1.0)
        k.lathe(f"snap{s}", [(39, 0), (39, 4.6), (42, 4.2), (42.6, 3), (42.6, 0)], "steel", 0, s * 45, segs=(20, 10), d=(1, 0, 0))
    k.sweep("handle", curve([(12, 42, -24), (13, 50, -21), (14, 53, -10), (14, 53, 10), (13, 50, 21), (12, 42, 24)], k.seg(5, 2)), [(-1.4, -7), (1.4, -7), (1.4, 7), (-1.4, 7)], "strap", up=(1, 0, 0), smooth=45)
    if k.hi:
        for s in (-1, 1):                                                    # sewn edge of the patch
            for n in range(13):
                a = -30 + n * 5
                k.box(f"st_u{s}{n}", 41.2, 41.9, a - 1.5, a + 1.5, 0.5, "white", left=s * 30.4, ch=0.15)
                k.box(f"st_l{s}{n}", 41.2, 41.9, s * 30.4 - 0.5, s * 30.4 + 0.5, 1.5, "white", left=a, ch=0.15)
