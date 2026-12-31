"""Game symbols for late ports, Ahtal-Ka, jukebox and weapon moves (part 3)."""

GAME_SYMBOLS: dict[str, int] = {}

# The diagnostics block (diagnostics/trio_diag.py): the sound driver's mix gains, sHitcheck's placing of the
# spheres and one record's hit on one hunter, and the small functions the rings read the hunters and monsters with
GAME_SYMBOLS |= {
    "voice_mix_gains": 0xBD43FC,        # FUN_00bd43fc(voice): the mix gains from the dry and send gains
    "hit_place_spheres": 0xBF4560,      # FUN_00bf4560(sHitcheck): every record's spheres and the bodies into its arrays
    "hit_apply": 0xBF0D14,              # FUN_00bf0d14(sHitcheck, record, hunter): the sphere test and the hit
    "player_live": 0xB0861C,            # FUN_00b0861c(hunter): non-zero for a hunter in the quest
    "player_down": 0xB4F698,            # FUN_00b4f698(hunter): 1 for a hunter that is out of the fight
    "enemy_get": 0x68FBD0,              # FUN_0068fbd0(sEnemy, i): monster i of 32, or 0
    "hunter_dodging": 0xB69EE8,         # FUN_00b69ee8(hunter): non-zero while the hunter cannot be hit
    "hunter_state_d": 0xD05284,         # FUN_00d05284(hunter): the state test of hits of kind 0xC, 0xD and 0x1E
}

# The online sync log (diagnostics/sync_diag.py): the game's reliable sender and setAction, which its stubs leave by a
# branch after logging, and the second instruction of the synced monster's frame 0x912504 (its first is the hook's)
GAME_SYMBOLS |= {
    "net_send_reliable": 0x688274,      # FUN_00688274(net, sender, 5, event, message, size): the last two on the stack
    "enemy_set_action_main": 0x90EFAC,  # FUN_0090efac(monster, st, no, mode, player): setAction
    "enemy_drive_resume": 0x912508,     # FUN_00912504's second instruction (`mov r6, r0`, after its `push`)
}

# The sound latch of the Felynes' rocket (diagnostics/sound_latch.py): the functions its stubs call in the game's place
# and the rocket's class
GAME_SYMBOLS |= {
    "voice_start": 0xBD0750,            # FUN_00bd0750(driver, handle, context): a wave of a request onto a voice, 1
    "voice_update": 0xBD4D18,           # FUN_00bd4d18(voice): its gains, distance and mix each driver tick
    "hit_sound": 0xBE815C,              # FUN_00be815c(sound, monster, hit, position): the sound of a hit on a monster
    "union_object_update": 0xB0762C,    # FUN_00b0762c(object): the Felynes' union attacks' objects' common move
    "rocket_vtable": 0xE62B60,          # uOtomoSkill_rocket's vtable: the Felynes' rocket (constructor FUN_003d1ce0)
    # its watch of the din (B2)
    "reverb_process": 0x1109E4,         # FUN_001109e4(effect, channels, n): the game's aux bus A reverb
    "dsp_interface": 0x110E784,         # nn::snd's DSP interface object (its regions' mixes and frame counters)
    "felyne_vtable": 0xE6B358,          # the Felyne's class (its constructor's literal; slot 9 its update FUN_00991704)
    # the functions its checkpoints call (sound_latch.py CHECK_SITES): FUN_00991704's mode dispatchers by the mode
    # byte [felyne+0xE28]+0x2DBC (2 the actions of ), its fall's helpers, its other calls
    "felyne_mode0": 0x96F954,
    "felyne_mode1": 0x9A6E2C,
    "felyne_action": 0x96E944,          # FUN_0096e944(felyne): mode 2, the action dispatcher of the union attacks
    "felyne_mode3": 0x96F064,
    "felyne_mode4": 0x9A50A4,
    "felyne_mode_other": 0x9997F0,
    "felyne_integrate": 0x9A7694,       # FUN_009a7694(felyne): the position moved by the work's velocity
    "felyne_landing": 0x986560,         # FUN_00986560(felyne): the landing test
    "felyne_ground": 0x97B4B8,          # FUN_0097b4b8(felyne, out, ...): the ground under the Felyne
    "ground_query": 0x2BA024,           # FUN_002ba024(ctrl, unit, position, previous, area, out, ...)
    "felyne_set_height": 0x9A58B8,      # FUN_009a58b8(felyne): the height set to s0 + s1
    "felyne_call_1d570c": 0x1D570C,
    "felyne_call_1d575c": 0x1D575C,
    "felyne_call_1d5a54": 0x1D5A54,
    "felyne_call_697660": 0x697660,
    "felyne_call_96d06c": 0x96D06C,
    "felyne_call_96d160": 0x96D160,
    "felyne_call_96e1e0": 0x96E1E0,
    "felyne_call_9712d4": 0x9712D4,
    "felyne_call_9721f0": 0x9721F0,
    "felyne_call_972228": 0x972228,
    "felyne_call_976c6c": 0x976C6C,
    "felyne_call_977964": 0x977964,
    "felyne_call_977b60": 0x977B60,
    "felyne_call_97a938": 0x97A938,
    "felyne_call_97c7c0": 0x97C7C0,
    "felyne_call_97e394": 0x97E394,
    "felyne_call_97e6fc": 0x97E6FC,
    "felyne_call_97ffa4": 0x97FFA4,
    "felyne_call_981334": 0x981334,
    "felyne_call_982658": 0x982658,
    "felyne_call_9827d8": 0x9827D8,
    "felyne_call_9829a0": 0x9829A0,
    "felyne_call_982ba8": 0x982BA8,
    "felyne_call_984f84": 0x984F84,
    "felyne_call_985bfc": 0x985BFC,
    "felyne_call_986398": 0x986398,
    "felyne_call_98cc30": 0x98CC30,
    "felyne_call_98d2cc": 0x98D2CC,
    "felyne_call_9a5920": 0x9A5920,
    "felyne_call_b05934": 0xB05934,
    "felyne_call_bdc430": 0xBDC430,
}

