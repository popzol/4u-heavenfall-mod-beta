"""New Felyne (Palico) weapons, heads and bodies, with their create recipes (the research is task i3a).

`add_felyne_gear(code, pieces)` takes the update's executable and the pieces the caller makes (their models too:
MH Generations' Felyne models are converted elsewhere) and returns the patched executable and the id each piece got.
Call it once with every piece, on the clean executable: a game in progress is fixed by running the whole patch
again, as for every other option. What it does, and why (felyne_data.py has the table of what moves):

* The game addresses the stats tables with `base + id * size` from 21 literal words and a pointer pair, and the
  tables follow one another, so a table cannot grow at its end. Weapons grow into the room the bodies leave;
  bodies and heads move to the extension with the new records after the game's (which keep their places and
  bytes); the three `cmp #0xAE` that stop a body id for the Felyne's model are raised to the room's end.
* The create recipes are walked from their first record to a record that starts with 0xFF, so the same:
  head recipes grow into the room the body recipes leave, body and weapon recipes move.
* The save keeps three bit arrays of WINDOW (200) ids per type (owned, seen, new): an id of 200 or more would alias
  the next type's bits, so the four places that compute a mark are hooked (felyne_marks.py): the weapons 200-204 take
  the heads' last bits, the ids past those bits bits of the hunters' equipment arrays that no piece uses, then places
  kept for them in the sets block's region, and at most
  41 pieces of each kind can be added (felyne_data.MAX_NEW).

Every patched word is checked first. The pieces start where the game's end: weapons 179, heads 168, bodies 174.
"""

import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, load_layout
from core.equipment.new_gear.felyne_data import (
    DEFAULT_TEMPLATE, LIMIT, MAX_NEW, PAIR, RECIPE_POOL, RECIPES_MOVED, STATS_MOVED, STATS_POOL, TABLE, Location,
    BLOCKS, block_specs, locate, recipe_room, va, word,
)
from core.equipment.new_gear.felyne_marks import patch_felyne_marks, supports_felyne_marks
from core.equipment.tables.layout import RECIPE_RECORD_SIZE
from core.equipment.tables.records import CreateRecipe, PalicoArmor, PalicoWeapon, Record

RECORD: dict[str, type[Record]] = {"weapon": PalicoWeapon, "head": PalicoArmor, "body": PalicoArmor}
# The Felyne's model code accepts a body id only below 0xAE (174): `cmp r?, #0xAE` in FUN_002d1144 (the preview) and
# twice in FUN_002d15f0 (the Felyne's look); any other id wears the species' default body. Raised to BODY_BOUND, the
# first body id past the room (the moved body table's end; an 8-bit immediate).
BODY_BOUNDS = {0x2D1194: 0xE35200AE, 0x2D1624: 0xE35200AE, 0x2D1854: 0xE35000AE}
BODY_BOUND = LIMIT["body"]
assert BODY_BOUND <= 0xFF
# Total bytes the added pieces take in the extension (the moved tables and the room for the new records).
EXTENSION_BYTES = sum(size for _, size in block_specs())
RECIPE_FLAG = 1          # the recipe is listed from the start, whatever the materials (FUN_009e6c3c)
MATERIALS = 4


class FelyneGearError(ValueError):
    pass


@dataclass(frozen=True)
class FelynePiece:
    """One new piece. `fields` are the names of PalicoWeapon / PalicoArmor (records.py): `model` is required (the
    number of `o_weNNN`, `o_helmNNN`, `o_bodyNNN`); the others (`attack`, `price`, `rarity`...) start from the
    `template` piece's bytes (a game piece of the same kind: DEFAULT_TEMPLATE) and `sort_key` from the new id.
    `materials`: the create recipe as (item id, quantity), 1 to 4; None gives the piece no recipe. The recipe is
    listed from the start (flag 1) and ignores which materials the hunter has seen, which a material added to the
    game (item ids past 0x790) could never satisfy."""
    kind: str
    fields: Mapping[str, int]
    materials: Sequence[tuple[int, int]] | None = None
    template: int | None = None
    recipe_flag: int = RECIPE_FLAG
    conditions: tuple[int, int, int, int] = (0, 0, 0, 0)
    slot: int | None = None       # the place among the kind's new ids (id = the game's count + slot); None: next


@dataclass
class _Plan:
    """What one kind needs: the first free id, its records (by slot, then in id order once the holes are filled)
    and recipes, and where the tables are."""
    where: Location
    slots: dict[int, Record] = field(default_factory=dict)
    following: int = 0
    records: list[Record] = field(default_factory=list)
    recipes: list[CreateRecipe] = field(default_factory=list)


def free_ids(code: bytes) -> dict[str, tuple[int, int]]:
    """kind -> (first free id, how many ids are free) in `code`: the game's, or what a previous call left."""
    return {key: (where.count, LIMIT[key] - where.count) for key, where in locate(code).items()}


