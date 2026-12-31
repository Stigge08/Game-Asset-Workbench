"""Vehicle stage 03: seat check. Puts a shipped character in each seat, reaching for the real contact
points, and measures whether they fit: overlaps, clearances, joint angles, reach and what they can see.
Poses are `seating` in vehicle.json. `seatCheck` names the parts to touch, the roof and what to cut away for the pictures.

blender -b source/<name>.blend --python _template/stages/seat_check.py -- <asset dir> <character glb> <seat> [measure|render]
"""
import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vehicle_lib as VL  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

W = VL.W
asset, char, seat, mode = (sys.argv[sys.argv.index("--") + 1:] + ["measure"])[:4]
asset, char = Path(asset).resolve(), Path(char).resolve()
spec = json.loads((asset / "vehicle.json").read_text())
CHECK = spec.get("seatCheck", {})
truck, rig = bpy.data.objects[spec["name"]], bpy.data.objects[f"{spec['name']}_rig"]
PARTS = list(truck["parts"])
node = {b.name: b.head_local.copy() for b in rig.data.bones}
X = Vector((1, 0, 0))
if "faces" in spec["seating"][seat]:                                           # who looks out to a side: turn the vehicle instead, so forward is where he looks
    face = Matrix.Rotation(math.radians({"left": -90, "right": 90}[spec["seating"][seat]["faces"]]), 4, "Z")
    truck.data.transform(truck.matrix_world.inverted() @ face @ truck.matrix_world)
    node = {n: face @ p for n, p in node.items()}

# ---------------------------------------------------------------- character
plain = asset / "source" / f"{char.stem}_plain_{seat}.glb"
subprocess.run(["node", str(Path(__file__).with_name("unpack.mjs")), str(char), str(plain)], check=True)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(plain), bone_heuristic="BLENDER")
new = [o for o in bpy.data.objects if o not in before]
plain.unlink()
arm = next(o for o in new if o.type == "ARMATURE")
meshes = {o.name.split(".")[0]: o for o in new if o.type == "MESH" and o.find_armature() is arm}
for o in new:
    if o.type == "MESH" and o not in meshes.values():
        bpy.data.objects.remove(o)
arm.animation_data_clear()
LOOK = {"body": (0.45, 0.27, 0.19), "clothing": (0.24, 0.24, 0.15), "gear": (0.13, 0.11, 0.07), "helmet": (0.20, 0.18, 0.12), "headset": (0.03, 0.03, 0.03), "hair_helmet": (0.05, 0.03, 0.02)}
for n, o in list(meshes.items()):
    if n not in LOOK:
        o.hide_render = o.hide_viewport = True
        meshes.pop(n)
        continue
    m = bpy.data.materials.new(f"crew_{n}")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*LOOK[n], 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    o.data.materials.clear()
    o.data.materials.append(m)
B = arm.data.bones
A = arm.matrix_world
rest = {b.name: A @ b.head_local for b in B}
order = [b for b in B if not b.parent]
for b in order:
    order.extend(b.children)

# ---------------------------------------------------------------- pose: turns in world space, relative to the rest pose
turn: dict[str, Quaternion] = {}
at: dict[str, Vector] = {}


def pitch(deg):
    """+ leans forward (nose or toes down)."""
    return Quaternion(X, math.radians(deg))


def place(name):
    b = B[name]
    if b.parent is None:
        at[name], turn[name] = rest[name].copy(), Quaternion()
        return
    p = b.parent.name
    if name not in at:
        at[name] = at[p] + turn[p] @ (rest[name] - rest[p])
    turn.setdefault(name, turn[p].copy())


def frame(d, n):
    d = d.normalized()
    n = (n - d * n.dot(d)).normalized()
    return Matrix((d, n, d.cross(n))).transposed()


def swing(d0, n0, d1, n1):
    return (frame(d1, n1) @ frame(d0, n0).inverted()).to_quaternion()