# The RAM manager's probe log (diagnostics/memory_diag.c): the root heap's own object (an EXPH heap: +0xC its size,
# +0x88 its free list) and the game's frames presented, a word that counts up (the PC port's frame counter)
GAME_SYMBOLS |= {
    "root_heap_object": 0x10BD718,      # the root heap's object
    "frame_counter": 0x10571D4,         # the frames presented, one a frame
    # the game's fs:USER session: FUN_00106670 gets it from srv ("fs:USER"), FUN_00107800 keeps it here (0x1057D88 +
    # 0x10) and initializes it; the RAM log's file goes through it
    "fs_user_session": 0x1057D98,
}

GAME_SYMBOLS["color_fog_build"] = 0xC29308   # FUN_00c29308: a uColorFog's slot 10, which builds the fog table

# Boltreaver Astalos' pulling ball on the hunter (gameplay/boltreaver_pull/boltreaver_pull.c; docs/monsters/
# boltreaver_port.md, "The pull"): the hunter's game move and turn, the list of monsters, and where the hit goes on
GAME_SYMBOLS |= {
    "hunter_move": 0xB0CD94,            # FUN_00b0cd94(hunter, frames): a move to pw + 0x90, done by the update
    "hunter_turn": 0xB6D944,            # FUN_00b6d944(hunter): the turn toward pw + 0xB0, the update's call at 0xB14CAC
    "enemy_list_get": 0x68FBD0,         # FUN_0068fbd0(sEnemy, index): the monster of a place of the list, or 0
    "boltreaver_hit_resume": 0xBE8FF0,  # FUN_00be8dfc's instruction after the load at 0xBE8FEC (`ldr r0, [r4, #0x3c]`)
    "boltreaver_touch_resume": 0xBE8E00,    # FUN_00be8dfc's second instruction (after its stmdb at 0xBE8DFC)
}

# The cheats Interruptible Flex and Whetstone Sharpening Cancel (cheats/action_cancel/action_cancel.c; docs/cheats/
# cheats.md, "Interruptible Flex and Whetstone Sharpening Cancel"): the hunter's action functions the cancel calls
GAME_SYMBOLS |= {
    "hunter_run_action": 0xB670C0,      # FUN_00b670c0(hunter): the frame of the hunter's action, by its group (p+0x371)
    "hunter_end_action": 0xB1D7B4,      # FUN_00b1d7b4(hunter, pl_st, 4, 0, 0): back to the neutral action, as the
                                        # flex (0xB57F68) and the sharpening (0xB5848C) end themselves
    "hunter_face_stick": 0xB3D128,      # FUN_00b3d128(hunter): the heading (pw + 0xB0) toward the stick
    "hunter_update_check": 0xB18618,    # FUN_00b18618(hunter): the update's first check before the action's frame
                                        # (0xB14960); non-zero when it started an action
    "hunter_update_check_more": 0xB0D784,   # FUN_00b0d784(hunter): its second (0xB1496C), when the first started none
}

# Remove Traps (gameplay/trap_remove/trap_remove.c): the trap's own end, the call the
# trap makes when its time is over (the walk of the transition list, the shell manager, the pad and the local hunter
# are named above)
GAME_SYMBOLS |= {
    "shell_raise_state_4u": 0x6638D8,   # FUN_006638d8(manager, shell, state): raises a registered shell's state;
    #                                     online it sends message 0x11 / 0xD to the quest's party instead
    "balloon_decide": 0xB32F18,         # FUN_00b32f18(hunter): the balloon over the local hunter, pw + 0x981 offered,
    #                                     pw + 0x980 shown (mPickDispType)
    "balloon_fill": 0xB897F0,           # FUN_00b897f0(hunter, request): the HUD's balloon request from pw + 0x980
    "item_color": 0x5E64B0,             # FUN_005e64b0(item_control, n): the item colour n, as the icons take it
}

