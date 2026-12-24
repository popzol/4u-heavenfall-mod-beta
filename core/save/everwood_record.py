"""The Everwood's expedition record and its guard:
the copy of a record in which every species a build does not hold is replaced, so that the build meets only records its
own draw could make. The twin of core/save/c/everwood_record.c, which the game (gameplay/everwood_species/) and the
programs (the export and Bring) run.

A record (RECORD_SIZE bytes; save data + 0xE8A8 + 0x108 * rank, userN + 0xE8B0 + 0x108 * rank) holds five monster
entries of 0x28 bytes at +0x08, each starting with its u32 species, and their per-monster records of 7 bytes at +0xD0.
"""

from __future__ import annotations

import struct
from collections.abc import Iterable, Mapping

RECORD_SIZE = 0x108
ENTRIES = 5
ENTRY_AT, ENTRY_SIZE = 0x08, 0x28       # entry k at +0x08 + 0x28 k, its u32 species first
AREAS_AT, AREA_SIZE = 0xD0, 7           # entry k's per-monster record at +0xD0 + 7 k
FIRST_NEW, ID_LIMIT = 124, 200          # new_id_data.FIRST_NEW_ID, ID_LIMIT: the game knows species 0-123
NEW_IDS = ID_LIMIT - FIRST_NEW
NO_HOST = 0                             # a host table's entry of an id whose host is not known
# The empty entry: the 0x28 bytes the draw starts every entry from (the executable's 0xFC9530, MH4G's 0xF9B038)
EMPTY_ENTRY = bytes((0, 0, 0, 0, 1, 0, 0, 0, 0xFF, 0, 7)).ljust(ENTRY_SIZE, b"\x00")
EMPTY_ENTRY_ADDRESS = 0xFC9530          # the update's (canonical)
SPECIES_SIZE = 88                       # everwood_record.h struct everwood_species


def species_at(record: bytes, entry: int) -> int:
    """Entry `entry`'s u32 species."""
    return struct.unpack_from("<I", record, ENTRY_AT + entry * ENTRY_SIZE)[0]


def species_of(record: bytes) -> tuple[int, ...]:
    """The five entries' species."""
    return tuple(species_at(record, entry) for entry in range(ENTRIES))


def holds(built: Iterable[int], species: int) -> bool:
    """Whether a build holding the new ids `built` holds `species`: one of the game's (below FIRST_NEW) or one of
    them."""
    return species < FIRST_NEW or species in set(built)


def lacks(record: bytes, built: Iterable[int]) -> bool:
    """Whether `record` names a species a build holding the new ids `built` does not hold: what `clean` would replace
    (the join gate's test)."""
    built = set(built)
    return not all(holds(built, species) for species in species_of(record))


def clean(record: bytes, built: Iterable[int], hosts: Mapping[int, int]) -> bytes:
    """`record` with each species the build does not hold (`built`: its new ids) replaced: by its host when `hosts`
    ({new id: host}) knows it (the u32 alone), else by the empty entry; then, if entry 0 became empty that way and
    entry 1 is not empty, entries 0 and 1 swap with their per-monster records (the draw's own rule when monster 1 drew
    none). A record of species the build holds comes back byte for byte."""
    if len(record) != RECORD_SIZE:
        raise ValueError(f"an expedition record is {RECORD_SIZE:#x} bytes, not {len(record):#x}")
    built, out, first_emptied = set(built), bytearray(record), False
    for entry in range(ENTRIES):
        species = species_at(out, entry)
        if holds(built, species):
            continue
        at = ENTRY_AT + entry * ENTRY_SIZE
        host = hosts.get(species, NO_HOST) if species < ID_LIMIT else NO_HOST
        if host != NO_HOST and host < FIRST_NEW:
            struct.pack_into("<I", out, at, host)
            continue
        out[at:at + ENTRY_SIZE] = EMPTY_ENTRY
        first_emptied |= entry == 0
    if first_emptied and species_at(out, 1) != 0:
        for start, size in ((ENTRY_AT, ENTRY_SIZE), (AREAS_AT, AREA_SIZE)):
            first, second = out[start:start + size], out[start + size:start + 2 * size]
            out[start:start + 2 * size] = second + first
    return bytes(out)


def species_data(built: Iterable[int], hosts: Mapping[int, int]) -> bytes:
    """What a build holds as everwood_record.h struct everwood_species: a bit per new id of `built`, then the host of
    each new id (`hosts`; NO_HOST where none is known)."""
    bits, table = bytearray((NEW_IDS + 7) // 8), bytearray(NEW_IDS)
    for species in built:
        if not FIRST_NEW <= species < ID_LIMIT:
            raise ValueError(f"species {species}: a build's own species are new ids {FIRST_NEW}-{ID_LIMIT - 1}")
        bits[(species - FIRST_NEW) >> 3] |= 1 << ((species - FIRST_NEW) & 7)
    for species, host in hosts.items():
        if not FIRST_NEW <= species < ID_LIMIT or not 0 < host < FIRST_NEW:
            raise ValueError(f"species {species} copied from {host}: a host is one of the game's species (1-123) of a "
                             f"new id ({FIRST_NEW}-{ID_LIMIT - 1})")
        table[species - FIRST_NEW] = host
    out = bytes(bits + table).ljust(SPECIES_SIZE, b"\x00")
    assert len(out) == SPECIES_SIZE
    return out
