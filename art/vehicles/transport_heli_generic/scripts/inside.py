"""Inside of the transport helicopter: hold with folded seats, lamps at the ramp and the side doors, door guns and the cockpit. Nothing in the hold comes nearer than 1.1 m to its middle."""
import math

import hull as HU
from vehicle_lib import rounded

SIDES = (("l", 1), ("r", -1))


def build(v, SPEC):
    v.zone = "int"
    H = SPEC["hold"]
    hold(v, H, SPEC["gunWindow"], SPEC["sideDoor"])
    guns(v, SPEC["doorGun"])
    first = len(v.parts)
    cockpit(v)
    HU.forward(v, first)
    v.zone = "ext"


def hold(v, H, GW, D):
    F, C, f0, f1 = H["floor"], H["ceiling"], H["hinge"], H["front"]
    m, L = (f0 + f1) / 2, f1 - f0
    slab = lambda u0, u1, w: v.slice(v.hull([(f, u, q * w) for f in (f0 + .005, f1 - .005) for u in (u0, u1) for q in (1, -1)]), cuts)          # noqa: E731
    cuts = (3.0, 1.0, -1.0, -3.0)
    v.part("floor", slab(F - .04, F, 1.32), colour="floor", bevel=0)
    for q in (.36, -.36):                                                                  # non-slip lanes and cargo rings set into the floor
        v.box(f"floor_lane_{q}", (m, F + .001, q * 1.7), (L - .3, .004, .34), colour="dark", bevel=0)
        for i in range(9):
            v.ring(f"floor_ring_{q}{i}", (f0 + .7 + i * 1.08, F + .002, q), .045, .007, "up", "body", "steel", 14, 5)
    v.part("ceiling", slab(C - .016, C, 1.30), colour="interior", bevel=0)
    v.box("bulkhead_l", (f1 - .012, (F + C) / 2, .83), (.024, C - F, .98), colour="interior", bevel=0)
    v.box("bulkhead_r", (f1 - .012, (F + C) / 2, -.83), (.024, C - F, .98), colour="interior", bevel=0)
    v.box("bulkhead_top", (f1 - .012, 2.675, 0), (.024, .19, .70), colour="interior", bevel=0)
    for k, s in SIDES:
        lining = v.hull([(f, u, s * l) for f in (f0, f1) for u in (F, C) for l in (1.303, 1.322)])
        holes = [rounded([(f - .26, 1.96), (f + .26, 1.96), (f + .26, 2.44), (f - .26, 2.44)], .10, 4) for f in HU.REAR_WINDOWS]
        holes += [rounded(HU.outline(GW), .10, 4), rounded(HU.outline(D), .06, 3)]
        v.part(f"lining_{k}", v.slice(v.boolean(lining, [v.prism(h, lambda f, u: (f, u, s * 1.28), lambda f, u: (f, u, s * 1.35)) for h in holes]), (2.75, -.25, -2.42), False), colour="interior", bevel=0)
        for i, h in enumerate(holes[:2]):
            v.pipe(f"window_rim_{k}{i}", [(f, u, s * 1.300) for f, u in h], .013, colour="rubber", segs=6, closed=True)
        for i, f in enumerate((-4.72, -3.525, -2.45, -1.25, -.08, 2.58, 3.22, 4.78)):                              # frames of the hull, flat against the lining
            v.box(f"rib_{k}{i}", (f, (F + C) / 2, s * 1.285), (.07, C - F - .02, .045), colour="interior", bevel=.008)
        v.pipe(f"duct_{k}", [(f, C - .075, s * 1.225) for f in (f0 + .1, *reversed(cuts), f1 - .06)], .055, colour="webbing", segs=12)
        for i in range(3):                                                                  # cables end in the frames beside the openings
            for j, (a, b) in enumerate(((f0 + .1, D["fwd"][0] - .10), (D["fwd"][1] + .10, GW["fwd"][0] - .10))):
                v.pipe(f"cable_{k}{i}{j}", [(a, C - .16 - i * .028, s * 1.285), (b, C - .16 - i * .028, s * 1.285)], .010, colour="dark", segs=6)
        for i in range(8):                                                                  # seats folded up against the wall
            f = -4.36 + i * .56
            v.pipe(f"seat_frame_{k}{i}", [(f - .21, 1.02, s * 1.265), (f - .21, 1.88, s * 1.275), (f + .21, 1.88, s * 1.275), (f + .21, 1.02, s * 1.265)], .014, colour="dark", segs=8, closed=True)
            v.box(f"seat_back_{k}{i}", (f, 1.60, s * 1.262), (.40, .50, .018), colour="fabric", bevel=.006)
            v.box(f"seat_pan_{k}{i}", (f, 1.21, s * 1.225), (.40, .40, .035), colour="fabric", bevel=.012)
            v.pipe(f"seat_pan_bar_{k}{i}", [(f - .20, 1.03, s * 1.205), (f - .20, 1.40, s * 1.205), (f + .20, 1.40, s * 1.205), (f + .20, 1.03, s * 1.205)], .011, colour="dark", segs=6)
            for q in (-.09, .09):
                v.box(f"seat_belt_{k}{i}{q}", (f + q, 1.62, s * 1.248), (.040, .46, .008), colour="webbing", bevel=0)
        for i in range(7):
            v.box(f"hold_lamp_rim_{k}{i}", (-4.3 + i * 1.45, C - .0225, s * .86), (.42, .013, .125), colour="dark", bevel=.004)
            v.box(f"hold_lamp_{k}{i}", (-4.3 + i * 1.45, C - .025, s * .86), (.34, .022, .07), colour="lamp", bevel=.006)
        v.pipe(f"hand_rail_{k}", [(f, C - .035, s * .62) for f in (f0 + .15, *reversed(cuts), f1 - .10)], .015, colour="interior", segs=8)
    # lamp box beside the ramp, on the left as one looks out
    v.box("ramp_lamp_box", (-4.72, 2.20, 1.262), (.13, .36, .055), colour="dark", bevel=.012)
    for n, u in (("red", 2.28), ("green", 2.12)):
        v.turned(f"ramp_lamp_{n}", (-4.72, u, 1.236), [(0, .024), (.035, .018), (.046, 0), (0, 0)], (0, 0, -1), colour=n, segs=20)
    for k, s in SIDES:                                                                      # the same two lamps ahead of each side door: red, then green to go
        v.box(f"side_lamp_box_{k}", (2.90, 2.12, s * 1.275), (.13, .36, .055), colour="dark", bevel=.012)
        for n, u in (("red", 2.20), ("green", 2.04)):
            v.turned(f"side_lamp_{n}_{k}", (2.90, u, s * 1.249), [(0, .024), (.035, .018), (.046, 0), (0, 0)], (0, 0, -s), colour=n, segs=20)
    v.box("ramp_switch_box", (-4.72, 1.80, 1.258), (.12, .18, .06), colour="strip", bevel=.01)
    v.box("extinguisher_bracket", (4.55, 1.10, -1.26), (.10, .30, .05), colour="dark", bevel=.006)
    v.cyl("extinguisher", (4.55, .93, -1.19), (4.55, 1.32, -1.19), .055, colour="red", segs=18, bevel=.02)
    v.box("aid_box", (4.965, 1.75, .82), (.05, .26, .34), colour="green", bevel=.012)                     # first aid: white cross on green
    v.box("aid_cross_a", (4.938, 1.75, .82), (.004, .16, .05), colour="lamp", bevel=0)
    v.box("aid_cross_b", (4.938, 1.75, .82), (.004, .05, .16), colour="lamp", bevel=0)


