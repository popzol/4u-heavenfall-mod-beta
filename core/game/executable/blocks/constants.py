"""Executable block names, feature tags and table-size constants (part 1)."""

# Room of the key quest table (interface/key_quests/executable/key_quests.py): {u16 quest, u16 kind} pairs and an end
# mark.
KEY_QUEST_ROOM = 256

# Single-screen mode (interface/single_screen/executable/single_screen.py): the draw order table's room, {name hash,
# offset} pairs after a count.
SINGLE_SCREEN = "single_screen"
SINGLE_SCREEN_ROOM = 160
SINGLE_SCREEN_TABLE_SIZE = 4 + 8 * SINGLE_SCREEN_ROOM
# The box's View Mode (interface/single_screen/executable/single_screen_view_mode.py): the groups of the main GUI it
# keeps drawn on the top screen, a count and 7 name hashes
SINGLE_SCREEN_VIEW_KEEP_SIZE = 4 + 4 * 7
CREATION_CAMERA_SIZE = 6 * 8     # the character creation's six camera modes: {target x, eye z} floats
# The menus' frames (interface/single_screen/executable/single_screen_frames.py): the scene count, 29 scenes {all, any,
# none} (each mask two words: 64 group names), 22 sets x 29 scenes of parameters {cx, cy, scale, way}, 160 names {hash,
# rule, set, null hash} with a 0 hash after them, then the wide points' count and 32 wide points {set << 16 | scene,
# way, cx, cy, scale}, then the prompt's rule bit, the chat mask and pane hashes and the first
# overlay's number, then the first name for each nine-bit hash prefix (one byte each)
SINGLE_SCREEN_FRAME_TABLE_SIZE = 4 + 24 * 29 + 16 * 22 * 29 + 16 * (160 + 1) + 4 + 20 * 32 + 4 + 16 * 4 + 4 + 512
# The minimap's place name (interface/single_screen/executable/single_screen_frames.py,
# interface/single_screen/executable/single_screen_label.c): its group's name hash, its frame null's name hash and the
# null's {cx, cy, scale, scale - 1} on the top screen
SINGLE_SCREEN_LABEL_TABLE_SIZE = 8 + 16 + 4
# The game GUI engine (interface/game_gui/game_gui_engine.c; interface/game_gui/engine.py builds its table): the table's
# room, which the build fills from the arrangement (header, names, targets, screens, rules, places); raising it is a
# rebuild of the layout
GAME_GUI = "game_gui"
GAME_GUI_TABLE_SIZE = 0xC000


# The ported monsters' new items (equipment/new_gear/new_items.py): packed after everything else, so a mod without them
# keeps the pages it had.
ITEMS = "ported_items"

# The ported monsters' armor and create recipes (equipment/new_gear/new_armor.py, new_recipes.py).
GEAR = "ported_gear"

