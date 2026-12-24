"""What the web page asks of Python for the player's own songs: their slots, titles and names, the zip that holds them,
and reading an earlier one. The song itself is made by web/song.wasm; nothing here needs numpy.

The library is the zip: one folder named after the mod's title with romfs/sound/bgm/custom inside (the songs and the
game's index), to extract over the mod. The page keeps the songs' bytes and the library's list as text (library.py's
library.json; "" before the first song) and gives the list back with each call, so nothing is lost when its worker is
stopped. The zip's comment holds the same list: the whole titles and the slots freed, which the game's index does not
say; without it both are read from the index as well as they can be.
"""

import json
import struct
import tempfile
import time
import zipfile
import zlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from core.music.custom.index import IndexEntry, IndexFormatError, build_index, parse_index
from core.music.custom.library import FORMAT, INDEX_NAME, SONGS_DIR, Library, LibraryError, is_song_file
from core.music.custom.names import game_name
from core.music.custom.slots import settings, slot_count, slot_file

ZIP_NAME = "Heavenfall-Beta-songs.zip"
TITLE_ROOM = 100                # characters kept of a title: every slot's fit in the zip's comment
COMMENT_ROOM = 0xFFFF           # bytes of a zip's comment


def page_settings() -> dict:
    """What the page needs before it asks anything (the site's songs.json): how many songs there may be, and the song
    kernel's limits and tuning, in the order of its structures (hf_song.h)."""
    from core.music.audio.loops import tuning
    from core.music.custom.make import TUNING
    values, limits = tuning(), settings()["limits"]
    return {"slots": slot_count(), "titleRoom": TITLE_ROOM,
            "limits": [settings()["level_dbfs"], limits["seconds"], limits["loop_seconds"]],
            "tuning": [values[section][name] for section, names in TUNING.items() for name in names]}


# ---- the library ---------------------------------------------------------------------------------------------------


@contextmanager
def _library(state: str) -> Iterator[Library]:
    with tempfile.TemporaryDirectory() as folder:
        library = Library(Path(folder))
        if state:
            library.file.write_text(state, encoding="utf-8")
        yield library


def _state(library: Library) -> str:
    return library.file.read_text(encoding="utf-8")


def _title(text: str) -> str:
    return " ".join(text.split())[:TITLE_ROOM].rstrip()


def names(state: str, font: str, waiting: list[str]) -> dict:
    """`songs`, the library's by slot, with the `name` a game with `font` (names.FONTS) shows; and `waiting`, that name
    for the titles of songs not made yet, "" for one of which nothing is left ("Song" and its slot's number)."""
    with _library(state) as library:
        songs = [{"slot": song.slot, "number": song.number, "title": song.title, "size": song.size,
                  "name": game_name(song.title, song.slot, font)} for song in library.songs()]
    # a name that changes with the slot is the slot's
    made = [(game_name(_title(title), 0, font), game_name(_title(title), 1, font)) for title in waiting]
    return {"songs": songs, "waiting": [first if first == second else "" for first, second in made]}


def add(state: str, song: bytes, title: str, source: str) -> dict:
    """The finished song `song`, in a slot of the library's choice: `ok`, and either the new `state`, the
    song's `number` and its bytes' `crc`, or the `reason` (LibraryError's)."""
    data = bytes(song)
    with _library(state) as library:
        try:
            saved = library.add(data, _title(title), source)
        except LibraryError as error:
            return {"ok": False, "reason": error.reason}
        return {"ok": True, "state": _state(library), "number": saved.number, "crc": zlib.crc32(data)}


def rename(state: str, slot: int, title: str) -> dict:
    with _library(state) as library:
        library.rename(slot, _title(title))
        return {"state": _state(library)}


def remove(state: str, slot: int) -> dict:
    with _library(state) as library:
        library.remove(slot)
        return {"state": _state(library)}


# ---- an earlier zip ------------------------------------------------------------------------------------------------


class _Files:
    """The songs' files the player chose: a zip that holds them, in whatever folder, or the files themselves."""

    def __init__(self, paths: list[Path]):
        self.archive = zipfile.ZipFile(paths[0]) if len(paths) == 1 and zipfile.is_zipfile(paths[0]) else None
        self.comment = self.archive.comment if self.archive else b""
        if self.archive is None:
            self.places = {path.name.lower(): path for path in paths}
            return
        inside = {PurePosixPath(name): name for name in self.archive.namelist()
                  if is_song_file(PurePosixPath(name).name)}
        folder = next((path.parent for path in inside if path.name.lower() == INDEX_NAME), None)
        self.places = {path.name.lower(): name for path, name in inside.items() if path.parent == folder}

    def read(self, name: str) -> bytes | None:
        """The file's bytes; None when it is not there or is damaged."""
        place = self.places.get(name)
        if place is None:
            return None
        try:
            return self.archive.read(place) if self.archive else place.read_bytes()
        except (OSError, RuntimeError, zipfile.BadZipFile, zlib.error):     # (RuntimeError: a password, a method)
            return None