# The cheat Charge Blade Guard Point (cheats/guard_point/guard_point_stub.s): the action's start its hook goes on to
GAME_SYMBOLS |= {
    "hunter_start_action_body": 0xB1C6F4,   # FUN_00b1c6f0(hunter, group, number, flags), past its first word
}

GAME_SYMBOLS["gpu_flush"] = 0x56CF08           # FUN_0056cf08(address, bytes): GSPGPU_FlushDataCache
GAME_SYMBOLS["anti_flinch_resume"] = 0xB22AA8  # past JamoMH's super armor icon site

# The cheat Long Sword Spirit Gauge (P3rd) (cheats/spirit_gauge/spirit_gauge.c): the level change both its entries make
GAME_SYMBOLS |= {
    "spirit_level_add": 0xB3AC5C,           # FUN_00b3ac5c(hunter, delta): the Long Sword's spirit level and its time
}

# The cheat Quest Rotation Stabilizer (cheats/quest_rotation/quest_rotation_stub.s): where the Advanced Quests' list
# builder (FUN_00a197b8) goes on from its two branches
GAME_SYMBOLS |= {
    "quest_list_pool_add": 0xA19840,        # past the not-done branch: the quest goes to the group's pool
    "quest_list_unlock_check": 0xA19858,    # the not-done branch's target: the quest's unlock condition
    "quest_list_roll_add": 0xA1993C,        # past the roll's branch: the pool's quest is listed
    "quest_list_roll_skip": 0xA19964,       # the roll's branch's target: the pool's quest is left out
}

# The damage multipliers (cheats/damage_multipliers/damage_multipliers_stub.s): the calls their dealt hooks replace and
# the health change past the words their taken hook keeps
GAME_SYMBOLS |= {
    "monster_damage_rate": 0x92BF98,    # FUN_0092bf98(uEnemy, total, flag, 1): a hit's final damage, the monster's rate
    "enemy_hit_type": 0x930518,         # FUN_00930518(uEnemy, region, type, value, value2, flag): a type's counters
    "enemy_damage_step": 0x920104,      # FUN_00920104(uEnemy): reads the tick's hits, 0x90E9FC its only call
    "enemy_blind": 0x92C540,            # FUN_0092c540(uEnemy, 1): a flash's blindness. XX's update 0x8C16CC
    "hunter_health_body": 0xB6B4C4,     # FUN_00b6b4bc(hunter, change), the hunter's health change, past its first two
}

# The cheat Instant Gather (cheats/instant_gather/instant_gather.c): the gather
# action's count and give it stands in for, and what the rest of a point calls for each gather (the hunter's local test,
# hunter_is_local, and the variables of the save object, the quest manager and the pouch-full dialog, swap_dialog, are
# named above)
GAME_SYMBOLS |= {
    "pop_control": 0xFB8A1C,            # the variable holding sPop (the map's gathering points: its list at + 0x4A1C)
    "gather_point_count": 0x5B95D8,     # FUN_005b95d8(sPop, area, place, table, &rare): the hunter's point counted
    "gather_point_roll": 0x5B9BA0,      # FUN_005b9ba0(sPop, table): the item table's entry rolled
    "gather_give": 0xB109F4,            # FUN_00b109f4(hunter, type, item, count): the item into the pouch
    "save_count_gather": 0xC234CC,      # FUN_00c234cc(save): the save's gather count, one more
    "save_count_rare": 0xC26140,        # FUN_00c26140(save): the rare gathers' count, one more
    "quest_is_first": 0x6B3CB8,         # FUN_006b3cb8(quest manager): not 0 in the first quest
    "quest_is_second": 0x6B3CD4,        # FUN_006b3cd4(quest manager): ... the second
    "quest_is_third": 0x6B3D08,         # FUN_006b3d08(quest manager): ... the third
    "quest_note": 0xBE28E8,             # FUN_00be28e8(notes, note, 1; s0 the time): a quest's note
}

# The jukebox (music/jukebox/jukebox.c): the town's theme
# selector, the resume list, the queue's lookup and the sound driver's stream voices
GAME_SYMBOLS |= {
    "town_theme": 0x304990,             # FUN_00304990(manager, which): the place's request of bgm_lob
    "resume_list": 0xFCCE54,            # u16 requests whose play position the town keeps (manager + 0x178C + 8 n),
                                        # 0xFFFF after the last (FUN_0030ace0's list)
    "strq_request": 0xCEBBDC,           # FUN_00cebbdc(queue handle, request): its record, 0 when the queue has none
    "stream_voice_newest": 0xBD1580,    # FUN_00bd1580(driver, handle, request, set): the newest live stream voice, 0
    "stream_voice_position": 0xBD2AD0,  # FUN_00bd2ad0(driver, handle, request, set): that voice's position, samples
    "stream_near_point": 0xBD2CB4,      # FUN_00bd2cb4(driver, handle, request, mark): the sample of a seek mark, -1
    "sound_request_play": 0xBCACBC,     # FUN_00bcacbc(driver, handle, request, set, 0, 0): a queue's request played
}

