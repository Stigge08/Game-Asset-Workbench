"""Service pistol: the parts of weapon.pistol_generic, in millimetres from the grip node (kit.py)."""
import math

from kit import P, curve

BORE = 50
S, C = math.sin(math.radians(18)), math.cos(math.radians(18))
BED = 41.5                                          # where the slide meets the frame


def at(h, d):                                       # height along the handle, depth forward
    return (h * S + d * C, h * C - d * S)


def build(k):
    slide(k)
    barrel(k)
    frame(k)
    grip(k)
    magazine(k)


def groove(k, f0, f1, u, h, depth, face, s):
    return k.box("c", f0, f1, u - h / 2, u + h / 2, depth, None, left=s * face, r=h * 0.49)


def slide(k):
    N = "slide"
    b = k.sweep("slide_body", [(-34, 0, 0), (130, 0, 0)], [(-12.8, BED), (12.8, BED), (12.8, 64.5), (11.6, 69.5), (8.0, 73), (-8.0, 73), (-11.6, 69.5), (-12.8, 64.5)],
                "metal", N, ch=1.0)
    k.cut(b, [k.box("c", 32, 72, 49.5, 80, 13.5, None, left=-7.5, r=2.0)])          # ejection port: right side and top
    k.cut(b, [k.lathe("c", [(118, 7.6), (140, 7.6)], None, BORE, segs=(48, 28))])
    k.cut(b, [k.box("c", -44, -29, 57, 71, 3.6, None, r=2)])                       # hammer slot
    if k.hi:
        c = []
        for s in (-1, 1):
            c += [groove(k, 79, 122, 46.6, 3.0, 1.5, 12.9, s)]
            for i in range(14):                                                     # rear serrations
                f = -29.2 + i * 2.35
                c.append(k.box("c", f - 0.65, f + 0.65, 46.5, 66.8, 1.1, None, left=s * 12.9, r=0.6))
        k.cut(b, c)
        for s in (-1, 1):                                                           # raised lip round the long groove
            lip = k.box(f"slide_lip{s}", 77.6, 123.4, 43.9, 49.3, 2.0, "metal", N, ch=0.4, left=s * 11.45, r=2.6)
            k.cut(lip, [groove(k, 78.85, 122.15, 46.6, 3.3, 5, 12.9, s)])       # wider than the groove, so the walls never coincide
        k.box("slide_line", -33, 31, 70.2, 70.6, 8.2, "black", N)
    k.prism("extractor", [(14, 54.6, 1), (37, 53.6, 1), (37, 58.4, 1), (14, 57.6, 1)], 1.6, "steel", N, ch=0.6, left=-12.6)
    # Sights: two square ears with a notch between them, and a front blade.
    k.prism("sight_base", [(-31, 70.5, 1), (-15, 70.5, 1), (-16, 75, 1), (-31, 75, 1)], 9.6, "metal", N, ch=0.6)
    for s in (-1, 1):
        k.prism(f"sight_ear{s}", [(-30, 73.5), (-16.5, 73.5), (-19, 79.6, 0.8), (-29, 79.6, 0.8)], 3.8, "metal", N, ch=0.5, left=s * 5.9)
    k.prism("sight_front", [(112, 72), (125, 72), (121.5, 79.4, 0.8), (115.5, 79.4, 0.8)], 2.1, "sight", N, ch=0.6)
    k.text("M80  9x19 MM", 101, 58.5, -1, 12.8, 3.2, node=N, bold=0.028)
    k.text("M80  9x19 MM", 101, 58.5, 1, 12.8, 3.2, node=N, bold=0.028)


def barrel(k):
    k.lathe("barrel", [(70, 7.0), (138.8, 7.0), (140, 6.0), (140, 5.0), (139.2, 4.6), (112, 4.6), (112, 0)], "steel", BORE, segs=(56, 40), smooth=28)
    if k.hi:
        k.lathe("bore_dark", [(112, 4.55), (134, 4.55)], "black", BORE, segs=(28, 12))
    h = k.box("hood", 32.8, 71.2, 48, 71.4, 9.0, "hood", ch=0.9, left=-3.4, r=0.8)
    if k.hi:
        k.cut(h, [k.box("c", 30, 35, 66, 80, 3.2, None, left=-3.4, r=1)])
    t = k.text("9 MM", 55, 58, -1, 12.4, 3.0, "ink", bold=0.028)
    if t:
        t.name = "text_hood"
    k.lathe("guide_rod", [(110, 3.4), (126.4, 3.4), (127.4, 2.5)], "steel", 36.6, segs=(32, 16))
    # Hammer spur behind the slide.
    ham = k.prism("hammer", [(-40.5, 66.5, 1.0), (-37.5, 68.5, 1.0), (-28, 66, 1), (-28, 54, 1), (-34, 55, 1), (-35.5, 62, 2)], 2.8, "steel", ch=0.6)
    if k.hi:                                                                        # thumb grooves across the spur
        k.cut(ham, [k.lathe("c", [(-4, 0.45), (4, 0.45)], None, 66.95 + i * 0.6, 0, segs=(12, 6), d=(0, 0, 1), at=-39.9 + i * 0.9) for i in range(3)])


