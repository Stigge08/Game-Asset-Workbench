"""Stage 10: weapon pairing checks (Phase B).

Loads the skinned character (07_skin), appends the generic weapon blockouts from their source
.blend files and attaches each one to its socket with the contract rule
`weapon.root.world = socket.world` (no offsets). Reports, per pairing:

  * weapon vertices inside character meshes (ray parity, the same test as 07's gear clipping)
  * the smallest gap between the weapon and the body/gear surface
  * for the stow set: carbine and launcher on the back at the same time, pistol in the holster,
    grenades on the cummerbund

Writes renders/10_pairing_report.json and stow renders. Blender axes: a socket bone's +Y is
weapon up and +Z the bore; a weapon root's -Y is the bore and +Z up, so the attach matrix is
socket_world @ Rx(-90).
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

PASS = "10a"
WEAPONS = C.REPO / "art" / "weapons"
ATTACH = Matrix.Rotation(math.radians(-90), 4, "X")

# weapon id -> (stow socket, copies)
STOW = {"rifle_generic": ["socket_back"], "launcher_generic": ["socket_back_heavy"],
        "pistol_generic": ["socket_holster_r"], "grenade_generic": ["socket_grenade_l", "socket_grenade_r"]}
# Pieces the weapons rest on by design (the holster holds the pistol; contact there is expected
# where the pistol sits inside the shell, so the holster is reported apart).
HOLSTER = {"holster_shell_low", "holster_hood_low"}


def append_weapon(wid, copy_name):
    path = WEAPONS / wid / "source" / f"{wid}.blend"
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
    root = None
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        o.name = f"{copy_name}:{o.name}"
        if o.parent is None and o.type == "EMPTY":
            root = o
    return root


def descendants(o):
    out = []
    for c in o.children:
        out.append(c)
        out += descendants(c)
    return out


def world_verts(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    co = [o.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear()
    return co, polys


def char_meshes():
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and ":" not in o.name
            and (o.name != "hair" or C.OUTFIT.get("head") == "bare")]


def check(weapon_objs, targets):
    """Per target: weapon vertices inside it and the smallest weapon-to-surface gap (mm)."""
    wco = []
    for o in weapon_objs:
        if o.type == "MESH":
            wco += world_verts(o)[0]
    out, gap = {}, 1e9
    for t in targets:
        tco, polys = world_verts(t)
        if not polys:
            continue
        tree = BVHTree.FromPolygons(tco, polys)
        lo = Vector([min(v[k] for v in tco) for k in range(3)]) - Vector((0.05,) * 3)
        hi = Vector([max(v[k] for v in tco) for k in range(3)]) + Vector((0.05,) * 3)
        n = 0
        for p in wco:
            if not all(lo[k] <= p[k] <= hi[k] for k in range(3)):
                continue
            hit = tree.find_nearest(p)
            if hit[0] is not None:
                gap = min(gap, hit[3])
            hits, q, d = 0, p.copy(), Vector((0.577, 0.577, 0.577))
            for _ in range(32):
                h = tree.ray_cast(q, d)
                if h[0] is None:
                    break
                hits += 1
                q = h[0] + d * 1e-5
            n += hits % 2
        if n:
            out[t.name] = n
    return out, round(gap * 1000, 1)


def main():
    C.load_stage("07_skin")
    rig = bpy.data.objects["rig"]
    bpy.context.view_layer.update()
    targets = char_meshes()
    report = {"pass": PASS, "attach_rule": "weapon.root.world = socket.world (Blender: socket @ Rx(-90))",
              "stow": {}}
    stowed = []
    for wid, sockets in STOW.items():
        for i, sock in enumerate(sockets):
            name = f"{wid}_{i}" if len(sockets) > 1 else wid
            root = append_weapon(wid, name)
            root.matrix_world = rig.matrix_world @ rig.pose.bones[sock].matrix @ ATTACH
            bpy.context.view_layer.update()
            objs = descendants(root)
            stowed.append((name, objs))
            inside, gap = check(objs, targets)
            report["stow"][name] = {"socket": sock, "inside_vertices": inside,
                                    "inside_excluding_holster": sum(v for k, v in inside.items()
                                                                    if k not in HOLSTER),
                                    "min_gap_mm": gap}
            C.log(name, sock, inside, f"gap {gap} mm")
    # Carbine vs launcher on the back together.
    objs = dict(stowed)
    inside, gap = check(objs["rifle_generic"], [o for o in objs["launcher_generic"] if o.type == "MESH"])
    report["back_pair"] = {"rifle_inside_launcher_vertices": sum(inside.values()), "min_gap_mm": gap}
    C.log("back pair", inside, f"gap {gap} mm")
    C.write_report("10_pairing_report", report)
    if not C.script_args() or "norender" not in C.script_args():
        paths = C.render_views(f"{PASS}_stow", views=("back", "left", "right", "front"), res=(640, 1080))
        C.contact_sheet(paths, f"{PASS}_stow")
        paths = C.render_views(f"{PASS}_stow_back_close", views=("back", "three_quarter"), res=(900, 900),
                               frame=(0.9, 1.75))
        C.contact_sheet(paths, f"{PASS}_stow_back_close")
    C.save_stage("10_pairing")


if __name__ == "__main__":
    main()
