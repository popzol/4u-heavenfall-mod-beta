"""Game symbols for ported monsters, interface and cheats (part 2)."""

GAME_SYMBOLS: dict[str, int] = {}

# The item wheel (interface/radial_menu/radial_stub.s, radial_wheel.c): the call the stub stands in for, and what the
# wheel asks of the game to use an item
GAME_SYMBOLS |= {
    # The wheel also uses timer_step, declared above (FUN_00b0709c), for the limit of an item waiting for the sheathe
    "item_mode_buttons": 0xB3D160,      # FUN_00b3d160(hunter): with action 11 (L held), A / Y / X set actions 12-15
    "item_slot": 0xB1093C,              # FUN_00b1093c(hunter, item id): the pouch slot of the first stack, or 0xFFFF
    "pouch_count": 0x5E588C,            # FUN_005e588c(item control, hunter, item id, 1): the quantity over the 46 slots
    "weapon_drawn": 0xB08520,           # FUN_00b08520(hunter): 1 when the weapon is drawn (p + 0x6F9)
    "item_usable": 0xB3D55C,            # FUN_00b3d55c(hunter, item id): the state and item rules (greys the HUD icons)
    "list_has": 0xB2ADFC,               # FUN_00b2adfc(hunter, group, action): the transition list holds the record
    "use_ready": 0xB08F94,              # FUN_00b08f94(hunter): the current list accepts an item (p + 0x6FA, p + 0x93F1)
    "item_control": 0xED2E40,           # the variable FUN_005e588c takes as its first argument
    "pad_raw_read": 0x5B8460,           # FUN_005b8460(pad object, pad + 0x2C, status): the raw words (+0x60 on), which
                                        # radial_pad_stub.s calls before the wheel takes ZR from them
}

# The wheel's picture (interface/radial_menu/radial_draw.c): an item's picture on a sprite (with its colour) and an
# item's name in a text pane
GAME_SYMBOLS |= {
    "item_icon": 0xC0DE18,              # FUN_00c0de18(any, sprite data + 0x10, item): the picture's cell (+0x20, +0x24)
                                        # and the four corners' colour (+0x30 to +0x3C) of that item
    "item_name": 0x5A86F8,              # FUN_005a86f8({group, pane}, item): the item's name in a text pane
}

# Item marks (interface/item_marks/item_marks_stub.s, item_marks.c): the item setters'
# third instructions (where their entry stubs go back to), the vertex builder each drawn sprite goes through, and the
# variable holding the quest result scene's object
GAME_SYMBOLS |= {
    "item_icon_body": 0xC0DE20,         # FUN_00c0de18, after its `stmdb sp!, {r4, r5, r6, lr}`: `cpy r4, r1`
    "item_icon_small_body": 0xC0E270,   # FUN_00c0e268, after the same: `cpy r4, r1`
    "sprite_vertices": 0xAE7098,        # FUN_00ae7098(sprite data + 0x10, context, state): its vertex record
    "result_scene_object": 0xEF32B4,    # the result scene (FUN_00accd24's first argument): + 4 the page, + 0x4A /
                                        # + 0x10A the cells of pages 1 and 2
    "group_set_texture": 0xAE5320,      # FUN_00ae5320(group, slot, texture): below the group's capacity (+ 0x44's low
                                        # byte), the old texture released, the new one stored and referenced
    "texture_dti": 0x10E75D0,           # rTexture's type, as rLayout's load (FUN_00aed0cc) asks sResource for one
}

# The wheel's Auto-Combine (interface/radial_menu/radial_craft.c): the four steps of the game's combining (START menu's
# Combine, the touch Combo List), the checks it makes
# and the recipe tables. It also uses pouch_count, item_slot, use_ready, sound_play and the variables item_control,
# sound_control and player_manager, declared above
GAME_SYMBOLS |= {
    "combine_roll": 0x64199C,           # FUN_0064199c(&qty, a, b, 0 the pouch, 0xFFFF, 0xFFFF): the chance, the rolls,
                                        # one of each ingredient spent; the result's id, or -1 (failed)
    "combine_lesson_note": 0xBA0F94,    # FUN_00ba0f94(result): the third practice quest told what was combined
    "combine_learn": 0x6422B4,          # FUN_006422b4(recipe): the recipe's learned bit (save data + 0x11E)
    "combine_find": 0x641D20,           # FUN_00641d20(a, b): the recipe of two items both flagged 0x20, or 0
    "combine_chance": 0x641F48,         # FUN_00641f48(recipe, 0 the pouch): the success chance the menu shows (skills,
                                        # Books of Combos), 0 to 100
    "pouch_add": 0xB6D4D4,              # FUN_00b6d4d4(hunter, item, quantity): the pouch's add (the ammo pouch first
                                        # for ammo and coatings): 0 new stack, 1 added, 2 capped, 3 at the limit, 5 no
                                        # slot
    "pouch_room": 0x5E59F4,             # FUN_005e59f4(item control, hunter, item, 1): its limit minus the stack, the
                                        # limit with no stack and a free slot, -1 with neither (0: at the limit)
    "hud_message": 0x5A9FD0,            # FUN_005a9fd0(message, item, quantity): a Dialog message with the item's name
    "local_hunter": 0xAF79A4,           # FUN_00af79a4(player manager): the hunter FUN_0064199c spends from, or 0
    "spend_ready": 0xB0861C,            # FUN_00b0861c(hunter): FUN_0064199c spends (p + 0, p + 0x93D4)
    "combine_index": 0xF2C212,          # the recipes by first ingredient (the smaller id), 68 of 4 bytes: the item
                                        # (u16), its recipes' count and first record (u8 each)
    "combine_records": 0xF2BCD2,        # 168 recipes of 8 bytes: the second ingredient and the result (u16 each), the
                                        # chance's and the quantity's index, the learned bit, the skills' flags (u8
                                        # each)
    "swap_dialog": 0x1083854,           # the "pouch full" dialog (FUN_00b8dac8 opens it): its u8 at +4 is set while
                                        # open
}

