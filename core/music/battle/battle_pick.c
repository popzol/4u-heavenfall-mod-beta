/* The song a fight plays.
 *
 * The game asks FUN_0030e16c(manager, monster id, &queue, &request) for a monster's theme at three places of a fight;
 * battle_pick stands at each (battle_pick.s) and lets it answer first, then:
 *
 *   - the weighing (FUN_00308744, every engaged monster, every frame): the game's answer stays, so the monster keeps
 *     its own priority; where the game has nothing to play and we do, the silent marker gives it a field theme's;
 *   - the record (FUN_002fa778, event 7, once as a fight's music is taken up) and the play (the same, every frame):
 *     the assigned song's (bgm_bat, request). The game then starts, stops, keeps the place of and resumes it as it
 *     does its own themes.
 *
 * A playlist's song belongs to the monster's instance: a new one is drawn when the game itself has forgotten the fight
 * (its resume table no longer holds the song) or when the game's own answer changes, which is a phase.
 *
 * The assignments come from battle_block_now (save/c/battle_block.h), the playlists from the Jukebox's copy of the
 * Guild Card's block, both read only and only while they are the loaded hunter's. Every other site is in the header.
 *
 * PC port: plain C; the stubs in battle_pick.s are the only assembly.
 * Build: tools/build/build_code_space.py (devkitARM), which places and links it.
 */
#include "../jukebox/jukebox_lists.h"
#include "../../interface/mod_settings/launcher_options.h"
#include "../../save/c/battle_block.h"
#include "../custom/custom_songs.h"
#include "battle_pick.h"

/* no memset calls out of the byte loops (no libc here) */
#pragma GCC optimize("no-tree-loop-distribute-patterns")

/* the game's functions and variables (blocks GAME_SYMBOLS) */
u32 strq_request(u32 handle, u32 request);      /* FUN_00cebbdc: the queue's record of the request, 0: none */
void monster_table_reset(u8 *manager);          /* FUN_00301880 */
extern u8 *sound_control;                       /* the variable holding the sound manager */
extern u8 *game_control;                        /* the variable holding the game control */
extern u8 *sound_driver;                        /* the variable holding the sound driver */

#define U8(p, off) (*(volatile u8 *)((p) + (off)))
#define U16(p, off) (*(volatile u16 *)((p) + (off)))
#define U32(p, off) (*(volatile u32 *)((p) + (off)))

/* the sound manager (battle_pick.md) */
#define QUEUES 0x1674                   /* the queues' handles by number: 0 bgm_com, 1 the map's, 2 bgm_bat ... */
#define QUEUE_COUNT 9                   /* FUN_00306d6c's cases */
#define MAP_QUEUE 1
#define BATTLE_QUEUE 2
#define NO_QUEUE 0xFF                   /* the answer "no theme": another body plays it */
#define FIELD_THEME 0x0B                /* a map's queue's theme for the monsters without one of their own */
#define PLAYER0 0x169C                  /* its record: + 0 in use, + 4 the queue, + 8 the request */
#define RESUME 0x1700                   /* the fights' places: + 0 1 in use, + 2 the instance, + 4 queue, + 8 request */
#define RESUME_ENTRIES 4
#define RESUME_SIZE 0x10
#define MONSTERS 0x1748                 /* the monster table: + 0 the id, + 4 the instance */
#define MONSTER_ENTRIES 4
#define MONSTER_SIZE 12
#define NO_INSTANCE 0xFFFF              /* the monster of the entry is dead */

#define EM_ID 0x1C0                     /* u8 in a monster's work: its id */
#define MAP_NUMBER 0xC8C                /* in the game control: the map (its low byte) */
#define DRIVER_CLOCK 0x933C             /* u32 in the sound driver: milliseconds */

#define T (&battle_music_data)
#define B (&battle_music_state)

/* What an assignment comes to: 0 nothing playable, a request of bgm_bat, or PLAYLIST_CHOICE + a playlist */
#define PLAYLIST_CHOICE 0x10000

static int has_bit(const u8 *bits, u32 room, u32 n)
{
    return n < room * 8 && bits[n >> 3] >> (n & 7) & 1;
}

static int listed(const u8 *ids, u32 id)
{
    for (int i = 0; i < BATTLE_LIST && ids[i]; i++)
        if (ids[i] == id)
            return 1;
    return 0;
}

/* The id whose row the monster follows; *shared: the two bodies are one fight */
static u32 row_of(u32 id, int *shared)
{
    *shared = 0;
    for (int i = 0; i < BATTLE_SHARED && T->shared[i][0]; i++) {
        if (T->shared[i][0] == id || T->shared[i][1] == id)
            *shared = 1;
        if (T->shared[i][0] == id)
            return T->shared[i][1];
    }
    return id;
}

