"""Vehicle stage 06: the cab, detailed for the driver's first-person view."""
import math

import bmesh
from mathutils import Matrix, Vector

import vehicle_lib as VL
from vehicle_lib import rect, rounded, spline


def build(v, X):
    SEATS, SIDES, DOORS, STEER, COLUMN, ROOF, half, grow, WIN = (getattr(X, k) for k in "SEATS SIDES DOORS STEER COLUMN ROOF half grow WIN".split())
    FL = 0.62
    v.zone = "int"

    # ------------------------------------------------------------ floor, roof lining, tunnel
    v.box("cab_floor", (-0.550, 0.605, 0), (1.42, 0.03, 1.02), colour="interior", bevel=0)      # open under the tunnel: the gearbox sits there
    for s in (1, -1):
        v.box(f"cab_floor_front_{s}", (0.58, 0.605, s * 0.345), (0.84, 0.03, 0.35), colour="interior", bevel=0)
    for s in (1, -1):
        v.box(f"cab_floor_{s}", (0, 0.605, s * 0.78), (1.86, 0.03, 0.54), colour="interior", bevel=0)
        v.sheet(f"mat_{s}", rounded(rect(0.18, 0.24, 0.80, 0.78), 0.05, 3), lambda a, b, s=s: (a, FL + 0.005, s * b), (0, -1, 0), 0.006, colour="rubber", bevel=0.002)
        for i in range(8):
            v.box(f"mat_rib_{s}{i}", (0.24 + i * 0.07, FL + 0.0055, s * 0.51), (0.014, 0.005, 0.46), colour="rubber", bevel=0)
        v.box(f"sill_{s}", (-0.13, 0.665, s * 1.000), (1.62, 0.060, 0.045), colour="dark", bevel=0.006)
    hatch = [(-0.42 + 0.435 * math.cos(math.tau * i / 36), 0.435 * math.sin(math.tau * i / 36)) for i in range(36)]
    v.sheet("roof_lining", rounded(rect(-1.215, -0.815, 0.300, 0.815), 0.04, 3), lambda a, b: (a, ROOF - 0.046, b), (0, -1, 0), 0.007, colour="lining", holes=(hatch,), bevel=0)
    v.turned("hatch_trim", (-0.42, ROOF - 0.058, 0), [(0.422, 0), (0.440, 0), (0.440, 0.014), (0.422, 0.014)], (0, 1, 0), colour="dark", segs=36, closed=True)
    tunnel = v.hull([(0.96, FL - 0.01, 0.20), (0.96, 0.86, 0.15), (0.16, FL - 0.01, 0.19), (0.16, 0.795, 0.14)], mirror=True)
    v.round_edges(tunnel, 0.03, 3, lambda f, u, l: u > 0.66 and f < 0.95)
    v.part("tunnel", tunnel, colour="interior", bevel=0)

    # Trimmed bulkhead, footwell sides and rear wall: no bare body metal in the driver's view.
    v.sheet("bulkhead", rect(-1.015, FL - 0.02, 1.015, 1.30), lambda a, b: (0.962, b, a), (1, 0, 0), 0.006, colour="interior", bevel=0)
    v.sheet("toe_board", rect(-1.01, 0, 1.01, 1), lambda a, b: (0.955 - 0.115 * (1 - b), FL + 0.115 * b, a), (1, -1, 0), 0.006, colour="interior", bevel=0)
    v.sheet("rear_trim", [(-0.86, 1.80), (0.86, 1.80), (0.86, 1.19), (0.46, 1.19), (0.46, 0.66), (-0.46, 0.66), (-0.46, 1.19), (-0.86, 1.19)], lambda a, b: (-1.224, b, a), (-1, 0, 0), 0.006, colour="lining", bevel=0)
    for i in range(5):
        v.sheet(f"rear_trim_bead_{i}", rounded(rect(-0.76 + i * 0.31, 0.74 if 0 < i < 4 else 1.24, -0.50 + i * 0.31, 1.72), 0.03, 3), lambda a, b: (-1.219, b, a), (-1, 0, 0), 0.006, colour="lining", bevel=0.003)
    for s in (1, -1):
        v.sheet(f"kick_panel_{s}", [(0.885, FL), (0.955, FL), (0.955, 1.20), (0.885, 1.20)], lambda a, b, s=s: (a, b, s * 1.013), (0, 0, s), 0.006, colour="interior", bevel=0)

    # ------------------------------------------------------------ dashboard
    prof = [(0.660, 1.075), (0.605, 1.115), (0.600, 1.215), (0.655, 1.305), (0.930, 1.325), (0.955, 1.20), (0.955, 1.05)]
    dash = v.prism(prof, lambda a, b: (a, b, 1.012), lambda a, b: (a, b, -1.012))
    v.round_edges(dash, 0.020, 3, lambda f, u, l: l < 0.9 and f < 0.9)
    v.part("dash", dash, colour="interior", bevel=0)
    for s in (1, -1):
        v.sheet(f"defrost_{s}", rounded(rect(0.84, 0.12, 0.88, 0.86), 0.015, 2), lambda a, b, s=s: (a, 1.327 - 0.0727 * (0.93 - a) + 0.001, s * b), (0, -1, 0), 0.004, colour="dark", bevel=0)
    # Instrument panel facing the driver: P(across, up the face, out of the face).
    N = VL.W(-0.93, 0.37).normalized()
    U = Vector((1, 0, 0)).cross(N) * -1
    U = U if U.z > 0 else -U

    def face(o, l0, N=N, U=U):
        O = VL.W(*o, l0)

        def P(a, b, d=0.0):
            q = O + Vector((1, 0, 0)) * a + U * b + N * d
            return (-q.y, q.z, q.x)
        return P
    nd = (-N.y, N.z, 0)
    inw = tuple(-x for x in nd)
    P = face((0.585, 1.275), 0.50)
    box = v.prism(rounded(rect(-0.225, -0.085, 0.225, 0.085), 0.03, 4), lambda a, b: P(a, b, 0.0), lambda a, b: P(a, b, -0.16))
    v.part("binnacle", box, colour="interior", bevel=0.004)
    v.sheet("binnacle_hood", rounded(rect(-0.235, -0.040, 0.235, 0.096), 0.035, 4), lambda a, b: P(a, b, 0.045), inw, 0.13, colour="dark", holes=(rounded(rect(-0.222, -0.034, 0.222, 0.083), 0.028, 4),), bevel=0.003)

    def dial(name, a, b, r, needle, ticks):
        v.turned(f"{name}_ring", P(a, b, 0), [(r + .006, 0), (r + .006, 0.012), (r, 0.013), (r - .002, 0.002)], nd, colour="chrome" if r > 0.03 else "dark", segs=24)
        v.turned(f"{name}_face", P(a, b, 0.0015), [(r - .001, 0), (0, 0)], nd, colour="rubber", segs=24)
        bm = bmesh.new()
        for i in range(ticks):
            t = math.radians(225 - 270 * i / (ticks - 1))
            big = i % 2 == 0
            q0, q1, w = r * (0.70 if big else 0.80), r * 0.92, r * (0.028 if big else 0.016)
            c, s_ = math.cos(t), math.sin(t)
            bm.faces.new([bm.verts.new(VL.W(*P(a + c * q - s_ * o, b + s_ * q + c * o, 0.0030))) for q, o in ((q0, -w), (q1, -w), (q1, w), (q0, w))])
        v._add(f"{name}_ticks", bm, "body", "lamp", 0, 30)
        t = math.radians(needle)
        c, s_ = math.cos(t), math.sin(t)
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(VL.W(*P(a + c * q - s_ * o, b + s_ * q + c * o, 0.0050))) for q, o in ((-0.2 * r, -.03 * r), (0.85 * r, -.012 * r), (0.85 * r, .012 * r), (-0.2 * r, .03 * r))])
        v._add(f"{name}_needle", bm, "body", "red", 0, 30)
        v.turned(f"{name}_pin", P(a, b, 0.0045), [(0.09 * r, 0), (0.07 * r, 0.004), (0, 0.004)], nd, colour="dark", segs=10)
    dial("speedo", 0.060, 0.006, 0.052, 225, 21)
    dial("revs", -0.060, 0.006, 0.052, 225, 17)
    for i, (a, b) in enumerate(((0.155, 0.034), (0.155, -0.030), (-0.155, 0.034), (-0.155, -0.030))):
        dial(f"gauge_{i}", a, b, 0.025, 170 - i * 30, 9)
    for i in range(6):
        v.box(f"tell_{i}", P(-0.045 + i * 0.018, -0.066, 0.001), (0.004, 0.009, 0.012), colour=("red", "amber", "lamp", "amber", "lamp", "red")[i], bevel=0.001, rot=(0, 22, 0))

    # Centre stack on the upright part of the dash: switches, vents, radio with handset.
    flat = {"N": Vector((0, 1, 0)), "U": Vector((0, 0, 1))}
    nd, inw = (-1, 0, 0), (1, 0, 0)
    C = face((0.603, 1.165), 0.0, **flat)
    v.sheet("switch_panel", rounded(rect(-0.200, -0.045, 0.200, 0.045), 0.012, 3), lambda a, b: C(a, b, 0.006), inw, 0.012, colour="dark", bevel=0.002)
    for i in range(8):
        v.box(f"switch_{i}", C(-0.161 + i * 0.046, 0.016, 0.012), (0.018, 0.022, 0.014), colour="steel" if i % 3 else "red", bevel=0.003, rot=(0, 14 if i % 2 else -14, 0))
        v.box(f"switch_label_{i}", C(-0.161 + i * 0.046, -0.018, 0.0065), (0.002, 0.007, 0.026), colour="lamp", bevel=0)
    for l0 in (0.86, 0.225, -0.30, -0.86):
        V_ = face((0.603, 1.168), l0, **flat)
        v.turned(f"vent_{l0}", V_(0, 0, 0.0), [(0.042, 0), (0.042, 0.010), (0.034, 0.012), (0.033, 0.002)], nd, colour="dark", segs=18)
        for i in range(4):
            v.box(f"vent_fin_{l0}{i}", V_(0, -0.021 + i * 0.014, 0.004), (0.010, 0.002, 0.060), colour="dark", bevel=0, rot=(0, -25, 0))
    v.sheet("glovebox", rounded(rect(-0.185, -0.058, 0.185, 0.050), 0.018, 3), lambda a, b, G=face((0.603, 1.165), -0.58, **flat): G(a, b, 0.006), inw, 0.012, colour="interior", bevel=0.003)
    v.box("glovebox_catch", (0.590, 1.205, -0.58), (0.012, 0.016, 0.050), colour="dark", bevel=0.003)
    v.pipe("dash_grab", spline([(0.618, 1.270, -0.40), (0.570, 1.292, -0.43), (0.570, 1.292, -0.73), (0.618, 1.270, -0.76)], 3), 0.011, colour="dark", segs=8)
    v.box("radio", (0.725, 0.985, 0.0), (0.230, 0.130, 0.285), colour="fabric", bevel=0.008)
    v.box("radio_face", (0.606, 0.985, 0.0), (0.012, 0.112, 0.262), colour="dark", bevel=0.004)
    v.box("radio_screen", (0.599, 1.012, 0.045), (0.004, 0.034, 0.095), colour="screen", bevel=0.001)
    for i, (l, u, r) in enumerate(((-0.090, 1.005, 0.020), (-0.090, 0.955, 0.014), (-0.045, 0.955, 0.010), (0.100, 0.955, 0.012))):
        v.turned(f"radio_knob_{i}", (0.601, u, l), [(r, 0), (r * 0.88, 0.018), (0, 0.019)], (-1, 0, 0), colour="steel", segs=12)
    for i in range(6):
        v.box(f"radio_key_{i}", (0.599, 0.965 - (i // 3) * 0.018, 0.012 + (i % 3) * 0.022), (0.005, 0.011, 0.016), colour="interior", bevel=0.002)
    for s in (1, -1):
        v.box(f"radio_rack_{s}", (0.72, 0.975, s * 0.152), (0.22, 0.17, 0.010), colour="dark", bevel=0.002)
        v.pipe(f"radio_guard_{s}", [(0.612, 0.932, s * 0.135), (0.580, 0.937, s * 0.135), (0.580, 1.033, s * 0.135), (0.612, 1.038, s * 0.135)], 0.005, colour="dark", segs=6)
    v.box("handset", (0.552, 0.985, -0.185), (0.036, 0.170, 0.046), colour="dark", bevel=0.012, rot=(0, 8, 0))
    v.pipe("handset_cord", spline([(0.545, 0.905, -0.185), (0.50, 0.86, -0.19), (0.53, 0.83, -0.12), (0.60, 0.90, -0.10)], 5), 0.005, colour="rubber", segs=6)

    # ------------------------------------------------------------ steering
    q = Vector((0, 0, 1)).rotation_difference(VL.W(*COLUMN).normalized()).to_matrix().to_4x4()
    turn = lambda o: (o.data.transform(Matrix.Translation(VL.W(*STEER)) @ q), o)[1]      # noqa: E731
    turn(v.ring("steering_rim", (0, 0, 0), 0.19, 0.0145, "up", "steering_wheel", "rubber", 36, 10))
    for i, a in enumerate((0, 180, 270)):                                              # left, right, bottom
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        for o in (-0.014, 0.014):
            turn(v.pipe(f"steering_spoke_{i}{o}", [(s_ * 0.045 + c * o, -0.022, c * 0.045 - s_ * o), (s_ * 0.110 + c * o, -0.012, c * 0.110 - s_ * o), (s_ * 0.184 + c * o * 0.7, 0, c * 0.184 - s_ * o * 0.7)], 0.0055, "steering_wheel", "dark", 7))
    turn(v.turned("steering_hub", (0, -0.045, 0), [(0.032, -0.02), (0.050, 0), (0.054, 0.022), (0.048, 0.034), (0.030, 0.038), (0, 0.039)], (0, 1, 0), "steering_wheel", "dark", 24))
    col = lambda d: (STEER[0] - d * COLUMN[0], STEER[1] - d * COLUMN[1], STEER[2])       # noqa: E731
    v.cyl("steering_column", col(0.10), col(0.56), 0.022, colour="dark", segs=14)
    v.pipe("steering_shaft", [col(0.55), (0.80, 0.868, 0.465), (0.965, 0.80, 0.46)], 0.012, colour="steel", segs=8)
    v.turned("steering_joint", col(0.525), [(0.012, 0), (0.026, 0.006), (0.028, 0.030), (0.024, 0.050), (0.012, 0.056)], (-COLUMN[0], -COLUMN[1], 0), colour="rubber", segs=12)
    v.turned("steering_grommet", (0.956, 0.804, 0.46), [(0.040, 0), (0.034, 0.012), (0.014, 0.022)], (-1, 0.4, 0), colour="rubber", segs=14)
    v.turned("steering_shroud", col(0.27), [(0.034, 0), (0.046, 0.02), (0.052, 0.15), (0.040, 0.205), (0.030, 0.21)], (*COLUMN, 0), colour="interior", segs=18)
    v.pipe("stalk_l", [(*col(0.12)[:2], 0.545), (*col(0.11)[:2], 0.60), (*col(0.10)[:2], 0.655)], 0.006, colour="dark", segs=7)
    v.pipe("stalk_r", [(*col(0.12)[:2], 0.455), (*col(0.11)[:2], 0.40), (*col(0.10)[:2], 0.355)], 0.006, colour="dark", segs=7)
    v.box("ignition", (col(0.22)[0] - 0.010, col(0.22)[1] - 0.01, 0.440), (0.035, 0.035, 0.030), colour="steel", bevel=0.006)

    # ------------------------------------------------------------ pedals, levers
    v.box("pedal_throttle", (0.826, 0.7265, 0.40), (0.018, 0.145, 0.052), colour="rubber", bevel=0.005, rot=(0, 58, 0))
    v.pipe("pedal_throttle_arm", [(0.835, 0.715, 0.40), (0.895, 0.80, 0.40), (0.955, 0.93, 0.40)], 0.008, colour="steel", segs=7)
    v.box("pedal_brake", (0.82, 0.77, 0.52), (0.018, 0.080, 0.095), colour="rubber", bevel=0.005, rot=(0, 50, 0))
    v.pipe("pedal_brake_arm", [(0.83, 0.765, 0.52), (0.89, 0.86, 0.515), (0.955, 1.02, 0.51)], 0.010, colour="steel", segs=7)
    for i, (f, l, h, r) in enumerate(((0.43, 0.035, 0.185, 0.021), (0.33, -0.055, 0.135, 0.016))):
        v.turned(f"lever_boot_{i}", (f, 0.805 - (0.43 - f) * 0.02, l), [(0.052, 0), (0.046, 0.012), (0.030, 0.022), (0.026, 0.038), (0.012, 0.055), (0.009, 0.06)], (-0.15, 1, 0), colour="rubber", segs=14)
        v.cyl(f"lever_{i}", (f, 0.84, l), (f - 0.03, 0.80 + h, l), 0.007, colour="steel", segs=8)
        v.turned(f"lever_knob_{i}", (f - 0.032, 0.795 + h, l), [(0, -0.006), (r * .7, 0), (r, 0.016), (r * .9, 0.034), (r * .5, 0.042), (0, 0.044)], (-0.15, 1, 0), colour="dark", segs=14)
    v.box("handbrake", (0.17, 0.745, 0.215), (0.24, 0.026, 0.030), colour="dark", bevel=0.008, rot=(0, -14, 0))

    # ------------------------------------------------------------ seats
    for n, (f, u, l, door) in SEATS.items():
        if n == "gunner":
            v.box("gunner_strap", (f - 0.045, u - 0.12, 0), (0.18, 0.02, 0.38), "turret", "fabric", bevel=0.008, rot=(0, 55, 0))
            v.box("gunner_step", (f + 0.03, 0.645, 0), (0.46, 0.05, 0.50), colour="dark", bevel=0.006)
            for i in range(7):
                v.box(f"gunner_step_rib_{i}", (f + 0.03 - 0.19 + i * 0.063, 0.6705, 0), (0.012, 0.004, 0.44), colour="steel", bevel=0)
            for s in (1, -1):
                v.box(f"gunner_sling_{s}", (f - 0.0325, (u - 0.12 + ROOF + 0.045) / 2, s * 0.305), (0.060, math.hypot(ROOF + 0.165 - u, 0.23), 0.006), "turret", "strap", 0, rot=(-s * 25.5, 0, 0))
            continue
        rear = n.startswith("rear")
        b0 = f + (0.10 if rear else 0.06)
        ln, base = (0.32 if rear else 0.40), u - 0.15 - FL
        v.box(f"seat_base_{n}", (b0, FL + base / 2 - 0.02, l), (ln, base - 0.04, 0.38), colour="dark", bevel=0.010)
        for s in (1, -1):
            v.box(f"seat_rail_{n}{s}", (b0 + 0.01, FL + 0.012, l + s * 0.17), (ln + 0.06, 0.022, 0.035), colour="steel", bevel=0.003)
        v.box(f"seat_pan_{n}", (f + 0.08, u - 0.156, l), (0.455, 0.020, 0.41), colour="dark", bevel=0.004, rot=(0, -9, 0))
        cush = v.hull([(f + 0.08 + a, u - 0.10 + b, 0.215 - (0.015 if b > 0 else 0)) for a in (-0.24, 0.24) for b in (-0.05, 0.05)], mirror=True)
        v.round_edges(cush, 0.026, 3)
        T = Matrix.Translation(VL.W(f + 0.08, u - 0.10, l)) @ Matrix.Rotation(math.radians(-9), 4, "X") @ Matrix.Translation(-VL.W(f + 0.08, u - 0.10, 0))
        cush.data.transform(T)
        v.part(f"seat_cushion_{n}", cush, colour="fabric", bevel=0)
        fb, tilt, th = f - (0.23 if rear else 0.245), (-5 if rear else -9), (0.06 if rear else 0.09)
        back = v.hull([(fb + a, u + 0.26 + b, w) for a in (-th / 2, th / 2) for b, w in ((-0.31, 0.21), (0.18, 0.205), (0.31, 0.165))], mirror=True)
        v.round_edges(back, 0.024, 3)
        T = Matrix.Translation(VL.W(fb, u + 0.26, l)) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Translation(-VL.W(fb, u + 0.26, 0))
        back.data.transform(T)
        v.part(f"seat_back_{n}", back, colour="fabric", bevel=0)
        R3 = Matrix.Rotation(math.radians(tilt), 4, "X")

        def B(a, b, c, fb=fb, u=u, l=l, R3=R3):
            p = VL.W(fb, u + 0.26, l) + R3 @ VL.W(a, b, c)
            return (-p.y, p.z, p.x)
        for i in range(3):                                                             # stitched seams across backrest and cushion
            v.pipe(f"seat_back_{n}_seam{i}", [B(th / 2 - 0.0016, -0.16 + i * 0.15, -0.172), B(th / 2 - 0.0016, -0.16 + i * 0.15, 0.172)], 0.0030, colour="strap", segs=5)
        v.pipe(f"seat_frame_{n}", [B(-th / 2 - 0.012, -0.33, -0.17), B(-th / 2 - 0.012, 0.27, -0.155), B(-th / 2 - 0.012, 0.30, -0.12), B(-th / 2 - 0.012, 0.30, 0.12), B(-th / 2 - 0.012, 0.27, 0.155), B(-th / 2 - 0.012, -0.33, 0.17)] if not rear
               else [B(-th / 2 - 0.008, -0.24, -0.17), B(-th / 2 - 0.008, 0.20, -0.16), B(-th / 2 - 0.008, 0.20, 0.16), B(-th / 2 - 0.008, -0.24, 0.17)], 0.011, colour="dark", segs=7)
        for s in (1, -1):                                                              # side brackets join frame and pan
            v.pipe(f"seat_bracket_{n}{s}", [B(-th / 2 - 0.010, -0.24 if rear else -0.32, s * 0.172), (f - 0.13, u - 0.165, l + s * 0.195)], 0.012, colour="dark", segs=7)
        if not rear:
            v.box(f"headrest_{n}", B(-0.02, 0.405, 0), (0.060, 0.125, 0.235), colour="fabric", bevel=0.024, rot=(0, tilt, 0))
            for s in (1, -1):
                v.cyl(f"headrest_post_{n}{s}", B(-0.02, 0.29, s * 0.06), B(-0.02, 0.36, s * 0.06), 0.006, colour="steel", segs=7)
        out = 1 if l > 0 else -1
        v.box(f"belt_reel_{n}", (f - 0.30 if not rear else -1.205, 0.70 if not rear else 1.62, out * (0.985 if not rear else 0.90)), (0.07, 0.09, 0.05), colour="dark", bevel=0.008)
        v.box(f"belt_buckle_{n}", (f - 0.10, u - 0.085, l - out * 0.245), (0.030, 0.095, 0.022), colour="dark", bevel=0.005, rot=(0, -20, 0))
        v.box(f"belt_release_{n}", (f - 0.083, u - 0.040, l - out * 0.245), (0.016, 0.006, 0.014), colour="red", bevel=0.001, rot=(0, -20, 0))
        lo, hi = B(th / 2 + 0.0015, -0.20, out * 0.150), B(th / 2 + 0.0015, 0.17, out * 0.150)                # hangs over the shoulder of the backrest
        v.box(f"belt_front_{n}", tuple((a + b) / 2 for a, b in zip(lo, hi)), (0.004, 0.37, 0.046), colour="strap", bevel=0, rot=(0, tilt, 0))
        v.pipe(f"belt_over_{n}", [hi, B(th / 2 - 0.008, 0.30, out * 0.135), B(-th / 2 - 0.004, 0.318, out * 0.135), B(-th / 2 - 0.022, 0.26, out * 0.14)], 0.006, colour="strap", segs=6)
        v.box(f"belt_tongue_{n}", tuple(a + 0.4 * (b - a) for a, b in zip(lo, hi)), (0.008, 0.045, 0.060), colour="steel", bevel=0.002, rot=(0, tilt, 0))
        top = B(-th / 2 - 0.02, 0.28, out * 0.14)
        v.box(f"belt_{n}", (top[0] - 0.006, top[1] - 0.20, top[2]), (0.004, 0.42, 0.048), colour="strap", bevel=0, rot=(0, tilt, 0))

    # ------------------------------------------------------------ door cards
    for k, s in SIDES.items():
        for ax in "fr":
            d, h = f"door_{ax}{k}", DOORS[ax + k][0]
            x0, x1 = (-0.215, 0.800) if ax == "f" else (-0.885, -0.375)
            I = lambda a, b, dd=0.0, s=s: (a, b, s * (half(b) - 0.055 - dd))              # noqa: E731
            v.sheet(f"{d}_card", rounded(rect(x0, 0.745, x1, 1.335), 0.05), lambda a, b, I=I: I(a, b, 0.012), (0, 0, s), 0.014, bone=d, colour="interior", bevel=0.004)
            v.sheet(f"{d}_pocket", rounded(rect(x0 + 0.05, 0.790, x1 - 0.06, 0.930), 0.03), lambda a, b, I=I: I(a, b, 0.040), (0, 0, s), 0.030, bone=d, colour="fabric", bevel=0.006)
            m = (x0 + x1) / 2
            v.box(f"{d}_rest", (m - 0.04, 1.085, s * 0.972), (0.27, 0.045, 0.060), d, "dark", 0.012)
            v.pipe(f"{d}_pull", [(m - 0.17, 1.165, s * 1.004), (m - 0.16, 1.175, s * 0.968), (m + 0.05, 1.175, s * 0.968), (m + 0.06, 1.165, s * 1.004)], 0.009, d, "dark", 7)
            v.box(f"{d}_latch_plate", (x0 + 0.095, 1.245, s * 1.000), (0.11, 0.060, 0.008), d, "steel", 0.003)
            v.box(f"{d}_latch", (x0 + 0.110, 1.245, s * 0.986), (0.080, 0.018, 0.012), d, "dark", 0.004)
            if ax == "f":
                v.turned(f"{d}_crank_hub", (0.50, 1.245, s * 1.002), [(0.022, 0), (0.020, 0.014), (0, 0.015)], (0, 0, -s), d, "dark", 12)
                v.pipe(f"{d}_crank", [(0.50, 1.245, s * 0.987), (0.435, 1.205, s * 0.985)], 0.007, d, "dark", 7)
                v.cyl(f"{d}_crank_knob", (0.435, 1.205, s * 0.987), (0.435, 1.205, s * 0.957), 0.012, d, "dark", 10)
            v.sheet(f"{d}_inner_frame", rounded(grow(WIN[ax], 0.036), 0.04), lambda a, b, I=I: I(a, b, 0.006), (0, 0, s), 0.008, bone=d, colour="dark", holes=(rounded(grow(WIN[ax], 0.000), 0.022),), bevel=0)

    # ------------------------------------------------------------ sun visors, mirror, lamp, extinguisher
    for s in (1, -1):
        v.box(f"visor_{s}", (0.285, 1.872, s * 0.45), (0.15, 0.012, 0.36), colour="fabric", bevel=0.005, rot=(0, 4, 0))
        v.pipe(f"visor_bar_{s}", [(0.345, 1.880, s * 0.26), (0.345, 1.880, s * 0.66)], 0.005, colour="dark", segs=6)
    v.box("cab_lamp", (0.13, 1.888, 0), (0.12, 0.018, 0.07), colour="lamp", bevel=0.006)
    v.turned("extinguisher", (-1.17, 0.70, 0.0), [(0, 0), (0.048, 0.004), (0.054, 0.016), (0.054, 0.26), (0.036, 0.295), (0.016, 0.304), (0.016, 0.33), (0, 0.331)], (0, 1, 0), colour="red", segs=18)
    v.box("extinguisher_valve", (-1.155, 1.045, 0), (0.085, 0.022, 0.028), colour="dark", bevel=0.005)
    v.box("extinguisher_bracket", (-1.215, 0.85, 0), (0.030, 0.045, 0.125), colour="dark", bevel=0.004)
    v.zone = "ext"
