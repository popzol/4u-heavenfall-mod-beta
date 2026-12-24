/* The game's sound as the jukebox's town units read it (jukebox.c the engine, jukebox_area.c the area change): the sound
 * manager's fields, player 0's record and the driver's calls.
 *
 * Build: tools/build/build_code_space.py (devkitARM), which places and links it.
 */
#ifndef JUKEBOX_SOUND_H
#define JUKEBOX_SOUND_H

#include "jukebox_lists.h"

/* the game's functions and variables (blocks.py GAME_SYMBOLS) */
extern u32 sound_driver;                        /* the variable holding the sound driver */
void sound_request_play(u32 driver, u32 handle, u32 request, int set, int a, int b);     /* FUN_00bcacbc */
void music_stop(u8 *manager, u8 *record, int state, int ms);                /* FUN_003069e8 */

#define W(p, off) (*(volatile u32 *)((u8 *)(p) + (off)))
#define B(p, off) (*(volatile u8 *)((u8 *)(p) + (off)))

/* the sound manager */
#define LOBBY_HANDLE 0x168C             /* u32: the queue bgm_lob */
#define PLAYER0 0x169C                  /* player 0's record: +0 in use, +1 state, +4 queue, +8 request */
#define RECORD_STATE 1
#define RECORD_QUEUE 4
#define RECORD_REQUEST 8
#define PLAYING 0xC                     /* the record's state of a town theme */
#define STOPPING 0xD
#define LOBBY_QUEUE 6
#define ANY_SET -1

/* player 0 plays `request` of bgm_lob, not fading out */
static inline int plays_request(const u8 *record, u32 request)
{
    return B(record, 0) && B(record, RECORD_STATE) == PLAYING && B(record, RECORD_QUEUE) == LOBBY_QUEUE
           && W(record, RECORD_REQUEST) == request;
}

#endif
