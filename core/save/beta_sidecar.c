/* Heavenfall Beta's sidecars (core/save/beta_sidecar.py).
 *
 * Heavenfall Beta plays on MH4U's own `userN` (the save archive) and `cardN` (the extdata), which stay clean retail
 * files on disk, while the game holds the full view in memory. What only Heavenfall knows goes into sidecar files in
 * MH4U's extdata (names and sizes: core/save/files.py), set apart and put back by the extras core
 * (core/save/c/extras.c, linked into this block):
 *
 * * beta_split_user: FUN_002abe04 (the only builder of `userN`) calls it at 0x2ABEB8, after the buffer is built and
 *   before the game's checksum (which also enciphers). The image goes to its sidecar first; the buffer is cleaned only
 *   when that write succeeded. Otherwise the file is written whole, with a whole mark when the view in memory holds
 *   the sidecars on disk.
 * * beta_split_card: FUN_002adedc (the only builder of `cardN`) at 0x2ADFE0, the same way (no mark: the core's join
 *   skips an item set pair its set already holds).
 * * beta_join_user: FUN_002af280 (the title's read of each slot) at 0x2AF2E0, before its copy of the data: the
 *   sidecar's content back into the checked buffer, which the game then copies.
 * * beta_join_card: FUN_002adc98 (the load's read of the slot's card) at 0x2ADDE8, after the identity check, before its
 *   copy of the item sets. The reader has already copied the book's Guild Cards into the save object there, so the
 *   looks the join puts back into the book go there too.
 *
 * A clean user names its committed bank. The outgoing whole fallback carries the
 * balance or original evidence without a title write.
 *
 * The sidecars are read and written at once on the calling thread (an inline request: the manager's + 0x155 = 0, as
 * the game's own flush FUN_002af3fc does), the manager's status saved and restored around it. A user operation's
 * buffer is 0x78C00 bytes (FUN_002adb70) and a `userN` takes 0x13E00: its tail holds the userN images, the slot's card
 * images (for the kept file), the kept file, and a copy of the file (the original, or the plain file a failed write
 * puts back). The card operations use beta_sidecar_card (two card images).
 *
 * A launch's first title reads the slots before the boot has given the file manager the extdata's id: the first
 * request sets it as the game's own look at an extdata file does (io_ready).
 * Import tester overflow only against a verified legacy source. Preserve the
 * older card reader and the independent card tag.
 *
 * Every step is noted in beta_sidecar_state's ring (beta_sidecar.py, read_state), readable from a save state.
 *
 * PC port: plain C; the four stubs in beta_sidecar.s are the only assembly.
 */

#include <stdint.h>

/* no memset / memcpy calls out of the byte loops (no libc here): the same as extras.c */
#pragma GCC optimize("no-tree-loop-distribute-patterns", "no-jump-tables", "no-tree-switch-conversion")

#include "c/extras.h"
#include "c/extras_tables.h"
#include "c/heav.h"
#include "../game/executable/save_layout.h"     /* the save object's places and the version's own differences */

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;

/* ---- the game ---------------------------------------------------------------------------------------------------- */

/* The file task (*file_task): one object for every file */
#define T_FLAGS        0x28     /* bit 1: the extdata is off */
#define T_BUFFER       0x138    /* the file's buffer (FUN_002adb70: 0x78C00 bytes for every kind) */
#define T_EXTDATA      0x150    /* the extdata's id (FUN_002af698), which FUN_00c195fc gives the manager */
#define T_KIND         0x260    /* 0-2 user1-3, 4-6 card1-3 */
#define T_STEP         0x2C     /* the write machine's step (FUN_002ae168) */
#define T_MESSAGE      0x148    /* u8: 3 while a message is shown */
#define STEP_MESSAGE   0x14     /* a message waits for a button, then the write ends as failed (-1) */
#define FLAG_NO_EXTDATA 2u
#define KIND_CARD      4

/* The file manager (*file_manager) */
#define M_EXTDATA      0x20     /* the extdata id the archive 1 requests mount; -1: none yet (FUN_00c1a798) */
#define M_THREAD       0x138    /* the file thread (+ 0x78: the handler it runs, 0 when idle) */
#define M_STATUS       0x13C    /* u8: 0 done, 1 busy, 2 cancelled */
#define M_RESULT       0x140    /* the last request's result */
#define M_ARCHIVE      0x144    /* u8 */
#define M_CANCEL       0x154    /* u8 */
#define M_POSTED       0x155    /* u8: 1 the requests go to the file thread, 0 they run on the caller's */
#define M_CHECK_FREE   0x156    /* u8 */
#define M_COMMIT       0x157    /* u8 */
#define ARCHIVE_SAVE   0        /* "data:" */
#define ARCHIVE_EXTDATA 1       /* "extdata:" */

/* The save object (*save_control): each slot's own Guild Card, whose identity the card file carries (SAVE_OWN_IDS; a
 * Guild Card's own layout differs in MH4G: the identity is in userN at + USER_IDENTITY_AT) */
#define SAVE_IDENTITY  SAVE_OWN_IDS
#define USER_IDENTITY_AT ((u32)HF_EXTRAS_USER_IDENTITY_AT + (u32)save_layout.card)
#define SAVE_SLOT_SIZE 0x1200
/* The slot whose hunter is in memory (title_save_adopt 0x5DD674 and title_save_start_game 0x5DD7BC write it, 0x5B9BF8
 * and 0x5B9C98 in MH4G: the same offset, before the fields that MH4G shifts) */
#define SAVE_LOADED    0x50

#define USER_FILE      HF_EXTRAS_USER_SIZE          /* 0x13E00 */
#define CARD_FILE      HF_EXTRAS_CARD_SIZE          /* 0x78C00 */
#define USER_IMAGE     HF_EXTRAS_USER_IMAGE_SIZE    /* 0x9000 */
#define CARD_IMAGE     HF_EXTRAS_CARD_IMAGE_SIZE    /* 0x5000 */
#define KEPT_SIZE      (USER_IMAGE + CARD_IMAGE)    /* another hunter's user image, then its card image */
#define OLD_USER       0x6000
#define OLD_KEPT       (OLD_USER + CARD_IMAGE)
#define SETS_AT        HF_EXTRAS_CARD_SETS_AT       /* the card's item and equipment sets (the game copies them) */
#define SETS_SIZE      HF_EXTRAS_CARD_SETS_SIZE
#define SLOTS          3
/* SAVE_BOOK: the save object's book, Guild Card n at + n * 0x1200 (FUN_002adc98 / 002adedc) */
#define FILE_BOOK      0x18     /* the card file's: Guild Card n at + n * 0x1200 */
#define CARD_STRIDE    0x1200

/* The tail of a user operation's buffer (past USER_FILE) */
#define TAIL_A         (USER_FILE)
#define TAIL_B         (TAIL_A + USER_IMAGE)
#define TAIL_CARD_A    (TAIL_B + USER_IMAGE)
#define TAIL_CARD_B    (TAIL_CARD_A + CARD_IMAGE)
#define TAIL_KEPT      (TAIL_CARD_B + CARD_IMAGE)
#define TAIL_COPY      (TAIL_KEPT + KEPT_SIZE)      /* userN as on disk, then the plain file before the split */
#define TAIL_ORIGINAL  (TAIL_COPY + USER_FILE)      /* the original kept (hfoldN), read back to check it */
#define TAIL_END       (TAIL_ORIGINAL + USER_FILE)

#if TAIL_END > 0x78C00
#error "the userN operation's tail is too small"
#endif

struct entry {                  /* a request's file (FUN_00c19e14) */
    u8 name[0x100];
    u8 *buffer;
    u32 size;
    u8 flags, pad[3];
};

extern u8 *const file_manager;  /* the variables holding the manager, the file task and the save object */
extern u8 *const file_task;
extern u8 *const save_control;

/* the game's functions, ARM code: called through a register from this Thumb block */
#define GAME __attribute__((long_call))
/* the four entries, ARM code: the stubs in beta_sidecar.s reach them with an ARM `bl` (the rest of the block is Thumb) */
#define ARM __attribute__((target("arm"), noinline))
GAME struct entry *file_request_entry(struct entry *entry, const char *name, u8 *buffer, u32 size, u32 flags);
GAME void file_read_sync(u8 *manager, struct entry *entries, u32 count, u32 archive);
GAME void file_write_sync(u8 *manager, struct entry *entries, u32 count, u32 archive, u32 check_free, u32 commit);
GAME void file_delete_sync(u8 *manager, struct entry *entries, u32 count, u32 archive, u32 commit);
GAME int file_exists_sync(u8 *manager, const char *name, u32 archive, u8 *found);
GAME void file_thread_wait(u8 *thread);
GAME void file_extdata_set(u8 *manager, u32 id);
GAME u32 save_sum_cipher(u8 *task, u8 *buffer, u32 size, u32 on);     /* the sum at + 4, then the XOR stream */
GAME void save_blowfish(u8 *task, u8 *buffer, u32 size);              /* Blowfish on */
GAME void save_file_message(u8 *task, u32 text, u32 kind);

GAME void felyne_save_migrate(u8 *data);

/* Resolve any records joined after the store hook. Never consult another slot's live unknown-code cache. */
static void encode_gear(u8 *buf)
{
    u8 *data = buf + HF_EXTRAS_DATA_AT;
    felyne_save_migrate(data);
    hf_heav_raw_palicos(buf, save_layout.card != 0, 1);
}

/* ---- the state --------------------------------------------------------------------------------------------------- */

#define STATE_MAGIC    0x53424648u  /* "HFBS" */
#define STATE_VERSION  3u
#define LOG_RING       32           /* beta_sidecar.py LOG_RING (a power of two) */
#define NO_SLOT        0xFFu

/* struct slot's flags */
#define USER_KNOWN     0x01u    /* the view in memory holds this hunter's user sidecars on disk (or there are none) */
#define CARD_KNOWN     0x02u
#define USER_TAG       0x04u    /* user_tag is the tag of the userN on disk */
#define CARD_TAG       0x08u
#define ORIGINAL       0x10u    /* the file read had content and no sidecar of its own: keep it before it goes clean */
#define USER_ON_DISK   0x20u    /* a user sidecar file of the slot exists */
#define CARD_ON_DISK   0x40u
#define KEPT_OK        0x80u    /* this save's user split found every other hunter's image of the slot in kept */
#define PLAN           0x100u   /* KEPT_OK is this save's (the card split after the userN split) */
#define PENDING        0x400u   /* the last split wrote its image; whether the game's userN write landed is not known */
#define TITLE_CONTENT  0x1000u  /* the title's userN held content to set apart (and no mark), whatever its join did */
#define DEFER_FLAGS    0x8000u   /* the other card bank could not take the flag update */
#define TITLE_MARKED   0x2000u  /* the title's userN carried a whole mark */

