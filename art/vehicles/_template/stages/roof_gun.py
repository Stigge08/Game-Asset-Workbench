"""Roof machine gun for a gunner standing in a hatch, with its ring, shield and mount: our own design, a heavy belt-fed gun ahead of the shield, fired by the gunner.
mg_yaw turns on the arm in front of the shield, mg_pitch tilts the gun; the names are those of the tank's machine gun."""
import math

from vehicle_lib import grow, rect, rounded

YAW, UP, DOWN = 10, 25, 10                                                               # limits in degrees


def rig(v, T, ROOF):
    """Bones: pivot 6 cm ahead of the shield, bore 4.5 cm above it. The sights stand at the height of the gunner's eyes."""
    f, u = T + 0.59, ROOF + 0.205
    v.bone("mg_yaw", (f, u - 0.075, 0), "turret")
    v.bone("mg_pitch", (f, u, 0), "mg_yaw")
    v.bone("socket_mg_muzzle", (f + 1.235, u + 0.045, 0), "mg_pitch")
    for k, s in (("l", 1), ("r", -1)):
        v.bone(f"hand_mg_{k}", (f - 0.325, u - 0.022, s * 0.066), "mg_pitch")


def build(v, T, ROOF):
    f, u = T + 0.59, ROOF + 0.205
    g, Y, P = u + 0.045, "mg_yaw", "mg_pitch"
    # ---- mount: an arm from the ring's beam over the shield's sill, a turning head and a fork
    v.box("mount_arm", (f - 0.032, u - 0.106, 0), (0.196, 0.024, 0.125), "turret", "steel", 0.005)
    for s in (1, -1):                                                                    # two webs under the arm, down in front of the shield
        v.part(f"mount_web_{s}", v.hull([(f + a, h, s * w) for w in (0.036, 0.048) for a, h in ((-0.052, u - 0.112), (0.050, u - 0.112), (0.030, u - 0.140), (-0.030, u - 0.176), (-0.052, u - 0.176))]), "turret", "steel", 0.002)
    v.cyl("mount_head", (f, u - 0.126, 0), (f, u - 0.090, 0), 0.064, "turret", "steel", 16, bevel=0.005)
    v.cyl("mg_turn", (f, u - 0.090, 0), (f, u - 0.068, 0), 0.057, Y, "dark", 16, bevel=0.004)
    v.box("mg_fork_base", (f, u - 0.059, 0), (0.108, 0.022, 0.166), Y, "dark", 0.005)
    for s in (1, -1):
        v.part(f"mg_fork_{s}", v.hull([(f + a, h, s * w) for w in (0.057, 0.079) for a, h in ((-0.054, u - 0.066), (0.054, u - 0.066), (-0.032, u + 0.014), (0.032, u + 0.014), (-0.014, u + 0.032), (0.014, u + 0.032))]), Y, "dark", 0.004)
        v.cyl(f"mg_pin_{s}", (f, u, s * 0.050), (f, u, s * 0.096), 0.021, Y, "steel", 14, bevel=0.003)
    # ---- cradle and gun body
    v.box("mg_cradle", (f + 0.050, u - 0.022, 0), (0.230, 0.020, 0.082), P, "dark", 0.004)
    v.cyl("mg_trunnion", (f, u, -0.050), (f, u, 0.050), 0.019, P, "steel", 16)
    v.box("mg_receiver", (f + 0.010, g, 0), (0.460, 0.105, 0.080), P, "dark", 0.007)
    v.box("mg_receiver_plate_l", (f - 0.062, g + 0.002, 0.0415), (0.290, 0.060, 0.004), P, "steel", 0.0015)
    v.box("mg_receiver_plate_r", (f - 0.062, g + 0.002, -0.0415), (0.290, 0.060, 0.004), P, "steel", 0.0015)
    v.part("mg_cover", v.hull([(f + a, h, s * w) for s in (1, -1) for a, h, w in ((-0.130, g + 0.052, 0.038), (0.225, g + 0.052, 0.038), (-0.120, g + 0.072, 0.030), (0.205, g + 0.080, 0.030))]), P, "dark", 0.005)
    v.box("mg_cover_latch", (f - 0.142, g + 0.062, 0), (0.026, 0.016, 0.044), P, "steel", 0.003)
    v.cyl("mg_cover_hinge", (f + 0.228, g + 0.060, -0.040), (f + 0.228, g + 0.060, 0.040), 0.009, P, "steel", 12)
    v.box("mg_back_plate", (f - 0.228, g - 0.010, 0), (0.018, 0.172, 0.092), P, "steel", 0.004)
    v.box("mg_buffer", (f - 0.241, g + 0.026, 0), (0.012, 0.050, 0.046), P, "dark", 0.004)      # what he sees in front of him
    v.cyl("mg_buffer_cap", (f - 0.244, g + 0.026, 0), (f - 0.254, g + 0.026, 0), 0.016, P, "steel", 12)
    v.bolts("mg_back_bolts", [((f - 0.237, g + h, s * 0.034), (-1, 0, 0)) for s in (1, -1) for h in (0.062, -0.030)], 0.006, 0.004, P, "dark", 6)
    v.bolts("mg_rivets", [((f + a, g + h, s * 0.0435), (0, 0, s)) for s in (1, -1) for a in (-0.205, -0.075, 0.055) for h in (-0.018, 0.022)], 0.006, 0.003, P, "dark", 6)
    # ---- barrel: a finned heavy part, a slim front and a flash hider
    v.turned("mg_trunnion_block", (f + 0.235, g, 0), [(0, 0), (0.047, 0), (0.047, 0.050), (0.038, 0.062), (0.038, 0.075), (0, 0.075)], (1, 0, 0), P, "dark", 16)
    fins = [(0, 0), (0.030, 0)]
    for i in range(8):
        x = 0.010 + 0.038 * i
        fins += [(0.026, x), (0.034, x + 0.006), (0.034, x + 0.021), (0.026, x + 0.027)]
    v.turned("mg_barrel_fins", (f + 0.300, g, 0), [*fins, (0.024, 0.316), (0, 0.316)], (1, 0, 0), P, "dark", 12, smooth=40)
    v.cyl("mg_barrel", (f + 0.600, g, 0), (f + 1.120, g, 0), 0.0195, P, "steel", 12, r2=0.0165)
    v.turned("mg_hider", (f + 1.105, g, 0), [(0.017, 0), (0.024, 0.006), (0.024, 0.030), (0.031, 0.110), (0.031, 0.124), (0.022, 0.124), (0.013, 0.040), (0, 0.040)], (1, 0, 0), P, "dark", 14)
    v.pipe("mg_carry", [(f + 0.330, g + 0.020, -0.020), (f + 0.330, g + 0.030, -0.062), (f + 0.330, g + 0.018, -0.080), (f + 0.455, g + 0.018, -0.080)], 0.0075, P, "steel", 7)    # folded to the side, out of the sights
    v.cyl("mg_carry_grip", (f + 0.350, g + 0.018, -0.080), (f + 0.455, g + 0.018, -0.080), 0.013, P, "rubber", 10, bevel=0.003)
    # ---- ammunition: an open box on a tray to the left, the belt climbs over its edge into the feed; empties fall to the right
    b, l0 = f + 0.165, 0.150
    v.box("mg_tray", (b, u - 0.062, 0.148), (0.235, 0.012, 0.140), P, "dark", 0.003)
    v.box("mg_tray_arm", (f + 0.150, u - 0.045, 0.060), (0.050, 0.050, 0.035), P, "dark", 0.004)
    v.box("mg_tray_link", (f + 0.150, u - 0.060, 0.060), (0.050, 0.016, 0.060), P, "dark", 0.003)
    for n, c, size in (("floor", (b, u - 0.050, l0), (0.220, 0.008, 0.118)), ("out", (b, u + 0.005, l0 + 0.057), (0.220, 0.118, 0.004)), ("in", (b, u - 0.005, l0 - 0.057), (0.220, 0.098, 0.004)),
                       ("front", (b + 0.108, u + 0.005, l0), (0.004, 0.118, 0.110)), ("back", (b - 0.108, u + 0.005, l0), (0.004, 0.118, 0.110))):
        v.box(f"mg_can_{n}", c, size, P, "olive", 0.0015)
    for h in (-0.030, 0.030):
        v.box(f"mg_can_rib_{h}", (b, u + 0.005 + h, l0 + 0.060), (0.200, 0.008, 0.005), P, "olive", 0.0015)
    v.box("mg_can_lid", (b, u + 0.006, l0 + 0.073), (0.226, 0.112, 0.008), P, "olive", 0.002, (4, 0, 0))                      # open, folded down on the outside
    v.cyl("mg_can_hinge", (b - 0.09, u + 0.064, l0 + 0.064), (b + 0.09, u + 0.064, l0 + 0.064), 0.006, P, "olive", 6)
    v.pipe("mg_can_handle", [(b - 0.045, u + 0.012, l0 + 0.074), (b - 0.045, u + 0.004, l0 + 0.089), (b + 0.045, u + 0.004, l0 + 0.089), (b + 0.045, u + 0.012, l0 + 0.074)], 0.0035, P, "steel", 6)
    v.box("mg_feed", (f + 0.150, g + 0.018, 0.056), (0.135, 0.014, 0.046), P, "steel", 0.003)
    v.box("mg_feed_lip", (f + 0.150, g + 0.064, 0.050), (0.135, 0.010, 0.030), P, "dark", 0.003)
    path = [(l0 + 0.040, u + 0.028), (l0 + 0.016, u + 0.032), (l0 - 0.004, u + 0.050), (l0 - 0.016, u + 0.078), (l0 - 0.034, u + 0.098), (l0 - 0.056, u + 0.101), (l0 - 0.078, u + 0.090), (l0 - 0.108, u + 0.080)]
    pts, left = [path[0]], 0.0170                                                        # one round every 17 mm along the belt
    for a, c in zip(path, path[1:]):
        L, t = math.dist(a, c), left
        while t <= L:
            pts.append((a[0] + (c[0] - a[0]) * t / L, a[1] + (c[1] - a[1]) * t / L))
            t += 0.0170
        left = t - L
    for i, (l, h) in enumerate(pts):
        v.turned(f"mg_round_{i}", (f + 0.082, h, l), [(0, 0), (0.0072, 0), (0.0072, 0.080), (0.0045, 0.090), (0.0043, 0.102), (0, 0.128)], (1, 0, 0), P, "brass", 6, smooth=70)
    for i, x in enumerate((0.102, 0.140)):                                               # the links that join them
        v.pipe(f"mg_links_{i}", [(f + x, h, l) for l, h in pts], 0.0080, P, "dark", 5)
    v.part("mg_chute", v.hull([(f + a, h, -w) for a, h, w in ((0.080, g + 0.010, 0.038), (0.170, g + 0.010, 0.038), (0.080, g - 0.040, 0.038), (0.170, g - 0.040, 0.038), (0.085, g + 0.004, 0.056), (0.165, g + 0.004, 0.056),
                                                             (0.090, g - 0.100, 0.066), (0.160, g - 0.100, 0.066), (0.090, g - 0.106, 0.098), (0.160, g - 0.106, 0.098))]), P, "dark", 0.004)
    v.box("mg_chute_mouth", (f + 0.125, g - 0.1035, -0.082), (0.056, 0.003, 0.022), P, "rubber", 0, (-10, 0, 0))
    v.cyl("mg_bolt_handle", (f - 0.020, g + 0.012, -0.040), (f - 0.020, g + 0.012, -0.082), 0.0085, P, "steel", 10)
    v.box("mg_bolt_slot", (f - 0.075, g + 0.012, -0.0445), (0.180, 0.014, 0.003), P, "rubber", 0)
    # ---- two upright grips, hung low so that his hands stay under his chin, with the trigger between the thumbs
    for h in (-0.140, 0.008):
        v.box(f"mg_grip_bar_{h}", (f - 0.288, g + h if h > 0 else g - 0.088, 0), (0.104, 0.012, 0.062), P, "steel", 0.003)
        v.box(f"mg_grip_yoke_{h}", (f - 0.325, g + h, 0), (0.030, 0.012, 0.158), P, "steel", 0.004)
    v.box("mg_grip_stay", (f - 0.325, g - 0.115, 0), (0.024, 0.060, 0.040), P, "steel", 0.003)
    for s in (1, -1):
        v.cyl(f"mg_grip_{s}", (f - 0.325, g - 0.146, s * 0.066), (f - 0.325, g + 0.014, s * 0.066), 0.0140, P, "rubber", 10, bevel=0.004)
        v.part(f"mg_trigger_{s}", v.hull([(f + a, h, s * w) for a in (-0.300, -0.309) for h, w in ((g - 0.010, 0.006), (g - 0.036, 0.006), (g - 0.004, 0.040), (g - 0.032, 0.040))]), P, "red", 0.002)      # butterfly
    v.box("mg_trigger_stem", (f - 0.270, g - 0.022, 0), (0.070, 0.014, 0.014), P, "steel", 0.002)
    # ---- sights
    v.box("mg_sight_base", (f - 0.175, g + 0.060, 0), (0.050, 0.018, 0.040), P, "dark", 0.003)
    for s in (1, -1):
        v.box(f"mg_sight_rear_{s}", (f - 0.180, g + 0.104, s * 0.013), (0.007, 0.080, 0.007), P, "dark", 0.001)
    v.box("mg_sight_bar", (f - 0.180, g + 0.112, 0), (0.007, 0.007, 0.030), P, "dark", 0.001)
    v.box("mg_sight_post", (f + 0.590, g + 0.060, 0), (0.012, 0.090, 0.010), P, "dark", 0.002)
    v.ring("mg_sight_ring", (f + 0.590, g + 0.121, 0), 0.0165, 0.0025, "fwd", P, "dark", 12, 5)
    v.cyl("mg_sight_bead", (f + 0.590, g + 0.105, 0), (f + 0.590, g + 0.1225, 0), 0.002, P, "dark", 6)


