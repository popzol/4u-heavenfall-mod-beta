"""The Install page: pick the game files, see where the mod goes and what is there, install / update / remove it.

Install is the mod without the randomizer (presets "install": the player's own options from the Options page, the new
monsters always). The pieces other pages reuse live here: `Discovery` and `Jobs` (the seams tests inject),
`resolve_request`, `confirm_request`, `InstallJob` (one run in a worker, reported on signals) and `ProgressPanel`.
"""

from __future__ import annotations

import dataclasses
import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QStackedWidget,
    QVBoxLayout, QWidget,
)

from core.app.edition import edition
from core.install import find_games
from core.install.targets import mods_folder_for
from core.gui.i18n import T
from core.gui.strings import REGIONS, said, songs_notice
from core.gui.qt import jobs
from core.gui.qt.install_pc_mixin import PcPortMixin
from core.gui.qt.install_texts import (  # noqa: F401
    MH4G_LANGUAGES,
    PC_STAGE_NAMES,
    STAGE_NAMES,
    TITLE,
    T_ASK_RANDOM,
    T_ASK_REMOVE,
    T_ASK_REMOVE_MORE,
    T_ASK_TITLE,
    T_ASK_UNINSTALL,
    T_ASK_UNKNOWN,
    T_ASK_UNKNOWN_MORE,
    T_BAD,
    T_CHECKING,
    T_CHOOSE,
    T_DEST,
    T_DONE_EMU,
    T_DONE_EXPORT,
    T_DONE_KEPT,
    T_DONE_KEPT_NOTHING,
    T_DONE_PC,
    T_DONE_REMOVED,
    T_DONE_SD,
    T_EMU_FOLDER,
    T_FAILED,
    T_FILES,
    T_FILES_FIRST,
    T_FILES_HELP,
    T_FILES_MORE,
    T_FOUND,
    T_FTP,
    T_FTP_HELP,
    T_FTP_TITLE,
    T_GB,
    T_INSTALL,
    T_KIND_INSTALL,
    T_KIND_RANDOMIZER,
    T_LOG,
    T_MB,
    T_MH4G,
    T_OTHER_BAD,
    T_OTHER_ADD,
    T_OTHER_FOUND,
    T_OTHER_HELP,
    T_OTHER_MH4U,
    T_OTHER_REMOVE_MORE,
    T_MH4G_LANGUAGE,
    T_MH4G_LANGUAGE_HELP,
    T_MH4U,
    T_MHXX,
    T_NOT_CHOSEN,
    T_NO_EMU,
    T_NO_TARGET,
    T_OK,
    T_OK_REGION,
    T_OTHERS,
    T_PC_ASK_SAVE,
    T_PC_ASK_SAVE_MORE,
    T_PC_COPY,
    T_PC_COPY_DETAIL,
    T_PC_EXTRAS,
    T_PC_EXTRAS_HELP,
    T_PC_FILES,
    T_PC_FILES_HELP,
    T_PC_FILES_MORE,
    T_PC_FOLDER,
    T_PC_GAME,
    T_PC_GAME_STEP,
    T_PC_PAIR,
    T_PC_UPDATE_ANY,
    T_PC_HD,
    T_PC_HD_NONE,
    T_PC_HELP,
    T_PC_HELP_MORE,
    T_PC_INSTALLED,
    T_PC_LINK,
    T_PC_LINK_DETAIL,
    T_PC_LINK_NEVER,
    T_PC_NEW,
    T_PC_REGION,
    T_PC_REGION_NAMES,
    T_PC_SAVE,
    T_PC_SAVE_EUR,
    T_PC_SAVE_ITEM,
    T_PC_SAVE_ITEM_SD,
    T_PC_SAVE_NONE,
    T_PC_SAVE_NOTE,
    T_PC_SAVE_USA,
    T_PC_STEP,
    T_PC_UPDATE,
    T_REMOVE_FOR_NOW,
    T_SD,
    T_SD_HELP,
    T_SD_PLACEHOLDER,
    T_SEARCHING,
    T_STATE_EMPTY,
    T_STATE_OURS,
    T_STATE_UNKNOWN,
    T_UNINSTALL,
    T_UPDATE,
    T_WHY_BAD_MH4U,
    T_WHY_BAD_MHXX,
    T_WHY_BAD_PC_GAME,
    T_WHY_BAD_PC_UPDATE,
    T_WHY_BAD_PORT,
    T_WHY_CHECKING,
    T_WHY_NO_EMU,
    T_WHY_NO_MH4U,
    T_WHY_NO_MHXX,
    T_WHY_NO_PC_GAME,
    T_WHY_NO_PC_UPDATE,
    T_WHY_NO_PORT,
    T_WHY_NO_SD,
    T_WHY_PC_MIXED,
    T_XX_HELP,
    T_XX_HELP_MORE,
    T_XX_OPTIONAL,
    T_XX_OPTIONAL_MORE,
    T_XX_REMOVE,
    T_XX_REMOVE_MORE,
    _REGION_WORDS,
    by_region,
)
from core.gui.qt.install_widgets import (  # noqa: F401
    ProgressPanel,
    RowTitle,
    button,
    card,
    fitting,
    label,
)
from core.gui.qt.install_workers import (  # noqa: F401
    Discovery,
    ExportOutcome,
    Failure,
    InstallJob,
    Jobs,
    PcPack,
    PcScan,
    _file_filter,
    ask,
    choose_file,
    choose_folder,
    confirm_request,
    describe_failure,
    describe_target,
    file_region,
    resolve_request,
    resolve_target,
    rom_title,
    same_path,
)
from core.gui.qt.page import Page
from core.gui.qt.state import AppState
from core.gui.qt.translate import translator
from core.gui.qt.widgets import PathField, Segments, StepCard, SwitchRow, tooltip
from core.gui.qt.worker import Task


