"""The battle queue of a build with battle music and
the numbers its executable and menu need.

`battle_build` adds to `bgm_bat`, in every ARC that holds it, at the end: a request for each track the Jukebox's build
has, a silent marker, and the slots of the player's own songs (custom/slots.py). Each is a copy of request LIKE at
PRIORITY. A track's stream entry and level are the ones the Jukebox's own queue was built with, so both queues play the
same songs the same way; the songs' files are the Jukebox's. It must run after every other writer of the queue: the
requests are appended, and a writer may count the game's own.

`battle_plan` gives the same numbers without the files, for an executable patched before the last writers have run.
Shared with Heavenfall Beta: what the monsters and maps a run adds know comes as arguments."""

from __future__ import annotations

import json
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from core.game.data.paths import CURATED_DIR
from core.music.audio.strq import add_streams, parse_strq, queue_archives, read_queue, volume
from core.music.custom import slots
from core.music.jukebox.build import JukeboxBuild
from core.music.jukebox.patch import NO_REQUEST, TRACK_ROOM
from core.music.jukebox.queue import LOBBY_QUEUE

BATTLE_QUEUE = "sound\\bgm\\battle\\bgm_bat"
RULES_FILE = CURATED_DIR / "battle_music.json"
LIKE = 0x0B                     # the request every new one copies: the themes' group, voice and fades
PRIORITY_WORD = 6
PRIORITY = 0xFFFF0032           # word 6 of a new request: a field theme's priority, 0x32
MONSTER_IDS, MAP_IDS = 256, 64  # the ids the saved block has an assignment for
FIRST_ADDED_MONSTER, FIRST_ADDED_MAP = 124, 22      # the first ids that are not the game's own
MONSTER_NAMES, MAP_NAMES = "emName", "mapName"      # the message files of core_common.arc with the names


class BattleBuildError(ValueError):
    """The build and the curated rules do not agree: a monster or a map without a rule, a slot without a request."""


@dataclass(frozen=True)
class Row:
    """A row of the menu: the monster's or map's id and its name, message `message` of `<file>_<lang>` in each
    language's core_common.arc."""
    id: int
    file: str
    message: int


@dataclass(frozen=True)
class BattleNumbers:
    """What the executable and the menu take from the build; two builds with equal numbers patch it the same.

    `requests`: TRACK_ROOM entries, a track id's request of bgm_bat or NO_REQUEST (the slots' ids included);
    `silent`: the silent marker's request; `default_track`: the track id of the maps without battle music, 0 for none;
    `first_custom`, `custom_slots`: the slots' first track id and their count; `monster_bits`, `map_bits`: a bit per id
    that follows the assignments (id n: bit n % 8 of byte n / 8); `monsters`, `maps`: the menu's rows, in order;
    `shared_rows`: (second body's id, id whose row it follows); `own_song_only`: monsters only their own assignment
    gives a song; `map_queue_themes`: monsters whose own theme is a request of the map's queue."""
    requests: tuple[int, ...]
    silent: int
    default_track: int
    first_custom: int
    custom_slots: int
    monster_bits: bytes
    map_bits: bytes
    monsters: tuple[Row, ...]
    maps: tuple[Row, ...]
    shared_rows: tuple[tuple[int, int], ...]
    own_song_only: tuple[int, ...]
    map_queue_themes: tuple[int, ...]


@dataclass(frozen=True)
class BattleBuild:
    """The battle queue of a build: its numbers and the RomFS files (none in a plan)."""
    made: BattleNumbers
    files: Mapping[str, bytes] = field(repr=False)

    def numbers(self) -> BattleNumbers:
        return self.made


@cache
def load_rules() -> Mapping:
    """curated/battle_music.json."""
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def monster_rows(added: Mapping[int, int], rules: Mapping) -> tuple[Row, ...]:
    """The large monsters of the build, in the curated order: the game's and those of `added` ({id: its message of
    emName}, the monsters the run adds). An added one the rules do not name is refused."""
    shared = {int(body) for body in rules["shares_row"]}
    unknown = set(added) - set(rules["monsters"]) - set(rules["no_row"]) - shared
    if unknown:
        raise BattleBuildError(f"{RULES_FILE.name} has no place for monster(s) {sorted(unknown)}")
    return tuple(Row(i, MONSTER_NAMES, added.get(i, i)) for i in rules["monsters"]
                 if i < FIRST_ADDED_MONSTER or i in added)


def map_rows(added: Collection[int], rules: Mapping) -> tuple[Row, ...]:
    """The hunting maps of the build, in the curated order: the game's and the new maps `added`."""
    unknown = set(added) - set(rules["maps"])
    if unknown:
        raise BattleBuildError(f"{RULES_FILE.name} has no place for map(s) {sorted(unknown)}")
    return tuple(Row(i, MAP_NAMES, i) for i in rules["maps"] if i < FIRST_ADDED_MAP or i in added)


def menu_rows(added: Mapping[int, int] | None = None, maps: Collection[int] = (),
              rules: Mapping | None = None) -> tuple[tuple[Row, ...], tuple[Row, ...]]:
    """The rows of the Jukebox's Battle lists, the hunting maps' and the large monsters': the ones battle_build gives
    for the same `added`, `maps` and `rules`."""
    rules = rules or load_rules()
    return map_rows(maps, rules), monster_rows(added or {}, rules)


