/* userN Palico gear.
 * Only the outgoing copy gets codes. Resolve old placeholders before decoding the file. */
#include "../../equipment/new_gear/felyne_wire.h"
#include "../../game/executable/save_layout.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#ifdef __arm__
#define ARM __attribute__((target("arm"), noinline))
#else
#define ARM
#endif

#define RECORD_AT    0xC4B0
#define CARDS_AT     0xF338
#define CARD_STRIDE  0xE8
#define GEAR         0x34
#define INDICES      0x40           /* three u16 box slots, in the same order as GEAR */
#define RECORDS      51             /* the main Felyne and 50 cards */
#define BOX_AT       0xBB4E
#define BOX_SLOTS    600
#define BOX_FIRST    64
#define WAITING      (BOX_FIRST + BOX_SLOTS)
#define FREE         0xFF
#define GROWN_AT     0xF220         /* two bits of this byte: the box's expansions (FUN_00c21764) */
#define STASH_AT     0x12510
#define MARK         0x5046
#define MAX_ENTRIES  42
#define KINDS        3              /* weapon, body, head: the order in a record */

struct kind {
    u16 count;                      /* the game's pieces */
    u16 limit;                      /* the first id this build lacks */
    u16 basic;                      /* Derring */
    u16 at;                         /* the id's place in a record's gear */
};

struct felyne_save_pieces {
    struct kind kinds[KINDS];
    u16 shared;
    u16 unused;
};

struct entry {
    u16 place;                      /* record << 2 | kind */
    u16 id;
};

struct stash {
    u16 mark;
    u16 count;
    struct entry entries[MAX_ENTRIES];
};

extern const struct felyne_save_pieces felyne_save_pieces;
extern u8 *save_control;

static struct stash *stash_of(const u8 *data)
{
    return (struct stash *)(data + STASH_AT);
}

/* The entries of a marked stash; a damaged count reads the room, no more. */
static u32 entries_of(const struct stash *s)
{
    if (s->mark != MARK)
        return 0;
    return s->count > MAX_ENTRIES ? MAX_ENTRIES : s->count;
}

/* The stash holds its first `n` entries: the mark and the count, zeros after them (all of it for none). */
static void close(struct stash *s, u32 n)
{
    u32 i;

    s->mark = n ? MARK : 0;
    s->count = (u16)n;
    for (i = n; i < MAX_ENTRIES; i++)
        s->entries[i].place = s->entries[i].id = 0;
}

static u8 *gear_of(u8 *data, u32 record)
{
    return data + GEAR + (record ? CARDS_AT + (record - 1) * CARD_STRIDE : RECORD_AT);
}

/* A kind's type byte: the game's body 0, head 1, weapon 2 */
static u32 type_of(u32 kind)
{
    return kind ? kind - 1 : 2;
}

static u32 of_the_box(const struct entry *e)
{
    u32 record = e->place >> 2;

    return record >= BOX_FIRST && record < BOX_FIRST + BOX_SLOTS && (e->place & 3) < KINDS;
}

struct piece {
    u8 type, code;
    u16 id;
};

struct unknown { u8 type, code; };
extern struct unknown felyne_unknown[BOX_SLOTS + RECORDS * KINDS];

/* The wire numbers are append-only. A missing model in MH4U can be native to MH4G. */
static u32 code_of(u32 kind, u32 id)
{
    const struct felyne_wire_table *t = &felyne_wire_table;
    const struct kind *k = &felyne_save_pieces.kinds[kind];
    u32 n;

    if (id >= k->count)
        return id < k->limit ? id - k->count + 1 : 0;
    if (save_layout.card && kind == 2 && (id == 160 || id == 163))
        return id == 160 ? 55 : 53;
    if (!save_layout.card && kind < 2) {
        if (id == (kind ? 71u : 76u))
            return 55;
        if (id == (kind ? 161u : 167u))
            return 56;
    }
    if (!save_layout.card)
        for (n = t->lacked_at[kind]; n < t->lacked_at[kind + 1]; n++)
            if (t->lacked[n] == id)
                return WIRE_LACKED + n - t->lacked_at[kind];
    return 0;
}

