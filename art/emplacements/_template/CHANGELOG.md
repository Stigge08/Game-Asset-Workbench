# Fixed gun template

## 1.1.0

Optional setting `byPart` for a detail level in `emplacement.json`: the level is thinned part by part instead of the whole gun at once. Parts smaller than this share of the gun's length go; long thin parts such as barrels and legs keep their length. Used for the far level of the sentry gun and the anti-tank gun, whose barrels had collapsed. Guns without the setting are packed as before.

## 1.0.0

First version, taken from the anti-air gun and used for the anti-tank gun and the sentry gun: whole and destroyed states on the weapon template's stages, a motion check and the package script.
