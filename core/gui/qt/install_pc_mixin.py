"""PC port target UI and background scan/install methods for `InstallPage` (split from `install_page.py`)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from core.install import find_games
from core.gui.i18n import T
from core.gui.qt.option_widgets import tip_html
from core.gui.qt.translate import translator
from core.gui.qt.widgets import PathField, Segments, tooltip
from core.gui.qt.worker import Task
from core.gui.qt.install_texts import (
    T_BAD,
    T_CHOOSE,
    T_GB,
    T_MB,
    T_NOT_CHOSEN,
    T_OK,
    T_PC_ASK_SAVE,
    T_PC_ASK_SAVE_MORE,
    T_PC_COPY,
    T_PC_COPY_DETAIL,
    T_PC_FILES,
    T_PC_FOLDER,
    T_WHY_PC_PAIR,
    T_PC_HD,
    T_PC_HD_NONE,
    T_PC_HELP,
    T_PC_HELP_MORE,
    T_PC_LINK,
    T_PC_LINK_DETAIL,
    T_PC_LINK_NEVER,
    T_PC_NEW,
    T_PC_REGION_NAMES,
    T_PC_SAVE,
    T_PC_SAVE_EUR,
    T_PC_SAVE_ITEM,
    T_PC_SAVE_ITEM_SD,
    T_PC_SAVE_NONE,
    T_PC_SAVE_NOTE,
    T_PC_SAVE_USA,
    T_PC_UPDATE_MORE,
    T_WHY_BAD_MHXX,
    T_WHY_BAD_PC_GAME,
    T_WHY_BAD_PC_UPDATE,
    T_WHY_BAD_PORT,
    T_WHY_NO_MHXX,
    T_WHY_NO_PC_GAME,
    T_WHY_NO_PC_UPDATE,
    T_WHY_NO_PORT,
    T_WHY_PC_MIXED,
)
from core.gui.qt.install_widgets import button, label
from core.gui.qt.install_workers import Failure, PcScan, choose_folder, describe_failure, same_path


def _ip_edition():
    from core.gui.qt import install_page
    return install_page.edition()


def _ip_ask(parent, text, more=""):
    from core.gui.qt import install_page
    return install_page.ask(parent, text, more)


class PcPortMixin:
    """PC port discovery, validation, extras and install flow mixed into `InstallPage`."""

    def _build_pc(self) -> QWidget:
        """The PC port's step 4: its folder, and the game and update linked or copied into it."""
        holder = QWidget()
        box = QVBoxLayout(holder)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)
        self.pc_help = label(T_PC_HELP, "muted")
        tooltip(self.pc_help, lambda language: T_PC_HELP_MORE[self._pc_region()](language))
        box.addWidget(self.pc_help)
        box.addWidget(label(T_PC_FOLDER))
        row = QHBoxLayout()
        row.setSpacing(8)
        self.pc_folder_edit = PathField(T_NOT_CHOSEN)
        self.pc_folder_pick = button(T_CHOOSE)
        self.pc_folder_pick.clicked.connect(self._pick_pc_folder)
        row.addWidget(self.pc_folder_edit, 1)
        row.addWidget(self.pc_folder_pick, 0, Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(row)
        self.pc_folder_status = label(lambda _lang: "")
        box.addWidget(self.pc_folder_status)
        self._status_updaters.append(self._show_pc_folder)
        box.addSpacing(6)
        box.addWidget(label(T_PC_FILES))
        self.pc_files_choice = Segments()
        self.pc_files_choice.set_choices([("link", ""), ("copy", "")])
        self.pc_files_choice.picked.connect(self._pc_files_picked)
        self.pc_link_button = self.pc_files_choice.buttons["link"]
        self.pc_copy_button = self.pc_files_choice.buttons["copy"]
        box.addWidget(self.pc_files_choice)
        self._status_updaters.append(self._show_pc_files)
        self._status_updaters.append(self._show_pc_region)
        return holder

    def _find_pc_games(self) -> None:
        """Search the emulators and the player's folders for the European and American games and updates (the list of
        games), and fill the port's game and update when empty or gone with those of the region chosen (`_pc_region`),
        in a format the port reads."""
        self._pc_searched = True
        started = {"pc_game": self.state.pc_port_game, "pc_update": self.state.pc_port_update}
        finder, stop = self.finder, self._stop_search

        def work(report):
            # the search runs even when both files are kept from another run: the list of games needs what it finds
            # (the European game beside a kept American one, B510); only the files gone are replaced
            gone = [which for which, path in started.items() if not path or not Path(path).is_file()]
            return gone, finder.pc_games(stop)

        self._searching = not all(started.values())
        task = Task(work, self)
        self._tasks.append(task)
        task.done.connect(lambda result: self._pc_games_found(result, started, task))
        task.failed.connect(lambda _text: self._pc_games_found(([], None), started, task))
        task.start()
        self._update_texts()

    def _pc_games_found(self, result, started: dict[str, str], task: Task) -> None:
        from core.game.executable import titles
        if task in self._tasks:
            self._tasks.remove(task)
        self._searching = False
        gone, found = result
        shown = self._pc_region()
        if found is not None:
            self._remember_candidates(found.mh4u)
            regions = (titles.EUR, titles.USA)           # (MH4G, the Japanese game, is not one the port plays)
            self._pc_all = {"pc_game": [c for c in found.mh4u if c.region in regions],
                            "pc_update": [c for c in found.updates if c.region in regions]}
            # a file kept from another run decides the region (a pair of two regions cannot play); else the player's
            # choice, else the save played last
            kept = [which for which in ("pc_game", "pc_update") if which not in gone]
            region = next((r for which in kept if (r := self._pc_file_region(which))), None) or \
                self._pc_default_region()
            for which in gone:
                candidates = self._pc_candidates(which, region)
                if candidates and self._path(which) == started[which]:
                    self._set_path(which, str(candidates[0].path))
            self._pc_filter_found()
            if self._pc_region() != shown:          # the files found say the other game: its HD pack first
                self._pc_reload_pack()
        self._update_texts()
        self._update_buttons()

    # -- the region of the port's game: the European and the American game each with its own
    # update; one list of the games found when both are
    def _pc_candidates(self, which: str, region: str) -> list[find_games.Candidate]:
        """The game or update files found for `region`: the ones the port reads first (.cia, .3ds...), an installed
        one (a bare NCCH) after."""
        from core.install.pc_port import LINKABLE, UPDATE_FORMATS
        allowed = LINKABLE if which == "pc_game" else UPDATE_FORMATS
        return sorted((c for c in self._pc_all[which] if c.region == region and c.path.suffix.lower() in allowed),
                      key=lambda c: c.path.suffix.lower() not in LINKABLE)

    def _pc_filter_found(self) -> None:
        """The pickers' lists of the other files found: those of the region in use."""
        region = self._pc_region()
        for which in ("pc_game", "pc_update"):
            self._found[which] = self._pc_candidates(which, region)

    def _pc_available(self) -> list[str]:
        """The regions whose game and update were both found, the European first (as the search ranks them)."""
        from core.game.executable import titles
        return [region for region in (titles.EUR, titles.USA)
                if self._pc_candidates("pc_game", region) and self._pc_candidates("pc_update", region)]

    def _pc_file_region(self, which: str) -> str | None:
        """The region of the file in picker `which`: the search's, else what its last check read; None when not known
        (no file, or not checked yet)."""
        path = self._path(which)
        if not path:
            return None
        for candidate in self._pc_all[which]:
            if same_path(candidate.path, path):
                return candidate.region
        kept = self._pc_file_regions.get(which)
        return kept[1] if kept and kept[0] == path else None

    def _pc_default_region(self) -> str:
        """The region when no file decides it: the player's choice, else the one of the save played last in their
        emulators, either only when its game and update were found; else the first found (American when none is)."""
        from core.game.executable import titles
        available = self._pc_available() or [titles.USA, titles.EUR]
        saved = self._pc_scan.last_region if self._pc_scan is not None else None
        return next((region for region in (self.state.pc_port_region, saved) if region in available), available[0])

    def _pc_region(self) -> str:
        """The region the page works for ("eur" or "usa"): that of the game chosen (the update's when there is none),
        else `_pc_default_region`. It names the game in the texts and orders the HD packs."""
        return self._pc_file_region("pc_game") or self._pc_file_region("pc_update") or self._pc_default_region()

    def _pc_region_picked(self, region: str) -> None:
        """The player chose a game version: its game and update fill the pickers, the choice is kept."""
        if region not in self._pc_available():
            return
        self.state.pc_port_region = region
        for which in ("pc_game", "pc_update"):
            if candidates := self._pc_candidates(which, region):
                self._set_path(which, str(candidates[0].path))
        self._pc_reload_pack()
        self._update_texts()
        self._update_buttons()

    def _pc_reload_pack(self) -> None:
        """The HD pack again, the region's game's first (the region changed): chosen among the packs already read."""
        if self._pc_scan is not None:
            self._pick_pc_sources()

    def _pick_pc_sources(self) -> None:
        self._pc_pack, self._pc_saves = self.finder.pc_choice(self._pc_scan, self._pc_region())

    def _count_pc_pictures(self, scan: PcScan) -> None:
        """The packs' pictures counted in a worker; then the fullest pack of the game is taken (B516)."""
        if all(pack.pictures is not None for pack in scan.packs):
            return
        task = Task(lambda report: self.finder.pc_count(scan, self._stop_search), self)
        self._tasks.append(task)

        def counted(result) -> None:
            if task in self._tasks:
                self._tasks.remove(task)
            if self._pc_scan is scan:               # (not read again meanwhile)
                self._pc_scan = result
                self._pick_pc_sources()
                self._update_texts()
                self._update_buttons()

        task.done.connect(counted)
        task.failed.connect(lambda _text: self._tasks.remove(task) if task in self._tasks else None)
        task.start()

    def _show_pc_region(self) -> None:
        """The list of games (only when both regions' games and updates were found) and the texts that name the game's
        region."""
        language, region, available = translator.language, self._pc_region(), self._pc_available()
        self.pc_region_row.setVisible(self.platform == "pc_port" and len(available) > 1)
        choice = self.pc_region_choice
        choice.set_choices([(found, T_PC_REGION_NAMES[found](language)) for found in available])
        choice.set_value(region if region in available else None)
        choice.setEnabled(not self.state.busy)
        self.pc_help.setToolTip(tip_html(T_PC_HELP_MORE[region](language)))
        self.pc_game_title.setText(self._pc_game_title(language))
        self.pc_update_title.setText(self._pc_update_title(language))
        self.pc_update_title.setToolTip(tip_html(T_PC_UPDATE_MORE[region](language)) if self._pc_has_files() else "")
        self._show_files_help()

    def _pc_mixed(self) -> str | None:
        """The message for a game and an update of different regions (both files good, their regions known), else
        None."""
        from core.install import pc_port
        if self._problems["pc_game"] != [] or self._problems["pc_update"] != []:
            return None
        game_region, update_region = self._pc_file_region("pc_game"), self._pc_file_region("pc_update")
        if game_region and update_region and game_region != update_region:
            return pc_port.mixed_problem(Path(self.state.pc_port_game).name, game_region,
                                         Path(self.state.pc_port_update).name, update_region)
        return None

    def _validate_pc(self) -> None:
        """Show the port's two files in their boxes (B501) and check (a worker: a header read) those whose path changed
        since their last check."""
        self.pc_game_edit.setText(self.state.pc_port_game)
        self.pc_update_edit.setText(self.state.pc_port_update)
        for which in ("pc_game", "pc_update"):
            path = self._path(which)
            before = self._pc_checked.get(which, ("", 0))
            if path == before[0] and self._problems[which] is not None:
                continue
            serial = before[1] + 1
            self._pc_checked[which] = (path, serial)
            self._problems[which] = None
            if not path:
                continue
            task = Task(lambda report, w=which, p=path: self._pc_check_file(w, p), self)
            self._tasks.append(task)
            task.done.connect(lambda result, w=which, s=serial, t=task: self._pc_file_checked(w, s, result, t))
            task.failed.connect(lambda text, w=which, s=serial, t=task:
                                self._pc_file_checked(w, s, ([text.strip().splitlines()[-1]], None), t))
            task.start()
        self._update_texts()

    def _pc_check_file(self, which: str, path: str) -> tuple[list[str], str | None]:
        """(a worker) What is wrong with the file, and its region."""
        return self.runner.pc_check(which, Path(path)), self.runner.pc_region(Path(path))

    def _pc_file_checked(self, which: str, serial: int, result: tuple[list[str], str | None], task: Task) -> None:
        """The check of a file came back: its problems and its region (a file browsed for is not one the search
        knows, so this is how the page learns which game it is of)."""
        if task in self._tasks:
            self._tasks.remove(task)
        if self._pc_checked.get(which, ("", 0))[1] == serial:
            problems, found = result
            before = self._pc_region()
            self._problems[which] = problems
            self._pc_file_regions[which] = (self._pc_checked[which][0], found)
            if self._pc_region() != before:
                self._pc_reload_pack()
            self._update_texts()
            self._update_buttons()

    def _show_pc_folder(self) -> None:
        from core.install import pc_port
        folder = self.state.pc_port_folder
        self.pc_folder_edit.setText(folder)
        problems = pc_port.port_problems(folder) if folder else []
        language = translator.language
        if not folder:
            text = ""                       # (the field says "Not chosen")
        elif problems:
            text = T_BAD.format(language, problem=describe_failure(Failure(problems), language))
        else:
            text = (T_OK if pc_port.has_program(folder) else T_PC_NEW)(language)
        self.pc_folder_status.setText(text)
        self.pc_folder_status.setVisible(bool(text))

    def _show_pc_sources(self) -> None:
        """The HD pack and the saves the emulators have: a switch each, its line saying which pack or that there is
        none, and under the save's switch, while it is on, the list of the saves to choose which one is copied."""
        from core.game.executable import titles
        language, idle = translator.language, not self.state.busy
        save = self._pc_save()
        pack = self._pc_pack
        hd_detail = T_PC_HD_NONE(language)
        if pack is not None:            # which game's pack it is: the European game's is taken when it is the only one
            game = T_PC_SAVE_EUR if pack[1].name.lower() == titles.MH4U_EUR else T_PC_SAVE_USA
            hd_detail = f"{pack[0]}, {game(language)}"
        self.pc_hd_check.setText(T_PC_HD(language))
        self.pc_hd_check.set_detail(hd_detail)
        self.pc_save_check.setText(T_PC_SAVE(language))
        self.pc_save_check.set_detail((T_PC_SAVE_NOTE if save is not None else T_PC_SAVE_NONE)(language))
        for row, state_value, source in ((self.pc_hd_check, self.state.pc_port_hd, pack),
                                         (self.pc_save_check, self.state.pc_port_save, save)):
            row.set_quietly(source is not None and bool(state_value))
            row.setEnabled(source is not None and idle)
        from core.install.pc_port import save_time, save_title
        combo = self.pc_save_combo
        combo.blockSignals(True)
        combo.clear()
        kinds = [(name, save_title(folder)) for name, folder in self._pc_saves]
        for name, folder in self._pc_saves:
            played = self._pc_scan.times.get(folder) if self._pc_scan is not None else None
            when = datetime.fromtimestamp(save_time(folder) if played is None else played).strftime(
                "%d/%m/%Y %H:%M" if language == "es" else "%Y-%m-%d %H:%M")
            title = save_title(folder)
            game = (T_PC_SAVE_EUR if title == titles.MH4U_EUR else T_PC_SAVE_USA)(language)
            # two SD folders of one emulator: the one each save is in tells them apart
            if kinds.count((name, title)) > 1:
                text = T_PC_SAVE_ITEM_SD.format(language, place=name, folder=folder.parents[5].name[:8], game=game,
                                                date=when)
            else:
                text = T_PC_SAVE_ITEM.format(language, place=name, game=game, date=when)
            combo.addItem(text, str(folder))
        combo.setCurrentIndex(self._pc_saves.index(save) if save is not None else -1)
        combo.setVisible(bool(self._pc_saves) and self.pc_save_check.isChecked())
        combo.setEnabled(idle)
        combo.blockSignals(False)

    def _pc_save_switched(self, on: bool) -> None:
        self.state.pc_port_save = on
        self._show_pc_sources()

    def _pc_save(self) -> tuple[str, Path] | None:
        """(emulator's name, folder) of the save to copy: the one the player picked while the emulators still have it,
        else the last played."""
        return next((save for save in self._pc_saves if save[1] == self._pc_save_chosen),
                    self._pc_saves[0] if self._pc_saves else None)

    def _pc_save_picked(self, index: int) -> None:
        if 0 <= index < len(self._pc_saves):
            self._pc_save_chosen = self._pc_saves[index][1]
            self._show_pc_sources()

    def _pc_files(self) -> str:
        """How the game and the update go into the port: the player's choice, or a copy where a link cannot be made
        (the port on another disk than the files)."""
        from core.install import pc_port
        folder = self.state.pc_port_folder
        sources = [path for path in (self.state.pc_port_game, self.state.pc_port_update) if path]
        if self.state.pc_port_files == pc_port.COPY or (folder and sources and not pc_port.can_link(sources, folder)):
            return pc_port.COPY
        return pc_port.LINK

    def _pc_files_picked(self, mode: str) -> None:
        self.state.pc_port_files = mode                 # the player's choice
        self._show_pc_files()

    def _show_pc_files(self) -> None:
        """Link or Copy: the choice in force pressed, its line under the buttons, Link off where it cannot be made,
        Copy saying the room it takes."""
        from core.install import pc_port
        language, idle = translator.language, not self.state.busy
        folder = self.state.pc_port_folder
        sources = [path for path in (self.state.pc_port_game, self.state.pc_port_update) if path]
        linkable = not folder or not sources or pc_port.can_link(sources, folder)
        size = pc_port.files_size(sources)
        gb = size / (1 << 30)
        amount = (T_GB.format(language, n=f"{gb:.1f}".replace(".", "," if language == "es" else "."))
                  if gb >= 1 else T_MB.format(language, n=max(1, size >> 20)))
        choice = self.pc_files_choice
        choice.set_choices([(pc_port.LINK, T_PC_LINK(language)),
                            (pc_port.COPY, T_PC_COPY.format(language, size=amount))])
        choice.set_choice_enabled(pc_port.LINK, linkable and idle)
        choice.set_choice_enabled(pc_port.COPY, idle)
        mode = self._pc_files()
        choice.set_value(mode)
        if mode == pc_port.COPY:
            detail = T_PC_COPY_DETAIL.format(language, size=amount)
            if not linkable:
                detail = f"{T_PC_LINK_NEVER(language)} {detail}"
        else:
            detail = T_PC_LINK_DETAIL(language)
        choice.set_detail(detail)

    @property
    def pc_ready(self) -> bool:
        """The PC port can be made: its folder, its two files and, when it is used, MH XX."""
        return not self._pc_blockers()

    def _pc_blockers(self) -> list[T]:
        from core.install import pc_port
        reasons = []
        if self._pc_has_files():
            region = self._pc_region()
            reasons += self._file_blockers("pc_game", T_WHY_NO_PC_GAME[region], T_WHY_BAD_PC_GAME[region])
            reasons += self._file_blockers("pc_update", T_WHY_NO_PC_UPDATE[region], T_WHY_BAD_PC_UPDATE)
        else:
            reasons.append(T_WHY_PC_PAIR)
        if self._pc_mixed():
            reasons.append(T_WHY_PC_MIXED)
        if self.uses_xx:
            reasons += self._file_blockers("xx", T_WHY_NO_MHXX, T_WHY_BAD_MHXX)
        reasons += self._other_blockers()
        folder = self.state.pc_port_folder
        if not folder:
            reasons.append(T_WHY_NO_PORT)
        elif pc_port.port_problems(folder):
            reasons.append(T_WHY_BAD_PORT)
        return reasons

    def _run_pc(self) -> None:
        """Make the PC port: the request from the player's choices, run in a worker."""
        from core.app.presets import install_settings
        from core.install import pc_port
        settings = install_settings(self.state.personal, self.state.debug)
        xx = self.state.xx_rom_for(settings)
        port = Path(self.state.pc_port_folder)
        chosen = self._pc_save() if self.state.pc_port_save else None
        save = chosen[1] if chosen else None
        if save is not None and (own := pc_port.port_save(port)) is not None:
            if not _ip_ask(self, T_PC_ASK_SAVE.format(translator.language, place=chosen[0]),
                       T_PC_ASK_SAVE_MORE.format(translator.language, folder=own)):
                save = None                         # No: the port's save stays as it is, the rest is installed
        request = pc_port.PortRequest(
            port, Path(self.state.pc_port_game), Path(self.state.pc_port_update),
            pc_port.options_from(settings), xx=Path(xx) if xx else None,
            mh4g=Path(self.state.other_rom_path) if self.state.other_rom_path else None,
            pack=self._pc_pack[1] if self.state.pc_port_hd and self._pc_pack else None, save=save,
            language=translator.language, files=self._pc_files())
        self._start("pc_install", request)

    def _pick_pc_folder(self) -> None:
        folder = choose_folder(self, translator.text(T_PC_FOLDER))
        if folder:
            self.state.pc_port_folder = folder
            self._reload()
