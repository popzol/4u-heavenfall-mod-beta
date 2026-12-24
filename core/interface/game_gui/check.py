"""The arrangement checker (`python tools/ui/ui.py check`): what must hold
before an arrangement goes into the game, each check returning `Problem`s with a message in the tools' language
(interface/game_gui/strings.py) and fields for scripts (`Report.to_json`).

* **Screens** (`check_matches`): every recorded screen (recorded.py, each screen once over the sessions) matches
  exactly one screen of each mode of check.json's `required_modes`, or none on purpose (its `unarranged` list, per
  mode); in the other modes at most one. A listed screen that matches one, or a listed signature never recorded, is
  stale. An overlay screen (`Arrangement.is_overlay`: a window opened over another screen) does not count beside
  another screen (the engine tries it after every other, `Arrangement.screens_of`).
* **Pixels** (`check_pictures`): on the arranged pictures of every recorded screen that shows a block the arrangement
  moves (render.py, the same map as the engine), a moved block shares no more than `overlap_pixels` pixels with
  another block or with a root group in no block, unless one of the two is a declared backdrop or an overlay drawn
  wholly over the other (a window or menu opened on top of another screen); a pixel is a thing's
  when its own alpha there reaches `coverage_alpha` (painted alone over black and over white, so the alpha is
  measured, not guessed from boxes). A moved block's drawn quads pass no edge of its screen by more than
  `outside_pixels`. In single-screen mode only the top screen counts (the player sees no other).
* **Names** (`check_names`): every group a block or a rule names is a root group of the game's layouts, a block's of
  its own layout.
* **Pools and depth** (`check_pools`): with the engine's wrapper nulls added (engine.wrap_layout, as the build does)
  and check.json's `pool_reserve` for the mod's other layouts, every scene of the game (the layout lists of each stage
  kind, as tests/interface/single_screen/test_single_screen_pools.py reads them) fits each pool of the GUI manager
  (interface/single_screen/executable/single_screen_pools, the null pool at single_screen.json's size); a block whose
  group cannot take one more level (lyt.MAX_DEPTH) is a problem. The engine's table holds at most `engine.MAX_NAMES`
  names (`check_table`).
* **English names** (`english_name_warnings`): a screen, block or screen to record without its English name
  (names_en.json) is a warning, not a problem: the arrangement still goes into the game."""

import json
import struct
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, fields, replace
from fnmatch import fnmatchcase
from itertools import combinations
from pathlib import Path

import numpy as np

from core.game.files.arc.arc import parse_arc
from core.interface.single_screen.executable import single_screen_pools
from core.game.executable.code_space import BASE_ADDRESS
from core.app.i18n import T
from core.game.files.gui.lyt import LYT_TYPE_HASH, LytFormatError, PaneKind, name_hash, parse_lyt
from core.interface.game_gui import aspect, engine, geometry, render
from core.interface.game_gui import strings as S
from core.interface.game_gui.config import ARRANGEMENT_DIR, MODES, Arrangement, Placement
from core.interface.game_gui.recorded import RecordedScreen, recorded_screens
from core.interface.game_gui.snapshot import SnapshotFormatError, load
from core.interface.hud import anchors
from core.gameplay.caravan_hall.village_lists import stage_layouts as village_layouts
from core.interface.mod_settings.box_appearance import stage_layouts
from core.music.jukebox.start_row import stage_layouts as jukebox_layouts

CHECK_SETTINGS = ARRANGEMENT_DIR / "check.json"
POOLS = ("groups", "nulls", "sprites", "texts", "boundaries", "panes")
RESERVED = POOLS[:-1]                 # the pools check.json reserves; the pane pool follows from them
# the loaders' layout path lists and the stage kinds'
# table
COMMON_LIST, LOBBY_LIST, STAGE_LISTS = 0xEFDC60, 0xEFDF44, 0xFB8088
STAGE_KINDS = 17                      # entries of the stage list table, 8 bytes each


@dataclass(frozen=True)
class Problem:
    kind: str                         # no_screen, several_screens, unarranged_list, overlap, outside, missing_name,
    message: str                      # pool, wrap, too_many_names, unreadable; the message in the tools' language
    mode: str = ""
    screen: str = ""                  # the arrangement screen's number, when one matched
    signature: str = ""               # the recorded screen's
    blocks: tuple[str, ...] = ()
    names: tuple[str, ...] = ()
    pool: str = ""
    pixels: int = 0
    ratio: str = ""                   # aspect.Picture's name: the ratio in use, "21:9 > 4:3" after a switch

    def to_json(self) -> dict:
        return {f.name: list(v) if isinstance(v := getattr(self, f.name), tuple) else v for f in fields(self)
                if f.name != "ratio" or self.ratio}


@dataclass
class Report:
    problems: list[Problem]
    notes: list[str] = field(default_factory=list)     # what could not be checked (the tools' language)
    screens: int = 0                                   # recorded screens checked
    warnings: list[str] = field(default_factory=list)  # what does not stop the arrangement (english_name_warnings)

    @property
    def ok(self) -> bool:
        return not self.problems

    def to_json(self) -> dict:
        return {"ok": self.ok, "screens": self.screens, "problems": [p.to_json() for p in self.problems],
                "not_checked": self.notes, "warnings": self.warnings}

    def text(self) -> str:
        count = len(self.problems)
        if count:
            lines = [S.tr(S.CHECK_ONE_PROBLEM, screens=self.screens) if count == 1 else
                     S.tr(S.CHECK_PROBLEMS, count=count, screens=self.screens)]
            lines += [f"- {p.message}" for p in self.problems]
        else:
            lines = [S.tr(S.CHECK_OK, screens=self.screens)]
        lines += [S.tr(S.CHECK_NOT_CHECKED, note=note) for note in self.notes]
        lines += [S.tr(S.CHECK_WARNING, warning=warning) for warning in self.warnings]
        return "\n".join(lines)


@dataclass(frozen=True)
class AspectSettings:
    """check.json's `aspect`: what the checks at the other ratios cannot read from the game's files (patterns)."""
    screens: Mapping[str, tuple[tuple[str, ...], tuple[tuple[str, ...], ...]]]  # name -> (groups shown, its panels)
    columns: tuple[str, ...]
    left_out: Mapping[str, tuple[str, ...]]
    runs_on: tuple[str, ...]
    apart: tuple[str, ...]            # of `screens`: none of whose panels may cover another, at any ratio
    window_gap: float                 # a window this close to a panel's side opens from it (strayed)
    window_edge: float                # a panel this close to the frame's side stands at it


@dataclass(frozen=True)
class CheckSettings:
    required_modes: tuple[str, ...]
    unarranged: dict[str, dict[str, str]]       # mode -> {signature: why}
    coverage_alpha: float
    overlap_pixels: int
    outside_pixels: float
    pool_reserve: dict[str, int]
    aspect: AspectSettings


