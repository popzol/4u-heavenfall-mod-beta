"""The loop window's player (music_loops.py): the song from any place as the game plays it, through the
loop's end back to its start, read by Qt's audio output a little at a time, so the loop can change while it plays
and the playhead follows what is heard."""

from __future__ import annotations

import logging
import threading
from collections import deque

from PySide6.QtCore import QIODevice, QObject, Signal

log = logging.getLogger("music_loops")
FRAME_BYTES = 4      # stereo int16
HISTORY = 512        # chunks remembered to place the playhead
PULL_BYTES = 1 << 20  # what the stream says it has (it never runs dry before its end)


def audio_failed(error) -> bool:
    """Whether a sink's error() is one (Qt 6.12 returns QtAudio.Error, which never equals QAudio.Error.NoError)."""
    return getattr(error, "name", str(error)) != "NoError"


class LoopStream(QIODevice):
    """Stereo int16 `frames` (n x 2) read from `start`: up to the loop's end, then from its start again (the
    ending, after the loop, plays on to the file's end), for `frames` frames at most, or forever. Opened unbuffered
    (MODE): QIODevice's own read-ahead would keep playing an old loop after it changed."""

    MODE = QIODevice.OpenModeFlag.ReadOnly | QIODevice.OpenModeFlag.Unbuffered

    def __init__(self, frames):
        super().__init__()
        self.frames = frames
        self.lock = threading.Lock()
        self.position = 0
        self.loop: tuple[int, int] | None = None
        self.remaining: int | None = None
        self.handed = 0
        self.history: deque[tuple[int, int, int]] = deque(maxlen=HISTORY)   # (frames handed before, source, count)

    def start(self, position: int, loop: tuple[int, int] | None, frames: int | None = None) -> None:
        with self.lock:
            self.position = max(0, min(position, len(self.frames)))
            self.loop = loop if loop and loop[0] < loop[1] else None
            self.remaining = frames
            self.handed = 0
            self.history.clear()

    def set_loop(self, loop: tuple[int, int] | None) -> None:
        with self.lock:
            self.loop = loop if loop and loop[0] < loop[1] else None

    def exhausted(self) -> bool:
        """Nothing more to hand out: the set length is played, or the file's end with no loop to wrap at."""
        with self.lock:
            if self.remaining is not None and self.remaining <= 0:
                return True
            return self.position >= len(self.frames) and not (self.loop and self.position == self.loop[1])

    def isSequential(self) -> bool:
        return True

    def atEnd(self) -> bool:
        return self.exhausted()

    def bytesAvailable(self) -> int:
        return 0 if self.exhausted() else PULL_BYTES + super().bytesAvailable()

    def writeData(self, _data) -> int:
        return -1

    def readData(self, size: int) -> bytes:
        want, parts = size // FRAME_BYTES, []
        with self.lock:
            while want > 0 and (self.remaining is None or self.remaining > 0):
                loop = self.loop
                if loop and self.position == loop[1]:
                    self.position = loop[0]
                limit = loop[1] if loop and self.position < loop[1] else len(self.frames)
                take = min(want, limit - self.position, want if self.remaining is None else self.remaining)
                if take <= 0:
                    break
                parts.append(self.frames[self.position:self.position + take].tobytes())
                self.history.append((self.handed, self.position, take))
                self.handed += take
                self.position += take
                want -= take
                if self.remaining is not None:
                    self.remaining -= take
        return b"".join(parts)

    def source_at(self, heard: int) -> int | None:
        """The song's frame that was the `heard`-th one handed out (None before the first)."""
        with self.lock:
            for handed, source, count in reversed(self.history):
                if handed <= heard:
                    return source + min(heard - handed, count - 1)
        return None


