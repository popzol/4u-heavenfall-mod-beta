"""The shape of the emulator's picture (option cheat_aspect_ratio, experimental; blocks
`aspect_stub`, `aspect_code`, `aspect_data`, `aspect_anchors`, variable `aspect_state`). The game's frame stays 400 x
240; the emulator stretches it to the player's shape. These functions change, in the update's executable (canonical), so
nothing looks stretched:

- FUN_00aeee7c, sCamera's update, computes each view's aspect and stores it at camera + 0x38: the store at VIEW_SITE
  goes through the stub, which multiplies the aspect by the ratio's factor, except the bottom screen's view;
- FUN_00af3db0, which builds the GUI's 2D projection: its two calls of FUN_00b70fc0 (GUI_CALLS) go through the stub,
  which gives the whole top screen more units on the side the frame has room on, so the interface fits undistorted,
  centred;
- FUN_00c042ec, which opens a sub-view (the forge's preview): the store of its rectangle's pointer (RECT_SITE) goes
  through the stub, which passes a copy moved with the interface and its frame's side, so the picture stays in it;
- FUN_00b972d8, which places a HUD panel: its store of the place on the top screen (PANEL_SITE) goes through the stub,
  which moves the minimap's panel (every map layout and icon) to its corner of the picture. The touch screen's place is
  another store, which stays. The rest of the HUD moves in its files (interface/hud/scale.py, `edge`);
- FUN_00b9db98, which tells FUN_00b954ec whether a monster's minimap icon lies on the map (off it, the icon goes under
  the map): its call of FUN_00ba106c (ICON_SITE), the icon's place, goes through the stub, which takes the minimap's
  move back from that place, so the test against the map's square in the game's frame holds on the moved map;
- FUN_00b94854, which shows the target marker (ui211_target) each frame: the priority it gives the group (MARKER_SITE)
  goes above the item bar's, which the wide picture moves out to the corner the marker can lie at;
- FUN_009c83c8 slides the quest list (ui409_list) in and out and FUN_00a59974 opens a page with it put away: the
  place where it waits, just past the left of the game's frame and never hidden, goes past the widest picture's, and
  the step grows with it, so the slide takes the game's frames (QUEST_LIST_*);
- uLayout::draw calls FUN_00ae6d24 at DRAW_SITE. Fit world markers, key rows and backgrounds for that draw only.
- FUN_00ae65f8, which gives the GPU a group's place as it draws it: its load of the group's second translate
  (GROUP_SITE, GROUP_Y_SITE) goes through the stub, which adds the way to the group's side of the wider interface, from
  the table of interface/hud/anchors.py. So menus keep to the picture's sides whatever the game writes to their panes;
- FUN_00b8105c, which draws the bowgun's ammunition: its last call goes through interface/hud/scope_ammo.c, which keeps
  what the game shows under the scope's crosshair there, though its groups are the HUD's corner's.

The START menu's third page (interface/mod_settings/mod_settings.py) comes with them: its list changes the ratio in the
game, for each character, and every hook reads it each time. The files stay fitted to the installer's ratio, so the
HUD's groups and the game GUI engine's places take the difference at run time (aspect_ratio.c). The Cheats group's
row CHEAT_ROW (a mod built with the cheats and this option) puts the curated cheat_ratio, which no list has, in use
while it is on.

Each check of a site is of the update's word; carried to the base games by the version maps.
"""

import struct

from core.cheats.aspect_table import OFF, cheat_ratio, menu_ratios
from core.game.data.tuning import tuning
from core.game.executable import save_base
from core.game.executable.blocks import ASPECT_ANCHORS_SIZE, ASPECT_DATA_SIZE, GAME_SYMBOLS
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout
from core.interface.hud.anchors import AnchorRules, anchor_table, load_anchor_rules
from core.interface.hud.code_patch import patch_scope_ammo
from core.interface.mod_settings.mod_options import OPTION_IDS
from core.interface.mod_settings.mod_settings import load_zone, patch_mod_settings, supports_mod_settings

STUB, CODE, DATA, ANCHORS = "aspect_stub", "aspect_code", "aspect_data", "aspect_anchors"
VARIABLES = ("aspect_state", "aspect_way", "aspect_rise")
STATE = "mod_options_state"     # the options' values (interface/mod_settings/mod_options.c), where the row's is read
CHEAT_ROW = "cheat_aspect_18_9"     # the Cheats group's row of cheat_ratio (mod_options.py OPTION_IDS)
MAX_RATIOS = 8                  # aspect_ratio.c: the list's ratios and the Cheats group's