def limb(top, mid, end, target, pole, rest_pole, report):
    """Two-bone reach: end joint to target, middle joint bending towards pole."""
    place(top)
    a, l1, l2 = at[top], (rest[mid] - rest[top]).length, (rest[end] - rest[mid]).length
    d = target - a
    dist = min(d.length, (l1 + l2) * 0.999)
    report["reach_pct"] = round(100 * d.length / (l1 + l2))
    d.normalize()
    p = (pole - d * pole.dot(d)).normalized()
    c = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    elbow = a + d * (l1 * c) + p * (l1 * math.sqrt(max(0, 1 - c * c)))
    hand = a + d * dist
    n0, n1 = (rest[end] - rest[top]).cross(rest_pole), d.cross(p)
    turn[top] = swing(rest[mid] - rest[top], n0, elbow - a, n1)
    at[mid], turn[mid] = elbow, swing(rest[end] - rest[mid], n0, hand - elbow, n1)
    at[end] = hand
    report["bend_deg"] = round(180 - math.degrees((a - elbow).angle(hand - elbow)))


def hand_frame(s):
    """Finger direction and thumb-side direction in the rest pose."""
    return rest[f"middle_01_{s}"] - rest[f"hand_{s}"], rest[f"index_01_{s}"] - rest[f"pinky_01_{s}"]


def grip(s, palm, fingers, thumb_side, curl, report, pole=None):
    """Palm centre (socket_hand) on a point, fingers and thumb side along the given directions."""
    k = 1 if s == "l" else -1
    q = swing(*hand_frame(s), fingers, thumb_side)
    wrist = palm - q @ (rest[f"socket_hand_{s}"] - rest[f"hand_{s}"])
    limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", wrist, pole or W(-0.2, -1, k * 0.55), W(-1, -0.35, 0), report)
    turn[f"hand_{s}"] = q
    f = fingers.normalized()
    t = (thumb_side - f * thumb_side.dot(f)).normalized()
    palm_n = f.cross(t) * k                                                  # points out of the palm
    ax = f.cross(palm_n)
    for fg in ("index", "middle", "ring", "pinky"):
        for i, a in enumerate(curl, 1):
            turn[f"{fg}_{i:02d}_{s}"] = Quaternion(ax, math.radians(a)) @ q
    for i, a in enumerate((0.12, 0.3, 0.5), 1):
        turn[f"thumb_{i:02d}_{s}"] = Quaternion(ax, math.radians(a * curl[0])) @ q
    fore = at[f"hand_{s}"] - at[f"lowerarm_{s}"]
    report["wrist_deg"] = round(math.degrees(fore.angle(f)))


def leg(s, heel, toes_up, report, out=0.12, yaw=0):
    """Heel on a floor point, foot pitched toes up."""
    k = 1 if s == "l" else -1
    q = Quaternion((0, 0, 1), math.radians(k * yaw)) @ pitch(-toes_up)
    ankle = heel - q @ (W(-0.045, 0, 0) - Vector((0, 0, rest[f"foot_{s}"].z)))
    limb(f"thigh_{s}", f"calf_{s}", f"foot_{s}", ankle, W(1, 0.6, k * out), W(1, 0, 0), report)
    turn[f"foot_{s}"] = q
    report["ankle_deg"] = round(math.degrees((at[f"calf_{s}"] - at[f"foot_{s}"]).angle(q @ (rest[f"ball_{s}"] - rest[f"foot_{s}"]))))


hip = node[f"seat_{seat}"]
stats: dict[str, dict] = {k: {} for k in ("arm_l", "arm_r", "leg_l", "leg_r")}
P = spec["seating"][seat]
place("root")
# The hip joints sit on the seat's hip point.
turn["pelvis"] = pitch(P["pelvis"])
mid = (rest["thigh_l"] + rest["thigh_r"]) / 2
at["pelvis"] = hip - turn["pelvis"] @ (mid - rest["pelvis"])
for b, a in zip(("spine_01", "spine_02", "spine_03", "neck_01", "head"), P["spine"]):
    turn[b] = pitch(a)
    place(b)
