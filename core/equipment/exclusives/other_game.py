"""Read a retail base game, including recipes outside the canonical image's table lengths."""

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from core.equipment.new_gear.new_texts import LISTS
from core.equipment.tables.layout import ARMOR_RECIPES, PALICO_TABLES, RECIPE_RECORD_SIZE, WEAPON_RECIPES
from core.equipment.tables.records import CreateRecipe
from core.equipment.tables.tables import EquipmentTables
from core.game.executable import titles
from core.game.executable.canonical import BASE
from core.game.executable.containers import ExtractError
from core.game.executable.player_code import PlayerCode, open_code
from core.game.executable.romfs import RomFS
from core.game.executable.versions import UnsupportedVersion, VersionMap
from core.game.files import game_layout
from core.game.files.arc.arc import parse_arc
from core.game.files.text.lmd import Lmd, parse_lmd

LAYOUTS = {"mh4u": game_layout.MH4U, "mh4g": game_layout.MH4G}
OTHER = {"mh4g": "mh4u", "mh4u": "mh4g"}
REQUIRED = {"mh4g": "MH4G 1.2 (Japan, Rev 1)", "mh4u": "MH4U (Europe or USA)"}


def whole_recipes(code: bytes, version: VersionMap, offset: int) -> list[CreateRecipe]:
    """Read through the native terminator. Offsets in the returned records are for identification only."""
    address = version.to_version(BASE + offset)
    if address is None:
        raise ValueError(f"{version.key}: no recipe table at {offset:#x}")
    start = address - BASE
    out = []
    for at in range(start, len(code), RECIPE_RECORD_SIZE):
        if code[at] == 0xFF:
            return out
        out.append(CreateRecipe(offset + at - start, code[at:at + RECIPE_RECORD_SIZE]))
    raise ValueError(f"{version.key}: missing recipe end at table {offset:#x}")


def whole_tables(player: PlayerCode) -> EquipmentTables:
    """Retail tables for reading. Never write these back over the shorter canonical recipe tables."""
    tables = EquipmentTables.read(player.image)
    if player.version.key == "jpn_base":
        tables.armor_recipes = whole_recipes(player.original, player.version, ARMOR_RECIPES[0])
        tables.weapon_recipes = whole_recipes(player.original, player.version, WEAPON_RECIPES[0])
        for table in PALICO_TABLES:
            tables.palico_recipes[table.key] = whole_recipes(player.original, player.version, table.recipe_offset)
    return tables


def messages(arc: bytes, lang: str, *, descriptions: bool = False) -> dict[str, Lmd]:
    """Gear and item lists keyed as in new_texts.LISTS."""
    files = {e.name.split("\\")[-1]: e for e in parse_arc(arc).entries}
    return {key: parse_lmd(files[f"{info.exp_stem if descriptions else info.name_stem}_{lang}"].data)
            for key, info in LISTS.items() if key != "talisman"}


def messages_of(arc: bytes, lang: str, stem: str) -> Lmd:
    """One message file of a core_common.arc."""
    return parse_lmd(next(e.data for e in parse_arc(arc).entries if e.name.endswith(f"\\{stem}_{lang}")))


@dataclass
class OtherGame:
    kind: str
    player: PlayerCode
    romfs: RomFS

    @classmethod
    def open(cls, path: Path, base: str) -> "OtherGame":
        if base not in OTHER:
            raise ValueError(f"unknown base game {base!r}")
        kind = OTHER[base]
        need = f"second game for {base}: use a decrypted {REQUIRED[kind]} base game"
        title = titles.file_title(path)
        region = titles.mh4u_region(title) if title else None
        if not region or (region == titles.JPN) != (kind == "mh4g"):
            raise ValueError(f"{need}, got title {title or 'unknown'}")
        try:
            player = open_code(path)
            romfs = RomFS(path)
        except (UnsupportedVersion, ExtractError, OSError) as exc:
            raise ValueError(f"{need}: {exc}") from exc
        if player.version.key != f"{region}_base" or player.version.title_id != title:
            raise ValueError(f"{need}, unexpected revision or region {player.version.key}")
        return cls(kind, player, romfs)

    @property
    def code(self) -> bytes:
        return self.player.image

    @cached_property
    def tables(self) -> EquipmentTables:
        return whole_tables(self.player)

    def common(self, lang: str) -> bytes:
        layout = LAYOUTS[self.kind]
        if lang not in layout.languages:
            raise ValueError(f"{self.kind} has no {lang} files")
        return self.romfs.read_base(layout.lang_arc(lang, "core_common.arc"))

    def names(self, lang: str) -> dict[str, list[str]]:
        """List key (head, great_sword, felyne_head, item, ...) -> names by id."""
        return {key: [lmd.message(i) for i in range(lmd.message_count)]
                for key, lmd in messages(self.common(lang), lang).items()}
