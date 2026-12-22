"""Stage 05 - procedural textures for the Rugged Operator (base colour and ORM per texture set).

    npm run blender -- art/characters/rugged_operator/scripts/05_texture.py

Everything is generated here from our own noise functions and the stage 04 bakes; nothing is
painted from or projected out of the reference sheets.

Pass 05a:
  1. Per texture set (skin, cloth, gear) on the shared "atlas" UVs, at 2048 (the shipping size):
       - the current material colours (09's base colour bake: MPFB CC0 skin, flat gear colours)
       - rest-pose world position (float, so 3D noise has no UV seams) and a material ID
       - AO and curvature from the stage 04 masters
  2. A generic multi-tone camouflage (our own design: tan ground, sand, brown and olive
     patches, dark brush lines, light specks) on the shirt, pants, carrier and helmet cover,
     in 3D noise on the rest position, so it runs across seams.
  3. Weathering in linear colour: cavity dirt from AO; fading and fraying on convex edges
     from curvature; a dust coat on the gear; mud rising from the boots (dense to the ankle,
     patchy to the knee); dirt smudges on the forearms; stubble on the lower face.
  4. Roughness per material with fabric, dust, mud and edge-polish variation; metalness 0
     (all hardware is polymer). Packed as ORM: R = AO, G = roughness, B = metalness.
  5. Output: textures_master/<set>_basecolor.png (RGBA, alpha for brows, lashes and hair
     cards) and textures_master/<set>_orm.png. Stage 09 uses them in place of its placeholder
     bake. Review renders with the textures applied: renders/05a_*.png.

Output: textures_master/*_basecolor.png, *_orm.png, renders/05a_*.png, renders/05_texture_report.json
"""
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402

_spec = importlib.util.spec_from_file_location("lod09", HERE / "09_lod_export.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)          # helpers only: 09 runs main() under __main__

PASS = "05b"
TEX = 2048
MASTER = C.ASSET_DIR / "textures_master"

# roughness per material (metalness is 0 everywhere: buckles, mags and the holster are polymer)
ROUGH = {
    "body.body": 0.70, "body.low-poly": 0.08, "body.eyebrow001": 0.60, "body.eyelashes01": 0.60, "M_hair": 0.80,
    "M_clothing": 0.93, "M_carrier": 0.86, "M_pouch": 0.86, "M_webbing": 0.80, "M_patch": 0.92,
    "M_helmet": 0.82, "M_hardware": 0.50, "M_sole": 0.88, "M_boot": 0.80, "M_glove": 0.68,
    "M_glove_guard": 0.55, "M_headset": 0.55, "M_holster": 0.45, "M_padcap": 0.50, "M_magazine": 0.45,
}
SKIN_GAIN = 2.2
BROW = (0.20, 0.13, 0.09)          # sRGB: softer than the hair, not black (review 05b-6)
SKIN_TARGET = (0.66, 0.48, 0.38)   # sRGB mean of the skin: sun-tanned (pass 05b; set with the helmet-free AO)
CAMO = {"M_clothing", "M_carrier", "M_helmet", "M_pouch"}
NYLON = {"M_pouch", "M_webbing", "M_patch", "M_carrier"}
HARD = {"M_hardware", "M_holster", "M_padcap", "M_magazine", "M_headset", "M_glove_guard"}

# generic multi-terrain palette (sRGB)
PAL = {
    "ground": (0.50, 0.43, 0.31), "sand": (0.66, 0.60, 0.46), "brown": (0.36, 0.28, 0.19),
    "olive": (0.40, 0.39, 0.27), "dark": (0.18, 0.13, 0.09), "speck": (0.60, 0.55, 0.44), "coyote": (0.42, 0.34, 0.24),
    "dirt": (0.30, 0.25, 0.19), "dust": (0.62, 0.56, 0.46), "mud_wet": (0.12, 0.09, 0.06),
    "mud_dry": (0.42, 0.35, 0.26), "stubble": (0.16, 0.11, 0.08), "grime": (0.33, 0.27, 0.21),
    "hair": (0.15, 0.10, 0.07),
    "stubble_cool": (0.15, 0.13, 0.12),     # dark brown, not black (reference head studies; 01_body HAIR_TINT)
}

# Hairline height (z, m) by azimuth around the ear axis: the same table 03_gear.py cuts the hair shell
# with (HAIRLINE, ear centre y from the 03 report).
HAIRLINE = [(0, 1.793), (14, 1.795), (30, 1.801), (44, 1.797), (56, 1.780), (66, 1.748), (74, 1.726),
            (82, 1.736), (92, 1.750), (106, 1.750), (120, 1.726), (138, 1.690), (158, 1.664), (180, 1.656)]
EAR_Y = -0.072


def hairline_height(p):
    ph = np.abs(np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - EAR_Y))))
    a = np.array([h[0] for h in HAIRLINE], np.float32)
    zs = np.array([h[1] for h in HAIRLINE], np.float32)
    i = np.clip(np.searchsorted(a, ph) - 1, 0, len(a) - 2)
    t = np.clip((ph - a[i]) / (a[i + 1] - a[i]), 0, 1)
    t = t * t * (3 - 2 * t)
    return zs[i] + (zs[i + 1] - zs[i]) * t


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == np.ndim(a) - 1 else t
    return a + (b - a) * t


