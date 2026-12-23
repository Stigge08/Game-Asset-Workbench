"""Burnt-out variant of a vehicle: strips, tears and bends the finished parts of the intact build.

build_vehicle.py calls apply() just before the parts are joined when the spec has a `wreck` record.
Bones keep the intact vehicle's names and places. One displacement field moves every part, so bolts,
frames and panels stay together however much they bend.
"""
import math
import random
import re

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import vehicle_lib as VL
from vehicle_lib import rect, rounded

# What fire takes: glass, rubber, cloth, plastic, light alloy trim; and small parts nobody misses.
GONE = [r".*glass.*", r"windscreen_-?1", r".*_seal(_|$).*", r"cargo_(pad|bag|roll|strap).*", r"cargo_box_(lid|catch).*", r"mirror_.*", r"antenna_(seg|mount).*", r"wiper_.*", r"snorkel.*",
        r"seat_cushion.*", r"seat_back_(driver|passenger|rear_[lr])(_seam.*)?", r"headrest.*", r"belt_.*", r"gunner_(strap|sling).*", r"mat_.*", r"visor.*", r"roof_lining", r"hatch_trim", r"rear_trim.*",
        r"door_.*_(card|pocket|rest|pull|crank.*|bolts|handle_cup)", r"defrost.*", r".*_(ticks|needle|pin|face)", r"tell_.*", r"switch.*", r"vent_.*", r"glovebox.*", r"radio_.*", r"handset.*",
        r"steering_(rim|hub|shroud|grommet|joint)", r"stalk.*", r"ignition", r"pedal_(throttle|brake)", r"lever_.*", r"handbrake", r"dash_grab", r"pedal_.*", r"seat_base.*", r"radiator", r"extinguisher.*", r"jerrycan_l", r"can_(tray_|tray_lip_|handle_)?l.*", r"cab_lamp", r"extinguisher_valve",
        r"lamp_(-?\w|guard.*|bezel.*)", r"indicator.*", r"marker.*", r"tail_(stop|ind).*", r"spot_(lens|rim).*", r"can_(strap|buckle|x_|cap).*", r"board_rib.*", r"flare_bolts.*", r"cowl_slot.*",
        r"hose_.*", r"intake_hose", r"battery.*", r"washer_tank", r"fan.*", r"oil_cap", r"radiator_cap", r"boot_.*", r".*_bush_.*", r"cab_seam", r"hood_gutter",
        r"(wheel_\w\w|spare)_(carcass|lugs|valve|nuts|ring_bolts|cap)", r"winch_(bolts|roller|drum).*", r"kick_panel.*", r"muffler_band.*", r"tank_strap.*", r"rail_bolts.*", r"diff_bolts.*",
        r"windscreen_bolts.*", r"hood_vent_gap.*", r"shackle_.*", r"turret_bolts", r"gunner_step_rib.*"]
# What the blast at the front right corner takes.
BLOWN = [r"flare_fr", r"lamp_(box|bowl)_r", r"knuckle_fr", r"caliper_fr", r"dust_shield_fr", r"drum_fr", r"steer_arm_fr", r"tie_fr", r"shaft_fr", r"damper_(rod_m|cup)_fr", r"coil_fr", r"upper_fr.*", r"well_slope_ffr", r"hood_latch(_eye)?_-1",
         r"well_top_f_r", r"stub_(fr|rl)", r"air_filter.*", r"upper_mount_fr.*", r"lower_plate_fr", r"coil_tower_fr", r"damper_(tube|seat)_fr"]
