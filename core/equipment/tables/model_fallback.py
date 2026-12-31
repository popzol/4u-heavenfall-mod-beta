"""Resolve missing retail equipment art on the receiving game (B671).

Peers send piece IDs even for gear their region alone ships. Both quest preload and the
actor ask the local stats record for its model. Give those readers the same answer, even
without Layered Gear. No equipment IDs, look numbers or network records are allocated.

MH4U keeps its downloaded gear under loc/ and looks there only for the models of its own
lists. Two empty records name a model that is under loc/ and in no list: the waist 848 and the
Palico's helm 163. The game waits for their file for ever, as for one that is nowhere.
"""

import struct
from collections.abc import Callable
from functools import partial

from core.equipment.layered.felyne_looks import PACK_PARTS
from core.equipment.layered.looks import STATE_PARTS
from core.equipment.mhgen import equipment_pack, felyne_pack
from core.equipment.mhgen.looks import PART_KEYS
from core.equipment.new_gear.felyne_data import locate
from core.equipment.tables.layout import PALICO_TABLES, WEAPON_CLASSES
from core.equipment.tables.tables import EquipmentTables
from core.game.executable.code_space import BASE_ADDRESS

# FUN_00bc450c's and FUN_00bc6168's pointers to the lists, -1-ended, of the models under loc/. MH4G has none.
LOC_ARMOR = {"m": 0xF02950, "f": 0xF02994}          # one a part, in the order of the equipment types from 1
LOC_WEAPONS = 0xF02890                              # one an equipment type
LOC_PALICO = 0xF029D4                               # body, head, weapon
TYPES = {row.key: row.recipe_type for row in WEAPON_CLASSES}


def loc_models(image: bytes, pointer: int) -> frozenset[int]:
    """The models that the game of `image` (canonical) looks for under loc/, by one of those pointers."""
    at = struct.unpack_from("<I", image, pointer - BASE_ADDRESS)[0] - BASE_ADDRESS
    models = set()
    while 0 <= at < len(image) - 1 and (model := struct.unpack_from("<h", image, at)[0]) != -1:
        models.add(model)
        at += 2
    return frozenset(models)


def patch_missing_models(code: bytes, original: bytes, exists: Callable[[str], bool]) -> bytes:
    """Only substitute a retail visual that still points at its missing file after the shuffle.

    Check against the player's clean tables. Extra gear and shuffled-in pack models have their
    own archives outside the game. The ported gear can also have moved the Palico tables.
    """
    retail = EquipmentTables.read(original)
    changes = {}

    def check(records, field, path, fallback, pointer, moved=0):
        field_at, fmt = records[0].FIELDS[field]
        in_loc = loc_models(original, pointer)

        def available(model):
            return exists("loc/" * (model in in_loc) + path(model))

        for record in records:
            model = record[field]
            if not model or available(model):
                continue
            at = moved + record.offset + field_at
            if struct.unpack_from(fmt, code, at)[0] != model:
                continue
            if fallback and not available(fallback):
                raise ValueError(f"Missing default equipment model: {path(fallback)}")
            changes[at] = struct.pack(fmt, fallback)

    locations = locate(code)
    for table in PALICO_TABLES:
        records = retail.palico[table.key]
        # Piece zero is the game's empty slot, including the bare body and default weapon.
        check(records, "model", partial(felyne_pack.mh4u_file, part=PACK_PARTS[table.key]), records[0]["model"],
              LOC_PALICO + 4 * ("body", "head", "weapon").index(table.key), locations[table.key].offset - table.offset)
    for part, key in PART_KEYS.items():
        for gender in equipment_pack.GENDERS:
            check(retail.armor[key], "model_" + gender, partial(equipment_pack.mh4u_armor_file, gender, part), 0,
                  LOC_ARMOR[gender] + 4 * STATE_PARTS.index(key))
    for key, folder in equipment_pack.CLASS_FOLDERS.items():
        # Hunters must keep a weapon of the same class for their animations.
        check(retail.weapons[key], "model", partial(equipment_pack.mh4u_weapon_file, folder),
              equipment_pack.FALLBACK_MODEL, LOC_WEAPONS + 4 * TYPES[key])

    if not changes:
        return code
    out = bytearray(code)
    for at, data in changes.items():
        out[at:at + len(data)] = data
    return bytes(out)
