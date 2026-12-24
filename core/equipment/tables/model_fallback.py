"""Resolve missing retail equipment art on the receiving game (B671).

Peers send piece IDs even for gear their region alone ships. Both quest preload and the
actor ask the local stats record for its model. Give those readers the same answer, even
without Layered Gear. No equipment IDs, look numbers or network records are allocated.
"""

import struct
from collections.abc import Callable
from functools import partial

from core.equipment.layered.felyne_looks import PACK_PARTS
from core.equipment.mhgen import equipment_pack, felyne_pack
from core.equipment.mhgen.looks import PART_KEYS
from core.equipment.new_gear.felyne_data import locate
from core.equipment.tables.layout import PALICO_TABLES
from core.equipment.tables.tables import EquipmentTables


def patch_missing_models(code: bytes, original: bytes, exists: Callable[[str], bool]) -> bytes:
    """Only substitute a retail visual that still points at its missing file after the shuffle.

    Check against the player's clean tables. Extra gear and shuffled-in pack models have their
    own archives outside the game. The ported gear can also have moved the Palico tables.
    """
    retail = EquipmentTables.read(original)
    changes = {}

    def available(path):
        return exists(path) or exists("loc/" + path)

    def check(records, field, path, fallback, moved=0):
        field_at, fmt = records[0].FIELDS[field]
        for record in records:
            model = record[field]
            if not model or available(path(model)):
                continue
            at = moved + record.offset + field_at
            if struct.unpack_from(fmt, code, at)[0] != model:
                continue
            if fallback and not available(path(fallback)):
                raise ValueError(f"Missing default equipment model: {path(fallback)}")
            changes[at] = struct.pack(fmt, fallback)

    locations = locate(code)
    for table in PALICO_TABLES:
        records = retail.palico[table.key]
        # Piece zero is the game's empty slot, including the bare body and default weapon.
        check(records, "model", partial(felyne_pack.mh4u_file, part=PACK_PARTS[table.key]), records[0]["model"],
              locations[table.key].offset - table.offset)
    for part, key in PART_KEYS.items():
        for gender in equipment_pack.GENDERS:
            check(retail.armor[key], "model_" + gender, partial(equipment_pack.mh4u_armor_file, gender, part), 0)
    for key, folder in equipment_pack.CLASS_FOLDERS.items():
        # Hunters must keep a weapon of the same class for their animations.
        check(retail.weapons[key], "model", partial(equipment_pack.mh4u_weapon_file, folder),
              equipment_pack.FALLBACK_MODEL)

    if not changes:
        return code
    out = bytearray(code)
    for at, data in changes.items():
        out[at:at + len(data)] = data
    return bytes(out)
