"""Stage 07 - skin weights for a humanoid character.

    npm run char -- <character> --stage 07

Pass 07a:
  1. Body (`body`, full MakeHuman mesh): keep MakeHuman's game-engine joint weights and add
     - twist splits: part of each upper arm, forearm and thigh weight moves to its twist bone,
       ramping up along the bone, so twist spreads along the limb instead of pinching at one ring;
     - helper zones: the deltoid, elbow point, kneecap and gluteal fold get a share of their joint's
       weight with a smooth falloff (the helper sits halfway through the bend and holds volume).
  2. Soft meshes (shipped body, shirt, pants, cuffs, gloves, boots, pockets, hair): weights copied
     from the body surface (nearest point, interpolated across the triangle), restricted to the
     bones that may move each piece, then smoothed along the mesh. Cloth gets more smoothing than
     skin, because it bends in broader folds (realism reference section 6).
  3. Hard gear: 100 % on one bone (asset contract, rigid gear). Webbing that crosses a joint (the
     shoulder straps and the holster hanger) gets at most two bones.
  4. Every mesh: at most 4 influences, weights normalised, nothing unweighted.
  5. Stress poses with clipping counts and shaded renders.

Output: source/07_skin.blend, renders/07a_*.png, renders/07_skin_report.json
"""
import importlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.geometry import barycentric_transform  # noqa: E402,F401

import common as C  # noqa: E402

R = importlib.import_module("06_rig")   # pose helpers (rotate, move_to, reset_pose, poses)

PASS = "07a"
MAX_INF = 4
SIDES = ("l", "r")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def sided(names):
    return [n.replace("<s>", s) for n in names for s in SIDES] if any("<s>" in n for n in names) else names


# ------------------------------------------------------------------ gear assignment
# Rigid: 100 % to one bone.
RIGID = {
    "head": ["helmet_shell_low", "helmet_rail_l_low", "helmet_rail_r_low", "helmet_shroud_low",
             "helmet_nvg_mount_low", "helmet_loop_crown_low", "helmet_loop_back_low", "helmet_chinstrap_low",
             "headset_cup_l_low", "headset_cup_r_low", "headset_cushion_l_low", "headset_cushion_r_low",
             "headset_arm_l_low", "headset_arm_r_low", "headset_boom_low", "headset_mic_low",
             "eyes", "eyebrows", "eyelashes"],
    # The plate carrier rides the thorax as one unit (the thorax is near-rigid under it).
    "spine_03": ["plate_front_low", "plate_back_low", "cummerbund_low", "mag_pouch_0_low", "mag_pouch_1_low",
                 "mag_pouch_2_low", "magazine_0_low", "magazine_1_low", "magazine_2_low", "mag_placard_low",
                 "admin_pouch_low", "patch_panel_low", "radio_handset_low"],
    "pelvis": ["belt_low", "belt_buckle_low", "dangler_low"] + [
        f"pouch_{p}{part}_low" for p in ("front_l", "front_r", "rear_l", "rear_r", "ifak")
        for part in ("", "_flap", "_buckle")],
    "thigh_r": ["holster_platform_low", "holster_shell_low", "holster_channel_low", "holster_hood_low",
                "holster_buckle_0_low", "holster_buckle_1_low", "holster_thigh_strap_0_low",
                "holster_thigh_strap_1_low"],
}
for s in SIDES:
    RIGID.setdefault(f"helper_knee_{s}", []).append(f"kneepad_{s}_low")  # half the knee bend: stays on the kneecap
    RIGID.setdefault(f"thigh_{s}", []).append(f"kneepad_strap_upper_{s}_low")
    RIGID.setdefault(f"calf_{s}", []).append(f"kneepad_strap_lower_{s}_low")
    RIGID.setdefault(f"hand_{s}", []).append(f"knuckle_guard_{s}_low")
    RIGID.setdefault(f"lowerarm_twist_01_{s}", []).append(f"glove_strap_{s}_low")   # wrist strap on the cuff

# Soft: copied from the body. (allowed bones or None = any, max influences, smoothing passes)
LIMB = ["upperarm_<s>", "upperarm_twist_01_<s>", "lowerarm_<s>", "lowerarm_twist_01_<s>", "hand_<s>",
        "helper_deltoid_<s>", "helper_elbow_<s>", "clavicle_<s>"]
