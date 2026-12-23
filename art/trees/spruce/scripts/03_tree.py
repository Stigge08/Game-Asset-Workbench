"""Spruce trees: every variant and LOD from one branch list per variant, so outline and colour carry over.

  blender -b --factory-startup --python 03_tree.py -- <tree.json> [--views all|lods|none]

Writes source/tree.blend, source/tree_raw.glb (geometry; scripts/tree-export.ts adds the textures) and
source/tree.json (triangles, collision). Review renders go to renders/.
"""
import json, math, os, sys, time
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SPEC_PATH = os.path.abspath(argv[0]); ASSET = os.path.dirname(SPEC_PATH); SPEC = json.load(open(SPEC_PATH))
SRC, REN = os.path.join(ASSET, "source"), os.path.join(ASSET, "renders"); os.makedirs(REN, exist_ok=True)
VIEWS = argv[argv.index("--views") + 1] if "--views" in argv else "all"
ATLAS = json.load(open(os.path.join(SRC, "atlas.json")))["sprays"]; NAME = SPEC["name"]; t0 = time.time()
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1))
unit = lambda v: v / (np.linalg.norm(v) + 1e-9)
LODS = [  # trunk sides and rings, branch wood (2 bent, 1 straight), shortest branch that keeps its wood, and for the cards:
    # side sprays (1 in n), scale, widening and tone that keep coverage and brightness level with LOD0 (scripts/match-lods.mjs)
    dict(sides=9, rings=13, wood=2, minWood=1.1, every=1, scale=1.00),
    dict(sides=6, rings=7, wood=1, minWood=2.2, every=3, scale=1.40, widen=1.04),
    dict(sides=4, rings=4, wood=0, every=0, scale=1.00, widen=1.0, tone=1.50, core=7),                   # one card per branch, as long as the branch
]


def outline(cell, idx):
    """Card half-widths at the chosen stations, widened so the straight edges still enclose every skipped station."""
    y = np.array(cell["stations"]); out = [y[list(idx)]]
    for side, sgn in (("left", -1), ("right", 1)):
        w = np.array(cell[side]) * sgn; k = w[list(idx)].copy()
        for a in range(len(idx) - 1):
            for j in range(idx[a] + 1, idx[a + 1]):
                f = (y[j] - y[idx[a]]) / (y[idx[a + 1]] - y[idx[a]]); lack = w[j] - (k[a] * (1 - f) + k[a + 1] * f)
                if lack > 0: s = f * f + (1 - f) ** 2; k[a] += lack * (1 - f) / s; k[a + 1] += lack * f / s
        out.append(np.minimum(k, 0.348) * sgn)
    return out


class Build:
    """Collects triangles for one mesh: position, normal, uv, wind, shade; material 0 bark, 1 leaves."""
    def __init__(s): s.v, s.n, s.uv, s.w, s.c, s.f, s.m, s.k = [], [], [], [], [], [], [], 0
    def add(s, v, n, uv, w, c, f, m):
        s.v.append(v); s.n.append(n); s.uv.append(uv); s.w.append(w); s.c.append(c); s.f.append(np.asarray(f) + s.k); s.m += [m] * len(f); s.k += len(v)


