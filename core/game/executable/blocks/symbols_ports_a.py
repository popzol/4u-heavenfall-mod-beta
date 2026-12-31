"""Game symbols for ported monsters and effect player (part 1)."""

GAME_SYMBOLS: dict[str, int] = {}

# Shells, the hit records (part 1: core/monsters/porting/effect_player/shell_object.c, shell_4u.c): the hit records'
# constructors and destructor (em050/pairs.py SHELL_PAIRS
# "same" rows) and MH4U's uCoord, which the port's shell object stands on (its constructor writes the vtable 0xE65B14;
# slots 0 and 4 from it)
GAME_SYMBOLS |= {
    "hit_atk_init": 0xB70308,           # MhHitAtk's constructor (MH Generations 0x9C86FC)
    "hit_atk_fini": 0xB70404,           # its destructor, empty (0x9C8888 releases its rHitSize)
    "hit_body_init": 0xBDC318,          # MhHitBody's constructor (0xA0880C)
    "ucoord_init_4u": 0x6D4EDC,         # uCoord's constructor (MH Generations 0x94AB9C)
    "ucoord_fini_4u": 0x6D4FB0,         # its slot 0: b cUnit's (0x94AC70)
    "ucoord_create_property_4u": 0x6D3A30,  # its slot 4 (0x94974C)
    "ucoord_dti_4u": 0x10E78B0,         # its DTI (slot 5 0xD00CB4 returns it; MH Generations 0xE31520)
    "ucoord_vtable_4u": 0xE65B14,       # its vtable, 22 slots (0xD6E760)
}

# Shells, the hit records (part 2: core/monsters/porting/effect_player/shell_core.c, shell_4u.c): the hit records'
# functions the core calls (em050/pairs.py SHELL_PAIRS
# "same" rows) and MH4U's attack fill, which the fill adapter runs (SHELL_PAIRS hit_atk_fill_shell)
GAME_SYMBOLS |= {
    "hit_atk_push": 0xB700E4,           # MhHitAtk's slot 7 (MH Generations 0x9C80AC)
    "hit_body_push": 0xBDC1E4,          # MhHitBody's slot 7 (0xA0872C)
    "hit_body_setup": 0xBDC1F8,         # MhHitBody's setup (0xA08740)
    "hit_atk_fill_4u": 0xB700F8,        # (record, kind, owner, source, spheres, +8, +0x66): uShell's 0x9A9624's fill
}

# ==== shells: what MH Generations' shell bases 00, 01 and 11 call of the engine (engine_pairs.json and the shell pairs,
# em050/pairs.py SHELL_PAIRS) ====
GAME_SYMBOLS |= {
    "enemy_copy_joint_matrix": 0x930894,   # 0x8C96B8: a joint's world matrix (engine_pairs.json, verified)
    "bit_ref_copy": 0xD11F98,              # 0xB14824: a bit reference's copy (the same five instructions)
    "mt_mat_identity": 0x10E6448,          # 0xE2F4E0: the identity matrix, written at start-up
    "collision_ray_attr": 0x2B96E4,        # 0x2F6C38: a ray's hit attribute (engine_pairs.json, verified)
    # 0x2F6F1C (MH XX 0x2CEE8C, xx_pairs.json verified): the line query (from, to, area, out, normal, record, kind,
    # mask), MH XX's base 46's setup's (engine_pairs.json: the candidate the line checks 0x2B9888 / 0x2B9CD4 call)
    "collision_line_query": 0x2B9904,
}
# ==== end of shell bases 00, 01 and 11 ====

# ==== shell bases 41 and 02 (core/monsters/porting/effect_player/shell_base41.c, shell_base02.c). Pairs of
# engine_pairs.json (verified), as its rows give them (the
# bit reference copy and the identity matrix are bit_ref_copy and mt_mat_identity above) ====
GAME_SYMBOLS |= {
    "enemy_copy_joint_matrix": 0x930894,    # a joint's world matrix copied (MH Generations 0x8C96B8; votes 6/7)
    "collision_ground_y": 0x2BAD24,         # the ground's height under a point (0x2F9354; votes 6/6)
    "sound_request_unit": 0x312484,         # a sound at a unit's position (0x3F5708; votes 5/5)
    # the owner's playing bank-0 sound moved to a point (0x3EDBF8: the same code; SHELL_PAIRS owner_sound_bank,
    # candidate: no species of both games calls it)
    "owner_sound_bank_play": 0x301074,
    # MH4U's way to put a model in the world, which the adapter takes for MH XX's blob shadows (docs/monsters/
    # effects.md, "The shadow in MH4U"): the effect manager's model request FUN_00c092c8 gets its uModel from its slot
    # 28, this function (r0 unread: uModel's operator new 0x9623F0 for 0xC78 bytes aligned 0x10, then its
    # constructor 0x9620FC; 0 when out of memory)
    "umodel_new": 0xC09264,
}
# ==== end of shell bases 41 and 02 ====
# Shells, the manager (core/monsters/porting/effect_player/shell_mgr.c):
# MtArray's DTI, whose allocator sShell's lists and base 11's float array take. Verified: the same static initializer,
# 0xB3C128 / 0xD43DC4, instruction for instruction ("MtArray", parent MtObject's DTI, size 0x14;
# tests/monsters/alatreon/test_alatreon_shell_classes.py), and each game hands nearly every load of it to the DTI's
# allocator getter (1183 of 1193 in MH Generations, 320 of 326 in MH4U)
GAME_SYMBOLS |= {
    "mt_array_dti": 0x10E65D4,          # MtArray's DTI (MH Generations 0xE2F6AC)
}
# ==== shells: what uShellEnemy and the shared helpers call of the engine (em050/pairs.py SHELL_PAIRS,
# engine_pairs.json) ====
GAME_SYMBOLS |= {
    "mt_acosf": 0xD12B58,                  # 0xB15448: acosf (SHELL_PAIRS acosf, same)
    "mt_atan2f": 0xD12DBC,                 # 0xB156AC: atan2f (engine_pairs.json, verified; inside matrix_to_euler)
    "mt_asinf": 0xD12C84,                  # 0xB15574: asinf (engine_pairs.json, verified; the same)
    "mtx_from_axes": 0xAAD40C,             # 0x9A7C40: a frame's matrix from its front and up (engine_pairs.json)
    "matrix_to_euler": 0xD076B0,           # 0xB0084C: a matrix's angles (engine_pairs.json; proof_math.TARGETS)
}
# ==== end of uShellEnemy and the helpers ====

