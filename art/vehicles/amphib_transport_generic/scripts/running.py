"""Wheels on carriages that slide on rails in the hull: suspension on land, pulled up in the water, with a hydraulic motor in each hub."""
import math

import wheels as WL


def corners(spec):
    W = spec["wheel"]
    return {"fl": (W["front"], 1), "fr": (W["front"], -1), "rl": (W["rear"], 1), "rr": (W["rear"], -1)}


def rig(v, spec):
    W, out = spec["wheel"], []
    R = W["radius"]
    for k, (f, s) in corners(spec).items():
        v.bone(f"carrier_{k}", (f, R, s * W["kingpinLeft"]))
        v.bone(f"upright_{k}", (f, R, s * W["kingpinLeft"]), f"carrier_{k}")
        v.bone(f"wheel_{k}", (f, R, s * W["left"]), f"upright_{k}")
        for t in () if "wreck" in spec else ("tyre", "flat"):                            # rubber can sink or come off; a wreck has none
            v.bone(f"wheel_{k}_{t}", (f, R, s * W["left"]), f"wheel_{k}")
        out.append({"name": k, "wheel": f"wheel_{k}", "upright": f"upright_{k}", "carrier": f"carrier_{k}", "side": s, "steer": True, "steerSign": 1 if k[0] == "f" else -1, "drive": True, "handbrake": k[0] == "r",
                    "centre": [s * W["left"], R, f], "radius": R, "width": W["width"], **({} if "wreck" in spec else {"tyre": f"wheel_{k}_tyre", "flat": f"wheel_{k}_flat", "flatRadius": round(R * .775, 3), "rimRadius": round(W["rimRadius"] + .012, 3)})})
    return out


def build(v, spec):
    W = spec["wheel"]
    R, TW, K, C = W["radius"], W["width"], W["kingpinLeft"], W["left"]
    for k, (f, s) in corners(spec).items():
        U, B = f"upright_{k}", f"wheel_{k}"
        WL.wheel(v, B, (f, R, s * C), B, s, R, TW, W["rimRadius"], None if "wreck" in spec else f"{B}_tyre")
        if "wreck" not in spec:
            WL.flat_tyre(v, B, (f, R, s * C), f"{B}_flat", s, R, TW, W["rimRadius"])
        L = lambda a, u, l: (f + a, u, s * l)                                                # noqa: E731
        # two rails on the hull; a carriage slides on them and holds the leg, which turns to steer; an oil cylinder above lifts it
        Q = f"carrier_{k}"
        for q in (-1, 1):
            v.box(f"strut_rail_{k}{q}", L(q * .185, 1.17, .986), (.055, 1.18, .036), colour="steel", bevel=.004)
            for u in (.60, 1.68):
                v.box(f"strut_rail_foot_{k}{q}{u}", L(q * .185, u, .976), (.12, .05, .016), colour="paint", bevel=.004)
            v.box(f"carrier_shoe_{k}{q}", L(q * .185, .80, 1.006), (.095, .52, .034), Q, "dark", .006)
        v.part(f"carrier_plate_{k}", v.hull([L(a, u, l) for l in (1.004, 1.026) for a, u in ((-.20, .56), (.20, .56), (.20, .90), (-.20, .90))]), Q, "paint", .005)
        for i, (u, h) in enumerate(((.455, .06), (.80, .07))):                               # ears above and below the leg
            v.part(f"carrier_ear_{k}{i}", v.hull([L(a, u + b, l) for b in (0, h) for a, l in ((-.13, 1.02), (.13, 1.02), (-.055, K + .055), (.055, K + .055))]), Q, "paint", .006)
        v.bolts(f"carrier_bolts_{k}", [(L(a, u, 1.026), (0, 0, s)) for a in (-.16, .16) for u in (.62, .75, .87)], .013, .010, Q, "steel", 6)
        v.turned(f"strut_tube_{k}", L(0, 1.36, 1.035), [(.034, 0), (.050, 0), (.050, .04), (.042, .055), (.042, .43), (.034, .43)], (0, 1, 0), colour="dark", segs=16, closed=True)
        for i, u in enumerate((1.46, 1.70)):
            v.box(f"strut_clamp_{k}{i}", L(0, u, .985), (.15, .06, .040), colour="steel", bevel=.006)
        v.cyl(f"leg_rod_{k}", L(0, .86, 1.035), L(0, 1.49, 1.035), .022, Q, "steel", 12)
        v.turned(f"leg_foot_{k}", L(0, .435, K), [(0, 0), (.042, 0), (.048, .012), (.048, .435), (.040, .447), (0, .447)], (0, 1, 0), U, "steel", 18)
        v.cyl(f"leg_arm_{k}", L(0, R, K), L(0, R, C - TW * .5 + .06), .085, U, "paint", 18, bevel=.008)
        v.turned(f"hub_motor_{k}", L(0, R, C - TW * .5 - .015), [(0, 0), (.13, 0), (.215, .035), (.225, .06), (.225, .185), (0, .185)], (0, 0, s), U, "dark", 24)
        v.bolts(f"hub_motor_bolts_{k}", [(L(.165 * math.sin(a), R + .165 * math.cos(a), C - TW * .5 - .002), (0, 0, -s)) for a in (6.28318 * i / 8 for i in range(8))], .010, .010, U, "steel", 6)
        v.turned(f"hub_cover_{k}", L(0, R, C - TW * .40), [(.20, 0), (W["rimRadius"] - .012, 0), (W["rimRadius"] - .012, .012), (.20, .012)], (0, 0, s), U, "dark", 28, closed=True)        # closes the view through the rim
        for i, a in enumerate((-.045, .045)):                                                # oil lines clipped to the leg, up into the tube's collar
            v.pipe(f"leg_hose_{k}{i}", [L(a * 3.2, R + .10, C - TW * .5 - .012), L(a * 2.6, R + .115, K + .070), L(a * 1.2, R + .085, K + .045)], .010, U, "rubber", 6)
