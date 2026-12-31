"""Core executable block declarations (resident, interface, gameplay, equipment, cheats, save, music)."""

from core.equipment.mhgen.equipment_pack import CLOTH_IDS
from core.game.executable.blocks.spec import (
    BlockSpec, PORT, QUEST, RESIDENT, TOWN,
)
from core.game.executable.blocks.constants import (
    BUBBLEBLIGHT,
    CARAVAN_HALL_CARD_SIZE,
    CARAVAN_HALL_LISTS_SIZE,
    CARAVAN_HALL_MARKS_SIZE,
    CREATION_CAMERA_SIZE,
    ELDER_HALL_FORGE_DATA_SIZE,
    GAME_GUI,
    GAME_GUI_TABLE_SIZE,
    KEY_QUEST_ROOM,
    MEOWNSTER_SCRAP,
    RADIAL_DATA_SIZE,
    RADIAL_DRAW_DATA_SIZE,
    RADIAL_EDITOR_DATA_SIZE,
    RADIAL_MENU,
    RARE_EXCHANGE,
    SINGLE_SCREEN,
    SINGLE_SCREEN_FRAME_TABLE_SIZE,
    SINGLE_SCREEN_LABEL_TABLE_SIZE,
    SINGLE_SCREEN_TABLE_SIZE,
    SINGLE_SCREEN_VIEW_KEEP_SIZE,
    TRADE_ICONS,
    XX_GIMMICK_TABLE_SIZE,
)
from core.game.executable.blocks.pack_slots import (
    CARAVAN_NET,
    CARAVAN_NET_DATA_SIZE,
    EVERWOOD_SPECIES,
    EVERWOOD_SPECIES_SIZE,
    EXPEDITION_POST,
    EXPEDITION_POST_DATA_SIZE,
    EXPEDITION_POST_MARKS_SIZE,
    MACHINERY_ENTRIES,
    MEMORY_BOOT,
    MEMORY_BOOT_ROWS_SIZE,
    MOVIE_GUARD,
    MOVIE_GUARD_DATA_SIZE,
    NEW_ID_WHY,
    SAVE_LAYOUT,
    SAVE_LAYOUT_SIZE,
    SEAMLESS_COOP,
    STORY_CUTSCENES,
    STORY_CUTSCENES_DATA_SIZE,
    STORY_NOTICES,
    STORY_NOTICES_DATA_SIZE,
)