# The options a player changes during play (interface/mod_settings/mod_options.c, mod_options_stub.s): where each hook
# goes back to (the instruction after the one it replaced), the bloom pass's body, and the weapon classes' table
GAME_SYMBOLS |= {
    "bloom_body": 0x2BC25C,             # FUN_002bc258 after its first instruction (push {r4-r11, lr})
    "fov_reset_return": 0xBFF448,       # FUN_00bff28c after its two loads of the field of view
    "fov_other_return": 0xC06C8C,       # FUN_00c06a14 after its load of the field of view
    "net_waits_return": 0x533F44,       # FUN_00533e6c after `cmp r2, #120`
    "net_polls_a_return": 0x534B58,     # FUN_005348a8 after `mov r0, #10`
    "net_polls_b_return": 0x5356E0,     # FUN_00535480 after `mov r0, #10`
    "raw_a_return": 0x26E394,           # FUN_0026e33c after its load of the weapon classes' table
    "raw_b_return": 0x27336C,           # FUN_0027335c after its load of the table
    "camera_cap_return": 0xBFD170,      # FUN_00bfd028 after its load of the turn's cap (10.0)
    "camera_rest_return": 0xBFFF7C,     # FUN_00bfff70 after its load of the camera's resting distance (490.0)
    "camera_event_return": 0xC056E0,    # FUN_00c056d4 after its load of an event's zoom-out distance (630.0)
    "camera_state_return": 0xC00AA8,    # FUN_00c009ac after its load of the distance of a state of the hunter (300.0)
    "box_lines_return": 0x9EC8A8,       # FUN_009ec82c after its store of the box menu's count of lines
    "appearance_binds": 0xDFF050,       # FUN_005976a8's table of ui415's ten root groups (12 bytes each, hash first)
    "box_view_mode": 0xA8BB9C,          # FUN_00a8bb9c(scene, menu, mode): the item box's View Mode (START); 1: acted
    "box_view_mode_body": 0xA8BBA0,     # FUN_00a8bb9c after its first instruction (push {r0, r1, r2, r4-r11, lr})
    "facility_help_body": 0x298564,     # FUN_00298560 (the help line) after its first instruction (push {r4, r5})
    "keyboard_poll_body": 0x2B58EC,     # FUN_002b58e8 (the poll of the game's keyboard) after its first instruction
    # Urgent Co-op Clear (gameplay/urgent_coop/urgent_coop.py): FUN_00accd24's two ways from its branch past the clear
    "urgent_clear_continue": 0xACCF70,  # after the branch: the event quests' test, then the quest's clear
    "urgent_clear_skip": 0xACD118,      # the branch's target: past the clear
    "urgent_notices_continue": 0xAB2740,    # FUN_00ab262c after its branch on the same test: the notices and the grade
    "urgent_notices_skip": 0xAB4B18,    # the branch's target: the function's end
}

# The system keyboard (interface/system_keyboard/system_keyboard.c): the SDK's calls of a library applet, as the game
# makes them for the Circle Pad Pro's (FUN_00578ee0), and the eShop applet's static buffer (FUN_00476b68, its only user)
GAME_SYMBOLS |= {
    "apt_prepare_library_applet": 0x56F340,  # FUN_0056f340(applet): PrepareToStartLibraryApplet, retried while busy
    "apt_start_library_applet": 0x56EA78,    # FUN_0056ea78(applet, parameter, size, handle): StartLibraryApplet
    "apt_receive_parameter": 0x10AB9C,       # FUN_0010ab9c: waits for the applet's answer (its parameter)
    "svc_create_memory_block": 0x111864,     # FUN_00111864(&handle, address, size, own, other): svc 0x1E
    "memory_block_close": 0x47EFF4,          # FUN_0047eff4(block): closes the SDK's memory block
    "applet_wait_time": 0x1057558,           # u64: the wait FUN_00578ee0 hands FUN_0010ab9c
    "eshop_applet_buffer": 0x10FA000,        # the eShop applet's parameter (page 0) and shared memory (from 0x1000)
    "class_multipliers": 0xED24A0,      # the weapon classes' display multipliers, in percent (16 words)
}

# The START menu's Mod Settings (interface/mod_settings/mod_settings_stub.s, mod_settings.c; docs/interface/
# mod_settings.md): the game's list widgets and where the hooks go back to. It also uses pane_redraw, facility_help,
# sound_play, sound_control, game_main, gui_control, text_slot and text_common, declared elsewhere
GAME_SYMBOLS |= {
    "start_pick_sound": 0x5F746C,       # FUN_005f6c8c: the decide sound (sound in r5) of an action past its table
    "start_help_body": 0x60FC30,        # FUN_0060fc2c: after its first instruction
    "start_subscreen": 0x607910,        # FUN_00607910(menu): the frame of the game's sub-screens
    "start_list_ui": 0x108F608,         # the object binding the START menu's list widgets (ui020)
    "start_page_frame": 0x61611C,       # FUN_0061611c(menu): shows a page's frame, strips and texts for its rows (+0xC)
    "start_page_numbers": 0x608028,     # FUN_00608028(): the menu's "page/pages" in its title bar, from +0x10, +0x11
    "start_list_group": 0xD94358,       # FUN_00d94358(binder, group, shown): marks a widget group (+0x50, a bit each)
    "start_sublist_begin": 0x611B10,    # FUN_00611b10(): what the game's small lists do before opening
    "start_top_cursor": 0x6201DC,       # FUN_006201dc(shown): the page's cursor runs or stops
    "start_sublist_open": 0x5E87B4,     # FUN_005e87b4(action, rows): opens the small list beside the line of the action
    "start_sublist_text": 0x60FBC0,     # FUN_0060fbc0(row, 0, file, message): a row's text
    "start_sublist_cursor": 0x5E84F0,   # FUN_005e84f0(row): moves the cursor and steps its animation, once per frame
    "start_sublist_close": 0x5E86B0,    # FUN_005e86b0(): closes the small list and restores its colours
    "start_sublist_end": 0x60F220,      # FUN_0060f220(): after the small list closes
    "start_step": 0x5E70BC,             # FUN_005e70bc(value, count, keys, minus, plus): steps and wraps, move sound
    "start_help_show": 0x2A4260,        # FUN_002a4260(1, 0xB): shows the description's frame
    "gui_ref_next": 0xD03820,           # FUN_00d03820(&next, &ref): the pane ref after a text pane's
    "gui_anim_bind": 0x585094,          # FUN_00585094(&pane ref, animation, owner, 0): binds a cursor's animation
    "gui_anim_step": 0xAE1DDC,          # FUN_00ae1ddc(animation, s0 the frame's time)
    "start_pager_bind": 0x5EDCF4,       # FUN_005edcf4(x, y): binds the big lists' pager, a counted bind
    "start_pager_release": 0x5EDC88,    # FUN_005edc88(): ends one bind
    "start_pager_show": 0x5ED704,       # FUN_005ed704(page, pages, 0, 0, 1): one frame of "page/pages"; 1 page, nothing
    "start_pager_hide": 0x5EDCBC,       # FUN_005edcbc(): hides the pager's panes
    "text_set": 0xAE4EF0,               # FUN_00ae4ef0(pane, group, text, length, format): 0, 0 blanks a text pane
    "common_files": 0x109A080,          # the table of the common message files, by file number
    "lobby_files": 0x109A19C,           # the scene's message files' tables (FUN_005a8d6c fills it; the lobby's in a
                                        # town: E_makeshop at 6), as FUN_005a882c reads them
    "message_string": 0xCDFA80,         # FUN_00cdfa80(file's table, message): the string entry of its first node
    "start_pager_left": 0x5F1F00,       # FUN_005f1f00(): the pager's left arrow plays its animation
    "start_pager_right": 0x5F1F50,      # FUN_005f1f50(): the pager's right arrow plays its animation
    "item_icon_small": 0xC0E268,        # FUN_00c0e268(any, sprite data + 0x10, item): a list row's item picture
    "item_flags": 0x5E5964,             # FUN_005e5964(any, item, mask): the item record's flags in the mask
}

