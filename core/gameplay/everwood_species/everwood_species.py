"""New species in the Everwood: the guard of the expedition records. A rank's record can name a species a build does not
hold (a save of a build that drew him,
played by one built without him); everwood_species.c gives every read the game starts a hunt or the expedition window
from a copy in which such a species is his host, in the same areas (save/c/everwood_record.c), and leaves a record of
the build's own species byte for byte. This patcher places the code, the data of what the build holds and the three
guarded copies, and points the reads at them: the expedition window's always; the quest set-up's three only in a build
without posted expeditions (with them, expedition_post.c's expedition_record holds those sites and calls the guard,
as its post does: patch_expedition_post first, then this with `posts=True`). It also makes the expedition's layout read
the species of monsters 1 and 2 unsigned, so that a new id drawn there is kept (LAYOUT_READS).

Update's executable; every site's call is checked first. The version maps carry the sites to the base games and MH4G.
"""

from __future__ import annotations

import json
import struct
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from core.game.executable.blocks import EVERWOOD_LIST_ROOM
from core.game.executable.code_space import (BASE_ADDRESS, CodeSpaceError, Layout, bl_target, is_game_address,
                                              load_layout)
from core.save.everwood_record import FIRST_NEW, ID_LIMIT, species_data

BLOCK = "everwood_species_code"
DATA = "everwood_species"
LISTS = "everwood_lists"
RECORDS = "everwood_species_records"
RECORD_OF = 0xC1E46C                # FUN_00c1e46c(save, rank): the rank's record (blocks.py expedition_record_of)
FUNCTION = "everwood_record"        # everwood_species.c: the save's record of the rank, guarded
# The record reads the block takes over: the quest set-up's (FUN_0069b504, copies 0x107 bytes to the quest manager's
# + 0xE0DC; expedition_post.py CALLS's when the build has posts) and the expedition window's (FUN_00a6c234)
SETUP_CALLS = (0x69B9FC, 0x69BA28, 0x69BA54)     # Low, High and G Rank's
INFO_CALL = 0xA6C944
# FUN_006a02d4 (the expedition's layout, from the draw FUN_006ab4bc and the Guild Quest award FUN_006b6480) reads the
# species of monsters 1 and 2 (the record's +0x08 and +0x30 words) as signed bytes, `sxtb r1, r1` / `sxtb r0, r0`, and
# indexes the species rows with them: an id of 128 or more reads a row before the table and the monster is emptied. Both
# become `uxtb`, the same byte for every id 0-127.
LAYOUT_READS = (0x6A037C, 0x6A0380)
LAYOUT_READ_WORDS = (0xE6AF1071, 0xE6AF0070)    # the game's sxtb r1, r1 / sxtb r0, r0 (bit 22 set: uxtb)
# The draw's lists: the game's pointer array at 0xFC0450 holds, for the three
# kinds (normal, rare, extra) and the three ranks (Low, High, G), a pointer to a list of 8-byte entries ended by 0xFF;
# the two readers (FUN_006A8D68 monsters 1 and 2, FUN_006A29D8 the extras) walk at most BOUNDS[kind] entries. The block
# `everwood_lists` (ENTRY_SIZE bytes an entry) holds the copies of the lists that gain entries; every other list stays.
# When a list passes BOUNDS, the draw's two calls of the readers go to the same two functions in C, which read up to
# EVERWOOD_LIST_ROOM entries a list (everwood_draw.c, block `everwood_draw`; everwood.md, "the longer lists").
LISTS_AT = 0xFC0450
KINDS, RANKS = ("normal", "rare", "extra"), ("low", "high", "g")
BOUNDS = {"normal": 22, "rare": 13, "extra": 12}
ENTRY_SIZE, END = 8, 0xFF
READERS = "everwood_draw"
# FUN_006ab4bc's calls of the readers: {call: (the game's reader, everwood_draw.c's)}
READER_CALLS = {0x6AB700: (0x6A8D68, "everwood_draw_monsters"), 0x6AB72C: (0x6A29D8, "everwood_draw_extras")}
# The released hosts (core/game/data/released/ids.json, written by the release tool): "everwood/host/<id>": host
RELEASED = Path(__file__).resolve().parents[2] / "game" / "data" / "released" / "ids.json"
HOST_KEY = "everwood/host/"


def supports_everwood_species(code: bytes, posts: bool = False) -> bool:
    """True if the expedition window's read holds the update's call, and so do the set-up's three without posts
    (`posts`: they are expedition_post's hooks already), and the layout's two species reads are the game's."""
    try:
        if bl_target(code, INFO_CALL) != RECORD_OF:
            return False
        if any(struct.unpack_from("<I", code, at - BASE_ADDRESS)[0] != word
               for at, word in zip(LAYOUT_READS, LAYOUT_READ_WORDS)):
            return False
        return all((bl_target(code, at) == RECORD_OF) != posts for at in SETUP_CALLS)
    except struct.error:
        return False


def released_hosts(path: Path = RELEASED) -> dict[int, int]:
    """{new id: host} of the expedition species a release pinned ("everwood/host/<id>"); none without the file (a build
    whose edition does not carry it)."""
    if not path.is_file():
        return {}
    ids = json.loads(path.read_text(encoding="utf-8"))["ids"]
    return {int(key[len(HOST_KEY):]): int(value) for key, value in ids.items() if key.startswith(HOST_KEY)}