def core_blocks(ctx: dict) -> tuple[BlockSpec, ...]:
    shadow_defines = ctx.get('shadow_defines')
    RECORDS_DEFINES = ctx.get('RECORDS_DEFINES')
    RECORDS_STUBS = ctx.get('RECORDS_STUBS')
    PLACES_DEFINES = ctx.get('PLACES_DEFINES')
    places_table_size = ctx.get('places_table_size')
    LOADER_DEFINES = ctx.get('LOADER_DEFINES')
    new_id_blocks = ctx.get('new_id_blocks')
    PORT_TABLE = ctx.get('PORT_TABLE')
    SHARED = ctx.get('SHARED')
    shared_block_specs = ctx.get('shared_block_specs')
    BUILT = ctx.get('BUILT')
    FELYNE_IDS = ctx.get('FELYNE_IDS')
    FIRST_MODEL = ctx.get('FIRST_MODEL')
    SOUND_SLOT = ctx.get('SOUND_SLOT')
    FELYNE_HANG_SIZE = ctx.get('FELYNE_HANG_SIZE')
    CARAVAN_LIST_LENGTH = ctx.get('CARAVAN_LIST_LENGTH')
    HALL_LIST_LENGTH = ctx.get('HALL_LIST_LENGTH')
    NEW_QUEST_ROOM = ctx.get('NEW_QUEST_ROOM')
    EVENT_QUEST_ROOM = ctx.get('EVENT_QUEST_ROOM')
    SAVE_LIST_LENGTH = ctx.get('SAVE_LIST_LENGTH')
    return (
    # Makes the extension executable at the game's entry; placed with the first block in "ext"
    # (code_space.Layout.extend).
    BlockSpec("ext_bootstrap", "extension", "game/executable/ext_bootstrap.s", region="text_tail",
              scene=RESIDENT, resident="the bootstrap"),
    # The heap sizes at boot (game/executable/memory_boot.py): the hook's stub, the C and the rows the build fills
    BlockSpec("memory_boot_hook", MEMORY_BOOT, "game/executable/memory_boot_hook.s", region="ext",
              scene=RESIDENT, resident="the heap sizes at boot, before any scene"),
    BlockSpec("memory_boot", MEMORY_BOOT, "game/executable/memory_boot.c", region="ext",
              scene=RESIDENT, resident="the heap sizes at boot, before any scene"),
    BlockSpec("memory_boot_rows", MEMORY_BOOT, size=MEMORY_BOOT_ROWS_SIZE, region="ext",
              scene=RESIDENT, resident="the heap sizes at boot, before any scene"),
    # Where the save object's parts are in the game version (game/executable/save_base.py, save_layout.h): zero in the
    # update, the version's own words written by the rebase; every block that reads the save object reads it
    BlockSpec("save_layout", SAVE_LAYOUT, size=SAVE_LAYOUT_SIZE, region="ext",
              scene=RESIDENT, resident="every block that reads the save object, in any scene or pack"),
    # Movie packet buffer guard (game/executable/movie_guard.py; docs/bugs/B1001-B1050.md B1023): pre-reserves the
    # demuxer's video, sound and linear wrap buffers in Resource and turns error 9 into clean movie end (0x11)
    BlockSpec("movie_guard", MOVIE_GUARD, "game/executable/movie_guard.c", region="ext",
              units=("game/executable/movie_guard.s",), scene=RESIDENT,
              resident="movie playback in towns and quests (B1023)"),
    BlockSpec("movie_guard_data", MOVIE_GUARD, size=MOVIE_GUARD_DATA_SIZE, values=True, region="ext",
              scene=RESIDENT, resident="movie playback in towns and quests (B1023)"),
    BlockSpec("minimap_wrapper", "hud_scale", "interface/hud/minimap_wrapper.s", scene=QUEST),
    # The minimap icons the placement functions do not project (the zoomed area view's zoom and offsets, the
    # Everwood's fixed points, scaled) and its two floats (scale, 64 (1 - scale)), which
    # code_patch.patch_minimap_icons fills
    BlockSpec("minimap_zoom", "hud_scale", "interface/hud/minimap_zoom.c", region="ext", scene=QUEST),
    BlockSpec("minimap_zoom_data", "hud_scale", size=8, region="ext", scene=QUEST),
    # The talk windows at the HUD size only in a quest (each frame, after the GUI's pop-up update) and their data: the
    # quest game modes' bits and per window its name hash, its null's and the null's x, y and scale in a quest
    # (code_patch.patch_talk_size)
    BlockSpec("talk_size", "hud_scale", "interface/hud/talk_size.c", region="ext",
              scene=RESIDENT, resident="talk size (sMhMain's move)"),
    BlockSpec("talk_size_data", "hud_scale", size=4 + 6 * 20, region="ext",
              scene=RESIDENT, resident="talk size (sMhMain's move)"),
    # The bowgun's "Reload", rounds and bullets under the scope's crosshair at every HUD size and picture (each frame a
    # bowgun is drawn); the aspect ratio's patch places it too (code_patch.patch_scope_ammo)
    BlockSpec("scope_ammo", "hud_scale", "interface/hud/scope_ammo.c", region="ext", scene=QUEST),
    BlockSpec("target_button", "touchless_target", "interface/hud/target_button.s",
              scene=RESIDENT, resident="text_tail page"),
    BlockSpec("dpad_filter", "touchless_target", "interface/hud/dpad_filter.s",
              scene=RESIDENT, resident="text_tail page"),
    BlockSpec("face_loader", "target_face", "interface/hud/face_loader.s", scene=RESIDENT, resident="text_tail page"),
    BlockSpec("face_free", "target_face", "interface/hud/face_free.s", scene=RESIDENT, resident="text_tail page"),
    BlockSpec("face_show", "target_face", "interface/hud/face_show.s", scene=RESIDENT, resident="text_tail page"),
    BlockSpec("face_params", "target_face", size=16,
              scene=RESIDENT, resident="text_tail page"),  # float x, y, scale (code_patch.face_params), dead shade
    BlockSpec("target_face", "target_face", "interface/hud/target_face.c", thumb=True,
              scene=RESIDENT, resident="text_tail page"),
    BlockSpec("new_game_skip", "skip_intro", "gameplay/new_game_skip/new_game_skip.s",
              scene=RESIDENT, resident="text_tail page"),
    BlockSpec("new_game_data", "skip_intro", size=0x64,
              scene=RESIDENT, resident="text_tail page"),  # gameplay/new_game_skip/new_game_skip.py, new_game_data()
    # skip_caravan_tutorial runs new_game_skip and then writes the caravan tutorial's results. text_tail is full: in the
    # extension, like fast_text, so no older block moves.
    BlockSpec("new_game_tutorial", "skip_caravan_tutorial", "gameplay/new_game_skip/new_game_tutorial.s", region="ext",
              scene=RESIDENT, resident="the title's new game"),
    BlockSpec("new_game_tutorial_data", "skip_caravan_tutorial", size=0x180, region="ext",
              scene=RESIDENT, resident="the title's new game"),  # caravan_tutorial_data()
    BlockSpec("cutscene_map_check", "intro_cutscenes", "gameplay/intro_cutscenes/cutscene_map_check.s",
              scene=RESIDENT, resident="text_tail page"),
    # In the extension, so the older blocks keep their places.
    BlockSpec("fast_text", "fast_text", "interface/fast_text/fast_text.s", region="ext",
              scene=RESIDENT, resident="texts in both scenes"),
    BlockSpec("fast_gathering", "fast_gathering", "gameplay/fast_gathering/fast_gathering.s", region="ext",
              scene=QUEST),
    # Holding A repeats it (gameplay/hold_a/hold_a.py): three entries, one for the hunter's
    # input and one for each panel that takes items one at a time. Resident: the field's A and the quest's rewards run
    # in a quest (B138)
    BlockSpec("hold_a", "hold_a", "gameplay/hold_a/hold_a.c", region="ext",
              scene=RESIDENT, resident="the hunter's A in town and quest, the quest's rewards and the claims (B138)"),
    # The system keyboard (interface/system_keyboard/system_keyboard.py): the poll
    # of the game's keyboard runs the 3DS system keyboard's applet
    BlockSpec("system_keyboard", "system_keyboard", "interface/system_keyboard/system_keyboard.c", region="ext",
              scene=RESIDENT, resident="chat in both scenes"),
    # Select and Start follow the game's option START (gameplay/select_kick/select_kick.py): two entries, one for the
    # SDK's pad step and one for the Game Menu's per-frame logic
    BlockSpec("select_kick", "select_kick", "gameplay/select_kick/select_kick.c", region="ext",
              scene=RESIDENT, resident="town and quest"),
    # START skips a slain monster's death camera (gameplay/death_camera_skip/death_camera_skip.py): one entry, for the
    # camera manager's call of a camera sequence's frame
    BlockSpec("death_camera_skip", "skip_death_camera", "gameplay/death_camera_skip/death_camera_skip.c", region="ext",
              scene=QUEST),
    # Gypceros' feigned death with the clear's tune and the death camera (gameplay/feigned_death/feigned_death.py): the
    # class's action start, four calls of the music's and the camera's frames and
    # one of the death camera's request, and the two starts of his attack as he gets up; the data block holds the quest
    # manager's fields, the tune's player and that attack's factor
    BlockSpec("feigned_death", "feigned_death", "gameplay/feigned_death/feigned_death.c", region="ext", scene=QUEST),
    BlockSpec("feigned_death_data", "feigned_death", size=28, region="ext", scene=QUEST),
    # START does what the touch screen's Skip does (gameplay/intro_skip/intro_skip.py):
    # three entries, for the touch bar input's call of a button's frame and the event player's two calls of the sound
    # control
    BlockSpec("intro_skip", "skip_monster_intro", "gameplay/intro_skip/intro_skip.c", region="ext", scene=QUEST),
    # The virtual map of monster_routes (monsters/routes/patch.py): its hooks, its
    # (species, real map) entries (patch.ENTRY bytes each, patch.MAX_ENTRIES, plus the end marker) and their
    # translations (patch.TABLE bytes each, patch.MAX_TABLES).
    BlockSpec("virtual_map", "monster_routes", "monsters/routes/virtual_map.s", region="ext", scene=QUEST,
              units=("monsters/routes/weak_nest.c",)),
    # The areas a species' weak request and request to eat ask for in place of its host's (patch.WEAK_ENTRY bytes each,
    # patch.MAX_WEAK, plus the end marker).
    BlockSpec("weak_areas", "monster_routes", size=4 * 16 + 4, region="ext", scene=QUEST),
    BlockSpec("virtual_maps", "monster_routes", size=4 * 352 + 4, region="ext", scene=QUEST),
    BlockSpec("virtual_map_tables", "monster_routes", size=32 * 160, region="ext", scene=QUEST),
    # Layered Gear's looks applied, which run in town, quest and online (layered_selector.c: the hooks, the render, the
    # save; the units: the Felynes' looks felyne_looks.c, the online half layered_online.c, the switch, the Guild Card,
    # the item box's stubs layered_box.c) and its catalogs (equipment/layered/layered_equipment.py, layered_data(),
    # felyne_looks_data: felyne_looks.py). The screens only town runs are the block layered_town below.
    # 8-aligned: its size depends on its address mod 8 (alignment padding inside the C block).
    BlockSpec("layered_selector", "layered_equipment", "equipment/layered/layered_selector.c", region="ext", thumb=True,
              align=8, units=("equipment/layered/felyne_looks.c", "equipment/layered/layered_online.c",
                     "equipment/layered/layered_switch.c", "equipment/layered/layered_card.c",
                     "equipment/layered/layered_box.c", "equipment/layered/layered_sets_box.c"),
              scene=RESIDENT, resident="looks applied in town, quest and online"),
    # The Smithy's and the item box's Layered Gear screens, which only town runs (layered_menu.c: the entry, the menus,
    # the box's line; layered_forge.c: the forge-style screens; screen_kit.c). The one block that reads layered_rules
    # (tests/equipment/layered/test_layered_town.py). It calls the resident block by address (LAYERED_TOWN: long
    # calls), and the resident stubs call its eight entries (layered_menu.c, head), each an ARM function that does
    # nothing while the town's pack is out.
    # 8-aligned: its size depends on its address mod 8 (alignment padding inside the C block).
    BlockSpec("layered_town", "layered_equipment", "equipment/layered/layered_menu.c", thumb=True,
              align=8, defines=("LAYERED_TOWN=1",),
              units=("equipment/layered/layered_forge.c", "equipment/layered/layered_sets.c",
                     "interface/screen_kit/screen_kit.c"), scene=TOWN,
              entries=("layered_menu_names", "layered_open", "layered_update", "layered_box_commands",
                       "layered_box_entry", "layered_box_remove", "layered_box_frame", "layered_box_down",
                       "sets_word_hook=sets_column_line5")),
    BlockSpec("layered_data", "layered_equipment", size=0x9000, region="ext",
              scene=RESIDENT, resident="looks applied in town, quest and online"),
    # The Wyporium's Rare Materials Exchange: its menu line and screens (gameplay/wyporium/rare_exchange.c), and its
    # rows and pools (gameplay/wyporium/exchange_data.py). In the town's pack (the Wyporium is in the town scenes only),
    # loaded behind the town's loading screen: a screen pack of its own was read as the Wyporium's menu opened,
    # mid-play. Its five hooks are plain entry stubs that take the
    # game's own path while the pack is out
    BlockSpec("rare_exchange", RARE_EXCHANGE, "gameplay/wyporium/rare_exchange.c", thumb=True, align=8, scene=TOWN),
    BlockSpec("rare_exchange_data", RARE_EXCHANGE, size=0x1000, scene=TOWN),
    # The Meownster Hunters' extra item: the hook's code and the two item ids with their count (meownster_scrap.py)
    BlockSpec("meownster_scrap", MEOWNSTER_SCRAP, "gameplay/meownster_scrap/meownster_scrap.c", align=8, scene=TOWN),
    BlockSpec("meownster_scrap_data", MEOWNSTER_SCRAP, size=8, scene=TOWN),
    # A grey row's icon in the Wyporium's lists: the hook's code and the curated brightness, a float (trade_icons.py)
    BlockSpec("trade_icons", TRADE_ICONS, "gameplay/wyporium/trade_icons.c", align=8, scene=TOWN),
    BlockSpec("trade_icons_data", TRADE_ICONS, size=4, values=True, scene=TOWN),
    BlockSpec("felyne_looks_data", "layered_equipment", size=0x100, region="ext",
              scene=RESIDENT, resident="looks applied in town, quest and online"),
    # When each look appears and what it costs (equipment/layered/layered_rules.py): rules parallel to the catalogs of
    # layered_data, the Felyne rows, the recipes; 0x12000
    # since each look's zenny is a u32; 0x20000 since the search's index (search_index.py, 47 KB with XX's looks) is in
    # it (108 KB in all with XX's looks and no port, 116 KB with every port, December 2026; the rest for next ports).
    # 0x28000 since the run with XX's looks and every port in the pool takes 143,960 bytes (B614).
    BlockSpec("layered_rules", "layered_equipment", size=0x28000, scene=TOWN),
    # The descriptions of the ported monsters' new hunter gear (equipment/new_gear/gear_descriptions.py): the hook of
    # the two description readers and its
    # table (a word per Exp file, 35).
    BlockSpec("gear_desc", "ported_gear_texts", "equipment/new_gear/gear_desc.s", region="ext",
              scene=RESIDENT, resident="descriptions: town, quest, arena"),
    # MHGen's models (equipment/mhgen/tables.py, equipment/mhgen/equipment_pack.py): the gimmick donor hook and the
    # per-model tables moved to hold the pack's ids.
    BlockSpec("gimmick_donor", "mhgen_models", "equipment/mhgen/gimmick_donor.s", region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),
    BlockSpec("sound_number", "mhgen_models", "equipment/mhgen/sound_number.s", region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),
    BlockSpec("gimmick_donor_table", "mhgen_models", size=14 * 256, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),
    BlockSpec("cloth_tables", "mhgen_models", size=2 * CLOTH_IDS, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),        # equipment_pack.CLOTH_IDS
    BlockSpec("armor_sound_tables", "mhgen_models", size=8 * CLOTH_IDS, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),  # tables.ARMOR_SOUND_IDS
    BlockSpec("hair_tables", "mhgen_models", size=2 * CLOTH_IDS * 4, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),     # tables.HAIR_IDS
    BlockSpec("gun_effects", "mhgen_models", size=3 * 256, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),         # tables.EFFECT_TABLES
    BlockSpec("rod_effects", "mhgen_models", size=3 * 256, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),
    # tables.HAIR_ROW_ROOM rows of 0x70 bytes, plus the bytes to reach the game's row grid
    BlockSpec("hair_rows", "mhgen_models", size=224 * 0x70 + 0x70 - 4, region="ext",
              scene=RESIDENT, resident="hunter models load in both scenes"),
    # XX's gimmick motions on the pack's weapons whose type MH4U lacks (equipment/mhgen/xx_gimmick.py): the C of the
    # load, release and frame hooks (ARM: the stubs call it), the stubs and the table of models, rules and paths
    BlockSpec("xx_gimmick", "mhgen_models", "equipment/mhgen/xx_gimmick.c", region="ext",
              scene=RESIDENT, resident="hunter models load and move in both scenes"),
    BlockSpec("xx_gimmick_stubs", "mhgen_models", "equipment/mhgen/xx_gimmick.s", region="ext",
              scene=RESIDENT, resident="hunter models load and move in both scenes"),
    BlockSpec("xx_gimmick_table", "mhgen_models", size=XX_GIMMICK_TABLE_SIZE, region="ext", values=True,
              scene=RESIDENT, resident="hunter models load and move in both scenes"),
    # MHGen's Felyne models at numbers of their own (equipment/mhgen/felyne_pack.py), FELYNE_IDS (337): the head and
    # body masks (FELYNE_IDS u16 each), the helm cloth bits (FELYNE_IDS
    # bytes) and the weapons' sound table (FELYNE_IDS pointers) moved
    # to hold the new numbers, and the new weapons' sound paths (SOUND_SLOT bytes per number from FIRST_MODEL to
    # FELYNE_IDS - 1)
    BlockSpec("felyne_head_masks", "felyne_models", size=2 * FELYNE_IDS, region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_body_masks", "felyne_models", size=2 * FELYNE_IDS, region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_head_cloth", "felyne_models", size=FELYNE_IDS, region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_sound_table", "felyne_models", size=4 * FELYNE_IDS, region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_sound_paths", "felyne_models", size=(FELYNE_IDS - FIRST_MODEL) * SOUND_SLOT, region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    # A Felyne takes its body piece's skeleton (felyne_pack.patch_joints): the lobby's C function, two hooks' stubs
    BlockSpec("felyne_joints", "felyne_models", "equipment/mhgen/felyne_joints.c", region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_joints_stubs", "felyne_models", "equipment/mhgen/felyne_joints.s", region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    # A Felyne carries MH XX's weapons as MH XX does (felyne_pack.patch_weapon_hang; felyne_hang.py): the C of the
    # places and forms, the hooks' stubs and the block of places and forms (felyne_hang.BLOCK_SIZE)
    BlockSpec("felyne_hang", "felyne_models", "equipment/mhgen/felyne_hang.c", region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_hang_stub", "felyne_models", "equipment/mhgen/felyne_hang.s", region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_weapon_hangs", "felyne_models", size=FELYNE_HANG_SIZE, region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    # A Felyne shows its own coat and fur colour on an MH XX piece's skin patch (felyne_pack.patch_coats): the C of the
    # lobby's and the quest's colouring calls, the cutscene's stubs
    BlockSpec("felyne_coat", "felyne_models", "equipment/mhgen/felyne_coat.c", region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    BlockSpec("felyne_coat_stubs", "felyne_models", "equipment/mhgen/felyne_coat.s", region="ext",
              scene=RESIDENT, resident="Palico models load in both scenes"),
    # New quests with ids of their own (gameplay/quests/new_quests.py): the availability
    # hook, its (id, unlocking quest) pairs, and the Gathering Hall's load list and the save's quest list moved to hold
    # the new ids (NEW_QUEST_ROOM at most, the free bits of the save)
    BlockSpec("quest_unlock", "new_quests", "gameplay/quests/quest_unlock.s", region="ext",
              scene=RESIDENT, resident="save and quest bits: both scenes"),
    BlockSpec("new_quest_unlocks", "new_quests", size=4 * (NEW_QUEST_ROOM + 1), region="ext",
              scene=RESIDENT, resident="save and quest bits: both scenes"),
    # the quests' special level: records of two u16 (quest id, level), the last zero (the SDK's quest_special_level)
    BlockSpec("quest_special_levels", "new_quests", size=4 * (NEW_QUEST_ROOM + 1), region="ext",
              scene=RESIDENT, resident="save and quest bits: both scenes"),
    # (the game's two words that name it are read by FUN_0069af48 and FUN_006b2280, under aVillage's move: read_in)
    BlockSpec("hall_quest_list", "new_quests", size=2 * (HALL_LIST_LENGTH + NEW_QUEST_ROOM + 2), scene=TOWN,
              read_in=(TOWN,)),
    # The Caravan's quests in the Hall (gameplay/caravan_hall/caravan_hall.py):
    # the four hooks' code (the Hall's quest list load, its table, its categories and the counter's rank cards, all
    # under aVillage's move), the row, the launcher's byte and the quest holder's field (resident: MH4G's own field is
    # a data word of the version, which the rebase writes in the executable only), and the combined load list (the
    # Hall's list as the run has it, then the Caravan's quests it lacks, 0-ended), which only that code names
    # (the code also draws the R panel and the orange marks, with the screen kit: caravan_hall_marks, a values block,
    # holds the panes' name hashes, the rule's quests and towns and the panel's place and lines)
    BlockSpec("caravan_hall", "caravan_hall", "gameplay/caravan_hall/caravan_hall.c", align=8, scene=TOWN,
              units=("interface/screen_kit/screen_kit.c",)),
    BlockSpec("caravan_hall_marks", "caravan_hall", size=CARAVAN_HALL_MARKS_SIZE, values=True, scene=TOWN),
    # the villages (the quest girl's counter with a room up): their town kinds (curated/difficulty.json caravan_hall)
    BlockSpec("caravan_hall_village", "caravan_hall", size=8, values=True, scene=TOWN),
    # the join card of the quest girl's counter in a village: its panes' hashes and its lines of each language
    BlockSpec("caravan_hall_card", "caravan_hall", size=CARAVAN_HALL_CARD_SIZE, values=True, scene=TOWN),
    # the villages' stage lists with the Quest Board's ui413 (village_lists.py), read as each area loads
    BlockSpec("caravan_hall_lists", "caravan_hall", size=CARAVAN_HALL_LISTS_SIZE, region="ext", scene=RESIDENT,
              resident="the stage lists' table entries of the villages point to it at every area's load"),
    BlockSpec("caravan_hall_data", "caravan_hall", size=8, region="ext", values=True, scene=RESIDENT,
              resident="a version's data word (MH4G's quest holder field), which the rebase writes in the executable"),
    BlockSpec("caravan_hall_list", "caravan_hall",
              size=2 * (HALL_LIST_LENGTH + NEW_QUEST_ROOM + EVENT_QUEST_ROOM + CARAVAN_LIST_LENGTH + 1 + 3),
              values=True, scene=TOWN),
    # the Hall's list and the posted expeditions' three quests (gameplay/expedition_post/), for a console whose
    # Caravan in the Hall is off or absent
    BlockSpec("caravan_hall_expeditions", "caravan_hall",
              size=2 * (HALL_LIST_LENGTH + NEW_QUEST_ROOM + EVENT_QUEST_ROOM + 3 + 1), values=True, scene=TOWN),
    # a village's load list: the count of the Caravan's own quests, the Caravan's table as the game has it, then the
    # Hall's quests it lacks, 0-ended (the quest girl's counter holds the game's quests, the posts find the Hall's)
    BlockSpec("caravan_hall_village_list", "caravan_hall",
              size=2 * (1 + CARAVAN_LIST_LENGTH + HALL_LIST_LENGTH + NEW_QUEST_ROOM + 1), values=True, scene=TOWN),
    # Gemma's forge in the Elder Hall (gameplay/elder_hall_forge/elder_hall_forge.py): the talk dispatcher's and the
    # forge scene's tests (both in the town), and the
    # lists the game reads through its own words: the Elder Hall's spawn and place lists with hers (read at each area's
    # load) and her talk table's phrases and lines
    BlockSpec("elder_hall_forge", "elder_hall_forge", "gameplay/elder_hall_forge/elder_hall_forge.s", scene=TOWN),
    BlockSpec("elder_hall_forge_data", "elder_hall_forge", size=ELDER_HALL_FORGE_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the Elder Hall's spawn and place lists and Gemma's talk table: game words "
              "point to it at every area's load"),
    # Seamless co-op (gameplay/seamless_coop/seamless_coop.py): the hunter messages'
    # mark, the motions sent to marked members outside the halls, the draw byte's place test and the Felynes outside
    # the halls; and the row's number
    BlockSpec("seamless_coop", SEAMLESS_COOP, "gameplay/seamless_coop/seamless_coop.c", region="ext",
              scene=RESIDENT, resident="the hunter messages' receiver, on the network's path"),
    BlockSpec("seamless_coop_data", SEAMLESS_COOP, size=4, region="ext", values=True, scene=RESIDENT,
              resident="read by the seamless_coop block's gates"),
    # The Caravan's quests unseen by players without the option (gameplay/caravan_hall/caravan_net.py): the capability
    # message 0x4D, the Quest Board's sends filtered member by member, the board's tick and the ticket's sends; and
    # what else the build has with the quests' filters
    BlockSpec("caravan_net", CARAVAN_NET, "gameplay/caravan_hall/caravan_net.c", region="ext",
              units=("save/c/guild_quest_record.c",),     # a posted Guild Quest is filtered by its record
              scene=RESIDENT, resident="the Quest Board's sends and the session's receiver, in the hall and a quest"),
    BlockSpec("caravan_net_data", CARAVAN_NET, size=CARAVAN_NET_DATA_SIZE, region="ext", values=True, scene=RESIDENT,
              resident="read by the caravan_net block"),
    # Village story cutscenes played together online (gameplay/story_cutscenes/story_cutscenes.py): the glue, the state
    # machine, the message 0x4E and the hooks' stubs; the START row's number and the waits
    BlockSpec("story_cutscenes", STORY_CUTSCENES, "gameplay/story_cutscenes/story_cutscenes.c", region="ext",
              units=("gameplay/story_cutscenes/story_machine.c", "gameplay/story_cutscenes/story_message.c",
                     "gameplay/story_cutscenes/story_cutscenes_stub.s"),
              scene=RESIDENT,
              resident="the session's receiver, on the network's path; the load's queue and a quest's event player"),
    BlockSpec("story_cutscenes_data", STORY_CUTSCENES, size=STORY_CUTSCENES_DATA_SIZE, region="ext", values=True,
              scene=RESIDENT, resident="read by the story_cutscenes block"),
    # What players are told while a story cutscene is played together (gameplay/story_cutscenes/notices.py): the
    # banner's frame and the lines it queues in the message box; the box's filler of our lines, which the box calls in
    # every scene; the layout's names and the texts
    BlockSpec("story_notices", STORY_NOTICES, "gameplay/story_cutscenes/story_notices.c", region="ext", scene=QUEST),
    BlockSpec("story_notices_fill", STORY_NOTICES, "gameplay/story_cutscenes/story_notices_fill.c", region="ext",
              scene=RESIDENT, resident="the message box's filler, which runs in every scene"),
    BlockSpec("story_notices_data", STORY_NOTICES, size=STORY_NOTICES_DATA_SIZE, region="ext", scene=QUEST),
    # Expeditions posted as quests (gameplay/expedition_post/expedition_post.py): the
    # board's post, the quest's start, its record, the join's gate (the town's pack) and the quest's rare-bit reads
    # (the quest scene stays in the executable); the row's number
    BlockSpec("expedition_post", EXPEDITION_POST, "gameplay/expedition_post/expedition_post.c", scene=TOWN,
              units=("interface/screen_kit/screen_kit.c",)),
    BlockSpec("expedition_post_quest", EXPEDITION_POST, "gameplay/expedition_post/expedition_post_quest.c",
              region="ext", scene=QUEST),
    BlockSpec("expedition_post_data", EXPEDITION_POST, size=EXPEDITION_POST_DATA_SIZE, values=True, scene=TOWN),
    BlockSpec("expedition_post_marks", EXPEDITION_POST, size=EXPEDITION_POST_MARKS_SIZE, values=True, scene=TOWN),
    # New species in the Everwood (gameplay/everwood_species/everwood_species.py; design A,
    # A2): the guard of the expedition records at the quest's set-up, the expedition window and the post (the town's
    # pack, as the posts'); its unit the guard shared with the programs; its data what the build holds
    BlockSpec("everwood_species_code", EVERWOOD_SPECIES, "gameplay/everwood_species/everwood_species.c", align=8,
              scene=TOWN, units=("save/c/everwood_record.c",)),
    BlockSpec("everwood_species", EVERWOOD_SPECIES, size=EVERWOOD_SPECIES_SIZE, values=True, scene=TOWN),
    BlockSpec("save_quest_list", "new_quests", size=2 * (SAVE_LIST_LENGTH + NEW_QUEST_ROOM + 2), region="ext",
              scene=RESIDENT, resident="save and quest bits: both scenes"),
    # the three instructions that address the save's cleared bits: positions 512-543 in one more word of the save data
    BlockSpec("quest_bits", "new_quests", "gameplay/quests/quest_bits.s", region="ext",
              scene=RESIDENT, resident="save and quest bits: both scenes"),
    # Black and Crimson Fatalis and Alatreon at low health (gameplay/monster_phases/monster_phases.py): their speed,
    # their World music by phase and the slain theme at the quest's end; the options and requests the patcher fills in
    # (8 bytes)
    BlockSpec("monster_phases", "monster_phases", "gameplay/monster_phases/monster_phases.s", region="ext",
              scene=QUEST),
    BlockSpec("monster_phase_options", "monster_phases", size=8, region="ext", scene=QUEST),
    # The monster stat table copied with the weak monsters' records past the game's 141 (monsters/stat_table.py): every
    # index a stat byte names, 32 bytes each
    BlockSpec("stat_table", "stat_records", size=32 * 256, region="ext",
              scene=RESIDENT, resident="five game .data words"),
    # The quest list's key quest marks (interface/key_quests/executable/key_quests.py):
    # the row refresh's hook stub, its C (which star a row shows), the marked quests ({u16 quest, u16 kind} and an end
    # mark) and the name hashes of the rows' star nulls (8 red, then 8 green: u32)
    BlockSpec("key_quests", "key_quests", "interface/key_quests/executable/key_quests.s", align=8, scene=TOWN),
    BlockSpec("key_quests_code", "key_quests", "interface/key_quests/executable/key_quests.c", scene=TOWN),
    BlockSpec("key_quest_ids", "key_quests", size=4 * (KEY_QUEST_ROOM + 1), scene=TOWN),
    BlockSpec("key_mark_hashes", "key_quests", size=64, scene=TOWN),
    # The Caravan's quest girl in a randomized game (interface/quest_counter/executable/quest_counter.py): the talk
    # function's hook
    BlockSpec("quest_counter", "quest_counter", "interface/quest_counter/executable/quest_counter.s", align=8,
              scene=TOWN),
    # Single-screen mode (interface/single_screen/executable/single_screen.py): the
    # draw order hook and its table of {name hash, priority offset} pairs, and the yes / no boxes moved to the top
    # screen while a prompt is open
    BlockSpec("single_screen_priority", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_priority.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    BlockSpec("single_screen_priorities", SINGLE_SCREEN, size=SINGLE_SCREEN_TABLE_SIZE, region="ext",
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    BlockSpec("single_screen_prompt", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_prompt.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... the questions that leave the key hint on the touch screen: FUN_00298560's hook noting the help line, and the
    # prompt block's call answering the groups
    BlockSpec("single_screen_prompt_quiet", SINGLE_SCREEN,
              "interface/single_screen/executable/single_screen_prompt_quiet.c", region="ext", scene=RESIDENT,
              resident="every scene (title, town, quest)"),
    # ... the passes over the GUI's group list that the pad update's blocks make every frame (the prompt's, the town
    # minimap's, the guild card's): placed with the prompt block
    BlockSpec("single_screen_scan", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_scan.c",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the box's View Mode: the groups of the main GUI the
    # game GUI engine's draw keeps on the top screen while it is on
    BlockSpec("single_screen_view_keep", SINGLE_SCREEN, size=SINGLE_SCREEN_VIEW_KEEP_SIZE, region="ext",
              scene=RESIDENT, resident="the GUI engine's draw hook in every scene"),
    # ... and the Canteen's pay buttons driven with left / right: the pay choice's cursor step takes the pad's left and
    # right as up and down
    BlockSpec("single_screen_pay", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_pay.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and every question of two buttons, while a place sets them in a row (the Wyceum's Confirm and Cancel)
    BlockSpec("single_screen_answer", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_answer.c",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the touch-panel layout B in every quest (interface/single_screen/executable/single_screen_layout.py): the
    # quest HUD's load of the saved panels asks
    # this block for the record, which hands it layout B when the record is not B and never writes the save, and the
    # HUD's search of record 0 for a panel's slot reads the HUD's runtime copy
    BlockSpec("single_screen_panels", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_panels.c",
              region="ext", scene=QUEST),
    # ... and the creation's Aceptar / AtrÃƒÂ¡s buttons driven with left / right: the menu cursor's call on the main
    # pages takes the pad's left and right as down and up on
    # the buttons
    BlockSpec("single_screen_creation_pad", SINGLE_SCREEN,
              "interface/single_screen/executable/single_screen_creation_pad.s", region="ext",
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the character creation's camera: the hook of
    # the goal target x and its table of {target x, eye z} per camera mode; and the save list's camera, which backs off
    # with it on a taller picture
    BlockSpec("single_screen_creation", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_creation.c",
              region="ext", units=("interface/single_screen/executable/single_screen_creation.s",),
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    BlockSpec("single_screen_creation_camera", SINGLE_SCREEN, size=CREATION_CAMERA_SIZE, region="ext",
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the name boards (ui802) shown only on the pages the curated creation_boards names: the hook of the
    # creation menu's page change, with the pages' mask
    BlockSpec("single_screen_board", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_board.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the name keyboard's virtual finger (interface/single_screen/executable/single_screen_keyboard.py): the
    # hook in the keyboard's input manager, with the curated
    # key names and start point
    BlockSpec("single_screen_keyboard", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_keyboard.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the World Map opened and driven with the pad
    # (interface/single_screen/executable/single_screen_world_map.py):
    # chained into the pad update's call to single_screen_prompt, with the curated buttons
    BlockSpec("single_screen_world_map", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_world_map.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and its "[X] Map" hint (interface/single_screen/executable/single_screen_map_hint.py): chained in front, it
    # calls the world map block and shows or hides
    # the hint's group (the curated name's hash)
    BlockSpec("single_screen_map_hint", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_map_hint.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the town minimap on the top screen (interface/single_screen/executable/single_screen_minimap.py): chained
    # in front of the hint, it turns the map on and off
    # with the curated button (L), moves the map's groups and shows its own hint
    BlockSpec("single_screen_minimap", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_minimap.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the minimap in a Gathering Hall: called by the minimap block every frame, it shows and hides the map with
    # the game's own functions in the
    # hub states where the game hides it (0x12, 0x14)
    BlockSpec("single_screen_minimap_hall", SINGLE_SCREEN,
              "interface/single_screen/executable/single_screen_minimap_hall.c", region="ext",
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the Palico menus' frames (interface/single_screen/executable/single_screen_frames.py): chained in front of
    # the minimap, it scales and moves the
    # frame null of each framed group by the curated scenes ... and the players' box
    # (interface/single_screen/executable/single_screen_players.c, a unit of this block): after the frames, it keeps the
    # hall's member list up while
    # the hunter walks ... and the town minimap's place name (interface/single_screen/executable/single_screen_label.c,
    # a unit of this block): after the players' box, it scales and
    # moves the name's frame null while its group is on the top screen
    BlockSpec("single_screen_frames", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_frames.c",
              region="ext",
              units=("interface/single_screen/executable/single_screen_players.c",
                     "interface/single_screen/executable/single_screen_chat.c",
                     "interface/single_screen/executable/single_screen_label.c"),
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    BlockSpec("single_screen_frame_table", SINGLE_SCREEN, size=SINGLE_SCREEN_FRAME_TABLE_SIZE, region="ext",
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    BlockSpec("single_screen_label_table", SINGLE_SCREEN, size=SINGLE_SCREEN_LABEL_TABLE_SIZE, region="ext",
              scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the guild card's groups on the top screen and its hint
    # (interface/single_screen/executable/single_screen_card_info.py): chained in front of the frames' block, it keeps
    # the card's groups on the top screen and
    # shows "[Y] Toggle Display" while the photo mode's Y acts
    BlockSpec("single_screen_card_info", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_card_info.s",
              region="ext", scene=RESIDENT, resident="every scene (title, town, quest)"),
    # ... and the Arena's team and weapon choice on the pad (interface/single_screen/executable/single_screen_arena.py):
    # a cursor between the weapon choice and the four buttons of
    # ui497, A pressing a button as a touch does, B closing the mode it opened; the button above each of the five weapon
    # sets is its table (5 bytes, padded)
    BlockSpec("single_screen_arena", SINGLE_SCREEN, "interface/single_screen/executable/single_screen_arena.c", align=8,
              scene=TOWN),
    BlockSpec("single_screen_arena_up", SINGLE_SCREEN, size=8, scene=TOWN),
    # The game GUI engine: every frame, before the render, it applies the arrangement to every GUI manager with absolute
    # values
    # (wrapper nulls' places, priorities), and the draw's view test draws a group in the screen its place names
    BlockSpec("game_gui_engine", GAME_GUI, "interface/game_gui/game_gui_engine.c", region="ext",
              units=("interface/game_gui/awards.c",),
              scene=RESIDENT, resident="the GUI engine's frame hook (sMhMain's move) in every scene"),
    BlockSpec("game_gui_table", GAME_GUI, size=GAME_GUI_TABLE_SIZE, region="ext",
              scene=RESIDENT, resident="the GUI engine's frame hook (sMhMain's move) in every scene"),
    # The item wheel (interface/radial_menu/radial_menu.py): the
    # stub that stands in for the call of FUN_00b3d160 in the hunter's input update and calls the wheel, the wheel's
    # logic in C, and its data (curated radial_menu.json, the default items)
    BlockSpec("radial_stub", RADIAL_MENU, "interface/radial_menu/radial_stub.s", region="ext",
              scene=RESIDENT, resident="stubs and the editor (options screen)"),
    # 8-aligned: its size depends on its address mod 8 (alignment padding inside the C block).
    BlockSpec("radial_wheel", RADIAL_MENU, "interface/radial_menu/radial_wheel.c", region="ext", thumb=True, align=8,
              units=("interface/radial_menu/radial_draw.c", "interface/radial_menu/radial_craft.c"),
              scene=RESIDENT, resident="the quest's shared hooks, and the editor's preview (options screen)"),
    BlockSpec("radial_data", RADIAL_MENU, size=RADIAL_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="the wheel's data"),
    BlockSpec("radial_draw_data", RADIAL_MENU, size=RADIAL_DRAW_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="read by radial_wheel"),
    # The Radial Menu's screens, Edit Slots and Configuration (interface/radial_menu/radial_editor.c; docs/interface/
    # radial_menu.md, "Editor"): Mod Settings (mod_settings.c) opens them from the wheel's row, in ARM; their texts
    BlockSpec("radial_editor", RADIAL_MENU, "interface/radial_menu/radial_editor.c", region="ext",
              scene=RESIDENT, resident="stubs and the editor (options screen)"),
    BlockSpec("radial_editor_data", RADIAL_MENU, size=RADIAL_EDITOR_DATA_SIZE, region="ext",
              scene=RESIDENT, resident="stubs and the editor (options screen)"),
    # The trigger ZR: the stub that stands in for the pad
    # update's raw read (FUN_005b8460 in FUN_005b8284) and then lets radial_wheel.c take ZR's bit from the raw words
    BlockSpec("radial_pad_stub", RADIAL_MENU, "interface/radial_menu/radial_pad_stub.s", region="ext",
              scene=RESIDENT, resident="stubs and the editor (options screen)"),
    # Bubbleblight (gameplay/bubbleblight/bubbleblight.py): the
    # hunter's code (hit, status, tick, resets), and the entry points of the effects task (bubble_changed) and the large
    # bubbles (bubble_large), each in a block of its own
    BlockSpec("bubbleblight", BUBBLEBLIGHT, "gameplay/bubbleblight/bubbleblight.s", region="ext", scene=QUEST),
    BlockSpec("bubble_fx", BUBBLEBLIGHT, "gameplay/bubbleblight/bubble_fx.s", region="ext",
              scene=RESIDENT, resident="called by bubble_online"),
    BlockSpec("bubble_large", BUBBLEBLIGHT, "gameplay/bubbleblight/bubble_large.s", region="ext", scene=QUEST),
    # ... and the party list's status icon, one more entry of the rotating icon B (bubble_icon: the mask and the cell
    # hooks; bubble_icon_table: B's table copied with the bubbles' entry, 28 entries of 8 bytes)
    BlockSpec("bubble_icon", BUBBLEBLIGHT, "gameplay/bubbleblight/bubble_icon.s", region="ext", scene=QUEST),
    BlockSpec("bubble_icon_table", BUBBLEBLIGHT, size=28 * 8, region="ext", scene=QUEST),
    # ... and the other hunters' bubbles online: the local hunter's state into free bits of its status word, which the
    # game sends; the others' word into the look and the icon
    BlockSpec("bubble_online", BUBBLEBLIGHT, "gameplay/bubbleblight/bubble_online.c", region="ext",
              scene=RESIDENT, resident="the network callback"),
    # ... and the effect class's destructor freeing only its own slot of the effect manager, so that no look leaves
    # the manager's array while it lives
    BlockSpec("effect_slot", BUBBLEBLIGHT, "gameplay/bubbleblight/effect_slot.c", region="ext", scene=QUEST),
    # The ported MH Generations monsters (core/monsters/).
    # What they share (feature SHARED, in whenever one of them is on): MH Generations' effect player and its glue
    # (monsters/porting/mhgen_port.c), the ported monsters' records, the
    # player's classes' vtables and the placement carried from MH Generations' executable
    # (monsters/porting/proof_blocks.py shared_block_specs, product.py, proof_hook.place), and the new monster ids
    # (monsters/porting/new_id.py): their code (monsters/porting/new_id.c), the
    # factory's cases, the stubs and the id tables extended to 200 ids
    # The effect player, its placement and vtables are the port machinery's pack (PORT); the port records stay
    # resident (the new-id tables and the loader read them)
    *(BlockSpec(name, SHARED, source, size=size, align=align, region="ext" if name == PORT_TABLE else "auto",
                defines=shadow_defines() if source else (),     # the effect player's: the shadows' lead (curated)
                entries=MACHINERY_ENTRIES if source else (),
                **({"scene": RESIDENT, "resident": NEW_ID_WHY} if name == PORT_TABLE else {"scene": PORT}))
      for name, source, size, align in shared_block_specs()),
    *(BlockSpec(name, SHARED, source, size=size, region="ext", defines=LOADER_DEFINES if source else (),
                scene=RESIDENT, resident=NEW_ID_WHY)
      for name, source, size in new_id_blocks()),     # new_id.c with the packs' loader's call (pack_loader.c)
    # The ported monsters' pages of the hunting log: the stub that opens a page once its monster was hunted or captured
    # (gameplay/hunting_log/hunting_log.py)
    BlockSpec("hunting_log_unlock", "hunting_log", size=52, region="ext",
              scene=RESIDENT, resident="the hunting log's unlock (save data)"),     # hunting_log.UNLOCK_STUB bytes
    # The hunt records of the monster ids 128-255 in Heavenfall's own save file (core/monsters/porting/hf_records.py):
    # their code, and the stubs the patcher fills (the nine
    # functions' entries and the four hooks of the save)
    BlockSpec("hf_records_code", SHARED, "monsters/porting/hf_records.c", region="ext", defines=RECORDS_DEFINES,
              scene=RESIDENT,
              resident="new-id tables read by the game (quest board, guild card, quest load), the loader"),
    BlockSpec("hf_records_stubs", SHARED, size=RECORDS_STUBS, region="ext",
              scene=RESIDENT,
              resident="new-id tables read by the game (quest board, guild card, quest load), the loader"),
    # Motion list 9 of a ported monster's variant (core/monsters/porting/motion_places.py): the function uEnemy's
    # resource setup calls for each motion list place, and the run's bases'
    # variants blocks it reads
    BlockSpec("motion_places_code", SHARED, "monsters/porting/motion_places.c", region="ext", defines=PLACES_DEFINES,
              scene=RESIDENT,
              resident="new-id tables read by the game (quest board, guild card, quest load), the loader"),
    BlockSpec("motion_places_bases", SHARED, size=places_table_size(BUILT), region="ext",
              scene=RESIDENT,
              resident="new-id tables read by the game (quest board, guild card, quest load), the loader"),
    BlockSpec("exclusive_felyne_paths", "felyne_models", size=4 * SOUND_SLOT, region="ext",
              scene=RESIDENT, resident="Palico weapon banks 110 through 113 load in both scenes on MH4G"),
    )
