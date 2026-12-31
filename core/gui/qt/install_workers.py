"""Install page discovery seams, job workers and target/request helpers (split from `install_page.py`)."""

from __future__ import annotations

import dataclasses
import os
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from core.install import find_games
from core.gui.i18n import T
from core.gui.strings import REGIONS, describe_problem
from core.gui.qt import jobs
from core.gui.qt.state import AppState
from core.gui.qt.translate import translator
from core.gui.qt.worker import Reporter, Task
from core.gui.qt.install_texts import (
    T_ASK_RANDOM,
    T_ASK_TITLE,
    T_ASK_UNKNOWN,
    T_ASK_UNKNOWN_MORE,
    T_KIND_INSTALL,
    T_KIND_RANDOMIZER,
    T_MH4G,
    T_STATE_EMPTY,
    T_STATE_OURS,
    T_STATE_UNKNOWN,
)

@dataclass
class Discovery:
    """What is found on this machine; tests pass their own."""

    emulator_targets: Callable[[], list] | None = None
    sd_cards: Callable[[], list] | None = None
    game_finder: Callable[[], find_games.Found] | None = None
    pc_game_finder: Callable[[], find_games.Found] | None = None     # the same with the 1.1 updates

    def emulators(self) -> list:
        if self.emulator_targets is not None:
            return list(self.emulator_targets())
        from core.install.targets import emulator_targets
        return emulator_targets()

    def cards(self) -> list:
        if self.sd_cards is not None:
            return list(self.sd_cards())
        from core.install.targets import sd_cards
        return sd_cards()

    def games(self, stop: threading.Event | None = None) -> find_games.Found:
        """The game files found in the emulators and the player's folders (a worker's job: it reads disks)."""
        if self.game_finder is not None:
            return self.game_finder()
        if self.emulator_targets is None:
            from core.install.targets import forget_portable
            forget_portable()               # a new search looks for portable emulators again, off the window's thread
        return find_games.find(emulators=self.emulators(), stop=stop)

    def pc_games(self, stop: threading.Event | None = None) -> find_games.Found:
        """`games`, with the European and American updates too (the PC port target)."""
        if self.pc_game_finder is not None:
            return self.pc_game_finder()
        if self.emulator_targets is None:
            from core.install.targets import forget_portable
            forget_portable()
        return find_games.find(emulators=self.emulators(), stop=stop, updates=True)

    def pc_scan(self) -> PcScan:
        """The emulators' HD packs of either game (their pictures not counted yet) and every save of either game in
        every emulator, the last played first: quick, a few folders read."""
        from core.install import pc_port
        packs, saves = [], []
        for target in self.emulators():
            packs += [PcPack(target.name, title, found) for title in pc_port.PACK_TITLES
                      if (found := pc_port.emulator_pack(target.base, title))]
            saves += [(target.name, found) for found in pc_port.emulator_saves(target.base)]
        times = {found: pc_port.save_time(found) for _, found in saves}
        saves.sort(key=lambda save: times[save[1]], reverse=True)
        return PcScan(packs, saves, pc_port.default_region(found for _, found in saves[:1]), times)

    @staticmethod
    def pc_count(scan: PcScan, stop: threading.Event | None = None) -> PcScan:
        """`scan` with its packs' pictures counted: slow for a whole pack (tens of thousands of files), a worker's job
        (B516); `stop` ends it when the window closes (B605)."""
        from core.install import pc_port
        return replace(scan, packs=[replace(pack, pictures=pc_port.pack_pictures(pack.folder, stop))
                                    for pack in scan.packs])

    @staticmethod
    def pc_choice(scan: PcScan, region: str | None = None) -> tuple[tuple[str, Path] | None, list[tuple[str, Path]]]:
        """(emulator's name, folder) of the HD pack the port takes: the game of `region`'s (None: the region of the save
        played last, else the American), else the other region's game's; of that game's, the one with the most pictures
        (while they are not counted, the first), and of equal ones the newest emulator's (None: none; `emulators()`
        lists them newest first), and the saves (the player chooses which one is copied)."""
        from core.install import pc_port
        titles_in_order = pc_port.pack_titles(region or scan.last_region or "")
        packs = [((rank, -(pack.pictures or 0)), pack.emulator, pack.folder)
                 for pack in scan.packs for rank, title in enumerate(titles_in_order) if pack.title == title]
        pack = min(packs, key=lambda found: found[0], default=None)           # min keeps the first of equal ones
        return (pack[1], pack[2]) if pack else None, scan.saves

    def pc_sources(self, region: str | None = None) -> tuple[tuple[str, Path] | None, list[tuple[str, Path]]]:
        """`pc_choice` of a whole look at the emulators, pictures counted (all at once: not for the window's thread)."""
        return self.pc_choice(self.pc_count(self.pc_scan()), region)


