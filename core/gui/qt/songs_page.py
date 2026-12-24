"""The Songs page: the player's own songs for the Jukebox and for fights. It lists the
program's library, adds a song from any audio or video file (through the loop window, or without it), renames,
replaces and removes, and copies the songs to the installs after each change. What it does is core/gui/songs.py's.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit, QMessageBox, QProgressBar,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from core.app.edition import edition
from core.gui import songs
from core.gui.i18n import T
from core.gui.qt.install_widgets import button, label
from core.gui.qt.install_workers import Discovery, ask
from core.gui.qt.page import Page
from core.gui.qt.state import AppState
from core.gui.qt.translate import translator
from core.gui.qt.widgets import ButtonRow, Segments, muted
from core.gui.qt.worker import Task
from core.gui.strings import describe_problem
from core.music.audio.media import MEDIA_FILES
from core.music.custom.library import Library
from core.music.custom.names import title_of_file
from core.music.custom.slots import settings, slot_count

TITLE = T("Mis canciones", "My songs")
T_NOTE = T("Canciones tuyas para la caja de música y los combates, de cualquier archivo de audio o vídeo. Hasta "
           "{minutes} minutos cada una; todas se repiten.",
           "Songs of your own for the Jukebox and for fights, from any audio or video file. Up to {minutes} minutes "
           "each; every one loops.")
T_WHERE = T("Cada cambio llega al momento al mod de tu emulador; reinicia el juego para oírlo. En una 3DS no están "
            "disponibles.",
            "Each change reaches the mod in your emulator at once; restart the game to hear it. They are not available "
            "on a 3DS.")
T_WHERE_PORT = T("Cada cambio llega al momento al mod de tu emulador y al port de PC; reinicia el juego para oírlo. En "
                 "una 3DS no están disponibles.",
                 "Each change reaches the mod in your emulator and the PC port at once; restart the game to hear it. "
                 "They are not available on a 3DS.")
T_COUNT = T("{count} de {most} canciones", "{count} of {most} songs")
T_NONE = T("Aún no hay ninguna canción.", "There are no songs yet.")
T_COLUMNS = (T("Canción", "Song"), T("Duración", "Length"), T("En el juego", "In the game"))
T_GONE = T("Falta su archivo: cámbiala o quítala.", "Its file is missing: replace or remove it.")
T_ADD = T("Añadir canción…", "Add song…")
T_RENAME = T("Renombrar…", "Rename…")
T_REPLACE = T("Cambiar…", "Replace…")
T_REMOVE = T("Quitar", "Remove")
T_CANCEL = T("Cancelar", "Cancel")

T_CHOOSE = T("Elige un archivo de audio o vídeo", "Choose an audio or video file")
T_MEDIA = T("Audio y vídeo", "Audio and video")
T_ALL = T("Todos los archivos", "All files")
T_ADD_TITLE = T("Añadir canción", "Add song")
T_REPLACE_TITLE = T("Cambiar canción", "Replace song")
T_RENAME_TITLE = T("Renombrar canción", "Rename song")
T_NAME = T("Título", "Title")
T_SHOWN = T("En el juego: {name}", "In the game: {name}")
T_SHOWN_NUMBER = T("El juego no puede escribir este título: mostrará «Song» y un número.",
                   "The game cannot write this title: it will show \"Song\" and a number.")
T_LOOP = T("Cómo se repite", "How it loops")
T_WAYS = {
    songs.LOOP_WINDOW: T("Elegir el bucle", "Choose the loop"),
    songs.AUTO: T("Automático", "Automatic"),
    songs.WHOLE: T("Canción entera", "Whole song"),
}
T_WAY_DETAILS = {
    songs.LOOP_WINDOW: T("Se abre una ventana para escuchar la canción y marcar dónde se repite.",
                         "A window opens to listen to the song and mark where it repeats."),
    songs.AUTO: T("El programa busca dónde se repite. Si no lo encuentra, se repite la canción entera.",
                  "The program looks for where it repeats. If it finds nothing, the whole song repeats."),
    songs.WHOLE: T("Suena entera y vuelve a empezar, sin el silencio del principio y del final.",
                   "It plays whole and starts again, without the silence at its beginning and end."),
}
T_NEXT = T("Siguiente", "Next")
T_ADD_NOW = T("Añadir", "Add")
T_REPLACE_NOW = T("Cambiar", "Replace")
T_SAVE = T("Guardar", "Save")
T_ASK_REMOVE = T("¿Quitar «{title}»?", "Remove \"{title}\"?")
T_ASK_REMOVE_MORE = T("Las listas de reproducción que la tengan se la saltarán, y los combates que la tengan asignada "
                      "usarán la música del juego.",
                      "Playlists that hold it will skip it, and fights it is assigned to will use the game's music.")

T_STAGES = {
    "read": T("Leyendo {name}…", "Reading {name}…"),
    songs.AUTO: T("Buscando dónde se repite y preparando la canción…",
                  "Looking for where it repeats and making the song…"),
    songs.WHOLE: T("Preparando la canción…", "Making the song…"),
    songs.GIVEN: T("Preparando la canción…", "Making the song…"),
    "copy": T("Copiando las canciones al mod…", "Copying the songs to the mod…"),
}
T_ADDED = T("Añadida «{title}».", "Added \"{title}\".")
T_REPLACED = T("Cambiada «{title}».", "Replaced \"{title}\".")
T_RENAMED = T("Renombrada: «{title}».", "Renamed: \"{title}\".")
T_REMOVED = T("Quitada «{title}».", "Removed \"{title}\".")
T_FELL_BACK = T("No se ha encontrado dónde se repite: se repite la canción entera.",
                "No place where it repeats was found: the whole song repeats.")
T_COPIED = T("Reinicia el juego para oír el cambio.", "Restart the game to hear the change.")
T_TAKEN = T("Canciones que ya tenía el mod, añadidas también a la lista: {count}.",
            "Songs the mod already had, added to the list too: {count}.")
T_NO_JUKEBOX = T("El mod de {folder} no lleva la caja de música: ahí no pueden sonar. Instálalo con ella "
                 "(en las opciones).",
                 "The mod in {folder} has no Jukebox: they cannot play there. Install it with the Jukebox (in the "
                 "options).")
T_NO_INSTALL = T("Llegará al juego cuando instales el mod.", "It will reach the game when you install the mod.")
T_COPY_FAILED = T("No se han podido copiar a {folder}: {reason}. Se intentará de nuevo en el próximo cambio o "
                  "instalación.",
                  "They could not be copied to {folder}: {reason}. It is tried again at the next change or install.")
T_CANCELLING = T("Cancelando…", "Cancelling…")
T_CANCELLED = T("Cancelado: la lista sigue como estaba.", "Cancelled: the list is as it was.")
T_BUSY = T("El programa está haciendo otra cosa: espera a que termine.",
           "The program is doing something else: wait until it finishes.")
T_FAILED = T("Algo ha fallado: {reason}", "Something went wrong: {reason}")

WAIT_MS = 60_000    # what closing the program waits for a song being made

Text = Callable[[str], str]


# ---- dialogs (module functions, so tests can answer them) ------------------------------------------------------------

def choose_media(parent: QWidget) -> str:
    text = translator.text
    path, _ = QFileDialog.getOpenFileName(parent, text(T_CHOOSE), "",
                                          f"{text(T_MEDIA)} ({MEDIA_FILES});;{text(T_ALL)} (*)")
    return path


def tell(parent: QWidget, text: str) -> None:
    """A refusal over the loop window."""
    QMessageBox(QMessageBox.Icon.Warning, translator.text(TITLE), text, QMessageBox.StandardButton.Ok, parent).exec()


class SongDialog(QDialog):
    """A song's title and, for a new or a replaced one (`ways`), how its loop is made."""

    def __init__(self, parent: QWidget | None, heading: T, title: str, font: str, accept: T | None = None):
        super().__init__(parent)
        self.font_name, self.accept_text = font, accept
        self.setWindowTitle(translator.text(heading))
        self.setMinimumWidth(460)
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 20, 22, 18)
        box.setSpacing(8)
        box.addWidget(label(T_NAME))
        self.edit = QLineEdit(title)
        self.edit.selectAll()
        box.addWidget(self.edit)
        self.shown = muted()
        box.addWidget(self.shown)
        self.ways = Segments() if accept is not None else None
        if self.ways is not None:
            box.addSpacing(8)
            box.addWidget(label(T_LOOP))
            self.ways.set_choices([(way, translator.text(T_WAYS[way])) for way in songs.WAYS])
            self.ways.set_value(songs.LOOP_WINDOW)
            self.ways.picked.connect(lambda _way: self._show())
            box.addWidget(self.ways)
        box.addSpacing(10)
        row = QHBoxLayout()
        row.addStretch(1)
        self.cancel_button = button(T_CANCEL)
        self.cancel_button.setAutoDefault(False)
        self.cancel_button.clicked.connect(self.reject)
        self.accept_button = button(T_SAVE, "primary")
        self.accept_button.setDefault(True)
        self.accept_button.clicked.connect(self.accept)
        row.addWidget(self.cancel_button)
        row.addWidget(self.accept_button)
        box.addLayout(row)
        self.edit.textChanged.connect(lambda _text: self._show())
        self._show()

    def answer(self) -> tuple[str, str]:
        """(the title, the way: "" for a rename)."""
        return self.edit.text().strip(), self.ways.value() if self.ways is not None else ""

    def _show(self) -> None:
        title, way = self.answer()
        name = songs.shown_name(title, self.font_name)
        text = translator.text(T_SHOWN_NUMBER) if name is None else T_SHOWN.format(translator.language, name=name)
        self.shown.setText(text if title else "")
        self.accept_button.setEnabled(bool(title))
        if self.ways is not None:
            self.ways.set_detail(translator.text(T_WAY_DETAILS[way]))
            self.accept_button.setText(translator.text(T_NEXT if way == songs.LOOP_WINDOW else self.accept_text))