# The jukebox's song through an area change (music/jukebox/jukebox_area.c):
# what FUN_00b7c4dc calls about the music
GAME_SYMBOLS |= {
    "area_sound_stop": 0x3119B0,        # FUN_003119b0(manager, how): the area is left: every player stopped
    "area_sound_wait": 0x3042A0,        # FUN_003042a0(manager): 1 once the effects have faded and no player is in use
    "area_sound_resume": 0x311598,      # FUN_00311598(manager): the arrival: the town's music step runs again
    "area_event_start": 0x2B3F04,       # FUN_002b3f04(game): the event that waits at the arrival
    "caravan_movie": 0xA2E640,          # FUN_00a2e640(lobby): the movie of a trip between villages, 0 none
}

# The Jukebox's row of the START menu (interface/mod_settings/touch_rows.c, music/jukebox/jukebox_menu.c jukebox_open)
GAME_SYMBOLS |= {
    "lobby_event": 0x9BF758,            # FUN_009bf758(lobby): 1 while an event runs or waits (+ 0x984C, + 0x982F)
    "facilities_held": 0x2A4A68,        # FUN_002a4a68(): the dispatcher FUN_009ecbf8 runs no facility
    "facility_frame_hide": 0x29B088,    # FUN_0029b088(): hides the GUI group at 0x109CDC8 + 0xC, its flag 8 cleared
}

# Battle music (music/battle/battle_pick.c, battle_pick.s)
GAME_SYMBOLS |= {
    "sound_fade_in": 0xBCCE60,          # FUN_00bcce60(driver, handle, request, -1; s0-s2; 3 words): a theme's fade in
    "monster_table_reset": 0x301880,    # FUN_00301880(manager): the sound manager's table of monsters emptied
}

# The jukebox's block in the card file (music/jukebox/jukebox_save_stub.s, save_patch.py)
GAME_SYMBOLS |= {
    "card_read": 0x2ADC98,              # FUN_002adc98(file task): the card file read into the save (1), or refused (0)
}

# HUD Layout's block in the card file (interface/hud_elements/hud_elements_stub.s) and the quest minimap's functions
# its editor runs while a menu is open (hud_elements.c hud_map_hide)
GAME_SYMBOLS |= {
    "card_sets_out": 0xC1AC78,          # FUN_00c1ac78(save, card + 0x75C78, 0x2C00): the save's sets -> the card
    "minimap_update": 0xB866DC,         # FUN_00b866dc(): the minimap's frame: its layouts and icons shown and placed
    "minimap_hide": 0xB98DDC,           # FUN_00b98ddc(): hides them (the quest HUD's hidden paths)
    "minimap_variants": 0x5A7F90,       # FUN_005a7f90(map): hides the map's other layouts
    # FUN_00b84170's other reasons to hide the minimap (besides an open menu, FUN_005e7108)
    "hud_panel_screen": 0xB84F38,       # FUN_00b84f38(panel): the panel layout's place of a panel; the map (6): 1 hides
    "minimap_camera_gate": 0xBFD744,    # FUN_00bfd744(*camera_control): 0 hides the HUD
    "minimap_quest_gate": 0x6B3CB8,     # FUN_006b3cb8(*quest_manager_4u): not 0 hides the HUD
}

# The jukebox's menu (music/jukebox/jukebox_menu.c): the house Felyne's lines, the list
# ui443 and its page counter, the GUI's frames, the exit event and the name keyboard as the equipment sets use it
GAME_SYMBOLS |= {
    "housekeeper_lines": 0xAA771C,      # FUN_00aa771c(obj): the menu's actions (facility + 0x228) and count (+ 0xC)
    "list_bind": 0x59E3AC,              # FUN_0059e3ac(list): ui443's panes looked up into the refs at obj + 0x12C8C
    "list_unbind": 0x59E44C,            # FUN_0059e44c(list): the list's groups closed
    "ribbon_title": 0xA5985C,           # FUN_00a5985c(obj, group hash, pane hash, file, message): a static text shown
    "page_counter": 0x288FAC,           # FUN_00288fac(x, y, page, pages, 0, 0): ui036's counter at (x, y), pages > 1
    "page_arrow_idle": 0x29F084,        # FUN_0029f084(sprite ref): a page arrow's flash fades, every frame
    "page_arrow_flash": 0x29EBAC,       # FUN_0029ebac(sprite ref): a page arrow flashes
    "page_turn_next": 0x28BAE0,         # FUN_0028bae0(): the page counter's next-page animation
    "page_turn_back": 0x28BABC,         # FUN_0028babc(): its previous-page animation
    "touch_owner": 0x289708,            # FUN_00289708(): the touch menus' shared owner (ui036), made once
    "touch_owner_close": 0x289544,      # FUN_00289544(): as the Gallery and the Song Select close their list
    "touch_panels": 0x28BFA0,           # FUN_0028bfa0(0): the lower screen's panels for the place, as the Gallery and
                                        # the Song Select open their list (0x9C5F74, 0x9F80F8)
    "gui_layer_set": 0x29DF10,          # FUN_0029df10(0xB): as the Song Select opens its list
    "menu_close_frames": 0x2A0778,      # FUN_002a0778(): as every Housekeeper screen closes
    "gui_event": 0x288F4C,              # FUN_00288f4c(kind): 1 when the GUI's event record holds an event of the kind
    "house_farewell": 0x9BCB90,         # FUN_009bcb90(obj, 1, 0): the house Felyne's farewell line (state 9 waits)
    "keyboard_open": 0x2B5788,          # FUN_002b5788(manager, 1, characters, 1): the name keyboard set up
    "keyboard_start": 0x2B59DC,         # FUN_002b59dc(manager, 0, text): opened on a text
    "keyboard_poll": 0x2B58E8,          # FUN_002b58e8(manager): 0 open, 1 accepted, -1 cancelled or blank
    "keyboard_text": 0x2AFC2C,          # FUN_002afc2c(manager): the typed text (manager + 0x2FC8)
    "keyboard_copy": 0x2B5F48,          # FUN_002b5f48(manager, out, text, width, width): at most `width` units
    "keyboard_close": 0x2B5DF8,         # FUN_002b5df8(manager): closes an open keyboard
}

