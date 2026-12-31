"""Executable and pack variable declarations (`VARIABLES`)."""

from core.game.executable.blocks.spec import PORT, TOWN, VariableSpec
from core.game.executable.blocks.exclusives import EXCLUSIVE_VARIABLES
from core.game.executable.blocks.felyne_wire import FELYNE_WIRE, ONLINE_STATE, ONLINE_STATE_SIZE
from core.game.executable.blocks.constants import (
    ANTI_FLINCH,
    BUTTON_ICONS,
    BUTTON_ICONS_STATE_SIZE,
    ASPECT_RATIO,
    AUTOTARGET,
    AUTOTARGET_STATE_SIZE,
    BATTLE_MUSIC,
    BATTLE_MUSIC_STATE_SIZE,
    BOLTREAVER_PULL,
    BUBBLEBLIGHT,
    CUSTOM_SONGS,
    CUSTOM_SONGS_STATE_SIZE,
    DAMAGE_MULTIPLIERS,
    DAMAGE_NUMBERS,
    DAMAGE_NUMBERS_STATE_SIZE,
    DIFFICULTY,
    DIFFICULTY_STATE_SIZE,
    GAME_GUI,
    HORN_SONGS,
    HORN_SONGS_STATE_SIZE,
    HUD_ELEMENTS_STATE_SIZE,
    INSTANT_GATHER,
    INSTANT_GATHER_STATE_SIZE,
    ITEM_MARKS,
    ITEM_MARKS_STATE_SIZE,
    JAPANESE_KEYBOARD_STATE_SIZE,
    JAPANESE_TEXT,
    LETTERS_STATE_SIZE,
    JUKEBOX,
    JUKEBOX_MENU_SIZE,
    JUKEBOX_STATE_SIZE,
    MODERN_CAMERA,
    MODERN_CAMERA_STATE_SIZE,
    MOD_SETTINGS,
    RADIAL_MENU,
    RARE_EXCHANGE,
    SEND_ALL_BOX,
    SINGLE_SCREEN,
    SKILL_MEMO,
    SKILL_MEMO_STATE_SIZE,
    SPLIT_ROMFS,
    TOUCH_ROWS_STATE_SIZE,
    TRAP_REMOVE,
    TRAP_REMOVE_STATE_SIZE,
    ULTIMATE_RING,
    ULTIMATE_RING_STATE_SIZE,
    WEAPON_TREE,
    WEAPON_TREE_PRELOAD_SIZE,
    WEAPON_TREE_STATE_SIZE,
    XX_GIMMICK_STATE_SIZE,
)
from core.game.executable.blocks.edit_character import EDIT_CHARACTER_VARIABLES
from core.game.executable.blocks.pack_slots import (
    BETA_SIDECAR,
    BETA_SIDECAR_CARD_SIZE,
    BETA_SIDECAR_STATE_SIZE,
    CARAVAN_NET,
    CARAVAN_NET_STATE_SIZE,
    CHEATS_ALLOWED_SIZE,
    CHEATS_GATE,
    EVERWOOD_SPECIES,
    EVERWOOD_SPECIES_RECORDS_SIZE,
    EXPEDITION_POST,
    EXPEDITION_POST_STATE_SIZE,
    FOG_DEBUG_STATE_SIZE,
    HUD_REQUEST_SIZE,
    HUD_VIEW_SIZE,
    LAUNCHER_FILES,
    LAUNCHER_FILES_STATE_SIZE,
    LAUNCHER_GATE,
    LAUNCHER_OPTIONS_SIZE,
    LAYERED_SETS,
    LAYERED_SETS_IMAGE_SIZE,
    LAYERED_SETS_STATE_SIZE,
    CHARGE_BLADE_STATE_SIZE,
    DUAL_BLADES_STATE_SIZE,
    INSECT_GLAIVE_STATE_SIZE,
    INSECT_GLAIVE_KINSECT_STATE_SIZE,
    LONG_SWORD_STATE_SIZE,
    MEMORY_DIAG,
    MEMORY_DIAG_LOG_SIZE,
    MISTY_FOG_DEBUG,
    MOD_MAILBOX,
    MOD_MAILBOX_SIZE,
    PACKS,
    PACK_BUSY,
    PACK_STATE_BYTES,
    SCENE_GATE_STATE_SIZE,
    SEAMLESS_COOP,
    SOUND_LATCH,
    SOUND_LATCH_LOG_SIZE,
    SOUND_WATCH_LOG_SIZE,
    STORY_CUTSCENES,
    STORY_CUTSCENES_STATE_SIZE,
    STORY_NOTICES,
    STORY_NOTICES_STATE_SIZE,
    SYNC_DIAG,
    SYNC_DIAG_LOG_SIZE,
    TRIO_DIAG,
    TRIO_DIAG_LOG_SIZE,
    MONSTER_DEBUG,
    ULTIMATE,
    ULTIMATE_DEBUG,
    ULTIMATE_DEBUG_STATE_SIZE,
    ULTIMATE_STATE_SIZE,
    ULTIMATE_TUNE_SIZE,
)

