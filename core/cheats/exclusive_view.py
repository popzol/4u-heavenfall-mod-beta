"""Beta's local equipment view. Leave capacity, box writes, sorting and remote gear on the real rows."""

import struct

from core.equipment.exclusives import records
from core.equipment.exclusives.pieces import TABLES, pieces_for
from core.equipment.tables.layout import FLAGS2
from core.game.executable import save_base, session
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout
from core.gameplay.felyne_save import felyne_save

BLOCK = "exclusive_view"
IDS = "exclusive_view_ids"
# Last add of data + 28 * index + 0x173E. The page has a selected row and a cell loop.
READS = (
    (0x586544, "_start", 0xE280003E),
    (0x58669C, "_start", 0xE280003E),
    (0xA908BC, "local_slot_r5", 0xE285503E),   # cursor details
    (0xA1F810, "_start", 0xE280003E),          # Select Equip
    (0xA1FBCC, "local_slot_r5", 0xE285503E),
    (0xA6A2BC, "local_slot_r8", 0xE288803E),   # Sell Equipment
    (0xA7DAA0, "local_hunter_preview", 0xE1A06000),
    (0x6003D4, "local_slot_r1", 0xE281103E),  # My Sets skills, including an empty weapon
    (0x5FDDCC, "local_cat_status", 0xE1A04000),
    (0x615278, "local_cat_preview", 0xE1A05000),
    (0xA45278, "_start", 0xE280003E),         # Decorations, box and Smithy
    (0xA7364C, "_start", 0xE280003E),
    (0xA73708, "local_slot_r1", 0xE281103E),
    (0xA0648C, "local_slot_r9", 0xE289903E),
    (0xA22D30, "local_slot_r1", 0xE281103E),
    (0x9BDC28, "local_slot_r6", 0xE286603E),  # Upgrade and hone
    (0x9E5180, "local_slot_r4", 0xE284403E),
    (0x9D87F0, "local_slot_r11", 0xE28BB03E),
    (0x9F2E70, "local_slot_r11", 0xE28BB03E),
    (0xA5E500, "local_slot_r7", 0xE287703E),  # Equipment part and status panes
    (0xA855E4, "local_slot_r6", 0xE286603E),
    (0xA904D0, "local_slot_r1", 0xE281103E),
    (0xA90634, "local_slot_r5", 0xE285503E),
    (0xA94334, "local_slot_r5", 0xE285503E),
    (0xA9ACB8, "local_slot_r1", 0xE281103E),  # Polisher trade eligibility
    (0x9BFB60, "local_cat_cell", 0xE1D600B2),  # each row, never the base of the 100-piece page
    (0xA8C890, "local_hunter_set", 0xE1A04002),
    (0x9D3958, "local_palico_set", 0xE5840048),
)
# Only queries for one piece. Leave page base, swap, box writeback and the completed sale alone.
PALICO_READS = (
    0x602508, 0x602848, 0x607E40, 0x9C023C,  # icons, name and current piece
    0x9CFE74, 0x9D0448, 0x9CE1B4, 0x9D14F8,  # comparison, help and detail panes
    0x9D3FB4, 0x9D4A68,                     # register a set
    0x9D1AAC, 0x9D1C6C,           # equip and preview
    0x9D2D2C, 0x9D2D4C, 0x623B80, 0x623D4C,  # Board and Smithy comparisons
    0x9D0FA0, 0x9D1110, 0x9D25BC,  # sell and reorder
)
# Polisher selection, comparison, exchange and help. The payment and write paths keep box_piece.
RELIC_READS = (
    0x9B19C0, 0x9B1C8C, 0x9B825C, 0x9B83B4, 0x9BD25C, 0x9BD36C, 0x9BD474,
    0xA6D7BC, 0xA6D96C, 0xA77218,
)
MOVE = (0xA7E710, 0xA7E8C0, 0x9D26F8)
AFTER_SETS = 0x5DDA14


