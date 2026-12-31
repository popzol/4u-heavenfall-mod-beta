"""What the game's code gives a weapon's model or a Palico piece's id by a fixed number, for the exclusives under other
numbers. The sound files, the effect bytes and the gimmicks go by
tables instead (model_tables.py)."""

import struct

from core.equipment.exclusives.models import WEAPONS, model_numbers
from core.equipment.exclusives.pieces import pieces_for
from core.equipment.exclusives.room import EFFECT_CASES, EFFECT_WEAPONS, EFFECTS_BYTES
from core.equipment.mhgen.tables import SOUND_CLASSES
from core.game.executable import session
from core.game.executable.code_space import CodeSpaceError, Layout, branch_word

CODE, DATA = "exclusive_effects_code", "exclusive_effects"
NO_SUIT = 0xFFFF
KINDS = {"body": 0, "head": 1, "weapon": 2}         # a Palico piece as the game's code passes it
# Whole suits: the bodies of FUN_002f8930 (by home id) the other game's code does not name
SUITS = {"mh4g": (67, 160), "mh4u": (159,)}
# The pieces of MH4U with a case MH4G lacks -> a piece whose case both have and does the same: the coat's colour on
# layer 2 of the model (Chun-Li's and Dante's bodies, as Sonic's), part 1 hidden (Alastor, as the Magical Baton)
CASES = {("body", 66): 169, ("body", 67): 169, ("weapon", 72): 172}

# canonical address: (the word there, effects.s's hook, a call)
HOOKS = {
    0x326E40: (0xE5C4003E, "ex_effect_model", True),
    0x324C80: (0xE5C40037, "ex_bow_draw", True),
    **{at: (0xE20000FF, "ex_bow_model", True) for at in (0xC70040, 0xC711A8, 0xC72170, 0xCB3C8C, 0xCB3D2C, 0xCB4CF4)},
    0x30C760: (0xE3500076, "ex_hands_sound", True),
    0x2F8944: (0xE1D100B2, "ex_felyne_suit", False),
}
# MH4G's own places of the cases (its three functions are holes of the canonical image): (address, word, hook)
MH4G_CASES = ((0x67610C, 0xE5D30000, "ex_felyne_case_r3"), (0x6764A8, 0xE5D30000, "ex_felyne_case_r3"),
              (0x675F68, 0xE5D20000, "ex_felyne_case_r2"))


def moved_weapons(base: str) -> list[tuple[int, int, int]]:
    """(class number, home model, installed model) of the hunters' weapons whose model has another number here."""
    slots = set(WEAPONS.values())
    return [(SOUND_CLASSES[slot], home, model) for (slot, home), model in model_numbers(base).items()
            if slot in slots and home != model]


def _table(base: str) -> bytes:
    weapons = moved_weapons(base)
    palicos = {(p.part, p.source): p.new_id for p in pieces_for(base) if p.group == "palico"}
    home = "mh4g" if base == "mh4u" else "mh4u"
    suits = [palicos["body", i] for i in SUITS[home]]
    cases = [(KINDS[part], palicos[part, i], KINDS[part], like) for (part, i), like in CASES.items()] \
        if home == "mh4u" else []
    if len(suits) > 2 or len(weapons) >= EFFECT_WEAPONS or len(cases) >= EFFECT_CASES:
        raise CodeSpaceError("the exclusives' effects past their room (room.EFFECT_WEAPONS, EFFECT_CASES)")
    return (struct.pack("<2H", *suits, *[NO_SUIT] * (2 - len(suits)))
            + b"".join(struct.pack("<BBH", *row) for row in weapons).ljust(4 * EFFECT_WEAPONS, b"\0")
            + b"".join(struct.pack("<BxHBxH", *row) for row in cases).ljust(8 * EFFECT_CASES, b"\0"))


def patch_effects(code: bytearray, base: str, layout: Layout) -> None:
    data = _table(base)
    if len(data) != EFFECTS_BYTES:
        raise CodeSpaceError(f"exclusive effects: {len(data)} bytes, {EFFECTS_BYTES} declared")
    layout.place(code, CODE)
    layout.place(code, DATA, data)
    for at, (word, label, call) in HOOKS.items():
        layout.hook(code, at, layout.symbol(CODE, label), original=struct.pack("<I", word), link=call)
    if base == "mh4g":
        for at, word, label in MH4G_CASES:
            hook = struct.unpack("<I", branch_word(at, layout.symbol(CODE, label), link=True))[0]
            session.note_version_only("jpn_base", at, word, hook)
