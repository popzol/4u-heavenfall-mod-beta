"""Executable block constants (part 2), pack slots and pack-table sizing."""


# The Ultimate Move's core (gameplay/ultimate/ultimate.py): L + R starts the weapon
# class's move once the ring is full. After Instant Gather, so that it moves no other product block, and before a
# probe's diagnostics. Its data block holds the row's option, the unlock, the chord's window, each class's move and
# the actions it starts from (ultimate.c struct ultimate_data); its state (ultimate.h struct ult_state), which the
# ring and the moves read, is in the extension's variables
# Scene skip (gameplay/scene_skip/scene_skip.py): hold A to play an event scene faster,
# START to skip it. After the Ultimate Move's blocks, so that no block of another feature moves. Its data block holds
# the row's number, the launcher's switch and the curated numbers (scene_skip.c struct scene_skip_data)
SCENE_SKIP = "scene_skip"
SCENE_SKIP_DATA_SIZE = 12
# Seamless co-op (gameplay/seamless_coop/seamless_coop.py): the members of a session
# seen in every town place. After Scene Skip's blocks, so that no block of another feature moves; its data block holds
# the row's number (seamless_coop.c struct seamless_coop_data)
SEAMLESS_COOP = "seamless_coop"
# The Caravan's quests in the Hall unseen by players without the option (gameplay/caravan_hall/caravan_net.py): the
# capability message, the Quest Board's sends of a
# post member by member and the ticket's. After seamless co-op's blocks, so that no block of another feature moves;
# its data block holds what else the build has and the quests' filters (caravan_net.c struct caravan_net_data)
CARAVAN_NET = "caravan_net"
CARAVAN_NET_DATA_SIZE = 76
CARAVAN_NET_STATE_SIZE = 188
# Village story cutscenes played together online (gameplay/story_cutscenes/story_cutscenes.py; docs/gameplay/
# quest_cutscenes_online.md, "As built"): one block of the glue, the state machine, the message 0x4E and the
# hooks' stubs; after the Caravan's network part (whose receive hook it goes on to and whose bit it reads), so
# that no earlier block moves. Its data block holds the START row's number, the waits and two of the game's offsets
# MH4G holds elsewhere (story_cutscenes.c struct story_data); its state variable the notices' view, the inbox and
# the machine (struct story_state)
STORY_CUTSCENES = "story_cutscenes"
STORY_CUTSCENES_DATA_SIZE = 16
STORY_CUTSCENES_STATE_SIZE = 796
# What players are told while a story cutscene is played together (gameplay/story_cutscenes/notices.py; docs/gameplay/
# quest_cutscenes_online.md, "Notices"): the banner's block (a quest's) and the message box's filler (resident); after
# the story block, so that no earlier block moves. Its data block holds the layout's names, the group's order and the
# texts of every language (story_notices.h struct notices_data); its state variable the panes, the lines shown, the
# names and the message box's lines (struct notices_state)
STORY_NOTICES = "story_notices"
STORY_NOTICES_DATA_SIZE = 5396
STORY_NOTICES_STATE_SIZE = 2364
# Expeditions posted as quests (gameplay/expedition_post/expedition_post.py): the
# Everwood's expedition on the Quest Board; after Seamless co-op's blocks (its row), so that no earlier block moves.
# Its data block holds the row's number (expedition_post.c struct expedition_post_data); its state variable the
# poster's record and rare bit (expedition_post.h struct expedition_post_state: 4 + 0x108 bytes, the window's 4 + 4,
# the small monsters' roll and the poster's progress, B708: 4)
EXPEDITION_POST = "expedition_post"
EXPEDITION_POST_DATA_SIZE = 4
EXPEDITION_POST_STATE_SIZE = 4 + 0x108 + 4 + 4 + 4
EXPEDITION_POST_MARKS_SIZE = 2732      # expedition_post.c struct expedition_post_marks (expedition_post.py MARKS_SIZE)
# New species in the Everwood, the guard of the expedition records (gameplay/everwood_species/everwood_species.py): what
# the build holds (save/c/everwood_record.h struct everwood_species: a bit
# per new id, then each new id's host) and the three guarded copies, one per rank (0x108 bytes each)
EVERWOOD_SPECIES = "everwood_species"
EVERWOOD_SPECIES_SIZE = 88
EVERWOOD_SPECIES_RECORDS_SIZE = 3 * 0x108
# ... and the copies of the draw's lists that gain a new species (everwood_species.lists_size: the 3 ranks of each of
# the 3 kinds at the draw readers' bounds 22, 13 and 12 entries, each with its end entry, 8 bytes an entry)
EVERWOOD_LISTS_SIZE = 3 * (23 + 14 + 13) * 8
# ... and the entries one list may hold with the two draw readers of everwood_draw.c (their stack arrays)
EVERWOOD_LIST_ROOM = 48
ULTIMATE = "ultimate"
ULTIMATE_DATA_SIZE = 8 + 24 * 16 + 4 * 256 + 4
ULTIMATE_STATE_SIZE = 44
# ... and the chord's window and the ring's recharge as the Debug menu sets them (ultimate.h struct ult_tune; zero in
# every build without the menu: the data block's)
ULTIMATE_TUNE_SIZE = 8
# The Dalamadur Heart (gameplay/ultimate/heart.py): after the
# Ultimate Move, so that it moves no other product block. Its blocks: the two pouch rooms' answers (assembly), the
# town's frame (heart_town.c) and the rewards screen's cell (heart_reward.c), each with a data block of the curated
# unlock quest
ULTIMATE_HEART = "ultimate_heart"
HEART_TOWN_DATA_SIZE = 4        # heart_town.c struct heart_town_data
HEART_REWARD_DATA_SIZE = 8      # heart_reward.c struct heart_reward_data
# Layered Sets and Combined Sets' save (equipment/layered/layered_sets_save.py): the card's store and load stubs, the C
# and its data word, after the
# Dalamadur Heart (so that it moves no other product block); the loaded hunter's image (the file's format,
# save/c/layered_sets_file.h struct hfls_image) and the state (layered_sets_save.c struct state), in pack_variables'
# tail before Heavenfall Beta's sidecars (so that they move no other product variable)
LAYERED_SETS = "layered_sets"
LAYERED_SETS_IMAGE_SIZE = 0x2000
LAYERED_SETS_STATE_SIZE = 0x28
# The Long Sword's move (gameplay/ultimate/long_sword/long_sword.py): its data block (long_sword.c struct
# long_sword_data): the header, six actions of 84 bytes, seven attack records, 32 transition records
LONG_SWORD_DATA_SIZE = 20 + 84 * 6 + 0x28 * 7 + 22 * 32
# ... its state (long_sword.c struct ls_state): the console's own hunter's action of ours, for its camera shake
LONG_SWORD_STATE_SIZE = 4
# ... and its MH XX effects (long_sword/xx_effects.py): a copy of the class's effect list (the path table's word 9):
# its words (MH4U's eight paths, up to LONG_SWORD_FX_LISTS new ones, two nulls), then the paths it names, each
# LONG_SWORD_FX_PATH bytes with its null
LONG_SWORD_FX_LISTS = 6
LONG_SWORD_FX_PATH = 26
LONG_SWORD_FX_SIZE = 4 * (8 + LONG_SWORD_FX_LISTS + 2) + LONG_SWORD_FX_PATH * (8 + LONG_SWORD_FX_LISTS)
# Dual Blades (dual_blades.c): tuning and aura, camera keys and shakes, hits, their shapes, records and three lists.
DUAL_BLADES_DATA_SIZE = 44 + 7 * 8 + 3 * 12 + 6 * 8 + 2 * 160 + 7 * 0x28 + 3 * 176
DUAL_BLADES_STATE_SIZE = 4 * 56 + 20 + 32  # player slots, local evade and charge_zoom
# Dual Blades list 13 (dual_blades/xx_effects.py): eight native paths, the arts' paths and two null words.
DUAL_BLADES_FX_LISTS = 9
DUAL_BLADES_FX_PATH = 26
DUAL_BLADES_FX_SIZE = 4 * (8 + DUAL_BLADES_FX_LISTS + 2) + DUAL_BLADES_FX_PATH * (8 + DUAL_BLADES_FX_LISTS)
# Charge Blade (charge_blade.c): numbers, camera keys and shakes, effects, the hit's shapes and record, the list.
CHARGE_BLADE_DATA_SIZE = 60 + 18 * 8 + 2 * 12 + 4 * 56 + 2 * 0x28 + 0x28 + 176
CHARGE_BLADE_STATE_SIZE = 4 * 40 + 32  # player slots and charge_zoom
# Charge Blade list 16 (charge_blade/xx_effects.py): 29 native paths, the move's paths and two null words.
CHARGE_BLADE_FX_LISTS = 6
CHARGE_BLADE_FX_PATH = 28
CHARGE_BLADE_FX_SIZE = 4 * (29 + CHARGE_BLADE_FX_LISTS + 2) + CHARGE_BLADE_FX_PATH * (29 + CHARGE_BLADE_FX_LISTS)
# The Insect Glaive's move (gameplay/ultimate/insect_glaive/insect_glaive.py): its data block (insect_glaive.c struct
# insect_glaive_data): three motions, action numbers, 8 transitions, the charge zoom's settings, the Speed curve and the
# launch flash (its placement, frames, mask and list, a copy per count)
INSECT_GLAIVE_DATA_SIZE = 3 * 8 + 12 + 12 + 22 * 8 + 8 + 16 + 48
# ... its state (insect_glaive.c struct ig_runtime): one ig_state per player slot, the console's charge zoom
# (gameplay/charge_zoom/charge_zoom.h, 32 bytes) with its stage, and one launch flash per player slot
INSECT_GLAIVE_STATE_SIZE = 8 * 4 + 32 + 8 + 12 * 4
# ... and its MH XX effects (insect_glaive/xx_effects.py): a copy of the class's effect list (the path table's word 15):
# its words (MH4U's 14 paths, up to INSECT_GLAIVE_FX_LISTS new ones, two nulls), then the paths it names, each
# INSECT_GLAIVE_FX_PATH bytes with its null (the hunter's lists, a trail and a launch flash per count, the activation)
INSECT_GLAIVE_FX_LISTS = 10
INSECT_GLAIVE_FX_PATH = 26
INSECT_GLAIVE_FX_SIZE = (4 * (14 + INSECT_GLAIVE_FX_LISTS + 2)
                         + INSECT_GLAIVE_FX_PATH * (14 + INSECT_GLAIVE_FX_LISTS))

