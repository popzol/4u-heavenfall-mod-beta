/* The player's own songs: the index read once a session and each song's header checked once (custom_songs.h has the
 * interface).
 *
 * The index is read in pieces into custom_songs_state, its checksum made on the way; the slots count only once the
 * whole file agrees with its header. An index with longer entries (a later program's, same version) reads too: what
 * is past an entry's first 64 bytes is skipped. No hook: the callers are the mod's own code.
 *
 * PC port: plain C on the game's file streams (nn::fs::FileStream), the read that LayeredFS serves.
 * Build: tools/build/build_code_space.py (devkitARM), which places and links it.
 */
#include "custom_songs.h"

/* no memset / memcpy calls out of the byte loops (no libc here) */
#pragma GCC optimize("no-tree-loop-distribute-patterns")

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
typedef unsigned long long u64;

/* the game's functions (blocks GAME_SYMBOLS) */
s32 file_stream_open(u32 *stream, const u16 *path, u32 mode);           /* FUN_0010baf8: TryInitialize, <0 failure */
s32 file_stream_size(u32 *stream, u64 *size);                           /* FUN_00ceed70 */
s32 file_stream_read(u32 *stream, s32 *read, void *buffer, u32 size);   /* FUN_0047bfb4: until size or the end */
void file_stream_close(void *file);                                     /* FUN_0010bbf8: the file's slot 12 */
#define OPEN_READ 1

/* The index, little endian */
#define INDEX_PATH "rom:/sound/bgm/custom/songs.bin"
#define INDEX_MAGIC 0x53434648u         /* "HFCS" */
#define INDEX_VERSION 1
#define INDEX_HEADER 16                 /* the header's size, no other */
#define INDEX_ENTRY 64                  /* the shortest entry; what a longer one adds is skipped */
#define ENTRY_USED 1                    /* an entry's flags, bit 0 */

/* A slot's song and its header (MADP version 5; core/music/audio/madp.py) */
#define SONG_PATH "rom:/sound/bgm/custom/c000.mca"
#define SONG_DIGITS 23                  /* the place of the slot's three digits in it */
#define MADP_MAGIC 0x5044414Du          /* "MADP" */
#define MADP_VERSION 5
#define MADP_HEADER 0x30                /* the fields read here */
#define SONG_HEADER 0x90                /* the header's size field: MADP_HEADER and 0x30 for each channel */
#define SEEK_ENTRY 20                   /* bytes of the seek table's entry, one per channel's stretch */
#define BLOCK_SHIFT 9                   /* an interleave of both channels: 512 bytes, */
#define BLOCK_SAMPLES 448               /* and its samples: 32 frames */
#define SONG_CHANNELS 2
#define SONG_INTERLEAVE 0x100
#define SONG_RATE 32728
#define FRAME_SAMPLES 14u               /* a loop starts at a frame's first sample */

#define PATH_ROOM 40
#define PIECE 512                       /* bytes read at a time */

/* A slot: the first 56 bytes of its entry, whose flags become the state */
enum { UNUSED = 0, UNCHECKED = 1, GOOD = 2, WRONG = 3 };
struct song {
    u8 state;
    u8 length;                          /* UTF-16 units of the name */
    u16 name[CUSTOM_SONGS_NAME_UNITS];
    u16 zero;
    u32 size;                           /* the .mca's bytes */
};

/* The variable custom_songs_state (all zero at the game's start) */
enum { NOT_READ = 0, READ = 1, NONE = 2 };
struct songs {
    u32 index;                          /* NOT_READ, READ or NONE (no custom songs) */
    struct song slots[CUSTOM_SONGS_SLOTS];
};

_Static_assert(sizeof(struct song) == 56, "an index entry's known fields");
_Static_assert(__builtin_offsetof(struct song, size) == 52, "an index entry's size field");
_Static_assert(sizeof(struct songs) == CUSTOM_SONGS_STATE_SIZE, "blocks constants CUSTOM_SONGS_STATE_SIZE");

extern struct songs custom_songs_state;
#define S (&custom_songs_state)

/* A file open for reading: nn::fs::FileStream is {file | bit 0, u64 position, u64 size}, five words */
struct file {
    u32 stream[6];
    u32 size;
};

static u32 rd16(const u8 *p)
{
    return p[0] | (u32)p[1] << 8;
}

static u32 rd32(const u8 *p)
{
    return rd16(p) | rd16(p + 2) << 16;
}

static void close_file(struct file *f)
{
    void *file = (void *)(f->stream[0] & ~1u);
    if (file)
        file_stream_close(file);
}

/* 1 with the file open and its size known; 0 when there is none (nothing to close) */
static int open_file(struct file *f, const char *path, int slot)
{
    u16 wide[PATH_ROOM];
    u64 size = 0;
    int i;

    for (i = 0; path[i] && i < PATH_ROOM - 1; i++)
        wide[i] = (u8)path[i];
    wide[i] = 0;
    if (slot >= 0) {
        int hundreds = 0, tens = 0;
        for (; slot >= 100; slot -= 100)
            hundreds++;
        for (; slot >= 10; slot -= 10)
            tens++;
        wide[SONG_DIGITS] = (u16)('0' + hundreds);
        wide[SONG_DIGITS + 1] = (u16)('0' + tens);
        wide[SONG_DIGITS + 2] = (u16)('0' + slot);
    }
    for (i = 0; i < 6; i++)
        ((volatile u32 *)f->stream)[i] = 0;
    if (file_stream_open(f->stream, wide, OPEN_READ) >= 0 && f->stream[0] & ~1u
            && file_stream_size(f->stream, &size) >= 0 && size >> 32 == 0) {
        f->size = (u32)size;
        return 1;
    }
    close_file(f);
    return 0;
}

