"""A hall with both games: each console gets the others' gear in the ids of its own.

Only an emulator's local room holds both. A piece that the two games keep under different ids is translated on its way
to a member of the other game, and on its way in when he plays without the mod: the hunter's gear, the merged armor by
the hunter's gender, the Palico's gear. So are the tickets of a posted quest, a Guild Card, whose layout differs too,
the models of Layered Gear's looks and the length of a line of the chat.

A console of either game without the pieces gets the hunter's gear in a form that its own tables can work with
(plain_table, "Consoles without the pieces" there): retail pairs or named event substitutes, and the difference
in skills that change the others' hunt in the talisman and decorations. A console with the mod and
without the pieces does it to what a plain hunter of the other game sends. Western builds also recognize
vacant records from an unmarked peer. The StreetPass copy uses the same game's retail choices.

The code: online.c and online_plain.c (with ../new_gear/felyne_wire.c in the executable, whose two hooks every message
goes through) and online_town.c (the town's pack: a member of the other game just met, and the quests he posted)."""

import json
import struct
from collections.abc import Mapping, Sequence

from core.equipment.exclusives.models import ARMOR, MODEL_FILE, WEAPONS, model_numbers
from core.equipment.exclusives.pieces import load_pieces
from core.equipment.layered.looks import STATE_PARTS, STATE_WEAPONS, alike_on_mh4u, load_generated
from core.equipment.layered.mh4g_looks import load_mh4g
from core.equipment.mhgen.equipment_pack import load_pack_ids, parse_ids
from core.equipment.new_gear.felyne_wire import CODE, patch_felyne_wire
from core.game.executable.blocks.felyne_wire import (
    ONLINE_ITEMS, ONLINE_ITEMS_ROOM, ONLINE_LOOKS, ONLINE_LOOKS_ROOM, ONLINE_PIECES, ONLINE_PIECES_ROOM, ONLINE_PLAIN,
    ONLINE_STATE, ONLINE_TOWN, PLAIN_ARMOR, PLAIN_CATS, PLAIN_KINSECTS, PLAIN_POINTS, PLAIN_SKILLS, PLAIN_TREES,
    PLAIN_WEAPONS, WIRE_KINDS,
)
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout
from core.game.data.paths import CURATED_DIR

CARD, CARD_CALLS = 0x240130, 0xC1EB84           # FUN_002400a0: a card sent to the hall, looked up in the book
BOARD, BOARD_CALLS = 0x6B75F0, 0x23EB60         # FUN_006b75d8: the board's copy whose files go into the quest list
CHAT, CHAT_WORD = 0x242960, bytes.fromhex("70402de9")   # FUN_00242960, a line of the chat: push {r4, r5, r6, lr}
MALE, FEMALE = 1, 2
SWAP, PALICO, GLAIVE = 0x80, 21, 19             # online.c, online_plain.c
PLAIN_FILE = CURATED_DIR / "exclusive_plain.json"


def _rows() -> list[tuple[int, int, int, int, bool]]:
    """(type, genders, MH4U's id, MH4G's id, whether each id is the other's in the other game)."""
    homes = {(p.home, p.group, p.part, p.home_id): p for p in load_pieces()}
    rows = []
    for p in load_pieces():
        if p.group == "item" or p.home_id == p.new_id:
            continue
        kind = PALICO + WIRE_KINDS.index(p.part) if p.group == "palico" else p.equipment_type
        if p.suit:                              # MH4G has the other gender's under the new id: even ids are a woman's
            rows.append((kind, MALE if p.source % 2 else FEMALE, p.source, p.new_id, False))
        elif len(p.home_ids) == 2:              # the man's piece first
            rows += [(kind, gender, p.new_id, home, False) for gender, home in zip((MALE, FEMALE), p.home_ids)]
        else:
            twin = homes.get(("mh4u" if p.home == "mh4g" else "mh4g", p.group, p.part, p.home_id))
            if p.home == "mh4g" and twin is None:       # MH4U has no piece of its number, nor can draw it
                rows.append((kind, MALE | FEMALE, p.new_id, p.source, False))
            elif twin is None or twin.new_id != p.new_id:
                raise ValueError(f"{p.key}: no piece of the other game under the same two ids")
            elif p.home == "mh4u":
                rows.append((kind, MALE | FEMALE, p.source, p.new_id, True))
    return rows