SOFT = {
    "body_game": (None, 4, 0),
    "shirt_low": (None, 4, 3),
    "pants_low": (None, 4, 3),
    "cuffs_low": (sided(LIMB), 4, 2),
    "gloves_low": (None, 4, 1),
    "boots_low": (sided(["calf_<s>", "foot_<s>", "ball_<s>"]), 3, 2),
    "boot_sole_l": (["foot_l", "ball_l"], 2, 1),
    "boot_sole_r": (["foot_r", "ball_r"], 2, 1),
    "hair_helmet": (["head", "neck_01"], 2, 2),
    "hair": (["head", "neck_01"], 2, 2),
    "shoulder_strap_l_low": (["spine_03", "clavicle_l"], 2, 3),
    "shoulder_strap_r_low": (["spine_03", "clavicle_r"], 2, 3),
}
# Holster hanger: a strap from the belt to the holster. Pelvis above the hip joint, thigh at the
# holster, ramped by height (weight copied from the body put thigh above the hip axis, which swung
# the strap back into the rear pouch when the hip flexed).
HANGER = ["holster_hanger_low", "holster_hanger_buckle_low"]
for s in SIDES:
    SOFT[f"pocket_sleeve_{s}_low"] = (sided(LIMB) + ["spine_03"], 4, 2)
    SOFT[f"pocket_thigh_{s}_low"] = ([f"thigh_{s}", f"thigh_twist_01_{s}", "pelvis"], 3, 2)
    SOFT[f"pocket_calf_{s}_low"] = ([f"calf_{s}"], 1, 0)       # on the shin, above the boot


SPINE = ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]
UNIFORM = {}      # stiff part on a soft carrier -> bones: every vertex takes the mean weight of the part


FIXED = {}        # stiff part -> its weights


