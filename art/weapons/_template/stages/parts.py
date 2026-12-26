"""Parts that several long guns share, in millimetres from the grip node. model.py calls them with the gun's own sizes."""
import math

from kit import curve

BORE, SIGHT = 92, 180                                                       # the medium slot's bore and sight line over the grip


def grip(k, mat="polymer", panel="stipple"):
    """Handle raked 18 degrees, with side panels."""
    s, c = math.sin(math.radians(18)), math.cos(math.radians(18))
    at = lambda h, d: (h * s + d * c, h * c - d * s)                        # noqa: E731   height along the handle, depth forward
    k.loft("pistol_grip", [(-54, -19.5, 19.5, 14.2), (-50, -20.5, 20.5, 15.2), (-30, -20.0, 19.4, 15.0), (-8, -18.4, 17.4, 14.8), (12, -17.8, 17.8, 14.8),
                           (28, -18.6, 17.4, 14.4), (40, -22.5, 19.0, 14.0), (54, -24.0, 26.0, 13.4)], mat)
    for sd in (-1, 1):
        k.prism(f"grip_panel{sd}", [(*at(-44, -14), 6), (*at(-44, 14), 6), (*at(16, 11.5), 6), (*at(16, -12.5), 6)], 1.6, panel, left=sd * 13.9, ch=1.0)
    k.lathe("grip_plug", [(-55.5, 9), (-53, 10.5)], "rubber", squash=0.8, segs=(24, 14), d=(s, c, 0))


def trigger(k, top=46, end=61, mat="metal", square=False):
    """Closed guard from the grip up into the receiver at end, and the trigger."""
    if square:
        path = curve([(20, top, 0), (23, 32, 0), (32, 25, 0), (end - 10, 23.5, 0), (end - 3, 26.5, 0), (end, 34, 0), (end, top + 2, 0)], k.seg(8, 3))
    else:
        path = curve([(20, top, 0), (24, 31, 0), (38, 25.5, 0), (end - 9, 25.5, 0), (end - 2.5, 28.5, 0), (end, 36, 0), (end, top + 2, 0)], k.seg(8, 3))
    k.sweep("trigger_guard", path, [(-1.8, -5.5), (1.8, -5.5), (1.8, 5.5), (-1.8, 5.5)], mat, ch=0.8, up=(0, 0, 1))
    path = [(39, top + 4, 0), (40, 45, 0), (39.6, 41, 0), (38.4, 37, 0), (38.2, 34, 0), (39.6, 31.4, 0), (42, 30, 0)]
    k.sweep("trigger", path, [(-3.4, -2.2), (3.4, -2.2), (3.4, 2.2), (-3.4, 2.2)], "steel", ch=0.8, up=(1, 0, 0))


def catches(k, half, f=65, mag=(64, 72, 27, 50)):
    """Magazine release paddle between guard and magazine, and the bolt catch on the left."""
    f0, f1, u0, u1 = mag
    k.prism("release", [(f0 + 2, u1), (f1, u1), (f1, u0 + 8, 2), (f1 - 1, u0, 2), (f0, u0, 2), (f0, u0 + 5, 2), (f0 + 2, u0 + 9, 2)], 7.5, "steel", ch=1.2)
    k.prism("bolt_catch", [(f + 60, 60, 2), (f + 68, 58, 2), (f + 72, 72, 3), (f + 59, 74, 3)], 1.8, "steel", left=half + 1, ch=0.8)
    if k.hi:
        for i in range(3):
            k.box(f"catch_line{i}", f + 61.5, f + 69, 64 + i * 3, 65.4 + i * 3, 0.5, "steel", left=half + 2.9, ch=0.3)


def sling_ring(k, name, f, u, stud):
    """Ring for the sling in the middle of the underside, hanging in a stud that goes up to height stud."""
    n = k.seg(20, 10)
    k.sweep(name, [(f + 8 * math.cos(2 * math.pi * i / n), u + 8 * math.sin(2 * math.pi * i / n), 0) for i in range(n)], k.ring(1.6, (10, 5)), "steel", closed=True, up=(0, 0, 1), smooth=60)
    k.lathe(f"{name}_stud", [(u + 4.6, 3.4), (u + 5.6, 4.4), (u + 11, 4.4), (u + 11.6, 6.2), (stud, 6.2)], "steel", segs=(24, 12), d=(0, 1, 0), at=f, smooth=30)