def pieces_table(base: str) -> bytes:
    """Block ONLINE_PIECES (online.c exclusives_online_pieces) for a build of `base` ("mh4u", "mh4g")."""
    rows = _rows()
    if len(rows) > ONLINE_PIECES_ROOM:
        raise ValueError(f"exclusives online: {len(rows)} pieces for {ONLINE_PIECES_ROOM} places")
    out = b""
    for kind, genders, mh4u, mh4g, swap in rows:
        ours, theirs = (mh4u, mh4g) if base == "mh4u" else (mh4g, mh4u)
        out += struct.pack("<I", kind | genders << 5 | swap * SWAP | ours << 8 | theirs << 20)
    return out.ljust(4 * (ONLINE_PIECES_ROOM + 1), b"\0")


def _skill_row(rows: list[tuple], points: tuple) -> int:
    if points not in rows:
        rows.append(points)
    return rows.index(points)


def _plain_weapons(base: str, skills: list[tuple]) -> tuple[bytes, bytes]:
    """The lists of the kinsects and of the weapons, in the ids of a build of `base`."""
    rows = json.loads(PLAIN_FILE.read_text(encoding="utf-8"))["weapons"]
    pieces = {p.key: p for p in load_pieces() if p.group == "weapon"}
    if rows.keys() != pieces.keys():
        raise ValueError(f"{PLAIN_FILE.name}: {sorted(rows.keys() ^ pieces.keys())}")
    taken = {(p.equipment_type, i) for p in pieces.values() for i in (p.source, p.new_id)}
    kinsects = weapons = b""
    for key, p in pieces.items():
        row, piece = rows[key], p.source if p.home == base else p.new_id
        paired = p.source != p.new_id
        if (paired and row["id"] != p.source or not paired and (p.equipment_type, row["id"]) in taken
                or (p.equipment_type == GLAIVE) != ("kinsect" in row)):
            raise ValueError(f"{PLAIN_FILE.name}: {key}")
        # A cross-game send turns the reference afterwards. Name the receiver's weapon in local ids first.
        shown = p.new_id if paired and p.home == base else row["id"]
        points = [(37, row["expert"])] if "expert" in row else []
        if "element" in row:
            points.append(tuple(row["element"]))
        weapons += struct.pack("<H8B", piece | p.equipment_type << 8 | (p.home == "mh4g") << 13, shown,
                               _skill_row(skills, tuple(points)), *row["bytes"])
        if "kinsect" in row:
            kinsects += bytes([piece, *row["kinsect"]])
    return kinsects, weapons


def _armor_runs(base: str, pieces: bool) -> tuple[list[tuple[int, ...]], list[tuple]]:
    """Runs of local ids with the same skill rows and consecutive event substitutes.

    The first skill row supplements a missing local record. The second always describes the retail
    counterpart, even if this build has no record for it. Row zero gives no points.
    """
    data = json.loads(PLAIN_FILE.read_text(encoding="utf-8"))
    known = {key: tuple(map(tuple, row["skills"])) for row in data["armor"] for key in row["pieces"]}
    armor = {p.key: p for p in load_pieces() if p.group == "armor"}
    retail = {(p.home, p.part, i): p.key for p in armor.values() for i in p.home_ids}
    stand_ins = data["armor_as"]
    unpaired = {key for key, p in armor.items() if p.home_id == p.new_id or p.part == "waist"}
    if wrong := (set(stand_ins) ^ unpaired) | (known.keys() - armor.keys()):
        raise ValueError(f"{PLAIN_FILE.name}: {sorted(wrong)}")
    skills, runs = [()], []
    for home, kind, piece, key in sorted((p.home, p.equipment_type, i, key) for key, p in armor.items()
                                         for i in (p.home_ids if p.home == base else (p.new_id,))):
        p = armor[key]
        target = "mh4u" if home == "mh4g" else "mh4g"
        paired = p.source != p.new_id and key not in data["armor_as"]
        twin = ()
        if paired:
            # A merged record can name either retail slot. Both must give the same tracked points.
            rows = {known.get(retail[target, p.part, i], ()) for i in p.home_ids}
            if len(rows) != 1:
                raise ValueError(f"{PLAIN_FILE.name}: different retail skills by gender for {key}")
            twin, = rows
        shown = stand_ins.get(key, 0)
        if key in stand_ins and (not shown or any((game, p.part, shown) in retail for game in (home, target))):
            raise ValueError(f"{PLAIN_FILE.name}: unsafe stand-in for {key}")
        missing = () if pieces or home == base or p.suit else known.get(key, ())
        flags = kind | (home == "mh4g") << 3 | paired << 4 | p.suit << 5
        row = flags, _skill_row(skills, missing), _skill_row(skills, twin)
        if (runs and runs[-1][:3] == row and runs[-1][3] + runs[-1][4] == piece and runs[-1][4] < 7
                and (not shown or runs[-1][5] + runs[-1][4] == shown)):
            runs[-1] = (*row, runs[-1][3], runs[-1][4] + 1, runs[-1][5])
        else:
            runs.append((*row, piece, 1, shown))
    return runs, skills


