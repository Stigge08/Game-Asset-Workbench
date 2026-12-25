"""Moves the soldier with all his gear through the grey blocks and measures what touches.

    CHARACTER=rugged_operator STAGES=<repo with the character>/art/characters/_template/stages blender -b --factory-startup --python-exit-code 1 --python fit_check.py

Needs the character's built 08i_getup.blend. Reports, per clip and block, the deepest a body or gear point
reaches into the block and the space left over. Clips play as the game plays them (asset contract, section 6).
"""
import importlib, json, math, os, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), os.environ["STAGES"]]
import bpy, numpy as np
import common as C
import blocks as K
G = importlib.import_module("08i_getup"); A, M, D = G.A, G.M, G.D
C.load_stage("08i_getup"); rig = bpy.data.objects["rig"]; G.WA.setup(rig)
for o in [o for o in bpy.data.objects if ":" in o.name]:
    bpy.data.objects.remove(o)
props = D.Props(rig); props.place(None, 0); sc = bpy.context.scene
K.build(("wall", "window", "door", "stairs", "floor_stairs"))
objs = []
MP = json.loads((Path(os.environ["STAGES"]).parents[2] / "animations/male_operator/export/manifest.json").read_text(encoding="utf-8"))
CLIP = {c["name"]: c for c in (MP.get("clips") or MP["animations"])}


class Paired:                                              # clips made for the carbine in hand say so
    def __init__(self, name):
        self.meta = {"pairedWith": CLIP[name].get("pairedWith")}


def points(name, f):
    a = bpy.data.actions[name]
    if rig.animation_data is None or rig.animation_data.action != a:
        A.play(rig, a, a.slots[0])
    sc.frame_set(f); props.place_08d(Paired(name), f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P, N = [], []
    objs[:] = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.visible_get()]
    for i, o in enumerate(objs):
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", v); m = np.array(o.matrix_world)
        P.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]); N.append(np.full(len(me.vertices), i)); e.to_mesh_clear()
    return np.vstack(P), np.concatenate(N)


def cache(name, step=1):
    a = bpy.data.actions[name]; f0, f1 = map(int, a.frame_range)
    return {f: points(name, f) for f in range(f0, f1 + 1, step)}


def inside(p, ids, boxes, worst, label):
    """Depth of every point in the boxes: the shortest way out."""
    for lo, hi in boxes:
        lo, hi = np.array(lo), np.array(hi); d = np.minimum(p - lo, hi - p).min(1); k = int(d.argmax())
        if d[k] > worst[0]:
            worst[:] = [float(d[k]), objs[ids[k]].name, label]


def boxes(name, state="whole"):
    return K.PARTS[name, state].boxes


def say(what, worst):
    print("FIT", what, "clear" if worst[0] <= 0 else f"{worst[0] * 1000:.0f} mm into it: {worst[1]} at {worst[2]}", flush=True)


# doors: every phase of the gait, at every 0.1 m on the way through (it walks towards -y)
for clip in ("run", "sprint", "crouch_walk") if "door" in os.environ.get("ONLY", "door") else ():
    poses = cache(clip, 2); w, side, high = [0, "", ""], 0, 0
    for f, (p, n) in poses.items():
        side, high = max(side, float(np.abs(p[:, 0]).max())), max(high, float(p[:, 2].max()))
        for s in np.arange(-0.9, 0.91, 0.1):
            inside(p + (0, s, 0), n, boxes("door"), w, f"frame {f}")
    say(f"{clip} through door", w); print(f"    room beside {(K.DOOR[0] / 2 - side) * 100:.0f} cm, above {(K.DOOR[2] - high) * 100:.0f} cm")
# vaults: the obstacle lies entryDistance ahead of the clip's start
ONLY = os.environ.get("ONLY", "door,vault,stairs").split(",")
for clip, name, state in (("vault_medium", "window", "whole"), ("vault_low", "wall", "damaged"), ("vault_low_run", "wall", "damaged")) if "vault" in ONLY else ():
    t = CLIP[clip]["traversal"]; y = -(t["entryDistance"] + t["obstacleDepth"] / 2); w, w0 = [0, "", ""], [0, "", ""]; wide = {}
    print("CLIP", clip, "carbine in hand" if CLIP[clip].get("pairedWith") else "hands free")
    for f, (p, n) in cache(clip).items():
        q = p - (0, y, 0); inside(q, n, boxes(name, state), w, f"frame {f}")
        k = np.abs(q[:, 0]) < 0.6; inside(q[k], n[k], boxes(name, state), w0, f"frame {f}")
        k = np.abs(q[:, 1]) < 0.15
        for i in np.unique(n[k]):
            m = q[k][n[k] == i]; a = wide.setdefault(objs[i].name, [9, -9, -9]); a[0], a[1], a[2] = min(a[0], m[:, 0].min()), max(a[1], m[:, 0].max()), max(a[2], m[:, 2].max())
    say(f"{clip} through {name} {state}", w); say("    against the sill and lintel alone", w0)
    print("    in the wall's depth, x from/to:", {k: (round(float(v[0]), 2), round(float(v[1]), 2)) for k, v in sorted(wide.items(), key=lambda e: e[1][0])[:5]}, "top", round(float(max(v[2] for v in wide.values())), 2))
# stairs: along the pitch line, for going as built and for the clip's own 0.28
x = (K.STAIR[0] + K.STAIR[1]) / 2; n_step = K.STEPS - 1
GOINGS = [float(v) for v in os.environ.get("GOINGS", str(K.GOING)).split(",")]
POSES = {}
for clip, sign, K.GOING in [(c, s, g) for c, s in (("stairs_up", 1), ("stairs_down", -1)) for g in GOINGS] if "stairs" in ONLY else ():
    c = CLIP[clip]; st = c["stairs"]; poses = POSES.get(clip) or POSES.setdefault(clip, cache(clip)); N = max(poses); v = c["referenceSpeed"] * K.GOING / st["going"]
    treads = [((K.STAIR[0], K.STAIR[2] + i * K.GOING, 0), (K.STAIR[1], K.STAIR[2] + (i + 1) * K.GOING, (i + 1) * K.RISE)) for i in range(n_step)] + [((-2, K.STAIR[2] + n_step * K.GOING, 0), (2, 9, K.HEIGHT))]
    ceiling = [((lo[0], lo[1], K.HEIGHT - K.BAND), (hi[0], hi[1], K.HEIGHT)) for lo, hi in boxes("floor_stairs")]
    up, slab = [0, "", ""], [0, "", ""]
    total = int((st["entryDistance"] + n_step * K.GOING) / v * 30)
    for T in range(0, total, 2):
        p, ids = poses[T % N]; d = -st["entryDistance"] * K.GOING / st["going"] + v * T / 30                 # distance along the flight from its first riser or nosing
        if sign > 0:
            y, z, R = K.STAIR[2] + d, K.RISE * (d / K.GOING + 0.5), np.array([-1, -1, 1])
        else:
            y, z, R = K.STAIR[2] + n_step * K.GOING - d, K.HEIGHT - K.RISE * (d / K.GOING + 0.5), np.array([1, 1, 1])
        z = min(max(z, 0), K.HEIGHT); q = p * R + (x, y, z); inside(q, ids, treads, up, f"{T / 30:.1f} s")
        k = p[:, 2] > 1.0
        if k.any():
            inside(q[k], ids[k], ceiling, slab, f"{T / 30:.1f} s")
    say(f"{clip} on steps of {K.GOING * 100:.0f} cm: feet", up); say("    head and launcher against the floor above", slab)
