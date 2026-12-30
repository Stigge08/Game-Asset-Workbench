"""Which parts of the amphibious transport (and its wreck) each LOD keeps. n: part name, zone: ext or int, size: diagonal in metres."""
# too small to see from the first distance on
TINY = ("bolts", "nuts", "_valve", "_pin", "_latch", "_catch", "_grip_", "_cap", "rung_foot", "side_spacer", "_shackle", "hose", "seat_buckle", "gauge_", "switch", "lever_slot", "floor_drain", "carrier_shoe", "carrier_ear", "strut_clamp", "strut_rail_foot", "rail_foot", "bench_foot", "ramp_hinge", "ramp_eye", "wiper_hub",
        "nav_lamp", "_gland", "_eye", "shield_foot", "shield_gusset", "stow_latch", "well_rail_stub", "buoy_hook", "anchor_clamp", "jet_l_vane", "jet_r_vane", "smoke_l_base", "smoke_r_base", "jerrycan_strap", "_flange", "lamp_guard_leg", "driver_box_door", "radio_face", "belt_box_grip", "gunner_step_rib")
MG_SMALL = ("mg_rivets", "mg_cover_hinge", "mg_receiver_plate", "mg_can_rib", "mg_can_hinge", "mg_bolt_slot", "mg_chute_mouth", "mg_feed_lip", "mg_tray_", "mg_trigger", "mg_sight_base", "mg_buffer", "mount_collar", "mg_grip_yoke", "mg_grip_stay")
# what is left far away: the outline, the open well with its benches, the wheels
FAR = ("hull_shell", "cab_shell", "ramp_plate", "engine_cover", "engine_dark", "intake_dark", "arch_lip", "side_plate_l", "side_plate_r", "strake_l", "strake_r", "nose_fender_l", "nose_fender_r", "deck_grip", "rail_l", "rail_r", "rail_post", "exhaust_l", "exhaust_r", "exhaust_shield", "jerrycan_l", "jerrycan_r", "buoy", "mirror_head", "lamp_shell", "search_shell", "search_mast",
       "smoke_l_tube", "smoke_r_tube", "tail_box", "jet_l_nozzle", "jet_r_nozzle", "jet_l_housing", "jet_r_housing", "jet_l_bucket", "jet_r_bucket", "jet_guard_l", "jet_guard_r", "strut_tube", "leg_foot", "leg_arm", "hub_motor", "hub_cover", "turret_ring", "shield_", "aerial_", "ram_tube", "well_floor", "driver_floor", "cab_floor", "liner_", "seat_back_", "seat_cushion_", "dash", "driver_box", "bench_front")
FAR_NOT = ("_rib", "_bolts", "_band", "_foot", "_web", "_ram", "_arm_", "frame", "_glass", "bench_front_x", "rail_foot", "shield_sill", "driver_box_", "dash_panel", "turret_ring_fixed", "aerial_base", "aerial_spring", "aerial_tip", "_grip")
MG_FAR = ("mg_trunnion_block", "mg_fork_base", "mg_receiver", "mg_barrel", "mg_can_out", "mg_can_front", "mg_can_back", "mg_can_in", "mg_can_floor")

WRECK_THIN = ("wire", "_pipe", "hose", "_hinge", "_latch", "cleat", "rung", "bench_foot", "well_rail_stub", "side_spacer", "carrier_", "_shackle", "_pin", "floor_rib", "louvre", "_bar", "rail_foot", "belly_", "cord_", "tow_", "jet_l_vane", "jet_r_vane")
WRECK_FAR = ("hull_shell", "cab_shell", "ramp_plate", "engine_cover", "arch_lip", "side_plate_l", "side_plate_r", "strake_rail", "exhaust_l", "exhaust_r", "jerrycan_l", "jerrycan_r", "jet_l_nozzle", "jet_r_nozzle", "jet_l_housing", "jet_r_housing", "jet_l_bucket", "jet_r_bucket", "strut_rail", "leg_foot", "leg_arm", "turret_ring", "shield_", "well_floor", "driver_floor",
             "liner_", "bench_front", "bench_back", "bench_leg", "engine_block", "mg_receiver", "mg_barrel", "mg_trunnion_block", "mg_fork_base", "mg_can_out", "flap_")


def keep(n, zone, size, lod, wreck):
    if lod == 0:
        return True
    if wreck:
        if n.startswith("wheel_"):
            return n.endswith(("_rim", "_dish", "_dish_out") if lod == 1 else ("_rim", "_dish"))
        if lod == 1:
            return size > 0.15 and (n.startswith("mg_barrel") or not any(k in n for k in WRECK_THIN))
        return n.startswith(WRECK_FAR) and "bolts" not in n and not (n.startswith("shield_") and size < 0.4)
    if any(k in n for k in TINY) or n.startswith(MG_SMALL) or size < (0.055 if lod == 1 else 0.15):
        return False
    if n.startswith("wheel_"):                                                             # far away a tyre without blocks and one dish for the rim
        return lod == 1 or n.endswith(("_carcass", "_flat", "_dish", "_dish_out", "_glass"))
    if n.startswith(("glass_screen", "glass_side", "glass_rear", "shield_glass")):
        return True
    if lod == 1:
        return size > (0.14 if zone == "int" else 0.07)
    if n.startswith("mg_"):
        return n.startswith(MG_FAR)
    if n.startswith(("aerial_", "strake_l", "strake_r")):
        return not n.startswith(("aerial_base", "aerial_spring", "aerial_tip", "strake_rail"))
    return n.startswith(FAR) and not any(k in n for k in FAR_NOT)
