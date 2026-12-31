"""Ported monster, map, extra feature and diagnostic block declarations, plus `_declared()`."""

from core.game.executable.blocks.felyne_wire import WIRE_DEFINES
from core.game.executable.blocks.spec import BlockSpec, PORT, QUEST, RESIDENT, TOWN
from core.game.executable.blocks.constants import (
    ACTION_CANCEL,
    ACTION_CANCEL_DATA_SIZE,
    ANTI_FLINCH,
    BUTTON_ICONS,
    BUTTON_ICONS_DATA_SIZE,
    BUTTON_ICONS_STATE_SIZE,
    BUTTON_ICONS_STYLES,
    APPEARANCE_PEEK_DATA_SIZE,
    ASPECT_ANCHORS_SIZE,
    ASPECT_DATA_SIZE,
    ASPECT_LIST_DATA_SIZE,
    ASPECT_APP,
    ASPECT_RATIO,
    AUTOTARGET,
    AUTOTARGET_DATA_SIZE,
    AUTOTARGET_STATE_SIZE,
    BATTLE_MUSIC,
    BATTLE_MUSIC_DATA_SIZE,
    BATTLE_MUSIC_SITES,
    BATTLE_MUSIC_STATE_SIZE,
    BOLTREAVER_PULL,
    BOX_APPEARANCE_LISTS_SIZE,
    BUBBLEBLIGHT,
    CUSTOM_SONGS,
    CUSTOM_SONGS_STATE_SIZE,
    DAMAGE_MULTIPLIERS,
    DAMAGE_MULTIPLIERS_DATA_SIZE,
    DAMAGE_NUMBERS,
    DAMAGE_NUMBERS_DATA_SIZE,
    DIFFICULTY,
    DIFFICULTY_MARKS,
    DIFFICULTY_STATE_SIZE,
    EAT_FAST,
    EAT_FAST_DATA_SIZE,
    GAME_GUI,
    GEAR,
    GUARD_POINT,
    GUARD_POINT_DATA_SIZE,
    GUI_FRAME_MARKS,
    HORN_SONGS,
    HORN_SONGS_DATA_SIZE,
    HUD_ELEMENTS_DATA_SIZE,
    INSTANT_GATHER,
    INSTANT_GATHER_DATA_SIZE,
    INSTANT_GATHER_POINTS,
    INSTANT_GATHER_STATE_SIZE,
    INSTA_KILL,
    ITEMS,
    ITEM_MARKS,
    ITEM_MARKS_DATA_SIZE,
    JAPANESE_TEXT,
    LETTERS_DATA_SIZE,
    JUKEBOX,
    JUKEBOX_BATTLE,
    JUKEBOX_BATTLE_SIZE,
    JUKEBOX_DATA_SIZE,
    JUKEBOX_LISTS,
    JUKEBOX_LISTS_SIZE,
    JUKEBOX_MENU_DEFINES,
    JUKEBOX_MENU_UNITS,
    JUKEBOX_SAVE,
    JUKEBOX_STATE_SIZE,
    MAP_SKILLS,
    MAP_SKILLS_DATA_SIZE,
    MEOWNSTER_SCRAP,
    MH4G_LAYOUTS,
    MODERN_CAMERA,
    MODERN_CAMERA_DATA_SIZE,
    MODERN_CAMERA_STATE_SIZE,
    MOD_OPTIONS_DATA_SIZE,
    MOD_RAW_TABLE_SIZE,
    MOD_SETTINGS,
    MOD_SETTINGS_DATA_SIZE,
    MOVE_WATCH,
    NEW_MAP,
    QUEST_LAYOUTS,
    QUEST_LAYOUTS_DATA_SIZE,
    QUEST_ROTATION,
    QUEST_ROTATION_DATA_SIZE,
    QUEST_TIMERS,
    QUEST_TIMERS_DATA_SIZE,
    RADIAL_MENU,
    RAGE_EXIT,
    RAGE_EXIT_SLOTS,
    RARE_EXCHANGE,
    SCREEN_SHAKE,
    SCREEN_SHAKE_DATA_SIZE,
    SEND_ALL_BOX,
    SEND_ALL_BOX_DATA_SIZE,
    SKILL_MEMO,
    SMITHY_SKIP,
    SMITHY_SKIP_DATA_SIZE,
    SPIRIT_GAUGE,
    SPIRIT_GAUGE_DATA_SIZE,
    SPLIT_ROMFS,
    TAIL_FALL,
    TOUCH_ROWS_DATA_SIZE,
    TRADE_ICONS,
    TRAP_REMOVE,
    TRAP_REMOVE_DATA_SIZE,
    TRAP_REMOVE_STATE_SIZE,
    ULTIMATE_RING,
    ULTIMATE_RING_DATA_SIZE,
    WEAPON_TREE,
    WEAPON_TREE_DATA_SIZE,
    WORLD_SHARPNESS,
    WORLD_SHARPNESS_DATA_SIZE,
)
from core.game.executable.blocks.pack_slots import (
    BETA_SIDECAR,
    CARAVAN_NET,
    ENTRY_STUBS,
    EVERWOOD_LIST_ROOM,
    EVERWOOD_LISTS_SIZE,
    EVERWOOD_SPECIES,
    EXPEDITION_POST,
    FOG_CYCLE_DATA_SIZE,
    FOG_DEBUG_DATA_SIZE,
    HEART_REWARD_DATA_SIZE,
    HEART_TOWN_DATA_SIZE,
    HOOK_STUBS,
    LAUNCHER_FILES,
    LAYERED_SETS,
    CHARGE_BLADE_DATA_SIZE,
    CHARGE_BLADE_FX_SIZE,
    CHARGE_BLADE_STATE_SIZE,
    DUAL_BLADES_DATA_SIZE,
    DUAL_BLADES_FX_SIZE,
    DUAL_BLADES_STATE_SIZE,
    INSECT_GLAIVE_DATA_SIZE,
    INSECT_GLAIVE_FX_SIZE,
    INSECT_GLAIVE_STATE_SIZE,

    INSECT_GLAIVE_KINSECT_DATA_SIZE,
    INSECT_GLAIVE_KINSECT_STATE_SIZE,
    INSECT_GLAIVE_READY_DATA_SIZE,
    INSECT_GLAIVE_READY_SAMPLES,
    LONG_SWORD_DATA_SIZE,
    LONG_SWORD_FX_SIZE,
    MEMORY_DIAG,
    MEMORY_DIAG_LOG_SIZE,
    MEMORY_DIAG_STUBS_SIZE,
    MISTY_FOG_DEBUG,
    NEW_MAP_RESIDENT,
    PACKS,
    PACK_SLOTS,
    PACK_STUB_SIZE,
    SCENE_SKIP,
    SCENE_SKIP_DATA_SIZE,
    SEAMLESS_COOP,
    SOUND_LATCH,
    SOUND_LATCH_DATA_SIZE,
    SOUND_LATCH_LOG_SIZE,
    SOUND_WATCH_LOG_SIZE,
    STORY_CUTSCENES,
    STORY_NOTICES,
    SYNC_DIAG,
    SYNC_DIAG_DATA_SIZE,
    SYNC_DIAG_LOG_SIZE,
    TRIO_DIAG,
    TRIO_DIAG_DATA_SIZE,
    TRIO_DIAG_LOG_SIZE,
    ULTIMATE,
    ULTIMATE_DATA_SIZE,
    ULTIMATE_DEBUG,
    ULTIMATE_DEBUG_DATA_SIZE,
    ULTIMATE_HEART,
    pack_table_size,
)
from core.game.executable.blocks.edit_character import EDIT_CHARACTER, EDIT_CHARACTER_BLOCKS
from core.game.executable.blocks.declared_core import core_blocks
from core.game.executable.blocks.event_quests import EVENT_QUEST_BLOCKS, EVENT_QUESTS
from core.game.executable.blocks.exclusives import EXCLUSIVE_BLOCKS, EXCLUSIVES
from core.game.executable.blocks.felyne_wire import FELYNE_WIRE, FELYNE_WIRE_BLOCKS


