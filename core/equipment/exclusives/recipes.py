"""Append to the Smithy's live lists. The Japanese lists extend past the canonical table boundaries."""

import struct

from core.equipment.exclusives.other_game import OTHER, OtherGame
from core.equipment.exclusives.pieces import Piece, item_ids
from core.equipment.new_gear import felyne_data as cats, recipe_hooks as hunter
from core.equipment.new_gear.gear_space import RECIPE_RECORD, RECIPE_RUNS
from core.equipment.tables.layout import ARMOR_RECIPES, PALICO_TABLES, WEAPON_RECIPES
from core.equipment.tables.records import CreateRecipe, UpgradeRecipe
from core.game.executable import packs, session
from core.game.executable.code_space import BASE_ADDRESS as BASE, CodeSpaceError, Layout


BLOCKS = {
    "armor": "exclusive_armor_recipes", "weapon": "exclusive_weapon_recipes",
    "palico_weapon": "exclusive_palico_weapon_recipes", "palico_head": "exclusive_palico_head_recipes",
    "palico_body": "exclusive_palico_body_recipes",
}


def map_materials(record: CreateRecipe | UpgradeRecipe, items: dict[int, int]) -> None:
    for i in range(record.CAPACITY):
        at = record.MATERIALS_AT + 4 * i
        item = struct.unpack_from("<H", record.data, at)[0]
        if item in items:
            struct.pack_into("<H", record.data, at, items[item])


def imports(other: OtherGame, pieces: tuple[Piece, ...]) -> dict[str, list[CreateRecipe]]:
    """New recipes in home Smithy order. A merged pair uses the man's recipe, a suit keeps its native one. Their gates
    are the home game's: a piece is listed once its ticket was obtained (marks.py)."""
    tables = other.tables
    items = item_ids(OTHER[other.kind])
    wanted_pieces = [p for p in pieces if p.group != "item" and not p.suit]
    result = {}
    for key, rows in (("armor", tables.armor_recipes), ("weapon", tables.weapon_recipes),
                      *((f"felyne_{k}", v) for k, v in tables.palico_recipes.items())):
        added = []
        wanted = {(p.equipment_type, p.source): p for p in wanted_pieces
                  if (p.list_key if p.group == "palico" else p.group) == key}
        for row in rows:
            p = wanted.pop((row["equipment_type"], row["equipment_id"]), None)
            if p is None:
                continue
            recipe = CreateRecipe(0, row.data)
            recipe["equipment_id"] = p.new_id
            map_materials(recipe, items)
            added.append(recipe)
        for p in wanted.values():
            if p.group != "weapon" or not any(p.source in r.children for r in tables.upgrades[p.part]):
                raise ValueError(f"{p.key}: neither a create recipe nor a parent")
        result[key] = added
    return result


def _place(code: bytearray, layout: Layout, name: str, data: bytes) -> int:
    block = layout.block(BLOCKS[name])
    layout.place(code, block.name, data.ljust(len(block.data), b"\0"))
    return block.address


def _hunters(code: bytearray, base: OtherGame, recipes: dict[str, list[CreateRecipe]], layout: Layout) -> None:
    notes = session.current()
    if notes is None:
        raise CodeSpaceError("the Smithy's town pack needs session.recording()")
    installed = "new_recipes" in notes.placed
    if not installed:
        hunter.install_recipe_hooks(code, layout)
    for key, original, retail in (("armor", ARMOR_RECIPES, base.tables.armor_recipes),
                                  ("weapon", WEAPON_RECIPES, base.tables.weapon_recipes)):
        block = layout.block("gear_armor_runs" if key == "armor" else "gear_weapon_runs")
        at = block.address - BASE
        runs = bytearray(packs.read_at(code, at, len(block.data)))
        before = 0
        for n in range(RECIPE_RUNS):
            start, length, _ = struct.unpack_from("<HHI", runs, n * 8)
            if not length:
                break
            if not installed or start < before or start - before > original[1]:
                raise CodeSpaceError(f"unexpected {key} recipe run {n}")
            # A port placed at the old end belongs after the extra native MH4G recipes too.
            if start - before == original[1]:
                struct.pack_into("<H", runs, n * 8, len(retail) + before)
            before += length
        else:
            raise CodeSpaceError(f"no room for another {key} recipe run")
        extra = recipes[key]
        address = _place(code, layout, key, b"".join(r.data for r in extra))
        struct.pack_into("<HHI", runs, n * 8, len(retail) + before, len(extra), address)
        if installed:
            packs.write_at(code, at, bytes(runs))
        else:
            layout.place(code, block.name, bytes(runs))


def append_recipes(code: bytearray, base: OtherGame, recipes: dict[str, list[CreateRecipe]], layout: Layout) -> None:
    """After the ported gear, if any. Preserve the native and ported records and the final 0xFF."""
    _hunters(code, base, recipes, layout)
    layout.reserve(code, "mod_options_state")
    limits = [0] * 3
    locations = cats.locate(code)
    for table in PALICO_TABLES:
        key = table.key
        where = locations[key]
        pool = cats.RECIPE_POOL[key]
        old = cats.word(code, pool)
        expected = {BASE + table.recipe_offset}
        if key in cats.RECIPES_MOVED and cats.BLOCKS[key, "recipes"] in layout.blocks:
            expected.add(layout.address(cats.BLOCKS[key, "recipes"]))
        if old not in expected or old != BASE + where.recipe_offset:
            raise CodeSpaceError(f"unexpected Palico {key} recipe pointer at {pool:#x}")
        retail = base.tables.palico_recipes[key]
        # new_felyne copied the canonical prefix, then appended the ports. Recover MH4G's omitted tail.
        start = where.recipe_offset
        if where.recipe_count < table.recipe_count:
            raise CodeSpaceError(f"short Palico {key} recipe list")
        live = packs.read_at(code, start, where.recipe_count * RECIPE_RECORD)
        split = table.recipe_count * RECIPE_RECORD
        tail = b"".join(r.data for r in retail[table.recipe_count:])
        limits[table.recipe_type] = (len(live) + len(tail)) // RECIPE_RECORD
        data = (live[:split] + tail + live[split:] +
                b"".join(r.data for r in recipes[f"felyne_{key}"]) + b"\xff")
        address = _place(code, layout, f"palico_{key}", data)
        struct.pack_into("<I", code, pool - BASE, address)
    layout.place(code, "exclusive_recipe_limits", struct.pack("<3H", *limits))
    layout.hook(code, 0x2F80C0, layout.symbol("new_recipes", "palico_recipe"),
                original=bytes.fromhex("000051e3"), link=False)