def view_ids(base: str, enabled: bool) -> bytes:
    """The same imports still in a box after removing the second input. Native shared suits stay usable."""
    keys = []
    for p in pieces_for(base):
        if p.group == "item" or p.suit:
            continue
        if not 0 < p.new_id < 1024:
            raise CodeSpaceError(f"exclusive gear id outside its view key: {p.key}")
        kind = p.equipment_type + (21 if p.group == "palico" else 0)
        keys.append(kind << 10 | p.new_id)
    if len(keys) > 152 or len(keys) != len(set(keys)):
        raise CodeSpaceError("exclusive view keys overlap or exceed the table")
    tickets = [p.new_id for p in pieces_for(base) if p.group == "item" and p.new_id != 84]  # 80z JUMP bomb
    values = [int(enabled), len(keys), *sorted(keys), *tickets, 0]
    return struct.pack(f"<{len(values)}H", *values).ljust(374, b"\0")


def patch_exclusive_view(code: bytes, base: str, *, enabled: bool, missing: bool = False,
                         layered: bool = False, layout: Layout | None = None) -> bytes:
    """Apply after Mod Settings and Palico saves. A missing option locks even a previously enabled save."""
    layout = layout or load_layout()
    out = bytearray(code)
    save_base.place(out, layout)
    layout.reserve(out, "exclusive_requested_set", "mod_options_state")
    layout.place(out, IDS, view_ids(base, enabled))
    layout.place(out, BLOCK)
    # The save hook owns the copy. Filter its actor after restoring ids and
    # before Layered Gear sees it. Never take over an unknown branch.
    if bl_target(out, felyne_save.PREVIEW_HOOK) != layout.symbol(felyne_save.BLOCK, felyne_save.PREVIEW_ENTRY):
        raise CodeSpaceError("exclusive view requires the Palico save preview hook")
    at = layout.symbol(felyne_save.BLOCK, "felyne_preview_filter")
    struct.pack_into("<I", out, at - BASE_ADDRESS, layout.symbol(BLOCK, "local_title_palico") | 1)
    session.note_pointer(at)
    if layered:
        # Only the Combined Set model reads the equipment directly, outside sets_draw_game.
        at = layout.symbol("layered_selector", "layered_preview_filter")
        struct.pack_into("<I", out, at - BASE_ADDRESS, layout.symbol(BLOCK, "local_set") | 1)
        session.note_pointer(at)
    if missing:
        records.restore_item_icons(out, layout, base)
        layout.hook(out, 0xA46D48, layout.symbol(BLOCK, "local_box_sale"), original=struct.pack("<I", 0xE19000F1))
        layout.hook(out, 0x9AEAEC, layout.symbol(BLOCK, "local_shop_sale"), original=struct.pack("<I", 0xE1D005B4))
        # Without the other game, only the six vacant Champion/Strongman rows
        # on MH4U carry the event flag. Keep the real DLC check for every other ID.
        if base == "mh4u":
            for piece in pieces_for(base):
                if piece.group == "armor" and piece.new_id >= 900:
                    table = TABLES[piece.group, piece.part]
                    at = table.offset + piece.new_id * table.record_size
                    if out[at:at + FLAGS2 + 1] != b"\0\0\0\0\x10\0\x40":
                        raise CodeSpaceError(f"expected vacant event armour for {piece.key}")
                    out[at + FLAGS2] = 0
        # The ordinary weapon and armour checks in sets_check. Leave relics alone.
        for site in (0xC1C548, 0xC1C984):
            layout.hook(out, site, layout.symbol(BLOCK, "saved_set_slots"), calls=0x2F5C0C)
        layout.hook(out, 0xC1C780, layout.symbol(BLOCK, "saved_set_armor"), calls=0x2F4C18)
    for site, label, word in READS:
        layout.hook(out, site, layout.symbol(BLOCK, label), original=struct.pack("<I", word))
    for site in PALICO_READS:
        layout.hook(out, site, layout.symbol(BLOCK, "local_cat_piece"), calls=0xC217A0)
    for site in RELIC_READS:
        layout.hook(out, site, layout.symbol(BLOCK, "local_relic_piece"), calls=0xC22860)
    layout.hook(out, 0xBDFDE8, layout.symbol(BLOCK, "local_title"), calls=0x2FF22C)
    for site in MOVE:
        label = "local_palico_move" if site == 0x9D26F8 else "local_hunter_move"
        layout.hook(out, site, layout.symbol(BLOCK, label), calls=0x9AC3A4)
    layout.hook(out, AFTER_SETS, layout.symbol(BLOCK, "local_equipment_start"), calls=0xC23930)
    return bytes(out)