VIEW_SITE, VIEW_WORD = 0xAEEFD0, 0xED860A0E     # FUN_00aeee7c: vstr s0, [r6, #0x38]
GUI_CALLS = (0xAF3EB4, 0xAF41F4)                # FUN_00af3db0: bl FUN_00b70fc0
GUI_PROJECTION = 0xB70FC0
DRAW_SITE, DRAW_GROUP = 0xB04830, GAME_SYMBOLS["gui_draw_group"]
RECT_SITE, RECT_WORD = 0xC0430C, 0xE58D2004     # FUN_00c042ec: str r2, [sp, #4]
PANEL_SITE, PANEL_WORD = 0xB97478, 0xE1C602F8   # FUN_00b972d8: strd r0, r1, [r6, #0x28]
GROUP_SITE, GROUP_WORD = 0xAE6678, 0xED941A0D   # FUN_00ae65f8: vldr s2, [r4, #0x34]
GROUP_Y_SITE, GROUP_Y_WORD = 0xAE6694, 0xED941A0E   # FUN_00ae65f8: vldr s2, [r4, #0x38]
ICON_SITE = 0xB9DBCC                            # FUN_00b9db98: bl FUN_00ba106c, a minimap icon's place
ICON_PLACE = 0xBA106C                           # FUN_00ba106c(icon, place)
MARKER_SITE, MARKER_WORD = 0xB9E694, 0xE3A02013     # FUN_00b94854: mov r2, #0x13, the marker's priority in
                                                    # FUN_00ae63c8(group, 1, priority)
# How far the quest list is open: FUN_00a81064 writes ui409_list_all's x, QUEST_LIST_OPEN less that number
QUEST_LIST_OPEN = 160.0
QUEST_LIST_PARKED, QUEST_LIST_GAME_PARKED = (0xA59A6C, 0x9C8DAC), -96.0     # FUN_00a59974's, FUN_009c83c8's float
QUEST_LIST_PAST, QUEST_LIST_PAST_WORD = 0x9C8B38, 0xE37005F5    # FUN_009c83c8: cmn r0, #0x3d400000 (past -96.0)
QUEST_LIST_STEP, QUEST_LIST_GAME_STEP = 0x9C89EC, 64.0          # FUN_009c83c8: the slide's step each frame


def aspect_data(name: str, rules: AnchorRules | None = None) -> bytes:
    """The block (struct aspect_data in aspect_ratio.c): the save zone's place and magic, the place in the list of the
    ratio `name` the mod is installed for (OFF: the game's own, the first) and how many there are, the zone's version,
    the anchors' `rules` (the curated ones by default), for each ratio of the list and then the Cheats group's
    (cheat_ratio) the three factors of Ratio.factors (floats; the room of the others stays zero), and CHEAT_ROW's
    option number, whose value the code reads (0 in a mod without the row)."""
    ratios = menu_ratios()
    names = [ratio.name for ratio in ratios]
    if name != OFF and name not in names:
        raise ValueError(f"no aspect ratio {name!r}: the curated ones are {', '.join(names)}")
    if len(ratios) + 1 > MAX_RATIOS:
        raise ValueError(f"aspect_data holds {MAX_RATIOS} ratios: the list's {len(ratios)} and the Cheats group's")
    rules = rules or load_anchor_rules()
    zone = load_zone()
    data = struct.pack("<I4s2BH4f", zone["offset"], zone["magic"], 0 if name == OFF else names.index(name), len(ratios),
                       zone["version"], rules.edge_margin, rules.half_margin, rules.dead_zone, rules.sub_view_margin)
    data += b"".join(struct.pack("<3f", *ratio.factors()) for ratio in (*ratios, cheat_ratio()))
    data = data.ljust(28 + 12 * MAX_RATIOS, b"\0") + struct.pack("<B3x", OPTION_IDS[CHEAT_ROW])
    if len(data) != ASPECT_DATA_SIZE:
        raise ValueError(f"aspect_data holds {ASPECT_DATA_SIZE} bytes, the ratios make {len(data)}")
    return data


def marker_priority() -> int:
    """The draw priority of the target marker (curated tuning.json interface.target_marker_priority), as the byte of
    the `mov r2, #priority` at MARKER_SITE."""
    priority = tuning("interface", "target_marker_priority")
    if not isinstance(priority, int) or not 0 <= priority <= 0xFF:
        raise ValueError(f"tuning.json interface.target_marker_priority: a whole number 0 to 255, not {priority!r}")
    return priority


def _float_bits(value: float) -> int:
    return struct.unpack("<I", struct.pack("<f", value))[0]


def _past(parked: float) -> int:
    """The `cmn r0, #number` that tells a float further away than `parked`, below 0: its bits less the number's are 0.
    ValueError when the instruction cannot hold it (8 bits turned right by an even count)."""
    number = -_float_bits(parked) & 0xFFFFFFFF
    for turn in range(0, 32, 2):
        low = (number << turn | number >> 32 - turn) & 0xFFFFFFFF
        if low <= 0xFF:
            return 0xE3700000 | turn // 2 << 8 | low
    raise ValueError(f"tuning.json interface.quest_list_parked: the game's comparison cannot hold {parked}")