class InstallPage(PcPortMixin, Page):
    title = TITLE

    def __init__(self, state: AppState, finder: Discovery | None = None, runner: Jobs | None = None):
        super().__init__()
        self.state = state
        self.finder = finder or Discovery()
        self.runner = runner or Jobs()
        self.job = InstallJob(state, self.runner, self)
        self._tasks: list[Task] = []
        self._check_serial = 0
        self._problems: dict[str, list[str] | None] = {
            "rom": None, "other": [], "xx": [], "pc_game": None, "pc_update": None}
        #                                                                      (None: not checked yet)
        self._pc_checked: dict[str, tuple[str, int]] = {}   # the PC port's files: (path, serial) of the last check
        self._pc_file_regions: dict[str, tuple[str, str | None]] = {}   # their regions, as the last check read them
        self._pc_all: dict[str, list[find_games.Candidate]] = {"pc_game": [], "pc_update": []}   # every region's
        self._pc_searched = False
        self._pc_pack: tuple[str, Path] | None = None       # the emulator's HD pack the port can take
        self._pc_saves: list[tuple[str, Path]] = []         # the emulators' saves it can take, the last played first
        self._pc_scan: PcScan | None = None                 # the emulators' packs and saves, read once (B516)
        self._pc_save_chosen: Path | None = None            # the one the player picked (None: the first)
        self._status_updaters: list[Callable[[], None]] = []
        self._targets: list = []
        self._action, self._request, self._dest = "install", None, None
        self._found: dict[str, list[find_games.Candidate]] = {
            "rom": [], "other": [], "xx": [], "pc_game": [], "pc_update": []}
        self._other_check = None
        self._mh4_files = []
        self._previous_rom = state.rom_path
        self._rows: dict[str, QWidget] = {}         # each picker's widgets (the XX one shows only when needed)
        self._row_titles: dict[str, QLabel] = {}
        self._found_labels: dict[str, QLabel] = {}
        self._found_combos: dict[str, QComboBox] = {}
        self._searching = False
        self._stop_search = threading.Event()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(scroll)
        body = QWidget()
        body.setObjectName("page")
        scroll.setWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(10)
        heading = label(TITLE, "title")
        layout.addWidget(heading)

        self._build_files(layout)
        self._build_destination(layout)
        layout.addStretch(1)
        footer = QWidget()                      # under the cards, always in view: Install, why not, the progress
        footer.setObjectName("page")
        run = QVBoxLayout(footer)
        run.setContentsMargins(24, 8, 24, 12)
        run.setSpacing(8)
        self._build_run(run)
        root.addWidget(footer)

        self.job.stage.connect(self.progress.on_stage)
        self.job.progress.connect(self.progress.on_progress)
        self.job.finished.connect(self._finished)
        state.changed.connect(self._state_changed)
        self.refresh()
        self._validate()
        self._find_games()

    # -- construction: the three games, destination and PC extras
    def _build_files(self, layout: QVBoxLayout) -> None:
        self.files_card = StepCard(1, self._base_title)
        box = self.files_card.box
        self.files_help = self.files_card.help
        self.pc_region_row = QWidget()              # "Game version: European | American", only with both games found
        region = QVBoxLayout(self.pc_region_row)
        region.setContentsMargins(0, 0, 0, 0)
        region.setSpacing(6)
        self.pc_region_label = label(T_PC_REGION)
        self.pc_region_choice = Segments()
        self.pc_region_choice.picked.connect(self._pc_region_picked)
        region.addWidget(self.pc_region_label)
        region.addWidget(self.pc_region_choice)
        box.addWidget(self.pc_region_row)
        self.rom_edit, self.rom_status = self._file_row(self.files_card, self._base_title, "rom")
        self.pc_game_edit, self.pc_game_status = self._file_row(
            self.files_card, self._pc_game_title, "pc_game")
        self.pc_update_edit, self.pc_update_status = self._file_row(
            self.files_card, self._pc_update_title, "pc_update")
        self.pc_game_title, self.pc_update_title = self._row_titles["pc_game"], self._row_titles["pc_update"]
        for which in ("pc_game", "pc_update"):          # the PC port's: shown by set_target
            self._rows[which].hide()
        self.pc_region_row.hide()
        self._build_mh4g_language(box)
        layout.addWidget(self.files_card)

        optional = edition().xx_optional
        self.xx_card = StepCard(2, T_MHXX, T_XX_OPTIONAL if optional else T_XX_HELP,
                                T_XX_OPTIONAL_MORE if optional else T_XX_HELP_MORE)
        self.xx_edit, self.xx_status = self._file_row(self.xx_card, T_MHXX, "xx")
        layout.addWidget(self.xx_card)
        self.other_card = StepCard(3, self._other_title, T_OTHER_HELP)
        self.other_edit, self.other_status = self._file_row(self.other_card, self._other_title, "other")
        layout.addWidget(self.other_card)
        self.other_card.setVisible(edition().both_games)
        for step in (self.files_card, self.xx_card, self.other_card):
            step.box.setContentsMargins(16, 10, 16, 10)
            step.box.setSpacing(5)
            step.heading.setWordWrap(True)
        self._status_updaters.append(self._show_files_help)

    def _files_help_text(self, language: str) -> str:
        """The Game card's line: the port's (naming the region of its game) or the emulator's."""
        if self.platform != "pc_port":
            return T_FILES_HELP(language)
        return (T_PC_FILES_HELP[self._pc_region()] if self._pc_has_files() else T_PC_PAIR)(language)

    def _pc_has_files(self):
        return bool(self.state.pc_port_game or self.state.pc_port_update)

    def _pc_game_title(self, language):
        return (T_PC_GAME[self._pc_region()] if self._pc_has_files() else T_MH4U)(language)

    def _pc_update_title(self, language):
        return (T_PC_UPDATE[self._pc_region()] if self._pc_has_files() else T_PC_UPDATE_ANY)(language)

    def _show_files_help(self) -> None:
        language = translator.language
        more = (T_PC_FILES_MORE if self.platform == "pc_port" else T_FILES_MORE)(language)
        self.files_card.set_help(self._files_help_text(language), more)

    def _file_row(self, step: StepCard, title: T | Callable[[str], str], which: str) -> tuple[PathField, QLabel]:
        """A game file's row: its title, the file (its name, then its folder) and Choose, one line with its state and
        where the search found it, and the list of the other files found when there are some."""
        holder = QWidget()                            # the picker's widgets together, to show or hide them
        inner = QVBoxLayout(holder)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(4)
        status = label(lambda _lang: "")
        if which in ("pc_game", "pc_update"):
            heading = QHBoxLayout()
            self._row_titles[which] = RowTitle(title)
            heading.setSpacing(10)
            heading.addWidget(self._row_titles[which])
            heading.addWidget(status, 1)
            inner.addLayout(heading)
        else:
            self._row_titles[which] = step.heading
        row = QHBoxLayout()
        row.setSpacing(8)
        edit = PathField(T_NOT_CHOSEN)
        pick = button(T_CHOOSE)
        pick.clicked.connect(lambda: self._pick_file(which, title))
        row.addWidget(edit, 1)
        row.addWidget(pick, 0, Qt.AlignmentFlag.AlignVCenter)
        if which == "other":
            self.other_add = button(T_OTHER_ADD)
            self.other_add.clicked.connect(lambda: self._set_path("other", self.other_edit.text()))
            row.insertWidget(1, self.other_add, 0, Qt.AlignmentFlag.AlignVCenter)
            self.other_remove = button(T_XX_REMOVE)
            self.other_remove.clicked.connect(self.state.leave_other_out)
            tooltip(self.other_remove, T_OTHER_REMOVE_MORE)
            row.addWidget(self.other_remove, 0, Qt.AlignmentFlag.AlignVCenter)
        if which == "xx":
            self.xx_remove = button(T_XX_REMOVE)      # shown while there is a file and it is optional (`_validate`)
            tooltip(self.xx_remove, T_XX_REMOVE_MORE)
            self.xx_remove.clicked.connect(lambda: self.state.leave_xx_out())
            row.addWidget(self.xx_remove, 0, Qt.AlignmentFlag.AlignVCenter)
        inner.addLayout(row)
        line = QHBoxLayout()                          # "✓ Valid · Europe" and where it was found, on one line
        line.setSpacing(10)
        found = label(lambda _lang: "", "muted")
        if which not in ("pc_game", "pc_update"):
            line.addWidget(status, 0, Qt.AlignmentFlag.AlignTop)
        line.addWidget(found, 1, Qt.AlignmentFlag.AlignTop)
        inner.addLayout(line)
        others = fitting(QComboBox())                 # the other files it found, when there are some
        translator.bind(others, others.setPlaceholderText, T_OTHERS)
        others.activated.connect(lambda index: self._other_picked(which, index))
        others.hide()
        inner.addWidget(others)
        step.box.addWidget(holder)
        self._rows[which] = holder
        self._found_labels[which], self._found_combos[which] = found, others
        self._status_updaters.append(lambda: self._show_file_status(which, status))
        self._status_updaters.append(lambda: self._show_found(which))
        return edit, status

    def _build_mh4g_language(self, box: QVBoxLayout) -> None:
        """MH4G's language (Settings.mh4g_language): shown only while the chosen game is Monster Hunter 4G."""
        holder = QWidget()
        inner = QVBoxLayout(holder)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(6)
        inner.addWidget(label(T_MH4G_LANGUAGE))
        self.mh4g_language_combo = QComboBox()
        for _ in MH4G_LANGUAGES:
            self.mh4g_language_combo.addItem("")
        self.mh4g_language_combo.activated.connect(self._mh4g_language_picked)
        inner.addWidget(self.mh4g_language_combo)
        inner.addWidget(label(T_MH4G_LANGUAGE_HELP, "muted"))
        box.addWidget(holder)
        self._mh4g_row = holder
        self._show_mh4g_language()

    def _show_mh4g_language(self) -> None:
        combo = self.mh4g_language_combo
        for index, text in enumerate(MH4G_LANGUAGES.values()):
            combo.setItemText(index, text(translator.language))
        combo.setCurrentIndex(list(MH4G_LANGUAGES).index(self.state.mh4g_language))
        self._mh4g_row.setVisible(self.state.is_mh4g and self.platform != "pc_port")

    def _mh4g_language_picked(self, index: int) -> None:
        self.state.mh4g_language = list(MH4G_LANGUAGES)[index]

    @property
    def wants_xx(self) -> bool:
        """The player's options need MH XX (a ported monster, the models pack): its file is asked for and checked."""
        return self.state.needs_xx

    @property
    def shows_xx(self) -> bool:
        """MH XX's picker is shown: needed, or offered for what it adds (`State.offers_xx`)."""
        return self.wants_xx or self.state.offers_xx

    @property
    def uses_xx(self) -> bool:
        """MH XX's file is checked and used: needed, or offered and chosen."""
        return self.wants_xx or (self.state.offers_xx and bool(self.state.xx_rom_path))

    def _build_destination(self, layout: QVBoxLayout) -> None:
        self.dest_card = StepCard(4 if edition().both_games else 3, T_DEST)
        box = self.dest_card.box
        self.dest_stack = QStackedWidget()
        # emulator
        emulator = QWidget()
        e_box = QVBoxLayout(emulator)
        e_box.setContentsMargins(0, 0, 0, 0)
        e_box.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.emulator_combo = fitting(QComboBox())
        translator.bind(self.emulator_combo, self.emulator_combo.setPlaceholderText, T_NOT_CHOSEN)
        self.emulator_combo.activated.connect(self._emulator_picked)
        self.emulator_pick = button(T_EMU_FOLDER)
        self.emulator_pick.clicked.connect(self._pick_emulator_folder)
        row.addWidget(self.emulator_combo, 1)
        row.addWidget(self.emulator_pick)
        e_box.addLayout(row)
        self.dest_stack.addWidget(emulator)
        # 3DS
        console = QWidget()
        c_box = QVBoxLayout(console)
        c_box.setContentsMargins(0, 0, 0, 0)
        c_box.setSpacing(6)
        c_box.addWidget(label(T_SD))
        row = QHBoxLayout()
        row.setSpacing(8)
        self.sd_combo = fitting(QComboBox())
        self.sd_combo.activated.connect(self._sd_picked)
        self.sd_pick = button(T_CHOOSE)
        self.sd_pick.clicked.connect(self._pick_sd_folder)
        row.addWidget(self.sd_combo, 1)
        row.addWidget(self.sd_pick)
        c_box.addLayout(row)
        c_box.addWidget(label(T_SD_HELP, "muted"))
        c_box.addSpacing(8)
        c_box.addWidget(label(T_FTP_TITLE))
        c_box.addWidget(label(T_FTP_HELP, "muted"))
        self.export_button = button(T_FTP)
        self.export_button.clicked.connect(self.export_ftp)
        c_box.addWidget(self.export_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.dest_stack.addWidget(console)
        self.dest_stack.addWidget(self._build_pc())
        box.addWidget(self.dest_stack)
        self.emulator_note = label(lambda _lang: "", "muted")
        box.addWidget(self.emulator_note)
        self.contents = label(lambda _lang: "")
        box.addWidget(self.contents)
        layout.addWidget(self.dest_card)
        self._build_extras(layout)

    def _build_extras(self, layout: QVBoxLayout) -> None:
        """The PC port's last step: the HD pack and the save, a switch each."""
        self.extras_card = StepCard(self.dest_card.number + 1, T_PC_EXTRAS, T_PC_EXTRAS_HELP)
        box = self.extras_card.box
        self.pc_hd_check = SwitchRow()
        self.pc_hd_check.toggled.connect(lambda on: setattr(self.state, "pc_port_hd", on))
        box.addWidget(self.pc_hd_check)
        self.pc_save_check = SwitchRow()
        self.pc_save_check.toggled.connect(self._pc_save_switched)
        box.addWidget(self.pc_save_check)
        self.pc_save_combo = fitting(QComboBox())
        self.pc_save_combo.activated.connect(self._pc_save_picked)
        indented = QHBoxLayout()
        indented.setContentsMargins(56, 0, 0, 0)    # under the switch's title
        indented.addWidget(self.pc_save_combo)
        box.addLayout(indented)
        self._status_updaters.append(self._show_pc_sources)
        self.extras_card.hide()
        layout.addWidget(self.extras_card)

    def _build_run(self, layout: QVBoxLayout) -> None:
        row = QHBoxLayout()
        self.run_button = button(T_INSTALL, "primary")
        self.run_button.setMinimumHeight(44)
        self.run_button.clicked.connect(self.run)
        self.uninstall_button = button(T_UNINSTALL)
        self.uninstall_button.setMinimumHeight(44)
        self.uninstall_button.clicked.connect(self.uninstall)
        # Remove Heavenfall for now: an edition on MH4U's own save (Heavenfall Beta), on an emulator
        self.remove_button = button(T_REMOVE_FOR_NOW)
        self.remove_button.setMinimumHeight(44)
        self.remove_button.clicked.connect(self.remove_for_now)
        row.addWidget(self.run_button, 1)
        row.addWidget(self.remove_button)
        row.addWidget(self.uninstall_button)
        layout.addLayout(row)
        self.run_hint = label(lambda _lang: "", "muted")   # why Install is disabled
        self.run_hint.hide()
        layout.addWidget(self.run_hint)
        self.progress = ProgressPanel()
        self.progress.hide()
        layout.addWidget(self.progress)

    # -- Page hooks
    def on_shown(self) -> None:
        self._reload()

    def set_platform(self, console: bool) -> None:
        super().set_platform(console)
        self._show_destination(1 if console else 0)
        self._reload()

    def _show_destination(self, index: int) -> None:
        """The destination's page `index` (emulator, SD card, PC port), the card as tall as that page alone."""
        self.dest_stack.setCurrentIndex(index)
        for number in range(self.dest_stack.count()):
            policy = QSizePolicy.Policy.Preferred if number == index else QSizePolicy.Policy.Ignored
            self.dest_stack.widget(number).setSizePolicy(policy, policy)
        self.dest_stack.adjustSize()

    def set_target(self, platform: str) -> None:
        super().set_target(platform)
        port = platform == "pc_port"
        if port:
            self._show_destination(2)
        self._show_files_help()                                                  # (B500)
        self._validate()
        self._rows["rom"].setVisible(not port)
        self._rows["pc_game"].setVisible(port)
        self._rows["pc_update"].setVisible(port)
        self.extras_card.setVisible(port)
        self.dest_card.set_title(T_PC_STEP if port else T_DEST)
        self._show_mh4g_language()
        if port and not self._pc_searched:
            self._find_pc_games()
        if port:
            self._validate_pc()
        self._reload()

    def retranslate(self) -> None:
        self._fill_cards()                  # (the SD list's first line is a text)
        self._update_texts()
        self._show_mh4g_language()

    # -- finding the games (a worker: the window never waits for the disks)
    def _path(self, which: str) -> str:
        return {"rom": self.state.rom_path, "xx": self.state.xx_rom_path,
                "other": self.state.other_rom_path, "pc_game": self.state.pc_port_game,
                "pc_update": self.state.pc_port_update}[which]

    def _set_path(self, which: str, path: str) -> None:
        if which == "rom":
            self.state.rom_path = path
        elif which == "other":
            if path == self.state.other_rom_path:
                # Picking a repaired file at the same path emits no state change.
                self._other_check = None
                self._validate_other()
                self._update_texts()
                self._update_buttons()
            else:
                self.state.other_rom_path = path
        elif which == "pc_game":
            self.state.pc_port_game = path
        elif which == "pc_update":
            self.state.pc_port_update = path
        else:
            self.state.xx_rom_path = path

    def _find_games(self) -> None:
        """Fill the pickers that are empty, or whose saved file is gone, with the games found in the emulators and the
        player's folders (install/find_games.py): the best one of each, the others in the picker's list. A picker the
        player fills meanwhile is left alone, and so is MH XX's once he took its file out."""
        started = {"rom": self.state.rom_path}
        if edition().both_games:
            started["other"] = self.state.preferences.other_rom_path
        if not self.state.xx_left_out:
            started["xx"] = self.state.xx_rom_path
        finder, stop = self.finder, self._stop_search

        def work(report):
            gone = [which for which, path in started.items() if not path or not Path(path).is_file()]
            return gone, (finder.games(stop) if gone else None)

        self._searching = not all(started.values())
        task = Task(work, self)
        self._tasks.append(task)
        task.done.connect(lambda result: self._games_found(result, started, task))
        task.failed.connect(lambda _text: self._games_found(([], None), started, task))
        task.start()
        self._update_texts()

    def _games_found(self, result, started: dict[str, str], task: Task) -> None:
        if task in self._tasks:
            self._tasks.remove(task)
        self._searching = False
        gone, found = result
        if found is not None:
            self._remember_candidates(found.mh4u)
        for which in gone if found is not None else []:
            if which == "other":
                continue  # The search only suggests this file. Add is the player's choice.
            if which == "xx" and self.state.xx_left_out:
                continue                          # chosen and taken out while the search ran
            candidates = list(found.mh4u if which == "rom" else found.xx)
            self._found[which] = candidates
            if which == "rom" and edition().both_games and self.state.preferences.other_rom_path:
                # The saved base moved. Keep both choices in the menu but never fill both rows with MH4U.
                from core.game.executable import titles
                other = titles.file_kind(self.state.preferences.other_rom_path)
                if other and other[0] == titles.MH4U:
                    candidates = find_games.other_candidates(candidates, japanese=other[1] == titles.JPN)
            if candidates and self._path(which) == started[which]:
                self._set_path(which, str(candidates[0].path))
        self._update_texts()
        self._update_buttons()

    def _remember_candidates(self, games) -> None:
        known = {row.path for row in self._mh4_files}
        self._mh4_files.extend(game for game in games if game.path not in known)
        self._found["other"] = self._other_candidates()

    def _show_found(self, which: str) -> None:
        """Beside a picker: where its file was found, and the list of the other files found."""
        language, path = translator.language, self._path(which)
        candidates = self._found[which]
        chosen = next((i for i, c in enumerate(candidates) if path and same_path(c.path, path)), -1)
        if which == "other":
            suggested = bool(candidates and not path)
            self.other_add.setVisible(suggested)
            self.other_edit.setText(str(candidates[0].path) if suggested else path)
        if which == "other" and not path and candidates:
            text = T_OTHER_FOUND(language)
        elif chosen >= 0:
            text = T_FOUND[candidates[chosen].source].format(language, place=candidates[chosen].place)
        else:
            looked_for = not path and not (which == "xx" and self.state.xx_left_out)
            text = T_SEARCHING(language) if self._searching and looked_for else ""
        note, combo = self._found_labels[which], self._found_combos[which]
        note.setText(text)
        note.setVisible(bool(text))
        combo.blockSignals(True)
        combo.clear()
        for candidate in candidates:
            combo.addItem(f"{candidate.path.name} — {REGIONS[candidate.region](language)} · {candidate.place}",
                          str(candidate.path))
        combo.setCurrentIndex(chosen)
        combo.blockSignals(False)
        combo.setVisible(len(candidates) > 1)

    def _other_picked(self, which: str, index: int) -> None:
        path = self._found_combos[which].itemData(index)
        if path:
            self._set_path(which, str(path))

    def on_close(self) -> None:
        """The window is closing: end the search and wait for the workers (Qt aborts if a thread outlives its
        object)."""
        self._stop_search.set()
        for task in list(self._tasks):
            task.wait(3000)

    # -- why Install is disabled
    def _blockers(self, has_target: bool) -> list[T]:
        """The causes, in order, that keep Install from being offered now (none while a task runs: the progress
        panel says what is going on)."""
        if self.state.busy:
            return []
        if self.state.pc_port:
            return self._pc_blockers()
        reasons = []
        for which, missing, bad in (("rom", T_WHY_NO_MH4U, T_WHY_BAD_MH4U), ("xx", T_WHY_NO_MHXX, T_WHY_BAD_MHXX)):
            if which == "xx" and not self.uses_xx:
                continue
            reasons += [reason for reason in self._file_blockers(which, missing, bad) if reason not in reasons]
        reasons += self._other_blockers()
        if not has_target:
            reasons.append(T_WHY_NO_SD if self.state.console else T_WHY_NO_EMU)
        return reasons

    def _file_blockers(self, which: str, missing: T, bad: T) -> list[T]:
        """Why the file of picker `which` cannot be used yet: missing, still being checked, or refused."""
        problems = self._problems[which]
        if not self._path(which):
            return [missing]
        if problems is None:
            return [T_WHY_CHECKING]
        return [bad] if problems else []

    def _update_hint(self, has_target: bool | None = None) -> None:
        if has_target is None:
            has_target = self.state.pc_port or resolve_target(self.state, self.finder) is not None
        text = "\n".join(reason(translator.language) for reason in self._blockers(has_target))   # one a line
        self.run_hint.setText(text)
        self.run_hint.setVisible(bool(text))

    # -- state
    def _state_changed(self, key: str) -> None:
        if key in ("rom_path", "mh4g_language"):
            self._show_mh4g_language()
        if key == "rom_path":
            previous, self._previous_rom = self._previous_rom, self.state.rom_path
            if previous and self.state.other_rom_path and not self.state.pc_port:
                from core.game.executable import titles
                old = titles.file_kind(previous)
                new = titles.file_kind(self.state.rom_path) if self.state.rom_path else None
                if old and new and old[0] == new[0] == titles.MH4U and (old[1] == titles.JPN) != (new[1] == titles.JPN):
                    self.state.other_rom_path = previous
        if key in ("rom_path", "xx_rom_path", "other_rom_path", "personal"):
            self._validate()
            self._update_buttons()
        elif key == "busy":
            self._update_buttons()
        elif key in ("target", "sd_root", "console"):
            self._reload()
        elif key == "pc_port":
            self._validate_pc()
            self._update_texts()
            self._update_buttons()

    def refresh(self) -> None:
        """Re-read what is found: the emulators, the cards, the PC port's packs and saves, and what is in the install
        folder."""
        self._pc_scan = None
        self._reload()

    def _reload(self) -> None:
        """What the page shows, again: the emulators and the cards (quick) and the install folder's state. The PC
        port's packs and saves are read once and kept (`refresh` reads them again), their pictures counted in a worker:
        a whole pack froze the window for seconds each time the page was shown or the game version changed (B516)."""
        self._targets = self.finder.emulators()
        if self.state.pc_port:
            if self._pc_scan is None:
                self._pc_scan = self.finder.pc_scan()
                self._count_pc_pictures(self._pc_scan)
            self._pick_pc_sources()
        self._fill_emulators()
        self._fill_cards()
        self._update_texts()
        self._update_buttons()

    def _fill_emulators(self) -> None:
        combo = self.emulator_combo
        combo.blockSignals(True)
        combo.clear()
        title = rom_title(self.state)
        for target in self._targets:
            combo.addItem(f"{target.name} — {target.mods_dir(title)}", str(target.mods_dir(title)))
        chosen = self.state.target
        if chosen and chosen != "auto":
            chosen = str(mods_folder_for(chosen, title))   # an earlier choice may be the other region's folder
            index = combo.findData(chosen)
            if index < 0:
                combo.addItem(str(chosen), chosen)
                index = combo.count() - 1
            combo.setCurrentIndex(index)
        elif combo.count():
            combo.setCurrentIndex(0)
        combo.blockSignals(False)

    def _fill_cards(self) -> None:
        combo = self.sd_combo
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(translator.text(T_SD_PLACEHOLDER), "")
        for card_path in self.finder.cards():
            combo.addItem(str(card_path), str(card_path))
        if self.state.sd_root:
            index = combo.findData(self.state.sd_root)
            if index < 0:
                combo.addItem(self.state.sd_root, self.state.sd_root)
                index = combo.count() - 1
            combo.setCurrentIndex(index)
        combo.blockSignals(False)

    def _emulator_picked(self, index: int) -> None:
        data = self.emulator_combo.itemData(index)
        self.state.target = "auto" if index == 0 and self._targets else str(data)
        self._reload()

    def _sd_picked(self, index: int) -> None:
        self.state.sd_root = str(self.sd_combo.itemData(index) or "")
        self._reload()

    def _pick_emulator_folder(self) -> None:
        folder = choose_folder(self, translator.text(T_EMU_FOLDER))
        if folder:
            self.state.target = str(mods_folder_for(folder, rom_title(self.state)))
            self._reload()

    def _pick_sd_folder(self) -> None:
        folder = choose_folder(self, translator.text(T_SD))
        if folder:
            self.state.sd_root = folder
            self._reload()

    def _pick_file(self, which: str, title: T) -> None:
        path = choose_file(self, translator.text(title))
        if path:
            self._set_path(which, path)

    # -- validation of the game files (a worker: opening a .3ds takes a moment)
    def _base_title(self, language):
        if not self.state.rom_path:
            return T_FILES(language)
        return (T_MH4G if self.state.is_mh4g else T_MH4U)(language)

    def _other_title(self, language):
        return (T_OTHER_MH4U if not self.state.pc_port and self.state.is_mh4g else T_MH4G)(language)

    def _other_candidates(self):
        return find_games.other_candidates(self._mh4_files, japanese=not self.state.pc_port and self.state.is_mh4g)

    def _other_blockers(self):
        problems = self._problems["other"]
        if problems is None:
            return [T_WHY_CHECKING]
        return [T_OTHER_BAD] if problems else []

    def _validate_other(self):
        from core.install.build import other_problems
        path = self.state.other_rom_path
        japanese = not self.state.pc_port and self.state.is_mh4g
        self.other_card.set_title(self._other_title)
        self.other_remove.setVisible(bool(path))
        self._found["other"] = self._other_candidates()
        key = (path, japanese)
        if key == self._other_check:
            return
        self._other_check = key
        if not path:
            self._problems["other"] = []
            return
        self._problems["other"] = None
        task = Task(lambda report: other_problems(Path(path), japanese), self)

        def finish(problems):
            if task in self._tasks:
                self._tasks.remove(task)
            if self._other_check is key:  # A newer check can have the same path and options.
                self._problems["other"] = problems
                self._update_texts()
                self._update_buttons()

        self._tasks.append(task)
        task.done.connect(finish)
        task.failed.connect(lambda text: finish([text.strip().splitlines()[-1]]))
        task.start()

    def _validate(self) -> None:
        self._validate_other()
        rom, xx = self.state.rom_path, self.state.xx_rom_path
        need_xx = self.uses_xx
        self.files_card.set_title(T_PC_GAME_STEP if self.platform == "pc_port" else self._base_title)
        self.rom_edit.setText(rom)
        self.xx_edit.setText(xx)
        self.xx_remove.setVisible(bool(xx) and not self.wants_xx)
        self.xx_card.setVisible(self.shows_xx)
        self._check_serial += 1
        serial = self._check_serial
        if not rom and not (xx and need_xx):
            self._problems.update({"rom": None, "xx": [] if not need_xx else None})
            self._update_texts()
            return
        self._problems.update({"rom": None if rom else [], "xx": None if xx and need_xx else []})
        task = Task(lambda report: self.runner.check(Path(rom) if rom else None, Path(xx) if xx else None, need_xx),
                    self)
        self._tasks.append(task)
        task.done.connect(lambda problems: self._checked(serial, problems, task))
        task.failed.connect(lambda text: self._checked(serial, [text.strip().splitlines()[-1]], task))
        task.start()
        self._update_texts()

    def _checked(self, serial: int, problems: list[str], task: Task) -> None:
        if task in self._tasks:
            self._tasks.remove(task)
        if serial != self._check_serial:
            return
        rom = bool(self.state.rom_path)
        xx = bool(self.state.xx_rom_path) and self.uses_xx
        mine = [p for p in problems if p.startswith("Monster Hunter 4 Ultimate")]
        theirs = [p for p in problems if p.startswith("Monster Hunter XX")]
        self._problems.update({"rom": mine if rom else [], "xx": theirs if xx else []})
        self._update_texts()
        self._update_buttons()

    @property
    def files_ok(self) -> bool:
        needed = ("rom", "xx") if self.uses_xx else ("rom",)
        return not self._other_blockers() and all(self._problems[k] == [] and self._path(k) for k in needed)

    def _show_file_status(self, which: str, widget: QLabel) -> None:
        language = translator.language
        path = self._path(which)
        problems = self._problems[which]
        if not path:
            text = ""                       # (the field says "Not chosen")
        elif problems is None:
            text = T_CHECKING(language)
        elif problems:
            text = T_BAD.format(language, problem=describe_failure(Failure(problems), language))
        elif which == "pc_update" and (mixed := self._pc_mixed()):
            text = T_BAD.format(language, problem=describe_failure(Failure([mixed]), language))
        else:
            text = T_OK(language)
            region = file_region(path)
            if region:
                text = T_OK_REGION.format(language, region=region(language))
        widget.setText(text)
        widget.setVisible(bool(text))
        widget.setWordWrap(text.startswith("✗"))

    def _update_texts(self) -> None:
        if self.state.pc_port:
            self._pc_filter_found()
        for update in self._status_updaters:
            update()
        language = translator.language
        if not self._targets and not self.console and not self.state.pc_port and self.state.target == "auto":
            self.emulator_note.setText(T_NO_EMU(language))
        else:
            self.emulator_note.setText("")
        self.emulator_note.setVisible(bool(self.emulator_note.text()))
        if self.state.pc_port:
            self.contents.setText(T_PC_INSTALLED(language) if self.is_installed else "")
        else:
            try:
                request = resolve_request(self.state, self.finder)
            except jobs.NoTarget:
                self.contents.setText("")
            else:
                self.contents.setText(describe_target(request, language))
        self.contents.setVisible(bool(self.contents.text()))
        self.run_button.setText((T_UPDATE if self.is_installed else T_INSTALL)(language))
        self._update_hint()

    # -- actions
    @property
    def is_installed(self) -> bool:
        """The mod is installed at the current destination."""
        if self.state.pc_port:
            from core.install.pc_port import is_installed
            return is_installed(self.state.pc_port_folder)
        try:
            request = resolve_request(self.state, self.finder)
        except jobs.NoTarget:
            return False
        return jobs.installed_marker(request) is not None

    def _update_buttons(self) -> None:
        idle = not self.state.busy
        installed = self.is_installed
        port = self.state.pc_port
        has_target = port or resolve_target(self.state, self.finder) is not None
        self.run_button.setText(translator.text(T_UPDATE if installed else T_INSTALL))
        self.run_button.setEnabled(idle and (self.pc_ready if port else self.files_ok and has_target))
        self.uninstall_button.setVisible(installed and not port)     # the port is a folder: the player deletes it
        self.uninstall_button.setEnabled(idle)
        self.remove_button.setVisible(installed and self.can_remove_for_now and not port)
        self.remove_button.setEnabled(idle)
        self.export_button.setEnabled(idle and self.files_ok)
        for widget in (self.emulator_pick, self.sd_pick, self.emulator_combo, self.sd_combo, self.pc_folder_pick):
            widget.setEnabled(idle)
        self._show_pc_sources()
        self._update_hint(has_target)

    def run(self) -> None:
        """Install or update."""
        if self.state.pc_port:
            self._run_pc()
            return
        try:
            request = resolve_request(self.state, self.finder)
        except jobs.NoTarget:
            self.progress.show()
            self.progress.show_message(T_NO_TARGET, error=True)
            return
        request = confirm_request(self, request)
        if request is not None:
            self._start("install", request)



    def uninstall(self) -> None:
        try:
            request = resolve_request(self.state, self.finder)
        except jobs.NoTarget:
            self.progress.show()
            self.progress.show_message(T_NO_TARGET, error=True)
            return
        if ask(self, translator.text(T_ASK_UNINSTALL)):
            self._start("uninstall", request)

    @property
    def can_remove_for_now(self) -> bool:
        """Remove Heavenfall for now is offered: an edition whose game plays on MH4U's own save, on an emulator."""
        return not edition().own_save and not self.state.console

    def remove_for_now(self) -> None:
        try:
            request = resolve_request(self.state, self.finder)
        except jobs.NoTarget:
            self.progress.show()
            self.progress.show_message(T_NO_TARGET, error=True)
            return
        if ask(self, translator.text(T_ASK_REMOVE), translator.text(T_ASK_REMOVE_MORE)):
            self._start("remove", request)

    def export_ftp(self) -> None:
        folder = choose_folder(self, translator.text(T_FTP))
        if not folder:
            return
        try:
            request = dataclasses.replace(resolve_request(self.state, self.finder), console=True)
        except jobs.NoTarget:
            from core.app.presets import install_settings
            settings = self.state.run_settings(install_settings(self.state.personal, self.state.debug))
            xx = self.state.xx_rom_for(settings)
            request = jobs.InstallRequest(Path(self.state.rom_path), settings, "install", True, Path(folder),
                                          rom_title(self.state), xx_rom=Path(xx) if xx else None,
                                          other_rom=self.state.other_rom_for(settings))
        self._start("export", request, Path(folder))

    def _start(self, action: str, request: jobs.InstallRequest, dest: Path | None = None) -> None:
        self._action = action
        self._request = request
        self._dest = dest
        self.progress.stage_labels = PC_STAGE_NAMES if action == "pc_install" else {}
        self.progress.show()
        self.progress.begin()
        if not self.job.start(action, request, dest):
            self.progress.stop()
            return
        self._update_buttons()

    def _finished(self, ok: bool, payload) -> None:
        self._update_buttons()
        self._update_texts()
        if not ok:
            self.progress.stop()
            self.progress.show_message(
                lambda lang: T_FAILED.format(lang, reason=describe_failure(payload, lang)), error=True)
            return
        self.progress.on_stage("done")
        if self._action == "pc_install":
            songs = songs_notice(getattr(payload, "songs", ""))
            self.progress.show_message(lambda lang: "\n".join([T_DONE_PC(lang), *said(songs, lang)]))
            if self._request.save is not None:
                self.state.pc_port_save = False         # imported once: the next Update does not import it again
                self._show_pc_sources()
        elif self._action == "uninstall":
            self.progress.show_message(T_DONE_REMOVED)
        elif self._action == "remove":
            kept = getattr(payload, "kept", None)
            self.progress.show_message(T_DONE_KEPT_NOTHING if kept is None
                                       else (lambda lang: T_DONE_KEPT.format(lang, folder=kept)))
        elif self._action == "export":
            self.progress.show_message(lambda lang: T_DONE_EXPORT.format(lang, folder=self._dest))
        else:
            done = T_DONE_SD if self._request.console else T_DONE_EMU
            notices = getattr(payload, "notices", ())      # what the install itself has to tell (the saves' backup...)
            if notices:
                self.progress.show_message(lambda lang: "\n".join([done(lang), *said(notices, lang)]))
            else:
                self.progress.show_message(done)