static int read_file(struct file *f, u8 *out, u32 size)
{
    s32 got = 0;
    return file_stream_read(f->stream, &got, out, size) >= 0 && (u32)got == size;
}

static u32 crc_add(u32 crc, const u8 *p, u32 size)
{
    while (size--) {
        crc ^= *p++;
        for (int k = 0; k < 8; k++)
            crc = crc >> 1 ^ (0xEDB88320u & (0u - (crc & 1)));
    }
    return crc;
}

/* The slots from an open index: 1 when the whole file is right */
static int read_slots(struct file *f)
{
    u32 words[PIECE / 4], crc = 0xFFFFFFFFu, slot = 0, field = 0;
    u8 *piece = (u8 *)words;

    if (f->size < INDEX_HEADER || !read_file(f, piece, INDEX_HEADER))
        return 0;
    u32 header = rd16(piece + 6), entry = rd16(piece + 8), count = rd16(piece + 10), sum = rd32(piece + 12);
    if (rd32(piece) != INDEX_MAGIC || rd16(piece + 4) != INDEX_VERSION || header != INDEX_HEADER
            || entry < INDEX_ENTRY || count > CUSTOM_SONGS_SLOTS || f->size != header + count * entry)
        return 0;
    for (u32 left = f->size - INDEX_HEADER, size; left; left -= size) {
        size = left < PIECE ? left : PIECE;
        if (!read_file(f, piece, size))
            return 0;
        crc = crc_add(crc, piece, size);
        for (u32 i = 0; i < size; i++) {
            if (field < sizeof(struct song))
                ((volatile u8 *)&S->slots[slot])[field] = piece[i];
            if (++field == entry) {
                field = 0;
                slot++;
            }
        }
    }
    return ~crc == sum;
}

static void read_index(void)
{
    struct file f;
    int good = 0;

    if (open_file(&f, INDEX_PATH, -1)) {
        good = read_slots(&f);
        close_file(&f);
    }
    for (int i = 0; i < CUSTOM_SONGS_SLOTS; i++) {
        struct song *song = &S->slots[i];
        song->state = good && song->state & ENTRY_USED ? UNCHECKED : UNUSED;
        if (song->length > CUSTOM_SONGS_NAME_UNITS)
            song->length = CUSTOM_SONGS_NAME_UNITS;
    }
    S->index = good ? READ : NONE;
}

/* The track's slot when the index has a song there not found wrong, else 0 */
static struct song *song_of(int track)
{
    u32 slot = (u32)track - CUSTOM_SONGS_FIRST;

    if (slot >= CUSTOM_SONGS_SLOTS)
        return 0;
    if (S->index == NOT_READ)
        read_index();
    struct song *song = &S->slots[slot];
    return song->state == UNCHECKED || song->state == GOOD ? song : 0;
}

/* `samples` (no more than 4 GB of data hold) past the last whole frame: by subtraction, no division's library function
 * is linked */
static u32 past_frame(u32 samples)
{
    for (u32 step = FRAME_SAMPLES << 27; step >= FRAME_SAMPLES; step >>= 1)
        if (samples >= step)
            samples -= step;
    return samples;
}

/* The song's file is there, of the index's size, and its header is one the game's stream reader plays: a loop start
 * past its end must never reach the sound hardware. The list is custom_songs.md's, "Guards", the same as make.py's
 * check_song */
static int file_right(const struct song *song, int slot)
{
    struct file f;
    u32 words[MADP_HEADER / 4];
    const u8 *h = (const u8 *)words;

    if (!open_file(&f, SONG_PATH, slot))
        return 0;
    int read = f.size == song->size && f.size >= MADP_HEADER && read_file(&f, (u8 *)words, MADP_HEADER);
    close_file(&f);
    if (!read)
        return 0;
    u32 samples = rd32(h + 0x0C), start = rd32(h + 0x14), end = rd32(h + 0x18);
    u32 data_size = rd32(h + 0x20), seek = rd32(h + 0x28), data = rd32(h + 0x2C);
    return rd32(h) == MADP_MAGIC && rd16(h + 4) == MADP_VERSION && h[8] == SONG_CHANNELS
        && rd16(h + 0x0A) == SONG_INTERLEAVE && rd32(h + 0x10) == SONG_RATE
        && start < end && end <= samples && past_frame(start) == 0
        && rd32(h + 0x1C) == SONG_HEADER && data >= SONG_HEADER + (u64)SEEK_ENTRY * seek
        && data <= f.size && data_size <= f.size - data
        && samples <= (u64)(data_size >> BLOCK_SHIFT) * BLOCK_SAMPLES;
}

int custom_song_state(int track)
{
    const struct song *song = song_of(track);

    return !song ? CUSTOM_SONG_NO : song->state == GOOD ? CUSTOM_SONG_YES : CUSTOM_SONG_UNASKED;
}

int custom_song_usable(int track)
{
    struct song *song = song_of(track);

    if (!song)
        return 0;
    if (song->state == UNCHECKED)
        song->state = file_right(song, track - CUSTOM_SONGS_FIRST) ? GOOD : WRONG;
    return song->state == GOOD;
}

const unsigned short *custom_song_name(int track, int *length)
{
    const struct song *song = song_of(track);

    *length = song ? song->length : 0;
    return song ? song->name : 0;
}

int custom_songs_count(void)
{
    int count = 0;

    for (int i = 0; i < CUSTOM_SONGS_SLOTS; i++)
        count += song_of(CUSTOM_SONGS_FIRST + i) != 0;
    return count;
}
