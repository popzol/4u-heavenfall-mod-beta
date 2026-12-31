"""Shared input, records, messages and board checks for both editions."""

import hashlib
import inspect
import json
from dataclasses import dataclass
from functools import cached_property, wraps
from pathlib import Path

from core.app.edition import edition
from core.equipment.exclusives import model_tables, models, online, palicos, pieces, records, texts, voices
from core.equipment.exclusives.other_game import LAYOUTS, OTHER, REQUIRED, OtherGame
from core.equipment.mhgen.xx_sources import read_sources
from core.game.data.paths import CURATED_DIR
from core.equipment.new_gear import felyne_data
from core.game.executable import titles
from core.game.executable.code_space import load_layout
from core.game.executable.containers import ExtractError
from core.game.executable.extract import ncch_identity
from core.game.executable.memory_boot import MemoryPlanError
from core.game.executable.output import CODE_PATH
from core.game.executable.romfs import RomFS
from core.game.executable.versions import UnsupportedVersion
from core.game.files import game_layout
from core.interface.japanese_text import display, font, keyboard, keyboard_files, letters
from core.gameplay.event_quests.event_board import (
    FILE_MAX, patch_event_quests, patch_host_file, supports_event_quests,
)


def combined_models(function):
    """Keep the pack plan, Layered Gear catalogs, randomizers and output in one base-specific scope."""
    signature = inspect.signature(function)

    @wraps(function)
    def scoped(*args, **kwargs):
        settings = signature.bind(*args, **kwargs).arguments["settings"]
        if not settings.exclusives:
            return function(*args, **kwargs)
        with models.installed(game_layout.current().name):
            try:
                return function(*args, **kwargs)
            except MemoryPlanError as error:
                raise MemoryPlanError(f"Remove the other game to free memory. {error}") from error

    return scoped


def second_game(path: Path | None, base: str) -> OtherGame:
    wanted = OTHER[base]
    need = f"{REQUIRED[wanted]}: "
    if not path or not Path(path).is_file():
        raise ValueError(need + "choose the other base game")
    try:
        title, decrypted = ncch_identity(Path(path))
    except (ExtractError, OSError) as exc:
        raise ValueError(need + str(exc)) from exc
    if not decrypted:
        raise ValueError(need + "this file is encrypted")
    if title in titles.MH4U_UPDATES:
        raise ValueError(need + "this is an update. Choose the base game. No separate update is needed")
    if title in titles.MHXX_REGIONS:
        raise ValueError(need + "this is Monster Hunter XX")
    if title in titles.MHGEN_REGIONS:
        raise ValueError(need + "this is Monster Hunter Generations")
    if not titles.mh4u_region(title):
        raise ValueError(need + f"wrong game (title {title})")
    kind = "mh4g" if title == titles.MH4G_JPN else "mh4u"
    if kind != wanted:
        raise ValueError(need + f"this is {kind.upper()}")
    try:
        return OtherGame.open(Path(path), base)
    except ValueError as exc:
        if wanted == "mh4g" and isinstance(exc.__cause__, UnsupportedVersion):
            raise ValueError(need + "unrecognized MH4G version. Versions 1.0 and 1.1 cannot be used") from exc
        if isinstance(exc.__cause__, ExtractError):
            raise ValueError(need + str(exc.__cause__)) from exc
        raise


def open_other(game, settings, path):
    if not settings.exclusives:
        return None
    other = second_game(path, game_layout.current().name)
    if not titles.mh4u_region(titles.file_title(game) or ""):
        raise ValueError("MH4G and MH4U exclusives require both base games")
    return other


def translations():
    rows = json.loads((CURATED_DIR / "exclusives_texts.json").read_text(encoding="utf-8"))
    return {key: {lang: (pair["name"], pair["description"]) for lang, pair in row.items()}
            for key, row in rows.items()}


def saved_names(game, player, *, items_only=False):
    """Only labels for a Beta hunter returning without the other game."""
    base = OtherGame(base_game(player), player, RomFS(game))
    return texts.common_texts(base, None, translations(), items_only=items_only)


@dataclass
class Exclusives:
    base: OtherGame
    other: OtherGame

    @classmethod
    def for_run(cls, game, player, other):
        layout = game_layout.current()
        if layout.western and not (letters.supports_letters(player.image)
                                   and keyboard.supports_japanese_keyboard(player.image)):
            raise ValueError("This executable cannot display and type Japanese in MH4U.")
        return cls(OtherGame(layout.name, player, RomFS(game)), other)

    @cached_property
    def translations(self):
        return translations()

    @cached_property
    def archives(self):
        return {path for path, *_ in models.archives(self.base.kind)}

    def model_exists(self, path):
        return path in self.archives or self.base.romfs.exists(path)

    def apply(self, code, *, game_save=False):
        code = records.apply(code, self.base, self.other, game_save=game_save, upgrades=game_save)
        return models.apply_models(code, self.base.kind, self.other, extended=True)

    def patch_models(self, code, pack):
        return model_tables.patch_models(code, self.other, pack.needs if pack else None)

    def files(self, read):
        return texts.write_texts(self.base, self.other, self.translations, read)

    def events(self, arc, entries, pool):
        from core.gameplay.event_quests.quests import add_events    # an edition with one game carries no such quest
        return add_events(arc, entries, pool, pieces.item_ids(self.base.kind).__getitem__)