def grow(var, seed):
    r = np.random.default_rng(seed); H, R, clear = var["height"], var["crownRadius"], var["clear"]
    ph = r.uniform(0, 6.28, 4)
    def axis(z):
        t = max(z, 0) / H; return np.array([var["lean"] * t ** 2 + .05 * math.sin(3.1 * t + ph[0]) * t, .05 * math.sin(4.3 * t + ph[1]) * t + .3 * var["lean"] * math.sin(2 * t) * t, z])
    def radius(z):
        t = min(max(z, 0) / H, 1); return var["dbh"] / 2 * (1 - t) ** .85 * 1.08 + .006
    B = []; az = r.uniform(0, 6.28); n = var["whorls"]; bare_az = r.uniform(0, 6.28)
    def branch(z, a, scale, dead=False):
        u = (z - clear) / (H - clear); q = max(1 - u, 0.0)
        ln = R * q ** .92 * (.66 + .34 * sm(-.02, .16, u)) * scale * r.lognormal(0, .13) + .24
        if math.cos(a - bare_az) > .45: ln *= var["shaded"]                                                # one shaded, shorter side
        e0 = (.95 * max(u, 0) ** 1.5 - .30 * q + r.normal(0, .08)) if not dead else r.uniform(-.55, -.05)
        S = 9; s = np.linspace(0, 1, S)
        pitch = e0 - .42 * q * np.sin(np.pi * np.minimum(s * 1.25, 1)) + (.80 * q + .10) * s ** 2.4
        yaw = a + r.normal(0, .16) * s; st = ln / (S - 1); d = np.stack([np.cos(yaw) * np.cos(pitch), np.sin(yaw) * np.cos(pitch), np.sin(pitch)], 1)
        P = axis(z) + np.vstack([np.zeros(3), np.cumsum(d[:-1] * st, 0)])
        b = dict(P=P, len=ln, u=u, phase=r.random(), dead=dead, r0=min(.005 + .0068 * ln, radius(z) * .55) * (1.5 if dead else 1), sprays=[])
        at = lambda t: (P[min(int(t * (S - 1)), S - 2)] * (1 - (t * (S - 1) - min(int(t * (S - 1)), S - 2))) + P[min(int(t * (S - 1)), S - 2) + 1] * (t * (S - 1) - min(int(t * (S - 1)), S - 2)), d[min(int(t * (S - 1)), S - 2)])
        kinds = ["dead"] if dead else (["tip", "thin", "tip"] if ln < .8 else ["long", "broad", "hang", "thin", "hang"])
        def spray(t, sgn, size, ang, down):
            kind = kinds[r.integers(len(kinds))]; p, fwd = at(t); flat = unit(np.cross([0, 0, 1.0], fwd)); D = unit(fwd * math.cos(ang) + flat * sgn * math.sin(ang) + np.array([0, 0, -down]))
            X = unit(np.cross(D, [0, 0, 1.0])); N = np.cross(X, D); roll = r.normal(0, .52); X, N = X * math.cos(roll) + N * math.sin(roll), N * math.cos(roll) - X * math.sin(roll)
            b["sprays"].append(dict(kind=kind, p=p, D=D, X=X, N=N, size=size / SIZE[kind], t=t, bend=r.uniform(.10, .45) * (.4 + q), tip=sgn == 0, tone=r.uniform(.80, 1.12)))
        tl = min(max(ln * .56, .34), 1.1); tt = max(1 - tl / ln * .92, 0); spray(tt, 0, tl, 0, 0); b["woodEnd"] = min(tt + (.45 if dead else .12), 1)
        e = b["sprays"][0]; D = unit(P[-1] - e["p"]) if tt < .97 else e["D"]; X = unit(np.cross(D, [0, 0, 1.0])); N = np.cross(X, D); g = r.choice([-1, 1]) * r.uniform(.35, .85)
        e.update(D=D, X=X * math.cos(g) + N * math.sin(g), N=N * math.cos(g) - X * math.sin(g), bend=r.uniform(.25, .60))      # rolled, so a tip is never a bare line from the side
        if ln > .9 and not dead:                                    # a second, shorter card rolled across the first: a tip with volume
            g2 = g - math.copysign(r.uniform(.8, 1.1), g); X0 = unit(np.cross(D, [0, 0, 1.0])); N0 = np.cross(X0, D); size = tl * r.uniform(.6, .8); k2 = ["tip", "thin"][r.integers(2)]
            b["sprays"].append(dict(e, kind=k2, p=e["p"] + D * tl * .22, X=X0 * math.cos(g2) + N0 * math.sin(g2), N=N0 * math.cos(g2) - X0 * math.sin(g2), size=size / SIZE[k2], bend=r.uniform(.2, .5), extra=True))
        if not dead:
            t = max(.05, .09 / ln); hang = .16 + .72 * sm(.05, .45, q) * sm(.6, 1.6, ln); sgn = 1 if r.random() < .5 else -1
            while t < .82:
                size = min(max((ln * (1 - t) * .74 + .26) * r.uniform(.85, 1.2), .30), 1.30)
                spray(t, sgn, size, r.uniform(.72, 1.05), hang * r.uniform(.5, 1.4)); sgn = -sgn; t += (.36 + .07 * ln) / ln * r.uniform(.8, 1.2)
            if ln > .95 and q > .12:
                t = max(.08, .12 / ln)
                while t < .72:
                    p, fwd = at(t); kind = "comb" if r.random() < .5 else "comb2"; size = min(max(ln * r.uniform(.60, .78), .6), 1.60); X = unit(np.cross(fwd, [0, 0, 1.0]))
                    b["sprays"].append(dict(kind=kind, p=p, D=unit(fwd + np.array([0, 0, -.05])), X=X, N=np.cross(X, fwd), size=size / SIZE[kind], t=t, bend=.06, tip=False, comb=True, tone=r.uniform(.84, 1.04))); t += size / ln * 1.02
        B.append(b)
    zs = clear + (H - .30 - clear) * np.linspace(0, 1, n) ** .78
    for i, z in enumerate(zs):
        k = r.integers(5, 7) if i < n - 5 else 4; az += .7
        for j in range(k):
            if r.random() < var["gaps"] * (1.6 if z < H * .55 else .4): continue
            branch(z + r.normal(0, .05), az + j * 6.283 / k + r.normal(0, .16), 1.0)
        if i < n - 3:
            for _ in range(2): branch(z + (zs[min(i + 1, n - 1)] - z) * r.uniform(.3, .7), r.uniform(0, 6.28), r.uniform(.45, .75))
    for _ in range(int(clear * 9)): branch(r.uniform(min(1.1, clear), clear + .9), r.uniform(0, 6.28), r.uniform(.12, .46), dead=True)
    return dict(axis=axis, radius=radius, branches=B, H=H, R=R, clear=clear, lobes=r.uniform(0, 6.28), seed=seed)