static u32 id_of(u32 kind, u32 code)
{
    const struct felyne_wire_table *t = &felyne_wire_table;
    const struct kind *k = &felyne_save_pieces.kinds[kind];
    if (code < WIRE_LACKED) {
        u32 id = k->count + code - 1;
        return id < k->limit ? id : 0;
    }
    if (code == 55)
        return kind == 2 ? 160 : kind ? 71 : 76;
    if (code == 56 && kind < 2)
        return kind ? 161 : 167;
    code += t->lacked_at[kind];
    code -= WIRE_LACKED;
    return code < t->lacked_at[kind + 1] ? t->lacked[code] : 0;
}

static void convert(struct piece *p, struct unknown *keep, int store)
{
    u32 kind, basic, code, id;

    if (!store && keep) {
        keep->type = p->id == WIRE_STARTER ? p->type : FREE;
        keep->code = 0;
    }
    if (p->type >= KINDS)
        return;
    kind = p->type == 2 ? 0 : p->type + 1;
    basic = felyne_save_pieces.kinds[kind].basic;
    if (store) {
        if (p->code)
            return;
        code = p->id == basic && keep && keep->type == p->type ? keep->code : code_of(kind, p->id);
        if (code) {
            p->id = basic;
            p->code = code;
        }
    } else if (p->code) {
        if (p->id == basic) {
            id = id_of(kind, p->code);
            if (id)
                p->id = id;
            else if (keep)
                keep->code = p->code;
        }
        p->code = 0;
    }
}

/* Opaque future gear looks like Derring. Keep it in place first, then follow displaced
 * copies to newly arrived Derring of that type. Never take a second copy from the live box. */
static void moved(struct piece *box)
{
    u32 i, next[KINDS] = {0, 0, 0};
    for (i = 0; i < BOX_SLOTS; i++) {
        const struct unknown *was = &felyne_unknown[i];
        u32 t = was->type;
        if (t >= KINDS || !was->code || (box[i].type == t && box[i].code == was->code))
            continue;
        while (next[t] < BOX_SLOTS) {
            u32 j = next[t]++;
            if (box[j].type == t && box[j].id == WIRE_STARTER && !box[j].code && felyne_unknown[j].type != t) {
                box[j].code = was->code;
                break;
            }
        }
    }
}

static void pieces(u8 *data, int store)
{
    struct unknown *keep = felyne_unknown;
    u32 i, k;
    for (i = 0; i < BOX_SLOTS; ++i)
        convert((struct piece *)(data + BOX_AT) + i, keep++, store);
    if (store)
        moved((struct piece *)(data + BOX_AT));
    for (i = 0; i < RECORDS; ++i)
        for (k = 0; k < KINDS; ++k)
            convert((struct piece *)gear_of(data, i) + k, keep++, store);
}

/* The current box index is stronger evidence than the old wearer. A worn-only save
 * has the real piece in the box. A tester save can have a matching placeholder. */
static int changed(const u8 *data, const u8 *gear, const struct entry *e, const struct stash *s, u32 held)
{
    u32 kind = e->place & 3, slot = ((const u16 *)(gear + (INDICES - GEAR)))[kind], i;
    const struct piece *piece;

    if (slot >= BOX_SLOTS)
        return 0;
    piece = (const struct piece *)(data + BOX_AT) + slot;
    if (piece->type >= KINDS)
        return 0;
    if (piece->type != type_of(kind))
        return 1;
    if (piece->id != felyne_save_pieces.kinds[kind].basic)
        return piece->id != e->id;
    if (piece->code)
        return id_of(kind, piece->code) != e->id;
    for (i = 0; i < held; i++) {
        const struct entry *box = &s->entries[i];

        if (box->place == ((BOX_FIRST + slot) << 2 | kind) && box->id == e->id)
            return 0;
    }
    return 1;
}

