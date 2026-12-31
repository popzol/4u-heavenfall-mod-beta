"""Game executable function and data symbols (core engine, UI, equipment, gameplay, Felynes)."""

# Game functions the sources call by name (addresses in the update's executable).
GAME_SYMBOLS = {
    "clear_bss": 0x100024,        # called first by the executable's entry (0x100000)
    "heap_table": 0xF2BB44,       # FUN_0010612c's nine heaps (0x18 bytes: name, index, flags, size; memory_boot.c)
    "panel_update": 0xB94854,     # FUN_00b94854, target camera panel update
    "group_show": 0xAE53E0,       # FUN_00ae53e0(group, visible)
    "group_show_body": 0xAE53E4,  # its second instruction (face_show.s runs the first itself)
    "gui_group_order": 0xAE63C8,  # FUN_00ae63c8(group, layer, priority): bits 27-31 and 19-26 of +0x18, then marked
    "pane_redraw": 0xAE6BCC,
    "gui_draw_group": 0xAE6D24,      # uLayout::draw calls this with group, context and state
    "group_draw_walk": 0xAE56A4,     # gui_draw_group's pane walk (group, context, state, first pane)
    "node_children": 0xDE4030,    # FUN_00de4030(list, parent): up to 8 child nodes of a pane node, count at +0x20
    "trade_row_dim": 0xA7CB7C,    # FUN_00a7cb7c(obj, row): a ui407 list's grey row, its icon's brightness 0.65
    "gx_frame_wait": 0xBF5FEC,    # FUN_00bf5fec(gx): the frame's wait for the GPU, then the buffers' swap
    "new_profile": 0xC25B50,        # FUN_00c25b50(save, profile), last call of the character creation
    "set_story_flag": 0xC1B0E8,     # FUN_00c1b0e8(save, id)
    "set_quest_cleared": 0xC1F170,  # FUN_00c1f170(save, quest id)
    "free_box_slot": 0xC25918,      # FUN_00c25918(save): first free equipment box slot, or 0xFFFF
    "mark_obtained": 0xC1E274,      # FUN_00c1e274(save, equipment record, 0)
    "box_piece": 0xC22860,          # read the selected equipment slot at the polisher
    "box_piece_wear": 0xC1E064,     # change an equipped box index, reporting a change of weapon class
    "worn_slot_clear": 0xA5B80C,    # remove one worn armor piece
    "felyne_box_piece": 0xC217A0,   # Palico storage reader, also used by writers
    "armor_ref_allows": 0x2F4C18,  # armor flags include the requested gender and weapon class
    "deco_slot_count": 0x2F5C0C,   # decoration slots on an equipment reference
    "felyne_sets_check": 0xC23930,  # title, after the hunter set check
    "felyne_refresh_gear": 0xC225AC,  # refresh a Palico's worn pieces from its indices
    "equip_from_box": 0xC1B26C,     # FUN_00c1b26c(save, save + 0x5C, 0): worn pieces from their box indices
    "event_seen": 0x1A01B8,       # FUN_001a01b8(event object, event id): non-zero if already seen
    "area_number": 0x69DBF0,      # FUN_0069dbf0(stage, area): the area number scripts see (the Everwood's own)
    "weak_request": 0x93E0AC,     # FUN_0093e0ac(monster, area): ask to go to `area` when weak
    "follow_request": 0x942358,   # FUN_00942358(monster, area, ...): ask to follow a monster or go to `area`
    "enemy_data": 0x688854,       # FUN_00688854(manager, species, variant): its loaded emd, 8 bytes in (routes +0x30)
    "map_rows": 0x68CBC4,         # FUN_0068cbc4(manager, route list, map): the map's row pointers, or 0
    "map_sound_field": 0x30E738,  # FUN_0030e6b0's branch for the field maps' sound bank (`mNN\snd_mNNd`)
    "map_sound_village": 0x30E75C,  # its branch for the villages' (`v%02d`, map - 22)
    "map_jingle_play": 0x2FA914,  # FUN_002fa778's quest-start case of maps 7, 11-13: `bgm_st` 0x0A, player 0
    "map_jingle_none": 0x2FA938,  # its default: no map piece (r5 = -1)
    "map_area_counts": 0xE087B4,  # u8 per map id: its areas (the row pointers of each route list)
    "message_update": 0x5A9310,   # FUN_005a9310(pressed, ?, out, manual): the conversation windows' text
    "motion_speed": 0xB06624,     # FUN_00b06624(hunter, speed in s0): the hunter model's motion speed
    "has_skill": 0xD04F5C,        # FUN_00d04f5c(hunter, skill): non-zero if the hunter has that skill active
    # Bubbleblight (gameplay/bubbleblight/bubbleblight.s; gameplay/bubbleblight/bubbleblight.py)
    "hit_resume": 0xBE9624,       # FUN_00be8dfc's instruction after the load of the hit's status words (0xBE9620)
    "status_apply": 0xB37FE0,     # FUN_00b37fe0(hunter): the hit's statuses; its result is non-zero if one took
    "timer_step": 0xB0709C,       # FUN_00b0709c(hunter, &timer): timer -= the frame delta; 1 when it is <= 0
    "binds_clear": 0xB3CA18,      # FUN_00b3ca18(hunter, 0): the binds' end, one of the steps that remove every buff
    "hunter_init": 0xB0C034,      # FUN_00b0c034(hunter): the constructor's reset of the hunter's fields
    "cure_all_body": 0xB15D50,    # FUN_00b15d4c's second instruction (the cure-all: Nulberry; the hook runs the first)
    "attack_buff": 0xB6AEB4,      # FUN_00b6aeb4(hunter, 1, bonus): the attack bonus (pw+0x276), as the Might Seed's
    "buff_duration": 0xB3B2D8,    # FUN_00b3b2d8(hunter, duration in s0) -> s0: the skills' scaling of an item's time
    "heal": 0xB24580,             # FUN_00b24580(hunter, health, 0): heals, with the food skills' scaling
    "status_icon_resume": 0xB8A5D0,  # FUN_00b8a524: after the cell hook of bubble_icon.s (0xB8A5CC, a strb)
    "hunter_masks": 0xB31630,     # FUN_00b31630(hunter) -> the mask pw + 0x800 (the party list's type 2 entries)
    # Bubbleblight online (gameplay/bubbleblight/bubble_online.c)
    "blight_edges": 0xB3B124,     # FUN_00b3b124(hunter): FUN_00b6c56c's step before the status word's end effects
    # FUN_00c07424(manager, index): the effect manager's word +0x1F8 + 4 * index zeroed, its count byte +0x1F4 lowered
    # (the effect class's destructor's call; gameplay/bubbleblight/effect_slot.c)
    "effect_slot_clear": 0xC07424,
    # Bubbleblight's look and sound (gameplay/bubbleblight/bubble_fx.s): the path FUN_00b3f560 takes for the
    # waterblight's effect
    "effect_request_init": 0xC0CA90,  # FUN_00c0ca90(request): the 0x68-byte effect request with its defaults
    "effect_send": 0xC088D8,      # FUN_00c088d8(*0x10572A4, request) -> effect: makes the effect and attaches it
    "rate_gate": 0xC093F0,        # FUN_00c093f0(s0 now, s1 before, s2 period, s3 phase): 1 when the period was crossed
    "hunter_sound": 0xB15C94,     # FUN_00b15c94(hunter, request id, 0): a sound request of the hunter's bank
    # The lobby's facility menu (lyt\lobby\ui401) and the Smithy.
    "facility_menu_set": 0xA1EA8C,   # FUN_00a1ea8c(obj, menu, row, bright lines)
    "menu_cursor_init": 0x9BC954,    # FUN_009bc954(obj, cursor, count, rows, disabled, a / v / h sounds)
    "menu_cursor_update": 0x9BC9B4,  # FUN_009bc9b4(obj, cursor, 0): 1 A, 2 B
    "facility_pressed": 0x9AC3A4,    # FUN_009ac3a4(obj, GUI bits): pressed this frame
    "facility_dirs": 0x9B3830,       # FUN_009b3830(obj): every GUI bit pressed or repeating (pad + 0x348 | 0x35C)
    "facility_help": 0x298560,       # FUN_00298560(kind, file, message): the help line
    "sound_play": 0x31294C,          # FUN_0031294c(*0xFCCD6C, sound)
    "smithy_done": 0x9AE280,         # the end of the Smithy's per-frame state switch
    "gui_sprite": 0xA397F4,          # FUN_00a397f4(obj, group hash, pane hash, visible): shows / hides a sprite
    "gui_null": 0xA39138,            # FUN_00a39138(obj, group hash, pane hash, visible): shows / hides a null
    "gui_text_ref": 0xC0EFA8,        # FUN_00c0efa8(*0x1057534, &(group hash, 0), &(pane hash, 0)): a text's ref
    "preview_rotate": 0xAABB8C,      # FUN_00aabb8c(obj, preview hunter): turns it with the stick (held 0x400 / 0x800)
    "preview_stick": 0x9AD458,       # FUN_009ad458(obj): the stick's bits (pad + 0x350), 0 while a window is open
    "preview_touch": 0xA272B0,       # FUN_00a272b0(obj): the frame's touch buttons; Zoom adds L / R to pad + 0x340
    "camera_controls": 0xC05990,     # FUN_00c05990(sCamera, buttons, stick): zoom (L / R) and move bits
    "camera_control_set": 0xC056C4,  # FUN_00c056c4(sCamera, bits): sCamera + 0x166D, read by the preview camera
    "text_slot": 0x5A99A8,           # FUN_005a99a8(slot, UTF-16 string, characters): a number node 100 shows slot 0
    "icon_colour": 0xC0E170,         # FUN_00c0e170(&colour, *0x1057534, kind 0-9)
    "text_common": 0x5A9164,         # FUN_005a9164(pane ref, common file, message)
    "text_lobby": 0x5A882C,          # FUN_005a882c(pane ref, lobby file, message)
    "text_show": 0xAE7618,           # FUN_00ae7618(text pane, visible)
    # Hunters' models, the Smithy's preview and the save (layered equipment).
    "armor_model": 0x2F4258,         # FUN_002f4258(equipment, record, gender, fallback): an armor piece's model
    "weapon_model": 0x2F0FD4,        # FUN_002f0fd4(equipment, record): a weapon's model
    "mem_copy": 0x10ED68,            # FUN_0010ed68(dst, src, size)
    "make_record": 0x2F2AA4,         # FUN_002f2aa4(equipment, out, type, id): an equipment record
    "hunter_equip": 0xB0AB90,        # FUN_00b0ab90(hunter, record): a lobby hunter puts an armor piece on
    "hunter_weapon": 0xB0AF84,       # FUN_00b0af84(hunter, record, 1): ... and a weapon
    "hunter_load": 0x65FCA8,         # FUN_0065fca8(0x109D8C4, hunter): requests the models that changed
    "hunter_setup": 0xB099AC,        # FUN_00b099ac(hunter, info): a hunter's status from a player info
    "part_dye": 0xB0A978,            # FUN_00b0a978(hunter, ref, model): a part model's colour, from the real piece
    "model_colour": 0xB05AE4,        # FUN_00b05ae4(model, &rgba, group): a colour on the model's materials of a group
    "hunter_dyes": 0xB0B6CC,         # FUN_00b0b6cc(hunter): FUN_00b0a978 on the five parts
    "preview_start": 0x9EDCEC,       # FUN_009edcec(obj, record, mode): the Smithy's preview (1 armor, 2 weapon)
    "preview_ready": 0xA64E9C,       # FUN_00a64e9c(obj, hunter): every part of the hunter loaded
    "preview_frame_close": 0x59F680,  # FUN_0059f680(obj + 0x104E8)
    "viewport_close": 0xC00EC8,      # FUN_00c00ec8(*0x105729C)
    "save_copy_out": 0xC2789C,       # FUN_00c2789c(save, buffer, 0x12600): save data -> the file's buffer
    "file_checksum": 0x2ABCAC,       # FUN_002abcac(files, buffer, size, write): the save file's checksum
    # The forge-style screens: the forge's
    # materials box and money box, its yes / no window, the hammer scene, payment and the GUI's panes by hash; all in
    # the runs of the base games and the update (eur_base, usa_base, usa_update)
    "materials_box": 0x9F6C10,       # FUN_009f6c10(obj): the materials box (rows at *(obj + 0xB8FC))
    "forge_hide": 0xA1C640,          # FUN_00a1c640(obj): hides the Smithy's panels (ui407, ui402, ui034, the money box)
    "model_frame": 0x2727C8,         # FUN_002727c8(): shows ui034's model frame with its L, R and stick words
    "money_write": 0xA52860,         # FUN_00a52860(obj, money, 1): writes the sum in the money box
    "money_number": 0xC0DA68,        # FUN_00c0da68(gui, text ref, n): "<n>z" in the text, as the money box writes it
    "money_show": 0xA5D424,          # FUN_00a5d424(obj, shown, 0): shows / hides the money box (obj + 0xA010)
    "window_open": 0x2921CC,         # FUN_002921cc(kind, slot, 4[, 1]): the yes / no window of the Smithy (ui006)
    "window_update": 0x2A2414,       # FUN_002a2414(): draws the window every frame
    "window_close": 0x29E5BC,        # FUN_0029e5bc(3, 0)
    "window_answer": 0xA66E60,       # FUN_00a66e60(obj, &answer, input, 0xFFFF): 1 yes, 2 no
    "window_input": 0xAA6480,        # FUN_00aa6480(obj): the window's input
    "hammer_scene": 0x9D61E4,        # FUN_009d61e4(scene, kind): the forging scene (3 when the weapon is a hammer)
    "hammer_scene_busy": 0x9BF778,   # FUN_009bf778(scene): not 0 once the scene has ended
    "hammer_kind": 0xA92AF0,         # FUN_00a92af0(obj): 0 or not, picks the scene's kind
    "money_add": 0xC27764,           # FUN_00c27764(save, amount): the player's zenny (negative pays)
    "item_take": 0xAAB06C,           # FUN_00aab06c(obj, item, quantity): takes the box first, then the pouch
    "item_count": 0xC21B18,          # FUN_00c21b18(save, item): the pouch and the box together
    "item_seen": 0xC1BEF8,           # FUN_00c1bef8(save, data, item): the item has been obtained once
    # The Wyporium's Rare Materials Exchange (gameplay/wyporium/rare_exchange.c): the trade
    # list's drawing and number columns, the box's room, the give, and the places of the Wyporium's FUN_009b6d84 its
    # hooks return to
    "trade_draw": 0x9E2B20,          # FUN_009e2b20(obj, what): 9 the list's groups, 10 its rows, 0xB the item panel
    "trade_hide": 0xA8C1FC,          # FUN_00a8c1fc(obj, which): 0 hides every group of the trade list (ui407, ui402)
    "trade_row_number": 0xA72A80,          # FUN_00a72a80(obj, row, value, kind, money): the row's number column
    "trade_text_colour": 0xAE0F24,         # FUN_00ae0f24(text ref, &rgba)
    "trade_icon_hide": 0xD942D4,         # FUN_00d942d4(sprite ref, shown)
    "item_room": 0xA02C60,           # FUN_00a02c60(_, item, place): room left for it (place non-zero: the item box)
    "item_give": 0xC1EA50,           # FUN_00c1ea50(save, item, quantity, lobby + 0xA3D4): into the item box
    "trade_buttons": 0xA51A24,       # FUN_00a51a24(obj, layout, flags): the bottom buttons (2 list, 4 confirm, 9 done)
    "item_box_close": 0xA981C4,      # FUN_00a981c4(obj): closes the item box viewer the done step opened
    "wyporium_menu_a": 0x9EB38C,     # FUN_009eb38c(obj, cursor, 0): the menu's cursor, 1 on A on a bright line
    "wyporium_cursor_init": 0x9C99CC,   # FUN_009c99cc(obj, cursor, config, 0, line): a cursor from its configuration
    "wyporium_tail": 0x9B7A38,       # FUN_009b6d84: the end of the state switch (state changes, the old state's cases)
    "wyporium_menu": 0x9B729C,       # the menu and its help written for the line highlighted
    "wyporium_chain": 0x9B7018,      # the help chain by line, after its first compare
    "wyporium_leave": 0x9B7B80,      # the new state's cases, after the old state's
    "icon_draw": 0xC118F4,           # FUN_00c118f4(*0x1057534, pane + 0x10, icon, &colour)
    # The item box's Armor Pigment
    "palette_colour": 0xC0E3C8,      # FUN_00c0e3c8(&rgba, gui, i): colour i of the 12 of the pigment's palette
    "sprite_texture": 0xAE5254,      # FUN_00ae5254(ref): the texture a sprite draws (0 if none)
    "texel_colour": 0xD0D76C,        # FUN_00d0d76c(&rgba, gui, texture, xy): a texel of a texture the game can read
    "sub_view_open": 0xC042EC,       # FUN_00c042ec(sCamera, target, &rect, &clear, layer, priority): opens a sub-view
    "smithy_panel": 0x296248,        # FUN_00296248(obj, shown, 0)
    "smithy_panel_b": 0x29E484,      # FUN_0029e484(obj, shown)
    "smithy_panel_c": 0xA8E230,      # FUN_00a8e230(obj, shown)
    "group_sprite_ref": 0xAE5B2C,    # FUN_00ae5b2c(ref, group, key): a sprite of a group
    "group_text_ref": 0xAE5D34,      # FUN_00ae5d34(ref, group, key): a text of a group
    "group_null_ref": 0xAE5AE4,      # FUN_00ae5ae4(ref, group, key): a null of a group
    "group_find": 0xB045A8,          # FUN_00b045a8(*(gui + 0x100), key): the index of a group by name hash
    "group_at": 0xB048F0,            # FUN_00b048f0(*(gui + 0x100), index): that group
    # The monster engine, for the Alatreon port (core/monsters/porting/sdk/enemy_4u.h)
    "fatalis_construct": 0x89F12C,    # the Fatalis family's constructor (ids 77, 78, 79, 117)
    "fatalis_vtable": 0xE69CA4,       # ... its vtable
    "zinogre_construct": 0x8599E8,    # Zinogre's family's constructor (ids 48, 49, 114; Mizutsune's host, spec.ZINOGRE)
    "deviljho_construct": 0x818650,   # Deviljho's family's constructor (ids 42, 43, 113; Glavenus' host, spec.DEVILJHO)
    "gypceros_construct": 0x703364,   # Gypceros' family's constructor (ids 9, 10; Great Maccao's host, spec.GYPCEROS)
    "jaggi_construct": 0x8660B8,      # Jaggi's constructor (id 56 alone; Maccao's host, spec.JAGGI)
    "seregios_construct": 0x8B65B4,   # Seregios' family's constructor (ids 88, 122; Valstrax's host, spec.SEREGIOS)
    "rathian_construct": 0x6EC8D4,    # Rathian's family's constructor (ids 1-6; Astalos' host, spec.RATHIAN)
    "uenemy_vtable": 0xE6B058,
    "uEnemy_construct": 0x955FF4,
    "enemy_set_status": 0x9167EC,
    "enemy_play_motion": 0x9190C4,
    "enemy_motion_ended": 0xB05DF4,
    "model_motion_list_set": 0x95997C,  # FUN_0095997c(model, list, n): uModel's list slot n (motion_places.c)
    # ... the functions Alatreon's decompiled code calls (sdk/em_api.h)
    "anim_find": 0xCFBA14,
    "part_play_anim": 0x636B64,
    "enemy_parts_changed": 0x1A64C0,
    "enemy_part": 0x1A4814,
    "enemy_break_level": 0x94741C,
    "enemy_bits_test": 0x936418,
    "enemy_bits_5893": 0x938620,
    "enemy_act_script": 0x9197C0,
    "enemy_fight_reset": 0x93A6B8,      # (this, n): the fight level's reset (XX 0x8C2AE0, Gen 0x8D38A4)
    "enemy_set_action_0_7": 0x911AD0,
    "enemy_set_float_5c": 0x916140,
    "enemy_data_float_10": 0x93E7B4,
    "enemy_em5915_set_1": 0x930790,
    "enemy_play_motion_blend2": 0x945DB0,
    "enemy_is_angry": 0x954E48,
    "enemy_flags_set": 0x922F9C,
    "enemy_flags_clear": 0x92E87C,
    "enemy_record_start_4u": 0x94E39C,
    "enemy_motion_set": 0x94F440,
    "enemy_motion_play": 0x94E350,
    "enemy_motion_at": 0x91AB1C,
    "enemy_motion_speed": 0x922C78,
    "enemy_base_speed": 0x93D8A8,
    "enemy_rise": 0x92E9D4,
    "enemy_neutral_again_3": 0x94DCBC,
    "enemy_neutral_again_6": 0x9559A8,
    "enemy_rate_clear": 0x916260,
    "enemy_move_by_rate": 0x955478,
    "enemy_next_action": 0x94EF9C,
    "angle_sin": 0x568BF0,
    "angle_cos": 0x568BB8,
    "enemy_set_record2": 0x933144,
    "enemy_set_record2_0": 0x914DFC,
    "enemy_owner_request_4u": 0x93457C,
    "enemy_turn_start": 0x92DC88,
    "enemy_turn_step": 0x92DD04,
    "enemy_turn_table_start": 0x911C44,
    "enemy_turn_table_step": 0x92F720,
    "enemy_rates_clear": 0x91B3F4,
    "enemy_move_by_rate_turned": 0x91150C,
    "enemy_face_homing": 0x91DB84,
    "enemy_fall_start": 0x93CDA8,
    "enemy_fall_step": 0x93CE98,
    "enemy_climb_start": 0x938F10,
    "enemy_climb_step": 0x938FA4,
    "enemy_on_ground": 0x91ADB4,
    "enemy_motion_curve": 0x922288,
    "enemy_turn_over_frames": 0x9175A8,
    "angle_of": 0x568C8C,
    "enemy_scale": 0x911CB4,
    "enemy_no_cancel": 0x922CD8,
    "enemy_no_damage_motion": 0x93C6C8,
    "enemy_attack_end": 0x90F934,
    "enemy_update_target": 0x92D0D4,
    "enemy_point_around": 0x934F7C,
    "enemy_size_ratio": 0x923FC8,
    "enemy_motion_index": 0x90F994,
    "enemy_rate_accelerate": 0x9110C8,
    "enemy_move_turned_at": 0x91B468,
    "enemy_joint_pos": 0x93093C,
    "enemy_is_action": 0x94D788,
    "enemy_motion_at_1": 0x93906C,
    "enemy_part_record_alt": 0x93415C,
    "enemy_part_record_reset": 0x936EA8,
    "enemy_joint_effect_4u": 0x910C6C,
    "enemy_parts_any": 0x91A884,
    "enemy_destruct": 0x956180,       # uEnemy's destructor
    "enemy_class_dti": 0x10B8770,     # uEnemy's DTI (his own class is built on uEnemy's vtable)
    "dti_allocator": 0x1076CC,
    "unit_init": 0x627D14,            # cUnit's constructor (MH Generations 0x879140)
    "unit_fini": 0x627DA0,            # its destructor, empty (0x8791D0)
    "mt_vec_ctor": 0x1001F5,          # the runtime's array constructor, Thumb (0x2EF8E8)
    "mt_vec_dtor": 0x1013E5,          # and destructor, Thumb (0x2F5D80)
    "game_main": 0x1057194,           # the variable holding the main object
    # A new monster id (core/monsters/porting/new_id.c)
    "factory_fail": 0x69144C,          # FUN_00690228's failing default: no object
    "quest_monster_flags": 0x6A74F8,   # FUN_006a74f8(quest, u8 flags[124]): the quest's monsters
    "enemy_data_load": 0x6894B8,       # FUN_006894b8(manager, id, variant): loads its etd/emd
    "monster_data_manager": 0xF32004,  # the variable holding sEnemy: the monsters' data, the spawn requests
    # The packs' loader (monsters/porting/pack_loader.c; 4, and "As
    # built: P2 loader"): nn::fs::FileStream (the stream {file | bit 0, u64 position, u64 size}), the game's panic and
    # a monster's resource set
    "file_stream_open": 0x10BAF8,      # FUN_0010baf8(stream, const u16 *path, mode 1): TryInitialize; <0 failure; the
    #                                    split title hooks its entry (file_stream_open_body)
    "file_stream_size": 0xCEED70,      # FUN_00ceed70(stream, u64 *size): <0 failure
    "file_stream_read": 0x47BFB4,      # FUN_0047bfb4(stream, s32 *read, buffer, size): until size or 0; <0 failure
    "file_stream_close": 0x10BBF8,     # FUN_0010bbf8(stream word 0 & ~1): the file's slot 12 (Finalize is inline)
    "game_panic": 0x10B3C8,            # FUN_0010b3c8(state, format, ...): the text, its handler, *0 = 0xDEADBEEF
    "game_panic_state": 0x10BD2D0,     # the panic's state its callers pass (the literal loaded at 0x693580)
    "enemy_resource_set_load": 0x682CC8,   # FUN_00682cc8(manager, set, id): reads em_resources[id] (its one call:
    #                                        FUN_0068fd94 at 0x68FE20)
    # New quests (gameplay/quests/quest_unlock.s)
    "quest_cleared": 0xC21FE0,         # FUN_00c21fe0(save, quest id): non-zero if cleared
    # The Dalamadur Heart (gameplay/ultimate/heart.py)
    "item_box_count": 0xC21C10,        # FUN_00c21c10(save, item): how many the item box holds (at most 999)
    "quest_result_is": 0x6B4014,       # FUN_006b4014(quest manager, kind): non-zero if the quest's result is that kind
                                       # (1: a clear, the test the rewards' boxes make)
    "quest_no_box_rewards": 0x69AEF8,  # FUN_0069aef8(quest manager): 1 for a quest without box rewards (+0xAD64 bit 30)
    "town_frame_next": 0x9ECBF8,       # FUN_009ecbf8(town): the call at 0x9D9440 in the town's per-frame update
    "result_rewards_build": 0xAB8C70,  # FUN_00ab8c70(result scene): builds the rewards pages' cells (0xACD45C calls it)
    "pouch_room_resume": 0xC21F28,     # FUN_00c21f24 (the town pouch's room for an item), after its first instruction
    "quest_pouch_room_resume": 0x5E59FC,   # FUN_005e59f4 (the quest pouch's room), after its second instruction
    "story_flag": 0xC1C278,            # FUN_00c1c278(save, flag): non-zero if the story flag is set (layered ranks)
    "quest_available_body": 0xA15B64,  # FUN_00a15b60's second instruction (the hook runs the first)
    # The save's cleared bits past 512 (gameplay/quests/quest_bits.s): after each hooked `add rA, rA, #0x3F4`
    "quest_bit_set_resume": 0xC1F1BC,     # FUN_00c1f170 (sets a quest's bit), after 0xC1F1B8
    "quest_bit_count_resume": 0xC21EA8,   # FUN_00c21e24 (counts the cleared quests), after 0xC21EA4
    "quest_bit_read_resume": 0xC22050,    # FUN_00c21fe0 (quest_cleared), after 0xC2204C
    # The save's Felyne marks past the window (equipment/new_gear/felyne_marks.s): after each hooked `add` of the id
    # and the base, and each function's way out with no mark
    "felyne_mark_get_resume": 0xC1E9C4,   # FUN_00c1e998(save, type, id, array): a mark, after 0xC1E9C0
    "felyne_mark_get_none": 0xC1EA44,     # its mov r0, #0; bx lr
    "felyne_mark_set_resume": 0xC1FB04,   # FUN_00c1fadc(save, type, id, array): sets a mark, after 0xC1FB00
    "felyne_mark_set_none": 0xC1FB48,     # its bx lr
    "felyne_mark_clear_resume": 0xC22704,  # FUN_00c226dc(save, type, id, array): clears a mark, after 0xC22700
    "felyne_mark_clear_none": 0xC22748,   # its bx lr
    "felyne_mark_had_resume": 0xC2359C,   # FUN_00c23500(save, data, entry): a piece into the box, after 0xC23598
    "felyne_mark_had_none": 0xC235CC,     # its pop {r4, r5, pc}
    # Monster phases (gameplay/monster_phases/monster_phases.s)
    "monster_theme": 0x30E16C,         # FUN_0030e16c(manager, monster id, u8 *queue, u32 *request)
    "music_play": 0x309D5C,            # FUN_00309d5c(manager, player, state, queue, [request, instance, force])
    "quest_music_start": 0x301BF8,     # FUN_00301bf8(manager): the sound manager's reset at a quest's start
    # The hunt probe (research/probes/asm/hunt_log.s)
    "music_update": 0x308744,          # FUN_00308744(manager): the music state machine, once a frame
    "music_stop": 0x3069E8,            # FUN_003069e8: stops a player
    "rage_recompute": 0x922D1C,        # FUN_00922d1c(monster): rage / Frenzy multipliers
    # New hunter equipment (equipment/new_gear/new_recipes.s)
    "recipe_body": 0x2F2110,           # FUN_002f210c's second instruction (the hook runs the first, cmp r1, #0)
}