# ------------------------------------------------------------------ 3D value noise
def _hash(ix, iy, iz, seed):
    n = ix * 374761393 + iy * 668265263 + iz * 1274126177 + seed * 1442695041
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return (n & 0xFFFF).astype(np.float32) / 65535.0


def vnoise(p, seed):
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    x, y, z = i[:, 0], i[:, 1], i[:, 2]
    fx, fy, fz = f[:, 0], f[:, 1], f[:, 2]
    out = 0.0
    for dx in (0, 1):
        wx = fx if dx else 1 - fx
        for dy in (0, 1):
            wy = fy if dy else 1 - fy
            for dz in (0, 1):
                wz = fz if dz else 1 - fz
                out = out + _hash(x + dx, y + dy, z + dz, seed) * wx * wy * wz
    return out


def fbm(p, freq, seed, octaves=4, stretch=(1.0, 1.0, 1.0)):
    q = p * np.asarray(stretch, np.float32) * freq
    tot, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        tot = tot + vnoise(q * (2.0 ** o), seed + o * 17) * amp
        norm += amp
        amp *= 0.5
    return tot / norm


# ------------------------------------------------------------------ bakes
def emit_bake(objs, label, color_of):
    """Bake an emission colour per material (a constant or world position) into a float image."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.device = "CPU"
    img = bpy.data.images.new(label, TEX, TEX, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0)
    mats = sorted({s.material for o in objs for s in o.material_slots if s.material}, key=lambda m: m.name)
    undo = []
    for m in mats:
        nt = m.node_tree
        out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
        old = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        em = nt.nodes.new("ShaderNodeEmission")
        added = [em]
        c = color_of(m)
        if c == "position":
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            nt.links.new(geo.outputs["Position"], em.inputs["Color"])
            added.append(geo)
        else:
            em.inputs["Color"].default_value = (*c, 1.0)
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.nodes.active = tn
        added.append(tn)
        undo.append((nt, out, old, added))
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers["atlas"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True, target="IMAGE_TEXTURES")
    px = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    for nt, out, old, added in undo:
        if old is not None:
            nt.links.new(old, out.inputs["Surface"])
        for n in added:
            nt.nodes.remove(n)
    bpy.data.images.remove(img)
    return px



def bake_skin_ao(objs, report):
    """Skin AO without the removable gear (review 05b-6). Stage 04 baked the skin AO with the helmet
    and headset as occluders, so the chin strap and ear cup left a stair-stepped shadow band down the
    cheek and neck that stays when the helmet comes off. A texture cannot follow a removable item, so
    the skin is baked here with only the clothing and the fixed gear as occluders (as in 04
    otherwise: 64 samples, the body mesh alone, world AO distance). Returns the AO map and the names
    of the body's materials (whose texels it replaces)."""
    body = next(o for o in objs if o.name == "body_game")
    removable = [o.name for o in objs if L.node_of(o.name) in ("helmet", "headset")]
    keep = {o.name for o in objs if L.tex_set(o.name) != "skin" and o.name not in removable} | {body.name}
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.name not in keep]
    for o in hidden:
        o.hide_render = True
    report["skin_ao"] = {"occluders_hidden": sorted(n for n in removable)}
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    b = sc.render.bake
    b.use_selected_to_active = False
    b.margin, b.margin_type, b.use_clear = 16, "EXTEND", True
    img = bpy.data.images.new("skin_ao_bare", TEX, TEX, alpha=True, float_buffer=True)
    img.generated_color = (1, 1, 1, 0)
    undo = []
    for slot in body.material_slots:
        nt = slot.material.node_tree
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.nodes.active = tn
        undo.append((nt, tn))
    body.data.uv_layers.active = body.data.uv_layers["atlas"]
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    t0 = __import__("time").time()
    bpy.ops.object.bake(type="AO", target="IMAGE_TEXTURES")
    report["skin_ao"]["seconds"] = round(__import__("time").time() - t0, 1)
    ao = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., 0].copy()
    for nt, tn in undo:
        nt.nodes.remove(tn)
    bpy.data.images.remove(img)
    for o in hidden:
        o.hide_render = False
    return ao, {s.material.name for s in body.material_slots}