def quest_list_slide() -> tuple[float, float]:
    """(how far open the quest list is while it is put away, the slide's step) of curated tuning.json: as many whole
    steps as in the game."""
    parked, step = float(tuning("interface", "quest_list_parked")), float(tuning("interface", "quest_list_step"))
    frames = (QUEST_LIST_OPEN - QUEST_LIST_GAME_PARKED) / QUEST_LIST_GAME_STEP
    if parked >= 0 or (QUEST_LIST_OPEN - parked) / step != frames:
        raise ValueError(f"tuning.json interface: quest_list_parked {parked} and quest_list_step {step} do not slide "
                         "in the game's frames")
    return parked, step


def parked_nulls() -> dict[str, tuple[str, float]]:
    """Root group -> (its null the code moves, the x it waits at out of the picture), for the checker."""
    return {"ui409_list": ("ui409_list_all", QUEST_LIST_OPEN - quest_list_slide()[0])}


def quest_list_words() -> dict[int, tuple[int, int]]:
    """Address -> (the game's word, the mod's) of the quest list's slide."""
    parked, step = quest_list_slide()
    return {**{at: (_float_bits(QUEST_LIST_GAME_PARKED), _float_bits(parked)) for at in QUEST_LIST_PARKED},
            QUEST_LIST_PAST: (QUEST_LIST_PAST_WORD, _past(parked)),
            QUEST_LIST_STEP: (_float_bits(QUEST_LIST_GAME_STEP), _float_bits(step))}


def supports_aspect_ratio(code: bytes, menu: bool = True) -> bool:
    """`code` has what the option changes (the update's executable, canonical, not patched yet). `menu`: and the
    START menu's words the list in the game replaces (the page that holds it is installed by another patch when not)."""
    word = lambda at: struct.unpack_from("<I", code, at - BASE_ADDRESS)[0]  # noqa: E731
    return word(VIEW_SITE) == VIEW_WORD and word(RECT_SITE) == RECT_WORD and word(PANEL_SITE) == PANEL_WORD and \
        word(GROUP_SITE) == GROUP_WORD and word(GROUP_Y_SITE) == GROUP_Y_WORD and word(MARKER_SITE) == MARKER_WORD and \
        all(bl_target(code, at) == GUI_PROJECTION for at in GUI_CALLS) and \
        all(word(at) == game for at, (game, _mod) in quest_list_words().items()) and \
        bl_target(code, DRAW_SITE) == DRAW_GROUP and bl_target(code, ICON_SITE) == ICON_PLACE and \
        (supports_mod_settings(code) or not menu)


def patch_aspect_ratio(code: bytes, name: str, layout: Layout | None = None, anchors: bytes | None = None,
                       rules: AnchorRules | None = None, menu: bool = True) -> bytes:
    """`code` with the hooks (the module's docstring lists them), installed for the ratio `name` (OFF: the game's own).
    `anchors`: the block `aspect_anchors` (interface/hud/anchors.py; none: no group moves), `rules`: the anchors' (the
    curated ones), `menu`: the list in the game, whose texts come in the game's files. Refuses an executable where any
    site is not the game's word."""
    if not supports_aspect_ratio(code, menu):
        raise CodeSpaceError("the aspect ratio's sites are not the update's words: already patched or another game")
    layout = layout or load_layout()
    out = bytearray(patch_mod_settings(code, layout) if menu else code)
    save_base.place(out, layout)
    layout.place(out, STUB)
    layout.place(out, CODE)
    layout.place(out, DATA, aspect_data(name, rules))
    layout.reserve(out, STATE, "aspect_side_rise", "aspect_view_centred")
    table = anchor_table({}) if anchors is None else anchors
    layout.place(out, ANCHORS, table + bytes(ASPECT_ANCHORS_SIZE - len(table)))
    layout.hook(out, VIEW_SITE, layout.symbol(STUB, "aspect_view"))
    for at in GUI_CALLS:
        layout.hook(out, at, layout.symbol(STUB, "aspect_gui"))
    layout.hook(out, RECT_SITE, layout.symbol(STUB, "aspect_sub_view"))
    layout.hook(out, PANEL_SITE, layout.symbol(STUB, "aspect_panel"))
    layout.hook(out, GROUP_SITE, layout.symbol(STUB, "aspect_group"))
    layout.hook(out, GROUP_Y_SITE, layout.symbol(STUB, "aspect_group_height"))
    layout.hook(out, DRAW_SITE, layout.symbol(CODE, "aspect_draw"), calls=DRAW_GROUP)
    layout.hook(out, ICON_SITE, layout.symbol(STUB, "aspect_icon"))
    out[MARKER_SITE - BASE_ADDRESS:MARKER_SITE - BASE_ADDRESS + 4] = struct.pack("<I", MARKER_WORD & ~0xFF |
                                                                                    marker_priority())
    for at, (_game, mod) in quest_list_words().items():
        struct.pack_into("<I", out, at - BASE_ADDRESS, mod)
    return patch_scope_ammo(bytes(out), layout)
