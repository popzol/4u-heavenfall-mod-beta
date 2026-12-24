"""The loop window: the player's audio or video file, where its loop starts and ends. The Songs page opens it on the
file chosen and takes the loop from `chosen`.

A game song has three parts: an intro, the loop and an ending the game never reaches. Play the song from anywhere (a
click sets the cursor, Space plays and pauses, a double-click plays from there; playing wraps from the loop's end to
its start, as the game does); mark the loop by ear (S and E while it plays), or drag over the waveform to mark roughly
where the loop is and pick a suggestion found there; fine-tune the points (the boxes, steps down to one sample, the
fit buttons, the green and red lines, the jump up close). The wheel zooms the waveform; Ctrl+Z undoes a change of the
points; F1 lists the keys. The texts are in the language `use_language` names. Needs numpy."""

from __future__ import annotations

import logging
import math
import threading
import time
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QFontDatabase, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout, QHeaderView,
                               QLabel, QMainWindow, QMenu, QMessageBox, QPushButton, QScrollBar, QSlider, QSpinBox,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from core.app.edition import edition
from core.app.i18n import T
from core.gui.qt.music_loops_player import Player
from core.gui.qt.music_loops_views import JumpView, Wave
from core.gui.qt.widgets import SwitchRow
from core.gui.qt.worker import Task
from core.music.audio.loops import MATCH, REPEAT, Candidate, refine, seam, suggest, tuning
from core.music.audio.media import ReadingStopped, read_audio

FILE = "file"   # a candidate: the WAV's own loop
TICK_MS = 30    # the playhead's refresh

