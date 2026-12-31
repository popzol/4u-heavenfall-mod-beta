"""Japanese letters in MH4U come in when the memory has room and go when it is needed.

They are a font of their own (display.py or font.py writes ARCHIVE), beside the game's, which does not change. The block
`letters` (letters.c) puts it in the slot of the texts' font and takes it out. These functions change, in the update's
executable (canonical):

- FUN_00af52a0 (sMhMain's frame): its call of FUN_00198850 goes through the block, on the main thread: the letters come
  in once a scene has loaded, and go as the next one is about to load;
- FUN_009654d8 (a film is opened): its call of FUN_00695a90, before it asks for memory, lets them go first (B643);
- FUN_00ae4034 (a text is laid out): its call of FUN_00cd7ad0 notes each character in its sprite, so that the texts on
  the screen change with the font;
- FUN_00cffcc8 (the keyboard takes the font its parts measure with): its jump to FUN_00af3cfc gives them the game's;
- MtExHeapAllocator's vtable, the two slots of its allocations (FUN_003a9438, FUN_003a883c): when Resource has no room
  the letters go and it asks again.

MH4G does not need it: the accents it lacks take 18 KB of its own archive, always in. Every site is checked first; the
version maps carry the patch to EUR and USA, with or without update.
"""

from __future__ import annotations

import struct
from pathlib import Path

from core.game.data.tuning import TUNING_PATH, load_tuning
from core.game.executable.blocks import LETTERS_DATA_SIZE
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout

KB = 0x400
BLOCK, DATA, STATE = "letters", "letters_data", "letters_state"
RESOURCE_PATH = r"loc\letters"                          # as the resource manager is asked for it ...
ARCHIVE = "loc/letters.arc"                             # ... and its file
FONT = r"loc\lyt\font\font_both"                        # the font in it
NAME_SIZE = 32                                          # letters.c struct letters_data: archive, font

# Calls that go through the block: site -> (the game's function, the block's)
CALLS = {0xAF5364: (0x198850, "letters_frame"), 0x965588: (0x695A90, "letters_film"),
         0xAE40B8: (0xCD7AD0, "letters_glyph")}
JUMP, JUMP_WORD, JUMP_TO = 0xCFFCE8, 0xEAF7D003, "letters_measure"      # FUN_00cffcc8's last: b FUN_00af3cfc
# MtExHeapAllocator's vtable (0xE6215C), slots 0x28 and 0x34: word -> (the game's function, the block's)
SLOTS = {0xE62184: (0x3A9438, "letters_alloc"), 0xE62190: (0x3A883C, "letters_alloc_back")}
TUNING_KEYS = ("size_kb", "reserve_kb", "always_from_kb", "quiet_frames", "again_frames", "dictionary_kb",
               "dictionary_rest_kb")


def sizes(path: Path = TUNING_PATH) -> dict[str, int]:
    """tuning.json memory.letters, checked."""
    table = load_tuning(path)["memory"]["letters"]
    if set(table) != set(TUNING_KEYS):
        raise ValueError(f"tuning memory.letters: expected {sorted(TUNING_KEYS)}, got {sorted(table)}")
    for key, value in table.items():
        if isinstance(value, bool) or not isinstance(value, int) or not 0 < value < 1 << 20:
            raise ValueError(f"tuning memory.letters.{key}: a whole number above 0 required")
    return dict(table)


def letters_data(path: Path = TUNING_PATH) -> bytes:
    """The block letters_data (letters.c struct letters_data)."""
    table = sizes(path)
    numbers = [table[key] * (KB if key.endswith("_kb") else 1) for key in TUNING_KEYS]
    names = [name.encode("ascii") for name in (RESOURCE_PATH, FONT)]
    if any(len(name) >= NAME_SIZE for name in names):
        raise CodeSpaceError(f"{DATA}: a name over {NAME_SIZE - 1} characters")
    data = struct.pack(f"<{len(numbers)}I{NAME_SIZE}s{NAME_SIZE}s", *numbers, *names)
    if len(data) != LETTERS_DATA_SIZE:
        raise CodeSpaceError(f"{DATA}: {len(data)} bytes, expected {LETTERS_DATA_SIZE}")
    return data


def _word(code: bytes | bytearray, at: int) -> int:
    return struct.unpack_from("<I", code, at - BASE_ADDRESS)[0]


def supports_letters(code: bytes | bytearray) -> bool:
    """True if every site is MH4U's own (the canonical image of EUR or USA, not patched yet)."""
    try:
        return all(bl_target(code, at) == game for at, (game, _) in CALLS.items()) \
            and all(_word(code, at) == game for at, (game, _) in SLOTS.items()) and _word(code, JUMP) == JUMP_WORD
    except (struct.error, IndexError, ValueError):
        return False


def patch_letters(code: bytes, layout: Layout | None = None, path: Path = TUNING_PATH) -> bytes:
    """`code` (MH4U's canonical executable) with the letters coming and going. The run must also write the second font's
    archive: without it nothing comes in and the game stays as it was."""
    if not supports_letters(code):
        raise CodeSpaceError("the letters: a site is not MH4U's (MH4G, or already patched)")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, BLOCK)
    layout.place(out, DATA, letters_data(path))
    layout.reserve(out, STATE)
    for at, (game, ours) in CALLS.items():
        layout.hook(out, at, layout.symbol(BLOCK, ours), calls=game)
    layout.hook(out, JUMP, layout.symbol(BLOCK, JUMP_TO), original=JUMP_WORD.to_bytes(4, "little"), link=False)
    for at, (_, ours) in SLOTS.items():
        struct.pack_into("<I", out, at - BASE_ADDRESS, layout.symbol(BLOCK, ours))
    return bytes(out)


__all__ = ["ARCHIVE", "BLOCK", "DATA", "FONT", "RESOURCE_PATH", "STATE", "letters_data", "patch_letters", "sizes",
           "supports_letters"]