struct slot {                   /* beta_sidecar.py Slot */
    u32 flags;
    u32 user_tag, card_tag;
    u32 user_newest, card_newest;   /* the newest generation on disk, as last read or written */
    u32 user_left, user_flagged;    /* the left-overs waiting on disk (from the last join), and the generation of
                                     * the image that holds them flagged (the flag update, then each split's) */
    u32 user_late;                  /* LATE: the generation of the image the session's memory never had */
    u32 user_disk;                  /* CRC32 of userN as on disk (enciphered) when the last split read it, 0 unknown */
    u32 pending_tag, pending_tail;  /* PENDING: the tag of the file the last split wrote clean, and its plain tail's CRC */
    u32 copy_from;                  /* source slot + 1 while this save copies a hunter whose rows wait, else 0 */
    u32 disk_tail;                  /* the plain tail's CRC (hf_extras_tail_crc) of the userN on disk, 0 unknown */
    u32 pending_gen;                /* PENDING: the generation that split wrote */
    u32 disk_gen;                   /* the generation of the image the userN on disk goes with (no split writes over
                                     * it), 0 not known: the image of user_tag */
    u32 title_mark;                 /* the whole mark of the title's userN */
};

struct note {                   /* beta_sidecar.py Note */
    u8 site, slot, what, bits;
    s32 core;                   /* the extras core's answer */
    s32 io;                     /* the request's result */
    u32 generation;
};

struct waiting_items {
    u8 owner[8], balance[28], pending[28];
    u32 frozen, uncommitted;
    u8 debt[HF_DEBT_SIZE];
};

struct state {                  /* beta_sidecar.py STATE_SIZE */
    u32 magic, version, notes, saves;
    struct slot slots[SLOTS];
    u32 card_slot, card_left, card_flagged;     /* the card's left-overs waiting on disk, as user_left: of the slot
                                                 * loaded (NO_SLOT: none) */
    u32 staged;
    struct entry entry;         /* the request */
    char name[16];
    struct note log[LOG_RING];
    struct waiting_items items[SLOTS];
    u32 card_source;
    u8 waiting[HF_EXTRAS_CARD_CAPACITY / 8];
};

_Static_assert(__builtin_offsetof(struct state, slots) == 0x10 && sizeof(struct slot) == 0x40 &&
               __builtin_offsetof(struct state, card_slot) == 0xD0 && __builtin_offsetof(struct state, log) == 0x1FC &&
               sizeof(struct state) == 0x1FC + 16 * LOG_RING + SLOTS * (72+HF_DEBT_SIZE) +
                                       4 + HF_EXTRAS_CARD_CAPACITY / 8,
               "struct state is beta_sidecar.py's (SLOTS_AT, SLOT_SIZE, CARD_LEFT_AT, LOG_AT) and fills blocks.py's "
               "BETA_SIDECAR_STATE_SIZE");

extern struct state beta_sidecar_state;                          /* the variables (blocks.py) */
#define SENTINEL       16           /* read_file's check of a file's size: bytes past an image */
#define SENTINEL_BYTE  0xA5
extern u8 beta_sidecar_card[2 * CARD_IMAGE + SENTINEL];

/* The same scratch holds either hfheavN or the two images of a slot being copied. */
#define TAIL_HEAV      TAIL_END
#if TAIL_HEAV + HF_HEAV_SIZE + SENTINEL > 0x78C00 || TAIL_HEAV + 2 * (USER_IMAGE + SENTINEL) > 0x78C00
#error "the userN operation's tail is too small for migration or slot copy"
#endif
_Static_assert(HF_HEAV_SIZE + SENTINEL <= sizeof beta_sidecar_card, "hfheavN is read into the card images' buffer");

#define S (&beta_sidecar_state)

/* Title reads the three hunters, then just the selected card. The card
 * operation consumes its links before reusing this scratch for HFXC.
 * A write likewise prepares links only for the immediately following card. */
#define LINKS(slot) (((struct hf_links *)beta_sidecar_card)+(slot))
_Static_assert(SLOTS*sizeof(struct hf_links)<=sizeof beta_sidecar_card,"title set links");

static void card_links(u8 *buf, u32 slot, int restore)
{
    if (S->staged & (1u << (slot + (restore ? 0 : SLOTS))))
        hf_clean_links(buf+SETS_AT,LINKS(slot),restore ? save_control+SAVE_DATA-HF_EXTRAS_DATA_AT : 0);
    S->staged=0;
}

/* note sites and outcomes (beta_sidecar.py SITES, WHATS) */
#define SITE_SPLIT_USER 1
#define SITE_SPLIT_CARD 2
#define SITE_JOIN_USER  3
#define SITE_JOIN_CARD  4

#define DONE           1        /* split: the sidecar written and the file clean; join: put back */
#define NOTHING        2        /* split: nothing to set apart and no sidecar: none written */
#define NO_IO          3        /* the extdata is off, or no extdata id */
#define REFUSED        4        /* not a file of a slot, or another size */
#define NO_IMAGE       5        /* join: no valid image */
#define OTHER_HUNTER   6        /* join: another hunter's image, nothing changed */
#define AS_IT_IS       7        /* join: a file written whole, taken as it is (HF_EXTRAS_WHOLE) */
#define NEWER_IGNORED  8        /* join: an image newer than the whole file's mark, ignored (HF_EXTRAS_WHOLE_NEWER) */
#define KEEP_JOINED    9        /* join: a file written whole "keep flagged": its image's left-overs back */
#define FLAG_FAILED    10       /* join: the flag update could not be written: the flags wait in memory */
#define READ_FAILED    11       /* a sidecar could not be read */
#define KEPT_FAILED    12       /* split: the kept file could not be written */
#define ORIGINAL_FAILED 13      /* split: the original could not be kept */
#define WRITE_FAILED   14       /* split: the sidecar could not be written */
#define CORE_FAILED    15       /* the core refused (a split that does not fit, ...) */
#define NOT_KNOWN      16       /* split: this hunter's sidecar is on disk but not in the view */
#define OTHER_FILE     18       /* split card: its sidecar could not be written: written into the other one, done */
#define OLDER_SET_APART 19      /* what an older Heavenfall left set apart into hfheavN, the file cleaned of it */
#define OLDER_KEPT     20       /* hfheavN could not be read or written, or it is full: the file keeps it */

/* note bits */
#define BIT_CARRY      0x01     /* split: the left-overs carried; join: the flag update written */
#define BIT_KEPT       0x02     /* the kept file was written */
#define BIT_ORIGINAL   0x04     /* the original was kept */
#define BIT_RETRIED    0x08     /* the sidecar was deleted and written again */
#define BIT_B          0x10     /* the image written (split) or joined (join) is b, else a */
#define BIT_CARRY_LOST 0x20     /* split: the flag update's image was not on disk: its left-overs lost */
#define BIT_DROP_ALL   0x40     /* split: the file written whole with the mark "drop all" */
#define BIT_KEEP       0x80     /* split: the file written whole with the mark "keep flagged" */
#define BIT_LACKS      (BIT_DROP_ALL | BIT_KEEP)    /* both: with the mark "lacks"; split card: the card's mark */

/* ---- bytes -------------------------------------------------------------------------------------------------------- */

static void zero(u8 *p, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        p[i] = 0;
}

static void copy(u8 *dst, const u8 *src, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        dst[i] = src[i];
}

static int same(const u8 *a, const u8 *b, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        if (a[i] != b[i])
            return 0;
    return 1;
}

static u32 rd32(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }

#define U32(p, off) (*(volatile u32 *)((p) + (off)))

/* MH4G's file task has a byte that says a transfer of hunters is on (save_layout.transfer: its offset, 0 in a version
 * with none): the file buffers are then the transfer's own (other sizes, another hunter's id), and none of the four
 * sites touches them */
static int in_transfer(const u8 *task)
{
    return task != 0 && save_layout.transfer != 0 && ((const volatile u8 *)task)[save_layout.transfer] != 0;
}

/* ---- the state and its log ------------------------------------------------------------------------------------- */

static void state_ready(void)
{
    if (S->magic != STATE_MAGIC) {
        zero((u8 *)S, sizeof *S);
        S->magic = STATE_MAGIC;
        S->version = STATE_VERSION;
        S->card_slot = NO_SLOT;
    }
}

static void note(u32 site, u32 slot, u32 what, u32 bits, s32 core, s32 io, u32 generation)
{
    struct note *n = &S->log[S->notes & (LOG_RING - 1)];
    n->site = (u8)site;
    n->slot = (u8)slot;
    n->what = (u8)what;
    n->bits = (u8)bits;
    n->core = core;
    n->io = io;
    n->generation = generation;
    S->notes++;
}

/* ---- names ---------------------------------------------------------------------------------------------------------- */

#define NAME_USER_EXTRAS 0      /* hfxu<slot><a|b> */
#define NAME_CARD_EXTRAS 1      /* hfxc<slot><a|b> */
#define NAME_ORIGINAL    2      /* hfold<slot> */
#define NAME_KEPT        3      /* hfkeep<slot> */
#define NAME_GAME_USER   4      /* user<slot>, the game's own */
#define NAME_HEAV        5      /* hfheav<slot> */

static u32 put(char *out, u32 n, const char *text)
{
    while (*text)
        out[n++] = *text++;
    return n;
}

/* Names in files.py. For the live image pair which is 0 (a) or 1 (b).
 * For archives 0 is the first file, 1..64 add suffixes 00..63. */
static const char *name_of(u32 what, u32 slot, u32 which)
{
    static const char *const stems[] = {"hfxu", "hfxc", "hfold", "hfkeep", "user", "hfheav"};
    char *out = S->name;
    u32 n = put(out, 0, stems[what]);
    out[n++] = (char)('1' + slot);
    if (what == NAME_USER_EXTRAS || what == NAME_CARD_EXTRAS)
        out[n++] = (char)('a' + which);
    if (what == NAME_KEPT && which) {
        u32 tens=0;
        for (--which; which>=10; which-=10) ++tens;
        out[n++] = (char)('0'+tens);
        out[n++] = (char)('0'+which);
    }
    out[n] = 0;
    return out;
}

/* ---- file access: an inline request through the game's manager ------------------------------------------------ */

struct saved {
    u32 result;
    u8 status, archive, cancel, posted, check_free, commit;
};

/* The words the game's task polls kept while our request runs (FUN_00c17f58 resets them), once the file thread is
 * idle (so they are final), and the request made inline */
static void io_begin(struct saved *s)
{
    u8 *m = file_manager;
    file_thread_wait(*(u8 **)(m + M_THREAD));
    s->result = U32(m, M_RESULT);
    s->status = m[M_STATUS];
    s->archive = m[M_ARCHIVE];
    s->cancel = m[M_CANCEL];
    s->posted = m[M_POSTED];
    s->check_free = m[M_CHECK_FREE];
    s->commit = m[M_COMMIT];
    m[M_POSTED] = 0;
}

