"""What the Songs page does with the player's own songs, without widgets: an audio or
video file read and made into a song, the library changed, and the songs copied to the installs the program knows. A
refusal is a `Refused`, said in the player's language by `Refused.text`. The work runs in a Task: it needs numpy and
PySide6's decoder, imported when it starts."""

from __future__ import annotations

import os
import struct
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

from core.gui.i18n import T
from core.music.custom.library import Library, LibraryError, SavedSong
from core.music.custom.make import AUTO, GIVEN, WHOLE, SongError
from core.music.custom.names import EUR, JPN, NO_NAME, game_name
from core.music.custom.slots import settings, slot_count

# numpy's OpenBLAS reserves a buffer per logical processor when it is imported (hundreds of MB on a large CPU), and
# nothing here uses it for more than small products
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

LOOP_WINDOW = "window"      # a way of adding, beside make.AUTO and make.WHOLE: the loop window, then make.GIVEN
WAYS = (LOOP_WINDOW, AUTO, WHOLE)

# Why a song was refused, by the reason of SongError and LibraryError, and the page's own "read" and "disk"; a copy's
# reasons (library.COPY_REFUSALS, install/songs.py PROBLEMS) are texts of strings.INSTALL_ERRORS
REFUSALS = {
    "read": T("No se puede leer el audio de este archivo.", "This file's audio cannot be read."),
    "silent": T("El archivo no tiene sonido.", "The file has no sound."),
    "long": T("Hasta el final del bucle, la canción dura más de {minutes} minutos, el máximo.",
              "Up to the end of its loop, the song is longer than {minutes} minutes, the most allowed."),
    "short": T("El bucle dura menos de {loop} segundos, el mínimo.",
               "The loop is shorter than {loop} seconds, the least allowed."),
    "loop": T("Ese bucle se sale de la canción.", "That loop is outside the song."),
    "full": T("Ya tienes {slots} canciones, el máximo. Cambia o quita alguna para añadir otra.",
              "You already have {slots} songs, the most allowed. Replace or remove one to add another."),
    "song": T("La canción que ha salido de este archivo no vale para el juego.",
              "The song made from this file is not one the game can play."),
    "slot": T("Esa canción ya no está en la lista.", "That song is no longer in the list."),
    "damaged": T("No se puede leer la lista de tus canciones ({file}). Si la borras, la lista empieza de nuevo con "
                 "las canciones que tenga tu mod.",
                 "The list of your songs cannot be read ({file}). If you delete it, the list starts again with the "
                 "songs your mod has."),
    "disk": T("No se ha podido escribir en el disco: {detail}", "The disk could not be written: {detail}"),
}


class Refused(Exception):
    """What the player asked cannot be done: `reason` is a key of REFUSALS."""

    def __init__(self, reason: str, detail: str = "", file: Path | None = None):
        super().__init__(reason)
        self.reason, self.detail, self.file = reason, detail, file

    def text(self, language: str) -> str:
        limits = settings()["limits"]
        return REFUSALS[self.reason].format(language, minutes=f"{limits['seconds'] / 60:g}", slots=slot_count(),
                                            loop=f"{limits['loop_seconds']:g}", detail=self.detail, file=self.file)


class Cancelled(Exception):
    """The player stopped the work before the library changed."""


@dataclass(frozen=True)
class Row:
    """A song as the page lists it."""
    song: SavedSong
    seconds: float | None       # None: its file is gone
    shown: str                  # its name in the game


@dataclass
class Change:
    """The library after a change, and what became of the copies."""
    song: SavedSong
    fell_back: bool = False     # no loop was found: the whole song repeats
    taken: int = 0              # the songs the installs had and the library did not, now in it
    copied: int = 0             # the installs that hold the songs now
    silent: list[Path] = field(default_factory=list)        # those of them without the Jukebox, which plays none
    failures: list[tuple[Path, str]] = field(default_factory=list)      # (the install, why its songs were not copied)


def _asked(library: Library, operation: Callable):
    """`operation()` on the library, its refusals as `Refused`."""
    try:
        return operation()
    except LibraryError as error:
        raise Refused(error.reason, str(error), library.file) from error
    except OSError as error:
        raise Refused("disk", str(error), library.file) from error


# ---- the list ------------------------------------------------------------

def song_seconds(path: Path) -> float | None:
    """How long a `.mca` of the library lasts, from its header; None without the file."""
    try:
        with open(path, "rb") as file:
            rate, _start, end = struct.unpack_from("<3I", file.read(0x1C), 0x10)
        return end / rate
    except (OSError, struct.error, ZeroDivisionError):
        return None


def listing(library: Library, font: str) -> list[Row]:
    """The library's songs, by slot, named as a game with `font` (names.FONTS) shows them. Refused: "damaged"."""
    return [Row(song, song_seconds(library.path(song)), game_name(song.title, song.slot, font))
            for song in _asked(library, library.songs)]


