"""Which parts of the attack helicopter (and its wreck) each LOD keeps. n: part name, zone: ext or int, size: diagonal in metres."""
SMALL = ("bolts", "_latch", "_foot", "_lug_", "_clip", "gun_coil", "tow_ring", "nav_cover", "_key", "knob", "_pad_", "frame_bolts", "_louvre", "slat", "vane", "tie_", "link_end", "damper_lug", "probe_base", "cap_", "warner", "filler", "wiper", "wick", "brake_",
         "gun_chute", "gun_side", "tube_rim", "tube_back", "flare_cell", "canopy_hinge", "_rail", "strut_collar", "grip_bolt", "pod_brace", "beacon", "aerial", "hinge", "stab_bolts", "sensor_bolts", "gear_pin", "_hose", "boom_band", "seat_strap_tip", "seat_lap", "pedal_", "switch", "console_plate")
FAR = ("body_tub", "body_spine", "tail_body", "tail_lip", "engine_l", "engine_r", "engine_mount", "exhaust_l", "exhaust_r", "pod_body", "pod_nose", "pylon_l", "pylon_r", "wing_l", "wing_r", "wing_root", "wing_tip", "wheel_", "gear_arm", "strut_m", "piston_m", "tail_leg", "tail_fork", "tail_arm", "tail_hub",
       "stabiliser", "stab_end", "sensor_ball", "sensor_mount", "gun_ring", "gun_fork", "gun_receiver", "gun_barrel_m", "gun_brake", "blade_", "tail_blade", "rotor_hub", "hub_arm", "mast", "swashplate", "shaft_cover", "front_", "roof_", "side_", "canopy_bulkhead", "pilot_bulkhead", "rotor_blur", "tail_blur", "glow_nose", "glow_boom")
OUTLINE = ("body_tub", "body_spine", "tail_body", "engine_l", "engine_r", "exhaust_l", "exhaust_r", "pod_body", "wing_l", "wing_r", "stabiliser", "wheel_l_tyre", "wheel_r_tyre", "wheel_l_rim", "wheel_r_rim", "wheel_tail_tyre", "blade_cuff", "hub_arm", "tail_hub", "gear_arm", "tail_leg", "blade_m", "blade_edge", "rotor_hub", "mast_fairing", "rotor_blur", "gun_barrel_m", "gun_receiver")


def keep(n, zone, size, lod, wreck):
    if lod == 0 or (lod < 3 and n.startswith("strut_foot")):
        return True
    if lod == 1:                                                                            # seats, panels and screens stay: they show through the glass
        return size > (0.24 if zone == "int" else 0.10) and not any(k in n for k in SMALL)
    glazing = n.startswith(("front_", "roof_", "side_")) and n.endswith("_glass")
    if lod == 2:
        return n.startswith(FAR) and not any(k in n for k in ("bolts", "_cap", "mast_bolts", "roof_beam", "_walk", "wing_panel"))
    return glazing or (n.startswith(OUTLINE) and "bolts" not in n)