@dataclass(frozen=True)
class PcPack:
    """An emulator's HD pack of one game: `pictures` None until counted (`Discovery.pc_count`)."""
    emulator: str
    title: str
    folder: Path
    pictures: int | None = None


@dataclass(frozen=True)
class PcScan:
    """What `Discovery.pc_scan` read: the packs (emulators newest first), the saves (last played first) and the
    region of the save played last (None: no save)."""
    packs: list[PcPack]
    saves: list[tuple[str, Path]]
    last_region: str | None = None
    times: dict[Path, float] = dataclasses.field(default_factory=dict)     # when each save was last written


@dataclass
class Failure:
    problems: list[str]


@dataclass
class ExportOutcome:
    pack: Path
    app: Path | None
    folder: Path


class Jobs:
    """The work run in workers (heavy imports inside); tests subclass it to record or replace calls."""

    def check(self, rom: Path | None, xx: Path | None = None, need_xx: bool = False) -> list[str]:
        from core.install.build import check_inputs
        return check_inputs(rom, xx_rom=xx, need_xx=need_xx)

    def install(self, request: jobs.InstallRequest, report: Reporter):
        return jobs.run_install(request, report)

    def pc_region(self, path: Path) -> str | None:
        """The region ("eur" or "usa") of the file chosen as the port's game or update, None when it is neither."""
        from core.install import pc_port
        return pc_port.file_region(path)

    def pc_check(self, which: str, path: Path) -> list[str]:
        """What is wrong with the file chosen as the port's game ("pc_game") or update ("pc_update"), of either
        region."""
        from core.install import pc_port
        return pc_port.game_problems(path) if which == "pc_game" else pc_port.update_problems(path)

    def install_pc(self, request, report: Reporter):
        from core.install import pc_port
        return pc_port.install(request, report)

    def uninstall(self, request: jobs.InstallRequest, report: Reporter):
        return jobs.run_uninstall(request, report)

    def remove_for_now(self, request: jobs.InstallRequest, report: Reporter):
        return jobs.run_remove_for_now(request, report)

    def export(self, request: jobs.InstallRequest, dest: Path, report: Reporter) -> ExportOutcome:
        from core.install.build import build
        from core.install.console import export_ftp
        result = build(request.rom, request.settings, console=True, kind=request.kind,
                       progress=report.progress, stage=report.stage, xx_rom=request.xx_rom, other_rom=request.other_rom)
        code = result.checksum.code if result.checksum else ""
        report.stage("install")
        pack, app = export_ftp(result.output_dir, dest, request.kind, result.seed, code,
                               request.settings.for_console().to_dict())
        jobs.discard_build(request, result.output_dir)
        report.stage("done")
        return ExportOutcome(pack, app, Path(dest))


# ---- file and message boxes (module functions so tests can answer them) ----------------------------------------------

def _file_filter() -> str:
    from core.game.executable.containers import EXTENSIONS
    return "3DS (" + " ".join("*" + suffix for suffix in EXTENSIONS) + ");;*"


FILE_FILTER = _file_filter()


def choose_file(parent: QWidget, title: str) -> str:
    path, _ = QFileDialog.getOpenFileName(parent, title, "", FILE_FILTER)
    return path


def choose_folder(parent: QWidget, title: str) -> str:
    return QFileDialog.getExistingDirectory(parent, title)


def ask(parent: QWidget, text: str, more: str = "") -> bool:
    """A yes / no question: `text` short, `more` (its explanation) under it in the box's smaller text."""
    box = QMessageBox(QMessageBox.Icon.Question, translator.text(T_ASK_TITLE), text,
                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, parent)
    box.setDefaultButton(QMessageBox.StandardButton.No)
    if more:
        box.setInformativeText(more)
    return box.exec() == QMessageBox.StandardButton.Yes


# ---- requests -------------------------------------------------------------------------------------------------------

def rom_title(state: AppState) -> str:
    """The mod folder's title for the MH4U file chosen (European when it cannot be read yet)."""
    from core.game.executable import titles
    found = titles.mod_title_of_file(state.rom_path) if state.rom_path else None
    return found or titles.mod_title(titles.EUR)


def resolve_target(state: AppState, discovery: Discovery) -> Path | None:
    """Where the mod goes now: the SD card chosen (3DS), or the emulator's mod folder of the game's region ("auto":
    the newest emulator found)."""
    try:
        return jobs.request_from_state(state, None, "install", emulators=discovery.emulators).target
    except jobs.NoTarget:
        return None


def resolve_request(state: AppState, discovery: Discovery, kind: str = "install") -> jobs.InstallRequest:
    """The request for the player's current choices (raises jobs.NoTarget)."""
    from core.app.presets import install_settings
    return jobs.request_from_state(state, state.run_settings(install_settings(state.personal, state.debug)), kind,
                                   emulators=discovery.emulators)


