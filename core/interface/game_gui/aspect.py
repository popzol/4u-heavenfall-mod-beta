"""The interface as the game draws it on a picture of any of the mod's aspect ratios, installed for it or switched to it
in the game (section 2). The pictures (render.py), the
checker (check.py) and the tests read it.

* **The picture** (`Picture`): the ratio in use and the installer's, the box of the interface it shows (in the game's
  pixels: the 400 x 240 frame, `ex` more on each side of a wide one, `ey` more above and below a tall one) and the four
  numbers aspect_ratio.c works out each frame (`way`, `rise`, `side_way`, `side_rise`).
* **What moves a pane at run time**, each read from the tables the build writes, as the code does: the anchors' table
  (`AnchorTable`: aspect_group_x / _y, and aspect_draw's fits), the engine's (`EngineTable`: game_gui_engine.c), the
  frames (`frame_place`: single_screen_frames.c). tests/cheats/test_aspect_ratio.py, test_game_gui_engine.py and
  test_single_screen_camaradas.py run that code beside these.
* **A run's interface** (`Interface`, `Runs`): the layouts a single-screen run ships for an installer's ratio
  with those tables, and where each pane of a root group is drawn (`Interface.panes`) for the groups shown. What the
  game itself writes to a group (its translate) is the caller's to give; the file's otherwise.

Positions are the game's pixels from the frame's top-left corner; a layout's x grows to the left and its y upwards."""

import struct
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cached_property

from core.cheats.aspect_table import GAME_HEIGHT, GAME_RATIO, GAME_WIDTH, OFF, Ratio, cheat_ratio, menu_ratios
from core.game.files import game_layout
from core.game.files.arc import parse_arc
from core.game.files.gui.lyt import LYT_TYPE_HASH, Layout, Pane, PaneKind, name_hash, parse_lyt
from core.interface.game_gui import engine, geometry
from core.interface.hud import anchors
from core.interface.single_screen.layout.single_screen_frames import FRAME_SUFFIX, PROMPT_RULE, Frame, Frames

PROMPT_GROUPS = ("ui006_button00", "ui006_button01", "ui006_key_assign")    # with the panel, a yes / no prompt's
HALF_WIDTH, HALF_HEIGHT = GAME_WIDTH / 2, GAME_HEIGHT / 2
Point = tuple[float, float]


@dataclass(frozen=True)
class Picture:
    """The ratio in use and the one the mod was installed for (the files' and the engine's table's)."""
    in_use: Ratio = GAME_RATIO
    installed: Ratio = GAME_RATIO

    @cached_property
    def size(self) -> Point:
        """The interface's width and height against the game's frame."""
        return self.in_use.factors()[1:]

    @cached_property
    def edge(self) -> Point:
        """The same of the ratio the files were made for."""
        return self.installed.factors()[1:]

    @cached_property
    def side_way(self) -> float:
        return HALF_WIDTH * (self.size[0] - 1)

    @cached_property
    def side_rise(self) -> float:
        return HALF_HEIGHT * (self.size[1] - 1)

    @cached_property
    def way(self) -> float:
        return HALF_WIDTH * (self.size[0] - self.edge[0])

    @cached_property
    def rise(self) -> float:
        return HALF_HEIGHT * (self.size[1] - self.edge[1])

    @cached_property
    def box(self) -> geometry.Box:
        return -self.side_way, -self.side_rise, GAME_WIDTH + self.side_way, GAME_HEIGHT + self.side_rise

    @cached_property
    def live(self) -> bool:
        return self.in_use != self.installed

    def __str__(self) -> str:
        return f"{self.installed.name} > {self.in_use.name}" if self.live else self.in_use.name


GAME_PICTURE = Picture()


def ratios() -> tuple[Ratio, ...]:
    """The 8 ratios the game can have in use: the list's and the Cheats group's."""
    return *menu_ratios(), cheat_ratio()


def ratio_named(name: str) -> Ratio:
    """The ratio a player's word names (OFF: the game's own)."""
    name = GAME_RATIO.name if name == OFF else name
    found = next((ratio for ratio in ratios() if ratio.name == name), None)
    if found is None:
        raise ValueError(f"no aspect ratio {name!r}: {', '.join(ratio.name for ratio in ratios())}")
    return found


