"""Explosion of a shell or grenade on the ground: fireball, thrown jets, dust ring and rolling dark smoke."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from fx import *

U = random.uniform
blob(0, 0, .35, .62, (0, 0, 9), 9, 5, 1.6)
for k in range(11):                                          # uneven bulges round a dome
    a = k * 2.4 + U(-.4, .4); e = U(.15, 1.35); r = U(.35, .6); v = U(9, 17); c, s = math.cos(e), math.sin(e)
    blob(math.cos(a) * c * r, math.sin(a) * c * r, .25 + s * r, U(.18, .34), (math.cos(a) * c * v, math.sin(a) * c * v, s * v * 1.05),
         U(3, 7), random.choice((4, 5, 6)), U(.9, 1.8))
for k in range(6):                                           # jets that throw smoke trails
    a = k * 1.047 + .5; e = U(.45, 1.2); c, s = math.cos(e), math.sin(e); far = U(1.5, 2.1)
    o = blob(0, 0, .4, .09, (0, 0, 0), 1, 20, .5)
    for frame_, t in ((1, 0), (5, .55), (11, .85), (20, 1)):
        o.location = (math.cos(a) * c * far * t, math.sin(a) * c * far * t, .4 + s * far * t); o.keyframe_insert("location", frame=frame_)
for k in range(10):                                          # dust ring that runs along the ground
    a = k * .628 + U(-.2, .2); v = U(7, 12)
    blob(math.cos(a) * .75, math.sin(a) * .75, .10, .13, (math.cos(a) * v, math.sin(a) * v, .6), 1, 9, 0, density=.7)

spray(300, (3, 11.5), (.6, 5.5), (.05, .12), .16, (.5, 1.1), density=.5, brightness=.30, strands=15, drag=.9, start=5)       # spikes of dirt
drops(1100, (4, 15), (.35, 1.45), (.008, .036), (.7, 1.4), brightness=.22, jets=36, drag=.7, start=3)                        # clods and splinters that fall back

finish()
