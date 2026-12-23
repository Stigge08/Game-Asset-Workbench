"""Dust that a blast drives out along the ground: a low ring that rolls up at its front and thins out."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from fx import *

U = random.uniform
turbulence(1.2, .5)
for k in range(22):                                          # the front that runs outward
    a = k * .2856 + U(-.12, .12); v = U(17, 30); r = U(.35, .6)
    blob(math.cos(a) * r, math.sin(a) * r, .12, U(.12, .22), (math.cos(a) * v, math.sin(a) * v, U(.3, 3.4)), 1.5, random.choice((5, 6, 8)), 0, density=U(.7, 1.3))
for k in range(16):                                          # slower dust behind it, so the ring has no hole seen from the side
    a = k * 2.4; r = .22 * k ** .5; v = U(3, 11)
    blob(math.cos(a) * r, math.sin(a) * r, .12, U(.14, .24), (math.cos(a) * v, math.sin(a) * v, U(1.5, 5.5)), 1.2, random.choice((5, 7, 9)), 0, density=U(.6, 1.1))
drops(900, (3, 13), (.12, 1.2), (.008, .04), (.5, 1.3), brightness=.35, drag=1.2)

finish()
