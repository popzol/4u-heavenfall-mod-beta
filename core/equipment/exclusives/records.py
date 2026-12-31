"""Import retail records into vacant ids in the run's canonical image, after any gear extensions."""

import struct

from core.equipment.exclusives import palicos
from core.equipment.exclusives.armor import armor_record, dye_rows as dye_rows
from core.equipment.exclusives.costume import patch_costume
from core.equipment.exclusives.dyes import patch_dyes
from core.equipment.exclusives.effects import patch_effects
from core.equipment.exclusives.kinsects import patch_kinsects
from core.equipment.exclusives.marks import patch_item_marks
from core.equipment.exclusives.other_game import OTHER, OtherGame
from core.equipment.exclusives.pieces import TABLES, Piece, check_places, item_ids, pieces_for
from core.equipment.exclusives.recipes import append_recipes, imports, map_materials
from core.equipment.exclusives.voices import patch_voices
from core.equipment.new_gear import felyne_data
from core.equipment.tables import item_data
from core.equipment.tables.layout import (
    DB_ELEMENTS, DB_ENTRIES, HORN_NOTES, HORN_TRIPLETS, SHARPNESS, SHARPNESS_RECORD_SIZE,
)
from core.equipment.tables.records import (
    CreateRecipe, FullRangedWeapon, GameMeleeWeapon, PalicoArmor, PalicoWeapon,
)
from core.game.executable.code_space import BASE_ADDRESS as BASE, CodeSpaceError, Layout, load_layout


def _write(code: bytearray, at: int, expected: bytes, data: bytes) -> None:
    if len(expected) != len(data) or code[at:at + len(data)] != expected:
        raise CodeSpaceError(f"unexpected equipment record at {at + BASE:#x}")
    code[at:at + len(data)] = data


def _profile(code: bytes, other: OtherGame, offset: int, count: int, size: int, index: int) -> int:
    """Match the whole row, keeping the home index where possible (even for identical rows)."""
    start = offset + size * index
    row = other.code[start:start + size]
    if index < count and code[start:start + size] == row:
        return index
    for i in range(count):
        at = offset + i * size
        if code[at:at + size] == row:
            return i
    raise ValueError(f"no matching profile for {index} at {offset + BASE:#x}")


def _weapon(code: bytearray, base: OtherGame, other: OtherGame, p: Piece) -> None:
    wc = TABLES[p.group, p.part]
    view = FullRangedWeapon if wc.ranged else GameMeleeWeapon
    start = wc.stats_offset + (0 if wc.ranged else 4)
    size = wc.record_size
    src, dst = start + size * p.source, start + size * p.new_id
    original = base.code[dst:dst + size]
    record = view(dst, other.code[src:src + size])
    # As with armor, the equipment box breaks sort ties by index. Keep the hunter's home order.
    if not wc.ranged:
        record["sharpness_profile"] = _profile(code, other, *SHARPNESS, SHARPNESS_RECORD_SIZE,
                                                record["sharpness_profile"])
        if p.part == "dual_blades":
            record["class_byte"] = _profile(code, other, DB_ELEMENTS - BASE,
                                             DB_ENTRIES, 4, record["class_byte"])
        elif p.part == "hunting_horn":
            record["class_byte"] = _profile(code, other, HORN_NOTES - BASE,
                                             HORN_TRIPLETS, 3, record["class_byte"])
        # Shell, phial, kinsect type and the remaining class data are inline in the copied record.
    _write(code, dst, original, record.data)


def _trees(code: bytearray, base: OtherGame, other: OtherGame, pieces: tuple[Piece, ...]) -> None:
    ids = {(p.part, p.source): p.new_id for p in pieces if p.group == "weapon"}
    items = item_ids(base.kind)
    for (part, src), dst in ids.items():
        rows = other.tables.upgrades[part]
        if any((part, i) not in ids and src in row.children for i, row in enumerate(rows)):
            raise ValueError(f"{part} {src}: parent outside the imported tree")
        if src >= len(rows):  # Glaive 134, an isolated leaf
            continue
        row = type(rows[src])(0, rows[src].data)
        map_materials(row, items)
        for k in range(row.CHILDREN):
            at = row.CHILDREN_AT + 2 * k
            child = struct.unpack_from("<H", row.data, at)[0]
            if child:
                struct.pack_into("<H", row.data, at, ids[part, child])
        if dst >= len(rows):  # isolated weapons beyond the retail tree use the getter's empty record
            if any(row.data):
                raise ValueError(f"{part} {dst}: no upgrade slot")
            continue
        old = base.tables.upgrades[part][dst]
        _write(code, old.offset, old.data, row.data)


def _palico(other: OtherGame, p: Piece, sort_key: int) -> PalicoWeapon | PalicoArmor:
    home = other.tables.palico[p.part][p.source]
    record = type(home)(0, home.data)
    record["sort_key"] = sort_key
    return record


def extended_palicos(other: OtherGame) -> dict[tuple[str, int], tuple[PalicoWeapon | PalicoArmor, CreateRecipe]]:
    """The pieces past the game's count: (part, id) -> (raw record, recipe)."""
    extra = tuple(p for p in pieces_for(OTHER[other.kind], extended=True) if p.extended)
    recipes = imports(other, extra)
    return {(p.part, p.new_id): (_palico(other, p, p.new_id),
                                 next(r for r in recipes[p.list_key] if r["equipment_id"] == p.new_id))
            for p in extra}


