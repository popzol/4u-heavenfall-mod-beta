"""A song of the player's, from decoded audio to the `.mca` a slot of the game plays (the
C twin). `make_song` and `auto_loop` run as C where the native library is there and
in Python (numpy) elsewhere, with the same bytes. Limits and the level are the caller's; the loop search's tuning is
core/music/audio/loops.py's."""

from __future__ import annotations

import math
import struct
from array import array
from dataclasses import dataclass

from core.music.audio import loops
from core.music.audio.madp import (CHANNEL_INFO_SIZE, FRAME_SAMPLES, INTERLEAVE, RATE, SEEK_OFFSET, VERSION,
                                   build_madp, encode_madp)
from core.native import kernels

WHOLE, AUTO, GIVEN = MODES = "whole", "auto", "given"
FULL_SCALE = 32768      # 0 dBFS
PEAK = 32767            # the loudest sample a gain may give
FINE = 4096             # a sample is kept in 1 / FINE until its level is known
# hf_song_tuning's fields (core/native/src/hf_song.h), in its order: loops.tuning()'s sections and names.
TUNING = {"suggest": ("window_s", "hop_s", "coarse_s", "max_frames", "mel_bands", "low_hz", "high_hz",
                      "chroma_high_hz", "chroma_weight", "min_loop_s", "smooth_s", "repeat_similarity",
                      "min_repeat_s", "same_lag_s", "count"),
          "refine": ("radius_s", "segment_s", "block_s", "match_residual", "hold_s", "gap_s", "local_s",
                     "silence_floor")}


class SongError(ValueError):
    """Audio no song can be made of; `reason` is one of REASONS."""
    REASONS = {"silent": "the audio is silent",
               "long": "the song is too long: at most {most:g} s are allowed, up to the loop's end",
               "short": "the loop is too short: at least {least:g} s are needed",
               "loop": "the loop is outside the audio"}

    def __init__(self, reason: str, max_seconds: float = 0, min_loop_seconds: float = 0):
        super().__init__(self.REASONS[reason].format(most=max_seconds, least=min_loop_seconds))
        self.reason = reason


@dataclass(frozen=True)
class Song:
    """A finished song and what was done to make it."""
    data: bytes                     # the .mca
    loop_start: int                 # the file's loop, in its own samples
    loop_end: int
    source_loop: tuple[int, int]    # the same loop in the source's samples
    gain: float                     # what the source's samples were multiplied by
    fell_back: bool                 # "auto" found no loop: the whole song is the loop


def _rows(pcm):
    """`pcm` (one row, or channels x samples, in the int16 range) as one or two int16 rows."""
    import numpy as np
    x = np.asarray(pcm)
    x = x[None] if x.ndim == 1 else x
    if x.ndim != 2 or len(x) not in (1, 2):
        raise ValueError("only mono or stereo audio")
    return x if x.dtype == np.int16 else np.clip(np.round(x), -32768, 32767).astype(np.int16)


def _tuning() -> array:
    values = loops.tuning()
    return array("d", [values[section][name] for section, names in TUNING.items() for name in names])


def auto_loop(pcm, rate: int, *, min_loop_seconds: float) -> tuple[int, int] | None:
    """The loop the program chooses, (start, end) in source samples, or None. The rule: the first suggestion of
    `loops.suggest`, in its own order (the longest repeat first), that is a repeat, the song playing on after the
    loop's end as it does after its start, at least `min_loop_seconds` long. The places that only sound alike are for
    a person to judge. The loop's start need not be a multiple of 14: make_song puts up to 13 samples of silence before
    the song, which leaves the loop as it was found."""
    x = _rows(pcm)
    found = kernels.song_loop(_interleaved(x), len(x), rate, min_loop_seconds, _tuning()) if _native() else None
    return found[0] if found is not None else _auto_loop(x, rate, min_loop_seconds)


def _auto_loop(x, rate: int, min_loop_seconds: float) -> tuple[int, int] | None:
    for candidate in loops.suggest(x, rate):
        if candidate.kind == loops.REPEAT and candidate.end - candidate.start >= min_loop_seconds * rate:
            return candidate.start, candidate.end
    return None


def sounding(x) -> tuple[int, int]:
    """(first, end) of int16 rows without the silence at both ends: from the first to the last sample, of any
    channel, whose square is over the tuning's silence_floor times the song's mean square."""
    import numpy as np
    squares = x.astype(np.int64) ** 2
    floor = loops.tuning()["refine"]["silence_floor"] * float(int(squares.sum()))
    loud = np.flatnonzero((squares * float(x.size) > floor).any(axis=0))
    if not len(loud):
        raise SongError("silent")
    return int(loud[0]), int(loud[-1]) + 1


