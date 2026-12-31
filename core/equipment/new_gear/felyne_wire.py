"""The Palicos' gear a copy of the game without the mod lacks, on its way to other consoles (docs/bugs/ B1035).

A console draws another player's Palico from the ids it receives, and the game neither bounds them nor asks whether the
model is there. A piece past the game's tables reads the table after them, and some of the game's own records name a
model their region never had (curated/felyne_wire.json; B671): either way a console without the mod asks for a file
that does not exist, and its quest never loads. A plain console gets a counterpart or event piece for an exclusive
and Derring gear for another missing port. Online, spare bytes can carry the real number to another build.
StreetPass sends the retail copy alone, including the hunter and both Palicos.

Three changes, the update's executable only (the version maps carry them; every place is checked first):

* FUN_00bb4a44, the transport's send, where every message leaves: a `b` in the place of its first instruction;
* FUN_002497d4, the session's receiver, where the hall's messages meet: a `bl` in the place of one instruction;
* FUN_0065dcc8, which makes the StreetPass message: its call of the word copy for the own Guild Card.

`patch_felyne_wire` belongs in every build, with or without pieces of its own: a build that lacks a piece another build
wears gets it as Derring gear too, where it would wait for ever. The builds call it through exclusives.online's
patch_online, which adds what a member of the other game needs.
"""

import json
from collections.abc import Mapping, Sequence
from functools import cache

from core.equipment.new_gear.felyne_data import TABLE
from core.game.data.paths import CURATED_DIR
from core.game.executable import save_base
from core.game.executable.blocks.felyne_wire import (
    WIRE_BITS, WIRE_KINDS, WIRE_LACKED, WIRE_LACKED_ROOM, WIRE_STARTER, WIRE_TABLE_BYTES,
)
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout

FILE = CURATED_DIR / "felyne_wire.json"
CODE, NUMBERS, STUBS = "felyne_wire_code", "felyne_wire_table", "felyne_wire_stubs"

SEND = 0xBB4A44                         # FUN_00bb4a44: push {r0-r8, sb, sl, fp, lr}
SEND_WORD = bytes.fromhex("ff4f2de9")
RECEIVE = 0x249CC8                      # FUN_002497d4: ldrb r0, [r4, #3], the message's kind
RECEIVE_WORD = bytes.fromhex("0300d4e5")
STREET_CARD = 0x65DE84                  # FUN_0065dcc8: bl FUN_0010ed68, the own Guild Card copied into the message
WORD_COPY = 0x10ED68


@cache
def lacked(base: str) -> dict[str, tuple[int, ...]]:
    """kind -> the pieces below the game's count whose model a plain copy of `base` ("mh4u", "mh4g") lacks, in the
    order their numbers travel in."""
    return {kind: tuple(ids) for kind, ids in json.loads(FILE.read_text(encoding="utf-8"))[base].items()}


def table(new_ids: Mapping[str, Sequence[int]]) -> bytes:
    """Block NUMBERS (struct felyne_wire_table of felyne_wire.c): per kind the game's count, then the first id this
    build lacks (`new_ids`: the pieces it adds, by kind), then where each kind's part of MH4U's list starts, and it:
    MH4G's builds have the list for the members who play MH4U."""
    lists = lacked("mh4u")
    if any(lacked("mh4g").values()):
        raise ValueError("felyne_wire: the table has room for MH4U's list only")
    counts = [TABLE[kind].count for kind in WIRE_KINDS]
    limits = [max([TABLE[kind].count, *(piece + 1 for piece in new_ids.get(kind, ()))]) for kind in WIRE_KINDS]
    starts, pieces = [0], []
    for kind in WIRE_KINDS:
        pieces += lists[kind]
        starts.append(len(pieces))
        if len(lists[kind]) > (1 << WIRE_BITS) - WIRE_LACKED or max(limits) > 0xFF:
            raise ValueError(f"felyne_wire: the {kind}s do not fit their numbers")
    if any(limit - count >= WIRE_LACKED for limit, count in zip(limits, counts)) or len(pieces) > WIRE_LACKED_ROOM:
        raise ValueError("felyne_wire: more pieces than a message can name")
    if any(WIRE_STARTER in lists[kind] for kind in WIRE_KINDS):
        raise ValueError("felyne_wire: the starter piece must be one every copy has")
    return bytes([*counts, *limits, *starts, *pieces]).ljust(WIRE_TABLE_BYTES, b"\0")


def supports_felyne_wire(code: bytes) -> bool:
    """True if the three places hold what the update's executable has there."""
    def holds(at: int, word: bytes) -> bool:
        return bytes(code[at - BASE_ADDRESS:at - BASE_ADDRESS + 4]) == word
    return holds(SEND, SEND_WORD) and holds(RECEIVE, RECEIVE_WORD) and bl_target(code, STREET_CARD) == WORD_COPY


def patch_felyne_wire(code: bytes, new_ids: Mapping[str, Sequence[int]] | None = None,
                      layout: Layout | None = None) -> bytes:
    """`code` (the update's executable) with the three changes. `new_ids`: the Palico pieces the build adds, by kind
    ("weapon", "body", "head"): ported gear, the other game's pieces, both."""
    if not supports_felyne_wire(code):
        raise CodeSpaceError("unexpected code at the transport's send, the session's receiver or the StreetPass card: "
                             "the Palicos' gear on its way to other consoles needs the update's executable")
    layout = layout or load_layout()
    out = bytearray(code)
    save_base.place(out, layout)
    layout.place(out, CODE)
    layout.place(out, NUMBERS, table(new_ids or {}))
    layout.place(out, STUBS)
    layout.hook(out, SEND, layout.symbol(STUBS, "felyne_wire_out"), original=SEND_WORD, link=False)
    layout.hook(out, RECEIVE, layout.symbol(STUBS, "felyne_wire_in"), original=RECEIVE_WORD)
    layout.hook(out, STREET_CARD, layout.symbol(CODE, "felyne_wire_street_card"), calls=WORD_COPY)
    return bytes(out)


def felyne_wire_size(layout: Layout | None = None) -> int:
    """The bytes the three blocks take in the executable's free space."""
    layout = layout or load_layout()
    return sum(len(layout.block(name).data) for name in (CODE, NUMBERS, STUBS))