# The Caravan's quest girl (interface/quest_counter/executable/quest_counter.s)
GAME_SYMBOLS |= {
    "npc_talk": 0x9E29D8,               # FUN_009e29d8(scene, talk, table): starts an NPC's talk
}

# The area move watchdog (monsters/routes/area_move_watch.s): the engine's own crossing
# into the next area when a monster walks to an exit, the position of an entry point, the area change (mode in r1), and
# the end of the action
GAME_SYMBOLS |= {
    "area_cross": 0x930264,             # FUN_00930264(monster): at its exit, the next area's entry point, area changed
    "point_position": 0x936894,         # FUN_00936894(monster, area << 8 | position, out): its position in an area
    "change_area": 0x918A30,            # FUN_00918a30(monster, mode): mAreaNo = mNextArea, the move's state reset
    "action_end": 0x927730,             # FUN_00927730(monster, 0): the action is over (em+0x1DC = 1)
    "script_return": 0x918454,          # FUN_00918454(monster): returns from the script running (one frame popped)
}

# Great Maccao's calls that have an MH4U function of the same code (core/monsters/great_maccao/em085/pairs.py
# `mh4u_names`, the "same" and "like" rows): what
# `research/porting/gen_difftest.py --link-mh4u` links the C against. The XX address is in the comment; uCnsTinyChain is
# the chain of cloth-like joints (Gogmazios and Great Maccao have one: this+0xB788 in XX, em+0x7B00 in MH4U). Two rows
# are candidates in the pairs (XX -> Generations not verified): the last two of the group below
GAME_SYMBOLS |= {
    "tiny_chain_release": 0x2503C0,     # 0x2545F4: uCnsTinyChain's slot 16 (release)
    "tiny_chain_node": 0x31F724,        # 0x3FDF14: node n (this+0xA0)[n], 12 bytes
    "tiny_chain_set_resource": 0x32083C,    # 0x3FEE34: the chain's resource set (MH4U calls it at 0x9312A0)
    "tiny_chain_move": 0x320D38,        # 0x3FF318: slot 9 of its vtable
    "tiny_chain_set_flag_310": 0x32165C,    # 0x3FFC44: this+0x310 = 1
    "tiny_chain_construct": 0x3219D4,   # 0x3FFFB0: the constructor
    "tiny_chain_destruct": 0x321DA0,    # 0x400378: slot 0 of its vtable, the destructor
    "tiny_chain_update": 0xC28A80,      # 0xA20228: slot 24 of its vtable (MH4U calls it at 0x955EB0)
    "cns_chain_file_dti": 0x10E7830,    # 0xDAFEB8: rChain's DTI, the CTC files' class (MH4U loads one at 0x931274)
    "enemy_mgr_spawn_units": 0x68251C,  # 0x1C7568: (sEnemy, set id, id, variant, [sp] area, b, now, total, flags, c,
    # position, rotation): wakes up to min(now, total - alive) of the quest's waiting small monsters
    "model_set_motion_speed": 0xB06624,     # 0x1E38D0: (model, float speed) stored at +0x29C (XX +0x2A4)
    "enemy_ceiling_clamp": 0x9236FC,    # 0x8AF95C: (this, float margin): 1 when mPos.y was clamped under the ceiling
    "gen_area_ground": 0x6C2888,        # 0x894F98: Mizutsune's area_ground_4u (the same function; XX's is a thunk)
    "enemy_tuning_table18_entry": 0x92C850,     # 0x88F8B0: (this, i): &tuning->table[i], 16-byte entries (candidate)
    "enemy_base_release": 0x94CCDC,     # 0x8DCFBC: uEnemy's slot 16 (release), which his release calls (candidate)
    # Phase G2: the G rank test of his break thresholds. XX's quest_rank(*sQuest) is 0xAD9604; MH4U's gives the quest's
    # monster rank on *quest_manager_4u (1 low, 3 high, 5 G, 6 G apex)
    "quest_rank_4u": 0x69AE70,
}