def installed_for(ratio: Ratio) -> Ratio:
    """The installer's ratio whose files show `ratio` with no switch; the Cheats group's has none: the game's own."""
    return ratio if ratio in menu_ratios() else GAME_RATIO


# ---- the anchors' table --------------------------------------------------------------------------------------------

class AnchorTable:
    """The block `aspect_anchors` (hud/anchors.py `anchor_table`) read back, and what aspect_ratio.c does with it."""

    def __init__(self, table: bytes, rules: anchors.AnchorRules | None = None):
        self.rules = rules or anchors.load_anchor_rules()
        count, = anchors.TABLE_HEADER.unpack_from(table)
        at = anchors.TABLE_HEADER.size
        self.entries = {hash_: (low, high) for hash_, low, high in (
            anchors.TABLE_ENTRY.unpack_from(table, at + n * anchors.TABLE_ENTRY.size) for n in range(count))}
        at += count * anchors.TABLE_ENTRY.size
        count = anchors.TABLE_HEADER.unpack_from(table, at)[0] if at < len(table) else 0
        at += anchors.TABLE_HEADER.size
        self.fits: dict[tuple[int, int], tuple[float, float, float, float]] = {}
        self.refits: set[int] = set()               # the groups aspect_draw adjusts
        for n in range(count):
            group, pane, *fit = anchors._FIT.unpack_from(table, at + n * anchors._FIT.size)
            self.fits[group, pane] = tuple(fit)
            self.refits.add(group)

    def world(self, group: str) -> bool:
        """The group's first-level panes are points of the world: the camera places them, not the frame."""
        return self.entries.get(name_hash(group)) == (anchors.WORLD_NULLS,) * 2

    def move(self, group: str, picture: Picture, x: float = 0.0, nulls: Iterable[tuple[float, float]] = ()) -> Point:
        """What aspect_group_x and aspect_group_y add to the group's place, in layout units. `x`: its translate;
        `nulls`: the (x, scale) of its first nulls, each the first child of the one above."""
        entry = self.entries.get(name_hash(group))
        if entry is None or entry == (anchors.WORLD_NULLS,) * 2:
            return 0.0, 0.0
        low, high = entry
        width, height = picture.size
        if low == high >= anchors.HUD_CODES:
            corner = low >= anchors.CORNER_CODES
            code = low - (anchors.CORNER_CODES if corner else anchors.HUD_CODES)
            fitted = (1.0, 1.0) if corner else picture.edge
            return (((code >> 2) - 1) * HALF_WIDTH * (width - fitted[0]),
                    ((code & 3) - 1) * HALF_HEIGHT * (height - fitted[1]))
        if low == high:
            side = low
        elif low < high:
            side = anchors.side_of(low - x, high - x, self.rules)
        else:
            scale = 1.0
            for null_x, null_scale in nulls:
                x, scale = x + scale * null_x, scale * null_scale
            side = anchors.side_of(HALF_WIDTH - x - scale * (HALF_WIDTH - high),
                                   HALF_WIDTH - x - scale * (HALF_WIDTH - low), self.rules)
        return -side * picture.side_way, 0.0

    def growth(self, group: str, pane: str, picture: Picture) -> Point:
        """How much wider and taller aspect_draw makes a backdrop's sprite than its file (1, 1: as it is)."""
        half_x, half_y, *_origin = self.fits.get((name_hash(group), name_hash(pane)), (0.0, 0.0))
        half_x = abs(half_x)            # its sign: the sprite is on its side

        def grown(half: float, extent: float, size: Point) -> float:
            return 1.0 if half <= 0 or extent <= half or size == (1.0, 1.0) else extent / half
        return tuple(grown(half, middle * picture.size[axis], picture.size)
                     / grown(half, middle * picture.edge[axis], picture.edge)
                     for axis, half, middle in ((0, half_x, HALF_WIDTH), (1, half_y, HALF_HEIGHT)))

    def fitted(self, group: str, pane: Pane, picture: Picture) -> tuple[Point, Point] | None:
        """(position, size) aspect_draw gives a backdrop's sprite or a row's null as it draws; None: the file's."""
        if not picture.live or name_hash(group) not in self.refits:
            return None
        fit = self.fits.get((name_hash(group), name_hash(pane.name)))
        if fit is None or (pane.kind == PaneKind.SPRITE) != bool(fit[0]):
            return None
        half_x, _half_y, origin_x, origin_y = fit
        x, y = pane.position[:2]
        if pane.kind != PaneKind.SPRITE:
            return (x - origin_x * picture.way, y), (0.0, 0.0)
        by_x, by_y = self.growth(group, pane.name, picture)
        wider, taller = (by_y, by_x) if half_x < 0 else (by_x, by_y)
        return ((x * by_x + origin_x * (by_x - 1), y * by_y + origin_y * (by_y - 1)),
                (pane.size[0] * wider, pane.size[1] * taller))


