"""The menus' places on the wider picture of the PC and Android app (blocks `aspect_app_stub`, `aspect_app_code`, with
the aspect ratio's `aspect_data`, `aspect_anchors` and
variables). The app draws the top screen as wide as the player's picture itself, which cheats/aspect_ratio.py does for
an emulator that stretches it, and moves the hunt's HUD. Each part has one owner:

- the app: the 3D views' shape, the interface's projection (the game makes it from the view's rectangle, which the app
  widens, and with it the points of the world), the HUD's groups, the minimap and the target face;
- this patch: the side each menu keeps to, the grounds that grow to cover the picture, the 3D previews inside a menu's
  frame, the place where the quest list waits, and the variables the single-screen frames, the game GUI engine, Layered
  Sets, the item wheel, the Caravan's counter in the Hall and the chat read.

The width is what the app writes each frame for HUD Layout's editor (mod_mailbox.h struct hud_view: `screen`): any
number of pixels, the game's 400 until it writes one. Nothing moves at 400, nor in an app that does not say it can show
the menus at the sides (struct hud_request, `wide_menus`: one older than 1.3.0, which takes a new mod by itself).
Mod Settings has no row for it and the save no byte.

The hooks are the aspect ratio's own sites, with its table of the interface's groups less the HUD's and the world's
(interface/hud/anchors.py app_entries): FUN_00af3db0's two calls of FUN_00b70fc0 write the variables before each view's
projection, FUN_00ae65f8's load of a group's second translate adds the way to its side, uLayout::draw's call of
FUN_00ae6d24 fits the grounds, FUN_00c042ec's store of a sub-view's rectangle moves it with its frame.

A mod has this patch or the aspect ratio's, never both.
"""

import struct

from core.cheats.aspect_ratio import (
    ANCHORS, DATA, DRAW_GROUP, DRAW_SITE, GROUP_SITE, GUI_CALLS, RECT_SITE, aspect_data, quest_list_words,
    supports_aspect_ratio,
)
from core.cheats.aspect_table import OFF
from core.game.executable.blocks import ASPECT_ANCHORS_SIZE
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, load_layout
from core.interface.hud.anchors import AnchorRules
from core.interface.hud.code_patch import patch_scope_ammo

STUB, CODE = "aspect_app_stub", "aspect_app_code"
VIEW = "hud_view"       # what the app shows (mod_options.py HUD_VIEW)
REQUEST = "hud_request"     # whose byte 3, wide_menus, says that the app can show the menus there (HUD_REQUEST)


def patch_aspect_app(code: bytes, anchors: bytes, rules: AnchorRules, layout: Layout | None = None) -> bytes:
    """`code` (the update's executable, canonical) with the menus' placement for the app. `anchors`: the block
    `aspect_anchors` (interface/hud/anchors.py interface_anchors with `app`), `rules`: the run's (AnchorRules.for_mode).
    Refuses an executable where a site is not the game's word."""
    if not supports_aspect_ratio(code, menu=False):
        raise CodeSpaceError("the aspect ratio's sites are not the update's words: already patched or another game")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, STUB)
    layout.place(out, CODE)
    layout.place(out, DATA, aspect_data(OFF, rules))
    layout.place(out, ANCHORS, anchors + bytes(ASPECT_ANCHORS_SIZE - len(anchors)))
    layout.reserve(out, VIEW, REQUEST, "aspect_side_rise")
    for at in GUI_CALLS:
        layout.hook(out, at, layout.symbol(STUB, "app_gui"))
    layout.hook(out, RECT_SITE, layout.symbol(STUB, "app_sub_view"))
    layout.hook(out, GROUP_SITE, layout.symbol(STUB, "app_group"))
    layout.hook(out, DRAW_SITE, layout.symbol(CODE, "app_draw"), calls=DRAW_GROUP)
    for at, (_game, mod) in quest_list_words().items():
        struct.pack_into("<I", out, at - BASE_ADDRESS, mod)
    return patch_scope_ammo(bytes(out), layout)
