"""The sizes and saved places of the exclusives' executable side, as facts with no code: game/executable/blocks sizes
its blocks from them and the modules of this package fill them."""

from core.equipment.new_gear.new_weapon_room import SETS_AT

FEATURE = "exclusives"

# The "ever obtained" marks of the exclusive items (marks.py, item_marks.c). Saved data: the place of an id in this
# list is its bit, counted from ITEM_MARKS_AT of the sets block, so ids are only ever added at the end
# (core/game/data/released/ids.json, "exclusives/item_marks/..."). A save belongs to one game, so an id that is one
# game's item on MH4U and the other's on MH4G has one place.
ITEM_MARKS = (
    84, 845, 846, 847, 848, 849, 850, 851, 856, 858, 859, 862, 865, 867, 868, 869, 871, 872, 873, 1889, 1890, 1891,
    1892, 1894, 1909, 1910, 1911, 1912, 1913, 1914, 1915, 1916, 1873,
)
ITEM_MARKS_AT = 0x2A42                  # in the sets block, after the weapon marks' region (equipment_data.md)
ITEM_MARKS_END = 0x2C00                 # the block's end
ITEM_IDS_BYTES = 2 * len(ITEM_MARKS)
assert ITEM_MARKS_AT + (len(ITEM_MARKS) + 7) // 8 <= ITEM_MARKS_END
# The other game's Insect Glaives with a kinsect of their own (kinsects.py, struct exclusive_kinsects of kinsects.c)
KINSECT_MODELS = 4
KINSECTS_BYTES = 24 + 4 * KINSECT_MODELS
KINSECT_EFFECTS_BYTES = 36     # a byte per kinsect model, 0-32

DYE_ROOM = 32           # default dyes by gender (dyes.py): MH4G's most

# struct exclusive_effects of effects.c: the suits, the weapons whose model has another number and the Palico cases
# (the lists have room for the entry that ends them)
EFFECT_WEAPONS, EFFECT_CASES = 24, 4
EFFECTS_BYTES = 4 + 4 * EFFECT_WEAPONS + 8 * EFFECT_CASES

# MH4G's three more Palico voices (voices.py): a pointer each, then their names
VOICE_NAMES = ("data\\ot_vo110", "data\\ot_vo111", "data\\ot_vo112")
VOICES_BYTES = (4 * len(VOICE_NAMES) + sum(len(name) + 1 for name in VOICE_NAMES) + 3) & ~3

ITEM_MARK_DEFINES = (f"ITEM_MARKS={len(ITEM_MARKS)}", f"ITEM_MARKS_AT={SETS_AT + ITEM_MARKS_AT:#x}")