BODYWORK = re.compile(r"body$|door_|hood$|turret$|jerrycan|cargo_box|steering_wheel")
SHELLS = re.compile(r"body_shell|bed_shell|door_\w\w$|hood_(lid|bulge)|bumper|bed_plate|door_.*_plate|shield_|well|dash$|seat_pan|pillar_b|flap_|well_f_r$|bulkhead|cab_floor|board_[lr]$|flare_\w\w$")


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Wreck:
    def __init__(self, v, spec):
        self.v, self.w = v, spec["wreck"]
        self.rnd = random.Random(self.w["seed"])
        self.pan, self.pans, self.tear = False, [], []
        self.off = Vector((self.w["seed"] * 13.7, 5.1, 9.3))

    # ------------------------------------------------------------ displacement (vehicle space in, vehicle space out)
    def move(self, p, bone):
        f, u, l = p
        w = self.w
        q = Vector(p)
        out = Vector(p)
        # heat warp: a slow wave and a quicker buckle, stronger high up where the fire was
        hot = 0.45 + 0.55 * smooth((u - 0.7) / 0.9)
        out += noise.noise_vector(q * 1.7 + self.off) * w["warp"]["large"] * hot * 2
        out += noise.noise_vector(q * 5.2 - self.off) * w["warp"]["small"] * hot * 2
        # roof sags between its posts; the turret goes down with it and tips
        sag = smooth((u - 1.45) / 0.45)
        if sag:
            bell = math.cos(min(1, abs((f + 0.30) / 1.10)) * math.pi / 2) ** 0.8 * (0.42 + 0.58 * math.cos(min(1, abs((l + 0.12) / 1.05)) * math.pi / 2) ** 0.8)
            out.y -= w["roofSag"] * sag * bell
            out.y += sag * bell * (0.13 * l - 0.06 * (f + 0.42))                            # more on the right and at the front: the turret tips
            if bone != "turret":
                out.z -= math.copysign(0.05, l) * sag * (1 - abs(l) / 1.2) * bell
            out.x += 0.03 * sag * l
        # blast: everything near it is thrown outwards
        b = Vector(w["blast"]["at"])
        d = q - b
        a = w["blast"]["push"] * math.exp(-(d.length / w["blast"]["radius"]) ** 2)
        if a > 1e-4:
            out += d.normalized() * a * Vector((0.7, 1.0, 1.25)).lerp(Vector((1, 1, 1)), 0.4).length / 1.75
        # right end of the front bumper is folded forward and down
        if f > 2.26 and l < -0.32 and u < 0.86:
            t = (-l - 0.32) / 0.72
            out += Vector((0.24 * t * t, -0.05 * t * t, 0.16 * t * t))
        if u > 0.5 and f > 1.2 and l < -0.62:                                          # the torn edge of the wing curls out
            d = min(self.near(f, u, a, b) for a, b in zip(self.tear, self.tear[1:] + self.tear[:1]))
            curl = max(0.0, 1 - d / 0.24) ** 1.6 * smooth((-l - 0.62) / 0.3)
            out += Vector((-0.10, 0.05, -0.24)) * curl
        if bone.startswith("door_"):                                                   # every door is twisted its own way
            s, k = (1 if l > 0 else -1), bone[5:]
            fc = 0.30 if k[0] == "f" else -0.72
            tw, bow = {"fl": (0.22, 0.05), "fr": (-0.16, 0.05), "rl": (-0.12, 0.05), "rr": (0.15, 0.03)}[k]
            out.z += s * (max(-0.012, tw * (u - 1.2) * (f - fc) / 0.5) + bow * max(0, 1 - ((f - fc) / 0.42) ** 2) * max(0, 1 - ((u - 1.02) / 0.34) ** 2))
        if bone.startswith(("jerrycan", "cargo_box")):                                 # crushed from above
            out.y -= (0.10 if bone[0] == "j" else 0.17) * smooth((u - (1.0 if bone[0] == "j" else 1.20)) / 0.24)
            out.x += 0.03 * math.sin(u * 17)
        if bone == "body" and self.pan and u < 1.2:                                    # sagging seat pans
            for c in self.pans:
                out.y -= 0.05 * math.exp(-((f - c[0]) ** 2 + (l - c[2]) ** 2) / 0.022)
        if bone == "hood":                                                             # folded across the middle, right front corner lifted
            out.y += 0.105 * math.exp(-((f - 1.62 - 0.10 * l) / 0.20) ** 2) + 0.13 * smooth((f - 1.65) / 0.6) * smooth((-l + 0.35) / 1.1)
            out.x -= 0.035 * smooth((f - 1.6) / 0.5)
        return out

    @staticmethod
    def near(f, u, a, b):
        """Distance from (f, u) to the segment a b."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = min(1, max(0, ((f - a[0]) * dx + (u - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
        return math.hypot(f - a[0] - t * dx, u - a[1] - t * dy)

    # ------------------------------------------------------------ mesh work
    def refine(self, o, step):
        """Cut a part along a lattice so that its flat faces can bend."""
        me = o.data
        for n in ("custom_normal",):
            if n in me.attributes:
                me.attributes.remove(me.attributes[n])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        if step:
            for ax in range(3):
                lo, hi = min(p.co[ax] for p in bm.verts), max(p.co[ax] for p in bm.verts)
                n = int((hi - lo) / step)
                for i in range(1, n + 1):
                    no = Vector((0, 0, 0))
                    no[ax] = 1
                    co = Vector((0, 0, 0))
                    co[ax] = lo + (hi - lo) * i / (n + 1)
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=0.004)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY", ngon_method="BEAUTY")
        bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges[:])
        bm.to_mesh(me)
        bm.free()

    def largest(self, o):
        """Drop the scraps a cut has left hanging in the air."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        left, groups = set(bm.verts), []
        while left:
            todo, g = [left.pop()], []
            while todo:
                q = todo.pop()
                g.append(q)
                for e in q.link_edges:
                    n = e.other_vert(q)
                    if n in left:
                        left.remove(n)
                        todo.append(n)
            groups.append(g)
        groups.sort(key=len)
        bmesh.ops.delete(bm, geom=[q for g in groups[:-1] for q in g], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()

    def jag(self, pts, amp, step=0.07):
        """Torn outline: teeth along every side of a polygon."""
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            a, b = Vector(a), Vector(b)
            n = max(1, round((b - a).length / step))
            nrm = Vector((-(b - a).y, (b - a).x)).normalized()
            for i in range(n):
                k = 0 if i == 0 else (1 if i % 2 else -1) * self.rnd.uniform(0.25, 1.0) * amp
                out.append(tuple(a + (b - a) * (i + (self.rnd.uniform(-.25, .25) if i else 0)) / n + nrm * k))
        return out

    def cut(self, names, solid):
        for o in self.v.parts:
            if o.name in names:
                self.v.boolean(o, solid, keep=True)
        bpy.data.objects.remove(solid)

    def run(self):
        v = self.v
        gone = re.compile("|".join(f"(?:{g})$" for g in GONE + BLOWN))
        keep = []
        for o in v.parts:
            if gone.match(o.name):
                bpy.data.objects.remove(o)
            else:
                keep.append(o)
        v.parts[:] = keep

        # torn front right wing: a ragged hole through the side, the lamp nest and the wheel house
        tear = self.tear = self.jag([(1.36, 1.00), (1.40, 1.20), (1.52, 1.42), (2.60, 1.42), (2.60, 0.40), (1.90, 0.40), (1.86, 0.98)], 0.085, 0.13)
        self.cut({"body_shell"}, v.prism(tear, lambda a, b: (a, b, -0.735), lambda a, b: (a, b, -1.4)))
        nest = self.jag([(-0.62, 0.88), (-0.60, 1.10), (-0.72, 1.30), (-1.3, 1.30), (-1.3, 0.60), (-0.74, 0.60)], 0.03)
        self.cut({"body_shell"}, v.prism(nest, lambda a, b: (2.19, b, a), lambda a, b: (2.5, b, a)))
        inner = next(o for o in v.parts if o.name == "well_f_r")                        # inner wing: crumpled like paper, still joined to the cab
        self.refine(inner, 0.07)
        fold = lambda t: abs((t % 1) * 2 - 1) - 0.5                                     # noqa: E731
        for p in inner.data.vertices:
            f, u = -p.co.y, p.co.z
            k = smooth((f - 1.02) / 0.25)
            top = smooth((u - 0.92) / 0.24)
            p.co.x += k * (0.10 * fold(f * 2.6 + u * 1.3) + 0.06 * fold(u * 3.1 - f * 1.2)) - 0.16 * k * top ** 2
            p.co.z -= k * (0.10 * top * smooth((f - 1.2) / 0.5) + 0.05 * top * fold(f * 4.3))
            p.co.y += 0.05 * (1 - k)
        house = self.jag([(1.60, 1.4), (2.6, 1.4), (2.6, 0.3), (1.85, 0.3), (1.80, 0.85)], 0.04)
        self.cut({"well_f_r"}, v.prism(house, lambda a, b: (a, b, -0.30), lambda a, b: (a, b, -1.4)))
        shell = next(o for o in v.parts if o.name == "body_shell")
        self.largest(shell)
        skin = [Vector((-p.co.y, p.co.z, p.co.x)) for p in shell.data.vertices]
        # flaps of torn skin, still held by one edge: (root, direction along the edge, way it runs), length, width, how far it curls
        for i, (root, side, run, L, Wd, turn) in enumerate((((1.36, 1.14, -1.066), (0.25, 1.0, 0), (0.9, -0.1, -0.4), 0.34, 0.24, 125), ((1.50, 1.255, -1.00), (0.35, -0.1, 0.94), (0.7, 0.55, -0.1), 0.30, 0.26, 95),
                                                            ((2.23, 0.92, -0.72), (0, 1.0, 0.05), (0.25, -0.05, -0.95), 0.26, 0.28, 100), ((2.22, 1.14, -0.70), (0, 0.8, 0.5), (0.1, 0.35, -0.9), 0.22, 0.20, 80))):
            bm = bmesh.new()
            sd, d = VL.W(*side).normalized(), VL.W(*run).normalized()
            up = d.cross(sd).normalized()
            if up.dot(VL.W(0.3, 0.5, -0.8)) < 0:
                up = -up
            edge = min(skin, key=lambda q: (q - Vector(root)).length)                    # rooted on the torn edge itself
            p, rows, n = VL.W(*edge) - d * 0.05, [], 6
            for j in range(n + 1):
                a = math.radians(turn) * (j / n) ** 1.3
                w2 = Wd / 2 * (1 - 0.62 * (j / n)) * (1 + self.rnd.uniform(-.22, .22) * (j > 0))
                off = sd * self.rnd.uniform(-.02, .02) * j / n
                nrm = (up * math.cos(a) - d * math.sin(a)) * 0.0035
                rows.append([bm.verts.new(p + off + sd * w2 * e + nrm * g) for e in (-1, 1) for g in (1, -1)])
                p = p + (d * math.cos(a) + up * math.sin(a)) * L / n
            for a, b in zip(rows, rows[1:]):
                for q, r in ((0, 2), (2, 3), (3, 1), (1, 0)):
                    bm.faces.new((a[q], a[r], b[r], b[q]))
            bm.faces.new([rows[0][i] for i in (0, 1, 3, 2)])
            bm.faces.new([rows[-1][i] for i in (0, 2, 3, 1)])
            v._add(f"flap_{i}", bm, "body", "paint")

        # doors: trim gone, the opening in the inner skin shows the outer panel and a beam
        for k, s in (("fl", 1), ("fr", -1), ("rl", 1), ("rr", -1)):
            x0, x1 = (-0.17, 0.74) if k[0] == "f" else (-0.88, -0.42)
            m = x0 + (x1 - x0) * 0.56
            deep = lambda poly, k=k, s=s: self.cut({f"door_{k}"}, v.prism(poly, lambda a, b: (a, b, s * 0.95), lambda a, b: (a, b, s * 1.052)))   # noqa: E731
            deep(rounded([(x0, 0.84), (x0 + 0.02, 1.17), (m - 0.05, 1.24), (m - 0.02, 0.80)], 0.05, 3))
            deep(rounded([(m + 0.03, 0.80), (m + 0.01, 1.25), (x1 - 0.03, 1.24), (x1, 0.98), (x1 - 0.05, 0.80)], 0.05, 3))
            v.box(f"door_{k}_beam", ((x0 + x1) / 2, 0.93, s * 1.040), (x1 - x0 + 0.04, 0.070, 0.020), f"door_{k}", "steel", 0.006)
            v.pipe(f"door_{k}_arm", [(x0 + 0.13, 1.02, s * 1.018), ((x0 + x1) / 2, 1.10, s * 1.022), (x1 - 0.13, 1.17, s * 1.018)], 0.010, f"door_{k}", "steel", 5)      # window regulator
            v.pipe(f"door_{k}_arm2", [(x0 + 0.12, 1.15, s * 1.026), (x1 - 0.14, 1.04, s * 1.026)], 0.010, f"door_{k}", "steel", 5)
            v.turned(f"door_{k}_hub", ((x0 + x1) / 2, 1.105, s * 1.030), [(0.042, 0), (0.042, 0.012), (0, 0.016)], (0, 0, -s), f"door_{k}", "steel", 10)

        # one solid post between the doors
        half = lambda u: 1.07 if u <= 1.375 else 1.07 - 0.17 * (u - 1.375) / 0.575       # noqa: E731
        for s in (1, -1):
            v.sheet(f"pillar_b{s}", rect(-0.365, 0.66, -0.225, 1.90), lambda a, b, s=s: (a, b, s * (half(b) - 0.050)), (0, 0, -s), 0.045, cuts=(1.375,), bevel=0.006)
        v.turned("arm_ball_fr", (1.65, 0.35, -0.785), [(0, -0.035), (0.036, -0.03), (0.042, 0), (0.030, 0.03), (0.014, 0.034), (0.014, 0.075), (0, 0.075)], (0, 1, 0), "arm_lower_fr", "steel", 8)
        # radiator: frame and a few bent fins; open seat frames
        v.pipe("radiator_frame", [(2.085, 0.82, -0.39), (2.085, 1.15, -0.39), (2.085, 1.15, 0.39), (2.085, 0.82, 0.39)], 0.022, colour="steel", segs=6, closed=True)
        for i in range(12):
            l = -0.33 + i * 0.06
            v.pipe(f"radiator_fin_{i}", [(2.085, 0.83, l), (2.085 + self.rnd.uniform(-.05, .02), 0.98, l + self.rnd.uniform(-.03, .03)), (2.085, 1.14, l)], 0.009, colour="shaft", segs=4)

        # bare seats: legs under the pans, wire springs in the frames
        self.pans = []
        for o in [o for o in v.parts if o.name.startswith("seat_pan_")]:
            co = [p.co for p in o.data.vertices]
            lo, hi = [min(c[i] for c in co) for i in range(3)], [max(c[i] for c in co) for i in range(3)]
            n, f0, f1, l0, l1 = o.name[9:], -hi[1] + .03, -lo[1] - .03, lo[0] + .03, hi[0] - .03
            zf = lambda f: lo[2] + (hi[2] - lo[2] - 0.02) * (f - f0) / (f1 - f0)          # noqa: E731
            self.pans.append(((f0 + f1) / 2, zf((f0 + f1) / 2), (l0 + l1) / 2))
            for l in (l0, l1):
                v.pipe(f"seat_leg_{n}{l:.2f}", [(f0 - .02, 0.625, l), (f0 + .03, zf(f0), l), (f1 - .03, zf(f1), l), (f1 + .02, 0.625, l)], 0.013, colour="steel", segs=6)
        self.pan = True
        for o in [o for o in v.parts if o.name.startswith("seat_frame_")]:
            co = [p.co for p in o.data.vertices]
            y0, x0, x1 = sum(c.y for c in co) / len(co), min(c.x for c in co) + .005, max(c.x for c in co) - .005
            z0, z1 = min(c.z for c in co), max(c.z for c in co)
            n = o.name[11:]
            top = [c for c in co if c.z > z1 - 0.05]
            low = [c for c in co if c.z < z0 + 0.05]
            yt, yb = sum(c.y for c in top) / len(top), sum(c.y for c in low) / len(low)
            pan = min(self.pans, key=lambda q: (q[0] + y0) ** 2 + (q[2] - (x0 + x1) / 2) ** 2)
            for x, e in ((x0, -1), (x1, 1)):                                            # the back stands on the seat's rear legs
                v.pipe(f"seat_joint_{n}{e}", [(-yb, z0 + 0.03, x), (pan[0] - 0.19, pan[1] - 0.02, pan[2] + e * 0.175), (pan[0] - 0.215, 0.625, pan[2] + e * 0.175)], 0.012, colour="steel", segs=6)
            for i in range(5):
                t = (i + 1) / 6
                z, y = z0 + (z1 - z0) * t, yb + (yt - yb) * t
                pts = [(-(y - (0.02 * math.sin(j * 1.9 + i) if 0 < j < 6 else 0)), z + 0.022 * (0 if j in (0, 6) else 1 if j % 2 else -1), x0 + (x1 - x0) * j / 6) for j in range(7)]
                v.pipe(f"seat_wire_{n}{i}", pts, 0.0045, colour="steel", segs=3)

        # steel cords left on the rims where the tyres burnt away
        for k in ("fl", "fr", "rl", "rr", "sp"):
            bone = "spare_wheel" if k == "sp" else f"wheel_{k}"
            rim = [o for o in v.parts if o.name.startswith(("spare" if k == "sp" else f"wheel_{k}") + "_rim")][0]
            co = [p.co for p in rim.data.vertices]
            c = sum(co, Vector()) / len(co)
            ax = min(range(3), key=lambda i: max(p[i] for p in co) - min(p[i] for p in co))
            e = [i for i in range(3) if i != ax]
            for j in range(2):
                pts = []
                for i in range(17):
                    a = math.tau * i / 17
                    r = 0.256 + 0.008 * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, j * 3.1 + ord(k[0]))))
                    p = c.copy()
                    p[e[0]] += r * math.cos(a)
                    p[e[1]] += r * math.sin(a)
                    p[ax] += (-0.075, 0.05)[j] + 0.030 * noise.noise(Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, j * 5.7 + ord(k[1]))))
                    pts.append((-p.y, p.z, p.x))
                v.pipe(f"cord_{k}{j}", pts, 0.0065, bone, "shaft", 4, closed=True)

        # loose things fall onto what is left under them
        for o in v.parts:
            if o.name.startswith("cargo_box"):
                o.data.transform(Matrix.Translation(VL.W(0.05, -0.285, 0.12)) @ Matrix.Translation(VL.W(-2.02, 1.6, -0.42)) @ Matrix.Rotation(math.radians(17), 4, "Z") @ Matrix.Translation(-VL.W(-2.02, 1.6, -0.42)))

        w = self.w
        ajar = w["ajar"]
        for o in v.parts:
            bone = o.vertex_groups[0].name
            size = max(o.dimensions)
            if not BODYWORK.match(bone):
                if bone.startswith("wheel_") or bone == "spare_wheel":
                    self.refine(o, 0)
                self.thin(o)
                self.shade(o)
                continue
            self.refine(o, w["step"] if SHELLS.match(o.name) else 0.26 if size > 0.4 else 0)
            for p in o.data.vertices:
                m = self.move((-p.co.y, p.co.z, p.co.x), bone)
                p.co = VL.W(*m)
            self.thin(o)
            if bone in ajar:
                h = VL.W(*v.bones[bone]["pos"])
                o.data.transform(Matrix.Translation(h) @ Matrix.Rotation(math.radians(ajar[bone]), 4, "Z") @ Matrix.Translation(-h))
            self.shade(o)
        for i, o in enumerate(v.parts):                                                # parts were removed and added: number them again
            self.colour(o)
            at = o.data.attributes.get("part") or o.data.attributes.new("part", "INT", "FACE")
            at.data.foreach_set("value", [i] * len(o.data.polygons))

    def thin(self, o):
        """Bent metal needs far fewer triangles than clean metal: drop the ones that carry least shape."""
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if n < 60 or o.name.startswith(("cord_", "seat_wire")):
            return
        m = o.modifiers.new("thin", "DECIMATE")
        m.ratio = self.w["keep"]["shell" if SHELLS.match(o.name) else "wheel" if o.name.startswith(("wheel_", "spare")) else "part"]
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=m.name)

    def shade(self, o):
        for q in list(o.vertex_groups):                                                # booleans and cuts leave new vertices without a bone
            q.add(range(len(o.data.vertices)), 1.0, "REPLACE")
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(33))

    def colour(self, o):
        """Shape-stage colours: bare grey, rust, soot. The texture stage replaces them."""
        me = o.data
        at = me.color_attributes["Color"]
        key = self.v.meta[o.name][1]
        steel = key in ("steel", "shaft", "spring", "chrome")
        for lp in me.loops:
            c = me.vertices[lp.vertex_index].co
            q = Vector((c.x, c.y, c.z))
            n = noise.fractal(q * 2.6 + self.off, 1.0, 2.0, 4)
            m = noise.fractal(q * 1.3 - self.off, 1.0, 2.0, 3)
            ash, rust, soot = Vector((0.30, 0.285, 0.27)), Vector((0.20, 0.095, 0.045)), Vector((0.022, 0.020, 0.019))
            x = ash.lerp(rust, smooth((n + 0.28) / 0.5))
            x = x.lerp(soot, smooth((m + 0.20 + 0.30 * (c.z - 1.0)) / 0.45) * 0.94)
            if key in ("dark", "interior", "rubber"):
                x = x.lerp(soot, 0.45)
            if steel:
                x = x.lerp(rust, 0.45)
            at.data[lp.index].color = (*x, 1)


