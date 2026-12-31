"""Install page widget helpers and `ProgressPanel` (split from `install_page.py`)."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget,
)

from core.gui.i18n import T
from core.gui.qt.translate import translator
from core.gui.qt.worker import ProgressDriver
from core.gui.qt.install_texts import (
    STAGE_NAMES,
    T_LOG,
)

def card(title: T | None = None) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 14, 18, 14)
    layout.setSpacing(8)
    if title is not None:
        heading = QLabel()
        heading.setProperty("role", "subtitle")
        translator.bind(heading, heading.setText, title)
        layout.addWidget(heading)
    return frame, layout


def label(text: T | Callable[[str], str], role: str | None = None) -> QLabel:
    widget = QLabel()
    widget.setWordWrap(True)
    widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    if role:
        widget.setProperty("role", role)
    translator.bind(widget, widget.setText, text)
    return widget


class RowTitle(QLabel):
    """A file row's title beside its state: one line where the row has room for it, wrapped where it has not."""

    def __init__(self, text: T | Callable[[str], str]):
        super().__init__()
        self.setWordWrap(True)
        translator.bind(self, self.setText, text)

    def sizeHint(self) -> QSize:
        self.ensurePolished()
        metrics = self.fontMetrics()
        return QSize(metrics.horizontalAdvance(self.text()) + 2, metrics.height())


def fitting(combo: QComboBox) -> QComboBox:
    """`combo` as wide as its row lets it, however long its items (a folder's path): its longest item set its least
    width and widened the whole page past the window (B513). Its open list still shows every item whole. (The size
    policy, not the combo's own size adjustment, which builds each list's view up front: the window's start counts
    its widgets.)"""
    combo.setSizePolicy(QSizePolicy.Policy.Ignored, combo.sizePolicy().verticalPolicy())
    combo.setMinimumWidth(160)
    return combo


def button(text: T, role: str | None = None) -> QPushButton:
    widget = QPushButton()
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    if role:
        widget.setProperty("role", role)
    translator.bind(widget, widget.setText, text)
    return widget


class ProgressPanel(QWidget):
    """A progress bar, the stage text and (optionally) a collapsible log; driven by an `InstallJob`'s signals."""

    def __init__(self, with_log: bool = True, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(10)
        layout.addWidget(self.bar)
        self.driver = ProgressDriver(self.bar, parent=self)
        self.stage_name = ""
        self.stage_labels: dict[str, T] = {}        # a run's own words for its stages (the PC port's), over STAGE_NAMES
        self.stage_label = QLabel()
        self.stage_label.setProperty("role", "muted")
        layout.addWidget(self.stage_label)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.message)
        self._message_text: Callable[[str], str] = lambda _lang: ""
        self.log_toggle = button(T_LOG)
        self.log_toggle.setCheckable(True)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(140)
        self.log_view.setVisible(False)
        self.log_toggle.toggled.connect(self.log_view.setVisible)
        self.with_log = with_log
        if with_log:
            layout.addWidget(self.log_toggle, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addWidget(self.log_view)
        else:
            self.log_toggle.hide()
        self.reset()
        self.bar.hide()                     # nothing has run yet: no empty bar, no empty log (shown by `begin`)
        self.log_toggle.hide()
        translator.bind(self, lambda _s: self._show_stage(), lambda lang: lang)

    def reset(self) -> None:
        self.bar.setValue(0)
        self.stage_name = ""
        self._message_text = lambda _lang: ""
        self.log_view.clear()
        self._show_stage()
        self.message.setText("")

    def begin(self) -> None:
        self.reset()
        self.bar.show()
        self.log_toggle.setVisible(self.with_log)
        self.driver.start()

    def on_stage(self, name: str) -> None:
        self.stage_name = name
        self.driver.push_stage(name)
        self.log_view.appendPlainText(name)
        self._show_stage()

    def on_progress(self, done: int, total: int) -> None:
        self.driver.set_fraction(done, total)

    def show_message(self, text: Callable[[str], str], error: bool = False) -> None:
        self._message_text = text
        self.message.setProperty("role", "error" if error else "muted")
        self.message.setStyleSheet("color: #d9534f;" if error else "")
        self.message.setText(text(translator.language))

    def stop(self) -> None:
        self.driver.timer.stop()
        self.bar.setValue(0)

    def _show_stage(self) -> None:
        name = self.stage_labels.get(self.stage_name) or STAGE_NAMES.get(self.stage_name)
        self.stage_label.setText(name(translator.language) if name else self.stage_name)
        self.message.setText(self._message_text(translator.language))