# Maccao's calls whose MH4U function phase G2 linked (core/monsters/maccao/ems046/pairs.py ENGINE_PAIRS, the MH4U
# side of research/engine_pairs/engine_pairs.json: verified, but enemy_em5883_set_1 and enemy_homing_setup, candidates).
# The XX address is in the comment
GAME_SYMBOLS |= {
    "enemy_mgr_species_kind": 0x6834B4,     # 0x1C2FA0: (sEnemy, id, sub type) -> the species' kind
    "enemy_mgr_kind_record": 0x683590,      # 0x1C3084: (sEnemy, kind, variant) -> its 0x50-byte record, or 0
    "enemy_set_action_1": 0x91F744,         # 0x8AC0A4: setAction(st, no, 1, player) unless dead (state 11)
    "enemy_restart_flag_clear": 0x932EE4,   # 0x8BBD60: (this, 0): em+0x1DC = 0
    "enemy_fight_reset": 0x93A6B8,          # 0x8C2AE0 (Generations 0x8D38A4): (this, n), the fight level's reset
    "enemy_set_cancel_frames": 0x933DD0,    # Generations 0x8CD910: (this, a, b), the cancel frames
    "enemy_em5883_set_1": 0x922090,         # 0x8AEAE0: em+0x7984 = 1 once, and notice 3 to sEnemy
    "enemy_em5883_set_2": 0x9150FC,         # 0x8A3A78: em+0x7984 = 2 (none for the ids of rocks and objects)
    "enemy_em58e4_positive": 0x9239FC,      # 0x8AFDC8: em+0x7A34 > 0 (enemy_positive_58e4)
    "enemy_em588c_set": 0x91B0C8,           # 0x8A878C: (this, a, b) into em+0x79AF / 0x79B0 (XX's 4th: unread)
    "enemy_set_alpha": 0x90F7CC,            # 0x8A036C: (this, s0 target, s1 speed) into em+0x7E78, 0x7E7C, 0x7E74
    "enemy_homing_setup": 0x916BCC,         # 0x8A4F44: (this, kind, a, b, slot): homing target `slot`'s setup
    "enemy_flag_timer_start": 0x934498,     # 0x8BD12C: (this, n): hunter n's bit of em+0x290, timer em+0x354 + 4n
    "enemy_set_mode": 0x91B158,             # 0x8A8834: (this, mode): em+0x34C, entering 1 clears em+0x34B
    "game_random_4u": 0x2B568C,             # 0x2C8FCC's adapter: (sGameControl, stream) -> a random u16
    "gen_wake_manager": 0xF32004,           # 0xD2CAA0: sEnemy's pointer (monster_data_manager), enemy_gen.h's name
    # His leader's pack in MH4U (porting/sdk/pack.h)
    "enemy_is_live": 0x9124F0,              # (uEnemy): non-zero for a live monster, FUN_0068239c's test of sEnemy's 32
    "enemy_mgr_records": 0x10B04F0,         # sEnemy's 0x80 records of 0x80 bytes: the quest's monsters, waiting or not
    # Maccao online, MH4U's kind-5 path (core/monsters/maccao/ems046/online.c; maccao_port.md "Phase ON: online sync")
    "enemy_factory_4u": 0x690228,           # (factory, id, info, tag) -> the monster: FUN_0068dab8's call, info[2] kind
    "enemy_mgr_record_step": 0x68A268,      # (sEnemy, record): a record's frame (FUN_0068545c's driver hand-over first)
    "enemy_mgr_count_called": 0x68239C,     # (sEnemy, set id, area, flags, large): the alive a call counts (kind 3)
    "enemy_revive_wait": 0x91E218,          # (uEnemy): the wait in 12/0xFF after a death; its end em+0x798A by kind
    "enemy_mgr_record_end": 0x684574,       # (sEnemy, record, from a message): kind 3 back to waiting, kind 5 active
    "enemy_hit_linked": 0xB6FCA8,           # (hit, victim): 1 when the victim is the attacker's linked monster
                                            # (em+0x78E8), the victims' loop's test before a monster is hit ("Phase P2")
}

# The ported monsters' severed tail (gameplay/tail_fall/tail_fall.c):
# the cut piece's state machine and its angles-to-quaternion step, which slot 10 of the piece's class (FUN_00c2f9e8)
# calls, and the piece's record
GAME_SYMBOLS |= {
    "piece_step": 0xC2D364,             # FUN_00c2d364(piece, monster, flag): the cut piece's state machine
    "piece_angles": 0xB059F0,           # FUN_00b059f0(unit): the unit's quaternion (+0x50) from its angles (+0xD20)
    "piece_record": 0x94C45C,           # FUN_0094c45c(monster, flag): the piece's record in the monster's emd, or 0
}

# Holding A repeats it (gameplay/hold_a/hold_a.c): the hunter's item mode call, the quest
# result scene and the Wyporium's claim panel (hunter_is_local, above, tells the hunter this console plays)
GAME_SYMBOLS |= {
    "hunter_item_mode": 0xB28F54,       # FUN_00b28f54(hunter): item mode (L held), called by the hunter's input update
    "result_scene": 0xACCD24,           # FUN_00accd24(scene, ?, ?): the quest result scene, once per frame
    "claim_scene": 0x5E5CB8,            # FUN_005e5cb8(panel): the Wyporium's claim items panel, once per frame
}

# The cheats of the quest's timers and the minimap's skills (cheats/quest_timers/quest_timers_stub.s,
# cheats/map_skills/map_skills_stub.s): the code their hooks go on to with the cheat off
GAME_SYMBOLS |= {
    "rewards_countdown_body": 0xAB88F8,  # FUN_00ab88f4(scene), the result scene's countdown, past its first word
    "has_skill_entry": 0xD04F58,        # FUN_00d04f58(hunter, skill): `mov r0, r0`, then has_skill; the minimap's calls
}

# The cheat Send All to Box (cheats/send_all_box/send_all_box.c): the result scene's step of
# Send to Item Box, one slot at a time, which the cheat runs for every slot
GAME_SYMBOLS |= {
    "box_room": 0xC1DAF0,               # FUN_00c1daf0(save, save + SAVE_DATA): the item box's room left (for box_fits)
    "box_fits": 0xC20590,               # FUN_00c20590(save, item, save + 0x1BA, room): 0 the item does not fit
    "reward_special": 0xABFC3C,         # FUN_00abfc3c(scene, slot): an item with bit 0x10 of its record's byte 2
    "reward_taken": 0xAB8BF0,           # FUN_00ab8bf0(scene, item): the scene's note of an item sent or taken
    "rewards_empty": 0xAB4B64,          # FUN_00ab4b64(scene, 0 / 1): 1 when the hunter's page 1 / 2 has no reward left
    "item_table_word": 0xACD904,        # a literal of FUN_00accd24 holding the item table's address (repointed with it)
}

# The cheat Eat and Drink Faster (cheats/eat_fast/eat_fast.c): the speed an item's action starts
# with, which the drink's last branch goes to (has_skill and hunter_is_local are named above)
GAME_SYMBOLS |= {
    "item_speed": 0xB3CF18,             # FUN_00b3cf18(hunter, kind): the motion speed (+0x39C) an item starts with
}

# Select and Start follow the game's option START (gameplay/select_kick/select_kick.c): the SDK's Select-to-Start step,
# the settings byte reader and the Game Menu's object
GAME_SYMBOLS |= {
    "sdk_select_to_start": 0x571E58,    # FUN_00571e58(status): Select becomes Start in the 3DS pad status
    "hid_select_to_start": 0x571E4C,    # FUN_00571e4c(status): the same, held at +0 (the path without an extra pad)
    "game_setting": 0x2B02FC,           # FUN_002b02fc(settings, index): the settings byte `index`
    "start_menu": 0x108B9BC,            # the Game Menu's object (FUN_0012580c returns it)
}

