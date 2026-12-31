"""Rebuilding the installed mod after the program was updated: `<cli>.exe --update-installed`, which the updater
(install/self_update.py) starts once the new program is in place.

It looks at the emulators' mod folders (and the one the player chose in the program). A folder holding our marker with
an older version or an incomplete install is rebuilt with the options its marker saved over today's defaults (an
option the program no longer offers is dropped), from the game the program remembers or, failing that, the one found
in the emulators' and the player's folders, of the region of that folder. Anything else is left as it is and the player
is told to open the program: a folder with no marker (empty, or another mod), a randomized game, a game that cannot be
found. Nothing from the Qt GUI is imported: the command-line bundle has none.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path

from core import __version__
from core.app.edition import edition
from core.install.self_update import LANGUAGES, MOD_REBUILT, is_newer, language

MESSAGES: dict[str, tuple[str, str]] = {
    "nothing": ("No {name} mod is installed in the emulator folders found. Open {app} to install it.",
                "No hay ningún mod de {name} instalado en las carpetas de emulador encontradas. Abre {app} para "
                "instalarlo."),
    "current": ("{folder}: already version {version}.", "{folder}: ya está en la versión {version}."),
    "newer": ("{folder}: kept the newer version {version}.",
              "{folder}: se conserva la versión más reciente, {version}."),
    "empty": ("{folder}: no {name} mod is installed there; it was left as it is. Open {app} to install it.",
              "{folder}: no hay ningún mod de {name} instalado; se ha dejado como estaba. Abre {app} para instalarlo."),
    "foreign": ("{folder}: this is not a {name} mod; it was left as it is.",
                "{folder}: esto no es un mod de {name}; se ha dejado como estaba."),
    "randomizer": ("{folder}: this is a randomized game; it was left as it is. Open {app} and make it again on its "
                   "Randomizer page.",
                   "{folder}: es una partida aleatoria; se ha dejado como estaba. Abre {app} y créala de nuevo en su "
                   "página Randomizer."),
    "no_game": ("{folder}: your game file was not found; the mod was left as it is. Open {app} to choose it.",
                "{folder}: no se ha encontrado tu archivo del juego; el mod se ha dejado como estaba. Abre {app} para "
                "elegirlo."),
    "no_xx": ("{folder}: your Monster Hunter XX file was not found; the mod was left as it is. Open {app} to choose "
              "it.",
              "{folder}: no se ha encontrado tu archivo de Monster Hunter XX; el mod se ha dejado como estaba. Abre "
              "{app} para elegirlo."),
    "no_other": ("{folder}: unchanged. Open {app} and choose a decrypted copy of {game} for the exclusives.",
                 "{folder}: sin cambios. Abre {app} y elige una copia descifrada de {game} para los exclusivos."),
    "rebuilding": ("{folder}: updating the mod ({old} to {new}). This can take a minute...",
                   "{folder}: actualizando el mod ({old} a {new}). Puede tardar un minuto..."),
    "saves_not_saved": ("{folder}: your saves could not be backed up first ({reason}); the update goes on.",
                        "{folder}: no se pudo hacer antes una copia de tus partidas ({reason}); la actualización "
                        "sigue."),
    "hunters_not_moved": ("{folder}: your earlier Heavenfall hunters could not be moved to the new save ({reason}); "
                          "the update goes on.",
                          "{folder}: no se pudieron pasar tus cazadores anteriores de Heavenfall a la partida nueva "
                          "({reason}); la actualización sigue."),
    "hunters_waiting": ("{folder}: your earlier Heavenfall hunters were not moved to the new save because "
                        "{emulators} is "
                        "running; they move at the next update, install or visit of the Saves page.",
                        "{folder}: tus cazadores anteriores de Heavenfall no se pasaron a la partida nueva porque "
                        "{emulators} está abierto; se pasan en la próxima actualización, instalación o visita a "
                        "Partidas."),
    "event_quests": ("{folder}: your downloaded event quests ({count}) are now in {name}'s save too.",
                     "{folder}: tus misiones de evento descargadas ({count}) ya están también en la partida de "
                     "{name}."),
    "event_quests_waiting": ("{folder}: your downloaded event quests were not copied to {name}'s save because "
                             "{emulators} is running; they are copied at the next update or install.",
                             "{folder}: tus misiones de evento descargadas no se han copiado a la partida de {name} "
                             "porque {emulators} está abierto; se copian en la próxima actualización o instalación."),
    "event_quests_failed": ("{folder}: your downloaded event quests could not be copied to {name}'s save ({reason}); "
                            "the update goes on.",
                            "{folder}: tus misiones de evento descargadas no se han podido copiar a la partida de "
                            "{name} ({reason}); la actualización sigue."),
    "hunters_moved": ("{folder}: your hunters were brought into {name}'s own save (slots {slots}). {game}'s save keeps "
                      "them too, clean; a copy of it as it was is on the Saves page.",
                      "{folder}: tus cazadores se han traído a la partida propia de {name} (ranuras {slots}). La "
                      "partida de {game} también los conserva, limpia; hay una copia de cómo estaba en Partidas."),
    "hunter_moved": ("{folder}: your hunter was brought into {name}'s own save (slot {slots}). {game}'s save keeps "
                     "it too, clean; a copy of it as it was is on the Saves page.",
                     "{folder}: tu cazador se ha traído a la partida propia de {name} (ranura {slots}). La "
                     "partida de {game} también lo conserva, limpia; hay una copia de cómo estaba en Partidas."),
    "hunter_kept": ("{folder}: slot {slot} stayed as it was in {game}'s save ({reason}).",
                    "{folder}: la ranura {slot} se ha quedado como estaba en la partida de {game} ({reason})."),
    "move_waiting": ("{folder}: not updated yet: this update moves your hunters into {name}'s own save, and "
                     "{emulators} is running. Close it and update again.",
                     "{folder}: aún sin actualizar: esta actualización pasa tus cazadores a la partida propia de "
                     "{name} y {emulators} está abierto. Ciérralo y vuelve a actualizar."),
    "move_failed": ("{folder}: not updated: your hunters could not be moved into {name}'s own save ({reason}). MH4U's "
                    "save is as it was; the mod was left as it is.",
                    "{folder}: sin actualizar: no se pudieron pasar tus cazadores a la partida propia de {name} "
                    "({reason}). La partida de MH4U está como estaba; el mod se ha dejado como estaba."),
    "progress": ("  {percent} %", "  {percent} %"),
    "rebuilt": ("{folder}: updated.", "{folder}: actualizado."),
    "songs_not_copied": ("{folder}: your own songs could not be copied into the mod ({reason}).",
                         "{folder}: no se pudieron copiar tus canciones al mod ({reason})."),
    "patch_moved": ("{folder}: Klark231's English Patch was taken out of the emulator: the mod brings his translation "
                    "by itself. A copy is in {copies}.",
                    "{folder}: se ha quitado del emulador el parche en inglés de Klark231: el mod ya trae su "
                    "traducción. Hay una copia en {copies}."),
    "patch_not_moved": ("{folder}: Klark231's English Patch could not be taken out of the emulator ({reason}); "
                        "uninstall it yourself: the mod brings his translation by itself.",
                        "{folder}: no se pudo quitar del emulador el parche en inglés de Klark231 ({reason}); "
                        "desinstálalo tú: el mod ya trae su traducción."),
    "failed": ("{folder}: the mod could not be updated ({reason}); it was left as it is.",
               "{folder}: no se pudo actualizar el mod ({reason}); se ha dejado como estaba."),
}


def game_of_folder(folder: str | Path) -> str:
    """The game whose save a mod folder's move wrote, as the messages name it: MH4G for MH4G's title (B385)."""
    from core.save import files
    return "MH4G" if Path(folder).name.upper() == files.MH4U_TITLES[files.JPN].upper() else "MH4U"


def text(key: str, lang: str, **params) -> str:
    return MESSAGES[key][LANGUAGES.index(lang) if lang in LANGUAGES else 0].format(**params)


@dataclass
class Report:
    rebuilt: list[Path] = field(default_factory=list)
    left: list[Path] = field(default_factory=list)         # left as they were: the player is told to open the program
    failed: list[Path] = field(default_factory=list)

    @property
    def code(self) -> int:
        """The exit code: 1 if a folder failed, MOD_REBUILT if a mod changed, else 0."""
        return 1 if self.failed else MOD_REBUILT if self.rebuilt else 0


def settings_from_marker(saved: object):
    """The options this program offers, as the marker saved them, over today's defaults. A saved key the program does
    not offer (a marker holds the whole Settings), a value it no longer accepts and a number out of its range are left
    out, so an old marker always gives a valid install. MH4G's language, chosen beside the game file on the Install
    page (not an offered option), is kept too when it is one the program knows (B270)."""
    from core.app import presets
    from core.app.settings import MH4G_LANGUAGES, Settings
    offered = presets.personal_defaults()
    ranges = presets.load_presets()["ranges"]
    chosen: dict = {}
    for key, value in (saved if isinstance(saved, dict) else {}).items():
        if key not in offered or (isinstance(offered[key], bool) and not isinstance(value, bool)):
            continue
        try:
            Settings.from_dict({key: value})
            if key in ranges and not ranges[key][0] <= value <= ranges[key][1]:
                raise ValueError(key)
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
        chosen[key] = value
    settings = presets.install_settings({**offered, **chosen})
    settings.exclusives = isinstance(saved, dict) and saved.get("exclusives") is True
    language = saved.get("mh4g_language") if isinstance(saved, dict) else None
    if language in MH4G_LANGUAGES:
        settings.mh4g_language = language
    return settings


def _newer_install(marker: dict, version: str) -> bool:
    # A test build may have a suffix. Still protect its numbered version from a stale release.
    def number(tag):
        return str(tag).split("-", 1)[0].split("+", 1)[0]

    try:
        return is_newer(number(marker.get("version")), number(version))
    except ValueError:
        return False  # unversioned legacy marker


def mod_folders(targets: Iterable | None = None, chosen: str = "auto") -> list[Path]:
    """The existing mod folders of either region in the emulators `targets` (default: those found) and in the folder
    the player chose in the program (`chosen`, a preference)."""
    from core.install.luma import mod_titles
    from core.install.targets import emulator_targets, mods_folder_for
    found: list[Path] = []
    emulators = list(emulator_targets() if targets is None else targets)
    for title in mod_titles():
        folders = [target.mods_dir(title) for target in emulators]
        if chosen and chosen != "auto":
            folders.append(mods_folder_for(chosen, title))
        for folder in folders:
            if folder.is_dir() and folder.resolve() not in [seen.resolve() for seen in found]:
                found.append(folder)
    return found


def _remembered_title(path: str) -> str | None:
    """Apply the search's decryption check to remembered paths too."""
    from core.game.executable.extract import ExtractError, ncch_identity
    if not path:
        return None
    try:
        title, decrypted = ncch_identity(Path(path))
    except (ExtractError, OSError):
        return None
    return title if decrypted else None