def frame(k):
    o = [(-43.5, BED, 1.5), (-45, 36.6, 2.4), (-32, 31.0, 10), (-19, 21.5, 9), (-13.5, 11), (-8, 6), (14, 6), (20, 11), (26.5, 20, 6), (61, 20.5, 2), (65, 28.5, 2), (86, 28.5), (87.5, 30.8, 1),
         (92.5, 30.8, 1), (94, 28.5), (113, 28.5, 14), (124, 34.5, 6), (124, BED, 1)]
    b = k.prism("frame", o, 12.6, "polymer", ch=1.6, segs=3, n=8, taper=lambda f, u: 1.0 if u > 24 else 0.94)
    c = []
    if k.hi:
        for s in (-1, 1):
            c.append(groove(k, 79, 120, 36.4, 3.0, 1.5, 12.7, s))
        k.cut(b, c)
        for s in (-1, 1):
            lip = k.box(f"frame_lip{s}", 77.6, 121.4, 33.7, 39.1, 2.0, "polymer", ch=0.4, left=s * 11.25, r=2.6)
            k.cut(lip, [groove(k, 78.85, 120.15, 36.4, 3.3, 5, 12.7, s)])
    for s in (-1, 1):                                                               # a low step over the grip, ending ahead of the trigger
        k.prism(f"frame_step{s}", [(-31, 40.6, 2), (-21, 27, 6), (-13, 16), (21.5, 16, 3), (21.5, 40.6, 1)], 2.0, "polymer", ch=0.6, left=s * 11.1)
    for s in (-1, 1):
        k.pin(f"pin_slide{s}", 61, 36, s, 2.6, 12.6, 1.0)
        k.pin(f"pin_trigger{s}", 43, 28.5, s, 1.7, 12.6, 0.8)
        k.pin(f"pin_rear{s}", -15, 28, s, 1.7, 13.1, 0.7)
        # Safety: a round boss and a flat lever.
        k.lathe(f"safety_boss{s}", [(-2, 3.6), (1.6, 3.6), (2.1, 3.1)], "steel", 34.6, s * 13.0, segs=(32, 16), d=(0, 0, s), at=-7)
        k.prism(f"safety_lever{s}", [(-9, 32.6, 1), (10, 33.0, 1), (10, 37.0, 1), (-9, 36.8, 1)], 0.9, "steel", left=s * 14.7, ch=0.5)       # low: the thumb lies over it
        k.text("U-118 4406", 66, 31.2, s, 12.6, 2.4, bold=0.028)
    # Trigger guard: a band from the dust cover down and back into the grip.
    p = [(69, 31, 0), (68.4, 24, 0), (66.8, 15, 0), (63.6, 7.5, 0), (57.5, 3.6, 0), (48, 2.6, 0), (38, 3.4, 0), (28, 6.0, 0), (20, 10.5, 0), (13, 14, 0), (6, 15, 0)]
    q = curve(p, k.seg(4, 3))
    k.sweep("trigger_guard", q, lambda t: [(x * w, y) for w in [6.4 + 3.4 * max(0, (t - 0.55) / 0.45)] for g in [2.3 + 3.2 * max(0, (t - 0.72) / 0.28) ** 2] for x, y in ((-1, -g), (1, -g), (1, g), (-1, g))], "polymer", ch=1.2)
    path = curve([(44.5, 26, 0), (45.1, 20, 0), (44.1, 14.5, 0), (44.7, 10.5, 0), (47.3, 7.2, 0)], k.seg(5, 4))
    k.sweep("trigger", path, lambda t: [(x * 3.2, y * (1.45 - 0.75 * t)) for x, y in ((-1, -2.9), (1, -2.9), (1, 2.9), (-1, 2.9))], "steel", ch=0.8, up=(1, 0, 0))