# ---- the game GUI engine's table -----------------------------------------------------------------------------------

@dataclass(frozen=True)
class Place:
    """A block's place on a screen (game_gui_engine.c `struct place`)."""
    block: int
    flags: int
    priority: int
    scale: float
    cx: Point                           # per own screen (engine.OWN_SCREENS)
    cy: float

    @property
    def hidden(self) -> bool:
        return bool(self.flags & engine.HIDDEN)

    @property
    def side(self) -> int:
        return next((side for side, flag in engine.SIDE_FLAGS.items() if self.flags & flag), anchors.CENTRE)

    def on_top(self, own: str) -> bool:
        view = self.flags & engine.VIEWS["bottom"]
        return own == "top" if self.flags & engine.KEEP_VIEW else view == engine.VIEWS["top"]

    def null(self, picture: Picture, own: str, translate: Point = (0.0, 0.0)) -> tuple[Point, float]:
        """(position, scale) of the wrapper null the engine writes (write_target)."""
        way = -self.side * picture.way if self.on_top(own) else 0.0
        k = self.scale - 1
        return ((self.cx[engine.OWN_SCREENS.index(own)] + way + k * translate[0], self.cy + k * translate[1]),
                self.scale)


class EngineTable:
    """The game GUI engine's table (engine.engine_table) read back, and where the engine puts each group."""

    def __init__(self, table: bytes):
        header = engine.HEADER.unpack_from(table)
        (_magic, names, targets, directs, screens, terms, blocks, entries,
         name_at, target_at, direct_at, screen_at, term_at, default_at, entry_at) = header[:15]

        def records(form: struct.Struct, at: int, count: int) -> list[tuple]:
            return [form.unpack_from(table, at + n * form.size) for n in range(count)]
        self.names = [record[0] for record in records(engine.NAME, name_at, names)]
        self._name = {record[0]: record for record in records(engine.NAME, name_at, names)}
        self._targets = records(engine.TARGET, target_at, targets)
        self._directs = records(engine.DIRECT, direct_at, directs)
        self._screens = records(engine.SCREEN, screen_at, screens)
        self._terms = struct.unpack_from(f"<{terms}H", table, term_at)
        self._defaults = [self._place(record) for record in records(engine.PLACE, default_at, blocks)]
        self._entries = [self._place(record) for record in records(engine.PLACE, entry_at, entries)]

    @staticmethod
    def _place(record: tuple) -> Place:
        block, flags, priority, scale, *cx, cy = record
        return Place(block, flags, priority, scale, tuple(cx), cy)

    def screen(self, shown: Iterable[str]) -> int | None:
        """The first screen whose rule the shown groups match (its place in Arrangement.screens_of)."""
        seen = {name_hash(name) for name in shown}

        def listed(first: int, count: int) -> list[bool]:
            return [self.names[term] in seen for term in self._terms[first:first + count]]
        for n, (all_at, all_n, any_at, any_n, none_at, none_n, _first, _count) in enumerate(self._screens):
            if all(listed(all_at, all_n)) and (not any_n or any(listed(any_at, any_n))) \
                    and not any(listed(none_at, none_n)):
                return n
        return None

    def place(self, screen: int | None, block: int) -> Place:
        if screen is not None:
            first, count = self._screens[screen][6:]
            found = next((place for place in self._entries[first:first + count] if place.block == block), None)
            if found:
                return found
        return self._defaults[block]

    def group_place(self, screen: int | None, group: str) -> Place | None:
        """The place of a root group's own block; None: the engine leaves the group alone."""
        name = self._name.get(name_hash(group))
        return None if name is None or name[1] == engine.NO_INDEX else self.place(screen, name[1])

    def nulls(self, screen: int | None, group: str, picture: Picture, own: str,
              translate: Point = (0.0, 0.0)) -> dict[int, tuple[Point, Point]] | None:
        """Pane hash -> (position, scale) of every null the engine writes under `group` (own: the screen the game shows
        it on); None where the group is not drawn on the top screen."""
        place = self.group_place(screen, group)
        if place is None:
            return {}
        first, count = self._name[name_hash(group)][2:4]
        targets = [(pane, direct, place if block == engine.NO_INDEX else self.place(screen, block),
                    block != engine.NO_INDEX) for pane, direct, block in self._targets[first:first + count]]
        parted = any(part for *_target, part in targets)
        if not place.on_top(own) or (place.hidden and not any(part and not at.hidden for *_t, at, part in targets)):
            return None
        out = {}
        for pane, direct, at, _part in targets:
            (x, y), scale = at.null(picture, own, translate)
            sizes = (scale, scale)
            if direct != engine.NO_INDEX:
                base_x, base_y, size_x, size_y = self._directs[direct]
                x, y, sizes = x + scale * base_x, y + scale * base_y, (scale * size_x, scale * size_y)
            out[pane] = (x, y), (0.0, 0.0) if parted and at.hidden else sizes
        return out