static void io_end(const struct saved *s)
{
    u8 *m = file_manager;
    U32(m, M_RESULT) = s->result;
    m[M_STATUS] = s->status;
    m[M_ARCHIVE] = s->archive;
    m[M_CANCEL] = s->cancel;
    m[M_POSTED] = s->posted;
    m[M_CHECK_FREE] = s->check_free;
    m[M_COMMIT] = s->commit;
}

/* Whether the extdata can be used: the task not in its no-extdata mode and the manager holding the extdata's id. A
 * launch's first title reads the slots (FUN_005d8444 state 5) before anything has set that id (the boot's extdata
 * steps FUN_002ad088 come at state 7): then it is set here as FUN_002af390 sets it before its look at an extdata file,
 * FUN_00c195fc(manager, task + 0x150), which keeps -1 when the extdata does not mount */
static int io_ready(u8 *task)
{
    u8 *m = file_manager;
    struct saved saved;
    if (task == 0 || m == 0 || (U32(task, T_FLAGS) & FLAG_NO_EXTDATA))
        return 0;
    if (U32(m, M_EXTDATA) == 0xFFFFFFFFu && U32(task, T_EXTDATA) != 0xFFFFFFFFu) {
        io_begin(&saved);
        file_extdata_set(m, U32(task, T_EXTDATA));
        io_end(&saved);
    }
    return U32(m, M_EXTDATA) != 0xFFFFFFFFu;
}

#define OP_READ   0
#define OP_WRITE  1
#define OP_DELETE 2

/* One file read, written or deleted at once: 0, or the request's error */
static s32 request(u32 op, u32 archive, const char *name, u8 *buffer, u32 size)
{
    u8 *m = file_manager;
    struct saved saved;
    s32 result;
    io_begin(&saved);
    file_request_entry(&S->entry, name, buffer, size, 0);
    if (op == OP_READ)
        file_read_sync(m, &S->entry, 1, archive);
    else if (op == OP_WRITE)
        file_write_sync(m, &S->entry, 1, archive, 1, 1);    /* as the game's own extdata writes pass them */
    else
        file_delete_sync(m, &S->entry, 1, archive, 1);
    result = (s32)U32(m, M_RESULT);
    if (result == 0 && m[M_STATUS] != 0)
        result = -1;                                        /* cancelled */
    io_end(&saved);
    return result;
}

#define MISSING   0
#define PRESENT   1
#define UNREADABLE 2
#define LONGER     3                 /* recovery file extends past the requested layout */

/* Whether the file exists: 0 (asked) or the error, `found` set */
static s32 exists(u32 archive, const char *name, u8 *found)
{
    struct saved saved;
    s32 result;
    *found = 1;
    io_begin(&saved);
    result = file_exists_sync(file_manager, name, archive, found);
    io_end(&saved);
    return result;
}

/* A short read leaves the cleared tail. A longer file overwrites the
 * sentinel and reads as zeros, except when probing the archive layout. */

static u32 read_file(const char *name, u8 *buffer, u32 size, s32 *io)
{
    u8 found;
    u32 i;
    zero(buffer, size);
    for (i = 0; i < SENTINEL; i++)
        buffer[size + i] = SENTINEL_BYTE;
    *io = request(OP_READ, ARCHIVE_EXTDATA, name, buffer, size + SENTINEL);
    if (*io == 0) {
        for (i = 0; i < SENTINEL; i++)
            if (buffer[size + i] != SENTINEL_BYTE) {
                if (size==OLD_KEPT || size==KEPT_SIZE) return LONGER;
                zero(buffer, size);
                break;
            }
        return PRESENT;
    }
    zero(buffer, size);
    return exists(ARCHIVE_EXTDATA, name, &found) == 0 && !found ? MISSING : UNREADABLE;
}

/* A sidecar written once, never deleted: for a file that holds what is in no other file (read whole, so of the right
 * size, where the retry below helps nothing): 0 or the error (B53) */
static s32 write_once(const char *name, u8 *image, u32 size)
{
    return request(OP_WRITE, ARCHIVE_EXTDATA, name, image, size);
}

/* A sidecar written; when that fails, the file deleted and written again (an extdata file keeps the size it was made
 * with: a file of another size refuses every write): 0 or the error. Only over a file whose loss loses nothing (one
 * that read as no image, or whose image is in another file); a file that holds what is in no other: write_once */
static s32 write_sidecar(const char *name, u8 *image, u32 size, u32 *bits)
{
    s32 result = request(OP_WRITE, ARCHIVE_EXTDATA, name, image, size);
    if (result != 0) {
        request(OP_DELETE, ARCHIVE_EXTDATA, name, image, size);
        result = request(OP_WRITE, ARCHIVE_EXTDATA, name, image, size);
        *bits |= BIT_RETRIED;
    }
    return result;
}

/* ---- what an older Heavenfall left ------------------------------------------------------------------------------- */

/* The file's content MH4U lacks set apart into hfheavN (`side`: HF_HEAV_SIZE + SENTINEL bytes), then cleaned out of
 * the file (placeholders in place). 1 when the file holds
 * none of it now, 0 when it keeps it (hfheavN unreadable, full or not written): noted */
static int heav_strip(u32 site, u32 slot, u8 *file, u32 size, u8 *side)
{
    u32 bits = 0;
    s32 io = 0;
    int code, held;
    if (save_layout.no_heav || hf_heav_has(file, size) <= 0)    /* a version no older Heavenfall made files in */
        return 1;
    if (read_file(name_of(NAME_HEAV, slot, 0), side, HF_HEAV_SIZE, &io) == UNREADABLE) {
        note(site, slot, OLDER_KEPT, 0, 0, io, 0);
        return 0;
    }
    io = 0;
    held = hf_heav_blocks(side, HF_HEAV_SIZE) > 0;          /* blocks read: a file of the right size, kept (B53) */
    code = hf_heav_append(file, size, side, HF_HEAV_SIZE, slot + 1);   /* a missing file reads as zeros: a new one */
    if (code == (int)HF_HEAV_APPENDED)
        io = held ? write_once(name_of(NAME_HEAV, slot, 0), side, HF_HEAV_SIZE)
                  : write_sidecar(name_of(NAME_HEAV, slot, 0), side, HF_HEAV_SIZE, &bits);
    if ((code != (int)HF_HEAV_APPENDED && code != (int)HF_HEAV_ALREADY) || io != 0) {
        note(site, slot, OLDER_KEPT, bits, code, io, 0);
        return 0;
    }
    note(site, slot, OLDER_SET_APART, bits, hf_heav_clean(file, size), 0, (u32)hf_heav_blocks(side, HF_HEAV_SIZE));
    return 1;
}

/* ---- the images of a slot ----------------------------------------------------------------------------------------- */

struct pair {
    u8 *image[2];               /* a, b */
    u32 size, kind;
    u32 state[2];               /* MISSING, PRESENT, UNREADABLE */
    s32 io;
};

/* The pair's two images, one after the other at `at` */
static void pair_init(struct pair *p, u8 *at, u32 size, u32 kind)
{
    p->image[0] = at;
    p->image[1] = at + size;
    p->size = size;
    p->kind = kind;
    p->state[0] = p->state[1] = MISSING;
    p->io = 0;
}

/* Both files read: 1, or 0 when one could not be (it exists, or might) */
static int pair_read(struct pair *p, u32 what, u32 slot)
{
    s32 io;
    u32 g;
    p->io = 0;
    for (g = 0; g < 2; g++) {
        p->state[g] = read_file(name_of(what, slot, g), p->image[g], p->size, &io);
        if (what == NAME_USER_EXTRAS && (p->state[g] == UNREADABLE ||
            (p->state[g] == PRESENT && hf_extras_image_kind(p->image[g],p->size) != HF_EXTRAS_USER)))
            p->state[g] = read_file(name_of(what, slot, g), p->image[g], p->size, &io);
        if (p->state[g] == UNREADABLE)
            p->io = io;
    }
    return p->state[0] != UNREADABLE && p->state[1] != UNREADABLE;
}

static int pair_on_disk(const struct pair *p) { return p->state[0] == PRESENT || p->state[1] == PRESENT; }

static u32 pair_newest(const struct pair *p)
{
    return hf_extras_newest_generation(p->image[0], p->size, p->image[1], p->size, p->kind);
}

static int pair_pick(const struct pair *p, u32 tag, const u8 *identity, u32 slot)
{
    return hf_extras_pick(p->image[0], p->size, p->image[1], p->size, p->kind, tag, identity, slot + 1);
}

static int pair_target(const struct pair *p, int picked)
{
    return hf_extras_write_slot(p->image[0], p->size, p->image[1], p->size, p->kind, picked);
}

static int valid(const struct pair *p, int which)
{
    return hf_extras_image_kind(p->image[which], p->size) == (int)p->kind;
}

/* A bad image may be an interrupted write or a damaged committed bank.
 * Only reuse it once the hunter's outstanding claim is accounted for. */
static int torn_bank(const struct pair *p, int which) { return p->state[which] == PRESENT && !valid(p, which); }

/* Do not rotate an unresolved legacy pair out of existence. The normal whole-file fallback
 * keeps play and saving available. A matching successor supersedes its older generation. */
static int unresolved(const struct pair *p, const u8 *identity, u32 slot, u32 tag)
{
    int g, exact = 0, legacy = 0;
    for (g = 0; g < 2; ++g) {
        const u8 *image = p->image[g];
        if (p->state[g] == MISSING)
            continue;
        if (valid(p, g) && hf_extras_owned_by(image, identity, slot + 1)) {
            if ((rd32(image + 0x2C8) & 0xFFFF) == 0x5046)
                legacy = 1;
            if (exact == 0 && rd32(image + HF_EXTRAS_TAG_AT) == tag)
                exact = 1;
        }
    }
    return legacy && exact != 1;
}

static int foreign(const struct pair *p, int which, const u8 *identity, u32 slot)
{
    return valid(p, which) && !hf_extras_owned_by(p->image[which], identity, slot + 1);
}

static int own(const struct pair *p, int which, const u8 *identity, u32 slot)
{
    return valid(p, which) && hf_extras_owned_by(p->image[which], identity, slot + 1);
}

static int any_own(const struct pair *p, const u8 *identity, u32 slot)
{
    return own(p, 0, identity, slot) || own(p, 1, identity, slot);
}

/* A hunter leaving the slot takes its newest image of each kind. Two
 * different former owners can still be in the pair after a single save. */
