"""The top-screen HUD: which layouts it is made of, and the files of the HUD size mod.

The layouts were identified in the game with research/probes/hud_probe.py.
"""

import hashlib
import re
from collections.abc import Collection, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Protocol

from core.game.files import game_layout
from core.game.files.arc import parse_arc, write_arc
from core.interface.hud.hint import add_hint
from core.game.files.gui.lanl import LANL_TYPE_HASH, parse_lanl
from core.game.files.gui.lyt import LYT_TYPE_HASH, parse_lyt
from core.interface.hud.scale import NO_EDGE, Anchor, AnchorSpec, anchor_all, anchor_point, scale_hud

LANGUAGES = game_layout.TEXT_LANGUAGES     # the game's languages of MH4U; a run's own: game_layout.languages()
QUEST_ARC = "core_quest.arc"
# ARC in <lang>/data/ -> layout -> anchor of every root group, or {root group: anchor} (others are not scaled).
HUD_LAYOUTS: dict[str, dict[str, AnchorSpec | dict[str, AnchorSpec]]] = {
    "core_quest.arc": {
        "ui202": Anchor.TOP_LEFT,      # clock, health, stamina, sharpness, weapon gauges
        "ui203": Anchor.TOP_LEFT,      # party list
        # Hold / fishing gauges; Frenzy icon. The mount gauge (ui204_nori) needs the executable patch.
        "ui204": {"ui204_hold": Anchor.BOTTOM, "ui204_fish": Anchor.BOTTOM, "ui204_virus": Anchor.TOP_LEFT},
        "ui205": Anchor.BOTTOM_RIGHT,  # item and ammo selector
    },
    "core_common.arc": {
        "ui001": Anchor.IN_PLACE,      # prompts (climb...) and names over the characters, placed by the code
    },
}
# ARC in <lang>/data/ -> layout -> {root group: anchor} at the HUD size only in a quest. The layout is one for the
# villages, the Gathering Hall and the quests, so the file keeps these groups at full size, every pane under one null
# (`<group>_frame`, at (0, 0) and scale 1), and the executable gives that null the HUD size towards the anchor while
# the game is in a quest (code_patch.patch_talk_size, quest_frames). Only together with the executable patch.
HUD_IN_QUEST: dict[str, dict[str, dict[str, AnchorSpec]]] = {
    "core_common.arc": {
        # the talk windows (NPCs', quests') and the chat log (its grounds kaiwa02, 03, 04 and its lines, chat), from
        # their bottom-left corner
        "ui005": {"ui005_kaiwa00": Anchor.BOTTOM_LEFT, "ui005_kaiwa01": Anchor.BOTTOM_LEFT,
                  "ui005_kaiwa02": Anchor.BOTTOM_LEFT, "ui005_kaiwa04": Anchor.BOTTOM_LEFT,
                  "ui005_kaiwa03": Anchor.BOTTOM_LEFT, "ui005_chat": Anchor.BOTTOM_LEFT},
    },
}
# ARC in <lang>/data/ -> layout -> root groups whose panes the game's code positions every frame in the file's own
# units (the end caps of the health and stamina bars at x -337 for 150 points, the Charge Blade's phials at y -2,
# the bowgun's ammunition and reload icons). Each is scaled as one: every pane keeps the
# file's numbers under one null (`<group>_frame`, the name the executable's first-pane rule knows) that takes the
# factor, so what the code writes is scaled with it instead of landing in the unscaled units.
HUD_WRAPPED: dict[str, dict[str, tuple[str, ...]]] = {
    "core_quest.arc": {
        "ui202": ("ui202_tairyoku", "ui202_stamina",
                  "ui202_mushi", "ui202_aucher00", "ui202_slash_axe", "ui202_souken", "ui202_tati", "ui202_bowgun00",
                  "ui202_bowgun01", "ui202_hue", "ui202_gunlance", "ui202_guard_axe", "ui202_reload",
                  "ui202_tamakazu30", "ui202_b_tama", "ui202_a_bin", "ui202_panel_bin", "ui202_panel_tama"),
    },
}
FRAME_SUFFIX = "_frame"
# ARC in <lang>/data/ -> layout -> nulls of the file that take the factor as their scale while what is under them keeps
# the file's numbers (scale_hud's `unscaled`), for panes whose size the code writes every frame in the file's units:
# the item selector's icons, whose timer bar (the Wystone's) gets its height from the code, and the world tags,
# whose glyphs and shadows must scale together under the existing first-level nulls.
HUD_SCALED_NULLS: dict[str, dict[str, tuple[str, ...]]] = {
    "core_quest.arc": {
        "ui205": tuple(f"ui205_icon0{i}" for i in range(5)),
    },
    "core_common.arc": {
        "ui001": tuple(f"ui001_pl_name{i}" for i in range(4)),
    },
}
# One per area and language (164 each). The code moves the whole map layout; it is drawn as if the map's
# 128x128 frame started at the screen's top-left corner, so its top-right corner is at (72, 120).
# Only together with the executable patch (code_patch.patch_hud): the code places the map icons.
MAP_ARC = re.compile(r"m\d\d(a\d\d)?_map\d?\.arc")
# MH4G also stores 128 of the 164 layouts alongside the stage. An area can reuse another map's
# layout (m15a00.arc has lyt\quest\m02\ui282a00), so identify the entry independently of the ARC.
_STAGE_ARC = re.compile(r"data/m[0-9]{2}(?:a[0-9]{2})?\.arc")
_MAP_RECORD = ".heavenfall_hud_maps.sha256"
MAP_LAYOUT = re.compile(r"lyt\\quest\\m\d\d\\ui\d{3}(?:a\d\d)?")
# The other copies of the quest atlas qst00_ID, which earlier versions drew the hint's glyph into before it had a
# texture of its own (hint.py): an earlier run's copies are removed
OLD_GLYPH_ARCS = ("core_result.arc", "v05a00_map.arc")
MINIMAP_ANCHOR = (72.0, 120.0)
# Also only with the executable patch, which fixes what the code places: the map icons (they only change size)
# and the mount gauge (its monster face).
CODE_PATCH_LAYOUTS: dict[str, dict[str, AnchorSpec | dict[str, AnchorSpec]]] = {
    "core_quest.arc": {"ui250": Anchor.IN_PLACE, "ui204": {"ui204_nori": Anchor.BOTTOM}},
}


