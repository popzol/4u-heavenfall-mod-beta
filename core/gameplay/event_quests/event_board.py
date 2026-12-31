"""Event quests from the game's files on the Gathering Hall's event board: the executable's side. Their files are
entries of quest01.arc, each named by its number and at most FILE_MAX
bytes; `patch_event_quests` takes the numbers and changes the update's executable so:

* the Hall's load list, as the run has it, goes on with the event quests' numbers (hall_list.add_event_quests; the
  titles' cache, FUN_006b2280, skips numbers from 60000 on by itself);
* FUN_0069b250, which puts each loaded quest on the board of its stars, leaves out every number from 20000 on: the
  game let 45001 and more through, where no quest of its lists is but the Guild Quests, left out before;
* the event board's pages made again when it opens, and our numbers taken at the counter as genuine: three calls into
  block `event_board` (event_board.c);
* FUN_00242f48, which posts an event quest with its file, sends the file's own size instead of 0x2000 bytes.

`patch_host_file` is in every build, so any two players of the mod hunt the same, on MH4U or on MH4G, whatever their
options: FUN_006ae8a4 and FUN_006b21c4, which find a loaded quest by its number, look from the last to the first. The
four places at the list's end hold the quests a room has posted, so a hunter who joins plays the file its host sent and
not another one of the same number (his own download, another game's quest). Block `host_file` (host_file.c) gives the
last place to the host of our own group, and takes the room's files out when the event board opens.

A build with the Caravan's quests in the Hall and no event quest of its own takes the second and third changes alone
(`patch_event_quests` without quests): the Hall's categories are made again there, and the player's downloads would
leave the event board for the boards of stars (B1036).

Update's executable only; every word is checked first. The version maps carry it to the other versions.
"""

import struct
from collections.abc import Sequence

from core.game.executable import session
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout
from core.gameplay.quests.hall_list import add_event_quests, hall_ids
from core.gameplay.quests.quest_lists import EVENT_FIRST, EVENT_QUEST_ROOM

BLOCK = "event_board"
HOST_BLOCK = "host_file"
IDS = "event_board_ids"
DATA = "event_board_data"

FILE_MAX = 0x2000           # an event quest's file: the room of a post and of the four places that receive it
EVENT_LAST = 60999          # the event board's own numbers: 61001-61999 are the Arena counter's, 62101 on the stories'
PAGE_ROOM = 64              # the numbers a page holds (FUN_0069caa8), the player's downloads included

# call site: (the game's function there, the function of event_board.c that stands in)
CALLS = {
    0x9D9168: (0x6AE940, "event_board_read_start"),     # FUN_009d90fc: the downloads' reading starts
    0x9D91AC: (0x69DFB0, "event_board_read_step"),      # FUN_009d90fc: a frame of it
    0x9B8678: (0x69D4C0, "event_board_genuine"),        # FUN_009b8544: a download's file is genuine
}

HOST_SET, HOST_SET_CALLS = 0x6B7650, 0x6B2EF0       # FUN_006b75d8: a sheet's file into one of the four last places
BOARD_OPENS = 0x9D9168                              # CALLS' first, for a build without block `event_board`

# words changed in place: site: (the update's word, ours)
STAR_BOUND = 0x69B344       # FUN_0069b250, with a number from 20000 on: `cmp fp, sb` (45000), lower is left out
FIND_FIRST = 0x6AE8D4       # FUN_006ae8a4: `mov r4, #0`, the first place looked at,
FIND_COUNT = 0x6AE8D8       # `ldr r0, [r6]`, the list's count (0: nothing found),
FIND_NEXT = 0x6AE92C        # and `add r4, r4, #1` (then goes on while the count is higher, unsigned)
BYTES_FIRST = 0x6B21F0      # FUN_006b21c4: the same search, for the file's bytes
BYTES_COUNT = 0x6B21F4
BYTES_NEXT = 0x6B224C
POST_SIZE = 0x2431C0        # FUN_00242f48: `mov r2, #0x2000`, the bytes copied (r0 the quest's rQuestData)
WORDS = {
    STAR_BOUND: (0xE15B0009, 0xE35B04FF),               # cmp fp, #0xFF000000
    FIND_FIRST: (0xE3A04000, 0xE5960000),               # ldr r0, [r6]
    FIND_COUNT: (0xE5960000, 0xE2404001),           # sub r4, r0, #1 (r0 still the count)
    FIND_NEXT: (0xE2844001, 0xE2444001),                # sub r4, r4, #1
    BYTES_FIRST: (0xE3A04000, 0xE5960000),
    BYTES_COUNT: (0xE5960000, 0xE2404001),
    BYTES_NEXT: (0xE2844001, 0xE2444001),
    POST_SIZE: (0xE3A02A02, 0xE5902068),                # ldr r2, [r0, #0x68]
}