# Mizutsune's state 2 (core/monsters/mizutsune/em082 state2*.c):
# the MH4U pairs em082/pairs.py GEN_ENGINE_PAIRS gives (MH Generations' address in the comment)
GAME_SYMBOLS |= {
    "enemy_set_action": 0x935AC8,       # 0x8CFA84: setAction(st, no, 2) unless dead
    "enemy_cmd_next": 0x9399C0,         # 0x8D2AA4: the command table chooses now (0x945E60, mode 1)
    "enemy_contact_angle": 0x9276B4,    # 0x8C0710: a collision contact's angle (0x943A18)
    "enemy_contact_find": 0x9128E4,     # 0x8B017C
    "enemy_ground_beyond": 0x924040,    # 0x8BDD20: the ground height at a point beyond an angle
    "enemy_turn_by_joint": 0x9446B4,    # 0x8DC768
}

# Mizutsune's class and action machine (core/monsters/mizutsune/em082, sdk/em_api.h and enemy_4u.h): the MH4U pairs
# em082/pairs.py GEN_ENGINE_PAIRS gives (MH Generations'
# address in the comment)
GAME_SYMBOLS |= {
    "uEnemy_step": 0x955E5C,            # uEnemy's slot 10 (0x8F22FC is uFestaEnemy's)
    "enemy_is_tired": 0x92E998,         # 0xAEF830
    "enemy_homing_point_on_left": 0x91E130,  # 0x8B8AE4 (voted pair, em080/pairs.py; Hellblade's turn choices)
    "enemy_motion_at_frame": 0x941DBC,  # 0x8DA7A0
    "enemy_set_parts_vital": 0x93CFD4,  # 0x8D5DA8
    "enemy_flag_4c7_clear": 0x939090,   # 0x8D24CC
    "enemy_bits_5893_low": 0x940B50,    # 0x8D916C
    "enemy_drop_item": 0x911F58,        # 0x8CA1B8
    "area_ground_4u": 0x6C2888,         # (stage, area): the current area's ground height (0x8A5BC0 takes the area)
    "stage_4u": 0xFCF45C,               # the variable holding the stage object 0x6C2888 reads (MH Generations'
                                        # stage gimmicks, *0xDA9FB8)
    "enemy_motion_at_frame_1": 0x94A50C,    # 0x8E3304
    "enemy_landed": 0x93E4E8,           # 0x8D679C
    "enemy_joint_motion_delta": 0x936960,   # 0x8D0164
    "enemy_sleep_on": 0x91B130,         # 0x8D5724
    "enemy_sleep_off": 0x93C970,        # 0x8D56EC
    "enemy_sleep_start_4u": 0x93BAA8,   # 0x8D4830 takes his sleep's length from the DTP itself
    "enemy_sleep_heal_4u": 0x93BAC0,    # 0x8D4964 reads the period and the rate from the DTP itself
    "enemy_stamina_add": 0x91B7E8,      # 0x8B6BB4
}
# Mizutsune's attacks, state 7 part A
GAME_SYMBOLS |= {
    "enemy_play_motion_if_new": 0x920058,   # 0x8B4CB8 (MH XX's 0x8A6F64: his 1/0x14)
    "enemy_turn_by_joint": 0x9446B4,    # 0x8DC768
    "enemy_set_action": 0x935AC8,       # 0x8CFA84
    "enemy_set_end_flag": 0x927730,     # 0x8C0730
    "enemy_joint_motion_pos": 0xB06408,     # 0x8A9BC8
    "joint_set_quat": 0x960244,         # 0x954ECC
    "joint_update_matrix": 0x960F80,    # 0x955AAC
}
# Mizutsune's attacks, state 7 part B
GAME_SYMBOLS |= {
    "enemy_motion_started": 0x91AD14,   # 0x8B6050
    "enemy_turn_toward_over_frames": 0x93F1FC,  # 0x8C8C4C
    "enemy_turn_share": 0x92FBC4,       # 0x8C8CC4
    "enemy_angle_step": 0x91AB28,       # 0x8B5E88
}
# Mizutsune's state 3
GAME_SYMBOLS |= {
    "enemy_move_accel_turned": 0x9165CC,    # 0x8B29A0
    "enemy_rates_zero": 0x90E4D8,       # 0x8AD5A0
}
# The large bubbles' bind in the hunter's code (gameplay/bubbleblight/bubble_bind.s)
GAME_SYMBOLS |= {
    "hunter_motion": 0xB0C700,          # FUN_00b0c700(hunter, motion; s0 blend): plays a motion
    "hunter_motion_new": 0xB0C838,      # FUN_00b0c838(hunter, motion; s0): ... unless it is the one playing
    "hunter_act_start": 0xB23C98,       # FUN_00b23c98(hunter, act_st, act_no, flags): starts an action
    "hit_reaction_next": 0xB195E8,      # the hit's reaction block, 0xB195E4's second instruction (mov r0, r4)
    "hit_reaction_done": 0xB19690,      # ... the end of the hit's reaction: nothing started
    "slide_resume": 0xB12040,           # the act_st-6 dispatcher's exit (FUN_00b10edc), after the hooked 0xB1203C
    "hunter_is_local": 0xD04FBC,        # FUN_00d04fbc(hunter): the local player's hunter
    "vector_turn": 0xAAD5B0,            # FUN_00aad5b0(vec, angle): turns (x, z) of vec[0] / vec[2] by the angle
    "hunter_push": 0xB2A9B8,            # FUN_00b2a9b8(hunter; s0): the Snowman's push along the facing
    "hunter_dive": 0xB543AC,            # FUN_00b543ac(hunter): the dive (act_st 1, act 0xE), steps 0-3
    "glide_resume": 0xB545D4,           # the dive's epilogue (vpop {d8,d9}) after the hooked 0xB545D0 (add sp, 0x14)
    "hunter_is_snowman": 0xD06158,      # FUN_00d06158(hunter): in the Snowman (family A)
}