def iron_rules():
    """The same tables for the iron outfits: parts are named by iron_gear.py."""
    names = sorted(o.name for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_low"))
    pick = lambda *p: [n for n in names if n.startswith(p)]  # noqa: E731
    RIGID["head"] += pick("helmet_")
    RIGID["spine_03"] += pick("kit_", "hold_smoke_")
    RIGID["thigh_l"] += pick("hold_pack_")
    FIXED.update({n: {"spine_01": 0.6, "pelvis": 0.4} for n in pick("flap_upper")})
    RIGID["pelvis"] += pick("flap_lower")
    RIGID["lowerarm_twist_01_l"] = RIGID.get("lowerarm_twist_01_l", []) + pick("arm_tablet", "arm_strap")
    FIXED.update({n: {"pelvis": 0.94, "thigh_l": 0.06} for n in pick("bag_") if n != "bag_strap_low"})      # stays upright beside the hip when he sits
    SOFT["bag_strap_low"] = (["spine_01", "spine_02", "spine_03", "clavicle_r", "pelvis"], 4, 4)
    LAYERS["shirt_low"] += pick("bag_strap")
    NET = ["spine_03", "neck_01"] + sided(["clavicle_<s>", "helper_deltoid_<s>", "upperarm_<s>", "upperarm_twist_01_<s>"])
    SOFT.update({n: (NET, 4, 8) for n in pick("net_mantle", "net_leaves")})
    RIGID["spine_03"] += pick("net_mark")
    prune_rules({o.name for o in bpy.data.objects if o.type == "MESH"})


def rebel_rules():
    """The same tables for the rebel outfits: parts are named by rebel_gear.py."""
    here = {o.name for o in bpy.data.objects if o.type == "MESH"}
    names = sorted(n for n in here if n.endswith("_low"))
    pick = lambda *p: [n for n in names if n.startswith(p)]  # noqa: E731
    RIGID["head"] += pick("helmet_")
    if C.OUTFIT["body"] == "smock":                  # hangs on the long skirt, which rides up when he sits
        UNIFORM.update({n: ["pelvis", "thigh_l", "thigh_twist_01_l"] for n in pick("pouch_")})
    else:
        RIGID["pelvis"] += pick("pouch_")
    RIGID["spine_03"] += pick("rag_scarf_end", "rag_scarf_knot", "rag_cup")   # the cups go with the grenade sockets
    UNIFORM.update({n: SPINE for n in pick("rig_pouch", "rig_cartridge")})
    HEAD = ["head", "neck_01", "spine_03", "clavicle_l", "clavicle_r"]
    for n in pick("rig_belt", "rig_strap", "rig_bandolier"):
        SOFT[n] = (SPINE, 4, 4)
    for n in pick("rag_vest", "rag_placket", "rag_armhole", "rag_chest"):
        SOFT[n] = (None, 4, 3)
    for n in pick("rag_collar"):
        SOFT[n] = (["neck_01", "spine_03", "clavicle_l", "clavicle_r"], 4, 4)
    for n in pick("rag_hood"):
        SOFT[n] = (HEAD, 4, 8)
    for n in pick("rag_sash"):
        SOFT[n] = (["pelvis", "spine_01"], 2, 2)
    for n in pick("rag_hem"):
        SOFT[n] = (sided(["thigh_<s>", "thigh_twist_01_<s>"]) + ["pelvis"], 4, 6)
    SOFT["rag_scarf_low"] = (["head", "neck_01", "spine_03"], 3, 3)
    for s in SIDES:
        SOFT[f"rag_wrist_{s}_low"] = ([f"lowerarm_{s}", f"lowerarm_twist_01_{s}", f"hand_{s}"], 3, 2)
        SOFT[f"rag_armband_{s}_low"] = ([n.replace("<s>", s) for n in LIMB], 4, 1)
        RIGID[f"calf_{s}"].append(f"rag_shin_{s}_low")
    # The skirt goes with the leg where it lies over the holster's straps and buckles.
    ANCHORS["rag_hem_low"] = [(n, "thigh_r") for n in pick("holster_thigh_strap", "holster_buckle_0", "holster_buckle_1")]
    LAYERS["shirt_low"] += pick("rag_vest", "rig_belt", "rig_bandolier", "rag_wrist", "rag_armband", "rag_sash")
    LAYERS["pants_low"] += pick("rag_hem", "rag_shin")
    # The classes (rebel_class.py): scrap plates that follow the arm, and what hangs on the chest strap as one piece.
    SOFT.update({n: (SPINE, 4, 4) for n in pick("kit_strap", "kit_belt")})
    FIXED.update({n: {"spine_03": 0.7, "spine_02": 0.3} for n in pick("kit_") if not n.startswith(("kit_strap", "kit_belt"))})
    FIXED.update({n: {"pelvis": 0.94, "thigh_l": 0.06} for n in pick("bag_") if n != "bag_strap_low"})      # as the Iron Medic's
    SOFT.update({n: (["spine_01", "spine_02", "spine_03", "clavicle_r", "pelvis"], 4, 4) for n in pick("bag_strap")})
    SOFT.update({n: ([x.replace("<s>", "l") for x in LIMB], 4, 1) for n in pick("rag_sleeve_l")})
    LAYERS["shirt_low"] += pick("bag_strap")
    RIGID["thigh_l"] += pick("hold_pack")            # holders go with the places for packs and smoke (contract, section 3)
    RIGID["spine_03"] += pick("hold_smoke")
    for s in SIDES:
        FIXED.update({n: {f"clavicle_{s}": 0.35, f"helper_deltoid_{s}": 0.65} for n in pick(f"guard_top_{s}")})
        FIXED.update({n: {f"helper_deltoid_{s}": 0.5, f"upperarm_{s}": 0.5} for n in pick(f"guard_arm_{s}")})
    LAYERS["shirt_low"] += pick("kit_strap")
    prune_rules(here, pick("rag_wrist"))


def prune_rules(here, follow=()):
    """Drop from the tables what this outfit does not have."""
    for table in (RIGID, LAYERS, ANCHORS):
        for k, v in list(table.items()):
            table[k] = list(dict.fromkeys(x for x in v if (x[0] if isinstance(x, tuple) else x) in here))
            if k in ("shirt_low", "pants_low") and k not in here:
                del table[k]
    for n in [n for n in SOFT if n not in here]:
        del SOFT[n]
    SKIN_FOLLOWS[:] = [n for n in SKIN_FOLLOWS + list(follow) if n in here]
    GEAR_PAIRS[:] = [p for p in GEAR_PAIRS if p[0] in here and p[1] in here]


# ------------------------------------------------------------------ weight helpers
def read_weights(o, deform):
    names = {g.index: g.name for g in o.vertex_groups}
    return [{names[g.group]: g.weight for g in v.groups if names[g.group] in deform and g.weight > 1e-5}
            for v in o.data.vertices]


def write_weights(o, weights, deform):
    for g in list(o.vertex_groups):
        if g.name in deform:
            o.vertex_groups.remove(g)
    groups = {}
    for i, w in enumerate(weights):
        for n, x in w.items():
            g = groups.get(n) or o.vertex_groups.new(name=n)
            groups[n] = g
            g.add([i], x, "REPLACE")


def limit_normalise(w, n=MAX_INF, allowed=None):
    if allowed is not None:
        w = {k: v for k, v in w.items() if k in allowed}
    w = dict(sorted(w.items(), key=lambda kv: -kv[1])[:n])
    t = sum(w.values())
    return {k: v / t for k, v in w.items()} if t > 0 else {}


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def along(bone, p):
    h, t = bone.head_local, bone.tail_local
    d = t - h
    return (p - h).dot(d) / d.length_squared


# ------------------------------------------------------------------ 1. body
def body_mesh_co(body):
    """Rest-pose positions with the MakeHuman shape keys, same vertex order (mask off)."""
    masks = [m for m in body.modifiers if m.type == "MASK"]
    for m in masks:
        m.show_viewport = False
    arm = [m for m in body.modifiers if m.type == "ARMATURE"]
    for m in arm:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    e = body.evaluated_get(dg)
    me = e.to_mesh()
    co = [body.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles] if me.loop_triangles else None
    if tris is None:
        me.calc_loop_triangles()
        tris = [tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    for m in masks + arm:
        m.show_viewport = True
    return co, tris


# (twist bone, parent, ramp start, ramp end, share of the parent weight at the end of the ramp)
TWIST = [("upperarm_twist_01_<s>", "upperarm_<s>", 0.30, 0.85, 0.75),
         ("lowerarm_twist_01_<s>", "lowerarm_<s>", 0.15, 0.95, 0.90),
         ("thigh_twist_01_<s>", "thigh_<s>", 0.25, 0.85, 0.70)]
# (helper, parent whose weight it shares, radius m, share at the centre, side test)
HELPERS = [("helper_deltoid_<s>", "upperarm_<s>", 0.060, 0.25),
           ("helper_elbow_<s>", "lowerarm_<s>", 0.045, 0.40),
           ("helper_knee_<s>", "calf_<s>", 0.055, 0.40),
           ("helper_glute_<s>", "thigh_<s>", 0.085, 0.40)]


def weight_body(rig, body, deform, report):
    B = rig.data.bones
    co, tris = body_mesh_co(body)
    W = read_weights(body, deform)
    moved = {}
    for s in SIDES:
        for tw, par, a, b, share in TWIST:
            tw, par = tw.replace("<s>", s), par.replace("<s>", s)
            pb = B[par]
            n = 0
            for i, w in enumerate(W):
                x = w.get(par, 0.0)
                if x <= 0:
                    continue
                f = share * smoothstep(a, b, along(pb, co[i]))
                if f > 0:
                    w[par] = x * (1 - f)
                    w[tw] = w.get(tw, 0.0) + x * f
                    n += 1
            moved[tw] = n
        for hp, par, r, share in HELPERS:
            hp, par = hp.replace("<s>", s), par.replace("<s>", s)
            # Zone centre: the helper's head, except the knee helper (at the joint centre), whose
            # zone is the kneecap 5 cm in front of it.
            c = B[hp].head_local + (Vector((0, -0.05, 0)) if hp.startswith("helper_knee") else Vector())
            # The parent's weight is shared, and so is the weight of the bone across the joint
            # (the helper sits between the two).
            other = B[par].parent.name if not hp.startswith("helper_glute") else "pelvis"
            n = 0
            for i, w in enumerate(W):
                d = (co[i] - c).length
                if d >= r:
                    continue
                f = share * (1 - smoothstep(0.0, r, d))
                for src in (par, other):
                    x = w.get(src, 0.0)
                    if x > 0:
                        w[src] = x * (1 - f)
                        w[hp] = w.get(hp, 0.0) + x * f
                n += 1
            moved[hp] = n
    W = [limit_normalise(w) for w in W]
    write_weights(body, W, deform)
    report["body_vertices_per_new_bone"] = moved
    return co, tris, W


# ------------------------------------------------------------------ 2. soft transfer
def smooth_weights(o, W, passes, factor=0.5):
    if passes <= 0:
        return W
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    nbr = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
    bm.free()
    for _ in range(passes):
        new = []
        for i, w in enumerate(W):
            if not nbr[i]:
                new.append(w)
                continue
            avg = {}
            for j in nbr[i]:
                for k, x in W[j].items():
                    avg[k] = avg.get(k, 0.0) + x / len(nbr[i])
            keys = set(w) | set(avg)
            new.append({k: (1 - factor) * w.get(k, 0.0) + factor * avg.get(k, 0.0) for k in keys})
        W = new
    return W


def transfer(o, tree, tris, body_co, body_W, allowed, n, passes):
    out = []
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        hit, _, fi, _ = tree.find_nearest(p)
        a, b, c = tris[fi]
        # Barycentric weights of the nearest point in its triangle.
        pa, pb, pc = body_co[a], body_co[b], body_co[c]
        v0, v1, v2 = pb - pa, pc - pa, hit - pa
        d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
        d20, d21 = v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01 or 1e-12
        wb = (d11 * d20 - d01 * d21) / den
        wc = (d00 * d21 - d01 * d20) / den
        wa = 1 - wb - wc
        w = {}
        for idx, bw in ((a, wa), (b, wb), (c, wc)):
            for k, x in body_W[idx].items():
                w[k] = w.get(k, 0.0) + x * max(bw, 0.0)
        out.append(limit_normalise(w, 8, allowed) or limit_normalise(w, 8))
    out = smooth_weights(o, out, passes)
    return [limit_normalise(w, n, allowed) or limit_normalise(w, n) for w in out]


# Anchors (realism reference: anchor and tension map). Cloth under a rigid band is held by that
# band's bone: full weight within ANCHOR_IN of the band surface, fading to none at ANCHOR_OUT.
ANCHOR_IN, ANCHOR_OUT = 0.020, 0.050
ANCHORS = {
    "shirt_low": [("belt_low", "pelvis"), ("plate_front_low", "spine_03"), ("plate_back_low", "spine_03"),
                  ("cummerbund_low", "spine_03")],
    "pants_low": [("belt_low", "pelvis"), ("holster_thigh_strap_0_low", "thigh_r"),
                  ("holster_thigh_strap_1_low", "thigh_r"), ("holster_platform_low", "thigh_r")]
                 + [(f"kneepad_strap_upper_{s}_low", f"thigh_{s}") for s in SIDES]
                 + [(f"kneepad_strap_lower_{s}_low", f"calf_{s}") for s in SIDES]
                 + [(f"kneepad_{s}_low", f"helper_knee_{s}") for s in SIDES],      # last: the pad wins
}
# Skin hidden under these garments' edges copies the garment's weights, so it cannot poke out.
SKIN_FOLLOWS = ["shirt_low", "pants_low", "gloves_low", "cuffs_low", "boots_low"]


def hang_free(o, W, much=0.62):
    """Strips tied to a net: the top goes with the cloth, the tip more with the body, so that it falls when the arm is raised."""
    link = list(range(len(o.data.vertices)))

    def root(i):
        while link[i] != i:
            link[i] = link[link[i]]
            i = link[i]
        return i
    for e in o.data.edges:
        a, b = (root(i) for i in e.vertices)
        link[a] = b
    strips = {}
    for v in o.data.vertices:
        strips.setdefault(root(v.index), []).append((v.index, o.matrix_world @ v.co))
    out = [dict(w) for w in W]
    for part in strips.values():
        top = max(part, key=lambda q: q[1].z)[1]
        far = max((q - top).length for _, q in part) or 1.0
        side = "l" if top.x > 0 else "r"
        base = {}                                    # one weight for the whole top, or the strip shears
        near = [W[i] for i, q in part if (q - top).length < 0.35 * far]
        for w in near:
            for b, x in w.items():
                base[b] = base.get(b, 0.0) + x / len(near)
        for i, q in part:
            t = much * smoothstep(0.15, 1.0, (q - top).length / far)
            w = {b: x * (1 - t) for b, x in base.items()}
            for b, x in (("spine_03", 0.55), (f"clavicle_{side}", 0.45)):
                w[b] = w.get(b, 0.0) + x * t
            out[i] = w
    return out


def anchor(o, W):
    dg = bpy.context.evaluated_depsgraph_get()
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    n = 0
    for an, bone in ANCHORS.get(o.name, []):
        a = bpy.data.objects[an]
        tree = BVHTree.FromObject(a, dg)
        inv = a.matrix_world.inverted()
        for i, p in enumerate(co):
            hit, _, _, d = tree.find_nearest(inv @ p, ANCHOR_OUT)
            if hit is None:
                continue
            f = 1 - smoothstep(ANCHOR_IN, ANCHOR_OUT, d)
            w = {k: x * (1 - f) for k, x in W[i].items()}
            w[bone] = w.get(bone, 0.0) + f
            W[i] = w
            n += 1
    return W, n


def mesh_tris(o):
    me = o.data
    me.calc_loop_triangles()
    co = [o.matrix_world @ v.co for v in me.vertices]
    return co, [tuple(t.vertices) for t in me.loop_triangles]


def skin_follows_cloth(body_game, deform, report):
    """Body vertices lying under a garment (within 3 cm) take that garment's weights."""
    bco = [body_game.matrix_world @ v.co for v in body_game.data.vertices]
    BW = read_weights(body_game, deform)
    done = 0
    for cn in SKIN_FOLLOWS:
        c = bpy.data.objects[cn]
        cco, ctris = mesh_tris(c)
        tree = BVHTree.FromPolygons(cco, ctris)
        CW = read_weights(c, deform)
        for i, p in enumerate(bco):
            hit, nrm, fi, d = tree.find_nearest(p, 0.030)
            if hit is None or (p - hit).dot(nrm) > 0:
                continue
            a, b, cc = ctris[fi]
            w = {}
            for idx, bw in zip((a, b, cc), bary(cco[a], cco[b], cco[cc], hit)):
                for k, x in CW[idx].items():
                    w[k] = w.get(k, 0.0) + x * max(bw, 0.0)
            BW[i] = limit_normalise(w) or BW[i]
            done += 1
    write_weights(body_game, BW, deform)
    report["skin_vertices_following_cloth"] = done


def bary(pa, pb, pc, p):
    v0, v1, v2 = pb - pa, pc - pa, p - pa
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    d20, d21 = v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01 or 1e-12
    wb = (d11 * d20 - d01 * d21) / den
    wc = (d00 * d21 - d01 * d20) / den
    return 1 - wb - wc, wb, wc


# ------------------------------------------------------------------ checks
def influence_report(rig, deform, report):
    out, problems = {}, []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.parent != rig or o.name.endswith("_high") or o.name in ("body", "pants_sim",
                                                                                          "shirt_sim"):
            continue
        if not any(m.type == "ARMATURE" for m in o.modifiers):
            continue
        W = read_weights(o, deform)
        mx = max((len(w) for w in W), default=0)
        unw = sum(1 for w in W if not w)
        bad_sum = sum(1 for w in W if w and abs(sum(w.values()) - 1) > 1e-3)
        bones = sorted({k for w in W for k in w})
        out[o.name] = {"max_influences": mx, "unweighted": unw, "bones": bones if len(bones) <= 3 else len(bones)}
        if mx > MAX_INF or unw or bad_sum:
            problems.append([o.name, mx, unw, bad_sum])
    report["meshes"] = out
    report["influence_problems"] = problems


# Inner layer -> the layers over it. A vertex counts as covered by an outer layer when it lies
# under that layer (within 3 cm) at rest; in a pose it clips when it ends up more than 2 mm outside.
LAYERS = {
    "body_game": ["shirt_low", "pants_low", "gloves_low", "boots_low", "cuffs_low"],
    "shirt_low": ["plate_front_low", "plate_back_low", "cummerbund_low", "shoulder_strap_l_low",
                  "shoulder_strap_r_low", "cuffs_low", "gloves_low", "belt_low"],
    "pants_low": ["belt_low", "boots_low", "kneepad_l_low", "kneepad_r_low", "kneepad_strap_upper_l_low",
                  "kneepad_strap_upper_r_low", "kneepad_strap_lower_l_low", "kneepad_strap_lower_r_low",
                  "holster_thigh_strap_0_low", "holster_thigh_strap_1_low", "holster_platform_low"],
}


def evaluated_co(o, polys=False):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    co = [e.matrix_world @ v.co for v in me.vertices]
    pl = [tuple(p.vertices) for p in me.polygons] if polys else None
    e.to_mesh_clear()
    return (co, pl) if polys else co


def face_plane(co, poly):
    c = sum((co[i] for i in poly), Vector()) / len(poly)
    n = Vector()
    for k in range(len(poly)):                                # Newell normal
        a, b = co[poly[k]], co[poly[(k + 1) % len(poly)]]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return c, n.normalized()


def covered_pairs():
    """For each inner vertex under an outer layer at rest, remember the outer face above it. In a
    pose the vertex is measured against that same face, so an edge cannot flip the test."""
    pairs = {}
    for inner, outers in LAYERS.items():
        co = evaluated_co(bpy.data.objects[inner])
        for on in outers:
            oco, polys = evaluated_co(bpy.data.objects[on], polys=True)
            tree = BVHTree.FromPolygons(oco, polys)
            lst = []
            for i, p in enumerate(co):
                hit, _, fi, d = tree.find_nearest(p, 0.03)
                if hit is None:
                    continue
                c, n = face_plane(oco, polys[fi])
                if (p - c).dot(n) < 0:
                    lst.append((i, fi))
            if lst:
                pairs[(inner, on)] = lst
    return pairs


def clipping(pairs, tol=0.002):
    cos = {n: evaluated_co(bpy.data.objects[n]) for n in {k[0] for k in pairs}}
    out = {}
    for (inner, on), lst in pairs.items():
        oco, polys = evaluated_co(bpy.data.objects[on], polys=True)
        bad = 0
        for i, fi in lst:
            c, n = face_plane(oco, polys[fi])
            if (cos[inner][i] - c).dot(n) > tol:
                bad += 1
        if bad:
            out[f"{inner}>{on}"] = [bad, len(lst)]
    return out


# Gear against gear: vertices of the first piece inside the closed volume of the second.
GEAR_PAIRS = [(a, b) for a in ("holster_shell_low", "holster_hood_low", "holster_channel_low", "holster_platform_low",
                               "holster_hanger_low")
              for b in ("pouch_front_r_low", "pouch_rear_r_low", "belt_low", "pouch_ifak_low")] + [
    ("kneepad_l_low", "kneepad_strap_upper_l_low"), ("kneepad_r_low", "kneepad_strap_upper_r_low"),
    ("headset_cup_l_low", "plate_front_low"), ("headset_cup_r_low", "plate_front_low"),
    ("helmet_shell_low", "plate_back_low")]


def inside_count(a, b):
    aco = evaluated_co(bpy.data.objects[a])
    bco, polys = evaluated_co(bpy.data.objects[b], polys=True)
    tree = BVHTree.FromPolygons(bco, polys)
    lo = Vector((min(v.x for v in bco), min(v.y for v in bco), min(v.z for v in bco)))
    hi = Vector((max(v.x for v in bco), max(v.y for v in bco), max(v.z for v in bco)))
    n = 0
    for p in aco:
        if not all(lo[k] <= p[k] <= hi[k] for k in range(3)):
            continue
        hits, q = 0, p.copy()
        d = Vector((0.577, 0.577, 0.577))
        for _ in range(32):                      # ray parity
            hit, _, _, dist = tree.ray_cast(q, d)
            if hit is None:
                break
            hits += 1
            q = hit + d * 1e-5
        n += hits % 2
    return n


def gear_clipping(rest=None):
    """Vertices inside the other piece; with rest given, only the increase over the rest pose
    (the hanger loops over the belt by design)."""
    out = {}
    for a, b in GEAR_PAIRS:
        key = f"{a}>{b}"
        k = inside_count(a, b) - (rest or {}).get(key, 0)
        if k > 0:
            out[key] = k
    return out


# ------------------------------------------------------------------ stress poses
def pose_overhead(rig):
    """Arms raised sideways to about 150 degrees of abduction: the shoulder and underarm stress."""
    for s, sx in (("l", 1), ("r", -1)):
        R.rotate(rig, f"clavicle_{s}", -sx * Y, 20)
        R.rotate(rig, f"upperarm_{s}", -sx * Y, 90)
        du, dl = R.bdir(rig, f"upperarm_{s}"), R.bdir(rig, f"lowerarm_{s}")
        R.rotate(rig, f"lowerarm_{s}", du.cross(dl).normalized(), -30)


def pose_t_twist(rig):
    for s, sx in (("l", 1), ("r", -1)):
        R.rotate(rig, f"upperarm_{s}", -sx * Y, 45)
        dl = R.bdir(rig, f"lowerarm_{s}")
        R.rotate(rig, f"lowerarm_{s}", R.bdir(rig, f"upperarm_{s}").cross(dl).normalized(), -40)
        R.rotate(rig, f"hand_{s}", R.bdir(rig, f"hand_{s}"), sx * 70)          # forearm pronation
    R.rotate(rig, "spine_01", Z, 12)
    R.rotate(rig, "spine_02", Z, 5)
    R.rotate(rig, "neck_01", Z, 30)
    R.rotate(rig, "head", Z, 25)


def pose_sit(rig):
    """Hips 90, knees 110, elbows at their limit: the deep folds at the groin, knee and elbow."""
    for s in SIDES:
        rig[f"ik_leg_{s}"] = 0.0
        R.rotate(rig, f"thigh_{s}", -X, 90)
        R.rotate(rig, f"calf_{s}", X, 110)
        du, dl = R.bdir(rig, f"upperarm_{s}"), R.bdir(rig, f"lowerarm_{s}")
        R.rotate(rig, f"upperarm_{s}", R.orth(du.cross(-Y), du), 40)
        R.rotate(rig, f"lowerarm_{s}", du.cross(dl).normalized(), 95)


POSES = [("overhead", pose_overhead), ("t_twist", pose_t_twist), ("aim", None), ("crouch", None), ("sit", pose_sit)]


def stress(rig, body_game, report, shown):
    report["gear_clipping_rest"] = gear_clipping()
    pairs = covered_pairs()
    report["covered_vertices"] = {f"{k[0]}>{k[1]}": len(v) for k, v in pairs.items()}
    report["poses"] = {}
    for name, fn in POSES:
        R.reset_pose(rig)
        {"aim": R.pose_aim, "crouch": R.pose_squat}.get(name, fn)(rig)
        bpy.context.view_layer.update()
        report["poses"][name] = clipping(pairs)
        g = gear_clipping(report["gear_clipping_rest"])
        if g:
            report["poses"][name]["gear"] = g
        C.log(name, report["poses"][name])
        paths = C.render_views(f"{PASS}_{name}", views=("front", "left", "three_quarter_r"), res=(900, 1080),
                               frame=(-0.08, 2.40) if name == "overhead" else None)
        C.contact_sheet(paths, f"{PASS}_{name}")
        for p in paths:
            p.unlink()
        if name == "overhead":
            paths = C.render_views(f"{PASS}_{name}_shoulders", views=("front", "back"), res=(900, 700),
                                   frame=(1.15, 2.05))
            C.contact_sheet(paths, f"{PASS}_overhead_shoulders")
        if name == "sit":
            paths = C.render_views(f"{PASS}_{name}_joints", views=("left", "three_quarter_r"), res=(900, 800),
                                   frame=(0.25, 1.45))
            C.contact_sheet(paths, f"{PASS}_sit_joints")
    R.reset_pose(rig)


def lining_follows(o, W):
    """A hood is two layers a few mm apart. The inner one takes the weights of the outer one over it, and no
    point follows the other side's collarbone: else the lining breaks through as dark holes when an arm is lifted."""
    me, mw = o.data, o.matrix_world
    W = [{b: x for b, x in w.items() if not (b == "clavicle_l" and (mw @ v.co).x < -0.05 or b == "clavicle_r" and (mw @ v.co).x > 0.05)} or w
         for v, w in zip(me.vertices, W)]
    faces = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], faces)
    out = list(W)
    for v in me.vertices:
        p = mw @ v.co
        axis = Vector((p.x, p.y + 0.04, p.z - min(p.z - 0.05, 1.70)))         # as stage 09 tells the lining
        if v.normal.dot(axis) >= 0:
            continue
        at, n, i, _ = tree.ray_cast(v.co - v.normal * 2e-4, -v.normal, 0.020)
        if at is None or n.dot(v.normal) > -0.5:
            continue
        near = [(1 / max(1e-5, (me.vertices[j].co - at).length), W[j]) for j in faces[i]]
        total, w = sum(q for q, _ in near), {}
        for q, one in near:
            for b, x in one.items():
                w[b] = w.get(b, 0.0) + x * q / total
        out[v.index] = w
    return out