static int displaced(const struct pair *p, const u8 *identity, u32 slot, const u8 **out)
{
    int n = 0;
    for (int g=0; g<2; ++g)
        if (foreign(p,g,identity,slot)) out[n++] = p->image[g];
    if (n == 2) {
        if (hf_extras_generation(out[1]) > hf_extras_generation(out[0])) {
            const u8 *tmp = out[0];
            out[0] = out[1];
            out[1] = tmp;
        }
        if (hf_extras_owned_by(out[1],out[0]+HF_EXTRAS_IDENTITY_IN,out[0][HF_EXTRAS_SLOT_AT])) --n;
    }
    return n;
}

/* Which of the pair is this hunter's flag update (generation `generation`, `left` entries flagged): 0, 1, or -1 */
static int flag_image(const struct pair *p, const u8 *identity, u32 slot, u32 generation, u32 left)
{
    int g;
    for (g = 0; g < 2; g++)
        if (own(p, g, identity, slot) && hf_extras_generation(p->image[g]) == generation) {
            if (S->slots[slot].flags & DEFER_FLAGS) {
                if (rd32(p->image[g]+HF_EXTRAS_CRC_AT)!=S->card_source) continue;
                hf_extras_card_flags(p->image[g],S->waiting,1);
            }
            if (hf_extras_left_over(p->image[g]) == left) return g;
        }
    return -1;
}

/* ---- the userN file: split ------------------------------------------------------------------------------------------- */

/* The write ends as the game's own failed ones do (save_task_error 0x2ACF8C): its message, a button, -1 to who asked.
 * Nothing of the file is written, and nothing follows it. */
static void refuse_write(void)
{
    save_file_message(file_task, 0x16, 3);
    file_task[T_MESSAGE] = 3;
    U32(file_task, T_STEP) = STEP_MESSAGE;
}

/* The fallback is a complete live inventory plus the one claim the live view does not own.
 * A cold load can retry even if every save since the first failed read was whole.
 * A copy into another slot has no claim there to name what waits: it is refused before anything is published. */
static u32 user_whole(struct slot *s, u8 *buf)
{
    /* A whole file can name a previous suffix, but cannot describe stock newly
     * detached from an alias in a full box. Never publish an unbacked withdrawal. */
    if (s->copy_from || S->items[s-S->slots].uncommitted) {
        refuse_write();
        return BIT_LACKS;
    }
    u32 slot = (u32)(s-S->slots);
    struct waiting_items *r = &S->items[slot];
    u8 *m = buf+HF_SELECTOR;
    if (s->flags & PENDING) r->frozen=1;
    encode_gear(buf);
    if (r->balance[4]) {
        copy(m,r->balance,28);
        return m[4]==3 ? BIT_DROP_ALL : m[4]==2 ? BIT_KEEP : BIT_LACKS;
    }
    zero(m,28);
    hf_clean_mark(m,3,buf+USER_IDENTITY_AT,slot+1,save_layout.card!=0,0);
    return BIT_DROP_ALL;
}

#define STAGE 1                 /* hfkeepN00, only while changing hfkeepN */
#define LAST_KEEP 64            /* extdata itself holds at most 64 files */

static int store_kept(u32 slot, u32 index, u8 *data, u8 *check, s32 *io)
{
    const char *name = name_of(NAME_KEPT, slot, index);
    *io = write_once(name, data, KEPT_SIZE);
    /* A truncated fixed-size file also needs replacement. Only called for
     * an empty target or after verifying a second copy of every valid half.
     * The file manager rejects size mismatches before writing (study_beta). */
    if (*io == -0xC) {
        *io = request(OP_DELETE,ARCHIVE_EXTDATA,name,data,KEPT_SIZE);
        if (!*io) *io = write_once(name,data,KEPT_SIZE);
    }
    return !*io && read_file(name,check,KEPT_SIZE,io)==PRESENT && same(data,check,KEPT_SIZE);
}

static int written(const u8 *p, u32 n)
{
    while (n--)
        if (p[n]) return 1;
    return 0;
}

static u32 halves(const u8 *p)
{
    return (hf_extras_image_kind(p,USER_IMAGE)==HF_EXTRAS_USER ? 1 : 0) |
           (hf_extras_image_kind(p+USER_IMAGE,CARD_IMAGE)==HF_EXTRAS_CARD ? 2 : 0);
}

enum archive_state { ARCHIVE_ERROR=-1, CURRENT, GROW, INDEPENDENT };

/* The original file can grow or gain its other half. Before touching either
 * sole copy, put the entire result in 00 and read it back. After a cut, 00
 * either lacks a half (the original is intact) or covers the entire original.
 * Never remove an independent copy brought in from another backup. */
static __attribute__((noinline)) int read_primary(u32 slot, u8 *buf, s32 *io)
{
    u8 *kept = buf + TAIL_KEPT, *stage = buf + TAIL_COPY;
    const char *name = name_of(NAME_KEPT,slot,0);
    u32 state = read_file(name,kept,KEPT_SIZE,io);
    if (state==UNREADABLE) return ARCHIVE_ERROR;
    if (state==LONGER) return INDEPENDENT;
    int layout = CURRENT;
    /* A v1/v2 user can also be in an already expanded file. Probe the
     * boundary only if the full read left the byte there zero, so that
     * actual file data cannot be mistaken for the sentinel. */
    if (state==PRESENT && kept[4]<3 && !kept[OLD_KEPT] &&
        hf_extras_image_kind(kept+USER_IMAGE,CARD_IMAGE)!=HF_EXTRAS_CARD) {
        state = read_file(name,stage,OLD_KEPT,io);
        if (state==PRESENT && same(stage,kept,OLD_KEPT)) {
            copy(kept+USER_IMAGE,stage+OLD_USER,CARD_IMAGE);
            zero(kept+OLD_USER,USER_IMAGE-OLD_USER);
            layout=GROW;
        } else if (state!=LONGER) return ARCHIVE_ERROR;
    }
    state = read_file(name_of(NAME_KEPT,slot,STAGE),stage,KEPT_SIZE,io);
    if (state==UNREADABLE) return ARCHIVE_ERROR;
    if (state==LONGER) return INDEPENDENT;
    if (state==PRESENT) {
        u32 have=halves(kept), safe=halves(stage), both=have & safe;
        /* The replacement holds all that the archive holds. A half that is there and unreadable was cut in its write:
         * its hunter's files are still the live ones. */
        if (((have & ~safe & 1) && written(stage,USER_IMAGE)) ||
            ((have & ~safe & 2) && written(stage+USER_IMAGE,CARD_IMAGE))) safe=both;
        else if (((both&1) && !same(kept,stage,USER_IMAGE)) ||
            ((both&2) && !same(kept+USER_IMAGE,stage+USER_IMAGE,CARD_IMAGE)) ||
            (have!=both && safe!=both)) return INDEPENDENT;
        if (safe!=both) {
            if (!store_kept(slot,0,stage,buf+TAIL_ORIGINAL,io)) return ARCHIVE_ERROR;
            copy(kept,stage,KEPT_SIZE);
            layout=CURRENT;
        }
        if ((*io=request(OP_DELETE,ARCHIVE_EXTDATA,name_of(NAME_KEPT,slot,STAGE),stage,KEPT_SIZE))) return ARCHIVE_ERROR;
    }
    return layout;
}

/* Once both halves are taken, use further, immutable pairs. They need no
 * journal: the live sources stay untouched until every write verifies. */
static __attribute__((noinline)) int keep_others(u32 slot, u8 *buf, const struct pair *user,
                                                const struct pair *card, u32 *bits, s32 *io)
{
    const u8 *wanted[2][2];
    int count[2];
    count[0]=displaced(user,buf+USER_IDENTITY_AT,slot,wanted[0]);
    count[1]=displaced(card,buf+USER_IDENTITY_AT,slot,wanted[1]);
    u8 *kept=buf+TAIL_KEPT, *check=buf+TAIL_ORIGINAL;
    int layout=read_primary(slot,buf,io);
    if (layout==ARCHIVE_ERROR) return !count[0] && !count[1];
    for (u32 index=0; index<=LAST_KEEP; ++index) {
        if (index==STAGE) continue;
        if (index) {
            u32 state=read_file(name_of(NAME_KEPT,slot,index),kept,KEPT_SIZE,io);
            if (state==UNREADABLE) return 0;
            if (state==LONGER) continue;
        } else if (layout==INDEPENDENT) {
            if (!count[0] && !count[1]) return 1;
            continue;
        }
        u32 have=halves(kept);
        /* An older archive grows only for something to keep: a full storage must not stop an ordinary save. */
        int changed=!index && layout==GROW && (count[0] || count[1]);
        for (int k=0;k<2;k++) {
            if (!count[k]) continue;
            u8 *dst=kept+(k ? USER_IMAGE : 0);
            int n=0;
            if (have & (1u<<k)) {
                /* The first file may hold either of two former hunters. */
                for (;n<count[k];++n) {
                    const u8 *src=wanted[k][n];
                    if (hf_extras_owned_by(dst,src+HF_EXTRAS_IDENTITY_IN,src[HF_EXTRAS_SLOT_AT]) &&
                        (hf_extras_generation(dst)>hf_extras_generation(src) ||
                         rd32(dst+HF_EXTRAS_CRC_AT)==rd32(src+HF_EXTRAS_CRC_AT))) break;
                }
                if (n==count[k]) continue;
            } else {
                if (index && have) continue;
                copy(dst,wanted[k][0],k ? CARD_IMAGE : USER_IMAGE);
                changed=1;
            }
            --count[k];
            wanted[k][n]=wanted[k][count[k]];
        }
        if (changed) {
            if (have && !store_kept(slot,STAGE,kept,check,io)) return 0;
            if (!store_kept(slot,index,kept,check,io)) return 0;
            if (have) request(OP_DELETE,ARCHIVE_EXTDATA,name_of(NAME_KEPT,slot,STAGE),kept,KEPT_SIZE);
            *bits |= BIT_KEPT;
        }
        if (!count[0] && !count[1]) return 1;
    }
    return 0;
}

/* 1 if a kept original is whole: the end of an enciphered file is never zero (a copy cut after its file was made, or
 * in its write, is) */
static int original_whole(const u8 *file)
{
    u32 i;
    for (i = USER_FILE - 16; i < USER_FILE; i++)
        if (file[i] != 0)
            return 1;
    return 0;
}

/* The file as it is on disk (its enciphered bytes) kept once, as the original, before it is first written clean. An
 * original kept before is never written over when it is this file or whole (an earlier original); one cut (made but
 * never written whole) is written again */