def _aspect_settings(record: object, where: str) -> AspectSettings:
    def patterns(value: object, at: str) -> tuple[str, ...]:
        if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
            raise ValueError(f"{where}, {at}: a list of names or patterns")
        return tuple(value)

    def pixels(key: str) -> float:
        if not isinstance(record[key], (int, float)) or isinstance(record[key], bool) or record[key] < 0:
            raise ValueError(f"{where}, {key}: a number of pixels, 0 or more")
        return float(record[key])

    if not isinstance(record, dict) or set(record) != set(AspectSettings.__dataclass_fields__) \
            or not all(isinstance(record[key], dict) for key in ("screens", "left_out")):
        raise ValueError(f"{where}: an object of {', '.join(AspectSettings.__dataclass_fields__)}")
    screens = {}
    for name, screen in record["screens"].items():
        if not isinstance(screen, dict) or set(screen) != {"shown", "panels"} or not isinstance(screen["panels"], list):
            raise ValueError(f"{where}, screens, {name}: shown and panels, nothing else")
        screens[name] = (patterns(screen["shown"], f"{name}, shown"),
                         tuple(patterns(panel, f"{name}, panels") for panel in screen["panels"]))
    if not set(record["apart"]) <= set(screens):
        raise ValueError(f"{where}, apart: names of its screens")
    return AspectSettings(screens, patterns(record["columns"], "columns"),
                          {name: patterns(groups, f"left_out, {name}") for name, groups in record["left_out"].items()},
                          patterns(record["runs_on"], "runs_on"), patterns(record["apart"], "apart"),
                          *map(pixels, ("window_gap", "window_edge")))


