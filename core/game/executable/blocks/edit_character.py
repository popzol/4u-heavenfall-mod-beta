"""Edit Character and Edit Palico in the executable (gameplay/edit_character/)."""

from .spec import RESIDENT, TOWN, BlockSpec, VariableSpec

EDIT_CHARACTER = "edit_character"

# edit_character.h struct edit_data
EDIT_DATA_SIZE = 2 * (2 + 2 + 3 + 1) + 4 * 2 * 5 + 2 * 4 + 4 * 3
EDIT_STATE_SIZE = 64            # edit_trip.c struct edit_state

EDIT_CHARACTER_BLOCKS = (
    BlockSpec("edit_trip", EDIT_CHARACTER, "gameplay/edit_character/edit_trip.c", region="ext", scene=RESIDENT,
              resident="the town asks for the edit, the title's scenes run it and the town takes it back"),
    BlockSpec("edit_box", EDIT_CHARACTER, "gameplay/edit_character/edit_box.c", align=8, scene=TOWN,
              units=("interface/screen_kit/screen_kit.c",)),
    BlockSpec("edit_character_data", EDIT_CHARACTER, size=EDIT_DATA_SIZE, region="ext", values=True, scene=RESIDENT,
              resident="read in the town and in the title's scenes"),
)
EDIT_CHARACTER_VARIABLES = (
    # Whose edit is on, and what the town is given back after it
    VariableSpec("edit_state", EDIT_CHARACTER, EDIT_STATE_SIZE, region="ext_vars"),
)