def _said(comment: bytes) -> tuple[dict[int, str], list[dict], int]:
    """What a zip's comment says of its library: the titles by song number, the slots freed, the one freed longest ago
    first, and the next song's number. Nothing for a comment that is not one of ours."""
    try:
        values = json.loads(comment)
        if values["format"] != FORMAT:
            return {}, [], 1
        # (a title's half characters, which only another tool writes, go: no text file holds them)
        return ({int(song["number"]): str(song["title"]).encode("utf-8", "ignore").decode("utf-8")
                 for song in values["songs"]},
                [{"slot": int(entry["slot"]), "when": int(entry["when"])} for entry in values["freed"]],
                int(values["next_number"]))
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
        return {}, [], 1


def open_earlier(paths: list[str], keep: Callable[[int, bytes], None]) -> dict:
    """The library of an earlier zip, or of its files (songs.bin and the songs). Each song keeps its slot and its
    number, and goes to keep(number, bytes). `ok`, and either the `state`, each song's `crcs` by number and how many
    were `lost` (in the index, with no song the game takes), or the `reason`: "none" (no songs.bin there) or "index"
    (one that cannot be read)."""
    from core.music.custom.make import check_song
    files = _Files([Path(path) for path in paths])
    data = files.read(INDEX_NAME)
    if data is None:
        return {"ok": False, "reason": "none"}
    try:
        index = parse_index(data)
    except IndexFormatError:
        return {"ok": False, "reason": "index"}
    numbers = [entry.number for entry in index.values()]
    if len(set(numbers)) != len(numbers) or any(slot >= slot_count() for slot in index):
        return {"ok": False, "reason": "index"}
    titles, freed, following = _said(files.comment)
    songs, crcs = [], {}
    for slot, entry in sorted(index.items()):
        data = files.read(PurePosixPath(slot_file(slot)).name)
        if data is None or len(data) != entry.size or check_song(data):
            continue
        keep(entry.number, data)
        crcs[entry.number] = zlib.crc32(data)
        songs.append({"slot": slot, "number": entry.number, "title": titles.get(entry.number, entry.name),
                      "source": "", "size": entry.size})
    # A new song takes the lowest slot never used, so every slot up to the index's last one had a song once: one that
    # has none now was freed, whatever the comment says (another tool may have written the index since).
    used = {song["slot"] for song in songs}
    order = {entry["slot"]: entry for entry in freed if 0 <= entry["slot"] < slot_count()}
    order |= {slot: {"slot": slot, "when": 0} for slot in range(max(index, default=-1) + 1) if slot not in order}
    state = {"format": FORMAT, "next_number": max([following, *(number + 1 for number in numbers)]), "songs": songs,
             "freed": [entry for slot, entry in order.items() if slot not in used]}
    return {"ok": True, "state": json.dumps(state, ensure_ascii=False), "crcs": crcs, "lost": len(index) - len(songs)}


# ---- the zip -------------------------------------------------------------------------------------------------------


def _comment(state: str) -> bytes:
    """The library's list for the zip's comment, without the names of the files the songs were made from."""
    values = json.loads(state)
    songs = [{**song, "source": ""} for song in values["songs"]]
    comment = b""
    for kept in (songs, []):        # titles full of characters JSON writes in six bytes: the index's names stay
        comment = json.dumps({**values, "songs": kept}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(comment) <= COMMENT_ROOM:
            break
    return comment


def _zip_parts(files: list[tuple[str, int, int, bytes | int]], comment: bytes) -> list[bytes | int]:
    """An uncompressed zip of `files` (name, size, CRC, content) as the pieces it is made of: bytes, and each file's
    content as it came, so the songs, which only the page holds, are never in memory together."""
    parts, central, at = [], b"", 0
    for name, size, crc, content in files:
        info = zipfile.ZipInfo(name, time.localtime()[:6])
        info.file_size = info.compress_size = size
        info.CRC = crc
        local = info.FileHeader(zip64=False)
        # its record: the maker's version, the local header's fields, no comment, disk or attributes, its place
        central += struct.pack("<4sH", b"PK\x01\x02", 20) + local[4:30] + struct.pack("<3H2I", 0, 0, 0, 0, at)
        central += local[30:]
        parts += [local, content]
        at += len(local) + size
    end = struct.pack("<4s4H2IH", b"PK\x05\x06", 0, 0, len(files), len(files), len(central), at, len(comment))
    return [*parts, central + end + comment]


def pack(state: str, font: str, title: str, crcs: dict[int, int]) -> dict:
    """The songs' zip for the mod's folder `title`, with the names made for `font`: its `name` and its `parts`, in
    order: bytes, or the number of the song whose bytes go there."""
    with _library(state) as library:
        songs = library.songs()
    index = build_index({song.slot: IndexEntry(game_name(song.title, song.slot, font), song.size, song.number)
                         for song in songs}, slot_count())
    files = [(f"{title}/romfs/{slot_file(song.slot)}", song.size, crcs[song.number], song.number) for song in songs]
    files.append((f"{title}/romfs/{SONGS_DIR}/{INDEX_NAME}", len(index), zlib.crc32(index), index))
    return {"name": ZIP_NAME, "parts": _zip_parts(files, _comment(state))}


__all__ = ["ZIP_NAME", "add", "names", "open_earlier", "pack", "page_settings", "remove", "rename"]
