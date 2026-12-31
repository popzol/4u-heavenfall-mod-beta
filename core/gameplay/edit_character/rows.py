"""The lines Edit Character and Edit Palico of Change Appearance's list:
two rows at the end of ui406_subwaku03, under the game's five and under Remove Layered Gear when the mod has it.
layered.box_row adds that row; it and this step give the same places in either order."""

from core.equipment.layered.box_row import (
    CHOICES_GROUP, CHOICES_LAST, EDIT_ROWS, LAYOUT, REMOVE_ROW, add_choice_rows,
)
from core.game.files import game_layout
from core.game.files.arc import parse_arc, write_arc
from core.game.files.gui.lyt import LYT_TYPE_HASH, name_hash, parse_lyt

LIST_GROUP = name_hash(CHOICES_GROUP)
ROW_TEXTS = tuple(name_hash(row[2]) for row in EDIT_ROWS)    # the panes edit_box.c writes the lines' text in


def add_edit_row_panes(data: bytes, room: int) -> bytes:
    """A ui406 layout with the two rows (unchanged if it has them). `room`: the characters a row's text holds."""
    layout = parse_lyt(data)
    names = {pane.name for pane in layout.panes}
    if EDIT_ROWS[0][2] in names:
        return bytes(data)
    add_choice_rows(layout, EDIT_ROWS, REMOVE_ROW if REMOVE_ROW[2] in names else CHOICES_LAST, room)
    return bytes(layout.data)


def add_edit_rows(arc: bytes, lang: str, room: int) -> bytes:
    """`arc` with the two rows in its ui406 of `lang` (unchanged if it has no such layout)."""
    parsed = parse_arc(arc)
    name = game_layout.entry(lang, LAYOUT)
    entry = next((e for e in parsed.entries if e.name == name and e.type_hash == LYT_TYPE_HASH), None)
    if entry is None:
        return arc
    entry.data = add_edit_row_panes(entry.data, room)
    return write_arc(parsed)
