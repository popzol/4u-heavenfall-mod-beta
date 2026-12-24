/* The player's own songs, for the rest of the mod: which custom
 * track ids the player has filled, and their names, from the index `rom:/sound/bgm/custom/songs.bin` that the
 * player's program writes beside the songs. The block `custom_songs_code` is resident: the town's Jukebox and a
 * fight's pick both call it, on the main thread.
 *
 * The index is read once a session, at the first call of any function here; without one, or with one that is not
 * whole, there are no custom songs. A song's own file is opened once a session, the first time custom_song_usable is
 * asked about it; a list of the songs needs only the names and opens no song's file, and custom_song_state says
 * whether the question would open one.
 *
 * Only a build with the block placed may call these (custom/patch.py ensure_custom_songs: battle music places it).
 */
#ifndef CUSTOM_SONGS_H
#define CUSTOM_SONGS_H

/* The track ids: slot n is CUSTOM_SONGS_FIRST + n. Saved in playlists and assignments, never changed
 * (curated/custom_songs.json; core/game/data/released/ids.json); patch.py checks them against the first */
#define CUSTOM_SONGS_FIRST 384
#define CUSTOM_SONGS_SLOTS 128
#define CUSTOM_SONGS_NAME_UNITS 24      /* the longest name, UTF-16 units */

/* 1 when the track can be played: a custom id whose slot the index marks used and whose file's header is right. The
 * first question about a slot opens its file (a few milliseconds); the answer is kept for the session. Ask it before
 * a song is played, not for every row of a list. 0 for any other track id. */
int custom_song_usable(int track);

/* What is known of a custom track without opening its file: CUSTOM_SONG_NO, no song or one found wrong (any other
 * track id too); CUSTOM_SONG_YES, custom_song_usable said 1; CUSTOM_SONG_UNASKED, it would open the file now. */
enum { CUSTOM_SONG_NO = 0, CUSTOM_SONG_YES = 1, CUSTOM_SONG_UNASKED = 2 };
int custom_song_state(int track);

/* The name of a custom track, `*length` UTF-16 units (0 to CUSTOM_SONGS_NAME_UNITS, no 0 after them), in memory that
 * stays; 0, and *length 0, for an id whose slot is unused, or whose file was found wrong. Opens no song's file: the
 * test of whether a list shows the track. */
const unsigned short *custom_song_name(int track, int *length);

/* The tracks custom_song_name has a name for. */
int custom_songs_count(void);

#endif
