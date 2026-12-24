/* The jukebox's song through an area change (music/jukebox/patch.py AREA_CALLS):
 * a move between two places of the town scene, FUN_00b7c4dc, stops every player of the sound manager, waits until none
 * is in use, loads the place and lets the town's step ask for its theme again. When the place arrived at plays the song
 * playing now, the song is left alone: player 0's record is hidden (its first byte 0) from the game's stop and from its
 * wait, so both pass over it, and the town's step then finds its request already playing.
 *
 *   - jukebox_area_leave, for the call of FUN_003119b0: decides it (song_goes_on) and stops the other players.
 *   - jukebox_area_wait, for the call of FUN_003042a0, each frame until it answers 1.
 *   - jukebox_area_arrive, for the call of FUN_00311598: the town's step runs again. The song's level becomes the new
 *     place's (a room's music is lower), and a song with no loop that ended during the load gives way to the next.
 *   - jukebox_area_event, for the call of FUN_002b3f04, made instead when an event waits at the arrival: the song is
 *     faded out, as the game's own music is.
 *
 * Build: tools/build/build_code_space.py (devkitARM), which places and links it.
 */
#include "jukebox_sound.h"

/* the game's functions and variables (blocks.py GAME_SYMBOLS) */
extern u8 *lobby_scene;                         /* the variable holding the town scene */
extern u8 *sound_control;                       /* the variable holding the sound manager */
void area_sound_stop(u8 *manager, int how);     /* FUN_003119b0 */
int area_sound_wait(u8 *manager);               /* FUN_003042a0 */
void area_sound_resume(u8 *manager);            /* FUN_00311598 */
void area_event_start(void *game);              /* FUN_002b3f04 */
int caravan_movie(u8 *lobby);                   /* FUN_00a2e640: the movie of a trip between villages, 0: none */

/* the town scene */
#define KIND 0x978B                     /* u8: the place's kind */
#define KIND_NEXT 0x978C                /* u8: the kind the area change goes to */
#define KIND_BEFORE 0x978D              /* u8: the kind it left, once the new place is KIND */
#define KINDS 17
/* bgm_lob's control requests: the level of the voices playing (hub_music.md, "The commands") */
#define LEVEL_ROOM 1                    /* 50 % in 1 s */
#define LEVEL_FULL 2                    /* 100 % in 1 s */

/* each kind's own request of bgm_lob, as FUN_00304990 picks it (hub_music.md, "Place -> request"; Harth's of later in
   the story and the Gathering Hall's first of six: a catalogue replaces all of a place's or none) */
static const u8 kind_request[KINDS] = {
    0, 0x21, 0x0D, 0x0D, 0x0F, 0x0F, 0x11, 0x11, 0x12, 0x13, 0x13, 0x14, 0x21, 0x32, 0x36, 0x33, 0x32,
};

static int is_room(int kind)
{
    return kind == 3 || kind == 5 || kind == 7 || kind == 10 || kind == 16;
}

static int song_plays(const u8 *manager)
{
    return S->current != 0 && plays_request(manager + PLAYER0, S->current);
}

/* the song playing is the one the next place will ask for, with nothing on the way that has music of its own */
static int song_goes_on(const u8 *manager)
{
    u8 *lobby = lobby_scene;
    if (!lobby || jukebox_off() || S->listen || !song_plays(manager))
        return 0;
    int next = B(lobby, KIND_NEXT);
    return next < KINDS && jukebox_replaced(kind_request[next]) && (caravan_movie(lobby) & 0xFFFF) == 0;
}

void jukebox_area_leave(u8 *manager, int how)
{
    S->keep = (u8)song_goes_on(manager);
    if (S->keep)
        B(manager, PLAYER0) = 0;
    area_sound_stop(manager, how);
    if (S->keep)
        B(manager, PLAYER0) = 1;
}

int jukebox_area_wait(u8 *manager)
{
    int hidden = S->keep && song_plays(manager);        /* the record is freed as usual when its voice ends */
    if (hidden)
        B(manager, PLAYER0) = 0;
    int done = area_sound_wait(manager);
    if (hidden)
        B(manager, PLAYER0) = 1;
    return done;
}

void jukebox_area_arrive(u8 *manager)
{
    u8 *lobby = lobby_scene;
    area_sound_resume(manager);
    if (S->keep && song_plays(manager) && lobby) {
        int room = is_room(B(lobby, KIND));
        if (room != is_room(B(lobby, KIND_BEFORE)))
            sound_request_play(sound_driver, W(manager, LOBBY_HANDLE), room ? LEVEL_ROOM : LEVEL_FULL, ANY_SET, 0, 0);
    } else if (S->keep && !B(manager, PLAYER0) && S->current && S->seen == S->current && S->samples) {
        jukebox_move_on();              /* S->samples: a song with no loop */
    }
    S->keep = 0;
}

void jukebox_area_event(void *game)
{
    if (S->keep && song_plays(sound_control))
        music_stop(sound_control, sound_control + PLAYER0, STOPPING, -1);
    S->keep = 0;
    area_event_start(game);
}