SIZE = {k: c["stations"][-1] - c["stem"] for k, c in ATLAS.items()}


def build(tree, L):
    o = Build(); H, R, ax, rad = tree["H"], tree["R"], tree["axis"], tree["radius"]; k = L["sides"]
    zs = np.concatenate([[-SPEC["baseDepth"], 0, .12, .35, .8] if L["rings"] > 9 else [-SPEC["baseDepth"], .1, .6] if L["rings"] > 5 else [-SPEC["baseDepth"], .5], np.linspace(1.6, H - .05, L["rings"] - (5 if L["rings"] > 9 else 3 if L["rings"] > 5 else 2))])
    rep = max(1, round(2 * math.pi * rad(1) / .6)); q = np.arange(k + 1) / k * 2 * math.pi
    V, N, UV, W, C = [], [], [], [], []
    for z in zs:
        fl = math.exp(-max(z, 0) / .28); rr = rad(z) * (1 + fl * (.36 + .09 * np.cos(q * 5 + tree["lobes"]) * (1 if k > 6 else 0)))
        ring = ax(z) + np.stack([np.cos(q) * rr, np.sin(q) * rr, np.zeros(k + 1)], 1); V.append(ring)
        N.append(np.stack([np.cos(q), np.sin(q), np.full(k + 1, .02 + .35 * fl)], 1)); UV.append(np.stack([q / (2 * math.pi) * rep, np.full(k + 1, z / 1.2)], 1))
        W.append(np.tile([max(z, 0) / H, 0, 0, 0], (k + 1, 1))); inner = 1 - .50 * sm(tree["clear"] - .5, tree["clear"] + 1.5, z) * sm(H, H * .75, z) if z < H else 1
        C.append(np.full(k + 1, inner * (.58 + .42 * sm(0, .9, z))))
    i, j = np.meshgrid(np.arange(len(zs) - 1), np.arange(k), indexing="ij"); a = (i * (k + 1) + j).ravel()
    o.add(np.vstack(V), np.vstack(N), np.vstack(UV), np.vstack(W), np.concatenate(C), np.vstack([np.stack([a, a + 1, a + k + 2], 1), np.stack([a, a + k + 2, a + k + 1], 1)]), 0)
    def shade(p):
        c = ax(p[2]); u = min(max((p[2] - tree["clear"]) / (H - tree["clear"]), 0), 1); edge = R * (1 - u) ** .92 + .25
        return .46 + .54 * sm(.18, .96, np.linalg.norm((p - c)[:2]) / edge) ** .9 * (.86 + .14 * u)
    def crown(p, card):                                             # soft, full crown: mostly outward and up, a little of the card itself
        c = ax(p[2]); out = unit((p - c) * [1, 1, 0]); return unit(out * .66 + np.array([0, 0, .42]) + card * (.42 if card[2] > 0 else -.42))
    def card(kind, p, D, X, Nn, size, bend, b, st, t_at, widen=1.0, fold=0, tone=1.0, path=None):
        """path(f) gives the point at fraction f of the card; without it the card starts at p and bends about its width."""
        c = ATLAS[kind]; y, lf, rt = outline(c, st); i = list(ATLAS).index(kind); n = len(st); vv, nn, uu, ww, cc = [], [], [], [], []
        ln = y - c["stem"]; pos = p.copy(); prev = ln[0]; tot = ln[-1]; roll = None
        if path is not None:                                        # keep the roll of X, N about the path
            X0 = unit(np.cross(D, [0, 0, 1.0])); roll = math.atan2(float(X @ np.cross(X0, D)), float(X @ X0))
        for m in range(n):
            f = max(ln[m], 0) / tot; an = bend * f
            if path is not None:
                pos = path(f); dd = unit(path(min(f + .12, 1)) - path(max(f - .12, 0))); X1 = unit(np.cross(dd, [0, 0, 1.0])); N1 = np.cross(X1, dd); X, nm = X1 * math.cos(roll) + N1 * math.sin(roll), N1 * math.cos(roll) - X1 * math.sin(roll)
            else:
                dd = D * math.cos(an) - Nn * math.sin(an); pos = pos + dd * (ln[m] - prev) * size if m else p + D * ln[0] * size; prev = ln[m]; nm = Nn * math.cos(an) + D * math.sin(an)
            for x in ((lf[m], 0.0, rt[m]) if fold else (lf[m], rt[m])):
                v = pos + (X * math.cos(fold) * x - nm * math.sin(fold) * abs(x)) * size * widen; vv.append(v); nn.append(crown(v, nm)); cc.append(.95 if kind == "dead" else min(shade(v) * tone * (.74 + .34 * f), 1))
                uu.append((((i % 4 + .5) * .7 + x) / 2.8, ((i // 4) * 1.4 + y[m]) / 2.8)); ww.append((min(max(v[2], 0) / H, 1), min((t_at + (1 - t_at) * f) * b["len"] / R, 1), .25 + .75 * f, b["phase"]))
        w = 3 if fold else 2; f = [t for m in range(n - 1) for g in range(w - 1) for t in ((w * m + g, w * m + g + 1, w * m + g + w + 1), (w * m + g, w * m + g + w + 1, w * m + g + w))]
        o.add(np.array(vv), np.array(nn), np.array(uu), np.array(ww), np.array(cc), f, 1)
    def along(b, t0, t1):                                           # the stretch of a bough from t0 to t1; past the tip it runs on, drooping
        P = b["P"]
        def path(f):
            t = (t0 + (t1 - t0) * f) * 8; i = min(int(t), 7); return P[i] * (1 - t + i) + P[i + 1] * (t - i) - np.array([0, 0, max(t / 8 - 1, 0) ** 1.5 * b["len"] * .6])
        return path
    for bi, b in enumerate(tree["branches"]):
        P = b["P"]
        if L["wood"] and (b["len"] > L["minWood"] or (b["dead"] and L["wood"] == 2)):
            we = b["woodEnd"] * 8; idx = [0, we * .5, we] if L["wood"] == 2 and (b["dead"] or b["len"] > 2.2) else [0, we]; vv, nn, uu, ww, cc = [], [], [], [], []
            for m in idx:
                i0 = min(int(m), 7); pm = P[i0] * (1 - m + i0) + P[i0 + 1] * (m - i0); d = unit(P[i0 + 1] - P[i0]); x = unit(np.cross(d, [0, 0, 1.0])); y = np.cross(x, d); rr = b["r0"] * (1 if b["dead"] else .8) * (1 - m / 9 if not b["dead"] else 1 - .9 * m / max(we, 1e-3))
                for g in range(4):
                    an = g / 3 * 2 * math.pi + math.pi / 2; nr = x * math.cos(an) + y * math.sin(an); vv.append(pm + nr * rr); nn.append(nr); uu.append((g / 3 * .25, m / 8 * b["len"] / 1.2)); cc.append(.85 if b["dead"] else shade(pm) * .9)
                    ww.append((min(max(pm[2], 0) / H, 1), min(m / 8 * b["len"] / R, 1), 0, b["phase"]))
            f = [t for m in range(len(idx) - 1) for g in range(3) for t in ((m * 4 + g, m * 4 + g + 5, m * 4 + g + 1), (m * 4 + g, m * 4 + g + 4, m * 4 + g + 5))]
            o.add(np.array(vv), np.array(nn), np.array(uu), np.array(ww), np.array(cc), f, 0)
        tone = L.get("tone", 1); widen = L.get("widen", 1) * (1 + L.get("top", 0) * sm(.55, .85, P[0][2] / H))
        if not L["every"]:                                            # far: one card as long as the bough, rolled well over so it shows from the side
            if b["dead"]: continue
            e = b["sprays"][0]; roll = (1 if bi % 2 else -1) * (.62 + .5 * b["phase"]); X = unit(np.cross(e["D"], [0, 0, 1.0])); N = np.cross(X, e["D"]); kind = ("thin", "comb2", "hang", "long")[bi % 4] if b["len"] > 1.2 else "tip"; D = unit(unit(P[-1] - P[0]) - np.array([0, 0, .30 * (1 - b["u"])]))
            X = unit(np.cross(D, [0, 0, 1.0])); N = np.cross(X, D); X, N = X * math.cos(roll) + N * math.sin(roll), N * math.cos(roll) - X * math.sin(roll)
            card(kind, P[0] - D * b["len"] * .13, D, X, N, b["len"] * 1.13 / SIZE[kind], .25, b, (0, 5), 0, widen * min(1.2, .48 + .85 / b["len"] ** .7) * (1 - .25 * sm(.6, .9, P[0][2] / H)), 0, e["tone"] * tone)
            if bi % L["core"] == 0 and b["len"] > .8:                  # an inner curtain on some boughs closes the crown around the trunk
                card("comb2", P[0], D, unit(np.cross(D, [0, 0, 1.0])), np.cross(unit(np.cross(D, [0, 0, 1.0])), D), b["len"] * .72 / SIZE["comb2"], .1, b, (0, 5), 0, 1.25, 1.15, .8 * tone)
            continue
        if L["every"] == 1 and not b["dead"] and b["len"] > 1.1:
            e = b["sprays"][0]; t1 = min(b["woodEnd"], .85); ln = b["len"] * (t1 - .06); g = (1 if bi % 2 else -1) * (1.05 + .4 * b["phase"]); X0 = unit(np.cross(e["D"], [0, 0, 1.0])); N0 = np.cross(X0, e["D"])
            card("thin", P[0], e["D"], X0 * math.cos(g) + N0 * math.sin(g), N0 * math.cos(g) - X0 * math.sin(g), ln / SIZE["thin"], 0, b, (0, 3, 5) if b["len"] > 2.2 else (0, 5), .06, min(1.5, 1.0 / ln ** .5), 0, .9 * tone, along(b, .06, t1))
        side = combs = 0
        for s in b["sprays"]:
            near = L["every"] == 1; ln = s["size"] * SIZE[s["kind"]]
            if s.get("comb"):                                         # curtain hanging on both sides of the bough
                combs += 1
                if near or (combs == 1 and b["len"] > 1.3):
                    card(s["kind"], s["p"], s["D"], s["X"], s["N"], s["size"] * (1 if near else 1.15), 0, b, (0, 3, 5) if near else (0, 5), s["t"], widen * (.72 if ln > 1.2 else .85) * (1 if near else 1.15), 1.05, s["tone"] * tone, along(b, s["t"], min(s["t"] + ln * (1 if near else 1.15) / b["len"], 1.02)))
            elif s["tip"] and not s.get("extra"):
                k = 1 if near else 1.12; t0_ = max(1 - ln * k / b["len"] * .92, 0)
                card(s["kind"], s["p"], s["D"], s["X"], s["N"], s["size"] * k, s["bend"], b, (0, 2, 5) if near and ln > .75 else (0, 5), t0_, widen, .42 if near else 0, s["tone"] * tone, along(b, t0_, t0_ + ln * k / b["len"]) if near and not b["dead"] else None)
            elif s.get("extra"):
                if near: card(s["kind"], s["p"], s["D"], s["X"], s["N"], s["size"], s["bend"], b, (0, 5), s["t"], widen, 0, s["tone"] * tone)
            else:
                side += 1
                if not near and (side + bi) % L["every"]: continue
                card(s["kind"], s["p"], s["D"], s["X"], s["N"], s["size"] * L["scale"], s["bend"], b, (0, 5), s["t"], widen, (.42 if s["tone"] < .98 else -.42) if near and ln > 1.05 else 0, s["tone"] * tone)
    if L["every"]:                                                  # needles around the thin upper trunk
        for q_, h in enumerate((3.9, 2.9, 2.0)):
            a = 1.9 * q_ + .4; card("hang", ax(H - h), np.array([0, 0, 1.0]), np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]), 1.5 / SIZE["hang"], 0, dict(len=.3, phase=.5), (0, 5), 0, 1.0)
    top = ax(H - .50)                                                # leader shoot: crossed cards
    for a in ((0, 1.57) if L["sides"] > 5 else (0.6,)):
        card("thin", ax(H - 1.5), np.array([0, 0, 1.0]), np.array([math.cos(a + .8), math.sin(a + .8), 0]), np.array([-math.sin(a + .8), math.cos(a + .8), 0]), 1.35 / SIZE["thin"], 0, dict(len=.3, phase=.5), (0, 5), 0, .8)
        card("tip", top, np.array([0, 0, 1.0]), np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]), .55 / SIZE["tip"], 0, dict(len=.3, phase=.5), (0, 5), 0, .7)
    return o