# Mizutsune's shells
GAME_SYMBOLS |= {
    "mt_new_array": 0xD11E20,           # 0xB146E8: operator new[] (std::nothrow, unread), the same 17 instructions
}

# New items (equipment/new_gear/item_obtained.s): the second instruction of the "ever obtained" bit's reader and writer,
# after the replaced first one
GAME_SYMBOLS |= {
    "item_get_body": 0xC1BEFC,          # FUN_00c1bef8(save, data, id)
    "item_get_rest": 0xC1BF00,          # and its third (equipment/exclusives/item_marks.s)
    "item_set_body": 0xC1AC94,          # FUN_00c1ac90(save, data, id)
    "equip_default_color": 0x2F869C,    # FUN_002f869c(out, manager, piece) (equipment/exclusives/dyes.c)
    "felyne_set_voice_rest": 0x30B484,  # FUN_0030b480 after its first instruction (equipment/exclusives/voices.s)
    "felyne_set_voice_town_rest": 0x2FDD3C,     # FUN_002fdd38 after its first
    "felyne_suit_rest": 0x2F8948,       # FUN_002f8930 with a body's id in r0 (equipment/exclusives/effects.s)
    "lobby_part_costume_rest": 0x65E6F0,        # FUN_0065e60c after its load of 566 (equipment/exclusives/costume.s)
    "kinsect_base_stat_rest": 0x2F6BC0, # FUN_002f6bbc after its first instruction (equipment/exclusives/kinsects.s)
}

# Glavenus' launchers: the next serial number of a shell launch and the
# manager that counts them (MH Generations 0xA26078, 0xDA4178)
GAME_SYMBOLS |= {
    "global_next_serial": 0xBE9A0C,
    "global_serial_manager": 0xFB6FB8,
}

# Glavenus' states 2, 3, 6 and 8 (core/monsters/glavenus/em080/em080.h):
# engine functions of engine_pairs.json with an MH4U address, under the names his C uses
GAME_SYMBOLS |= {
    "enemy_set_action_0_7": 0x911AD0,           # 0x8AFAAC
    "enemy_hunter_in_reach_ahead": 0x912334,    # 0x8AFEF4
    "enemy_set_float_5c": 0x916140,             # 0x8B270C
    "enemy_hunter_check": 0x92B2E8,             # 0x8C475C
    "enemy_data_float_10": 0x93E7B4,            # 0x8D6BDC
    "enemy_data30_scaled": 0x9355C8,            # 0x8CF264
    "enemy_data_entry_4u": 0x91DF20,            # 0xAEDF50 (MH4U's record is *(result + 0x48))
    "enemy_snap_y_to_joint_status1": 0x94283C,  # 0x8DADC4
}

# Glavenus' states 9 and 13 (core/monsters/glavenus/em080/em080.h): engine
# functions of engine_pairs.json with an MH4U address, under the names his C uses
GAME_SYMBOLS |= {
    "enemy_camera_quake": 0x93E620,             # 0x8D6910
    "enemy_emset_mark_3": 0x948580,             # 0x8E0EA0
    "enemy_vital_add": 0x93BA30,                # 0x8D47D4
    "enemy_tired_add": 0x944C6C,                # 0x8DCE38
    "enemy_snap_to_ground": 0x942258,           # 0x8DAB48 (the rush and the flagged jump)
    "vec3_rotate_yaw": 0xAAD5B0,                # 0x9A7D98
}

# Glavenus' state 7, part B (core/monsters/glavenus/em080/em080.h): two
# engine functions of engine_pairs.json
GAME_SYMBOLS |= {
    "enemy_find_hunter_with": 0x918F70,         # 0x8B4BB0
    "enemy_homing_setup_packed": 0x935FC4,      # 0x8CFDEC
}

# Valstrax' four calls B1 marks "same" (core/monsters/valstrax/em086/pairs.py; each read in the update's code beside
# Generations' function in the comment: the same fields, the same callees)
GAME_SYMBOLS |= {
    "enemy_homing_setup": 0x916BCC,             # 0x8B2DB0: the homing slot's record addresses, then 0x92ED9C
    "enemy_hp_below_border": 0x90F9A0,          # 0x8AED00: mHpVital / mMaxHpVital <= the border rate
    "enemy_set_action_1": 0x91F744,             # 0x8B9B94: unless dead, setAction(st, no, 1, player) (0x90EFAC)
    "model_set_buffer_count": 0x957B84,         # 0x94C594: the model's array of 0x34-byte records, count at +0x234
}

# Three more of his "same" calls (phase D2, read in the update's code): slot 126's alpha, sound and em55d flag
GAME_SYMBOLS |= {
    "sound_request": 0x304C34,                  # 0x3EF4C4: owner (r4) + 0xD90 the sound bank, then the sound lookups
    "enemy_set_alpha": 0x90F7CC,                # 0x8AE474: two alpha floats at +0x7E78 / 0x7E7C (em+0xE28 data)
    "enemy_em55d_flag_80": 0x93A994,            # 0x8D3B74: 0x80 when the byte +0x629 (em+0xE28 data) is 1
}

# One more of his "same" calls (phase D7, research/engine_pairs/engine_pairs.json: verified, 13 of 13 votes): 7/0x30
# and 7/0x31 lower his drawn model by his base speed while in the air
GAME_SYMBOLS |= {
    "enemy_set_draw_ofs_y_by_size": 0x95542C,   # 0x8F1BF0: (this, y) draw_ofs.y (this+0xD14) = y x enemy_size_ratio
}

# Three more of his "same" calls (phase D3, read in the update's code): the motion state test and two turn tables
GAME_SYMBOLS |= {
    "motion_state_ended": 0xD02B48,             # 0xADF7DC: (state[+6] & 4) -> 1, else 0 (halfword here, byte in XX)
    "enemy_turn_table_start_1": 0x91DB5C,       # 0x8AAC3C: calls the turn-table start (0x92F420) with the extra arg 1
    "enemy_turn_table_step_1": 0x91DB7C,        # 0x8AAC5C: r2 = 1, then a tail call to the step (0x92F728)
}

# Valstrax' state 10 (phase D5, read in the update's code): layer 1's weight
GAME_SYMBOLS |= {
    "enemy_set_layer1_weight": 0xB054E0,        # 0x89A5B0: stores s0 at this+0x370+0x48 (+0x378 in XX)
}

