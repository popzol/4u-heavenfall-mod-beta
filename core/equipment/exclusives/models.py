"""Append-only model numbers. Both editions and every choice of pack use the same destinations."""

import json
import re
import struct
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache
from pathlib import Path

from core.equipment.exclusives.other_game import OTHER, OtherGame
from core.equipment.exclusives.pieces import TABLES, Piece, pieces_for
from core.equipment.mhgen import convert, equipment_pack as pack, sound
from core.equipment.new_gear import felyne_data
from core.game.data.paths import CURATED_DIR
from core.game.files.arc import parse_arc, write_arc

MODEL_FILE = CURATED_DIR / "exclusive_models.json"
ARMOR = dict(zip(("head", "body", "arms", "waist", "legs"), pack.ARMOR_PARTS))
PALICO = {"head": "o_helm", "body": "o_body", "weapon": "o_we"}
WEAPONS = {key: pack.WEAPON_FOLDERS[folder] for key, folder in pack.CLASS_FOLDERS.items()}
_active = ContextVar("exclusive_base", default=None)


@contextmanager
def installed(base: str):
    """Scope the pack planner and the Layered Gear data readers to a two-game run."""
    if base not in OTHER:
        raise ValueError(f"unknown base game {base!r}")
    token = _active.set(base)
    try:
        yield
    finally:
        _active.reset(token)


def active_base() -> str | None:
    return _active.get()


@cache
def _numbers(base):
    rows = json.loads(MODEL_FILE.read_text(encoding="utf-8"))[base]
    return {(slot, source): model for slot, row in rows.items() for source, model in pack.parse_ids(row).items()}


def model_numbers(base: str) -> dict[tuple[str, int], int]:
    """(Pack slot, home model) -> installed number. Palico slots are o_helm/o_body/o_we, kinsects mus."""
    return _numbers(base).copy()


def reserved(slot: str) -> dict[int, int]:
    """Installed number -> home source. An XX twin may keep its own pinned row."""
    base = active_base()
    return {m: n for (s, n), m in _numbers(base).items() if s == slot} if base else {}


def shuffle_models(base: str, extra=None):
    """Augment a pack's ExtraModels when the randomizer catalog lacks the imported records."""
    from core.randomizer.equipment.models import ExtraModels
    extra = extra or ExtraModels()
    weapons = dict(extra.weapons)
    armor = {part: group.copy() for part, group in extra.armor.items()}
    classes = {slot: key for key, slot in WEAPONS.items()}
    parts = {slot: key for key, slot in ARMOR.items()}
    for (slot, source), target in model_numbers(base).items():
        if slot in classes:
            key = classes[slot]
            if target not in weapons.get(key, ()):
                weapons[key] = (*weapons.get(key, ()), target)
        if slot in parts:
            group = armor.setdefault(parts[slot], {})
            if target not in group.values():
                group[f"exclusive{source}"] = target
    return ExtraModels(weapons, armor)


def model_slot(piece: Piece) -> str:
    return {"armor": ARMOR, "weapon": WEAPONS, "palico": PALICO}[piece.group][piece.part]


def model_fields(piece: Piece, locations):
    """Canonical offsets of I1's model fields. Only the added gender of a native suit changes."""
    table = TABLES[piece.group, piece.part]
    if piece.group == "armor":
        for i, gender in enumerate(pack.GENDERS):
            yield gender, table.offset + piece.new_id * table.record_size + i * 2
    elif piece.group == "weapon":
        yield "", table.stats_offset + piece.new_id * table.record_size + (0 if table.ranged else 4)
    else:
        yield "", locations[piece.part].offset + piece.new_id * table.record_size


def apply_models(code: bytes, base: str, other: OtherGame, *, extended: bool = False) -> bytes:
    """Run after records.apply with the same extended flag and before shuffling."""
    if other.kind != OTHER[base]:
        raise ValueError("the base and second game must differ")
    numbers = model_numbers(base)
    locations = felyne_data.locate(code)
    out = bytearray(code)
    for piece in pieces_for(base, extended=extended):
        if piece.group == "item":
            continue
        slot = model_slot(piece)
        for gender, at in model_fields(piece, locations):
            if gender:
                home = max(other.tables.armor[piece.part][i]["model_" + gender] for i in piece.home_ids)
                if not home:
                    continue
            elif piece.group == "palico":
                home = other.tables.palico[piece.part][piece.source]["model"]
            else:
                home = other.tables.weapons[piece.part][piece.source]["model"]
            if struct.unpack_from("<H", code, at)[0] != home:
                raise ValueError(f"{piece.key}: expected the imported model {home} before remapping")
            if (slot, home) not in numbers:
                raise ValueError(f"{base}: no approved model number for {slot} {home}")
            struct.pack_into("<H", out, at, numbers[slot, home])
    return bytes(out)


def archive_name(slot: str, model: int, gender: str = "") -> str:
    if slot in pack.ARMOR_PARTS:
        return pack.mh4u_armor_file(gender, slot, model)
    prefix = "" if slot in PALICO.values() else "pl_"
    return f"data/{prefix}{slot}{model:03d}.arc"


def archives(base: str):
    """Output path, other game's path and the two numbers. The 4U DLC paths lose loc/ on 4G."""
    for (slot, source), target in model_numbers(base).items():
        for gender in pack.GENDERS if slot in pack.ARMOR_PARTS else ("",):
            path = archive_name(slot, source, gender)
            yield (archive_name(slot, target, gender), ("loc/" if base == "mh4g" else "") + path,
                   slot, source, target)


def remap_archive(data: bytes, slot: str, source: int, target: int) -> bytes:
    """Move the private resources together. Both player base archives supply the common skin textures."""
    arc = parse_arc(data)
    number = re.compile(rf"(?<=[a-z]){source:03d}(?=_|\\|$)")
    rename_sound = sound.sound_renamer(slot, source, pack.sound_number(target))

    def rename(name):
        name = name.removeprefix("loc\\")
        if name.startswith("sound\\se\\pl\\wp\\"):
            return rename_sound(name)
        if "\\common\\" in name:
            return name
        return number.sub(f"{target:03d}", name)

    for entry in arc.entries:
        entry.name = rename(entry.name)
        if entry.type_hash == convert.MRL:
            entry.data = convert.rename_mrl_textures(entry.data, rename)
        elif entry.type_hash in (sound.SOUND_BANK, sound.SOUND_REQUEST):
            # The game reads both in order, a path up to its zero and what follows: a shorter path leaves no gap, or
            # MH4G asks for a sound of no class and stops.
            entry.data = re.sub(rb"(?:loc\\)?sound\\se\\[ -~]+(?=\0)",
                                lambda match: rename(match[0].decode("ascii")).encode("ascii"), entry.data)
    return write_arc(arc)


def write_archives(mod_dir: Path, base: str, other: OtherGame) -> list[str]:
    """After pack files, including on repair. Return the paths relative to RomFS for the run's manifest."""
    if other.kind != OTHER[base]:
        raise ValueError("the base and second game must differ")
    root = mod_dir / "romfs"
    (root / "data").mkdir(parents=True, exist_ok=True)
    written = []
    for path, home, slot, source, target in archives(base):
        data = other.romfs.read_base(home)
        if source != target or home != path:
            data = remap_archive(data, slot, source, target)
        (root / path).write_bytes(data)
        written.append(path)
    return written