log = logging.getLogger("music_loops")
_language: list[str | None] = [None]
TEXT = {
    "title": T(es="Bucle de la canción", en="Song loop"),
    "reading": T(es="Leyendo {name} y buscando dónde se repite…", en="Reading {name}, looking for where it repeats…"),
    "loaded": T(es="{name}: {length}, {rate} Hz", en="{name}: {length}, {rate} Hz"),
    "failed": T(es="Error: {error}", en="Error: {error}"),
    "failed_title": T(es="Algo ha fallado", en="Something went wrong"),
    "wave_hint": T(es="Clic: cursor · doble clic: reproducir desde ahí · arrastrar: marcar más o menos dónde está el "
                      "bucle · líneas verde y roja: moverlas · rueda: acercar (Mayús+rueda: desplazar) · clic derecho: "
                      "más · F1: teclas",
                   en="Click: cursor · double-click: play from there · drag: mark roughly where the loop is · green "
                      "and red lines: move them · wheel: zoom (Shift+wheel: scroll) · right-click: more · F1: keys"),
    "intro": T(es="Introducción", en="Intro"),
    "loop": T(es="Bucle", en="Loop"),
    "ending": T(es="Final (no suena en el juego)", en="Ending (not played in the game)"),
    "play": T(es="▶ Reproducir", en="▶ Play"),
    "pause": T(es="⏸ Pausa", en="⏸ Pause"),
    "stop": T(es="⏹", en="⏹"),
    "play_tip": T(es="Desde el cursor (Espacio)", en="From the cursor (Space)"),
    "wrap": T(es="Al acabar el bucle, volver a su inicio (como en el juego)",
              en="At the loop's end, go back to its start (as in the game)"),
    "volume": T(es="Volumen", en="Volume"),
    "view_all": T(es="Ver toda", en="Whole song"),
    "time": T(es="{now} / {total}", en="{now} / {total}"),
    "zone": T(es="Zona del bucle, más o menos:", en="Where the loop is, roughly:"),
    "zone_to": T(es="a", en="to"),
    "margin": T(es="margen ±", en="margin ±"),
    "search_zone": T(es="Buscar en la zona", en="Search the zone"),
    "whole_song": T(es="Buscar en toda la canción", en="Search the whole song"),
    "searching": T(es="Buscando el bucle…", en="Looking for the loop…"),
    "list_song": T(es="Sugerencias en toda la canción", en="Suggestions over the whole song"),
    "list_zone": T(es="Sugerencias con el bucle empezando hacia {start} y acabando hacia {end} (±{margin} s)",
                   en="Suggestions with the loop starting near {start} and ending near {end} (±{margin} s)"),
    "list_none": T(es="Ninguna sugerencia ahí: amplía el margen, mueve la zona o pon los puntos a mano",
                   en="No suggestion there: widen the margin, move the zone or set the points by hand"),
    "kind": T(es="Tipo", en="Kind"),
    "start": T(es="Empieza el bucle", en="Loop starts"),
    "end": T(es="Acaba el bucle", en="Loop ends"),
    "starts": T(es="Empieza", en="Starts"),
    "ends": T(es="Acaba", en="Ends"),
    "length": T(es="Bucle", en="Loop"),
    "held": T(es="Se repite", en="Repeats for"),
    "similarity": T(es="Parecido", en="Alike"),
    "seam": T(es="Salto (dB)", en="Jump (dB)"),
    REPEAT: T(es="se repite", en="repeats"),
    MATCH: T(es="parecido", en="alike"),
    FILE: T(es="del archivo", en="from the file"),
    "here_start": T(es="Aquí (S)", en="Here (S)"),
    "here_end": T(es="Aquí (E)", en="Here (E)"),
    "here_tip": T(es="En lo que suena ahora (o en el cursor)", en="Where it is playing now (or at the cursor)"),
    "refine_start": T(es="Ajustar", en="Fit"),
    "refine_end": T(es="Ajustar", en="Fit"),
    "refine_tip": T(es="Mueve este punto a donde la canción suena como en el otro (lo de antes o lo de después)",
                    en="Moves this point to where the song sounds as it does at the other (before or after)"),
    "step": T(es="Paso:", en="Step:"),
    "one_sample": T(es="1 muestra", en="1 sample"),
    "jump": T(es="Salto: {db:.1f} dB ({verdict})", en="Jump: {db:.1f} dB ({verdict})"),
    "clean": T(es="la misma música", en="the same music"),
    "close": T(es="parecida", en="similar"),
    "different": T(es="distinta", en="different"),
    "jump_view": T(es="El salto de cerca", en="The jump up close"),
    "heard": T(es="lo que se oye", en="what is heard"),
    "around_end": T(es="la canción al acabar el bucle", en="the song at the loop's end"),
    "around_start": T(es="la canción al empezar el bucle", en="the song at the loop's start"),
    "listen_jump": T(es="Escuchar el salto (J)", en="Listen to the jump (J)"),
    "seconds": T(es=" s a cada lado", en=" s each side"),
    "listen_game": T(es="Como en el juego (G)", en="As in the game (G)"),
    "listen_game_tip": T(es="Desde el principio, y el bucle una y otra vez",
                         en="From the beginning, the loop over and over"),
    "cursor": T(es="Ratón: {time}", en="Mouse: {time}"),
    "no_output": T(es="No hay salida de audio", en="No audio output"),
    "audio_error": T(es="Error de audio: {error}", en="Audio error: {error}"),
    "save": T(es="Usar este bucle (Ctrl+S)", en="Use this loop (Ctrl+S)"),
    "bad_points": T(es="El bucle tiene que empezar antes de acabar", en="The loop must start before it ends"),
    "undone": T(es="Deshecho: bucle {start}–{end}", en="Undone: loop {start}–{end}"),
    "menu_play": T(es="Reproducir desde aquí", en="Play from here"),
    "menu_cursor": T(es="Poner el cursor aquí", en="Put the cursor here"),
    "menu_start": T(es="El bucle empieza aquí", en="The loop starts here"),
    "menu_end": T(es="El bucle acaba aquí", en="The loop ends here"),
    "menu_zoom": T(es="Acercar aquí", en="Zoom in here"),
    "help": T(es="Ayuda", en="Help"),
    "keys": T(es="Teclas (F1)", en="Keys (F1)"),
    "keys_text": T(es="Espacio: reproducir / pausa desde el cursor\nEsc: parar\nS / E: el bucle empieza / acaba en lo "
                      "que suena (o en el cursor)\nJ: escuchar el salto\nG: como en el juego\n← / →: mover el cursor "
                      "{seek} s (Mayús: {far} s)\nInicio: cursor al principio\nCtrl+Z: deshacer un cambio del bucle\n"
                      "Ctrl+rueda o Ctrl++ / Ctrl+-: acercar / alejar · Ctrl+0: ver toda",
                   en="Space: play / pause from the cursor\nEsc: stop\nS / E: the loop starts / ends where it plays "
                      "(or at the cursor)\nJ: listen to the jump\nG: as in the game\n← / →: move the cursor {seek} s "
                      "(Shift: {far} s)\nHome: cursor to the beginning\nCtrl+Z: undo a change of the loop\nCtrl+wheel "
                      "or Ctrl++ / Ctrl+-: zoom in / out · Ctrl+0: whole song"),
}


def use_language(code: str) -> None:
    """The language of the windows opened from now on (default: the edition's tools language)."""
    _language[0] = code


def say(texts: dict[str, T], key: str, **values) -> str:
    language = _language[0] or edition().tools_language
    return texts[key].format(language, **values) if values else texts[key](language)


