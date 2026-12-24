"""Loop points for a song from any source (tools/inspect/music_loops.py). `suggest` finds where the song comes back on a
similarity matrix of its sound, then sets each loop to
the sample on the waveform; `refine` does that second step for hand-picked points. Positions are source samples, the
end exclusive (the sample the game jumps from, as prepare_pcm takes it). Tuning in TUNING_FILE. Needs numpy."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache

from core.game.data.paths import CURATED_DIR

TUNING_FILE = CURATED_DIR / "music_loops.json"
REPEAT, MATCH = "repeat", "match"
FFT_CHUNK = 256   # spectra computed at once (memory)
BLOCK_CHUNK = 1024   # waveform blocks compared at once (memory)
STEADY = 1e9      # similarities are rounded to 1 / STEADY (_steady)


@dataclass(frozen=True)
class Candidate:
    start: int
    end: int
    kind: str          # REPEAT: the song plays on after `end` as it does after `start`; MATCH: the places sound alike
    similarity: float  # mean similarity of the sound of the matched stretches, 0-1 (1: the same)
    repeat: float      # seconds over which the sound matches once the song comes back (MATCH: the compared stretch)
    seam: float        # waveform difference at the jump in dB (seam)


@lru_cache(maxsize=1)
def tuning() -> dict:
    """{section: {name: value}} of TUNING_FILE."""
    return {k: v["value"] for k, v in json.loads(TUNING_FILE.read_text(encoding="utf-8")).items()}


def _steady(x):
    """Similarities rounded, so that places which sound exactly as alike compare equal and the first one wins, here
    and in the C twin (core/native/src/song_loop.c), whatever the last bits of each one's arithmetic."""
    import numpy as np
    return np.rint(x * STEADY) / STEADY


def _mono(pcm):
    import numpy as np
    x = np.asarray(pcm, dtype=np.float32)
    return x.mean(axis=0) if x.ndim == 2 else x


def _mean_square(mono) -> float:
    return float(mono.astype("float64") @ mono.astype("float64")) / max(1, len(mono))


def _banks(freqs, rate: int, t: dict):
    """(features x bins): triangular mel bands, then the 12 pitch classes."""
    import numpy as np
    bands, low = t["mel_bands"], t["low_hz"]
    mel = 2595 * np.log10(1 + np.array([low, min(t["high_hz"], rate * 0.45)]) / 700)
    edges = 700 * (10 ** (np.linspace(mel[0], mel[1], bands + 2) / 2595) - 1)
    bank = np.zeros((bands + 12, len(freqs)))
    for i in range(bands):
        lo, mid, hi = edges[i:i + 3]
        bank[i] = np.clip(np.minimum((freqs - lo) / (mid - lo), (hi - freqs) / (hi - mid)), 0, None)
    pitched = np.flatnonzero((freqs >= low) & (freqs <= min(t["chroma_high_hz"], rate * 0.45)))
    bank[bands + np.round(12 * np.log2(freqs[pitched] / 440)).astype(int) % 12, pitched] = 1
    return bank