def find_games(title: str, preferences, search: Callable | None, want_xx: bool) -> tuple[Path | None, Path | None]:
    """The player's MH4U file of the region of the mod folder `title` and, when `want_xx` (the saved options need it,
    or the edition offers it), MH XX's:
    the ones the program remembers, else the first found (install/find_games.py). None for what is missing."""
    from core.game.executable import titles
    from core.install import find_games as finder
    searched = []

    def found():
        if not searched:
            searched.append((search or finder.find)())
        return searched[0]

    # Each title can have its own installation. The last one chosen may have the two files reversed.
    rom = next((Path(p) for p in (preferences.rom_path, preferences.other_rom_path)
                if _remembered_title(p) == title.lower()), None)
    if rom is None:
        rom = next((c.path for c in found().mh4u if titles.mod_title(c.region) == title), None)
    xx = None
    if want_xx:
        xx = (Path(preferences.xx_rom_path) if _remembered_title(preferences.xx_rom_path) in titles.MHXX_REGIONS
              else next((c.path for c in found().xx), None))
    return rom, xx


def _second_game(title, preferences, search):
    from core.game.executable import titles
    from core.install import find_games as finder
    from core.install.build import InputsError, other_problems

    japanese = titles.mh4u_region(title) == titles.JPN
    checked = {}

    def accepted(path):
        # A matching title alone cannot distinguish MH4G 1.2 from earlier revisions.
        if path not in checked:
            checked[path] = other_problems(path, japanese)
        return not checked[path]

    for path in (preferences.other_rom_path, preferences.rom_path):
        region = titles.MH4U_REGIONS.get(_remembered_title(path))
        if region and (region == titles.JPN) != japanese and accepted(Path(path)):
            return Path(path)
    if not preferences.other_left_out:
        for candidate in finder.other_candidates((search or finder.find)().mh4u, japanese=japanese):
            if accepted(candidate.path):
                return candidate.path
    if checked:
        raise InputsError(next(iter(checked.values())))
    return None


