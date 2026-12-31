"""The Gathering Hall's load list as a run's executable has it, wherever its patches moved it (docs/gameplay/
new_quest.md, "Load lists")."""

import struct
from collections.abc import Sequence

from core.game.executable import session
from core.game.executable.canonical import TRAP
from core.game.executable.code_space import BASE_ADDRESS, REGIONS, CodeSpaceError, Layout
from core.gameplay.quests.quest_lists import (
    EVENT_HALL_LIST, EVENT_QUEST_ROOM, HALL_LIST, HALL_LIST_LENGTH, HALL_LIST_WORDS, NEW_QUEST_HALL_LIST,
)


def quest_ids(data: bytes, offset: int, length: int) -> list[int]:
    """The u16 ids at `offset` of `data` up to their 0 (at most `length`)."""
    ids = []
    for k in range(length):
        quest = struct.unpack_from("<H", data, offset + 2 * k)[0]
        if quest == 0:
            break
        ids.append(quest)
    return ids


def hall_ids(code: bytes, layout: Layout) -> list[int]:
    """The Hall's load list as `code` has it: the game's table, new_quests' block or the event quests' (read from the
    run's image of the town's pack, inside session.recording()). A version whose word naming the table is a hole of its
    map (TRAP in the canonical image) loads the game's table, the same ids (a run of the map)."""
    table = struct.unpack_from("<I", code, HALL_LIST_WORDS[0] - BASE_ADDRESS)[0]
    if table in (HALL_LIST, TRAP):
        return quest_ids(code, HALL_LIST - BASE_ADDRESS, HALL_LIST_LENGTH + EVENT_QUEST_ROOM)
    block = next((layout.blocks[name] for name in (NEW_QUEST_HALL_LIST, EVENT_HALL_LIST)
                  if name in layout.blocks and layout.blocks[name].address == table), None)
    if block is None:
        raise CodeSpaceError(f"the Hall's quest list is at {table:#x}: neither the game's nor a block of the mod's")
    region = REGIONS[block.region]
    notes = session.current()
    image = notes.packs.get(region.pack) if notes is not None else None
    if image is None:
        raise CodeSpaceError(f"{block.name} is in pack {region.pack}: run the patcher inside session.recording()")
    return quest_ids(image, block.address - region.start, len(block.data) // 2)


def add_event_quests(code: bytearray, quests: Sequence[int], layout: Layout) -> None:
    """`quests` (at most EVENT_QUEST_ROOM) after the ids of the Hall's load list. The game's own list goes on in its
    place, over the downloads' that nothing loads: the port's builder refuses a mod that moves it (its
    HALL_QUEST_TABLE). One that new_quests moved goes whole to
    block EVENT_HALL_LIST, and the word FUN_0069af48 reads names it."""
    ids, word = hall_ids(code, layout), HALL_LIST_WORDS[0] - BASE_ADDRESS
    values = struct.pack(f"<{len(ids) + len(quests) + 1}H", *ids, *quests, 0)
    if struct.unpack_from("<I", code, word)[0] in (HALL_LIST, TRAP):
        code[HALL_LIST - BASE_ADDRESS:HALL_LIST - BASE_ADDRESS + len(values)] = values
        return
    size = len(layout.block(EVENT_HALL_LIST).data)
    if len(values) > size:
        raise CodeSpaceError(f"{EVENT_HALL_LIST}: {len(values) // 2} numbers for a block of {size // 2}")
    layout.place(code, EVENT_HALL_LIST, values.ljust(size, b"\0"))
    struct.pack_into("<I", code, word, layout.address(EVENT_HALL_LIST))
