"""The labels of MH4G's own keyboard in the English translation. Klark231's patch writes its labels over the Japanese
ones without moving anything, so they had to be as
short: here the file of messages is made again with whole ones, those of MH4U's keyboard, and the executable gives them
the letters they take. The game in Japanese keeps its own."""

from dataclasses import replace

from core.game.executable import session
from core.game.files.arc import parse_arc, write_arc
from core.game.files.text import skmt

ARCHIVE = "system/swkbd/archive/Common.arc"
MESSAGES = r"system\swkbd\message\swkbd_JP_Japanese"

LABELS = {
    "char_type_01": "Kana", "char_type_02": "Symbol", "char_type_03": "Mobile",         # the tabs beside ABC
    "qwerty_eiji": "ABC",                                                               # the key beside かな and カナ
    "cell_l01": "あいう",                                                                # over アイウ, Abc and 123
    "kana50_space": "Space", "cell_space": "Space",
    "bottom_2btn_cancel": "Cancel", "bottom_3btn_cancel": "Cancel",     # (the patch's ran into the next message)
}

# The letters each layout of the keyboard draws at most (its +0x134): in MH4G those of the Japanese labels, and past
# them the first and the last are not drawn. MH4G's own address of the number, its word and the one that fits LABELS.
LETTERS = {
    "tabs": (0x3BD5E8, 0xE3A0700C, 0xE3A07020),             # FUN_003d2154: 12, and 32 as MH4U's
    "tabs_of_letters": (0x3E3C60, 0xE3A0800C, 0xE3A08020),  # FUN_003fe0f0, the keyboard with only the letters: the same
    "kana50": (0x64B338, 0xE3A09041, 0xE3A09048),           # FUN_0066ea9c: 65
    "cell": (0x651C90, 0xE3A0303E, 0xE3A03046),             # FUN_00675198, the phone's keys: 62
}


def note_letters() -> None:
    """The letters LABELS take, for the executable of a run of MH4G in English."""
    for at, word, more in LETTERS.values():
        session.note_version_only("jpn_base", at, word, more)


def whole_labels(archive: bytes) -> bytes:
    """MH4G's keyboard archive, translated, with LABELS."""
    arc = parse_arc(archive)
    entry = next(e for e in arc.entries if e.name == MESSAGES and e.type_hash == skmt.SKMT_TYPE_HASH)
    messages = skmt.parse_skmt(entry.data)
    entry.data = skmt.build_skmt({name: replace(message, text=LABELS.get(name, message.text.split("\0")[0]))
                                  for name, message in messages.items()})
    return write_arc(arc)