def plain_table(base: str, pieces: bool) -> bytes:
    """Block ONLINE_PLAIN (online.h struct exclusives_online_plain) for a build of `base`; `pieces`: it has them."""
    data = json.loads(PLAIN_FILE.read_text(encoding="utf-8"))
    trees = bytes(data["trees"])
    cats = {p.key: p for p in load_pieces() if p.group == "palico" and p.source == p.new_id}
    if cats.keys() != data["palico_as"].keys():
        raise ValueError(f"{PLAIN_FILE.name}: missing or extra Palico substitutes")
    palico = b"".join(bytes([WIRE_KINDS.index(p.part) | (p.home == "mh4g") << 2, p.source, data["palico_as"][key]])
                      for key, p in cats.items())
    runs, gives = _armor_runs(base, pieces)
    kinsects, weapons = _plain_weapons(base, gives)
    if any(twin >= 32 for _, _, twin, _, _, _ in runs) or any(len(row) > PLAIN_POINTS for row in gives):
        raise ValueError(f"{PLAIN_FILE.name}: the skill rows do not fit")
    armor = b"".join(struct.pack("<BBHH", flags, count | twin << 3, first | row << 10, shown)
                     for flags, row, twin, first, count, shown in runs)
    skills = b"".join(b"".join(struct.pack("<Bb", *skill) for skill in row).ljust(2 * PLAIN_POINTS, b"\0")
                      for row in gives)
    out = bytes([pieces])
    for part, room, end in ((trees, PLAIN_TREES, 1), (kinsects, 4 * PLAIN_KINSECTS, 0),
                            (palico, 3 * PLAIN_CATS, 0), (armor, 6 * PLAIN_ARMOR, 6),
                            (skills, 2 * PLAIN_POINTS * PLAIN_SKILLS, 0), (weapons, 10 * PLAIN_WEAPONS, 10)):
        if len(part) > room:
            raise ValueError(f"exclusives online: {len(part)} bytes for the {room} of a list of {ONLINE_PLAIN}")
        out += part.ljust(room + end, b"\0")
    return out


def items_table() -> bytes:
    """Pairs work both ways. Bit 15 marks a substitute only for MH4U without the pieces."""
    swapped = [p for p in load_pieces() if p.group == "item" and p.source != p.new_id]
    ours, theirs = (sorted((p.source, p.new_id) for p in swapped if p.home == home) for home in ("mh4u", "mh4g"))
    single = {p.key: p.source for p in load_pieces() if p.group == "item" and p.home_id == p.new_id}
    stand_ins = json.loads(PLAIN_FILE.read_text(encoding="utf-8"))["items_as"]
    if ours != theirs or len(ours) + len(single) > ONLINE_ITEMS_ROOM or single.keys() != stand_ins.keys():
        raise ValueError("exclusives online: the games do not swap the same items")
    ours += [(source | 0x8000, stand_ins[key]) for key, source in single.items()]
    return b"".join(struct.pack("<HH", *pair) for pair in ours).ljust(4 * (ONLINE_ITEMS_ROOM + 1), b"\0")


def _looks(slot: str) -> list[tuple[int, int, int]]:
    """(the number in a MH4U build, in a MH4G one, way) of the looks of `slot` (a slot of the models' pack) that the two
    number otherwise: MH XX's, and those each game has and the other's build brings. `way`: 0 both; where one build has
    two numbers for a look, 1 only from MH4G to MH4U and 2 only back."""
    xx = {base: load_pack_ids(version=base).listed(slot) for base in ("mh4u", "mh4g")}
    brought = {base: {home: number for (s, home), number in model_numbers(base).items() if s == slot} for base in xx}
    there, rows = {number: xx["mh4g"][source] for source, number in xx["mh4u"].items()}, []
    for home, number in brought["mh4u"].items():
        if there.get(number, home) not in (home, number):   # MH XX's too: a MH4G build has it besides its own
            rows.append((number, there[number], 1))
        there[number] = home
    there |= brought["mh4g"]
    rows += [(mh4u, mh4g, 0) for mh4u, mh4g in there.items() if mh4u != mh4g]
    same = json.loads(MODEL_FILE.read_text(encoding="utf-8"))["mh4g_own"].get(slot, "")
    return rows + [(mh4u, mh4g, 2) for mh4u, mh4g in parse_ids(same).items()]