# Alatreon's shells in MH4U (core/monsters/porting/sdk/enemy_4u.h): MH4U
# builds uShell<n> from a record (shell_create_4u); the species call each record's wrapper.
GAME_SYMBOLS |= {
    # A Felyne's gear (equipment/layered/felyne_looks.c)
    "felyne_model_weapon": 0x2F6C98,    # FUN_002f6c98(equipment, id): a weapon's model number
    "felyne_model_armor": 0x2F5F24,     # FUN_002f5f24(equipment, type: 0 body, 1 head, id)
    "felyne_model_body": 0x2F6C20,      # FUN_002f6c20(equipment, 0, id, gender): id 0 the base's body
    "felyne_model_pair": 0x2F1438,      # FUN_002f1438(equipment, [kind, 0, id])
    "felyne_model_pair_body": 0x2F1FA8,  # FUN_002f1fa8(equipment, [kind, 0, id], gender)
    "felyne_suit": 0x2F8930,            # FUN_002f8930(equipment, pair): a body that is a whole suit
    "felyne_head_case": 0x2F8A34,       # FUN_002f8a34(equipment, pair): the helm that opens and closes
    "felyne_effect": 0x69998C,          # FUN_0069998c(manager, actor, model, pair): a piece's effect by its real id
    "felyne_quest_effect": 0x699D5C,    # FUN_00699d5c(manager, actor, model, pair): the same in a quest
    "felyne_quest_effect_resume": 0x699D60,   # its second instruction (felyne_joints.s)
    "felyne_scene_effect": 0x6997C4,    # FUN_006997c4(manager, model, pair, record): the same in a cutscene
    "felyne_scene_joints": 0x69A484,    # FUN_0069a484(manager, actor, pair, record): a suit's joints in a cutscene
    "felyne_main_record": 0xC2065C,     # FUN_00c2065c(save): the main cat's record
    "felyne_card_record": 0xC21EE0,     # FUN_00c21ee0(save, i): the board's cat i (below its room, hired), or 0
    "felyne_second_record": 0x697028,   # FUN_00697028(): the second cat's record, or 0
    "felyne_main_active": 0xA2D8D4,     # FUN_00a2d8d4(): the main cat may go on quests
    # A Felyne weapon's place on its back (equipment/mhgen/felyne_hang.c): FUN_00696120's four records
    "felyne_hang_places": 0x10B5300,    # .bss, a vec4 position each (0xD1F5D8 fills it)
    "felyne_hang_angles": 0xFB83A0,     # three u32 angles each
    # The quest cats' loader (FUN_0069a688's; felyne_hang.c, felyne_quest_carry): +0x24 + 4 i cat i, +0x64 + 0x5c i
    # + 4 part cat i's model of each part
    "felyne_cat_loader": 0xFB8328,
    # A Felyne's coat on an MH XX piece's skin patch (equipment/mhgen/felyne_coat.c)
    "felyne_lobby_colour": 0x6973D0,    # FUN_006973d0(manager, actor, part, colour): a lobby cat's colouring
    "felyne_quest_colour": 0x972E78,    # FUN_00972e78(cat): a quest cat's colouring
    "material_texture": 0xCFB540,       # FUN_00cfb540(material, name): the texture object of a texture parameter
    "material_set_texture": 0x636A5C,   # FUN_00636a5c(material, name, texture): sets it (references, GPU word)
    "model_materials_changed": 0x1A64C0,   # FUN_001a64c0(model): drops its cached display lists
    "felyne_actor_update": 0xA3725C,    # FUN_00a3725c(obj, actor, record): a live cat takes a record's gear
    "felyne_town_actor": 0xA5E49C,      # FUN_00a5e49c(obj, 0): the main cat in the area, or 0
    "felyne_second_actor": 0x9FD784,    # FUN_009fd784(obj): the second cat in the area, or 0
    "felyne_try_on": 0xA266A4,          # FUN_00a266a4(obj, part, id, record, mode): opens the Felyne preview
    "felyne_try_on_ready": 0xA64E10,    # FUN_00a64e10(obj): its cats are loaded
    "felyne_try_on_close": 0xA11C54,    # FUN_00a11c54(obj, 1): closes it
    "felyne_try_on_turn": 0xA26910,     # FUN_00a26910(obj, 1): the stick turns it, moves and zooms its camera
    "preview_frame_bind": 0x59E5D0,     # FUN_0059e5d0(frame): the preview's frame widget, bound once
    "preview_frame_show": 0x59F56C,     # FUN_0059f56c(frame, mode)
    "preview_frame_reset": 0x59E8F8,    # FUN_0059e8f8(frame)
}
GAME_SYMBOLS |= {
    "shell_manager_4u": 0xEF3CF0,       # the variable holding the shell manager
    "shell_create_4u": 0x660E88,        # FUN_00660e88(manager, n, record): uShell<n>
    "shell_launch_4u_001": 0x661BEC,    # (manager, owner, info, sub-kind, attack): uShell001
    "shell_launch_4u_005": 0x661D18,    # (manager, owner, pos, sub-kind, attack; scale in s0): uShell005
    "shell_launch_4u_008": 0x661E50,    # (manager, owner, sub-kind, vector): uShell008
    "shell_launch_4u_029": 0x66242C,    # (manager, a, owner, b, pos, area, attack): uShell029
}