# The Insect Glaive's move, the kinsect's side (gameplay/ultimate/insect_glaive/kinsect.py): its data block (kinsect.c
# struct ig_kinsect_data): the game's four attack records and ours (one per count, 0-3), the element's four
# multipliers, flight parameters, four trail requests with their tied sounds and the impact (its effect and sound)
INSECT_GLAIVE_KINSECT_DATA_SIZE = 0x28 * 8 + 4 * 4 + 4 * 7 + 24 * 4 + 28
# ... and its state (kinsect.c struct ig_kinsect_player): one per player slot, on each console
INSECT_GLAIVE_KINSECT_STATE_SIZE = 68 * 4
# ... and the kinsect's ready motion (insect_glaive/ready.py; ready.h struct ig_ready_data): the motion's last frame,
# then each whole frame's joint 0 rotation and translation and joint 1 rotation (11 floats), MH XX's 61 frames and room
INSECT_GLAIVE_READY_SAMPLES = 62
INSECT_GLAIVE_READY_DATA_SIZE = 4 + INSECT_GLAIVE_READY_SAMPLES * 11 * 4
# Heavenfall Beta's sidecars (save/beta_sidecar.py): the four sites' stubs and
# the C with the extras core; its state (struct state in beta_sidecar.c: the slots, the request, the log) and its two
# card images are in the extension's variables, after every variable of the full mod (a full mod's file stops before
# them) and before a probe's diagnostics. After the jukebox too.
SAVE_LAYOUT = "save_layout"
SAVE_LAYOUT_SIZE = 28                           # struct save_layout (game/executable/save_layout.h; save_base.py)
BETA_SIDECAR = "beta_sidecar"
# The launcher's files the game reads (save/launcher_files.py: the 3DS app's cheats flag, Heavenfall for Android's
# options), either edition's: the reader's code and its state (launcher_files.c struct launcher_files_state)
LAUNCHER_FILES = "launcher_files"
LAUNCHER_FILES_STATE_SIZE = 0x11C
BETA_SIDECAR_STATE_SIZE = 0x1FC + 32 * 16 + 3 * (72 + 596) + 4 + 0x600 // 8
BETA_SIDECAR_CARD_SIZE = 2 * 0x5000 + 16      # the two card images, and the read's sentinel (beta_sidecar.c read_file)
# The Cheats group's gate on a 3DS title (interface/mod_settings/mod_options.py): what the title has read of the
# launcher's flag file (mod_options.c struct cheats_allowed). Its variable goes
# after the debug ones, before the sidecars' (tools/build/build_code_space.py pack_variables): adding it moved no other.
CHEATS_GATE = "cheats_gate"
CHEATS_ALLOWED_SIZE = 12
# The launcher's options on an Android build (interface/mod_settings/launcher_options.h): what the title has read of the
# app's options file. Its variable goes after the
# packs' state bytes, before the sidecars' (tools/build/build_code_space.py pack_variables), in the 8 bytes the
# sidecars' alignment left there: adding it moved no other.
LAUNCHER_GATE = "launcher_gate"
LAUNCHER_OPTIONS_SIZE = 8
# Mod Settings in the app (interface/mod_settings/mod_mailbox.h): the mailbox the game and Heavenfall for Android share,
# a copy of the character's save zone and the app's
# requests. Only an Android build reserves it (it has the sidecars too): after the sidecars, before a probe's
# diagnostics, so that it moves no other variable.
MOD_MAILBOX = "mod_mailbox"
MOD_MAILBOX_SIZE = 180
# What the app shows of the top screen, for HUD Layout's editor (mod_mailbox.h struct hud_view; B366): reserved with
# the mailbox in an Android build, after the other variables but a probe's diagnostics, so that it moves none of them
HUD_VIEW_SIZE = 16
# The app's HUD editor's requests to HUD Layout's minimap and what the minimap has now (mod_mailbox.h struct
# hud_request): reserved with the mailbox in an Android build, among its variables (before hud_view, larger: each
# build's rows file gives both addresses), so it moves only hud_view and a probe's diagnostics
HUD_REQUEST_SIZE = 24
# The new map's fog cycle (maps/misty_peaks/fog_cycle.py), with the map
FOG_CYCLE_DATA_SIZE = 236
# The debug fog control (maps/misty_peaks/fog_debug.py): only a diagnostics file places it, so it goes last of all and
# moves nothing.
MISTY_FOG_DEBUG = "misty_fog_debug"
FOG_DEBUG_DATA_SIZE = 1036
FOG_DEBUG_STATE_SIZE = 296
# The Debug menu of Mod Settings (gameplay/ultimate/debug_menu.py; the main installer's Debug option debug_mod_menu):
# its C, its data (debug_menu.c struct debug_menu_data: the screens it hands on to, the rows' messages, the margins'
# windows and texts) and its state (struct debug_menu_state). Only a build with the option places them: its blocks go
# after every product block and its variable after the fog control's, so they move no product address.
ULTIMATE_DEBUG = "ultimate_debug"
ULTIMATE_DEBUG_DATA_SIZE = 36 + 4 * 8 + 2 * 8 * 8 + 8
ULTIMATE_DEBUG_STATE_SIZE = 4
MONSTER_DEBUG = "monster_debug"
# The diagnostics block (diagnostics/trio_diag.py): the rings of voice starts, hits and aims, their hook stubs and the
# data of what they watch. Only a diagnostics file places them, so they go
# last of all and move nothing. TRIO_DIAG_LOG_SIZE is struct trio_log (trio_diag.c): the header, 64 voice events of 96
# bytes, 2048 hit events of 32, 256 aim events of 128.
TRIO_DIAG = "trio_diagnostics"
TRIO_DIAG_LOG_SIZE = 0x3A0 + 64 * 96 + 2048 * 32 + 256 * 128
TRIO_DIAG_DATA_SIZE = 64        # struct trio_data: the hit and the aim watch, 32 monster ids each
# The online sync log (diagnostics/sync_diag.py): one ring of 8192 rows of 20 words after a 0x200-byte header (640 KB: a
# 15-minute quest with the watched monsters of a room fits), its hook stubs and the data of what it watches. A probe's
# only, packed after the trio diagnostics.
SYNC_DIAG = "sync_diagnostics"
SYNC_DIAG_LOG_SIZE = 0x200 + 8192 * 20 * 4
SYNC_DIAG_DATA_SIZE = 40        # struct sync_data: 32 watched ids, the period and a pad word
# The sound latch of the Felynes' rocket (diagnostics/sound_latch.py): a ring of the last 256 sound requests and three
# latches of the requests and voices around a rocket hit, its hook stubs and the windows' lengths. A probe's only,
# packed after the online sync log. SOUND_LATCH_LOG_SIZE is struct latch_log (sound_latch.c): the 0x480-byte header,
# 256 requests of 96 bytes, three latches (a 0x60-byte head, 8 hits of 56 bytes, two snapshots of 24 voices of 64
# bytes, 256 requests of 96).
SOUND_LATCH = "sound_latch"
SOUND_LATCH_LOG_SIZE = 0x480 + 256 * 96 + 3 * (0x60 + 8 * 56 + 2 * 24 * 64 + 256 * 96)
SOUND_LATCH_DATA_SIZE = 20
# Its watch of the din (B2; sound_latch.c struct watch_log): the game's aux reverb's input and the Felynes' positions,
# a 0x2650-byte part for the reverb, the checkpoints' 0x1D20 (their head, 160 sites' scratch, a ring of 128 entries of
# 48 bytes) and four Felynes of 0x168 bytes.
SOUND_WATCH_LOG_SIZE = 0x4370 + 4 * 0x168
# The RAM manager's probe log (diagnostics/memory_diag.py): one ring of
# 4088 rows of 16 words after a 0x200-byte header (exactly 64 pages), the hooks' generated stubs (a 24-byte return
# thunk and MEMORY_DIAG_STUBS stubs of MEMORY_DIAG_STUB_SIZE bytes) and its C. A diagnostics run's only: packed after
# the rocket's sound latch, so a player's build carries none of it.
MEMORY_DIAG = "memory_diagnostics"
MEMORY_DIAG_LOG_SIZE = 0x200 + 4088 * 16 * 4
MEMORY_DIAG_THUNK_SIZE = 24
MEMORY_DIAG_STUB_SIZE = 48
MEMORY_DIAG_STUBS = 32
MEMORY_DIAG_STUBS_SIZE = MEMORY_DIAG_THUNK_SIZE + MEMORY_DIAG_STUBS * MEMORY_DIAG_STUB_SIZE
# The heap sizes at boot (game/executable/memory_boot.py):
# FUN_001047c0's hook stub, the C and its rows (memory_boot.c struct memory_row: the memory size, the packs' budget,
# Resource's minimum, the nine heaps' sizes). Every build made from the executable places it, so its feature is packed
# before every other block (PACKED_FIRST, tools/build/build_code_space.py): on the extension's first page, a build with
# nothing else in the extension takes that one page.
MEMORY_BOOT = "memory_boot"
MEMORY_BOOT_ROWS, MEMORY_BOOT_HEAPS = 2, 9
MEMORY_BOOT_ROWS_SIZE = MEMORY_BOOT_ROWS * 4 * (3 + MEMORY_BOOT_HEAPS)
# Movie packet buffer guard (game/executable/movie_guard.py; docs/bugs/B1001-B1050.md B1023): resident C+stub and its
# three curated buffer sizes (movie_guard.c struct movie_guard_data: video, sound, linear)
MOVIE_GUARD = "movie_guard"
MOVIE_GUARD_DATA_SIZE = 12
PACKED_FIRST = (MEMORY_BOOT, MOVIE_GUARD)
# The packs (code_space.PACKS_START): each pack's slot, which
# gives its fixed range (code_space.PACK_ROOM bytes a slot). A slot is never given to another pack and never
# renumbered, so a pack's range never moves; a new pack takes a free slot. Each ported monster's blocks are his pack (a
# Deviant's needs his base's: monsters/porting/proof_blocks.py), but for the few the study leaves resident ("P2 study
# (S2)", 5).
PACKS = "packs"         # the feature of the packs' machinery: the loader's table and the state bytes
PACK_SLOTS = {
    "alatreon": 0, "mizutsune": 1, "glavenus": 2, "great_maccao": 3, "maccao": 4, "valstrax": 5, "astalos": 6,
    "boltreaver": 7, "hellblade": 8, "soulseer": 9, "nargacuga": 10, "silverwind": 11, "lagiacrus": 12,
    # the ported monsters' machinery (scene PORT: MH Generations' effect player, the carried placement, the proof
    # classes' vtables, Boltreaver's pull), which every ported monster's pack needs ("As built: code manager step 2")
    "port": 13,
    # the town's (scene TOWN: aVillage, aEvent, aArena) and the screens' with a pack of their own, at most one of them
    # in at a time beside the town's ("As built: code manager step 3"). Slot 15 was the Smithy View's screen pack until
    # its blocks moved into the town's and slot 16 the Rare Materials Exchange's until its blocks
    # did (B233): both stay free (never reused); their entries in the loader's table are empty, so nothing is read.
    # The mod has no screen pack now: one is read mid-play, a stutter on an emulator (B229); a new one joins the town's
    "town": 14,
    # the ported monsters built after the packs came (their slots follow the free 15 and 16; 19 to 21 the three ports
    # worked on at once)
    "thunderlord": 17,
    "grimclaw": 19,
    "barioth": 20,
    "shogun_ceanataur": 21,
    "malfestio": 22,
}
# The scenes built as packs: the ported monsters', their machinery's, the town's and the screens'
PACKED_SCENES = frozenset(PACK_SLOTS)
# The resident blocks the game's hooks into a pack go through (code_space.Layout.hook makes an entry stub there for a
# hook whose target is in the pack; a screen's opening hook takes two stubs' room), and their room in stubs
# The most a run asks for the town's is 134 (every option on, on MH4U); two free
HOOK_STUBS = {"port": ("port_hook_stubs", 17), "town": ("town_hook_stubs", 136)}
# The save's functions, which run in the title, the town and a quest: a hook from them
# into a pack is refused (code_space.Layout.hook), since the pack may be out while they save. (canonical entry, size)
SAVE_FUNCTIONS = (
    (0x2AB95C, 0x50), (0x2ABA04, 0x2A0), (0x2ABCAC, 0x64), (0x2ABEF8, 0x58), (0x2AD088, 0x5E8), (0x2AD6D4, 0x42C),
    (0x2ADB70, 0x114), (0x2ADC98, 0x15C), (0x2ADEDC, 0x128), (0x2AE018, 0x90), (0x2AE0D0, 0x48), (0x2AE168, 0x648),
    (0x2AE7B8, 0x104), (0x2AF114, 0xF4), (0x2AF280, 0xB4), (0x2AF698, 0x88),
)
# The resident block of the stubs the build makes for the packs' declared entries (BlockSpec.entries), one
# PACK_STUB_SIZE stub each, in the order of BLOCKS and of each block's entries (tools/build/build_code_space.py)
ENTRY_STUBS = "pack_entry_stubs"
# The packs' variables beside the state bytes: the calls inside each pack from a thread other than the main one, a word
# a slot (pack_guard.s raises and lowers it; the scene gate waits for it at 0), and the gate's own state
PACK_BUSY = "pack_busy"
SCENE_GATE_STATE_SIZE = 12
# The port machinery's labels the resident blocks call (the packs' loader and the scene gate, pack_loader.c): their
# stubs fall back to returning 0 while the machinery is out (nothing to release, nothing to end)
MACHINERY_ENTRIES = ("proof_4u_end", "proof_shell_mgr_release_files")
# The reasons some generated blocks stay resident (the study's table, "Code manager study (A)")
NEW_ID_WHY = "new-id tables read by the game (quest board, guild card, quest load), the loader"
NEW_MAP_RESIDENT = {
    "new_map_sound": "town, event and quest",
    "new_map_map_layouts": "map GUI (board and quest)",
    "new_map_zone_layouts": "map GUI (board and quest)",
    "new_map_map_textures": "map GUI (board and quest)",
    "new_map_map_hashes": "map hashes (board and quest)",
    "new_map_map_hash_pair": "map hashes (board and quest)",
    "new_map_map_name_message": "map names on the quest board",
}
# The packs' formats (game/executable/pack_table.h; game/executable/packs.py builds them): an entry stub's bytes, the
# loader's table (a head of two u16, a u8 pack per new monster id padded to a word, an entry per slot of PACK_SLOTS up
# to the last: three u32, four u8 and the file's name) and one state byte per slot
PACK_STUB_SIZE = 0x3C
PACK_FILE_SIZE = 32
PACK_ENTRY_SIZE = 16 + PACK_FILE_SIZE
PACK_VARS_SIZE = 8      # after the entries, per slot: its variables' range (start, bytes), zeroed at each load
PACK_GATE_SIZE = 4      # and last, the frames the scene gate waits at most (tuning.json memory.scene_gate_frames)
PACK_TABLE_COUNT = 23   # the code space's table: an entry per slot up to 22, empty for a slot without a pack (B294)
PACK_STATE_BYTES = 64   # a state byte for every slot code_space's range has room for (code_space.PACK_SLOT_COUNT)


def pack_table_size(ids: int) -> int:
    """Bytes of the loader's table with `ids` new monster ids."""
    return 4 + -(-ids // 4) * 4 + (PACK_ENTRY_SIZE + PACK_VARS_SIZE) * PACK_TABLE_COUNT + PACK_GATE_SIZE

