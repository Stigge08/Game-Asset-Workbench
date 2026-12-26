"""Which parts of the tank (and its wreck) each LOD keeps. n: part name, zone: ext, size: diagonal in metres."""
SMALL = ("bolts", "nuts", "_latch", "_grip", "_clip", "track_horn", "slat", "_pin", "_hinge", "roller", "damper", "arm_seat", "arm_pivot", "arm_axle", "wheel_rim_in", "cable_eye", "cable_hook", "cable_clip", "_foot", "_eye_", "lift_eye", "belly_", "tow_", "spare_", "basket_floor", "basket_slat",
         "mg_jacket_ring", "mg_roller", "mg_sight", "mg_feed", "mg_tray", "mg_race_foot", "fuel_cap", "hitch_", "exhaust_rib", "lamp_guard_mid", "lamp_guard_leg", "_hatch_pad", "_strap_", "radar_cable", "radar_clip", "radar_strut", "coax_", "muzzle_mirror", "skirt_strap", "rear_cover", "rear_can_strap", "smoke_socket", "phone_box", "rear_plate", "glass_1", "mg_grip", "mg_brake", "arm_m", "deck_hatch", "side_plate", "_visor")
FAR = ("hull_", "fender_", "mud_flap", "lamp_base", "skirt_", "wheel_tyre_out", "wheel_rim_out", "wheel_hub", "wheel_tyre_in", "idler_rim_out", "sprocket_ring_out", "sprocket_disc_out", "track_", "turret_body", "turret_bustle", "turret_ring", "cheek_", "smoke_base", "smoke_tube", "side_bin", "basket_rail", "basket_side", "basket_box",
       "basket_bag", "basket_roll", "mantlet", "barrel", "cupola_ring", "commander_hatch", "loader_hatch", "gunner_sight", "pano_head", "pano_base", "mg_receiver", "mg_barrel", "mg_jacket", "mg_ammo", "mg_post", "mg_fork", "mg_cradle", "aerial_", "radar_mast", "radar_bowl", "radar_electronics", "radar_drive", "deck_box", "rear_can", "exhaust_dark", "exhaust_frame", "grille_dark", "intake_dark", "glacis_plate", "roof_vent", "tail_lamp")
OUTLINE = ("glacis_plate", "hull_core", "hull_upper", "fender_l_", "fender_r_", "skirt_l", "skirt_r", "wheel_tyre_out", "wheel_rim_out", "track_", "turret_body", "turret_bustle", "side_bin_l", "side_bin_r", "mantlet", "barrel", "cupola_ring", "gunner_sight", "pano_head", "mg_receiver", "mg_post", "mg_fork", "mg_cradle", "radar_drive", "radar_electronics", "radar_neck", "radar_stub", "radar_mast", "radar_bowl", "basket_roll", "exhaust_dark", "mud_flap", "deck_box")
FINE = ("bolts", "_band", "_strap", "_bore", "_collar", "_lid", "_latch", "_grip", "_arm", "_pin", "_lens", "_door", "_mouth", "_bar", "_glass", "_white", "_tip", "_ring_", "_pad", "_rib", "_slat", "_end", "_foot", "_post", "_floor")

WRECK_THIN = ("wire", "engine_pipe", "basket_post", "basket_floor", "basket_slat", "grille_slat", "intake_slat", "cable", "aerial", "lift_eye", "step_", "flap_hinge", "floor_post", "smoke_socket", "damper", "arm_pivot", "arm_axle", "roller", "idler_nuts", "skirt_strap", "tow_", "track_horn")
WRECK_FAR = ("hull_", "ring_hull", "fender_", "skirt_", "glacis_plate", "wheel_rim_out", "wheel_hub", "idler_rim_out", "sprocket_ring_out", "sprocket_disc_out", "belt_", "turret_body", "turret_bustle", "ring_turret", "cheek_", "side_bin", "mantlet", "barrel", "gunner_sight", "pano_head", "pano_base", "cupola_ring", "commander_hatch_m", "loader_hatch_m", "driver_hatch_m",
             "mg_receiver", "mg_barrel", "mg_cradle", "mg_post", "mg_fork", "deck_", "floor", "engine_block", "engine_head", "bulkhead", "grille_frame", "exhaust_frame", "flap_panel", "smoke_base", "basket_box", "basket_rail_2", "breech")


def keep(n, zone, size, lod, wreck):
    if lod == 0:
        return True
    if not wreck and n.startswith(("radar_foot", "radar_stub", "radar_collar", "radar_neck", "radar_arm")) and "bolts" not in n:      # nothing may float
        return lod < 3 or n.startswith(("radar_stub", "radar_neck"))
    if wreck:                                                                              # its links turn into the thin belt inside them on the far level
        return n.startswith(WRECK_FAR) if lod == 2 else size > 0.16 and not n.startswith(WRECK_THIN)
    if n.startswith("track_"):                                                             # the export swaps the chain for a belt on far levels
        return lod != 1 or not n.startswith("track_horn")
    if lod == 1:
        return size > 0.16 and not any(k in n for k in SMALL)
    if lod == 2:
        return n.startswith(FAR) and (n.startswith("mg_post") or not any(k in n for k in FINE))
    return n.startswith(OUTLINE) and (n.startswith("mg_post") or not any(k in n for k in FINE)) and not n.startswith(("skirt_flap", "skirt_rail"))