# Alatreon's body effects (core/monsters/porting/sdk/enemy_4u.h enemy_effect_request): a monster's motion effect
# component (this+0xC78) plays the records of its two MEFs.
GAME_SYMBOLS |= {
    "mef_find_4u": 0x398F70,            # FUN_00398f70(mef, id): the record object (its record at +8), or 0
    "mef_play_4u": 0x391B50,            # FUN_00391b50(component, record, id): plays it as a motion event does
}

# The network session flag Alatreon reads (core/monsters/porting/sdk/enemy_4u.h quest_value_7d4): MH Generations keeps
# it in its quest manager (+0x7D4), MH4U in its game control.
GAME_SYMBOLS |= {
    "game_control_4u": 0xFB6B7C,        # the variable holding the game control (master_id +0x2F, host_id +0x2E)
    "game_online_4u": 0x2B5AC8,         # FUN_002b5ac8(control): its +0x5D, 0 or 1
}

# MH Generations' effect player, ported (core/monsters/porting/sdk/proof_api.h): the engine functions it calls, under
# the names its C uses (MH Generations': proof/gen_symbols.py).
GAME_SYMBOLS |= {
    "resource_add_ref": 0xBE2734,       # FUN_00be2734(resource): takes a reference
    "resource_release": 0xBE2768,       # FUN_00be2768(resource): drops one
    "mt_memcpy": 0x10ED68,              # FUN_0010ed68(dst, src, size)
    "mt_memcpy_any": 0x2FF22C,          # FUN_002ff22c(dst, src, size): the same at any address (the one above, words)
    "mt_ceilf": 0xD131E8,               # FUN_00d131e8(s0): ceilf
    "mt_memset": 0x111DF8,              # __aeabi_memset(dst, size, byte)
    "mt_delete": 0x300B04,              # operator delete (one of its three copies)
    "mt_delete_array": 0x2FF4E8,        # operator delete[] (a copy of the same code)
    "mt_memclr": 0x2FF080,              # __aeabi_memclr(dst, size)
    "mt_memset_core": 0x10B920,         # where mt_memset goes on (identical code to MH Generations' 0x2F74B4)
    "mt_cs_enter": 0x10C064,            # a critical section entered
    "mt_cs_leave": 0x10C0C8,            # and left
    "system_init": 0x10724C,            # cSystem's constructor (identical code)
    "system_fini": 0x107288,            # cSystem's destructor (identical code)
    "mt_lock_all": 0x1057180,           # s8 that makes every cSystem lock (MH Generations 0xDB7BB8: both read it
                                        # as ldrsb next to the object's +0x10, 94 and 78 times)
    "mt_vec3_zero": 0x10E6378,          # (0, 0, 0, 0), written at start-up (the math constants block)
    "mt_vec3_one": 0x10E6388,           # (1, 1, 1, 0)
    "game_control": 0xFB6B7C,           # sGameControl (game_control_4u; MH Generations' *0xDA7F80: both hold the
                                        # current area, MH4U at +0xC90)
    "proof_default_color": 0x104DF94,   # a zero color word; MH Generations 0xDAE8E4 (22 readers each)
    "sunit_add": 0x64608C,              # FUN_0064608c(sUnit, line, unit, u64 group): a unit onto a line (0x894E74)
    "sunit": 0x10572F8,                 # the variable holding sUnit (MH Generations 0xDB7EA0)
    # The scene gate (monsters/porting/pack_loader.c scene_gate): the variable holding sMhArea (its area stack: +0x3818
    # the count, +0x3820 eight slots; its
    # move FUN_00642c64 asks each unstarted area's slot 0x18 whether it can start), aQuest's vtable and the town's
    # areas' (aVillage, aEvent, aArena: "Code manager step 3")
    "mh_area": 0x1057298,
    # A New 3DS's packs ("As built: New 3DS without the manager"): the variable holding the system object (its +0x244C
    # is FUN_001067a8's answer, 1 on a New 3DS) and the main loop FUN_00105acc(system), called once at 0x104700
    "game_system": 0x105728C,
    "game_main_loop": 0x105ACC,
    "quest_area_vtable": 0xE655C8,
    "village_area_vtable": 0xE6C170,
    "event_area_vtable": 0xE650F4,
    "arena_area_vtable": 0xE650BC,
    "mt_idivmod": 0x2FE210,             # __aeabi_idivmod (MH Generations 0x2F1DD8)
    "collision_ground": 0x2BA968,       # sCollision's ground query (MH Generations 0x2F8C38)
    "collision_manager": 0x10574FC,     # the variable holding sCollision (MH Generations 0xDB80A4)
    "mt_vec3_up": 0x10E63B8,            # (0, 1, 0, 0), written at start-up (MH Generations 0xE2F450)
    "mt_cosf": 0xD13278,                # cosf (MH Generations 0xB15B68)
    "mt_sinf": 0xD145AC,                # sinf (0xB17950)
    "mt_vec3_x": 0x10E63A8,             # (1, 0, 0, 0), written at start-up (0xE2F440)
    "mt_vec3_z": 0x10E63C8,             # (0, 0, 1, 0) (0xE2F460)
    "mt_quat_identity": 0x10E6568,      # (0, 0, 0, 1) (0xE2F600, past the constants block, at the same offset)
    "effect_on_joint": 0xB001F0,        # uEffect placed on a joint (0x9BF9C8)
    "effect_in_world": 0xB00270,        # in the world (0x9BFA4C)
    "effect_on_axis": 0xB003AC,         # the third placement (0x9BFB94)
    "effect_set_list": 0xAFD76C,        # its resource and element masks (0x9BD1F0, the same code)
    "property_add": 0x342A14,           # MtPropertyList's add (0x4402E0)
    "unit_create_property": 0x627518,   # cUnit's createProperty, slot 4 (0x878AE4)
    # the drawn effect
    "effect_init": 0xB00580,            # uEffect's constructor (0x9C0538)
    "effect_fini": 0xB005FC,            # uEffect's slot 0, its destructor (0x9C05B8)
    "effect_slot52": 0xAFC6F8,          # uEffect's slot 52 (0x9BC570)
    "effect_update": 0xAFCA0C,          # uEffect's slot 10 (0x9BFCB0)
    "unit_angles": 0x6D4708,            # a unit's rotation from three angles (0x94A384)
    "unit_set_matrix": 0x24BE24,        # a unit's rotation and position (0x274508)
    "gen_color_zero": 0x104DF90,        # a colour word, white once started (0xDAE8E0)
    "particle_generator_dti": 0x110C4F8,   # cParticleGenerator's DTI (0xE31028; the same initializer)
    "particle_node_dti": 0x110C7B8,     # cParticleNode's DTI (0xE31048)
    # the tied sounds
    "sound_control": 0xFCCD6C,          # the variable holding sSoundControl (0xDA9A48; engine_pairs.json)
    "sound_bank_get": 0x39D330,         # bank i of a sound set, i < 11 at +0x64 (0x639998: 14 at +0x60)
    "sound_queue_at_pos": 0x312100,     # a sound request queued at a position (0x3F52E8)
    "sound_queue_plain": 0x31218C,      # unplaced (0x3F53E8)
    "sound_queue_on_joint": 0x312200,   # on a unit's joint (0x3F5458)
    "sound_queue_unplaced": 0x312098,   # way 0, no position (MH XX's 0x3F09A4, its entry play's way 3)
}

