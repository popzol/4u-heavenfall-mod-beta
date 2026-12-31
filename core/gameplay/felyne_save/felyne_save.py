"""Palico equipment in userN.

Both editions encode the outgoing copy before its checksum. Beta does it before the split.
The load and preview restore the ids immediately after the game copies the slot buffer.
Only older saves use the stash, which can retain boxed pieces awaiting a free place.
"""

import struct
from collections.abc import Mapping, Sequence

from core.equipment.new_gear.felyne_data import TABLE
from core.game.executable import save_base, session
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout

KINDS = ("weapon", "body", "head")      # the order of the pieces in a gear group, and of the block's table
ENTRY_AT = {"weapon": 0, "body": 4, "head": 8}      # [type u8][0][id u16] each
ID_AT = {kind: ENTRY_AT[kind] + 2 for kind in KINDS}
VANILLA = {kind: TABLE[kind].count for kind in KINDS}          # the game's pieces: weapons 179, bodies 174, heads 168
PLACEHOLDER = 2                         # Derring: the weapon, body and head a new Felyne wears

MAIN_AT = 0xC4E4                        # the main Felyne's gear group in the save data
CARDS_AT = 0xF36C                       # the first Palico card's
CARD_STRIDE = 0xE8
CARDS = 50
RECORDS = 1 + CARDS

STASH_AT = 0x12510                      # mark u16, count u16, then (record << 2 | kind u16, id u16) per entry
MAGIC = 0x5046
MAX_ENTRIES = 42
STASH_END = STASH_AT + 4 + 4 * MAX_ENTRIES
LAYERED_AT = 0x125C0                    # layered_state (equipment/layered/layered_equipment.py SAVE_AT)
assert STASH_END <= LAYERED_AT
BOX_AT, BOX_SLOTS = 0xBB4E, 600         # the Felyne box
BOX_FIRST = 64                          # the stash's record of the box's slot 0 (0-50: the Felynes)

WAITING = BOX_FIRST + BOX_SLOTS         # no longer names a placeholder

SAVE = 0xFCF7EC                         # the variable that holds the save object (the data is 0x5C into it)
STORE_HOOK = 0x2ABEC4                   # FUN_002abe04: bl FUN_002abcac, the file's checksum, after the data was copied
STORE_CALLEE = 0x2ABCAC
EARLY_HOOK = 0x2ABEB4                   # and its mov r3, #1, before the site of the Beta's sidecars
EARLY_WORD = bytes.fromhex("0130a0e3")
LOAD_HOOK = 0x5DD6F0                    # FUN_005dd674, state 0: the nop after the slot's buffer was copied
NOP = bytes.fromhex("00f020e3")         # nop {0}
PREVIEW_HOOK = 0xBE0204                 # FUN_00bdfba0 (the save-select screen): bl FUN_0010ed68, which copies the
MEM_COPY = 0x10ED68                     # slot's main Felyne record (slot + RECORD_AT, 0xE8 bytes) into the actor's
RECORD_AT = 0xC4B0                      # the main Felyne's record in the save data (its gear group is +0x34 into it)
BLOCK = "felyne_save"
LACKED = "felyne_wire_table"                    # the pieces whose model MH4U lacks (new_gear/felyne_wire.py)
TABLE_AT = "felyne_save_pieces"
EARLY_ENTRY = "felyne_save_early"
LOAD_ENTRY = "felyne_save_load"
PREVIEW_ENTRY = "felyne_save_preview"


def felyne_save_table(new_ids: Mapping[str, Sequence[int]], game_save: bool = False) -> bytes:
    """The block's table: per kind (weapon, body, head) the game's piece count, the build's limit (the first id past
    its last new piece; the game's count for a kind with none), Derring and the id's offset in the gear group; then 1
    for the shared save."""
    words = []
    for kind in KINDS:
        ids = list(new_ids.get(kind, ()))
        words += [VANILLA[kind], max([VANILLA[kind], *(i + 1 for i in ids)]), PLACEHOLDER, ID_AT[kind]]
    return struct.pack("<14H", *words, int(game_save), 0)


def supports_felyne_save(code: bytes, game_save: bool = False) -> bool:
    """True if the places hold what the update's executable has there. The early site is only Heavenfall Beta's: in the
    main edition the hunt records of the new monsters take it (monsters/porting/hf_records.py)."""
    def at(address: int) -> bytes:
        return bytes(code[address - BASE_ADDRESS:address - BASE_ADDRESS + 4])
    return bl_target(code, STORE_HOOK) == STORE_CALLEE and bl_target(code, PREVIEW_HOOK) == MEM_COPY and \
        at(LOAD_HOOK) == NOP and (not game_save or at(EARLY_HOOK) == EARLY_WORD)


def _raise_limits(code: bytes, new_ids: Mapping[str, Sequence[int]], layout: Layout, game_save: bool) -> bytes:
    """The hooks are in already (the ported gear's): the limits become the highest of both."""
    at = layout.symbol(BLOCK, TABLE_AT) - BASE_ADDRESS
    held = struct.unpack_from("<14H", code, at)
    if held[12] != int(game_save):
        raise CodeSpaceError("felyne_save: placed for another edition's save")
    table = bytearray(felyne_save_table(new_ids, game_save))
    for i in range(len(KINDS)):
        limit = struct.unpack_from("<H", table, 8 * i + 2)[0]
        struct.pack_into("<H", table, 8 * i + 2, max(limit, held[4 * i + 1]))
    return bytes(code[:at]) + bytes(table) + bytes(code[at + len(table):])


def patch_felyne_save(code: bytes, new_ids: Mapping[str, Sequence[int]], layout: Layout | None = None, *,
                      game_save: bool = False) -> bytes:
    """`code` (the update's executable) with the save, load and save-select hooks. `new_ids`: the Felyne pieces the
    build added, by kind (`Applied.felyne`: "weapon", "head", "body"); the ids the load may put back are the ones
    below each kind's last. `game_save`: the edition plays on the game's own save, before the Beta split. A
    second call in the same run (session.recording) adds its ids. Adds `felyne_save_size()` bytes to the extension."""
    layout = layout or load_layout()
    notes = session.current()
    if notes is not None and BLOCK in notes.placed:
        return _raise_limits(code, new_ids, layout, game_save)
    if not supports_felyne_save(code, game_save):
        raise CodeSpaceError("unexpected code at the save's checksum call, the load's spare nop or the save-select "
                             "screen's record copy: the Felyne gear "
                             "in the save needs the update's executable")
    out = bytearray(code)
    save_base.place(out, layout)
    layout.reserve(out, "felyne_unknown")
    layout.place(out, BLOCK)
    layout.extend(out, layout.block(LACKED).end)        # which patch_online writes at the end of every run; zeros: none
    at = layout.symbol(BLOCK, TABLE_AT) - BASE_ADDRESS
    table = felyne_save_table(new_ids, game_save)
    out[at:at + len(table)] = table
    if game_save:
        layout.hook(out, EARLY_HOOK, layout.symbol(BLOCK, EARLY_ENTRY), original=EARLY_WORD)
    else:
        layout.hook(out, STORE_HOOK, BLOCK, calls=STORE_CALLEE)
    layout.hook(out, LOAD_HOOK, layout.symbol(BLOCK, LOAD_ENTRY), original=NOP)
    layout.hook(out, PREVIEW_HOOK, layout.symbol(BLOCK, PREVIEW_ENTRY), calls=MEM_COPY)
    return bytes(out)


def felyne_save_size(layout: Layout | None = None) -> int:
    """The bytes the patch adds to the executable's free space."""
    return len((layout or load_layout()).block(BLOCK).data)