# ---- the frames ----------------------------------------------------------------------------------------------------

def frame_of(frames: Frames, group: str, shown: Iterable[str]) -> Frame | None:
    """The frame the frames' block gives `group` while the groups `shown` are (PROMPT_RULE among them: a yes / no
    prompt is open): of the overlay for an overlay's set, else of the scene; None: the game's place."""
    shown = set(shown)
    name = frames.set_of(group)
    if name is None or (PROMPT_RULE in shown and name in frames.prompt_off):
        return None
    apart = any(scene.frame(name) for scene in frames.overlays)
    chosen = frames.overlay(shown) if apart else frames.scene(shown)
    return chosen.frame(name) if chosen else None


def frame_place(frame: Frame | None, picture: Picture, translate: Point = (0.0, 0.0)) -> tuple[Point, float]:
    """(position, scale) of the null a frame writes (single_screen_frames.c `frame`)."""
    from core.interface.single_screen.executable.single_screen_frames import null_place
    if frame is None:
        return (0.0, 0.0), 1.0
    cx, cy, scale = null_place(*frame.at_width(picture.size[0]))
    return (cx - frame.way * picture.side_way + (scale - 1) * translate[0], cy + (scale - 1) * translate[1]), scale


# ---- what a screen shows -------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Scene:
    """A screen of the game: the groups shown, by which the code chooses its arrangement, and those drawn on the top
    screen (root group -> its translate where the mod's code writes one, in pixels right and down of its file's)."""
    name: str
    shown: frozenset[str]
    drawn: Mapping[str, Point] = field(default_factory=dict)


def help_groups(shown: Iterable[str]) -> dict[str, Point]:
    """The ui006 groups single_screen_prompt.s brings to the top screen with the groups `shown`, each with its shift:
    all at their own place for an open yes / no prompt (PROMPT_RULE), else those of the character creation's prompt
    (its three: the rest go up too, at their own place, and it shows none of them), none while a group of
    `stay_bottom` keeps them on the touch screen (Mod Settings open: not), or those of the first `help_top` place whose
    `when` has one of the groups or is empty, and whose `unless` has none. `shown` may name the flags the places wait
    for (single_screen.HELP_WHEN_FLAGS); no forge-style screen is on."""
    from core.interface.single_screen.executable import single_screen
    shown = set(shown)
    top, menu = single_screen.help_top(), single_screen.creation.creation_prompt()
    if PROMPT_RULE in shown:
        return dict.fromkeys((top.group, *PROMPT_GROUPS), (0.0, 0.0))
    if shown & set(menu.groups) and not shown & set(menu.unless):
        return {name: (x, y) for name, x, y in menu.shift}
    if shown & set(top.stay_bottom) and single_screen.HELP_WHEN_FLAGS[0] not in shown:
        return {}
    place = next((place for place in top.places if not shown & set(place.unless) and (
        shown & {*place.when, *place.when_flags} or not (place.when or place.when_flags))), None)
    return {} if place is None else place_groups(place, top)


def place_groups(place, top) -> dict[str, Point]:
    """The ui006 groups a `help_top` place brings up, each with its shift (`top`: the HelpTop, whose panel's groups
    move together)."""
    return {**(dict.fromkeys((top.group, *top.also), place.shift) if place.panel else {}), **dict(place.groups)}