def selector(k, half, f=8, u=60, marks=("SAFE", "SEMI", "AUTO")):
    """Lever and lettering on the left, its end on the right."""
    k.pin("selector_r", f, u, -1, 4.9, half, 1.8)
    k.lathe("selector_l", [(-2, 5), (2.4, 5), (3, 4.4)], "steel", u, half, segs=(28, 16), d=(0, 0, 1), at=f)
    k.prism("selector_lever", [(f - 4, u - 3.5, 3), (f + 20, u - 2, 2), (f + 20, u + 2, 2), (f - 4, u + 3.5, 3)], 1.4, "steel", left=half + 3.4, ch=0.8)
    for s in (-1, 1):
        for i, t in enumerate(marks):
            k.text(t, f - 17 + 20 * i, u + (4.6 if i != 1 else 8.4), s, half, 3.6)


def rail(k, f0, f1, u, half=10.6, name="rail", mat="metal"):
    """Toothed sight rail standing on height u; its top is u + 12.6."""
    k.prism(f"{name}_base", [(f0, u), (f1, u), (f1, u + 7.5), (f0, u + 7.5)], half - 2, mat, ch=0.5)
    t, i = f0 + 1, 0
    while t + 5.4 <= f1:
        k.prism(f"{name}_{i}", [(t, u + 6.5), (t + 5.4, u + 6.5), (t + 5.4, u + 12.6), (t, u + 12.6)], half, mat, ch=0.9,
                taper=lambda f, v: 1.0 if v < u + 9 else 0.84)
        t += 10.0
        i += 1


def port(k, f0, f1, u0, u1, face, side=-1):
    """Ejection port on a flat side: its frame, and the bolt behind it. Returns the cutter for the receiver."""
    if k.hi:
        fr = k.box("port_frame", f0 - 3, f1 + 3, u0 - 3, u1 + 3, 1.2, "metal", left=side * (face - 0.2), r=5, ch=0.4)
        k.cut(fr, [k.box("c", f0, f1, u0, u1, 6, None, left=side * face, r=3.5)])
        k.box("extractor", f0 + 6, f1 - 20, (u0 + u1) / 2 + 2, (u0 + u1) / 2 + 5, 1.2, "steel", left=side * 9.3, ch=0.4)
    k.lathe("bolt_carrier", [(f0 - 2, 10.4), (f1 + 2, 10.4)], "steel", (u0 + u1) / 2, segs=(32, 16))
    return k.box("c", f0, f1, u0, u1, 9, None, left=side * face, r=3.5)


def brake(k, f0, f1, r, slots, bore=4.2, mat="metal", side=False):
    """Muzzle device: a tube open at the front, with slots all round or, with side=True, ports to the sides."""
    m = k.lathe("muzzle_device", [(f0, r - 1.6), (f0 + 1.4, r), (f1 - 3, r), (f1, r - 1.6), (f1, bore + 1.2), (f1 - 2, bore), (f0 + 10, bore), (f0 + 10, 0)], mat, BORE,
                segs=(48, 26), smooth=28)
    n = slots
    if side:
        w = (f1 - f0 - 14) / n
        for i in range(n):
            a = f0 + 9 + i * w
            k.cut(m, [k.box("c", a, a + w * 0.58, BORE - r * 0.55, BORE + r * 0.55, r + 5, None, r=2)])
    elif k.hi:
        k.cut(m, [k.sweep("c", [(f0 + 9, BORE + 8 * math.sin(a), 8 * math.cos(a)), (f1 - 7, BORE + 8 * math.sin(a), 8 * math.cos(a))],
                          [(-5, -1.6), (5, -1.6), (5, 1.6), (-5, 1.6)], None, up=(0, -math.cos(a), math.sin(a))) for a in (2 * math.pi * (i + 0.5) / n for i in range(n))])
    k.lathe("bore_dark", [(f0 + 9, bore + 0.4), (f1 - 5, bore + 0.4)], "black", BORE, segs=(24, 12))