def _port_and_extra_blocks(ctx: dict) -> tuple[BlockSpec, ...]:
    pack_defines = ctx.get('pack_defines')
    NEW_ID_DEFINES = ctx.get('NEW_ID_DEFINES')
    NEW_IDS = ctx.get('NEW_IDS')
    SHARED = ctx.get('SHARED')
    entries_size = ctx.get('entries_size')
    monster_block_specs = ctx.get('monster_block_specs')
    resident_names = ctx.get('resident_names')
    BUBBLE_BIND_BLOCK = ctx.get('BUBBLE_BIND_BLOCK')
    BUBBLE_FX_BLOCK = ctx.get('BUBBLE_FX_BLOCK')
    BUBBLE_FX_SIZE = ctx.get('BUBBLE_FX_SIZE')
    BUILT = ctx.get('BUILT')
    gear = ctx.get('gear')
    item_data = ctx.get('item_data')
    new_weapon_room = ctx.get('new_weapon_room')
    FELYNE = ctx.get('FELYNE')
    felyne_blocks = ctx.get('felyne_blocks')
    FELYNE_MARK_DEFINES = ctx.get('FELYNE_MARK_DEFINES')
    FELYNE_MARK_TABLE_BYTES = ctx.get('FELYNE_MARK_TABLE_BYTES')
    wyporium_trades = ctx.get('wyporium_trades')
    TAIL_FALL_ANIMATION_SIZE = ctx.get('TAIL_FALL_ANIMATION_SIZE')
    new_map_blocks = ctx.get('new_map_blocks')
    TAIL_FALL_DATA_SIZE = ctx.get('TAIL_FALL_DATA_SIZE')
    DIFFICULTY_DATA_SIZE = ctx.get('DIFFICULTY_DATA_SIZE')
    DIFFICULTY_FLOOR_MAX = ctx.get('DIFFICULTY_FLOOR_MAX')
    return (
    # Each one's own (feature his spec's key, for each of spec.BUILT, Mizutsune's for his probes;
    # proof_blocks.monster_block_specs): his class's code (Alatreon's monsters/alatreon/alatreon.c, Mizutsune's
    # monsters/mizutsune/mizutsune.c) and the data the patcher fills (product.py): his id, his vtable (97 slots), his
    # break thresholds, his resource and carve sets, his shells' points, his data from his MH Generations module,
    # the paths of his etd / emd, his PEL / PSL / tied sounds images and their resource objects, his shell files
    # as MH Generations' loaders leave them (one image in place per kind, and their rShells' addresses) and his
    # shell classes' vtables (monsters/porting/shell_data.py)
    # (a pack's leader and the small monsters he leads get the pack's numbers as macros: porting/called_small.py)
    # They are his pack, out of the executable (PACK_SLOTS), but for the few proof_blocks.resident_names keeps; the
    # game enters his pack through his base's resident entry stubs (spec.entries_block, game/executable/packs.py)
    *(BlockSpec(name, spec.key, source, size=size, align=align,
                region="ext" if name in resident_names(spec) else "auto",
                units=spec.code_units if name == spec.code_block else (),
                defines=pack_defines(spec.id) if name == spec.code_block else (),
                **({"scene": RESIDENT, "resident": "read by every monster's motion setup, or the next port's "
                    "construct (proof_blocks.resident_names)"} if name in resident_names(spec)
                   else {"scene": spec.key}))
      for spec in BUILT for name, source, size, align in monster_block_specs(spec)),
    *(BlockSpec(spec.entries_block, spec.key, size=entries_size(spec, PACK_STUB_SIZE), region="ext",
                scene=RESIDENT, resident="the game's entries into his pack (the stubs fall back while it is out)")
      for spec in BUILT if not spec.is_variant),
    # The packs' machinery: the loader's table (pack_table.h),
    # filled by monsters/porting/product.py for the run's packs
    BlockSpec("pack_table", PACKS, size=pack_table_size(NEW_IDS), region="ext",
              scene=RESIDENT, resident="the packs' loader reads it at a quest's load and at the scene gate"),
    # and the loader over it ("As built: P2 loader"; game/executable/pack_loader.py), resident with the ported
    # monsters' shared blocks
    BlockSpec("pack_loader", SHARED, "monsters/porting/pack_loader.c", region="ext",
              defines=NEW_ID_DEFINES + (f"PORT_PACK_SLOT={PACK_SLOTS[PORT]}", f"TOWN_PACK_SLOT={PACK_SLOTS[TOWN]}"),
              units=("monsters/porting/pack_guard.s",),
              scene=RESIDENT, resident="the packs' loader and the scene gate: a quest's load and every area's start"),
    # The stubs of the game's hooks into the port machinery's pack (code_space.Layout.hook writes one per hook whose
    # target is in the pack: HOOK_STUBS), resident: the game reaches those sites in every scene
    *(BlockSpec(block, PACKS, size=PACK_STUB_SIZE * room, region="ext",
                scene=RESIDENT, resident="the game's hooks into a pack: they fall back to the game while it is out")
      for block, room in HOOK_STUBS.values()),
    # Mizutsune's Bubbleblight on the hunter (gameplay/bubbleblight/bubble_fx.py): the paths of the two effect lists
    # that list 1's null words get. Feature the key of
    # the first monster that has Bubbleblight: packed with his blocks.
    *(BlockSpec(BUBBLE_FX_BLOCK, spec.key, size=BUBBLE_FX_SIZE, region="ext",
                scene=RESIDENT, resident="the hunter's effect lists, read by bubble_fx (bubble_online)")
      for spec in [next((one for one in BUILT if one.bubbleblight), None)] if spec is not None),
    # ... and the large bubbles' bind in the hunter's code (gameplay/bubbleblight/bubble_bind.py): the entry the small
    # bubbles' code calls, the motion
    # remap and the reaction guard
    *(BlockSpec(BUBBLE_BIND_BLOCK, spec.key, "gameplay/bubbleblight/bubble_bind.s", region="ext", scene=QUEST)
      for spec in [next((one for one in BUILT if one.bubbleblight), None)] if spec is not None),
    # The ported monsters' new items (equipment/new_gear/new_items.py):
    # the item table copied with room for item_data.MAX_NEW_ITEMS records, the 17 icon tints, the code that gives a new
    # id an "ever obtained" bit and the u16 bit numbers it reads (one per new id), and the carve lists: the pointer
    # array copied with room for MAX_CARVE_TABLES windows of four, and the lists they point to
    BlockSpec("item_table", ITEMS, size=item_data.TABLE_BYTES, region="ext", values=True,
              scene=RESIDENT, resident="the item table: 130 game words over the whole game"),
    BlockSpec("item_colours", ITEMS, size=4 * len(item_data.COLOURS), region="ext", values=True,
              scene=RESIDENT, resident="the item table: 130 game words over the whole game"),
    BlockSpec("item_obtained", ITEMS, "equipment/new_gear/item_obtained.s", region="ext",
              scene=RESIDENT, resident="the item table: 130 game words over the whole game"),
    BlockSpec("item_obtained_bits", ITEMS, size=2 * item_data.MAX_NEW_ITEMS, region="ext", values=True,
              scene=RESIDENT, resident="the item table: 130 game words over the whole game"),
    BlockSpec("carve_pointers", ITEMS, size=item_data.CARVE_POINTER_BYTES, region="ext", scene=QUEST),
    BlockSpec("carve_lists", ITEMS, size=item_data.CARVE_LIST_BYTES, region="ext", values=True, scene=QUEST),
    # the part-break reward lists (equipment/new_gear/new_breaks.py): the pointer array copied with room for
    # MAX_BREAK_TABLES places of BREAK_TABLE_ENTRIES entries, and the lists they point to
    BlockSpec("break_pointers", ITEMS, size=item_data.BREAK_POINTER_BYTES, region="ext", scene=QUEST),
    BlockSpec("break_lists", ITEMS, size=item_data.BREAK_LIST_BYTES, region="ext", values=True, scene=QUEST),
    # What the ported monsters bring, packed after them: new hunter weapons (equipment/new_gear/new_weapons.py; docs/
    # equipment_data.md, "New weapons"): the hooks of the readers of the weapon tables, a row per equipment type,
    # the new stat and upgrade records (new_weapon_room.ROOM per class) and the new sharpness profiles
    BlockSpec("new_weapon_code", new_weapon_room.FEATURE, "equipment/new_gear/new_weapons.s", region="ext",
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    BlockSpec("new_weapon_rows", new_weapon_room.FEATURE, size=new_weapon_room.ROWS_BYTES, region="ext",
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    BlockSpec("new_weapon_stats", new_weapon_room.FEATURE, size=new_weapon_room.STATS_BYTES, region="ext",
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    BlockSpec("new_weapon_upgrades", new_weapon_room.FEATURE, size=new_weapon_room.UPGRADE_BYTES, scene=TOWN),
    BlockSpec("new_sharpness", new_weapon_room.FEATURE, size=new_weapon_room.SHARPNESS_BYTES, region="ext",
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    # The save's marks of the new ids past a class's own bits (equipment/new_gear/weapon_marks.py; docs/equipment/
    # equipment_data.md, "The save"): the function that gives an id its bit, its table and the six accessors' stubs
    BlockSpec("weapon_marks_code", new_weapon_room.FEATURE, "equipment/new_gear/weapon_marks.c", region="ext",
              defines=new_weapon_room.MARK_DEFINES,
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    BlockSpec("weapon_marks_table", new_weapon_room.FEATURE, size=new_weapon_room.MARK_TABLE_BYTES, region="ext",
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    BlockSpec("weapon_marks_stubs", new_weapon_room.FEATURE, size=new_weapon_room.MARK_STUBS_BYTES, region="ext",
              scene=RESIDENT, resident="stats and hooks reached from town and quest"),
    # The last runs of hunter recipes, and the complete Palico lists (retail pieces plus 41 slots and the end).
    *(BlockSpec(f"exclusive_{key}_recipes", EXCLUSIVES, size=count * gear.RECIPE_RECORD,
                values=True, scene=TOWN, read_in=(TOWN,))
      for key, count in (("armor", 73), ("weapon", 31), ("palico_weapon", 179 + 42),
                         ("palico_head", 168 + 42), ("palico_body", 174 + 42))),
    # The ported monsters' hunter equipment (equipment/new_gear/new_armor.py, new_recipes.py): the armor lookup's and
    # the create recipes' hooks; the new armor records (gear.ARMOR_ROOM per part, parts in layout.ARMOR_PARTS order) and
    # each type's first new id and table base; the new create recipes (gear.*_RECIPE_ROOM) and the runs where they sit
    # in the game's lists
    BlockSpec("new_armor", GEAR, "equipment/new_gear/new_armor.s", region="ext",
              scene=RESIDENT, resident="armor records read in both scenes"),
    BlockSpec("new_recipes", GEAR, "cheats/exclusive_gear.c", align=8, scene=TOWN,
              units=("equipment/new_gear/new_recipes.s",)),
    BlockSpec("exclusive_recipe_limits", EXCLUSIVES, size=6, scene=TOWN, values=True),
    BlockSpec("exclusive_tree_ids", EXCLUSIVES, size=96, region="ext", values=True,
              scene=RESIDENT, resident="the imported weapon ids for the game's upgrade reader"),
    BlockSpec("exclusive_view_ids", EXCLUSIVES, size=374, region="ext", values=True,
              scene=RESIDENT, resident="the title and the town both read the equipment ids"),
    BlockSpec("exclusive_view", EXCLUSIVES, "cheats/exclusive_view.c", region="ext", thumb=True, align=8,
              units=("cheats/exclusive_view.s",), scene=RESIDENT,
              resident="the title and the local equipment menus use the same availability check"),
    BlockSpec("exclusive_upgrade", EXCLUSIVES, "cheats/exclusive_upgrade.s", region="ext",
              scene=RESIDENT, resident="the game's upgrade reader also runs outside the Smithy"),
    BlockSpec("gear_armor_new", GEAR, size=gear.ARMOR_NEW_BYTES, region="ext",
              scene=RESIDENT, resident="armor records read in both scenes"),
    BlockSpec("gear_armor_records", GEAR, size=gear.ARMOR_RECORDS_BYTES, region="ext",
              scene=RESIDENT, resident="armor records read in both scenes"),
    BlockSpec("gear_armor_runs", GEAR, size=gear.RUNS_BYTES, scene=TOWN),
    BlockSpec("gear_weapon_runs", GEAR, size=gear.RUNS_BYTES, scene=TOWN),
    BlockSpec("gear_armor_recipes", GEAR, size=gear.ARMOR_RECIPE_ROOM * gear.RECIPE_RECORD, scene=TOWN),
    BlockSpec("gear_weapon_recipes", GEAR, size=gear.WEAPON_RECIPE_ROOM * gear.RECIPE_RECORD, scene=TOWN),
    # New Felyne gear (equipment/new_gear/new_felyne.py): the
    # bodies' and heads' stats and the body and weapon recipes, moved here with room for the new pieces
    # (felyne_data.block_specs). The recipes are the town's: the game's two words that name them are read by
    # FUN_002f80c0, under the lobby's facilities (read_in)
    *(BlockSpec(name, FELYNE, size=size,
                **({"scene": TOWN, "read_in": (TOWN,)} if name.endswith("_recipes") else
                   {"region": "ext", "scene": RESIDENT, "resident": "stats, marks and save: both scenes"}))
      for name, size in felyne_blocks()),
    # The save's marks of the Felyne ids past the window (equipment/new_gear/felyne_marks.py; docs/equipment/
    # equipment_data.md, "What the save keeps"): the function that gives an id its bit, its table (the ids marked in
    # the hunters' equipment arrays) and the four places' stubs
    BlockSpec("felyne_marks_code", FELYNE, "equipment/new_gear/felyne_marks.c", region="ext",
              defines=FELYNE_MARK_DEFINES, scene=RESIDENT, resident="stats, marks and save: both scenes"),
    BlockSpec("felyne_marks_table", FELYNE, size=FELYNE_MARK_TABLE_BYTES, region="ext",
              scene=RESIDENT, resident="stats, marks and save: both scenes"),
    BlockSpec("felyne_marks_stubs", FELYNE, "equipment/new_gear/felyne_marks.s", region="ext",
              scene=RESIDENT, resident="stats, marks and save: both scenes"),
    # A Felyne wearing a new piece is written to the save file wearing a Derring piece, and the real one is put back at
    # load (gameplay/felyne_save/felyne_save.py): the
    # hooks, the C and their table
    BlockSpec("felyne_save", FELYNE, "gameplay/felyne_save/felyne_save.c", region="ext", thumb=True, align=8,
              units=("gameplay/felyne_save/felyne_save.s",), defines=WIRE_DEFINES,
              scene=RESIDENT, resident="stats, marks and save: both scenes"),
    # The area move watchdog of monster_routes and the ported monsters (monsters/routes/patch.py): the hook, and the
    # limit in frames it counts a move up to
    BlockSpec("area_move_watch", MOVE_WATCH, "monsters/routes/area_move_watch.s", region="ext", scene=QUEST),
    BlockSpec("area_move_limit", MOVE_WATCH, size=4, region="ext", scene=QUEST),
    # A ported monster's severed tail (gameplay/tail_fall/tail_fall.py): the two hooks in the cut piece's update, the
    # monster's id with the motion's keys as floats, and the name
    # of the material animation that cools the piece
    BlockSpec("tail_fall", TAIL_FALL, "gameplay/tail_fall/tail_fall.c", region="ext", scene=QUEST),
    BlockSpec("tail_fall_data", TAIL_FALL, size=TAIL_FALL_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("tail_fall_animation", TAIL_FALL, size=TAIL_FALL_ANIMATION_SIZE, region="ext", scene=QUEST),
    # The recording probe's wrapper of the frame's wait for the GPU (tools/ui/ui_probe.py, patch_frame_marks): it keeps
    # the variable gui_frame_marks
    BlockSpec("gui_frame_marks_probe", GUI_FRAME_MARKS, "interface/game_gui/gui_frame_marks.s", region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    # The debug cheat insta kill (cheats/cheats.py): the hunter's attack
    # multiplied and capped, and its two words (multiplier, cap) from curated gui_presets.json
    BlockSpec("insta_kill", INSTA_KILL, "cheats/insta_kill.c", region="ext", scene=QUEST),
    BlockSpec("insta_kill_data", INSTA_KILL, size=8, region="ext", scene=QUEST),
    # The Wyporium's trade table with the trades of MH XX's new materials (gameplay/wyporium/trades.py): the game's
    # rows, the new ones and the terminator, with
    # room for one new row per material. The game's words that name it are read by the Wyporium (FUN_009b6d84,
    # FUN_00a53160) and aVillage's loading (FUN_009dd4c8), all the town's (read_in)
    BlockSpec(wyporium_trades.BLOCK, wyporium_trades.FEATURE, size=wyporium_trades.BLOCK_SIZE, scene=TOWN,
              read_in=(TOWN,)),
    # Whether a row of the table is open (gameplay/wyporium/trade_rows.c): a new row opens with its rank, by the lists
    # of what opens each rank (trades.py, `rows_data`)
    BlockSpec(wyporium_trades.CODE_BLOCK, wyporium_trades.FEATURE, "gameplay/wyporium/trade_rows.c", align=8,
              scene=TOWN),
    BlockSpec(wyporium_trades.DATA_BLOCK, wyporium_trades.FEATURE, size=wyporium_trades.DATA_SIZE, scene=TOWN),
    # The aspect ratios (cheats/aspect_ratio.py): the hooks' stubs, the logic, the factors
    BlockSpec("mod_settings_stub", MOD_SETTINGS, "interface/mod_settings/mod_settings_stub.s", region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    BlockSpec("mod_settings_code", MOD_SETTINGS, "interface/mod_settings/mod_settings.c", region="ext",
              units=("interface/mod_settings/aspect_list.c", "interface/mod_settings/mod_options.c",
                     "interface/mod_settings/option_list.c", "interface/appearance_peek/appearance_peek.c",
                     "interface/screen_kit/screen_kit.c", "interface/mod_settings/touch_rows.c",
                     "interface/hud_elements/hud_elements.c", "interface/hud_elements/hud_editor.c",
                     "interface/hud_elements/hud_elements_stub.s"),
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    BlockSpec("mod_settings_data", MOD_SETTINGS, size=MOD_SETTINGS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    BlockSpec("mod_options_stub", MOD_SETTINGS, "interface/mod_settings/mod_options_stub.s", region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    BlockSpec("mod_options_data", MOD_SETTINGS, size=MOD_OPTIONS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    BlockSpec("mod_raw_table", MOD_SETTINGS, size=MOD_RAW_TABLE_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    # Change Appearance at every item box: the town's stage lists with ui415 (box_appearance.py)
    BlockSpec("box_appearance_lists", MOD_SETTINGS, size=BOX_APPEARANCE_LISTS_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    # Holding L in Change Appearance hides the interface (interface/appearance_peek/appearance_peek.py): the cue's
    # names, word and priority
    BlockSpec("appearance_peek_data", MOD_SETTINGS, size=APPEARANCE_PEEK_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    # HUD Layout's data (interface/hud_elements/hud_elements.py data_block): its code is units of mod_settings_code;
    # the card file's hooks run at every save and load of a hunter
    BlockSpec("hud_elements_data", MOD_SETTINGS, size=HUD_ELEMENTS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the card file's hooks at every save and load; the editor opened from a quest"),
    BlockSpec("aspect_list_data", MOD_SETTINGS, size=ASPECT_LIST_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    # The page's rows for the touch screen's buttons (interface/mod_settings/touch_rows.py): their texts, the wait, the
    # switch's button
    BlockSpec("touch_rows_data", MOD_SETTINGS, size=TOUCH_ROWS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the options' gates of every scene; settings screen opened from town and quest"),
    # The split title's RomFS (install/title/split_romfs.py): the mount, the game data's open and the lookup, and the
    # game's nn::fs::FileStream::TryInitialize with its first instruction (the lookup's hook takes it)
    BlockSpec("split_romfs", SPLIT_ROMFS, "install/title/split_romfs.c", region="ext",
              scene=RESIDENT, resident="every file open"),
    BlockSpec("split_romfs_stub", SPLIT_ROMFS, "install/title/split_romfs_stub.s", region="ext",
              scene=RESIDENT, resident="every file open"),
    BlockSpec("aspect_stub", ASPECT_RATIO, "cheats/aspect_stub.s", region="ext",
              scene=RESIDENT, resident="every scene"),
    BlockSpec("aspect_code", ASPECT_RATIO, "cheats/aspect_ratio.c", region="ext",
              scene=RESIDENT, resident="every scene"),
    BlockSpec("aspect_data", ASPECT_RATIO, size=ASPECT_DATA_SIZE, region="ext", scene=RESIDENT, resident="every scene"),
    BlockSpec("aspect_anchors", ASPECT_RATIO, size=ASPECT_ANCHORS_SIZE, region="ext",
              scene=RESIDENT, resident="every scene"),
    # The menus' placement in the PC and Android app (cheats/aspect_app.py): the stubs, and aspect_ratio.c without what
    # the app does itself
    BlockSpec("aspect_app_stub", ASPECT_APP, "cheats/aspect_app_stub.s", region="ext",
              scene=RESIDENT, resident="every scene"),
    BlockSpec("aspect_app_code", ASPECT_APP, "cheats/aspect_ratio.c", region="ext", defines=("ASPECT_APP=1",),
              scene=RESIDENT, resident="every scene"),
    # Edit Character and Edit Palico (blocks/edit_character.py)
    *EDIT_CHARACTER_BLOCKS,
    # Event quests from the game's files on the event board (blocks/event_quests.py)
    *EVENT_QUEST_BLOCKS,
    # MH4G's and MH4U's exclusives (blocks/exclusives.py)
    *EXCLUSIVE_BLOCKS,
    # The Palicos' gear on its way to other consoles (blocks/felyne_wire.py)
    *FELYNE_WIRE_BLOCKS,
    BlockSpec("damage_numbers_stub", DAMAGE_NUMBERS, "interface/damage_numbers/damage_numbers_stub.s", region="ext",
              scene=RESIDENT, resident="entry stub"),
    BlockSpec("damage_numbers_walk", DAMAGE_NUMBERS, "interface/damage_numbers/damage_walk.c", region="ext",
              scene=RESIDENT, resident="every scene"),
    BlockSpec("damage_numbers_code", DAMAGE_NUMBERS, "interface/damage_numbers/damage_numbers.c", region="ext",
              scene=QUEST),
    BlockSpec("damage_numbers_data", DAMAGE_NUMBERS, size=DAMAGE_NUMBERS_DATA_SIZE, region="ext", scene=QUEST),
    # The C-stick turns the camera and the aims analogically: the entries for FUN_00b3cc64's question "is the C-stick
    # tilted", for the cameras' calls of FUN_00bfd028 and for the aim's hooks in FUN_00b2041c, and the curated tuning
    # (modern_camera.py data_block)
    BlockSpec(MODERN_CAMERA, MODERN_CAMERA, "gameplay/modern_camera/modern_camera.c", region="ext",
              defines=(f"DATA_SIZE={MODERN_CAMERA_DATA_SIZE}", f"STATE_SIZE={MODERN_CAMERA_STATE_SIZE}"),
              scene=RESIDENT, resident="the camera in both scenes"),
    BlockSpec("modern_camera_data", MODERN_CAMERA, size=MODERN_CAMERA_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the camera in both scenes"),
    BlockSpec("quest_layouts_stub", QUEST_LAYOUTS, "interface/quest_layouts/quest_layouts_stub.s", region="ext",
              scene=RESIDENT, resident="the GUI loader of every kind"),
    BlockSpec("quest_layouts_code", QUEST_LAYOUTS, "interface/quest_layouts/quest_layouts.c", region="ext",
              scene=RESIDENT, resident="the GUI loader of every kind"),
    BlockSpec("quest_layouts_data", QUEST_LAYOUTS, size=QUEST_LAYOUTS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the GUI loader of every kind"),
    BlockSpec("horn_songs_code", HORN_SONGS, "interface/horn_songs/horn_songs.c", region="ext", scene=QUEST),
    BlockSpec("horn_songs_data", HORN_SONGS, size=HORN_SONGS_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("world_sharpness_code", WORLD_SHARPNESS, "interface/world_sharpness/world_sharpness.c", region="ext",
              scene=QUEST),
    BlockSpec("world_sharpness_data", WORLD_SHARPNESS, size=WORLD_SHARPNESS_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("ultimate_ring_code", ULTIMATE_RING, "gameplay/ultimate/ring.c", region="ext", scene=QUEST),
    BlockSpec("ultimate_ring_data", ULTIMATE_RING, size=ULTIMATE_RING_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("item_marks_stub", ITEM_MARKS, "interface/item_marks/item_marks_stub.s", region="ext",
              scene=RESIDENT, resident="item icons in town and quest"),
    BlockSpec("item_marks_code", ITEM_MARKS, "interface/item_marks/item_marks.c", region="ext",
              scene=RESIDENT, resident="item icons in town and quest"),
    BlockSpec("item_marks_data", ITEM_MARKS, size=ITEM_MARKS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="item icons in town and quest"),
    # 8-aligned: a Thumb block's size depends on its address mod 8
    # In the town's pack (the Smithy is in the town scenes only), loaded behind the town's loading screen: a screen pack
    # of its own was read at the Smithy's first frame, and on an emulator its instruction-cache flush (svc 0x94) drops
    # every compiled translation, a stutter there. Its entries fall back to the game's own path
    # while the pack is out. The Smithy's state jump table's word 7 names weapon_tree_smithy_update's resident stub,
    # never the pack: a recompiler that does not read the mod's manifest takes the table whole when it builds (B398)
    BlockSpec("weapon_tree", WEAPON_TREE, "interface/weapon_tree/weapon_tree.c", thumb=True, align=8,
              units=("interface/screen_kit/screen_kit.c",), scene=TOWN,
              entries=("weapon_tree_entry=forge_join", "weapon_tree_upgrade=smithy_upgrade_game",
                       "weapon_tree_smithy_frame=smithy_tail_game", "weapon_tree_smithy_update=smithy_done")),
    BlockSpec("weapon_tree_data", WEAPON_TREE, size=WEAPON_TREE_DATA_SIZE, scene=TOWN),
    # The new map numbers 28 and 29 (maps/new_map.py): the sound bank's and map piece's switch stubs, the 20 map tables
    # grown to 30 entries and each new map's strings, lists and minimap records
    *(BlockSpec(name, NEW_MAP, source, size=size, region="ext",
                **({"scene": RESIDENT, "resident": NEW_MAP_RESIDENT[name]} if name in NEW_MAP_RESIDENT else
                   {"scene": QUEST}))
      for name, source, size in new_map_blocks()),
    # The new map's fog cycle: ColorFog's slot 10 and its data (each area's distances, the loop, the veils' levels)
    BlockSpec("misty_fog_cycle_code", NEW_MAP, "maps/misty_peaks/fog_cycle.c", region="ext", scene=QUEST),
    BlockSpec("misty_fog_cycle_data", NEW_MAP, size=FOG_CYCLE_DATA_SIZE, region="ext", scene=QUEST),
    # Boltreaver Astalos' pulling ball on the hunter: the hooks' code (its variable, boltreaver_pull_state, is the
    # extension's)
    # (16-aligned in the pack: ld's long-branch veneers back into the game are aligned, so its size depends on its
    # address modulo 16, which a pack's start, where it is first linked, has 0)
    BlockSpec("boltreaver_pull", BOLTREAVER_PULL, "gameplay/boltreaver_pull/boltreaver_pull.c", align=16, scene=PORT),
    # The cheats Interruptible Flex and Whetstone Sharpening Cancel: the hunter's update's call of the action's frame,
    # and the two Mod Settings options' ids (action_cancel.py action_cancel_data)
    BlockSpec("action_cancel", ACTION_CANCEL, "cheats/action_cancel/action_cancel.c", region="ext",
              scene=RESIDENT, resident="the hunter (town and quest)"),
    BlockSpec("action_cancel_data", ACTION_CANCEL, size=ACTION_CANCEL_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the hunter (town and quest)"),
    BlockSpec("anti_flinch", ANTI_FLINCH, "cheats/anti_flinch/anti_flinch.c", region="ext",
              units=("cheats/anti_flinch/anti_flinch_stub.s",),
              scene=RESIDENT, resident="mod_frame updates the local hunter in every scene"),
    BlockSpec("anti_flinch_data", ANTI_FLINCH, size=15 * 4, region="ext",
              scene=RESIDENT, resident="the action masks read by mod_frame"),
    BlockSpec("button_icons_code", BUTTON_ICONS, "interface/button_icons/button_icons.c", region="ext",
              scene=RESIDENT, resident="mod_frame keeps the button pictures in every scene",
              defines=(f"DATA_SIZE={BUTTON_ICONS_DATA_SIZE}", f"STATE_SIZE={BUTTON_ICONS_STATE_SIZE}",
                       f"STYLES={BUTTON_ICONS_STYLES}")),
    BlockSpec("button_icons_data", BUTTON_ICONS, size=BUTTON_ICONS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="read with button_icons_code"),
    # Screen Shake at No: the last calls of the two functions that play a camera clip, and the window its values are
    # averaged by (screen_shake.py data_block)
    BlockSpec("screen_shake", SCREEN_SHAKE, "gameplay/screen_shake/screen_shake.c", region="ext",
              scene=RESIDENT, resident="the camera clips of the scenes in town and in a quest",
              defines=(f"DATA_SIZE={SCREEN_SHAKE_DATA_SIZE}",)),
    BlockSpec("screen_shake_data", SCREEN_SHAKE, size=SCREEN_SHAKE_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="read with screen_shake"),
    # The Japanese keyboard beside MH4U's own: a tab or a script key pressed, the full keys made, the keyboard closed
    BlockSpec("japanese_keyboard", JAPANESE_TEXT, "interface/japanese_text/keyboard.c", region="ext",
              scene=RESIDENT, resident="names and chat, in town and in a quest"),
    # MH4G's letters in and out of memory: the C, and its sizes and names (letters.py letters_data)
    BlockSpec("letters", JAPANESE_TEXT, "interface/japanese_text/letters.c", region="ext",
              scene=RESIDENT, resident="every text, every load and every film, in any scene"),
    BlockSpec("letters_data", JAPANESE_TEXT, size=LETTERS_DATA_SIZE, values=True, region="ext",
              scene=RESIDENT, resident="read by the block letters"),
    # The damage multipliers: the hooks' stubs, the C and each row's option (damage_multipliers.py multipliers_data)
    BlockSpec("damage_multipliers_stub", DAMAGE_MULTIPLIERS, "cheats/damage_multipliers/damage_multipliers_stub.s",
              region="ext", scene=RESIDENT, resident="the hunter's health and a hit on a monster (town and quest)"),
    BlockSpec("damage_multipliers", DAMAGE_MULTIPLIERS, "cheats/damage_multipliers/damage_multipliers.c",
              region="ext", scene=RESIDENT, resident="the hunter's health and a hit on a monster (town and quest)"),
    BlockSpec("damage_multipliers_data", DAMAGE_MULTIPLIERS, size=DAMAGE_MULTIPLIERS_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the hunter's health and a hit on a monster (town and quest)"),
    # Charge Blade Guard Point: the action start's stub, the C and the row's option (guard_point.py guard_point_data)
    BlockSpec("guard_point_stub", GUARD_POINT, "cheats/guard_point/guard_point_stub.s", region="ext",
              scene=RESIDENT, resident="the hunter's action start (town and quest)"),
    BlockSpec("guard_point", GUARD_POINT, "cheats/guard_point/guard_point.c", region="ext",
              scene=RESIDENT, resident="the hunter's action start (town and quest)"),
    BlockSpec("guard_point_data", GUARD_POINT, size=GUARD_POINT_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the hunter's action start (town and quest)"),
    # Autotarget: the entries for the quest camera's call of FUN_00bfd028 and the hunter loop's call of FUN_00b17260,
    # and the curated tuning (autotarget.py data_block)
    BlockSpec(AUTOTARGET, AUTOTARGET, "interface/autotarget/autotarget.c", region="ext",
              defines=(f"DATA_SIZE={AUTOTARGET_DATA_SIZE}", f"STATE_SIZE={AUTOTARGET_STATE_SIZE}"),
              scene=RESIDENT, resident="the quest camera and the hunter's input in both scenes"),
    BlockSpec("autotarget_data", AUTOTARGET, size=AUTOTARGET_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the quest camera and the hunter's input in both scenes"),
    # Remove Traps (gameplay/trap_remove/trap_remove.py): the hunter's update's call of
    # the transition list's walk, the trap setting's frame 190, the balloon's choice and its request, and the curated
    # reach (trap_remove.py trap_remove_data)
    BlockSpec("trap_remove", TRAP_REMOVE, "gameplay/trap_remove/trap_remove.c", region="ext",
              defines=(f"STATE_SIZE={TRAP_REMOVE_STATE_SIZE}",),
              scene=RESIDENT, resident="the hunter's update and the HUD's balloon (town and quest)"),
    BlockSpec("trap_remove_data", TRAP_REMOVE, size=TRAP_REMOVE_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the hunter's update and the HUD's balloon (town and quest)"),
    # Long Sword Spirit Gauge (P3rd): the entries of the Long Sword gauge's level drop and of a hit's level gain, the
    # row's option and the curated times (spirit_gauge.py spirit_gauge_data)
    BlockSpec("spirit_gauge", SPIRIT_GAUGE, "cheats/spirit_gauge/spirit_gauge.c", region="ext",
              scene=RESIDENT, resident="the Long Sword's gauge each frame and a hit on a monster (town and quest)"),
    BlockSpec("spirit_gauge_data", SPIRIT_GAUGE, size=SPIRIT_GAUGE_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the Long Sword's gauge each frame and a hit on a monster (town and quest)"),
    # Quest Rotation Stabilizer: the two branches' stub, the C that asks the row and the row's option
    # (quest_rotation.py quest_rotation_data)
    BlockSpec("quest_rotation_stub", QUEST_ROTATION, "cheats/quest_rotation/quest_rotation_stub.s", region="ext",
              scene=RESIDENT, resident="the quest counter's list of Advanced Quests (town)"),
    BlockSpec("quest_rotation", QUEST_ROTATION, "cheats/quest_rotation/quest_rotation.c", region="ext",
              scene=RESIDENT, resident="the quest counter's list of Advanced Quests (town)"),
    BlockSpec("quest_rotation_data", QUEST_ROTATION, size=QUEST_ROTATION_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the quest counter's list of Advanced Quests (town)"),
    # Skip Smithy Forging Animation: the four calls' stub, the C that asks the row and the row's option
    # (smithy_skip.py smithy_skip_data)
    BlockSpec("smithy_skip_stub", SMITHY_SKIP, "cheats/smithy_skip/smithy_skip_stub.s", region="ext",
              scene=RESIDENT, resident="the Smithy's purchases (town)"),
    BlockSpec("smithy_skip", SMITHY_SKIP, "cheats/smithy_skip/smithy_skip.c", region="ext",
              scene=RESIDENT, resident="the Smithy's purchases (town)"),
    BlockSpec("smithy_skip_data", SMITHY_SKIP, size=SMITHY_SKIP_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the Smithy's purchases (town)"),
    # FUN_00922d1c's exit, shared: the stub that calls each slot's function and its table of calls (rage_exit.py)
    BlockSpec("rage_exit", RAGE_EXIT, "gameplay/monster_phases/rage_exit.s", region="ext", scene=QUEST),
    BlockSpec("rage_exit_calls", RAGE_EXIT, size=4 * RAGE_EXIT_SLOTS, region="ext", scene=QUEST),
    # The Difficulty overhaul: the hooks' stubs (every version's; the large monster's health of the update and the base
    # games, MH4G's own), the C and the data block of the tuning (data.py pack_data)
    BlockSpec("difficulty_stub", DIFFICULTY, "gameplay/difficulty/difficulty_stub.s", region="ext", scene=QUEST),
    BlockSpec("difficulty_health_stub", DIFFICULTY, "gameplay/difficulty/difficulty_health.s", region="ext",
              scene=QUEST),
    BlockSpec("difficulty_health_stub_g", DIFFICULTY, "gameplay/difficulty/difficulty_health_g.s", region="ext",
              scene=QUEST),
    BlockSpec("difficulty", DIFFICULTY, "gameplay/difficulty/difficulty.c", region="ext",
              defines=(f"FLOOR_MAX={DIFFICULTY_FLOOR_MAX}", f"DATA_SIZE={DIFFICULTY_DATA_SIZE}",
                       f"STATE_SIZE={DIFFICULTY_STATE_SIZE}", f"MARKS={DIFFICULTY_MARKS}"),
              scene=QUEST),
    BlockSpec("difficulty_data", DIFFICULTY, size=DIFFICULTY_DATA_SIZE, region="ext", values=True, scene=QUEST),
    # Instant Gather: the C that stands in for the gather action's count and give (instant_gather.py
    # instant_gather_data)
    BlockSpec("instant_gather", INSTANT_GATHER, "cheats/instant_gather/instant_gather.c", region="ext", scene=QUEST,
              defines=(f"STATE_SIZE={INSTANT_GATHER_STATE_SIZE}", f"POINTS={INSTANT_GATHER_POINTS}")),
    BlockSpec("instant_gather_data", INSTANT_GATHER, size=INSTANT_GATHER_DATA_SIZE, region="ext", scene=QUEST),
    # The Ultimate Move: the input update's stub, the C and its data (ultimate.py data_block)
    BlockSpec("ultimate_stub", ULTIMATE, "gameplay/ultimate/ultimate_stub.s", region="ext", scene=QUEST),
    BlockSpec("ultimate", ULTIMATE, "gameplay/ultimate/ultimate.c", region="ext", scene=QUEST),
    BlockSpec("ultimate_data", ULTIMATE, size=ULTIMATE_DATA_SIZE, region="ext", scene=QUEST),
    # The Dalamadur Heart: the pouches' rooms (no pouch takes it), the town's frame that puts it in the item box and the
    # rewards screen's cell (heart.py)
    BlockSpec("heart_pouch", ULTIMATE_HEART, "gameplay/ultimate/heart_pouch.s", region="ext",
              scene=RESIDENT, resident="the pouches' room is asked in town and in a quest"),
    BlockSpec("heart_town", ULTIMATE_HEART, "gameplay/ultimate/heart_town.c", align=8, scene=TOWN),
    BlockSpec("heart_town_data", ULTIMATE_HEART, size=HEART_TOWN_DATA_SIZE, values=True, scene=TOWN),
    BlockSpec("heart_reward", ULTIMATE_HEART, "gameplay/ultimate/heart_reward.c", region="ext", scene=QUEST),
    BlockSpec("heart_reward_data", ULTIMATE_HEART, size=HEART_REWARD_DATA_SIZE, region="ext", values=True,
              scene=QUEST),
    # The Long Sword's move: the stubs of the class's dispatcher and of the guard test, the C (its actions, the parry,
    # the counter) and its data (long_sword.py data_block)
    BlockSpec("long_sword_stub", ULTIMATE, "gameplay/ultimate/long_sword/long_sword_stub.s", region="ext",
              scene=QUEST),
    BlockSpec("long_sword", ULTIMATE, "gameplay/ultimate/long_sword/long_sword.c", region="ext", scene=QUEST,
              defines=(f"DATA_SIZE={LONG_SWORD_DATA_SIZE}",)),
    BlockSpec("long_sword_data", ULTIMATE, size=LONG_SWORD_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("long_sword_fx", ULTIMATE, size=LONG_SWORD_FX_SIZE, region="ext", scene=RESIDENT,
              resident="the effect manager reads the class's effect list wherever a Long Sword loads, town and quest"),
    BlockSpec("dual_blades_stub", ULTIMATE, "gameplay/ultimate/dual_blades/dual_blades_stub.s", region="ext",
              scene=QUEST),
    BlockSpec("dual_blades", ULTIMATE, "gameplay/ultimate/dual_blades/dual_blades.c", region="ext",
              scene=RESIDENT, resident="the class update checks the slot wherever a Dual Blades hunter updates",
              defines=(f"DATA_SIZE={DUAL_BLADES_DATA_SIZE}", f"STATE_SIZE={DUAL_BLADES_STATE_SIZE}")),
    BlockSpec("dual_blades_data", ULTIMATE, size=DUAL_BLADES_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("dual_blades_fx", ULTIMATE, size=DUAL_BLADES_FX_SIZE, region="ext", scene=RESIDENT,
              resident="the effect manager reads the class's effect list wherever Dual Blades load, town and quest"),
    BlockSpec("charge_blade_stub", ULTIMATE, "gameplay/ultimate/charge_blade/charge_blade_stub.s", region="ext",
              scene=QUEST),
    BlockSpec("charge_blade", ULTIMATE, "gameplay/ultimate/charge_blade/charge_blade.c", region="ext",
              scene=RESIDENT, resident="the class update checks the slot and the shield is posed wherever a Charge "
              "Blade shows, town and quest",
              defines=(f"DATA_SIZE={CHARGE_BLADE_DATA_SIZE}", f"STATE_SIZE={CHARGE_BLADE_STATE_SIZE}")),
    BlockSpec("charge_blade_data", ULTIMATE, size=CHARGE_BLADE_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("charge_blade_fx", ULTIMATE, size=CHARGE_BLADE_FX_SIZE, region="ext", scene=RESIDENT,
              resident="the effect manager reads the class's effect list wherever a Charge Blade loads"),
    # The Insect Glaive's move: the stub of the class's dispatcher, the C (its actions; the release, from the class's
    # per-frame update, which runs wherever an Insect Glaive hunter does) and its data (insect_glaive.py data_block)
    BlockSpec("insect_glaive_stub", ULTIMATE, "gameplay/ultimate/insect_glaive/insect_glaive_stub.s", region="ext",
              scene=QUEST),
    BlockSpec("insect_glaive", ULTIMATE, "gameplay/ultimate/insect_glaive/insect_glaive.c", region="ext",
              scene=RESIDENT, resident="the class's per-frame update calls its release test wherever an Insect Glaive "
              "hunter updates, town and quest",
              defines=(f"DATA_SIZE={INSECT_GLAIVE_DATA_SIZE}", f"STATE_SIZE={INSECT_GLAIVE_STATE_SIZE}")),
    BlockSpec("insect_glaive_data", ULTIMATE, size=INSECT_GLAIVE_DATA_SIZE, region="ext", scene=QUEST),
    BlockSpec("insect_glaive_fx", ULTIMATE, size=INSECT_GLAIVE_FX_SIZE, region="ext", scene=RESIDENT,
              resident="the effect manager reads the class's effect list wherever an Insect Glaive loads, town and "
              "quest"),
    # The Insect Glaive's move, the kinsect's side: the stubs of the kinsect's group 1 dispatch and of a hit's gather,
    # the C (the flight, the call, FUN_00cbfe48's answer for our acts at the act's start and its packet, also in town;
    # the release, from the class's per-frame update) and its data (kinsect.py data_block: the game's literal
    # 0x341394 names it, the records of the kinsect's every shot)
    BlockSpec("insect_glaive_kinsect_stub", ULTIMATE, "gameplay/ultimate/insect_glaive/kinsect_stub.s",
              region="ext", scene=QUEST),
    BlockSpec("insect_glaive_kinsect", ULTIMATE, "gameplay/ultimate/insect_glaive/kinsect.c", region="ext",
              scene=RESIDENT, resident="FUN_00cbfe48's calls (an act's start, its packet) and the class's per-frame "
              "update reach it wherever an Insect Glaive hunter acts, town and quest",
              defines=(f"DATA_SIZE={INSECT_GLAIVE_KINSECT_DATA_SIZE}",
                       f"STATE_SIZE={INSECT_GLAIVE_KINSECT_STATE_SIZE}",
                       f"READY_DATA_SIZE={INSECT_GLAIVE_READY_DATA_SIZE}",
                       f"READY_SAMPLES={INSECT_GLAIVE_READY_SAMPLES}")),
    BlockSpec("insect_glaive_kinsect_data", ULTIMATE, size=INSECT_GLAIVE_KINSECT_DATA_SIZE, region="ext",
              scene=QUEST),
    # ... and the kinsect's ready motion (ready.py: MH XX's motion 40 sampled per frame; zero frames until the
    # pipeline fills it from MH XX)
    BlockSpec("insect_glaive_ready_data", ULTIMATE, size=INSECT_GLAIVE_READY_DATA_SIZE, region="ext",
              scene=QUEST),
    # Scene skip: the entries the two scheduler classes' update slots (and one subclass's call) go to, and its data
    BlockSpec("scene_skip", SCENE_SKIP, "gameplay/scene_skip/scene_skip.c", region="ext",
              scene=RESIDENT, resident="the event scenes play in town and in a quest"),
    BlockSpec("scene_skip_data", SCENE_SKIP, size=SCENE_SKIP_DATA_SIZE, region="ext", scene=RESIDENT,
              resident="the event scenes play in town and in a quest"),
    # The skills of a set kept: FUN_00282d38's call of FUN_002f304c (skill_memo.py)
    BlockSpec("skill_memo", SKILL_MEMO, "interface/weapon_tree/skill_memo.c", region="ext",
              scene=RESIDENT, resident="a set's status, in every scene's equipment and status screens"),
    # The same hooks' blocks for MH4G (its loader asks the resource manager by the path; its quest pouch keeps the
    # item in another register): quest_layouts.c as quest_layouts_g.c, the stub's loader without a file loader, the
    # face's loader by path, the pouch's mark
    BlockSpec("quest_layouts_stub_g", MH4G_LAYOUTS, "interface/quest_layouts/quest_layouts_stub_g.s", region="ext",
              scene=RESIDENT, resident="the GUI loader of every kind"),
    BlockSpec("quest_layouts_code_g", MH4G_LAYOUTS, "interface/quest_layouts/quest_layouts_g.c", region="ext",
              scene=RESIDENT, resident="the GUI loader of every kind"),
    BlockSpec("face_loader_g", MH4G_LAYOUTS, "interface/hud/face_loader_g.s", region="ext",
              scene=RESIDENT, resident="the GUI loader of every kind"),
    BlockSpec("item_marks_stub_g", MH4G_LAYOUTS, "interface/item_marks/item_marks_stub_g.s", region="ext",
              scene=RESIDENT, resident="item icons in town and quest"),
    # MHGen's models with a pack weapon at id 255 (MH4G's Sword and Shield; equipment/mhgen/tables.py): the
    # sound_number hooks' block that gives that weapon its sound number, placed instead of sound_number
    BlockSpec("sound_number_wide", MH4G_LAYOUTS, "equipment/mhgen/sound_number_wide.s", region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),
    # The jukebox, two blocks: `jukebox_save`,
    # resident, holds the card's store and load hooks (jukebox_save_stub.s, jukebox_save.c: FUN_002adedc, the card
    # builder, runs in the title, the town and a quest) and what they reach (jukebox_core.c: the defaults, the owner,
    # the round's draw); `jukebox`, the town's, holds the engine with the menu's unit and the selector's stub (patch.py
    # data_block is the data's). The town's block calls the resident one; the resident one calls nothing of it.
    BlockSpec(JUKEBOX_SAVE, JUKEBOX, "music/jukebox/jukebox_save.c", region="ext",
              units=("music/jukebox/jukebox_core.c", "music/jukebox/jukebox_save_stub.s"),
              defines=(f"JUKEBOX_DATA_SIZE={JUKEBOX_DATA_SIZE}", f"JUKEBOX_STATE_SIZE={JUKEBOX_STATE_SIZE}")
              + JUKEBOX_MENU_DEFINES,
              scene=RESIDENT, resident="the Jukebox's save hooks: the card's builder, in the title, town and quest"),
    BlockSpec(JUKEBOX, JUKEBOX, "music/jukebox/jukebox.c", align=8,
              units=("music/jukebox/jukebox_area.c", "music/jukebox/jukebox_menu.c", "music/jukebox/jukebox.s")
              + JUKEBOX_MENU_UNITS,
              defines=(f"JUKEBOX_DATA_SIZE={JUKEBOX_DATA_SIZE}", f"JUKEBOX_STATE_SIZE={JUKEBOX_STATE_SIZE}")
              + JUKEBOX_MENU_DEFINES, scene=TOWN,
              entries=("jukebox_open",)),       # the START menu's row (touch_rows.c); 0 while the town's pack is out
    # the menu's Battle lists: the ids of the maps and the monsters of a build with battle music (patch.py battle_lists)
    BlockSpec(JUKEBOX_BATTLE, JUKEBOX, size=JUKEBOX_BATTLE_SIZE, values=True, scene=TOWN),
    # its data: the resident jukebox_reset and the round's draw read its limits and defaults
    BlockSpec("jukebox_data", JUKEBOX, size=JUKEBOX_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the resident jukebox_reset and the round's draw read it"),
    # the stage lists that load its menu's layout in every town area (music/jukebox/start_row.py)
    BlockSpec(JUKEBOX_LISTS, JUKEBOX, size=JUKEBOX_LISTS_SIZE, region="ext",
              scene=RESIDENT, resident="FUN_00c10ce8 reads the lists as an area's layouts load"),
    # The player's own songs: the index's reader and the check of a song's header (music/custom/custom_songs.h), which
    # the fights' pick and the town's Jukebox call
    BlockSpec("custom_songs_code", CUSTOM_SONGS, "music/custom/custom_songs.c", region="ext",
              defines=(f"CUSTOM_SONGS_STATE_SIZE={CUSTOM_SONGS_STATE_SIZE}",),
              scene=RESIDENT, resident="the fights' pick and the town's Jukebox ask it"),
    # Battle music: the pick of a fight's song at the theme's calls, with Khezu's, Speartip Crag's and the quest's
    # start's hooks (music/battle/battle_pick.c, its stubs battle_pick.s); what each theme site called before it
    # (patch.py: the game's function or monster_phases' wrap); its numbers (patch.py data_block)
    BlockSpec("battle_music", BATTLE_MUSIC, "music/battle/battle_pick.c", region="ext",
              units=("music/battle/battle_pick.s",),
              defines=(f"JUKEBOX_DATA_SIZE={JUKEBOX_DATA_SIZE}", f"JUKEBOX_STATE_SIZE={JUKEBOX_STATE_SIZE}",
                       f"BATTLE_MUSIC_DATA_SIZE={BATTLE_MUSIC_DATA_SIZE}",
                       f"BATTLE_MUSIC_STATE_SIZE={BATTLE_MUSIC_STATE_SIZE}") + JUKEBOX_MENU_DEFINES, scene=QUEST),
    BlockSpec("battle_music_calls", BATTLE_MUSIC, size=4 * BATTLE_MUSIC_SITES, region="ext", scene=QUEST),
    BlockSpec("battle_music_data", BATTLE_MUSIC, size=BATTLE_MUSIC_DATA_SIZE, region="ext", values=True, scene=QUEST),
    # The launcher's files' reader (save/launcher_files.c): mod_options.c's cheats gate and launcher options ask it
    BlockSpec("launcher_files_code", LAUNCHER_FILES, "save/launcher_files.c", region="ext", thumb=True, align=8,
              scene=RESIDENT, resident="the START menu's frame asks it in the title, town and quest"),
    # Heavenfall Beta's sidecars: the stubs of the four sites, and the C linked with the extras core (save/c/extras.c)
    # and what an older Heavenfall left (save/c/heav.c; its expedition records cleaned by save/c/everwood_record.c).
    # HF_HEAV_NO_MAIN: the rows of the main edition alone (the Guild Quests its export sets apart and its own
    # combinations) are numbers another build holds here, so this game never moves a Guild Quest
    # (save/c/heav_tables.h HF_HEAV_MAIN)
    BlockSpec("beta_sidecar_stubs", BETA_SIDECAR, "save/beta_sidecar.s", region="ext",
              scene=RESIDENT, resident="Heavenfall Beta's save, in the title, town and quest"),
    BlockSpec("beta_sidecar_code", BETA_SIDECAR, "save/beta_sidecar.c", region="ext", thumb=True, align=8,
              units=("save/c/extras.c", "save/c/heav.c", "save/c/everwood_record.c"), defines=("HF_HEAV_NO_MAIN=1",),
              scene=RESIDENT, resident="Heavenfall Beta's save, in the title, town and quest"),
    # Layered Sets and Combined Sets' save: the card's store and load stubs (FUN_002ae94c, FUN_002ae018), the C (the
    # pair of files and the image; layered_sets_now, which the town's layered_town calls) and its data word (1: both
    # hooks placed)
    BlockSpec("layered_sets_stubs", LAYERED_SETS, "equipment/layered/layered_sets_save.s", region="ext",
              scene=RESIDENT, resident="the card's save and load run in the title, town and quest"),
    BlockSpec("layered_sets_code", LAYERED_SETS, "equipment/layered/layered_sets_save.c", region="ext", thumb=True,
              align=8, scene=RESIDENT, resident="the card's save and load run in the title, town and quest"),
    BlockSpec("layered_sets_data", LAYERED_SETS, size=4, region="ext", values=True,
              scene=RESIDENT, resident="the card's save and load run in the title, town and quest"),
    # The debug fog control's code and data (a diagnostics file's only)
    BlockSpec("misty_fog_debug_code", MISTY_FOG_DEBUG, "maps/misty_peaks/fog_debug.c", region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("misty_fog_debug_data", MISTY_FOG_DEBUG, size=FOG_DEBUG_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    # Skip Quest End Timer and No Time Limit on Rewards Screen: the three hooks' stubs, the C, each cheat's option and
    # the countdown's speed (quest_timers.py timers_data)
    BlockSpec("quest_timers_stub", QUEST_TIMERS, "cheats/quest_timers/quest_timers_stub.s", region="ext", scene=QUEST),
    BlockSpec("quest_timers", QUEST_TIMERS, "cheats/quest_timers/quest_timers.c", region="ext", scene=QUEST),
    BlockSpec("quest_timers_data", QUEST_TIMERS, size=QUEST_TIMERS_DATA_SIZE, region="ext", scene=QUEST),
    # Send All to Box: the stubs that take the result scene's two calls, the C and the row's option with the Palico
    # lists' shift (send_all_box.py box_data)
    BlockSpec("send_all_box_stub", SEND_ALL_BOX, "cheats/send_all_box/send_all_box_stub.s", region="ext", scene=QUEST),
    BlockSpec("send_all_box", SEND_ALL_BOX, "cheats/send_all_box/send_all_box.c", region="ext", scene=QUEST),
    BlockSpec("send_all_box_data", SEND_ALL_BOX, size=SEND_ALL_BOX_DATA_SIZE, region="ext", scene=QUEST),
    # Eat and Drink Faster: the C that stands in for the speed code's skill calls and the drink's last branch, and the
    # row's option (eat_fast.py eat_fast_data)
    BlockSpec("eat_fast", EAT_FAST, "cheats/eat_fast/eat_fast.c", region="ext", scene=QUEST),
    BlockSpec("eat_fast_data", EAT_FAST, size=EAT_FAST_DATA_SIZE, region="ext", scene=QUEST),
    # Capture Guru and Autotracker always on: the two hooks' stubs, the C and each cheat's option (map_skills.py
    # skills_data)
    BlockSpec("map_skills_stub", MAP_SKILLS, "cheats/map_skills/map_skills_stub.s", region="ext", scene=QUEST),
    BlockSpec("map_skills", MAP_SKILLS, "cheats/map_skills/map_skills.c", region="ext", scene=QUEST),
    BlockSpec("map_skills_data", MAP_SKILLS, size=MAP_SKILLS_DATA_SIZE, region="ext", scene=QUEST),
    # New species in the Everwood: the draw's lists that gain a species (gameplay/everwood_species/draw.py; docs/game/
    # everwood.md, A5). The draw runs after a quest's result, in the quest scene, which stays in the executable; the
    # game's own pointer words name the copies. Only numbers (entries of species, quests, weights), no address.
    BlockSpec("everwood_lists", EVERWOOD_SPECIES, size=EVERWOOD_LISTS_SIZE, region="ext", values=True, scene=QUEST),
    # ... and the two readers of the lists without the game's fixed counts, for a list that passes them ("EW2")
    BlockSpec("everwood_draw", EVERWOOD_SPECIES, "gameplay/everwood_species/everwood_draw.c", region="ext",
              defines=(f"EVERWOOD_LIST_ROOM={EVERWOOD_LIST_ROOM}",), scene=QUEST),
    # Expeditions posted as quests in the room (gameplay/expedition_post/expedition_post_net.c; docs/gameplay/
    # expedition_post.md, "In the quest"): the quest's network gates, read as a networked quest's while the quest is a
    # posted expedition
    BlockSpec("expedition_post_net", EXPEDITION_POST, "gameplay/expedition_post/expedition_post_net.c", region="ext",
              units=("gameplay/expedition_post/expedition_post_net.s",), scene=RESIDENT,
              resident="the quest's network gates, reached by the session's sends in every scene"),
    # The Debug menu of Mod Settings: its C and its data (a build with the Debug option's only)
    BlockSpec("ultimate_debug_code", ULTIMATE_DEBUG, "gameplay/ultimate/debug_menu.c", region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("ultimate_debug_data", ULTIMATE_DEBUG, size=ULTIMATE_DEBUG_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    # The diagnostics block: the hook stubs, the C and the watch lists (a diagnostics file's only)
    BlockSpec("trio_diag_stub", TRIO_DIAG, "diagnostics/trio_diag_stub.s", region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("trio_diag_code", TRIO_DIAG, "diagnostics/trio_diag.c", region="ext",
              defines=(f"TRIO_LOG_SIZE={TRIO_DIAG_LOG_SIZE}",),
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("trio_diag_data", TRIO_DIAG, size=TRIO_DIAG_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    # The online sync log's block, after the trio diagnostics (a diagnostics file's only)
    BlockSpec("sync_diag_stub", SYNC_DIAG, "diagnostics/sync_diag_stub.s", region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("sync_diag_code", SYNC_DIAG, "diagnostics/sync_diag.c", region="ext",
              defines=(f"SYNC_LOG_SIZE={SYNC_DIAG_LOG_SIZE}",),
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("sync_diag_data", SYNC_DIAG, size=SYNC_DIAG_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    # The sound latch of the Felynes' rocket, after the online sync log (a diagnostics file's only)
    BlockSpec("sound_latch_stub", SOUND_LATCH, "diagnostics/sound_latch_stub.s", region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("sound_latch_code", SOUND_LATCH, "diagnostics/sound_latch.c", region="ext",
              defines=(f"LATCH_LOG_SIZE={SOUND_LATCH_LOG_SIZE}", f"WATCH_LOG_SIZE={SOUND_WATCH_LOG_SIZE}"),
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("sound_latch_data", SOUND_LATCH, size=SOUND_LATCH_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    # The RAM manager's probe log, after the sound latch (a diagnostics run's only): the hooks' stubs and the C
    BlockSpec("memory_diag_stubs", MEMORY_DIAG, size=MEMORY_DIAG_STUBS_SIZE, region="ext",
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    BlockSpec("memory_diag_code", MEMORY_DIAG, "diagnostics/memory_diag.c", region="ext",
              defines=NEW_ID_DEFINES + (f"PORT_PACK_SLOT={PACK_SLOTS[PORT]}", f"MDIAG_LOG_SIZE={MEMORY_DIAG_LOG_SIZE}"),
              scene=RESIDENT, resident="a diagnostic build's only, never a player's"),
    )


def _declared() -> tuple[tuple[str, ...], tuple[BlockSpec, ...]]:
    """PACKED_LAST and BLOCKS, made on first use (`__getattr__`): they take sizes and lists from the ported monsters'
    and the equipment's modules, which a module that only needs a constant or GAME_SYMBOLS (the single-screen mode,
    an edition without the ported monsters) never loads. The list stays at the margin as
    before."""
    from core.monsters.porting.called_small import c_defines as pack_defines  # noqa: F401
    from core.monsters.porting.ground_shadow import c_defines as shadow_defines  # noqa: F401
    from core.monsters.porting.hf_records import C_DEFINES as RECORDS_DEFINES, STUBS_SIZE as RECORDS_STUBS  # noqa: F401
    from core.monsters.porting.motion_places import C_DEFINES as PLACES_DEFINES, table_size as places_table_size  # noqa: F401
    from core.monsters.porting.new_id_data import C_DEFINES as NEW_ID_DEFINES, LOADER_DEFINES  # noqa: F401
    from core.monsters.porting.new_id_data import block_specs as new_id_blocks  # noqa: F401
    from core.monsters.porting.new_id_data import NEW_IDS  # noqa: F401
    from core.monsters.porting.proof_blocks import (  # noqa: F401
        PORT_TABLE, SHARED, entries_size, monster_block_specs, resident_names, shared_block_specs,
    )
    from core.monsters.porting.spec import BUBBLE_BIND_BLOCK, BUBBLE_FX_BLOCK, BUBBLE_FX_SIZE, BUILT  # noqa: F401
    from core.equipment.new_gear import gear_space as gear  # noqa: F401
    from core.equipment.tables import item_data  # noqa: F401
    from core.equipment.new_gear import new_weapon_room  # noqa: F401
    from core.equipment.mhgen.felyne_pack import FELYNE_IDS, FIRST_MODEL, SOUND_SLOT  # noqa: F401
    from core.equipment.mhgen.felyne_hang import BLOCK_SIZE as FELYNE_HANG_SIZE  # noqa: F401
    from core.equipment.new_gear.felyne_data import FEATURE as FELYNE  # noqa: F401
    from core.equipment.new_gear.felyne_data import block_specs as felyne_blocks  # noqa: F401
    from core.equipment.new_gear.felyne_data import MARK_DEFINES as FELYNE_MARK_DEFINES  # noqa: F401
    from core.equipment.new_gear.felyne_data import MARK_TABLE_BYTES as FELYNE_MARK_TABLE_BYTES  # noqa: F401
    from core.gameplay.quests.quest_lists import CARAVAN_LIST_LENGTH, EVENT_QUEST_ROOM  # noqa: F401
    from core.gameplay.quests.quest_lists import HALL_LIST_LENGTH, NEW_QUEST_ROOM, SAVE_LIST_LENGTH  # noqa: F401
    from core.gameplay.wyporium import trades as wyporium_trades  # noqa: F401
    from core.gameplay.tail_fall.tail_fall import ANIMATION_SIZE as TAIL_FALL_ANIMATION_SIZE  # noqa: F401
    from core.maps.new_map_data import block_specs as new_map_blocks  # noqa: F401
    from core.gameplay.tail_fall.tail_fall import DATA_SIZE as TAIL_FALL_DATA_SIZE  # noqa: F401
    packed_last = (GAME_GUI, SHARED, PACKS, *(spec.key for spec in BUILT[:2]), ITEMS, new_weapon_room.FEATURE, GEAR,
                   FELYNE, BUBBLEBLIGHT, *(spec.key for spec in BUILT[2:]), MOVE_WATCH, TAIL_FALL,
                   GUI_FRAME_MARKS, INSTA_KILL, wyporium_trades.FEATURE, RARE_EXCHANGE, MEOWNSTER_SCRAP, MODERN_CAMERA,
                   MOD_SETTINGS, SPLIT_ROMFS, ASPECT_RATIO, WEAPON_TREE, NEW_MAP, BOLTREAVER_PULL, MISTY_FOG_DEBUG,
                   RADIAL_MENU, QUEST_TIMERS, MAP_SKILLS, ACTION_CANCEL, DAMAGE_MULTIPLIERS, JUKEBOX, LAUNCHER_FILES,
                   BETA_SIDECAR, GUARD_POINT, AUTOTARGET, TRAP_REMOVE, SPIRIT_GAUGE, QUEST_ROTATION, SKILL_MEMO,
                   MH4G_LAYOUTS, SMITHY_SKIP, RAGE_EXIT, DIFFICULTY, SEND_ALL_BOX, INSTANT_GATHER, TRADE_ICONS,
                   ULTIMATE, ULTIMATE_HEART, LAYERED_SETS, ULTIMATE_DEBUG, EAT_FAST, SCENE_SKIP, SEAMLESS_COOP,
                   CARAVAN_NET, STORY_CUTSCENES, STORY_NOTICES, ANTI_FLINCH, BUTTON_ICONS, SCREEN_SHAKE, JAPANESE_TEXT,
                   CUSTOM_SONGS, BATTLE_MUSIC, ASPECT_APP, EVENT_QUESTS, EXCLUSIVES, FELYNE_WIRE, EDIT_CHARACTER,
                   TRIO_DIAG, SYNC_DIAG, SOUND_LATCH, MEMORY_DIAG)
    from core.gameplay.difficulty.data import DATA_SIZE as DIFFICULTY_DATA_SIZE, FLOOR_MAX as DIFFICULTY_FLOOR_MAX  # noqa: F401
    ctx = locals().copy()
    specs = core_blocks(ctx) + _port_and_extra_blocks(ctx)
    # The stubs of the packs' declared entries (BlockSpec.entries), which the build fills: two stubs' room for an
    # entry that opens its screen's pack (BlockSpec.opens)
    entries = sum(len(spec.entries) + len(spec.opens) for spec in specs)
    return packed_last, specs + ((BlockSpec(ENTRY_STUBS, PACKS, size=PACK_STUB_SIZE * entries, region="ext",
                                            scene=RESIDENT, resident="the entries into the packs, which resident "
                                            "blocks call (they fall back while the pack is out)"),) if entries else ())
