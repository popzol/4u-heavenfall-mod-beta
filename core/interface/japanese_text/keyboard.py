"""The Japanese keyboard beside MH4U's own.

MH4U's keyboard still holds MH4G's: the kana keys, romaji to kana, the conversion and the dictionary's language, all
of them behind its region. With MH4G, Kana, Mobile and the two kana scripts turn Japanese on. Without it only
the language menu does, and the same menu restores the ordinary keyboard. Japanese Mobile starts in hiragana.
Every text keyboard opens on ABC. MH4G's or XX's dictionary loads when the font is in memory and it has room
(letters.py). Without either game, kanji.h prepends exact matches to the native candidates.

These functions change, in the update's executable (canonical):

- FUN_00425298, FUN_0042598c and FUN_00425800 (language dialog build, choice and close) offer Japanese in
  the current language's place.
- FUN_003d2154 builds the four tabs at their layout positions. In menu mode the block restores the three wider
  western tabs on opening and after Japanese.
- FUN_003d3598 lists LIST_PAGES in Japanese, and also in the western keyboard with MH4G.
- FUN_003d38d0 (a tab pressed), FUN_006729b4 (a full key pressed), FUN_00670e8c and FUN_00675198 (the full keys and
  the phone's are made) and FUN_003ae4ec (the keyboard closed) call the block `japanese_keyboard` (keyboard.c) in the
  place of the game's function, and so does FUN_003d374c (the scene's update), at its end.

The keyboard's archives and optional dictionary are prepared by keyboard_files.py. MH4G's own keyboard is
not touched. Every site is checked first; the version maps carry the patch to EUR and USA, with or without update.
"""

from __future__ import annotations

import struct

from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, load_layout

BLOCK, STATE = "japanese_keyboard", "japanese_keyboard_state"

# Prediction update (conversion and suggestions), show (first and later words), then selection.
KANJI = ((0x66C48C, 0x640F90, "kanji_count"), (0x66C53C, 0x640F90, "kanji_count"),
         (0x66BF3C, 0x6410B0, "kanji_text"), (0x66C060, 0x6410B0, "kanji_text"),
         (0x66C188, 0x640F40, "kanji_select"))

TAB_OFF, TAB_OFF_WORD, NOP = 0x3D3288, 0xE12FFF3C, 0xE1A00000   # FUN_003d2154: blx ip, the second tab's "enabled" at 0
TAB_PLACES, TAB_PLACES_BYTES = 0xE403E4, bytes.fromhex("010403ff01040302010403ff010403ff")
JAPANESE_COUNT, JAPANESE_COUNT_WORD = 0x3D35C0, 0x03A06004      # FUN_003d3598: moveq r6, #4, the last page in Japan
USUAL_COUNT, USUAL_COUNT_WORD = 0x3D35C4, 0x13A06002            # ... and movne r6, #2, outside
LIST_TABLE, LIST_TABLE_BYTES = 0xE40434, bytes((0, 1, 2, 4, 5, 6))      # the key set's page of each one listed
# The pages of signs, by the key set's number: the three of signs (the game's own or MH4G's), the accents of the west,
# the Greek and the Russian letters. The rest hold letters MH4U's font lacks.
LIST_PAGES = (0, 1, 2, 3, 6, 8)

PAGE_FOR_MODE, TAB_CALL = 0x3D3494, 0x3D3AF0            # FUN_003d38d0's call of FUN_003d3494
SCRIPT_SET, SCRIPT_JUMP, SCRIPT_WORD = 0x670D60, 0x6731B4, 0xEAFFF6E9   # FUN_006729b4's last jump, to FUN_00670d60
KEYS_MADE, PHONE_MADE, MADE_WORD = 0x672558, 0x676F24, 0xE12FFF32   # FUN_00670e8c, FUN_00675198: blx r2, the page set
PARTS_FREE, FREE_CALL = 0x3AE5B8, 0x3AE500              # FUN_003ae4ec's call of FUN_003ae5b8
FRAME, FRAME_WORD = 0x3D37D4, 0xE5900000                # FUN_003d374c: ldr r0, [r0], the keyboard, at the end
# uSwkbdLanguageSelectScene, then uSwkbdFullKeyScene (only when entry is through the menu).
MENU_SLOTS = {0xE63FE4: (0x425298, "japanese_keyboard_menu"), 0xE64004: (0x42598C, "japanese_keyboard_button"),
              0xE63FF8: (0x425800, "japanese_keyboard_closed")}
