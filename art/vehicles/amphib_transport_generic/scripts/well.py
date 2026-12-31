"""The passengers' open well: floor, lined sides, eight seats and what hangs on the walls."""
from vehicle_lib import rect, rounded

SIDES = (("l", 1), ("r", -1))


def rig(v, P, S):
    for k, s in SIDES:
        for i, f in enumerate(P["fwd"]):
            v.bone(f"seat_{k}{i + 1}", (f, P["up"], s * P["left"]))
        for i in range(2):                                                                  # where people stand while they wait for the ramp
            v.bone(f"stand_{k}{i + 1}", (2.95 - i * 1.2, S.FL, s * .26))


def build(v, S, P):
    v.zone = "int"
    FL, W = S.FL, S.WH
    v.part("well_floor", v.halve(v.hull([(f, u, l) for f in (S.F0 + .004, S.F1 + .02) for u in (FL - .010, FL) for l in (-W + .004, W - .004)])), colour="floor", bevel=0)
    for i in range(16):                                                                     # raised ribs across the walkway
        v.box(f"floor_rib_{i}", (S.F0 + .22 + i * .205, FL + .004, 0), (.030, .010, .80), colour="steel", bevel=0)
    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        v.box(f"floor_drain_{k}", L((S.F0 + 3.2) / 2, FL + .002, .46), (3.1, .006, .06), colour="dark", bevel=0)
        # lining: three padded panels a side above the seats, and a kick plate below
        for i, (a, b) in enumerate(((-.12, .88), (.92, 1.98), (2.02, 2.86))):
            v.part(f"liner_{k}{i}", v.prism(rounded(rect(a, 1.36, b, 1.93), .04, 2), lambda f, u: L(f, u, W - .002), lambda f, u: L(f, u, W - .030)), colour="interior", bevel=.006)
        v.box(f"kick_{k}", L(1.36, 1.02, W - .012), (2.96, .30, .020), colour="interior", bevel=.004)
        v.pipe(f"well_rail_{k}", [L(-.10, 1.965, W - .035), L(2.88, 1.965, W - .035)], .014, colour="steel", segs=8)
        for i, f in enumerate((-.06, .60, 1.32, 2.04, 2.84)):
            v.cyl(f"well_rail_stub_{k}{i}", L(f, 1.965, W + .002), L(f, 1.965, W - .035), .010, colour="steel", segs=7)
        # seats: canvas over a steel frame hung from the wall, each with a back pad and lap belt
        u, l = P["up"] - .115, P["left"]
        v.pipe(f"bench_front_{k}", [L(P["fwd"][0] - .31, u - .018, l - .235), L(P["fwd"][-1] + .31, u - .018, l - .235)], .016, colour="steel", segs=9)
        v.pipe(f"bench_back_{k}", [L(P["fwd"][0] - .31, u - .010, W - .045), L(P["fwd"][-1] + .31, u - .010, W - .045)], .016, colour="steel", segs=9)
        legs = [P["fwd"][0] - .30] + [(a + b) / 2 for a, b in zip(P["fwd"], P["fwd"][1:])] + [P["fwd"][-1] + .30]
        for i, f in enumerate(legs):
            v.pipe(f"bench_leg_{k}{i}", [L(f, u - .02, l - .235), L(f, FL + .16, l - .16), L(f, FL + .004, l - .10)], .013, colour="steel", segs=8)
            v.cyl(f"bench_foot_{k}{i}", L(f, FL, l - .10), L(f, FL + .012, l - .10), .036, colour="steel", segs=10)
            v.pipe(f"bench_arm_{k}{i}", [L(f, u - .02, l - .235), L(f, u - .02, W - .045)], .012, colour="steel", segs=7)
        for i, f in enumerate(P["fwd"]):
            pad = v.hull([L(f + a, u + b, c) for a in (-.285, .285) for b, c in ((-.020, l - .235), (-.020, W - .05), (.028, l - .215), (.018, W - .06))])
            v.part(f"seat_cushion_{k}{i + 1}", v.round_edges(pad, .014, 2), colour="fabric", bevel=0)
            back = v.hull([L(f + a, b, c) for b, w, c0, c1 in ((u + .06, .26, W - .092, W - .035), (u + .56, .23, W - .078, W - .030)) for a in (-w, w) for c in (c0, c1)])
            v.part(f"seat_back_{k}{i + 1}", v.round_edges(back, .016, 2), colour="fabric", bevel=0)
            for q in (-1, 1):                                                               # lap belt lying open on the pad
                v.box(f"seat_belt_{k}{i + 1}{q}", L(f + q * .165, u + .030, l + .03), (.045, .004, .34), colour="strap", bevel=0, rot=(-s * 1.5, 0, 0))
            v.box(f"seat_buckle_{k}{i + 1}", L(f - .165, u + .036, l - .12), (.055, .012, .05), colour="steel", bevel=.003)
        # under the seats: ammunition boxes, a pump and a fire bottle
        for i, (f, w, h) in enumerate(((.60, .34, .20), (1.32, .34, .20), (2.05, .28, .24))):
            v.box(f"stow_box_{k}{i}", L(f, FL + h / 2 + .004, .77), (w, h, .18), colour="olive", bevel=.008)
            v.box(f"stow_lid_{k}{i}", L(f, FL + h + .002, .77), (w + .012, .022, .19), colour="olive", bevel=.004)
            v.box(f"stow_latch_{k}{i}", L(f, FL + h - .02, .675), (.05, .05, .010), colour="steel", bevel=.002)
    v.turned("fire_bottle", (2.96, 1.00, .86), [(0, 0), (.050, 0), (.058, .015), (.058, .30), (.040, .345), (.018, .36), (.018, .39), (0, .39)], (0, 1, 0), colour="red", segs=16)
    for u in (1.08, 1.24):
        v.box(f"fire_band_{u}", (2.96, u, .875), (.13, .022, .10), colour="dark", bevel=.003)
    v.box("fire_valve", (2.96, 1.405, .86), (.07, .035, .035), colour="dark", bevel=.005)
    v.box("aid_box", (3.0, 1.16, -.88), (.26, .22, .085), colour="olive", bevel=.010)
    v.zone = "ext"
