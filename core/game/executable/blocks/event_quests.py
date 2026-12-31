"""Event quests from the game's files on the event board (gameplay/event_quests/): packed after the other features of
every edition, so that they move none of them."""

from core.game.executable.blocks.spec import RESIDENT, TOWN, BlockSpec
from core.gameplay.quests.quest_lists import EVENT_HALL_LIST, EVENT_QUEST_ROOM, HALL_LIST_LENGTH, NEW_QUEST_ROOM

EVENT_QUESTS = "event_quests"

EVENT_QUEST_BLOCKS = (
    # The event board's pages and the counter's test of a download, under aVillage's move
    BlockSpec("event_board", EVENT_QUESTS, "gameplay/event_quests/event_board.c", align=8, scene=TOWN),
    # The Hall's load list as the run has it, then the event quests, when new quests moved it (the game's word that
    # names it is read by FUN_0069af48, under aVillage's move)
    BlockSpec(EVENT_HALL_LIST, EVENT_QUESTS, size=2 * (HALL_LIST_LENGTH + NEW_QUEST_ROOM + EVENT_QUEST_ROOM + 1),
              values=True, scene=TOWN, read_in=(TOWN,)),
    BlockSpec("event_board_ids", EVENT_QUESTS, size=2 * (EVENT_QUEST_ROOM + 1), values=True, scene=TOWN),
    BlockSpec("event_board_data", EVENT_QUESTS, size=4, region="ext", values=True, scene=RESIDENT,
              resident="a version's data word (MH4G's quest manager field), which the rebase writes in the executable"),
    # The file a posted event quest is played from, in every build
    BlockSpec("host_file", EVENT_QUESTS, "gameplay/event_quests/host_file.c", region="ext", scene=RESIDENT,
              resident="in every build of both editions, those without the town's pack too"),
)