def add_felyne_gear(code: bytes, pieces: Sequence[FelynePiece], layout: Layout | None = None,
                    extent: int | Mapping[str, int] | None = None) -> tuple[bytes, list[int]]:
    """`code` (the update's executable, extended or not) with the pieces added; the id of each piece, in order.
    Raises FelyneGearError for pieces that do not fit or are not valid, CodeSpaceError when the executable is not
    the clean update (a patched word, or a call on an executable that already has new Felyne gear).

    A piece's id is the game's count of its kind plus its slot (`FelynePiece.slot`; without one, the one after the
    kind's previous piece). Ids a kind spans that no piece owns are holes: a copy of the default template piece
    (`DEFAULT_TEMPLATE`, a plain game piece, so its model exists), with no recipe, in sort order. Without `extent` a
    kind spans up to its last piece; with `extent` (an int for every kind, or {kind: ids}) it spans that many new
    ids, whatever the pieces, even with none (ids that are fixed blocks: equipment/ported_gear/blocks.py)."""
    pieces = list(pieces)
    if not pieces and extent is None:
        return bytes(code), []
    layout = layout or load_layout()
    out = bytearray(code)
    _check_clean(out)
    spans = {key: (extent if isinstance(extent, int) else extent[key]) if extent is not None else None
             for key in TABLE}
    plans = {key: _Plan(where) for key, where in locate(out).items()}
    ids = [_plan(out, plans, piece, spans.get(piece.kind)) for piece in pieces]
    for key, plan in plans.items():
        span = spans[key] if spans[key] is not None else max(plan.slots, default=-1) + 1
        if span > MAX_NEW[key]:
            raise FelyneGearError(
                f"{span} new Felyne {key}s do not fit: the save marks {key} ids up to {LIMIT[key] - 1} and the "
                f"game has {TABLE[key].count}, so at most {MAX_NEW[key]} can be added")
        plan.records = [plan.slots[slot] if slot in plan.slots else
                        hole(out, plan.where.offset, key, plan.where.count + slot)
                        for slot in range(span)]
    stats = {key: _stats_blob(out, key, plans[key]) for key in STATS_MOVED}
    recipes = {key: _recipes_blob(out, key, plans[key]) for key in RECIPES_MOVED}
    _grow_weapons(out, plans["weapon"])
    _grow_head_recipes(out, plans["head"])
    for key in STATS_MOVED:
        for address in (*STATS_POOL[key], PAIR[key]):
            _patch(out, address, va(TABLE[key].offset), layout.address(BLOCKS[key, "stats"]))
        layout.place(out, BLOCKS[key, "stats"], stats[key])
    for key in RECIPES_MOVED:
        _patch(out, RECIPE_POOL[key], va(TABLE[key].recipe_offset), layout.address(BLOCKS[key, "recipes"]))
        layout.place(out, BLOCKS[key, "recipes"], recipes[key])
    for address, original in BODY_BOUNDS.items():
        _patch(out, address, original, (original & ~0xFF) | BODY_BOUND)
    patch_felyne_marks(out, layout)
    return bytes(out), ids


# ---- checks and word patches --------------------------------------------------------------------------------

def _patch(code: bytearray, address: int, original: int, new: int) -> None:
    if word(code, address) != original:
        raise CodeSpaceError(f"unexpected word at {address:#x}: already patched, or not the update's executable")
    struct.pack_into("<I", code, address - BASE_ADDRESS, new)


def _check_clean(code: bytes) -> None:
    """Every word the patch replaces holds the game's value."""
    expected = {address: va(TABLE[key].offset) for key in STATS_MOVED for address in (*STATS_POOL[key], PAIR[key])}
    expected |= {address: va(TABLE[key].recipe_offset) for key, address in RECIPE_POOL.items()}
    expected |= BODY_BOUNDS
    for address, value in expected.items():
        if word(code, address) != value:
            raise CodeSpaceError(f"unexpected word at {address:#x}: new Felyne gear was already added, another patch "
                                 "changed it, or this is not the update's executable")
    if not supports_felyne_marks(bytes(code)):
        raise CodeSpaceError("unexpected code at the save's Felyne mark functions: new Felyne gear was already "
                             "added, or this is not the update's executable")


# ---- one piece ----------------------------------------------------------------------------------------------

def hole(code: bytes, offset: int, kind: str, new_id: int) -> Record:
    """The record of a new id no piece owns, in the kind's table at `offset`: the default template's bytes and its own
    sort key."""
    table = TABLE[kind]
    start = offset + DEFAULT_TEMPLATE[kind] * table.record_size
    record = RECORD[kind](offset + new_id * table.record_size, bytes(code[start:start + table.record_size]))
    record["sort_key"] = new_id
    return record


