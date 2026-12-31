"""The retail models' rows in the same moved tables as the XX pack."""

import struct
from dataclasses import replace

from core.equipment.exclusives.models import WEAPONS, model_numbers
from core.equipment.exclusives.other_game import OTHER, OtherGame
from core.equipment.mhgen import equipment_pack as pack, felyne_pack as cats, tables
from core.game.executable import session
from core.game.executable.code_space import BASE_ADDRESS as BASE, Layout, load_layout

# The three U-only models are past the corresponding G table. First in-range model with the
# same type and mode bytes (equipment_data.md, Model loading). G's own rows exist on both bases.
G_DONORS = {("swo", 120): 2, ("hue", 98): 16, ("rod", 71): 22}
FIRST_CAT = 110


def _hair_donor(code: bytes, other: bytes, gender: str, source: int) -> int:
    """Compare all 28 hair/face words, never transplant an index onto another game's row grid."""
    row = tables._game_hair_row(other, gender, source)
    for donor in (source, *range(581)):
        if tables._game_hair_row(code, gender, donor) == row:
            return donor
    raise ValueError(f"{gender} helm {source} has no matching retail hair row")


def merged_needs(code: bytes, other: OtherGame, needs: tables.ExecutableNeeds | None = None):
    """Overlay only the imported rows, before a single call to tables.patch_executable."""
    needs = needs or tables.ExecutableNeeds({}, {}, {}, {})
    donors, effects = {}, {}
    cloth, sounds, hair = {}, {}, {}
    base = OTHER[other.kind]
    for (slot, source), target in model_numbers(base).items():
        if slot in WEAPONS.values():
            donors[slot, target] = G_DONORS[slot, source] if base == "mh4g" else source
            if slot in tables.EFFECT_TABLES:
                at = tables.EFFECT_SIZE * source
                effects[slot, target] = tables.game_effect_table(other.code, slot)[at:at + tables.EFFECT_SIZE]
        elif slot in pack.ARMOR_PARTS:
            for gender in pack.GENDERS:
                key = gender, slot, target
                cloth[key] = other.code[pack.CLOTH_TABLES[gender] - BASE + source] & pack.CLOTH_MASKS[slot]
                if slot == "helm":
                    hair[gender, target] = _hair_donor(code, other.code, gender, source)
                else:
                    # 582 is outside even the U movement-sound reader's bound.
                    row = tables.game_armor_sound_table(other.code, gender, slot)
                    sounds[key] = row[source] if source < len(row) else 0
    return replace(needs, donors=needs.donors | donors, effects=needs.effects | effects,
                   cloth=needs.cloth | cloth, armor_sounds=needs.armor_sounds | sounds, hair=needs.hair | hair,
                   hair_shown={k: v for k, v in needs.hair_shown.items() if k not in hair},
                   xx_gimmicks={k: v for k, v in needs.xx_gimmicks.items() if k not in donors},
                   xx_displays={k: v for k, v in needs.xx_displays.items() if k not in donors})


def _cat_tables(code: bytes, other: OtherGame, layout: Layout) -> bytes:
    """MH4G ends at 109. Reuse tables already moved by the ports or Layered Gear, else move them here."""
    if other.kind != "mh4u":
        # U's dummy slots already have the identical masks, cloth flags and bank paths.
        return code
    notes = session.current()
    if notes is None:
        raise ValueError("the Palico sound pointers require session.recording()")
    out = bytearray(code)
    for name, address, literals, width in (
        ("felyne_head_masks", cats.HEAD_MASKS, cats.HEAD_MASK_LITERALS, 2),
        ("felyne_body_masks", cats.BODY_MASKS, cats.BODY_MASK_LITERALS, 2),
        ("felyne_head_cloth", cats.HEAD_CLOTH, cats.HEAD_CLOTH_LITERALS, 1),
        ("felyne_sound_table", cats.SOUND_PATHS, cats.SOUND_PATH_LITERALS, 4),
    ):
        moved = layout.address(name)
        if name not in notes.placed:
            if width == 4:
                data = cats.moved_sound_table(code, (), 0)
                for i in range(FIRST_CAT):
                    session.note_version_copy(moved + 4 * i, address + 4 * i)
            elif width == 2:
                data = cats.moved_masks(code, address, {})
            else:
                data = cats.moved_head_cloth(code, ())
            layout.place(out, name, data)
            out = bytearray(tables.repoint(bytes(out), literals, address, moved))
        if any(struct.unpack_from("<I", out, at - BASE)[0] != moved for at in literals):
            raise ValueError(f"{name}: unexpected Palico table pointer")
        start, end = width * FIRST_CAT, width * cats.GAME_MODELS
        if width != 4:
            out[moved - BASE + start:moved - BASE + end] = other.code[address - BASE + start:address - BASE + end]
            continue
        paths = "exclusive_felyne_paths"
        layout.place(out, paths, b"".join(cats.SOUND_PATH.format(i).encode("ascii") + b"\0"
                                         for i in range(FIRST_CAT, cats.GAME_MODELS)))
        for i in range(FIRST_CAT, cats.GAME_MODELS):
            at = moved + width * i
            notes.version_copies.pop(at, None)
            struct.pack_into("<I", out, at - BASE, layout.address(paths) + (i - FIRST_CAT) * cats.SOUND_SLOT)
            session.note_pointer(at)
    return bytes(out)


def patch_models(code: bytes, other: OtherGame, needs: tables.ExecutableNeeds | None = None,
                 layout: Layout | None = None) -> bytes:
    """Replace the hunter pack patch, after all Palico pack patches. Pass the final pack's needs, or None."""
    layout = layout or load_layout()
    code = tables.patch_executable(code, merged_needs(code, other, needs), layout, scaled=True)
    return _cat_tables(code, other, layout)