# Valstrax' MH4U engine calls (phase G2e; each read in the update's code in Ghidra
# beside XX's function in the comment)
GAME_SYMBOLS |= {
    "mt_tanf": 0xD147B0,                        # 0xAFCCE0: tanf (s0), the shape of XX's, after sinf
    "enemy_aim_at_homing_point": 0x92FCBC,      # 0x8B7E20: (this, pitch step, yaw step) angle_step on em+0x1A8 / 0x1AC
    "enemy_camera_quake_roar": 0x93DEF0,        # 0x8C59A0: (this, entry, b): 0xC037BC(camera, this, kind 5 or 0x13)
    "enemy_camera_quake_end_5_13": 0x93DEB0,    # 0x8C5974: (this, now): ends the quakes of kinds 5 and 0x13
    "sound_stop": 0x2FFF74,                     # 0x3E828C: (manager, id, monster): the bank +0xD90's id, then the stop
    "enemy_get_hunter": 0x92C960,               # 0x8BE6A4: (this, kind, n): hunter n of the player manager, or 0
    "enemy_cat_comrade_pick": 0x92C90C,         # 0x8B89F0: (this, kind, n): the Palico of a target record, or 0
    "palico_live": 0x1D58DC,                    # XX's slot 31 (+0x7C): (Palico): non-zero for one in the quest
    "ground_query_4u": 0x2BA114,                # 0x895878 with sCollision first: (sCollision, this, top, bottom, area,
                                                # hit, a, flags, info) -> s0 the ground's height
    "enemy_timer_f20_reset": 0xB05184,          # 0x8A8E8C: this+0xD30 = 1.0 (this+0x1020 in XX)
}

# Valstrax' landing deafening (core/monsters/valstrax/em086/engine_4u.c), read in the update's code beside XX's in the
# comment
GAME_SYMBOLS |= {
    "sound_driver": 0x10572D4,                  # the variable holding the sound driver (XX *0xD3ED94 +0x18's): four
                                                # filter groups, 0x18 bytes from +0x9040: +0xC on, +0x10 type, +0x14 Hz
    "sound_layer_request": 0x307758,            # 0x3EAD80: (sSoundControl, layer, bank, id, owner) s0 the priority:
                                                # layer +0x20 + n * 0x14 fades in unless its priority is higher
    "sound_layer_stop": 0x2FAFC4,               # 0x3E43E0: (sSoundControl, code, bank, id, owner): codes 1, 3, 2, 4
                                                # fade layers 1-4 out when bank, id and owner match
    "sound_layer_volume_body_4u": 0x2FA198,     # 0x3E2BE8's pair (sSoundControl, layer) s0 -> s0, after its push
    "math_log10f_4u": 0xD13AA0, "math_powf_4u": 0xD13E38,   # s0 -> s0, (s0, s1) -> s0 (XX 0xAFB550, 0xAFC3B8)
}

# Valstrax's slot 175 and his wings' joint object (em086/engine_hooks_4u.c; "Fix: gaps from xx_not_ported")
GAME_SYMBOLS |= {
    "enemy_damage_part_store_4u": 0x920584,     # the damage function's store of a part's durability
    "enemy_damage_species_test_4u": 0x92053C,   # its Gogmazios test, after the load the hook replaces (0x920538)
    "joint_set_callback_4u": 0x95FAA4,          # XX 0x94D7A8: (joint, object)
    "enemy_joint_callback_4u": 0x91917C,        # uEnemy's joint object's update (this+0x8D30, joint, model): the bends
    "joint_callback_dti_4u": 0xD02710,          # that object's class's DTI (its slot 5)
}

