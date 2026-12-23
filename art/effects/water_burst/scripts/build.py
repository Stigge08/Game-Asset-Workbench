"""A shell or grenade that goes off in water: a white column with jets, a low skirt of spray and falling drops."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from fx import *

U = random.uniform
for k in range(16):                                          # low skirt of mist along the surface
    a = k * .3927 + U(-.2, .2); v = U(5, 10)
    blob(math.cos(a) * .4, math.sin(a) * .4, .07, .10, (math.cos(a) * v, math.sin(a) * v, U(.5, 2)), .3, 6, 0, density=.8)
spray(2600, (.6, 10.2), (0, .75), (.03, .085), .03, (1.4, 2.2), density=.30, spread=.16, strands=19)          # the column: rises, stalls and falls back
spray(420, (.6, 6.4), (0, .35), (.09, .16), .06, (1.4, 2.1), density=.26, spread=.12)                    # mist in its core
spray(4200, (3, 10.6), (.3, 2.1), (.012, .038), .02, (.9, 1.9), density=.26, strands=26)                # spikes that lean out of it
spray(420, (1, 4.5), (1.2, 4.2), (.07, .15), .22, (.7, 1.5), density=.32, strands=30)                    # crown at the foot
spray(260, (.1, 1.2), (.3, 1.9), (.14, .30), .32, (1.4, 2.4), density=.28, start=22, spread=.5)           # mist where the water lands
drops(6500, (2.5, 10.6), (1.16, 1.56), (.003, .032), (.8, 1.7), jets=22, drag=.4); drops(1000, (1.5, 6), (.45, 1.05), (.003, .026), (.5, 1.2), jets=20, drag=.6)

finish()
