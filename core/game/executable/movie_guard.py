"""Movie packet buffer guard (docs/bugs/B1001-B1050.md B1023): pre-reserves the Mobiclip demuxer's video, sound, and
linear wrap buffers in Resource, applies backpressure when a slow decoder falls behind, and turns an unchecked out-of-
memory packet read (error 9) into a clean end-of-movie (0x11) so the demuxer never re-parses a file block twice and
corrupts VideoDecoder + 0x3B8.

Two one-word hooks on the canonical EUR update executable (every site and symbol resolves in EUR base, USA base, USA
update, and MH4G 1.2 without manual pairs):
  - 0x968318 (movie_audio_step, 0x9682A4): `ldr r0, [r4, #0x58]` -> `bl movie_backlog_hook`
  - 0x9678A4 (movie_demux_read): `bl 0xD6FAF4` -> `bl movie_packet`
"""

from __future__ import annotations

import struct
from pathlib import Path

from core.game.data.tuning import TUNING_PATH, load_tuning
from core.game.executable.blocks import MOVIE_GUARD_DATA_SIZE
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout

KB = 0x400
BLOCK = "movie_guard"
DATA = "movie_guard_data"
DATA_SIZE = MOVIE_GUARD_DATA_SIZE
BACKLOG_HOOK = 0x968318
BACKLOG_ORIGINAL = struct.pack("<I", 0xE5940058)    # ldr r0, [r4, #0x58]
PACKET_HOOK = 0x9678A4
READ_PACKET = 0xD6FAF4                              # GAME_SYMBOLS movie_demux_read_packet
BACKLOG_STUB = "movie_backlog_hook"
PACKET_FUNCTION = "movie_packet"
BUFFER_KEYS = ("video_kb", "sound_kb", "linear_kb")
MIN_KB = 8                                          # enough for at least one 4 KB packet plus alignment padding
MAX_KB = 4096                                       # sane upper bound preventing u32 overflow in reserve()


def buffer_sizes(path: Path = TUNING_PATH) -> tuple[int, int, int]:
    """Curated movie buffer target sizes (video, sound, linear) in bytes from tuning.json memory.movie_buffers."""
    table = load_tuning(path)["memory"]["movie_buffers"]
    if set(table) != set(BUFFER_KEYS):
        raise ValueError(f"tuning memory.movie_buffers: expected keys {sorted(BUFFER_KEYS)}, got {sorted(table)}")
    out = []
    for key in BUFFER_KEYS:
        value = table[key]
        if isinstance(value, bool) or not isinstance(value, int) or not (MIN_KB <= value <= MAX_KB):
            raise ValueError(f"tuning memory.movie_buffers.{key}: integer in {MIN_KB}..{MAX_KB} KB required")
        out.append(value * KB)
    return tuple(out)


def guard_data(path: Path = TUNING_PATH) -> bytes:
    """The block movie_guard_data (movie_guard.c struct movie_guard_data): video, sound, and linear sizes in bytes."""
    data = struct.pack("<3I", *buffer_sizes(path))
    if len(data) != DATA_SIZE:
        raise CodeSpaceError(f"{DATA}: {len(data)} bytes, expected {DATA_SIZE}")
    return data


def supports_movie_guard(code: bytes) -> bool:
    """True if both movie demuxer sites hold the canonical update's instructions (not yet patched)."""
    try:
        return (code[BACKLOG_HOOK - BASE_ADDRESS:BACKLOG_HOOK - BASE_ADDRESS + 4] == BACKLOG_ORIGINAL
                and bl_target(code, PACKET_HOOK) == READ_PACKET)
    except struct.error:
        return False


def patch_movie_guard(code: bytes, layout: Layout | None = None, path: Path = TUNING_PATH) -> bytes:
    """`code` (the canonical executable, with exheader) patched with the movie packet buffer guard."""
    if not supports_movie_guard(code):
        raise CodeSpaceError(
            f"movie guard: sites {BACKLOG_HOOK:#x} or {PACKET_HOOK:#x} are not the update's "
            "(another executable, or already patched)")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, BLOCK)
    layout.place(out, DATA, guard_data(path))
    layout.hook(out, BACKLOG_HOOK, layout.symbol(BLOCK, BACKLOG_STUB), original=BACKLOG_ORIGINAL)
    layout.hook(out, PACKET_HOOK, layout.symbol(BLOCK, PACKET_FUNCTION), calls=READ_PACKET)
    return bytes(out)