static int keep_original(u32 slot, u8 *buf, u32 *bits, s32 *io)
{
    u8 found;
    *io = exists(ARCHIVE_EXTDATA, name_of(NAME_ORIGINAL, slot, 0), &found);
    if (*io != 0)
        return 0;
    *io = request(OP_READ, ARCHIVE_SAVE, name_of(NAME_GAME_USER, slot, 0), buf + TAIL_COPY, USER_FILE);
    if (*io != 0)
        return 0;
    if (found) {
        *io = request(OP_READ, ARCHIVE_EXTDATA, name_of(NAME_ORIGINAL, slot, 0), buf + TAIL_ORIGINAL, USER_FILE);
        if (*io != 0)
            return 0;                               /* what it holds is not known: left alone */
        if (same(buf + TAIL_ORIGINAL, buf + TAIL_COPY, USER_FILE) || original_whole(buf + TAIL_ORIGINAL))
            return 1;                               /* this file, or an earlier original: never written over */
    }
    /* none, or a copy cut short; this file has content of its own too */
    *io = write_sidecar(name_of(NAME_ORIGINAL, slot, 0), buf + TAIL_COPY, USER_FILE, bits);
    if (*io != 0)
        return 0;
    *bits |= BIT_ORIGINAL;
    return 1;
}

/* Only a different published user file advances the in-memory balance.
 * If publication cannot be checked, keep both revisions until a cold read. */
static int disk_check(struct slot *s, u32 slot, u8 *buf)
{
    struct waiting_items *r = &S->items[slot];
    u32 raw;
    u8 found;
    if (request(OP_READ,ARCHIVE_SAVE,name_of(NAME_GAME_USER,slot,0),buf+TAIL_COPY,USER_FILE)==0)
        raw = hf_extras_crc32(buf+TAIL_COPY,USER_FILE);
    else if (!(s->flags & USER_TAG) &&
             exists(ARCHIVE_SAVE,name_of(NAME_GAME_USER,slot,0),&found)==0 && !found)
        raw = s->disk_gen = 0;
    else {
        /* A subsequent whole write could obscure whether this split landed. Keep both until reload. */
        if (s->flags & PENDING) r->frozen = 1;
        return 0;
    }
    if (s->flags & PENDING) {
        if (raw != s->user_disk) {
            s->user_tag = s->pending_tag;
            s->disk_gen = s->pending_gen;
            s->flags |= USER_TAG;
            copy(r->balance,r->pending,28);
            r->uncommitted=0;
            s->user_left = 0;
        }
        s->flags &= ~PENDING;
    }
    s->user_disk = raw;
    return 1;
}

/* The image the userN on disk goes with, which this split must not write over: the one of disk_gen, else the one of
 * the file's tag (else the newest) */
static int disk_image(const struct slot *s, const struct pair *p, const u8 *identity, u32 slot)
{
    int g;
    if (s->disk_gen != 0)
        for (g = 0; g < 2; g++)
            if (valid(p, g) && hf_extras_generation(p->image[g]) == s->disk_gen)
                return g;
    return pair_pick(p, (s->flags & USER_TAG) ? s->user_tag : 0, identity, slot);
}

/* 1 unless the file on disk names a bank that cannot be seen whole now: one read badly just this time looks torn */
static int source_seen(const struct slot *s, const struct pair *p, const u8 *identity, u32 slot)
{
    int g = disk_image(s, p, identity, slot);
    return s->disk_gen == 0 || (g >= 0 && hf_extras_generation(p->image[g]) == s->disk_gen);
}

/* 1 when a split set nothing apart: the image is its header alone. Layered Gear leaves its mark in every save, a choice
 * or not; the own card's spare bytes go back as they were */
#define IMAGE_LAYERED  0x374
#define IMAGE_SPARE    0xD40
static int holds_nothing(const u8 *image)
{
    u32 i;
    for (i = HF_EXTRAS_HEADER_SIZE; i < USER_IMAGE; i++)
        if (image[i] && !(i == IMAGE_LAYERED + 1 && image[i] == 0x4C) && !(i >= IMAGE_SPARE && i < IMAGE_SPARE + 28))
            return 0;
    return 1;
}

/* Keep the two stages of the split within Thumb branch range. */
static __attribute__((noinline)) u32 publish_user(u32 slot, u8 *buf, const struct pair *user, u32 bits, int copying)
{
    struct slot *s = &S->slots[slot];
    struct waiting_items *r = &S->items[slot];
    u8 *identity = buf + USER_IDENTITY_AT, *image, *carried;
    int target, carry, torn;
    u32 generation;
    s32 io, core;
    carry = -1;
    if (r->balance[4]==2) {
        int g;
        for (g=0;g<2;g++)
            if (valid(user,g) && hf_clean_matches(r->balance,user->image[g],identity,slot+1)) carry=g;
        if (carry<0) {
            note(SITE_SPLIT_USER,slot,NOT_KNOWN,user_whole(s, buf),0,0,0);
            return NOT_KNOWN;
        }
        if (user->image[carry][4]==3) copy(user->image[carry]+HF_DEBT,r->debt,HF_DEBT_SIZE);
        hf_clean_suffix(user->image[carry],r->balance);
    }
    target = pair_target(user, carry >= 0 ? carry : disk_image(s, user, identity, slot));
    /* keep_others dealt with the archive. Only the revision still named
     * by the destination can block rotation, regardless of its owner. */
    if (s->disk_gen && valid(user,target) && hf_extras_generation(user->image[target])==s->disk_gen) {
        note(SITE_SPLIT_USER,slot,NOT_KNOWN,user_whole(s, buf),0,0,0);
        return NOT_KNOWN;
    }
    image = user->image[target];
    carried = carry >= 0 ? user->image[carry] : 0;
    if (s->copy_from) {
        u32 from = s->copy_from - 1;
        const u8 *claim=S->items[from].balance;
        struct pair source;
        /* A copy is an independent publication. Rebind only the verified
         * suffix in scratch. The source slot and both of its files stay intact. */
        pair_init(&source,buf+TAIL_HEAV,USER_IMAGE,HF_EXTRAS_USER);
        pair_read(&source,NAME_USER_EXTRAS,from);
        for (int g=0;g<2;g++)
            if (valid(&source,g) && claim[4]==2 && hf_clean_matches(claim,source.image[g],identity,from+1)) {
                carried=source.image[g];
                carried[HF_EXTRAS_SLOT_AT]=(u8)(slot+1);
                if (carried[4]==3) copy(carried+HF_DEBT,S->items[from].debt,HF_DEBT_SIZE);
                hf_clean_suffix(carried,claim);
                break;
            }
        if (!carried) {
            note(SITE_SPLIT_USER,slot,NOT_KNOWN,user_whole(s,buf),0,0,0);
            return NOT_KNOWN;
        }
    }
    generation = s->user_newest + 1;
    torn = torn_bank(user,target) || (user->state[target]==PRESENT && image[4]<3);
    bits |= (target ? BIT_B : 0) | (carried ? BIT_CARRY : 0);
    copy(buf + TAIL_COPY, buf, USER_FILE);                  /* put back if the sidecar cannot be written */
    core = hf_clean_split(buf,slot+1,carried,image,generation,USER_IDENTITY_AT,
                          save_control+SAVE_SETS,LINKS(slot),
                          s->disk_gen && own(user,!target,identity,slot) &&
                          hf_extras_generation(user->image[!target])==s->disk_gen ? user->image[!target] : 0);
    if (core < 0) {
        copy(buf,buf+TAIL_COPY,USER_FILE);
        note(SITE_SPLIT_USER,slot,CORE_FAILED,bits|user_whole(s, buf),core,0,generation);
        return CORE_FAILED;
    }
    if (!carried && !pair_on_disk(user) && holds_nothing(image)) {
        /* Nothing of ours in the hunter nor beside it: the plain game's own file, to the byte */
        copy(buf+HF_SELECTOR,buf+TAIL_COPY+HF_SELECTOR,28);
        zero(r->balance,28);
        s->disk_gen = 0;
        note(SITE_SPLIT_USER,slot,NOTHING,0,0,0,0);
        return NOTHING;
    }
    io = torn ? write_sidecar(name_of(NAME_USER_EXTRAS,slot,(u32)target),image,USER_IMAGE,&bits)
              : write_once(name_of(NAME_USER_EXTRAS,slot,(u32)target),image,USER_IMAGE);
    if (io || read_file(name_of(NAME_USER_EXTRAS,slot,(u32)target),buf+TAIL_ORIGINAL,USER_IMAGE,&io)!=PRESENT ||
        !same(buf+TAIL_ORIGINAL,image,USER_IMAGE)) {
        /* Only undo our own failed creation. No publication can reference it. */
        if (user->state[target]==MISSING)
            request(OP_DELETE,ARCHIVE_EXTDATA,name_of(NAME_USER_EXTRAS,slot,(u32)target),image,USER_IMAGE);
        copy(buf,buf+TAIL_COPY,USER_FILE);
        note(SITE_SPLIT_USER,slot,WRITE_FAILED,bits|user_whole(s, buf),core,io,generation);
        return WRITE_FAILED;
    }
    S->staged=1u << (slot+SLOTS);
    hf_clean_balance(r->pending,image,identity,slot+1);
    if (copying) copy(r->debt,image+HF_DEBT,HF_DEBT_SIZE);
    /* the file's tag once its write is known to have landed (the next split's disk_check) */
    s->pending_tag = hf_extras_user_tag(buf);
    s->pending_tail = hf_extras_tail_crc(buf);
    s->pending_gen = generation;
    s->user_newest = generation;
    s->flags |= PENDING | USER_ON_DISK;
    note(SITE_SPLIT_USER, slot, DONE, bits, core, 0, generation);
    return DONE;
}