def tr(key: str, **values) -> str:
    return say(TEXT, key, **values)


def clock(seconds: float) -> str:
    """1:23.456"""
    minutes, rest = divmod(max(0.0, seconds), 60)
    return f"{int(minutes)}:{rest:06.3f}"


class MusicLoops(QMainWindow):
    """`read_limit`: how many seconds of a file are read (None: all of it)."""

    chosen = Signal(object, int, object)    # the loop to use: the song's samples, their rate, (start, end)
    unread = Signal()                       # the file could not be read
    closing = Signal()
    released = Signal()                     # closed, and its last task ended

    def __init__(self, parent: QWidget | None = None, read_limit: float | None = None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle(tr("title"))
        self.resize(self.screen().availableSize().boundedTo(QSize(1200, 900)))
        self.read_limit = read_limit
        self.closed = threading.Event()     # read by the tasks: a closed window's reading stops
        self.pcm, self.rate, self.mono, self.name, self.source = None, 0, None, "", None
        self.candidates: list[Candidate] = []
        self.own_loop: Candidate | None = None   # a WAV's own loop, always listed first
        self.start = self.end = 0
        self.history: list[tuple[int, int]] = []   # earlier points, for undo
        self.tasks: list[Task] = []
        self.preview = tuning()["preview"]
        self.player = Player(self)
        self.player.finished.connect(self.playback_ended)
        self.player.failed.connect(lambda error: self.statusBar().showMessage(tr("audio_error", error=error)))

        self.file_label = QLabel()
        self.wave = Wave({key: tr(key) for key in ("intro", "loop", "ending")}, self.preview["zoom_step"],
                         self.preview["min_view_samples"])
        self.wave.moved.connect(self.drag)
        self.wave.grabbed.connect(lambda _name: self.remember())
        self.wave.zoned.connect(self.zone_marked)
        self.wave.clicked.connect(self.set_cursor)
        self.wave.listen_from.connect(self.play_from)
        self.wave.hovered.connect(lambda sample: self.mouse_label.setText(
            tr("cursor", time=clock(sample / max(1, self.rate)))))
        self.wave.context.connect(self.wave_menu)
        self.wave.view_changed.connect(self.view_changed)
        self.scrollbar = QScrollBar(Qt.Orientation.Horizontal)
        self.scrollbar.valueChanged.connect(self.scrolled)
        hint = QLabel(tr("wave_hint"))
        hint.setWordWrap(True)

        transport = QHBoxLayout()
        self.play_button = QPushButton(tr("play"))
        self.play_button.setToolTip(tr("play_tip"))
        self.play_button.clicked.connect(self.toggle_play)
        self.stop_button = QPushButton(tr("stop"))
        self.stop_button.setFixedWidth(36)
        self.stop_button.setProperty("role", "narrow")
        self.stop_button.clicked.connect(self.stop)
        self.time_label = QLabel()
        self.time_label.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.wrap_box = SwitchRow()
        self.wrap_box.setText(tr("wrap"))
        self.wrap_box.setChecked(True)
        self.wrap_box.toggled.connect(lambda _on: self.player.set_loop(self.play_loop()))
        self.volume = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=100)
        self.volume.setFixedWidth(110)
        self.volume.valueChanged.connect(lambda value: self.player.set_volume(value / 100))
        self.all_button = QPushButton(tr("view_all"))
        self.all_button.clicked.connect(lambda: self.wave.set_view(0, self.wave.samples))
        for widget in (self.play_button, self.stop_button, self.time_label):
            transport.addWidget(widget)
        transport.addWidget(self.wrap_box, 1)
        for widget in (QLabel(tr("volume")), self.volume, self.all_button):
            transport.addWidget(widget)

        zone_row = QHBoxLayout()
        self.zone_boxes = {}
        zone_row.addWidget(QLabel(tr("zone")))
        for name in ("from", "to"):
            box = QDoubleSpinBox(decimals=1, singleStep=0.5, suffix=" s")
            self.zone_boxes[name] = box
            if name == "to":
                zone_row.addWidget(QLabel(tr("zone_to")))
            zone_row.addWidget(box)
        zone_row.addWidget(QLabel(tr("margin")))
        self.margin_box = QDoubleSpinBox(decimals=1, singleStep=0.5, suffix=" s", minimum=0.5,
                                         maximum=self.preview["max_zone_margin_s"],
                                         value=self.preview["zone_margin_s"])
        self.margin_box.valueChanged.connect(self.margin_changed)
        zone_row.addWidget(self.margin_box)
        self.zone_button = QPushButton(tr("search_zone"))
        self.zone_button.clicked.connect(lambda: self.search(self.zone()))
        self.song_button = QPushButton(tr("whole_song"))
        self.song_button.clicked.connect(lambda: self.search(None))
        zone_row.addWidget(self.zone_button)
        zone_row.addWidget(self.song_button)
        zone_row.addStretch(1)

        self.list_label = QLabel()
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([tr(k) for k in ("kind", "starts", "ends", "length", "held",
                                                              "similarity", "seam")])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self.pick)

        points = QGridLayout()
        self.boxes, self.refine_buttons = {}, {}
        for row, name in enumerate(("start", "end")):
            box = QDoubleSpinBox(decimals=3, singleStep=0.01, suffix=" s")
            box.valueChanged.connect(lambda value, name=name: self.typed(name, value))
            box.editingFinished.connect(self.remember)
            self.boxes[name] = box
            points.addWidget(QLabel(tr(name)), row, 0)
            points.addWidget(box, row, 1)
            for column, (sign, label) in enumerate(((-1, "−"), (1, "+"))):
                nudge = QPushButton(label)
                nudge.setFixedWidth(28)
                nudge.setProperty("role", "narrow")
                nudge.clicked.connect(lambda _=False, name=name, sign=sign: self.nudge(name, sign))
                points.addWidget(nudge, row, 2 + column)
            fit = QPushButton(tr("refine_" + name))
            fit.setToolTip(tr("refine_tip"))
            fit.clicked.connect(lambda _=False, name=name: self.refine_point(name))
            self.refine_buttons[name] = fit
            points.addWidget(fit, row, 4)
            here = QPushButton(tr("here_" + name))
            here.setToolTip(tr("here_tip"))
            here.clicked.connect(lambda _=False, name=name: self.mark(name))
            points.addWidget(here, row, 5)
        self.step_box = QComboBox()
        for ms in self.preview["nudge_ms"]:
            self.step_box.addItem(tr("one_sample") if ms == 0 else f"{ms} ms", ms)
        self.step_box.setCurrentIndex(self.preview["nudge_default"])
        points.addWidget(QLabel(tr("step")), 2, 0)
        points.addWidget(self.step_box, 2, 1)
        self.seam_label = QLabel()
        points.addWidget(self.seam_label, 3, 0, 1, 6)
        self.jump_button = QPushButton(tr("listen_jump"))
        self.jump_button.clicked.connect(self.listen_jump)
        self.seconds = QSpinBox(minimum=self.preview["min_seconds"], maximum=self.preview["max_seconds"],
                                value=self.preview["seconds"], suffix=tr("seconds"))
        self.game_button = QPushButton(tr("listen_game"))
        self.game_button.setToolTip(tr("listen_game_tip"))
        self.game_button.clicked.connect(self.listen_game)
        points.addWidget(self.jump_button, 4, 0, 1, 2)
        points.addWidget(self.seconds, 4, 2, 1, 3)
        points.addWidget(self.game_button, 4, 5)

        self.jump_view = JumpView({key: tr(key) for key in ("heard", "around_end", "around_start")})
        self.jump_size = QComboBox()
        for ms in self.preview["jump_ms"]:
            self.jump_size.addItem(f"±{ms} ms" if ms < 1000 else f"±{ms // 1000} s", ms)
        self.jump_size.setCurrentIndex(self.preview["jump_default"])
        self.jump_size.currentIndexChanged.connect(self.jump_size_changed)
        jump_box = QVBoxLayout()
        jump_top = QHBoxLayout()
        jump_top.addWidget(QLabel(tr("jump_view")))
        jump_top.addStretch(1)
        jump_top.addWidget(self.jump_size)
        jump_box.addLayout(jump_top)
        jump_box.addWidget(self.jump_view, 1)
        middle = QHBoxLayout()
        middle.addLayout(points)
        middle.addLayout(jump_box, 1)

        self.save_row = QHBoxLayout()
        self.save_row.addStretch(1)
        self.save_button = QPushButton(tr("save"))
        self.save_button.setProperty("role", "primary")
        self.save_button.clicked.connect(self.ask_save)
        self.save_row.addWidget(self.save_button)

        self.top_row = QHBoxLayout()
        self.top_row.addWidget(self.file_label, 1)
        layout = QVBoxLayout()
        layout.addLayout(self.top_row)
        layout.addWidget(self.wave, 3)
        layout.addWidget(self.scrollbar)
        layout.addWidget(hint)
        layout.addLayout(transport)
        layout.addLayout(zone_row)
        layout.addWidget(self.list_label)
        layout.addWidget(self.table, 2)
        layout.addLayout(middle, 2)
        layout.addLayout(self.save_row)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)
        self.mouse_label = QLabel()
        self.statusBar().addPermanentWidget(self.mouse_label)

        self.help_menu = self.menuBar().addMenu(tr("help"))
        keys = QAction(tr("keys"), self)
        keys.triggered.connect(self.show_keys)
        self.help_menu.addAction(keys)
        seek, far = self.preview["seek_s"], self.preview["seek_far_s"]
        for sequence, slot in (("Space", self.toggle_play), ("Esc", self.stop), ("S", lambda: self.mark("start")),
                               ("E", lambda: self.mark("end")), ("J", self.listen_jump), ("G", self.listen_game),
                               ("Left", lambda: self.move_cursor(-seek)), ("Right", lambda: self.move_cursor(seek)),
                               ("Shift+Left", lambda: self.move_cursor(-far)),
                               ("Shift+Right", lambda: self.move_cursor(far)), ("Home", lambda: self.set_cursor(0)),
                               ("Ctrl+Z", self.undo), ("Ctrl+S", self.ask_save),
                               ("Ctrl+0", lambda: self.wave.set_view(0, self.wave.samples)),
                               ("Ctrl++", lambda: self.wave.zoom(1)), ("Ctrl+=", lambda: self.wave.zoom(1)),
                               ("Ctrl+-", lambda: self.wave.zoom(-1)), ("F1", self.show_keys)):
            QShortcut(QKeySequence(sequence), self, activated=slot)

        self.timer = QTimer(self, interval=TICK_MS)
        self.timer.timeout.connect(self.tick)
        self.set_enabled(False)

    # -- tasks and errors

    def set_enabled(self, on: bool) -> None:
        for widget in (*self.boxes.values(), *self.refine_buttons.values(), *self.zone_boxes.values(),
                       self.margin_box, self.zone_button, self.song_button, self.jump_button, self.game_button,
                       self.play_button, self.stop_button, self.save_button, self.table):
            widget.setEnabled(on)

    def run(self, name: str, work, done, status: str, failed=None) -> Task:
        """`work()` off the main thread, then `done(result)` on it; timed and logged, a failure shown (or given to
        `failed`, its traceback). In a closed window neither: the last task to end sends `released`."""
        began = time.perf_counter()

        def finished(result) -> None:
            if self._ended(task):
                return
            log.info("%s done in %.2f s", name, time.perf_counter() - began)
            done(result)

        def failed_(error: str) -> None:
            if self._ended(task):
                return
            log.error("%s failed after %.2f s:\n%s", name, time.perf_counter() - began, error)
            self.set_enabled(self.pcm is not None)
            if failed is not None:
                failed(error)
            else:
                self.show_error(error.strip().splitlines()[-1], error)

        task = Task(lambda _report: work(), self)
        task.done.connect(finished)
        task.failed.connect(failed_)
        self.tasks.append(task)
        self.statusBar().showMessage(status)
        log.info("%s started", name)
        task.start()
        return task

    def _ended(self, task: Task) -> bool:
        """A task is over; True in a closed window, which does nothing with it."""
        self.tasks.remove(task)
        if self.closed.is_set() and not self.tasks:
            self.released.emit()
        return self.closed.is_set()

    def show_error(self, summary: str, details: str) -> None:
        self.statusBar().showMessage(tr("failed", error=summary))
        box = QMessageBox(QMessageBox.Icon.Critical, tr("failed_title"), tr("failed", error=summary),
                          QMessageBox.StandardButton.Ok, self)
        box.setDetailedText(details)
        box.open()

    def set_busy(self, status: str | None) -> None:
        """While the page makes the song: the points stay as they are and `status` is shown. None: done."""
        self.stop()
        self.set_enabled(status is None)
        self.statusBar().showMessage(status or "")

    def show_keys(self) -> None:
        QMessageBox(QMessageBox.Icon.Information, tr("keys"), tr("keys_text", seek=self.preview["seek_s"],
                                                                 far=self.preview["seek_far_s"]),
                    QMessageBox.StandardButton.Ok, self).open()

    # -- loading

    def open_file(self, path: Path) -> Task:
        """Reads `path` and its suggestions off the main thread; the window shows them when both are ready."""
        self.stop()
        self.set_enabled(False)
        log.info("opening %s (%s bytes)", path, path.stat().st_size if path.is_file() else "no such file")

        def work():
            began = time.perf_counter()
            pcm, rate, loop = read_audio(path, max_seconds=self.read_limit, stopped=self.closed.is_set)
            pcm = pcm[:2]
            log.info("read in %.2f s: %s%s", time.perf_counter() - began, self.source_text(pcm, rate),
                     f"; the file's loop {loop[0]}-{loop[1]}" if loop else "")
            if self.closed.is_set():
                raise ReadingStopped(str(path))
            found = self.find(pcm, rate, None)
            own = Candidate(loop[0], loop[1], FILE, math.nan, 0.0, seam(pcm, rate, *loop)) if loop else None
            return pcm, rate, found, own

        self.source = path
        return self.run("opening " + path.name, work,
                        lambda result: self.set_audio(*result[:3], name=path.name, own=result[3]),
                        tr("reading", name=path.name), self.reading_failed)

    def reading_failed(self, _error: str) -> None:
        self.unread.emit()

    @staticmethod
    def source_text(pcm, rate: int) -> str:
        """What was read, for the log."""
        return f"{pcm.shape[0]} ch, {rate} Hz, {pcm.shape[-1]} samples"

    @staticmethod
    def find(pcm, rate: int, zone: tuple[int, int, int] | None) -> list[Candidate]:
        """The suggestions (off the main thread), logged."""
        began = time.perf_counter()
        found = suggest(pcm, rate, zone=zone)
        where = (f"in the zone {clock(zone[0] / rate)}-{clock(zone[1] / rate)} ±{zone[2] / rate:.1f} s" if zone
                 else "over the whole song")
        log.info("%d suggestions %s in %.2f s", len(found), where, time.perf_counter() - began)
        for c in found:
            log.info("  %s: %d-%d (%s-%s, loop %s), alike %.2f, repeats %.1f s, jump %.1f dB", c.kind, c.start,
                     c.end, clock(c.start / rate), clock(c.end / rate), clock((c.end - c.start) / rate),
                     c.similarity, c.repeat, c.seam)
        return found

    def set_audio(self, pcm, rate: int, candidates: list[Candidate], name: str, own: Candidate | None = None) -> None:
        import numpy as np
        self.stop()
        self.pcm, self.rate, self.name = np.asarray(pcm), rate, name
        if self.pcm.ndim == 1:
            self.pcm = self.pcm[None]
        self.mono = self.pcm.mean(axis=0).astype(np.float32)
        self.own_loop = own
        self.file_label.setText(name)
        self.player.load(self.pcm, rate)
        self.wave.set_audio(self.mono, rate)
        self.jump_view.mono = self.mono
        self.jump_size_changed()
        seconds = self.pcm.shape[1] / rate
        for box in (*self.boxes.values(), *self.zone_boxes.values()):
            box.blockSignals(True)
            box.setRange(0, seconds)
            box.blockSignals(False)
        self.set_enabled(True)
        self.start = self.end = 0
        self.history.clear()
        self.show_candidates(candidates, None)
        self.history.clear()
        self.update_time()
        self.statusBar().showMessage(tr("loaded", name=name, length=clock(seconds), rate=rate))

    def show_candidates(self, candidates: list[Candidate], zone: tuple[int, int, int] | None) -> None:
        """Lists `candidates` (found over the whole song, or in `zone`) and picks the first."""
        rate = self.rate
        self.candidates = ([self.own_loop] if self.own_loop else []) + list(candidates)
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.candidates))
        for row, c in enumerate(self.candidates):
            cells = (tr(c.kind), clock(c.start / rate), clock(c.end / rate), clock((c.end - c.start) / rate),
                     f"{c.repeat:.1f} s" if c.kind != FILE else "", "" if math.isnan(c.similarity) else
                     f"{c.similarity * 100:.0f} %", f"{c.seam:.1f}")
            for column, text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(text))
        self.table.blockSignals(False)
        if not self.candidates:
            self.list_label.setText(tr("list_none"))
            if not self.start < self.end:
                self.set_points(0, self.pcm.shape[1])
            return
        self.list_label.setText(tr("list_zone", start=clock(zone[0] / rate), end=clock(zone[1] / rate),
                                   margin=f"{zone[2] / rate:g}") if zone else tr("list_song"))
        self.table.selectRow(0)
        self.pick()

    # -- the zone

    def zone(self) -> tuple[int, int, int] | None:
        """(rough loop start, rough loop end, margin) in samples, from the zone's boxes."""
        first, last = (round(self.zone_boxes[name].value() * self.rate) for name in ("from", "to"))
        if last <= first:
            return None
        return first, last, round(self.margin_box.value() * self.rate)

    def zone_marked(self, first: int, last: int) -> None:
        """The zone dragged on the waveform: into the boxes, and the loop looked for there."""
        for name, value in (("from", first), ("to", last)):
            self.zone_boxes[name].blockSignals(True)
            self.zone_boxes[name].setValue(value / self.rate)
            self.zone_boxes[name].blockSignals(False)
        self.search(self.zone())

    def margin_changed(self, seconds: float) -> None:
        self.wave.margin = round(seconds * self.rate)
        self.wave.update()

    def search(self, zone: tuple[int, int, int] | None) -> Task | None:
        """Looks for the loop in `zone` (None: over the whole song) off the main thread."""
        if self.pcm is None:
            return None
        self.wave.zone = zone[:2] if zone else None
        self.wave.margin = zone[2] if zone else 0
        self.wave.update()
        pcm, rate = self.pcm, self.rate
        self.zone_button.setEnabled(False)
        self.song_button.setEnabled(False)

        def done(found) -> None:
            self.zone_button.setEnabled(True)
            self.song_button.setEnabled(True)
            self.remember()
            self.show_candidates(found, zone)

        name = (f"search {clock(zone[0] / rate)}-{clock(zone[1] / rate)} ±{zone[2] / rate:.1f} s" if zone
                else "search the whole song")
        return self.run(name, lambda: self.find(pcm, rate, zone), done, tr("searching"))

    # -- the waveform's view

    def view_changed(self) -> None:
        first, last = self.wave.view
        self.scrollbar.blockSignals(True)
        self.scrollbar.setRange(0, max(0, self.wave.samples - (last - first)))
        self.scrollbar.setPageStep(max(1, last - first))
        self.scrollbar.setSingleStep(max(1, (last - first) // 20))
        self.scrollbar.setValue(first)
        self.scrollbar.blockSignals(False)

    def scrolled(self, value: int) -> None:
        first, last = self.wave.view
        self.wave.set_view(value, value + last - first)

    def wave_menu(self, sample: int, point) -> None:
        menu = QMenu(self)
        for key, slot in (("menu_play", lambda: self.play_from(sample)),
                          ("menu_cursor", lambda: self.set_cursor(sample)),
                          ("menu_start", lambda: self.set_point("start", sample)),
                          ("menu_end", lambda: self.set_point("end", sample)),
                          ("menu_zoom", lambda: self.wave.zoom(3, sample)),
                          ("view_all", lambda: self.wave.set_view(0, self.wave.samples))):
            menu.addAction(tr(key)).triggered.connect(slot)
        menu.popup(point)

    # -- the points

    def points(self) -> tuple[int, int]:
        return self.start, self.end

    def remember(self) -> None:
        """Keeps the points as they are, for undo."""
        if self.pcm is not None and (not self.history or self.history[-1] != self.points()):
            self.history.append(self.points())
            del self.history[:-self.preview["undo"]]

    def undo(self) -> None:
        while self.history and self.history[-1] == self.points():
            self.history.pop()
        if self.history:
            self.set_points(*self.history.pop())
            log.info("undone: loop %d-%d", self.start, self.end)
            self.statusBar().showMessage(tr("undone", start=clock(self.start / self.rate),
                                            end=clock(self.end / self.rate)))

    def set_points(self, start: int, end: int) -> None:
        total = self.pcm.shape[1]
        self.start, self.end = min(max(0, start), total), min(max(0, end), total)
        for name, value in (("start", self.start), ("end", self.end)):
            self.boxes[name].blockSignals(True)
            self.boxes[name].setValue(value / self.rate)
            self.boxes[name].blockSignals(False)
        self.wave.points = self.jump_view.points = (self.start, self.end)
        self.wave.update()
        self.jump_view.update()
        self.player.set_loop(self.play_loop())
        if self.start < self.end:
            db = seam(self.mono, self.rate, self.start, self.end)
            verdict = ("clean" if db <= self.preview["same_db"] else "close" if db <= self.preview["alike_db"]
                       else "different")
            self.seam_label.setText(tr("jump", db=db, verdict=tr(verdict)))
        else:
            self.seam_label.setText(tr("bad_points"))

    def set_point(self, name: str, sample: int) -> None:
        """One point by an action (remembered for undo)."""
        self.remember()
        self.set_points(*((sample, self.end) if name == "start" else (self.start, sample)))
        log.info("the loop %s at %d (%s)", "starts" if name == "start" else "ends", sample,
                 clock(sample / self.rate))

    def pick(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if rows and self.pcm is not None:
            c = self.candidates[rows[0].row()]
            log.info("picked suggestion %d: %s %d-%d", rows[0].row() + 1, c.kind, c.start, c.end)
            self.remember()
            self.set_points(c.start, c.end)

    def typed(self, name: str, seconds: float) -> None:
        sample = round(seconds * self.rate)
        self.set_points(*((sample, self.end) if name == "start" else (self.start, sample)))

    def drag(self, name: str, sample: int) -> None:
        self.set_points(*((sample, self.end) if name == "start" else (self.start, sample)))

    def nudge(self, name: str, sign: int) -> None:
        ms = self.step_box.currentData()
        step = (1 if ms == 0 else round(ms / 1000 * self.rate)) * sign
        self.remember()
        self.set_points(*((self.start + step, self.end) if name == "start" else (self.start, self.end + step)))

    def refine_point(self, name: str) -> None:
        """Moves the loop's start or end to where the song sounds as it does at the other point."""
        if self.start < self.end:
            before = self.points()
            self.remember()
            self.set_points(*refine(self.mono, self.rate, self.start, self.end, move=name))
            log.info("fitted the %s: %d-%d -> %d-%d; %s", name, *before, self.start, self.end,
                     self.seam_label.text())

    def mark(self, name: str) -> None:
        """The loop starts (ends) where it is playing now, or at the cursor."""
        if self.pcm is not None:
            self.set_point(name, self.here())

    def jump_size_changed(self) -> None:
        self.jump_view.half = max(1, round(self.jump_size.currentData() / 1000 * max(self.rate, 1)))
        self.jump_view.update()

    # -- listening

    def here(self) -> int:
        """Where it is playing now, or the cursor."""
        playing = self.player.position() if self.player.playing() else None
        return self.wave.cursor if playing is None else playing

    def play_loop(self) -> tuple[int, int] | None:
        return (self.start, self.end) if self.wrap_box.isChecked() and self.start < self.end else None

    def play_from(self, sample: int, frames: int | None = None, loop: tuple[int, int] | None = None) -> None:
        """Plays from `sample` (wrapping at the loop when asked), for `frames` samples or until stopped."""
        if self.pcm is None:
            return
        self.wave.cursor = sample
        if self.player.play(sample, loop or self.play_loop(), frames):
            self.play_button.setText(tr("pause"))
            self.timer.start()
        else:
            self.statusBar().showMessage(tr("no_output"))

    def toggle_play(self) -> None:
        if self.player.playing():
            position = self.player.position()
            self.stop()
            if position is not None:
                self.wave.cursor = position
                self.wave.update()
                self.update_time()
        elif self.pcm is not None:
            self.play_from(self.wave.cursor)

    def set_cursor(self, sample: int) -> None:
        """The cursor at `sample`; playing goes on from there."""
        if self.pcm is None:
            return
        sample = min(max(0, sample), self.pcm.shape[1] - 1)
        if self.player.playing():
            self.play_from(sample)
        else:
            self.wave.cursor = sample
            self.wave.show_sample(sample)
            self.wave.update()
            self.update_time()

    def move_cursor(self, seconds: float) -> None:
        if self.pcm is not None:
            self.set_cursor(self.here() + round(seconds * self.rate))

    def listen_jump(self) -> None:
        """What the game plays around the jump: the seconds before the loop's end, then as many from its start."""
        if self.pcm is not None and self.start < self.end:
            n = min(round(self.seconds.value() * self.rate), self.end - self.start)
            self.play_from(self.end - n, frames=2 * n, loop=(self.start, self.end))

    def listen_game(self) -> None:
        """As the game plays it: the intro, then the loop over and over."""
        if self.pcm is not None and self.start < self.end:
            self.play_from(0, loop=(self.start, self.end))

    def tick(self) -> None:
        self.player.poll()
        position = self.player.position() if self.player.playing() else None
        self.wave.playing = position
        if position is not None:
            self.wave.show_sample(position)
        self.wave.update()
        self.update_time(position)

    def update_time(self, position: int | None = None) -> None:
        if self.pcm is None:
            return
        now = self.wave.cursor if position is None else position
        self.time_label.setText(tr("time", now=clock(now / self.rate), total=clock(self.pcm.shape[1] / self.rate)))

    def playback_ended(self) -> None:
        self.timer.stop()
        self.wave.playing = None
        self.wave.update()
        self.play_button.setText(tr("play"))

    def stop(self) -> None:
        self.player.stop()
        self.playback_ended()

    # -- saving

    def ask_save(self) -> None:
        """Hand the loop over (`chosen`)."""
        if self.pcm is None or not self.save_button.isEnabled():
            return
        if self.start >= self.end:
            self.statusBar().showMessage(tr("bad_points"))
            return
        self.chosen.emit(self.pcm, self.rate, (self.start, self.end))

    def closeEvent(self, event) -> None:
        self.stop()
        if not self.closed.is_set():
            self.closed.set()
            self.closing.emit()
            if not self.tasks:
                self.released.emit()
        super().closeEvent(event)
