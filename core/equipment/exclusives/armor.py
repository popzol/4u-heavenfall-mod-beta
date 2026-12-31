"""Gender pairs and the default dyes used when the Smithy creates a piece."""

from core.equipment.exclusives.other_game import OtherGame
from core.equipment.exclusives.pieces import Piece, pieces_for
from core.equipment.tables.layout import COLOUR, COLOURS, FLAGS, SORT_KEY, UNISEX
from core.equipment.tables.records import Armor
from core.game.executable.canonical import BASE

DYE_TABLE = 0xF57750


def _palette(game: OtherGame) -> list[tuple[int, int, int]]:
    version = game.player.version
    start = version.to_version(DYE_TABLE) - BASE
    table = version.table_at(DYE_TABLE)
    size = table.size if table else COLOURS * 3
    return [tuple(game.player.original[i:i + 3]) for i in range(start, start + size, 3)]


def _pair(p: Piece, base: OtherGame, other: OtherGame) -> tuple[Armor, Armor]:
    """The record to keep, then the one supplying the missing model and gender."""
    keep = base if p.suit else other
    first = p.new_id if p.suit else p.source
    second = p.home_ids[-1]
    a = keep.tables.armor[p.part][first]
    b = other.tables.armor[p.part][second]

    def recipe(game, number):
        return [r.data[:2] + r.data[4:] for r in game.tables.armor_recipes
                if r["equipment_type"] == p.equipment_type and r["equipment_id"] == number]

    if (a.data[FLAGS] ^ b.data[FLAGS]) != UNISEX or (a.data[FLAGS] & UNISEX) not in (1, 2):
        raise ValueError(f"{p.key}: not complementary genders")
    if any(x != y for i, (x, y) in enumerate(zip(a.data, b.data))
           if i > FLAGS and i not in (COLOUR, SORT_KEY, SORT_KEY + 1)):
        raise ValueError(f"{p.key}: armor stats differ")
    if recipe(keep, first) != recipe(other, second):
        raise ValueError(f"{p.key}: recipes differ")
    return a, b


def armor_record(p: Piece, base: OtherGame, other: OtherGame) -> bytes:
    if p.suit or len(p.home_ids) == 2:
        keep, added = _pair(p, base, other)
        record = Armor(0, keep.data)
        field = "model_f" if added.data[FLAGS] & 2 else "model_m"
        if record[field] or not added[field]:
            raise ValueError(f"{p.key}: unexpected {field}")
        record[field] = added[field]
        record.data[FLAGS] |= added.data[FLAGS] & UNISEX
        return bytes(record.data)
    record = Armor(0, other.tables.armor[p.part][p.source].data)
    palette = _palette(base)
    index = record.data[COLOUR]
    if index >= len(palette):
        # Anat and Rage: keep even an unhooked preview inside MH4G's shorter table. dye_rows has the exact dye.
        rgb = _palette(other)[index]
        record.data[COLOUR] = min(range(len(palette)), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb, palette[i])))
    return bytes(record.data)


def dyes(base: OtherGame, other: OtherGame) -> list[tuple[int, int, int, tuple[int, int, int]]]:
    """The default dyes a record cannot hold (dyes.py): (equipment type, id, gender 0 male / 1 female, home RGB)."""
    source, target = _palette(other), _palette(base)
    rows = []
    for p in pieces_for(base.kind):
        if p.group != "armor":
            continue
        row = other.tables.armor[p.part][p.home_ids[-1]]
        dye = row.data[COLOUR]
        if not (p.suit or len(p.home_ids) == 2) and dye < len(target) and source[dye] == target[dye]:
            continue
        for gender in (0, 1):
            if row.data[FLAGS] & (1 << gender):
                rows.append((p.equipment_type, p.new_id, gender, source[dye]))
    return rows


def dye_rows(base: OtherGame, other: OtherGame) -> list[tuple[int, int, int, int]]:
    """`dyes` as a piece's reference holds them: (equipment type, id, gender, home RGB565)."""
    return [(kind, piece, gender, (r >> 3) << 11 | (g >> 2) << 5 | b >> 3)
            for kind, piece, gender, (r, g, b) in dyes(base, other)]