# Heavenfall Beta's sidecars (save/beta_sidecar.c, beta_sidecar.s): the file
# manager's requests made at once, and the two copies the join sites replace. file_manager and save_control are named
# again here (the same addresses) so that this feature needs no other's entries.
GAME_SYMBOLS |= {
    "file_manager": 0x104DEB0,          # the variable holding the file thread's manager
    "save_control": 0xFCF7EC,           # the variable holding the save object
    "file_task": 0xF31FC4,              # the variable holding the file task (FUN_005dd674's DAT_005dd7b0)
    "file_request_entry": 0xC19E14,     # FUN_00c19e14(entry, name, buffer, size, flags): a request's file
    "file_read_sync": 0xC1A424,         # FUN_00c1a424(manager, entries, count, archive)
    "file_write_sync": 0xC1A48C,        # FUN_00c1a48c(manager, entries, count, archive, check_free, commit)
    "file_delete_sync": 0xC17ED0,       # FUN_00c17ed0(manager, entries, count, archive, commit)
    "file_exists_sync": 0xC19CE8,       # FUN_00c19ce8(manager, name, archive, &found): 0 when asked
    "file_thread_wait": 0xC17FB8,       # FUN_00c17fb8(thread): until the file thread runs no handler
    "file_extdata_set": 0xC195FC,       # FUN_00c195fc(manager, id): manager + 0x20 = id when it mounts
    "save_copy_in": 0xC27830,           # FUN_00c27830(save, buffer + 8, 0x12600): the file's data -> the save data
    "card_sets_in": 0xC1AC68,           # FUN_00c1ac68(save, card + 0x75C78, 0x2C00): the card's sets -> the save
    "save_sum_cipher": 0x2ABCAC,        # FUN_002abcac(task, file, size, 1): the sum at + 4, then the XOR stream
    "save_file_message": 0x2AB8D0,      # FUN_002ab8d0(file task, text of Save, kind): a message of the save's
    "save_blowfish": 0x2AB9B0,          # FUN_002ab9b0(task, file, size): Blowfish on (FUN_002abe04's last step)
}

# Layered Sets and Combined Sets' save (equipment/layered/layered_sets_save.c, layered_sets_save.s): the card's builder
# its store stub calls in the game's place, and the equipment sets' records its tag is made of
GAME_SYMBOLS |= {
    "card_build": 0x2ADEDC,             # FUN_002adedc(file task): the card file built into the task's buffer
    "equipment_set": 0xC1B028,          # FUN_00c1b028(save, save data, index): set `index`'s record (0x56), 0 past 39
}

# XX's gimmick motions (equipment/mhgen/xx_gimmick.c, xx_gimmick.s): FUN_003518e8's calls, the gimmick's update and
# destructor, rMotionList's type
GAME_SYMBOLS |= {
    "motion_list_motion": 0xCD7BD8,     # FUN_00cd7bd8(list, slot): the slot's motion (list + 0x64), 0 for none
    "track_state_init": 0xAE98E0,       # FUN_00ae98e0(state[4], track): a track's sampling state
    "track_sample": 0xAEA788,           # FUN_00aea788(state; s0 frame): the track's value at the frame, in s0-s3
    "joint_set_scale": 0x960270,        # FUN_00960270(joint, vec): + 0x68 = x, y, z, 0
    "motion_list_dti": 0x10E7570,       # rMotionList's DTI (FUN_00350828 asks sResource for the gimmick's list)
    "gimmick_update": 0x34C728,         # FUN_0034c728(gimmick): the weapon gimmick's motions, a frame
    "gimmick_dtor": 0x356C84,           # FUN_00356c84(gimmick): releases its list (+ 0x27C), returns the gimmick
}