def _description(mono, rate: int, t: dict):
    """(one row per coarse step: the sound's description, unit length; samples per step)."""
    import numpy as np
    n_fft = 1 << max(8, round(math.log2(t["window_s"] * rate)))
    hop = max(1, round(t["hop_s"] * rate))
    if len(mono) < n_fft:
        mono = np.pad(mono, (0, n_fft - len(mono)))
    frames = np.lib.stride_tricks.sliding_window_view(mono, n_fft)[::hop]
    window = np.hanning(n_fft)
    bank = _banks(np.fft.rfftfreq(n_fft, 1 / rate), rate, t).T
    power = np.empty((len(frames), bank.shape[1]))
    for i in range(0, len(frames), FFT_CHUNK):
        spectrum = np.fft.rfft(frames[i:i + FFT_CHUNK] * window, axis=1)
        power[i:i + FFT_CHUNK] = (spectrum.real ** 2 + spectrum.imag ** 2) @ bank
    k = min(len(frames), max(1, round(t["coarse_s"] * rate / hop), math.ceil(len(frames) / t["max_frames"])))
    count = max(1, len(frames) // k)
    power = power[:count * k].reshape(count, k, -1).mean(axis=1)
    bands = t["mel_bands"]
    mel = np.log10(power[:, :bands] + 1e-6 * power[:, :bands].mean() + 1e-12)
    chroma = power[:, bands:] / (power[:, bands:].sum(axis=1, keepdims=True) + 1e-12)

    def standard(x):   # one scale for all bands: a band holding only noise stays small
        x = x - x.mean(axis=0)
        return x / (x.std() + 1e-9)

    x = np.concatenate([standard(mel), standard(chroma) * t["chroma_weight"]], axis=1)
    x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-12
    return x, k * hop


def _lags(x, step_s: float, t: dict, lags: range, jumps: tuple[int, int] | None):
    """Per lag (in steps): its longest repeat (key, lag, first step, steps, similarity) when it lasts long enough,
    and its best match (similarity, lag, first step of the stretch); and the smoothing in steps. With `jumps`
    (first, last step), only repeats reaching them and matches whose middle (the jump) is within them."""
    import numpy as np
    n = len(x)
    w = max(1, round(t["smooth_s"] / step_s))
    repeats, matches = [], []
    for lag in lags:
        if not 1 <= lag <= n - w:
            continue
        d = np.einsum("ij,ij->i", x[:n - lag], x[lag:])       # step i against step i + lag
        c = np.concatenate(([0.0], np.cumsum(d)))
        m = _steady((c[w:] - c[:-w]) / w)                       # stretch of w steps from i
        lo, hi = (0, len(m) - 1) if jumps is None else (max(0, jumps[0] - w // 2), min(len(m) - 1, jumps[1] - w // 2))
        if lo <= hi:
            best = lo + int(np.argmax(m[lo:hi + 1]))
            matches.append((float(m[best]), lag, best))
        starts, ends = _runs(m >= t["repeat_similarity"])
        if jumps is not None:
            keep = (starts <= jumps[1]) & (ends + w - 1 > jumps[0])
            starts, ends = starts[keep], ends[keep]
        if len(starts):
            i = int(np.argmax(ends - starts))
            first, covered = int(starts[i]), int(ends[i] - starts[i]) + w - 1
            if covered * step_s >= t["min_repeat_s"]:
                sim = float(_steady(d[first:first + covered].mean()))
                repeats.append((covered * sim, lag, first, covered, sim))
    return repeats, matches, w


def _distinct(items, lag_of, near: int, taken: list[int]) -> list:
    """`items` (best first) without those within `near` of a lag already taken (`taken` grows)."""
    kept = []
    for item in items:
        if all(abs(lag_of(item) - lag) > near for lag in taken):
            kept.append(item)
            taken.append(lag_of(item))
    return kept


def _correlate(mono, rate: int, ref: int, guess: int, t: dict, after: bool) -> tuple[int, float] | None:
    """(the position within radius_s of `guess` whose segment_s of audio after it (or before it) best matches the
    audio after (before) `ref`, the normalised correlation there), or None without the audio."""
    import numpy as np
    radius, seg = max(1, round(t["radius_s"] * rate)), round(t["segment_s"] * rate)
    u_at, v_at = (ref, guess - radius) if after else (ref - seg, guess - radius - seg)
    if seg < 64 or u_at < 0 or v_at < 0 or u_at + seg > len(mono) or v_at + 2 * radius + seg > len(mono):
        return None
    u = mono[u_at:u_at + seg].astype(np.float64)
    v = mono[v_at:v_at + 2 * radius + seg].astype(np.float64)
    size = 1 << math.ceil(math.log2(len(v) + seg))
    corr = np.fft.irfft(np.fft.rfft(v, size) * np.conj(np.fft.rfft(u, size)), size)[:2 * radius + 1]
    energy = np.concatenate(([0.0], np.cumsum(v * v)))
    norm = np.sqrt(np.maximum(energy[seg:seg + 2 * radius + 1] - energy[:2 * radius + 1], 1e-9) * max(u @ u, 1e-9))
    alike = _steady(corr / norm)
    k = int(np.argmax(alike))
    return guess - radius + k, float(alike[k])


def _align(mono, rate: int, ref: int, guess: int, t: dict) -> int:
    """The position near `guess` that sounds as `ref` does: by the audio after both or before both, whichever
    matches better (a song may come back from the loop's start, or lead into it as its intro does)."""
    found = [f for f in (_correlate(mono, rate, ref, guess, t, after) for after in (True, False)) if f]
    return max(found, key=lambda f: f[1])[0] if found else guess


def _runs(flags):
    """(starts, ends) of the runs of True in a bool array."""
    import numpy as np
    edges = np.flatnonzero(np.diff(np.concatenate(([0], flags.astype(np.int8), [0]))))
    return edges[::2], edges[1::2]


def _repeat(mono, rate: int, length: int, mean_square: float, t: dict, first: int = 0,
            last: int | None = None) -> tuple[int, float] | None:
    """Where the song really repeats at `length`, starting between samples `first` and `last` (default: anywhere):
    (the earliest such sample of the longest stretch whose audio `length` later is the same waveform; its seconds,
    counted up to local_s past `last`), or None when no stretch holds for hold_s."""
    import numpy as np
    block = max(1, round(t["block_s"] * rate))
    first = max(0, first)
    stop = len(mono) - length if last is None else min(len(mono) - length, last + round(t["local_s"] * rate))
    count = (stop - first) // block
    if count <= 0:
        return None
    floor = t["silence_floor"] * mean_square * block
    good = np.empty(count, bool)
    for i in range(0, count, BLOCK_CHUNK):
        at, blocks = first + i * block, min(BLOCK_CHUNK, count - i)
        a = mono[at:at + blocks * block].astype(np.float64).reshape(blocks, block)
        b = mono[at + length:at + length + blocks * block].astype(np.float64).reshape(blocks, block)
        good[i:i + blocks] = ((a - b) ** 2).sum(axis=1) <= t["match_residual"] * (
            (a * a).sum(axis=1) + (b * b).sum(axis=1) + floor)
    gap = round(t["gap_s"] / t["block_s"])
    for s, e in zip(*_runs(~good)):   # a short difference inside a repeat (lossy coding) does not end it
        if e - s <= gap and s > 0 and e < count:
            good[s:e] = True
    starts, ends = _runs(good)
    if last is not None:
        keep = starts <= (last - first) // block
        starts, ends = starts[keep], ends[keep]
    if not len(starts):
        return None
    i = int(np.argmax(ends - starts))
    if (ends[i] - starts[i]) * t["block_s"] < t["hold_s"]:
        return None
    s, held = first + int(starts[i]) * block, float(ends[i] - starts[i]) * block / rate
    if starts[i] == 0:   # it repeats from before `first`: any sample of it will do
        return s, held
    # to the sample: just after the last sample that differs, in the block before and the first good one
    a = mono[s - block:s + block].astype(np.float64)
    b = mono[s - block + length:s + block + length].astype(np.float64)
    limit = t["match_residual"] * float((a * a + b * b).mean()) + floor / block
    bad = np.flatnonzero((a - b) ** 2 > limit)
    return (s - block + int(bad[-1]) + 1 if len(bad) else s), held


def _seam(mono, rate: int, start: int, end: int, mean_square: float, t: dict) -> float:
    """How far the jump is from sounding as the song itself does, in dB: the audio heard after the jump (from
    `start`) against the song's own after `end`, or the audio before the jump against the song's own before `start`
    (it leads into the loop as the loop's end does), whichever is closer."""
    import numpy as np
    n = round(t["seam_s"] * rate)
    pairs = []
    after = max(0, min(n, len(mono) - end, len(mono) - start))
    if after:
        pairs.append((mono[start:start + after], mono[end:end + after]))
    before = min(n, start, end)
    if before:
        pairs.append((mono[start - before:start], mono[end - before:end]))
    best = 0.0
    for a, b in pairs:
        a, b = a.astype(np.float64), b.astype(np.float64)
        floor = t["silence_floor"] * mean_square * len(a)
        best = min(best, 10 * math.log10(max(float(((a - b) ** 2).sum()) / (float(a @ a + b @ b) + floor), 1e-12)))
    return best


def suggest(pcm, rate: int, count: int | None = None,
            zone: tuple[int, int, int] | None = None) -> list[Candidate]:
    """Up to `count` (default: the tuning's) loops, repeats first (the longest repeat first), then the places that
    sound most alike. `zone` (rough loop start, rough loop end, margin; samples) keeps the loops that start and end
    within the margin of those (and the refining radius)."""
    t, r = tuning()["suggest"], tuning()["refine"]
    count = count or t["count"]
    mono = _mono(pcm)
    mean_square = _mean_square(mono)
    x, step = _description(mono, rate, t)
    step_s = step / rate
    if zone:
        rough_start, rough_end, margin = zone
        lags = range(max(1, math.floor((rough_end - rough_start - 2 * margin) / step)),
                     math.ceil((rough_end - rough_start + 2 * margin) / step) + 1)
        jumps = (max(0, math.floor((rough_start - margin) / step)), math.ceil((rough_start + margin) / step))
        first, last = max(0, rough_start - margin), rough_start + margin
    else:
        lags, jumps, first, last = range(math.ceil(t["min_loop_s"] / step_s), len(x)), None, 0, None
    repeats, matches, w = _lags(x, step_s, t, lags, jumps)
    near = max(1, round(t["same_lag_s"] / step_s))
    taken: list[int] = []
    repeats = _distinct(sorted(repeats, reverse=True), lambda item: item[1], near, taken)
    matches = _distinct(sorted(matches, reverse=True), lambda item: item[1], near, taken)[:count * 3]

    half = round(r["segment_s"] * rate) // 2
    proposals = [(sim, lag, (start + covered // 2) * step - half, None) for _, lag, start, covered, sim in repeats]
    proposals += [(sim, lag, (start * 2 + w) * step // 2 - half, start) for sim, lag, start in matches]
    local = round(r["local_s"] * rate)
    same, alike = [], []
    for sim, lag, anchor, stretch in proposals:   # the waveform decides whether it is the same audio
        anchor = max(0, anchor)
        length = _align(mono, rate, anchor, anchor + lag * step, r) - anchor
        if stretch is None:
            found = _repeat(mono, rate, length, mean_square, r, first, last)
        else:   # a match: a repeat only near it
            jump = (stretch * 2 + w) * step // 2
            found = _repeat(mono, rate, length, mean_square, r, max(first, jump - local),
                            jump + local if last is None else min(last, jump + local))
        if found:
            start, held = found
            same.append(Candidate(start, start + length, REPEAT, sim, held,
                                  _seam(mono, rate, start, start + length, mean_square, r)))
        elif stretch is not None:
            middle = (stretch * 2 + w) * step // 2
            # the jump in the middle of the matched stretch, or at its end when the song stops too soon after it
            start = middle if middle + length + round(r["seam_s"] * rate) <= len(mono) else (stretch + w) * step
            start = min(start, len(mono) - length)
            if start >= 0:
                alike.append(Candidate(start, start + length, MATCH, sim, w * step_s,
                                       _seam(mono, rate, start, start + length, mean_square, r)))
        else:
            alike.append(Candidate(anchor + half, anchor + half + length, MATCH, sim, w * step_s,
                                   _seam(mono, rate, anchor + half, anchor + half + length, mean_square, r)))

    kept: list[Candidate] = []
    slack = None if not zone else zone[2] + round(r["radius_s"] * rate)
    for candidate in sorted(same, key=lambda c: -c.repeat) + sorted(alike, key=lambda c: -c.similarity):
        length = candidate.end - candidate.start
        if candidate.end > len(mono) or (slack is not None and (abs(candidate.start - zone[0]) > slack
                                                                or abs(candidate.end - zone[1]) > slack)):
            continue
        if all(abs(length - (k.end - k.start)) > t["same_lag_s"] * rate / 2 for k in kept):   # refined lengths met
            kept.append(candidate)
    return kept[:count]


def refine(pcm, rate: int, start: int, end: int, move: str = "end") -> tuple[int, int]:
    """(start, end) with one point (`move`: "end" or "start") moved, within the tuning's radius, to where the song
    sounds as it does at the other: by the audio after both, or before both. The other point stays as it was given."""
    mono = _mono(pcm)
    t = tuning()["refine"]
    if move == "start":
        return max(0, _align(mono, rate, end, start, t)), end
    return start, min(_align(mono, rate, start, end, t), len(mono))


def seam(pcm, rate: int, start: int, end: int) -> float:
    """How far the jump is from sounding as the song itself does, in dB (around -40: the same music; around 0:
    unrelated)."""
    mono = _mono(pcm)
    return _seam(mono, rate, start, end, _mean_square(mono), tuning()["refine"])