def _every_tenth(show: Callable[[int], None]) -> Callable[[int, int], None]:
    """A progress callback that calls `show(percent)` each time another tenth of the work is done."""
    last = [-1]

    def progress(done: int, total: int) -> None:
        if total and done * 10 // total != last[0]:
            last[0] = done * 10 // total
            show(last[0] * 10)

    return progress


def _move_earlier_hunters(mod_folder: Path, backups=None) -> list[str]:
    """The edition with a save of its own: the hunters the earlier system kept beside MH4U's files (`hfuserN`) move
    into Heavenfall's own extdata (core/save/bring.py, `migrate_legacy`), as an install does (gui/qt/jobs.py). Not while
    an emulator runs (the running game keeps saving into the old files): the emulators running are returned and nothing
    moves; it happens at the next install, update or visit of the Saves page."""
    from core.save.backup import BackupStore, default_root
    from core.save.bring import migrate_legacy
    from core.save.store import installed_store, running_emulators
    found = installed_store(mod_folder)
    if found is None:
        return []
    running = running_emulators()
    if running:
        return running
    migrate_legacy(found, backups if backups is not None else BackupStore(default_root()))
    return []


def _bring_event_quests(mod_folder: Path, backups=None) -> tuple[list[str], int]:
    """The event quests downloaded in MH4U's save that the edition's own one lacks (core/save/downloads.py), as an
    install brings them (gui/qt/jobs.py): (the emulators running, which make them wait; how many came)."""
    from core.save.backup import BackupStore, default_root
    from core.save.downloads import bring_downloads, missing
    from core.save.store import installed_store, running_emulators
    found = installed_store(mod_folder)
    if found is None or not missing(found):
        return [], 0
    running = running_emulators()
    if running:
        return running, 0
    return [], bring_downloads(found, backups if backups is not None else BackupStore(default_root()))