# The skills of a set kept (interface/weapon_tree/skill_memo.c): the
# game's call it makes for a set it has not kept
GAME_SYMBOLS |= {
    "set_skills": 0x2F304C,     # FUN_002f304c(manager, pieces, ids, points, kinds): the active skills of seven pieces
}

# The Difficulty overhaul (gameplay/difficulty/difficulty.c, difficulty_stub.s, difficulty_health.s): the large
# monster's maximum health its hook calls (the update's
# and the base games'; MH4G has no such function: curated/version_hooks.json), the quest manager's readers its snapshot
# asks and the quest scene's setup call its hook replaces
GAME_SYMBOLS |= {
    "enemy_max_health": 0x934060,   # FUN_00934060(monster, base): em+0x3EC = base x the hp record (Caravan x0.8, 0.9)
    "quest_header": 0x69DCC4,       # FUN_0069dcc4(qm): the loaded quest's header (+0x22 stars, +0x24 map), 0 for none
    "quest_is_guild": 0x6A2664,     # FUN_006a2664(qm, id): 1 for the Guild Quest ids (45100-45109, 45200-45215)
    "quest_scene_copy": 0x6A92D0,   # FUN_006a92d0(qm): the quest scene's setup copies the loaded quest's words
}

# The Long Sword's Ultimate Move (gameplay/ultimate/long_sword/long_sword.c, long_sword_stub.s; docs/gameplay/
# ultimate_moves.md, "The Long Sword"): the helpers of the class's own action handlers (FUN_00caa434, the Spirit Blades)
# and the places its stubs go back to
GAME_SYMBOLS |= {
    "hunter_motion_ended": 0xB08FDC,    # FUN_00b08fdc(hunter): non-zero once the motion has played to its end
    "hunter_frame_crossed": 0xB0A448,   # FUN_00b0a448(hunter, mode, 0; s0, s1): mode 0, the clip crossed s0 this update
    "hunter_attack_begin": 0xB22734,    # FUN_00b22734(hunter, 0, 1, 0): an attack action's start (p + 0x370, pw + 0xF0)
    "hunter_attack_arm": 0xB327F4,      # FUN_00b327f4(hunter, record, kind, slot, flags): arms pw + 0x164's record
    "hunter_set_1b0": 0xB4239C,         # FUN_00b4239c(hunter; s0): pw + 0x1B0 = s0
    "hunter_list_install": 0xB6B01C,    # FUN_00b6b01c(hunter, list, delay): the action's transition list
    "ls_spirit_change": 0xB34564,       # FUN_00b34564(hunter, delta): the Spirit gauge, clamped to 0-100
    "ls_spirit_flash": 0xCA9C78,        # FUN_00ca9c78(hunter, 0): the Spirit Blades' red flash as they start
    "ls_playing": 0xCAB97C,             # FUN_00cab97c(hunter; s0 -1.0): the Long Sword's update while an attack plays
    "hunter_camera_shake": 0xB3265C,    # FUN_00b3265c(hunter, kind, force): the camera shake at the hunter (sMhCamera's
                                        # request FUN_00bfe9dc), for the console's own hunter in the camera's area
    "ls_dispatch_default": 0xCA9B6C,    # FUN_00ca9444's generic case: mov r0, r4; pop; b FUN_00b1680c
    "guard_test_refused": 0xB6C520,     # FUN_00b6c210's `mov r0, #0` and return: not guarded
    "guard_test_return": 0xB6C4C4,      # FUN_00b6c210's epilogue `ldmia sp!, {r4-r10, pc}`: returns r0
    "hunter_stick_in": 0xB2B21C,        # FUN_00b2b21c(hunter, stick, from, to, relative): the stick tilted (length 0x32
                                        # up) with its angle, as the hunter faces (relative 1), in [from, to]
    "condition_false": 0xB250F0,        # FUN_00b249f4's `mov r0, #0` and return: a transition condition not met
    "condition_true": 0xB250F8,         # ... its `mov r0, #1` and return: met
    "bounce_spirit": 0xCABA64,          # FUN_00cab97c's case of the Spirit Blades: a deflected hit bounces only when
                                        # FUN_00b4440c says a live hit must (`cpy r0, r8; bl FUN_00b4440c`)
    "bounce_default": 0xCABA78,         # ... its default case `mov r5, #0`: a deflected hit bounces (act 4:15)
    # Ultimate Moves clear the interrupted motion's effects (ultimate/fxclear.h): an event id's effect path
    # as the MEF's play FUN_00391b50 (mef_play_4u) finds it, through its own literals (the ports retarget some)
    "mef_element_4u": 0x390C70,         # FUN_00390c70(component, kind, sub, element, u16 *out): the list's element
    "mef_range_4u": 0x390F20,           # FUN_00390f20(component, n, ranges, u16 *out): 1 when n names a range
    "mef_play_kind_lists": 0x392310,    # FUN_00391b50's literal: the u16 effect list of each record kind
    "mef_play_ranges_b": 0x392314,      # ... kind 0xB's list ranges
    "mef_play_ranges_c": 0x392318,      # ... kind 0xC's
    "mef_play_ranges_monster": 0x39231C,    # ... kind 5's (a monster's lists: effect_list.MONSTER_LISTS)
    "effect_fetch_paths": 0xC0A320,     # FUN_00c0a2f8's literal: the path table (effect_list.PATH_TABLE)
}
# The Insect Glaive's Ultimate Move (gameplay/ultimate/insect_glaive/insect_glaive.c, insect_glaive_stub.s; docs/
# gameplay/ultimate_moves.md, "The Insect Glaive"): the place its stub goes back to and the kinsect's stamina (the
# hunter's helpers are the Long Sword's and the ports')
GAME_SYMBOLS |= {
    "ig_dispatch_default": 0xCBF648,    # FUN_00cbed00's generic case: mov r0, r4; pop; b FUN_00b1680c
    "kinsect_stat": 0xB31304,           # FUN_00b31304(hunter, stat): combat stat of this hunter's kinsect
    "kinsect_stamina_change": 0xB3AF2C,  # FUN_00b3af2c(hunter, delta): pw + 0x934 for class 13, clamped at 0 (vtable
                                        # + 0xBC as a change empties it); MH XX's 0x10803AD4
}