# The game's code and data that the HUD, equipment and save sources once wrote as numbers (.equ / #define / .word):
# named here so their link keeps a relocation for them, which moves them to another game version
# (tests/game/executable/test_code_space_relocs.py refuses a raw address
# in a source)
GAME_SYMBOLS |= {
    "camera_control": 0x105729C,        # the variable holding sCamera (proof_hunter_slots); + 0xED5 the locked target
    "pad_control": 0x10572E0,           # the variable holding the pad object (+0x340 the GUI buttons held)
    "save_control": 0xFCF7EC,           # the variable holding the save object (its data starts 0x5C in)
    "gui_control": 0x1057534,           # the variable holding the GUI object (+ 0x100 the layout manager)
    # The looks message (equipment/layered/layered_online.c)
    "session_control": 0xFB82D0,        # the variable holding the session S (S + 0x87B8: the own slot)
    "session_send_all": 0x248A30,       # FUN_00248a30(S, buffer, size): to every other member, flags 0x10
    "session_send_to": 0x24A2A8,        # FUN_0024a2a8(S, member, buffer, size): to one member, flags 0x10
    "gear_send": 0x247F40,              # FUN_00247f40(S): "my gear changed" (type 0x15 kind 7), also applied to itself
    "game_online": 0x2B5AC8,            # FUN_002b5ac8(game manager): non-zero when networked
    "lobby_index": 0x24339C,            # FUN_0024339c(S, slot): the lobby index of a session slot (4 none)
    "quest_info": 0x2B3664,             # FUN_002b3664(game manager, player): a quest player's info
    "town_update": 0xA0050C,            # FUN_00a0050c(town): the hall's per-frame update
    "felyne_build": 0xC25A3C,           # FUN_00c25a3c(save, record, compact): a Felyne's record built from a compact
    "hall_cat_redress": 0xA47160,       # FUN_00a47160(scene, lobby index, compact): a hall cat takes its compact again
    "hall_cat_actor": 0x9FD790,         # FUN_009fd790(scene, 0, lobby index): the hall cat of that owner, or 0
    "net_receive_done": 0x2498A0,       # the end of FUN_002497d4, the game's message dispatcher
    "effect_control": 0x10572A4,        # the variable holding the effect manager (FUN_00b3f560 loads it)
    "effect_request_vtable": 0xE7F918,  # an effect request's vtable (the literal at 0xB3F95C)
    "hud_object": 0x108260C,            # the HUD object (bubble_icon.s)
    "intro_cutscenes": 0xF027B0,        # {u16 monster, u8 map, u8 area, ptr, ptr arc name}, ends with arc 0
    "equipment_control": 0xF3ED1C,      # the variable holding the equipment data object of the getters
    "lobby_hunter_loader": 0x109D8C4,   # the lobby's hunter model loader
    "preview_hunter": 0x109EB10,        # the variable holding the Smithy's preview hunter, once created
    # The Guild Card's 3D hunter (equipment/layered/layered_card.c): FUN_009fbd08 builds it from this static info
    "card_hunter_info": 0x109E970,
    "card_to_info": 0x9B9F30,           # FUN_009b9f30(screen, card, info): the card shown into its hunter's info
    "card_felyne_record": 0x9B205C,     # FUN_009b205c(screen, card, index, out): the card's Palico preview
    # The item box's Layered Gear line (equipment/layered/layered_box.c)
    "box_frame_setup": 0x589BF0,        # FUN_00589bf0(frame, box): the box menu's frame object
    "box_menu_update": 0xA55A20,        # FUN_00a55a20(scene, menu): the box menu's commands of the frame
    # Layered Sets and Combined Sets (equipment/layered/layered_sets.c): the item box's Equipment Sets screens
    "sets_record_game": 0xC1B028,       # FUN_00c1b028(save, save + SAVE_DATA, n): equipment set n's record (0x56)
    "sets_registered_game": 0xC1E1B4,   # FUN_00c1e1b4(save, data, n): is it registered
    "sets_status_game": 0xAA35D0,       # FUN_00aa35d0(scene, menu, s): Equip a Set's status at s + 0xA
    "sets_register_game": 0xC1F8E0,     # FUN_00c1f8e0(save, data, n): what is worn registered there, the name kept
    "sets_swap_game": 0xC1E1E0,         # FUN_00c1e1e0(save, data, a, b): two records swapped
    "sets_clear_game": 0xC1CB34,        # FUN_00c1cb34(save, data, n): unregistered, the default name
    "sets_equip_game": 0xA8C884,        # FUN_00a8c884(scene, menu, record): the set's pieces put on
    "sets_any_game": 0xC22AB0,          # FUN_00c22ab0(save, data): any equipment set registered
    "sets_default_name": 0xC1B7C8,      # FUN_00c1b7c8(save, name, number, size): "Set n"
    "sets_list_open_game": 0xA55D78,    # FUN_00a55d78(scene, menu, kind, choice): the sets' list screen up
    "sets_list_close_game": 0xA60450,   # FUN_00a60450(scene, menu): and down (Item Sets' and Equipment Sets')
    "sets_draw_game": 0xA7DA64,         # FUN_00a7da64(scene, menu): screen id 8's commands
    "sets_register_screen_game": 0xA86324,    # FUN_00a86324(scene, menu, s): Register a Set's frame
    "sets_unregister_screen_game": 0xA85C94,  # FUN_00a85c94(scene, menu, s): Unregister a Set's frame
    "sets_panel_pieces": 0x593FC0,      # FUN_00593fc0(ui031, entries): the pieces panel's seven entries
    "sets_panel_skills": 0x595608,      # FUN_00595608(ui031, shown): the skills panel
    "sets_panel_status": 0x595610,      # FUN_00595610(ui031, shown): the status panel
    "sets_equip_screen_game": 0xA7D2C0,       # FUN_00a7d2c0(scene, menu, s): Equip a Set's frame
    "sets_reorder_screen_game": 0xA869A8,     # FUN_00a869a8(scene, menu, s): Reorder Sets' frame
    "sets_help_line": 0x589E2C,         # FUN_00589e2c(frame, kind, file, message): the box's help line
    "sets_column_done": 0xA46AA4,       # FUN_00a46694: its end (r5 its answer)
    "sets_column_line5": 0xA468E0,      # FUN_00a46694: A on a choice of line 5 (its switch's word at 0xA468BC)
    "box_menu_done": 0x9CA31C,          # FUN_009c9ee0: the end of a choice of the box menu (its FUN_00a99430 call)
    "box_states_done": 0x9CA580,        # FUN_009c9ee0: the end of its states (r0 2: back to the menu, rebuilt)
    "facility_menu_draw": 0xA0A708,     # FUN_00a0a708(scene): the facility menu drawn as set (the Smithy's tail's)
    "facility_menu_open": 0xA5D584,     # FUN_00a5d584(scene, menu, row, bright): binds scene + 0x98D0, sets and draws
    "facility_gui_open": 0x9BB2B0,      # FUN_009bb2b0(scene): the Smithy's GUI set up (ui401, ui402, ui407 bound)
    "facility_gui_close": 0x9BB1AC,     # FUN_009bb1ac(scene): the Smithy's end
    "preview_target_make": 0x9C32A0,    # FUN_009c32a0(scene): the preview's camera target and its two objects
    "preview_target_drop": 0x9C3180,    # FUN_009c3180(scene): those destroyed, the preview's viewport closed
    "preview_mode": 0xEDBE90,           # the variable holding the preview's state: + 0x6C 1 / 2 while one is shown
    "menu_line_pictures": 0xE045B2,     # u8 per facility menu line (7: the cursor's copy): its first picture
    "menu_line_texts": 0xE045E6,        # ... and its first text pane
    "menu_lines": 0xDF2814,             # the facility menus' line table, 28 bytes a menu
    "armor_recipes": 0xF400FC,          # the game's create recipe tables (the literals of FUN_002f210c)
    "weapon_recipes": 0xF51DFC,
    "dpad_actions": 0xB3CC64,           # FUN_00b3cc64(hunter)
    "free_group": 0xB044F4,             # FUN_00b044f4(manager, index)
    "load_file": 0x2B51C0,              # FUN_002b51c0(loader, &handle, path, language, 0)
    "create_groups": 0xC0F474,          # FUN_00c0f474(gui, screen, first index, layout) -> groups
    "empty_name": 0xE06604,             # the empty name face_loader.s passes for a resource without one
    "layout_dti": 0x10E9058,            # the layout resource's type
    "ui_paths": 0xEFE17C,               # the quest list's GUI paths (+ 12 * 4: ui601's)
    "extra_layout_paths": 0xEFE1E8,     # the literal FUN_00c1017c loads at 0xC10430 (face_loader.s extra_layouts)
    "target_binder": 0x1085650,         # ui601's binder: panel00, panel01, target00
    # ui202's binder: ui202_tairyoku, the health bar (interface/hud/code_patch.HUD_REF)
    "health_binder": 0x1083EDC,
    # ui202's binder + 0x10: ui202_kireaji, the sharpness gauge's group, which FUN_00b9d0f0 places
    # (interface/world_sharpness/world_sharpness.c)
    "sharpness_binder": 0x1083EE8,
    # ui202's binder + 0x40: ui202_reload, then ui202_tamakazu30 and ui202_b_tama (interface/hud/scope_ammo.c)
    "reload_binder": 0x1083F18,
    # FUN_00ba2794(bullets, row, in the scope): shows the bullets or the row of numbers, FUN_00b8105c's last call
    "ammo_groups_show": 0xBA2794,
    "selector_binder": 0x1084870,       # ui205's binder: 5 groups first, the 4th the L bar
    "minimap_project": 0x6C40E0,        # FUN_006c40e0
    "minimap_area_zoom": 0x5A5F14,      # FUN_005a5f14(area, &zoom, offset): the zoomed area view's zoom and offset
    # the Everwood's fixed point of an area on its whole map: FUN_005a7bec(point, area) the monsters',
    # FUN_005a7ca0(point, area) the hunters' and their companions'
    "minimap_area_point": 0x5A7BEC,
    "minimap_area_hunter_point": 0x5A7CA0,
    "gui_popup_update": 0x5A805C,       # FUN_005a805c(): the GUI's per-frame update of its pop-up groups
    # equipment/mhgen/sound_number.s: FUN_0030d08c's `bhi` target (no sound path) and the instructions after its lookups
    "sound_skip": 0x30D740,
    "sound_bank_looked_up": 0x30D334,
    "sound_sf_looked_up": 0x30D3F4,
    # equipment/new_gear/new_weapons.s: the instruction after each stat lookup's replaced tail, melee then ranged, and
    # the ends of the upgrade, Insect Glaive
    # and sharpness lookups
    "weapon_back_m1": 0x2F2444, "weapon_back_m2": 0x2F3ED8, "weapon_back_m3": 0x2F78C4, "weapon_back_m4": 0x2F7B8C,
    "weapon_back_m5": 0x2F8AAC, "weapon_back_m6": 0x2F4634,
    "weapon_back_r1": 0x2F1758, "weapon_back_r2": 0x2F23E4, "weapon_back_r3": 0x2F3F4C, "weapon_back_r4": 0x2F43B8,
    "weapon_back_r5": 0x2F4480, "weapon_back_r6": 0x2F4564, "weapon_back_r8": 0x2F5DF0, "weapon_back_r9": 0x2F5EEC,
    "weapon_back_r10": 0x2F7880, "weapon_back_r11": 0x2F7BEC, "weapon_back_r12": 0x2F8AFC,
    "upgrade_lookup_done": 0x2F142C,    # FUN_002f1340: mov r0, r3; pop {r4, pc}
    "glaive_old_record": 0x2F4B0C,      # FUN_002f4ac0: the game's record of ids below 0x87
    "glaive_record_zero": 0x2F4B00,     # ... and its record 0
    "sharpness_lookup_done": 0x2F0FC8,  # FUN_002f0f34: pop {r4, r5, pc}
    # FUN_002f0f34(equipment, weapon): the weapon's sharpness, seven s16, where each colour ends (0 when it has none)
    "sharpness_ends": 0x2F0F34,
}