/* ---- what can play ---------------------------------------------------------------------------------------------- */

/* The track's request in the loaded battle queue, 0 when the build, the queue or (MH XX's songs of an Android build)
 * the launcher lacks it. Of one of the player's own songs it says nothing more: own_state */
static u32 queue_request(u8 *manager, u32 track)
{
    u32 handle = U32(manager, QUEUES + 4 * BATTLE_QUEUE);

    if (!handle || track == 0 || track >= BATTLE_TRACK_ROOM || T->requests[track] == BATTLE_NO_REQUEST)
        return 0;
    if (D->launcher && D->requests[track] != JUKEBOX_NO_REQUEST && D->requests[track] & JUKEBOX_XX_SONG
            && launcher_turned_off(LAUNCHER_OFF_XX_SONGS))
        return 0;
    return strq_request(handle, T->requests[track]) ? T->requests[track] : 0;
}

/* CUSTOM_SONG_* of a track, without opening a file: a song of the catalogue is always CUSTOM_SONG_YES */
static int own_state(u32 track)
{
    return track - T->first_custom < T->custom_slots ? custom_song_state((int)track) : CUSTOM_SONG_YES;
}

/* The track's request, 0 when it cannot play now. An own song's file is opened at the first question about it, and a
 * call opens at most BATTLE_CHECKS: past them an unasked song cannot play, and a later call asks for it */
static u32 track_request(u8 *manager, u32 track)
{
    u32 request = queue_request(manager, track);
    int state = request ? own_state(track) : CUSTOM_SONG_NO;

    if (state == CUSTOM_SONG_UNASKED && B->checks) {
        B->checks--;
        state = custom_song_usable((int)track) ? CUSTOM_SONG_YES : CUSTOM_SONG_NO;
    }
    return state == CUSTOM_SONG_YES ? request : 0;
}

/* The Jukebox's playlist `list` when the copy in memory is the loaded hunter's (jukebox_save.c), else 0. The town's
 * jukebox_check_owner would empty another hunter's copy; here it is only not used */
static const struct jukebox_playlist *playlist_now(u32 list)
{
    const u8 *hunter = jukebox_hunter();

    if (!hunter || !S->owned)
        return 0;
    for (int i = 0; i < 8; i++)
        if (S->owner[i] != hunter[i])
            return 0;
    return playlist((int)list);
}

/* What the assignment comes to now. A playlist needs one song that plays: one known to, before any file is opened */
static u32 choice_of(u8 *manager, u32 assignment)
{
    if (!(assignment & HFBM_PLAYLIST))
        return track_request(manager, assignment);
    u32 list = assignment - HFBM_PLAYLIST;
    const struct jukebox_playlist *p = list < HFBM_PLAYLISTS ? playlist_now(list) : 0;
    for (int ask = 0; p && ask < 2; ask++)
        for (int i = 0; i < songs_in(p); i++)
            if ((ask || own_state(p->songs[i]) == CUSTOM_SONG_YES) && track_request(manager, p->songs[i]))
                return PLAYLIST_CHOICE + list;
    return 0;
}

/* The hunter's assignments while they play: 0 with the switch off, before his files were read, or while an Android
 * build's launcher has the Jukebox, whose menu makes them, off (jukebox.c jukebox_off) */
static const struct hfbm_block *assignments(void)
{
    const struct hfbm_block *block = battle_block_now();

    if (!block || block->off || (D->launcher && launcher_turned_off(LAUNCHER_OFF_JUKEBOX | LAUNCHER_OFF_QOL)))
        return 0;
    return block;
}

/* What the monster's fight plays in place of the game's answer (queue, request), of which the game `has` a record or
 * not; 0: that answer. The rules in their order (battle_music.md, "Which song plays") */
static u32 choose(u8 *manager, u32 id, u32 row, u32 queue, u32 request, int has)
{
    const struct hfbm_block *block = assignments();
    u32 choice;

    if (block && (choice = choice_of(manager, block->monsters[row])))
        return choice;
    if (listed(T->own_song_only, id))
        return 0;
    if (block) {
        u32 map = game_control ? U8(game_control, MAP_NUMBER) : HFBM_MAPS;
        int themeless = !has || (queue == MAP_QUEUE && request == FIELD_THEME && !listed(T->map_queue_themes, id));
        if (themeless && map < HFBM_MAPS && has_bit(T->maps, sizeof T->maps, map)
                && (choice = choice_of(manager, block->maps[map])))
            return choice;
        if ((choice = choice_of(manager, block->every)))
            return choice;
    }
    return has ? 0 : track_request(manager, T->default_track);
}