static __attribute__((noinline)) u32 split_user(u8 *task, u8 *buf, u32 size)
{
    u32 slot = task ? U32(task, T_KIND) : 0xFF, bits = 0;
    struct slot *s;
    struct pair user, card;
    s32 io = 0;
    int has, copying, known;
    u8 *identity;

    if (in_transfer(task))
        return REFUSED;
    state_ready();
    if (slot >= SLOTS || size != USER_FILE || buf == 0) {
        note(SITE_SPLIT_USER, slot, REFUSED, 0, 0, 0, 0);
        return REFUSED;
    }
    s = &S->slots[slot];
    struct waiting_items *r = &S->items[slot];
    u32 from = U32(save_control, SAVE_LOADED);
    copying = from < SLOTS && from != slot && same(S->items[from].owner,buf+USER_IDENTITY_AT,8);
    if (!same(r->owner,buf+USER_IDENTITY_AT,8)) {
        /* A cut may still leave the former hunter in this slot. Preserve
         * its committed generation (and any pending publication check). */
        s->flags = (s->flags & PENDING) | USER_KNOWN;
        s->user_left = s->user_late = s->user_flagged = 0;
        zero((u8 *)r,sizeof *r);
        copy(r->owner,buf+USER_IDENTITY_AT,8);
    }
    s->copy_from = 0;
    if (copying) {
        /* The view is the source's. What waited or was unresolved here goes with the hunter written over. */
        const u8 *claim = S->items[from].balance;
        s->flags = (s->flags & ~ORIGINAL) | USER_KNOWN;
        if ((claim[4] && claim[4] != 3) || !(S->slots[from].flags & USER_KNOWN))
            s->copy_from = from + 1;
    }
    encode_gear(buf);
    S->staged=0;
    S->saves++;
    s->flags = (s->flags & ~KEPT_OK) | PLAN;                /* this save's: the card split after it reads it */
    has = hf_extras_user_has(buf, USER_FILE);
    identity = buf + USER_IDENTITY_AT;
    if (!io_ready(task)) {
        note(SITE_SPLIT_USER, slot, NO_IO, user_whole(s, buf), has, 0, s->user_newest);
        return NO_IO;
    }
    /* Encode first, so that legacy cleanup never takes a tester piece into hfheav. */
    if (!heav_strip(SITE_SPLIT_USER,slot,buf,USER_FILE,buf+TAIL_HEAV)) {
        note(SITE_SPLIT_USER,slot,OLDER_KEPT,user_whole(s, buf),0,0,0);
        return OLDER_KEPT;
    }
    pair_init(&user, buf + TAIL_A, USER_IMAGE, HF_EXTRAS_USER);
    pair_init(&card, buf + TAIL_CARD_A, CARD_IMAGE, HF_EXTRAS_CARD);
    known = !r->frozen && disk_check(s,slot,buf);
    if (!pair_read(&user, NAME_USER_EXTRAS, slot) || !pair_read(&card, NAME_CARD_EXTRAS, slot)) {
        note(SITE_SPLIT_USER, slot, READ_FAILED, user_whole(s, buf), has, user.io ? user.io : card.io,
             s->user_newest);
        return READ_FAILED;
    }
    s->flags = (s->flags & ~USER_ON_DISK) | (pair_on_disk(&user) ? USER_ON_DISK : 0);
    s->user_newest = pair_newest(&user);
    if (copying) zero(r->balance,28);
    /* A failed read is never a vacancy. A repeatedly invalid inactive file is
     * replaceable on the very first conversion, even with no sibling. */
    if (!known || s->user_newest==0xffffffffu ||
        ((torn_bank(&user,0) || torn_bank(&user,1)) && !source_seen(s,&user,identity,slot))) {
        note(SITE_SPLIT_USER,slot,NOT_KNOWN,user_whole(s, buf),has,0,s->user_newest);
        return NOT_KNOWN;
    }
    if (!keep_others(slot, buf, &user, &card, &bits, &io)) {
        note(SITE_SPLIT_USER, slot, KEPT_FAILED, bits | user_whole(s, buf), has, io, s->user_newest);
        return KEPT_FAILED;
    }
    s->flags |= KEPT_OK;
    if (!(s->flags & USER_KNOWN)) {
        /* A published selector proves a verified bank existed. Damage to either
         * sibling says nothing about whether that revision can come back. */
        if (r->balance[4]==1 || r->balance[4]==2 ||
            (r->balance[4]==4 && any_own(&user,identity,slot))) {
            note(SITE_SPLIT_USER,slot,NOT_KNOWN,bits|user_whole(s,buf),0,0,s->user_newest);
            return NOT_KNOWN;
        }
        s->flags |= USER_KNOWN;
        if (s->flags & TITLE_CONTENT) s->flags |= ORIGINAL;
        zero(r->balance,28);
    }
    if (!copying && !s->disk_gen && !r->balance[4] && unresolved(&user, identity, slot, s->user_tag)) {
        note(SITE_SPLIT_USER, slot, NOT_KNOWN, user_whole(s, buf), has, 0, s->user_newest);
        return NOT_KNOWN;
    }
    if (s->flags & ORIGINAL) {
        if (!keep_original(slot, buf, &bits, &io)) {
            note(SITE_SPLIT_USER, slot, ORIGINAL_FAILED, bits | user_whole(s, buf), has, io,
                 s->user_newest);
            return ORIGINAL_FAILED;
        }
        s->flags &= ~ORIGINAL;
    }
    return publish_user(slot, buf, &user, bits, copying);
}

ARM void beta_split_user(u8 *task, u8 *buf, u32 size) { split_user(task, buf, size); }

/* ---- the card file's parts ---------------------------------------------------------------------------------------- */

/* What a card split takes and a join puts back: the sets (the item fields lie in them), then the table's card zones
 * and the book's looks (extras_tables.h) */
#define CARD_PART(file, kind) ((file) == HF_EXTRAS_CARD && ((kind) == HF_EXTRAS_ZONE || (kind) == HF_EXTRAS_BOOK))
#define PART_SIZE(file, kind, at, size, count, stride, groups, rule, first, check_at, check_size, value, image_at) \
    + (CARD_PART(file, kind) ? (size) * (count) : 0u)
#define ITEMS_IN_SETS(file, kind, at, size, count, stride, groups, rule, first, check_at, check_size, value, image_at) \
    && ((file) != HF_EXTRAS_CARD || (kind) != HF_EXTRAS_ITEMS || \
        ((at) >= SETS_AT && (at) + (stride) * ((groups) - 1) + (size) * (count) <= SETS_AT + SETS_SIZE))
#define BOOK_AS_GAME(file, kind, at, size, count, stride, groups, rule, first, check_at, check_size, value, image_at) \
    && ((kind) != HF_EXTRAS_BOOK || ((stride) == CARD_STRIDE && (at) >= FILE_BOOK && (count) <= 100))
_Static_assert(SETS_SIZE HF_EXTRAS_FIELDS(PART_SIZE) <= CARD_IMAGE, "the card's parts fit an image buffer (the undo)");
_Static_assert(1 HF_EXTRAS_FIELDS(ITEMS_IN_SETS), "a card item field outside the sets: the undo would miss it");
_Static_assert(1 HF_EXTRAS_FIELDS(BOOK_AS_GAME), "the book's looks are not where FUN_002adc98 copies the cards");

/* The card's parts copied into `keep` (back 0), or from it back into the card (1) */
static void card_parts(u8 *card, u8 *keep, int back)
{
    u32 i = 0;
    if (back)
        copy(card + SETS_AT, keep, SETS_SIZE);
    else
        copy(keep, card + SETS_AT, SETS_SIZE);
    keep += SETS_SIZE;
#define PART(file, kind, at, size, count, stride, groups, rule, first, check_at, check_size, value, image_at) \
    if (CARD_PART(file, kind)) { \
        for (i = 0; i < (count); i++, keep += (size)) { \
            if (back) \
                copy(card + (at) + i * (stride), keep, size); \
            else \
                copy(keep, card + (at) + i * (stride), size); \
        } \
    }
    HF_EXTRAS_FIELDS(PART)
#undef PART
    (void)i;
}

/* The book's looks of the card file in the save object's Guild Cards too (the join's site comes after the reader's
 * copy of every card) */
static void book_in(u8 *save, const u8 *card)
{
    u32 i = 0;
#define BOOK(file, kind, at, size, count, stride, groups, rule, first, check_at, check_size, value, image_at) \
    if ((file) == HF_EXTRAS_CARD && (kind) == HF_EXTRAS_BOOK) { \
        for (i = 0; i < (count); i++) \
            copy(save + SAVE_BOOK + (at) - FILE_BOOK + i * (stride), card + (at) + i * (stride), size); \
    }
    HF_EXTRAS_FIELDS(BOOK)
#undef BOOK
    /* FUN_002adc98 also copied the projected IDs before we joined the image. */
    for (i = 0; i < 100; i++) {
        u32 page = CARD_STRIDE*i, cats = 0x10c2 + save_layout.card;
        copy(save + SAVE_BOOK + page + 0x30, card + FILE_BOOK + page + 0x30, 6*28);
        copy(save + SAVE_BOOK + page + cats, card + FILE_BOOK + page + cats, 0x1152 - 0x10c2);
    }
}

/* What heav_strip cleans in a card file (the book's gear and logs) in the save object's copies too: the load's reader
 * copied every card before the join's site. The Quest Pool's rows (SAVE_GUILD_QUEST_POOL: save + the book + 0xB5088,
 * FUN_002adc98 0x2ADDC8: 50 Guild Quests, B380) never strip. A field inside the sets block (the marks' region,
 * B544) needs no copy: the reader copies the block (`bl card_sets_in`, the join's site 0x2ADDE8) after the join, from
 * the cleaned card buffer, so the game puts the cleaned bytes into the save object itself. */
#define FILE_QUEST_POOL 0x72118     /* the card file's */
#define POOL_QUESTS     50
#define POOL_STRIDE     0x130
#define HEAV_PIECE(kind) ((kind) == HF_HEAV_REFS ? HF_HEAV_REF : (kind) == HF_HEAV_LOG ? HF_HEAV_LOG_SIZE : \
                          (kind) == HF_HEAV_REGION ? HF_HEAV_REGION_BYTES : HF_HEAV_GROUP_SIZE)
#define IN_SETS(at, end) ((at) >= SETS_AT && (end) <= SETS_AT + SETS_SIZE)
#define HEAV_IN_COPIES(file, kind, at, count, stride, groups, group_stride, first, rule, strip) \
    && ((file) != HF_EXTRAS_CARD || !(strip) || ((at) >= FILE_BOOK && (at) + (group_stride) * ((groups) - 1) + (stride) * \
        ((count) - 1) + HEAV_PIECE(kind) <= FILE_BOOK + 100 * CARD_STRIDE) || ((at) >= FILE_QUEST_POOL && \
        (at) + (stride) * ((count) - 1) + HEAV_PIECE(kind) <= FILE_QUEST_POOL + POOL_QUESTS * POOL_STRIDE) || \
        IN_SETS(at, (at) + (group_stride) * ((groups) - 1) + (stride) * ((count) - 1) + HEAV_PIECE(kind)))
_Static_assert(1 HF_HEAV_FIELDS(HEAV_IN_COPIES), "a card field of heav.c outside the copies FUN_002adc98 makes");

static void heav_card_in(u8 *save, const u8 *card)
{
    u32 g = 0, i = 0, at;
#define HEAV_IN(file, kind, at_, count, stride, groups, group_stride, first, rule, strip) \
    if ((file) == HF_EXTRAS_CARD && (strip) && (at_) < SETS_AT) { \
        for (g = 0; g < (groups); g++) \
            for (i = 0; i < (count); i++) { \
                at = (at_) + g * (group_stride) + i * (stride); \
                copy(save + (at >= FILE_QUEST_POOL ? SAVE_GUILD_QUEST_POOL + at - FILE_QUEST_POOL \
                                                     : SAVE_BOOK + at - FILE_BOOK), card + at, HEAV_PIECE(kind)); \
            } \
    }
    HF_HEAV_FIELDS(HEAV_IN)
#undef HEAV_IN
    (void)g, (void)i, (void)at;
}

