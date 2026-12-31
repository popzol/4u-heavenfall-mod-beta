"""The other game's Insect Glaives and their kinsects.

Glaives 38, 133 and 134 of each game come with a kinsect of their own (24, 33 and 34), which the game never changes and
names in its code. MH4U's 24 and 34 are empty, so MH4G's records go there. Kinsect 33 is the Clockmaster on MH4U and
another one on MH4G: the glaive with the other game's (135) keeps number 33 in the save, as at home, and kinsects.c
answers for it by the glaive.
"""

import json
import struct

from core.equipment.exclusives.models import model_numbers
from core.equipment.exclusives.other_game import LAYOUTS, OtherGame, messages_of
from core.equipment.exclusives.pieces import pieces_for
from core.equipment.exclusives.room import KINSECT_EFFECTS_BYTES, KINSECT_MODELS, KINSECTS_BYTES
from core.game.data.paths import CURATED_DIR
from core.game.executable import session
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout
from core.game.files.text.common_texts import CommonTexts

CODE, DATA, EFFECT_BLOCK = "exclusive_kinsects_code", "exclusive_kinsects", "exclusive_kinsect_effects"
NAMES = CURATED_DIR / "exclusive_kinsects.json"
NAME_STEM = "InsectName"
SPECIES = {38: 24, 133: 33, 134: 34}    # glaive: its kinsect (FUN_002f2aa4 and FUN_002f2a24, in both games)
TABLE, ROW, COUNT = 0xF58A02, struct.Struct("<7H"), 35      # a record: model, ..., power, stamina, speed, class, traits
EMPTY = (1, 0, 60, 60, 60, 0, 0)        # MH4U's 24 and 34
NEW_NAME = COUNT                        # the first message past the game's own

# The colour of a kinsect's effects, a byte per kinsect model (FUN_00cbe010, FUN_00cbfcfc): MH4U has 33, MH4G one less,
# so on MH4G both functions read MH4U's. MH4G's table and its two literals (holes of the canonical image)
EFFECTS, EFFECT_MODELS = 0xDF9244, 33
MH4G_EFFECTS, MH4G_EFFECT_LITERALS = 0xDCC9B0, (0xC961D4, 0xC97E6C)

# canonical address: (the word there, kinsects.s's hook, a call)
HOOKS = {
    0x2F2740: (0xE1D400B2, "ex_glaive_id_r4", True),
    0x2F9A88: (0xE1D400B2, "ex_glaive_id_r4", True),
    0x2F3CAC: (0xE1D700B2, "ex_glaive_id_r7", True),
    0x2F2A4C: (0xE3500000, "ex_glaive_like_r5", True),
    0x2F2AE8: (0xE3500000, "ex_glaive_like_r8", True),
    0x2F1EEC: (0xE1A04001, "ex_kinsect_note", True),
    0x2F6C04: (0xE1A04001, "ex_kinsect_note", True),
    0x2F5328: (0xE1D000BC, "ex_kinsect_traits_r0", True),
    0x2F60B0: (0xE1D040BC, "ex_kinsect_traits_r4", True),
    0x2F259C: (0xE35A0000, "ex_kinsect_colour", True),
    0x2F547C: (0xE1A00006, "ex_kinsect_model", True),
    0x5A9718: (0xE24DD00C, "ex_kinsect_name", True),
    0x2F6BBC: (0xE3510023, "ex_kinsect_stat", False),
}


def record(game: OtherGame, species: int) -> tuple[int, ...]:
    """A kinsect's record as its own executable has it (the canonical image leaves out the rows that differ)."""
    table = game.player.version.to_version(TABLE)
    if table is None:
        raise ValueError(f"{game.player.version.key}: no kinsect table")
    return ROW.unpack_from(game.player.original, table - BASE_ADDRESS + ROW.size * species)


def glaives(base: str) -> dict[int, int]:
    """Installed glaive -> its id at home, of the imported glaives with a kinsect of their own."""
    return {p.new_id: p.source for p in pieces_for(base) if p.part == "insect_glaive" and p.source in SPECIES}


def patch_kinsects(code: bytearray, base: OtherGame, other: OtherGame, layout: Layout) -> None:
    """The imported glaives get their own kinsects: number, statistics, traits, colour and model."""
    numbers = model_numbers(base.kind)
    models, borrowed = [], []
    for glaive, home in glaives(base.kind).items():
        row = record(other, SPECIES[home])
        row = (numbers["mus", row[0]], *row[1:])
        models.append((glaive, row[0]))
        if glaive != home:
            borrowed.append((glaive, home, SPECIES[home], NEW_NAME, *row))
            continue
        at = TABLE - BASE_ADDRESS + ROW.size * SPECIES[home]
        if ROW.unpack_from(code, at) != EMPTY:
            raise CodeSpaceError(f"kinsect {SPECIES[home]} is not empty")
        ROW.pack_into(code, at, *row)
    (one,) = borrowed
    models += [(0, 0)] * (KINSECT_MODELS - len(models))
    data = struct.pack(f"<12H{2 * KINSECT_MODELS}H", *one, 0, *(n for pair in models for n in pair))
    if len(data) != KINSECTS_BYTES:
        raise ValueError(f"exclusive kinsects: {len(data)} bytes, {KINSECTS_BYTES} declared")
    layout.reserve(code, "exclusive_kinsect_last")
    layout.place(code, CODE)
    layout.place(code, DATA, data)
    for at, (word, label, call) in HOOKS.items():
        layout.hook(code, at, layout.symbol(CODE, label), original=struct.pack("<I", word), link=call)
    if base.kind == "mh4g":
        start = EFFECTS - BASE_ADDRESS
        layout.place(code, EFFECT_BLOCK, other.code[start:start + EFFECT_MODELS].ljust(KINSECT_EFFECTS_BYTES, b"\0"))
        for at in MH4G_EFFECT_LITERALS:
            session.note_version_only("jpn_base", at, MH4G_EFFECTS, layout.address(EFFECT_BLOCK))


def put_name(edits: CommonTexts, base: str, other: OtherGame, languages: list[str]) -> None:
    """The name of the kinsect of the glaive that shares its number with one of the base's."""
    ours = json.loads(NAMES.read_text(encoding="utf-8"))[base]
    species = next(SPECIES[home] for glaive, home in glaives(base).items() if glaive != home)
    texts = {lang: messages_of(other.common(lang), lang, NAME_STEM).message(species)
             if lang in LAYOUTS[other.kind].languages else ours[lang] for lang in languages}
    texts.setdefault("eng", texts[languages[0]])
    edits.put(NAME_STEM, NEW_NAME, texts)