def ask_song(parent: QWidget, heading: T, title: str, font: str, accept: T | None = None) -> tuple[str, str] | None:
    """(title, way) from a `SongDialog`; None when the player cancels."""
    dialog = SongDialog(parent, heading, title, font, accept)
    try:
        return dialog.answer() if dialog.exec() == QDialog.DialogCode.Accepted else None
    finally:
        dialog.deleteLater()


def clock(seconds: float | None) -> str:
    return "—" if seconds is None else f"{round(seconds) // 60}:{round(seconds) % 60:02d}"


# ---- the page ------------------------------------------------------------

class SongsPage(Page):
    title = TITLE

    def __init__(self, state: AppState, finder: Discovery | None = None, library: Library | None = None):
        super().__init__()
        self.state = state
        self.finder = finder or Discovery()
        self.library = library or Library()
        self.rows: list[songs.Row] = []
        self.readable = True
        self.window_open = None                 # the loop window, while it is open
        self._windows: list = []                # it and the closed ones whose tasks have not ended
        self._task: Task | None = None
        self._cancel = threading.Event()
        self._stage, self._file_name = "", ""
        self._message: tuple[Text, bool] = (lambda _language: "", False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(10)
        layout.addWidget(label(TITLE, "title"))
        layout.addWidget(muted(lambda language: T_NOTE.format(
            language, minutes=f"{settings()['limits']['seconds'] / 60:g}")))
        layout.addWidget(muted(T_WHERE_PORT if "pc_port" in edition().platforms else T_WHERE))
        self.table = QTableWidget(0, len(T_COLUMNS))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setHighlightSections(False)
        for column, mode in enumerate((QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.Stretch)):
            self.table.horizontalHeader().setSectionResizeMode(column, mode)
        self.table.itemSelectionChanged.connect(self._update_buttons)
        layout.addWidget(self.table, 1)
        self.count = muted()
        layout.addWidget(self.count)
        self.add_button = button(T_ADD, "primary")
        self.rename_button, self.replace_button, self.remove_button = (button(text) for text in
                                                                       (T_RENAME, T_REPLACE, T_REMOVE))
        for widget, action in ((self.add_button, self.add), (self.rename_button, self.rename),
                               (self.replace_button, self.replace), (self.remove_button, self.remove)):
            widget.clicked.connect(lambda _=False, action=action: action())
        layout.addWidget(ButtonRow(self.add_button, self.rename_button, self.replace_button, self.remove_button))
        self.working = QWidget()
        row = QHBoxLayout(self.working)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        texts = QVBoxLayout()
        self.stage_label = muted()
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(10)
        texts.addWidget(self.stage_label)
        texts.addWidget(self.bar)
        row.addLayout(texts, 1)
        self.cancel_button = button(T_CANCEL)
        self.cancel_button.clicked.connect(self.cancel)
        row.addWidget(self.cancel_button, 0, Qt.AlignmentFlag.AlignBottom)
        self.working.hide()
        layout.addWidget(self.working)
        self.message = label(lambda _language: "")
        layout.addWidget(self.message)
        layout.addStretch(0)
        state.changed.connect(self._state_changed)
        translator.bind(self, lambda _text: self.refresh(), lambda language: language)

    # -- Page hooks
    def on_shown(self) -> None:
        self.refresh()

    def on_close(self) -> None:
        self._cancel.set()
        if self.window_open is not None:
            self.window_open.close()
        for task in [self._task, *(task for window in self._windows for task in window.tasks)]:
            if task is not None:
                task.wait(WAIT_MS)

    def _state_changed(self, key: str) -> None:
        if key == "busy":
            self._update_buttons()
        elif key == "rom_path":
            self.refresh()          # MH4G shows other characters

    # -- the list
    @property
    def font_name(self) -> str:
        """The font of the player's game: what the names are written in."""
        return songs.font_for(self.state.is_mh4g)

    def refresh(self) -> None:
        """The library read again and shown, the song selected kept."""
        language, chosen = translator.language, self.selected()
        try:
            self.rows, problem = songs.listing(self.library, self.font_name), None
        except songs.Refused as refused:
            self.rows, problem = [], refused
        self.readable = problem is None
        self.table.blockSignals(True)
        self.table.setHorizontalHeaderLabels([text(language) for text in T_COLUMNS])
        self.table.setRowCount(len(self.rows))
        for index, row in enumerate(self.rows):
            for column, text in enumerate((row.song.title, clock(row.seconds), row.shown)):
                item = QTableWidgetItem(text)
                item.setToolTip(T_GONE(language) if row.seconds is None else row.song.title if column == 0 else "")
                if column == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(index, column, item)
        self.table.clearSelection()
        self.table.blockSignals(False)
        if chosen is not None:
            self.select(chosen.song.slot)
        self.table.setVisible(bool(self.rows))
        if problem is not None:
            self.count.setText(problem.text(language))
        elif self.rows:
            self.count.setText(T_COUNT.format(language, count=len(self.rows), most=slot_count()))
        else:
            self.count.setText(T_NONE(language))
        self._show_message()
        self._show_stage()
        self._update_buttons()

    def selected(self) -> songs.Row | None:
        marked = self.table.selectionModel().selectedRows()
        return self.rows[marked[0].row()] if marked and marked[0].row() < len(self.rows) else None

    def select(self, slot: int) -> None:
        for index, row in enumerate(self.rows):
            if row.song.slot == slot:
                self.table.selectRow(index)

    def _update_buttons(self) -> None:
        idle = self.readable and not self.state.busy
        self.add_button.setEnabled(idle)
        for widget in (self.rename_button, self.replace_button, self.remove_button):
            widget.setVisible(bool(self.rows))
            widget.setEnabled(idle and self.selected() is not None)

    # -- messages and progress
    def say(self, text: Text, error: bool = False) -> None:
        self._message = text, error
        self._show_message()

    def _show_message(self) -> None:
        text, error = self._message
        self.message.setProperty("role", "error" if error else "muted")
        self.message.setStyleSheet("color: #d9534f;" if error else "")
        self.message.setText(text(translator.language))

    def _on_stage(self, name: str) -> None:
        self._stage = name
        self.bar.setRange(0, 0)                         # busy, until the file says how long it is
        self.cancel_button.setVisible(name != "copy")   # (the library has changed by then)
        self.cancel_button.setEnabled(not self._cancel.is_set())
        self._show_stage()

    def _show_stage(self) -> None:
        text = T_CANCELLING if self._cancel.is_set() and self._stage not in ("", "copy") else T_STAGES.get(self._stage)
        shown = text.format(translator.language, name=self._file_name) if text else ""
        self.stage_label.setText(shown)
        if self.window_open is not None and self.state.busy and shown:
            self.window_open.set_busy(shown)

    def _on_progress(self, done: int, total: int) -> None:
        self.bar.setRange(0, total)
        self.bar.setValue(done)

    def cancel(self) -> None:
        """Stop before the library changes: a reading ends at once, a song being made once it is finished."""
        self._cancel.set()
        self.cancel_button.setEnabled(False)
        self._show_stage()

    # -- the actions
    def add(self) -> None:
        try:
            songs.check_room(self.library)
        except songs.Refused as refused:
            self.say(refused.text, error=True)
            return
        self._from_file(None)

    def replace(self) -> None:
        if (row := self.selected()) is not None:
            self._from_file(row)

    def _from_file(self, row: songs.Row | None) -> None:
        """A song from a file the player chooses: a new one, or another one in `row`'s place."""
        path = choose_media(self)
        if not path:
            return
        path = Path(path)
        answer = ask_song(self, T_ADD_TITLE if row is None else T_REPLACE_TITLE,
                          title_of_file(path) if row is None else row.song.title, self.font_name,
                          T_ADD_NOW if row is None else T_REPLACE_NOW)
        if answer is None:
            return
        title, way = answer
        slot = None if row is None else row.song.slot
        if way == songs.LOOP_WINDOW:
            self._open_window(path, title, slot)
            return

        def work(report, cancelled) -> Callable[[], songs.Change]:
            report.stage("read")
            pcm, rate = songs.read(path, report.progress, cancelled)
            report.stage(way)
            return self._keep(songs.make(pcm, rate, way), title, path, slot)

        self._run(work, T_ADDED if slot is None else T_REPLACED, path.name)

    def _keep(self, made, title: str, path: Path, slot: int | None) -> Callable[[], songs.Change]:
        """What puts the finished song into the library."""
        return lambda: songs.keep(self.library, made, title, path.name, slot)

    def rename(self) -> None:
        if (row := self.selected()) is None:
            return
        answer = ask_song(self, T_RENAME_TITLE, row.song.title, self.font_name)
        if answer is not None and answer[0] != row.song.title:
            self._run(lambda report, cancelled: lambda: songs.rename(self.library, row.song.slot, answer[0]),
                      T_RENAMED)

    def remove(self) -> None:
        if (row := self.selected()) is None:
            return
        question = T_ASK_REMOVE.format(translator.language, title=row.song.title)
        if ask(self, question, translator.text(T_ASK_REMOVE_MORE)):
            self._run(lambda report, cancelled: lambda: songs.remove(self.library, row.song.slot), T_REMOVED)

    # -- the loop window
    def _open_window(self, path: Path, title: str, slot: int | None) -> None:
        from core.gui.qt import music_loops
        music_loops.use_language(translator.language)
        window = music_loops.MusicLoops(self.window(), songs.read_limit())
        window.setWindowModality(Qt.WindowModality.WindowModal)
        self.window_open = window
        self._windows.append(window)
        window.chosen.connect(lambda pcm, rate, loop: self._loop_chosen(window, pcm, rate, loop, title, path, slot))
        window.unread.connect(lambda: self._window_unread(window))
        window.closing.connect(self._window_closing)
        window.released.connect(lambda: self._window_released(window))
        self._show_window(window)
        window.open_file(path)

    @staticmethod
    def _show_window(window) -> None:
        window.show()

    def _loop_chosen(self, window, pcm, rate: int, loop: tuple[int, int], title: str, path: Path,
                     slot: int | None) -> None:
        def work(report, cancelled) -> Callable[[], songs.Change]:
            report.stage(songs.GIVEN)
            return self._keep(songs.make(pcm, rate, songs.GIVEN, loop), title, path, slot)

        if not self._run(work, T_ADDED if slot is None else T_REPLACED, path.name):
            tell(window, translator.text(T_BUSY))

    def _window_unread(self, window) -> None:
        window.close()
        self.say(songs.Refused("read").text, error=True)

    def _window_closing(self) -> None:
        self.window_open = None
        self.cancel()

    def _window_released(self, window) -> None:
        if window in self._windows:
            self._windows.remove(window)
            window.deleteLater()

    # -- one change at a time
    def _run(self, work: Callable, done_text: T, file_name: str = "") -> bool:
        """In a worker: `work(report, cancelled)`, which gives the change to make; unless the player cancelled, the
        installs' songs the library lacks, the change (it answers a songs.Change) and the songs into the installs. False
        when the program is doing something else."""
        if not self.state.claim():
            return False
        self._cancel = threading.Event()
        cancelled = self._cancel.is_set
        library, finder = self.library, self.finder
        target, port = self.state.target, self.state.pc_port_folder

        def guarded(report):
            try:
                make_change = work(report, cancelled)
                if cancelled():
                    return None
                report.stage("copy")
                places = songs.installs(target, port, finder.emulators())
                taken = songs.take_in(library, places)
                change = make_change()
            except songs.Refused as refused:
                return refused
            except songs.Cancelled:
                return None
            change.taken = taken
            return songs.copy_everywhere(change, library, places)

        self._file_name = file_name
        self.say(lambda _language: "")
        self._on_stage("")
        self.working.show()
        task = self._task = Task(guarded, self)
        task.stage.connect(self._on_stage)
        task.progress.connect(self._on_progress)
        task.done.connect(lambda result: self._finished(result, done_text))
        task.failed.connect(self._crashed)
        task.start()
        return True

    def _end(self) -> None:
        task, self._task = self._task, None
        if task is not None:
            task.wait()
            task.function = None        # (it holds the song's samples)
            task.deleteLater()
        self._stage = ""
        self.working.hide()
        if self.window_open is not None:
            self.window_open.set_busy(None)
        self.state.release()

    def _crashed(self, details: str) -> None:
        self._end()
        reason = details.strip().splitlines()[-1]
        self._refuse(lambda language: T_FAILED.format(language, reason=reason))
        self.refresh()

    def _refuse(self, text: Text) -> None:
        """Why nothing was added: over the loop window, which stays open to set another loop, else on the page."""
        if self.window_open is not None:
            tell(self.window_open, text(translator.language))
        else:
            self.say(text, error=True)

    def _finished(self, result: songs.Change | songs.Refused | None, done_text: T) -> None:
        self._end()
        if isinstance(result, songs.Refused):
            self._refuse(result.text)
        elif result is None:
            self.say(T_CANCELLED)
        else:
            if self.window_open is not None:
                self.window_open.close()
            self.say(lambda language: change_text(result, done_text, language), error=bool(result.failures))
        self.refresh()
        if isinstance(result, songs.Change):
            self.select(result.song.slot)


def change_text(change: songs.Change, done: T, language: str) -> str:
    """What to say after a change: the change, the loop that was not found, the songs that joined the list, and what
    became of the copies."""
    lines = [done.format(language, title=change.song.title)]
    if change.fell_back:
        lines.append(T_FELL_BACK(language))
    if change.taken:
        lines.append(T_TAKEN.format(language, count=change.taken))
    lines += [T_COPY_FAILED.format(language, folder=folder, reason=describe_problem(reason, language))
              for folder, reason in change.failures]
    lines += [T_NO_JUKEBOX.format(language, folder=folder) for folder in change.silent]
    if not change.failures and (not change.silent or change.copied > len(change.silent)):
        lines.append((T_COPIED if change.copied else T_NO_INSTALL)(language))
    return "\n".join(lines)