/* ---- the card file: split ------------------------------------------------------------------------------------------- */

/* The card file goes whole (written as it is). When the view never held this hunter's card sidecar (the load's join
 * could not run), the file carries the "not joined" mark: its next join takes the image's tail (the Jukebox's
 * playlists) over the file's, which holds the Jukebox's default block (a card the view did hold keeps its own tail: it
 * is the newer). The note's bits */
static u32 card_whole(const struct slot *s, u8 *buf)
{
    if (s->flags & CARD_KNOWN)
        return 0;
    hf_extras_set_card_mark(buf);
    return BIT_LACKS;
}

static __attribute__((noinline)) void split_card(u8 *task, u8 *buf, u32 size)
{
    u32 kind = task ? U32(task, T_KIND) : 0, slot = kind - KIND_CARD, bits = 0, generation, plan, left, what = DONE;
    struct slot *s;
    struct pair card;
    s32 io = 0, core;
    int has, target, carry, other_barred, other_held;
    u8 *identity, *image, *undo;

    if (in_transfer(task))
        return;
    state_ready();
    if (kind < KIND_CARD || slot >= SLOTS || size != CARD_FILE || buf == 0) {
        note(SITE_SPLIT_CARD, slot, REFUSED, 0, 0, 0, 0);
        return;
    }
    s = &S->slots[slot];
    card_links(buf,slot,0);
    plan = s->flags & (PLAN | KEPT_OK);
    s->flags &= ~(PLAN | KEPT_OK);                          /* this save's user split's, read once */
    has = hf_extras_card_has_at(buf, CARD_FILE, save_layout.card != 0);
    identity = buf + HF_EXTRAS_CARD_IDENTITY_AT;
    if (!io_ready(task)) {
        note(SITE_SPLIT_CARD, slot, NO_IO, card_whole(s, buf), has, 0, s->card_newest);
        return;
    }
    if (heav_strip(SITE_SPLIT_CARD, slot, buf, CARD_FILE, beta_sidecar_card) == 1)   /* before its images there */
        has = hf_extras_card_has_at(buf, CARD_FILE, save_layout.card != 0);
    pair_init(&card, beta_sidecar_card, CARD_IMAGE, HF_EXTRAS_CARD);
    if (!pair_read(&card, NAME_CARD_EXTRAS, slot)) {
        note(SITE_SPLIT_CARD, slot, READ_FAILED, card_whole(s, buf), has, card.io, s->card_newest);
        return;
    }
    s->flags = (s->flags & ~CARD_ON_DISK) | (pair_on_disk(&card) ? CARD_ON_DISK : 0);
    s->card_newest = pair_newest(&card);
    if (!(s->flags & CARD_KNOWN)) {
        if (any_own(&card, identity, slot)) {
            note(SITE_SPLIT_CARD, slot, NOT_KNOWN, card_whole(s, buf), has, 0, s->card_newest);
            return;
        }
        s->flags |= CARD_KNOWN;
    }
    left = S->card_slot == slot ? S->card_left : 0;
    if (has == 0 && left == 0 && !pair_on_disk(&card)) {
        note(SITE_SPLIT_CARD, slot, NOTHING, 0, 0, 0, s->card_newest);
        return;
    }
    carry = -1;
    if (left) {
        carry = flag_image(&card, identity, slot, S->card_flagged, left);
        if (carry < 0)
            bits |= BIT_CARRY_LOST;
    }
    target = pair_target(&card, carry >= 0 ? carry : pair_pick(&card, (s->flags & CARD_TAG) ? s->card_tag : 0,
                                                                identity, slot));
    image = card.image[target];
    undo = card.image[!target];
    bits |= (target ? BIT_B : 0) | (carry >= 0 ? BIT_CARRY : 0);
    if (foreign(&card, target, identity, slot) && plan != (PLAN | KEPT_OK)) {
        /* another hunter's image, not known to be in kept (a card written without its user file first) */
        note(SITE_SPLIT_CARD, slot, KEPT_FAILED, bits | card_whole(s, buf), has, 0, s->card_newest);
        return;
    }
    /* the other file's questions, asked now: card_parts below writes over its buffer (the undo copy), which then holds
     * no image (B53). With a carry the other file is the carry's (target = 1 - carry): this hunter's, never barred */
    other_barred = foreign(&card, !target, identity, slot) && plan != (PLAN | KEPT_OK);
    other_held = valid(&card, !target);
    generation = s->card_newest + 1;
    if (carry >= 0)
        copy(image, card.image[carry], CARD_IMAGE);         /* carried in place: its buffer then holds the undo copy */
    card_parts(buf, undo, 0);                               /* put back if the sidecar cannot be written */
    core = hf_extras_split_card_at(buf, CARD_FILE, slot + 1, carry >= 0 ? image : 0, CARD_IMAGE, image, CARD_IMAGE,
                                generation, save_layout.card != 0);
    if (core < 0) {
        note(SITE_SPLIT_CARD, slot, CORE_FAILED, bits, core, 0, generation);
        return;
    }
    io = write_once(name_of(NAME_CARD_EXTRAS, slot, (u32)target), image, CARD_IMAGE);
    if (io != 0) {
        /* the other file rather than a card written whole, whose tail (the Jukebox's block) MH4U's next write of the
         * card would clear: even over the image the card on disk goes with, since a card's join doubles nothing (a
         * set's pair it holds is skipped, a book block goes only to its card, the tail only into a zero one) */
        target = !target;
        bits ^= BIT_B;
        if (other_barred)
            io = -1;                                        /* another hunter's, not known to be in kept */
        else if (other_held)                                /* an image there (the carry's): never deleted (B53) */
            io = write_once(name_of(NAME_CARD_EXTRAS, slot, (u32)target), image, CARD_IMAGE);
        else
            io = write_sidecar(name_of(NAME_CARD_EXTRAS, slot, (u32)target), image, CARD_IMAGE, &bits);
        if (io != 0) {
            card_parts(buf, undo, 1);
            hf_extras_book_undo(buf, image);
            note(SITE_SPLIT_CARD, slot, WRITE_FAILED, bits ^ BIT_B, core, io, generation);
            return;
        }
        what = OTHER_FILE;
    }
    s->card_tag = hf_extras_card_tag(buf);
    s->card_newest = generation;
    s->flags &= ~DEFER_FLAGS;
    s->flags |= CARD_TAG | CARD_ON_DISK;
    if (carry >= 0)
        S->card_flagged = generation;   /* the left-overs wait flagged in this image now: the next split carries them */
    else if (S->card_slot == slot)
        S->card_slot = NO_SLOT;
    note(SITE_SPLIT_CARD, slot, what, bits, core, 0, generation);
}

ARM void beta_split_card(u8 *task, u8 *buf, u32 size) { split_card(task, buf, size); }

/* ---- joins ------------------------------------------------------------------------------------------------------ */

static u32 flag_update(struct pair *p, u32 what, u32 slot, int picked, u32 newest, u32 *bits)
{
    u8 *image = p->image[picked];
    u32 generation = newest + 1;
    /* A join runs before splitting the userN file can protect the other hunter. */
    if (foreign(p, !picked, image + HF_EXTRAS_IDENTITY_IN, slot) ||
        hf_extras_set_generation(image, p->size, generation) != 0)
        return 0;
    if (write_sidecar(name_of(what, slot, (u32)pair_target(p, picked)), image, p->size, bits) != 0)
        return 0;
    *bits |= BIT_CARRY;
    return generation;
}