def load_master(name, kind):
    p = MASTER / f"{name}_{kind}.png"
    if not p.exists():
        return None
    im = bpy.data.images.load(str(p))
    im.colorspace_settings.name = "Non-Color"
    im.scale(TEX, TEX)
    a = np.array(im.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., 0]
    bpy.data.images.remove(im)
    return a


def save_png(name, rgba, srgb_space):
    img = bpy.data.images.new(name, TEX, TEX, alpha=True)
    img.colorspace_settings.name = "sRGB" if srgb_space else "Non-Color"
    img.pixels[:] = np.ascontiguousarray(rgba, np.float32).ravel()
    img.filepath_raw = str(MASTER / f"{name}.png")
    img.file_format = "PNG"
    img.save()
    return img


# ------------------------------------------------------------------ texture synthesis
def camo(p):
    """Generic multi-tone camouflage in linear colour, for points p (N, 3) in metres."""
    P = {k: lin(v) for k, v in PAL.items()}
    c = np.broadcast_to(P["ground"], p.shape).copy()
    s = (1.0, 1.0, 0.7)                                    # patches a little taller than wide
    c = mix(c, P["sand"], sstep(0.600, 0.612, fbm(p, 18.0, 11, stretch=s)))
    c = mix(c, P["olive"], sstep(0.530, 0.542, fbm(p, 20.0, 23, stretch=s)))
    c = mix(c, P["brown"], sstep(0.520, 0.532, fbm(p, 22.0, 37, stretch=s)))
    lines = np.abs(fbm(p, 14.0, 51, octaves=3, stretch=(1.0, 1.0, 0.5)) - 0.5)
    c = mix(c, P["dark"], sstep(0.020, 0.012, lines) * sstep(0.50, 0.54, fbm(p, 9.0, 67, 2)))
    c = mix(c, P["speck"], sstep(0.72, 0.745, fbm(p, 32.0, 83, 2)) * 0.6)
    return c