# The single-screen mode's blocks (interface/single_screen/executable/single_screen.py)
GAME_SYMBOLS |= {
    "gui_priority_resume": 0xAE63CC,    # FUN_00ae63c8(group, layer, priority): after its first instruction
    "gui_group_changed": 0xAE65B0,      # FUN_00ae65b0(group): +0x42 = 3, the revision bumped (after a change)
    "pad_update_body": 0x5B8284,        # FUN_005b8284(pad): the pad update's first call (0x694CE0)
    "prompt_owner": 0x109CDC8,          # ui006's owner: its ten groups, button kinds at +0x1F8, bound at +0x21F
    "prompt_binder_table": 0xDF9E8C,    # ui006's binder table (FUN_0058d75c): 12-byte entries, name hash first
    "creation_resume": 0xB74854,        # FUN_00B74748(scene, mode): after the goal target x load (hook 0xB74850)
    "creation_page_body": 0x22CEC4,     # FUN_0022cec4(owner, kind): the creation menu's page change (0x22CDB4)
    "gui_group_show": 0xAE53E0,         # FUN_00ae53e0(group, shown): shows or hides a GUI group (bit 0x400 of +0x44)
    "monster_hit_damage": 0x921F74,     # FUN_00921f74(uEnemy, region, total, flag): a hit's damage into the frame's
    "blast_damage": 0x9178E8,           # FUN_009178e8(uEnemy): a blast's damage into the region of the last blast hit
    "cursor_step": 0x5E70BC,            # FUN_005e70bc(cursor, count, pressed, prev, next): a cursor step
    "answer_cursor": 0x9E00AC,          # FUN_009e00ac(scene, &answer, pad, back, next, sound): a two-button cursor
    "creation_cursor": 0x22B96C,        # FUN_0022b96c(owner, mode, pad, cells, columns): the creation menu's cursor
}

# The name keyboard's virtual finger (interface/single_screen/executable/single_screen_keyboard.s)
GAME_SYMBOLS |= {
    "keyboard_pointer": 0x104DEB4,      # the variable holding the embedded software keyboard (sSoftwareKeyboard)
    "keyboard_input_resume": 0x66766C,  # FUN_0066762c (the keyboard's input manager): after the touch x read (0x667668)
    "gui_named_group": 0x66C854,        # FUN_0066c854(list, name): the entry of a layout's list with that 16-byte name
    "keyboard_look": 0x67977C,          # FUN_0067977c(control, mode): a keyboard control's look (0 pressed, 2 released)
    "keyboard_key_update": 0x679D54,    # FUN_00679d54(control): slot 0x18 of the vtable of the key-like controls (the
    #                                     keys, the buttons, the text area; not the mode tabs nor the arrows)
    "keyboard_tab_update": 0x670A40,    # FUN_00670a40(control): slot 0x18 of the mode tabs' class (one colour pane)
    "keyboard_arrow_update": 0x67381C,  # FUN_0067381c(control): slot 0x18 of the page and suggestion arrows' class
    "keyboard_area_update": 0x678724,   # FUN_00678724(control): slot 0x18 of the suggestion words' class
    "keyboard_anim_play": 0x678DC4,     # FUN_00678dc4(control, animation): starts a control's press animation
    "keyboard_anim_rewind": 0x66A124,   # FUN_0066a124(control, animation): rewinds it to the idle pose (null-safe)
}

