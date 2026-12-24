"""The names of the rows of the Jukebox's Battle lists: the hunting maps' and the
large monsters', in every language of the game.

A row's name is the game's own message (build.Row: `emName` or `mapName` of core_common.arc) unless
curated/battle_names.json has one: the game gives one name to several of them (three monsters are "Deviljho", two maps
"Great Sea"), and no two rows of a list may read the same. Shared with Heavenfall Beta."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from functools import cache

from core.game.data.paths import CURATED_DIR
from core.game.files import game_layout
from core.music.jukebox.catalogue import COMMON_ARC, CatalogueError

NAMES_FILE = CURATED_DIR / "battle_names.json"
LISTS = {"mapName": "maps", "emName": "monsters"}       # a row's message file -> its table in the names file
NOT_YET = "?"


@cache
def curated_names() -> Mapping:
    """curated/battle_names.json."""
    return json.loads(NAMES_FILE.read_text(encoding="utf-8"))


def row_names(rows: Sequence, messages: Callable[[str, str, int], Mapping[str, str]], *,
              planned: bool = False) -> list[dict[str, str]]:
    """Each row's name by language. `rows`: build.Row (`id`, `file`, `message`); `messages`:
    catalogue.message_reader's function; `planned`: the numbers alone are wanted, before the ports' and the new maps'
    names are written, so a message that is not there yet is NOT_YET (else it is refused)."""
    out = []
    for row in rows:
        ours = curated_names()[LISTS[row.file]].get(str(row.id))
        if ours is not None:
            out.append({lang: game_layout.pick(ours, lang) for lang in game_layout.languages()})
            continue
        try:
            out.append(dict(messages(COMMON_ARC.removesuffix(".arc"), row.file, row.message)))
        except CatalogueError:
            if not planned:
                raise
            out.append(dict.fromkeys(game_layout.languages(), NOT_YET))
    return out


__all__ = ["LISTS", "NAMES_FILE", "NOT_YET", "curated_names", "row_names"]