# Dual Blades: group 4 fallback, idle return, Demon Mode and the read-only geometry of FUN_00bf0d14.
GAME_SYMBOLS |= {
    "db_dispatch_default": 0xCB8224,
    "db_end_idle_resume": 0xB40400,
    "db_has_stamina": 0xB1F528,       # extra condition 0x3D
    "db_command": 0xB24374,           # command 5 in FUN_00cb7604
    "db_slot": 0xCB7574,              # native vt+0xD0
    "db_clear_resume": 0xB1C664,      # after the displaced load in FUN_00b1c660
    "db_packet_return": 0xB25950,     # FUN_00b258f0 after applying Demon bit 0
    "db_demon_set": 0xB6AFA4,
    "db_demon_burst": 0xCB77BC,
    "db_demon": 0xB64380,
    "db_body_shape": 0xBE9AF8,
    "db_attack_shape": 0xBE9A3C,
    "db_sphere_overlap": 0x5A54DC,
    "db_capsule_overlap": 0x5A4EB0,
    "db_shape3_overlap": 0x5A52C4,
}

# The Charge Blade's (gameplay/ultimate/charge_blade/charge_blade.c)
GAME_SYMBOLS |= {
    "cb_dispatch_default": 0xCC3754,    # FUN_00cc30c0's generic case: pop; b FUN_00b1680c, the hunter in r0
    "cb_shield_glow": 0xCC2A48,         # FUN_00cc2a48(hunter, off): the shield's glow by its state, p + 0x36E
    "cb_window_flags": 0xCC2934,        # FUN_00cc2934(hunter, motion; s0 from, s1 to): a guard point, its step in p + 7
    "hunter_hit_quality": 0xB1FB04,     # FUN_00b1fb04(hunter): how the hit of this update landed, 0xFF none
    "reaction_blocked": 0xB46480,       # FUN_00b46480(hunter, kind): 1 when the super armour ignores that reaction
    "weapon_sound_on_joint": 0x2FCE0C,  # FUN_002fce0c(control, bank, id, hunter, joint, area, -2)
    "weapon_parts_hold_by_motion_a": 0x354D3C,  # FUN_00354d3c(shield, motion, hunter; s0 frame): its rest pose
    "weapon_motion_sample": 0x3518E8,   # FUN_003518e8(weapon, slot, 1 shield; s0 frame): a pose of the class's `wg14`
}