# adapter, engine side (core/monsters/porting/effect_player/adapter_4u.c)
GAME_SYMBOLS |= {
    "resource_manager": 0x10572EC,      # the variable holding sResource (0xDB7E90); its load is slot 14, not 12
    "effect_list_dti": 0x10E75F0,       # rEffectList's DTI (0xE31288; the static initializer names it)
    "quest_info_tbl_dti": 0x10A02D0,    # rQuestInfoTbl's DTI (FUN_00d3bfb4 registers it): a ported monster's images
                                        # entry's type (effect_player/entry_4u.c)
    "model_dti": 0x10E7530,             # rModel's DTI (0xE311E8)
    "mt_empty_string": 0xDF4FE0,        # the "" MtString::operator= loads (0xDE9A74; engine_pairs.json)
    "player_manager": 0xFB83E8,         # the variable holding sPlayer (0xDA5588; engine_pairs.json)
    "player_get": 0xAF9AB0,             # FUN_00af9ab0(sPlayer, i): hunter i, or 0 (0xAFED1C; engine_pairs.json)
    "proof_hunter_slots": 0x105729C,    # the variable holding sCamera, whose 8 slots of 0x1A8 bytes (0xDB7E18)
}

# adapter half 2, the monster side (core/monsters/porting/effect_player/monster_4u.c): what MH Generations' monster
# slots 39 and 40 do, MH4U's monster code calls directly
GAME_SYMBOLS |= {
    "enemy_hit_flags": 0x911D34,        # the ground query's last argument (slot 39, uFestaEnemy 0xAEF598)
    "enemy_hit_attr_flags": 0x91DFC0,   # its seventh (slot 40, uFestaEnemy 0xAEF77C)
}