def engine_scenes(arrangement, mode: str = "single_screen") -> list[Scene]:
    """A scene per screen of the arrangement: its rule's groups shown, and drawn its blocks (all the groups of each: a
    block is one panel, whatever page it shows) with the description panel and the counters the mod adds there."""
    from core.interface.single_screen.layout.single_screen_frames import frame_settings
    frames, owner, out = frame_settings(), arrangement.owners(), []
    for screen in arrangement.screens_of(mode):
        choices = [screen.when.any, *((group,) for group in screen.when.any)] or [()]
        shown = next(found for some in choices if arrangement.matching(
            found := {*screen.when.all, *some}, mode)[:1] == [screen])
        up = dict.fromkeys([*screen.blocks, *(owner[group] for group in sorted(shown) if group in owner)])
        groups = [group for block in up if not arrangement.hides(screen, block, mode)
                  for group in arrangement.blocks[block].groups]
        overlay = frames.overlay(shown)
        for name, _frame in overlay.frames if overlay else ():
            groups += dict(frames.sets)[name]
        groups += [group for group in sorted(shown) if group not in owner]
        out.append(Scene(f"{screen.number} {screen.id}", frozenset(shown),
                         {**dict.fromkeys(groups, (0.0, 0.0)), **help_groups(shown)}))
    return out


def frame_scenes(frames: Frames) -> list[Scene]:
    """A scene per scene and overlay of the frames: the groups its rule asks for and its framed sets; with the flag of
    the `help_top` place made for it, which has its name."""
    from core.interface.single_screen.executable import single_screen
    flags, out = {place.name: place.when_flags for place in single_screen.help_top().places}, []
    for scene in (*frames.scenes, *frames.overlays):
        shown = {*scene.all, *scene.any[:1], *flags.get(scene.name, ())}
        groups = [group for group in (*scene.all, *scene.any) if group != PROMPT_RULE]
        groups += [group for name, _frame in scene.frames for group in dict(frames.sets)[name]]
        out.append(Scene(f"frames: {scene.name}", frozenset(shown),
                         {**dict.fromkeys(groups, (0.0, 0.0)), **help_groups(shown)}))
    return out


def help_scenes() -> list[Scene]:
    """A scene per `help_top` place: the groups it waits for, and the ui006 groups it brings up."""
    from core.interface.single_screen.executable import single_screen
    top, menu = single_screen.help_top(), single_screen.creation.creation_prompt()
    out = []
    for place in top.places:
        apart = menu.unless[:1] if set(place.when) & set(menu.groups) else ()
        out.append(Scene(f"help: {place.name}", frozenset((*place.when[:1], *place.when_flags, *apart)),
                         {**dict.fromkeys(place.when, (0.0, 0.0)), **place_groups(place, top)}))
    return out


# ---- a run's interface ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Drawn:
    """A sprite or a text of a root group where the game draws it on the top screen."""
    group: str
    pane: str
    kind: PaneKind
    box: geometry.Box


def _moved(part: Drawn, at: Point) -> Drawn:
    """`part` as its group draws it at the translate `at`, from where it is at 0."""
    left, top, right, bottom = part.box
    return Drawn(part.group, part.pane, part.kind, (left - at[0], top - at[1], right - at[0], bottom - at[1]))