def check_room(library: Library) -> None:
    """Refused ("full", "damaged") when no song can be added."""
    if len(_asked(library, library.songs)) >= slot_count():
        raise Refused("full")


def shown_name(title: str, font: str) -> str | None:
    """`title` as a game with `font` shows it; None when its font draws none of it (the game then says "Song" and the
    slot's number)."""
    name = game_name(title, -1, font)
    return None if name == NO_NAME.format(0) else name


def font_for(mh4g: bool) -> str:
    return JPN if mh4g else EUR


# ---- a file into a song ------------------------------------------------------------

def read_limit() -> float:
    """How many seconds of a file are read: twice the longest song. A loop that ends within a song's length needs no
    later audio than its own length again to be found, and a film's hours of sound would fill the memory."""
    return 2 * settings()["limits"]["seconds"]


def read(path: Path, progress: Callable[[int, int], None], cancelled: Callable[[], bool]):
    """(one or two rows of samples, their rate) of an audio or video file."""
    from core.music.audio.media import ReadingStopped, read_audio
    try:
        pcm, rate, _ = read_audio(path, max_seconds=read_limit(), progress=progress, stopped=cancelled)
    except ReadingStopped:
        raise Cancelled from None
    except Exception as error:      # noqa: BLE001 - a broken file fails in the decoder's own ways
        raise Refused("read", str(error)) from error
    return pcm[:2], rate


def make(pcm, rate: int, way: str, loop: tuple[int, int] | None = None):
    """make.Song of the samples, at the program's level and within its limits; `way`: make.AUTO, WHOLE or GIVEN."""
    from core.music.custom.make import make_song
    limits = settings()["limits"]
    try:
        return make_song(pcm, rate, way, loop, level=settings()["level_dbfs"], max_seconds=limits["seconds"],
                         min_loop_seconds=limits["loop_seconds"])
    except SongError as error:
        raise Refused(error.reason, str(error)) from error


def keep(library: Library, made, title: str, source: str, slot: int | None) -> Change:
    """`made` (make.Song) into the library: a new song, or another one in `slot`."""
    song = _asked(library, lambda: library.add(made.data, title, source) if slot is None
                  else library.replace(slot, made.data, title, source))
    return Change(song, made.fell_back)


def rename(library: Library, slot: int, title: str) -> Change:
    return Change(_asked(library, lambda: library.rename(slot, title)))


def remove(library: Library, slot: int) -> Change:
    return Change(_asked(library, lambda: library.remove(slot)))


# ---- the installs ------------------------------------------------------------

def mod_folders(target: str, emulators: list) -> list[Path]:
    """The mod folders that may hold our mod: those of the emulator chosen (`target`, "auto": none chosen) and of every
    one found, for each game."""
    from core.install.luma import mod_titles
    from core.install.targets import mods_folder_for
    folders: dict[Path, None] = {}
    for title in mod_titles():
        if target and target != "auto":
            folders[mods_folder_for(target, title).resolve()] = None
        folders.update({Path(emulator.mods_dir(title)).resolve(): None for emulator in emulators})
    return list(folders)


def installs(target: str, port: str, emulators: list) -> list[tuple[Path, ModuleType]]:
    """Every install of ours the program knows, the emulators' mod folders and the PC port, with the module that takes
    its songs in, copies them and knows whether it has the Jukebox."""
    from core.install import deploy, pc_port
    found = [(folder, deploy) for folder in mod_folders(target, emulators) if deploy.read_marker(folder) is not None]
    return [*found, (Path(port), pc_port)] if port and pc_port.has_program(port) else found


def take_in(library: Library, places: list[tuple[Path, ModuleType]]) -> int:
    """The songs the installs have and the library lacks (the web page's, extracted there) into it, before a change: a
    new song then takes another slot. How many. An install whose songs cannot join says why when it is copied to."""
    taken = 0
    for folder, module in places:
        try:
            taken += module.take_songs(folder, library)
        except (OSError, ValueError):       # (LibraryError and UnsafeTarget are ValueErrors)
            continue
    return taken


def copy_everywhere(change: Change, library: Library, places: list[tuple[Path, ModuleType]]) -> Change:
    """The library's songs into the `installs`."""
    for folder, module in places:
        try:
            reason = module.copy_songs(folder, library)
        except (OSError, ValueError) as error:
            reason = str(error)
        if reason:
            change.failures.append((folder, reason))
            continue
        change.copied += 1
        if not module.has_jukebox(folder):
            change.silent.append(folder)
    return change


__all__ = ["AUTO", "GIVEN", "LOOP_WINDOW", "REFUSALS", "WAYS", "WHOLE", "Cancelled", "Change", "Refused", "Row",
           "check_room", "copy_everywhere", "font_for", "installs", "keep", "listing", "make", "mod_folders", "read",
           "read_limit", "remove", "rename", "shown_name", "song_seconds", "take_in"]
