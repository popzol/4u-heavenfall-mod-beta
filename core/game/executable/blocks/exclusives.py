"""MH4G's and MH4U's exclusives (equipment/exclusives/): the code of both editions, packed
with the feature's recipe lists after the other features. The game reaches it from the town and from a quest."""

from core.equipment.exclusives import room
from core.game.executable.blocks.spec import RESIDENT, BlockSpec, VariableSpec

EXCLUSIVES = room.FEATURE

EXCLUSIVE_BLOCKS = (
    # The items' "ever obtained" marks (item_marks.c), and the run's items at their places
    BlockSpec("exclusive_item_marks", EXCLUSIVES, "equipment/exclusives/item_marks.c", region="ext",
              units=("equipment/exclusives/item_marks.s",), defines=room.ITEM_MARK_DEFINES,
              scene=RESIDENT, resident="an item is obtained in a quest and in the town, and both ask for its mark"),
    BlockSpec("exclusive_item_ids", EXCLUSIVES, size=room.ITEM_IDS_BYTES, region="ext", values=True,
              scene=RESIDENT, resident="read by exclusive_item_marks"),
    # The other game's Insect Glaives' kinsects (kinsects.c)
    BlockSpec("exclusive_kinsects_code", EXCLUSIVES, "equipment/exclusives/kinsects.c", region="ext",
              units=("equipment/exclusives/kinsects.s",), defines=(f"MODELS={room.KINSECT_MODELS}",),
              scene=RESIDENT, resident="a glaive's kinsect hits in a quest and is fed in the town"),
    BlockSpec("exclusive_kinsects", EXCLUSIVES, size=room.KINSECTS_BYTES, region="ext", values=True,
              scene=RESIDENT, resident="read by exclusive_kinsects_code"),
    BlockSpec("exclusive_kinsect_effects", EXCLUSIVES, size=room.KINSECT_EFFECTS_BYTES, region="ext", values=True,
              scene=RESIDENT, resident="the game's effect code reads it"),
    # The default dyes by gender (dyes.c)
    BlockSpec("exclusive_dyes_code", EXCLUSIVES, "equipment/exclusives/dyes.c", region="ext",
              units=("equipment/exclusives/dyes.s",), defines=(f"DYES={room.DYE_ROOM}",),
              scene=RESIDENT, resident="a hunter's parts are coloured in both scenes"),
    BlockSpec("exclusive_dyes", EXCLUSIVES, size=8 * room.DYE_ROOM, region="ext", values=True,
              scene=RESIDENT, resident="read by exclusive_dyes_code"),
    # The effects picked by a fixed model or piece (effects.c)
    BlockSpec("exclusive_effects_code", EXCLUSIVES, "equipment/exclusives/effects.c", region="ext",
              units=("equipment/exclusives/effects.s",),
              defines=(f"WEAPONS={room.EFFECT_WEAPONS}", f"CASES={room.EFFECT_CASES}"),
              scene=RESIDENT, resident="a weapon's sounds and a Palico's gear are set in both scenes"),
    BlockSpec("exclusive_effects", EXCLUSIVES, size=room.EFFECTS_BYTES, region="ext", values=True,
              scene=RESIDENT, resident="read by exclusive_effects_code"),
    # On MH4G, MH4U's voices of three Palico sets (voices.s)
    BlockSpec("exclusive_voices_code", EXCLUSIVES, "equipment/exclusives/voices.s", region="ext",
              scene=RESIDENT, resident="a Palico speaks in both scenes"),
    # On MH4G, the Varia Suit on a woman and the Zero Suit on a man (costume.s)
    BlockSpec("exclusive_costume_code", EXCLUSIVES, "equipment/exclusives/costume.s", region="ext",
              scene=RESIDENT, resident="a hunter's costume is worn in both scenes"),
    BlockSpec("exclusive_voices", EXCLUSIVES, size=room.VOICES_BYTES, region="ext",
              scene=RESIDENT, resident="the game's sound code reads it"),
)

EXCLUSIVE_VARIABLES = (
    # kinsects.c: whether the last glaive asked for its kinsect is the other game's 133
    VariableSpec("exclusive_kinsect_last", EXCLUSIVES, 4, region="ext_vars"),
)