def layouts_of(arc_name: str, with_code_patch: bool) -> dict[str, AnchorSpec | dict[str, AnchorSpec]]:
    """HUD_LAYOUTS of an ARC, plus CODE_PATCH_LAYOUTS when the executable is patched too."""
    layouts = dict(HUD_LAYOUTS.get(arc_name, {}))
    for name, anchor in (CODE_PATCH_LAYOUTS.get(arc_name, {}) if with_code_patch else {}).items():
        current = layouts.get(name)
        layouts[name] = {**current, **anchor} if isinstance(current, dict) and isinstance(anchor, dict) else anchor
    return layouts

UPDATE_TITLE_ID = "0004000e00126100"
# Emulators keep installed titles decrypted on their virtual SD card (install/targets.py, emulator_folders):
# <user folder>/<emulator>/sdmc/Nintendo 3DS/<id>/<id>/title/0004000e/00126100/content/00000000.app
UPDATE_CONTENT = Path("title") / "0004000e" / "00126100" / "content" / "00000000.app"


class GameFiles(Protocol):
    """A RomFS (core.game.executable.romfs.RomFS) or anything else with the same two methods."""
    def read(self, path: str) -> bytes: ...
    def walk(self) -> Iterator[str]: ...


def short_name(entry_name: str) -> str:
    return entry_name.split("\\")[-1]


def minimap_layouts(rom: GameFiles, files: Mapping[str, bytes]) -> Iterator[tuple[str, str, bytes, list[str]]]:
    """Path, language, latest ARC and full layout names for both HUD size and HUD Layout's editor."""
    for path in rom.walk():
        found = game_layout.split_lang_arc(path)
        if not found:
            continue
        lang, name = found
        dedicated = MAP_ARC.fullmatch(name)
        if not dedicated and not _STAGE_ARC.fullmatch(path):
            continue
        raw = files.get(path) or rom.read(path)
        names = [e.name for e in parse_arc(raw).entries
                 if e.type_hash == LYT_TYPE_HASH and (dedicated or MAP_LAYOUT.fullmatch(e.name))]
        if names:
            yield path, lang, raw, names