HOST_FILE = (FIND_FIRST, FIND_COUNT, FIND_NEXT, BYTES_FIRST, BYTES_COUNT, BYTES_NEXT)

# The quest manager's field of its list's table, in the update's layout and in MH4G's, whose fields from + 0xDxxx on
# sit 0x808 lower (FUN_0069af48 there stores it at + 0xDDFC); event_board.c counts the others from it
LIST_TABLE = 0xE604
LIST_TABLE_BY_VERSION = {"jpn_base": 0xDDFC}


def _word(code: bytes, at: int) -> int:
    return struct.unpack_from("<I", code, at - BASE_ADDRESS)[0]


def supports_event_quests(code: bytes) -> bool:
    """Whether `code` has the calls and the words as the update's executable has them."""
    return len(code) > max(CALLS) - BASE_ADDRESS + 4 \
        and all(bl_target(code, at) == callee for at, (callee, _) in CALLS.items()) \
        and all(_word(code, at) == word for at, (word, _) in WORDS.items())


def patch_host_file(code: bytes, layout: Layout | None = None) -> bytes:
    """`code` (after patch_event_quests in a run that has it) whose joiners play the posted event quest from its host's
    file. As it was where the searches are not the update's."""
    if any(_word(code, at) != WORDS[at][0] for at in HOST_FILE):
        return code
    layout = layout or load_layout()
    out = bytearray(code)
    for at in HOST_FILE:
        struct.pack_into("<I", out, at - BASE_ADDRESS, WORDS[at][1])
    layout.place(out, HOST_BLOCK)
    layout.hook(out, HOST_SET, layout.symbol(HOST_BLOCK, "host_file_place"), calls=HOST_SET_CALLS)
    opens = CALLS[BOARD_OPENS][0]
    if bl_target(code, BOARD_OPENS) == opens:
        layout.hook(out, BOARD_OPENS, layout.symbol(HOST_BLOCK, "host_file_board"), calls=opens)
    return bytes(out)


def patch_event_quests(code: bytes, quests: Sequence[int] = (), layout: Layout | None = None) -> bytes:
    """`code` (the update's executable, extended) whose Gathering Hall has the event quests `quests` (their numbers, in
    the order a page shows those the game's own order lacks) on the event board; without any, only the player's
    downloads stay on it. Run it inside session.recording(), after new_quests.patch_new_quests and before
    caravan_hall.patch_caravan_hall, which reads the list."""
    if not supports_event_quests(code):
        raise CodeSpaceError("unexpected code at the event board or the quests' list: the event quests need the "
                             "update's executable (or it is already patched)")
    quests = list(quests)
    if len(quests) > EVENT_QUEST_ROOM:
        raise ValueError(f"{len(quests)} event quests: {EVENT_QUEST_ROOM} fit")
    if len(set(quests)) != len(quests) or any(not EVENT_FIRST <= quest <= EVENT_LAST for quest in quests):
        raise ValueError(f"event quests {quests}: different numbers from {EVENT_FIRST} to {EVENT_LAST}")
    layout = layout or load_layout()
    if there := set(hall_ids(code, layout)) & set(quests):
        raise ValueError(f"event quests already in the Hall's list: {sorted(there)}")
    out = bytearray(code)
    layout.place(out, BLOCK)
    layout.place(out, IDS, struct.pack(f"<{len(quests)}H", *quests).ljust(len(layout.block(IDS).data), b"\0"))
    layout.place(out, DATA, struct.pack("<I", LIST_TABLE))
    session.note_version_data(layout.address(DATA), LIST_TABLE_BY_VERSION)
    if quests:
        add_event_quests(out, quests, layout)
    for at, (callee, function) in CALLS.items():
        layout.hook(out, at, layout.symbol(BLOCK, function), calls=callee)
    for at in (STAR_BOUND, POST_SIZE) if quests else (STAR_BOUND,):
        struct.pack_into("<I", out, at - BASE_ADDRESS, WORDS[at][1])
    return bytes(out)
