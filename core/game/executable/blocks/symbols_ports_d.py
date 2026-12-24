"""Game symbols of three ports: Grimclaw Tigrex, Barioth, Shogun Ceanataur (part 4)."""

GAME_SYMBOLS: dict[str, int] = {}

# Grimclaw Tigrex's slot 66 (monsters/grimclaw/em032/leave66.h): Tigrex's
# area-move decision (uEm011's slot 66, by map; routes.patch.DECISIONS), which he asks after his XX slot 149's gate
GAME_SYMBOLS |= {
    "tigrex_leave_decision": 0x716548,
    # ... and phase G2's: Tigrex's family's constructor, which
    # his construct (monsters/grimclaw/grimclaw.c) calls for any id not his (spec.TIGREX.construct), and the two halves
    # of XX's zone reader 0x1E7DF8 (em032/engine_4u.c stage_zone_object_busy)
    "tigrex_construct": 0x716B60,
    "stage_zone_object_4u": 0x6C281C,   # XX 0xADE014: (stage, area, zone) the stage's zone object there, or 0
    "stage_object_busy_4u": 0x1CF538,   # (object) 1 when its state byte +0xB1 is 3 to 8 or 10
}

# Grimclaw Tigrex's MH4U engine calls (phase G2s):
# the merged D groups' names, each read side by side with the MH XX function the comment names. `this` is the
# uEnemy; XX's em at this+0x10A8 is MH4U's at this+0xE28
GAME_SYMBOLS |= {
    "enemy_approach_velocity": 0x9486AC,    # 0x8D2918: (this, out velocity, target; a, b in s0, s1)
    "enemy_attack_records_off": 0x92203C,   # 0x8AEA78: both attack records' byte +5 and counter = 0
    "enemy_clear_rate": 0x94EC24,           # 0x8DF110: mRate = 0 (XX em+0x10 / 0x14 / 0x18 = 0x160 / 0x164 / 0x168)
    "enemy_condition": 0x9238E8,            # 0x8AFC14: a thunk of the event conditions (slot 130 = MH4U 51, +0xCC)
    "enemy_drop_speed_to_height": 0x94A494,     # 0x8D4FB8: mRate.y to land at a height (s0), the drop's steps
    "enemy_em_point_with": 0x91E08C,        # 0x8AAF60: the first point record (32 B) whose flags hold a mask bit
    "enemy_em4c5_set_1": 0x9150EC,          # 0x8A3A64: em+0x557 = 1 (XX em+0x4FD)
    "enemy_em57fb_in_1_5": 0x915038,        # 0x8A3A0C: the byte em+0x78E7 (XX em+0x57E7) is 1 to 5
    "enemy_fight_level_is_2": 0x90F97C,     # 0x8A0CA8: mFightLevel em+0x530 (XX em+0x4F0) == 2
    "enemy_homing_point_in_reach": 0x924300,    # 0x8B0714: homing point n (em+0x218 + 16 n) within the reach of a kind
    "enemy_motion_is": 0xB059A4,            # 0xACEC84: the playing motion (slot 33; XX motion_no this+0x24C) == n
    "enemy_manager_player_absent": 0x6832C8,    # 0xA48F38 (sEnemy, n): 1 when player n is out of play
    "enemy_select_data_entry": 0x947438,    # 0x8D1164: entry n of the species table (XX keeps less)
    "enemy_target_in_state": 0x930E70,      # 0x8B8DEC: his target (em+0x278 / 0x27A / 0x27C) is a hunter in a state
    "collision_unit_line_4u": 0x2B9888,     # 0x2CF0F0: (sCollision, unit, from, to, area, out, a, b, mask)
}
# Shogun Ceanataur's MH4U engine calls (phase G2s; each read side by side with the MH XX function the comment names)
GAME_SYMBOLS |= {
    "enemy_jump_to_height": 0x946B80,       # 0x8D0B74: the jump's flight toward a height (em+0x55C, XX em+0x502)
    "enemy_jump_to_height_start": 0x93BB60,     # 0x8C3D00: (this, record) plays the jump's motion
    "enemy_jump_to_height_step": 0x93BB94,      # 0x8C3D3C
    # the opposite test of XX's 0x8B4EF4: mStatus 4 and em+0x180 (XX em+0x5C) at least 0.9 of the data's +0x74;
    # the name is engine_pairs.json's, and em020_d2.h's adapter negates it
    "enemy_status4_below_90pct_plain": 0x92CA0C,
    "sound_request_on_owner": 0x2FCC50,     # 0x3E68C4: a sound on the owner's bank (+0xD90, XX +0xDA4)
    "xx_random_owner": 0xFB6B7C,            # 0xD30AB8: the variable holding sGameControl, the random step's owner
    "xx_random_step": 0x2B02C0,             # 0x2C83FC, instruction for instruction: one step of a 32-bit random state
    # ... and phase G2's ("G2: the product link"): Daimyo Hermitaur's family's constructor, which his construct
    # (monsters/shogun_ceanataur/shogun_ceanataur.c) calls for any id not his (spec.DAIMYO_HERMITAUR.construct)
    "daimyo_hermitaur_construct": 0x9048BC,
}
# Malfestio's MH4U engine calls
GAME_SYMBOLS |= {
    "enemy_ground_landed": 0x922B6C,        # 0x8AEF38: (this, s0 speed) has he come down onto the ground?
    "enemy_em5893_is_set": 0x93CFB8,        # 0x8C51EC: em+0x7993 (XX em+0x587B) is not 0
}
# The Everwood's draw (gameplay/everwood_species/everwood_draw.c)
GAME_SYMBOLS |= {
    "divide_u32": 0x2FF2B4,                 # FUN_002ff2b4(number, divisor): the quotient in r0, the remainder in r1
    "everwood_draw_lists": 0xFC0450,        # the draw's list pointers: normal, rare, extra, three ranks each
    "everwood_draw_pairs": 0xE06EC0,        # 4 pairs {monster, the species that does not come with it}
    "everwood_empty_monster": 0xFC9530,     # the empty monster of an expedition record (0x28 bytes)
    "everwood_species_rows": 0x6A2F9C,      # FUN_006a29d8's literal of the species table (new_id_data quest_monster)
}