for x in list(bpy.data.objects): bpy.data.objects.remove(x)
sc = bpy.context.scene
def image(f, data=False):
    i = bpy.data.images.load(os.path.join(SRC, f)); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i
def material(name, leaf):
    m = bpy.data.materials.new(f"{NAME}_{name}"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; add = nt.nodes.new
    c, n, nm, vc, mx = add("ShaderNodeTexImage"), add("ShaderNodeTexImage"), add("ShaderNodeNormalMap"), add("ShaderNodeVertexColor"), add("ShaderNodeMix")
    c.image, n.image = image(f"{'leaf' if leaf else 'bark'}_albedo.png"), image(f"{'leaf' if leaf else 'bark'}_normal.png", True); vc.layer_name = "Color"; mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    nt.links.new(c.outputs[0], mx.inputs[6]); nt.links.new(vc.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], p.inputs["Base Color"]); nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = .62 if leaf else .9
    if leaf:
        g = add("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .5; nt.links.new(c.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], p.inputs["Alpha"])
    return m
MATS = [material("bark", False), material("leaves", True)]


def to_mesh(name, o):
    v, f = np.vstack(o.v), np.vstack(o.f); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", (np.arange(len(f)) * 3).astype(np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set("material_index", np.array(o.m, np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    for m in MATS: me.materials.append(m)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(o.uv)[f.ravel()].astype(np.float32).ravel())
    c = np.concatenate(o.c); me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.stack([c ** .92, c, c ** 1.12, np.ones_like(c)], 1).astype(np.float32).ravel())
    me.attributes.new("_WIND", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.clip(np.vstack(o.w), 0, 1).astype(np.float32).ravel())
    me.normals_split_custom_set_from_vertices(np.vstack(o.n) / np.linalg.norm(np.vstack(o.n), axis=1, keepdims=True)); me.validate()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob

rep, objs = [], {}
for vi, var in enumerate(SPEC["variants"]):
    tree = grow(var, SPEC["seed"] + 101 * vi); lods = []
    for li, L in enumerate(LODS):
        o = build(tree, L); n = f"{NAME}_{var['id']}_lod{li}"; objs[n] = to_mesh(n, o); lods.append({"node": n, "triangles": len(o.m), "leafTriangles": sum(o.m)})
    ax, H = tree["axis"], tree["H"]; mid = H * .5; g = lambda p: [round(float(p[0]), 3), round(float(p[2]), 3), round(float(-p[1]), 3)]   # to glTF axes
    b = np.vstack([np.array(objs[lods[0]["node"]].bound_box)])
    rep.append({"id": var["id"], "height": round(float(b[:, 2].max()), 2), "radius": round(float(np.abs(b[:, :2]).max()), 2), "bounds": {"min": [round(float(b[:, 0].min()), 3), round(float(b[:, 2].min()), 3), round(float(-b[:, 1].max()), 3)], "max": [round(float(b[:, 0].max()), 3), round(float(b[:, 2].max()), 3), round(float(-b[:, 1].min()), 3)]}, "branches": len(tree["branches"]), "sprays": sum(len(x["sprays"]) for x in tree["branches"]), "lods": lods,
                "collision": [{"shape": "capsule", "from": g(ax(0)), "to": g(ax(mid)), "radius": round(tree["radius"](.8) * 1.05, 3)}]})
    print("TREE", json.dumps(rep[-1]))