for s, k in (("l", 1), ("r", -1)):
    place(f"clavicle_{s}")
    turn[f"clavicle_{s}"] = Quaternion((0, 0, 1), math.radians(-k * P.get("shoulders_fwd", 8))) @ turn["spine_03"]
    lg = P["legs"][s]
    leg(s, W(*lg["heel"]), lg["toes_up"], stats[f"leg_{s}"], lg.get("out", 0.12), lg.get("yaw", 6))
    h = P["hands"][s]
    if h["on"] == "wheel":                                                    # hands near ten and two, fingers wrapped over the rim
        axis = (rig.data.bones["steering_wheel"].tail_local - rig.data.bones["steering_wheel"].head_local).normalized()
        c = node["steering_wheel"]
        a = math.radians(h["clock"])
        up_plane = X.cross(axis)
        up_plane = up_plane if up_plane.z > 0 else -up_plane
        radial = X * (k * math.cos(a)) + up_plane * math.sin(a)
        tangent = up_plane * math.cos(a) - X * (k * math.sin(a))
        palm = c + radial * (0.19 + 0.012) + axis * 0.012
        grip(s, palm, -axis * 0.80 - radial * 0.45 + up_plane * 0.15, tangent, (62, 118, 150), stats[f"arm_{s}"])
    else:
        grip(s, W(*h["palm"]), W(*h["fingers"]), W(*h["thumb"]), h.get("curl", (18, 30, 38)), stats[f"arm_{s}"], W(*h["elbow"]) if "elbow" in h else None)
for b in order:
    n = b.name
    if n.startswith("helper_"):
        kind, s = n.split("_")[1:]
        up, me = {"deltoid": ("clavicle", "upperarm"), "elbow": ("upperarm", "lowerarm"), "knee": ("thigh", "calf"), "glute": ("pelvis", "thigh")}[kind]
        up = turn[up] if up == "pelvis" else turn[f"{up}_{s}"]
        turn[n] = up.slerp(turn[f"{me}_{s}"], 0.5)
    elif n.startswith("lowerarm_twist"):
        s = n[-1]
        rel = turn[f"lowerarm_{s}"].inverted() @ turn[f"hand_{s}"]
        ax = (rest[f"hand_{s}"] - rest[f"lowerarm_{s}"]).normalized()
        tw = 2 * math.atan2(Vector((rel.x, rel.y, rel.z)).dot(ax), rel.w)
        tw = (tw + math.pi) % (2 * math.pi) - math.pi
        stats[f"arm_{s}"]["forearm_twist_deg"] = round(math.degrees(tw))
        turn[n] = turn[f"lowerarm_{s}"] @ Quaternion(ax, tw / 2)
    place(n)
Ai, arm_pose = A.inverted(), {}
for b in order:
    pb = arm.pose.bones[b.name]
    m = Matrix.Translation(at[b.name]) @ turn[b.name].to_matrix().to_4x4() @ (A @ b.matrix_local).to_quaternion().to_matrix().to_4x4()
    pb.rotation_mode = "QUATERNION"
    want = Ai @ m
    pb.matrix_basis = b.convert_local_to_pose(want, b.matrix_local, invert=True) if b.parent is None else b.convert_local_to_pose(
        want, b.matrix_local, parent_matrix=arm_pose[b.parent.name], parent_matrix_local=b.parent.matrix_local, invert=True)
    arm_pose[b.name] = want
bpy.context.view_layer.update()
err = max(((A @ arm.pose.bones[n].head) - at[n]).length for n in ("hand_l", "hand_r", "foot_l", "foot_r", "head"))
assert err < 0.002, f"pose does not match the solve ({err:.3f} m)"

torso, thigh = at["neck_01"] - at["pelvis"], at["calf_r"] - at["thigh_r"]
stats["torso"] = {"recline_deg": round(math.degrees(torso.angle(Vector((0, 0, 1))))), "hip_flexion_deg": round(180 - math.degrees(torso.angle(thigh)))}
eye = at["head"] + turn["head"] @ (rest["socket_head"] - rest["head"])

# ---------------------------------------------------------------- measure
me = truck.data
part = np.zeros(len(me.polygons), int)
me.attributes["part"].data.foreach_get("value", part)
co = [v.co.copy() for v in me.vertices]
trees = {}
for i, name in enumerate(PARTS):
    f = [list(me.polygons[j].vertices) for j in np.nonzero(part == i)[0]]
    used = {q for p in f for q in p}
    lo, hi = (Vector([fn(co[q][a] for q in used) for a in range(3)]) for fn in (min, max))
    remap = {q: j for j, q in enumerate(used)}
    trees[name] = (BVHTree.FromPolygons([co[q] for q in used], [[remap[q] for q in p] for p in f]), lo, hi)