VARIABLES = (
    # single_screen_keyboard.s: the key the virtual finger is on (+0) and whether its lit look is on (+4); in the 8
    # bytes bss_tail's first aligned variable leaves unused (no other room)
    # The rectangle of the sub-view being opened, moved with the interface (cheats/aspect_ratio.c); FUN_00aee0f0 copies
    # it
    VariableSpec("aspect_state", ASPECT_RATIO, 16),
    VariableSpec("aspect_way", ASPECT_RATIO, 4),
    # ... and the way past the installer's at the top and the bottom (a taller interface), which HUD Layout's editor
    # keeps its elements in (B366)
    VariableSpec("aspect_rise", ASPECT_RATIO, 4),
    # ... and what it moves a group to a side of the wider picture, 200 (w - 1), which the single-screen frames add to
    # a set framed on another side than the aspect table's (single_screen_frames.c, a frame's way; B450)
    VariableSpec("aspect_side_way", ASPECT_RATIO, 4),
    VariableSpec("mod_settings_state", MOD_SETTINGS, 8),
    VariableSpec("aspect_list_state", MOD_SETTINGS, 4),
    VariableSpec("option_list_state", MOD_SETTINGS, 4),
    # HUD Layout's choices, their owner and the editor (hud_elements.h struct hud_state); patch_hud_elements reserves it
    VariableSpec("hud_elements_state", MOD_SETTINGS, HUD_ELEMENTS_STATE_SIZE, region="ext_vars"),
    # mod_options.c struct mod_options_state: its 108 bytes as before, then the card zone's values (card_values)
    VariableSpec("exclusive_requested_set", MOD_SETTINGS, 2 * 88, region="ext_vars"),
    VariableSpec("mod_options_state", MOD_SETTINGS, 128, region="ext_vars"),
    VariableSpec("appearance_peek_state", MOD_SETTINGS, 4, region="ext_vars"),   # appearance_peek.c struct peek_state
    # touch_rows.c struct touch_rows_state: the page's line table, its touch rows, a panel's list, the pick waiting for
    # the menu to close
    VariableSpec("touch_rows_state", MOD_SETTINGS, TOUCH_ROWS_STATE_SIZE, region="ext_vars"),
    # Absolute vertical extension of the picture and single-screen chat controls.
    VariableSpec("aspect_side_rise", ASPECT_RATIO, 4, region="ext_vars"),
    VariableSpec("aspect_view_centred", ASPECT_RATIO, 4, region="ext_vars"),  # ... a view it leaves in the middle
    VariableSpec("chat_state", SINGLE_SCREEN, 20, region="ext_vars"),
    # keyboard.c struct japanese_keyboard_state: whether the Japanese keyboard is on, and what the usual one had
    VariableSpec("japanese_keyboard_state", JAPANESE_TEXT, JAPANESE_KEYBOARD_STATE_SIZE, region="ext_vars"),
    # letters.c struct letters_state: the second font while it is in memory, and what the game's texts show
    VariableSpec("letters_state", JAPANESE_TEXT, LETTERS_STATE_SIZE, region="ext_vars"),
    # appearance_peek.c took view 0 from the main GUI manager; the game GUI engine (single-screen mode) then does not
    # give it back
    VariableSpec("top_screen_hidden", MOD_SETTINGS, 4),
    VariableSpec("fps_carry_state", MOD_SETTINGS, 4),     # mod_options.c: the frame rate's credit, a float
    VariableSpec("anti_flinch_work", ANTI_FLINCH, 4, region="ext_vars"),  # local work with the injected timer
    VariableSpec("button_icons_state", BUTTON_ICONS, BUTTON_ICONS_STATE_SIZE, region="ext_vars"),
    VariableSpec("keyboard_finger", SINGLE_SCREEN, 8, align=8),
    VariableSpec("target_request", "touchless_target", 4),  # dpad_filter.s -> target_button.s
    VariableSpec("fast_text_state", "fast_text", 8),        # fast_text.s: calls while B is held, last result
    VariableSpec("fast_gathering_state", "fast_gathering", 4),  # fast_gathering.s: the mPlayerSpeed it last wrote
    VariableSpec("select_kick_state", "select_kick", 4),     # select_kick.c: Select held (1), seen by the menu (2)
    VariableSpec("select_kick_keep", "select_kick", 4, region="ext_vars"),  # ... a screen takes Select
    # death_camera_skip.c, intro_skip.c -> select_kick.c: frames left in which START belongs to the death camera or to
    # the touch screen's Skip
    VariableSpec("death_camera_skip_state", "skip_death_camera", 4),
    # bubbleblight.s: the local hunter's bubbles (+0 state, +4 timer, +8 unused) and bubble_bind.s' slide velocity
    # (x, z) of the large bubbles at +8 / +12 (`bubble_state + 8`): one variable, because bss_tail had 4 bytes left
    VariableSpec("bubble_state", BUBBLEBLIGHT, 16),
    # split_romfs.c: `mod:` mounted (+0: 0 not tried yet, 1 mounted, 2 not mounted), its buffer (+4) and size (+8), the
    # game data's archive path while the game mounts `rom:` (+12, else 0)
    VariableSpec("split_romfs_state", SPLIT_ROMFS, 16),
    # The looks worn: written by the selector, read by the
    # render.
    VariableSpec("layered_state", "layered_equipment", 0x3C),
    VariableSpec("layered_ui", "layered_equipment", 0x68),     # layered.h: struct ui
    VariableSpec("layered_preview", "layered_equipment", 0x68),  # layered.h: struct preview
    # Default colour lookups for four models per armour part and gender (layered_selector.c).
    VariableSpec("layered_palette_cache", "layered_equipment", 5 * 2 * 4 * 4, region="ext_vars"),
    # single_screen_prompt.s reads it (HELP_FLAGS): non-zero while a forge-style screen of Layered Gear is on, which
    # closes the help strips (layered.h screens_open); the Rare Materials Exchange does not use it
    VariableSpec("screens_open", SINGLE_SCREEN, 4),
    # single_screen_prompt.s reads it too (HELP_WHEN_FLAGS): non-zero while Layered Sets' or Combined Sets' list is up,
    # whose help line has a place of its own (layered_sets.c)
    VariableSpec("sets_open", SINGLE_SCREEN, 4),
    # single_screen_frames.c: non-zero once the frames' late pass (before the render, in front of the game GUI engine)
    # ran since the last pad update, whose pass it then skips
    VariableSpec("frames_late", SINGLE_SCREEN, 4),
    # Single-screen render only. Pass candidate slot numbers directly to the GUI engine.
    VariableSpec("game_gui_frame_slots", SINGLE_SCREEN, 200, region="ext_vars"),
    VariableSpec("layered_debug", "layered_equipment", 8),     # layered_selector.c: struct debug (probes)
    # struct select: the title's hunter select screen, its hunters wear their slots' looks (bss_tail is full: its
    # 8 bytes came from layered_debug, whose counters became u16)
    VariableSpec("layered_select", "layered_equipment", 8),
    # The looks the other players sent (layered.h struct remote: the hash of what was sent, the sequence, 4 entries)
    VariableSpec("layered_remote", "layered_equipment", 216),
    # The render of the other players' looks (layered.h struct render): the quest's snapshot of their entries and what
    # each hall hunter was last dressed with
    VariableSpec("layered_render", "layered_equipment", 72),
    VariableSpec("felyne_ui", "layered_equipment", 20),        # felyne_looks.h: struct felyne_ui
    # Layered Gear's switch in the game (layered_switch.c struct layered_switch): the value the town's hunters were
    # dressed with, the one a quest's preload took, a re-dress of the local hunter waiting for its load
    VariableSpec("layered_switch", "layered_equipment", 4),
    # The Caravan's quests in the Hall (caravan_hall.c struct caravan_hall_state): the archive held during the load,
    # the load's flag and the counter's view. Resident: the view outlives a reload of the town's pack
    VariableSpec("caravan_hall_state", "caravan_hall", 12),
    # The village join card at the quest girl's cards (caravan_hall.c struct caravan_hall_join): its slot, the frame's
    # flags, its touch keys and box, the board it opened and the counter to go back to; the town pack zeroes it (no
    # card) at each load
    VariableSpec("caravan_hall_join", "caravan_hall", 112, region="ext_vars", scene=TOWN),
    # The Guild Card (layered_card.c struct card): the card its 3D hunter was last built from
    VariableSpec("layered_card", "layered_equipment", 8),
    # The item box's Layered Gear line (layered_box.c struct box_line_state): the line of the box last opened, or none
    VariableSpec("layered_box", "layered_equipment", 4),
    # Layered Sets and Combined Sets (layered_sets.c): the box's column and list (layered.h struct sets_ui), resident
    # for the resident hooks' marks; the records the list screen reads, 40 of the game's 0x56 bytes (town only)
    VariableSpec("layered_sets_ui", "layered_equipment", 36, region="ext_vars"),
    VariableSpec("layered_sets_shadow", "layered_equipment", 40 * 0x56, region="ext_vars", scene=TOWN),
    # rare_exchange.c's struct xui, which only it uses: the town's pack's, zeroed each time the pack loads
    VariableSpec("exchange_ui", RARE_EXCHANGE, 72, region="ext_vars", scene=TOWN),
    # Layered Gear's search (layered_forge.c struct search_state: the query, its folded masks, the results and, while
    # it runs, each index term's answer): the town's pack's
    VariableSpec("layered_search", "layered_equipment", 20320, region="ext_vars", scene=TOWN),
    # The game GUI recorder's frame counters (u32 started, done): only the
    # recording probe writes them (tools/ui/ui_probe.py, block gui_frame_marks_probe), never the product. Not a debug
    # variable: the product's own telemetry writes the debug place (Alatreon's shell log); its room came from halving
    # that log's ground ring.
    VariableSpec("gui_frame_marks", "game gui recorder (the recording probe)", 8),
    # The game GUI engine's state (interface/game_gui/game_gui_engine.c, struct state): frames run, the screen chosen
    # (index + 1) for the draw's hook, the watched group's + 0x44 (probes) and the groups of the table met in the last
    # frame
    VariableSpec("game_gui_state", GAME_GUI, 16),
    # The photo mode (interface/game_gui/game_gui_engine.c, struct photo): on (+0, the Guild Card's GUI hidden but the
    # characters, the sky and the greeting), and the raw pad bits it hid from the game last frame (+4)
    VariableSpec("game_gui_photo", GAME_GUI, 8),
    VariableSpec("game_gui_awards", GAME_GUI, 8, region="ext_vars"),
    # The name keyboard is open (interface/game_gui/game_gui_engine.c, gui_engine_frame): u32, its line + 1 while a
    # keyboard's group is shown on the top screen, when the draw's hook leaves out the earlier lines' groups there
    VariableSpec("game_gui_keyboard", GAME_GUI, 4),
    # The box's View Mode (interface/game_gui/game_gui_engine.c, struct view_mode): the box menu FUN_00a8bb9c last ran
    # with (+0) and the engine's frames then (+4); single-screen mode only
    VariableSpec("game_gui_view_mode", GAME_GUI, 8),
    # The last help line FUN_00298560 was asked to write (interface/single_screen/executable/
    # single_screen_prompt_quiet.c): kind << 24 | file << 16 | message
    VariableSpec("help_written", SINGLE_SCREEN, 4),
    # The item wheel's state (interface/radial_menu/radial_wheel.c, struct state): the hunter whose use awaits its
    # result (+0), whether the stick came back since the wheel opened or fired (+4), whether the wheel was open last
    # frame (+5), the frames the stick has held one sector (+6) and that sector (+7), the hunter whose item waits for
    # the sheathe (+8) with its time left (+0xC), the actions last seen (+0x10, +0x14) and the item (+0x18); and its
    # diagnostics (struct debug: last angle, magnitude, sector, open flag, uses fired and refused, last item and slot,
    # calls, what the queue did, the aims and cancels of a flick, Auto-Combine's combines and failures and its last
    # mask), which tools/inspect/citra_state.py reads from a save state. Both are written in the product: not debug
    # variables. All of the wheel's are in the extension's variables (the game's .bss is full); patch_radial_menu
    # reserves them.
    VariableSpec("radial_state", RADIAL_MENU, 44, region="ext_vars"),
    VariableSpec("radial_debug", RADIAL_MENU, 64, region="ext_vars"),
    # The wheel's picture (interface/radial_menu/radial_draw.c, struct draw_state): the group it painted and the
    # hunter and open flag the input update left for the quest's frame, what each slot, the chosen slot, the big name
    # and the position last showed, whether the group is shown, the frames a change was left undone for lack of room
    # in the pane pool, the slots painted and the sector the wheel gave for the gold
    VariableSpec("radial_draw_state", RADIAL_MENU, 48, region="ext_vars"),
    # The wheel's picture in Edit Slots (radial_draw.c, struct menu_state): the same fields for ui020's group, then the
    # layout last shown, the frame's parts it hid, whether it cleared the group's cache flag and whether its root shows
    VariableSpec("radial_menu_state", RADIAL_MENU, 52, region="ext_vars"),
    # The Radial Menu's screens (interface/radial_menu/radial_editor.c, struct radial_editor_state): level and rows
    VariableSpec("radial_editor_state", RADIAL_MENU, 8, region="ext_vars"),
    # Edit Slots' hold on the C-stick (radial_choices.h radial_stick_hold): the hunter's frames left during which the
    # camera does not see the C-stick, set by radial_editor.c each frame Edit Slots is open and counted down by
    # radial_wheel.c
    VariableSpec("radial_stick_hold", RADIAL_MENU, 4, region="ext_vars"),
    # The wheel's hold on ZR (radial_wheel.c, struct zr): the pad updates its claim lasts (set by the hunter's frame
    # with L held and the trigger ZR), ZR held at the last raw read, ZR taken from the game until it is released, a
    # press the wheel has not used or dropped yet, and the pad updates its hold with the console's L lasts (set by the
    # hunter's frame with the trigger ZR)
    VariableSpec("radial_zr", RADIAL_MENU, 8, region="ext_vars"),
    VariableSpec("face_dump", "target_face (FACE_DEBUG)", 0x20, align=0x10, debug=True),
    # +0 next entry, +4 call count, +0x10 last values (16 bytes), +0x20 ring of 88 entries of 32 bytes (100 until
    # the merge of xx and main, whose variables left bss_tail no room for more).
    VariableSpec("input_log", "research/probes/asm/input_event_log.s", 0x20 + 88 * 0x20, align=0x10, debug=True),
    # calls per candidate (canary_probe.py)
    VariableSpec("canary_hits", "research/probes/asm/canary.s", 12 * 4, debug=True),
    # Header 0x20, ring of 128 events of 8 bytes, snapshot (0x250 bytes) and 24 page checksums (save_flag_probe.py).
    VariableSpec("save_flag_log", "research/probes/asm/save_flag_log.s", 0x20 + 128 * 8 + 0x250 + 24 * 4, align=0x10,
                 debug=True),
    # Header 0x30, rings of 50 speed entries and 38 music entries of 32 bytes (hunt_probe.py; 56 and 42 until the merge
    # of xx and main, whose variables left bss_tail no room for more).
    VariableSpec("hunt_log", "research/probes/asm/hunt_log.s", 0x30 + (50 + 38) * 0x20, align=0x10, debug=True),
    # The Alatreon probes' telemetry (core/monsters/porting/sdk/telemetry.h, struct probe_log).
    VariableSpec("alatreon_probe", "alatreon (probes, research/probes/alatreon_probe.py)", 0xA20, align=0x10,
                 debug=True),
    # Ported monsters write this log even during a probe. Keep concurrent controls out of the shared space.
    VariableSpec("alatreon_shell_log", "alatreon (probe F2, src/shell_log.c)", 0xB50, align=0x10, debug=True),
    # Probe N1 of a new monster id (core/monsters/porting/newid_probe.c, struct newid_log): its telemetry,
    # and the new ids' em data slots (0x404 bytes with 76 new ids: newid_telemetry.SIZE).
    VariableSpec("newid_probe", "new monster id (probe N1, research/probes/newid_probe.py)", 0x500, align=0x10,
                 debug=True),
    # The quest manager's kill records of the new monster ids 124-199, 8 bytes each (core/monsters/porting/new_id.py,
    # KILL_SITES): 76 * 8. In the extension's variables (the patcher calls Layout.reserve).
    VariableSpec("new_id_kills", "new monster id (core/monsters/porting/new_id.py)", 0x260, align=0x10,
                 region="ext_vars"),
    # The em data slots of the new monster ids, 2 words each (new_id.extend_tables, `slots`): 76 * 8.
    VariableSpec("new_id_em_data", "new monster id (core/monsters/porting/new_id.py)", 0x260, align=0x10,
                 region="ext_vars"),
    # The active hunt records of ids 128-255 (128 x 8 bytes) and each save slot's, kept from its file (3 x 0x400): the
    # patcher calls Layout.reserve (core/monsters/porting/hf_records.py)
    VariableSpec("hf_records", "new monster id (core/monsters/porting/hf_records.py)", 0x400, align=0x10,
                 region="ext_vars"),
    VariableSpec("hf_records_slots", "new monster id (core/monsters/porting/hf_records.py)", 0xC00, align=0x10,
                 region="ext_vars"),
    # The packs' state bytes (game/executable/pack_table.h: 1 while a slot's pack is loaded, which the entry stubs
    # read); monsters/porting/product.py reserves it. After the others (build_code_space.pack_variables' tail)
    VariableSpec("pack_state", PACKS, PACK_STATE_BYTES, region="ext_vars"),
    # ... the calls inside each slot's pack from the port machinery's guarded hooks (pack_guard.s; "As built: code
    # manager step 2", risk 3) and the scene gate's state (pack_loader.c struct gate_state)
    VariableSpec(PACK_BUSY, PACKS, 4 * PACK_STATE_BYTES, region="ext_vars"),
    VariableSpec("scene_gate_state", PACKS, SCENE_GATE_STATE_SIZE, region="ext_vars"),
    # Damage Numbers' events, numbers and monsters (damage_numbers.c struct dmg_state); patch_damage_numbers reserves it
    VariableSpec("damage_numbers_state", DAMAGE_NUMBERS, DAMAGE_NUMBERS_STATE_SIZE, align=0x10, region="ext_vars"),
    # The modern camera's kept C-stick, each camera input's turn and the aim's (modern_camera.c struct
    # modern_camera_state); patch_modern_camera reserves it
    VariableSpec("modern_camera_state", MODERN_CAMERA, MODERN_CAMERA_STATE_SIZE, region="ext_vars"),
    # The horn's songs' rows and lights (horn_songs.c struct horn_state); patch_horn_songs reserves it
    VariableSpec("horn_songs_state", HORN_SONGS, HORN_SONGS_STATE_SIZE, align=0x10, region="ext_vars"),
    # The Ultimate Move's ring's state (ring.c struct ring_state); patch_ring reserves it and the core's ultimate_state
    VariableSpec("ultimate_ring_state", ULTIMATE_RING, ULTIMATE_RING_STATE_SIZE, region="ext_vars"),
    # The item marks' noted icons, their stars and the rare effect (item_marks.c struct marks_state); patch_item_marks
    # reserves it
    VariableSpec("item_marks_state", ITEM_MARKS, ITEM_MARKS_STATE_SIZE, align=0x10, region="ext_vars"),
    # The weapon tree's class, placing, cursor and window (weapon_tree.h struct wt_state); patch_weapon_tree reserves
    # it. The town pack's: zeroed each time the pack loads
    VariableSpec("weapon_tree_state", WEAPON_TREE, WEAPON_TREE_STATE_SIZE, align=0x10, region="ext_vars",
                 scene=TOWN),
    # The create recipes' answers the Smithy's menus ask ahead of the tree (weapon_tree.h struct wt_preload;
    #  B229); patch_weapon_tree reserves it. The town pack's too: zeroed as the pack loads (P_IDLE)
    VariableSpec("weapon_tree_preload", WEAPON_TREE, WEAPON_TREE_PRELOAD_SIZE, align=4, region="ext_vars",
                 scene=TOWN),
    # The pull's registration of the hunter and the ball's marks (boltreaver_pull.c struct pull_state: 4 + 4 owners of
    # 20 bytes); patch_boltreaver_pull reserves it
    VariableSpec("boltreaver_pull_state", BOLTREAVER_PULL, 4 + 4 * 20, region="ext_vars", scene=PORT),
    # The jukebox's saved block and its engine (jukebox.h struct jukebox_state); patch_jukebox reserves it
    VariableSpec("jukebox_state", JUKEBOX, JUKEBOX_STATE_SIZE, region="ext_vars"),
    # The jukebox's menu: its screen, cursor and the strings its rows show (jukebox.h struct jukebox_menu);
    # patch_jukebox_menu reserves it. The town pack's (jukebox_menu.c alone uses it): zeroed each time the pack loads
    VariableSpec("jukebox_menu", JUKEBOX, JUKEBOX_MENU_SIZE, region="ext_vars", scene=TOWN),
    # Holding A in the Wyporium's Claim Items (hold_a.c hold_a_claim): the cell the last call's take emptied, which the
    # cursor leaves a call later; patch_hold_a reserves it
    VariableSpec("hold_a_claim_take", "hold_a", 4, region="ext_vars"),
    # Autotarget's clock since a turn by hand and its shots' steps (autotarget.c struct autotarget_state);
    # patch_autotarget reserves it
    VariableSpec("autotarget_state", AUTOTARGET, AUTOTARGET_STATE_SIZE, region="ext_vars"),
    # gameplay/monster_phases/monster_phases.s: the phases of 77, 78 and 124 and the monster whose theme played last
    VariableSpec("monster_phase", "monster_phases", 4),
    # adapter, engine side: the effect player's own managers, which MH4U lacks (core/monsters/porting/sdk/proof_api.h):
    # the variables holding sProofEffect, sFestaProofEffect and
    # sProofEffectSequence, and the count of live cores.
    VariableSpec("proof_registry", "mhgen_port (core/monsters/porting/effect_player)", 4),
    VariableSpec("proof_budget", "mhgen_port (core/monsters/porting/effect_player)", 4),
    VariableSpec("proof_mgr", "mhgen_port (core/monsters/porting/effect_player)", 4),
    VariableSpec("proof_live_cores", "mhgen_port (core/monsters/porting/effect_player)", 4),
    # adapter half 2, the monster side (core/monsters/porting/effect_player/monster_4u.c): the sides of the monsters
    # that play effects, any number of them: the first of their list and how many (sdk/proof_api.h struct
    # proof_side_list)
    VariableSpec("proof_sides", "mhgen_port (core/monsters/porting/effect_player)", 2 * 4),
    # the shells' frame count, which MH4U's sGameControl does not keep (sdk/shell_api.h game_frames): the shell
    # manager's frame adds one (proof/shell_mgr.c)
    VariableSpec("proof_shell_frames", "mhgen_port (core/monsters/porting/effect_player)", 4),
    # the variable holding the shells' manager sShell, which MH4U lacks (MH Generations keeps it at 0xDA95F0;
    # proof/shell_mgr.c, sdk/enemy_4u.h shell_launch_01_from)
    VariableSpec("proof_shell_mgr", "mhgen_port (core/monsters/porting/effect_player)", 4),
    # XX's gimmick motions (equipment/mhgen/xx_gimmick.c struct state): the sub-models' lists and layers;
    # tables.patch_executable reserves it with the hooks
    VariableSpec("xx_gimmick_state", "mhgen_models", XX_GIMMICK_STATE_SIZE, region="ext_vars"),
    # The launcher's files' reader: its request and the last reads' results; patch_launcher_files reserves it
    VariableSpec("launcher_files_state", LAUNCHER_FILES, LAUNCHER_FILES_STATE_SIZE, align=0x10, region="ext_vars"),
    # Heavenfall Beta's sidecars: the slots, the request and the log (beta_sidecar.c struct state), and the two card
    # images the card's split and join read into; patch_beta_sidecar reserves them
    VariableSpec("beta_sidecar_state", BETA_SIDECAR, BETA_SIDECAR_STATE_SIZE, align=0x10, region="ext_vars"),
    VariableSpec("beta_sidecar_card", BETA_SIDECAR, BETA_SIDECAR_CARD_SIZE, align=0x10, region="ext_vars"),
    # Layered Sets and Combined Sets: the loaded hunter's image and the save's state (layered_sets_save.c);
    # patch_layered_sets_save reserves them
    VariableSpec("layered_sets_image", LAYERED_SETS, LAYERED_SETS_IMAGE_SIZE, align=0x10, region="ext_vars"),
    VariableSpec("layered_sets_state", LAYERED_SETS, LAYERED_SETS_STATE_SIZE, region="ext_vars"),
    # The player's own songs as their index names them (custom_songs.c struct songs), and the fights' songs and the
    # playlists' rounds (battle_pick.h struct battle_state); ensure_custom_songs and battle music's patch_executable
    # reserve them. After the Layered Sets', whose files hold the assignments
    VariableSpec("custom_songs_state", CUSTOM_SONGS, CUSTOM_SONGS_STATE_SIZE, region="ext_vars"),
    VariableSpec("battle_music_state", BATTLE_MUSIC, BATTLE_MUSIC_STATE_SIZE, region="ext_vars"),
    # The Cheats group's gate on a 3DS title: the flag file's answer, the frames to the next read, the last read's
    # result and the reads (mod_options.c struct cheats_allowed); patch_mod_options reserves it with the gate
    VariableSpec("cheats_allowed", CHEATS_GATE, CHEATS_ALLOWED_SIZE, region="ext_vars"),
    # The launcher's options on an Android build: the options the app's file turns off, the answer's flag, those it
    # turns on, the frames to the next read and the last read's result (launcher_options.h struct launcher_options);
    # patch_mod_options
    # reserves it with the launcher's gate, as does each feature's patch that reads it
    VariableSpec("launcher_options", LAUNCHER_GATE, LAUNCHER_OPTIONS_SIZE, region="ext_vars"),
    # Mod Settings in the app: the game's copy of the character's save zone and the app's requests (mod_mailbox.h
    # struct mod_mailbox); patch_mod_options reserves it in an Android build (`launcher`)
    VariableSpec("mod_mailbox", MOD_MAILBOX, MOD_MAILBOX_SIZE, region="ext_vars"),
    # damage_multipliers.c: what the hunter's last losses left below one point (a float)
    VariableSpec("damage_taken_carry", DAMAGE_MULTIPLIERS, 4, region="ext_vars"),
    # damage_multipliers.c: the factor of the hit whose damage types FUN_00be9c64 is counting (a float, 0: none)
    VariableSpec("damage_type_factor", DAMAGE_MULTIPLIERS, 4, region="ext_vars"),
    # Remove Traps' removal in flight, from A to the trap setting's frame 190 (trap_remove.c struct trap_remove_state);
    # patch_trap_remove reserves it
    VariableSpec("trap_remove_state", TRAP_REMOVE, TRAP_REMOVE_STATE_SIZE, region="ext_vars"),
    # The skills of the last sets and the slots' lock (skill_memo.c struct skill_memo_state); place_skill_memo
    # reserves it
    VariableSpec("skill_memo_state", SKILL_MEMO, SKILL_MEMO_STATE_SIZE, region="ext_vars"),
    # The Difficulty overhaul's snapshot of the quest (difficulty.c struct difficulty_state); patch_difficulty reserves
    # it
    VariableSpec("difficulty_state", DIFFICULTY, DIFFICULTY_STATE_SIZE, region="ext_vars"),
    # Send All to Box: the result scene whose Send to Item Box was handled, 0 none (send_all_box.c); patch_send_all_box
    # reserves it
    VariableSpec("send_all_state", SEND_ALL_BOX, 4, region="ext_vars"),
    # Instant Gather's point and the points' counts before the game's count (instant_gather.c struct
    # instant_gather_state); patch_instant_gather reserves it
    VariableSpec("instant_gather_state", INSTANT_GATHER, INSTANT_GATHER_STATE_SIZE, region="ext_vars"),
    # the Ultimate Move's state (ultimate.h struct ult_state): written by its core, read by its ring and moves
    VariableSpec("ultimate_state", ULTIMATE, ULTIMATE_STATE_SIZE, region="ext_vars"),
    # ... and its window and recharge as the Debug menu sets them (ultimate.h struct ult_tune): read by the core,
    # written only by the menu (gameplay/ultimate/debug_menu.c), zero in every other build
    VariableSpec("ultimate_tune", ULTIMATE, ULTIMATE_TUNE_SIZE, region="ext_vars"),
    # ... and the Long Sword's move's state (long_sword.c struct ls_state): written and read only by long_sword.c
    VariableSpec("long_sword_state", ULTIMATE, LONG_SWORD_STATE_SIZE, region="ext_vars"),
    VariableSpec("dual_blades_state", ULTIMATE, DUAL_BLADES_STATE_SIZE, region="ext_vars"),
    VariableSpec("charge_blade_state", ULTIMATE, CHARGE_BLADE_STATE_SIZE, region="ext_vars"),
    # ... and the Insect Glaive's move's (insect_glaive.c struct ig_state, one per player slot): written and read only
    # by insect_glaive.c
    VariableSpec("insect_glaive_state", ULTIMATE, INSECT_GLAIVE_STATE_SIZE, region="ext_vars"),

    # ... and the Insect Glaive's kinsect's (kinsect.c struct ig_kinsect_player, one per player slot): written and read
    # only by kinsect.c
    VariableSpec("insect_glaive_kinsect_state", ULTIMATE, INSECT_GLAIVE_KINSECT_STATE_SIZE, region="ext_vars"),
    # What the app shows of the top screen (mod_mailbox.h struct hud_view; B366); patch_mod_options reserves it with the
    # mailbox in an Android build
    VariableSpec("hud_view", MOD_MAILBOX, HUD_VIEW_SIZE, region="ext_vars"),
    # The app's HUD editor's requests to HUD Layout's minimap (mod_mailbox.h struct hud_request); patch_mod_options
    # reserves it with the mailbox in an Android build
    VariableSpec("hud_request", MOD_MAILBOX, HUD_REQUEST_SIZE, region="ext_vars"),
    # Seamless co-op (seamless_coop.c struct seamless_coop_state): the next motion's destination and, by session slot,
    # whether the member's position message carries the mark and its visibility. After the product's other variables
    VariableSpec("seamless_coop_state", SEAMLESS_COOP, 20, region="ext_vars"),
    # The Caravan's network part (caravan_net.c struct caravan_net_state): each session slot's bits, hunter id and
    # Guild Quest species as its message 0x4D said, our bits, the members that lack our post, the quest list last read,
    # the chains of hunts
    VariableSpec("caravan_net_state", CARAVAN_NET, CARAVAN_NET_STATE_SIZE, region="ext_vars"),
    # Expeditions posted as quests (expedition_post.h struct expedition_post_state): the poster's record and rare bit
    # while this console plays another hunter's expedition; resident: the quest's reads outlive the town's pack
    VariableSpec("expedition_post_state", EXPEDITION_POST, EXPEDITION_POST_STATE_SIZE, region="ext_vars"),
    # New species in the Everwood (everwood_species.c): the guarded copy of each rank's expedition record, read by the
    # quest's set-up as it copies it and by the expedition window while it is open (the town's)
    VariableSpec("everwood_species_records", EVERWOOD_SPECIES, EVERWOOD_SPECIES_RECORDS_SIZE, region="ext_vars"),
    # Village story cutscenes played together online (story_cutscenes.c struct story_state): the notices' view first,
    # the load's queue, the hidden monsters, the inbox of messages 0x4E and the state machine
    VariableSpec("story_cutscenes_state", STORY_CUTSCENES, STORY_CUTSCENES_STATE_SIZE, region="ext_vars"),
    # What players are told while a story cutscene is played together (story_notices.h struct notices_state): the
    # banner's panes and lines, the names, and the message box's lines its resident filler reads
    VariableSpec("story_notices_state", STORY_NOTICES, STORY_NOTICES_STATE_SIZE, region="ext_vars"),
    # Gypceros' feigned death: whether it plays, his set id and the tune (feigned_death.c)
    VariableSpec("feigned_death_state", "feigned_death", 12, region="ext_vars"),
    *EXCLUSIVE_VARIABLES,
    # Edit Character's state (blocks/edit_character.py)
    *EDIT_CHARACTER_VARIABLES,
    # A hall with both games (equipment/exclusives/online.h struct exclusives_online): a bit per session slot
    VariableSpec("felyne_unknown", "felyne_gear", 2 * (600 + 51 * 3), region="ext_vars"),
    VariableSpec(ONLINE_STATE, FELYNE_WIRE, ONLINE_STATE_SIZE, region="ext_vars"),
    # The debug fog control's steps and live text (a diagnostics file's only), after every other variable
    VariableSpec("misty_fog_debug_state", MISTY_FOG_DEBUG, FOG_DEBUG_STATE_SIZE, region="ext_vars"),
    # The Debug menu's screen and cursor (debug_menu.c struct debug_menu_state; a Debug option's build only), after the
    # fog control's
    VariableSpec("ultimate_debug_state", ULTIMATE_DEBUG, ULTIMATE_DEBUG_STATE_SIZE, region="ext_vars"),
    # A probe with a live port needs both the shell log and the controller throughout the quest.
    VariableSpec("monster_debug_state", MONSTER_DEBUG, 184, region="ext_vars"),
    # Optional paired protocol. Keep the original one-game publication at the same address.
    VariableSpec("monster_compare_state", MONSTER_DEBUG, 160, region="ext_vars"),
    # The ordered stimulus and the hunter's gate (stimulus.h struct tl_stimulus)
    VariableSpec("monster_stimulus_state", MONSTER_DEBUG, 16, region="ext_vars"),
    # The shared log (diagnostics/monster_debug/monster_log.h struct monster_log)
    VariableSpec("monster_log_ring", MONSTER_DEBUG, 16 + 2 * 32 + 128 * 20, region="ext_vars"),
    # The diagnostics rings (diagnostics/trio_diag.c struct trio_log; a diagnostics file's only), after the others
    VariableSpec("trio_diag_log", TRIO_DIAG, TRIO_DIAG_LOG_SIZE, align=0x10, region="ext_vars"),
    # The online sync log's ring (diagnostics/sync_diag.c struct sync_log), after the trio's
    VariableSpec("sync_diag_log", SYNC_DIAG, SYNC_DIAG_LOG_SIZE, align=0x10, region="ext_vars"),
    # The sound latch's ring and latches (diagnostics/sound_latch.c struct latch_log), after the sync log's
    VariableSpec("sound_latch_log", SOUND_LATCH, SOUND_LATCH_LOG_SIZE, align=0x10, region="ext_vars"),
    # Its watch of the din (sound_latch.c struct watch_log)
    VariableSpec("sound_watch_log", SOUND_LATCH, SOUND_WATCH_LOG_SIZE, align=0x10, region="ext_vars"),
    # The RAM manager's probe log's ring (diagnostics/memory_diag.c struct mdiag_log), after the sound latch's
    VariableSpec("memory_diag_log", MEMORY_DIAG, MEMORY_DIAG_LOG_SIZE, align=0x10, region="ext_vars"),
)
