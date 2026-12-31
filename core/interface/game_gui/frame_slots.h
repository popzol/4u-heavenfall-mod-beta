/* The late frames pass runs immediately before the GUI engine on the same thread.
 * Hand off only slot numbers, in order, never group pointers, flags or placement. */
#define FRAME_SLOT_COUNT 0x600
#define FRAME_SLOTS_READY 2         /* frames_late until the engine consumes these slots */
#define PREFIX_BYTES 512

struct frame_slots {
    u8 *manager, *list;
    u32 words[FRAME_SLOT_COUNT / 32];   /* slot zero is the high bit of the first word */
};
_Static_assert(sizeof(struct frame_slots) == 200, "game_gui_frame_slots variable");
extern struct frame_slots game_gui_frame_slots;
extern u32 frames_late;

struct header {
    u32 magic;
    u32 names, targets, directs, screens, terms, blocks, entries;
    u32 name_at, target_at, direct_at, screen_at, term_at, default_at, entry_at;
    float centre[2];                 /* unused by the code: the build's screen centres, for the record */
    u32 watch;                       /* a group's name hash whose + 0x44 the state copies (probes); 0: none */
    u32 photo_at, photos;            /* the photo screens' records (struct photo_screen), then the kept hashes */
    u32 toggle, dismiss;             /* the photo mode's raw pad bits: the settings' toggle (each record holds the one
                                        used), those that end it */
    u32 index_at, index_bits;        /* the name index: 2 ** index_bits u16 slots, a name's index or INDEX_EMPTY */
    u32 awards_at;                   /* single-screen Guild Card category controls, 0 when absent */
};

extern const u8 game_gui_table[];

static inline u32 gui_prefix_hit(u32 hash)
{
    const u32 *prefixes = (const u32 *)(game_gui_table + sizeof(struct header));
    return prefixes[hash >> 25] & (1u << ((hash >> 20) & 31));
}
