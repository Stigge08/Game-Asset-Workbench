# Launcher clips, pass 2

## Clips

Verdict: PASS WITH FIXES (the shoulder clip is gone; one moment in the prone rocket reload needs a contact check).

| # | Severity | View | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | medium, please verify | lk_reload_prone_heavy_18_0 and _18_1 | As the launcher goes down, it runs diagonally through the chest area. The nozzle shows in front of the vest on one side and the tube comes out on the other, with no visible gap under the chest. The stills cannot settle the depth, but it reads as passing through the vest. Also check the matching return to the shoulder (around frame 84). | Run the contact measure over every frame of the two transitions, not only the held poses. If it penetrates, swing the launcher down outside the right shoulder before bringing it across, or raise the chest. |
| 2 | low | fire_prone_pump | The kick is still barely visible, although standing fire and the prone rocket now read. | Add a little more muzzle rise and shoulder push. |
| 3 | low | lk_aim_prone_heavy_0_0 and _0_1 | The hands are closed, but the thumb pad reads as a flat grey oval with a ragged edge against each grip. Visible up close only. | Curl the thumb slightly, or check its shading. |

- **C1 solved:** the tube rests over the right shoulder in aim and idle, and the elbows look clear of the ground.
- **C2 agreed, no fault:** the front hand is wrapped around the fore grip.
- **C3 solved:** the right arm no longer rotates over the back, and the rocket is fetched low by the hip.
- **C4 agreed, no fault:** in lk_reload_prone_shell_start_22 the hand is at the pouch beside the vest, with no visible penetration.
- **C5 solved** for fire_heavy, fire_prone_heavy and standing fire_pump (finding 2 is what remains).
- **C6 solved:** the gun and body now react to the pump.
- **C7:** dismissal accepted. **C8 solved.**
- **Standing and crouched rocket reload:** the launcher is level across the chest and clear of both thighs.