static void read_hunter(u8 *task, u8 *buf)
{
    u32 slot = task ? U32(task, T_KIND) : 0xFF, what = DONE, bits = 0, mark, generation = 0;
    struct slot *s;
    struct pair user;
    s32 core;
    int has, picked, mode, readable;
    u8 *image;

    if (in_transfer(task))
        return;
    state_ready();
    if (slot >= SLOTS || buf == 0) {
        note(SITE_JOIN_USER, slot, REFUSED, 0, 0, 0, 0);
        return;
    }
    s = &S->slots[slot];
    s->flags &= ~(USER_KNOWN | USER_TAG | ORIGINAL | USER_ON_DISK | PENDING | TITLE_CONTENT |
                  TITLE_MARKED);
    s->user_left = 0;
    struct waiting_items *r = &S->items[slot];
    zero((u8 *)r,sizeof *r);
    copy(r->owner,buf+USER_IDENTITY_AT,8);
    S->staged &= ~(1u<<slot);
    s->user_late = 0;
    s->user_disk = 0;
    s->copy_from = 0;
    s->disk_gen = 0;
    s->user_tag = hf_extras_user_tag(buf);                  /* the file's, as on disk */
    s->disk_tail = hf_extras_tail_crc(buf);
    s->flags |= USER_TAG;
    has = hf_extras_user_has(buf, USER_FILE);
    mode = hf_clean_mode(buf+HF_SELECTOR,r->owner,slot+1);
    if (mode && (buf[HF_SELECTOR+5]>>7)!=(save_layout.card!=0)) mode=0;
    if (mode) {
        copy(r->balance,buf+HF_SELECTOR,28);
        zero(buf+HF_SELECTOR,28);
    }
    mark = hf_extras_whole_mark(buf);
    s->title_mark = mark;
    if (!mode) {
        r->balance[6] = has>0;
        U32(r->balance,8)=s->user_tag;
        U32(r->balance,12)=s->disk_tail;
        U32(r->balance,16)=rd32(buf+HF_EXTRAS_PLAY_TIME_AT);
        U32(r->balance,20)=mark;
        hf_clean_mark(r->balance,4,r->owner,slot+1,save_layout.card!=0,0);
    } else if (mode==4) {
        s->user_tag=rd32(r->balance+8);
        s->disk_tail=rd32(r->balance+12);
        s->title_mark=rd32(r->balance+20);
        has=r->balance[6];
    }
    /* Keep the original selection inputs if a title read fails. */
    s->flags |= mark != 0 ? TITLE_MARKED : has > 0 ? TITLE_CONTENT : 0;
    if (!io_ready(task)) {
        note(SITE_JOIN_USER, slot, NO_IO, 0, has, 0, 0);
        return;
    }
    pair_init(&user, buf + TAIL_A, USER_IMAGE, HF_EXTRAS_USER);
    readable = pair_read(&user, NAME_USER_EXTRAS, slot);
    if (mode && mode!=4) {
        int g;
        picked=-1;
        s->user_newest=pair_newest(&user);
        if (mode!=3) {
            for (g=0;g<2;g++)
                if (valid(&user,g) && hf_clean_matches(r->balance,user.image[g],r->owner,slot+1))
                    picked=g;
            if (picked<0) {
                note(SITE_JOIN_USER,slot,READ_FAILED,BIT_LACKS,0,user.io,0);
                return;
            }
            image=user.image[picked];
            copy(buf+HF_SELECTOR,r->balance,28);
            if (image[4]==3) copy(r->debt,image+HF_DEBT,HF_DEBT_SIZE);
            core=hf_clean_load(buf,image,USER_IDENTITY_AT,slot+1,r->balance,LINKS(slot));
            if (image[4]==3) {
                r->uncommitted=core>0 && !same(r->debt,image+HF_DEBT,HF_DEBT_SIZE);
                copy(r->debt,image+HF_DEBT,HF_DEBT_SIZE);
            }
            if (core>=0 && (image[7]&128)) S->staged |= 1u<<slot;
            if (core<0) {
                zero(buf+HF_SELECTOR,28);
                note(SITE_JOIN_USER,slot,CORE_FAILED,0,core,0,0);
                return;
            }
            s->disk_gen=hf_extras_generation(image);
            bits=picked ? BIT_B : 0;
        } else core=0;
        s->flags|=USER_KNOWN;
        note(SITE_JOIN_USER,slot,mode==3 ? AS_IT_IS : DONE,bits,core,0,s->disk_gen);
        return;
    }
    /* A torn bank beside this hunter's valid one hides nothing: the valid one is read */
    if (!readable) {
        note(SITE_JOIN_USER, slot, READ_FAILED, 0, has, user.io, 0);
        encode_gear(buf);
        return;
    }
    s->flags |= pair_on_disk(&user) ? USER_ON_DISK : 0;
    s->user_newest = pair_newest(&user);
    /* by the file itself: never an image whose own file never landed onto the file it was split from */
    if (mode==4) copy(buf+HF_SELECTOR,r->balance,28);
    picked = hf_extras_pick_file(user.image[0], USER_IMAGE, user.image[1], USER_IMAGE, HF_EXTRAS_USER, buf,
                                 buf + USER_IDENTITY_AT, slot + 1);
    if (mode==4) zero(buf+HF_SELECTOR,28);
    if (picked != 0 && picked != 1) {
        core = HF_EXTRAS_NONE;
        what = NO_IMAGE;
    } else {
        image = user.image[picked];
        generation = hf_extras_generation(image);
        bits |= picked ? BIT_B : 0;
        if (hf_extras_whole_kind(mark) == HF_EXTRAS_KEEP_FLAGGED && rd32(image + HF_EXTRAS_TAG_AT) != s->user_tag)
            what = KEEP_JOINED;
        /* Preserve the original ordering and its exact CRC. The old join can
         * consume stacks out of order or compact a bitmap with holes. */
        copy(buf+TAIL_ORIGINAL,image,USER_IMAGE);
        copy(buf+TAIL_COPY,buf,USER_FILE);
        /* joined as an unmarked file's: its own, or one that says it lacks this very image */
        int lacked = own(&user,picked,r->owner,slot) &&
                     (!mark || rd32(image+HF_EXTRAS_TAG_AT)==s->user_tag ||
                      (hf_extras_whole_kind(mark)==HF_EXTRAS_LACKS && !((mark^generation)&0xffff)));
        if (lacked && rd32(image+HF_EXTRAS_TAG_AT)!=s->user_tag && !hf_extras_claims(buf,image)) {
            /* It cannot be told whether the box holds them already: they wait as they are, and are looked at again */
            note(SITE_JOIN_USER,slot,READ_FAILED,BIT_LACKS,HF_EXTRAS_WAITS,0,generation);
            encode_gear(buf);
            return;
        }
        if (!save_layout.no_heav && lacked && (rd32(image+0x2c8)&65535)==0x5046) {
            s32 io;
            u32 state=read_file(name_of(NAME_HEAV,slot,0),buf+TAIL_HEAV,HF_HEAV_SIZE,&io);
            if (state==UNREADABLE) {
                copy(buf,buf+TAIL_COPY,USER_FILE);
                note(SITE_JOIN_USER,slot,READ_FAILED,BIT_LACKS,0,io,0);
                return;
            }
            /* The rows of the save that made this image, whatever was played since */
            if (state==PRESENT && hf_heav_tester(buf,buf+TAIL_COPY,buf+TAIL_HEAV,slot+1,
                                                 rd32(image+HF_EXTRAS_PLAY_TIME_IN))) {
                copy(buf,buf+TAIL_COPY,USER_FILE);
                note(SITE_JOIN_USER,slot,READ_FAILED,BIT_LACKS,HF_EXTRAS_WAITS,0,generation);
                encode_gear(buf);
                return;
            }
        }
        core = hf_extras_join_source(buf,USER_FILE,slot+1,image,USER_IMAGE,USER_IDENTITY_AT,&s->user_tag);
        if (core >= 0)
            s->disk_gen = generation;                       /* the image the file on disk goes with: kept by a split */
        if (core > 0) {
            /* Retain the old field/setting merge. Re-place only the three
             * stock queues, whose consumed prefixes must survive a failed split. */
            u8 *m=buf+HF_SELECTOR;
            copy(buf+0x166,buf+TAIL_COPY+0x166,1400*4);
            copy(buf+0xcafc,buf+TAIL_COPY+0xcafc,32*4);
            copy(image,buf+TAIL_ORIGINAL,USER_IMAGE);
            zero(m,28);
            m[6]=what==KEEP_JOINED;
            hf_clean_mark(m,2,r->owner,slot+1,save_layout.card!=0,image);
            core=hf_clean_load(buf,image,USER_IDENTITY_AT,slot+1,r->balance,0);
            s->user_left=(u32)core;
            s->user_flagged=generation;
        } else if (core == HF_EXTRAS_E_HUNTER) {
            what = OTHER_HUNTER;
        } else if (core == HF_EXTRAS_WHOLE) {
            what = AS_IT_IS;
        } else if (core == HF_EXTRAS_WHOLE_NEWER) {
            what = NEWER_IGNORED;
        } else if (core < 0) {
            note(SITE_JOIN_USER, slot, CORE_FAILED, bits, core, 0, generation);
            encode_gear(buf);
            return;
        }
    }
    /* a file with content and no sidecar of its own (a public Beta 0.2.0 save): kept before it is written clean */
    if (has > 0 && mark == 0 && (what == NO_IMAGE || what == OTHER_HUNTER))
        s->flags |= ORIGINAL;
    s->flags |= USER_KNOWN;
    note(SITE_JOIN_USER, slot, what, bits, core, 0, generation);
    if (!s->user_left) zero(r->balance,28);
    encode_gear(buf);
}

ARM void beta_join_user(u8 *task, u8 *buf)
{
    read_hunter(task,buf);
    if (!save_layout.card && task && buf && U32(task,T_KIND)<SLOTS && !in_transfer(task))
        hf_clean_coil(buf);
}

static void join_card_older(u32 slot, u8 *buf, u8 *save)
{
    if (!save_layout.no_heav && hf_heav_has(buf, CARD_FILE) > 0 &&
        heav_strip(SITE_JOIN_CARD, slot, buf, CARD_FILE, beta_sidecar_card))
        heav_card_in(save, buf);
}

ARM void beta_join_card(void)
{
    u8 *task = file_task, *buf = task ? *(u8 **)(task + T_BUFFER) : 0, *save = save_control, *image;
    u32 kind = task ? U32(task, T_KIND) : 0, slot = kind - KIND_CARD, what = DONE, bits = 0, generation = 0;
    u32 flagged, sealed;
    struct slot *s;
    struct pair card;
    s32 core;
    int picked;
    const u8 *identity;

    if (in_transfer(task))
        return;
    state_ready();
    if (kind < KIND_CARD || slot >= SLOTS || buf == 0 || save == 0) {
        note(SITE_JOIN_CARD, slot, REFUSED, 0, 0, 0, 0);
        return;
    }
    s = &S->slots[slot];
    s->flags &= ~(CARD_KNOWN | CARD_TAG | CARD_ON_DISK | DEFER_FLAGS);
    S->card_slot = NO_SLOT;
    S->card_left = 0;
    s->card_tag = hf_extras_card_tag(buf);
    s->flags |= CARD_TAG;
    card_links(buf,slot,1);
    if (!io_ready(task)) {
        note(SITE_JOIN_CARD, slot, NO_IO, 0, 0, 0, 0);
        return;
    }
    pair_init(&card, beta_sidecar_card, CARD_IMAGE, HF_EXTRAS_CARD);
    if (!pair_read(&card, NAME_CARD_EXTRAS, slot)) {
        note(SITE_JOIN_CARD, slot, READ_FAILED, 0, 0, card.io, 0);
        join_card_older(slot, buf, save);
        return;
    }
    s->flags |= pair_on_disk(&card) ? CARD_ON_DISK : 0;
    s->card_newest = pair_newest(&card);
    identity = save + SAVE_IDENTITY + slot * SAVE_SLOT_SIZE;    /* the slot's own Guild Card: the userN file's */
    picked = pair_pick(&card, s->card_tag, identity, slot);
    if (picked == HF_EXTRAS_NONE) {
        core = HF_EXTRAS_NONE;
        what = NO_IMAGE;
    } else {
        image = card.image[picked];
        generation = hf_extras_generation(image);
        sealed = rd32(image+HF_EXTRAS_CRC_AT);
        bits |= picked ? BIT_B : 0;
        core = hf_extras_join_card(buf, CARD_FILE, identity, slot + 1, image, CARD_IMAGE);
        if (core >= 0)
            book_in(save, buf);
        if (core > 0) {
            S->card_slot = slot;
            S->card_left = (u32)core;
            S->card_flagged = generation;
            if (rd32(image + HF_EXTRAS_CRC_AT) != sealed) {
                flagged = flag_update(&card, NAME_CARD_EXTRAS, slot, picked, s->card_newest, &bits);
                if (flagged) S->card_flagged = s->card_newest = flagged;
                else {
                    /* The sibling may be another hunter's sole copy. Keep the
                     * placement decisions until splitting the userN file has archived it. */
                    S->card_source = sealed;
                    hf_extras_card_flags(image,S->waiting,0);
                    s->flags |= DEFER_FLAGS;
                    what = FLAG_FAILED;
                }
            }
        } else if (core == HF_EXTRAS_E_HUNTER) {
            what = OTHER_HUNTER;
        } else if (core < 0) {
            note(SITE_JOIN_CARD, slot, CORE_FAILED, bits, core, 0, generation);
            join_card_older(slot, buf, save);
            return;
        }
    }
    s->flags |= CARD_KNOWN;
    note(SITE_JOIN_CARD, slot, what, bits, core, 0, generation);
    join_card_older(slot, buf, save);
}