# hook (core/monsters/porting/effect_player/hook_4u.c, proof_hook.py): the
# player's classes on MH4U's (their DTIs' parents, the base vtables their slots inherit), and the allocator
GAME_SYMBOLS |= {
    "mt_new": 0xD11E88,                 # operator new, nothrow (MH Generations 0xB1472C; engine_pairs.json)
    "dti_vtable": 0xE64D28,             # MtDTI's vtable, which its constructor 0x5BFABC writes (0xE06554)
    "object_dti": 0x10C1B0C,            # MtObject's DTI: cUnit's DTI's parent (MH Generations 0xE0AD68)
    "system_dti": 0x10E697C,            # cSystem's: sUnit's DTI's parent (0xE30024)
    "unit_dti": 0x10E699C,              # cUnit's, named by its initializer 0xD5ADB4 (0xE30044)
    "ueffect_dti": 0x10E7FB0,           # uEffect's, named by its initializer 0xD2E3C8 (0xE319C0)
    "unit_vtable": 0xE64E78,            # cUnit's, which its constructor (unit_init) writes (0xD6D7F8)
    "ueffect_vtable": 0xE6B990,         # uEffect's, 66 slots (0xD6F6B0)
    # a model's motion start (MH Generations 0x8A997C, "Slots
    "motion_start_4u": 0xB07B20,
                                        # 124 and 77"): its first instruction is hooked, proof_hook.MOTION_START
    "motion_blend_4u": 0xB071D8,        # a frame of a motion's blend (MH XX's monsters 0x89B034): proof_hook.BLEND_HOOK
}