# The Insect Glaive's Ultimate Move, the kinsect's side (gameplay/ultimate/insect_glaive/kinsect.c; docs/gameplay/
# ultimate_moves.md, "The Insect Glaive"): MH4U's kinsect (k = hunter + 0xACE0) helpers its flight runs on
GAME_SYMBOLS |= {
    "kinsect_state_set": 0x341138,      # FUN_00341138(k, group, no): the state, its phase and target flags cleared
    "kinsect_arm": 0x341168,            # FUN_00341168(k, record, mode): k + 0xEA0's attack from the literal 0x341394's
                                        # records, MV x power, the element (x1.5 in mode 1)
    "kinsect_command": 0x33DBF0,        # FUN_0033dbf0(k, command): command 0 recalls ((0,2)) with the recall's glow
    "kinsect_leave_arm": 0x340554,      # FUN_00340554(k, mode): phase 0 of a shot: off the arm, its sound
    "kinsect_glow": 0x33F5B4,           # FUN_0033f5b4(k, recall): the owner's colour glow (0 shot, 1 recall)
    "kinsect_target": 0x33EE00,         # FUN_0033ee00(k, out): the owner's mark or 1300 ahead; others' pw + 0x968
    "kinsect_turn": 0x33F490,           # FUN_0033f490(k, target, turn): the yaw toward the target, at most turn/step
    "kinsect_move": 0x33D8D0,           # FUN_0033d8d0(k; s0 speed): forward along its rotation, times the step
    "kinsect_wall": 0x33F52C,           # FUN_0033f52c(k): a wall between its last and new position: (1,2), true
    "kinsect_path": 0x33D7B0,           # FUN_0033d7b0(k, path, start): its motion path
    "kinsect_pose_tail": 0x33F000,      # FUN_0033f000(k): joint 1's pose (a bob while off the arm)
    "kinsect_wings_open": 0x3413A8,     # FUN_003413a8(k): the wings out (FUN_00340554's phase 0)
    "model_joint_wpos": 0xB054AC,       # FUN_00b054ac(model, joint): the joint's world position (float *)
    "kinsect_list": 0xCBFE48,           # FUN_00cbfe48(hunter, mode): an act that aims (1), recalls (2) or either (0)
    "extract_gather": 0xB379FC,         # FUN_00b379fc(hunter, kind): the kinsect carries a part's extract (0: none)
    "effect_request_kinsect": 0xC0CF8C,  # FUN_00c0cf8c(request): a 0x68-byte effect request's defaults
    "camera_shake_kind": 0xBFDED0,      # FUN_00bfded0(camera, kind): sMhCamera's shake of a kind
    "sound_common_at_pos": 0x312730,    # FUN_00312730(sound, id, position, area): the common bank (sound + 0xA0)'s
                                        # request, kind 3, at a position; FUN_00be815c's hit sounds (area 0xFF)
}
# Thunderlord Zinogre's MH4U engine calls (phase G2s; each read side by side with the MH XX function the comment names)
GAME_SYMBOLS |= {
    "enemy_create_property": 0x927A10,      # 0x891B04 (a `b` to uEnemy's slot 4, 0x89A834): the base's property list
    "enemy_em4c0_set_1": 0x934508,          # 0x8BD174: em+0x538 = 1 (XX em+0x4F8)
    "enemy_em58c8_set": 0x92213C,           # 0x8AEB4C: em+0x7A1A = 1 and the u16 em+0x7A18 = n (XX em+0x58B2 / 0x58B0)
    "enemy_homing_point_approach": 0x936AC0,   # 0x8BF430: a point toward homing point 0, its yaw
    "enemy_is_charged": 0x90F90C,           # 0x8A04D8: the byte em+0x7E6B (XX em+0x5997)
    "enemy_level_record": 0x92C81C,         # 0x8B5098: the 32-byte level record of byte em+0x414+kind (XX em+0x38C)
    "enemy_pop_remove_id": 0x926014,        # 0x8BEAF0's body: removes the gathering point of an id (sxth id)
    "enemy_rage_multipliers": 0x922D1C,     # 0x8AF138: the rage multipliers em+0x3FC / 0x400 (= rage_recompute)
    "enemy_rage_speed_factor": 0x9472A4,    # 0x8D1064: the speed factor em+0x404 from the tuning's rage table
    "enemy_set_em59ec_clear40": 0x94C5C4,   # 0x8D94E0: em+0x7EAC = v, then enemy_flags_clear(this, 0x40)
    "enemy_set_tuning_entry": 0x9162F8,     # 0x8A4990: em+0x78BD = n, then its load
    "enemy_status_rec08_bit6": 0x9306D0,    # 0x8B85E0: bit 6 of the ground record's flags (XX this+0xD08, em+0x5F8)
    "festachar_update_transform": 0xB05934,   # 0x1E36F0 (B1's adapter): the unit's transform, then slots 0x4C / 0x50
    "joint_set_vector": 0x960270,           # 0x94E808: a joint's vector (the same code as joint_set_scale)
    "model_update_matrix": 0x95BB38,        # 0x949A70
    "mt_property_new": 0x3428AC,            # 0x412990: a 0x38-byte MtProperty node from the pool
    "pop_find_by_id": 0x5B90C0,             # 0xAC73F8: (sPop, id) -> the gathering point or 0
    "s_pop_ptr": 0xFB8A1C,                  # 0xD2F810: the variable holding sPop
}
# ... and phase G2's: the fast sine's table base 18 reads (the
# same literal pool as XX's 0xDA5CE8: 2 pi, 4096 / 2 pi, 1.5 x 2^23, then the table; 0x314AA8), and the gathering point
# MH4U's own Zinogre makes in the reactions where XX's 0x8C113C makes his (uEm048's slot 47, 0x857908)
GAME_SYMBOLS |= {
    "mt_sin_table": 0x10DE258,              # 0xDA5CE8 (.bss): the fast sine's table, 4096 floats a turn
    "pop_create_at": 0x9357EC,              # (this, point record, position, area, 1) -> the gathering point's id
    "zinogre_gather_point": 0xFEC644,       # the point record uEm048 passes it (its literal 0x8579C4)
}