def guns(v, g):
    """A machine gun on a swinging post in each door. At rest it points straight out."""
    f, u, l = g["pivot"]
    for k, s in SIDES:
        Y, T = f"gun_{k}_yaw", f"gun_{k}_pitch"
        P = lambda out, up=0.0, fw=0.0, s=s: (f + fw, u + up, s * (l + out))                  # noqa: E731
        v.box(f"gun_sill_{k}", (f, 1.475, s * 1.42), (.30, .035, .22), colour="steel", bevel=.008)
        for q in (-.11, .11):                                                               # gussets from the plate's outer edge back to the hull
            v.part(f"gun_bracket_{k}{q}", v.hull([(f + q + w, a, s * b) for w in (-.012, .012) for a, b in ((1.462, 1.42), (1.462, 1.525), (1.445, 1.525), (1.24, 1.455), (1.24, 1.42))]), colour="dark", bevel=.003)
        v.cyl(f"gun_leg_{k}", (f, .72, s * 1.29), (f, 1.47, s * 1.33), .030, colour="steel", segs=14)
        v.box(f"gun_foot_{k}", (f, .73, s * 1.27), (.16, .02, .09), colour="dark", bevel=.004)
        v.cyl(f"gun_socket_{k}", (f, 1.48, s * l), (f, 1.60, s * l), .050, "body", "dark", 20)
        v.cyl(f"gun_post_{k}", (f, 1.58, s * l), (f, u - .185, s * l), .034, Y, "steel", 16)
        for q in (1, -1):
            v.part(f"gun_fork_{k}{q}", v.hull([(f + q * a, u + b, s * (l + c)) for a in (.058, .076) for b, c in ((-.215, -.034), (-.215, .034), (.03, -.03), (.03, .03))]), Y, "dark", .005)
        v.box(f"gun_fork_base_{k}", (f, u - .205, s * l), (.17, .03, .066), Y, "dark", .006)
        v.cyl(f"gun_pin_{k}", (f - .085, u, s * l), (f + .085, u, s * l), .016, T, "steel", 12)
        v.box(f"gun_receiver_{k}", P(-.06), (.085, .13, .46), T, "dark", .010)
        v.box(f"gun_cover_{k}", P(-.03, .080), (.075, .035, .30), T, "dark", .008)
        v.cyl(f"gun_jacket_{k}", P(.16), P(.56), .030, T, "dark", 16)
        v.cyl(f"gun_barrel_{k}", P(.55), P(.96), .015, T, "steel", 14)
        v.turned(f"gun_flash_{k}", P(.93), [(.016, 0), (.026, .02), (.028, .12), (.012, .12), (.012, .02)], (0, 0, s), T, "dark", 16, closed=True)
        v.cyl(f"gun_gas_{k}", P(.14, -.045), P(.52, -.045), .012, T, "steel", 10)
        for q in (1, -1):                                                                   # two upright grips at the back
            v.cyl(f"gun_grip_{k}{q}", P(-.36, -.06, q * .055), P(-.36, .07, q * .055), .017, T, "rubber", 12)
            v.cyl(f"gun_grip_arm_{k}{q}", P(-.28, 0, q * .03), P(-.36, 0, q * .055), .010, T, "steel", 8)
        v.box(f"gun_box_{k}", P(-.04, -.10, .16), (.17, .20, .24), T, "paint", .012)
        v.box(f"gun_box_lid_{k}", P(-.04, .008, .16), (.18, .02, .25), T, "paint", .006)
        v.box(f"gun_box_latch_{k}", P(.085, -.02, .16), (.05, .06, .012), T, "steel", .003)
        v.box(f"gun_box_arm_{k}", P(-.04, -.055, .06), (.08, .03, .12), T, "dark", .005)
        v.part(f"gun_belt_{k}", v.hull([P(a, b, c) for a in (-.155, -.055) for b, c in ((.02, .10), (.05, .035), (.00, .13))]), T, "steel", 0)
        v.pipe(f"gun_sight_{k}", [P(.02, .10, 0), P(.02, .15, 0)], .006, T, "steel", 6)
        v.ring(f"gun_sight_ring_{k}", P(.02, .175, 0), .028, .004, "left", T, "steel", 18, 6)
        v.box(f"gun_post_front_{k}", P(.52, .055), (.010, .055, .012), T, "steel", .002)