HOME_SLOT = {0xE62C4C: (0x3D2154, "japanese_keyboard_home")}

# What the mod's files must hold: the messages the Japanese
# keyboard asks for and MH4U's archives lack, by their name there -> MH4G's name. SWAPPED are those MH4U has a message
# of its own for, under MH4G's name: the block asks for these while the keyboard is Japanese (keyboard.c `japanese`).
# The Russian file has two of them for keys of its own: the game never opens it and it stays as it is.
SWAPPED = {f"sign_keytop_jp_0{page}": f"sign_keytop_0{page}" for page in range(3)} | {
    "qwerty_keytop_jp_s": "qwerty_keytop_s", "cell_keytop_jp": "cell_keytop_alpha",
    "cell_keytop_jp_c": "cell_keytop_alpha_c", "cell_input_jp": "cell_input_alpha",
    "cell_input_jp_c": "cell_input_alpha_c"}
KEY_MESSAGES = ("qwerty_keytop_jp", "qwerty_keytop_jp_c", "qwerty_eiji", "qwerty_hiragana", "qwerty_katakana",
                "qwerty_conv", "kana50_keytop_h", "kana50_keytop_h_daku", "kana50_keytop_h_handaku",
                "kana50_keytop_h_sute", "kana50_keytop_k", "kana50_keytop_k_daku", "kana50_keytop_k_handaku",
                "kana50_keytop_k_sute", "kana50_hiragana", "kana50_katakana", "kana50_dakuten", "kana50_handakuten",
                "kana50_sutegana", "kana50_bar", "kana50_conv", "kana50_space", "cell_input_hira", "cell_input_kata",
                "cell_keytop_hira", "cell_keytop_kata", "cell_l01", "cell_l02", "cell_conv", "cell_space",
                "cell_caps", "grid_conv")
MESSAGES = {name: name for name in KEY_MESSAGES} | SWAPPED
TAB_MESSAGE = "char_type_01"                            # the second tab's name, in every archive already
# What the bar of words can offer for kana without the Japanese dictionary, beyond kana: the numbers and the dates the
# predictor makes itself (its table at 0xE58FF0)
SUGGESTED = "〇一二三四五六七八九十百千万億時分年月日０１２３４５６７８９"
# The dictionary's files: MH4G's folder, and where the keyboard opens them once its region is Japan (FUN_0063e300:
# any region but Europe reads the American folder, in EUR too)
DICTIONARY_SOURCE = "system/swkbd/iwnn/JA_small"
DICTIONARY = "system/swkbd/iwnn_us/JA_small"
DICTIONARY_FILES = ("njcon.a", "32/dictionary_rg0_jp.a", "32/dictionary_rg1_jp.a", "32/njubase1.a", "32/njubase2.a",
                    "32/njfzk.a", "32/njtan.a", "32/njexyomi.a")


def _bytes(code: bytes | bytearray, at: int, size: int) -> bytes:
    return bytes(code[at - BASE_ADDRESS:at - BASE_ADDRESS + size])


def _patches() -> tuple[tuple[int, bytes, bytes], ...]:
    """(address, the game's bytes, the patch's) of the words that change without a hook."""
    last = len(LIST_PAGES) - 1
    words = ((TAB_OFF, TAB_OFF_WORD, NOP), (JAPANESE_COUNT, JAPANESE_COUNT_WORD, JAPANESE_COUNT_WORD & ~0xFF | last),
             (USUAL_COUNT, USUAL_COUNT_WORD, USUAL_COUNT_WORD & ~0xFF | last))
    return (*((at, old.to_bytes(4, "little"), new.to_bytes(4, "little")) for at, old, new in words),
            (TAB_PLACES, TAB_PLACES_BYTES, bytes(16)), (LIST_TABLE, LIST_TABLE_BYTES, bytes(LIST_PAGES)))


