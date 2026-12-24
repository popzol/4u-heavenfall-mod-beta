"""The index of the player's songs, sound/bgm/custom/songs.bin, which the game reads once per session (docs/music/
custom_songs.md, "The index"; the layout). Little endian."""

from __future__ import annotations

import struct
import zlib
from collections.abc import Mapping
from dataclasses import dataclass

MAGIC = b"HFCS"
VERSION = 1
HEADER = struct.Struct("<4s4HI")        # magic, version, header size, entry size, slot count, CRC32 of the rest
NAME_UNITS = 24                         # the room of an entry's name, in UTF-16 units
ENTRY = struct.Struct(f"<BB{2 * NAME_UNITS}sHIII")      # flags, name length, name, 0, .mca size, song number, 0
MAX_SLOTS = 128
USED = 1                                # flags, bit 0


class IndexFormatError(ValueError):
    """Bytes the game would not take as an index: it would show no custom song."""


@dataclass(frozen=True)
class IndexEntry:
    """A used slot."""
    name: str       # as the game shows it (names.game_name)
    size: int       # the .mca's, in bytes
    number: int     # the song's, never given to another one


def build_index(entries: Mapping[int, IndexEntry], slots: int = MAX_SLOTS) -> bytes:
    """songs.bin for the used slots `entries`; the other slots' entries are zeros."""
    if not 0 <= slots <= MAX_SLOTS or any(not 0 <= slot < slots for slot in entries):
        raise ValueError(f"slots {sorted(entries)} of {slots}: at most {MAX_SLOTS}")
    body = bytearray(slots * ENTRY.size)
    for slot, entry in entries.items():
        name = entry.name.encode("utf-16-le")
        if len(name) > 2 * NAME_UNITS:
            raise ValueError(f"slot {slot}: the name {entry.name!r} has more than {NAME_UNITS} UTF-16 units")
        ENTRY.pack_into(body, slot * ENTRY.size, USED, len(name) // 2, name, 0, entry.size, entry.number, 0)
    return HEADER.pack(MAGIC, VERSION, HEADER.size, ENTRY.size, slots, zlib.crc32(body)) + bytes(body)


def parse_index(data: bytes) -> dict[int, IndexEntry]:
    """The used slots of an index. Longer entries of a later tool are read by their first fields; IndexFormatError
    for another magic or version, a wrong size or a wrong CRC."""
    if len(data) < HEADER.size:
        raise IndexFormatError("shorter than its header")
    magic, version, header, size, slots, crc = HEADER.unpack_from(data)
    if magic != MAGIC:
        raise IndexFormatError("not an index of songs")
    if version != VERSION:
        raise IndexFormatError(f"version {version}, not {VERSION}")
    if header != HEADER.size or size < ENTRY.size or slots > MAX_SLOTS or len(data) != header + slots * size:
        raise IndexFormatError(f"{slots} entries of {size} bytes after {header} do not fit its {len(data)} bytes")
    if zlib.crc32(data[header:]) != crc:
        raise IndexFormatError("its CRC is wrong")
    found = {}
    for slot in range(slots):
        flags, units, name, _, song, number, _ = ENTRY.unpack_from(data, header + slot * size)
        if not flags & USED:
            continue
        found[slot] = IndexEntry(name[:2 * min(units, NAME_UNITS)].decode("utf-16-le", "replace"), song, number)
    return found


__all__ = ["ENTRY", "HEADER", "MAGIC", "MAX_SLOTS", "NAME_UNITS", "USED", "VERSION", "IndexEntry", "IndexFormatError",
           "build_index", "parse_index"]