def _item(code: bytearray, layout: Layout, base: OtherGame, other: OtherGame, p: Piece) -> None:
    size = item_data.RECORD_SIZE
    start = item_data.ITEM_TABLE - BASE
    src, dst = start + size * p.source, start + size * p.new_id
    record = bytearray(other.code[src:src + size])
    old = base.code[dst:dst + size]
    record[6:8] = old[6:8]  # the game's unique item box sort key
    _write_item(code, layout, p.new_id, old, record)


def restore_item_icons(code: bytearray, layout: Layout, base: str) -> None:
    """The eight relocated tickets. Same-id items already have their retail icon and rarity."""
    icons = {
        "mh4u": ((21, 1), (36, 7), (36, 10), (36, 1), (36, 1), (28, 4), (43, 1), (36, 1)),
        "mh4g": ((44, 1), (40, 6), (52, 6), (17, 6), (10, 4), (38, 10), (43, 8), (44, 6)),
    }
    for number, (shape, colour) in zip((*range(1910, 1917), 1873), icons[base], strict=True):
        at = item_data.ITEM_TABLE - BASE + number * item_data.RECORD_SIZE
        old = code[at:at + item_data.RECORD_SIZE]
        if old[:6] != b"\0\0\0\x63\x24\x01":
            raise CodeSpaceError(f"expected vacant item {number}")
        record = bytearray(old)
        record[1] = 4  # rarity 5, like the other tickets (no handing them to another player)
        record[4:6] = shape, colour
        _write_item(code, layout, number, old, record)


def _write_item(code: bytearray, layout: Layout, number: int, old: bytes, record: bytes) -> None:
    size = item_data.RECORD_SIZE
    address = felyne_data.word(code, item_data.TABLE_WORDS[0])
    if address != item_data.ITEM_TABLE:
        if address != layout.address("item_table"):
            raise CodeSpaceError("unexpected item table")
        _write(code, address - BASE + size * number, old, record)
    _write(code, item_data.ITEM_TABLE - BASE + size * number, old, record)


def apply(code: bytes, base: OtherGame, other: OtherGame, *, extended: bool = True, game_save: bool = False,
          layout: Layout | None = None, upgrades: bool = True) -> bytes:
    """Inside session.recording(), after the ports, before model remapping and the randomizers.

    base holds the clean PlayerCode and original RomFS. `game_save`: the edition plays on the game's own save
    (Heavenfall Beta), so the save keeps the box's Palico pieces past the game's count aside too, not only the worn
    ones. `extended` False leaves those pieces out.
    """
    if base.kind != OTHER[other.kind]:
        raise ValueError("the base and second game must differ")
    layout = layout or load_layout()
    pieces = pieces_for(base.kind, extended=extended)
    check_places(pieces, base.names("jpn" if base.kind == "mh4g" else "eng"))
    if extended:
        code = palicos.reserve(code, base.kind, layout)
    out = bytearray(code)
    locations = felyne_data.locate(code)
    for p in pieces:
        if p.group == "weapon":
            _weapon(out, base, other, p)
        elif p.group == "armor":
            old = base.tables.armor[p.part][p.new_id]
            _write(out, old.offset, old.data, armor_record(p, base, other))
        elif p.group == "item":
            _item(out, layout, base, other, p)
        else:
            location = locations[p.part]
            size = TABLES[p.group, p.part].record_size
            at = location.offset + p.new_id * size
            if p.extended:
                if p.new_id >= location.count:
                    raise CodeSpaceError(f"{p.key}: extra Palico slots not reserved")
                template = base.tables.palico[p.part][felyne_data.DEFAULT_TEMPLATE[p.part]]
                old = type(template)(at, template.data)
                old["sort_key"] = p.new_id
            else:
                old = base.tables.palico[p.part][p.new_id]
            key = old["sort_key"]
            count = TABLES[p.group, p.part].count
            if not p.extended and key >= count:
                # The two empty MH4G heads sort at 175 and 176, reserved for ported heads.
                start = location.offset + old.FIELDS["sort_key"][0]
                used = set(out[start:start + size * location.count:size])
                key = next(i for i in range(count) if i not in used)
            _write(out, at, old.data, _palico(other, p, key).data)
    ids = b"".join(struct.pack("<BB", p.equipment_type, p.new_id) for p in pieces if p.group == "weapon")
    if len(ids) >= 96:
        raise CodeSpaceError("the imported weapon list needs a terminator")
    layout.place(out, "exclusive_tree_ids", ids.ljust(96, b"\0"))
    if upgrades:
        _trees(out, base, other, pieces)
        if game_save and base.kind == "mh4u":  # MH4G imports no upgrade parents
            layout.place(out, "exclusive_upgrade")
            layout.hook(out, 0x2F141C, layout.address("exclusive_upgrade"),
                        original=struct.pack("<I", 0xE1A00002), link=False)
    append_recipes(out, base, imports(other, pieces), layout)
    patch_item_marks(out, base.kind, layout)
    patch_kinsects(out, base, other, layout)
    patch_dyes(out, base, other, layout)
    patch_effects(out, base.kind, layout)
    patch_voices(out, base.kind, layout)
    patch_costume(out, base.kind, layout)
    return palicos.patch_save(bytes(out), base.kind, layout, game_save) if extended else bytes(out)