# START skips a slain monster's death camera (gameplay/death_camera_skip/death_camera_skip.c)
GAME_SYMBOLS |= {
    "camera_play": 0xC03D70,            # FUN_00c03d70(manager, slot, n): one frame of an event camera, 0 when over
}

# Screen Shake (gameplay/screen_shake/screen_shake.c, mod_options_stub.s gate_shake_*)
GAME_SYMBOLS |= {
    "shake_request_body": 0xBFE9E0,     # FUN_00bfe9dc (every shake's request) after its first instruction, push {r4-r8}
    "camera_timer_step": 0xC00E0C,      # FUN_00c00e0c(camera, clock): a clock of the camera's (frame, next, length,
    #                                     rate, flags) one frame on
    "track_sample_number": 0xAE9BD8,    # FUN_00ae9bd8(state; s0 frame): a track of single numbers at the frame, in s0
}

# Astalos' MH4U engine calls whose function is the same code (phase G2n; the comment
# holds the MH XX address; each pair is a verified row of em081/pairs.py, engine_pairs.json, and the bytes the test of
# tests/monsters/astalos/test_astalos_pairs.py reads)
GAME_SYMBOLS |= {
    "enemy_set_action_kept": 0x92B178,  # 0x8B3820: (this, act_st, act_no): the set action unless mActSt is 0xB
    # 0x8A4840: (this, v): em+0x180 += v x unit_delta, then em+0x1C7 = 1 (em+0x5C, 0x1B9 in XX)
    "enemy_height_step": 0x915D7C,
    # 0x8A6E38: (this): layer 1's weight 0 and the floats em+0x394.. zeroed (em+0x308.. in XX)
    "enemy_clear_em_308": 0x918F28,
    # 0x89A65C: (model, joint, m[16]): the joint record's quaternion from the matrix, +0x58 (+0x60 in XX)
    "model_joint_set_mtx": 0xB05754,
    "enemy_move_turned_land": 0x9165A4,  # 0x8A4AFC: (this, s0): enemy_move_by_rate_turned, then enemy_ground_landed
    # 0x8A6DA0: (this, target, step): em+0x394 toward target by step x unit_delta, clamped to -1..1
    "enemy_approach_f308": 0x918E80,
    "enemy_play_motion_layered": 0x919058,  # 0x8A6F0C: a motion on layer 0 and layer 1 (engine_pairs.json)
    "enemy_motion_no_is": 0x91B250,  # 0x8A8898: (this, no): the motion number is `no`
    "enemy_em4c1_set_2": 0x91B268,  # 0x8A88B0: (this): the byte em+0x539 = 2 (em+0x4C1 in XX)
    # 0x8B673C: (this, max, min, speed): the distance to the homing point / speed, clamped
    "enemy_homing_frames_clamped": 0x92E440,
    # 0x8B68A4: (this, flags): re-picks the route point by his facing every n calls
    "enemy_pick_route_point_by_yaw": 0x92E530,
    # 0x8BD78C: (this, step, offset, point): 1 when facing the point plus offset, after turning
    "enemy_turn_to_point": 0x934AC8,
    # 0x8BF178: (this, motion+, motion-, f, sign): layer 1's motion by em+0x394
    "enemy_play_layer1_motion_by_f308": 0x935FF0,
    "enemy_homing_run_start": 0x938780,  # 0x8C0B4C: (this, rec): plays the record's motion and saves mPos
    # 0x8C0BF8: (this, rec, r2): runs toward the homing point, its layer motions blended
    "enemy_homing_run_step": 0x93886C,
    # 0x8C2E68: (this, fixed, out[4], kind, ...): the position to home on by the homing kind
    "enemy_homing_target_pos": 0x93AAB4,
    # 0x8C5E28: (this, now): stops the quake when the homing hunter 0 is the local player
    "enemy_camera_quake_stop": 0x93E590,
    "enemy_set_timer_310": 0x9427FC,  # 0x8CB244: (this, n, f): layer 1's weight 0, then em+0x39C = n
    # 0x8CD098: a vector turned by his joint's delta (0x936960) added to his position
    "enemy_move_by_turned_vector": 0x94461C,
    # 0x8D1024: (this): the factor em+0x404 = 1.0 and a second factor = 1.0 (em+0x7908)
    "enemy_reset_factors": 0x947258,
    # 0x8DE50C: (this, s16 angle, step, clamp): angle + step x unit_delta, kept within -0x3F49..0x4000
    "enemy_angle_add_scaled_clamp": 0x94D73C,
    "enemy_set_draw_ofs_scaled": 0x94E358,  # 0x8DE7E0: (this, v): draw offset (em+0xD10) = v x enemy_size_ratio, w = 0
    # 0x8E58E0: (this, step): mPos.y toward the homing point's y by step, or onto it when closer
    "enemy_approach_homing_y": 0x955A94,
    # two names of an address already named above or by Valstrax's phase G2e
    "mt_powf": 0xD13E38,                        # 0xAFC3B8: math_powf_4u's address, the name his C and the table use
    "em081_move_turned_ground": 0x91B468,       # 0x8A8EDC: enemy_move_turned_at's address (D14's second name: it
                                                # returns the ground clamp's result, the dive tests it)
    # the shells' bases 14 and 15 (effect_player/gen_symbols.py PENDING_4U's three found here: the same instructions)
    "mt_atanf": 0xD1302C,                       # 0xAFAAE8: atanf (s0), XX's blocks in the same order, same constants
    "random_init": 0xB72354,                    # 0x9924F4: (generator, seed): the xorshift's four words, 100 steps;
                                                # XX's instructions with two registers swapped
    "random_next": 0xB723EC,                    # 0x9924B8: (generator): its next 32 bits, the same fifteen words
    # an adapter's callee (stage_area_position, 0x895240: em081.h)
    "stage_area_position_4u": 0x6C3AF8,         # (sStage, area, out[4]): the area's x, y, z (s16 at sStage+0x166 + 24 x
                                                # the area number) as floats; the adapter sets out[3] = 0
    # phase G2e (em081/engine_4u.c): a joint's matrix his slots call directly, and the line check's callee
    "festachar_joint_matrix": 0xB052EC,         # 0x1E32B0: (out, model, joint) the joint's 4x4 matrix from its record's
                                                # quaternion and translation; XX's adds a warning call, MH4U's records
                                                # are 0xA8 bytes (XX 0xA0)
    "collision_line_4u": 0x2B9CD4,              # 0x2CF17C: (sCollision, this, from, to, area, out, normal, record, b),
                                                # s0 the radius; XX's two virtual calls on `this` are direct uEnemy
                                                # calls (0x911D34, 0x91DFC0); its Rathian calls it at 0x6D6034
}