# ------------------------------------------------------------------ main
def main():
    C.load_stage("06_rig")
    rig = bpy.data.objects["rig"]
    deform = {b.name for b in rig.data.bones if b.use_deform}
    report = {"stage": "07_skin", "pass": PASS}
    R.reset_pose(rig)
    if C.REBEL:
        rebel_rules()
    if C.IRON:
        iron_rules()

    body = bpy.data.objects["body"]
    body_co, tris, body_W = weight_body(rig, body, deform, report)
    tree = BVHTree.FromPolygons(body_co, tris)

    for bone, names in RIGID.items():
        for n in names:
            o = bpy.data.objects[n]
            write_weights(o, [{bone: 1.0}] * len(o.data.vertices), deform)
    for n, (allowed, k, passes) in SOFT.items():
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        W = transfer(o, tree, tris, body_co, body_W, set(allowed) if allowed else None, k, passes)
        if n.startswith("rag_hood"):                 # its lower edge lies on the shoulders and moves with the smock
            free = transfer(o, tree, tris, body_co, body_W, None, k, 2)
            base = rig.data.bones["neck_01"].head_local.z
            for i, v in enumerate(o.data.vertices):
                t = min(1.0, max(0.0, (base + 0.055 - (o.matrix_world @ v.co).z) / 0.070))
                W[i] = {b: (1 - t) * W[i].get(b, 0.0) + t * free[i].get(b, 0.0) for b in {*W[i], *free[i]}}
            W = [limit_normalise(w, k) for w in smooth_weights(o, W, 2)]
            W = [limit_normalise(w, k) for w in lining_follows(o, W)] if n == "rag_hood_low" else W
        if o.name in ANCHORS:
            W, na = anchor(o, W)
            W = smooth_weights(o, W, 1, 0.3)
            W = [limit_normalise(w, k) for w in W]
            report.setdefault("anchored_vertices", {})[o.name] = na
        if n.startswith("net_leaves"):
            W = [limit_normalise(w, k) for w in hang_free(o, W)]
        write_weights(o, W, deform)
    for n, bones in UNIFORM.items():
        o = bpy.data.objects[n]
        W = transfer(o, tree, tris, body_co, body_W, set(bones), 4, 0)
        mean = {}
        for w in W:
            for k, x in w.items():
                mean[k] = mean.get(k, 0.0) + x / len(W)
        write_weights(o, [limit_normalise(mean)] * len(W), deform)
    for n, w in FIXED.items():
        write_weights(bpy.data.objects[n], [w] * len(bpy.data.objects[n].data.vertices), deform)
    skin_follows_cloth(bpy.data.objects["body_game"], deform, report)
    # Every weighted mesh must be bound, including the render-hidden variant (bare-head `hair`, shown
    # when the helmet is off), which stage 06 skipped. Found in stage 09.
    bound = []
    for n in set(SOFT) | set(UNIFORM) | set(FIXED) | {n for v in RIGID.values() for n in v}:
        o = bpy.data.objects.get(n)
        if o is None or any(m.type == "ARMATURE" for m in o.modifiers):
            continue
        mw = o.matrix_world.copy()
        o.parent, o.parent_type = rig, "OBJECT"
        o.matrix_world = mw
        o.modifiers.new("Armature", "ARMATURE").object = rig
        bound.append(n)
    report["bound_in_07"] = sorted(bound)
    hip_z = rig.data.bones["thigh_r"].head_local.z
    bottom = min((bpy.data.objects["holster_hanger_low"].matrix_world @ v.co).z
                 for v in bpy.data.objects["holster_hanger_low"].data.vertices)
    for n in HANGER:
        o = bpy.data.objects[n]
        W = []
        for v in o.data.vertices:
            f = smoothstep(bottom, hip_z - 0.01, (o.matrix_world @ v.co).z)
            W.append({k: x for k, x in (("pelvis", f), ("thigh_r", 1 - f)) if x > 1e-4})
        write_weights(o, W, deform)

    assigned = set(SOFT) | set(HANGER) | set(UNIFORM) | set(FIXED) | {n for v in RIGID.values() for n in v}
    shipped = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and not o.name.startswith("WGT_")]
    report["shipped_meshes_without_rule"] = sorted(o.name for o in shipped if o.name not in assigned)
    influence_report(rig, deform, report)
    C.log("influence problems", report["influence_problems"], "no rule", report["shipped_meshes_without_rule"])
    C.save_stage("07_skin")
    stress(rig, bpy.data.objects["body_game"], report, shipped)
    C.write_report("07_skin_report", report)


if __name__ == "__main__":
    main()