# Features packed after every other block, in this order (tools/build/build_code_space.py): a build's extension only
# takes the pages up to its last block there (code_space.Layout.extend), so a mod without these keeps a page or so of
# it. What the ported monsters share first, then each one's own, then what they bring (their items, their hunter gear:
# new weapons, new armor and recipes; their Felyne gear), then Bubbleblight (Mizutsune's status in the hunter's code,
# gameplay/bubbleblight/bubbleblight.py), last, so the mods without Mizutsune keep every address.
BUBBLEBLIGHT = "bubbleblight"
# The item wheel (interface/radial_menu/radial_menu.py) goes last of the product's
# features (only the diagnostics block after it), so a mod without it carries none of its pages and every
# other block keeps its address. Its data block (interface/radial_menu/radial_menu.py wheel_data) holds the curated
# numbers, the default items and the save zone's place.
RADIAL_MENU = "radial_menu"
RADIAL_DATA_SIZE = 0x40
# The wheel's picture (interface/radial_menu/radial_draw.c, a unit of the wheel's block; radial_draw.py draw_data fills
# the block): the group's and panes' name hashes, its index and draw order, each slot's and its big name's
# place, the places and scales of each position by size and text size, the digits' cells in the wheel's art, the
# quantity's colours, the tables; and Edit Slots' (the START menu's) panes and places by size
RADIAL_DRAW_DATA_SIZE = 3088
# The Radial Menu's screen in Mod Settings (interface/radial_menu/radial_editor.c; radial_editor.py editor_data fills
# the texts' block)
RADIAL_EDITOR_DATA_SIZE = 94
# The cheats of the quest's timers (cheats/quest_timers/quest_timers.py) and of the minimap's skills
# (cheats/map_skills/map_skills.py): their hooks' stubs, the C and the data with each cheat's
# option of Mod Settings. After the item wheel, so they move no block of the product; only a mod with the cheats places
# them.
QUEST_TIMERS = "cheat_quest_timers"
QUEST_TIMERS_DATA_SIZE = 8
MAP_SKILLS = "cheat_map_skills"
MAP_SKILLS_DATA_SIZE = 4
# The cheat Send All to Box (cheats/send_all_box/send_all_box.py): after the Difficulty overhaul,
# so that it moves no other product block, and before a probe's diagnostics; its scene (send_all_box.c) in the
# extension's variables
SEND_ALL_BOX = "cheat_send_all_box"
SEND_ALL_BOX_DATA_SIZE = 8      # send_all_box.c struct send_all_data: the option and the Palico lists' shift
# The game GUI engine (2 KB of code and its 48 KB table) goes first of the rest: after every small option's blocks, so a
# mod without single-screen mode carries none of its pages, and before the ported monsters', so a mod with only
# single-screen mode carries none of theirs.
# Alatreon and Mizutsune (BUILT[:2]) keep their place; every monster after them is packed after Bubbleblight, so the
# mods of the first two keep every address, items and gear included (checked file by file at seed 1234). The cheats'
# block (cheats/cheats.py) goes last of all, so it moves nothing either, and the area move watchdog's after it
# (monsters/routes/patch.py), whose mods are the ones with routes or a ported monster.
MOVE_WATCH = "area_move_watch"
# The ported monsters' severed tail thrown and cooled as in MH Generations (gameplay/tail_fall/tail_fall.py), after
# everything else
TAIL_FALL = "tail_fall"
# The game GUI recorder's frame counters (tools/ui/ui_probe.py): only
# the recording probe places them, never a mod, so they go after everything else and move nothing; built into the
# layout, so the probe needs no ARM toolchain (an edition's developers have none)
GUI_FRAME_MARKS = "game_gui_recorder"
# The debug cheat insta kill (cheats/cheats.py): after the recorder's marks, so it moves no other block either
INSTA_KILL = "cheat_insta_kill"
# The Wyporium's Rare Materials Exchange (gameplay/wyporium/rare_exchange.c): after all of them, so it moves nothing
RARE_EXCHANGE = "rare_exchange"
# One more item in each Meownster Hunters expedition's haul (gameplay/meownster_scrap/meownster_scrap.c): after it too
MEOWNSTER_SCRAP = "meownster_scrap"
# A grey row's item icon in the Wyporium's lists, drawn lighter (gameplay/wyporium/trade_icons.c).
TRADE_ICONS = "trade_icons"
# The aspect ratios (cheats/aspect_ratio.py): the ratio's 3 factors. A mod without the
# option carries none of its pages.
ASPECT_RATIO = "cheat_aspect_ratio"
# The menus' placement on the wider picture the PC and Android app draws (cheats/aspect_app.py): only an app's build has
# it, with aspect_data, aspect_anchors and the aspect ratio's variables, never beside the aspect ratio's own hooks.
# Packed after every other block of the product, so it moves none of them.
ASPECT_APP = "aspect_app"
# The START menu's Mod Settings (interface/mod_settings/mod_settings.py), which every
# mod made from the executable carries: the options a player changes during play and the aspect ratio's list. Its
# data block (settings_data) holds the curated table, the list's (aspect_list_data) its texts, mod_options_data the
# options (their values, defaults and what each writes), mod_raw_table the true attack's table of 100s.
MOD_SETTINGS = "mod_settings"
MOD_SETTINGS_DATA_SIZE = 1416
MOD_SETTINGS_PANE_HASHES = (1260, 1404)   # where struct mod_settings_data holds ui020's pane name hashes (ten_rows.py)
ASPECT_LIST_DATA_SIZE = 28
# The page's rows for the touch screen's buttons (interface/mod_settings/touch_rows.py): touch_rows.c struct
# touch_rows_data (the rows' texts, the wait, the switch's button, the Jukebox's row) and struct touch_rows_state
TOUCH_ROWS_DATA_SIZE = 32
TOUCH_ROWS_STATE_SIZE = 62
# mod_options.c: the header, 70 options (52 of half a byte, a bit option, the card zone's), a pool of 256 values, the
# Cheats group's gate (struct cheats_gate, with the launcher's module), the six wide options' second halves (struct
# wide_option: two of the save zone's, four of the card zone's) and the card zone's place (struct card_zone)
MOD_OPTIONS_DATA_SIZE = 16 + 70 * 4 + 256 * (2 + 8) + 28 + 6 * 2 + 12
# HUD Layout (interface/hud_elements/): struct hud_data (the 32 wrappers' hashes, the
# visible pixels, the sizes and moves, eight elements of 32 bytes and the wrapper index) and struct hud_state
# (the owner, the editor, the choices)
HUD_ELEMENTS_DATA_SIZE = 296 + 64 * 4 + 64  # HUD fields, wrapper hashes and wrapper numbers
HUD_ELEMENTS_STATE_SIZE = 116
MOD_RAW_TABLE_SIZE = 64
# The villages' stage lists with ui413 (gameplay/caravan_hall/village_lists.py): its path strings, up to three lists'
# paths and bytes
CARAVAN_HALL_LISTS_SIZE = 192
# Gemma's forge in the Elder Hall (gameplay/elder_hall_forge/elder_hall_forge.py data_block): the kind-15 spawn list
# with hers (22 records of 8 bytes), the place list with hers (23 pairs) and her place's record (0x28), her talk table's
# phrases (4 of 8 bytes) and lines (59 of 4)
ELDER_HALL_FORGE_DATA_SIZE = 22 * 8 + 23 * 8 + 0x28 + 4 * 8 + 59 * 4
CARAVAN_HALL_CARD_SIZE = 488         # caravan_hall.c struct caravan_hall_card (caravan_hall.py card_data)
# The town's stage lists with ui415 (interface/mod_settings/box_appearance.py): twelve path strings
# and up to seven lists' paths and bytes
BOX_APPEARANCE_LISTS_SIZE = 400
# The town's stage lists with ui443, the Jukebox's list (music/jukebox/start_row.py): sixteen path strings and up to
# seven lists' paths and bytes
JUKEBOX_LISTS = "jukebox_lists"
JUKEBOX_LISTS_SIZE = 480
APPEARANCE_PEEK_DATA_SIZE = 16       # appearance_peek.c struct peek_data
CARAVAN_HALL_MARKS_SIZE = 1268       # caravan_hall.c struct caravan_hall_marks (caravan_hall.py MARKS_SIZE)
ASPECT_DATA_SIZE = 128
ASPECT_ANCHORS_SIZE = 0x3000
# The split title's two RomFS, `rom:` from the game data title and `mod:` from the title's own (install/title/
# split_romfs.py): only the installed title's build places it. Packed right after Mod
# Settings, which every mod carries, so that build does not take the aspect ratio's pages; its variable goes after the
# debug ones with Bubbleblight's (tools/build/build_code_space.py pack_variables).
SPLIT_ROMFS = "split_romfs"
# Damage Numbers (interface/damage_numbers/damage_numbers.py): the hooks' stubs, the C
# and its data (struct dmg_data). Packed last, so it moves no other block; its state is in the extension's variables.
DAMAGE_NUMBERS = "damage_numbers"
DAMAGE_NUMBERS_DATA_SIZE = 932
DAMAGE_NUMBERS_STATE_SIZE = 1480
# The modern camera (gameplay/modern_camera/modern_camera.py): its code, its tuning
# (struct modern_camera_data) and its state in the extension's variables (struct modern_camera_state). Packed before
# Mod Settings, so the installed title's update RomFS and the aspect ratio stay last.
MODERN_CAMERA = "modern_camera"
MODERN_CAMERA_DATA_SIZE = 56
MODERN_CAMERA_STATE_SIZE = 36
# The quest's layouts of our own (interface/quest_layouts/quest_layouts.py): the frame, load and free hooks Damage
# Numbers and the horn's songs share, their code and their table
# (struct quest_layouts).
QUEST_LAYOUTS = "quest_layouts"
QUEST_LAYOUTS_DATA_SIZE = 384
# The Hunting Horn's songs (interface/horn_songs/horn_songs.py): the C and its data
# (struct horn_data); its state is in the extension's variables.
HORN_SONGS = "horn_songs"
HORN_SONGS_DATA_SIZE = 312
HORN_SONGS_STATE_SIZE = 72
# The World-style sharpness gauge (interface/world_sharpness/world_sharpness.py),
# Jamo's mod adapted: the C and its data (struct world_data).
WORLD_SHARPNESS = "world_sharpness"
WORLD_SHARPNESS_DATA_SIZE = 64
# The Ultimate Move's ring on the quest HUD (gameplay/ultimate/ring.py): the C, its data (struct ring_data), its state
# (struct ring_state) in the extension's variables; it reads the core's ultimate_state (ULTIMATE, below).
ULTIMATE_RING = "ultimate_ring"
ULTIMATE_RING_DATA_SIZE = 408
ULTIMATE_RING_STATE_SIZE = 160
# Item marks (interface/item_marks/item_marks.py): the hook stubs, the C (both ARM: the
# stubs call the C), its data (struct marks_data) and its state in the extension's variables (struct marks_state).
ITEM_MARKS = "item_marks"
ITEM_MARKS_DATA_SIZE = 892
ITEM_MARKS_STATE_SIZE = 4964
# XX's gimmick motions (equipment/mhgen/xx_gimmick.py, xx_gimmick.c): the table xx_gimmick.table writes (the pack's 33
# weapons and their preview copies, about 5 KB, with the
# display blocks of six of them, "XX's display states") and the state (struct state: 16 entries of 44 bytes, a hunter's
# sub-models with a list or a display each)
XX_GIMMICK_TABLE_SIZE = 0x1800
XX_GIMMICK_STATE_SIZE = 16 * 44
# The Smithy's weapon tree (interface/weapon_tree/weapon_tree.py): the C with its hooks,
# its data (struct wt_data) and its state in the extension's variables (struct wt_state). Packed last, so it moves no
# other block.
WEAPON_TREE = "weapon_tree"
WEAPON_TREE_DATA_SIZE = 264 + 4 * 565
# The preload (weapon_tree.h struct wt_preload): the phase, the next recipe, the inputs' sums, 1024 answers
WEAPON_TREE_PRELOAD_SIZE = 12 + 1024
WEAPON_TREE_STATE_SIZE = 94 + 6 * 352
# The new map numbers 28 and 29 (maps/new_map.py): packed after all of them
# too, so that it moves no other block.
NEW_MAP = "new_map"
# Boltreaver Astalos' pulling ball on the hunter (gameplay/boltreaver_pull/boltreaver_pull.py): after the new maps too
BOLTREAVER_PULL = "boltreaver_pull"
# The jukebox (music/jukebox/patch.py): one block of its units and stubs (the
# engine jukebox.c, the area change jukebox_area.c, the card's store and load jukebox_save.c, the house Felyne's menu
# jukebox_menu.c, jukebox.s), its data (jukebox.h struct jukebox_data: the replaced requests, the limits, the defaults,
# the menu's messages, each track id's request) and its state in the extension's variables (struct jukebox_state: the
# saved block's copy and the engine's). Packed after the product's other blocks, so it moves none of them.
JUKEBOX = "jukebox"
# Its resident part (the card file's store and load, which run in every scene)
JUKEBOX_SAVE = "jukebox_save"
# The jukebox's menu (music/jukebox/menu_patch.py): its unit of hook stubs, the
# menu's part at the end of the data block (the page counter's place, the track names' first message, the categories,
# the track list) and its variable (jukebox.h struct jukebox_menu)
JUKEBOX_MENU_DATA_SIZE = 2 * 2 + 2 + 2 + 8 * 12 + 2 * 256
JUKEBOX_MENU_SIZE = 12 + 4 + 4 + 4 + 2 * 25 * 10 + 2 * 4 * 10 + 2 * 25 * 3 + 2
JUKEBOX_MENU_UNITS = ("music/jukebox/jukebox_menu_stub.s",)
# The menu's Battle lists (jukebox.h struct jukebox_battle; patch.py battle_lists): the ids of the hunting maps and the
# large monsters of a build with battle music, in the town's pack with the menu
JUKEBOX_BATTLE = "jukebox_battle"
JUKEBOX_BATTLE_ROWS = 192
JUKEBOX_BATTLE_SIZE = 4 + JUKEBOX_BATTLE_ROWS
JUKEBOX_MENU_DEFINES = (f"JUKEBOX_MENU_SIZE={JUKEBOX_MENU_SIZE}", f"JUKEBOX_BATTLE_ROWS={JUKEBOX_BATTLE_ROWS}",
                        f"JUKEBOX_BATTLE_SIZE={JUKEBOX_BATTLE_SIZE}")
