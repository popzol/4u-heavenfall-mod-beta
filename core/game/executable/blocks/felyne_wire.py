"""The gear on its way to other consoles: the Palicos' that a plain copy lacks (equipment/new_gear/felyne_wire.py) and
the ids of a member of the other game
(equipment/exclusives/online.py). Packed after the other features of every
edition, so that it moves none of them."""

from core.game.executable.blocks.spec import RESIDENT, TOWN, BlockSpec

FELYNE_WIRE = "felyne_wire"

# What a message carries (felyne_wire.c): the kinds in the order of a Palico's gear group, the starter piece (Derring)
# that stands for one the plain game lacks, and the first of the six-bit numbers that mean a piece of the curated list
# (those below it are ids past the count). Builds send these numbers to one another: they never change.
WIRE_KINDS = ("weapon", "body", "head")
WIRE_STARTER = 2
WIRE_LACKED = 48
WIRE_BITS = 6
WIRE_LACKED_ROOM = 22                          # the curated list's places, all kinds together
WIRE_TABLE_BYTES = 3 * len(WIRE_KINDS) + 1 + WIRE_LACKED_ROOM
WIRE_DEFINES = (f"WIRE_KINDS={len(WIRE_KINDS)}", f"WIRE_STARTER={WIRE_STARTER}", f"WIRE_LACKED={WIRE_LACKED}")

# The other game's ids (online.c, online_town.c)
# Keep each name literal on its own so the Beta exporter can follow the block references.
ONLINE_PIECES = "exclusives_online_pieces"
ONLINE_PIECES_ROOM = 64  # a word a piece, then 0
ONLINE_ITEMS = "exclusives_online_items"
ONLINE_ITEMS_ROOM = 33  # eight pairs and 25 one-way substitutes, then 0
ONLINE_LOOKS = "exclusives_online_looks"
ONLINE_LOOKS_ROOM = 72  # a word a look, then 0
ONLINE_TOWN = "exclusives_online_town"
ONLINE_STATE = "exclusives_online"
ONLINE_STATE_SIZE = 12  # online.h struct exclusives_online

# What a console without the pieces gets (online_plain.c; online.py plain_table()): the places of its six lists
ONLINE_PLAIN = "exclusives_online_plain"
PLAIN_TREES, PLAIN_KINSECTS, PLAIN_ARMOR, PLAIN_SKILLS, PLAIN_WEAPONS = 46, 4, 68, 36, 49
PLAIN_CATS = 24
PLAIN_POINTS = 3                               # the trees of a row of skills
PLAIN_SIZE = (2 + PLAIN_TREES + 4 * PLAIN_KINSECTS + 3 * PLAIN_CATS + 6 * (PLAIN_ARMOR + 1) +
              2 * PLAIN_POINTS * PLAIN_SKILLS + 10 * (PLAIN_WEAPONS + 1))
ONLINE_DEFINES = (f"PLAIN_CATS={PLAIN_CATS}", f"PLAIN_TREES={PLAIN_TREES}", f"PLAIN_KINSECTS={PLAIN_KINSECTS}",
                  f"PLAIN_ARMOR={PLAIN_ARMOR}", f"PLAIN_SKILLS={PLAIN_SKILLS}", f"PLAIN_POINTS={PLAIN_POINTS}")

WHY = "the network's send and receive: a member can join while a scene's pack is out"

FELYNE_WIRE_BLOCKS = (
    BlockSpec("felyne_wire_code", FELYNE_WIRE, "equipment/new_gear/felyne_wire.c", region="ext", thumb=True,
              units=("equipment/exclusives/online.c", "equipment/exclusives/online_plain.c"),
              defines=WIRE_DEFINES + ONLINE_DEFINES, scene=RESIDENT, resident=WHY),
    BlockSpec("felyne_wire_table", FELYNE_WIRE, size=WIRE_TABLE_BYTES, region="ext", values=True, scene=RESIDENT,
              resident=WHY),
    BlockSpec(ONLINE_PIECES, FELYNE_WIRE, size=4 * (ONLINE_PIECES_ROOM + 1), region="ext", values=True, scene=RESIDENT,
              resident=WHY),
    BlockSpec(ONLINE_PLAIN, FELYNE_WIRE, size=PLAIN_SIZE, region="ext", values=True, scene=RESIDENT, resident=WHY),
    BlockSpec("felyne_wire_stubs", FELYNE_WIRE, "equipment/new_gear/felyne_wire.s", region="ext", scene=RESIDENT,
              resident=WHY),
    BlockSpec(ONLINE_ITEMS, FELYNE_WIRE, size=4 * (ONLINE_ITEMS_ROOM + 1), region="ext", values=True, scene=RESIDENT,
              resident="a newcomer gets the post of a hunter who is in his quest"),
    BlockSpec(ONLINE_LOOKS, FELYNE_WIRE, size=4 * (ONLINE_LOOKS_ROOM + 1), region="ext", values=True, scene=RESIDENT,
              resident=WHY),
    # Under the hall's messages and the reading of the Quest Board: the town's
    BlockSpec(ONLINE_TOWN, FELYNE_WIRE, "equipment/exclusives/online_town.c", thumb=True, defines=ONLINE_DEFINES,
              scene=TOWN),
)