/* ---- a playlist's songs ----------------------------------------------------------------------------------------- */

/* a number below `n` (n >= 1): xorshift32, stirred by the sound driver's clock (spread over the word: a session's
 * first milliseconds alone would leave its high bits, which choose, zero) */
static u32 random_below(u32 n)
{
    u32 x = B->random ^ (sound_driver ? U32(sound_driver, DRIVER_CLOCK) * 0x9E3779B9u : 0);

    if (x == 0)
        x = 0x2545F491u;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    B->random = x;
    return (u32)(((unsigned long long)x * n) >> 32);
}

/* The playlist's songs that can play, or may (no file is opened here): those not played in this round (`all`: every
 * one but the last drawn) */
static u32 candidates(u8 *manager, const struct jukebox_playlist *p, const struct battle_round *r, int all,
                      u32 found[2])
{
    u32 count = 0;

    found[0] = found[1] = 0;
    for (u32 i = 0; i < (u32)songs_in(p); i++) {
        if (all ? i + 1 == r->last : r->played[i >> 5] >> (i & 31) & 1)
            continue;
        if (queue_request(manager, p->songs[i]) && own_state(p->songs[i]) != CUSTOM_SONG_NO) {
            found[i >> 5] |= 1u << (i & 31);
            count++;
        }
    }
    return count;
}

/* The song's request when it can play, noted in the round as played, else 0 */
static u32 take(u8 *manager, const struct jukebox_playlist *p, struct battle_round *r, u32 index)
{
    u32 request = track_request(manager, p->songs[index]);

    if (request) {
        r->played[index >> 5] |= 1u << (index & 31);
        r->last = index + 1;
    }
    return request;
}

/* The playlist's next song, its request: in its order, or shuffled with no song again until every one has played (nor
 * the last one first in the next round). 0 with none to play. Only the song drawn is asked for; a broken one is
 * drawn again, and once the call may open no more files the next song known to play is taken */
static u32 draw_song(u8 *manager, u32 list)
{
    const struct jukebox_playlist *p = playlist_now(list);
    struct battle_round *r = &B->rounds[list];
    u32 songs = p ? (u32)songs_in(p) : 0, index = r->last < songs ? r->last : 0, found[2];

    if (songs == 0)
        return 0;
    while (p->order == JUKEBOX_SHUFFLE) {       /* each turn draws, or finds a song broken: it ends */
        u32 count = candidates(manager, p, r, 0, found);
        if (count == 0) {
            r->played[0] = r->played[1] = 0;
            count = candidates(manager, p, r, 1, found);
        }
        if (count == 0)
            break;              /* the one song that can play is the last one: found below, in order */
        u32 skip = random_below(count);
        for (index = 0; !(found[index >> 5] >> (index & 31) & 1) || skip--; index++)
            ;
        u32 request = take(manager, p, r, index);
        if (request)
            return request;
        if (own_state(p->songs[index]) == CUSTOM_SONG_UNASKED)
            break;              /* no more files in this call */
    }
    for (u32 tried = 0; tried < songs; tried++, index = index + 1 < songs ? index + 1 : 0) {
        u32 request = take(manager, p, r, index);
        if (request)
            return request;
    }
    return 0;
}

/* 1 when the game still keeps the fight's place in the song: the instance's entry of its resume table */
static int remembered(u8 *manager, u32 instance, u32 song)
{
    for (int i = 0; i < RESUME_ENTRIES; i++) {
        u8 *entry = manager + RESUME + i * RESUME_SIZE;
        if (U8(entry, 0) == 1 && U16(entry, 2) == instance)
            return U8(entry, 4) == BATTLE_QUEUE && U32(entry, 8) == song;
    }
    return 0;
}

/* The song of the instance's fight from the playlist, drawn when it is a new fight or a new phase; `queue` and
 * `request`: the game's own answer */
static u32 playlist_song(u8 *manager, u32 list, int shared, u32 instance, u32 queue, u32 request, u32 site)
{
    u32 key = shared ? BATTLE_ONE_FIGHT : instance, song;
    struct battle_slot *slot = 0;

    for (int i = 0; i < BATTLE_SLOTS; i++)
        if (B->slots[i].flags & BATTLE_USED && B->slots[i].key == key)
            slot = &B->slots[i];
    if (slot && slot->queue == queue && slot->request == request
            && (site == BATTLE_PLAY || shared || slot->flags & BATTLE_FRESH
                || remembered(manager, instance, slot->song))) {
        if (site == BATTLE_RECORD)
            slot->flags = BATTLE_USED;
        return slot->song;
    }
    song = draw_song(manager, list);
    if (!song)
        return 0;
    if (!slot) {
        slot = &B->slots[B->next_slot];
        B->next_slot = B->next_slot + 1u < BATTLE_SLOTS ? B->next_slot + 1u : 0;
    }
    slot->key = (u16)key;
    slot->queue = (u8)queue;
    /* with player 0 idle the game starts the song at once (0x3063A0): no record call follows to keep it for */
    slot->flags = site == BATTLE_PLAY && U8(manager, PLAYER0) ? BATTLE_USED | BATTLE_FRESH : BATTLE_USED;
    slot->request = (u16)request;
    slot->song = (u16)song;
    return song;
}