def xx_keyboard(xx_rom, exclusives):
    """Only MH4U without MH4G borrows a dictionary from XX, for the Japanese keyboard."""
    wanted = edition().japanese_keyboard and xx_rom and not exclusives and game_layout.current().western
    return RomFS(xx_rom) if wanted else None


def xx_keyboard_sources():
    return {"romfs/" + target: (source,) for target, source in keyboard_files.dictionary_sources(xx=True).items()}


def add_letters(written, rom, exclusives, xx=None):
    """Use the current common archives, after other options have edited them."""
    def read(path):
        return written[path] if path in written else rom.read(path)

    if exclusives:
        other = exclusives.other.romfs
        written.update(font.font_files(read, other))
        if exclusives.base.kind == "mh4u":
            written.update(keyboard_files.keyboard_files(read, other))
    elif game_layout.current().western:
        written.update(display.font_files(read))
        if not edition().japanese_keyboard:
            return
        written.update(keyboard_files.keyboard_files(read, None, xx))
        if xx is None:
            written.update({path: source.read_bytes() for path, source in keyboard_files.CONVERTER.items()})


def patch_letters(code, player, exclusives, layout=None, *, xx=None):
    """Only MH4U needs the font's lifetime hooks and the additional keyboard, which an edition may leave out."""
    if base_game(player) == "mh4g":
        return code
    code = letters.patch_letters(code, layout)
    if not (exclusives or edition().japanese_keyboard):
        return code
    return keyboard.patch_japanese_keyboard(code, layout, menu=not exclusives, xx=xx is not None)


def base_game(player):
    return "mh4g" if player.version.region == titles.JPN else "mh4u"


def keep_palicos(code, player, layout=None, *, game_save=False):
    """Keep local ids safe with the option off, including those from older shared saves."""
    return palicos.keep(code, base_game(player), layout or load_layout(), game_save=game_save)


def patch_online(code, player, exclusives, layout=None):
    """Use the Palico tables available online. Beta adds its local fallback records afterwards."""
    base = base_game(player)
    new_ids = {kind: range(felyne_data.TABLE[kind].count, position.count)
               for kind, position in felyne_data.locate(code).items()}
    return online.patch_online(code, base, new_ids, tickets=exclusives is not None, layout=layout)


# Rebuild the managed files on removal, including letters.arc which then uses the bundled font.
LETTER_FILES = (letters.ARCHIVE, *(f"{keyboard.DICTIONARY}/{name}" for name in keyboard.DICTIONARY_FILES))
KEYBOARDS = tuple(keyboard_files.archives(region) for region in ("_eu", "_us"))
KEY_LAYOUTS = tuple(path for _, *layouts in KEYBOARDS for path in layouts)


def letters_digest(folder: Path, region: str, other: RomFS | None, xx: RomFS | None = None) -> str:
    """Bind the written files to the donor data they use. A Luma title holds code.bin beside romfs."""
    digest = hashlib.sha256()

    def add(data):
        digest.update(len(data).to_bytes(8, "little"))
        digest.update(data)

    if other is None and region == titles.JPN:
        return ""
    typing = bool(other) or edition().japanese_keyboard
    xx = xx if typing else None
    add(titles.file_title(other.path).encode("ascii") if other else display.BANK.read_bytes())
    romfs = folder / "romfs"
    if other and region == titles.JPN:
        add(other.read_base(game_layout.MH4U.lang_arcs("core_common.arc")[0]))
        for path in game_layout.MH4G.lang_arcs("core_common.arc"):
            add((romfs / path).read_bytes())
    else:
        common = game_layout.MH4U.lang_arcs("core_common.arc")
        language_files = LETTER_FILES if other or xx else (letters.ARCHIVE,)
        keys = keyboard_files.archives("_eu" if region == titles.EUR else "_us") if typing else ()
        if other:
            add(other.read_base(game_layout.MH4G.lang_arcs("core_common.arc")[0]))
            add(other.read_base(keyboard_files.COMMON.format(region="")))
        donor = other or xx
        if donor:
            for path in keyboard_files.dictionary_sources(xx=not other).values():
                add(donor.read_base(path))
        elif typing:
            for path, source in keyboard_files.CONVERTER.items():
                add(source.read_bytes())
                add((romfs / path).read_bytes())
        for path in (*language_files, *common, *keys):
            add((romfs / path).read_bytes())
        code = folder / CODE_PATH
        add((code if code.is_file() else folder / "code.bin").read_bytes())
    return digest.hexdigest()