# The Japanese keyboard beside MH4U's own (interface/japanese_text/keyboard.c)
GAME_SYMBOLS |= {
    "keyboard_page_for_mode": 0x3D3494, # FUN_003d3494(scene, mode): selects a page's tab and stores the mode
    "keyboard_tabs_build": 0x3D2154,    # uSwkbdFullKeyScene_build(scene): tabs and initial keys
    "keyboard_tab_panes": 0xE403F4,     # KeytopModeSelect hashes, four per tab: parent, picture, boundary, text
    "keyboard_menu_build": 0x425298,    # uSwkbdLanguageSelectScene_build(scene)
    "keyboard_menu_button": 0x42598C,   # language scene's widget callback (scene, control, event)
    "keyboard_menu_closed": 0x425800,   # uSwkbdLanguageSelectScene_closed(scene): load the chosen dictionary
    "keyboard_scene_pages": 0x3D3598,   # FUN_003d3598(scene): lists the signs' pages of the keyboard's region
    "keyboard_scene_find": 0x667B70,    # FUN_00667b70(scenes, kind): the keyboard's scene of a kind, or 0
    "keyboard_script_set": 0x670D60,    # FUN_00670d60(keys, script): the full keys' letters, hiragana or katakana
    "keyboard_accept_all": 0x6666B4,    # FUN_006666b4(text, keep): what is being composed goes into the text
    "keyboard_predict_again": 0x66BE88, # FUN_0066be88(words): asks for the words of the text again
    "keyboard_word_count": 0x640F90,    # nIWnn_IWnn_candidate_count(engine)
    "keyboard_word_text": 0x6410B0,     # nIWnn_IWnn_candidate_text(engine, out, index, bytes)
    "keyboard_word_select": 0x640F40,   # nIWnn_IWnn_select(engine, index, learn)
    "keyboard_dictionary_4u": 0x3AE194, # FUN_003ae194(keyboard, language): the dictionary's language (not in MH4G)
    "keyboard_dictionary_close": 0x63A798,  # FUN_0063a798(engine, number): a dictionary out of the predictor's memory
    "keyboard_label": 0x2D6560,         # FUN_002d6560(layout, message, pane, text, 0, 0): a message in a text pane
    "keyboard_parts_free": 0x3AE5B8,    # FUN_003ae5b8(keyboard): frees every part of the keyboard but its archives
    "keyboard_page_names": 0x10584BC,   # the messages FUN_003d3598 looks for: the signs' three, the accents' six
    "keyboard_grid_names": 0x107EC70,   # the messages of the signs' keys (FUN_0066cfc8): the same nine, six capitals
    "gui_node_find": 0xDE41CC,          # FUN_00de41cc(panes, hash): the pane of a group with a name's hash, or 0
    "keyboard_cell_names": 0x107EC28,   # the messages of the phone's keys: its seven pages, then what they write
    "keyboard_key_names": 0x107ECBC,    # the messages of the full keys, by page (FUN_00670e8c)
}

# MH4G's letters in and out of MH4U's memory (interface/japanese_text/letters.c)
GAME_SYMBOLS |= {
    "gui_font": 0xAF3CFC,               # FUN_00af3cfc(gui, slot): the font of a slot of the texts
    "gui_set_font": 0xAF3D08,           # FUN_00af3d08(gui, slot, font): changes it, letting the old one go
    "layout_font_dti": 0x10E90B8,       # rLayoutFont's DTI (the resource manager's class of a font)
    "layout_font_blank": 0x23E138,      # FUN_0023e138(font, code): the character drawn for those the font lacks
    "font_find_glyph": 0xCD7AD0,        # FUN_00cd7ad0(font, code): a character's record, or that one's
    "text_outline_count": 0xD03AD4,     # FUN_00d03ad4(style): the sprites a glyph has for its outline
    "layout_draw": 0xB047C4,            # FUN_00b047c4: uLayout's draw, slot 12 of its vtable
    "collision_frame_end": 0x198850,    # FUN_00198850(collision): the frame's call at 0xAF5364
    "movie_manager": 0x104DEC0,         # the variable holding sMovie (+0x14 the player in use)
    "movie_player_claim": 0x695A90,     # FUN_00695a90(movies, player): notes the player in use, when none was
    "heap_alloc_first_fit": 0x3A9438,   # FUN_003a9438: MtExHeapAllocator's allocation (slot 0x28), 0 without room
    "heap_alloc_last_fit": 0x3A883C,    # FUN_003a883c: the same from the heap's other end (slot 0x34)
    "svc_sleep_thread": 0x10D934,       # FUN_0010d934(low, high): svc 0x0A, in nanoseconds
}

# The World Map on the pad (interface/single_screen/executable/single_screen_world_map.s)
GAME_SYMBOLS |= {
    "lobby_scene": 0xEDBE90,            # the variable holding the lobby scene object (the town menu, the world map)
    "lobby_town_active": 0xA40520,      # FUN_00a40520(): the hub's touch menu is up (the hunter free, no queued event)
    "lobby_town_busy": 0xA09ED4,        # FUN_00a09ed4(scene): the touch menu's buttons but the first are locked
    "lobby_click": 0x30013C,            # FUN_0030013c(sound control, sound): the touch buttons' click (0x8D)
}