def supports_japanese_keyboard(code: bytes | bytearray) -> bool:
    """True if every site is MH4U's own (the canonical image of EUR or USA, not patched yet). MH4G's is not: its
    keyboard is the Japanese one already."""
    from core.game.executable.code_space import bl_target
    try:
        return all(_bytes(code, at, len(old)) == old for at, old, _ in _patches()) \
            and all(_bytes(code, a, 4) == struct.pack("<I", p) for a, (p, _) in (MENU_SLOTS | HOME_SLOT).items()) \
            and bl_target(code, TAB_CALL) == PAGE_FOR_MODE and bl_target(code, FREE_CALL) == PARTS_FREE \
            and all(_bytes(code, at, 4) == word.to_bytes(4, "little")
                    for at, word in ((SCRIPT_JUMP, SCRIPT_WORD), (KEYS_MADE, MADE_WORD), (PHONE_MADE, MADE_WORD),
                                     (FRAME, FRAME_WORD)))
    except (IndexError, ValueError):
        return False


def patch_japanese_keyboard(code: bytes, layout: Layout | None = None, *,
                            menu: bool = False, xx: bool = False) -> bytes:
    """`code` (MH4U's canonical executable, already through letters.patch_letters, whose block this one calls) with the
    Japanese keyboard. The run must also write the keyboard's files: without the messages the new keys have no letters,
    and the language's key would lie over the script keys."""
    if not supports_japanese_keyboard(code):
        raise CodeSpaceError("the Japanese keyboard: the keyboard's sites are not MH4U's (MH4G, or already patched)")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, BLOCK)
    layout.reserve(out, STATE)
    for at, (_, entry) in (MENU_SLOTS | (HOME_SLOT if menu else {})).items():
        if xx and at in HOME_SLOT:
            entry = "japanese_keyboard_home_xx"
        struct.pack_into("<I", out, at - BASE_ADDRESS, layout.symbol(BLOCK, entry))
    for at, _, new in _patches():
        if menu and at == USUAL_COUNT:
            continue
        out[at - BASE_ADDRESS:at - BASE_ADDRESS + len(new)] = new
    layout.hook(out, TAB_CALL, layout.symbol(BLOCK, "japanese_keyboard_tab"), calls=PAGE_FOR_MODE)
    layout.hook(out, SCRIPT_JUMP, layout.symbol(BLOCK, "japanese_keyboard_script"),
                original=SCRIPT_WORD.to_bytes(4, "little"), link=False)
    for site, entry in ((KEYS_MADE, "japanese_keyboard_keys"), (PHONE_MADE, "japanese_keyboard_phone")):
        layout.hook(out, site, layout.symbol(BLOCK, entry), original=MADE_WORD.to_bytes(4, "little"))
    layout.hook(out, FRAME, layout.symbol(BLOCK, "japanese_keyboard_frame"), original=FRAME_WORD.to_bytes(4, "little"))
    layout.hook(out, FREE_CALL, layout.symbol(BLOCK, "japanese_keyboard_free"), calls=PARTS_FREE)
    if menu and not xx:
        for site, original, entry in KANJI:
            layout.hook(out, site, layout.symbol(BLOCK, entry), calls=original)
    return bytes(out)


__all__ = ["BLOCK", "DICTIONARY", "DICTIONARY_FILES", "DICTIONARY_SOURCE", "LIST_PAGES", "MESSAGES", "STATE",
           "SUGGESTED", "SWAPPED", "TAB_MESSAGE", "patch_japanese_keyboard", "supports_japanese_keyboard"]
