"""Combined retail catalogs. Keys stay in the price and monster tables' home numbering."""

from dataclasses import replace
from functools import cache

from core.equipment.exclusives.models import ARMOR, PALICO, WEAPONS, active_base, model_numbers
from core.equipment.exclusives.pieces import item_ids, pieces_for
from core.equipment.layered import mh4g_looks
from core.equipment.layered.forge_rule import GEAR_BASE, gear_bit
from core.equipment.tables.layout import WEAPON_CLASSES

# These series are the already sold XX sets (Booyah, Zodias, Biker Jacket, Ultimate, Champion's), at the same model
# numbers. The first catalog's armor_bits are relative to its start, the XX zone follows immediately after its 80 bytes.
XX_TWINS = {34, 314, 318, 321, 568}
XX_OFFSET = 640
TYPES = {w.key: w.recipe_type for w in WEAPON_CLASSES}


@cache
def _pieces(base):
    return {(p.list_key, old): p.new_id for p in pieces_for(base, extended=True) for old in p.home_ids}


def _forge(base, conditions, cls=None):
    """Translate ticket ids and parent ids independently. Keep the gender suffix of a ticket."""
    mapping = _pieces(base)
    result = []
    for condition in conditions:
        if condition.startswith("i"):
            item = int(condition[1:].rstrip("mf"))
            result.append(f"i{mapping.get(('item', item), item)}" + condition[1 + len(str(item)):])
        elif condition.startswith("g"):
            kind = TYPES[cls]
            parent = int(condition[1:]) - GEAR_BASE[kind]
            result.append(f"g{gear_bit(kind, mapping.get((cls, parent), parent))}")
        else:
            result.append(condition)
    return tuple(result)


def _armor(base, look, numbers):
    home = look.male
    # The two games already sell model 566 for both sexes. Keep the native purchase and add
    # just the other halves on G (male Zero Suit, female Varia Suit) under 582.
    if home == 566:
        return None
    ids = _pieces(base)
    pieces = {part: tuple(dict.fromkeys(ids.get((part, i), i) for i in group))
              for part, group in look.pieces.items()}
    models = {numbers[ARMOR[part], home] for part in pieces}
    if len(models) != 1:
        raise ValueError(f"{look.key}: retail Layered Gear requires one model per gender across parts")
    model = models.pop()
    bit = look.bit if look.bit is not None else home
    if base == "mh4u" and home in XX_TWINS:
        bit = XX_OFFSET + home
    if home == 582:
        pieces = {part: (group[0], group[0] - 1) for part, group in pieces.items()}
    return replace(look, male=model, female=model, pieces=pieces, bit=bit, forge=_forge(base, look.forge))


def catalog(armor, weapons):
    """Merge each source just once. Preserve all the base game's representatives and owned bits."""
    from core.equipment.layered.looks import _armor_from_json, _weapon_from_json
    base = active_base()
    data = mh4g_looks.load_mh4g()
    numbers = model_numbers(base)
    ids = _pieces(base)
    extra = [_armor_from_json(r) for r in data["armor"]]
    if base == "mh4g":
        native = [a for a in armor if a.key not in data["gone"]["armor"]] + extra
        imports = [a for a in armor if a.key in data["gone"]["armor"]]
    else:
        native, imports = list(armor), extra
    for look in imports:
        added = _armor(base, look, numbers)
        if added:
            native.append(added)
    result = {}
    for key, group in weapons.items():
        extra = [_weapon_from_json(key, r, {}) for r in data["weapons"].get(key, ())]
        if base == "mh4g":
            result[key] = [w for w in group if w.key not in data["gone"]["weapons"]] + extra
            imports = [w for w in group if w.key in data["gone"]["weapons"]]
        else:
            result[key], imports = list(group), extra
        for look in imports:
            forge = look.forge
            if look.key in ("gunlance-77", "gunlance-78"):
                # The parent can be unavailable. Both upgrades cost a Famitsu Ticket.
                ticket = data["prices"]["weapons"][look.key]["materials"][0][0]
                forge = (f"i{ticket}",)
            result[key].append(replace(look, weapon=ids[key, look.weapon], model=numbers[WEAPONS[key], look.model],
                                       forge=_forge(base, forge, key)))
    return native, result


def imported_weapons():
    """The keys of the other game's weapon looks in a combined run; none in any other."""
    from core.equipment.layered.looks import _weapon_from_json
    data, base = mh4g_looks.load_mh4g(), active_base()
    if base == "mh4g":
        return list(data["gone"]["weapons"])
    return [_weapon_from_json(key, r, {}).key for key, group in data["weapons"].items() for r in group] if base else []


def felyne_rows(rows):
    base = active_base()
    data = mh4g_looks.load_mh4g()
    ids = _pieces(base)
    out = []
    for row in [*rows, *data["felyne"]]:
        number = row["number"]
        imported = number in data["gone"]["felyne"] if base == "mh4g" else row in data["felyne"]
        if imported:
            pieces = {part: ids["felyne_" + part, piece] for part, piece in row["pieces"].items()
                      if ("felyne_" + part, piece) in ids}
            if number == 83:
                # Until the low-rank pieces have their own ids, the S pieces wear the same models.
                for part, old in (("head", 158), ("body", 159)):
                    if part not in pieces:
                        pieces[part] = ids["felyne_" + part, old]
            if number == 110:
                # Chun parts awaiting ids still have their appearance. Never count a part twice.
                row = dict(row, models_only=tuple(part for part in ("head", "body") if part not in pieces))
            # The game's special cases compare native ids. Never forward a clashing piece id.
            row = dict(row, pieces=pieces, cases={}, forge=list(_forge(base, row["forge"])))
        out.append(row)
    return sorted(out, key=lambda row: row["number"])


def has_file(part, number):
    return number in _cat_files(active_base(), part)


@cache
def _cat_files(base, part):
    return {m for (s, n), m in model_numbers(base).items() if s == PALICO[part]} if base else set()


def prices(table):
    """Translate only MH4G's materials when importing its looks. MH4U has its own tickets at the same ids."""
    data = mh4g_looks.load_mh4g()
    items = item_ids("mh4u") if active_base() == "mh4u" else {}
    out = dict(table)
    for section in mh4g_looks.SECTIONS:
        out[section] = dict(table[section])
        for key, record in data["prices"][section].items():
            materials = [[items.get(item, item), qty] for item, qty in record["materials"]]
            out[section][key] = dict(record, materials=materials)
    return out


def without_twins(gen):
    """The imported row owns each twin's price and ticket. Its model and purchase survive pack changes."""
    numbers = model_numbers(active_base())
    worn = {(s, m) for (s, _), m in numbers.items()}
    weapons = {key: [w for w in group if (WEAPONS[key], w.model) not in worn] for key, group in gen.weapons.items()}
    sets = [s for s in gen.sets if not (active_base() == "mh4u" and s.model in XX_TWINS)]
    return replace(gen, sets=sets, weapons=weapons)