def _plan(code: bytearray, plans: dict[str, _Plan], piece: FelynePiece, span: int | None = None) -> int:
    """Add `piece` to its kind's plan; its id. `span`: the kind's new ids, when the caller fixes it."""
    if piece.kind not in RECORD:
        raise FelyneGearError(f"unknown kind {piece.kind!r}: weapon, head or body")
    plan, table = plans[piece.kind], TABLE[piece.kind]
    slot = plan.following if piece.slot is None else piece.slot
    if slot < 0 or slot in plan.slots or (span is not None and slot >= span):
        raise FelyneGearError(f"a Felyne {piece.kind} in slot {slot}: "
                              + ("taken" if slot in plan.slots else f"the kind spans {span} new ids"))
    plan.following = slot + 1
    new_id = plan.where.count + slot
    template = DEFAULT_TEMPLATE[piece.kind] if piece.template is None else piece.template
    if not 0 < template < table.count:
        raise FelyneGearError(f"template {template} is not a game {piece.kind} (1 to {table.count - 1})")
    start = plan.where.offset + template * table.record_size
    record = RECORD[piece.kind](plan.where.offset + new_id * table.record_size,
                                bytes(code[start:start + table.record_size]))
    if "model" not in piece.fields:
        raise FelyneGearError(f"a new Felyne {piece.kind} needs its model")
    for name, value in {"sort_key": new_id, **piece.fields}.items():
        if name not in record.FIELDS:
            raise FelyneGearError(f"a Felyne {piece.kind} has no field {name!r} ({', '.join(record.FIELDS)})")
        try:
            record[name] = value
        except struct.error as error:
            raise FelyneGearError(f"{name}={value} does not fit in a Felyne {piece.kind}'s field: {error}") from None
    plan.slots[slot] = record
    if piece.materials is not None:
        plan.recipes.append(_recipe(piece, new_id, table.recipe_type))
    return new_id


def _recipe(piece: FelynePiece, new_id: int, recipe_type: int) -> CreateRecipe:
    materials = list(piece.materials or ())
    if not 1 <= len(materials) <= MATERIALS:
        raise FelyneGearError(f"a create recipe takes 1 to {MATERIALS} materials, not {len(materials)}")
    if not all(0 < item <= 0xFFFF and 0 < quantity <= 0xFFFF for item, quantity in materials):
        raise FelyneGearError(f"bad materials {materials}: item ids and quantities are 1 to 65535")
    if len(piece.conditions) != MATERIALS or not all(0 <= c <= 0xFF for c in piece.conditions):
        raise FelyneGearError(f"bad conditions {piece.conditions}: four bytes")
    if not 0 <= piece.recipe_flag <= 0xFF:
        raise FelyneGearError(f"bad recipe flag {piece.recipe_flag}")
    recipe = CreateRecipe(0, bytes(RECIPE_RECORD_SIZE))
    struct.pack_into("<BBH", recipe.data, 0, recipe_type, piece.recipe_flag, new_id)
    recipe.materials = materials
    recipe.data[0x14:0x18] = bytes(piece.conditions)
    return recipe


# ---- the tables -------------------------------------------------------------------------------------------

def _table_bytes(code: bytes, offset: int, size: int, count: int) -> bytes:
    return bytes(code[offset:offset + size * count])


def _stats_blob(code: bytes, key: str, plan: _Plan) -> bytes:
    """The moved stats table: the game's records as they are, the new ones, zeros up to the room's end."""
    table = TABLE[key]
    blob = _table_bytes(code, plan.where.offset, table.record_size, table.count)
    blob += b"".join(bytes(record.data) for record in plan.records)
    return blob.ljust(LIMIT[key] * table.record_size, b"\0")


def _recipes_blob(code: bytes, key: str, plan: _Plan) -> bytes:
    """The moved recipe table: the game's records, the new ones, the 0xFF record that ends it."""
    table = TABLE[key]
    blob = _table_bytes(code, plan.where.recipe_offset, RECIPE_RECORD_SIZE, table.recipe_count)
    blob += b"".join(bytes(recipe.data) for recipe in plan.recipes) + b"\xff"
    return blob.ljust(recipe_room(key) * RECIPE_RECORD_SIZE, b"\0")


def _grow_weapons(code: bytearray, plan: _Plan) -> None:
    """New weapons go after the game's, into what the body table held (it has moved): the window is zeroed so that
    the table ends where the last piece does."""
    table, body = TABLE["weapon"], TABLE["body"]
    start = plan.where.offset + table.count * table.record_size
    room = MAX_NEW["weapon"] * table.record_size
    if start + room > body.offset + body.count * body.record_size or start != body.offset:
        raise CodeSpaceError("the weapon table does not end where the body table starts: not the update's executable")
    code[start:start + room] = bytes(room)
    for record in plan.records:
        code[record.offset:record.offset + table.record_size] = record.data


def _grow_head_recipes(code: bytearray, plan: _Plan) -> None:
    """New head recipes go after the game's, into what the body recipes held (they have moved), and the list ends
    after them."""
    table, body = TABLE["head"], TABLE["body"]
    start = plan.where.recipe_offset + table.recipe_count * RECIPE_RECORD_SIZE
    if not plan.recipes:
        return
    end = start + (len(plan.recipes) + 1) * RECIPE_RECORD_SIZE
    if start != body.recipe_offset - RECIPE_RECORD_SIZE or end > TABLE["weapon"].recipe_offset:
        raise CodeSpaceError("the head recipes do not end where the body recipes start: not the update's executable")
    code[start:end] = b"".join(bytes(recipe.data) for recipe in plan.recipes) + b"\xff" + bytes(RECIPE_RECORD_SIZE - 1)