def ring(v, T, ROOF):
    """The turning ring at the hatch, the armoured shield with its two windows and the post for the gun. The hatch needs a hole of 0.425 m radius."""
    H = ROOF - 1.95                                                                      # heights below are for a roof at 1.95 m
    v.turned("turret_ring_fixed", (T, ROOF - 0.004, 0), [(0.435, 0), (0.525, 0), (0.525, 0.028), (0.515, 0.034), (0.435, 0.034)], (0, 1, 0), closed=True, segs=36)
    v.turned("turret_ring", (T, ROOF, 0), [(0.43, 0.032), (0.51, 0.032), (0.51, 0.064), (0.502, 0.070), (0.43, 0.070)], (0, 1, 0), "turret", "steel", 36, closed=True)
    v.bolts("turret_bolts", [((T + 0.470 * math.cos(a), ROOF + 0.070, 0.470 * math.sin(a)), (0, 1, 0)) for a in (math.tau * i / 20 for i in range(20))], 0.0100, 0.008, "turret", "dark")
    PLAN = [(-0.30, 0.55), (0.24, 0.55), (0.53, 0.26), (0.53, 0.10)]
    for s in (1, -1):
        for i, (a, b) in enumerate(zip(PLAN, PLAN[1:])):
            L = math.dist(a, b)
            out = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L)                              # inboard, in plan
            inw = (out[0], 0, s * out[1])

            def fn(t, u, d=0.0, a=a, b=b, L=L, s=s, out=out):
                q = 0.08 * (u - (H + 2.02)) - d
                return (T + a[0] + (b[0] - a[0]) * t / L + out[0] * q, u, s * (a[1] + (b[1] - a[1]) * t / L + out[1] * q))
            win = rect(L / 2 - 0.125, (H + 2.19), L / 2 + 0.125, (H + 2.36)) if L > 0.3 else None
            v.sheet(f"shield_{s}{i}", [(-0.010, (H + 2.02)), (L + 0.010, (H + 2.02)), (L + 0.003, (H + 2.41)), (-0.003, (H + 2.41))], fn, inw, 0.020, bone="turret", holes=(win,) if win else (), bevel=0.003)
            if win:
                v.sheet(f"shield_glass_{s}{i}", grow(win, 0.006), lambda t, u, fn=fn: fn(t, u, -0.004), inw, 0.014, bone="turret", colour="glass", bevel=0)
                v.sheet(f"shield_frame_{s}{i}", rounded(grow(win, 0.024), 0.012, 2), lambda t, u, fn=fn: fn(t, u, 0.012), inw, 0.016, bone="turret", colour="dark", holes=(rounded(grow(win, -0.004), 0.008, 2),), bevel=0.003)
            else:
                v.box(f"shield_foot_{s}{i}", (T + 0.505, (H + 2.035), s * 0.18), (0.055, 0.045, 0.05), "turret", "steel", 0.005)
        v.box(f"shield_foot_{s}b", (T - 0.02, (H + 2.035), s * 0.525), (0.10, 0.045, 0.055), "turret", "steel", 0.005)
        v.box(f"shield_gusset_{s}", (T + 0.372, (H + 2.10), s * 0.366), (0.026, 0.16, 0.026), "turret", "steel", 0.004)
    v.box("shield_sill", (T + 0.533, (H + 2.054), 0), (0.020, 0.060, 0.215), "turret", bevel=0.003)
    v.cyl("mount_post", (T + 0.47, (H + 2.02), 0), (T + 0.47, ROOF + 0.092, 0), 0.03, "turret", "steel", 18, bevel=0.004)
    v.cyl("mount_collar", (T + 0.47, (H + 2.018), 0), (T + 0.47, (H + 2.045), 0), 0.050, "turret", "steel", 18, bevel=0.005)
    v.box("mount_beam", (T + 0.475, (H + 2.028), 0), (0.085, 0.022, 0.52), "turret", "steel", 0.005)
