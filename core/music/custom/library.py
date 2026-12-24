"""The player's own songs, kept in the program's user folder and copied from there into the mod (docs/music/
custom_songs.md, "The library").

The folder holds `library.json` and one `<number>.mca` per song, its number in six digits. A number is never given to
another song, so a new or a replaced song is a new file. Every file is written under a temporary name and renamed, and
library.json changes after the songs it names are there and before an old one is deleted: a stop at any moment leaves a
library whose songs all exist (at worst with a file it does not name).

A mod's folder may hold songs the library lacks: the web page's, extracted there by hand. They are never deleted:
`take_in` adds them, and an export that cannot refuses. `exported.json`, the CRCs of the indexes the library wrote or
took in, tells them from what an export left there: a song of one of those indexes that the library no longer has was
taken out of the library, and goes.

Each operation reads library.json again and writes it whole. There is no lock across processes and none is needed: one
player works in one window, and of two programs changing it in the same instant the last one's list stays."""

from __future__ import annotations

import filecmp
import json
import os
import shutil
import struct
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from dataclasses import replace as changed
from functools import cache
from pathlib import Path, PurePosixPath

from core.app.edition import edition
from core.music.custom.index import HEADER, IndexEntry, IndexFormatError, build_index, parse_index
from core.music.custom.names import game_name
from core.music.custom.slots import settings, slot_count, slot_file

LIBRARY_FILE = "library.json"
EXPORTED_FILE = "exported.json"
FORMAT = 1
TEMPORARY = ".tmp"
SONGS_DIR = str(PurePosixPath(settings()["index"]).parent)      # in the RomFS: sound/bgm/custom
INDEX_NAME = PurePosixPath(settings()["index"]).name
TOLD = 5            # songs an error names


# Why nothing is copied to a mod's folder: it has other songs in slots the library uses; it has songs and no index that
# names them
COPY_REFUSALS = {"taken": "{folder} holds other songs in the places of yours: {names}",
                 "unnamed": "{folder} holds songs without a list that names them"}


class LibraryError(ValueError):
    """What the library cannot do; `reason` is one of REASONS."""
    REASONS = ("full",          # no slot left
               "song",          # not a file the game takes
               "long", "short",
               "slot",          # no song there
               "damaged",       # library.json cannot be read
               *COPY_REFUSALS)

    def __init__(self, reason: str, text: str):
        if reason not in self.REASONS:
            raise KeyError(reason)
        super().__init__(text)
        self.reason = reason


@dataclass(frozen=True)
class SavedSong:
    """A song of the library."""
    slot: int       # the game's slot: what a playlist or an assignment names
    number: int     # the song's own, never reused; its file's name
    title: str      # as the player typed it (names.game_name makes the game's)
    source: str     # the name of the file it was made from
    size: int       # the .mca's, in bytes


@dataclass(frozen=True)
class _State:
    songs: tuple[SavedSong, ...] = ()               # by slot
    freed: tuple[tuple[int, int], ...] = ()         # (slot, when: seconds since 1970), the one freed longest ago first
    next_number: int = 1


@dataclass(frozen=True)
class _Found:
    """What a mod's folder holds."""
    index: dict[int, IndexEntry]                    # its songs.bin's; {} without one that reads
    ours: bool                                      # the library wrote that index, or took it in
    new: tuple[int, ...] = ()                       # the slots of the songs the library lacks


def _rename(source: Path, target: Path) -> None:
    try:
        os.replace(source, target)
    except PermissionError:     # Windows, while another program holds the file a moment (B384)
        from core.install.deploy import FOLDER_MOVE_WAIT, retrying
        retrying(lambda: os.replace(source, target), seconds=FOLDER_MOVE_WAIT)


def _write(target: Path, fill: Callable) -> None:
    """`target` whole or not at all: `fill(file)` writes a temporary file beside it, which then takes its name."""
    temporary = target.with_name(target.name + TEMPORARY)
    with open(temporary, "wb") as file:
        fill(file)
        file.flush()
        os.fsync(file.fileno())
    _rename(temporary, target)


def _same(one: Path, other: Path) -> bool:
    return one.is_file() and other.is_file() and filecmp.cmp(one, other, shallow=False)


def _whole_characters(text: str) -> str:
    """`text` without the halves of characters cut in two (a lone UTF-16 surrogate), which UTF-8 cannot hold."""
    return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "ignore")


def _title(text: str) -> str:
    return _whole_characters(text).strip()


def _slot_name(slot: int) -> str:
    return PurePosixPath(slot_file(slot)).name