def apply(v, spec):
    Wreck(v, spec).run()


def manifest(base, spec, co, bone_of, heads):
    """Replace the driving record with what a wreck needs: how it settles, what comes loose, where fire sits. glTF axes."""
    import numpy as np
    import wreck_settle as WS
    w, bone_of = spec["wreck"], np.array(bone_of)
    fwd = np.stack([-co[:, 1], co[:, 2], co[:, 0]], 1)

    def pose(points):
        drop, p, r = WS.settle(points)
        a, b = p / 2, r / 2                                                             # turn about X (nose down), after a turn about Z (lean right)
        q = [math.sin(a) * math.cos(b), -math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(a) * math.cos(b)]
        return {"position": [0, round(-drop, 4), 0], "quaternion": [round(x, 5) for x in q], "noseDownDeg": round(math.degrees(p), 2), "leanRightDeg": round(math.degrees(r), 2)}

    loose = []
    for b, kg in w["loose"].items():
        h, turn = heads[b], math.radians(w["ajar"].get(b, 0))
        p = co[bone_of == b] - np.array(h)
        c, s = math.cos(-turn), math.sin(-turn)                                          # measured square to the part, then turned back with it
        p = np.stack([c * p[:, 0] - s * p[:, 1], s * p[:, 0] + c * p[:, 1], p[:, 2]], 1)
        lo, hi = p.min(0), p.max(0)
        m, c, s = (lo + hi) / 2, math.cos(turn), math.sin(turn)
        m = (c * m[0] - s * m[1], s * m[0] + c * m[1], m[2])
        d = hi - lo
        loose.append({"bone": b, "massKg": kg, "box": {"centre": [round(float(x), 4) for x in (m[0], m[2], -m[1])], "size": [round(float(x), 4) for x in (d[0], d[2], d[1])],
                                                      "yawDeg": round(math.degrees(turn), 1)}})
    gone = np.isin(bone_of, list(w["loose"]))
    full = base["vehicle"]
    base["nodes"] = []
    base["provenance"]["sources"] = ["Authored in this repo by script (art/vehicles/patrol_generic/scripts, wreck pass)"]
    base["vehicle"] = {k: full[k] for k in ("body", "wheelbase", "track", "bounds")}
    base["wreck"] = {"of": w["of"], "settle": {"whole": pose(fwd), "partsGone": pose(fwd[~gone])}, "loose": loose,
                     "effects": [{"name": n, "at": VL.gltf(p)} for n, p in w["effects"].items()]}
