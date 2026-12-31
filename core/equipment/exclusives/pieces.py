"""The saved ids of the collaboration pieces. No game records live in this table."""

import json
import re
from dataclasses import dataclass
from functools import cache

from core.equipment.tables.item_data import NONE_ID
from core.equipment.tables.layout import ARMOR_PARTS, PALICO_TABLES, WEAPON_CLASSES
from core.game.data.paths import CURATED_DIR

FILE = CURATED_DIR / "exclusives.json"
TABLES = {(group, row.key): row for group, rows in (("weapon", WEAPON_CLASSES), ("armor", ARMOR_PARTS),
                                                   ("palico", PALICO_TABLES)) for row in rows}
SUITS = {"head": 862, "body": 866, "arms": 850, "legs": 858}


@dataclass(frozen=True)
class Piece:
    key: str
    group: str
    part: str
    home: str
    home_id: int | tuple[int, int]
    new_id: int

    @property
    def home_ids(self) -> tuple[int, ...]:
        return self.home_id if isinstance(self.home_id, tuple) else (self.home_id,)

    @property
    def source(self) -> int:
        return self.home_ids[0]

    @property
    def list_key(self) -> str:
        return f"felyne_{self.part}" if self.group == "palico" else self.part

    @property
    def equipment_type(self) -> int:
        return TABLES[self.group, self.part].recipe_type

    @property
    def suit(self) -> bool:
        first = SUITS.get(self.part)
        return self.home == "mh4u" and self.group == "armor" and first is not None and first <= self.source < first + 4

    @property
    def extended(self) -> bool:
        return self.group == "palico" and self.new_id >= TABLES[self.group, self.part].count


def check(pieces: tuple[Piece, ...]) -> None:
    seen = set()
    for p in pieces:
        if p.home not in ("mh4u", "mh4g") or not re.fullmatch(r"[a-z0-9_]+/[a-z0-9_]+", p.key):
            raise ValueError(f"invalid exclusive {p}")
        prefix = f"palico_{p.part}" if p.group == "palico" else p.part
        if p.key.partition("/")[0] != prefix:
            raise ValueError(f"{p.key}: wrong list for {p.part}")
        if (p.group, p.part) == ("item", "item"):
            count = NONE_ID
        elif (p.group, p.part) in TABLES:
            count = TABLES[p.group, p.part].count
        else:
            raise ValueError(f"{p.key}: unknown equipment list")
        if isinstance(p.home_id, tuple) and (len(p.home_id) != 2 or p.home != "mh4g" or p.group != "armor"):
            raise ValueError(f"{p.key}: only a pair of MH4G armor pieces can merge")
        if not all(type(i) is int and 0 < i < count for i in p.home_ids):
            raise ValueError(f"{p.key}: invalid home id")
        if type(p.new_id) is not int or not (0 < p.new_id < count or
                                            p.extended and 37 <= p.new_id - count <= (37 if p.part == "head" else 40)):
            raise ValueError(f"{p.key}: invalid destination")
        if p.suit and p.new_id != p.source + 4:
            raise ValueError(f"{p.key}: missing MH4G suit counterpart")
        for value in (p.key, ("new", p.home, p.list_key, p.new_id),
                      *(("source", p.home, p.list_key, i) for i in p.home_ids)):
            if value in seen:
                raise ValueError(f"{p.key}: duplicate {value}")
            seen.add(value)


@cache
def load_pieces() -> tuple[Piece, ...]:
    rows = json.loads(FILE.read_text(encoding="utf-8"))
    for row in rows:
        if isinstance(row["home_id"], list):
            row["home_id"] = tuple(row["home_id"])
    pieces = tuple(Piece(**row) for row in rows)
    check(pieces)
    return pieces


def pieces_for(base: str, *, extended: bool = True) -> tuple[Piece, ...]:
    """The imports for this base. `extended` False: without the Palico pieces past the game's count (palicos.py)."""
    if base not in ("mh4g", "mh4u"):
        raise ValueError(f"unknown base game {base!r}")
    return tuple(p for p in load_pieces() if p.home != base and (extended or not p.extended))


def item_ids(base: str) -> dict[int, int]:
    return {p.source: p.new_id for p in pieces_for(base) if p.group == "item"}


def empty(name: str) -> bool:
    return not name or name.lower().startswith(("dummy", "ダミー")) or name in ("-", "Invalid Message")


def check_places(pieces: tuple[Piece, ...], names: dict[str, list[str]]) -> None:
    """Check original names. Empty slots may have nonzero records, even a working item."""
    for p in pieces:
        if not p.extended and not p.suit and not empty(names[p.list_key][p.new_id]):
            raise ValueError(f"{p.key}: {p.list_key} {p.new_id} is occupied")