def tube_scope(k, back, front, tube, bell, eye, turret, mounts, base, node="optic"):
    """Telescope on the sight line, all on one node so it comes off. back and front are its ends, turret and mounts places along
    it, base the top of the rail it is clamped to. The lenses go on lens_front and lens_rear at front - 14 and back + 9.5."""
    prof = [(back, eye - 0.8), (back + 2, eye)]
    if k.hi:
        for i in range(4):
            a = back + 14 + i * 5
            prof += [(a, eye), (a + 0.7, eye - 1.4), (a + 2.4, eye - 1.4), (a + 3.1, eye)]
    b0 = front - max(44, (bell - tube) * 4.2)
    prof += [(back + 38, eye), (back + 50, tube), (b0, tube), (b0 + 20, bell - 0.8), (b0 + 24, bell), (front - 2, bell), (front, bell - 0.8)]
    t = k.lathe("scope_tube", prof, "metal", SIGHT, node=node, segs=(64, 30), smooth=25)
    k.cut(t, [k.lathe("c", [(front - 14, bell - 3.4), (front + 4, bell - 3.4)], None, SIGHT, segs=(64, 30)),
              k.lathe("c", [(back - 10, eye - 4.4), (back + 9, eye - 4.4)], None, SIGHT, segs=(64, 30))])
    rf, rr = bell - 3.5, eye - 4.5
    k.lathe("scope_glass_front", [(front - 14.5, rf), (front - 13, rf), (front - 10.5, rf / 2), (front - 10, 0)], "glass", SIGHT, node="lens_front", segs=(48, 30), smooth=80)
    k.lathe("scope_glass_rear", [(back + 9.5, rr), (back + 8, rr), (back + 6.6, rr / 2), (back + 6.2, 0)], "glass", SIGHT, node="lens_rear", segs=(48, 30), smooth=80)
    h = tube + 1.2
    k.prism("turret_block", [(turret - 17, SIGHT - h, 4), (turret + 17, SIGHT - h, 4), (turret + 17, SIGHT + h, 6), (turret - 17, SIGHT + h, 6)], h, "metal", node, ch=3.0, segs=3)
    for n, d, u, l in (("top", (0, 1, 0), SIGHT + h - 1, 0), ("right", (0, 0, -1), SIGHT, 1 - h), ("left", (0, 0, 1), SIGHT, h - 1)):
        tall = 13 if n != "left" else 8
        c = k.lathe(f"turret_{n}", [(-1, 9), (2, 9), (2.4, 8), (tall - 1, 8), (tall, 7)], "metal", u, l, node, (36, 18), d=d, at=turret, smooth=25)
        if k.hi:
            k.cut(c, [k.lathe("c", [(3, 0.7), (tall + 2, 0.7)], None, u + (8.3 * math.sin(a) if d[1] == 0 else 0), l + (8.3 * math.sin(a) if d[1] else 0), segs=(8, 8), d=d,
                              at=turret + 8.3 * math.cos(a)) for a in (2 * math.pi * i / 22 for i in range(22))])
    for i, f in enumerate(mounts):                                          # rings on feet
        k.lathe(f"scope_ring{i}", [(f - 8, tube), (f - 8, tube + 3.4), (f - 7, tube + 4.2), (f + 7, tube + 4.2), (f + 8, tube + 3.4), (f + 8, tube)], "metal", SIGHT, node=node,
                segs=(56, 26), smooth=25)
        k.prism(f"scope_foot{i}", [(f - 13, base - 1, 1), (f + 13, base - 1, 1), (f + 13, base + 8, 2), (f + 7.5, base + 13, 3), (f + 7.5, SIGHT - tube - 1), (f - 7.5, SIGHT - tube - 1),
                                   (f - 7.5, base + 13, 3), (f - 13, base + 8, 2)], 12.4, "metal", node, ch=1.4)
        k.box(f"scope_clamp{i}", f - 9, f + 9, base - 7, base + 5, 2.4, "metal", node, left=-12.6, ch=1.0, r=2)
        k.lathe(f"scope_screw{i}", [(-1, 6.2), (4, 6.2), (4.8, 5.4)], "steel", base + 1, -14.4, node, (32, 14), d=(0, 0, -1), at=f, smooth=25)
        if k.hi:
            k.cut(k.parts[-1], [k.box("c", f - 0.9, f + 0.9, base - 8, base + 10, 1.4, None, left=-19.4)])
            for s in (-1, 1):
                k.lathe(f"ring_screw{i}{s}", [(-2, 2.2), (1.2, 2.2), (1.6, 1.8)], "steel", SIGHT + 4, s * (tube + 4), node, (16, 8), d=(0, 0, s), at=f)


