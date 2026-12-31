"""On MH4G, MH4U's voices of the Chun-Li, Dante and Blanka Palico sets.

A Palico's voice is a sound bank in an archive of its own. A set's comes from its pieces: FUN_0030b480 by their ids (a
quest, the save) and FUN_002fdd38 by their models (the town) answer 1-9, and five places turn that into a row of the
tables of banks and archives. MH4G has sets 1-6 and nine rows. voices.s adds the three answers and the three rows, and
the run copies the three archives and the motions' sounds that have lines for them.
"""

import struct

from core.equipment.exclusives.other_game import OtherGame
from core.equipment.exclusives.pieces import pieces_for
from core.equipment.exclusives.room import VOICE_NAMES, VOICES_BYTES
from core.equipment.mhgen.sound import SOUND_REQUEST
from core.game.executable import session
from core.game.executable.code_space import BASE_ADDRESS, COND_NE, CodeSpaceError, Layout, branch_word
from core.game.files.arc import parse_arc, write_arc

CODE, DATA = "exclusive_voices_code", "exclusive_voices"
# MH4U's three sets, (body, head: None any) by home id, in the order of VOICE_NAMES: 7, 8 and 9, voices.s's ids
SETS = ((66, 65), (67, 158), (159, None))
IDS = ((214, 205), (211, 163), (212, None))
# MH4G's own addresses: its tables of nine paths, and the hooks (address, word, voices.s's label, the branch)
BANKS, ARCHIVES = 0xECD874, 0xF893E4
CALL, JUMP = {"link": True}, {}
HOOKS = (
    (0x2FB658, 0xE3A03000, "ex_voice_by_id", JUMP),
    (0x2F00C0, 0xE92D00F0, "ex_voice_by_model", JUMP),
    (0x2F1A84, 0xE3500006, "ex_voice_town", CALL),
    (0x2FEB84, 0xE3540006, "ex_voice_load", CALL),
    (0x2FEC64, 0xE3500006, "ex_voice_scene", CALL),
    (0xB9E150, 0xE3500006, "ex_voice_quest", CALL),
    (0xBA11E4, 0xE3500006, "ex_voice_archive", CALL),
    (0x1CEE14, 0x1A00001F, "ex_voice_cue", {"cond": COND_NE}),
)
MOTION_SOUNDS = 0x6E171A6E, "sound\\call\\otomo\\otomo"     # rMHSoundSequence: what each motion plays, and when
PALICO_ARC = "data/ot_base_0.arc"
ARCS = tuple(name.replace("\\", "/") + ".arc" for name in VOICE_NAMES)
PATHS = (*ARCS, PALICO_ARC)         # every file `files` gives


def patch_voices(code: bytearray, base: str, layout: Layout) -> None:
    """MH4G alone; MH4U has them, and MH4G's own exclusive sets have no voice."""
    if base != "mh4g":
        return
    ids = {(p.part, p.source): p.new_id for p in pieces_for(base) if p.group == "palico"}
    if tuple((ids["body", body], head and ids["head", head]) for body, head in SETS) != IDS:
        raise CodeSpaceError("the voiced Palico sets have other ids: voices.s holds them")
    layout.place(code, CODE)
    at = layout.address(DATA)
    names = at + 4 * len(VOICE_NAMES)
    data = b"".join(name.encode("ascii") + b"\0" for name in VOICE_NAMES)
    starts = [names + sum(len(name) + 1 for name in VOICE_NAMES[:i]) for i in range(len(VOICE_NAMES))]
    layout.place(code, DATA, (struct.pack(f"<{len(starts)}I", *starts) + data).ljust(VOICES_BYTES, b"\0"))
    for i in range(len(starts)):
        session.note_pointer(at + 4 * i)
    for table, label in ((BANKS, "ex_voice_banks"), (ARCHIVES, "ex_voice_archives")):
        struct.pack_into("<I", code, layout.symbol(CODE, label) - BASE_ADDRESS, (at - table) // 4)
    for site, word, label, branch in HOOKS:
        hook = struct.unpack("<I", branch_word(site, layout.symbol(CODE, label), **branch))[0]
        session.note_version_only("jpn_base", site, word, hook)


def files(base: OtherGame, other: OtherGame) -> dict[str, bytes]:
    """MH4G's new voice archives and its Palico archive with MH4U's sounds of the motions: RomFS path -> bytes. MH4U's
    table of those sounds is MH4G's with ten motions given the sets' lines. A voice's request takes its archive's name,
    so one string serves both tables."""
    if base.kind != "mh4g":
        return {}
    out = {}
    for name, path in zip(VOICE_NAMES, ARCS):
        arc = parse_arc(other.romfs.read_base("loc/" + path))
        request, = (e for e in arc.entries if e.type_hash == SOUND_REQUEST)
        request.name = name
        out[path] = write_arc(arc)
    arc, home = (parse_arc(game.romfs.read_base(PALICO_ARC)) for game in (base, other))
    entry, theirs = (next(e for e in a.entries if (e.type_hash, e.name) == MOTION_SOUNDS) for a in (arc, home))
    entry.data = theirs.data
    out[PALICO_ARC] = write_arc(arc)
    return out
