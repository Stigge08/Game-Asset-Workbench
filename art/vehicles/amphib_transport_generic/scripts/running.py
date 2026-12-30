"""Wheels on telescopic struts that also pull them up into the hull, with a hydraulic motor in each hub."""
import wheels as WL


def corners(spec):
    W = spec["wheel"]
    return {"fl": (W["front"], 1), "fr": (W["front"], -1), "rl": (W["rear"], 1), "rr": (W["rear"], -1)}


def rig(v, spec):
    W, out = spec["wheel"], []
    R = W["radius"]
    for k, (f, s) in corners(spec).items():
        v.bone(f"upright_{k}", (f, R, s * W["kingpinLeft"]))
        v.bone(f"wheel_{k}", (f, R, s * W["left"]), f"upright_{k}")
        for t in ("tyre", "flat"):
            v.bone(f"wheel_{k}_{t}", (f, R, s * W["left"]), f"wheel_{k}")
        out.append({"name": k, "wheel": f"wheel_{k}", "upright": f"upright_{k}", "side": s, "steer": True, "steerSign": 1 if k[0] == "f" else -1, "drive": True, "handbrake": k[0] == "r",
                    "centre": [s * W["left"], R, f], "radius": R, "width": W["width"], "tyre": f"wheel_{k}_tyre", "flat": f"wheel_{k}_flat", "flatRadius": round(R * .775, 3), "rimRadius": round(W["rimRadius"] + .012, 3)})
    return out


def build(v, spec):
    W = spec["wheel"]
    R, TW, K, C = W["radius"], W["width"], W["kingpinLeft"], W["left"]
    for k, (f, s) in corners(spec).items():
        U, B = f"upright_{k}", f"wheel_{k}"
        WL.wheel(v, B, (f, R, s * C), B, s, R, TW, W["rimRadius"], f"{B}_tyre")
        WL.flat_tyre(v, B, (f, R, s * C), f"{B}_flat", s, R, TW, W["rimRadius"])
        L = lambda a, u, l: (f + a, u, s * l)                                                # noqa: E731
        # strut: the tube is fixed in the hull, the leg slides in it and turns to steer
        v.turned(f"strut_tube_{k}", L(0, 1.20, K), [(.046, 0), (.066, 0), (.066, .04), (.056, .055), (.056, .60), (.046, .60)], (0, 1, 0), colour="paint", segs=18, closed=True)
        for i, u in enumerate((1.34, 1.66)):
            v.box(f"strut_clamp_{k}{i}", L(0, u, K - .085), (.20, .07, .075), colour="steel", bevel=.010)
            v.bolts(f"strut_clamp_bolts_{k}{i}", [(L(a, u, K - .0475), (0, 0, s)) for a in (-.08, .08)], .011, .010, segs=6)
        v.cyl(f"leg_rod_{k}", L(0, .72, K), L(0, 1.33, K), .041, U, "steel", 16)
        v.turned(f"leg_foot_{k}", L(0, .46, K), [(0, 0), (.050, 0), (.062, .015), (.062, .25), (.050, .28), (0, .28)], (0, 1, 0), U, "paint", 18)
        v.cyl(f"leg_arm_{k}", L(0, R, K), L(0, R, C - TW * .5 + .06), .085, U, "paint", 18, bevel=.008)
        v.turned(f"hub_motor_{k}", L(0, R, C - TW * .5 - .015), [(0, 0), (.13, 0), (.215, .035), (.225, .06), (.225, .185), (0, .185)], (0, 0, s), U, "dark", 24)
        v.bolts(f"hub_motor_bolts_{k}", [(L(.165 * __import__("math").sin(a), R + .165 * __import__("math").cos(a), C - TW * .5 - .002), (0, 0, -s)) for a in (6.28318 * i / 8 for i in range(8))], .010, .010, U, "steel", 6)
        v.turned(f"hub_cover_{k}", L(0, R, C - TW * .40), [(.20, 0), (W["rimRadius"] - .012, 0), (W["rimRadius"] - .012, .012), (.20, .012)], (0, 0, s), U, "dark", 28, closed=True)        # closes the view through the rim
        for i, a in enumerate((-.045, .045)):                                                # oil lines clipped to the leg, up into the tube's collar
            v.pipe(f"leg_hose_{k}{i}", [L(a * 3.2, R + .10, C - TW * .5 - .012), L(a * 2.6, R + .115, K + .070), L(a * 1.2, R + .085, K + .045)], .010, U, "rubber", 6)