def window_sight(k, f0, f1, base, node="optic", mat="metal"):
    """Small open sight with one tilted lens in a hooded frame. The lens goes on lens_front."""
    k.prism("dot_mount", [(f0 - 4, base - 1, 1), (f1 + 4, base - 1, 1), (f1 + 4, base + 5, 2), (f1 - 3, 149, 3), (f0 + 3, 149, 3), (f0 - 4, base + 5, 2)], 12.4, mat, node, ch=1.4)
    k.cut(k.parts[-1], [k.box("c", f0 + 12, f1 - 12, base + 8, 141, 30, None, r=4)])
    k.prism("dot_body", [(f0, 147, 3), (f1, 147, 3), (f1, 160, 2), (f0 + 26, 162, 3), (f0, 159, 4)], 16.5, mat, node, ch=1.8, segs=3)
    fr = k.prism("dot_frame", [(f1 - 25, 157), (f1, 157), (f1 - 1, 208, 5), (f1 - 17, 208, 5)], 19.5, mat, node, ch=2.2, segs=3)
    k.cut(fr, [k.box("c", f1 - 60, f1 + 30, 162.5, 202.5, 15.2, None, r=0)])
    k.box("dot_glass", f1 - 12, f1 - 10.4, 161.5, 203.5, 15.8, "glass", "lens_front")
    for s in (-1, 1):
        k.pin(f"dot_screw{s}", f0 + 14, 153, s, 3.0, 16.5, 1.2, node=node, slot=True)
    k.box("dot_clamp", f0 + 14, f1 - 14, base - 7, base + 5, 2.4, mat, node, left=-12.6, ch=1.0, r=2)
    k.lathe("dot_knob", [(-1, 6.6), (4.6, 6.6), (5.4, 5.8)], "steel", base + 1, -14.4, node, (32, 14), d=(0, 0, -1), at=(f0 + f1) / 2, smooth=25)
    for i in range(k.seg(3, 0)):
        k.box(f"dot_button{i}", f0 + 23 + i * 7.5, f0 + 28.4 + i * 7.5, 150.5, 156, 1.6, "rubber", node, left=16.6, ch=0.6, r=1.5)


def box_magazine(k, top, foot, depth, half, mat, ribs, lean=0.0, base="polymer", across=False):
    """Straight magazine on the magazine node: top and foot heights, depth fore and aft, lean forward per mm down."""
    F = 108
    at = lambda f, u: (F + f + (top - u) * lean, u)                         # noqa: E731
    d = depth / 2
    k.prism("mag_body", [(*at(-d, top),), (*at(d, top),), (*at(d, foot),), (*at(-d, foot),)], half, mat, "magazine", ch=2.0, segs=3)
    for sd in (-1, 1):
        for i in range(ribs):
            if across:
                u = foot + 16 + i * (top - foot - 62) / max(1, ribs - 1)
                k.prism(f"mag_rib{sd}_{i}", [(*at(-d + 5, u), 1.5), (*at(d - 5, u), 1.5), (*at(d - 5, u + 4.4), 1.5), (*at(-d + 5, u + 4.4), 1.5)], 1.6, mat, "magazine", left=sd * half, ch=0.9)
            else:
                f = -d + depth * (i + 1) / (ribs + 1)
                k.prism(f"mag_rib{sd}_{i}", [(*at(f - 2.4, foot + 10), 1.5), (*at(f + 2.4, foot + 10), 1.5), (*at(f + 2.4, top - 40), 1.5), (*at(f - 2.4, top - 40), 1.5)], 1.6, mat, "magazine",
                        left=sd * half, ch=0.9)
    # The top round, seen when the magazine is out.
    r, a = min(5.4, half * 0.45), depth * 0.42
    k.lathe("mag_top_round", [(-a, 0), (-a, r), (a * 0.35, r), (a * 0.5, r * 0.68), (a * 0.68, r * 0.66), (a, 0)], "brass", top + r * 0.5, 0, "magazine", (20, 10), at=F, smooth=35)
    k.prism("mag_base", [(*at(-d - 3, foot - 7), 2), (*at(d + 4, foot - 7), 2), (*at(d + 4, foot + 3), 2), (*at(-d - 3, foot + 3), 2)], half + 2.6, base, "magazine", ch=1.4)