@dataclass
class Interface:
    """The files and tables a single-screen run ships for the ratio `installed`."""
    installed: Ratio
    layouts: Mapping[str, Layout]                       # short name -> the layout, its backdrops grown
    anchors: AnchorTable
    engine: EngineTable
    frames: Frames
    screens: Mapping[str, str] = field(default_factory=dict)    # layout -> the screen the game shows an arranged one on

    def __post_init__(self):
        self._roots = {root.name: (name, root) for name, layout in self.layouts.items() for root in layout.roots}
        self._screens: dict[frozenset[str], int | None] = {}
        self._still: dict[tuple[str, bool], list[Drawn]] = {}       # what no code writes, at a translate of 0

    def groups(self) -> Iterable[str]:
        return self._roots.keys()

    def layout_of(self, group: str) -> str:
        return self._roots[group][0]

    def root(self, group: str) -> Pane:
        return self._roots[group][1]

    def refitted(self, other: "Interface") -> dict[str, bool]:
        """The root groups whose place depends on the ratio the mod was installed for -> whether their panes do too:
        their file differs from `other`'s or a refit adjusts it (True), or only the engine or the HUD's code places
        them from there (False: `placed` says all). Every other group is drawn from the same file by the ratio in use
        alone."""
        changed = {name for name, layout in self.layouts.items()
                   if layout is not (same := other.layouts.get(name)) and (same is None or layout.data != same.data)}
        out = {}
        for group, (name, _root) in self._roots.items():
            if name in changed or name_hash(group) in self.anchors.refits:
                out[group] = True
            elif self.engine.group_place(None, group) or anchors.HUD_CODES <= self.anchors.entries.get(
                    name_hash(group), (0, 0))[0] < anchors.CORNER_CODES:
                out[group] = False
        return out

    def draw(self, scene: Scene, picture: Picture, every: bool = False) -> dict[str, list[Drawn]]:
        """Root group -> its panes, of each group of the scene that draws any (`panes`)."""
        out = {}
        for group, (right, down) in scene.drawn.items():
            if group in self._roots:
                x, y = self._roots[group][1].position[:2]
                found = self.panes(group, picture, scene.shown, (x - right, y - down), every)
                if found:
                    out[group] = found
        return out

    def placed(self, group: str, picture: Picture, shown: Iterable[str] = (), translate: Point | None = None
               ) -> tuple[Point, dict[int, tuple[Point, Point]]] | None:
        """(where the group is drawn, pane hash -> the (position, scale) of each null the code writes under it) with the
        groups `shown`, at the group's `translate` (layout units; None: its file's). None: not on the top screen, or a
        group of points of the world, which the camera places."""
        if picture.installed != self.installed:
            raise ValueError(f"these files are for {self.installed.name}, the picture {picture} for another ratio")
        name, root = self._roots[group]
        if self.anchors.world(group):
            return None
        translate = tuple(root.position[:2]) if translate is None else translate
        shown = frozenset(shown)
        if shown not in self._screens:
            self._screens[shown] = self.engine.screen(shown)
        written = self.engine.nulls(self._screens[shown], group, picture, self.screens.get(name, "top"), translate)
        if written is None:
            return None
        if self.frames.set_of(group):       # the HUD's own `_frame` nulls (hud/build.py HUD_WRAPPED) keep the file's
            frame, scale = frame_place(frame_of(self.frames, group, shown), picture, translate)
            written[name_hash(group + FRAME_SUFFIX)] = frame, (scale, scale)
        chain, pane = [], root
        while pane.children and pane.children[0].kind == PaneKind.NULL:
            pane = pane.children[0]
            place, scale = written.get(name_hash(pane.name), (pane.position, pane.scale))
            chain.append((place[0], scale[0]))
        move = self.anchors.move(group, picture, translate[0], chain)
        return (translate[0] + move[0], translate[1] + move[1]), written

    def panes(self, group: str, picture: Picture, shown: Iterable[str] = (), translate: Point | None = None,
              every: bool = False, moved: Mapping[str, float] = {}) -> list[Drawn]:
        """Where the game draws what `group` shows as its layout loads (`every`: what it hides too), `placed` there.
        `moved`: the x its code gives a pane."""
        found = self.placed(group, picture, shown, translate)
        if found is None:
            return []
        (at, written), root = found, self.root(group)
        written |= {name_hash(pane.name): ((moved[pane.name], pane.position[1]), pane.scale)
                    for pane in (root.walk() if moved else ()) if pane.name in moved}

        def drawn(pane: Pane) -> tuple[Point, Point, Point]:
            place, scale = written.get(name_hash(pane.name), (pane.position[:2], pane.scale))
            size = pane.size
            fit = self.anchors.fitted(group, pane, picture)
            if fit is not None:
                place, size = fit[0], fit[1] if pane.kind == PaneKind.SPRITE else size
            return place, size, scale
        if not written and not (picture.live and name_hash(group) in self.anchors.refits):
            if (group, every) not in self._still:
                self._still[group, every] = [Drawn(group, pane.name, pane.kind, box) for pane, box in
                                             geometry.root_boxes(root, "top", (0.0, 0.0), drawn, every)]
            return [_moved(part, at) for part in self._still[group, every]]
        return [Drawn(group, pane.name, pane.kind, box)
                for pane, box in geometry.root_boxes(root, "top", at, drawn, every)]


