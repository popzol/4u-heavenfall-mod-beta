/* The Quest Pool's own file: one pair of alternating files per
 * hunter slot, hfgqpNa / hfgqpNb (N = 1-3), HFGQ_FILE_SIZE bytes each, in the extdata the game plays on. It holds the
 * hunter's whole Quest Pool, HFGQ_SLOTS stored Guild Quests (guild_quest_record.h): the first HFGQ_MIRROR are a copy
 * of the card file's Pool block and are ignored at a load (the card's are the truth), the others are the quests the
 * card has no room for. The game writes one at a card save whose Pool changed and reads the pair at each card load;
 * the PC program and the 3DS launcher carry the files with their hunter, and write one only for the quests a Bring found
 * no room for in the card (core/save/guild_pool_file.py).
 *
 * The file's image is a block of the game's save object (the header, then the records the game's own Pool functions
 * work on), so a save writes it as it is.
 *
 * Little endian, every field at a fixed place; a later build adds fields only in the spare room and keeps the version.
 * Header-only, freestanding: static functions over bytes (no struct read off a word: a real 3DS faults on some). */

#ifndef HEAVENFALL_GUILD_POOL_FILE_H
#define HEAVENFALL_GUILD_POOL_FILE_H

#include <stdint.h>

#include "guild_quest_record.h"

#define HFGQ_MAGIC          0x51474648u     /* "HFGQ" */
#define HFGQ_VERSION        1
#define HFGQ_FILE_SIZE      0x1E000
#define HFGQ_HEADER_SIZE    0x40
#define HFGQ_SLOTS          400             /* the file's slots, for good */
#define HFGQ_MIRROR         50              /* the slots that mirror the card file's Pool block */
#define HFGQ_RECORDS_AT     0x40
#define HFGQ_SPARE_AT       0x1DB40
#define HFGQ_IDENTITY_SIZE  8

#define HFGQ_GENERATION_AT  0x08
#define HFGQ_CRC_AT         0x0C
#define HFGQ_IDENTITY_AT    0x10
#define HFGQ_SLOT_AT        0x18
#define HFGQ_TAG_AT         0x20
#define HFGQ_OTHER_AT       0x26

struct hfgq_header {
    uint32_t magic;                 /* +0x00 HFGQ_MAGIC */
    uint16_t version;               /* +0x04 HFGQ_VERSION */
    uint16_t header_size;           /* +0x06 HFGQ_HEADER_SIZE */
    uint32_t generation;            /* +0x08 the newer of the pair is the higher */
    uint32_t crc;                   /* +0x0C CRC32 of bytes [HFGQ_HEADER_SIZE, HFGQ_FILE_SIZE) */
    uint8_t identity[HFGQ_IDENTITY_SIZE];   /* +0x10 the hunter's identity (the card's +0x10) */
    uint8_t slot;                   /* +0x18 1-3 */
    uint8_t zero19;
    uint16_t slots;                 /* +0x1A HFGQ_SLOTS */
    uint16_t record_size;           /* +0x1C GQ_RECORD_SIZE */
    uint16_t records_at;            /* +0x1E HFGQ_RECORDS_AT */
    uint32_t tag;                   /* +0x20 CRC32 of the card's Pool block (the first HFGQ_MIRROR records) written
                                     * with this file */
    uint16_t mirror;                /* +0x24 HFGQ_MIRROR */
    uint16_t other;                 /* +0x26 1: the pair's other file could not be read when this one was written: its
                                     * quests are still to join these (hfgq_join) */
    uint8_t reserved[0x18];         /* +0x28 zero */
};

_Static_assert(sizeof(struct hfgq_header) == HFGQ_HEADER_SIZE, "hfgq_header");
_Static_assert(HFGQ_RECORDS_AT + HFGQ_SLOTS * GQ_RECORD_SIZE == HFGQ_SPARE_AT, "the records' end");
_Static_assert(HFGQ_SPARE_AT <= HFGQ_FILE_SIZE, "the file's size");

static inline uint32_t hfgq_rd16(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8; }

