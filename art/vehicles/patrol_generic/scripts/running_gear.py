"""Vehicle stage 05: wheels, chassis, drivetrain and engine bay. Suspension links sit in build_vehicle.py."""
import math

import vehicle_lib as VL
from wheels import circle, flat_tyre, wheel  # noqa: F401 - build_vehicle.py takes the wheels from here
from vehicle_lib import rect, rounded


def chassis(v, HB, S):
    line = [(-2.33, 0.66), (-HB + 0.42, 0.66), (-HB + 0.62, 0.525), (HB - 0.62, 0.525), (HB - 0.42, 0.66), (2.30, 0.66)]
    for s in (1, -1):
        # Rails kick up over both axles: the half shafts and tie rods pass under them through full travel.
        v.sheet(f"rail_{s}", [(a, b + 0.055) for a, b in line] + [(a, b - 0.055) for a, b in reversed(line)], lambda a, b, s=s: (a, b, s * 0.395), (0, 0, -s), 0.07, colour="dark", bevel=0.006)
        v.bolts(f"rail_bolts_{s}", [((f, u, s * 0.395), (0, 0, s)) for f in (-0.80, 0.0, 0.85) for u in (0.555, 0.500)] + [((f, 0.66 + o, s * 0.395), (0, 0, s)) for f in (-2.1, 2.05) for o in (-.03, .03)], 0.011, 0.007, segs=6)
    for f, u in ((-2.28, 0.66), (-0.8, 0.525), (0, 0.555), (0.85, 0.525), (2.27, 0.66)):
        v.box(f"cross_{f}", (f, u, 0), (0.07, 0.07, 0.68), colour="dark", bevel=0.005)
    for f in (HB, -HB):                                                                # subframe under each axle, between the lower arm mounts
        for g in (1, -1):
            v.box(f"sub_{f}{g}", (f + g * S["lowerSpread"], 0.425, 0), (0.06, 0.04, 0.70), colour="dark", bevel=0.005)
        t = 1 if f > 0 else -1
        v.turned(f"diff_{f}", (f, 0.52, -0.16), [(0, 0), (0.05, 0), (0.055, 0.035), (0.098, 0.065), (0.112, 0.11), (0.112, 0.21), (0.098, 0.255), (0.055, 0.285), (0.05, 0.32), (0, 0.32)], (0, 0, 1), colour="steel", segs=14)
        v.turned(f"diff_nose_{f}", (f - t * 0.05, 0.52, 0), [(0.085, 0), (0.078, 0.06), (0.050, 0.11), (0.046, 0.155), (0.055, 0.157), (0.055, 0.17), (0, 0.17)], (-t, 0, 0), colour="steel", segs=16)
        v.turned(f"diff_cover_{f}", (f + t * 0.095, 0.52, 0), [(0.098, 0), (0.098, 0.012), (0.080, 0.014), (0.045, 0.030), (0, 0.033)], (t, 0, 0), colour="dark", segs=14)
        v.bolts(f"diff_bolts_{f}", [((f + t * 0.107, 0.52 + 0.089 * math.cos(a), 0.089 * math.sin(a)), (t, 0, 0)) for a in (math.tau * i / 8 for i in range(8))], 0.008, 0.006, segs=6)
    # gearbox, transfer case
    v.turned("gearbox", (0.93, 0.685, 0), [(0, 0), (0.135, 0), (0.135, 0.03), (0.120, 0.09), (0.100, 0.20), (0.092, 0.42), (0.075, 0.56), (0, 0.56)], (-1, 0, 0), colour="steel", segs=16)
    v.box("gearbox_pan", (0.62, 0.590, 0), (0.42, 0.035, 0.20), colour="dark", bevel=0.010)
    v.cyl("gearbox_adapter", (0.44, 0.672, 0), (0.19, 0.545, 0.01), 0.088, colour="steel", segs=16)
    v.box("transfer_case", (0.06, 0.515, 0.02), (0.36, 0.20, 0.30), colour="steel", bevel=0.035)
    v.turned("transfer_out_f", (0.22, 0.52, 0), [(0.06, 0), (0.06, 0.06), (0.048, 0.10), (0.040, 0.165), (0, 0.165)], (1, 0, 0), colour="steel", segs=14)
    v.turned("transfer_out_r", (-0.10, 0.52, 0), [(0.075, 0), (0.07, 0.10), (0.05, 0.20), (0.040, 0.285), (0, 0.285)], (-1, 0, 0), colour="steel", segs=14)
    for k, b in (("f", 1), ("r", -1)):
        v.cyl(f"propshaft_{k}_m", (b * 0.38, 0.52, 0), (b * (HB - 0.24), 0.52, 0), 0.030, f"propshaft_{k}", "shaft", 12)
        for q in (0.40, HB - 0.255):
            v.box(f"ujoint_{k}{q}", (b * q, 0.52, 0), (0.052, 0.082, 0.034), f"propshaft_{k}", "shaft", 0.006)
            v.box(f"ujoint2_{k}{q}", (b * q, 0.52, 0), (0.052, 0.034, 0.082), f"propshaft_{k}", "shaft", 0.006)
    # exhaust with heat shield
    v.pipe("exhaust", VL.spline([(1.05, 0.56, -0.46), (0.85, 0.50, -0.52), (0.2, 0.50, -0.54), (-0.72, 0.485, -0.54), (-0.97, 0.432, -0.40), (-1.12, 0.460, -0.27), (-1.26, 0.540, -0.25), (-1.46, 0.637, -0.25), (-2.10, 0.635, -0.25), (-2.28, 0.560, -0.42), (-2.37, 0.535, -0.56), (-2.44, 0.525, -0.60)], 3), 0.030, colour="steel", segs=8)
    v.turned("muffler", (0.02, 0.50, -0.54), [(0.03, 0), (0.074, 0.012), (0.080, 0.03), (0.080, 0.60), (0.074, 0.62), (0.03, 0.632)], (-1, 0, 0), colour="steel", segs=12)
    for f in (-0.10, -0.50):
        v.turned(f"muffler_band_{f}", (f, 0.50, -0.54), [(0.080, 0), (0.084, 0), (0.084, 0.03), (0.080, 0.03)], (-1, 0, 0), colour="dark", segs=16, closed=True)
    # fuel tank on the left, skid plate and tow beam
    tank = v.hull([(-0.80, 0.585, 0.50), (-0.80, 0.585, 0.88), (0.10, 0.585, 0.50), (0.10, 0.585, 0.88), (-0.76, 0.405, 0.52), (-0.76, 0.425, 0.85), (0.06, 0.405, 0.52), (0.06, 0.425, 0.85)])
    v.round_edges(tank, 0.022, 3)
    v.part("fuel_tank", tank, colour="dark", bevel=0)
    for f in (-0.60, -0.10):
        v.sheet(f"tank_strap_{f}", [(0.485, 0.59), (0.505, 0.398), (0.858, 0.417), (0.895, 0.59), (0.888, 0.59), (0.852, 0.424), (0.512, 0.405), (0.492, 0.59)], lambda a, b, f=f: (f, b, a), (-1, 0, 0), 0.04, colour="steel", bevel=0)
    v.sheet("skid_plate", rounded(rect(1.93, -0.30, 2.33, 0.30), 0.03, 2), lambda a, b: (a, 0.395 + 0.16 * (a - 1.93) / 0.40, b), (0.3, 1, 0), 0.008, colour="steel", holes=[rounded(rect(2.03 + i * 0.13, -0.16, 2.08 + i * 0.13, 0.16), 0.02, 2) for i in range(2)], bevel=0.002)


