"""Typed calls of the native kernels. Each returns its twin's result, or None when the
library is absent, turned off or refuses the input: the caller then runs its Python twin, which gives the same
result or raises its own error. Buffers go by address, with their lengths; nothing here holds a tuning value.
ctypes is imported only once the library is there (a browser's Python has none to load)."""

from array import array
from functools import cache
from itertools import chain

from core import native

# The kernels' parameters: p a buffer's address, q an int64, u a uint32, d a double (src/*.c).
SIGNATURES = {
    "hf_blz_decompress": "pqpq",
    "hf_to_canonical": "pqpqupppqppppqpqppq",
    "hf_coplanar_counts": "pqpqpqdddpqqpq",
    "hf_sink_meshes": "pqppqddpqq",
    "hf_blowfish_ecb": "pppqq",
    "hf_xor_stream": "pqqqq",
    "hf_dsp_coefs": "pqp",
    "hf_dsp_frames": "pqppqpp",
    "hf_song_room": "qqdp",
    "hf_song_make": "pqqqqqqpppqp",
    "hf_song_loop": "pqqqdpp",
    "hf_song_check": "pqp",
}


@cache
def _bound(lib, name: str):
    import ctypes
    types = {"p": ctypes.c_void_p, "q": ctypes.c_int64, "u": ctypes.c_uint32, "d": ctypes.c_double}
    function = getattr(lib, name)
    function.restype, function.argtypes = ctypes.c_int, [types[kind] for kind in SIGNATURES[name]]
    return function


def _call(name: str, *args) -> bool:
    """Run a kernel (the library is loaded): whether it did the job rather than refuse."""
    return _bound(native.library(), name)(*args) == 0


def _address(buffer) -> int:
    """The address of a bytes, bytearray or array's first byte (0 when empty); the caller keeps the buffer alive and
    its size unchanged during the call."""
    import ctypes
    if not len(buffer):
        return 0
    if isinstance(buffer, bytes):
        return ctypes.cast(ctypes.c_char_p(buffer), ctypes.c_void_p).value
    if isinstance(buffer, array):
        return buffer.buffer_info()[0]
    return ctypes.addressof((ctypes.c_char * len(buffer)).from_buffer(buffer))


def _int64s(values) -> array | None:
    try:
        return array("q", values)
    except (OverflowError, TypeError):
        return None


def _uint32s(values) -> array | None:
    try:
        words = array("I", values)
    except (OverflowError, TypeError):
        return None
    return words if words.itemsize == 4 else None


def blowfish_ecb(p, s, data: bytes, decrypt: bool) -> bytes | None:
    """save/crypt.py Blowfish._ecb with its P-array `p` and S-boxes `s` (four lists of 256 words)."""
    if native.library() is None or len(data) % 8 or len(p) != 18 or len(s) != 4 or any(len(box) != 256 for box in s):
        return None
    p_words, s_words = _uint32s(p), _uint32s(chain.from_iterable(s))
    if p_words is None or s_words is None:
        return None
    out = bytearray(data)
    return bytes(out) if _call("hf_blowfish_ecb", _address(p_words), _address(s_words), _address(out), len(out),
                               int(bool(decrypt))) else None


def xor_stream(data: bytearray, seed: int, multiplier: int, modulus: int) -> bool:
    """save/crypt.py _xor_stream on `data` in place: whether it was done (False: run the twin)."""
    if native.library() is None or not isinstance(data, bytearray) or not all(
            isinstance(value, int) and -2**62 < value < 2**62 for value in (seed, multiplier, modulus)):
        return False
    return _call("hf_xor_stream", _address(data), len(data), seed, multiplier, modulus)


def blz_decompress(data: bytes) -> bytes | None:
    """extract._blz_decompress."""
    if native.library() is None or len(data) < 8:
        return None
    data = bytes(data)
    out = bytearray(data) + bytes(int.from_bytes(data[-4:], "little"))
    return bytes(out) if _call("hf_blz_decompress", _address(data), len(data), _address(out), len(out)) else None


def to_canonical(code: bytes, version, base: int, trap: int) -> bytes | None:
    """canonical._to_canonical of a version that is not canonical (`base`, `trap`: canonical.BASE and TRAP)."""
    if native.library() is None or not 0 <= trap < 2**32 or not -2**62 < base < 2**62:
        return None
    code = bytes(code)
    by_version = sorted(version.runs, key=lambda run: run.start + run.delta)     # as VersionMap sorts them
    columns = [_int64s(values) for values in (
        [run.start for run in version.runs], [run.end for run in version.runs], [run.delta for run in version.runs],
        [run.start + run.delta for run in by_version], [run.end + run.delta for run in by_version],
        [run.delta for run in by_version], version.branch_slots, version.pointer_slots,
        [start for start, _ in version.holes], [stop for _, stop in version.holes])]
    if any(column is None for column in columns):
        return None
    starts, ends, deltas, v_starts, v_ends, v_deltas, branches, pointers, hole_starts, hole_stops = columns
    out = bytearray(len(code))
    done = _call("hf_to_canonical", _address(code), len(code), _address(out), base, trap,
                 _address(starts), _address(ends), _address(deltas), len(starts),
                 _address(v_starts), _address(v_ends), _address(v_deltas),
                 _address(branches), len(branches), _address(pointers), len(pointers),
                 _address(hole_starts), _address(hole_stops), len(hole_starts))
    return bytes(out) if done else None


