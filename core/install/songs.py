"""The player's songs in an installed mod: copied from the library
after an install, never in its plan or its marker, and only where the mod is a folder of files on this PC."""

from __future__ import annotations

import os
from pathlib import Path

from core.game.executable import titles
from core.music.custom.library import SONGS_DIR, Library, is_song_file
from core.music.custom.names import EUR, JPN

SONGS_ROMFS = f"romfs/{SONGS_DIR}"      # in a mod folder
# Why the songs of an install are not the library's, beside the library's own refusals (library.COPY_REFUSALS)
PROBLEMS = {"outside": "{folder} leads outside {mod}", "gone": "the files of these songs are gone: {titles}"}


def is_song(rel: str) -> bool:
    """Whether `rel`, a path in a mod folder (POSIX), is a file the songs' export writes."""
    folder, _, name = rel.rpartition("/")
    return folder.lower() == SONGS_ROMFS.lower() and is_song_file(name)


def font_of(title: str) -> str:
    """The font (names.FONTS) of the game of a mod's title."""
    return JPN if titles.mh4u_region(title) == titles.JPN else EUR


def _inside(mod: Path) -> bool:
    """Whether the songs' folder is the mod's own, not a link to somewhere else."""
    return (mod / SONGS_ROMFS).resolve().is_relative_to(mod.resolve())


def song_files(mod: Path) -> list[str]:
    """The songs' files in the mod folder `mod`, relative to it."""
    folder = Path(mod) / SONGS_ROMFS
    if not folder.is_dir() or not _inside(Path(mod)):
        return []
    return sorted(f"{SONGS_ROMFS}/{entry.name}" for entry in os.scandir(folder)
                  if entry.is_file() and is_song_file(entry.name))


def take_in_songs(mod: Path, library: Library) -> int:
    """Add to the library the songs of the mod folder `mod` that it lacks (Library.take_in, whose refusals it raises):
    how many."""
    return len(library.take_in(Path(mod) / SONGS_ROMFS)) if song_files(mod) else 0


def songs_to_remove(mod: Path, library: Library | None = None) -> list[str]:
    """The songs' files that may go with the mod in `mod`: all of them, or none when the library (default: the
    program's) lacks one of the songs."""
    files = song_files(mod)
    return files if files and (library or Library()).holds(Path(mod) / SONGS_ROMFS) else []


def export_songs(mod: Path, font: str, library: Library | None = None) -> str | None:
    """Bring the songs of the mod folder `mod` to the library's (default: the program's). Songs already there stay when
    the player never added one to the library; else those it lacks join it, or nothing is changed (Library.export). A
    library or a disk that fails raises nothing, since the mod itself is in place: the reason comes back, None when all
    went well."""
    mod, library = Path(mod), library or Library()
    try:
        if not library.exists() or not (library.songs() or song_files(mod)):
            return None
        if not _inside(mod):
            return PROBLEMS["outside"].format(folder=mod / SONGS_ROMFS, mod=mod)
        missing = library.export(mod / SONGS_ROMFS, font)
    except (OSError, ValueError) as error:
        return str(error)
    return PROBLEMS["gone"].format(titles=", ".join(song.title for song in missing)) if missing else None