# The START menu's rows for the touch screen's buttons (interface/mod_settings/touch_rows.c): the rows' conditions, the
# panels' hit tests the hooks stand in for, and what the
# touch menu's first button and the hired hunters' Move to Hall do
GAME_SYMBOLS |= {
    "hunter_search_allowed": 0x2B45A4,  # FUN_002b45a4(game): Hunter Search may run (Solo): its button's light in slot 1
    "hunter_search_open": 0x296A28,     # FUN_00296a28(): Hunter Search's screen is up (touch bar + 0x54C not 0 or 7)
    "touch_bar_ready": 0x2A2C54,        # FUN_002a2c54(): the touch bar's buttons are lit (no busy state, no menu)
    "start_menu_busy": 0x5E716C,        # FUN_005e716c(): the START menu is open or closing
    "hit_rows": 0xD90538,               # FUN_00d90538(touch, ids, count): a list of rows' hit test (0x200 | row: a tap)
    "hit_cards": 0xD90B3C,              # FUN_00d90b3c(touch, ids, count): the same for cards
    "hub_menu_setup": 0xA2E76C,         # FUN_00a2e76c(scene): the hub's state 1 and the first button's close call it
    "hub_buttons_setup": 0xA4EF38,      # FUN_00a4ef38(scene): ... and then this one
    "info_card_close": 0x26DA70,        # FUN_0026da70(): a member's Player Info goes (Players' close, view 1)
    "info_equip_close": 0x5F6778,       # FUN_005f6778(): his equipment goes (view 2)
    "touch_flags_clear": 0x2A03B4,      # FUN_002a03b4(bits): clears bits of the touch bar's flags (Players' close: 4)
    "touch_flags_set": 0x29DF44,        # FUN_0029df44(bits): sets them (8: the hire panel touched; FUN_002c5470 wipes
                                        # the hunter's pad copy)
    "button_feedback": 0xBA1FE8,        # FUN_00ba1fe8(code, press, hold, group, 0): a touch button's feedback
    "lobby_move": 0xA12F20,             # FUN_00a12f20(scene, place, 0): Move to Hall's move (place 1)
    "lobby_sound": 0xAA6B3C,            # FUN_00aa6b3c(scene, cue): the hub's cue before it (1)
    "hunter_in_action": 0x2C5654,       # FUN_002c5654(hunter): with his status 1 or 3, greys Move to Hall
    "player_hunter": 0x109EB00,         # the variable holding the player's hunter (+0xE30 its status record)
}

# The players' box (interface/single_screen/executable/single_screen_players.c)
GAME_SYMBOLS |= {
    "members_refresh": 0xA6EEA0,        # FUN_00a6eea0(scene): fills the member list's four cards (hub state 0x14)
    "group_depth": 0x28BEAC,            # FUN_0028beac(group, 0xff): a group's shift for the touch bar (0xff: its place)
    "online_mode": 0x2B1040,            # FUN_002b1040(): the session's mode, 0 none, 1 local room, 2 online
}

# The touch-panel layout B in every quest (interface/single_screen/executable/single_screen_panels.c): the saved panel
# record and the quest HUD's runtime copy of it
GAME_SYMBOLS |= {
    "panel_record": 0xC1CC9C,           # FUN_00c1cc9c(save, index): the saved touch-panel record (16 bytes each from 0)
    "quest_panels": 0x1287A4,           # FUN_001287a4(): the quest HUD's runtime panel object (+0x7A: the six kinds)
}

# The town minimap in a Gathering Hall (interface/single_screen/executable/single_screen_minimap_hall.c): what the hub
# machine calls to show the map (its state 1) and to
# hide it (on the way to 0x12 and 0x14)
GAME_SYMBOLS |= {
    "lobby_stage": 0x2B5AD8,            # FUN_002b5ad8(game): the lobby stage's kind (game + 0x2F8A; halls 3, 5, 7, 10)
    "town_map_show": 0xA407F8,          # FUN_00a407f8(scene): the map's five groups shown (and placed for kind 2)
    "town_map_place": 0xA13270,         # FUN_00a13270(scene, kind): the stage's map picture and its marks
    "town_map_label": 0xA136C0,         # FUN_00a136c0(scene, kind): the place name's balloon (ui421) and its word
    "town_map_icons": 0x9DABB8,         # FUN_009dabb8(scene, kind): the facilities' icons on the map
    "town_map_hide": 0xAAB4DC,          # FUN_00aab4dc(scene): the five hidden, the marks' animation stopped, ui420's
    #                                     second group hidden
}

# The Arena's pad (interface/single_screen/executable/single_screen_arena.c): the select scene's two calls the block
# stands in for (FUN_00654850's weapon choice calls them in turn
# each frame)
GAME_SYMBOLS |= {
    "arena_touch_original": 0x65178C,   # FUN_0065178c(scene): the touch list's results (+0x1B44 / 48 / 4C)
    "arena_pad_original": 0x650C44,     # FUN_00650c44(scene): the pad of the mode shown
}

# The game GUI engine (interface/game_gui/game_gui_engine.c): the
# vtables that tell a unit of sUnit's lines is a GUI manager (the uLayout family; interface/game_gui/structs.py
# MANAGER_VTABLES)
GAME_SYMBOLS |= {
    "ulayout_vtable": 0xE6BB40,                 # uLayout (DTI 0x10E9118)
    "ulayout_monnyan_vtable": 0xE60E14,         # uLayoutMonnyan: the Meownster Hunters' trip
    "uswkbd_layout_vtable": 0xE5EF3C,           # uSwkbdLayout: the software keyboard, a manager per key row
    "ulayout_scheduler_vtable": 0xE61D68,       # uLayoutScheduler
    "ulyt_anime_scheduler_vtable": 0xE62AC0,    # uLytAnimeScheduler
    "ulyt_message_scheduler_vtable": 0xE63520,  # uLytMessageScheduler
}

# The cheats (cheats/cheats.s): the engine's timing update, and MtGX's draw object (the variable
# holds it; FUN_00bfbb0c builds it, +0x6BA8 is the display mode word its last argument sets, +0x6BA4 the twin the
# display setup tests bit by bit)
GAME_SYMBOLS |= {
    "frame_update": 0x644320,           # FUN_00644320(app): the engine's timing update, once per frame (frame limiter)
    "gx_main": 0x10572CC,               # the variable holding MtGX's draw object
    "gui_projection": 0xB70FC0,         # FUN_00b70fc0(matrix): the GUI's 2D projection from s0, s1 (aspect_stub.s)
    # FUN_00ba106c(icon, place): a minimap icon's place, its group's plus its pane's (aspect_stub.s aspect_icon)
    "minimap_icon_place": 0xBA106C,
    # FUN_002f8f34(table, hunter, stat, flag): a stat of the hunter's equipment (6: the weapon's attack); insta_kill.c
    "hunter_gear_stat": 0x2F8F34,
}

