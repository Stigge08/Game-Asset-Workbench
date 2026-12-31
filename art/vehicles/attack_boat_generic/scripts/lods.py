"""Which parts of the attack boat (and its wreck) each LOD keeps. n: part name, zone: ext or int, size: diagonal in metres."""
# too small to see from the first distance on
TINY = ("bolts", "_hinge", "_latch", "_catch", "_grip", "_dog_", "_tip_", "_pin_", "_eye_", "_vane_", "_slot_", "brake_slot", "gauge_", "switch_", "throttle_", "wiper_hub", "rail_foot", "tie_post", "buoy_hook", "raft_release",
        "shield_foot", "shield_gusset", "scoop_slat", "anchor_chock", "radar_rib", "radar_cable", "sight_lens_b", "case_port", "step_rib", "yoke_trigger", "house_rail_post", "stay_foot", "sleeve_band", "lift_eye", "raft_band", "bottle_band", "mg_links", "mg_round", "mast_clamp", "door_handle_in", "gunner_stand_leg", "cab_step_leg", "screen_post", "radio_screen", "locker_catch")
MG_SMALL = ("mg_rivets", "mg_cover_hinge", "mg_receiver_plate", "mg_can_rib", "mg_can_hinge", "mg_bolt_slot", "mg_chute_mouth", "mg_feed_lip", "mg_tray_", "mg_trigger", "mg_sight_base", "mg_buffer", "mount_collar", "mg_grip_yoke", "mg_grip_stay")
# what is left far away: the outline, the guns, and what fills the cabin behind the clear panes
FAR = ("exhaust_l", "exhaust_r", "smoke_l_base", "smoke_r_base", "search_l_lens", "search_r_lens", "fore_hatch", "slot_visor", "ammo_door_", "fire_bottle", "deck_hatch", "hull_shell", "house_shell", "house_skirt", "gunhouse", "plinth", "front_plate", "cheek_", "wall_front_", "wall_plate_", "gun_barrel_", "gun_brake_", "gun_collar_", "gun_spring_", "cradle", "slot_back", "sight_head", "sight_neck", "engine_cover", "engine_dark", "side_plate_", "platform", "strake_l", "strake_r", "scoop_l", "scoop_r",
       "cab_floor", "crew_floor", "dash", "seat_back_", "seat_cushion_", "door_panel", "door_core", "rear_box_", "roof_hatch_box", "sat_dome", "raft_l", "raft_r", "buoy", "smoke_l_tube", "smoke_r_tube", "tail_box", "mast_leg_", "radar_bar", "radar_face", "radar_drive", "radar_post", "search_l_shell", "search_r_shell",
       "aerial_", "shield_", "rail_top_", "rail_post_", "rail_mid_", "stem_fender", "deck_grip", "exhaust_dark", "intake_dark", "turret_ring")
FAR_NOT = ("_ring_fixed", "_band", "_foot", "_web", "_arm_", "_frame", "_sill", "_base", "_spring_1", "_spring_2", "platform_grip", "dash_panel", "_rib", "aerial_arm")
MG_FAR = ("mg_fork_", "mg_hider", "mg_trunnion_block", "mg_fork_base", "mg_receiver", "mg_barrel", "mg_can_out", "mg_can_front", "mg_can_back", "mg_can_in", "mg_can_floor")

# the burnt boat: thin bits go first; far away the shell with its holes, the guns, the bent rails and mast
WRECK_THIN = ("wire", "_pipe_", "engine_stub", "_hinge", "_latch", "_catch", "cleat", "_foot", "inner_case", "_grip", "_slot", "_collar_", "_clamp", "_pin", "_vane", "_gusset", "_arm_", "vent_", "rail_mid_foot", "smoke_l_base", "smoke_r_base")
WRECK_FAR = ("hull_shell", "house_shell", "house_skirt", "gunhouse", "plinth", "front_plate", "cheek_", "wall_", "gun_barrel_", "gun_brake_", "cradle", "slot_back", "sight_head", "engine_cover", "engine_block", "side_plate_", "platform", "cab_floor", "crew_floor", "dash", "door_panel", "mast_leg_", "mast_top", "radar_bar", "radar_drive", "radar_post", "radar_foot", "radar_neck",
             "shield_", "rail_top_", "rail_post_", "turret_ring", "flap_", "jet_l_nozzle", "jet_r_nozzle", "jet_l_housing", "jet_r_housing", "jet_l_bucket", "jet_r_bucket", "scoop_l", "scoop_r", "inner_wall_ring", "tail_box", "exhaust_l", "exhaust_r", "roof_hatch_box") + MG_FAR


def keep(n, zone, size, lod, wreck):
    if lod == 0:
        return True
    if wreck:
        if lod == 1:
            return size > 0.15 and (n.startswith("mg_barrel") or not any(k in n for k in WRECK_THIN))
        return n.startswith(WRECK_FAR) and size > 0.15 and not any(k in n for k in ("_rib", "_band", "_web", "rail_foot"))
    if n.startswith("nav_lamp"):                                                           # its colour shows from afar
        return lod == 1
    if any(k in n for k in TINY) and not n.startswith("deck_grip") or n.startswith(MG_SMALL) or "bolts" in n or size < (0.075 if lod == 1 else 0.15):
        return False
    if n.startswith(("glass_screen", "glass_side", "glass_corner", "door_glass", "shield_glass")):
        return lod == 1 or not n.endswith("_frame")
    if lod == 1:
        return size > (0.2 if zone == "int" else 0.1) and "_leg_" not in n.replace("mast_leg_", "")
    if n.startswith("mg_"):
        return n.startswith(MG_FAR)
    return n in ("radar_foot", "radar_neck", "door_rib", "door_step", "door_hood", "smoke_l_base", "smoke_r_base") or n.startswith(FAR) and not any(k in n for k in FAR_NOT)