# The engine calls of core/monsters/porting/effect_player/drawn2.c
GAME_SYMBOLS |= {
    "unit_get_angles": 0xD00CC0,        # a unit's angles from its quaternion (MH Generations 0xAFAFE0)
    "effect_finish_step": 0x24EA98,     # uEffect's finish by its +0x118 (0x2771A8)
}

# The engine calls of core/monsters/porting/effect_player/drawn3.c
GAME_SYMBOLS |= {
    "effect_move": 0xAFFE6C,            # uEffect's slot 9 (MH Generations 0x9BF6A8)
    "effect_new": 0xB00624,             # uEffect's operator new (0x9C05E0)
    "sunit_add_like": 0x64605C,         # sunit_add with another unit's group (0x894E44)
}

# The engine's effects on his body (core/monsters/porting/effect_player/engine.c, the glue in hook_4u.c): what MH4U's
# enemy code calls where MH Generations' asks
# his body's PEL (the calls the glue stands in for), and the engine functions MH Generations' routines call, paired
GAME_SYMBOLS |= {
    "enemy_effects_4u": 0x919F38,       # the enemy update's effects (slot 48, the ground, the breath, MEF update)
    "enemy_status_effects_4u": 0x945418,    # the status effects (0x8DD300's place in the enemy update)
    "enemy_bomb_effect_4u": 0x934BDC,   # a bomb's hit (MH Generations' slot 203, 0x8CE66C)
    "mef_request_4u": 0x390F9C,         # FUN_00390f9c(component, id, s32): a record of the monster's MEF
    "mef_update_4u": 0x3933EC,          # FUN_003933ec(component): the motion effects of the frames just played
    "effect_request_4u": 0xC08628,      # an effect of MH4U's own from a request: a cut piece's landing (0xC2DC2C)
    "uchar_step_4u": 0xB07D60,          # uEnemy's slot 10 calls it after the enemy update (0x8A2124's place)
    "enemy_out_of_action": 0x94D7A8,    # MH Generations' slot 212 (0xAF0008; em050/pairs.py)
    "enemy_special_state": 0x95557C,    # 0x8F1D40 (the same constants)
    "enemy_positive_58e4": 0x9239FC,    # em+0x7A34 > 0 (0x8BD5D0, em+0x58E4 > 0: the same code)
    "enemy_positive_5978": 0x9306E4,    # em+0x7AC0 > 0 (0x8C9538, em+0x5978 > 0: the same code)
    "enemy_in_control_area": 0x94DEEC,  # mAreaNo is the game's (0x8EAFA8)
    "enemy_species_tuning": 0x93863C,   # the species' tuning record (0x8A1060; sdk/em_api.h)
    # his shells' PEL, list 2: a part's break (0x8DD0C8) and what it calls
    "enemy_break_4u": 0x944E80,         # (monster, part, x): MH4U's break routine (0x8DD0C8's place and code)
    "part_reward_4u": 0x6A8920,         # (quest, id, bit, 0, x): the quest's record of a broken part (0x8A5DA4)
    "quest_manager_4u": 0xFBEFFC,       # the variable holding the quest manager (MH Generations' *0xDA7134)
    "enemy_net_send": 0x917E84,         # (monster, 5, 2) after a reward (0x8B414C; em050/pairs.py)
}
# The Caravan's quests in the Hall (gameplay/caravan_hall/caravan_hall.c)
GAME_SYMBOLS |= {
    "quest_list_load": 0x69B250,       # FUN_0069b250(holder, kind): the counters' list (if none) and categories
    "quest_set_load": 0x69AF48,        # FUN_0069af48(holder, set): the quest files of a set's table, if no list
    "quest_category_add": 0x69CAA8,    # FUN_0069caa8(holder, id, stars, file): one quest into its category
    # The event board (gameplay/event_quests/event_board.c)
    "quest_available": 0xA15B60,       # FUN_00a15b60(lobby, quest, card, offers): non-zero if it can be taken now
    "quest_dlc_read_start": 0x6AE940,  # FUN_006ae940(holder, arena): the downloads' reading starts (1; 2: read before)
    "quest_list_slot_set": 0x6B2EF0,   # FUN_006b2ef0(holder, place, id, file, size): a room's file in the last four
    "quest_list_lobby_drop": 0x6B8AD4, # FUN_006b8ad4(holder): those four released, unless we are in a group
    "board_own_sheet": 0x246DDC,       # FUN_00246ddc(S): the Quest Board's sheet of our group (-1: in none)
    "quest_dlc_read_step": 0x69DFB0,   # FUN_0069dfb0(holder): a frame of it (more than 0: over)
    "quest_file_is_genuine": 0x69D4C0, # FUN_0069d4c0(holder, file): a download's reward and monsters are its number's
    "counter_cards": 0x9DF900,         # FUN_009df900(lobby, counter): the quest counter's rank cards, a frame
    "counter_cards_open": 0xA19484,    # FUN_00a19484(lobby, counter, 1): which cards open (the game's hub switch)
    "counter_cards_look": 0xA59974,    # FUN_00a59974(lobby): the cards' places, pins, stars, names and board
    "counter_sign": 0xA1EABC,          # FUN_00a1eabc(lobby, mode, message): the counter's sign (0xB the Caravan's)
    "counter_leave": 0x9BAFBC,         # FUN_009bafbc(lobby): the counter's last call when it is left
    "lobby_flag": 0x9E05C0,            # FUN_009e05c0(lobby, flag): a story flag (0x2E the Caravan's High Rank)
    "board_slot": 0x2460FC,            # FUN_002460fc(S, sheet): a Quest Board slot's record (0: no quest posted)
    "board_quest": 0x24350C,           # FUN_0024350c(S, sheet): its quest's id
    "ticket_draw": 0xB8D614,           # FUN_00b8d614(hunter, player): the ticket over a hunter's head, a frame
    "ticket_records": 0x1083824,       # the players' tickets: 12 bytes each (+2 shown, +4 / +8 its shapes' refs)
    "sheet_draw": 0xA48DA0,            # FUN_00a48da0(lobby, sheet): a Quest Board sheet, a frame
    "archive_dti": 0x10E7370,          # rArchive's DTI (the resource manager's class of a .arc)
    "quest00_path": 0xB7E858,          # "loc\data\quest00": the Caravan's quest archive (aVillage's string)
    "quest01_path": 0xB7E870,          # "loc\data\quest01": the Hall's (what a village asks for with the combined list)
    "board_hunter_free": 0x2C9054,     # FUN_002c9054(hunter): the Quest Board's opening clears the hunter's pose
    "board_open": 0x9BCE50,            # FUN_009bce50(lobby, hunter): the Quest Board's state 0x13 of the lobby
    "board_close": 0x9BCDAC,           # FUN_009bcdac(lobby): the Quest Board closed, the lobby's state 0
    "counter_open": 0x9B3864,          # FUN_009b3864(lobby, hunter, npc): a counter opened (its greeting, its state 0)
    "counter_phrase": 0x9BCB90,        # FUN_009bcb90(lobby, phrase, answer): an NPC's fixed line (0 greeting, 1 bye)
    "village_send_off": 0xA65078,      # FUN_00a65078(lobby): a village's accept, the quest girl's send-off phrase
    "message_wait": 0x9AF568,          # FUN_009af568(lobby): the message box's answer (1 A, 2 B, 0 still shown)
    "talk_mode": 0x9D6AA4,             # FUN_009d6aa4(lobby): the town's talk mode (2 networked, 1 quest accepted, 0)
    "button_machine": 0xD8E494,        # FUN_00d8e494(boxes, keys, count): a touch screen's boxes, a frame
    "counter_rows": 0xED8B74,          # the counter's cards in its top and bottom rows, by hub (two bytes each)
    # The Quest Gate's standby
    "corner_prompt": 0xA67AA4,         # FUN_00a67aa4(lobby, slot, a, b, c, message): a corner's button prompt
    "standby_exit": 0x9CA764,          # FUN_009ca764(lobby, hunter): the halls' gate exit point (kind 3): the town's
                                       # mode 0x14, which tells the room and clears the standby
    # Gemma's forge in the Elder Hall (gameplay/elder_hall_forge/elder_hall_forge.s): the talk dispatcher's places
    "talk_smithy": 0x9EBD04,           # its case of The Man (ids 3, 0x48): `ldm r4, {r1, r2}`, the Smithy opened
    "talk_no_facility": 0x9EC138,      # its common exit for an NPC without a facility
    # The Argosy Captain in Dundorma (gameplay/argosy_captain/argosy_captain.c)
    "npc_shown": 0x9BE95C,             # FUN_009be95c(lobby, number, variant, town kind, a): a character is in town now
    "lobby_npc_action_step": 0xC3EC6C, # FUN_00c3ec6c(uLobbyNpc): his action of this frame (record +0x64)
    "town_npc_at": 0xAA74C0,           # FUN_00aa74c0(scene, slot): the character in one of a town's 25 slots, or 0
    "npc_talk_sign_draw": 0xB85690,    # FUN_00b85690(uLobbyNpc, slot, shown): the balloon over his head (slots 0-19)
    "town_map_zone": 0x9E0CF0,         # FUN_009e0cf0(scene, uLobbyNpc): the map's zone he stands in, or -1
    "town_map_mark_show": 0xA3AA58,    # FUN_00a3aa58(scene, mark, town kind, shown): a zone's circle and balloon
    "town_map_from_world": 0xA5BACC,   # FUN_00a5bacc(scene, place, out): x and y on the touch screen's map
    "npc_story_marker": 0xA5AC48,      # FUN_00a5ac48(scene, number): the guild has a talk of the story (Dundorma)
    "action_points_find": 0x2317DC,    # FUN_002317dc(a, doors, out, place): the door of a town a place is at, or 0
}
# Gypceros' feigned death (gameplay/feigned_death/feigned_death.c)
GAME_SYMBOLS |= {
    "gypceros_action_start": 0x70276C,  # FUN_0070276c(monster, group, number): his class's slot 47
    "music_quest_frame": 0x30982C,     # FUN_0030982c(manager): the first step of the music's quest state
    "music_cut": 0x312564,             # FUN_00312564(manager, player): stops a player at once and clears its record
    "music_save_place": 0x310544,      # FUN_00310544(manager, record): where a monster's theme will go on from
    "quest_objectives_done": 0x6A7040,  # FUN_006a7040(quest manager): the objectives the quest asks are done
    "monster_by_set_id": 0x683460,     # FUN_00683460(sEnemy, set id): the monster (uEnemy), 0 when there is none
    "camera_hunter_set": 0xBFD594,     # FUN_00bfd594(sCamera): takes the local hunter (+0xE18)
    "enemy_death_cameras": 0x94A2E0,   # FUN_0094a2e0(monster): its emd's death cameras for its mActNo, or 0
}
# Seamless co-op (gameplay/seamless_coop/seamless_coop.c)
GAME_SYMBOLS |= {
    "lobby_send": 0x244B10,            # FUN_00244b10(S, buffer, size): to the lobby (town: every member, flags 4)
    "session_send_town": 0x2466F8,     # FUN_002466f8(S, buffer, size): to every member (town: flags 0x10)
    "hall_motion_gate": 0x2C1134,      # FUN_002c1134(hunter): our hunter's motions are sent (hall kinds, networked)
    "hunter_drawn": 0xB0A414,          # FUN_00b0a414(hunter): its draw byte set (the remote Felynes' owner test)
    "seamless_cat_spawn": 0xA00708,    # FUN_00a0050c: the remote Felyne's own tests and making (r4, r5, r7 set)
    "seamless_cat_none": 0xA0075C,     # FUN_00a0050c: the next lobby index
    "seamless_spawn_on": 0xA00624,     # FUN_00a0050c: the spawner past its test of Sunsnug Isle (stage kind 8)
    "seamless_cat_keep_on": 0xC3AB70,  # FUN_00c3ab04 (a Felyne's update): its tests after the owner's place
    "seamless_cat_kill": 0xC3AC3C,     # FUN_00c3ab04: the Felyne killed (its vtable +0x40)
}
# The Caravan's quests unseen by players without the option (gameplay/caravan_hall/caravan_net.c)
GAME_SYMBOLS |= {
    "net_send": 0xBB4A44,              # FUN_00bb4a44(net, buffer, size, dest, flags, channel): the transport's send
    "net_send_on": 0xBB4A48,           # ... past its push, which felyne_wire.s does itself
    "net_destination_includes": 0xD0903C,     # FUN_00d0903c(net, slot, dest): is a message to `dest` for that slot
    "chat_line_on": 0x242964,          # FUN_00242960(session, type, message), a line of the chat: past its push
    "guild_card_send_hall": 0x2482FC,  # FUN_002482fc(session, slot): the own Guild Card to a member of the hall
    # A hall with both games (equipment/exclusives/online_town.c)
    "session_player_message": 0x247A3C,     # FUN_00247a3c(S, type, message, received): a gear message put on its hunter
    "felyne_send": 0x2454F8,           # FUN_002454f8(S): "my Palico's gear changed" (kind 8), to every other member
    "card_book_update": 0xC1EB84,      # FUN_00c1eb84(save, card): a card already in the book made the new one
    # What a worn piece gives (equipment/exclusives/online_plain.c, equipment/skill_trees/points.c)
    "armor_record": 0x2F5874,          # FUN_002f5874(manager, piece): an armor piece's record, or 0
    "equip_skill_points": 0x2F2D90,    # FUN_002f2d90(manager, piece, tree): the points one worn piece gives a tree
    "decoration_record": 0x2F0EBC,     # FUN_002f0ebc(manager, number): a decoration's record, or 0
    # The room for MH4G's letters and a shiny monster's textures (interface/japanese_text/letters.c, gameplay/shiny)
    "texture_memory": 0x10571C8,       # the variable holding the texture memory manager (+4: the Resource heap)
    "net_system": 0x10572DC,           # the variable holding the network system (+0x64 the transport)
    "net_active": 0xFB813C,            # the variable the hall's senders test first (0: no send)
    "station_list": 0xD0A624,          # FUN_00d0a624(system): the stations (+0x8474 our member number)
    "station_present": 0xD082D4,       # FUN_00d082d4(stations, member): non-zero while the member is connected
    "stream_seek": 0x3423F0,           # FUN_003423f0(stream, offset, whence): the board's message buffer rewound
    "stream_writer": 0xBB0274,         # FUN_00bb0274(writer, stream): a writer of 40 bytes on a stream
    "stream_write": 0xBB0130,          # FUN_00bb0130(writer, bytes, count)
    "stream_u32": 0xBB01CC,            # FUN_00bb01cc(writer, value): 4 bytes, big-endian
    "stream_u16": 0xBB01A4,            # FUN_00bb01a4(writer, value): 2 bytes, big-endian
    "stream_u64": 0xBB01F4,            # FUN_00bb01f4(writer, value): 8 bytes, big-endian
    "stream_writer_end": 0xBB02B4,     # FUN_00bb02b4(writer): the writer's end
    "board_clock": 0x64E864,           # FUN_0064e864(u64 *now): the clock the board times a group's quest with
    "board_update": 0x236398,          # FUN_00236398(QB): the Quest Board's frame (hellos, messages, its view)
    "board_build": 0x2363B8,           # FUN_002363b8(QB): its view built again from the records
    "board_counters": 0xEF3224,        # the posts' key counter, then this console's departures (a kind 4's count)
    "chosen_set": 0x248A20,            # FUN_00248a20(S, player): (s8) the player's chosen set of a quest's own gear
}
# Village story cutscenes played together online (gameplay/story_cutscenes/story_cutscenes.c; docs/gameplay/
# quest_cutscenes_online.md, "As built")
GAME_SYMBOLS |= {
    "event_intro_queue": 0x1A0740,     # FUN_001a0740(ev, quest): the Hall's intro cutscenes queued (0: none)
    "event_queue": 0x19D208,           # FUN_0019d208(ev): the quest's cutscenes queued at the load (state 2)
    "event_start_test": 0x1A2A5C,      # FUN_001a2a5c(ev, slot entry): > 0, the slot's cutscene starts now
    "event_start": 0x1A02F4,           # FUN_001a02f4(ev): the first queued slot that passes its test, started
    "event_frame": 0x19DFB8,           # FUN_0019dfb8(ev): the event player's frame
    "event_end": 0x1A0354,             # FUN_001a0354(ev): a cutscene's end (seen record, Gallery, holds released)
    "event_playing": 0x1A1FF8,         # FUN_001a1ff8(ev): an event plays (state below 6): monsters keep still
    "event_active": 0x19FBF0,          # FUN_0019fbf0(ev): an event is active (the Gallery, +0x20 or +0x21)
    "sound_event_ready": 0x30978C,     # FUN_0030978c(sound): the event's sounds loaded (state 3's wait)
    "enemy_stage": 0x68AA90,           # FUN_0068aa90(sEnemy): the staging of sEnemy + 0x137C's slot (held monsters)
    "quest_condition": 0x6AC148,       # FUN_006ac148(quest, kind, 0, value): a condition met (kind 5: a cutscene's)
    "player_connected": 0x240834,      # FUN_00240834(S, p): quest player p still in the session
    "hunter_alive": 0xB3B344,          # FUN_00b3b344(hunter): HP above 0, not group 9, the quest not over
    "hunter_exit_reset": 0xAF7EF8,     # FUN_00af7ef8(sPlayer, 1): an area exit's first step
    "hunter_exit_stop": 0xB6D468,      # FUN_00b6d468(hunter, float time): ... its second: safe from hits for it
    "hunter_exit_clear": 0xB24204,     # FUN_00b24204(hunter, float time): ... its third: the same (another timer)
    "hunter_exit_action": 0xB6D478,    # FUN_00b6d478(hunter, 8): ... its action
    "load_held": 0x2AF7EC,             # FUN_002af7ec(gm): an area change's load is held off
    "area_request": 0x2B16AC,          # FUN_002b16ac(gm, area, door): an area change requested (gm + 0xCC0 bit 1)
    "area_entry": 0x6C276C,            # FUN_006c276c(stage, area, 0, from, position, angle, door): the arrival's entry
    "hunter_area_watched": 0xB08230,   # FUN_00b08230(hunter): his area is the watched one (the
                                       # function hunter_in_watched_area names in parts only the full build has)
    # the notices (gameplay/story_cutscenes/story_notices.c, story_notices_fill.c)
    "message_queue": 0xB8C0F8,         # FUN_00b8c0f8(type, kind, message, a0..a3): a message box entry (0: full)
    "message_append": 0xB83F20,        # FUN_00b83f20(kind, message, a0, a1, a2, a3): a line on the last entry
    "dialog_fill": 0xB9E3CC,           # FUN_00b9e3cc(pane ref, message, a0): a box line of kind 0 (the Dialog file's)
    "text_renderer": 0x109A220,        # the game's text renderer: + 0xA0 the width of the text laid out last (float)
}
# Expeditions posted as quests (gameplay/expedition_post/expedition_post.c)
GAME_SYMBOLS |= {
    "expedition_record_of": 0xC1E46C,  # FUN_00c1e46c(save, rank): the rank's expedition record (0x108 bytes)
    "expedition_rare_of": 0xC22B5C,    # FUN_00c22b5c(save, rank): the rank's rare bit
    "quest_notice": 0x5AA0F0,          # FUN_005aa0f0(kind, value): a quest notice (3 "you fainted", 4 hunter `value`
                                       # fainted, 7 the cart's own effects)
    "quest_cart": 0x6A1C30,            # FUN_006a1c30(quest manager, hunter): a hunter's cart counted (B704)
    "quest_arrivals": 0x6AE9BC,        # FUN_006ae9bc(quest manager): the arrivals' machine, a frame (B710)
    "board_message": 0x2B3A88,         # FUN_002b3a88(windows, group, file, message, kind, value): the lobby's message
                                       # window's text (B709)
    "expedition_rare_put": 0xC23400,   # FUN_00c23400(save, rank, rare): the rank's rare bit written
    "quest_start_clear": 0x6AA194,     # FUN_006aa194(quest manager, quest): a quest's state cleared as it starts
    "session_view": 0x23EB60,          # FUN_0023eb60(S): the group's view of the board (S + 0x620; 0 offline)
    "board_post": 0x23A3CC,            # FUN_0023a3cc(board, most hunters, a, b, message, length, ...): a post sent
    "everwood_open": 0xA13CB0,         # FUN_00a13cb0(lobby, rank, any place): the map's place 7 + rank is open (any
                                       # place 0: also a village's place kind and no story Everwood quest pending)
    "everwood_story_quest": 0xA1C340,  # FUN_00a1c340(lobby): pending story Everwood quest (1250/1251/1450; 0xFFFF none)
    "lobby_beep": 0x28A724,            # FUN_0028a724(): closes ui006's windows, before a refusal's sound (it has none)
    "info_frame": 0xA6C234,            # FUN_00a6c234(lobby): the map's expedition window, a frame (1: Depart pressed)
    "board_enter": 0x242F48,           # FUN_00242f48(S, quest, 0, hub): a quest posted to the Quest Board (1: done)
    # The Quest Counter's taking of a quest, which a posted expedition's poster goes through
    "quest_accept": 0x9BCFA0,          # FUN_009bcfa0(lobby, hunter, quest, mode): a quest taken (mode 1 the counter's:
                                       # the host's ticket, the fee paid; 2 the board's): lobby + 0x97C4 / + 0x97C6
    "quest_data": 0x6AE8A4,            # FUN_006ae8a4(quest manager, quest): the quest's loaded data, or 0
    "quest_players": 0x6B9674,         # FUN_006b9674(quest manager, data, arena): the most hunters (4 unless its
                                       # conditions say fewer)
    "quest_fee": 0x6B9784,             # FUN_006b9784(quest manager, quest): its fee
    "money_enough": 0xC27748,          # FUN_00c27748(save, amount): the zenny cover the amount
    # The game's message windows (Yes / No prompts; the window table of 12-byte entries at 0xDF55C2 holds the Lobby's
    # "Depart on the Expedition?" as id 0x66): the one the post's confirmation opens
    "msgwin_open": 0x2A5770,           # FUN_002a5770(id): the window `id` opens (1: done)
    "msgwin_answer": 0x288674,         # FUN_00288674(id, 0 Yes | 1 No): the open window's answer is that one
    "msgwin_close": 0x28A49C,          # FUN_0028a49c(id): the window closes
    "msgwin_is_open": 0x2985E8,        # FUN_002985e8(id): the window is open
    "msgwin_text": 0x28A5CC,           # FUN_0028a5cc(): the active window's text, as its table entry says
    "msgwin_state": 0x109A350,         # the windows' state: +0xE0 the active window's table entry, +0xED the depth
}
# Movie packet buffer guard (game/executable/movie_guard.c; docs/bugs/B1001-B1050.md B1023)
GAME_SYMBOLS |= {
    "movie_demux_read_packet": 0xD6FAF4,  # reads the next movie demux packet (9: out of memory, 0x11: ended)
    "movie_stream_find": 0xCFCA08,        # finds a movie stream entry by stream id
    "molive_array_alloc": 0xDE5080,       # grows or reserves a movie ring or linear buffer from Resource
}