def _short(name: str) -> str:
    return name.replace("/", "\\").split("\\")[-1]


def _is_interface(path: str) -> bool:
    """The archive holds layouts of the interface in the language read (anchors.run_anchor_table's archives)."""
    game = game_layout.current()
    found = game.split_lang_arc(path)
    return bool(found) and found[0] == game.languages[0] and bool(
        anchors.BACKDROP_ARC.fullmatch(found[1]) or path in anchors.COMBINED_ROOMS or found[1] in anchors.WEAPON_ARCS)


class Runs:
    """`runs(ratio)`: the interface of a single-screen run installed for `ratio`, made by the pipeline's own steps (the
    HUD at the game's size, the single-screen mode, the anchors) over the game file `rom` of the version `game`, in its
    first language. Each is made once, and what the ratios have in common is read once: a layout two of them ship byte
    for byte is one parsed layout, and the anchors' table is worked out again only when what it reads has changed."""

    def __init__(self, rom, game: game_layout.GameLayout):
        self._rom, self._game = rom, replace(game, languages=game.languages[:1])
        self._made: dict[Ratio, Interface] = {}
        self._layouts: dict[bytes, Layout] = {}
        self._tables: dict[tuple, bytes] = {}

    def __call__(self, ratio: Ratio) -> Interface:
        if ratio not in self._made:
            with game_layout.using(self._game):
                self._made[ratio] = self._run(ratio)
        return self._made[ratio]

    def _run(self, installed: Ratio) -> Interface:
        from core.interface.game_gui.build import LAYOUT_SCREENS
        from core.interface.hud.build import hud_files
        from core.interface.single_screen.layout.single_screen_frames import frame_settings
        from core.interface.single_screen.run import single_screen_romfs
        edge = installed.factors()[1:]
        prior = {} if edge == (1.0, 1.0) else dict(hud_files(self._rom, 1.0, edge=edge))
        made = single_screen_romfs(self._rom, prior, edge)
        files = {**prior, **made.files}
        inputs = self._table_inputs(files, made.engine_groups)
        if inputs in self._tables:          # only the backdrops, which each ratio grows its own way
            grown = dict(anchors.backdrop_files(self._rom, files, edge, anchors.load_anchor_rules()))
        else:
            grown, self._tables[inputs] = anchors.interface_anchors(self._rom, files, edge, made.engine_groups)
        return Interface(installed, self._read({**files, **grown}), AnchorTable(self._tables[inputs]),
                         EngineTable(made.engine_table), frame_settings(hud_size="100"), LAYOUT_SCREENS)

    def _parsed(self, data: bytes) -> Layout:
        if data not in self._layouts:
            self._layouts[data] = parse_lyt(data)
        return self._layouts[data]

    def _table_inputs(self, files: Mapping[str, bytes], groups: Iterable[str]) -> tuple:
        """What the anchors' table takes from a run: the engine's groups and every layout the run changed; of the
        HUD's, whose files move with the ratio, only the groups' names (anchors.hud_entries)."""
        owned, out = anchors.hud_owned_layouts(), [frozenset(groups)]
        for path in sorted(files):
            for entry in parse_arc(files[path]).entries if _is_interface(path) else ():
                if entry.type_hash == LYT_TYPE_HASH:
                    out.append((path, entry.name, tuple(root.name for root in self._parsed(entry.data).roots)
                                if _short(entry.name) in owned else entry.data))
        return tuple(out)

    def _read(self, files: Mapping[str, bytes]) -> dict[str, Layout]:
        """Short name -> the layout of the archives as the run ships them (`files` over the game's). A layout two of
        them hold is the copy with a frame's nulls, if one has them (single_screen.json `only_in`), else the first."""
        out: dict[str, Layout] = {}
        suffix, framed = FRAME_SUFFIX.encode(), set()
        for path in filter(_is_interface, self._rom.walk()):
            for entry in parse_arc(files.get(path) or self._rom.read(path)).entries:
                name = _short(entry.name)
                if entry.type_hash == LYT_TYPE_HASH and (
                        name not in out or name not in framed and suffix in entry.data):
                    out[name] = self._parsed(entry.data)
                    if suffix in entry.data:
                        framed.add(name)
        return out
