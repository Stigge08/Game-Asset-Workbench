"""Open fire on burning wreckage or fuel: tall licking flames with thin smoke. Loops."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from fx import *

turbulence(.5, .35, .3)
for x, y, r, fuel, k in ((-.34, .05, .15, .85, 0), (-.10, -.12, .20, 1.25, 1), (.16, .10, .17, 1.05, 2), (.40, -.04, .12, .7, 3), (.05, .25, .13, .8, 4), (-.22, -.22, .10, .6, 5)):
    o = blob(x, y, .05, r, (0, 0, 1.6), .3, TOTAL + 1, 1.0, density=.5)
    f = o.modifiers["f"].flow_settings
    for t in range(1, TOTAL + 5, 3):                          # puffs about 1.5 times a second, each tongue in its own time
        f.fuel_amount = max(.05, fuel * (1.15 + 1.05 * math.sin(t * 2 * math.pi / 16 + k * 2.1) + random.uniform(-.3, .3))); f.keyframe_insert("fuel_amount", frame=t)
        o.location = (x + .07 * math.sin(t * .21 + k * 1.7), y + .07 * math.cos(t * .17 + k), .05); o.keyframe_insert("location", frame=t)

finish()
