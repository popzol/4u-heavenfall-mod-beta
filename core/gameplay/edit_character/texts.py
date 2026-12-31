"""The files of Edit Character and Edit Palico: their messages appended to
the lobby's ItemBox and to CharMake in every archive that holds them, and the list's two rows (rows.py). No game
message is written over: the executable shows ours in the game's place while an edit runs (edit_data.swap).

The message numbers are read from the written files (`message_numbers`): they differ between MH4U and MH4G, whose
CharMake is shorter, and are the same in every language of one game. Curated: core/game/data/curated/
edit_character.json.
"""

import json
from collections.abc import Callable, Iterator, Mapping

from core.game.data.paths import CURATED_DIR
from core.game.files import game_layout
from core.game.files.arc import parse_arc, write_arc
from core.game.files.text.lmd import LMD_TYPE_HASH, Lmd, parse_lmd, write_lmd
from core.gameplay.edit_character.rows import add_edit_rows
from core.interface.hud.build import GameFiles

# The archives that hold each file (the creation loads core_title; the town's box, the arenas' and the results' the
# other three). Every copy gets the same messages at the same numbers, so whichever the game reads says the same. The
# game's copies of CharMake are the same bytes, but for MH4G's English translation, whose core_title differs.
ITEM_BOX_ARCS = ("core_lobby.arc", "core_arena.arc", "core_result.arc")
CHAR_MAKE_ARCS = ("core_title.arc", *ITEM_BOX_ARCS)
# curated part -> (the message folder, the file's stem, its archives)
FILES = {"item_box": ("lobby", "ItemBox", ITEM_BOX_ARCS), "char_make": ("common", "CharMake", CHAR_MAKE_ARCS)}


class EditTextError(ValueError):
    pass


def load_texts(curated: Mapping | None = None) -> Mapping:
    return curated or json.loads((CURATED_DIR / "edit_character.json").read_text(encoding="utf-8"))


def _wanted(curated: Mapping, part: str, lang: str) -> list[str]:
    return [game_layout.pick(values, lang) for values in curated[part].values()]


def _find(lmd: Lmd, wanted: list[str]) -> int | None:
    """Where `wanted` follow each other in `lmd`, from its end (another step may have appended after them)."""
    for first in range(lmd.message_count - len(wanted), -1, -1):
        if all(lmd.message(first + i) == text for i, text in enumerate(wanted)):
            return first
    return None


def _entry(parsed, lang: str, part: str):
    folder, stem, _ = FILES[part]
    name = game_layout.current().message_entry(lang, folder, stem)
    return next((e for e in parsed.entries if e.name == name and e.type_hash == LMD_TYPE_HASH), None)


def with_messages(arc: bytes, arc_name: str, lang: str, curated: Mapping | None = None) -> bytes:
    """`arc` (the archive `arc_name` of `lang`) with our messages appended to the text files it holds (unchanged if
    they are there)."""
    curated = load_texts(curated)
    parsed = parse_arc(arc)
    changed = False
    for part, (_, stem, arcs) in FILES.items():
        if arc_name not in arcs:
            continue
        entry = _entry(parsed, lang, part)
        if entry is None:
            raise EditTextError(f"no {stem}_{lang} in {arc_name}")
        lmd = parse_lmd(entry.data)
        wanted = _wanted(curated, part, lang)
        if _find(lmd, wanted) is None:
            for text in wanted:
                lmd.add_message(text)
            entry.data = write_lmd(lmd)
            changed = True
    return write_arc(parsed) if changed else arc


def row_room(curated: Mapping | None = None) -> int:
    """The characters a row's text pane holds: the longest line of the list in any language."""
    item_box = load_texts(curated)["item_box"]
    return max(len(text) for key in ("row_hunter", "row_palico") for text in item_box[key].values())


def edit_files(rom: GameFiles, files: Mapping[str, bytes] | None = None,
               curated: Mapping | None = None) -> Iterator[tuple[str, bytes]]:
    """(RomFS path, new ARC) of every language's core_title, core_lobby, core_arena and core_result: the messages, and
    the list's rows where the layout is. An ARC already in `files` (an earlier step's) is changed as it is, the others
    start from the game's."""
    files = files or {}
    curated = load_texts(curated)
    room = row_room(curated)
    for lang in game_layout.languages():
        for arc_name in CHAR_MAKE_ARCS:
            path = game_layout.lang_arc(lang, arc_name)
            arc = with_messages(files.get(path) or rom.read(path), arc_name, lang, curated)
            yield path, add_edit_rows(arc, lang, room)


def message_numbers(read: Callable[[str], bytes], curated: Mapping | None = None) -> dict[str, int]:
    """Each curated key's message number, the same in every language and archive: `read(path)` gives a file's bytes
    (the written ARCs falling back to the game's). Call it after `edit_files`."""
    curated = load_texts(curated)
    found: dict[str, set[int]] = {part: set() for part in FILES}
    for lang in game_layout.languages():
        for part, (_, stem, arcs) in FILES.items():
            for arc_name in arcs:
                path = game_layout.lang_arc(lang, arc_name)
                entry = _entry(parse_arc(read(path)), lang, part)
                first = None if entry is None else _find(parse_lmd(entry.data), _wanted(curated, part, lang))
                if first is None:
                    raise EditTextError(f"{path}: {stem}_{lang} lacks Edit Character's messages")
                found[part].add(first)
    numbers = {}
    for part, firsts in found.items():
        if len(firsts) != 1:
            raise EditTextError(f"{FILES[part][1]}: the messages are not at one place in every file: {sorted(firsts)}")
        first = firsts.pop()
        numbers.update({key: first + i for i, key in enumerate(curated[part])})
    return numbers