json.dump({"baseDepth": SPEC["baseDepth"], "variants": rep}, open(os.path.join(SRC, "tree.json"), "w"), indent=1)
bpy.ops.export_scene.gltf(filepath=os.path.join(SRC, "tree_raw.glb"), export_format="GLB", export_materials="EXPORT", export_image_format="NONE", export_attributes=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_normals=True, export_yup=True, export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "tree.blend")); print(f"exported {time.time() - t0:.0f}s")

# ---- review renders --------------------------------------------------------------------------------
if VIEWS != "none":
    sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "OPTIX"
    cy = sc.cycles; cy.device = "GPU"; cy.samples = 32; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 4; cy.transparent_max_bounces = 48
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.50, .62, .80, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.4; sun.data.angle = .01; sun.data.color = (1, .95, .87); sun.rotation_euler = (math.radians(48), 0, math.radians(38)); sc.collection.objects.link(sun)
    gm = bpy.data.materials.new("g"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.085, .095, .04, 1); gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(gm)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; sc.view_settings.view_transform = "AgX"; sc.render.image_settings.file_format = "PNG"
    ids = [v["id"] for v in SPEC["variants"]]
    def shot(name, place, pos, target, lens=50, size=(1200, 1000)):
        for n, ob in objs.items(): ob.hide_render = n not in place; ob.location = (*place.get(n, (0, 0)), 0)
        cam.location = pos; cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; sc.render.resolution_x, sc.render.resolution_y = size
        sc.render.filepath = os.path.join(REN, name); bpy.ops.render.render(write_still=True)
    n = lambda i, l: f"{NAME}_{ids[i]}_lod{l}"
    if VIEWS == "all":
        shot("variants.png", {n(i, 0): ((i - 1) * 8.5, 0) for i in range(3)}, (0, -46, 5), (0, 0, 9.6), 58)
        shot("close.png", {n(1, 0): (0, 0)}, (1.2, -5.2, 1.7), (0, 0, 2.6), 32)
        shot("trunk.png", {n(2, 0): (0, 0)}, (.9, -3.0, 1.7), (0, 0, 1.3), 35)
    shot("lods.png", {n(0, l): ((l - 1) * 8.0, 0) for l in range(3)}, (0, -46, 5), (0, 0, 8.6), 58)
    print(f"rendered {time.time() - t0:.0f}s")
