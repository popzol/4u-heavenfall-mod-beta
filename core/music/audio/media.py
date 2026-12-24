"""Any audio or video file (.mp4, .m4a, .mp3, .ogg, .flac, .wav...) as samples, through the FFmpeg that PySide6's
QtMultimedia ships. Needs numpy and PySide6."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from core.music.audio.wav import read_wav

TIMEOUT_MS = 10 * 60 * 1000   # a decoder that never finishes
STOP_CHECK_MS = 100           # how often a reading asks whether to stop
# The files a window offers to open (a file dialog's patterns); any other file FFmpeg reads is read too
MEDIA_FILES = "*.mp4 *.m4a *.mp3 *.wav *.ogg *.oga *.opus *.flac *.aac *.webm *.mkv *.mov *.avi"


class ReadingStopped(Exception):
    """The caller's `stopped` ended a reading."""


def _samples(buffer):
    """One QAudioBuffer as float rows in the int16 range."""
    import numpy as np
    from PySide6.QtMultimedia import QAudioFormat
    fmt = buffer.format()
    kind, channels = fmt.sampleFormat(), fmt.channelCount()
    raw = bytes(buffer.constData())
    if kind == QAudioFormat.SampleFormat.Int16:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64)
    elif kind == QAudioFormat.SampleFormat.Int32:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 65536
    elif kind == QAudioFormat.SampleFormat.Float:
        x = np.frombuffer(raw, dtype="<f4").astype(np.float64) * 32768
    elif kind == QAudioFormat.SampleFormat.UInt8:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128) * 256
    else:
        raise ValueError(f"unknown sample format {kind}")
    return x[:len(x) // channels * channels].reshape(-1, channels).T, fmt.sampleRate()


def decode_media(path: Path, *, max_seconds: float | None = None, progress: Callable[[int, int], None] | None = None,
                 stopped: Callable[[], bool] | None = None):
    """(samples as float rows in the int16 range, rate) of any file FFmpeg reads: its first audio stream, in its
    own rate; mono stays one row, more than two channels keep the first two (front left and right). `max_seconds`:
    what comes after is not read. `progress(done, total)`, in milliseconds, where the file tells its length.
    `stopped()`: true ends the reading with ReadingStopped."""
    import numpy as np
    from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer, QUrl
    from PySide6.QtMultimedia import QAudioDecoder
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path}: no such file")
    QCoreApplication.instance() or QCoreApplication([])   # the decoder needs one; a window has made it already
    decoder, loop = QAudioDecoder(), QEventLoop()
    parts, failure, done, rate, count = [], [], [], [0], [0]

    def ready():
        if done:
            return
        rows, rate[0] = _samples(decoder.read())
        parts.append(rows[:2])
        count[0] += rows.shape[1]
        if progress is not None and decoder.duration() > 0:
            total = decoder.duration() if max_seconds is None else min(decoder.duration(), round(max_seconds * 1000))
            progress(min(count[0] * 1000 // rate[0], total), total)
        if max_seconds is not None and count[0] >= max_seconds * rate[0]:
            stop()

    def stop(error: str | None = None):
        if error is not None:
            failure.append(error)
        done.append(True)
        loop.quit()

    decoder.bufferReady.connect(ready)
    decoder.finished.connect(stop)
    decoder.error.connect(lambda _error: stop(decoder.errorString()))
    decoder.setSource(QUrl.fromLocalFile(str(path.resolve())))
    decoder.start()
    timer = QTimer(singleShot=True, interval=TIMEOUT_MS)
    timer.timeout.connect(lambda: stop("the decoder did not finish"))
    timer.start()
    check = QTimer(interval=STOP_CHECK_MS)
    if stopped is not None:
        check.timeout.connect(lambda: stopped() and stop())
        check.start()
    if not done:   # it may finish or fail before the loop runs
        loop.exec()
    timer.stop()
    check.stop()
    decoder.stop()
    if stopped is not None and stopped():
        raise ReadingStopped(str(path))
    if failure:
        raise ValueError(f"{path}: {failure[0] or 'cannot be decoded'}")
    if not parts:
        raise ValueError(f"{path}: no audio")
    return _first(np.concatenate(parts, axis=1), rate[0], max_seconds), rate[0]


def _first(pcm, rate: int, seconds: float | None):
    return pcm if seconds is None else pcm[:, :round(seconds * rate)]


def read_audio(path: Path, *, max_seconds: float | None = None, progress: Callable[[int, int], None] | None = None,
               stopped: Callable[[], bool] | None = None):
    """(samples, rate, loop or None) of any audio file: a WAV through read_wav (its `smpl` loop kept), else (or
    a WAV read_wav does not know) through decode_media, whose keywords these are."""
    path = Path(path)
    if path.suffix.lower() == ".wav":
        try:
            pcm, rate, loop = read_wav(path)
            pcm = _first(pcm, rate, max_seconds)
            return pcm, rate, loop if loop and loop[1] <= pcm.shape[1] else None
        except ValueError:
            pass
    pcm, rate = decode_media(path, max_seconds=max_seconds, progress=progress, stopped=stopped)
    return pcm, rate, None