def engine_bay(v):
    v.zone = "engine"
    v.box("engine_block", (1.55, 0.88, 0), (0.62, 0.40, 0.42), colour="steel", bevel=0.020)
    v.box("engine_sump", (1.52, 0.70, 0), (0.50, 0.10, 0.30), colour="dark", bevel=0.020)
    v.box("engine_head", (1.55, 1.105, 0), (0.60, 0.07, 0.34), colour="steel", bevel=0.010)
    v.box("engine_cover", (1.55, 1.170, 0), (0.56, 0.075, 0.24), colour="dark", bevel=0.022)
    for i in range(5):
        v.box(f"engine_rib_{i}", (1.55, 1.212, -0.08 + i * 0.04), (0.46, 0.012, 0.012), colour="dark", bevel=0.003)
    v.turned("oil_cap", (1.74, 1.205, 0.0), [(0.030, 0), (0.030, 0.024), (0.024, 0.030), (0, 0.030)], (0, 1, 0), colour="dark", segs=12)
    v.box("intake", (1.55, 1.045, 0.275), (0.52, 0.085, 0.13), colour="steel", bevel=0.025)
    for i in range(4):
        v.cyl(f"manifold_{i}", (1.36 + i * 0.13, 1.03, -0.20), (1.36 + i * 0.13, 0.95, -0.30), 0.024, colour="shaft", segs=9)
    v.cyl("manifold_log", (1.31, 0.94, -0.305), (1.80, 0.94, -0.305), 0.034, colour="shaft", segs=10)
    v.pipe("down_pipe", [(1.33, 0.94, -0.305), (1.25, 0.90, -0.33), (1.16, 0.70, -0.40), (1.05, 0.56, -0.46)], 0.030, colour="shaft")
    v.turned("fan", (1.93, 0.96, 0), [(0, 0), (0.05, 0), (0.05, 0.03), (0, 0.035)], (1, 0, 0), colour="dark", segs=12)
    for i in range(7):
        a = math.tau * i / 7
        v.box(f"fan_blade_{i}", (1.945, 0.96 + 0.115 * math.cos(a), 0.115 * math.sin(a)), (0.022, 0.150, 0.055), colour="dark", bevel=0, rot=(math.degrees(a), 0, 22))
    v.box("radiator", (2.085, 0.99, 0), (0.060, 0.36, 0.80), colour="dark", bevel=0.006)
    v.box("radiator_top", (2.085, 1.165, 0), (0.075, 0.035, 0.80), colour="steel", bevel=0.010)
    v.turned("radiator_cap", (2.085, 1.180, 0.28), [(0.026, 0), (0.026, 0.016), (0, 0.018)], (0, 1, 0), colour="shaft", segs=12)
    v.pipe("hose_top", VL.spline([(1.79, 1.165, 0.06), (1.91, 1.180, 0.10), (2.00, 1.175, 0.20), (2.06, 1.165, 0.22)], 3), 0.024, colour="rubber", segs=9)
    v.pipe("hose_low", VL.spline([(1.82, 0.82, -0.10), (1.95, 0.80, -0.24), (2.06, 0.84, -0.30)], 3), 0.024, colour="rubber", segs=9)
    v.box("battery", (1.20, 1.220, 0.58), (0.19, 0.150, 0.25), colour="dark", bevel=0.008)
    v.box("battery_clamp", (1.20, 1.298, 0.58), (0.030, 0.010, 0.27), colour="steel", bevel=0.003)
    for l, c in ((0.49, "red"), (0.67, "steel")):
        v.cyl(f"battery_post_{l}", (1.26, 1.290, l), (1.26, 1.312, l), 0.012, colour=c, segs=8)
    v.turned("air_filter", (1.20, 1.218, -0.58), [(0, 0), (0.066, 0), (0.071, 0.01), (0.071, 0.27), (0.060, 0.29), (0, 0.29)], (1, 0, 0), colour="dark", segs=16)
    v.pipe("intake_hose", VL.spline([(1.48, 1.215, -0.58), (1.60, 1.215, -0.53), (1.70, 1.200, -0.34), (1.70, 1.170, -0.10)], 3), 0.036, colour="rubber", segs=10)
    v.box("air_filter_bracket", (1.33, 1.150, -0.58), (0.05, 0.018, 0.17), colour="steel", bevel=0.003)
    v.box("washer_tank", (1.80, 1.195, 0.62), (0.16, 0.10, 0.16), colour="lamp", bevel=0.020)
    v.turned("brake_servo", (1.045, 1.235, 0.42), [(0, 0), (0.074, 0), (0.082, 0.025), (0.074, 0.060), (0.028, 0.07), (0.025, 0.16), (0, 0.16)], (1, 0, 0), colour="dark", segs=16)
    v.zone = "ext"