if mode == "measure":
    dg = bpy.context.evaluated_depsgraph_get()
    hits, near, back, top = {}, {}, {}, 0.0
    own = trees.get(f"seat_back_{seat}")
    ahead = W(1, 0, 0)
    for n, o in meshes.items():
        ev = o.evaluated_get(dg)
        m = ev.to_mesh()
        pts = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", pts)
        mw = np.array(o.matrix_world)
        pts = pts.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        groups = [g.name for g in o.vertex_groups]
        lead = [groups[max(v.groups, key=lambda g: g.weight).group] if v.groups else "?" for v in o.data.vertices]
        top = max(top, max(pts[:, 2]))
        for i, p in enumerate(pts):
            if any(w in lead[i] for w in ("arm", "hand", "thigh", "calf", "_0")) and "spine" not in lead[i]:
                continue
            row = round((p[2] - hip.z) * 10)
            back[row] = min(back.get(row, 9), -p[1] + hip.y)
            if own:                                                              # own backrest: how far past its front face
                h = own[0].ray_cast(Vector(p) + ahead * 0.5, -ahead)
                d = 0 if h[0] is None else (Vector(p) - h[0]).dot(-ahead)
                if d > hits.get((f"seat_back_{seat}", "torso"), (0,))[0]:
                    hits[(f"seat_back_{seat}", "torso")] = (d, Vector(p))
        for name, (tree, lo, hi) in trees.items():
            if own and tree is own[0]:
                continue
            idx = np.nonzero(np.all((pts > np.array(lo) - 0.06) & (pts < np.array(hi) + 0.06), axis=1))[0]
            for i in idx:
                p = Vector(pts[i])
                c, nrm, _, d = tree.find_nearest(p)
                if (p - c).dot(nrm) < 0:
                    # Really inside, not just behind an edge: a ray out must cross the surface an odd number of times.
                    q, count = p, 0
                    while count < 9:
                        h = tree.ray_cast(q, Vector((0.137, 0.291, 0.947)))
                        if h[0] is None:
                            break
                        q, count = h[0] + Vector((0.137, 0.291, 0.947)) * 1e-4, count + 1
                    if count % 2:
                        k = (name, f"{n}:{lead[i]}")
                        if d > hits.get(k, (0,))[0]:
                            hits[k] = (d, p.copy())
                        continue
                k = (name, n)
                if d < near.get(k, 9):
                    near[k] = d
        ev.to_mesh_clear()
    for n in ("gunner_strap", "pedal_throttle", "gunner_step"):                   # things he should be touching
        a = {w: round(d * 100, 1) for (m, w), d in near.items() if m == n and d < 0.03}
        b = {w: round(-h[0] * 100, 1) for (m, w), h in hits.items() if m == n}
        if a or b:
            print(f"  contact {n}: cm {a} {b}")
    soft = (f"seat_cushion_{seat}", f"seat_back_{seat}", "gunner_s")
    touch = ("steering_rim", "steering_spoke", "pedal_", "cab_floor", "mat_", "mount_post", "mg_grip_", *CHECK.get("touch", ()))
    lim = lambda n: 0.045 if n.startswith(soft) else 0.018 if n.startswith(touch) else 0.004     # noqa: E731
    print(f"\n=== {seat}: hip {[round(v, 3) for v in (-hip.y, hip.z, hip.x)]} eye {[round(v, 3) for v in (-eye.y, eye.z, eye.x)]}")
    for k, s in stats.items():
        print(f"  {k:7}", "  ".join(f"{a} {b}" for a, b in s.items()))
    bad = 0
    for (name, who), (d, p) in sorted(hits.items(), key=lambda h: -h[1][0]):
        ok = d <= lim(name)
        bad += not ok
        if not ok or d > 0.01:
            print(f"  {'ok ' if ok else 'BAD'} {who} is {d * 100:.1f} cm into {name} at fwd {-p.y:.2f} up {p.z:.2f} left {p.x:.2f}")
    free = sorted(((d, n, w) for (n, w), d in near.items() if not n.startswith(soft + touch)))
    print("  closest:", "; ".join(f"{w}-{n} {d * 100:.1f}" for d, n, w in free[:14]))
    print("  back behind hip, cm by height above hip:", " ".join(f"{k * 10:+d}:{-v * 100:.0f}" for k, v in sorted(back.items()) if -1 <= k <= 9))
    if "roof" in CHECK:                                                          # straight up from the crown of the helmet
        above = [h[0].z for n in CHECK["roof"][seat] for h in [trees[n][0].ray_cast(Vector((hip.x, eye.y, eye.z)), Vector((0, 0, 1)))] if h[0]]
        roof = Vector((0, 0, min(above, default=99)))                                # nothing above: he sits or stands in the open
    else:
        roof = trees["body_shell"][0].ray_cast(W(0.1, 1.5, hip.x), Vector((0, 0, 1)))[0]
    print(f"  top of helmet {top:.3f}, headroom {100 * (roof.z - top):.1f} cm" if seat != "gunner" or "roof" in CHECK else f"  top of helmet {top:.3f}")
    helm = [(d, n) for (n, w), d in near.items() if w == "helmet"]
    print("  helmet:", ", ".join(f"{n} {d * 100:.1f} cm" for d, n in sorted(helm)[:4]) or "nothing within 6 cm")
    # What the eyes see: glass is seen through, everything else blocks.
    solid = [(n, t[0]) for n, t in trees.items() if "glass" not in n and not n.startswith("windscreen_") or n == "windscreen_frame"]

    def look(az, el):
        d = W(math.cos(math.radians(el)) * math.cos(math.radians(az)), math.sin(math.radians(el)), math.cos(math.radians(el)) * math.sin(math.radians(az)))
        best = (99, "clear")
        for n, t in solid:
            h = t.ray_cast(eye, d)
            if h[0] is not None and h[3] < best[0]:
                best = (h[3], n)
        return best[1]
    down = {}
    for az in (-60, -40, -20, -10, 0, 10, 20, 40, 60, 90, -90, 180):
        el = 0.0
        first = look(az, el)
        if first != "clear":
            down[az] = f"level blocked by {first}"
            continue
        while el > -60 and look(az, el - 0.5) == "clear":
            el -= 0.5
        lowest, top = el, 0.0
        while top < 60 and look(az, top + 0.5) == "clear":
            top += 0.5
        down[az] = f"{lowest:.0f}..{top:+.0f} deg, ground from {eye.z / math.tan(math.radians(max(0.5, -lowest))):.1f} m (over {look(az, lowest - 0.5)})"
    for az, t in down.items():
        print(f"  view {az:4d}: {t}")
    print(f"  result: {'FITS' if not bad else f'{bad} overlaps to fix'}", flush=True)