# Nargacuga's MH4U engine calls (phase G2e; the comment holds the MH XX address; each
# is a verified row of nargacuga/em037/pairs.py, read in both games by phase B1)
GAME_SYMBOLS |= {
    "enemy_fight_point_add": 0x933B30,  # 0x8BC884: (this, points) toward his rage (Boltreaver's name)
    "enemy_set_em59ac": 0x94C57C,       # 0x8D94CC: (this, v) the word em+0x7E6C = v (em+0x5998 in XX)
    # 0x8B6140 / 0x8B6668: (this, st, no) st 10 and no one of nine reactions (0x1F, 0x23 ... 0x85) / the nine after them
    "enemy_is_reaction_a": 0x92D71C,
    "enemy_is_reaction_b": 0x92E37C,
    # 0x8DD018 (uFestaEnemy's slot 9, its two Festa core records and time left out): uEnemy's slot 9, the unit's move
    "enemy_base_slot_9": 0x94CD6C,
    # an adapter's callee (xx_area_pos_test, 0x895574: em037/engine_4u.c)
    "area_zone_test_4u": 0x6C5878,      # (sStage, area, pos, zone out, kind out): pos in one of the area's zone
                                        # cylinders (sStage+0x34C + 4 x area) of an active kind (sStage+0x14)
}

# Lagiacrus' MH4U engine calls (phase G2e; the comment holds the MH XX address; each is
# a row of lagiacrus/em046/pairs.py or names_d3.py, read in both games)
GAME_SYMBOLS |= {
    # 0x8AEEC4: (this, rate) mPos += mRate and mRateG times the unit's delta, mRate += mRateG times it, then falls into
    # the landing test (0x922B68: mPos.y clamped to the ground em+0x624; XX em+0x58C)
    "enemy_move_accel_land": 0x922AE8,
    # 0x8B8730: (this, n, absolute) the angle from his yaw to homing point n, folded when absolute
    "enemy_homing_point_yaw_diff": 0x930830,
    "enemy_stay_times_load": 0x932F54,  # 0x8BBFC4: (this) the area's stay times from the species' data
    "enemy_area_move_timer": 0x93EF30,  # 0x8C6D48: (this) the area move's timer em+0x1FC: 720, 2700 or 3600 frames
    # 0x8CBEBC: (this, action) uEnemy's slot 94 (XX 279): may he take the action a network message asks for (the same
    # jump table of 0x6A actions)
    "enemy_slot237": 0x9431F4,
}

# The C-stick turns the camera analogically (gameplay/modern_camera/modern_camera.c)
GAME_SYMBOLS |= {
    "target_monster": 0xBFEADC,         # FUN_00bfeadc(camera): the Target Cam's monster, the n-th large one of
                                        # sMhCamera + 0xED5 (0 none)
    "hunter_update": 0xB17260,          # FUN_00b17260(hunter): the hunter's update (sPlayer's loop FUN_00af9188 calls
                                        # it, then FUN_00b1cdf0, the hunter's input step)
    "camera_turn_by_input": 0xBFD028,   # FUN_00bfd028(camera, input, flags): sMhCamera::turnByInput, the turn by
    #                                     the camera's buttons; 0xFF no button, 0 the pitch turned, 1 the yaw
    "is_gunner": 0xD04DD4,              # FUN_00d04dd4(hunter, kind): the weapon is a bowgun (kind 0), ranged (1), the
    #                                     Bow (2)
    "aim_speed": 0xB3FE50,              # FUN_00b3fe50(hunter, kind): the Aim Speed option's factor (a float in s0) for
    #                                     the scope (0), over the shoulder (1), the Bow (2)
    "camera_zoom": 0xC00038,            # FUN_00c00038(camera, &zooming, &zoom): the scope's zoom, 0 to 1 (the widest)
    "aim_pitch_view": 0xB1EA04,         # FUN_00b1ea04(hunter, pitch, up, down): the aim's pitch angle (weapon work +
    #                                     0x50E) from its pitch steps; up, down (s0, s1) the degrees of 100 steps
}

# Scene skip (gameplay/scene_skip/scene_skip.c): the two scheduler classes' update, which
# plays an event scene's clock (frame += delta x speed)
GAME_SYMBOLS |= {
    "scheduler_update": 0x1D7B14,       # FUN_001d7b14(unit): uScheduler's update (vtable slot 9)
    "mh_scheduler_update": 0x2D2CD8,    # FUN_002d2cd8(unit): uMhScheduler's update
}

# START does what the touch screen's Skip does (gameplay/intro_skip/intro_skip.c): the
# touch menu bar, its Skip button's handler, the skip checks and calls the handler makes; the calls that stop a
# skipped cutscene's music and sounds
GAME_SYMBOLS |= {
    "touch_bar": 0x109A350,             # the touch menu bar's object (ui002; + 0xCF which skip its Skip button makes)
    "touch_bar_button": 0x292EA4,       # FUN_00292ea4(position, button, kind): a bar button's frame (kind 7, 8, 9, 0xB)
    "event_control": 0xFB5EDC,          # the variable holding the event player (cutscenes)
    "event_skip_offered": 0x1A1CB8,     # FUN_001a1cb8(event): a cutscene plays and the player may skip it
    "event_skip": 0x1A2D4C,             # FUN_001a2d4c(event): asks the event player to skip (70 frames or more left)
    "camera_skip_offered": 0xD0CCB4,    # FUN_00d0ccb4(sCamera): an event camera the player may skip plays
    "camera_skip": 0xBFD3F0,            # FUN_00bfd3f0(sCamera): ends it
    "cutscene_sound_stop": 0x30CB5C,    # FUN_0030cb5c(sound control): a skipped event's sound: fades the event
    #                                     players' streams out (by their records), stops the sounds
    "event_sound_end": 0x30CD10,        # FUN_0030cd10(sound control): the sound control's part of an event's end
    "sound_fade_out": 0xBCAC00,         # FUN_00bcac00(driver, queue, request, set, fade, 0): fades a stream out
}