def _move_into_own_save(mod_folder: Path, backups=None):
    """The update of an edition whose earlier versions played on MH4U's own save (`moves_hunters`): every hunter of
    MH4U's save brought into the own save, MH4U's save left as their clean export (core/save/move_in.py), when the own
    save does not exist yet. (running emulators, the move): with an emulator running nothing moves (the running game
    keeps saving into MH4U's files) and the folder must not be updated; (`[]`, None) when no move is due. Raises
    MoveError when the move could not be made (MH4U's save is as it was)."""
    from core.save.backup import BackupStore, default_root
    from core.save.move_in import move_due, move_into_own
    from core.save.store import installed_store, running_emulators
    found = installed_store(mod_folder)
    if found is None or not move_due(found):
        return [], None
    running = running_emulators()
    if running:
        return running, None
    return [], move_into_own(found, backups if backups is not None else BackupStore(default_root()))


def update_installed(targets: Iterable | None = None, preferences=None, search: Callable | None = None,
                     build_dir: Path | None = None, lang: str | None = None, say: Callable[[str], None] = print,
                     version: str = __version__, snapshot: Callable[[Path], object] | None = None,
                     move_patch: Callable[[Path], list] | None = None) -> Report:
    """Rebuild every emulator mod folder that holds our marker with an older or incomplete version; see the module.
    The arguments are the tests': `targets` (default the emulators found), `preferences` (default the program's saved
    ones), `search` (default install/find_games.find), `build_dir` (default the program's build folder), `snapshot`
    (default: the update backup of the emulator's saves, taken before each rebuild; a failure of it is only told),
    `move_patch` (default: Klark231's English Patch moved out of the emulator after an MH4G rebuild; a failure of it
    is only told)."""
    if move_patch is None:
        from core.interface.mh4g_english.installed_patch import move_english_patch as move_patch
    from core.gui.strings import describe_problem
    from core.install.build import InputsError, build, discard_mod_files
    from core.game.executable import titles
    from core.game.executable.romfs import RomFS
    from core.install.deploy import ForeignContent, State, UnsafeTarget, inspect_target, install, read_marker
    from core.install.hd_textures import adapt_pack, clear_generated
    if snapshot is None:
        try:
            from core.save.backup import snapshot_before_install as snapshot
        except ImportError:     # an edition that ships no core/save: no backup of the saves to take
            snapshot = None
    if preferences is None:
        from core.gui.preferences import Preferences
        preferences = Preferences.load()
    lang = lang or language()
    current = edition()
    names = {"name": current.name, "app": current.app_name}
    report = Report()

    def tell(key: str, **params) -> None:
        say(text(key, lang, **params, **names))

    def reason(error: Exception) -> str:
        return "; ".join(describe_problem(problem, lang) for problem in getattr(error, "problems", (str(error),)))

    folders = mod_folders(targets, preferences.install_target)
    if not folders:
        tell("nothing")
    for folder in folders:
        state = inspect_target(folder)
        marker = read_marker(folder) if state is State.OURS else None
        if state is State.EMPTY:
            tell("empty", folder=folder)
            report.left.append(folder)
        elif marker is None:
            tell("foreign", folder=folder)
            report.left.append(folder)
        elif marker.get("kind") != "install":
            tell("randomizer", folder=folder)
            report.left.append(folder)
        elif _newer_install(marker, version):
            tell("newer", folder=folder, version=marker["version"])
            report.left.append(folder)
        elif marker.get("version") == version and not marker.get("incomplete"):
            tell("current", folder=folder, version=version)
        else:
            settings = settings_from_marker(marker.get("settings"))
            if not current.both_games:      # a mod made with both games by a version that offered it
                settings = replace(settings, exclusives=False)
            japanese = titles.mh4u_region(folder.name) == titles.JPN
            needs_xx = settings.for_base(mh4g=japanese).needs_xx
            offers_xx = current.xx_offered and not preferences.xx_left_out
            rom, xx = find_games(folder.name.upper(), preferences, search, needs_xx or offers_xx)
            try:
                other = _second_game(folder.name, preferences, search) if settings.exclusives else None
            except InputsError as error:
                tell("failed", folder=folder, reason=reason(error))
                report.failed.append(folder)
                continue
            if rom is None or (needs_xx and xx is None) or (settings.exclusives and other is None):
                if rom is None:
                    tell("no_game", folder=folder)
                elif settings.exclusives and other is None:
                    tell("no_other", folder=folder, game="MH4U (EUR / USA)" if japanese else "MH4G 1.2 (Rev 1)")
                else:
                    tell("no_xx", folder=folder)
                report.left.append(folder)
                continue
            tell("rebuilding", folder=folder, old=marker.get("version") or "?", new=version)
            try:
                if snapshot is not None:
                    snapshot(folder)
            except Exception as error:      # noqa: BLE001 - a backup of the saves never stops an update
                tell("saves_not_saved", folder=folder, reason=error)
            if current.legacy_hunters:
                try:
                    running = _move_earlier_hunters(folder)
                    if running:
                        tell("hunters_waiting", folder=folder, emulators=", ".join(running))
                except Exception as error:  # noqa: BLE001 - moving the earlier hunters never stops an update
                    tell("hunters_not_moved", folder=folder, reason=error)
            if current.moves_hunters:
                try:
                    running, move = _move_into_own_save(folder)
                except Exception as error:  # noqa: BLE001 - the move failed: the folder keeps the earlier version
                    tell("move_failed", folder=folder, reason=error)
                    report.left.append(folder)
                    continue
                if running:
                    tell("move_waiting", folder=folder, emulators=", ".join(running))
                    report.left.append(folder)
                    continue
                game = game_of_folder(folder)
                if move is not None and move.brought:
                    tell("hunter_moved" if len(move.brought) == 1 else "hunters_moved", folder=folder, game=game,
                         slots=", ".join(str(slot) for slot in move.brought))
                for slot, reason in move.kept if move is not None else ():
                    tell("hunter_kept", folder=folder, slot=slot, reason=reason, game=game)
            try:
                result = build(rom, settings, build_dir=build_dir, kind="install", xx_rom=xx, other_rom=other,
                               progress=_every_tenth(lambda percent: tell("progress", percent=percent)))
                code = result.checksum.code if result.checksum else ""
                songs = install(result.output_dir, folder, "install", seed=result.seed, checksum=code,
                                settings=settings.to_dict(), title=result.mod_title)
                if settings.hd_pack:                                         # as Install
                    adapt_pack(folder, Path(result.output_dir) / "romfs", lambda game=rom: RomFS(game))
                else:
                    clear_generated(folder)
                discard_mod_files(result.output_dir)
            except (InputsError, UnsafeTarget, ForeignContent, OSError, ValueError, RuntimeError) as error:
                # ValueError: a game the mod cannot be built for (UnsupportedVersion, RebaseError)
                tell("failed", folder=folder, reason=reason(error))
                report.failed.append(folder)
                continue
            if current.own_save:
                try:
                    running, count = _bring_event_quests(folder)
                    if running:
                        tell("event_quests_waiting", folder=folder, emulators=", ".join(running))
                    elif count:
                        tell("event_quests", folder=folder, count=count)
                except Exception as error:  # noqa: BLE001 - the downloads never stop an update
                    tell("event_quests_failed", folder=folder, reason=error)
            tell("rebuilt", folder=folder)
            report.rebuilt.append(folder)
            if songs:       # the player's own songs, which install() copies from the library
                tell("songs_not_copied", folder=folder, reason=songs)
            try:        # on MH4G, Klark231's English Patch out of the emulator, as Install does (installed_patch.py)
                moved = move_patch(folder)
                if moved:
                    tell("patch_moved", folder=folder, copies=", ".join(str(copy) for _, copy in moved))
            except OSError as error:
                tell("patch_not_moved", folder=folder, reason=error)
    return report


def main() -> int:
    """`--update-installed`: the exit code of `Report.code`."""
    return update_installed().code