class Player(QObject):
    """Plays a song (float rows in the int16 range) through the default audio output with a LoopStream; `position`
    is the sample being heard. Positions are the song's samples whatever rate the device needs."""

    finished = Signal()
    failed = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self.pcm, self.rate = None, 1
        self.frames, self.play_rate = None, 0
        self.stream: LoopStream | None = None
        self.sink = None
        self.seen: tuple[str, str] | None = None   # the output's last state and error, as logged
        self.volume = 1.0

    def load(self, pcm, rate: int) -> None:
        self.stop()
        self.pcm, self.rate, self.frames, self.play_rate = pcm, rate, None, 0

    def _frames(self, rate: int):
        """The song as stereo int16 frames at `rate` (made once per rate)."""
        import numpy as np
        if self.frames is None or self.play_rate != rate:
            rows = np.asarray(self.pcm, dtype=np.float64)
            if rows.shape[0] == 1:
                rows = np.repeat(rows, 2, axis=0)
            if rate != self.rate:   # listening only: a plain resampling is enough
                at = np.arange(round(rows.shape[1] * rate / self.rate)) * self.rate / rate
                rows = np.stack([np.interp(at, np.arange(rows.shape[1]), row) for row in rows[:2]])
            self.frames = np.ascontiguousarray(np.clip(np.round(rows[:2]), -32768, 32767).astype("<i2").T)
            self.play_rate = rate
        return self.frames

    def _to_play(self, sample: int) -> int:
        return round(sample * self.play_rate / self.rate)

    def play(self, position: int, loop: tuple[int, int] | None, frames: int | None = None) -> bool:
        """From the song's sample `position`, wrapping at `loop`'s end, for `frames` song samples (None: until
        stopped, or the file's end without a loop). False without an audio output."""
        from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices
        self.stop()
        if self.pcm is None:
            return False
        device = QMediaDevices.defaultAudioOutput()
        if device.isNull():
            log.warning("no audio output")
            self.failed.emit("no audio output")
            return False
        fmt = QAudioFormat()
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        fmt.setChannelCount(2)
        fmt.setSampleRate(self.rate)
        if not device.isFormatSupported(fmt):
            fmt.setSampleRate(device.preferredFormat().sampleRate())
        stream = LoopStream(self._frames(fmt.sampleRate()))
        stream.start(self._to_play(position), self._play_loop(loop), None if frames is None else
                     self._to_play(frames))
        stream.open(LoopStream.MODE)
        sink = QAudioSink(device, fmt, self)
        sink.setVolume(self.volume)
        # no stateChanged: Qt 6.12 signals it as QAudio::State, which PySide cannot hand to Python ("Cannot call
        # meta function slot(QAudio::State)"); `poll` reads the state instead
        self.stream, self.sink, self.seen = stream, sink, None
        log.info("playing from %d%s%s on %s at %d Hz", position, f", loop {loop[0]}-{loop[1]}" if loop else "",
                 f", {frames} samples" if frames else "", device.description(), fmt.sampleRate())
        sink.start(stream)
        return True

    def _play_loop(self, loop):
        return (self._to_play(loop[0]), self._to_play(loop[1])) if loop else None

    def poll(self) -> None:
        """To call often while playing (the window's playhead timer): logs the output's changes of state, stops on
        its errors (`failed`), and stops once everything handed out was heard (`finished`)."""
        if self.sink is None:
            return
        state, error = self.sink.state(), self.sink.error()
        if (state.name, error.name) != self.seen:
            self.seen = (state.name, error.name)
            log.debug("audio: %s, %s", state.name, error.name)
        if audio_failed(error):
            log.warning("audio error %s in state %s", error.name, state.name)
            self.stop()
            self.failed.emit(error.name)
            return
        self.check_end()

    def set_loop(self, loop: tuple[int, int] | None) -> None:
        if self.stream is not None:
            self.stream.set_loop(self._play_loop(loop))

    def set_volume(self, volume: float) -> None:
        self.volume = volume
        if self.sink is not None:
            self.sink.setVolume(volume)

    def playing(self) -> bool:
        return self.sink is not None

    def check_end(self) -> None:
        """Stops (and says so) once everything handed out has been heard; Qt's output may not go idle by itself."""
        if self.sink is not None and self.stream is not None and self.stream.exhausted():
            heard = round(self.sink.processedUSecs() / 1e6 * self.play_rate)
            if heard >= self.stream.handed:
                self.stop()
                self.finished.emit()

    def position(self) -> int | None:
        """The song's sample being heard now."""
        if self.sink is None or self.stream is None:
            return None
        heard = self.stream.source_at(round(self.sink.processedUSecs() / 1e6 * self.play_rate))
        return None if heard is None else round(heard * self.rate / self.play_rate)

    def stop(self) -> None:
        sink, self.sink = self.sink, None
        if sink is not None:
            sink.stop()
            sink.deleteLater()
        if self.stream is not None:
            self.stream.close()
            self.stream = None
