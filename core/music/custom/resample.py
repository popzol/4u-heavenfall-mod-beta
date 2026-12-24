"""A song's samples at the game's rate, read as they are played: the resampler of core/music/custom/make.py, the exact
twin of core/native/src/song_resample.c. A windowed sinc over the
source's own samples, a few seconds at a time, so its memory does not grow with the song. Every value is made of
additions, products, quotients and square roots in the C's order (no library sine), hence the same bits: the filter in
doubles, its sums in single precision (about 140 dB under full scale). Needs numpy."""

from __future__ import annotations

import math
from dataclasses import dataclass

from core.music.audio.madp import FRAME_SAMPLES, LOOP_TAIL, RATE

# The filter, part of both twins (core/native/src/hf_song.h).
ZEROS = 32          # the sinc's zero crossings on each side
PHASES = 512        # places between two source samples with coefficients of their own; between them, a line
BETA = 9.0          # the Kaiser window's: what lies past the cut is about 90 dB down
PASS = 0.95         # the cut, of the lower rate's half
LANES = 8           # sums that run side by side, joined at the end
CHUNK = 1 << 14     # samples made at once (memory)


@dataclass(frozen=True)
class Plan:
    """What part of the source is played and where it lands. Positions `end` exclusive."""
    first: int       # source: the song's first sample
    start: int       # source: the loop
    end: int
    wraps: bool      # the whole song as the loop: before its first sample comes its last one
    pad: int         # song: samples of silence before the first, so that the loop starts on a frame
    out_start: int   # song: the loop
    out_end: int

    @property
    def body(self) -> int:
        return self.end - self.start

    @property
    def out_body(self) -> int:
        return self.out_end - self.out_start

    @property
    def samples(self) -> int:
        """The file's: LOOP_TAIL more after the loop's end, the ones that follow it (the loop's first)."""
        return self.out_end + LOOP_TAIL


def plan(rate: int, start: int, end: int, whole: bool) -> Plan:
    """The loop [start, end) of a source at `rate`, its length made a whole number of samples at RATE. `whole`: nothing
    before the start is kept."""
    body = end - start
    out_body = (2 * body * RATE + rate) // (2 * rate)
    if whole:
        return Plan(start, start, end, True, 0, 0, out_body)
    out_start = (2 * start * out_body + body) // (2 * body)
    pad = -out_start % FRAME_SAMPLES
    return Plan(0, start, end, False, pad, pad + out_start, pad + out_start + out_body)


def _sinc(x):
    """sin(pi x) / (pi x) for x >= 0."""
    import numpy as np
    turns = np.rint(x)
    r = (x - turns) * math.pi
    s = r * r
    p = np.ones_like(x)
    for k in range(22, 0, -2):
        p = 1.0 - s / float(k * (k + 1)) * p
    sine = np.where(turns % 2 == 1, -(r * p), r * p)
    return np.where(x == 0, 1.0, sine / (math.pi * np.where(x == 0, 1.0, x)))


def _bessel(z):
    """The modified Bessel function of order 0."""
    import numpy as np
    q = z * z / 4.0
    p = np.ones_like(q)
    for k in range(40, 0, -1):
        p = 1.0 + q / float(k * k) * p
    return p


def filter_table(body: int, out_body: int):
    """(PHASES + 1 rows x 2 taps, float32): the coefficients of the samples from taps - 1 before the nearest one behind
    to `taps` after it, for a place `phase / PHASES` past it. 2 taps is a multiple of LANES."""
    import numpy as np
    scale = min(1.0, out_body / body) * PASS
    width = ZEROS / scale
    taps = -(-math.ceil(width) // (LANES // 2)) * (LANES // 2)
    away = np.abs(np.arange(1 - taps, taps + 1) - np.arange(PHASES + 1)[:, None] / float(PHASES))
    y = np.minimum(away / width, 1.0)
    window = _bessel(BETA * np.sqrt(1.0 - y * y)) / _bessel(np.array(BETA))
    return np.where(away >= width, 0.0, scale * _sinc(scale * away) * window).astype(np.float32)


def _source(x, p: Plan, before: int, after: int):
    """The rows from `before` samples ahead of the song's first to `after` past the loop's end, as the song plays them:
    the loop comes back after its end, silence (or, `wraps`, the loop) before the start."""
    import numpy as np
    head = np.arange(-before, 0)
    head = x[:, p.start + head % p.body] if p.wraps else np.zeros((len(x), before), x.dtype)
    tail = x[:, p.start + np.arange(after) % p.body]
    return np.concatenate([head, x[:, p.first:p.end], tail], axis=1)


def play(x, p: Plan):
    """The song's samples from `pad` on (float rows, CHUNK at a time) of `x`, int16 rows."""
    import numpy as np
    count = p.samples - p.pad
    if p.body == p.out_body:
        song = _source(x, p, 0, LOOP_TAIL)
        for at in range(0, count, CHUNK):
            yield song[:, at:min(at + CHUNK, count)].astype(np.float64)
        return
    table = filter_table(p.body, p.out_body)
    slope = table[1:] - table[:-1]
    width = table.shape[1]
    before = width // 2 - 1
    after = (count - 1) * p.body // p.out_body + width // 2 + 1 - (p.end - p.first)
    song = _source(x, p, before, max(after, 0))
    for at in range(0, count, CHUNK):
        place = np.arange(at, min(at + CHUNK, count), dtype=np.int64) * p.body
        nearest = place // p.out_body
        way = (place % p.out_body) / float(p.out_body) * PHASES
        phase = way.astype(np.int64)
        coefs = table[phase] + (way - phase).astype(np.float32)[:, None] * slope[phase]
        out = np.empty((len(x), len(place)))
        for c, row in enumerate(song):
            part = coefs * np.lib.stride_tricks.sliding_window_view(row, width)[nearest].astype(np.float32)
            sums = part[:, :LANES].copy()
            for tap in range(LANES, width, LANES):
                sums += part[:, tap:tap + LANES]
            s = sums.T
            out[c] = ((s[0] + s[1]) + (s[2] + s[3])) + ((s[4] + s[5]) + (s[6] + s[7]))
        yield out