def grip(k):
    k.loft("grip_body", [(-54.5, -20.5, 21.0, 12.4), (-53.5, -21.4, 21.9, 13.2), (-50, -21.8, 22.2, 13.6), (-36, -21.6, 21.4, 13.6), (-18, -20.2, 20.2, 13.4), (0, -19.0, 19.6, 13.2), (14, -19.2, 20.2, 13.0),
                         (26, -22.0, 23.0, 12.7), (36, -27, 25, 12.2)], "polymer", square=0.55, segs=(40, 28))
    plate = [(-46, -16.0, 5), (-46, 14.5, 5), (18, 12.0, 6), (18, -14.0, 6)]
    field = [(-41, -12.6, 3), (-41, 11.0, 3), (11.5, 9.0, 3), (11.5, -10.6, 3)]
    for s in (-1, 1):
        k.prism(f"grip_plate{s}", [(*at(h, d), r) for h, d, r in plate], 2.0, "polymer", left=s * 13.2, ch=1.1, segs=3)
        if k.hi:
            k.cut(k.parts[-1], [k.prism("c", [(*at(h, d), r) for h, d, r in field], 1.0, None, left=s * 15.2)])
        if k.hi:                                                                    # diamond checkering, trimmed to its field
            for g, (w, hh) in (("a", (3.8, 6.8)),):
                cells = []
                import bmesh
                bm = bmesh.new()
                gap = 0.80
                for i in range(-6, 7):
                    for j in range(-17, 8):
                        d0, h0 = i * w + (w / 2 if j % 2 else 0), j * hh / 2
                        if not (-20 < d0 < 19 and -52 < h0 < 22):
                            continue
                        ring = [(0, hh / 2 * gap), (w / 2 * gap, 0), (0, -hh / 2 * gap), (-w / 2 * gap, 0)]
                        rows = [[bm.verts.new(P(*at(h0 + y * q0, d0 + x * q0), s * z)) for x, y in ring] for z, q0 in ((13.0, 1.0), (14.6, 1.0), (15.25, 0.62))]
                        bm.faces.new(rows[0])
                        bm.faces.new(rows[-1])
                        for A, B in zip(rows, rows[1:]):
                            for v in range(4):
                                bm.faces.new((A[v], A[(v + 1) % 4], B[(v + 1) % 4], B[v]))
                o = k.add(f"checker{s}", bm, "checker", smooth=25)
                k.cut(o, [k.prism("c", [(*at(h, d), r) for h, d, r in field], 6, None, left=s * 14.5)], op="INTERSECT")
            rim = k.prism(f"checker_rim{s}", [(*at(h, d), r) for h, d, r in ((-42.6, -14.0, 4), (-42.6, 12.5, 4), (13.0, 10.4, 4), (13.0, -12.1, 4))], 1.5, "polymer",
                          left=s * 13.8, ch=0.45)
            k.cut(rim, [k.prism("c", [(*at(h, d), r) for h, d, r in field], 6, None, left=s * 14.5)])
        for n, h, d in (("a", 14.6, -10.4), ("b", -43.6, -1.5)):
            f, u = at(h, d)
            k.pin(f"screw_{n}{s}", f, u, s, 2.5, 15.1, 0.9)
            if k.hi:
                k.cut(k.parts[-1], [k.lathe("c", [(-0.5, 1.2), (3, 1.2)], None, u, s * 15.6, segs=(6, 6), d=(0, 0, s), at=f)])
    # Lanyard loop at the heel.
    R, pts = k.seg(20, 12), []
    f, u = at(-43, -23.4)
    for i in range(R):
        a = 2 * math.pi * i / R
        pts.append((f + 3.6 * math.cos(a), u, 3.6 * math.sin(a)))
    k.sweep("lanyard", pts, k.ring(0.9, (10, 5)), "steel", closed=True, up=(0, 1, 0), smooth=60)


def magazine(k):
    M = "magazine"
    def slab(name, h0, h1, d0, d1, half, mat, ch, r=1.0):
        return k.prism(name, [(*at(h0, d0), r), (*at(h0, d1), r), (*at(h1, d1), r), (*at(h1, d0), r)], half, mat, M, ch=ch)
    b = slab("mag_body", -52, 35, -14.5, 14.5, 10.2, "steel", 1.6, 2)
    if k.hi:
        k.cut(b, [k.lathe("c", [(-14, 1.6), (14, 1.6)], None, at(h, -9)[1], 0, segs=(16, 8), d=(0, 0, 1), at=at(h, -9)[0]) for h in range(-34, 26, 11)])
    k.cut(b, [k.prism("c", [at(28, -8), at(28, 20), at(40, 20), at(40, -8)], 6.6, None)])
    slab("mag_follower", 20, 31, -8.5, 12.5, 6.4, "black", 0.8)
    slab("mag_base", -58.5, -50.0, -23.5, 27, 14.4, "polymer", 1.5, 2.0)