def quest_frames(factor: float) -> list[tuple[str, str, float, float, float]]:
    """(group, its null, the null's x, y and scale in a quest) of every HUD_IN_QUEST group: the place scale_hud gives
    a null right under the group, anchor + (0 - anchor) * factor."""
    frames = []
    for layouts in HUD_IN_QUEST.values():
        for groups in layouts.values():
            for group, anchor in groups.items():
                x, y = anchor_point(anchor) or (0.0, 0.0)
                frames.append((group, group + FRAME_SUFFIX, x * (1 - factor), y * (1 - factor), factor))
    return frames


def scale_arc(raw: bytes, layouts: Mapping[str, AnchorSpec | Mapping[str, AnchorSpec]], factor: float,
              wrapped: Mapping[str, Collection[str]] | None = None,
              in_quest: Mapping[str, Mapping[str, AnchorSpec]] | None = None,
              scaled_nulls: Mapping[str, Collection[str]] | None = None,
              edge: tuple[float, float] = NO_EDGE) -> bytes:
    """The ARC with the given layouts scaled, together with every animation of the ARC that moves them. `wrapped`:
    layout -> root groups (HUD_WRAPPED) that scale as one null instead of pane by pane. `in_quest`: layout -> root
    groups (HUD_IN_QUEST) left at full size under one null each, which the executable scales in a quest.
    `scaled_nulls`: layout -> nulls of the file (HUD_SCALED_NULLS) that take the factor as their scale and leave what
    is under them as the file has it. `edge`: the interface's size against the game's (scale.py)."""
    arc = parse_arc(raw)
    entries = {e.name if e.name in layouts else short_name(e.name): e
               for e in arc.entries if e.type_hash == LYT_TYPE_HASH}
    animation_entries = [e for e in arc.entries if e.type_hash == LANL_TYPE_HASH]
    animations = [parse_lanl(e.data) for e in animation_entries]
    for name in dict.fromkeys([*layouts, *(in_quest or {})]):
        if name not in entries:
            raise KeyError(f"no layout named {name}")
        layout = parse_lyt(entries[name].data)
        for group in (in_quest or {}).get(name, ()):
            layout.wrap_children(layout.find(group), group + FRAME_SUFFIX, layout.plain_null())
        if name in layouts:
            anchor = layouts[name]
            anchors = anchor if isinstance(anchor, Mapping) else anchor_all(layout, anchor)
            frames = []
            for group in (wrapped or {}).get(name, ()):
                frames.append(group + FRAME_SUFFIX)
                layout.wrap_children(layout.find(group), frames[-1], layout.plain_null())
            scale_hud(layout, animations, factor, anchors, [*frames, *(scaled_nulls or {}).get(name, ())], edge)
        entries[name].data = layout.to_bytes()
    for entry, file in zip(animation_entries, animations):
        entry.data = file.to_bytes()
    return write_arc(arc)


def hint_files(rom: GameFiles) -> Iterator[tuple[str, bytes]]:
    """(RomFS path, new ARC) of the quest HUD of each language with only the target switch hint (hint.py) and its
    texture."""
    for lang in game_layout.languages():
        path = game_layout.lang_arc(lang, QUEST_ARC)
        yield path, add_hint(rom.read(path), lang)


def hud_files(rom: GameFiles, factor: float,
              with_code_patch: bool = False, target_hint: bool = False,
              edge: tuple[float, float] = NO_EDGE, *, hud_minimap: bool = False) -> Iterator[tuple[str, bytes]]:
    """(RomFS path, new ARC) of every file of the HUD size mod, for the 5 languages, all from the base game's
    copies (`rom`: the mod runs the base game's code and ships its data).
    `with_code_patch` adds the minimap and the mount gauge: only together with code_patch.patch_hud in the
    executable. With `hud_minimap`, HUD Layout scales the map and icons together on the top screen, so the files
    stay at native size for the touch panel. `target_hint` adds the target switch hint to the item selector and
    shrinks it with the selector. `edge` keeps the HUD at the edges of a picture of another shape, at any `factor`.
    At full size nothing needs that patch: the mount gauge moves, the map and the talk windows stay the game's (the
    executable moves the map, cheats/aspect_ratio.py)."""
    smaller = factor < 1
    for lang in game_layout.languages():
        for arc_name in HUD_LAYOUTS:
            path = game_layout.lang_arc(lang, arc_name)
            raw = rom.read(path)
            if target_hint and arc_name == QUEST_ARC:
                raw = add_hint(raw, lang)
            layouts = layouts_of(arc_name, with_code_patch or not smaller)
            if hud_minimap:
                layouts.pop("ui250", None)
            yield path, scale_arc(raw, layouts, factor,
                                  HUD_WRAPPED.get(arc_name),
                                  HUD_IN_QUEST.get(arc_name) if with_code_patch and smaller else None,
                                  HUD_SCALED_NULLS.get(arc_name), edge)
    if with_code_patch and smaller and not hud_minimap:
        for path, _, raw, names in minimap_layouts(rom, {}):
            yield path, scale_arc(raw, {name: MINIMAP_ANCHOR for name in names}, factor)