def coplanar_counts(mod: bytes, samples, margin: float, cell: float, parallel: float, formats, bone_size: int,
                    only=None) -> list[int] | None:
    """felyne_face's count per mesh of `mod` (0 for one not in `only`), before it drops the zeros. `samples`: the
    float 6-tuples (point, unit normal) face_samples makes."""
    if native.library() is None or len(mod) < 10:
        return None
    mod = bytes(mod)
    mesh_count = int.from_bytes(mod[8:10], "little")
    try:
        flat = array("d", chain.from_iterable(samples))
    except (TypeError, OverflowError):
        return None
    if len(flat) != 6 * len(samples):         # a sample of another length: the twin decides what it means
        return None
    mask = None if only is None else bytes(mesh in only for mesh in range(mesh_count))
    counts = array("q", bytes(8 * mesh_count))
    formats = array("I", sorted(formats))
    done = _call("hf_coplanar_counts", _address(mod), len(mod), 0 if mask is None else _address(mask),
                 0 if mask is None else len(mask), _address(flat), len(flat) // 6, margin, cell, parallel,
                 _address(formats), len(formats), bone_size, _address(counts), mesh_count)
    return counts.tolist() if done else None


def sink_meshes(mod: bytes, meshes, depth: float, weld: float, formats, bone_size: int) -> bytes | None:
    """felyne_face.sink_meshes (`weld`: its WELD)."""
    if native.library() is None:
        return None
    mod = bytes(mod)
    order = _int64s(sorted(meshes))
    if order is None:
        return None
    out = bytearray(mod)
    formats = array("I", sorted(formats))
    done = _call("hf_sink_meshes", _address(mod), len(mod), _address(out), _address(order), len(order), depth, weld,
                 _address(formats), len(formats), bone_size)
    return bytes(out) if done else None


def dsp_coefs(pcm: bytes) -> list[int] | None:
    """madp._compute_coefs of one channel, little-endian int16."""
    if native.library() is None:
        return None
    coefs = array("h", bytes(32))
    return coefs.tolist() if _call("hf_dsp_coefs", _address(pcm), len(pcm) // 2, _address(coefs)) else None


def dsp_frames(pcm: bytes, coefs, watch) -> tuple[bytes, dict[int, tuple[int, int, int]]] | None:
    """madp._encode_channel of one channel, little-endian int16: its frames, and per watched sample the state (ps,
    hist1, hist2)."""
    samples = len(pcm) // 2
    if native.library() is None or len(coefs) != 16 or not all(-32768 <= c <= 32767 for c in coefs):
        return None
    places = _int64s(sorted(at for at in watch if 0 <= at < samples and at % 14 == 0))
    if places is None:
        return None
    pairs, states = array("h", coefs), array("q", bytes(24 * len(places)))
    out = bytearray(-(-samples // 14) * 8)
    if not _call("hf_dsp_frames", _address(pcm), samples, _address(pairs), _address(places), len(places),
                 _address(out), _address(states)):
        return None
    return bytes(out), {at: tuple(states[3 * i:3 * i + 3]) for i, at in enumerate(places)}


def song_loop(pcm: bytes, channels: int, rate: int, min_loop_seconds: float, tuning: array):
    """(custom/make.py _auto_loop's answer,) of interleaved little-endian int16; `tuning`: doubles (hf_song_tuning)."""
    if native.library() is None or not isinstance(rate, int):
        return None
    found = array("q", bytes(24))
    if not _call("hf_song_loop", _address(pcm), len(pcm) // 2 // channels, rate, channels, min_loop_seconds,
                 _address(tuning), _address(found)):
        return None
    return ((found[1], found[2]) if found[0] else None,)


SONG_REFUSALS = {4: "silent", 5: "long", 6: "short", 7: "loop"}     # hf_song.h: make.SongError's reasons


def song_make(pcm: bytes, channels: int, rate: int, mode: int, loop: tuple[int, int], limits: array, tuning: array):
    """The fields of custom/make.py's Song; the C's answer (hf_song.h) when no song can be made of this audio, for the
    caller to name; None when the C cannot tell (a value no song has, no memory) and its twin must."""
    if native.library() is None or not isinstance(rate, int) or not all(-2**62 < at < 2**62 for at in loop):
        return None
    frames, room = len(pcm) // 2 // channels, array("q", bytes(8))
    if not _call("hf_song_room", frames, rate, limits[1], _address(room)):
        return None
    out, result = bytearray(room[0]), array("q", bytes(56))
    status = _bound(native.library(), "hf_song_make")(
        _address(pcm), frames, rate, channels, mode, *loop, _address(limits), _address(tuning), _address(out), len(out),
        _address(result))
    if status:
        return status if status in SONG_REFUSALS else None
    size, loop_start, loop_end, source_start, source_end, fell_back = result[:6]
    gain, = array("d", result[6:].tobytes())
    return bytes(memoryview(out)[:size]), loop_start, loop_end, (source_start, source_end), gain, bool(fell_back)


def song_check(data: bytes) -> int | None:
    """custom/make.py check_song as bits, one per line of its FAULTS (for the tests: a tool runs the Python)."""
    if native.library() is None:
        return None
    faults = array("q", bytes(8))
    return faults[0] if _call("hf_song_check", _address(data), len(data), _address(faults)) else None