/* ---- the hooks -------------------------------------------------------------------------------------------------- */

void battle_pick(u8 *manager, u32 id, u8 *queue, u32 *request, u32 entry, u32 site)
{
    battle_music_calls[site](manager, id, queue, request);      /* the game's answer, through the mod's own wraps */
    B->checks = BATTLE_CHECKS;

    int shared;
    u32 q = *queue, r = *request, row = row_of(id, &shared);
    if (q == NO_QUEUE || !has_bit(T->monsters, sizeof T->monsters, id) || row >= HFBM_MONSTERS)
        return;
    u32 handle = q < QUEUE_COUNT ? U32(manager, QUEUES + 4 * q) : 0;
    int has = handle && strq_request(handle, r);
    if (site == BATTLE_WEIGH && has)
        return;
    u32 choice = choose(manager, id, row, q, r, has);
    if (!choice)
        return;
    if (site == BATTLE_WEIGH) {
        choice = T->silent;
    } else if (choice >= PLAYLIST_CHOICE) {
        u32 instance = entry < MONSTER_ENTRIES ? U16(manager, MONSTERS + MONSTER_SIZE * entry + 4) : NO_INSTANCE;
        if (site == BATTLE_PLAY && instance == NO_INSTANCE) {
            /* it died this frame, and the game stops its music by itself: nothing is drawn, nothing changes */
            if (U8(manager, PLAYER0)) {
                *queue = U8(manager, PLAYER0 + 4);
                *request = U32(manager, PLAYER0 + 8);
                return;
            }
            choice = B->playing;
        } else {
            choice = playlist_song(manager, choice - PLAYLIST_CHOICE, shared, instance, q, r, site);
            if (site == BATTLE_PLAY)
                B->playing = choice;
        }
        if (!choice)
            return;
    }
    *queue = BATTLE_QUEUE;
    *request = choice;
}

int battle_breaks_silence(const u8 *em)
{
    u8 *manager = sound_control;
    const struct hfbm_block *block = assignments();
    u32 id = em[EM_ID];

    B->checks = BATTLE_CHECKS;
    return manager && block && listed(T->own_song_only, id) && has_bit(T->monsters, sizeof T->monsters, id)
        && choice_of(manager, block->monsters[id]) != 0;
}

/* Speartip Crag's theme is played at the map's level: its record comes from the queue player 0 plays, not always from
 * the map's (`handle`), where the game looks and, with a request of bgm_bat, would read a null record */
u32 battle_map_record(u32 handle, u32 request)
{
    u8 *manager = sound_control;

    if (manager && U8(manager, PLAYER0 + 4) == BATTLE_QUEUE) {
        u32 battle = U32(manager, QUEUES + 4 * BATTLE_QUEUE), record = battle ? strq_request(battle, request) : 0;
        if (record)
            return record;
    }
    return strq_request(handle, request);
}

static void clear(void *at, u32 size)
{
    volatile u32 *words = at;

    for (u32 i = 0; i < size / 4; i++)
        words[i] = 0;
}

/* The rounds become the loaded hunter's: 1 when they were another's (or nobody's: the game's first quest) */
static int another_hunter(void)
{
    const u8 *hunter = jukebox_hunter();
    int other = 0;

    for (int i = 0; hunter && i < 8; i++) {
        other |= B->owner[i] != hunter[i];
        B->owner[i] = hunter[i];
    }
    return other;
}

/* A quest's music starts (FUN_00301bf8, which empties the monster table here): every fight is new. The playlists'
 * rounds go on, unless the hunter chose to begin them again or they are another hunter's; while his block cannot be
 * read they stay */
void battle_quest_start(u8 *manager)
{
    const struct hfbm_block *block = battle_block_now();

    clear(B->slots, sizeof B->slots);
    B->next_slot = 0;
    B->playing = 0;
    if (another_hunter() || (block && block->restart == HFBM_START_OVER))
        clear(B->rounds, sizeof B->rounds);
    monster_table_reset(manager);
}
