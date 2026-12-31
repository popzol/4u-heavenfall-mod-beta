"""Game symbols of Edit Character's trip (gameplay/edit_character/edit_trip.c)."""

GAME_SYMBOLS: dict[str, int] = {
    "dti_new_game": 0x108258C,              # aNewGame's class: the character creation's scene
    "felyne_story_locked": 0xC21AD8,        # FUN_00c21ad8(save): the story keeps the main Palico away
    "local_player_hunter": 0xA09C78,        # FUN_00a09c78(town): the hunter played here
    "player_info_build": 0xC25D48,          # FUN_00c25d48(save, info): the hunter's info from the save
    "town_depart_check": 0xB7C294,          # FUN_00b7c294(town): 1 when it ends now, its next state written
    "scene_request_event": 0x2B5B30,        # FUN_002b5b30(game control, kind): the director's next scene is aEvent
    "scene_request_lobby": 0x2AFBE8,        # FUN_002afbe8(game control): ... is the town
    "area_stack_pop": 0x642D3C,             # FUN_00642d3c(scenes): the next scene is the one below
    "area_set_next": 0x642C54,              # FUN_00642c54(scenes, class): ... is one of that class
    "town_travel_restore": 0x2B4238,        # FUN_002b4238(game control): the hunter back where the Gallery's trip began
    "title_start": 0x5DC998,                # FUN_005dc998(title), aDemo's slot 7
    "title_slots_read": 0x5D8444,           # FUN_005d8444(title, pressed): the save files into the title and the save
    "creation_scene_start": 0xB7B1DC,       # FUN_00b7b1dc(creation), aNewGame's slot 7
    "creation_hunter_step": 0xB78AB8,       # FUN_00b78ab8(creation): 0 goes on, 1 accepted, -1 left
    "creation_felyne_step": 0xB781B0,       # FUN_00b781b0(creation): 0 goes on, 1 accepted, 2 left
    "creation_camera_set": 0xB74748,        # FUN_00b74748(creation, view, frames)
    "creation_hunter_accepted": 0xB79B30,   # in FUN_00b7961c, past the new save it makes: the menu ends accepted
    "save_data_new": 0xC1F50C,              # FUN_00c1f50c(save): empties the save in memory for a new game
    "felyne_from_compact": 0xC24A88,        # FUN_00c24a88(save, compact, kind): the main Palico made new
    "lobby_clear_town": 0x65E58C,           # FUN_0065e58c(loader): the hunters of the scene go
    "lobby_hunter_ready": 0x660594,         # FUN_00660594(loader, slot): none of a hunter's files is still loading
    "lobby_party_step": 0x660AD0,           # FUN_00660ad0(loader): a frame of their loading
    "felyne_model_dress": 0x696468,         # FUN_00696468(loader, felyne, gear, how): from its record
    "creation_felyne_model": 0xB7A124,      # FUN_00b7a124(creation): the Palico's model, a frame
    "creation_bar_colour_at": 0x5A1A50,     # FUN_005a1a50(colour, panel): the skin bar's where its slider is
    "message_open": 0xAE2E14,               # FUN_00ae2e14(renderer, group, pane, file, message, how)
    "own_card_refresh": 0xC20AC0,           # FUN_00c20ac0(save, slot, how): the own Guild Card from the save
}