elif CHECK:                                                                      # pictures with the near side cut away
    import bmesh
    v = VL.Vehicle.__new__(VL.Vehicle)
    v.renders = asset / "renders"
    side_, whole_mesh = hip.x if "faces" in P else 0, me.copy()
    mid = (-hip.y + 0.25, hip.z + 0.25, side_)
    bm = bmesh.new()
    bm.from_mesh(me)
    lay = bm.faces.layers.int["part"]
    cut = {i for i, n in enumerate(PARTS) if n.startswith(tuple(CHECK["cut"]))}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f[lay] in cut and f.calc_center_median().x > 0.10 if "faces" not in P else f.calc_center_median().x > side_ + 0.35)], context="FACES")
    bm.to_mesh(me)
    bm.free()
    v.render_views(f"03_seat_{seat}", {"side": ("ortho", mid, (0, 0, 1), 3.0), "cut34": ("persp", mid, (0.55, 0.45, 1), 4.0)})
    # From above, without roof and windscreen: both hands.
    bm = bmesh.new()
    bm.from_mesh(me)
    lay = bm.faces.layers.int["part"]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if PARTS[f[lay]].startswith(tuple(CHECK["open"])) or "faces" in P and f.calc_center_median().z > hip.z + 0.9], context="FACES")
    bm.to_mesh(me)
    bm.free()
    v.render_views(f"03_seat_{seat}", {"hands": ("persp", (-hip.y + 0.32, hip.z + 0.08, side_), (0.75, 1.25, 0.25), 1.9)})
    truck.data = whole_mesh                                                       # what the eyes see: the complete vehicle again
    cam = bpy.context.scene.camera
    cam.data.type, cam.data.lens_unit, cam.data.angle, cam.data.clip_start = "PERSP", "FOV", math.radians(90), 0.02
    for n in ("helmet", "headset", "hair_helmet"):
        meshes[n].hide_render = True
    head = meshes["body"].modifiers.new("nohead", "MASK")
    head.vertex_group, head.invert_vertex_group = "head", True
    z = W(-1, 0.12, 0).normalized()
    x = Vector((0, 0, 1)).cross(z).normalized()
    cam.matrix_world = Matrix.Translation(eye + W(0.03, 0, 0)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    bpy.context.scene.render.filepath = str(v.renders / f"03_seat_{seat}_eyes.png")
    bpy.ops.render.render(write_still=True)
else:
    hide = {"driver": ("cab_l", "door_fl", "door_rl", "mirror_arm_l", "mirror_arm2_l", "mirror_head_l"), "passenger": ("cab_r", "door_fr", "door_rr", "snorkel", "mirror_arm_r", "mirror_arm2_r", "mirror_head_r"),
            "rear_l": ("cab_l", "door_fl", "door_rl", "mirror_arm_l", "mirror_arm2_l", "mirror_head_l"),
            "gunner": ("cab_l", "door_fl", "door_rl", "mirror_arm_l", "mirror_arm2_l", "mirror_head_l", "seat_back_driver", "seat_back_rear_l", "seat_cushion_rear_l", "seat_base_rear_l")}[seat]
    v = VL.Vehicle.__new__(VL.Vehicle)
    v.renders = asset / "renders"
    s = -1 if seat == "passenger" else 1
    mid = (-hip.y + 0.25, 1.35 if seat != "gunner" else 1.5, 0)
    # From the seat first, with the whole truck.
    v.render_views(f"03_seat_{seat}", {})
    cam = bpy.context.scene.camera
    cam.data.type, cam.data.lens_unit, cam.data.angle, cam.data.clip_start = "PERSP", "FOV", math.radians(90), 0.02
    for o in ("helmet", "headset", "hair_helmet"):
        meshes[o].hide_render = True
    z = W(-1, 0.12 if seat != "gunner" else 0.1, 0).normalized()
    x = Vector((0, 0, 1)).cross(z).normalized()
    cam.matrix_world = Matrix.Translation(eye + W(0.03, 0, 0)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    bpy.context.scene.render.filepath = str(v.renders / f"03_seat_{seat}_eyes.png")
    head = meshes["body"].modifiers.new("nohead", "MASK")
    head.vertex_group, head.invert_vertex_group = "head", True
    bpy.ops.render.render(write_still=True)
    meshes["body"].modifiers.remove(head)
    for o in ("helmet", "headset", "hair_helmet"):
        meshes[o].hide_render = False
    cam.data.lens_unit, cam.data.clip_start = "MILLIMETERS", 0.1
    v.render_views(f"03_seat_{seat}", {"through": ("persp", (0.3, 1.3, 0), (1.0, 0.25, s * 0.8), 7.0)})
    # Then with the near side cut away.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    lay = bm.faces.layers.int["part"]
    gone = {i for i, n in enumerate(PARTS) if n in hide or n.startswith(tuple(h + "_" for h in hide if h.startswith("door")))}
    shell = {i for i, n in enumerate(PARTS) if n in ("body_shell", "cab_seam") or n.startswith("jamb")}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] in gone or (f[lay] in shell and min(q.co.x * s for q in f.verts) > 0.86 and max(q.co.y for q in f.verts) < 1.27 and min(q.co.y for q in f.verts) > -1.1)], context="FACES")
    bm.to_mesh(me)
    bm.free()
    v.render_views(f"03_seat_{seat}", {"side": ("ortho", mid, (0, 0, s), 2.6 if seat != "gunner" else 3.2), "cut34": ("persp", mid, (0.55, 0.30, s), 4.2)})
    if seat == "gunner":
        v.render_views(f"03_seat_{seat}", {"back": ("persp", (-0.3, 2.0, 0), (-1, 0.55, 0.5), 4.0)})