# The split title's RomFS (install/title/split_romfs.c, split_romfs_stub.s): the SDK's pieces of a RomFS mount, as the
# update's FUN_00108930 mounts `patch:`, the running title's id, and
# nn::fs::FileStream::TryInitialize
GAME_SYMBOLS |= {
    "fs_mount_rom": 0x108930,           # FUN_00108930(max_files, max_dirs): mounts `rom:` once (the update: `patch:`)
    "svc_get_process_info": 0x1091D8,   # FUN_001091d8(&out, process, type): svc 0x2B, the 64-bit answer in *out
    "fs_open_file_directly": 0x10DB9C,  # FUN_0010db9c(&session, &handle, 0, archive, its path's type, path, size, the
    #                                     file path's type, path, size, flags, attributes): FS:OpenFileDirectly
    "fs_user_session": 0x1057D98,       # the FS:USER session's handle (FUN_0010b974 and FUN_0010d9ac pass its address)
    "svc_close_handle": 0x11185C,       # FUN_0011185c(handle): svc 0x23
    "romfs_work_size": 0x10B974,        # FUN_0010b974(max_files, max_dirs, use_cache, path): a RomFS mount's buffer
    "memory_clear": 0x10B91C,           # FUN_0010b91c(address, size): zeroes
    "romfs_archive_open": 0x10D9AC,     # FUN_0010d9ac(&archive, max_files, max_dirs, buffer, size, use_cache, path)
    "fs_register_mount": 0x10BC10,      # FUN_0010bc10(name, archive, 0, 0): a drive in the SDK's 32 mounts, <0 if taken
    "default_allocator": 0x10BDC88,     # the variable holding the SDK's default allocator (+0x20 allocate, +0x38 free)
    "file_stream_open_body": 0x10BAFC,  # nn::fs::FileStream::TryInitialize (FUN_0010baf8) after its first instruction
    "fs_is_not_found": 0xDC0AD8,        # FUN_00dc0ad8(result): an FS "not found" (module 17, descriptions 100-179)
}

# The Hunting Horn's songs (interface/horn_songs/horn_songs.c): the
# tables the equipment menu's list (FUN_00277e68) and the notes' match (FUN_00cbab58) read, and the HUD's note pictures
GAME_SYMBOLS |= {
    "horn_song_notes": 0xF31E3A,        # u8[75][4]: each song's notes, newest first, 0 none (FUN_00cbab58)
    "horn_note_triplets": 0xF31DA4,     # u8[50][3]: a horn's three notes by its note set (work +0x16C; FUN_00cbd81c)
    "horn_song_names": 0xED256A,        # u8[75]: a song's name index (FUN_00277e68 at 0x278120)
    "horn_name_messages": 0xED2858,     # u32[]: a name index's message of the Menu file (common file 3)
    "hud_note_cells": 0xB90EFC,         # u8[9]: a note's cell in the HUD's picture (FUN_00b8f58c's literal)
    "horn_song_effects": 0x100C44C,     # u8[75]: a song's effect (FUN_00b29140); the effects' durations just before
}