def _ask(parent: QWidget, text: str, more: str = "") -> bool:
    """Delegate through `install_page.ask` so tests monkeypatching `install_page.ask` intercept dialogs."""
    from core.gui.qt import install_page
    return install_page.ask(parent, text, more)


def confirm_request(parent: QWidget, request: jobs.InstallRequest) -> jobs.InstallRequest | None:
    """Ask before replacing what is not a plain install of this program; None when the player declines."""
    from core.install.deploy import State
    state = jobs.target_state(request)
    if state is State.UNKNOWN:
        if not _ask(parent, translator.text(T_ASK_UNKNOWN), translator.text(T_ASK_UNKNOWN_MORE)):
            return None
        return dataclasses.replace(request, replace_unknown=True)
    if state is State.OURS:
        marker = jobs.installed_marker(request) or {}
        if marker.get("kind") == "randomizer":
            if not _ask(parent, T_ASK_RANDOM.format(translator.language, seed=marker.get("seed", ""))):
                return None
    return request


def describe_target(request: jobs.InstallRequest, language: str) -> str:
    """What is in the install folder, as a sentence."""
    from core.install.deploy import State
    state = jobs.target_state(request)
    if state is State.EMPTY:
        return T_STATE_EMPTY(language)
    if state is State.UNKNOWN:
        return T_STATE_UNKNOWN(language)
    marker = jobs.installed_marker(request) or {}
    kind = (T_KIND_RANDOMIZER if marker.get("kind") == "randomizer" else T_KIND_INSTALL)(language)
    seed = f", {marker['seed']}" if marker.get("seed") else ""
    code = f" {marker['checksum']}" if marker.get("checksum") else ""
    return T_STATE_OURS.format(language, kind=kind, seed=seed + code)


def same_path(a: str | Path, b: str | Path) -> bool:
    """`a` and `b` name the same file (as the file system compares them: case on Windows, ..)."""
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def file_region(path: str) -> T | None:
    """The region (Europe / America) of a game file the mod knows, for the label beside its picker."""
    from core.game.executable import titles
    kind = titles.file_kind(path)
    if kind == (titles.MH4U, titles.JPN):
        return T_MH4G
    return REGIONS[kind[1]] if kind else None


def describe_failure(failure: Failure | str, language: str) -> str:
    if isinstance(failure, Failure):
        return "; ".join(describe_problem(problem, language) for problem in failure.problems)
    return describe_problem(failure, language)


# ---- one run ---------------------------------------------------------------------------------------------------------

class InstallJob(QObject):
    """Install, update, uninstall or export, one at a time (the AppState's busy claim). `finished(ok, payload)`:
    the outcome, or a `Failure` / the error's last line."""

    stage = Signal(str)
    progress = Signal(int, int)
    finished = Signal(bool, object)

    def __init__(self, state: AppState, runner: Jobs | None = None, parent: QObject | None = None):
        super().__init__(parent)
        self.state = state
        self.runner = runner or Jobs()
        self._task: Task | None = None
        self.log: list[str] = []

    def start(self, action: str, request: jobs.InstallRequest, dest: Path | None = None) -> bool:
        if not self.state.claim():
            return False
        self.log = []
        runner = self.runner

        def work(report: Reporter):
            from core.game.executable.rebase import RebaseError
            from core.game.executable.versions import UnsupportedVersion
            from core.install.build import InputsError
            from core.install.deploy import ForeignContent, UnsafeTarget
            from core.install.pc_port import PcPortError
            try:
                if action == "pc_install":
                    return runner.install_pc(request, report)
                if action == "uninstall":
                    return runner.uninstall(request, report)
                if action == "remove":
                    return runner.remove_for_now(request, report)
                if action == "export":
                    return runner.export(request, dest, report)
                return runner.install(request, report)
            except InputsError as error:
                return Failure(error.problems)
            except (ForeignContent, UnsafeTarget, UnsupportedVersion, RebaseError, jobs.SavesNotMoved,
                    jobs.StillRunning, jobs.SaveNotFound, PcPortError) as error:
                return Failure([str(error)])    # an unknown game version: INSTALL_ERRORS says it in his language

        self._task = Task(work, self)
        self._task.stage.connect(self._on_stage)
        self._task.progress.connect(self.progress)
        self._task.done.connect(self._on_done)
        self._task.failed.connect(self._on_failed)
        self._task.start()
        return True

    def wait(self, msecs: int = 10_000) -> bool:
        return self._task.wait(msecs) if self._task else True

    def _on_stage(self, name: str) -> None:
        self.log.append(name)
        self.stage.emit(name)

    def _on_done(self, outcome) -> None:
        self.state.release()
        self.finished.emit(not isinstance(outcome, Failure), outcome)

    def _on_failed(self, text: str) -> None:
        self.state.release()
        self.log.append(text)
        lines = [line for line in text.strip().splitlines() if line.strip()]
        self.finished.emit(False, lines[-1] if lines else text)


# ---- widgets ---------------------------------------------------------------------------------------------------------