SOURCES = "exclusive_sources.txt"


def _sources(exclusives: Exclusives) -> dict[str, tuple[str, ...]]:
    """Mod path to donor paths, as in mhxx_sources.txt. The base file at the same path is implicit.
    Both runs write the model archives before the final executable, and Beta also writes the interface later."""
    layout, donor = game_layout.current(), LAYOUTS[exclusives.other.kind]
    sources = {"romfs/" + path: (home,) for path, home, *_ in models.archives(layout.name)}
    sources["exefs/code.bin"] = ("exefs:.code",)  # gear, recipes, model and sound tables
    common = "core_common.arc"
    font_source = donor.lang_arcs(common)[0]
    for lang in layout.languages:
        key = layout.text_key(lang)
        paths = [font_source]
        if key in donor.languages:
            paths.append(donor.lang_arc(key, common))
        if layout.western:
            paths.append(keyboard_files.COMMON.format(region=""))
        sources["romfs/" + layout.lang_arc(lang, common)] = tuple(dict.fromkeys(paths))
    if layout.western:
        keys = keyboard_files.COMMON.format(region="")
        sources["romfs/" + letters.ARCHIVE] = ("mh4u:" + layout.lang_arcs(common)[0], font_source, keys)
        for archives in KEYBOARDS:
            if exclusives.base.romfs.exists(archives[0]):
                for path in archives:
                    sources["romfs/" + path] = (keys,)
        for name in keyboard.DICTIONARY_FILES:
            sources[f"romfs/{keyboard.DICTIONARY}/{name}"] = (f"{keyboard.DICTIONARY_SOURCE}/{name}",)
    else:
        for path in voices.ARCS:
            sources["romfs/" + path] = ("loc/" + path,)
        sources["romfs/" + voices.PALICO_ARC] = (voices.PALICO_ARC,)
    return sources


def refresh_archives(mod_dir):
    """Retire only managed paths, before either pack can reuse one of the model numbers."""
    for path in (*keyboard_files.CONVERTER, *(path for paths in KEYBOARDS for path in paths)):
        (mod_dir / "romfs" / path).unlink(missing_ok=True)
    for path in xx_keyboard_sources().keys() & read_sources(mod_dir).keys():
        (mod_dir / path).unlink(missing_ok=True)
    (mod_dir / SOURCES).unlink(missing_ok=True)
    marker = mod_dir / "exclusive_files.txt"
    if marker.is_file():
        allowed = {path for base in OTHER for path, *_ in models.archives(base)}
        allowed.update(voices.PATHS, LETTER_FILES, KEY_LAYOUTS)
        recorded = set(marker.read_text(encoding="utf-8").splitlines())
        if letters.ARCHIVE in recorded and recorded.isdisjoint(KEY_LAYOUTS):
            recorded.update(KEY_LAYOUTS)  # Older MH4U manifests omitted Full and Qwerty.
        for path in allowed.intersection(recorded):
            (mod_dir / "romfs" / path).unlink(missing_ok=True)
        marker.unlink()


def write_archives(mod_dir, exclusives):
    if exclusives:
        paths = models.write_archives(mod_dir, exclusives.base.kind, exclusives.other)
        for path, data in voices.files(exclusives.base, exclusives.other).items():
            (mod_dir / "romfs" / path).write_bytes(data)
            paths.append(path)
        sources = _sources(exclusives)
        if exclusives.base.kind == "mh4u":
            paths.extend(LETTER_FILES)
            paths.extend(path for path in KEY_LAYOUTS if "romfs/" + path in sources)
        (mod_dir / "exclusive_files.txt").write_bytes("".join(f"{p}\n" for p in paths).encode("utf-8"))
        lines = ["\t".join((path, *inputs)) + "\n" for path, inputs in sorted(sources.items())]
        (mod_dir / SOURCES).write_bytes("".join(lines).encode("utf-8"))


def check_event(quest, data):
    if len(data) > FILE_MAX:
        raise ValueError(f"event quest {quest.quest_id}: size {len(data)} exceeds {FILE_MAX}")
    if quest.flags[0] & 0x10:  # bit 0x1000 of the dynamic header's first word
        raise ValueError(f"event quest {quest.quest_id}: wrong board flag")


def event_board(code, tickets, caravan):
    if tickets or (caravan and supports_event_quests(code)):
        code = patch_event_quests(code, tuple(tickets))
    return patch_host_file(code)