def load_check_settings(path: Path = CHECK_SETTINGS) -> CheckSettings:
    """check.json, checked (ValueError naming the key)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data.pop("description", None)
    names = set(CheckSettings.__dataclass_fields__)
    if set(data) != names:
        raise ValueError(f"{path}: missing {sorted(names - set(data))}, unknown {sorted(set(data) - names)}")
    modes = data["required_modes"]
    if not isinstance(modes, list) or not set(modes) <= set(MODES):
        raise ValueError(f"{path}: required_modes must be a list of {MODES}")
    listed = data["unarranged"]
    if not isinstance(listed, dict) or not set(listed) <= set(MODES):
        raise ValueError(f"{path}: unarranged must be an object of mode -> list")
    unarranged = {}
    for mode, entries in listed.items():
        if not isinstance(entries, list) or not all(isinstance(e, dict) and isinstance(e.get("signature"), str)
                                                    and isinstance(e.get("why"), str) for e in entries):
            raise ValueError(f"{path}: unarranged.{mode} must be a list of {{signature, why}}")
        unarranged[mode] = {e["signature"]: e["why"] for e in entries}
    alpha = data["coverage_alpha"]
    if not isinstance(alpha, (int, float)) or not 0 < alpha <= 1:
        raise ValueError(f"{path}: coverage_alpha must be above 0 and at most 1")
    for key in ("overlap_pixels", "outside_pixels"):
        if not isinstance(data[key], (int, float)) or isinstance(data[key], bool) or data[key] < 0:
            raise ValueError(f"{path}: {key} must be a number of pixels, 0 or more")
    reserve = data["pool_reserve"]
    if (not isinstance(reserve, dict) or set(reserve) != set(RESERVED)
            or not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in reserve.values())):
        raise ValueError(f"{path}: pool_reserve must give a whole number, 0 or more, for each of {RESERVED}")
    return CheckSettings(tuple(modes), unarranged, float(alpha), int(data["overlap_pixels"]),
                         float(data["outside_pixels"]), dict(reserve),
                         _aspect_settings(data["aspect"], f"{path}: aspect"))


def _names(groups: Iterable[str]) -> set[str]:
    """Recorded group labels as the rules name them (a second instance's `#1` left out)."""
    return {group.split("#")[0] for group in groups}


# ---- every recorded screen matches exactly one screen of its mode ----

def check_matches(arrangement: Arrangement, recorded: list[RecordedScreen], settings: CheckSettings) -> list[Problem]:
    problems: list[Problem] = []
    for mode in MODES:
        listed = settings.unarranged.get(mode, {})
        required = mode in settings.required_modes
        seen: set[str] = set()
        where = S.mode_name(mode)
        for screen in recorded:
            found = arrangement.matching(_names(screen.groups), mode)
            base = [s for s in found if not arrangement.is_overlay(s)]
            competing = base if base else found
            listed_as = screen.aliases & set(listed)
            seen |= listed_as
            sig = screen.signature
            if len(competing) > 1:
                problems.append(Problem(
                    "several_screens", S.tr(S.SEVERAL_SCREENS, sig=sig, where=where, count=len(competing),
                                             titles=", ".join(S.title(s) for s in competing)),
                    mode, competing[0].number, sig))
            elif not found and required and not listed_as:
                shown = ", ".join(screen.groups[:6]) + (", ..." if len(screen.groups) > 6 else "")
                problems.append(Problem(
                    "no_screen", S.tr(S.NO_SCREEN, sig=sig, where=where, shown=shown), mode, "", sig))
            elif found and listed_as:
                problems.append(Problem(
                    "unarranged_list", S.tr(S.LISTED_BUT_MATCHES, sig=sig, where=where, title=S.title(found[0])), mode,
                    found[0].number, sig))
        for sig in sorted(set(listed) - seen):
            problems.append(Problem("unarranged_list", S.tr(S.LISTED_NOT_RECORDED, where=where, sig=sig), mode, "",
                                    sig))
    return problems


# ---- overlaps on the pictures' pixels, and leaving the screen ----

def _moves(placement: Placement) -> bool:
    return any(getattr(placement, key) is not None for key in ("x", "y", "scale", "screen"))


def moved_blocks(arrangement: Arrangement, mode: str) -> set[str]:
    """The blocks that some screen of `mode` (or their default, in single-screen mode) moves."""
    out = {block_id for block_id in arrangement.blocks if _moves(arrangement.final(None, block_id, mode))}
    for screen in arrangement.screens_of(mode):
        out |= {block_id for block_id, placement in screen.blocks.items() if _moves(placement)}
    return out


def coverage(items: list[render.Item], screen: str, alpha: float, settings: render.RenderSettings,
             picture: aspect.Picture | None = None) -> np.ndarray:
    """Where `items` cover `screen` (`picture`: of another ratio) with an alpha of `alpha` or more: painted over black
    and over white, the difference is what shows through."""
    black = render.paint(items, screen, replace(settings, background=(0, 0, 0)), picture).astype(np.float64)
    white = render.paint(items, screen, replace(settings, background=(255, 255, 255)), picture).astype(np.float64)
    return 1.0 - (white - black).mean(axis=2) / 255.0 >= alpha - 1e-9


def _outside(items: list[render.Item], screen: str) -> float:
    """How far (pixels) the drawn quads of `items` pass the edges of `screen` (0 inside)."""
    width, height = geometry.SCREEN_SIZES[screen]
    worst = 0.0
    for item in items:
        if item.screen != screen or float(np.max(item.colors[:, 3])) <= 0:
            continue
        xs, ys = [c[0] for c in item.corners], [c[1] for c in item.corners]
        worst = max(worst, -min(xs), -min(ys), max(xs) - width, max(ys) - height)
    return worst


def check_pictures(arrangement: Arrangement, recorded: list[RecordedScreen], assets: render.Assets,
                   settings: CheckSettings, picture_settings: render.RenderSettings | None = None) -> list[Problem]:
    picture_settings = picture_settings or render.load_render_settings()
    owner = arrangement.owners()
    problems: list[Problem] = []
    scenes: dict[str, tuple] = {}
    for mode in MODES:
        moved = moved_blocks(arrangement, mode)
        if not moved:
            continue
        wanted = {group for block_id in moved for group in arrangement.blocks[block_id].groups}
        views = ["top"] if mode == "single_screen" else list(geometry.SCREEN_SIZES)
        for recorded_screen in recorded:
            if not wanted & _names(recorded_screen.groups):
                continue
            sig = recorded_screen.signature
            if sig not in scenes:
                try:
                    snapshot = load(recorded_screen.snapshot)
                except (OSError, SnapshotFormatError) as error:
                    problems.append(Problem("unreadable", S.tr(S.UNREADABLE, sig=sig, error=error), signature=sig))
                    scenes[sig] = None
                    continue
                scenes[sig] = (snapshot, render.scene(snapshot, assets, picture_settings)[0])
            if scenes[sig] is None:
                continue
            snapshot, items = scenes[sig]
            items, screen, places, _warnings = render.arrange(items, snapshot, assets, arrangement, mode)
            problems += _picture_problems(arrangement, mode, views, items, screen, places, owner, moved, sig,
                                          settings, picture_settings)
    return problems


def picture_problems(arrangement: Arrangement, mode: str, items: list[render.Item], screen, places, signature: str,
                     settings: CheckSettings, picture_settings: render.RenderSettings) -> list[Problem]:
    """The pixel problems (`overlap`, `outside`) of one arranged picture (render.arrange's items, screen and places of
    the recorded screen `signature`) as check_pictures finds them."""
    owner = arrangement.owners()
    views = ["top"] if mode == "single_screen" else list(geometry.SCREEN_SIZES)
    return _picture_problems(arrangement, mode, views, items, screen, places, owner, moved_blocks(arrangement, mode),
                             signature, settings, picture_settings)


def _picture_problems(arrangement, mode, views, items, screen, places, owner, moved, sig, settings,
                      picture_settings) -> list[Problem]:
    problems: list[Problem] = []
    numbers = {place.block.id: place.number for place in places}
    number = screen.number if screen else ""
    where = S.mode_name(mode)

    def label(thing: tuple[str, str]) -> str:
        kind, name = thing
        if kind == "block":
            return f"{numbers.get(name, '?')} {S.named(arrangement.blocks[name])}"
        return S.tr(S.LOOSE_GROUP, name=name)

    by_thing: dict[tuple[str, str], list[render.Item]] = {}
    for item in items:
        block = item.block or owner.get(item.group.name or "")
        by_thing.setdefault(("block", block) if block else ("group", item.group.label), []).append(item)
    for view in views:
        here = {thing: [i for i in group if i.screen == view] for thing, group in by_thing.items()}
        here = {thing: group for thing, group in here.items() if group}
        movers = [thing for thing in here if thing[0] == "block" and thing[1] in moved
                  and not arrangement.blocks[thing[1]].backdrop]
        if not movers:
            continue
        masks: dict[tuple[str, str], np.ndarray] = {}

        def mask(thing, masks=masks, here=here, view=view):
            if thing not in masks:
                masks[thing] = coverage(here[thing], view, settings.coverage_alpha, picture_settings)
            return masks[thing]

        def covers(top, under, here=here) -> bool:
            """`top` is an overlay drawn wholly over `under` (each item of it after every item of the other)."""
            return (top[0] == "block" and arrangement.blocks[top[1]].overlay
                    and min(i.key for i in here[top]) > max(i.key for i in here[under]))

        pairs: set[frozenset] = set()
        for mover in movers:
            for other in here:
                pair = frozenset((mover, other))
                if other == mover or pair in pairs or (other[0] == "block" and arrangement.blocks[other[1]].backdrop):
                    continue
                pairs.add(pair)
                if covers(mover, other) or covers(other, mover):
                    continue
                both = mask(mover) & mask(other)
                count = int(np.count_nonzero(both))
                if count > settings.overlap_pixels:
                    blocks = tuple(sorted(t[1] for t in pair if t[0] == "block"))
                    names = tuple(sorted(t[1] for t in pair if t[0] == "group"))
                    problems.append(Problem(
                        "overlap", S.tr(S.OVERLAP, a=label(mover), b=label(other), count=count,
                                       side=S.side_name(view), where=where, sig=sig), mode, number, sig, blocks, names,
                        pixels=count))
    for place in places:
        if place.block.id not in moved or place.placement.hidden:
            continue
        if place.screen not in views:
            continue
        excess = _outside(by_thing.get(("block", place.block.id), []), place.screen)
        if excess > settings.outside_pixels:
            problems.append(Problem(
                "outside", S.tr(S.OUTSIDE, a=label(("block", place.block.id)), excess=f"{excess:.0f}",
                              side=S.side_name(place.screen), where=where, sig=sig), mode, number, sig,
                (place.block.id,), pixels=int(np.ceil(excess))))
    return problems


# ---- the picture's other shapes ----

NO_RATIO_FILES = T("las demás relaciones de aspecto (hace falta el juego, mh4u_rom de local.ini)",
                   "the other aspect ratios (they need the game, local.ini's mh4u_rom)")
ALONE = "layout "                     # a scene of one layout's groups (ratio_scenes)
EDGE = 0.5                            # pixels two results may differ by (the game draws whole ones)
ASPECT_MESSAGES = {
    "new_overlap": T("{names} se solapan en {ratio} y no en 5:3 ({screen}).",
                     "{names} overlap at {ratio} and not at 5:3 ({screen})."),
    "parted": T("{names}: el primero va dentro del segundo en 5:3 y se sale en {ratio} ({screen}).",
                "{names}: the first lies on the second at 5:3 and leaves it at {ratio} ({screen})."),
    "uncovered": T("{names} no cubre la imagen en {ratio}, o no crece desde su centro ({screen}).",
                   "{names} does not cover the picture at {ratio}, or does not grow from its middle ({screen})."),
    "leak": T("{names} enseña en {ratio} {pixels} píxeles que el borde corta en 5:3 ({screen}).",
              "{names} shows at {ratio} {pixels} pixels the edge cuts at 5:3 ({screen})."),
    "leaves": T("{names} se sale {pixels} píxeles de la imagen en {ratio} ({screen}).",
                "{names} leaves the picture by {pixels} pixels at {ratio} ({screen})."),
    "switched": T("{names} no queda igual al cambiar a {ratio} en el juego que con el mod instalado para esa relación.",
                  "{names} does not end where the mod installed for that ratio puts it ({ratio})."),
    "split": T("{names} son un mismo panel y se separan en {ratio} ({screen}).",
               "{names} are one panel and come apart at {ratio} ({screen})."),
    "strayed": T("{names}: el primero se abre junto al segundo en 5:3 y se va a otro lado en {ratio} ({screen}).",
                 "{names}: the first opens beside the second at 5:3 and goes to another side at {ratio} ({screen})."),
    "covered": T("{names} se tapan en {ratio} y cada uno debe verse entero ({screen}).",
                 "{names} cover each other at {ratio}, and each must be seen whole ({screen})."),
    "parked": T("{names} espera fuera del marco del juego y se ve en {ratio}.",
                "{names} waits outside the game's frame and shows at {ratio}."),
    "unanchored": T("{names} empieza oculto y no está en la tabla de anclajes: se quedaría en el centro.",
                    "{names} starts hidden and the anchors' table lacks it: it would stay in the middle."),
}


def _meet(a: geometry.Box, b: geometry.Box) -> geometry.Box | None:
    """What two boxes share, more than EDGE both ways."""
    box = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return box if box[2] - box[0] > EDGE and box[3] - box[1] > EDGE else None


def _overlap(first: Iterable[geometry.Box], second: Iterable[geometry.Box], picture: geometry.Box) -> bool:
    """A box of `first` and one of `second` share something inside `picture`."""
    first, second = list(first), list(second)
    around = _meet(geometry.union(first), geometry.union(second)) if first and second else None
    around = around and _meet(around, picture)
    if not around:
        return False
    first, second = ([box for box in boxes if _meet(box, around)] for boxes in (first, second))
    return any((both := _meet(a, b)) and _meet(both, picture) for a in first for b in second)


def _inside(box: geometry.Box, other: geometry.Box) -> bool:
    return (box[0] >= other[0] - EDGE and box[1] >= other[1] - EDGE
            and box[2] <= other[2] + EDGE and box[3] <= other[3] + EDGE)


def _sprites(drawn: Iterable[aspect.Drawn]) -> list[geometry.Box]:
    """The boxes that draw something of their own size: a text's box is wider than its words."""
    return [part.box for part in drawn if part.kind == PaneKind.SPRITE]


def _named(name: str, patterns: Iterable[str]) -> bool:
    return any(fnmatchcase(name, pattern) for pattern in patterns)


def _whole(drawn: Iterable[aspect.Drawn]) -> geometry.Box:
    return geometry.union(part.box for part in drawn)


def grounds(usual: Mapping[str, list[aspect.Drawn]]) -> set[str]:
    """The groups that cover the whole frame at the game's own shape: what lies behind (or dims) everything."""
    return {name for name, drawn in usual.items() if _sprites(drawn)
            and _inside(aspect.GAME_PICTURE.box, geometry.union(_sprites(drawn)))}


def new_overlaps(usual, wide, picture: aspect.Picture) -> list[tuple[str, str]]:
    """I1: the pairs of groups that share no pixel on the game's own picture and do on `picture`."""
    behind = grounds(usual)
    names = [name for name in usual if name in wide and name not in behind]
    sprites = {name: (_sprites(usual[name]), _sprites(wide[name])) for name in names}
    return [(a, b) for n, a in enumerate(names) for b in names[n + 1:]
            if _overlap(sprites[a][1], sprites[b][1], picture.box)
            and not _overlap(sprites[a][0], sprites[b][0], aspect.GAME_PICTURE.box)]


def parted(usual, wide) -> list[tuple[str, str]]:
    """I2: (group, the group it lies on) of what is drawn on another group, inside its box, at the game's shape and no
    longer is."""
    boxes = {name: (_whole(usual[name]), _whole(wide[name])) for name in usual if name in wide}
    behind = grounds(usual)
    return [(a, b) for a in boxes for b in boxes if a != b and a not in behind and b not in behind
            and _inside(boxes[a][0], boxes[b][0]) and not _inside(boxes[a][1], boxes[b][1])
            and _overlap(_sprites(usual[a]), _sprites(usual[b]), aspect.GAME_PICTURE.box)]


def _covers(box: geometry.Box, picture: geometry.Box, axes: Iterable[int] = (0, 1)) -> bool:
    return all(box[axis] <= picture[axis] + EDGE and box[axis + 2] >= picture[axis + 2] - EDGE for axis in axes)


def _filled(boxes: Iterable[geometry.Box], picture: geometry.Box) -> bool:
    """Every part of `picture` lies in one of `boxes`."""
    boxes = [box for box in boxes if _meet(box, picture)]
    edges = [sorted({picture[axis], picture[axis + 2], *(min(max(box[end], picture[axis]), picture[axis + 2])
                                                         for box in boxes for end in (axis, axis + 2))})
             for axis in (0, 1)]
    return all(any(box[0] <= (left + right) / 2 <= box[2] and box[1] <= (top + bottom) / 2 <= box[3] for box in boxes)
               for left, right in zip(edges[0], edges[0][1:]) if right - left > EDGE
               for top, bottom in zip(edges[1], edges[1][1:]) if bottom - top > EDGE)


def _rows(boxes: list[tuple[geometry.Box, geometry.Box]]) -> list[tuple[geometry.Box, geometry.Box]]:
    """The rows of tiles that cross the whole frame side by side: (its box, its box on the other picture) of each."""
    rows: dict[tuple[int, int], list] = {}
    for pair in boxes:
        rows.setdefault((round(pair[0][1]), round(pair[0][3])), []).append(pair)
    out = []
    for row in rows.values():
        row.sort()
        whole = tuple(geometry.union(boxes) for boxes in zip(*row))
        if len(row) > 1 and _covers(whole[0], aspect.GAME_PICTURE.box, (0,)) and all(
                after[0][0] <= before[0][2] + EDGE for before, after in zip(row, row[1:])):
            out.append(whole)
    return out


def uncovered(usual, wide, picture: aspect.Picture, rules) -> list[str]:
    """I3: the grounds that do not cover `picture`, or grow from another point than its middle: the groups with a
    sprite over the whole frame at the game's shape, whose rows of ornaments cross the picture too, or with several
    that fill it together, named or not in the anchors' `rules` (`stretch_groups`): the check does not take their word.
    Not the panes that cross the frame but are no ground (`keep_width`)."""
    frame, out = aspect.GAME_PICTURE.box, []
    for name in usual:
        if name not in wide:
            continue
        pairs = [(old.box, new.box) for old, new in zip(usual[name], wide[name]) if old.kind == PaneKind.SPRITE
                 and not _named(old.pane, rules.keep_width)]
        covering = [pair for pair in pairs if _covers(pair[0], frame)]
        if not covering and _filled([old for old, _new in pairs], frame):
            if not _filled([new for _old, new in pairs], picture.box):
                out.append(name)
                continue
            # it grows from the middle by its tiles: a turned ornament on them sticks out by more as it grows
            covering = [tuple(geometry.union(boxes) for boxes in zip(*(_rows(pairs) or pairs)))]
        elif covering and not all(_covers(row, picture.box, (0,)) for _old, row in _rows(pairs)):
            out.append(name)
            continue
        for old, new in covering:
            grown = [(new[axis + 2] - new[axis]) / (old[axis + 2] - old[axis]) for axis in (0, 1)]
            centred = all(abs((new[axis] + new[axis + 2]) / 2 - middle
                              - grown[axis] * ((old[axis] + old[axis + 2]) / 2 - middle)) <= EDGE
                          for axis, middle in ((0, aspect.HALF_WIDTH), (1, aspect.HALF_HEIGHT)))
            if not centred or covering[0] in pairs and not _covers(new, picture.box):
                out.append(name)
                break
    return out


def leaks(usual, wide, picture: aspect.Picture) -> list[tuple[str, str, float]]:
    """I4: (group, pane, pixels) of the sprites the frame's edge cuts or hides that `picture` shows more of, and of
    those wholly inside the frame that leave it (a negative number: what is lost). A sprite across the whole frame
    is a ground's (`uncovered`), and so is what is drawn with it."""
    frame, behind, out = aspect.GAME_PICTURE.box, grounds(usual), []
    for name in usual:
        if name in behind or name not in wide or (_inside(_whole(usual[name]), frame)
                                                  and _inside(_whole(wide[name]), picture.box)):
            continue
        worst = ("", 0.0)
        for old, new in zip(usual[name], wide.get(name, ())):
            if old.kind != PaneKind.SPRITE:
                continue
            for axis in (0, 1):
                size, now = old.box[axis + 2] - old.box[axis], new.box[axis + 2] - new.box[axis]
                if _covers(old.box, frame, (axis,)):
                    continue
                cut = [min(size, max(0.0, over)) * now / size for over in (
                    frame[axis] - old.box[axis], old.box[axis + 2] - frame[axis + 2])]
                left = [min(now, max(0.0, over)) for over in (
                    picture.box[axis] - new.box[axis], new.box[axis + 2] - picture.box[axis + 2])]
                shown = sum(cut) - sum(left)
                if (shown > EDGE or shown < -EDGE and not any(cut)) and abs(shown) > abs(worst[1]):
                    worst = old.pane, shown
        if worst[0]:
            out.append((name, *worst))
    return out


def _apart(one: Iterable[float], other: Iterable[float], limit: float = EDGE) -> bool:
    return any(abs(a - b) > limit for a, b in zip(one, other, strict=True))


def switched(direct: aspect.Interface, straight: aspect.Picture, live: aspect.Interface, picture: aspect.Picture,
             screens: Iterable[tuple[str, frozenset[str], Mapping[str, bool]]], drawn: dict) -> dict[str, list[str]]:
    """I5: of each of `screens` (name, the groups shown, group -> whether its panes depend on the installer's ratio:
    Interface.refitted), the groups drawn elsewhere after a switch of ratio in the game (`picture`, of the interface
    `live`) than with the mod installed for it (`straight`, of `direct`): by where the code places the group and its
    nulls, and pane by pane where the files may differ. A group two screens place alike is compared once; `drawn`
    keeps the panes of `direct` for the next picture of the same ratio."""
    told: dict[tuple, bool] = {}

    def key(place) -> tuple | None:
        return place and (place[0], tuple(sorted(place[1].items())))

    def differs(group: str, panes: bool, shown: frozenset[str]) -> bool:
        old, new = direct.placed(group, straight, shown), live.placed(group, picture, shown)
        if old is None or new is None:
            return old is not new
        same = group, key(old), key(new)
        if same not in told:
            if panes:
                before = straight.in_use, group, key(old)
                if before not in drawn:
                    drawn[before] = direct.panes(group, straight, shown, every=True)
                after = live.panes(group, picture, shown, every=True)
                told[same] = len(drawn[before]) != len(after) or any(
                    _apart(a.box, b.box) for a, b in zip(drawn[before], after))
            else:
                told[same] = old[1].keys() != new[1].keys() or _apart(old[0], new[0]) or any(
                    _apart(place, new[1][pane][0]) or _apart(scale, new[1][pane][1], 0.001)
                    for pane, (place, scale) in old[1].items())
        return told[same]
    return {name: found for name, shown, groups in screens
            if (found := [group for group, panes in groups.items() if differs(group, panes, shown)])}


def _moved(old: list[aspect.Drawn], new: list[aspect.Drawn]) -> tuple[float, float, float]:
    """(scale, right, down): the map that took a group's box from `old` to `new`."""
    before, after = _whole(old), _whole(new)
    scale = (after[2] - after[0]) / (before[2] - before[0])
    return scale, after[0] - scale * before[0], after[1] - scale * before[1]


def split(usual, wide, units: Mapping[str, Iterable[str]]) -> list[tuple[str, tuple[str, ...]]]:
    """I6: (unit, its groups that go another way than its first) of the units (name -> root groups) that come apart:
    a panel's groups keep one place and size to each other. A ground stays behind, whatever its panel does."""
    behind, out = grounds(usual), []
    for unit, groups in units.items():
        groups = [name for name in groups if name in usual and name in wide and name not in behind]
        moves = {name: _moved(usual[name], wide[name]) for name in groups}
        astray = tuple(name for name in groups[1:] if any(
            abs(a - b) > limit for a, b, limit in zip(moves[name], moves[groups[0]], (0.01, EDGE, EDGE))))
        if astray:
            out.append((unit, (groups[0], *astray)))
    return out


def strayed(usual, wide, picture: aspect.Picture, gap: float, edge: float) -> list[tuple[str, str]]:
    """I6 without a declaration, for the groups of one layout on a wide `picture`: (window, panel) of each window that
    opens beside a panel, their sides within `gap` pixels, and goes to another side than it. A panel is what stands at
    the frame's side it goes to (within `edge`) or in the middle; a window stands at no side. One that is beside a
    panel of its own side too, or inside one that comes closer to the other than it does, is that one's. Groups far
    over each other are pages of one place: the files do not say which are up together."""
    behind, frame = grounds(usual), aspect.GAME_PICTURE.box
    boxes = {name: _whole(usual[name]) for name in usual if name in wide and name not in behind}
    sides = {name: round((sum(_whole(wide[name])[::2]) - sum(box[::2])) / 2 / picture.side_way)
             for name, box in boxes.items()}

    def stands(name: str) -> bool:
        box = boxes[name]
        return box[0] <= frame[0] + edge if sides[name] < 0 else sides[name] > 0 and box[2] >= frame[2] - edge

    def apart(one: str, other: str) -> float:
        return max(boxes[one][0], boxes[other][0]) - min(boxes[one][2], boxes[other][2])

    def beside(one: str, other: str) -> bool:
        return abs(apart(one, other)) < gap and (
            min(boxes[one][3], boxes[other][3]) - max(boxes[one][1], boxes[other][1]) > gap / 2)
    out = []
    for name in boxes:
        near = [] if stands(name) else [other for other in boxes if other != name and beside(name, other)]
        own = [other for other in boxes if other != name and sides[other] == sides[name] and stands(other)]
        if any(other in near for other in own):
            continue
        panel = next((other for other in near if sides[other] != sides[name] and (stands(other) or not sides[other])
                      and not any(_inside(boxes[name], boxes[holder]) and apart(holder, other) < apart(name, other)
                                  for holder in own)), None)
        if panel:
            out.append((name, panel))
    return out


def unanchored(interface: aspect.Interface) -> list[str]:
    """The root groups of a side that the anchors' table lacks since nothing of them shows as their layout loads: the
    game shows them later, in the middle of a wider picture while their neighbours are at the side."""
    table, out = interface.anchors, []
    for name in interface.groups():
        root = interface.root(name)
        if name_hash(name) in table.entries or interface.engine.group_place(None, name) or anchors._clear(root) \
                or anchors.forced_side(name, table.rules) is not None \
                or interface.layout_of(name) in anchors.hud_owned_layouts() \
                or interface.panes(name, aspect.Picture(interface.installed, interface.installed)):
            continue
        box = anchors._whole_box(root)
        if box and anchors.side_of(box[0], box[2], table.rules) != anchors.CENTRE:
            out.append(name)
    return out


def covered(drawn: Mapping[str, list[aspect.Drawn]], units: Mapping[str, Iterable[str]], picture: aspect.Picture
            ) -> list[tuple[str, str]]:
    """The panels of a screen (`units`) that meet, at 5:3 too: the other checks compare a ratio with it."""
    boxes = {unit: [box for group in groups for box in _sprites(drawn.get(group, ()))]
             for unit, groups in units.items()}
    return [pair for pair in combinations(boxes, 2) if _overlap(*map(boxes.get, pair), picture.box)]


def parked(interface: aspect.Interface, picture: aspect.Picture) -> list[str]:
    """The root groups the game puts away past the frame's side, never hidden, that `picture` shows there."""
    from core.cheats.aspect_ratio import parked_nulls
    return [group for group, (pane, x) in parked_nulls().items() if any(
        _meet(box, picture.box) for box in _sprites(interface.panes(group, picture, (group,), moved={pane: x})))]


def ratio_scenes(interface: aspect.Interface, arrangement: Arrangement, settings: AspectSettings
                 ) -> list[tuple[aspect.Scene, dict[str, tuple[str, ...]]]]:
    """Every screen the mod arranges, with its units (split): the engine's screens, the frames' scenes, the description
    panel's places, check.json's `screens` and each layout the single-screen mode places, alone."""
    from core.interface.single_screen.executable.single_screen import top_screen_layouts
    from core.interface.single_screen.layout.single_screen import load_layout_settings
    blocks = {block.id: block.groups for block in arrangement.blocks.values() if not block.part}
    sets = dict(interface.frames.sets)
    arranged, owner = {block.layout for block in arrangement.blocks.values()}, arrangement.owners()
    placed = {*load_layout_settings(), *top_screen_layouts(), *arranged} - {"ui006"}
    # what the engine leaves alone of a layout it arranges stays on the touch screen; ui006's groups come up by places
    layouts: dict[str, list[str]] = {}
    for group in interface.groups():
        name = interface.layout_of(group)
        if name in placed and (group in owner or name not in arranged):
            layouts.setdefault(name, []).append(group)
    shared = {name: tuple(groups) for name, groups in {**blocks, **sets, **layouts}.items()
              if not _named(name, settings.columns)}
    out = []
    for scene in (*aspect.engine_scenes(arrangement), *aspect.frame_scenes(interface.frames), *aspect.help_scenes()):
        raised = tuple(group for group in scene.drawn if group.startswith("ui006_"))
        out.append((scene, shared if _named(scene.name, settings.columns) else {**shared, "ui006": raised}))
    for name, (shown, panels) in settings.screens.items():
        units = {f"{name} {n}": tuple(group for group in interface.groups() if _named(group, panel))
                 for n, panel in enumerate(panels, 1)}
        drawn = dict.fromkeys((group for groups in units.values() for group in groups), (0.0, 0.0))
        out.append((aspect.Scene(name, frozenset(shown), {**drawn, **aspect.help_groups(shown)}), units))
    out += [(aspect.Scene(f"{ALONE}{name}", frozenset(), dict.fromkeys(groups, (0.0, 0.0))),
             {name: shared[name]} if name in shared else {}) for name, groups in layouts.items()]
    return [(replace(scene, drawn={group: shift for group, shift in scene.drawn.items() if not any(
        _named(scene.name, [name]) and _named(group, groups) for name, groups in settings.left_out.items())}), units)
        for scene, units in out]


def check_ratios(interface: Callable[[aspect.Ratio], aspect.Interface], arrangement: Arrangement,
                 settings: AspectSettings, pictures: Iterable[aspect.Picture]) -> list[Problem]:
    """What each screen the mod arranges breaks on `pictures` against the game's own shape (I1 to I4 and I6), drawn from
    the run's real files: `interface(ratio)` gives those of the mod installed for `ratio`."""
    base = interface(aspect.GAME_RATIO)
    pictures = [picture for picture in pictures if picture != aspect.GAME_PICTURE]
    rules, problems = base.anchors.rules, []

    def add(kind: str, picture: aspect.Picture | None, scene: str, *names: str, pixels: float = 0) -> None:
        pixels = round(abs(pixels))
        ratio = str(picture) if picture else ""
        if scene.startswith(ALONE) and any((p.kind, p.names, p.ratio) == (kind, names, ratio) for p in problems):
            return                          # a screen of its own said so
        message = S.tr(ASPECT_MESSAGES[kind], names=", ".join(names), ratio=ratio, screen=scene, pixels=pixels)
        problems.append(Problem(kind, message, "single_screen", scene, names=names, pixels=pixels, ratio=ratio))
    for name in unanchored(base):
        add("unanchored", None, "", name)
    everything = aspect.Scene("", frozenset(), dict.fromkeys(base.groups(), (0.0, 0.0)))
    usual, bare = base.draw(everything, aspect.GAME_PICTURE, True), {}
    layouts, owner, arranged = {}, arrangement.owners(), {block.layout for block in arrangement.blocks.values()}
    for group in usual:                                   # each layout's own groups, but what never shows on top of it
        name = base.layout_of(group)
        if not (anchors._clear(base.root(group)) or name in anchors.hud_owned_layouts() or name in arranged
                and group not in owner or _named(name, settings.columns) or any(
                    _named(f"{ALONE}{name}", [scene]) and _named(group, groups)
                    for scene, groups in settings.left_out.items())):
            layouts.setdefault(name, {})[group] = usual[group]
    for picture in pictures:                              # each layout's grounds, and the fades that start clear
        whole = interface(picture.installed).draw(everything, picture, True)
        bare[picture] = uncovered(usual, whole, picture, rules)
        for name in parked(interface(picture.installed), picture):
            add("parked", picture, "", name)
        for name in bare[picture]:
            add("uncovered", picture, f"{ALONE}{base.layout_of(name)}", name)
        for name, groups in layouts.items() if picture.side_way else ():
            for pair in strayed(groups, whole, picture, settings.window_gap, settings.window_edge):
                add("strayed", picture, f"{ALONE}{name}", *pair)
    for scene, units in ratio_scenes(base, arrangement, settings):
        usual = base.draw(scene, aspect.GAME_PICTURE)
        apart = units if scene.name in settings.apart else {}
        for pair in covered(usual, apart, aspect.GAME_PICTURE):
            add("covered", aspect.GAME_PICTURE, scene.name, *pair)
        alone = scene.name.startswith(ALONE)              # its pages are never up together
        for picture in pictures:
            made = interface(picture.installed)
            wide = made.draw(scene, picture)
            for kind, found in (("new_overlap", [] if alone else new_overlaps(usual, wide, picture)),
                                ("parted", [] if alone else parted(usual, wide)),
                                ("uncovered", [(name,) for name in uncovered(usual, wide, picture, rules)
                                               if name not in bare[picture]]),
                                ("covered", covered(wide, apart, picture)),
                                ("split", [groups for _unit, groups in split(usual, wide, units)])):
                for names in found:
                    add(kind, picture, scene.name, *names)
            for name, pane, pixels in leaks(usual, wide, picture):
                if pixels < 0 or not _named(name, settings.runs_on):
                    add("leak" if pixels > 0 else "leaves", picture, scene.name, name, pane, pixels=pixels)
    return problems


def check_switches(interface: Callable[[aspect.Ratio], aspect.Interface], arrangement: Arrangement,
                   pictures: Iterable[aspect.Picture], against: aspect.Ratio | None = None) -> list[Problem]:
    """I5: every group whose place the installer's ratio has a part in, alone and on each of the engine's screens, is on
    each of the switched `pictures` where the mod installed for that ratio draws it (`switched`). `against`: where the
    mod installed for this one ratio and switched draws it, instead; over every ratio installed and in use, the ratios'
    own pictures among them, that says the same with one reference."""
    problems, scenes, drawn = [], aspect.engine_scenes(arrangement), {}
    for picture in pictures:
        there = against or aspect.installed_for(picture.in_use)
        if there == picture.installed:
            continue
        direct, live, straight = interface(there), interface(picture.installed), aspect.Picture(picture.in_use, there)
        # the target face's is no file of the HUD's: the code places it (hud/code_patch.py)
        apart = {group: panes for group, panes in live.refitted(direct).items()
                 if live.layout_of(group) != anchors.FACE_LAYOUT}
        screens = [("", frozenset(), apart), *((scene.name, scene.shown, {
            group: apart[group] for group in scene.drawn if group in apart}) for scene in scenes)]
        for name, found in switched(direct, straight, live, picture, screens, drawn).items():
            problems.append(Problem("switched", S.tr(ASPECT_MESSAGES["switched"], names=", ".join(found),
                                                     ratio=picture), "single_screen", name, names=tuple(found),
                                    ratio=str(picture)))
    return problems


def check_recorded_ratios(arrangement: Arrangement, recorded: list[RecordedScreen], assets: render.Assets,
                          settings: CheckSettings, pictures: Iterable[aspect.Picture],
                          picture_settings: render.RenderSettings | None = None) -> list[Problem]:
    """I1 and I2 on the recorded screens, where every group is as the game had it, for the blocks the arrangement moves:
    two things that newly meet share pixels both draw (`coverage`), not only their boxes. The recordings are the same
    whatever the installer's ratio: `pictures` count by the ratio in use."""
    picture_settings = picture_settings or render.load_render_settings()
    mode, problems = "single_screen", []
    movers = moved_blocks(arrangement, mode)
    wanted = {group for block in movers for group in arrangement.blocks[block].groups}
    pictures = {picture.in_use: aspect.Picture(picture.in_use) for picture in pictures
                if picture.in_use != aspect.GAME_RATIO}

    def things(items: list[render.Item]) -> tuple[dict, dict]:
        """(each block's or loose group's items on the top screen, their boxes)"""
        found: dict[str, list[render.Item]] = {}
        for item in items:
            if item.screen == "top":
                found.setdefault(item.block or item.group.label, []).append(item)
        return found, {name: [aspect.Drawn(name, item.pane.name or "", PaneKind.SPRITE, geometry.bounds(item.corners))
                              for item in some if item.pane is not None] for name, some in found.items()}
    for screen in recorded:
        if not wanted & _names(screen.groups):
            continue
        try:
            snapshot = load(screen.snapshot)
        except (OSError, SnapshotFormatError):
            continue                                        # check_pictures says so
        engine.unwrap_snapshot(snapshot)
        items = render.scene(snapshot, assets, picture_settings)[0]
        usual_items, usual = things(render.arrange(items, snapshot, assets, arrangement, mode)[0])
        usual = {name: drawn for name, drawn in usual.items() if drawn}
        for picture in pictures.values():
            wide_items, wide = things(render.arrange(items, snapshot, assets, arrangement, mode, picture)[0])
            for kind, pairs in (("new_overlap", new_overlaps(usual, wide, picture)), ("parted", parted(usual, wide))):
                for pair in pairs:
                    if not movers & set(pair) or any(
                            name in arrangement.blocks and arrangement.blocks[name].overlay for name in pair):
                        continue
                    count = 0
                    if kind == "new_overlap":
                        masks = [coverage(wide_items[name], "top", settings.coverage_alpha, picture_settings, picture)
                                 for name in pair]
                        count = int(np.count_nonzero(masks[0] & masks[1]))
                        if count <= settings.overlap_pixels:
                            continue
                    problems.append(Problem(kind, S.tr(
                        ASPECT_MESSAGES[kind], names=", ".join(pair), ratio=picture, screen=screen.signature), mode,
                        signature=screen.signature, names=pair, pixels=count, ratio=str(picture)))
    return problems


# ---- names ----

def _short(layout_name: str) -> str:
    return layout_name.replace("/", "\\").split("\\")[-1]


def added_groups() -> set[str]:
    """Root groups single-screen mode adds to the game's layouts that a rule may name: in no file of the game, and in
    the installed mod's only when that one is a single-screen mod. The town minimap's on state
    (interface/single_screen/layout/single_screen_minimap, `minimap.state_group`): screen 10."""
    from core.interface.single_screen.layout.single_screen_minimap import minimap_settings
    return {minimap_settings().state_group}


def check_names(arrangement: Arrangement, layouts) -> list[Problem]:
    """`layouts`: a recorder LayoutIndex (render.Assets.layouts) of the game's files; its fallback is read too. A rule
    may also name `added_groups`."""
    layouts.widen()
    roots: dict[str, set[str]] = {}
    for found in layouts.roots.values():
        for layout_name, root in found:
            roots.setdefault(_short(layout_name), set()).add(root.name)
    every = (set().union(*roots.values()) if roots else set()) | added_groups()
    panes: dict[tuple[str, str], set[str]] = {}
    for found in layouts.roots.values():
        for layout_name, root in found:
            panes.setdefault((_short(layout_name), root.name), set()).update(
                p.name for p in getattr(root, "walk", lambda: ())())
    problems: list[Problem] = []
    for block in arrangement.blocks.values():
        for group in block.groups:
            if group not in roots.get(block.layout, set()):
                problems.append(Problem(
                    "missing_name", S.tr(S.BLOCK_GROUP_MISSING, id=block.id, name=S.named(block), group=group,
                                   layout=block.layout), blocks=(block.id,), names=(group,)))
            elif block.part:
                for pane in sorted(set(block.part) - panes.get((block.layout, group), set())):
                    problems.append(Problem(
                        "missing_name", S.tr(S.BLOCK_PANE_MISSING, id=block.id, name=S.named(block), pane=pane,
                                       group=group), blocks=(block.id,), names=(group,)))
    for screen in arrangement.screens:
        for group in sorted(screen.when.groups() - every):
            problems.append(Problem(
                "missing_name", S.tr(S.RULE_GROUP_MISSING, title=S.title(screen), mode=S.mode_name(screen.mode),
                               group=group), screen.mode, screen.number, names=(group,)))
        for group in sorted(set(screen.photo or ()) - every):
            problems.append(Problem(
                "missing_name", S.tr(S.PHOTO_GROUP_MISSING, title=S.title(screen), mode=S.mode_name(screen.mode),
                               group=group), screen.mode, screen.number, names=(group,)))
    return problems


def english_name_warnings(arrangement: Arrangement, coverage=()) -> list[str]:
    """The screens, blocks and `coverage` entries (the recorder's screens to record) with no English name in
    names_en.json: one warning per kind."""
    missing = [(S.SCREENS_WORD, [s.id for s in arrangement.screens if not s.name_en]),
               (S.BLOCKS_WORD, [b.id for b in arrangement.blocks.values() if not b.name_en]),
               (S.TO_RECORD_WORD, [c.id for c in coverage if not c.name_en])]
    return [S.tr(S.NO_ENGLISH_NAMES, things=f"{S.tr(word)} {', '.join(ids)}") for word, ids in missing if ids]


def check_table(arrangement: Arrangement) -> list[Problem]:
    """The engine's table names every group of a block or a rule; it holds at most engine.MAX_NAMES."""
    names = {g for block in arrangement.blocks.values() for g in block.groups}
    names |= {g for screen in arrangement.screens for g in screen.when.groups()}
    if len(names) <= engine.MAX_NAMES:
        return []
    return [Problem("too_many_names", S.tr(S.TOO_MANY_NAMES, count=len(names), limit=engine.MAX_NAMES))]


# ---- pools and the loader's depth ----

def pool_use(layouts: Iterable) -> dict[str, int]:
    """What `layouts` ask of the GUI manager's pools: every text takes a null too, and the pane pool holds every null,
    sprite, text (twice: its own and its null) and boundary
    (tests/interface/single_screen/test_single_screen_pools.py)."""
    use = Counter(pane.kind for layout in layouts for pane in layout.panes)
    out = {"groups": use[PaneKind.GROUP], "nulls": use[PaneKind.NULL] + use[PaneKind.TEXT],
           "sprites": use[PaneKind.SPRITE], "texts": use[PaneKind.TEXT], "boundaries": use[PaneKind.BOUNDARY]}
    out["panes"] = out["nulls"] + out["sprites"] + out["texts"] + out["boundaries"]
    return out


def check_pools(arrangement: Arrangement, layouts: Mapping[str, bytes], scenes: Mapping[str, list[str]],
                sizes: Mapping[str, int], reserve: Mapping[str, int]) -> list[Problem]:
    """`layouts`: layout name -> the game's bytes; `scenes`: a scene's name -> the layouts it loads; `sizes`: each
    pool's size (`POOLS`); `reserve`: what the mod's other layouts take (check.json)."""
    owner = arrangement.owners()
    problems: list[Problem] = []
    wrapped = {}
    parts = engine.wanted_parts(arrangement)
    for name, groups in engine.wanted_groups(arrangement).items():
        if name not in layouts:
            continue
        layout = parse_lyt(layouts[name])
        roots = {root.name for root in layout.roots}
        for group in groups:
            if group not in roots:
                continue                                    # check_names reports it
            try:
                engine.wrap_layout(layout, [group], parts.get(name))
            except (KeyError, ValueError, LytFormatError) as error:
                block = arrangement.blocks[owner[group]]
                problems.append(Problem(
                    "wrap", S.tr(S.CANNOT_WRAP, id=block.id, name=S.named(block), group=group, error=error),
                    blocks=(block.id,), names=(group,)))
        wrapped[name] = layout
    plain: dict[str, object] = {}
    reserved = dict(reserve)
    reserved["panes"] = sum(reserve[pool] for pool in ("nulls", "sprites", "texts", "boundaries"))
    over: dict[str, list[tuple[str, int]]] = {}
    for scene, names in scenes.items():
        chosen = []
        for name in names:
            if name in wrapped:
                chosen.append(wrapped[name])
            elif name in layouts:
                plain.setdefault(name, parse_lyt(layouts[name]))
                chosen.append(plain[name])
        use = pool_use(chosen)
        for pool in POOLS:
            asked = use[pool] + reserved[pool]
            if asked > sizes[pool]:
                over.setdefault(pool, []).append((scene, asked))
    for pool in POOLS:
        if pool in over:
            scene, asked = max(over[pool], key=lambda pair: pair[1])
            problems.append(Problem(
                "pool", S.tr(S.POOL_FULL, pool=pool, count=len(over[pool]), scene=scene, asked=asked,
                             size=sizes[pool]), pool=pool, pixels=0))
    return problems


def _cstring(code: bytes, address: int) -> str:
    start = address - BASE_ADDRESS
    return code[start:code.index(b"\0", start)].decode("latin1")


def _path_list(code: bytes, address: int) -> list[str]:
    names = []
    while pointer := struct.unpack_from("<I", code, address - BASE_ADDRESS + 4 * len(names))[0]:
        names.append(_short(_cstring(code, pointer)))
    return names


def game_pools(code: bytes, romfs: Path, language: str) -> tuple[dict[str, bytes], dict[str, list[str]],
                                                                  dict[str, int]]:
    """(layout name -> bytes, scene -> layout names, pool -> size) of the game: the layouts of the RomFS dump's
    `language` (its core and map ARCs), each stage kind's lists from the canonical executable `code` with the layouts
    the mod adds to them, and the pool sizes with the null pool as single-screen mode sets it."""
    folder = Path(romfs) / language / "data"
    layouts: dict[str, bytes] = {}
    for path in sorted(folder.glob("core_*.arc")) + sorted(folder.glob("*_map.arc")):
        for entry in parse_arc(path.read_bytes()).entries:
            if entry.type_hash == LYT_TYPE_HASH:
                layouts[_short(entry.name)] = entry.data
    scenes = {}
    common = _path_list(code, COMMON_LIST) + _path_list(code, LOBBY_LIST)
    for kind in range(STAGE_KINDS):
        pointer = struct.unpack_from("<I", code, STAGE_LISTS + 8 * kind - BASE_ADDRESS)[0]
        # the mod's own: Change Appearance's layout (box_appearance.py), the Jukebox's list (start_row.py), the
        # villages' Quest Board (village_lists.py)
        added = [*stage_layouts(kind), *jukebox_layouts(kind), *village_layouts(kind)]
        if pointer or added:
            scenes[S.tr(S.SCENE, kind=kind)] = common + (_path_list(code, pointer) if pointer else []) + added
    patched = single_screen_pools.patch_pools(code, single_screen_pools.gui_pool_nulls())
    table = struct.unpack_from("<7I", patched, single_screen_pools.TABLE - BASE_ADDRESS)
    sizes = {"groups": table[0], "nulls": table[1], "sprites": table[2], "texts": table[4], "boundaries": table[5],
             "panes": sum(table[1:])}
    return layouts, scenes, sizes


# ---- the whole check ----

def run(arrangement: Arrangement, root: Path, settings: CheckSettings | None = None,
        assets: render.Assets | None = None, pools: tuple | None = None,
        picture_settings: render.RenderSettings | None = None, coverage=(), pictures: Iterable[aspect.Picture] = (),
        interface: Callable[[aspect.Ratio], aspect.Interface] | None = None) -> Report:
    """Every check on the screens recorded under `root` (work/ui). Without `assets` (the game's layouts) the names and
    pixels are not checked, without `pools` (`game_pools`' three) neither are the pools: the report says so. The
    English names of the arrangement and of `coverage` (the recorder's screens to record) are warnings. `pictures`:
    other aspect ratios to check too, in the files `interface(ratio)` gives of the mod installed for one (check_ratios,
    check_switches) and on the recorded screens."""
    settings = settings or load_check_settings()
    recorded = recorded_screens(root)
    problems = check_matches(arrangement, recorded, settings) + check_table(arrangement)
    notes: list[str] = []
    if assets is None or not len(assets.layouts):
        notes.append(S.tr(S.NO_GAME_FILES))
    else:
        problems += check_names(arrangement, assets.layouts)
        problems += check_pictures(arrangement, recorded, assets, settings, picture_settings)
    if pools is None:
        notes.append(S.tr(S.NO_POOL_INPUTS))
    else:
        problems += check_pools(arrangement, *pools, settings.pool_reserve)
    pictures = list(pictures)
    if pictures and interface is None:
        notes.append(S.tr(NO_RATIO_FILES))
    elif pictures:                  # what a switch leaves as an install does is checked once per ratio in use
        once = {picture.in_use: picture for picture in reversed(pictures)}
        problems += check_ratios(interface, arrangement, settings.aspect, once.values())
        problems += check_switches(interface, arrangement, pictures)
        if assets is not None and len(assets.layouts):
            problems += check_recorded_ratios(arrangement, recorded, assets, settings, pictures, picture_settings)
    return Report(problems, notes, len(recorded), english_name_warnings(arrangement, coverage))