def _twins(base: str) -> dict[tuple[int, int], int]:
    """{(MH XX's number, the game's own): the armor's parts, a bit each, 0 a Palico's} of the looks of MH4U that MH XX
    has too and MH4G lacks. MH4U and a MH4G with the exclusives have them under the game's number, for MH XX's is left
    out as a repeat, and a MH4G without them under MH XX's: each takes the other's for its own."""
    gone, own, rows = load_mh4g()["gone"], model_numbers(base), {}
    for look in load_generated()["armor"]:
        if look["key"] in gone["armor"]:
            for part in look["pieces"]:
                xx = load_pack_ids(version=base).listed(ARMOR[part])
                for model in map(int, look["key"].split("-")):         # the man's and the woman's
                    if xx.get(model, model) != model:
                        pair = xx[model], own.get((ARMOR[part], model), model)
                        rows[pair] = rows.get(pair, 0) | 1 << STATE_PARTS.index(part)
    kept = {f"felyne-{number}": number for number in gone["felyne"]}
    for look, found in alike_on_mh4u()["felyne"]["hidden"].items():
        if found["kept"] in kept:
            rows[int(look.removeprefix("felyne-")), kept[found["kept"]]] = 0
    return rows


def looks_table(base: str) -> bytes:
    """Block ONLINE_LOOKS (online.c exclusives_online_looks) for a build of `base`. A row with both bits is of _twins:
    neither for what goes nor for what comes, but for layered_selector.c look_twin."""
    places: dict[tuple[int, ...], int] = {}
    for n, part in enumerate(STATE_PARTS):
        for row in _looks(ARMOR[part]):
            places[row] = places.get(row, 0) | 1 << n
    rows = [(*row, parts) for row, parts in places.items()]
    rows += [(*row, n | 1 << 5) for n, kind in enumerate(STATE_WEAPONS) for row in _looks(WEAPONS[kind])]
    twins = _twins(base)
    if len(rows) + len(twins) > ONLINE_LOOKS_ROOM:
        raise ValueError(f"exclusives online: {len(rows) + len(twins)} looks for {ONLINE_LOOKS_ROOM} places")
    out = b""
    for mh4u, mh4g, way, place in rows:
        ours, theirs = (mh4u, mh4g) if base == "mh4u" else (mh4g, mh4u)
        only = 0 if not way else 1 if (way == 1) == (base == "mh4u") else 2
        out += struct.pack("<I", ours | theirs << 10 | place << 20 | only << 26)
    for (xx, own), parts in twins.items():
        out += struct.pack("<I", xx | own << 10 | parts << 20 | 3 << 26)
    return out.ljust(4 * (ONLINE_LOOKS_ROOM + 1), b"\0")


def supports_online(code: bytes) -> bool:
    """True if the town's two calls and the chat's function are the update's."""
    return all(bl_target(code, at) == target for at, target in ((CARD, CARD_CALLS), (BOARD, BOARD_CALLS))) and \
        bytes(code[CHAT - BASE_ADDRESS:CHAT - BASE_ADDRESS + 4]) == CHAT_WORD


def patch_online(code: bytes, base: str, new_ids: Mapping[str, Sequence[int]] | None = None, tickets: bool = True,
                 layout: Layout | None = None) -> bytes:
    """`code` (the update's executable, extended) with the gear's way to other consoles: the Palicos' (`new_ids` is
    patch_felyne_wire's) and the ids of a member of the other game. For every build, whatever it adds. `base`: the
    game it is, "mh4u" or "mh4g".
    `tickets` indicates both games' pieces and tickets. A build without them reads the retail slots."""
    if not supports_online(code):
        raise CodeSpaceError("unexpected code where the hall's gear, Guild Cards, posted quests and chat go")
    layout = layout or load_layout()
    out = bytearray(patch_felyne_wire(code, new_ids, layout))
    layout.place(out, ONLINE_PIECES, pieces_table(base))
    layout.place(out, ONLINE_PLAIN, plain_table(base, tickets))
    layout.reserve(out, ONLINE_STATE)
    layout.place(out, ONLINE_TOWN)
    layout.place(out, ONLINE_ITEMS, items_table())
    layout.place(out, ONLINE_LOOKS, looks_table(base))
    layout.hook(out, CHAT, layout.symbol(CODE, "exclusives_online_chat"), original=CHAT_WORD, link=False)
    layout.hook(out, CARD, layout.symbol(ONLINE_TOWN, "exclusives_online_card"), calls=CARD_CALLS, guard=True)
    if tickets or base == "mh4u":  # MH4G posts can contain materials with no retail name in MH4U.
        layout.hook(out, BOARD, layout.symbol(ONLINE_TOWN, "exclusives_online_board"), calls=BOARD_CALLS, guard=True)
    return bytes(out)