def synth(name, objs, report):
    base_img, cover = L.bake_set(name, objs)             # current colours, dilated (alpha for skin)
    base = np.array(base_img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    bpy.data.images.remove(base_img)
    mats = sorted({s.material.name for o in objs for s in o.material_slots if s.material})
    mid_of = {m: i + 1 for i, m in enumerate(mats)}
    ids = emit_bake(objs, f"{name}_id", lambda m: (mid_of[m.name] / 64.0, 0.0, 0.0))
    pos = emit_bake(objs, f"{name}_pos", lambda m: "position")
    filled = ids[..., 3] > 0.5
    mid = np.rint(ids[..., 0] * 64.0).astype(np.int32)
    ao = load_master(name, "ao")
    ao = np.ones((TEX, TEX), np.float32) if ao is None else ao
    if name == "skin":
        bare_ao, body_mats = bake_skin_ao(objs + [o for o in L.shipped() if o not in objs], report)
        body_px = np.isin(np.array([""] + mats)[mid], list(body_mats)) & filled
        report["skin_ao"]["texels"] = int(body_px.sum())
        report["skin_ao"]["mean_before_after"] = [round(float(ao[body_px].mean()), 3), round(float(bare_ao[body_px].mean()), 3)]
        ao = np.where(body_px, bare_ao, ao)
    curv = load_master(name, "curvature")
    curv = np.full((TEX, TEX), 0.5, np.float32) if curv is None else curv
    report.setdefault("curvature_range", {})[name] = [round(float(np.percentile(curv[filled], q)), 3) for q in (5, 50, 95)]

    sel = filled
    opaque = None
    thin = None
    p = pos[sel][:, :3]
    m = mid[sel]
    rgb = base[sel][:, :3]
    col = lin(rgb)                                 # Blender's pixels API holds the stored (sRGB) values: decode
    a = ao[sel]
    cv = curv[sel]
    rough = np.zeros(len(p), np.float32)
    names = np.array([""] + mats)[m]
    for mn in mats:
        rough[names == mn] = ROUGH.get(mn, 0.7)
    is_ = lambda group: np.isin(names, list(group))   # noqa: E731
    P = {k: lin(v) for k, v in PAL.items()}
    z = p[:, 2]
    n_fine = fbm(p, 60.0, 101, 2)
    n_mid = fbm(p, 9.0, 131, 3)

    # 2. camouflage
    cm = is_(CAMO)
    if cm.any():
        col[cm] = camo(p[cm])
    gear_camo = is_({"M_carrier", "M_pouch"})              # coyote nylon with a faint print
    if gear_camo.any():
        col[gear_camo] = mix(np.broadcast_to(P["coyote"], (gear_camo.sum(), 3)), col[gear_camo], 0.28)
    dark = is_({"M_hardware", "M_webbing", "M_holster", "M_magazine"})
    col[dark] = np.minimum(col[dark], lin((0.20, 0.19, 0.18)))   # black polymer, albedo ~0.03
    boot = is_({"M_boot"})
    col[boot] = mix(col[boot], np.broadcast_to(lin((0.29, 0.20, 0.12)), (boot.sum(), 3)), 0.9)
    sole = is_({"M_sole"})
    col[sole] = np.broadcast_to(lin((0.17, 0.14, 0.11)), (sole.sum(), 3))

    if name != "skin":
        lo_c, hi_c = np.percentile(cv, 80), np.percentile(cv, 97)   # the gear bake leans convex
        edge = sstep(lo_c, max(hi_c, lo_c + 0.02), cv)          # convex edges
        cav = sstep(0.85, 0.35, a)                      # occluded folds and gaps
        # 3a. cavity dirt
        col = mix(col, col * (P["dirt"] / P["dust"]) * 0.6, np.clip(cav * 1.2, 0, 1))
        # grime where the body rubs and kneels: knees, seat, elbows, hems, chest front
        y, ax = p[:, 1], np.abs(p[:, 0])
        zone = np.maximum.reduce([
            sstep(0.06, 0.0, np.abs(z - 0.52)) * sstep(0.0, -0.06, y),            # knees (front)
            sstep(0.08, 0.0, np.abs(z - 0.92)) * sstep(0.0, 0.08, y),             # seat
            sstep(0.06, 0.0, np.abs(ax - 0.47)) * sstep(0.08, 0.0, np.abs(z - 1.18)),  # elbows (A-pose)
            sstep(0.30, 0.16, z),                                                  # hems
            sstep(0.10, 0.0, np.abs(z - 1.30)) * sstep(-0.05, -0.12, y) * 0.6,    # chest front
        ])
        grime = zone * sstep(0.35, 0.65, fbm(p, 6.0, 141, 4))
        col = mix(col, np.broadcast_to(P["dirt"], col.shape), grime * 0.55)
        # low-frequency brown wash on the seat, thighs and elbows
        wash = np.maximum.reduce([sstep(0.20, 0.0, np.abs(z - 0.80)) * 0.8,
                                  sstep(0.08, 0.0, np.abs(ax - 0.47)) * sstep(0.12, 0.0, np.abs(z - 1.18))])
        col = mix(col, col * lin((0.62, 0.52, 0.40)) / lin((0.80, 0.80, 0.80)), wash * sstep(0.3, 0.7, fbm(p, 2.5, 143, 3)) * 0.5)
        # 3b. edge fading: fabric bleaches and frays, hard plastic scuffs lighter
        fab = is_(CAMO | NYLON | {"M_glove"})
        lum = (col @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
        faded = mix(col, lum * P["sand"] / P["sand"].mean(), 0.6) * 1.25
        col[fab] = mix(col[fab], faded[fab], edge[fab] * (0.35 + 0.35 * n_fine[fab]))
        hd = is_(HARD)
        scuff = edge * sstep(0.45, 0.6, n_fine)
        col[hd] = mix(col[hd], np.broadcast_to(lin((0.33, 0.32, 0.30)), col[hd].shape), scuff[hd] * 0.55)
        rough[hd] -= 0.15 * scuff[hd]
        # 3c. dust coat on everything but the camo print (it already reads dusty), patchy
        dust = 0.10 + 0.18 * sstep(0.4, 0.7, n_mid)
        dust = np.where(cm, dust * 0.4, np.where(hd, dust * 0.45, dust))
        col = mix(col, np.broadcast_to(P["dust"], col.shape), dust)
        rough = rough + 0.06 * dust
        # 3d. mud from the boots up: dense to the ankle, patchy splashes to the knee
        patch = fbm(p, 7.0, 151, 4)
        level = sstep(0.62, 0.05, z) * 0.9 + is_({"M_sole", "M_boot"}) * 0.35
        edge_z = 0.20 + 0.12 * fbm(p, 9.0, 157, 3)                       # ragged upper edge of the caked mud
        clump = sstep(0.40, 0.56, fbm(p, 38.0, 158, 3))                  # small chunky clumps, not smooth blobs
        mud = sstep(edge_z + 0.006, edge_z - 0.006, z) * mix(clump, np.ones_like(clump), sstep(0.10, 0.02, z))
        blot = sstep(0.58, 0.62, fbm(p, 5.0, 159, 3)) * sstep(0.45, 0.28, z) * clump  # broken splotches up the shin
        mud = np.maximum(mud, blot * 0.9)
        mud = np.maximum(mud, sstep(0.60, 0.48, patch - (level - 0.5) * 0.7) * sstep(0.60, 0.25, z) * 0.7)
        splat = sstep(0.74, 0.76, fbm(p, 45.0, 163, 2)) * sstep(0.62, 0.20, z)
        mud = np.clip(np.maximum(mud, splat * 0.9), 0, 1)
        dry = sstep(0.52, 0.60, fbm(p, 40.0, 171, 3)) * sstep(0.02, 0.12, z)   # crust flecks; wet at the welt
        mcol = mix(np.broadcast_to(P["mud_wet"], col.shape), np.broadcast_to(P["mud_dry"], col.shape), dry)
        col = mix(col, mcol, mud * 0.97)
        rough = mix(rough, 0.55 + 0.42 * dry, mud)                       # wet mud glistens, dry crust is chalky
        gl = is_({"M_glove", "M_glove_guard"})
        col[gl] = mix(col[gl], np.broadcast_to(P["grime"], (gl.sum(), 3)),
                      sstep(0.40, 0.65, fbm(p[gl], 12.0, 181, 3)) * 0.6 + cav[gl] * 0.3)
        report.setdefault("mud_cover", {})[name] = round(float((mud > 0.3).mean()), 3)
    else:
        # 3e. skin: forearm grime, stubble, slight AO darkening; roughness variation
        body = names == "body.body"
        # MPFB's tone mix leaves the CC0 skin very dark (mean albedo ~0.05); lift it to a weathered tan
        lum = (col[body] @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
        col[body] = mix(col[body] * SKIN_GAIN, lum * SKIN_GAIN, 0.2)
        # Pass 05b: set the mean to a light sun-tanned tone. The gain alone left sRGB (0.53, 0.36, 0.29),
        # which reads dark red-brown under the game lighting (ACES, sun 2.2), not as the reference's
        # weathered white man. Variation and the darkening below are kept relative to this mean.
        report["skin_mean_before_srgb"] = [round(float(x), 3) for x in srgb(col[body].mean(0))]
        col[body] = np.clip(col[body] * (lin(SKIN_TARGET) / col[body].mean(0)), 0, 1)
        col[body] = mix(col[body], col[body] * 0.85, sstep(0.9, 0.5, a[body]) * 0.5)
        arm = body & (np.abs(p[:, 0]) > 0.30) & (z < 1.42)
        grime = sstep(0.48, 0.62, fbm(p, 8.0, 191, 4)) * 0.6
        col[arm] = mix(col[arm], np.broadcast_to(P["grime"], col[arm].shape), grime[arm])
        hx, hy, hz = report["head_ref"]
        rel = p - np.array([hx, hy, hz], np.float32)
        # lower face: in front of the ears, from the throat to the upper lip
        # Review 05b #2: the band was set from head_ref and stopped above the chin. It is now measured
        # from the eye centres: cheek line 4.5 cm below them, down under the jaw (about 16 cm).
        eyes_z = float(z[names == "body.low-poly"].mean()) if (names == "body.low-poly").any() else hz + 0.04
        ez = z - eyes_z
        report["eyes_z"] = round(eyes_z, 3)
        # Review 05b-6: the |x| cut at the side of the face drew a vertical streak down the cheek and
        # neck. The beard now wraps back to the ears (in front of the ear plane) and its cheek line
        # drops toward the side, with 2.5-3.5 cm fades on every edge.
        top = -0.052 - 0.020 * np.clip(np.abs(rel[:, 0]) / 0.07, 0, 1)
        face = sstep(0.0, -0.03, rel[:, 1]) * sstep(-0.215, -0.180, ez) * sstep(top, top - 0.028, ez)
        cheek = np.ones_like(ez)
        chin = sstep(0.045, 0.02, np.abs(rel[:, 0])) * sstep(-0.01, -0.06, rel[:, 1])   # chin and upper lip
        dots = fbm(p, 300.0, 211, 1)              # a light grain: thresholded dots read as dirt patches (05b check)
        stub = np.clip(face * cheek * (0.85 + 0.30 * chin), 0, 1) * (0.80 + 0.20 * dots)
        stub = np.where(body, stub, 0.0)
        report["stubble_texels"] = int((stub > 0.3).sum())
        # Review 05b-7: jaw 20% darker than the cheekbone (sRGB) did not read; aim for about 35%, cooler.
        col = mix(col, col * 0.30 + P["stubble_cool"] * 0.70, stub * 0.95)
        mottle = (fbm(p, 18.0, 213, 3) - 0.5) * 0.16                                     # uneven, sun-worn skin
        col[body] = col[body] * (1.0 + mottle[body])[:, None]
        head = body & (rel[:, 2] > -0.12)
        smudge = sstep(0.62, 0.74, fbm(p, 14.0, 197, 3)) * 0.25
        col[head] = mix(col[head], np.broadcast_to(P["grime"], col[head].shape), smudge[head])
        rough[body] += (fbm(p[body], 40.0, 223, 2) - 0.5) * 0.12 + (fbm(p[body], 6.0, 225, 2) - 0.5) * 0.14 + stub[body] * 0.12
        jaw, upper = body & (stub > 0.6), body & (face < 0.05) & (ez > -0.03) & (ez < 0.0) & (rel[:, 1] < -0.03)
        report["stubble_check_srgb"] = {"jaw": [round(float(x), 3) for x in srgb(col[jaw]).mean(0)] if jaw.any() else None,
                                        "cheekbone": [round(float(x), 3) for x in srgb(col[upper]).mean(0)] if upper.any() else None,
                                        "texels_jaw": int(jaw.sum())}
        # eyes: the MPFB eye shader does not bake; sclera, iris and pupil from the rest position
        eye = names == "body.low-poly"
        for side in (-1, 1):
            e = eye & (np.sign(p[:, 0]) == side)
            if not e.any():
                continue
            ctr = p[e].mean(0)
            d = p[e] - ctr
            d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            front = -d[:, 1]                                      # the eyes look down -Y
            ec = np.broadcast_to(lin((0.78, 0.74, 0.70)), (e.sum(), 3)).copy()
            ec = mix(ec, np.broadcast_to(lin((0.30, 0.22, 0.14)), ec.shape), sstep(0.88, 0.90, front))
            ec = mix(ec, np.broadcast_to(lin((0.03, 0.03, 0.03)), ec.shape), sstep(0.975, 0.98, front))
            col[e] = ec
        # 3f. hair (pass 05b, user 2026-12-22: the bare head read as a black cap). Dark brown in
        # sRGB, matte, with a fine grain; it fades to the scalp's own tone over the last 2.5 cm to
        # the hairline, and the scalp under the hair takes the hair tone, so the 0.8 mm feather
        # (where hair and scalp depth-fight in a browser) shows no colour flicker.
        over = p[:, 2] - hairline_height(p)
        hair = names == "M_hair"
        scalp = body & (over > -0.004) & (rel[:, 2] > -0.08)   # the nape hairline is 4.5 cm below head_ref
        tone = col[body & (rel[:, 2] > -0.02) & (over < -0.01)].mean(0)            # forehead and temples
        grain = (0.72 + 0.50 * fbm(p, 260.0, 241, 2) + 0.20 * (fbm(p, 7.0, 243, 3) - 0.5)
                 + 0.30 * (fbm(p, 55.0, 247, 2) - 0.5))                                   # strands and clumps
        hair_col = np.clip(np.broadcast_to(P["hair"], (len(p), 3)) * grain[:, None], 0, 1)
        skin_dark = mix(np.broadcast_to(tone, (len(p), 3)), np.broadcast_to(P["hair"], (len(p), 3)), 0.35)
        over_n = over + (fbm(p, 90.0, 245, 2) - 0.5) * 0.012                              # ragged, not a straight band
        w = sstep(0.0, 0.030, over_n)[:, None]
        col[hair] = mix(skin_dark[hair], hair_col[hair], 0.45 + 0.55 * w[hair])           # some scalp at the edge, not balding
        col[scalp] = mix(col[scalp], hair_col[scalp], (0.35 + 0.6 * w[scalp]) * sstep(-0.004, 0.006, over[scalp])[:, None])
        rough[hair] = 0.92 + 0.05 * (grain[hair] - 0.9)                                   # no glossy cap
        rough[scalp] = mix(rough[scalp], 0.78, sstep(-0.004, 0.006, over[scalp]))
        report["hair"] = {"texels": int(hair.sum()), "scalp_texels": int(scalp.sum()),
                          "tone_srgb": [round(float(x), 3) for x in srgb(tone)],
                          "hair_mean_srgb": [round(float(x), 3) for x in srgb(col[hair]).mean(0)] if hair.any() else None}
        # brows and lashes: the hair's dark brown, not black
        hairy = np.isin(names, ["body.eyebrow001", "body.eyelashes01"])
        brow = names == "body.eyebrow001"
        lash = names == "body.eyelashes01"
        col[brow] = np.broadcast_to(lin(BROW), (brow.sum(), 3)) * grain[brow][:, None]
        rough[brow] = 0.88
        col[lash] = np.broadcast_to((P["hair"] * 0.65 + tone * 0.35) * 0.8, (lash.sum(), 3))   # not an eyeliner ring
        thin = np.where(lash, 0.62, np.where(brow, 0.72, 1.0))                            # alpha scale: thinner lines at the MASK cutoff
        # Only brows and lashes are cut out by alpha. Body, hair and eyes are opaque: a soft alpha at
        # UV seams cut thin holes along the jaw and neck that showed the dark inside.
        opaque = ~hairy
        arm = body & (np.abs(p[:, 0]) > 0.30) & (z < 1.42)
        facem = body & (rel[:, 2] > -0.10) & (rel[:, 1] < 0.0) & (over < -0.01)
        report["skin_regions_srgb"] = {"face": [round(float(x), 3) for x in srgb(col[facem].mean(0))],
                                       "forearms": [round(float(x), 3) for x in srgb(col[arm].mean(0))]}
    rough = rough + (n_fine - 0.5) * 0.06

    # write back, dilate into the empty texels
    out = base.copy()
    out[sel, :3] = srgb(col)                       # and encode again: pixels are written as stored
    if opaque is not None:
        full = np.zeros((TEX, TEX), bool)
        full[sel] = opaque
        out[full, 3] = 1.0                         # dilated below, so the gutters around them are opaque too
        a_scaled = out[sel, 3] * thin
        out[sel, 3] = a_scaled
    orm = np.zeros((TEX, TEX, 4), np.float32)
    orm[..., 3] = 1.0
    orm[..., 0] = ao
    orm[sel, 1] = np.clip(rough, 0.04, 1.0)
    out = L.dilate(out, filled, steps=16)
    orm = L.dilate(orm, filled, steps=16)
    orm[..., 1] = np.where(orm[..., 1] > 0, orm[..., 1], float(np.median(rough)))   # gutters: no glossy seams in mips
    orm[..., 3] = 1.0
    save_png(f"{name}_basecolor", out, True)
    save_png(f"{name}_orm", orm, False)
    report.setdefault("material_mean_srgb", {}).update(
        {mn: [round(float(x), 2) for x in srgb(col[names == mn]).mean(0)] for mn in mats if (names == mn).any()})
    report.setdefault("material_z", {}).update(
        {mn: [round(float(np.percentile(z[names == mn], q)), 2) for q in (5, 95)] for mn in mats if (names == mn).any()})
    report.setdefault("sets", {})[name] = {
        "coverage": cover, "materials": mats,
        "roughness_mean": round(float(np.clip(rough, 0.04, 1).mean()), 3),
        "basecolor_mean_srgb": [round(float(x), 3) for x in srgb(col).mean(0)],
    }
    C.log("textured", name, report["sets"][name])


# ------------------------------------------------------------------ review
def preview_materials(objs):
    """Swap each shipped mesh to a preview material built from the new maps (as 09 exports them)."""
    mats = {}
    for s in ("skin", "cloth", "gear"):
        m = bpy.data.materials.new(f"P_{s}")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "atlas"

        def tex(kind, non_color):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(str(MASTER / f"{s}_{kind}.png"))
            if non_color:
                t.image.colorspace_settings.name = "Non-Color"
            nt.links.new(uv.outputs[0], t.inputs["Vector"])
            return t
        b = tex("basecolor", False)
        nt.links.new(b.outputs["Color"], bsdf.inputs["Base Color"])
        if s == "skin":
            nt.links.new(b.outputs["Alpha"], bsdf.inputs["Alpha"])
        o = tex("orm", True)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(o.outputs["Color"], sep.inputs[0])
        nt.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
        n = tex("normal", True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "atlas"
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
        mats[s] = m
    for o in objs:
        m = mats[L.tex_set(o.name)]
        o.data.materials.clear()
        o.data.materials.append(m)


def review_renders(objs, report):
    preview_materials(objs)
    hide = [o.name for o in objs if o.name == "hair"]           # helmet on: the shipped default
    paths = C.render_views(f"{PASS}_tex", views=("front", "left", "back", "three_quarter"), hide=hide,
                           engine="CYCLES" if os.environ.get("CYCLES") else "BLENDER_EEVEE")
    C.contact_sheet(paths, f"{PASS}_tex")
    # close-ups: head and boots
    hx, hy, hz = report["head_ref"]
    head = C.render_views(f"{PASS}_head", views=("front", "three_quarter"), hide=hide, res=(720, 720),
                          frame=(hz - 0.16, hz + 0.26))
    boots = C.render_views(f"{PASS}_legs", views=("front", "three_quarter"), hide=hide, res=(720, 720),
                           frame=(-0.05, 0.75))
    torso = C.render_views(f"{PASS}_torso", views=("front", "back"), hide=hide, res=(720, 720),
                           frame=(0.85, 1.65))
    C.contact_sheet(head + boots + torso, f"{PASS}_detail")
    # bare head (helmet, headset and the pressed hair removed, the bare-head hair shown), as the
    # workbench's "Removable gear worn" switch and the game show it
    gear = [o.name for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
            and any(k in o.name.lower() for k in ("helmet", "headset", "chin", "nvg", "shroud"))]
    report["bare_head_hidden"] = gear
    bare = C.render_views(f"{PASS}_bare_head", views=("front", "three_quarter", "left", "back"), hide=gear,
                          res=(720, 720), frame=(hz - 0.16, hz + 0.20))
    C.contact_sheet(bare, f"{PASS}_bare_head")


# ------------------------------------------------------------------ main
def main():
    C.load_stage(next(s for s in ("08d_motion", "08c_motion", "08b_weapon_anim", "08_anim") if (C.SOURCE / f"{s}.blend").exists()))
    report = {"stage": "05_texture", "pass": PASS, "size": TEX}
    rig = bpy.data.objects["rig"]
    rig.data.pose_position = "REST"
    if rig.animation_data:
        rig.animation_data.action = None
    bpy.context.scene.frame_set(0)
    hb = rig.data.bones["head"]
    report["head_ref"] = [round(float(v), 4) for v in rig.matrix_world @ hb.head_local]
    objs = L.shipped()
    for o in objs:
        o.hide_render = False
    MASTER.mkdir(parents=True, exist_ok=True)
    only = os.environ.get("ONLY")
    for s in ("skin", "cloth", "gear"):
        if only and s not in only.split(","):
            continue
        synth(s, [o for o in objs if L.tex_set(o.name) == s], report)
    C.write_report("05_texture_report", report)
    review_renders(objs, report)


if __name__ == "__main__":
    main()