def hosts_of(known: Mapping[int, int], released: Mapping[int, int] | None = None) -> dict[int, int]:
    """The host table a build carries: the released hosts and those of every species the source knows (`known`, its
    specifications', built or not: a build without a species still plays its host). A known host that differs from the
    released one is refused: a released species' host never changes."""
    released = released_hosts() if released is None else dict(released)
    for species, host in known.items():
        if released.get(species, host) != host:
            raise CodeSpaceError(f"species {species}: copied from {host} in this source, from {released[species]} as "
                                 "released; a released host never changes")
    return {**released, **known}


def list_index(kind: str, rank: str) -> int:
    """The place of a list in the game's pointer array."""
    return KINDS.index(kind) * len(RANKS) + RANKS.index(rank)


def retail_list(code: bytes, index: int) -> tuple[bytes, bytes]:
    """The game's list `index` of the update's executable (its entries, its end entry)."""
    at = struct.unpack_from("<I", code, LISTS_AT - BASE_ADDRESS + 4 * index)[0] - BASE_ADDRESS
    end = at
    while code[end] != END:
        end += ENTRY_SIZE
    return bytes(code[at:end]), bytes(code[end:end + ENTRY_SIZE])


def lists_size() -> int:
    """The bytes of the block `everwood_lists`: every list at the game's readers' bound, with its end entry (blocks.py).
    Only the lists that gain entries are copied, so a longer list takes the room of the others."""
    return len(RANKS) * sum(bound + 1 for bound in BOUNDS.values()) * ENTRY_SIZE


def relocate_lists(out: bytearray, layout: Layout, extra: Mapping[int, Sequence[bytes]]) -> None:
    """Copy each list of `extra` ({list number: entries to append}) into the block `everwood_lists`, the game's entries
    first byte for byte, then the new ones, then the game's end entry, and point that list's word of the pointer array
    at the copy; every other list and word stays the game's. Nothing to do without entries: no block, no word. A list
    longer than the game's readers walk (BOUNDS) brings everwood_draw.c's readers, up to EVERWOOD_LIST_ROOM entries."""
    if not extra:
        return
    data, at, longer = bytearray(), layout.address(LISTS), False
    for index, entries in sorted(extra.items()):
        if not 0 <= index < len(KINDS) * len(RANKS) or any(len(entry) != ENTRY_SIZE or entry[0] == END
                                                           for entry in entries):
            raise CodeSpaceError(f"everwood lists: list {index} or one of its entries is not the game's format")
        retail, end = retail_list(out, index)
        total = len(retail) // ENTRY_SIZE + len(entries)
        kind = KINDS[index // len(RANKS)]
        if total > EVERWOOD_LIST_ROOM:
            raise CodeSpaceError(f"everwood lists: the {kind} list of {RANKS[index % len(RANKS)]} rank would hold "
                                 f"{total} entries and the draw's longer readers hold {EVERWOOD_LIST_ROOM} "
                                 "(blocks EVERWOOD_LIST_ROOM)")
        longer |= total > BOUNDS[kind]
        word = LISTS_AT - BASE_ADDRESS + 4 * index
        if not is_game_address(struct.unpack_from("<I", out, word)[0]):
            raise CodeSpaceError("everwood lists: the draw's pointer array is not the game's (already patched?)")
        struct.pack_into("<I", out, word, at + len(data))
        data += retail + b"".join(entries) + end
    size = len(layout.block(LISTS).data)
    if len(data) > size:
        raise CodeSpaceError(f"everwood lists: {len(data)} bytes for a block of {size}")
    layout.place(out, LISTS, bytes(data) + bytes(size - len(data)))
    if longer:
        layout.place(out, READERS)
        for call, (reader, ours) in READER_CALLS.items():
            layout.hook(out, call, layout.symbol(READERS, ours), calls=reader)


def patch_everwood_species(code: bytes, layout: Layout | None = None, *, built: Iterable[int] = (),
                           hosts: Mapping[int, int] | None = None, posts: bool = False,
                           lists: Mapping[int, Sequence[bytes]] | None = None) -> bytes:
    """`code` (the update's executable, extended) with the guard of the expedition records. `built`: the new ids the
    build holds (its ported monsters'); `hosts`: {new id: host} (hosts_of; default the released ones); `posts`: the
    build has posted expeditions, patched before this (their set-up reads call the guard); `lists`: the entries the
    draw's lists gain ({list_index: entries}, draw.lists_of; none: the game's lists stay). Run inside
    session.recording() (the town's blocks are the town's pack's)."""
    if not supports_everwood_species(code, posts):
        raise CodeSpaceError("everwood species: the expedition window's or a set-up's record read is not the update's "
                             "(another executable, already patched, or the posts' hooks missing)")
    built = sorted(set(built))
    if any(not FIRST_NEW <= species < ID_LIMIT for species in built):
        raise CodeSpaceError(f"everwood species: built {built}: a build's own species are new ids "
                             f"{FIRST_NEW}-{ID_LIMIT - 1}")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, BLOCK)
    layout.place(out, DATA, species_data(built, released_hosts() if hosts is None else hosts))
    layout.reserve(out, RECORDS)
    for at in (INFO_CALL, *(() if posts else SETUP_CALLS)):
        layout.hook(out, at, layout.symbol(BLOCK, FUNCTION), calls=RECORD_OF)
    for at, word in zip(LAYOUT_READS, LAYOUT_READ_WORDS):     # FUN_006a02d4: monsters 1 and 2 read unsigned
        struct.pack_into("<I", out, at - BASE_ADDRESS, word | 1 << 22)
    relocate_lists(out, layout, lists or {})
    return bytes(out)