@cache
def _exported_names(slots: int) -> frozenset[str]:
    names = {INDEX_NAME, *(_slot_name(slot) for slot in range(slots))}
    return frozenset(names | {name + TEMPORARY for name in names})


def is_song_file(name: str) -> bool:
    """Whether a file of a mod's SONGS_DIR is one an export writes: a slot's song, the index, or either one's temporary
    file of an export that stopped."""
    return name.lower() in _exported_names(slot_count())


def default_folder() -> Path:
    """The program's own library: `songs` in its user folder (HEAVENFALL_SONGS names another, as the tests do)."""
    return Path(os.environ.get("HEAVENFALL_SONGS") or edition().home / "songs")


@dataclass(frozen=True)
class Library:
    """The songs in `folder` (default: the program's own); nothing is made until the first song."""
    folder: Path = field(default_factory=default_folder)

    @property
    def file(self) -> Path:
        return Path(self.folder) / LIBRARY_FILE

    def exists(self) -> bool:
        """Whether the player ever added a song here."""
        return self.file.is_file()

    def songs(self) -> list[SavedSong]:
        """The songs, by slot."""
        return list(self._read().songs)

    def path(self, song: SavedSong) -> Path:
        """The song's .mca."""
        return Path(self.folder) / f"{song.number:06d}.mca"

    def add(self, data: bytes, title: str, source: str = "") -> SavedSong:
        """Keep the finished song `data` (make.make_song's) under `title`, in a slot that was never used; when none is
        left, in the one freed longest ago. LibraryError: "full", "song", "long", "short"."""
        state = self._read()
        self._check(data)
        used = {song.slot for song in state.songs}
        freed = [slot for slot, _ in state.freed]
        slot = next((n for n in range(slot_count()) if n not in used and n not in freed), None)
        if slot is None:
            if not freed:
                raise LibraryError("full", f"the library is full: {slot_count()} songs at most")
            slot = freed[0]
        song = SavedSong(slot, state.next_number, _title(title), _whole_characters(source), len(data))
        self._keep(song, data)
        self._save(_State((*state.songs, song), tuple(f for f in state.freed if f[0] != slot), song.number + 1))
        return song

    def replace(self, slot: int, data: bytes, title: str | None = None, source: str = "") -> SavedSong:
        """Another song in the same slot, on purpose: every playlist and assignment that names the slot plays it.
        `title`: None keeps the one there."""
        state = self._read()
        old = self._song(state, slot)
        self._check(data)
        song = SavedSong(slot, state.next_number, old.title if title is None else _title(title),
                         _whole_characters(source), len(data))
        self._keep(song, data)
        self._save(_State((*(s for s in state.songs if s != old), song), state.freed, song.number + 1))
        self.path(old).unlink(missing_ok=True)
        return song

    def rename(self, slot: int, title: str) -> SavedSong:
        """Another title; the song and its slot stay."""
        state = self._read()
        old = self._song(state, slot)
        song = changed(old, title=_title(title))
        self._save(changed(state, songs=(*(s for s in state.songs if s != old), song)))
        return song

    def remove(self, slot: int) -> SavedSong:
        """Take a song out. Its slot is the last one a new song gets: a playlist of the game may still name it."""
        state = self._read()
        old = self._song(state, slot)
        self._save(changed(state, songs=tuple(s for s in state.songs if s != old),
                           freed=(*state.freed, (slot, int(time.time())))))
        self.path(old).unlink(missing_ok=True)
        return old

    # ---- a mod's folder ------------------------------------------------------------------------------------------

    def take_in(self, folder: str | Path) -> list[SavedSong]:
        """Add the songs of `folder`, a mod's SONGS_DIR, that the library lacks, each in its slot and with its name
        there; a song whose own file is gone gets it back. Returns the songs added; nothing in `folder` changes. All of
        them or none: LibraryError "taken" when the library has another song in one of their slots, "unnamed" for songs
        with no index that names them."""
        state, folder = self._read(), Path(folder)
        return self._take(state, folder, self._look(state, folder))

    def holds(self, folder: str | Path) -> bool:
        """Whether nothing is lost with the songs of `folder`, a mod's SONGS_DIR: the library has each one, or had it
        until the player took it out."""
        try:
            state = self._read()
            found = self._look(state, Path(folder))
        except (OSError, LibraryError):
            return False
        return self.exists() and not found.new and all(self._whole(song) for song in state.songs
                                                       if song.slot in found.index)

    def export(self, folder: str | Path, font: str) -> list[SavedSong]:
        """Write the library into `folder`, a mod's SONGS_DIR: each used slot's song, then the index, with the names
        made for `font` (names.FONTS); then the files of the slots no longer used go. Nothing else there is touched.
        The songs there that the library lacks are taken in first (`take_in`, whose refusals leave `folder` as it was).

        A song already there is not written again. Under an index of the library's that gives the slot the song's
        number and size, the file's size tells: files change before the index and no number is given twice, so after a
        stop no other song passes for it. Under any other index the files are compared.

        Returns the songs left out because their file is gone."""
        folder, state = Path(folder), self._read()
        found = self._look(state, folder)
        self._take(state, folder, found)
        songs = self._read().songs
        missing = [song for song in songs if not self._whole(song)]
        kept = [song for song in songs if song not in missing]
        index = build_index({song.slot: IndexEntry(game_name(song.title, song.slot, font), song.size, song.number)
                             for song in kept}, slot_count())
        folder.mkdir(parents=True, exist_ok=True)
        if not (folder / INDEX_NAME).is_file():     # what a stop leaves here is then under an index of the library's
            self._write_index(folder, build_index({}, slot_count()))
        names = {INDEX_NAME}
        for song in kept:
            source, target, entry = self.path(song), folder / _slot_name(song.slot), found.index.get(song.slot)
            names.add(target.name)
            if found.ours and entry and (entry.number, entry.size) == (song.number, song.size):
                current = target.is_file() and target.stat().st_size == song.size
            else:
                current = _same(source, target)
            if not current:
                with open(source, "rb") as data:
                    _write(target, lambda file, data=data: shutil.copyfileobj(data, file, 1 << 20))
        self._write_index(folder, index)
        for path in list(folder.iterdir()):
            if is_song_file(path.name) and path.name.lower() not in names and path.is_file():
                path.unlink()
        return missing

    def _look(self, state: _State, folder: Path) -> _Found:
        """A mod's folder against the library. A song there is what its index names with a file the game takes: a file
        the index does not name is one another tool took out of it. LibraryError: "taken", "unnamed"."""
        here = {song.slot: song for song in state.songs}
        try:
            data = (folder / INDEX_NAME).read_bytes()
            index = {slot: entry for slot, entry in parse_index(data).items() if slot < slot_count()}
        except (FileNotFoundError, NotADirectoryError, IndexFormatError):
            for slot in range(slot_count()):
                file = folder / _slot_name(slot)
                if file.is_file() and not (slot in here and _same(self.path(here[slot]), file)):
                    raise LibraryError("unnamed", COPY_REFUSALS["unnamed"].format(folder=folder)) from None
            return _Found({}, False)
        if self._crc(data) in self._exported():
            return _Found(index, True)
        new, taken = [], []
        for slot, entry in sorted(index.items()):
            file, song = folder / _slot_name(slot), here.get(slot)
            if song and (_same(self.path(song), file) or self._lost(song, entry)) or not self._playable(file, entry):
                continue
            (taken if song else new).append(slot)
        if taken:
            names = [index[slot].name for slot in taken[:TOLD]] + ["..."] * (len(taken) > TOLD)
            raise LibraryError("taken", COPY_REFUSALS["taken"].format(folder=folder, names=", ".join(names)))
        return _Found(index, False, tuple(new))

    def _take(self, state: _State, folder: Path, found: _Found) -> list[SavedSong]:
        for song in state.songs:
            entry, file = found.index.get(song.slot), folder / _slot_name(song.slot)
            if entry and self._lost(song, entry) and self._playable(file, entry):
                self._keep(song, file.read_bytes())
        added: list[SavedSong] = []
        following = max([state.next_number, *(found.index[slot].number + 1 for slot in found.new)])
        for slot in found.new:
            entry, file = found.index[slot], folder / _slot_name(slot)
            song = SavedSong(slot, entry.number, _title(entry.name), "", entry.size)
            # its number stays, unless a song of the library has or had it (a file no list names may be this very song)
            if any(song.number == other.number for other in (*state.songs, *added)) or \
                    song.number < state.next_number and not _same(self.path(song), file):
                song, following = changed(song, number=following), following + 1
            self._keep(song, file.read_bytes())
            added.append(song)
        if added:
            # a slot without a song below the index's last one had one that another tool took out, nobody knows when
            used, freed = {song.slot for song in (*state.songs, *added)}, dict(state.freed)
            freed = {slot: 0 for slot in range(max(found.index)) if slot not in freed} | freed
            self._save(_State((*state.songs, *added), tuple(f for f in freed.items() if f[0] not in used), following))
            self._remember((folder / INDEX_NAME).read_bytes())
        return added

    def _lost(self, song: SavedSong, entry: IndexEntry) -> bool:
        """Whether `entry`, of the song's slot, is that song, whose file the library no longer has."""
        return (entry.number, entry.size) == (song.number, song.size) and not self._whole(song)

    @staticmethod
    def _playable(file: Path, entry: IndexEntry) -> bool:
        from core.music.custom.make import check_song
        return file.is_file() and file.stat().st_size == entry.size and not check_song(file.read_bytes())

    @staticmethod
    def _crc(index: bytes) -> int:
        return HEADER.unpack_from(index)[-1]

    def _exported(self) -> list[int]:
        """The CRCs of the indexes the library wrote or took in; none while there is no list."""
        if not self.exists():
            return []
        try:
            values = json.loads((Path(self.folder) / EXPORTED_FILE).read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return []
        return values if isinstance(values, list) else []

    def _remember(self, index: bytes) -> None:
        crc, known = self._crc(index), self._exported()
        if self.exists() and crc not in known:
            text = json.dumps([*known, crc])
            _write(Path(self.folder) / EXPORTED_FILE, lambda file: file.write(text.encode("utf-8")))

    def _write_index(self, folder: Path, index: bytes) -> None:
        self._remember(index)       # first: a stop between the two leaves no index of ours that looks foreign
        _write(folder / INDEX_NAME, lambda file: file.write(index))

    # ---- the files -----------------------------------------------------------------------------------------------

    def _whole(self, song: SavedSong) -> bool:
        path = self.path(song)
        return path.is_file() and path.stat().st_size == song.size

    @staticmethod
    def _song(state: _State, slot: int) -> SavedSong:
        for song in state.songs:
            if song.slot == slot:
                return song
        raise LibraryError("slot", f"no song in slot {slot}")

    @staticmethod
    def _check(data: bytes) -> None:
        """The game's own check of the finished file, and the limits the player is told."""
        from core.music.custom.make import check_song
        if faults := check_song(data):
            raise LibraryError("song", f"not a song the game takes: {'; '.join(faults)}")
        rate, start, end = struct.unpack_from("<3I", data, 0x10)        # the MADP header's, which check_song read
        limits = settings()["limits"]
        if end > limits["seconds"] * rate:
            raise LibraryError("long", f"the song lasts {end / rate:.0f} s; at most {limits['seconds']} are allowed")
        if end - start < limits["loop_seconds"] * rate - 1:             # (- 1: make_song rounds the loop's length)
            raise LibraryError("short", f"the loop lasts {(end - start) / rate:.1f} s; at least "
                                        f"{limits['loop_seconds']} are needed")

    def _keep(self, song: SavedSong, data: bytes) -> None:
        Path(self.folder).mkdir(parents=True, exist_ok=True)
        _write(self.path(song), lambda file: file.write(data))

    def _read(self) -> _State:
        try:
            values = json.loads(self.file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            # no list: a song's file that was left behind keeps its number
            numbers = [int(path.stem) for path in Path(self.folder).glob("*.mca") if path.stem.isdecimal()]
            return _State(next_number=max(numbers, default=0) + 1)
        except ValueError as error:
            raise LibraryError("damaged", f"{self.file} cannot be read: {error}") from None
        try:
            if values["format"] != FORMAT:
                raise ValueError(f"format {values['format']}, not {FORMAT}: another version of the program made it")
            songs = tuple(sorted((SavedSong(**song) for song in values["songs"]), key=lambda song: song.slot))
            freed = tuple((entry["slot"], entry["when"]) for entry in values["freed"])
            slots = [song.slot for song in songs] + [slot for slot, _ in freed]
            if len(set(slots)) != len(slots) or not all(0 <= slot < slot_count() for slot in slots):
                raise ValueError("a slot named twice or out of range")
            return _State(songs, freed, int(values["next_number"]))
        except (KeyError, TypeError, ValueError) as error:
            raise LibraryError("damaged", f"{self.file} cannot be read: {error}") from None

    def _save(self, state: _State) -> None:
        values = {"format": FORMAT, "next_number": state.next_number,
                  "songs": [asdict(song) for song in sorted(state.songs, key=lambda song: song.slot)],
                  "freed": [{"slot": slot, "when": when} for slot, when in state.freed]}
        text = json.dumps(values, indent=1, ensure_ascii=False) + "\n"
        if not self.exists():       # a new list knows none of the indexes an earlier one wrote
            (Path(self.folder) / EXPORTED_FILE).unlink(missing_ok=True)
        _write(self.file, lambda file: file.write(text.encode("utf-8")))


__all__ = ["COPY_REFUSALS", "EXPORTED_FILE", "INDEX_NAME", "LIBRARY_FILE", "SONGS_DIR", "Library", "LibraryError",
           "SavedSong", "default_folder", "is_song_file"]
