"""The name the game shows for a song of the player's: only characters the
title's font draws, cut to a row's width and to the index's room.

The fonts' characters are data, core/game/data/generated/song_fonts.json (tools/build/build_song_fonts.py): inclusive
ranges of code points for "eur" (the European and American games, one font in every language) and "jpn" (MH4G)."""

from __future__ import annotations

import json
import unicodedata
from functools import cache
from pathlib import Path, PurePath

from core.game.data.paths import GENERATED_DIR
from core.music.custom.slots import settings

FONTS_FILE = GENERATED_DIR / "song_fonts.json"
FONTS = EUR, JPN = "eur", "jpn"
NO_NAME = "Song {}"         # a title of which nothing is left: the slot's number, from 1
# What stands for a character a font lacks and Unicode does not take apart (NFKD)
PLAIN = {"ß": "ss", "ẞ": "SS", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D",
         "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th", "ł": "l", "Ł": "L", "ı": "i",
         "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'", "`": "'", "´": "'",
         "“": '"', "”": '"', "„": '"', "‟": '"', "″": '"', "«": '"', "»": '"', "‹": "'", "›": "'",
         "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-",
         "•": "-", "·": "-", "×": "x", "÷": "/", "⁄": "/"}


def title_of_file(name: str | PurePath) -> str:
    """The title a file gives its song: its name without the folder and the extension."""
    return PurePath(name).stem


def ranges_of(codes) -> list[list[int]]:
    """Code points as inclusive [first, last] ranges, in order (song_fonts.json's shape)."""
    out: list[list[int]] = []
    for code in sorted(set(codes)):
        if out and code == out[-1][1] + 1:
            out[-1][1] = code
        else:
            out.append([code, code])
    return out


@cache
def drawn(font: str, path: Path = FONTS_FILE) -> frozenset[str]:
    """The characters the title's font draws. `font`: one of FONTS."""
    ranges = json.loads(path.read_text(encoding="utf-8"))[font]
    return frozenset(chr(code) for first, last in ranges for code in range(first, last + 1))


def _plain(char: str, have: frozenset[str]) -> str:
    """What the font draws in place of a character it lacks ("" for nothing)."""
    pieces = PLAIN.get(char) or "".join(c for c in unicodedata.normalize("NFKD", char) if not unicodedata.combining(c))
    return "".join(piece if piece in have else "".join(c for c in PLAIN.get(piece, "") if c in have)
                   for piece in pieces)


def game_name(title: str, slot: int, font: str) -> str:
    """The name of slot `slot`'s song `title` in a game with `font`: NFC; a character the font draws stays, another one
    loses its accents or gives way to plain punctuation, or goes; spaces are joined; a name wider than a row, then one
    longer than the index's room, ends in the menu's cut ("..."). "Song N" when nothing is left."""
    from core.music.jukebox.texts import cut_to, load_menu
    have = drawn(font)
    kept = "".join(c if c in have or c.isspace() else _plain(c, have) for c in unicodedata.normalize("NFC", title))
    name = " ".join(kept.split())
    if not name:
        return NO_NAME.format(slot + 1)
    limits, menu = settings()["limits"], load_menu()
    cut = menu["cut"]
    name = cut_to(name, {"px": limits["name_px"], "font": menu["widths"]["row"]["font"]}, cut)
    if len(name) > limits["name_units"]:        # (every character a font draws is one UTF-16 unit)
        name = name[:limits["name_units"] - len(cut)].rstrip() + cut
    return name


__all__ = ["EUR", "FONTS", "FONTS_FILE", "JPN", "NO_NAME", "PLAIN", "drawn", "game_name", "ranges_of",
           "title_of_file"]
