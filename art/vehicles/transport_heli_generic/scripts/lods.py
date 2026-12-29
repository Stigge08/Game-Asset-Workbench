"""Which parts of the transport helicopter each detail level keeps. n: part name, zone: ext or int, size: diagonal in metres."""
SMALL = ("_louvre", "flare_cell", "wiper", "_latch", "_belt", "cable_", "_ring_", "_rim_", "switch", "_press_", "_pin_", "_gas_", "rope_eye", "aid_cross", "gun_sight", "gun_post_front", "tread", "aerial", "nose_eye", "step_arm", "step_brace", "pilot_door", "pedal", "throttle", "console_panel", "_stop_", "seat_pan_bar", "mirror_arm", "foot_", "lane")
# from far off: the hull, what turns, and enough of the hold that one does not look through the open doors into nothing
FAR = ("hull_shell", "front_pylon", "rear_pylon", "engine_l", "engine_r", "engine_exhaust", "engine_fan", "engine_fairing", "sponson", "ramp_plate", "ramp_skin", "door_panel", "door_inside", "rope_beam", "rope_arm", "gun_receiver", "gun_jacket", "gun_barrel", "gun_box_l", "gun_box_r", "gun_post_l", "gun_post_r",
       "floor", "ceiling", "bulkhead", "lining", "duct", "seat_back", "seat_pan_l", "seat_pan_r", "cab_back", "cab_floor", "cab_seat_shell", "dash", "gear_arm", "nose_leg", "nose_fork", "wheel_", "rotor_")
OUTLINE = ("hull_shell", "front_pylon", "rear_pylon", "engine_l", "engine_r", "engine_exhaust", "sponson", "ramp_skin", "door_panel", "wheel_l_tyre", "wheel_r_tyre", "wheel_nose_tyre")      # the hold is dark behind small openings: nothing of it shows this far off
TURNS = ("_blade_", "_cuff_", "_hub", "_mast", "_fairing", "_disc", "_blur")


WRECK_THIN = ("wire_", "seat_frame", "tail_engine_pipe", "gun_", "console", "cab_step", "shaft_block", "ramp_motor", "rope_arm", "flare_mount")
WRECK_FAR = ("hull_", "front_pylon", "front_gearbox", "rear_pylon", "tail_gearbox", "tail_engine_core", "tail_frame", "engine_l", "engine_r", "engine_exhaust", "engine_fairing", "sponson", "ramp_plate", "ramp_skin", "door_panel", "door_rail", "rope_beam", "floor", "rib_", "frame_", "drive_shaft", "cab_floor", "cab_seat_shell", "dash", "wheel_l_barrel", "wheel_r_barrel", "gear_arm", "flap_", "rotor_")


def keep(n, zone, size, lod, wreck):
    if wreck and lod:
        return n.startswith(WRECK_FAR) if lod == 2 else size > 0.18 and not n.startswith(WRECK_THIN)
    if lod == 0:
        return True
    glazing = n.startswith(("windscreen_", "window_side", "window_foot", "window_hold", "door_glass_l", "door_glass_r"))
    if lod == 1:
        return size > (0.16 if zone == "int" else 0.10) and not any(k in n for k in SMALL)
    if lod == 2:
        return glazing or n.startswith(FAR) and not any(k in n for k in (*SMALL, "_link_", "_horn_", "_swash"))
    return glazing or n.startswith(OUTLINE) and not any(k in n for k in ("_lip", "_louvre", "_press_")) or n.startswith("rotor_") and any(k in n for k in TURNS)
