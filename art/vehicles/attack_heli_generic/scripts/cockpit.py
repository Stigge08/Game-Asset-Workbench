"""Attack helicopter stage 05: both cockpits. Seats, instrument panel, consoles, stick, power lever, pedals and lining.

Screen pictures, dials and lettering are painted later, in the textures.
"""
import math

from vehicle_lib import between, rounded, rect

TILT = math.radians(18)                                                                 # the panel leans back, so it faces the eyes
UP, OUT = (math.sin(TILT), math.cos(TILT)), (-math.cos(TILT), math.sin(TILT))           # (fwd, up) along the panel and out of it


def build(v, SPEC):
    room = {"gunner": (2.745, 3.915, 1.20, 1.94, .436), "pilot": (1.165, 2.475, 1.86, 2.02, .466)}          # rear, front, floor, wall top, half width
    for n, (f, u, _) in SPEC["seats"].items():
        rear, front, fl, wall, hw = room[n]
        # ------------------------------------------------------------ lining
        v.box(f"lining_floor_{n}", ((rear + front) / 2, fl + .003, 0), (front - rear, .006, hw * 2 - .01), colour="tread", bevel=0)
        for q in (1, -1):
            v.box(f"lining_side_{n}{q}", ((rear + front) / 2, (fl + wall) / 2, q * hw), (front - rear, wall - fl, .008), colour="interior", bevel=0)
        v.box(f"lining_front_{n}", (front, (fl + wall) / 2, 0), (.008, wall - fl, hw * 2), colour="interior", bevel=0)

        # ------------------------------------------------------------ seat: cushions in an armoured bucket, harness laid over the back
        v.box(f"seat_pan_{n}", (f + .10, u - .105, 0), (.46, .10, .46), colour="fabric", bevel=.03)
        v.box(f"seat_back_{n}", (f - .235, u + .30, 0), (.10, .78, .46), colour="fabric", bevel=.03, rot=(0, -10, 0))
        v.box(f"seat_back_{n}_pad", (f - .145, u + .13, 0), (.05, .20, .34), colour="fabric", bevel=.02, rot=(0, -10, 0))
        v.box(f"seat_head_{n}", (f - .305, u + .76, 0), (.09, .20, .26), colour="dark", bevel=.03)
        v.box(f"seat_shell_{n}", (f + .08, u - .165, 0), (.48, .03, .49), colour="dark", bevel=.008)
        for q in (1, -1):
            v.part(f"seat_side_{n}{q}", v.prism(rounded([(f - .20, u - .17), (f + .30, u - .17), (f + .30, u - .10), (f - .08, u - .02), (f - .20, u + .16)], .025, 3),
                                               lambda a, b: (a, b, q * .236), lambda a, b: (a, b, q * .250)), colour="dark")
            v.box(f"seat_rail_{n}{q}", (f + .02, (fl + u - .18) / 2, q * .17), (.34, u - .18 - fl, .04), colour="dark", bevel=.006)
            back = lambda h, d: (f - .235 + h * math.sin(math.radians(-10)) + (.05 + d) * math.cos(math.radians(10)), u + .30 + h * math.cos(math.radians(10)) + (.05 + d) * math.sin(math.radians(10)))    # noqa: E731
            hi, lo = back(.375, .0005), back(-.02, .0005)
            v.box(f"seat_strap_{n}{q}", ((hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2, q * .095), (.005, .395, .045), colour="strap", bevel=0, rot=(0, -10, 0))
            v.box(f"seat_strap_tip_{n}{q}", (*back(-.04, -.001), q * .095), (.010, .050, .052), colour="steel", bevel=.002, rot=(0, -10, 0))
            v.box(f"seat_lap_{n}{q}", (f + .11, u - .053, q * .196), (.20, .005, .045), colour="strap", bevel=0, rot=(0, 0, -q * 22))
            v.box(f"seat_lap_tip_{n}{q}", (f + .20, u - .050, q * .160), (.050, .010, .050), colour="steel", bevel=.002, rot=(0, 0, -q * 22))

        # ------------------------------------------------------------ instrument panel on a pedestal
        D = lambda a, b, d=0.0: (f + .80 + UP[0] * b + OUT[0] * (.05 + d), u + .235 + UP[1] * b + OUT[1] * (.05 + d), a)          # noqa: E731  left, up the panel, out of it
        v.box(f"dash_{n}", (f + .80, u + .235, 0), (.10, .33, .72), colour="interior", bevel=.012, rot=(0, 18, 0))
        v.box(f"dash_foot_{n}", (f + .78, (fl + u + .10) / 2, 0), (.10, u + .10 - fl, .13), colour="interior", bevel=.010)
        for q in (1, -1):
            if n == "gunner":                                                              # to the side walls
                v.box(f"dash_mount_{n}{q}", (f + .80, u + .20, q * (.355 + hw) / 2), (.05, .10, hw - .345), colour="dark", bevel=.004)
            else:                                                                          # to the bulkhead in front
                v.box(f"dash_mount_{n}{q}", (2.48, u + .24, q * .26), (.13, .08, .04), colour="dark", bevel=.004)
        if n == "pilot":
            v.part("lining_bulkhead", v.hull([(a, b, q * w) for a in (2.532, 2.545) for b, w in ((2.03, .515), (2.72, .430)) for q in (1, -1)]), colour="interior", bevel=0)
            v.box("lining_ledge", (2.505, 2.032, 0), (.080, .040, .960), colour="interior", bevel=0)
        v.box(f"dash_hood_{n}", (f + .77, u + .43, 0), (.26, .024, .76), colour="dark", bevel=.010)
        for q in (1, -1):
            v.part(f"dash_hood_side_{n}{q}", v.prism([(f + .65, u + .425), (f + .89, u + .425), (f + .89, u + .33), (f + .80, u + .33)], lambda a, b: (a, b, q * .362), lambda a, b: (a, b, q * .376)), colour="dark")
            v.sheet(f"dash_bezel_{n}{q}", rounded(rect(q * .185 - .130, -.115, q * .185 + .130, .125), .012, 2), lambda a, b: D(a, b, .014), (-OUT[0], -OUT[1], 0), .014, colour="dark",
                    holes=[rect(q * .185 - .098, -.078, q * .185 + .098, .092)], bevel=.003)
            v.box(f"screen_{n}{q}", D(q * .185, .007, .003), (.006, .172, .198), colour="lens", rot=(0, 18, 0), bevel=0)
            for i, a in enumerate(between((q * .185 - .098,), (q * .185 + .098,), 6, .008)):
                for b in (-.097, .108):
                    v.box(f"dash_key_{n}{q}{i}{b}", D(a[0], b, .016), (.006, .014, .020), colour="rubber", rot=(0, 18, 0), bevel=0)
        for i, b in enumerate((.075, -.012)):                                              # standby dials between the screens
            v.turned(f"dash_dial_{n}{i}", D(0, b, 0), [(.040, 0), (.040, .010), (.033, .013), (.031, .005), (0, .005)], (OUT[0], OUT[1], 0), colour="dark", segs=20)
            v.turned(f"dash_dial_face_{n}{i}", D(0, b, .0055), [(.031, 0), (0, .0006)], (OUT[0], OUT[1], 0), colour="lens", segs=16)
        v.box(f"dash_master_{n}", D(0, -.085, .004), (.010, .026, .044), colour="red", rot=(0, 18, 0), bevel=.003)

        # ------------------------------------------------------------ consoles: closed to the floor, with switch plates
        top = u + .07
        for q in (1, -1):
            v.box(f"console_{n}{q}", (f + .15, u + .02, q * .36), (.80, .10, .13), colour="interior", bevel=.010)
            v.box(f"console_skirt_{n}{q}", (f + .15, (fl + u - .03) / 2, q * .372), (.74, u - .03 - fl, .10), colour="interior", bevel=.004)
        plate = lambda k, a, L: v.box(f"console_plate_{n}_{k}", (f + a, top + .003, .36 * (1 if k[0] == "l" else -1)), (L, .008, .110), colour="dark", bevel=.002)          # noqa: E731
        plate("r0", .43, .18), plate("r1", .22, .20), plate("r2", -.02, .22), plate("l0", .47, .10), plate("l1", .03, .22)
        for i in range(4):                                                                 # right: keypad, knobs, guarded switches
            for j in range(3):
                v.box(f"console_key_{n}{i}{j}", (f + .37 + i * .040, top + .011, -.36 + (j - 1) * .032), (.026, .010, .022), colour="rubber", bevel=0)
        knob = lambda k, a, l, r: v.turned(f"console_knob_{n}_{k}", (f + a, top + .006, l), [(r * 1.25, 0), (r, .004), (r * .88, .020), (0, .021)], (0, 1, 0), colour="rubber", segs=10)          # noqa: E731
        for i, (a, l, r) in enumerate(((.17, -.385, .015), (.17, -.335, .015), (.26, -.36, .020), (-.08, -.385, .012), (-.08, -.335, .012))):
            knob(f"r{i}", a, l, r)
        for i in range(4):
            v.box(f"console_switch_{n}{i}", (f + .015 + (i % 2) * .05, top + .016, -.385 + (i // 2) * .05), (.008, .022, .008), colour="steel" if i else "red", rot=(0, 14 if i % 2 else -14, 0), bevel=0)
        for i in range(3):
            v.box(f"console_switch_l{n}{i}", (f + .47, top + .016, .325 + i * .035), (.008, .022, .008), colour="steel", rot=(0, 14 if i % 2 else -14, 0), bevel=0)
        knob("l0", .08, .36, .018), knob("l1", -.02, .36, .014)

        # power lever: a slot in the console and a round bar for the left hand
        gx, gu = f + .315, top + .068
        v.box(f"lever_slot_{n}", (f + .30, top + .003, .36), (.20, .008, .050), colour="rubber", bevel=.002)
        v.part(f"lever_arm_{n}", v.hull([(a, b, .36 + l) for a, b, w in ((gx - .035, top, .010), (gx - .010, top, .010), (gx - .010, gu, .008), (gx + .010, gu, .008)) for l in (w, -w)]), colour="dark", bevel=.002)
        v.turned(f"lever_grip_{n}", (gx, gu, .345), [(0, -.056), (.017, -.053), (.021, -.045), (.021, .045), (.017, .053), (0, .056)], (0, 0, 1), colour="rubber", segs=14)

        # ------------------------------------------------------------ stick: rubber boot, bent tube, shaped grip with trigger and buttons
        v.turned(f"stick_boot_{n}", (f + .44, fl + .006, 0), [(.075, 0), (.072, .010), (.050, .030), (.052, .040), (.034, .058), (.036, .068), (.018, .085)], (0, 1, 0), colour="rubber", segs=16)
        v.pipe(f"stick_tube_{n}", [(f + .44, fl + .07, 0), (f + .435, (fl + u) / 2 + .02, 0), (f + .392, u + .16, 0), (f + .372, u + .25, 0)], .014, colour="dark", segs=9)
        rows = ((.235, .374, .017, .015), (.255, .372, .023, .020), (.290, .367, .019, .017), (.322, .364, .021, .017), (.346, .361, .020, .018), (.358, .357, .026, .023), (.390, .353, .027, .025), (.406, .351, .020, .019))      # height, fwd, half length, half width
        v.part(f"stick_grip_{n}", v.loft([[(f + c + a * math.cos(x), u + h, w * math.sin(x)) for x in [2 * math.pi * i / 12 for i in range(12)]] for h, c, a, w in rows]), colour="rubber", bevel=0, smooth=60)
        v.box(f"stick_trigger_{n}", (f + .386, u + .335, 0), (.012, .034, .010), colour="red", bevel=.003, rot=(0, 12, 0))
        v.cyl(f"stick_hat_{n}", (f + .348, u + .404, .008), (f + .346, u + .415, .008), .007, colour="steel", segs=8)
        v.cyl(f"stick_button_{n}", (f + .333, u + .387, -.010), (f + .323, u + .391, -.010), .006, colour="red", segs=8)

        # ------------------------------------------------------------ pedals under the boots
        for k, leg in SPEC["seating"][n]["legs"].items():
            hf, hu, hl = leg["heel"]
            a = math.radians(leg["toes_up"])
            sole = lambda d, h: (hf + math.cos(a) * d - math.sin(a) * h, hu + math.sin(a) * d + math.cos(a) * h, hl * 1.10)          # noqa: E731
            v.box(f"pedal_{n}_{k}", sole(.165, -.014), (.130, .014, .100), colour="dark", bevel=.004, rot=(0, -leg["toes_up"], 0))
            for i in range(3):
                v.box(f"pedal_rib_{n}_{k}{i}", sole(.125 + i * .040, -.005), (.010, .006, .086), colour="steel", bevel=0, rot=(0, -leg["toes_up"], 0))
            p = sole(.165, -.02)
            v.pipe(f"pedal_arm_{n}_{k}", [p, (p[0] + .03, (p[1] + fl) / 2, p[2]), (p[0] + .02, fl + .015, p[2])], .010, colour="steel", segs=7)
            v.box(f"pedal_track_{n}_{k}", (p[0], fl + .012, p[2]), (.16, .014, .036), colour="dark", bevel=.003)

        # map pocket on the right wall
        if n == "gunner":
            v.box("lining_pocket", (3.72, 1.62, -.420), (.26, .24, .030), colour="fabric", bevel=.008)
            v.box("lining_pocket_strap", (3.72, 1.66, -.402), (.262, .030, .006), colour="strap", bevel=0)
