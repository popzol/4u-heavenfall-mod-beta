"""Game symbols of Edit Character's box (gameplay/edit_character/edit_box.c)."""

GAME_SYMBOLS: dict[str, int] = {
    "box_close_forced": 0x9C9FB8,       # FUN_009c9ee0: the box closed by an event (r4 the menu, r5 the scene): returns
    "box_state_drawn": 0x9FD96C,        # FUN_009fd87c: its states' commands done (r4 the menu, r5 the scene)
}