static inline uint32_t hfgq_rd32(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

/* CRC32 (zlib's: reflected, 0xEDB88320) of `size` bytes, going on from `crc` (0 to start), a nibble at a time (a
 * save runs it over the whole Pool) */
static inline uint32_t hfgq_crc32(uint32_t crc, const uint8_t *p, uint32_t size)
{
    static const uint32_t nibble[16] = {
        0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu, 0x76DC4190u, 0x6B6B51F4u, 0x4DB26158u, 0x5005713Cu,
        0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu, 0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu,
    };
    crc = ~crc;
    while (size--) {
        crc ^= *p++;
        crc = (crc >> 4) ^ nibble[crc & 15];
        crc = (crc >> 4) ^ nibble[crc & 15];
    }
    return ~crc;
}

/* 1 when the header's fixed fields are the format's (guild_pool_file.py header) */
static inline int hfgq_header_ok(const uint8_t *h)
{
    return h != 0 && hfgq_rd32(h) == HFGQ_MAGIC && hfgq_rd16(h + 0x04) == HFGQ_VERSION &&
           hfgq_rd16(h + 0x06) == HFGQ_HEADER_SIZE && hfgq_rd16(h + 0x1A) == HFGQ_SLOTS &&
           hfgq_rd16(h + 0x1C) == GQ_RECORD_SIZE && hfgq_rd16(h + 0x1E) == HFGQ_RECORDS_AT &&
           hfgq_rd16(h + 0x24) == HFGQ_MIRROR;
}

/* 1 when the header is the format's and names the hunter `identity` (HFGQ_IDENTITY_SIZE bytes) in `slot` (1-3); the
 * CRC is not looked at (guild_pool_file.py owned_by) */
static inline int hfgq_owned(const uint8_t *h, const uint8_t *identity, uint32_t slot)
{
    uint32_t i;
    if (!hfgq_header_ok(h) || h[HFGQ_SLOT_AT] != slot)
        return 0;
    for (i = 0; i < HFGQ_IDENTITY_SIZE; i++)
        if (h[HFGQ_IDENTITY_AT + i] != identity[i])
            return 0;
    return 1;
}

/* CRC32 of a whole file's bytes past the header */
static inline uint32_t hfgq_body_crc(const uint8_t *file)
{
    return hfgq_crc32(0, file + HFGQ_HEADER_SIZE, HFGQ_FILE_SIZE - HFGQ_HEADER_SIZE);
}

/* The tag of a card's Pool block: the CRC32 of its HFGQ_MIRROR records (`records`: the first of them) */
static inline uint32_t hfgq_card_tag(const uint8_t *records)
{
    return hfgq_crc32(0, records, HFGQ_MIRROR * GQ_RECORD_SIZE);
}

/* 1 when a whole file (HFGQ_FILE_SIZE bytes) is the format's and its CRC holds: a torn file fails */
static inline int hfgq_valid(const uint8_t *file)
{
    return hfgq_header_ok(file) && hfgq_rd32(file + HFGQ_CRC_AT) == hfgq_body_crc(file);
}

/* 1 when the file was written while the pair's other file could not be read: a load joins the other's quests too */
static inline int hfgq_other_waits(const uint8_t *h) { return hfgq_rd16(h + HFGQ_OTHER_AT) != 0; }

/* The files to try for the hunter `identity` in `slot` (1-3) after a card whose Pool block's tag is `tag`, given the
 * two files' headers (0: no file, or one that could not be read): in out[0..n), 0 for `a` and 1 for `b`, the one whose
 * tag is `tag` first, else the newer; a tie keeps `a` first. A newer file whose other one waits goes first whatever the
 * tags. Only headers naming the hunter count. Returns n (guild_pool_file.py order) */
static inline int hfgq_order(const uint8_t *a, const uint8_t *b, const uint8_t *identity, uint32_t slot, uint32_t tag,
                             int out[2])
{
    int own_a = a != 0 && hfgq_owned(a, identity, slot), own_b = b != 0 && hfgq_owned(b, identity, slot);
    int b_newer, b_first;
    if (!own_a && !own_b)
        return 0;
    if (own_a != own_b) {
        out[0] = own_a ? 0 : 1;
        return 1;
    }
    b_newer = hfgq_rd32(b + HFGQ_GENERATION_AT) > hfgq_rd32(a + HFGQ_GENERATION_AT);
    if (!hfgq_other_waits(b_newer ? b : a) &&
        (hfgq_rd32(a + HFGQ_TAG_AT) == tag) != (hfgq_rd32(b + HFGQ_TAG_AT) == tag))
        b_first = hfgq_rd32(b + HFGQ_TAG_AT) == tag;
    else
        b_first = b_newer;
    out[0] = b_first;
    out[1] = !b_first;
    return 2;
}

/* The records of a file (or of the game's image) made the Pool of a card just read. `records`: HFGQ_SLOTS records,
 * the first HFGQ_MIRROR already the card's own (`card`, the same HFGQ_MIRROR records kept apart, since this works in
 * place), the others the file's. The file's quests the card already has (guild_quest_same) and its empty slots are
 * dropped, and the list closed up: every used record first, in order, the card's before the file's. Returns the
 * number of quests (guild_pool_file.py merged) */
static inline uint32_t hfgq_merge(uint8_t *records, const uint8_t *card)
{
    uint32_t used = 0, i, k, b;
    for (i = 0; i < HFGQ_SLOTS; i++) {
        uint8_t *record = records + i * GQ_RECORD_SIZE;
        int keep = guild_quest_used(record);
        if (keep && i >= HFGQ_MIRROR)
            for (k = 0; k < HFGQ_MIRROR && keep; k++)
                if (guild_quest_used(card + k * GQ_RECORD_SIZE) && guild_quest_same(record, card + k * GQ_RECORD_SIZE))
                    keep = 0;
        if (!keep)
            continue;
        if (used != i)
            for (b = 0; b < GQ_RECORD_SIZE; b++)
                records[used * GQ_RECORD_SIZE + b] = record[b];
        used++;
    }
    for (b = used * GQ_RECORD_SIZE; b < HFGQ_SLOTS * GQ_RECORD_SIZE; b++)
        records[b] = 0;
    return used;
}

/* A file's quests joined with the Pool the game holds, in `records` (the file's HFGQ_SLOTS records, whose first
 * HFGQ_MIRROR are ignored): the Pool's first HFGQ_MIRROR slots (what the card holds), then the file's others, then the
 * Pool's others (what was gained while the file was not read), each quest once and without gaps (hfgq_merge). Past
 * HFGQ_SLOTS quests the last ones, the newest, are left out, as the game refuses a quest when the Pool is full. `pool`
 * is only read. `card` 0: no card of the hunter's was read (it is lost or damaged), so the Pool's first slots are no
 * card's and the file's own first HFGQ_MIRROR, the copy of the card written with it, are not ignored: they come first,
 * and the whole Pool is what was gained since. Returns the number of quests (guild_pool_file.py joined) */
static inline uint32_t hfgq_join(uint8_t *records, const uint8_t *pool, int card)
{
    uint32_t used, i, k, b;
    for (b = 0; card && b < HFGQ_MIRROR * GQ_RECORD_SIZE; b++)
        records[b] = pool[b];
    used = hfgq_merge(records, card ? pool : records);
    for (i = card ? HFGQ_MIRROR : 0; i < HFGQ_SLOTS && used < HFGQ_SLOTS; i++) {
        const uint8_t *record = pool + i * GQ_RECORD_SIZE;
        if (!guild_quest_used(record))
            continue;
        for (k = 0; k < used && !guild_quest_same(record, records + k * GQ_RECORD_SIZE); k++)
            ;
        if (k < used)
            continue;
        for (b = 0; b < GQ_RECORD_SIZE; b++)
            records[used * GQ_RECORD_SIZE + b] = record[b];
        used++;
    }
    return used;
}

/* ---- the programs' one write (guild_pool_file.py with_quests): a Bring whose quests set apart found no room in the
 * card's slots. hfgq_open, hfgq_put for each quest, then hfgq_seal when one came in ---- */

#define HFGQ_PAST_THE_SHUT 0x10000u         /* the generations skipped over a file of no known format */

struct hfgq_opened {
    uint32_t used, came;            /* the Pool's quests; those that came in */
    uint32_t target, generation;    /* the file to write (0 `a`, 1 `b`) and its generation */
    int shut;                       /* files of no known format: never written over; with two nothing comes in */
};

/* The Pool the game would load for the hunter `identity` in `slot` (1-3) from the card's HFGQ_MIRROR records `card` and
 * the pair's files (0: none; a_size, b_size their bytes) into `out`, a file's room; `room` another one to work in */
static inline void hfgq_open(struct hfgq_opened *o, uint8_t *out, uint8_t *room, const uint8_t *card,
                             const uint8_t *identity, uint32_t slot, const uint8_t *a, uint32_t a_size,
                             const uint8_t *b, uint32_t b_size)
{
    const uint8_t *file[2];
    uint32_t size[2], i, k, his[2], any;
    int order[2], n, both = 0, kept = -1, shut = -1;
    file[0] = a;
    file[1] = b;
    size[0] = a != 0 ? a_size : 0;
    size[1] = b != 0 ? b_size : 0;
    o->came = o->generation = 0;
    o->shut = 0;
    for (k = 0; k < 2; k++) {
        const uint8_t *h = size[k] >= HFGQ_HEADER_SIZE ? file[k] : 0;
        for (i = 0, any = 0; i < size[k] && i < HFGQ_HEADER_SIZE; i++)
            any |= file[k][i];
        if (any != 0 && !hfgq_header_ok(h)) {
            o->shut++;
            shut = (int)k;
        }
        his[k] = h != 0 && hfgq_owned(h, identity, slot);
        if (!his[k])
            file[k] = 0;
        else if (hfgq_rd32(h + HFGQ_GENERATION_AT) > o->generation)
            o->generation = hfgq_rd32(h + HFGQ_GENERATION_AT);
    }
    for (i = 0; i < HFGQ_FILE_SIZE; i++)
        out[i] = 0;
    for (i = 0; i < HFGQ_MIRROR * GQ_RECORD_SIZE; i++)
        out[HFGQ_RECORDS_AT + i] = card[i];
    o->used = hfgq_merge(out + HFGQ_RECORDS_AT, card);
    n = hfgq_order(file[0], file[1], identity, slot, hfgq_card_tag(card), order);
    for (k = 0; k < (uint32_t)n && (kept < 0 || both); k++) {
        const uint8_t *from = file[order[k]];
        if (size[order[k]] < HFGQ_FILE_SIZE || !hfgq_valid(from))
            continue;
        for (i = 0; i < HFGQ_FILE_SIZE; i++)
            room[i] = from[i];
        o->used = hfgq_join(room + HFGQ_RECORDS_AT, out + HFGQ_RECORDS_AT, 1);
        for (i = HFGQ_RECORDS_AT; i < (kept < 0 ? HFGQ_FILE_SIZE : HFGQ_SPARE_AT); i++)
            out[i] = room[i];
        if (kept < 0) {
            kept = order[k];
            both = hfgq_other_waits(from);
        }
    }
    if (shut >= 0)
        o->target = shut == 0;
    else if (kept >= 0)
        o->target = kept == 0;
    else
        o->target = his[0] && (!his[1] || hfgq_rd32(file[1] + HFGQ_GENERATION_AT) <=
                                              hfgq_rd32(file[0] + HFGQ_GENERATION_AT));
    o->generation += o->shut ? HFGQ_PAST_THE_SHUT : 1u;
}

/* A quest after the Pool's: 1 when it has a place (the Pool held it, or it came in), 0 when there is no room */
static inline int hfgq_put(struct hfgq_opened *o, uint8_t *out, const uint8_t *quest)
{
    uint8_t *records = out + HFGQ_RECORDS_AT;
    uint32_t k;
    for (k = 0; k < o->used; k++)
        if (guild_quest_same(quest, records + k * GQ_RECORD_SIZE))
            return 1;
    if (o->used >= HFGQ_SLOTS || o->shut > 1)
        return 0;
    for (k = 0; k < GQ_RECORD_SIZE; k++)
        records[o->used * GQ_RECORD_SIZE + k] = quest[k];
    o->used++;
    o->came++;
    return 1;
}

/* `out` made the file: its header, with the tag of the card's records `card` */
static inline void hfgq_seal(const struct hfgq_opened *o, uint8_t *out, const uint8_t *card, const uint8_t *identity,
                             uint32_t slot)
{
    uint32_t words[16], i, k;
    uint32_t body = hfgq_body_crc(out);
    for (i = 0; i < 16; i++)
        words[i] = 0;
    words[0] = HFGQ_MAGIC;
    words[1] = HFGQ_VERSION | (uint32_t)HFGQ_HEADER_SIZE << 16;
    words[2] = o->generation;
    words[3] = body;
    words[6] = slot | (uint32_t)HFGQ_SLOTS << 16;
    words[7] = GQ_RECORD_SIZE | (uint32_t)HFGQ_RECORDS_AT << 16;
    words[8] = hfgq_card_tag(card);
    words[9] = HFGQ_MIRROR | (o->shut ? 1u << 16 : 0u);
    for (i = 0; i < 16; i++)
        for (k = 0; k < 4; k++)
            out[4 * i + k] = (uint8_t)(words[i] >> (8 * k));
    for (i = 0; i < HFGQ_IDENTITY_SIZE; i++)
        out[HFGQ_IDENTITY_AT + i] = identity[i];
}

#endif