JUKEBOX_DATA_SIZE = 2 * 16 * 2 + 8 + 8 + 2 * 2 + 2 * 2 + 2 * 64 + 2 * 512 + JUKEBOX_MENU_DATA_SIZE
JUKEBOX_STATE_SIZE = 848 + 8 + 8 + 2 * 6 + 4 * 8 + 40
# The player's own songs (music/custom/patch.py): the reader of their
# index and its state (custom_songs.c struct songs); the slots' track ids (custom_songs.h, curated/custom_songs.json)
CUSTOM_SONGS = "custom_songs"
CUSTOM_SONGS_FIRST, CUSTOM_SONGS_SLOTS = 384, 128
CUSTOM_SONGS_STATE_SIZE = 4 + 56 * CUSTOM_SONGS_SLOTS
# Battle music (music/battle/patch.py): the pick of a fight's song and its hooks'
# stubs, what each theme site called before it, its data (battle_pick.h struct battle_data) and its state (struct
# battle_state)
BATTLE_MUSIC = "battle_music"
BATTLE_MUSIC_SITES = 3
BATTLE_MUSIC_DATA_SIZE = 2 * 512 + 2 * 4 + 32 + 8 + 2 * 4 + 8 + 8
BATTLE_MUSIC_STATE_SIZE = 8 * 8 + 12 * 8 + 4 * 3 + 8
# The cheats Interruptible Flex and Whetstone Sharpening Cancel (cheats/action_cancel/action_cancel.py; docs/cheats/
# cheats.md): after the item wheel, so that it moves no other product block
ACTION_CANCEL = "cheat_action_cancel"
ACTION_CANCEL_DATA_SIZE = 8
ANTI_FLINCH = "cheat_anti_flinch"
# Button Icons (interface/button_icons/button_icons.py): the C mod_frame calls, its data
# (struct button_icons_data) and its state (struct button_icons_state)
BUTTON_ICONS = "button_icons"
BUTTON_ICONS_DATA_SIZE = 240
BUTTON_ICONS_STYLES = 9         # art.py STYLES: the game's and each pad's two
BUTTON_ICONS_STATE_SIZE = 4
# Screen Shake (gameplay/screen_shake/screen_shake.py): the camera clips' calls and the
# window they are averaged by (struct screen_shake_data)
SCREEN_SHAKE = "screen_shake"
SCREEN_SHAKE_DATA_SIZE = 80
# The Japanese keyboard beside MH4U's own (interface/japanese_text/keyboard.py): its state is keyboard.c struct
# japanese_keyboard_state
JAPANESE_TEXT = "japanese_text"
JAPANESE_KEYBOARD_STATE_SIZE = 960
# MH4G's letters in MH4U's memory (interface/japanese_text/letters.py): letters.c struct letters_data, letters_state
LETTERS_DATA_SIZE = 92
LETTERS_STATE_SIZE = 28
# The Cheats group's damage multipliers (cheats/damage_multipliers/damage_multipliers.py): with
# the other cheats, after the item wheel
DAMAGE_MULTIPLIERS = "cheat_damage"
DAMAGE_MULTIPLIERS_DATA_SIZE = 4
# The cheat Charge Blade Guard Point (cheats/guard_point/guard_point.py): after every other
# product block, so that it moves none, and before a probe's diagnostics, which no product places
GUARD_POINT = "cheat_guard_point"
GUARD_POINT_DATA_SIZE = 4
# Autotarget (interface/autotarget/autotarget.py): the camera follows the Target Cam's
# monster and the shots turn to it. Its code and tuning (struct autotarget_data) packed after Guard Point's, before a
# probe's diagnostics; its state (struct autotarget_state) in the extension's variables
AUTOTARGET = "autotarget"
AUTOTARGET_DATA_SIZE = 64
AUTOTARGET_STATE_SIZE = 32
# Remove Traps (gameplay/trap_remove/trap_remove.py): after the guard point, so that it
# moves no other product block, and before a probe's diagnostics
TRAP_REMOVE = "trap_remove"
TRAP_REMOVE_DATA_SIZE = 8
TRAP_REMOVE_STATE_SIZE = 8      # trap_remove.c struct trap_remove_state: the removal in flight (hunter, trap)
# The cheat Long Sword Spirit Gauge (P3rd) (cheats/spirit_gauge/spirit_gauge.py): after Remove
# Traps, so that it moves no other product block, and before a probe's diagnostics
SPIRIT_GAUGE = "cheat_spirit_gauge"
SPIRIT_GAUGE_DATA_SIZE = 16
# The cheat Quest Rotation Stabilizer, JamoMH's (cheats/quest_rotation/quest_rotation.py): after
# the spirit gauge, so that it moves no other product block, and before a probe's diagnostics
QUEST_ROTATION = "cheat_quest_rotation"
QUEST_ROTATION_DATA_SIZE = 4
# The skills of a set kept (interface/weapon_tree/skill_memo.py;
#  B230): after the Quest Rotation Stabilizer, so that it moves no other product block, and before a probe's
# diagnostics; its slots (skill_memo.c struct skill_memo_state) in the extension's variables
SKILL_MEMO = "skill_memo"
SKILL_MEMO_SLOTS = 4
SKILL_MEMO_STATE_SIZE = 8 + SKILL_MEMO_SLOTS * 288
# The quest's layouts and the target face on MH4G 1.2 (Rev 1) (interface/quest_layouts/quest_layouts_g.c,
# hud/face_loader_g.s, item_marks/item_marks_stub_g.s): the loader hooks
# and the quest pouch's item mark in a version whose functions differ from the update's. After the skill memo, so that
# they move no other product block (a run of another version never places them), and before a probe's diagnostics
MH4G_LAYOUTS = "mh4g_layouts"
# The cheat Skip Smithy Forging Animation, Zarios' (cheats/smithy_skip/smithy_skip.py): after the
# MH4G layouts, so that it moves no other product block, and before a probe's diagnostics
SMITHY_SKIP = "cheat_smithy_skip"
SMITHY_SKIP_DATA_SIZE = 4
# FUN_00922d1c's exit, shared (gameplay/monster_phases/rage_exit.py): the monster phases' speed and the Difficulty
# overhaul's attack each take a slot of its
# table of calls. After Skip Smithy Forging Animation, so that it moves no other product block, and before a probe's
# diagnostics
RAGE_EXIT = "rage_exit"
RAGE_EXIT_SLOTS = 2             # rage_exit.py PHASES, DIFFICULTY
# The Difficulty overhaul (gameplay/difficulty/difficulty.py):
# after the shared exit, so that it moves no other product block, and before a probe's diagnostics. Its data block's
# size is data.DATA_SIZE; its state (difficulty.c struct difficulty_state, the quest's snapshot) is in the extension's
# variables
DIFFICULTY = "difficulty"
DIFFICULTY_MARKS = 16           # the large monsters whose health it scaled that the state remembers (difficulty.c)
DIFFICULTY_STATE_SIZE = 12 + 12 * DIFFICULTY_MARKS
# The cheat Instant Gather (cheats/instant_gather/instant_gather.py): after the Difficulty
# overhaul, so that it moves no other product block, and before a probe's diagnostics. Its data block holds the row's
# option and the curated limit; its state (instant_gather.c struct instant_gather_state: the point the game just
# counted and the counts of the map's points before the count) is in the extension's variables
INSTANT_GATHER = "cheat_instant_gather"
INSTANT_GATHER_DATA_SIZE = 16
INSTANT_GATHER_POINTS = 128     # the points of the map (sPop's list)
INSTANT_GATHER_STATE_SIZE = 4 + 4 * INSTANT_GATHER_POINTS
# The cheat Eat and Drink Faster (cheats/eat_fast/eat_fast.py): after everything of the product,
# so that it moves no other block; the C stands in for the speed code's three skill calls and the drink's last branch,
# the data holds the row's option
EAT_FAST = "cheat_eat_fast"
EAT_FAST_DATA_SIZE = 4