def id_bits(ids: Iterable[int], count: int) -> bytes:
    """`count` bits, set for each of `ids`: id n is bit n % 8 of byte n / 8."""
    bits = bytearray(count // 8)
    for i in ids:
        if not 0 <= i < count:
            raise BattleBuildError(f"id {i} is not in 0-{count - 1}")
        bits[i // 8] |= 1 << i % 8
    return bytes(bits)


def default_track(jukebox: JukeboxBuild, rules: Mapping) -> int:
    """The track a monster without a theme fights to where the game has no battle music: the rules' track, or the one
    that holds the same recording (`same_as`: the build then lists only that one, the game's own in a build without
    MH XX's songs). 0 when the build has neither."""
    track = jukebox.catalogue.track(rules["default_track"])
    return next((i for i in (track.id, track.same_as) if i in jukebox.requests), 0)


def queue_tracks(jukebox: JukeboxBuild) -> list[dict]:
    """What the battle queue gets, in order, as strq.add_streams takes it: the Jukebox's tracks, the silent marker (no
    id; no path: it goes on request LIKE's stream) and the slots, with their entries and levels in the Jukebox's
    queue."""
    lobby = parse_strq(read_queue(jukebox.files.__getitem__, LOBBY_QUEUE))

    def song(track_id: int) -> dict:
        request = lobby["requests"][jukebox.requests[track_id]]
        entry = lobby["streams"][request["stream"]]
        return {"id": track_id, "path": entry["path"], "entry": entry, "db": volume(request)}
    custom = [slots.first_id() + slot for slot in range(slots.slot_count())]
    missing = [i for i in custom if i not in jukebox.requests]
    if missing:
        raise BattleBuildError(f"the Jukebox's queue lacks the slots {missing[0]}-{missing[-1]}")
    return [*(song(t.id) for t in jukebox.tracks), {"id": None, "path": None}, *(song(i) for i in custom)]


def _numbers(jukebox: JukeboxBuild, tracks: Sequence[Mapping], made: Sequence[int], added: Mapping[int, int],
             maps: Collection[int], rules: Mapping) -> BattleNumbers:
    table, silent = [NO_REQUEST] * TRACK_ROOM, NO_REQUEST
    for track, request in zip(tracks, made, strict=True):
        if track["id"] is None:
            silent = request
        else:
            table[track["id"]] = request
    shared = tuple((int(body), row) for body, row in rules["shares_row"].items() if int(body) in added)
    monsters, hunting = monster_rows(added, rules), map_rows(maps, rules)
    return BattleNumbers(
        requests=tuple(table), silent=silent, default_track=default_track(jukebox, rules),
        first_custom=slots.first_id(), custom_slots=slots.slot_count(),
        monster_bits=id_bits([*(row.id for row in monsters), *(body for body, _ in shared)], MONSTER_IDS),
        map_bits=id_bits((row.id for row in hunting), MAP_IDS), monsters=monsters, maps=hunting, shared_rows=shared,
        own_song_only=tuple(rules["own_song_only"]), map_queue_themes=tuple(rules["map_queue_themes"]))


def battle_plan(read: Callable[[str], bytes], jukebox: JukeboxBuild, later: int, *,
                added: Mapping[int, int] | None = None, maps: Collection[int] = (),
                rules: Mapping | None = None) -> BattleBuild:
    """The numbers battle_build will give once other writers have appended `later` requests to the queue `read` gives
    now; no files. The other arguments are battle_build's."""
    tracks = queue_tracks(jukebox)
    first = len(parse_strq(read_queue(read, BATTLE_QUEUE))["requests"]) + later
    return BattleBuild(_numbers(jukebox, tracks, range(first, first + len(tracks)), added or {}, maps,
                                rules or load_rules()), {})


def battle_build(read: Callable[[str], bytes], jukebox: JukeboxBuild, *, added: Mapping[int, int] | None = None,
                 maps: Collection[int] = (), rules: Mapping | None = None) -> BattleBuild:
    """The battle queue on the copies `read` gives (a RomFS file as the mod leaves it so far). `jukebox`: the run's
    Jukebox; `added`: {id: its message of emName} of the monsters the run adds; `maps`: the numbers of the new maps it
    adds; `rules`: the curated rules (default: the mod's own)."""
    tracks = queue_tracks(jukebox)
    queue = parse_strq(read_queue(read, BATTLE_QUEUE))
    marker = queue["streams"][queue["requests"][LIKE]["stream"]]["path"]
    files, made = add_streams(read, BATTLE_QUEUE, [{**t, "path": t["path"] or marker} for t in tracks], LIKE,
                              words={PRIORITY_WORD: PRIORITY})
    return BattleBuild(_numbers(jukebox, tracks, made, added or {}, maps, rules or load_rules()), files)


def remove_files(mod: Path) -> None:
    """The ARCs an earlier run wrote the queue into, in the mod folder `mod` (they are also other features' files:
    before those are written). The player's own songs are no build's files and stay."""
    for path in queue_archives(BATTLE_QUEUE):
        (mod / "romfs" / path).unlink(missing_ok=True)


__all__ = ["BATTLE_QUEUE", "BattleBuild", "BattleBuildError", "BattleNumbers", "LIKE", "PRIORITY", "Row",
           "battle_build", "battle_plan", "default_track", "id_bits", "load_rules", "map_rows", "menu_rows",
           "monster_rows", "queue_tracks", "remove_files"]
