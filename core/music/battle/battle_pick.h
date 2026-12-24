/* The pick of a fight's song:
 * the data the build writes (core/music/battle/patch.py) and the state, both resident. The C is battle_pick.c, the
 * hooks' stubs battle_pick.s.
 */
#ifndef BATTLE_PICK_H
#define BATTLE_PICK_H

/* included after ../jukebox/jukebox.h, which has u8, u16 and u32 */

#define BATTLE_TRACK_ROOM 512           /* track ids the request table holds (the Jukebox's room) */
#define BATTLE_NO_REQUEST 0xFFFF        /* a track the build lacks */
#define BATTLE_SHARED 4                 /* room of shared[] */
#define BATTLE_LIST 8                   /* room of each list of monsters */

/* The calls of the theme function FUN_0030e16c the pick stands at */
enum { BATTLE_WEIGH = 0, BATTLE_RECORD = 1, BATTLE_PLAY = 2, BATTLE_SITES };

/* The block battle_music_calls: what each site called before the pick: the game's function, or monster_phases' wrap */
typedef void (*battle_theme)(u8 *manager, u32 id, u8 *queue, u32 *request);
extern const battle_theme battle_music_calls[BATTLE_SITES];

/* The block battle_music_data */
struct battle_data {
    u16 requests[BATTLE_TRACK_ROOM];    /* each track id's request of bgm_bat, BATTLE_NO_REQUEST: none */
    u16 silent;                         /* the silent marker's request: weighed, never played */
    u16 default_track;                  /* played where the game has no battle music; 0: none */
    u16 first_custom, custom_slots;     /* the player's own songs' track ids */
    u8 monsters[32], maps[8];           /* a bit per id with a row: id n is bit n % 8 of byte n / 8 */
    u8 shared[BATTLE_SHARED][2];        /* a second body's id and the id whose row it follows; one fight */
    u8 own_song_only[BATTLE_LIST];      /* monsters only their own assignment gives a song */
    u8 map_queue_themes[BATTLE_LIST];   /* monsters whose own theme is a request of the map's queue */
};                                      /* a list ends at its room or at id 0 */
_Static_assert(sizeof(struct battle_data) == BATTLE_MUSIC_DATA_SIZE, "blocks constants, patch.py data_block");
extern const struct battle_data battle_music_data;

/* A fight's song from a playlist: it belongs to the monster's instance (both of Ahtal-Ka's bodies: one) */
#define BATTLE_SLOTS 8
struct battle_slot {
    u16 key;                            /* the instance, or BATTLE_ONE_FIGHT */
    u8 queue;                           /* the game's own answer when the song was drawn: another is a new phase */
    u8 flags;                           /* BATTLE_USED, BATTLE_FRESH */
    u16 request;
    u16 song;                           /* its request of bgm_bat */
};
#define BATTLE_CHECKS 2                 /* files of the player's own songs one call may open: the choice, the draw */
#define BATTLE_ONE_FIGHT 0xFFFE         /* no monster's instance */
#define BATTLE_USED 1
#define BATTLE_FRESH 2                  /* drawn at the play call: the record call that follows keeps it */

/* A playlist's round: apart from the town's. It goes on from quest to quest until the game is closed or another
 * hunter is loaded; with the block's HFBM_START_OVER every quest begins a new one */
struct battle_round {
    u32 played[2];                      /* a bit per song of the playlist already drawn */
    u32 last;                           /* the last song drawn, its index + 1; 0 none */
};
_Static_assert(JUKEBOX_SONGS <= 64, "a round's bits");

/* The variable battle_music_state */
struct battle_state {
    struct battle_slot slots[BATTLE_SLOTS];
    struct battle_round rounds[JUKEBOX_PLAYLISTS];
    u16 next_slot;                      /* the oldest slot, the next one taken */
    u16 checks;                         /* own songs' files the call running may still open (BATTLE_CHECKS) */
    u32 playing;                        /* the request the play call was last given for a playlist; 0 none */
    u32 random;                         /* the shuffle's generator: kept from quest to quest */
    u8 owner[8];                        /* the id of the hunter the rounds are of */
};
_Static_assert(sizeof(struct battle_state) == BATTLE_MUSIC_STATE_SIZE, "blocks constants");
extern struct battle_state battle_music_state;

/* The hooks' entries */
void battle_pick(u8 *manager, u32 id, u8 *queue, u32 *request, u32 entry, u32 site);    /* the theme sites' stubs */
int battle_breaks_silence(const u8 *em);        /* battle_engage_stub: a monster the game keeps silent engages */
u32 battle_map_record(u32 handle, u32 request); /* 0x30642C, in place of FUN_00cebbdc */
void battle_quest_start(u8 *manager);           /* 0x301C30, in place of FUN_00301880 */

#endif
