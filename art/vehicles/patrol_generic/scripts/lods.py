"""Which parts of the patrol truck (and its wreck) each LOD keeps. n: part name, zone: ext, int or engine, size: diagonal in metres."""
# Far away: what fills the cab behind the open windows and the clear panes
CAB = ("cab_floor", "seat_back_", "seat_cushion_", "dash", "bulkhead", "roof_lining", "rear_trim", "tunnel")
many = ("bolts", "nuts", "ring_bolts", "_ticks", "_needle", "board_rib", "mat_rib", "tell_", "switch_label")
# the roof gun's small things, gone at LOD1; and what is left of the gun and its mount at LOD2, each a plain box (`lods.boxes` in vehicle.json)
MG_SMALL = ("mg_rivets", "mg_cover_hinge", "mg_receiver_plate", "mg_can_rib", "mg_can_hinge", "mg_bolt_slot", "mg_chute_mouth", "mg_feed_lip", "mg_tray_", "mg_trigger", "mg_sight_base", "mg_buffer", "mount_collar", "mg_grip_yoke", "mg_grip_stay")
MG_FAR = ("mg_trunnion_block", "mg_fork_base", "mg_receiver", "mg_barrel", "mg_can_out", "mg_can_front", "mg_can_back", "mg_can_in", "mg_can_floor", "mg_round_")
UNDER = ("drum_", "lower_", "upper_", "damper", "coil", "boot", "tie", "stub", "knuckle", "steer_arm", "caliper", "cross_", "sub_", "tank_strap", "muffler_band", "ujoint", "rack", "diff_cover", "gearbox", "transfer_out", "well_top")
FAR_DROP = ("windscreen_seal", "hood_vent", "hood_latch", "cowl", "wiper", "grille_post", "can_x", "can_handle", "can_cap", "lamp_guard", "lamp_bezel", "lamp_bowl", "spot_rim", "roof_rail_post", "roof_rail_foot", "roof_rail_end",
            "winch", "lug", "bumper_stud", "bull_bar_foot", "cargo_strap", "cargo_bag_zip", "cargo_bag_grip", "cargo_box_catch", "shield_", "mount", "snorkel_slot", "snorkel_clamp", "jamb", "hood_gutter", "skid", "antenna_mount", "antenna_plate",
            "turret_ring_fixed", "bed_rail_foot", "bed_rail_mid", "board_arm", "hood_bulge", "mirror_arm", "mirror_mount", "shackle", "can_strap", "can_buckle", "can_tray", "cargo_box_rib", "cargo_box_lid", "spot_foot", "indicator_base", "marker",
            "exhaust", "propshaft", "fuel", "muffler", "brake_disc", "shaft", "spare_back", "spare_bracket", "well_f", "lamp_box", "door_fl_frame", "windscreen_frame", "grille_frame", "bed_plate", "spot", "shield_sill", "roof_rail", "bed_rail", "board_rib", "rail_", "diff", "transfer", "cargo_pad_")


def keep(n, zone, size, lod, wreck):
    if lod == 0:
        return True
    if wreck:                                                                              # thin leftovers go first; far away only what makes the outline
        thin = ("cord_", "seat_wire", "radiator_fin", "coil_", "engine_rib", "_arm", "_post", "_hub", "_hinge", "_handle", "roof_rail_", "bed_rail_foot", "steering_spoke", "manifold", "gearbox", "rack_", "seat_joint")
        far = ("body_shell", "bed_shell", "hood_lid", "bumper_f", "bumper_r", "flare_", "well_", "cab_floor", "pillar_b", "dash", "seat_pan", "engine_block", "engine_head", "grille_frame", "grille_back", "bull_bar", "rail_", "turret_ring",
               "jerrycan", "can_r", "cargo_box_m", "brake_disc", "spare_rim", "spare_dish", "board_l", "board_r", "bulkhead", "arm_ball", "lower_fr", "flap_", "bed_rail_l", "bed_rail_r", "mg_barrel", "mg_trunnion_block", "mg_receiver", "mg_can_out", "mg_fork_base")
        if lod == 1:
            return size > 0.13 and not any(k in n for k in thin)
        return n.startswith(far) or n.endswith(("_rim", "_dish")) or (n.startswith("shield_") and size > 0.40) or (n.startswith("door_") and n[7:] in ("", "_plate"))
    if any(k in n for k in many) or size < (0.055 if lod == 1 else 0.16):
        return False
    if n.startswith(MG_SMALL):
        return False
    if lod == 1:
        small = {"engine": 0.60, "int": 0.13}.get(zone, 0)
        return size > small and not any(k in n for k in ("seam", "vent_fin", "lamp_bowl", "bezel", "winch_drum", "board_arm", "roof_rail_foot", "bed_rail_foot", "_valve", "radio_guard", "handset_cord", "seat_rail", "belt_over", "can_handle", "can_x"))
    if n.startswith("mg_"):
        return n.startswith(MG_FAR)
    if zone == "int":
        return n.startswith(CAB) and "seam" not in n and "bead" not in n and "grab" not in n
    if n.startswith("door_") and n.endswith("_plate"):                                     # the skin under it is dark
        return True
    if zone != "ext" or n.startswith(UNDER) or any(k in n for k in ("_seal", "_rags", "_hinge", "_handle_post", "_handle_cup", "_valve", "_lugs", "_hub", "_cap", "_plate", "_dish_out", "_rim", "_frame")):
        return False
    return not (n.startswith(FAR_DROP) and not (n.startswith("shield_") and size > 0.40))