# The Smithy's weapon tree (interface/weapon_tree/weapon_tree.c): the class's
# readers, the forge's status view and its way back, and the place of FUN_009ad59c its entry's hook returns to
GAME_SYMBOLS |= {
    "weapon_count": 0x2F457C,           # FUN_002f457c(equipment, type): the ids of an equipment type
    "weapon_stats": 0x2F4694,           # FUN_002f4694(equipment, type, id): a weapon's stat record
    "weapon_melee": 0x2F2170,           # FUN_002f2170(equipment, type): not 0 for a melee class
    "upgrade_record": 0x2F1340,         # FUN_002f1340(equipment, type, id): 24 bytes, record 0 past the table
    "glaive_record": 0x2F4AC0,          # FUN_002f4ac0(equipment, id): the Insect Glaive's, 12 bytes
    "create_recipe": 0x2F210C,          # FUN_002f210c(equipment, 1, index): a weapon create recipe, type 0xFF ends
    "recipe_state": 0x9BE7BC,           # FUN_009be7bc(obj, type, recipe, mode): 0x10 not listed; 8, 4, 2 in mode 0
    "gear_flag": 0xC1FE40,              # FUN_00c1fe40(save, type, id, array): 0 had once, 1 seen, 2 new
    "box_slots": 0xC1E804,              # FUN_00c1e804(unused, save data): the equipment box's slots
    "class_icon": 0xC0E8EC,             # FUN_00c0e8ec(gui, type): a weapon type's 24 px shape (byte table 0xFB8110)
    "icon24_draw": 0xC117D8,            # FUN_00c117d8(gui, pane + 0x10, shape, &rgba): 24 px cells from v 208
    "rarity_colour": 0xC0E170,          # FUN_00c0e170(&rgba, gui, rarity index): the rarity's colour
    "forge_row_show": 0xA38488,         # FUN_00a38488(obj, st): the forge list's row into the status view
    "status_draw": 0x9F95C0,            # FUN_009f95c0(obj, view, 1, 1): the stats panels, materials and page
    "panels_hide": 0x283290,            # FUN_00283290(): hides the two stats panels and the model's frame
    "materials_groups": 0x108A800,      # u32[10]: ui402's groups, the materials box (FUN_009e5734 hides them)
    "forge_menu_close": 0x9E6BE4,       # FUN_009e6be4(obj): the forge's way back to the class menu
    "gui_anim_end": 0x2ED7A4,           # FUN_002ed7a4(animation): ends the lobby GUI's animation
    "lobby_gui_anim": 0x108B40C,        # that animation, which the forge's entry starts
    "forge_join": 0x9ADC1C,             # FUN_009ad59c: the forge's entry, after the class is stored
    # buying
    "forge_price": 0x2F77F0,            # FUN_002f77f0(equipment, type, id): the forge's price (weapons: x 1.5)
    "gear_new_clear": 0xC23604,       # FUN_00c23604(save, type, id, 2): the "new" bit off
    "stacks_free": 0xC23B24,            # FUN_00c23b24(save, stacks, slots): how many of the item box's slots are empty
    "equip_is_ranged": 0x2F2150,        # FUN_002f2150(equipment, type): 1 for a Gunner's weapon
    "box_add": 0xC243A8,                # FUN_00c243a8(save, data, type, id): the new piece's box slot, 0xFFFF full
    "forge_tally": 0xC1E618,            # FUN_00c1e618(save, ref): the statistics of a piece made
    "view_kind": 0xA140A8,              # FUN_00a140a8(obj, view, kind): the status view's kind (2 compare)
    "forge_tabs": 0xA6DAE4,             # FUN_00a6dae4(obj, st, shown): the forge's tabs
    "status_reset": 0x9FF2D0,           # FUN_009ff2d0(obj, st, 1): the tabs and the status view as at the entry
    "lobby_anim_step": 0x2ED840,        # FUN_002ed840(animation, step): the lobby GUI's animation (1 a window)
    "box_view": 0xA740EC,               # FUN_00a740ec(obj, slot % 100, slot / 100): the box at a slot
    "box_hide": 0xA980C4,               # FUN_00a980c4(obj): the box hidden
    "panels_bind": 0x27FC9C,            # FUN_0027fc9c(): binds the two stats panels
    "panels_release": 0x27FF58,         # FUN_0027ff58(): releases them
    "wear_new": 0x9FF3EC,               # FUN_009ff3ec(obj): wears the box slot at obj + 0xB958
    "smithy_cue": 0x9BC944,             # FUN_009bc944(obj, cue): 0x65 after a piece is worn
    "box_count_show": 0xA8C1B8,         # FUN_00a8c1b8(obj, count): the box's count
    "box_used": 0xC1AE68,               # FUN_00c1ae68(save, data): the box's pieces
    "money_panel": 0xA90190,            # FUN_00a90190(obj, shown)
    "upgrade_apply": 0xC25824,          # FUN_00c25824(save, data, slot, ref): the box slot becomes ref (glaives: id)
    "hunter_refresh": 0xB0AAEC,         # FUN_00b0aaec(save, hunter, data, 1): the hunter's gear read again
    "slot_worn": 0xC1AD38,              # FUN_00c1ad38(save, data, slot): not 0 when the slot is worn
    "customized": 0x2F3E84,             # FUN_002f3e84(equipment, ref): a customized piece (strengthened, not upgraded)
    "deco_count": 0x2F2CAC,             # FUN_002f2cac(equipment, ref): the piece's decorations
    "deco_ids": 0x2F2260,               # FUN_002f2260(equipment, ref, u16 out[3], 1)
    "deco_record": 0x2F0EBC,            # FUN_002f0ebc(equipment, decoration): its record, the item at + 0
    # entered from Upgrade (FUN_009bdb58, the Smithy's state 8: "Research" 4)
    "upgrade_list": 0xA02048,           # FUN_00a02048(obj, box ref, children, prices): a box weapon's upgrades
    "upgrade_listed": 0x9BDC74,         # FUN_009bdb58: after that call (its result tested)
    "upgrade_shown": 0x9BDD5C,          # FUN_009bdb58: the box hidden and the panels bound when st[1] is not 0
    "box_menu": 0xAA1B60,               # FUN_00aa1b60(obj, *(u8 *)(obj + 0xD3F4)): the box shown again
    # the views X goes round (FUN_009ca7e8's X and its sub-state 0 every frame: "Views")
    "model_open": 0x9EDCEC,             # FUN_009edcec(obj, ref, 2): the try-on view's model, the preview shown
    "model_input": 0xA272B0,            # FUN_00a272b0(obj): the model frame's touch (its L / R into the pad)
    "model_camera": 0x9FC74C,           # FUN_009fc74c(obj, st, 2): turns (stick) and zooms (L / R) in view 3
    "model_ready": 0xA64E9C,            # FUN_00a64e9c(obj, model): 1 once its parts are loaded (or no model)
    "model_wear": 0xB0AF84,             # FUN_00b0af84(model, ref, 1): a weapon on the model
    "weapon_look": 0x2F98B4,            # FUN_002f98b4(equipment, ref, ...): the hunter's weapon look byte
    "gear_armor": 0x2F1020,             # FUN_002f1020(equipment, type): 0 for a weapon
    # L / R on the forge's list (FUN_009ca7e8's sub-state 0): the status view's page
    "pager_step": 0x5ED674,             # FUN_005ed674(value, count, input, back bit, next bit, sound, &way): a wrap
    "pager_left": 0x26F3F4,             # FUN_0026f3f4(): the page mark's L arrow pressed
    "pager_right": 0x271334,            # FUN_00271334(): its R arrow
}
# The new map numbers' stage class and stack tables (maps/new_map_stage.c): map 4's allocation, constructor and vtable
# words, the stage's loaders and the game's MtString routines
# (the stage object is `stage_4u`, above)
GAME_SYMBOLS |= {
    "mt_allocator": 0x10560F8,          # the variable holding the allocator (+0x20 allocate, +0x38 free) of MtStrings
    "empty_string": 0xE087B0,           # the "" the stage paths' builders use for a missing name
    "stage_dir_format": 0xE08878,       # "m%02dd"
    "stage_area_format": 0xE087E4,      # "m%02da%02dd"
    "stage_scene_format": 0x6C3F20,     # "stage\%s\%s\sdl\%s-a%02d" (a literal of FUN_006c3d78)
    "stage_class_new": 0x656560,        # FUN_00656560(size, align): map 4's class operator new (DTI 0x108234C)
    "stage_class_ctor": 0x656514,       # FUN_00656514(object): map 4's constructor (bytes 4-7 zero, its vtable)
    "stage_class_delete": 0x656538,     # FUN_00656538: map 4's deleting destructor (vtable +4)
    "stage_class_word_3": 0xD0785C,     # map 4's vtable +0xC
    "stage_class_word_4": 0xB722A4,     # map 4's vtable +0x10
    "stage_class_get_dti": 0xCFD070,    # map 4's vtable +0x14 (getDTI)
    "stage_class_nop_8": 0xB73E18,      # vtable +0x20 (`bx lr`)
    "stage_class_nop_9": 0xB73E20,      # vtable +0x24 (`bx lr`)
    "stage_init_records": 0x6C2AC8,     # FUN_006c2ac8(stage, width, records, count): the whole map's records (+0x1C)
    "stage_breakable": 0x6C2D4C,        # FUN_006c2d4c(stage, map, area, k): the `-kNN` scheduler
    "stage_scene": 0x6C38FC,            # FUN_006c38fc(stage, slot, &path, 0, 1): the area scene of slot 2..12
    "string_format": 0xB7305C,          # FUN_00b7305c(&MtString, format, ...): a new MtString from a format
    "string_release_ref": 0x110940,     # FUN_00110940(MtString): one reference less, the count left
}

