"""Screen Shake (option screen_shake, a row of the START menu's Mod Settings only, Yes by default): at No nothing shakes
the camera.

These functions change, in the update's executable (canonical):

- FUN_00bfe9dc, the request every shake of the engine starts with (a hit, a monster's step, a cannon, a break of the
  stage, the ports' and the Ultimate Moves'): its first instruction goes to the START menu's gate, which at No answers
  0, "not started", and at Yes runs it and goes on;
- FUN_00c03d70 (a frame of an event camera in a quest) and FUN_0032f3f8 (uMotionCamera's update, the scenes' camera),
  the only two that play a camera clip: their last call before the clip goes on (FUN_00c00e0c, the clip's clock, and
  FUN_00ae9bd8, the field of view) goes to a gate, which at No sends it to the block `screen_shake` (screen_shake.c):
  the clip's values are written again without the shake drawn in its keys.

The numbers are curated (screen_shake.json). Update's executable only (the version maps carry it to the base games and
to MH4G); every site is checked first.
"""

from __future__ import annotations

import json
import math
import struct

from core.game.data.paths import CURATED_DIR
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout

CODE, DATA = "screen_shake", "screen_shake_data"
STUB = "mod_options_stub"                               # the gates (interface/mod_settings/mod_options_stub.s)
OPTION = "screen_shake"                                 # its row (mod_options.py OPTION_IDS)

SHAKE_REQUEST, REQUEST_WORD = 0xBFE9DC, 0xE92D01F0      # FUN_00bfe9dc: push {r4-r8}
CLIP_CLOCK = 0xC00E0C                                   # FUN_00c00e0c(camera, clock)
TRACK_NUMBER = 0xAE9BD8                                 # FUN_00ae9bd8(state, frame)
EVENT_CLOCK_CALL = 0xC03EF4                             # FUN_00c03d70's call of the first
SCENE_FOV_CALL = 0x32F5AC                               # FUN_0032f3f8's call of the second
CALLS = ((EVENT_CLOCK_CALL, CLIP_CLOCK, "gate_shake_event"), (SCENE_FOV_CALL, TRACK_NUMBER, "gate_shake_scene"))

SIDE_MAX = 16                                           # screen_shake.c SIDE_MAX
DATA_FORMAT = f"<i2f{SIDE_MAX + 1}f"                    # screen_shake.c struct screen_shake_data
CURATED_PATH = CURATED_DIR / "screen_shake.json"


def curated() -> dict[str, float | int]:
    """The curated numbers: window_frames (each side of the frame shown), cut_units and cut_alone (what a cut is)."""
    data = json.loads(CURATED_PATH.read_text(encoding="utf-8"))
    return {key: data[key]["value"] for key in ("window_frames", "cut_units", "cut_alone")}


def window(side: int) -> list[float]:
    """The weight of a frame by its distance from the one shown, 0 to `side`: a raised cosine, which reaches 0 one frame
    past the window; with both sides they add up to 1."""
    shape = [0.5 * (1.0 + math.cos(math.pi * k / (side + 1))) for k in range(side + 1)]
    total = shape[0] + 2.0 * sum(shape[1:])
    return [weight / total for weight in shape]


def data_block(numbers: dict[str, float | int] | None = None) -> bytes:
    """The block screen_shake_data (screen_shake.c struct screen_shake_data) of the curated numbers, or of `numbers`."""
    numbers = curated() if numbers is None else numbers
    side, units, alone = (numbers[key] for key in ("window_frames", "cut_units", "cut_alone"))
    if not isinstance(side, int) or not 1 <= side <= SIDE_MAX:
        raise ValueError(f"screen_shake.json: window_frames {side} is not 1 to {SIDE_MAX}")
    if not units > 0 or not alone > 1:
        raise ValueError(f"screen_shake.json: cut_units {units} must be over 0 and cut_alone {alone} over 1")
    weights = window(side)
    return struct.pack(DATA_FORMAT, side, float(units) ** 2, float(alone) ** 2,
                       *weights, *[0.0] * (SIDE_MAX - side))


def supports_screen_shake(code: bytes | bytearray) -> bool:
    """True if the three sites hold the update's words (not patched yet)."""
    try:
        return struct.unpack_from("<I", code, SHAKE_REQUEST - BASE_ADDRESS)[0] == REQUEST_WORD \
            and all(bl_target(code, at) == callee for at, callee, _ in CALLS)
    except (struct.error, IndexError, ValueError):
        return False


def patch_screen_shake(code: bytes, layout: Layout | None = None) -> bytes:
    """`code` (the update's executable with Mod Settings' code) where the option's No takes every shake off."""
    if not supports_screen_shake(code):
        raise CodeSpaceError("Screen Shake: the shake's request or the camera clips' calls are not the update's "
                             "(another executable, or already patched)")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, CODE)
    layout.place(out, DATA, data_block())
    layout.hook(out, SHAKE_REQUEST, layout.symbol(STUB, "gate_shake_request"),
                original=REQUEST_WORD.to_bytes(4, "little"), link=False)
    for at, callee, gate in CALLS:
        layout.hook(out, at, layout.symbol(STUB, gate), calls=callee)
    return bytes(out)


__all__ = ["CALLS", "CODE", "CURATED_PATH", "DATA", "DATA_FORMAT", "OPTION", "SHAKE_REQUEST", "SIDE_MAX", "curated",
           "data_block", "patch_screen_shake", "supports_screen_shake", "window"]