def make_song(pcm, rate: int, mode: str, loop: tuple[int, int] | None = None, *, level: float, max_seconds: float,
              min_loop_seconds: float) -> Song:
    """The song's `.mca`: stereo, RATE, looped, with a seek table. `pcm`: one or two rows in the int16 range.

    `mode`: WHOLE, the whole song is the loop, without the silence at its ends; AUTO, `auto_loop`'s, or the whole song
    when there is none (Song.fell_back); GIVEN, `loop`, (start, end) in source samples. `level`: dBFS RMS of what
    plays, both channels together; a song whose peak would pass full scale stays under it. SongError: silent, over
    `max_seconds`, a loop under `min_loop_seconds` or outside the audio."""
    if mode not in MODES or (mode == GIVEN) != (loop is not None):
        raise ValueError(f"mode {mode!r} with the loop {loop}")
    x = _rows(pcm)
    loop = (0, 0) if loop is None else (int(loop[0]), int(loop[1]))
    if _native():
        made = kernels.song_make(_interleaved(x), len(x), rate, MODES.index(mode), loop,
                                 array("d", (level, max_seconds, min_loop_seconds)), _tuning())
        if isinstance(made, int):       # the same answer as the twin's, whose loop search takes minutes
            raise SongError(kernels.SONG_REFUSALS[made], max_seconds, min_loop_seconds)
        song = Song(*made) if made is not None else None
    else:
        song = None
    if song is None:
        song = _make_song(x, rate, mode, loop, level, max_seconds, min_loop_seconds)
    faults = check_song(song.data)
    if faults:
        raise RuntimeError(f"the song made is not one the game takes: {'; '.join(faults)}")
    return song


def _native() -> bool:
    return kernels.native.available()


def _interleaved(x) -> bytes:
    return x.T.tobytes()        # row after row in memory: channel after channel of each sample


def _make_song(x, rate: int, mode: str, loop: tuple[int, int], level: float, max_seconds: float,
               min_loop_seconds: float) -> Song:
    import numpy as np

    from core.music.custom.resample import CHUNK, plan, play
    fell_back = False
    if mode == AUTO:
        found = _auto_loop(x, rate, min_loop_seconds)
        fell_back = found is None
        loop = found or loop
    whole = mode == WHOLE or fell_back
    start, end = sounding(x) if whole else loop
    if not 0 <= start < end <= x.shape[1]:
        raise SongError("loop")
    if end - start < min_loop_seconds * rate:
        raise SongError("short", max_seconds, min_loop_seconds)
    p = plan(rate, start, end, whole)
    if p.out_end > max_seconds * RATE:
        raise SongError("long", max_seconds, min_loop_seconds)
    fine = np.zeros((len(x), p.samples), np.int32)
    energy, peak, at = 0, 0.0, p.pad
    for rows in play(x, p):
        fine[:, at:at + rows.shape[1]] = np.rint(rows * FINE)
        peak = max(peak, float(np.abs(rows).max()))
        energy += int((np.rint(rows[:, :max(p.out_end - at, 0)]).astype(np.int64) ** 2).sum())
        at += rows.shape[1]
    if not energy:
        raise SongError("silent")
    target = float(round(FULL_SCALE * 10 ** (level / 20)))
    gain = min(target / math.sqrt(float(energy) / float((p.out_end - p.pad) * len(x))), PEAK / peak)
    out = np.empty(fine.shape, np.int16)
    for at in range(0, p.samples, CHUNK):
        out[:, at:at + CHUNK] = np.clip(np.rint(fine[:, at:at + CHUNK] * (gain / FINE)), -PEAK - 1, PEAK)
    song = encode_madp(out if len(out) == 2 else [out[0], out[0]], RATE, p.out_start, p.out_end)
    return Song(build_madp(song), p.out_start, p.out_end, (start, end), gain, fell_back)


# What check_song looks at, in the order of the C's bits (hf_song_check).
FAULTS = ("not a MADP file", f"not MADP version {VERSION}", "not stereo", f"not interleaved by {INTERLEAVE:#x} bytes",
          f"not at {RATE} Hz", "a loop outside the song", "a loop start that is not a multiple of 14",
          "data past the end of the file", "less data than its samples need", "an odd header or seek table")


def check_song(data: bytes) -> list[str]:
    """What keeps a file from being a slot's song, [] for a good one: the list the game's code checks too before a
    slot's first play (custom_songs.c file_right; custom_songs.md, "Guards")."""
    if len(data) < SEEK_OFFSET or data[:4] != b"MADP":
        return [FAULTS[0]]
    version, = struct.unpack_from("<H", data, 4)
    interleave, samples, rate, loop_start, loop_end, header, size = struct.unpack_from("<H6I", data, 0x0A)
    seek, offset = struct.unpack_from("<2I", data, 0x28)
    needed = -(-samples // (INTERLEAVE // 8 * FRAME_SAMPLES)) * INTERLEAVE * 2
    bad = (False, version != VERSION, data[8] != 2, interleave != INTERLEAVE, rate != RATE,
           not loop_start < loop_end <= samples, loop_start % FRAME_SAMPLES != 0, offset + size > len(data),
           size < needed, header != SEEK_OFFSET + 2 * CHANNEL_INFO_SIZE or offset < header + 20 * seek)
    return [text for text, wrong in zip(FAULTS, bad) if wrong]