/* A worn piece back on, if the Felyne still wears Derring there and this build has the piece. */
static void wear(u8 *data, const struct entry *e, const struct stash *s, u32 held)
{
    u32 kind = e->place & 3, record = e->place >> 2;
    u8 *gear = gear_of(data, record);
    u16 *id;

    if (kind >= KINDS || !code_of(kind, e->id))
        return;
    id = (u16 *)(gear + felyne_save_pieces.kinds[kind].at);
    if (!gear[4 * kind + 1] && *id == felyne_save_pieces.kinds[kind].basic && !(record && changed(data, gear, e, s, held)))
        *id = e->id;
}

/* Only a legacy address can claim a Derring. A waiter has no slot, even after a sort. */
static int put_back(u8 *data, const struct entry *e)
{
    u32 kind = e->place & 3, slot = (e->place >> 2) - BOX_FIRST, shown = 200;
    u8 *box = data + BOX_AT, *piece = box + slot * 4;

    if (!code_of(kind, e->id))
        return 0;
    if (slot == BOX_SLOTS || (piece[0] != FREE &&
        (piece[0] != type_of(kind) || piece[1] || *(u16 *)(piece + 2) != felyne_save_pieces.kinds[kind].basic))) {
        if (data[GROWN_AT] & 0x40)
            shown += 200;
        if (data[GROWN_AT] & 0x80)
            shown += 200;
        for (piece = box; piece < box + shown * 4 && piece[0] != FREE; piece += 4)
            ;
        if (piece == box + shown * 4)
            return 0;
    }
    piece[0] = (u8)type_of(kind);
    piece[1] = 0;
    *(u16 *)(piece + 2) = e->id;
    return 1;
}

/* Resolve old addresses once. Do this before decoding so no tagged Derring can be taken for a placeholder. */
ARM void felyne_save_migrate(u8 *data)
{
    struct stash *s = stash_of(data);
    u32 held = entries_of(s), n = 0, i;

    if (s->mark != MARK)
        return;
    for (i = 0; i < held; i++)
        if (s->entries[i].place >> 2 < RECORDS)
            wear(data, &s->entries[i], s, held);
    for (i = 0; i < held; i++) {
        struct entry e = s->entries[i];
        u32 kind = e.place & 3;
        if ((of_the_box(&e) || ((e.place >> 2) == WAITING && kind < KINDS)) && !put_back(data, &e)) {
            e.place = (WAITING << 2) | kind;
            s->entries[n++] = e;
        }
    }
    close(s, n);
}

ARM void felyne_save_put_back(void)
{
    u8 *data = save_control + SAVE_DATA;
    felyne_save_migrate(data);
    pieces(data, 0);
}

ARM void felyne_save_store(u8 *data)
{
    struct stash *s = stash_of(data);
    u32 n, i, k;
    felyne_save_migrate(data);
    if (felyne_save_pieces.shared) {
        pieces(data, 1);
        return;
    }
    /* Full edition: the original worn-only stash. Its own box has always held real IDs. */
    n = entries_of(s);
    for (i = 0; i < RECORDS; i++)
        for (k = 0; k < KINDS && n < MAX_ENTRIES; k++) {
            struct piece *p = (struct piece *)gear_of(data,i)+k;
            const struct kind *kind = &felyne_save_pieces.kinds[k];
            if (p->id >= kind->count && p->id < kind->limit && !p->code) {
                s->entries[n].place = (i << 2) | k;
                s->entries[n].id = p->id;
                /* A conflicting box binding would veto this record on load.
                 * The full edition already permits a raw worn ID on overflow. */
                if (i && changed(data,gear_of(data,i),&s->entries[n],s,n))
                    continue;
                n++;
                p->id = kind->basic;
            }
        }
    close(s,n);
}

/* The save-select screen copied a slot's main Felyne (`slot_record`, in the slot's save data as read) into the actor's
 * `record`: his pieces back on in that copy only. */
void felyne_save_show(u8 *record, const u8 *slot_record)
{
    const struct stash *s = stash_of(slot_record - RECORD_AT);
    u32 held = entries_of(s), i;

    for (i = 0; i < held; i++)
        if (s->entries[i].place >> 2 == 0)
            wear(record - RECORD_AT, &s->entries[i], s, held);
    for (i = 0; i < KINDS; ++i)
        convert((struct piece *)(record + GEAR) + i, 0, 0);
}