def cockpit(v):
    v.box("cab_floor", (3.45, .985, 0), (1.62, .03, 2.02), colour="floor", bevel=0)
    v.box("cab_step", (2.60, .85, 0), (.04, .27, .72), colour="interior", bevel=.004)
    v.box("cab_back", (2.615, 1.7, .86), (.02, 1.9, .95), colour="interior", bevel=0)
    v.box("cab_back_r", (2.615, 1.7, -.86), (.02, 1.9, .95), colour="interior", bevel=0)
    for k, s in SIDES:
        l = s * .48
        v.part(f"cab_seat_shell_{k}", v.hull([(f, u, l + q * .205) for q in (1, -1) for f, u in ((3.78, 1.345), (3.79, 1.370), (3.24, 1.33), (3.26, 1.370))]), colour="dark", bevel=.012)
        v.part(f"cab_seat_shell_back_{k}", v.hull([(f, u, l + q * .23) for q in (1, -1) for f, u in ((3.29, 1.35), (3.23, 1.35), (3.07, 2.06), (3.13, 2.07))]), colour="dark", bevel=.015)
        v.box(f"cab_seat_pan_{k}", (3.56, 1.392, l), (.42, .06, .40), colour="webbing", bevel=.025, rot=(0, 3, 0))
        v.box(f"cab_seat_back_{k}", (3.24, 1.76, l), (.08, .62, .40), colour="webbing", bevel=.03, rot=(0, 13, 0))
        v.box(f"cab_seat_head_{k}", (3.11, 2.17, l), (.08, .18, .24), colour="dark", bevel=.03, rot=(0, 13, 0))
        v.box(f"cab_seat_post_{k}", (3.42, 1.17, l), (.34, .36, .26), colour="dark", bevel=.02)
        for q in (-.10, .10):
            v.box(f"cab_belt_{k}{q}", (3.30, 1.78, l + q), (.012, .54, .045), colour="webbing", bevel=0, rot=(0, 13, 0))
        v.pipe(f"stick_{k}", [(3.98, 1.00, l), (3.99, 1.28, l), (3.93, 1.46, l), (3.93, 1.60, l)], .016, segs=8)
        v.cyl(f"stick_grip_{k}", (3.93, 1.56, l), (3.915, 1.69, l), .021, colour="rubber", segs=12)
        v.pipe(f"lever_{k}", [(3.28, 1.10, l + .29), (3.66, 1.44, l + .29)], .017, segs=8)
        for q in (-.10, .10):
            v.box(f"pedal_{k}{q}", (4.40, 1.14, l + q), (.03, .14, .09), colour="steel", bevel=.006, rot=(0, 25, 0))
        for i in range(2):                                                                  # two screens in front of each seat
            c = l + (i - .5) * .27
            v.box(f"screen_frame_{k}{i}", (4.293, 1.64, c), (.03, .23, .25), colour="dark", bevel=.006, rot=(0, 12, 0))
            v.box(f"screen_{k}{i}", (4.277, 1.64, c), (.008, .18, .20), colour="screen", bevel=0, rot=(0, 12, 0))
    v.part("dash", v.hull([(f, u, q * l) for q in (1, -1) for f, u, l in ((4.30, 1.50, .86), (4.33, 1.79, .84), (4.60, 1.80, .72), (4.62, 1.45, .72), (4.42, 1.30, .74))]), colour="interior", bevel=.012)
    hood = [(4.66, 1.79), (4.33, 1.735), (4.235, 1.735), (4.215, 1.755), (4.215, 1.785), (4.235, 1.805), (4.30, 1.822), (4.66, 1.835)]
    v.part("dash_hood", v.loft([[(f, u - d, l * (1 - .20 * max(0, f - 4.3) / .36)) for f, u in hood] for l, d in ((.90, .05), (.84, .012), (.70, 0), (-.70, 0), (-.84, .012), (-.90, .05))]), colour="dark", bevel=0, smooth=50)
    for q in (1, -1):
        v.part(f"dash_cheek_{q}", v.hull([(f, u, q * l) for f, u in ((4.24, 1.74), (4.27, 1.48), (4.45, 1.48), (4.45, 1.74)) for l in (.83, .87)]), colour="dark", bevel=.006)
    v.part("console", v.hull([(f, u, q * .15) for q in (1, -1) for f, u in ((4.40, 1.0), (4.36, 1.48), (4.18, 1.44), (3.30, 1.34), (3.24, 1.0))]), colour="interior", bevel=.012)
    for i in range(6):
        v.box(f"console_panel_{i}", (4.08 - i * .135, 1.440 - i * .0153, 0), (.115, .012, .25), colour="dark", bevel=.003, rot=(0, 6.5, 0))
    for i, q in enumerate((.07, 0, -.07)):
        v.box(f"throttle_{i}", (4.02, 1.49, q), (.02, .10, .02), colour="lamp" if i else "red", bevel=.004)
    v.box("overhead", (3.20, 2.655, 0), (.56, .06, .46), colour="dark", bevel=.012, rot=(0, -5, 0))
