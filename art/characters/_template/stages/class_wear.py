"""Wear and dirt on the rebel class outfits (outfit.class), the last layer that 05_texture.py paints on the gear.

It follows causes, not only noise: rust starts at edges and bolts and runs down, padded cloth fades on its rolls and
keeps dirt in its seams, knees go pale, dust rises from the ground. Points are world metres after stage 06 (floor lift
included). The older rebels do not use it.
"""
import math

import bpy
import numpy as np

SEAM = (1.078, 0.062)                              # lowest seam of the quilted vest and the pitch of its rolls: rebel_gear.vest()


class Wear:
    def __init__(self, T, p, names, col, rough, relief, cv, ao, sel, lift, outfit):
        self.T, self.p, self.names, self.col, self.rough, self.relief = T, p, names, col, rough, relief
        self.cv, self.ao, self.sel, self.lift, self.outfit = cv, ao, sel, lift, outfit
        self.z = p[:, 2] - lift
        self.edge = T.sstep(np.percentile(cv, 90), np.percentile(cv, 98), cv)

    def is_(self, *group):
        return np.isin(self.names, group)

    def n(self, f, seed, o=4, st=(1, 1, 1)):
        # turned off the axes, so that no lattice shows
        q = self.p @ np.array([[0.36, 0.48, -0.80], [-0.80, 0.60, 0.0], [0.48, 0.64, 0.60]], np.float32) if st == (1, 1, 1) else self.p
        return self.T.fbm(q, f, seed, o, stretch=st)

    def near(self, mask, px, outside=0.0):
        """How close a texel lies to the mask on its own piece of the sheet: 1 on it, falling to 0 over about px texels.
        outside: the value of the empty sheet round the pieces, 1 to measure from their borders too."""
        g = np.full(self.sel.shape, outside, np.float32)
        g[self.sel] = mask
        out = g.copy()
        for k in range(px):
            g = np.maximum.reduce([g, np.roll(g, 1, 0), np.roll(g, -1, 0), np.roll(g, 1, 1), np.roll(g, -1, 1)]) if k % 2 else \
                np.maximum.reduce([g, *(np.roll(np.roll(g, a, 0), b, 1) for a in (-1, 1) for b in (-1, 1))]) * 1.0
            out += g
        return (out / (px + 1))[self.sel]

    def tone(self, m, k):
        self.col[m] *= np.broadcast_to(np.asarray(k, np.float32), (len(self.col),))[m][:, None]

    def lay(self, m, rgb, k):
        T = self.T
        k = np.clip(np.where(m, k, 0), 0, 1)
        self.col[:] = T.mix(self.col, np.broadcast_to(T.lin(rgb), self.col.shape), k)

    # --------------------------------------------------------------
    def stains(self, m, seed, much=1.0):
        """Old water and oil stains with a darker rim, and an uneven grey-brown film."""
        T = self.T
        n = self.n(7.0, seed, 5)
        inside, rim = T.sstep(0.555, 0.60, n), T.gauss(n - 0.565, 0.010)
        self.lay(m, (0.215, 0.185, 0.150), much * (0.34 * inside + 0.22 * rim) * T.sstep(0.35, 0.6, self.n(22, seed + 1)))
        self.lay(m, (0.33, 0.285, 0.225), much * 0.34 * T.sstep(0.40, 0.68, self.n(15, seed + 2, 5)))

    def thread(self, m, d, along, width=0.0011, step=0.0065):
        """A sewn line: d metres from it, along metres on it. Shaded groove, pale thread, small dimples."""
        T = self.T
        on = np.where(m, T.gauss(d, width), 0)
        dash = (np.mod(along, step) < step * 0.68).astype(np.float32)
        self.tone(m, 1 - 0.30 * np.where(m, T.gauss(d, width * 3.2), 0))
        self.col[:] = T.mix(self.col, self.col * 2.1 + 0.035, 0.80 * on * dash)
        self.relief += 0.00030 * on * (dash - 0.6)

    def coat(self):
        T, p, z = self.T, self.p, self.z
        m = self.is_("M_rebel_jacket")
        if not m.any():
            return
        ax, y = np.abs(p[:, 0]), p[:, 1]
        self.tone(m, 0.90 + 0.34 * (self.n(3.6, 701, 3) - 0.5) + 0.20 * (self.n(48, 703, 3) - 0.5))
        torso = m & (ax < 0.205)
        if self.outfit["body"] == "vest":
            t = (z - SEAM[0]) / SEAM[1]
            d = np.abs(t - np.rint(t)) * SEAM[1]
            body = torso & (z < 1.47) & (z > 1.05)
            fade = np.where(body, T.sstep(0.006, 0.026, d), 0.3)                  # the rolls take sun and rubbing, the seams keep dirt
            self.lay(body, (0.17, 0.155, 0.135), 0.60 * T.gauss(d, 0.0070) * T.sstep(0.40, 0.68, T.fbm(p, 21.0, 705, 4, stretch=(1.0, 1.0, 0.45))))
            self.col[:] = T.mix(self.col, self.col * 1.32 + 0.012, np.where(m, fade * T.sstep(0.42, 0.66, self.n(17, 707, 5)) * 0.62, 0))
            self.thread(body & (np.abs(p[:, 0]) > 0.024), d, np.arctan2(p[:, 0], -y) * 0.15, 0.0016, 0.0105)
        vest = self.outfit["body"] == "vest"
        self.stains(m, 711, 1.15 if vest else 0.28)
        drip = T.fbm(p, 48.0, 712, 4, stretch=(1.0, 1.0, 0.16))                    # what ran down across the rolls
        self.lay(torso, (0.21, 0.18, 0.145), (0.40 if vest else 0.22) * T.sstep(0.56, 0.70, drip) * T.sstep(0.42, 0.62, self.n(8, 714, 3)))
        drag = T.sstep(1.24, 1.08, z) if self.outfit["body"] == "vest" else T.sstep(0.98, 0.80, z)
        self.lay(torso, (0.30, 0.25, 0.19), 0.55 * drag * T.sstep(0.32, 0.62, self.n(19, 713, 5)))        # dust at the hem
        self.lay(torso, (0.17, 0.15, 0.125), 0.42 * T.sstep(0.135, 0.185, ax) * T.gauss(z - 1.37, 0.075) * (0.4 + self.n(24, 715)))   # sweat
        front = m & (y < -0.05) & (ax < 0.17)
        self.lay(front, (0.20, 0.17, 0.14), 0.48 * T.gauss(z - 1.25, 0.10) * T.sstep(0.46, 0.64, self.n(31, 717, 5)))               # hands
        neck = m & (z > 1.50) & (ax < 0.17)
        self.lay(neck, (0.22, 0.18, 0.145), 0.50 * T.sstep(1.575, 1.625, z) * (0.35 + self.n(34, 719)))
        rub = self.near(np.where(m, self.edge, 0), 3) * T.sstep(0.40, 0.60, self.n(75, 721, 3))
        self.col[:] = T.mix(self.col, self.col * 1.55 + 0.02, np.where(m, rub * 0.55, 0))
        if not vest:
            self.jacket(m, ax, y)
        if self.outfit["body"] == "vest":                                         # two repairs, sewn on by hand
            for cx, cz, w, h, back, tint in ((-0.085, 1.168, .037, .030, True, (0.43, 0.385, 0.295)), (0.098, 1.170, .030, .025, False, (0.375, 0.365, 0.265))):
                u, v = p[:, 0] - cx + 0.10 * (z - cz), z - cz
                face = m & ((y > 0.02) if back else (y < -0.02))
                box = np.maximum(np.abs(u) / w, np.abs(v) / h)
                self.lay(face & (box < 1), tint, 0.86)
                self.tone(face & (box < 1), 0.80 + 0.45 * self.n(130, 723, 2))
                self.tone(face, 1 - 0.40 * T.gauss((box - 1.03) * h, 0.0016))
                self.thread(face & (box < 1), (box - 0.86) * h, u + v, 0.0016, 0.0100)
                self.relief += np.where(face & (box < 1), 0.0005, 0)
        self.rough[m] = np.clip(self.rough[m], 0.93, 1)

    def jacket(self, m, ax, y):
        """The work jacket: sewn from pieces like a real one, and dirty where it touches things, clean between."""
        T, p, z = self.T, self.p, self.z
        body = m & (ax < 0.29) & (z < 1.08)
        hem = float(np.percentile(z[body], 0.5)) if body.any() else 0.88
        arm = 0.976 * (ax - 0.186) + 0.215 * (z - 1.50)                            # the plane in which the sleeve is set in
        seams = [(m & (z > 1.29) & (z < 1.60), arm, z + y, 0.004),
                 (m & (z > 1.44) & (arm < 0) & (ax > 0.075), y + 0.030, ax, 0.004),      # over the shoulder
                 (m & (ax > 0.125) & (ax < 0.26) & (z < 1.30) & (arm < 0.05), y + 0.030, z, 0.004),      # down the side
                 (m & (y > 0.02) & (arm < 0) & (z < 1.50), z - 1.405, p[:, 0], 0.004),      # the yoke across the back
                 (m & (y < -0.04) & (ax < 0.05) & (z > 1.07) & (z < 1.52), ax - 0.0185, z, 0.0),      # both sides of the front strip
                 (m & (z < 1.02) & (ax < 0.29), z - hem - 0.020, p[:, 0] + y, 0.0)]
        for on, d, along, second in seams:
            self.tone(on, 1 - 0.46 * T.gauss(d, 0.0016) - 0.16 * T.gauss(d, 0.007))
            self.relief += np.where(on, -0.0004 * T.gauss(d, 0.0016), 0)
            self.thread(on, d - 0.0055, along, 0.0015, 0.0100)
            if second:
                self.thread(on, d - 0.0055 - second, along, 0.0015, 0.0100)
            self.col[:] = T.mix(self.col, self.col * 1.30 + 0.012, np.where(on, 0.40 * T.gauss(d + 0.004, 0.0035) * T.sstep(0.40, 0.62, self.n(52, 851, 4)), 0))      # the thick edge rubs pale
        grit = self.n(58, 853, 5)
        self.lay(body, (0.215, 0.175, 0.130), 0.70 * T.sstep(hem + 0.11, hem + 0.010, z + 0.07 * (self.n(13, 855, 5) - 0.5)) * (0.35 + 0.65 * T.sstep(0.35, 0.60, grit)))      # the hem drags
        sleeve = m & (ax > 0.30)
        if sleeve.any():
            end = float(np.percentile(ax[sleeve], 99))
            self.lay(sleeve, (0.195, 0.160, 0.120), 0.66 * T.sstep(end - 0.085, end - 0.010, ax + 0.05 * (self.n(16, 857, 4) - 0.5)) * (0.4 + 0.6 * T.sstep(0.35, 0.60, grit)))
            elbow = T.gauss(ax - 0.455, 0.045) * T.sstep(0.0, 0.05, y)
            self.lay(sleeve, (0.245, 0.200, 0.150), 0.62 * elbow * T.sstep(0.36, 0.58, self.n(27, 859, 5)))
            self.col[:] = T.mix(self.col, self.col * 1.35 + 0.010, np.where(sleeve, 0.45 * elbow * T.sstep(0.50, 0.66, self.n(44, 861, 4)), 0))
        wipe = m & (y < 0) & (ax > 0.10) & (ax < 0.27)                              # hands wiped on the hips
        self.lay(wipe, (0.165, 0.135, 0.105), 0.55 * T.gauss(z - 0.98, 0.055) * T.sstep(0.46, 0.60, T.fbm(p, 30.0, 863, 5, stretch=(1.0, 1.0, 0.4))))
        spot = 0.72 * self.n(7.5, 865, 5) + 0.28 * self.n(60, 867, 4)               # a few oil stains with a firm edge and a darker middle
        self.lay(m, (0.135, 0.115, 0.095), 0.30 * T.sstep(0.648, 0.664, spot) + 0.22 * T.sstep(0.670, 0.700, spot))
        self.lay(m, (0.260, 0.225, 0.175), 0.20 * T.sstep(0.50, 0.66, self.n(10, 873, 5)))       # a thin film, so that it is not laundry-clean
        self.lay(m, (0.150, 0.125, 0.100), 0.55 * T.sstep(0.735, 0.750, self.n(95, 869, 3)) * T.sstep(0.50, 0.62, self.n(6, 871, 3)))      # splashes

    def sewn_on(self):
        """Patches of other cloth: stitched round the edge, frayed, with the dirt of what they sit on."""
        T, p = self.T, self.p
        for o in bpy.data.objects:
            if not (o.type == "MESH" and o.name.endswith("_low") and (o.name.startswith("rag_sleeve_") or o.name.startswith("rag_") and "_patch" in o.name)):
                continue
            q = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices], np.float32)
            c = q.mean(0)
            ax = np.linalg.eigh(np.cov((q - c).T))[1]                            # thickness, short side, long side
            a = (q - c) @ ax
            lo, hi = a.min(0), a.max(0)
            x = (p - c) @ ax
            on = np.all((x > lo - 0.0015) & (x < hi + 0.0015), axis=1)
            if not on.any():
                continue
            d = np.minimum.reduce([x[:, 1] - lo[1], hi[1] - x[:, 1], x[:, 2] - lo[2], hi[2] - x[:, 2]])
            seed = 881 + int(abs(c[0]) * 900)
            self.tone(on, 0.84 + 0.40 * (self.n(36, seed, 4) - 0.5) + 0.10 * T.gauss(np.mod((x[:, 1] + x[:, 2]) * 330, 1.0) - 0.5, 0.25))
            self.lay(on, (0.205, 0.170, 0.130), 0.62 * T.sstep(0.48, 0.66, self.n(17, seed + 1, 5)))
            self.tone(on, 1 - 0.45 * T.gauss(d - 0.0002, 0.0022))
            fray = T.sstep(0.0040, 0.0010, d) * T.sstep(0.44, 0.60, self.n(150, seed + 2, 2))
            self.col[:] = T.mix(self.col, self.col * 1.9 + 0.03, np.where(on, 0.55 * fray, 0))
            self.thread(on, d - 0.0072, x[:, 1] + x[:, 2], 0.0018, 0.0105)

    def signs(self):
        """The crosses stay readable; their edges are scuffed. The white helmet is grimy, its dent has a lit and a shaded side."""
        T, p, z = self.T, self.p, self.z
        field = self.is_("M_rebel_field", "M_rebel_cross")
        if not field.any():
            return
        self.tone(field, 0.86 + 0.24 * (self.n(40, 891, 4) - 0.5))
        self.lay(field, (0.245, 0.215, 0.165), 0.55 * self.near(np.where(field, self.edge, 0), 4) * T.sstep(0.38, 0.58, self.n(60, 892, 4)) + 0.55 * T.sstep(0.625, 0.650, self.n(42, 893, 5)))
        shell = self.is_("M_rebel_helmet")
        self.lay(shell, (0.300, 0.260, 0.195), 0.42 * T.sstep(0.42, 0.66, self.n(13, 894, 5)) + 0.45 * T.gauss(z - 1.800, 0.012) * (0.3 + 0.7 * self.n(45, 895, 4)))
        away = p - np.array([-0.0205, 0.0, 1.8345 + self.lift], np.float32)       # medic_helmet(): 9 degrees to his right in front
        r = np.hypot(away[:, 0], away[:, 2]) / 0.028
        dent = shell & (p[:, 1] < -0.09)
        self.tone(dent, 1 + (-0.42 * T.sstep(-0.1, 0.8, away[:, 2] / 0.028) + 0.10 * T.sstep(0.1, -0.8, away[:, 2] / 0.028)) * T.sstep(1.0, 0.55, r))
        self.lay(dent, (0.80, 0.77, 0.68), 0.55 * T.gauss(r - 0.86, 0.10) * T.sstep(0.0, -0.6, away[:, 2] / 0.028))      # the lower rim catches the light
        chip = np.hypot(away[:, 0] - 0.010, away[:, 2] - 0.012) / 0.0085 + 0.9 * (self.n(110, 896, 4) - 0.5)
        self.lay(dent, (0.285, 0.255, 0.225), 0.8 * T.sstep(0.80, 0.62, chip))      # paint sprung off at its upper edge
        bag = self.is_("M_rebel_bag") & (p[:, 0] > 0.19) & (z < 1.08)
        if bag.any():
            b0 = float(np.percentile(z[bag], 1))
            self.lay(bag, (0.200, 0.165, 0.120), 0.66 * T.sstep(b0 + 0.075, b0 + 0.004, z + 0.03 * (self.n(20, 897, 4) - 0.5)) * (0.45 + 0.55 * self.n(60, 898, 4)))

    def metal(self):
        """Painted scrap, a rusty plate, and the helmet: paint, chips to bare steel at the edges, rust from edges and bolts."""
        T, p, z = self.T, self.p, self.z
        bolts = [np.array(o.matrix_world @ o.data.vertices[0].co) for o in bpy.data.objects if o.name.startswith("guard_") and "bolt" in o.name and o.name.endswith("_low")]
        steel, rusty, shell = self.is_("M_rebel_steel"), self.is_("M_rebel_rust"), self.is_("M_rebel_helmet")
        m = steel | rusty | shell
        if not m.any():
            return
        ragged = self.n(52, 731, 5)
        close = self.near(np.where(m, self.edge, 0), 9)
        bolt = np.zeros(len(p), np.float32)
        for b in bolts:
            d = p - b.astype(np.float32)
            bolt = np.maximum(bolt, T.sstep(0.020, 0.004, np.linalg.norm(d, axis=1)))
            bolt = np.maximum(bolt, 0.75 * T.gauss(np.hypot(d[:, 0], d[:, 1]), 0.0055) * T.sstep(0.0, -0.004, d[:, 2]) * T.sstep(-0.065, -0.010, d[:, 2]))
        run = T.fbm(p, 95.0, 733, 3, stretch=(1.0, 1.0, 0.07))                    # rain runs straight down
        base = np.where(rusty, 0.66, np.where(shell, 0.10, 0.17))
        amount = base + 0.42 * close + 0.45 * bolt + 1.15 * (self.n(12, 735, 5) - 0.5) + 0.55 * (ragged - 0.5) + 0.55 * (run - 0.5)
        amount = np.where(shell, amount + 0.05, amount)
        rust = np.where(m, T.sstep(0.42, 0.66, amount), 0)
        halo = np.where(m, T.sstep(0.26, 0.50, amount), 0) * (1 - rust)
        paint = self.col.copy()                                                    # as painted before, but with brush marks and dirt
        pc = np.where(steel[:, None], T.lin((0.385, 0.385, 0.365)), np.where(rusty[:, None], T.lin((0.30, 0.325, 0.30)), T.lin(tuple(self.outfit["colors"].get("helmet", (0.3, 0.28, 0.25))))))
        paint[m] = (pc * (0.84 + 0.42 * self.n(9, 737, 4) * 1.0 - 0.10 + 0.16 * (self.n(150, 739, 2) - 0.5))[:, None])[m]
        paint[m] *= (1 - 0.30 * T.sstep(0.50, 0.70, self.n(6, 741, 5)))[m][:, None]
        c = T.mix(paint, np.broadcast_to(T.lin((0.255, 0.195, 0.145)), p.shape), halo * 0.55)
        tone = self.n(64, 743, 5)
        r = T.mix(np.broadcast_to(T.lin((0.405, 0.235, 0.135)), p.shape), np.broadcast_to(T.lin((0.205, 0.130, 0.095)), p.shape), 0.75 * T.sstep(0.25, 0.75, 0.6 * tone + 0.4 * run))
        r = r * (0.62 + 0.80 * self.n(170, 745, 3))[:, None]
        c = T.mix(c, r, rust * 0.94)
        chip = np.maximum(T.sstep(0.50, 0.68, close + 0.55 * (ragged - 0.45)) * (1 - 0.55 * rust), 0)
        q = np.abs(T.fbm(p @ np.array([[0.8, 0.5, -0.33], [-0.6, 0.7, -0.4], [0.05, 0.5, 0.86]], np.float32), 60.0, 747, 2, stretch=(0.10, 1.0, 1.0)) - 0.5)
        big = np.where(shell, T.sstep(0.612, 0.622, 0.62 * self.n(46, 746, 5) + 0.38 * self.n(11, 748, 3) + 0.14 * close), 0)      # paint knocked off in flakes, rust in the middle
        rust_in = np.where(shell, T.sstep(0.622, 0.640, 0.62 * self.n(46, 746, 5) + 0.38 * self.n(11, 748, 3) + 0.14 * close), 0)
        chip = np.maximum(np.where(shell, chip * 0.55, chip), big)
        scratch = T.sstep(0.0075, 0.002, q) * T.sstep(0.52, 0.66, self.n(14, 749, 3))
        bare = np.clip(np.maximum(chip * np.where(shell, 0.75, 0.85), scratch * 0.55 * (1 - rust)), 0, 1)
        c = T.mix(c, np.where(shell[:, None], T.lin((0.33, 0.315, 0.295)), T.lin((0.43, 0.42, 0.405))) * (0.7 + 0.5 * tone)[:, None], bare)
        c = T.mix(c, r, rust_in * 0.85)
        self.col[m] = c[m]
        self.rough[m] = (0.66 + 0.28 * rust - 0.22 * bare)[m]
        self.relief[m] = (0.00045 * rust * (self.n(150, 751, 3) - 0.35) - 0.00018 * bare + 0.00012 * (self.n(200, 753, 2) - 0.5))[m]

    def red(self):
        """The red marks: cloth on the arm, tape on the charges, paint on plates and helmet."""
        T, p, z = self.T, self.p, self.z
        m = self.is_("M_rebel_accent")
        if not m.any():
            return
        head, chest = m & (z > 1.70), m & (np.abs(p[:, 0]) < 0.14) & (z < 1.45)
        plates = m & (np.abs(p[:, 0]) >= 0.14) & (z > 1.40) & (p[:, 0] * 0 == 0) & self.flat_on("guard_top")
        cloth = m & ~head & ~chest & ~plates
        self.tone(m, 0.80 + 0.36 * (self.n(24, 761, 4) - 0.5))
        painted = head | plates
        close = self.near(np.where(painted, self.edge, 0), 5)
        gone = T.sstep(0.50, 0.60, 0.30 + 0.30 * close + 0.75 * (self.n(42, 763, 5) - 0.5) + 0.45 * (self.n(9, 765, 3) - 0.5) + 0.35 * (T.fbm(p, 120.0, 767, 2, stretch=(1, 1, 0.1)) - 0.5))
        self.lay(painted, (0.225, 0.190, 0.155), gone * 0.90)
        self.lay(m, (0.22, 0.165, 0.125), 0.42 * T.sstep(0.42, 0.68, self.n(20, 769, 5)))
        self.relief += np.where(painted, -0.00025 * gone, 0)
        weave = 0.5 * T.gauss(np.mod((p[:, 0] + z) * 420, 1.0) - 0.5, 0.22) + 0.5 * T.gauss(np.mod((p[:, 0] - z) * 420, 1.0) - 0.5, 0.22)
        self.tone(cloth, 0.80 + 0.26 * weave + 0.30 * (self.n(38, 771, 4) - 0.5))
        self.lay(cloth, (0.19, 0.145, 0.115), 0.50 * self.near(np.where(cloth, self.edge, 0), 4) * (0.4 + self.n(50, 773)))
        self.relief += np.where(cloth, 0.00020 * weave, 0)
        fold = T.fbm(p, 110.0, 775, 3, stretch=(0.35, 0.35, 1.4))
        self.tone(chest, 0.78 + 0.45 * fold)
        self.relief += np.where(chest, 0.00030 * (fold - 0.5), 0)
        self.rough[m] = np.where(cloth | chest, 0.93, 0.80)[m]

    def flat_on(self, prefix):
        """Texels within 2.5 cm of the red patches on the shoulder plates."""
        out = np.zeros(len(self.p), bool)
        for o in bpy.data.objects:
            if o.name.startswith(prefix) and "patch" in o.name and o.name.endswith("_low"):
                q = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices], np.float32)
                out |= np.all((self.p > q.min(0) - 0.002) & (self.p < q.max(0) + 0.002), axis=1)
        return out

    def trousers(self):
        T, p, z = self.T, self.p, self.z
        m = self.is_("M_rebel_trousers")
        if not m.any():
            return
        y = p[:, 1]
        twill = np.mod((p[:, 0] * 1.0 + z * 1.6 + y * 0.8) * 260, 1.0)
        self.tone(m, 0.90 + 0.22 * T.gauss(twill - 0.5, 0.25) + 0.26 * (self.n(120, 781, 3) - 0.5))
        self.relief += np.where(m, 0.00012 * T.gauss(twill - 0.5, 0.25), 0)
        for sx in (1, -1):                                                        # the seam down the outside of each leg, sewn twice
            leg = m & (p[:, 0] * sx > 0) & (z < 0.93) & (z > 0.12)
            if not leg.any():
                continue
            k = np.clip((z / 0.03).astype(int), 0, 40)
            cnt = np.bincount(k[leg], minlength=41)
            my = np.bincount(k[leg], y[leg], 41) / np.maximum(cnt, 1)
            mx = np.bincount(k[leg], p[leg, 0], 41) / np.maximum(cnt, 1)
            zs = (np.arange(41) + 0.5) * 0.03
            ok = cnt > 50
            yy, xx = np.interp(z, zs[ok], my[ok]), np.interp(z, zs[ok], mx[ok])
            out = leg & ((p[:, 0] - xx) * sx > 0.02)
            self.tone(out, 1 - 0.55 * T.gauss(y - yy, 0.0014))
            for off in (0.005, 0.010):
                self.thread(out, y - yy - off, z, 0.0014, 0.0100)
        worn = np.maximum(T.gauss(z - 0.53, 0.075) * T.sstep(-0.01, -0.07, y), 0.8 * T.gauss(z - 0.90, 0.07) * T.sstep(0.03, 0.09, y))
        self.col[:] = T.mix(self.col, self.col * 1.45 + 0.010, np.where(m, worn * (0.35 + 0.65 * T.sstep(0.30, 0.62, self.n(28, 783, 5))), 0))
        self.lay(m, (0.42, 0.375, 0.31), 0.34 * worn * T.sstep(0.35, 0.60, self.n(45, 784, 4)))
        self.stains(m, 785, 0.30)
        self.lay(m, (0.36, 0.30, 0.225), 0.50 * T.sstep(0.50, 0.18, z + 0.16 * (self.n(10, 787, 4) - 0.5)) * T.sstep(0.28, 0.60, self.n(30, 789, 5)))

    def feet(self):
        T, p, z = self.T, self.p, self.z
        boot = self.is_("M_boot")
        self.tone(boot, 0.54 + 0.30 * (self.n(30, 791, 4) - 0.5))
        self.lay(boot, (0.43, 0.36, 0.28), 0.50 * T.sstep(0.46, 0.62, self.n(48, 792, 5)) * T.sstep(0.13, 0.05, z) * np.maximum(T.sstep(-0.10, -0.15, p[:, 1]), T.sstep(0.02, 0.05, p[:, 1])))     # scuffed toes and heels
        lace = self.near(np.where(boot, self.edge, 0), 3)
        self.lay(boot, (0.40, 0.33, 0.25), 0.55 * lace * T.sstep(0.40, 0.60, self.n(90, 793, 3)) * T.sstep(0.14, 0.05, z))
        self.lay(boot, (0.33, 0.275, 0.21), 0.72 * T.sstep(0.085, 0.030, z + 0.05 * (self.n(26, 795, 5) - 0.5)) * T.sstep(0.25, 0.55, self.n(60, 797, 4)))
        for name in ("M_rebel_wrap", "M_rebel_gear"):
            w = self.is_(name) & (((z < 0.36) | (np.abs(p[:, 0]) > 0.30)))
            if w.any():
                rib = T.fbm(p, 240.0, 799, 2, stretch=(0.5, 0.5, 2.0))
                self.tone(w, 0.62 + 0.62 * rib)
                self.relief += np.where(w, 0.0003 * (rib - 0.5), 0)
                fray = self.near(np.where(w, self.edge, 0), 3) * T.sstep(0.45, 0.62, self.n(160, 801, 2))
                self.lay(w, (0.50, 0.455, 0.375), fray * 0.45)
                self.stains(w, 803, 1.0)
                self.tone(w, 1 - 0.45 * T.sstep(0.80, 0.40, self.ao))

    def bags(self):
        """Canvas and leather: rubbed edges, dark handled fronts, water marks. No two charges alike."""
        T, p, z = self.T, self.p, self.z
        skin = self.is_("M_rebel_leather", "M_rebel_hide", "M_rebel_strap")
        cloth = self.is_("M_rebel_canvas", "M_rebel_gear", "M_rebel_charge", "M_rebel_bag", "M_rebel_green")
        self.relief[skin] *= 0.35                                                 # the even crackle read as dried mud
        near = self.near(np.where(skin | cloth, self.edge, 0), 4)
        waist, tool = self.on_part("rag_chest_waist", "M_rebel_hide"), self.of("bag_body", "M_rebel_hide")
        near = np.where(waist | tool, 0.35 * near, near)                            # the folds of the waistcoat are not edges; tools() paints the bag
        some = T.sstep(0.38, 0.60, self.n(66, 811, 4))
        broad_ = self.is_("M_rebel_hide") | (p[:, 0] > 0.205)
        self.tone(skin, 0.90 + 0.34 * (self.n(16, 813, 5) - 0.5))
        self.lay(skin, (0.36, 0.265, 0.18), np.where(broad_, 0.70, 0.34) * near ** 2 * (0.45 + 0.55 * self.n(140, 812, 3)))
        wide = self.near(np.where(skin, self.edge, 0), 10)                          # a row of stitches just inside the edge
        rim_ = self.near(np.where(skin, 0, 1), 10, outside=1.0)                      # all round a flat piece, also where its edge is not sharp
        wide = np.where(waist, np.clip(1 - self.from_rim("rag_chest_waist", waist) / 0.0145, 0, 1), np.where(self.is_("M_rebel_hide"), np.maximum(wide, rim_), wide))
        panel, inner = self.panel()                                                 # the holder on the thigh: measured on the panel itself
        wide = np.where(panel, np.clip(1 - inner / 0.0145, 0, 1), wide)
        broad = (self.is_("M_rebel_hide") & ~tool) | panel                                     # not on narrow straps
        row = T.gauss(wide - 0.42, 0.070) * broad
        dash = (np.mod(p @ np.array([1.0, 1.0, 1.0], np.float32), 0.0082) < 0.0053).astype(np.float32)
        self.tone(skin, 1 - 0.28 * row)
        self.lay(skin, (0.52, 0.44, 0.33), 0.72 * row * dash)
        self.relief += 0.0003 * row * (dash - 0.6)
        self.lay(broad, (0.43, 0.315, 0.215), 0.62 * T.sstep(0.62, 0.95, wide) * (0.35 + 0.65 * T.sstep(0.35, 0.60, self.n(55, 816, 4))))      # rubbed pale along the border
        self.lay(broad, (0.115, 0.080, 0.058), 0.50 * T.sstep(0.30, 0.02, wide) * T.sstep(0.36, 0.62, self.n(13, 822, 4)))                    # dark and greasy where hands go
        self.lay(broad & ~waist, (0.40, 0.30, 0.205), 0.40 * T.sstep(0.70, 0.74, T.fbm(p, 85.0, 824, 2, stretch=(1.0, 1.0, 0.22))))                     # scratches
        self.rough[skin] = np.clip(0.74 - 0.16 * wide + 0.20 * (self.n(24, 814, 4) - 0.5), 0.45, 0.92)[skin]
        self.rough[waist] = np.clip(self.rough[waist] + 0.16, 0.72, 0.95)             # old dry leather
        self.lay(skin, (0.125, 0.09, 0.065), 0.26 * T.sstep(0.42, 0.75, self.n(9, 815, 4)))
        self.tone(cloth, 0.88 + 0.18 * (self.n(20, 817, 5) - 0.5))
        self.col[:] = T.mix(self.col, self.col * 1.5 + 0.02, np.where(cloth, 0.50 * near ** 2 * some, 0))
        self.stains(cloth, 819, 0.10)
        self.lay(cloth, (0.20, 0.17, 0.135), 0.58 * T.sstep(1.005, 0.945, z + 0.03 * (self.n(40, 818, 4) - 0.5)) * T.sstep(0.90, 0.92, z) * (0.4 + 0.7 * self.n(70, 820, 3)))
        ch = self.is_("M_rebel_charge")
        if ch.any():
            k = np.where(p[:, 0] < -0.032, 0, np.where(p[:, 0] > 0.032, 2, 1))
            self.tone(ch, np.array([0.92, 0.74, 0.84])[k])
            self.lay(ch, (0.16, 0.135, 0.11), 0.62 * T.sstep(0.50, 0.62, T.fbm(p + k[:, None] * 3.1, 24.0, 821, 5)))
            seam = np.abs(np.mod(z * 1.0 + k * 0.007, 0.034) - 0.017)
            self.tone(ch, 1 - 0.28 * T.gauss(seam, 0.0012))                       # layers of brown packing tape
        pack = self.is_("M_rebel_pack", "M_rebel_packtop", "M_rebel_packmark", "M_rebel_white")
        self.tone(pack, 0.88 + 0.30 * (self.n(60, 823, 4) - 0.5))
        self.lay(pack, (0.27, 0.215, 0.155), 0.62 * self.near(np.where(pack, self.edge, 0), 4) * T.sstep(0.36, 0.58, self.n(80, 825, 3)))
        crumple = T.sstep(0.018, 0.004, np.abs(self.n(45, 827, 2) - 0.5))
        self.tone(pack, 1 - 0.20 * crumple)
        guard = self.is_("M_glove_guard")
        self.col[guard] = T.lin((0.165, 0.115, 0.082)) * (0.75 + 0.5 * self.n(70, 829, 3))[guard][:, None]
        self.rough[guard] = 0.78

    def panel(self):
        """Texels of the leather panel for the two packs, and how far inside its outline they lie (m)."""
        import rebel_class as RC
        o, none = bpy.data.objects.get("hold_pack_back_low"), np.zeros(len(self.p), bool)
        if o is None:
            return none, np.zeros(len(self.p), np.float32)
        u, n = (np.array(v, np.float32) / np.linalg.norm(v) for v in RC.PACKS[1:])
        s = np.cross(u, n)
        q = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices], np.float32)
        c = (q.max(0) + q.min(0)) / 2
        lo, hi = ((q - c) @ np.stack([s, u, n], 1)).min(0), ((q - c) @ np.stack([s, u, n], 1)).max(0)
        x = (self.p - c) @ np.stack([s, u, n], 1)
        on = self.is_("M_rebel_leather") & np.all((x > lo - 0.002) & (x < hi + 0.004), axis=1)
        return on, np.minimum.reduce([x[:, 0] - lo[0], hi[0] - x[:, 0], x[:, 1] - lo[1], hi[1] - x[:, 1]])

    def under(self):
        m = self.is_("M_rebel_under")
        self.stains(m, 831, 1.0)
        cuff = np.abs(self.p[:, 0])
        self.lay(m, (0.235, 0.195, 0.155), 0.50 * self.T.sstep(0.36, 0.50, cuff) * self.T.sstep(0.3, 0.6, self.n(22, 833, 5)))


    def of(self, name, *mats, room=0.002):
        """Texels of one part: inside the box of its plain mesh and of one of the materials."""
        o = bpy.data.objects.get(f"{name}_low")
        if o is None:
            return np.zeros(len(self.p), bool)
        q = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices], np.float32)
        return self.is_(*mats) & np.all((self.p > q.min(0) - room) & (self.p < q.max(0) + room), axis=1)

    def on_part(self, name, *mats, reach=0.0025):
        """Texels that lie on one part itself, also where others pass through its box."""
        from mathutils.bvhtree import BVHTree
        on = self.of(name, *mats)
        if on.any():
            o = bpy.data.objects[f"{name}_low"]
            tree = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])
            at = np.flatnonzero(on)
            on[at] = [tree.find_nearest(q, reach)[0] is not None for q in self.p[at].tolist()]
        return on

    def from_rim(self, name, on):
        """How far texels lie from the cut edges of a piece of cloth (m), measured in space: the borders of its texture islands do not count."""
        import bmesh
        from mathutils.kdtree import KDTree
        far = np.full(len(self.p), 1.0, np.float32)
        if not on.any():
            return far
        o = bpy.data.objects[f"{name}_low"]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
        pts, link = [], list(range(len(bm.verts)))
        bm.verts.index_update()

        def root(i):
            while link[i] != i:
                link[i] = link[link[i]]
                i = link[i]
            return i
        rim, long_ = [e for e in bm.edges if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > math.radians(55)], {}
        for e in rim:
            link[root(e.verts[0].index)] = root(e.verts[1].index)
        for e in rim:
            k = root(e.verts[0].index)
            long_[k] = long_.get(k, 0.0) + e.calc_length()
        for e in rim:
            if long_[root(e.verts[0].index)] > 0.16:                              # a short sharp fold on its own is no edge
                a, b = (o.matrix_world @ v.co for v in e.verts)
                k = max(1, int((b - a).length / 0.003))
                pts += [a.lerp(b, i / k) for i in range(k + 1)]
        bm.free()
        if pts:
            tree = KDTree(len(pts))
            for i, q in enumerate(pts):
                tree.insert(q, i)
            tree.balance()
            at = np.flatnonzero(on)
            far[at] = [tree.find(q)[2] for q in self.p[at].tolist()]
        return far

    def padding(self):
        """The rebel Support: quilted rows round the thick collar, rolls over the nape that shade each other, a used ammunition box."""
        T, p, z = self.T, self.p, self.z
        on = self.on_part("rag_collar", "M_rebel_jacket")
        if not on.any():
            return
        a = np.arctan2(p[:, 0], -(p[:, 1] + 0.045))                                # 0 in front
        level = z + 0.046 * np.maximum(0, np.cos(a)) ** 3                          # the collar is lower in front
        level = level + 0.0060 * (self.n(9, 961, 3) - 0.5) * 2
        k = np.clip(np.rint((level - 1.516) / 0.036), 0, 3)
        d = level - (1.516 + 0.036 * k)
        worn = 0.35 + 0.65 * T.sstep(0.36, 0.62, self.n(11, 962, 4))                # not every row as deep, nor all along
        self.tone(on, 1 - worn * (0.42 * T.gauss(d, 0.0034) + 0.20 * T.gauss(d, 0.0110)))
        self.relief += np.where(on, -0.0011 * T.gauss(d, 0.0036), 0)
        self.thread(on, d - 0.0012, a * 0.18, 0.0012, 0.0095)
        self.lay(on, (0.19, 0.165, 0.135), 0.42 * worn * T.gauss(d, 0.0065) * T.sstep(0.34, 0.60, self.n(20, 963, 5)))
        pull = np.abs(self.n(9, 965, 2, (1.0, 1.0, 0.30)) - 0.5)                   # short creases that the rows pull across the padding
        crease = T.sstep(0.030, 0.004, pull) * T.sstep(0.020, 0.003, np.abs(d)) * T.sstep(0.38, 0.55, self.n(26, 967, 3))
        self.tone(on, 1 - 0.34 * crease)
        self.relief += np.where(on, -0.0006 * crease, 0)
        puff = T.sstep(0.007, 0.016, np.abs(d))                                     # the rolls themselves are rubbed and bleached
        self.col[:] = T.mix(self.col, self.col * 1.30 + 0.012, np.where(on, 0.55 * puff * T.sstep(0.42, 0.62, self.n(24, 969, 4)), 0))
        r = np.hypot(p[:, 0], p[:, 1] + 0.045)
        self.lay(on, (0.215, 0.175, 0.135), 0.66 * T.sstep(1.598, 1.628, z) * T.sstep(0.185, 0.150, r) * (0.35 + 0.75 * self.n(30, 971, 4)))      # where the neck and chin rub
        for j in range(3):
            on = self.on_part(f"helmet_guard_{j}", "M_rebel_jacket")
            h = z + 0.006 * (1 + np.cos(a))                                        # the rolls hang a little lower at the back
            top, foot = 1.764 - 0.031 * j - 0.013, 1.764 - 0.031 * j - 0.044
            if j:
                self.tone(on, 1 - 0.58 * T.sstep(top - 0.013, top - 0.001, h))      # under the roll above
                self.lay(on, (0.17, 0.15, 0.125), 0.55 * T.sstep(top - 0.018, top - 0.004, h) * T.sstep(0.30, 0.58, self.n(26, 975, 4)))
            self.thread(on, h - foot - 0.0095, a * 0.12, 0.0013, 0.0090)
            self.col[:] = T.mix(self.col, self.col * 1.35 + 0.015, np.where(on, 0.55 * T.sstep(foot + 0.008, foot + 0.001, h) * T.sstep(0.36, 0.58, self.n(50, 977, 3)), 0))
            self.lay(on, (0.215, 0.180, 0.140), 0.40 * T.sstep(0.50, 0.66, self.n(18, 979 + j, 5)))
        sewn = self.is_("M_rebel_green", "M_rebel_canvas")
        self.tone(sewn, 1 - 0.50 * T.sstep(0.92, 0.48, self.ao))
        box = self.is_("M_rebel_green") & (p[:, 0] > 0.19) & (z < 1.10)
        if box.any():
            low = float(np.percentile(z[box], 1))
            rub = self.near(np.where(box, self.edge, 0), 5) * T.sstep(0.36, 0.58, self.n(52, 981, 4))
            self.lay(box, (0.38, 0.355, 0.255), 0.55 * rub)
            self.lay(box, (0.215, 0.180, 0.130), 0.66 * T.sstep(low + 0.085, low + 0.004, z) * T.sstep(0.26, 0.56, self.n(22, 983, 5)))
            self.lay(box, (0.150, 0.140, 0.095), 0.20 * T.sstep(0.50, 0.74, self.n(14, 985, 5)))
            self.lay(box, (0.36, 0.34, 0.25), 0.34 * T.sstep(0.76, 0.80, T.fbm(p, 120.0, 987, 2, stretch=(1.0, 0.14, 1.0))))
        for k in range(3):                                                       # pouches rubbed at the corners
            q = self.of(f"kit_pouch_{k}", "M_rebel_green", "M_rebel_canvas")
            self.lay(q, (0.42, 0.385, 0.285), 0.50 * self.near(np.where(q, self.edge, 0), 6) * T.sstep(0.36, 0.58, self.n(60, 989, 3)))

    def tools(self):
        """The tool bag of both Engineers, sewn from panels, its tools worn bright; the tablet shows a map."""
        T, p, z = self.T, self.p, self.z
        o = bpy.data.objects.get("bag_hammer_low")
        if o is not None:
            import rebel_class as RC
            a = math.radians(RC.TOOL_ANGLE)
            n = np.array((math.sin(a), -math.cos(a), 0), np.float32)
            s = np.cross(np.array((0, 0, 1), np.float32), n)
            on = self.of("bag_body", "M_iron_toolhide", "M_rebel_hide")
            q = np.array([tuple(bpy.data.objects["bag_body_low"].matrix_world @ v.co) for v in bpy.data.objects["bag_body_low"].data.vertices], np.float32)
            c = (q.max(0) + q.min(0)) / 2
            half, h, d = np.abs((q - c) @ s).max(), np.abs(q[:, 2] - c[2]).max(), np.abs((q - c) @ n).max()
            x, y, w = (p - c) @ s, p[:, 2] - c[2], (p - c) @ n
            end = half - np.abs(x)
            self.tone(on, 0.90 + 0.26 * (self.n(9, 931, 5) - 0.5))
            for dist, along in ((end - 0.040, y + w), (h - 0.016 - y, x), (y + h - 0.030, x)):      # end panels, the hem of the mouth, the seam of the bottom
                self.tone(on, 1 - 0.55 * T.gauss(dist, 0.0018) - 0.22 * T.gauss(dist, 0.008))
                self.relief += np.where(on, -0.0005 * T.gauss(dist, 0.0018), 0)
                for off in (-0.0065, 0.0065):
                    row, dash = np.where(on, T.gauss(dist - off, 0.0013), 0), (np.mod(along, 0.0088) < 0.0056).astype(np.float32)
                    self.lay(on, (0.52, 0.43, 0.31), 0.52 * row * dash)
                    self.relief += 0.0003 * row * (dash - 0.6)
            patch = np.maximum(np.abs(np.abs(x) - 0.086) / 0.026, np.abs(y - h + 0.030) / 0.034)      # a doubled piece where the handles pull
            sew = on & (np.abs(w) > d * 0.55)
            self.tone(sew & (patch < 1), 0.72)
            self.lay(sew, (0.60, 0.51, 0.37), 0.75 * T.gauss((patch - 0.86) * 0.026, 0.0013) * (np.mod(x + y, 0.0088) < 0.0056))
            rub = np.maximum(T.sstep(0.020, 0.004, end), self.near(np.where(on, self.edge, 0), 4)) * T.sstep(0.40, 0.66, self.n(48, 933, 4))
            self.lay(on, (0.44, 0.33, 0.225), 0.44 * rub)
            self.lay(on, (0.155, 0.115, 0.080), 0.60 * T.sstep(-h + 0.045, -h + 0.004, y + 0.03 * (self.n(22, 935, 4) - 0.5)))
            self.lay(on, (0.150, 0.108, 0.076), 0.26 * T.sstep(0.52, 0.76, self.n(12, 937, 4)))
            head = self.of("bag_hammer_head", "M_iron_black", "M_rebel_metal")
            self.col[head] = (T.lin((0.33, 0.32, 0.30)) * (0.62 + 0.70 * self.n(60, 941, 4))[:, None])[head]
            self.lay(head, (0.66, 0.65, 0.62), 0.80 * self.near(np.where(head, self.edge, 0), 3) * T.sstep(0.34, 0.55, self.n(75, 943, 3)))
            self.rough[head] = 0.42
            for k in (0, 1):
                grip = self.of(f"bag_pliers_{k}", "M_iron_marker", "M_rebel_accent")
                self.tone(grip, 0.60 + 0.35 * self.n(45, 945, 4))
                self.lay(grip, (0.200, 0.180, 0.155), 0.55 * T.sstep(0.44, 0.62, self.n(52, 947, 4)))
        lens = self.is_("M_rebel_lens")
        if lens.any():                                                           # dusty glass with a paler sky side
            top = np.percentile(z[lens], (2, 98))
            t = np.clip((z - top[0]) / max(top[1] - top[0], 1e-3), 0, 1)
            self.tone(lens, 0.46 + 0.62 * t ** 1.5)
            self.lay(lens, (0.40, 0.36, 0.29), 0.36 * T.sstep(0.45, 0.65, self.n(60, 949, 4)))
        screen = self.is_("M_iron_screen")
        if screen.any():
            q = p[screen] - p[screen].mean(0)
            ax = np.linalg.eigh(np.cov(q.T))[1]
            u, v = (p - p[screen].mean(0)) @ ax[:, 2], (p - p[screen].mean(0)) @ ax[:, 1]
            grid = np.maximum(T.gauss(np.mod(u, 0.014) - 0.007, 0.0006), T.gauss(np.mod(v, 0.014) - 0.007, 0.0006))
            f = self.n(22, 951, 3)
            line = np.maximum.reduce([T.gauss(f - k, 0.007) for k in (0.36, 0.44, 0.52, 0.60)])
            c_ = T.mix(np.broadcast_to(T.lin((0.105, 0.155, 0.185)), p.shape), np.broadcast_to(T.lin((0.30, 0.44, 0.48)), p.shape), np.clip(0.55 * line + 0.28 * grid, 0, 1))
            c_ = T.mix(c_, np.broadcast_to(T.lin((0.72, 0.86, 0.90)), p.shape), T.sstep(0.0042, 0.0032, np.hypot(u - 0.012, v + 0.006)))      # where he is
            self.col[screen] = c_[screen]

    def iron(self):
        """Issued gear in one colour: seams and rubbed edges draw its parts apart, dirt gathers under and between them."""
        T, p, z, ao = self.T, self.p, self.z, self.ao
        cloth, strap, leather = self.is_("M_iron_carrier", "M_iron_bag"), self.is_("M_iron_strap"), self.is_("M_iron_toolhide")
        sewn = cloth | leather
        self.tone(cloth, 0.93 + 0.30 * (self.n(5.0, 901, 4) - 0.5) + 0.20 * (self.n(34, 903, 4) - 0.5))
        self.tone(sewn, 1 - 0.52 * T.sstep(0.90, 0.45, ao))                        # where one part lies against another
        self.lay(sewn, (0.205, 0.170, 0.125), 0.50 * T.sstep(0.90, 0.45, ao) * T.sstep(0.30, 0.62, self.n(26, 905, 4)))
        wide = self.near(np.where(sewn, self.edge, 0), 9)
        row = T.gauss(wide - 0.40, 0.075) * np.where(sewn, 1, 0)                    # a sewn line just inside the edges
        dash = (np.mod(p @ np.array([1.0, 1.0, 1.0], np.float32), 0.0090) < 0.0058).astype(np.float32)
        self.tone(sewn, 1 - 0.30 * row)
        self.lay(sewn, (0.60, 0.525, 0.385), 0.55 * row * dash)
        self.relief += 0.00030 * row * (dash - 0.6)
        rub = T.sstep(0.60, 0.95, wide) * T.sstep(0.36, 0.60, self.n(58, 907, 4))
        self.col[:] = T.mix(self.col, self.col * 1.30 + 0.018, np.where(sewn, 0.60 * rub, 0))
        self.lay(sewn, (0.225, 0.185, 0.135), 0.46 * T.sstep(0.53, 0.66, self.n(11, 909, 5)) * (0.5 + 0.5 * self.n(60, 911, 3)))          # handled and leaned on
        low = np.where(np.abs(p[:, 0]) < 0.14, T.sstep(1.06, 0.93, z), 0)          # the flap in front meets the ground when he kneels
        far = self.is_("M_iron_bag") & (p[:, 0] > 0.19) & (z < 1.08)
        if far.any():
            b0 = float(np.percentile(z[far], 1))
            low = np.where(far, T.sstep(b0 + 0.085, b0 + 0.005, z), low)
        self.lay(sewn, (0.255, 0.210, 0.155), 0.62 * low * T.sstep(0.28, 0.58, self.n(24, 913, 5)))
        weave = T.gauss(np.mod((p[:, 0] + z) * 330, 1.0) - 0.5, 0.22) + T.gauss(np.mod((p[:, 0] - z) * 330, 1.0) - 0.5, 0.22)
        self.tone(strap, 0.88 + 0.12 * weave + 0.22 * (self.n(30, 915, 4) - 0.5))
        self.relief += np.where(strap, 0.00016 * weave, 0)
        self.col[:] = T.mix(self.col, self.col * 1.45 + 0.015, np.where(strap, 0.50 * self.near(np.where(strap, self.edge, 0), 3) * T.sstep(0.35, 0.60, self.n(70, 917, 3)), 0))
        glass = self.is_("M_iron_glass")
        if glass.any():                                                          # sky above, a slanting reflection
            z0, z1 = np.percentile(z[glass], (2, 98))
            t = np.clip((z - z0) / max(z1 - z0, 1e-3), 0, 1)
            slant = np.mod((p[:, 0] + 0.6 * (z - z0)) / 0.085, 1.0)
            self.tone(glass, 0.75 + 1.10 * t ** 2 + 0.70 * T.sstep(0.10, 0.16, slant) * T.sstep(0.42, 0.36, slant))
            self.lay(glass, (0.30, 0.27, 0.22), 0.05 * T.sstep(0.56, 0.72, self.n(40, 919, 4)))
            self.rough[glass] = 0.09


def paint_iron(T, *args):
    w = Wear(T, *args)
    w.iron()
    w.tools()
    np.clip(w.col, 0.004, 1, out=w.col)


def paint(T, *args):
    w = Wear(T, *args)
    for step in (w.coat, w.metal, w.red, w.trousers, w.feet, w.bags, w.under, w.sewn_on, w.signs, w.tools, w.padding):
        step()
    np.clip(w.col, 0.004, 1, out=w.col)
