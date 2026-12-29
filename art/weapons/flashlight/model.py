"""Flashlight: a short lamp with a clamp on top, for a gun's barrel or a shoulder strap. Millimetres; the origin is the
face of the clamp that meets what it sits on, forward along the light, up towards the gun. Made with kit.py."""
import math

AX = -19                                                                     # height of the lamp's axis


def build(k):
    k.lathe("body", [(-34, 0), (-34, 9.5), (-32, 11.4), (12, 11.4), (17, 14.6), (33, 14.6), (35, 13.8), (35, 11.6), (30, 11.0)], "body", AX, 0, segs=(56, 20))
    k.lathe("lens", [(29, 0), (29, 11.5), (31.4, 11.5), (32.4, 6), (32.6, 0)], "lens", AX, 0, segs=(40, 16), smooth=60)
    if k.hi:                                                                 # the reflector and the bulb as they show through the glass
        k.lathe("reflector", [(31.0, 10.4), (32.0, 10.4), (32.8, 5), (32.2, 5)], "chrome", AX, 0, segs=(40, 16), closed=True, smooth=60)
        k.lathe("bulb", [(32, 0), (32, 2.6), (33, 2.2), (33.1, 0)], "bulb", AX, 0, segs=(24, 10))
    k.lathe("bezel", [(33, 11.4), (33, 14.9), (36.4, 14.6), (37.4, 13.4), (37.4, 11.6), (33, 11.4)], "steel", AX, 0, segs=(56, 20), closed=True)
    k.lathe("tail", [(-39, 0), (-39, 5.6), (-37.6, 7), (-33.5, 7), (-33.5, 0)], "rubber", AX, 0, segs=(28, 12))
    if k.hi:
        for i in range(7):                                                   # grip rings
            f = -26 + i * 5
            k.lathe(f"groove{i}", [(f, 11.2), (f, 11.9), (f + 2.4, 11.9), (f + 2.4, 11.2)], "body", AX, 0, segs=(56, 20), closed=True)
        for i in range(8):                                                   # cooling slots round the head
            a = 2 * math.pi * i / 8
            k.box(f"slot{i}", 19, 30, AX + 14.55 * math.sin(a) - 1, AX + 14.55 * math.sin(a) + 1, 1, "black", left=14.55 * math.cos(a), ch=0.2)
    # clamp: saddle on the lamp, jaw with its screw
    k.prism("saddle", [(-20, -11), (12, -11), (10, -4, 1), (-18, -4, 1)], 8.5, "metal", ch=0.8)
    k.box("clamp", -18, 10, -5.5, 0, 12, "metal", ch=1.0, r=1.5)
    k.lathe("screw", [(-15.5, 0), (-15.5, 4.6), (-12, 5.2), (-11, 5.2), (-11, 0)], "metal", -3.4, 0, segs=(24, 10), d=(0, 0, 1), at=-4)
    k.box("nut", -8, 0, -6.8, -0.4, 1.8, "metal", left=12.6, ch=0.6)
    if k.hi:
        k.box("screw_slot", -8.4, 0.4, -4.2, -2.6, 0.4, "black", left=-15.4)
