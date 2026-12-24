"""The loop window's drawings (music_loops.py): the song's waveform in its three parts, zoomable, with
the zone, the cursor and the playhead; and the jump up close, at the sample. Texts come from the window."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

GRAB_PX = 8      # how near a line the mouse grabs it
CLICK_PX = 4     # a drag shorter than this is a click
RULER_PX = 16    # the time ruler under the waveform
ZONE_PX = 10     # the zone's band over it
BASE_BLOCK = 64  # the finest level of the outline's pyramid (samples)
# seconds between the ruler's marks, the first leaving ~80 px each
TICKS = (0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300)
LOOP_TINT, ENDING_GREY, ZONE, ZONE_MARGIN = (QColor(70, 130, 220, 55), QColor(128, 128, 128, 150),
                                             QColor(240, 190, 40, 170), QColor(240, 190, 40, 70))
START, END, CURSOR, PLAYHEAD = QColor(40, 170, 70), QColor(210, 50, 50), QColor(60, 120, 230), QColor(230, 160, 20)


def ruler_label(seconds: float, every: float) -> str:
    minutes, rest = divmod(seconds, 60)
    decimals = 0 if every >= 1 else 1 if every >= 0.1 else 2 if every >= 0.01 else 3
    return f"{int(minutes)}:{rest:0{3 + decimals if decimals else 2}.{decimals}f}"


def columns(values, width: int):
    """(minimum, maximum) of `values` in `width` columns (a column narrower than a sample repeats it)."""
    import numpy as np
    if not len(values) or width <= 0:
        return np.zeros(max(width, 0)), np.zeros(max(width, 0))
    edges = np.minimum((np.arange(width) * len(values) / width).astype(int), len(values) - 1)
    return np.minimum.reduceat(values, edges), np.maximum.reduceat(values, edges)


class Wave(QWidget):
    """The song's waveform in its three parts (the intro, the loop between the green and red lines, the ending the
    game never plays, greyed), the zone marked as roughly the loop's (yellow, with its margin), the cursor (blue), the
    playhead (orange) and a time ruler. Dragging a line moves it; dragging elsewhere marks the zone; a click sets the
    cursor; a double-click asks to play from there; the wheel zooms (with Shift, scrolls)."""

    moved = Signal(str, int)        # "start" / "end", the new sample
    grabbed = Signal(str)           # a line is about to be dragged
    zoned = Signal(int, int)        # the zone marked (first, last sample)
    clicked = Signal(int)
    listen_from = Signal(int)
    hovered = Signal(int)
    context = Signal(int, object)   # a right-click: the sample, the global point
    view_changed = Signal()

    def __init__(self, labels: dict[str, str], zoom_step: float, min_view: int):
        super().__init__()
        self.setMinimumHeight(140)
        self.setMouseTracking(True)
        self.labels, self.zoom_step, self.min_view = labels, zoom_step, min_view
        self.mono, self.levels, self.scale = None, [], 1.0
        self.samples, self.rate = 0, 1
        self.view = (0, 1)
        self.points = (0, 0)
        self.zone: tuple[int, int] | None = None
        self.margin = 0
        self.painting: tuple[int, int] | None = None
        self.cursor = 0
        self.playing: int | None = None
        self.dragging: str | None = None
        self.pressed_x = 0.0

    def set_audio(self, mono, rate: int) -> None:
        """`mono` (float) and the pyramid of its outline: per level, (block, minimums, maximums)."""
        import numpy as np
        self.mono, self.samples, self.rate = mono, len(mono), rate
        self.scale = max(float(np.abs(mono).max()) if len(mono) else 0.0, 1.0)
        self.levels = []
        cut = len(mono) // BASE_BLOCK * BASE_BLOCK
        if cut:
            low, high = mono[:cut].reshape(-1, BASE_BLOCK).min(axis=1), mono[:cut].reshape(-1, BASE_BLOCK).max(axis=1)
            block = BASE_BLOCK
            while True:
                self.levels.append((block, low, high))
                if len(low) < 4:
                    break
                even = len(low) // 2 * 2
                low, high = np.minimum(low[:even:2], low[1:even:2]), np.maximum(high[:even:2], high[1:even:2])
                block *= 2
        self.zone = self.painting = None
        self.cursor, self.playing = 0, None
        self.set_view(0, self.samples)

    # -- the view

    def set_view(self, first: float, last: float) -> None:
        length = min(max(last - first, self.min_view), max(self.samples, 1))
        first = min(max(first, 0), max(self.samples - length, 0))
        self.view = (round(first), round(first + length))
        self.update()
        self.view_changed.emit()

    def zoom(self, notches: float, around: int | None = None) -> None:
        """Closer (notches > 0) or farther, keeping `around` (default: the middle) where it is."""
        first, last = self.view
        around = (first + last) // 2 if around is None else around
        factor = self.zoom_step ** notches
        self.set_view(around - (around - first) * factor, around + (last - around) * factor)

    def scroll(self, fraction: float) -> None:
        first, last = self.view
        self.set_view(first + (last - first) * fraction, last + (last - first) * fraction)

    def show_sample(self, sample: int) -> None:
        """Scrolls (keeping the zoom) so that `sample` is in view."""
        first, last = self.view
        if not first <= sample < last:
            self.set_view(sample - (last - first) * 0.1, sample + (last - first) * 0.9)

    def x_of(self, sample: float) -> float:
        first, last = self.view
        return (sample - first) / max(1, last - first) * (self.width() - 1)

    def sample_of(self, x: float) -> int:
        first, last = self.view
        return round(first + min(max(x, 0), self.width() - 1) / max(1, self.width() - 1) * (last - first))

    def outline(self, width: int):
        """(minimum, maximum) per column of the view, from the finest level that is coarse enough."""
        first, last = self.view
        per = (last - first) / max(width, 1)
        usable = [level for level in self.levels if level[0] <= per]
        if not usable:
            return columns(self.mono[first:last], width)
        block, low, high = usable[-1]
        a, b = first // block, max(first // block + 1, -(-last // block))
        return columns(low[a:b], width)[0], columns(high[a:b], width)[1]

    # -- painting

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        width, height = self.width(), self.height() - RULER_PX
        painter.fillRect(self.rect(), self.palette().base())
        if self.mono is None or not self.samples:
            return
        start, end = (round(self.x_of(p)) for p in self.points)
        zone = self.painting or self.zone
        if zone:
            a, b = (round(self.x_of(p)) for p in zone)
            m = round(self.margin / max(1, self.view[1] - self.view[0]) * (width - 1))
            painter.fillRect(a - m, 0, max(1, b - a + 2 * m), ZONE_PX, ZONE_MARGIN)
            painter.fillRect(a, 0, max(1, b - a), ZONE_PX, ZONE)
        body = height - ZONE_PX
        left, right = max(start, 0), min(end, width)
        if right > left:
            painter.fillRect(left, ZONE_PX, right - left, body, LOOP_TINT)
        low, high = self.outline(width)
        middle, half = ZONE_PX + body / 2, body / 2 * 0.92 / self.scale
        painter.setPen(QPen(self.palette().text().color()))
        for x in range(width):
            painter.drawLine(x, round(middle - high[x] * half), x, round(middle - low[x] * half))
        if end < width:
            painter.fillRect(max(end, 0), ZONE_PX, width - max(end, 0), body, ENDING_GREY)
        for x, color in ((start, START), (end, END)):
            if 0 <= x < width:
                painter.setPen(QPen(color, 2))
                painter.drawLine(x, ZONE_PX, x, height)
        painter.setPen(QPen(self.palette().text().color()))
        for key, a, b in (("intro", 0, start), ("loop", start, end), ("ending", end, width)):
            a, b = max(a, 0), min(b, width)
            if b - a > 70:
                painter.drawText(QRect(a + 4, ZONE_PX + 2, b - a - 8, 18), Qt.AlignmentFlag.AlignLeft, self.labels[key])
        self.paint_ruler(painter, width, height)
        x = round(self.x_of(self.cursor))
        if 0 <= x < width:
            painter.setPen(QPen(CURSOR, 1, Qt.PenStyle.DashLine))
            painter.drawLine(x, ZONE_PX, x, height)
        if self.playing is not None:
            x = round(self.x_of(self.playing))
            if 0 <= x < width:
                painter.setPen(QPen(PLAYHEAD, 2))
                painter.drawLine(x, 0, x, height)

    def paint_ruler(self, painter: QPainter, width: int, height: int) -> None:
        first, last = self.view
        seconds = (last - first) / self.rate
        every = next((s for s in TICKS if seconds / s <= width / 80), TICKS[-1])
        tick = int(first / self.rate / every) * every
        painter.setPen(QPen(self.palette().text().color()))
        while tick * self.rate <= last:
            x = round(self.x_of(tick * self.rate))
            if 0 <= x < width:
                painter.drawLine(x, height, x, height + 4)
                painter.drawText(QRect(x - 45, height + 3, 90, RULER_PX - 3), Qt.AlignmentFlag.AlignHCenter,
                                 ruler_label(tick, every))
            tick += every

    # -- the mouse, through press / move / release (tests call these)

    def press(self, x: float) -> None:
        if not self.samples:
            return
        near = sorted((abs(x - self.x_of(p)), name) for name, p in zip(("start", "end"), self.points))
        self.pressed_x = x
        if near[0][0] <= GRAB_PX:
            self.dragging = near[0][1]
            self.grabbed.emit(self.dragging)
        else:
            self.dragging = "zone"
            self.painting = None

    def move(self, x: float) -> None:
        if not self.samples:
            return
        self.hovered.emit(self.sample_of(x))
        if self.dragging in ("start", "end"):
            self.moved.emit(self.dragging, self.sample_of(x))
        elif self.dragging == "zone" and abs(x - self.pressed_x) > CLICK_PX:
            self.painting = tuple(sorted((self.sample_of(self.pressed_x), self.sample_of(x))))
            self.update()

    def release(self, x: float) -> None:
        if self.dragging == "zone":
            zone, self.painting = self.painting, None
            if abs(x - self.pressed_x) > CLICK_PX and zone:
                self.zone = zone
                self.zoned.emit(*zone)
            else:
                self.clicked.emit(self.sample_of(x))
            self.update()
        self.dragging = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.press(event.position().x())
        elif event.button() == Qt.MouseButton.RightButton and self.samples:
            self.context.emit(self.sample_of(event.position().x()), event.globalPosition().toPoint())

    def mouseMoveEvent(self, event) -> None:
        self.move(event.position().x())

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.release(event.position().x())

    def mouseDoubleClickEvent(self, event) -> None:
        if self.samples and event.button() == Qt.MouseButton.LeftButton:
            self.listen_from.emit(self.sample_of(event.position().x()))

    def wheelEvent(self, event) -> None:
        if not self.samples:
            return
        delta = event.angleDelta()
        notches = (delta.y() or delta.x()) / 120
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier or not delta.y():
            self.scroll(-notches * 0.1)
        else:
            self.zoom(notches, self.sample_of(event.position().x()))
        event.accept()


class JumpView(QWidget):
    """The jump up close: what is heard (the loop's last samples, then its first; solid), against the song's own
    audio around the loop's end (red) and around its start (green). Where the solid line follows either one, the
    jump sounds as the song does."""

    def __init__(self, labels: dict[str, str]):
        super().__init__()
        self.setMinimumHeight(120)
        self.labels = labels
        self.mono = None
        self.points = (0, 0)
        self.half = 441

    def traces(self):
        """(heard, around the end, around the start): 2 x half samples each, zeros outside the song."""
        import numpy as np
        start, end, h = *self.points, self.half

        def take(first: int, count: int):
            out = np.zeros(count)
            a, b = max(first, 0), min(first + count, len(self.mono))
            if b > a:
                out[a - first:b - first] = self.mono[a:b]
            return out

        heard = np.concatenate([take(end - h, h), take(start, h)])
        return heard, take(end - h, 2 * h), take(start - h, 2 * h)

    def paintEvent(self, _event) -> None:
        import numpy as np
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.palette().base())
        width, height = self.width(), self.height()
        text = self.palette().text().color()
        if self.mono is None or not self.points[0] < self.points[1]:
            return
        heard, around_end, around_start = self.traces()
        scale = max(float(np.abs(np.concatenate([heard, around_end, around_start])).max()), 1.0)
        middle, half = height / 2, height / 2 * 0.85 / scale
        painter.setPen(QPen(text, 1, Qt.PenStyle.DotLine))
        painter.drawLine(width // 2, 0, width // 2, height)
        for values, pen in ((around_end, QPen(QColor(END.red(), END.green(), END.blue(), 140), 1)),
                            (around_start, QPen(QColor(START.red(), START.green(), START.blue(), 140), 1)),
                            (heard, QPen(text, 2))):
            painter.setPen(pen)
            if len(values) <= 2 * width:
                xs = np.arange(len(values)) * (width - 1) / max(len(values) - 1, 1)
                painter.drawPolyline(QPolygonF([QPointF(x, middle - v * half) for x, v in zip(xs, values)]))
            else:
                low, high = columns(values, width)
                for x in range(width):
                    painter.drawLine(x, round(middle - high[x] * half), x, round(middle - low[x] * half))
        painter.setPen(text)
        painter.drawText(QRect(6, 2, width - 12, 16), Qt.AlignmentFlag.AlignLeft, self.labels["heard"])
        painter.setPen(END)
        painter.drawText(QRect(6, 2, width - 12, 16), Qt.AlignmentFlag.AlignHCenter, self.labels["around_end"])
        painter.setPen(START)
        painter.drawText(QRect(6, 2, width - 12, 16), Qt.AlignmentFlag.AlignRight, self.labels["around_start"])
