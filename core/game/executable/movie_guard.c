/* Movie packet buffer guard (game/executable/movie_guard.py; docs/bugs/B1001-B1050.md B1023):
 *
 * The game's movie demuxer allocates its video and sound packet rings from Resource starting empty and growing 1 KB at
 * a time without a cap, needing old and new contiguous blocks simultaneously on each growth. If decoding falls behind
 * and a growth allocation fails, the packet reader returns 9 (out of memory) and movie_demux_read treats 9 as success
 * without advancing the file block: the same block is parsed twice, feeding bogus data to the Mobiclip decoder until
 * its code table pointer at VideoDecoder + 0x3B8 is overwritten.
 *
 *   - movie_backlog_hook (0x968318, in movie_audio_step 0x9682A4): replaces `ldr r0, [r4, #0x58]` (r4 = decoder,
 *     r5 = pending video pictures). Reserves the video ring, linear wrap buffer, and sound ring once up to the curated
 *     sizes in movie_guard_data (halving if contiguous Resource is tight so the other stream and record arrays still
 *     fit, never shrinking an existing ring). When the next packet would not fit, returns FULL (0x40000000: << 2 is 0,
 *     so the caller treats the backlog as full and lets video catch up) once enough pictures are pending for the
 *     decoder to pop a frame (1 in 2D format 6, 2 in stereoscopic 3D).
 *   - movie_packet (0x9678A4, in movie_demux_read): wraps movie_demux_read_packet (0xD6FAF4) and turns error 9
 *     (NO_MEMORY) into 0x11 (ENDED), so an allocation failure still ends playback cleanly instead of re-parsing a
 *     block and crashing.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with movie_guard.ld).
 */

typedef unsigned char u8;
typedef unsigned int u32;

struct ring {
    void **heap;
    u8 *data;
    u32 room;
    u32 held;
    u32 head;
    u32 align;
};

struct stream {
    void *owner;
    struct ring ring;
    u8 pad[0x54 - 0x1C];
    struct ring joined;
};

struct entry {
    u8 pad[0x10];
    struct stream *stream;
};

struct demuxer {
    void *file;
    void *reader;
};

struct decoder {
    u32 vtable;
    void *player;
    struct demuxer **demuxer;
    u8 pad0C[0x18 - 0x0C];
    int video;
    u8 pad1C[0x24 - 0x1C];
    u32 format;                 /* 6 = 2D (video thread pops at pending >= 1), else 3D stereo (needs >= 2) */
    u8 pad28[0x58 - 0x28];
    u32 backlog;
    u8 pad5C[0x6C - 0x5C];
    u8 lock[0x14];
    int sound;
};

struct movie_guard_data {
    u32 video_room;             /* curated video ring target (tuning.json memory.movie_buffers.video_kb * 1024) */
    u32 sound_room;             /* curated sound ring target (sound_kb * 1024) */
    u32 joined_room;            /* curated linear wrap buffer target (linear_kb * 1024) */
};

_Static_assert(sizeof(struct movie_guard_data) == 12, "blocks.py MOVIE_GUARD_DATA_SIZE");
_Static_assert(__builtin_offsetof(struct stream, joined) == 0x54, "stream.joined offset");
_Static_assert(__builtin_offsetof(struct decoder, format) == 0x24
               && __builtin_offsetof(struct decoder, backlog) == 0x58
               && __builtin_offsetof(struct decoder, lock) == 0x6C
               && __builtin_offsetof(struct decoder, sound) == 0x80, "decoder offsets");

extern const struct movie_guard_data movie_guard_data;

/* Game symbols (core/game/executable/blocks/symbols_core.py) */
extern struct entry *movie_stream_find(void *reader, int stream);
extern int molive_array_alloc(struct ring *ring, u32 least, u32 wanted, u32 at);
extern u32 movie_demux_read_packet(struct demuxer *demuxer);
extern void mt_cs_enter(void *lock);
extern void mt_cs_leave(void *lock);

#define PACKET 0x1010           /* most one read adds to a stream: a 4 KB packet plus alignment padding */
#define SPARE_HEADROOM 0x8000   /* extra contiguous room left for record arrays and small allocations */
#define JOINED_MIN 0x1000
#define FORMAT_2D 6u
#define FULL 0x40000000u        /* << 2 is 0: any waiting picture count exceeds the limit */
#define NO_MEMORY 9
#define ENDED 0x11

struct heap {
    struct {
        void *(*take)(struct heap *heap, u32 size);
        void (*give)(struct heap *heap, void *block);
    } *calls;
};

static void reserve(struct ring *ring, u32 room, u32 least, u32 spare)
{
    struct heap *heap = (struct heap *)ring->heap;

    if (!heap || !heap->calls)
        return;
    for (; room != 0 && room >= least && room > ring->room; room = (room >> 1) & ~0x3FFu) {
        void *trial;
        if (room > ~0u - spare)
            continue;
        trial = heap->calls->take(heap, room + spare);    /* records and the other stream must still fit */
        if (!trial)
            continue;
        heap->calls->give(heap, trial);
        if (molive_array_alloc(ring, room, room, 0)) {
            ring->head = 0;
            return;
        }
    }
}

static int has_room(struct decoder *d, void *reader, int number, u32 room, u32 joined, u32 spare)
{
    struct entry *e = number < 0 ? 0 : movie_stream_find(reader, number);
    struct stream *s;
    int ok;

    if (!e || !e->stream)
        return 1;
    s = e->stream;
    if (s->ring.room >= s->ring.held && s->ring.room - s->ring.held >= PACKET)
        return 1;
    if (s->ring.room >= room)
        return 0;
    mt_cs_enter(d->lock);
    if (joined && !s->joined.room) {    /* joined's fifth word holds the largest picture size, not a ring head */
        u32 largest = s->joined.head;
        reserve(&s->joined, joined, JOINED_MIN, SPARE_HEADROOM);
        s->joined.head = largest;
    }
    if (!(s->ring.room >= s->ring.held && s->ring.room - s->ring.held >= PACKET)
            && s->ring.held <= ~0u - PACKET)
        reserve(&s->ring, room, s->ring.held + PACKET, spare);
    ok = s->ring.room >= s->ring.held && s->ring.room - s->ring.held >= PACKET;
    mt_cs_leave(d->lock);
    return ok;
}

u32 movie_backlog(struct decoder *d, u32 pending)
{
    const struct movie_guard_data *cfg = &movie_guard_data;
    u32 min_pending = d->format == FORMAT_2D ? 1u : 2u;
    void *reader;

    if (!d->demuxer || !*d->demuxer || !(reader = (*d->demuxer)->reader))
        return d->backlog;
    if (has_room(d, reader, d->video, cfg->video_room, cfg->joined_room, cfg->sound_room + SPARE_HEADROOM)
            && has_room(d, reader, d->sound, cfg->sound_room, 0, SPARE_HEADROOM))
        return d->backlog;
    return pending < min_pending ? d->backlog : FULL;
}

u32 movie_packet(struct demuxer *demuxer)
{
    u32 got = movie_demux_read_packet(demuxer);
    return (got & 0xFF) == NO_MEMORY ? ENDED : got;
}
