"""Thick black smoke from a burning wreck: a rolling column with a glow at its foot. Loops."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from fx import *

turbulence(.2, 1.2, .4)
for x, y, r, fuel, k in ((-.05, 0, .36, .9, 0), (.40, .1, .20, .7, 1), (-.42, -.1, .24, .8, 2), (.12, -.36, .18, 1.3, 3), (-.22, -.40, .13, 1.0, 4)):
    o = blob(x, y, .2, r, (0, 0, 3.4), .2, TOTAL + 1, fuel, density=1.6)
    f = o.modifiers["f"].flow_settings
    for t in range(1, TOTAL + 4, 3):                          # strong puffs, three per loop, so billows form at the foot and climb
        n = int(t / 21.33) % 3; big, shift = (.65, 1.3, .95)[n], (.16, -.14, .02)[n]      # three unlike puffs, so lumps climb through the column
        p = math.sin(t * 2 * math.pi / 21.33 + k * .4); f.density = max(.10, (1.1 + 1.1 * p) * big + random.uniform(-.3, .3)); f.keyframe_insert("density", frame=t)
        f.fuel_amount = max(.05, fuel * (.8 + .5 * math.sin(t * .55 + k * 2.3) + random.uniform(-.3, .3))); f.keyframe_insert("fuel_amount", frame=t)
        f.velocity_coord = (.5 * math.sin(t * .19 + k), .4 * math.cos(t * .23 + k), 4.6 + 1.6 * p); f.keyframe_insert("velocity_coord", frame=t)
        o.location = (x + shift + .22 * math.sin(t * .15 + k), y + .18 * math.cos(t * .12 + k * 2), .2); o.keyframe_insert("location", frame=t)

finish()