def find_update() -> Path | None:
    """The update's 00000000.app installed in an emulator, if any: for research tools that build from it on
    purpose (research/probes/port_probe.py update_app); a run never looks for it."""
    from core.install.targets import emulator_folders, sd_folder
    for folder in emulator_folders():
        sd_card = sd_folder(folder) / "Nintendo 3DS"
        if sd_card.is_dir():
            for path in sorted(sd_card.glob("*/*/" + UPDATE_CONTENT.as_posix())):
                if path.is_file():
                    return path
    return None


def record_map_files(mod_dir: Path, paths: Iterable[str]) -> None:
    """Track only the HUD's own combined stage archives for cleanup when writing directly into a mod folder."""
    records = []
    for path in paths:
        if _STAGE_ARC.fullmatch(path):
            digest = hashlib.sha256((mod_dir / "romfs" / path).read_bytes()).hexdigest()
            records.append(f"{digest}  {path}\n")
    if records:
        (mod_dir / _MAP_RECORD).write_text("".join(sorted(records)), encoding="ascii")


def hud_paths(mod_dir: Path) -> list[Path]:
    """Every file the HUD size mod can leave in a mod folder (core ARCs, the map ARCs, and the copies of the quest
    atlas earlier versions drew the hint's glyph into: OLD_GLYPH_ARCS)."""
    paths = []
    for lang in game_layout.languages():
        folder = Path(mod_dir) / "romfs" / game_layout.current().lang_dir(lang)
        old = OLD_GLYPH_ARCS if game_layout.current().western else ()     # MH4G never had them
        paths += [folder / name for name in dict.fromkeys([*HUD_LAYOUTS, *old])]
        if folder.is_dir():
            paths += [p for p in folder.iterdir() if MAP_ARC.fullmatch(p.name)]
    # A stage may belong to a different mod or have been edited since the HUD was written.
    record = Path(mod_dir) / _MAP_RECORD
    if record.is_file():
        for line in record.read_text(encoding="ascii", errors="replace").splitlines():
            digest, _, name = line.partition("  ")
            if _STAGE_ARC.fullmatch(name):
                path = Path(mod_dir) / "romfs" / name
                if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                    paths.append(path)
    return paths


def remove_hud_files(mod_dir: Path, replacing: Iterable[str] = ()) -> None:
    """Check all combined-stage destinations before removing anything, including on a second HUD install."""
    owned = set(hud_paths(mod_dir))
    for path in replacing:
        if _STAGE_ARC.fullmatch(path):
            target = Path(mod_dir) / "romfs" / path
            if target.exists() and target not in owned:
                raise FileExistsError(f"Existing stage {path} has other changes. Choose a separate mod folder.")
    for path in owned:
        path.unlink(missing_ok=True)
    (Path(mod_dir) / _MAP_RECORD).unlink(missing_ok=True)


def write_hud_files(mod_dir: Path, rom: GameFiles, factor: float,
                    with_code_patch: bool = False, target_hint: bool = False) -> list[Path]:
    """Write the HUD size mod into a mod folder (romfs/<lang>/data/...). Files of an earlier run are replaced.
    See hud_files() for `with_code_patch` and `target_hint`."""
    files = dict(hud_files(rom, factor, with_code_patch, target_hint))
    remove_hud_files(mod_dir, files)
    written = []
    root = Path(mod_dir) / "romfs"
    for path, data in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        written.append(target)
    record_map_files(Path(mod_dir), (path.relative_to(root).as_posix() for path in written))
    return written
