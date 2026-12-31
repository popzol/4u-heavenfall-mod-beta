/* What an older Heavenfall left in MH4U's files (heav.h). The twin of core/save/heav.py: both follow HF_HEAV_FIELDS
(heav_tables.h, generated from it).
 *
 * As extras.c: the table is code (`field_get`), so the object holds no data section; GCC is kept from emitting
 * memset / memcpy calls, jump tables and lookup tables; no divide (a book card's number is counted out). The
 * expedition records (field 19) are cleaned by the Everwood's guard (everwood_record.c, linked with this file) with a
 * build that holds no new species and HF_HEAV_HOSTS as its hosts.
 *
 * The Guild Quests the retail game's check refuses (fields 20-22, kind GUILD, and 23, kind INBOX: the StreetPass inbox
 * of the shared file) and the full mod's combinations (fields 24 and 25) are the main edition's alone: the
 * programs (the launcher's export and Bring) link guild_quest_record.c for the check's answer. Heavenfall Beta's game
 * is compiled with HF_HEAV_NO_MAIN: the rows are numbers another build holds (heav_tables.h HF_HEAV_MAIN) and
 * nothing of them is in the object, so that game never moves a Guild Quest. */

#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC optimize("no-tree-loop-distribute-patterns", "no-jump-tables", "no-tree-switch-conversion")
#endif

#include "heav.h"
#include "everwood_record.h"
#ifndef HF_HEAV_NO_MAIN
#include "guild_quest_record.h"
#endif

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;

/* The field is of `kind_`, one of the main edition's alone */
#ifdef HF_HEAV_NO_MAIN
#define IS_MAIN(f, kind_) 0
#define IN_BETA 1
#else
#define IS_MAIN(f, kind_) ((f)->kind == (kind_))
#define IN_BETA 0
#endif

#define ANY_SLOT   0xFFFFFFFFu
#define DATA_MAX   (4u + HF_HEAV_LOG_SIZE)      /* the largest entry: a book card's log after its CRC */
#define BOOK_CARDS 100u
/* A list of Guild Quests */
#define GUILDS(kind_) ((kind_) == HF_HEAV_GUILD || (kind_) == HF_HEAV_INBOX)

struct field { u32 file, kind, at, count, stride, groups, group_stride, first, rule, strip; };

/* ---- bytes ------------------------------------------------------------------------------------------------------ */

static u32 rd16(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8; }
static u32 rd32(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }

static void wr16(u8 *p, u32 v)
{
    p[0] = (u8)v;
    p[1] = (u8)(v >> 8);
}

static void wr32(u8 *p, u32 v)
{
    p[0] = (u8)v;
    p[1] = (u8)(v >> 8);
    p[2] = (u8)(v >> 16);
    p[3] = (u8)(v >> 24);
}

static void zero(u8 *p, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        p[i] = 0;
}

/* Forward: also for a move towards the start (dst <= src) */
static void copy(u8 *dst, const u8 *src, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        dst[i] = src[i];
}

static int any(const u8 *p, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        if (p[i] != 0)
            return 1;
    return 0;
}

static int same(const u8 *a, const u8 *b, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        if (a[i] != b[i])
            return 0;
    return 1;
}

static int overlap(const void *a, u32 a_size, const void *b, u32 b_size)
{
    uintptr_t x = (uintptr_t)a, y = (uintptr_t)b;
    return x < y + b_size && y < x + a_size;
}

static u32 pad4(u32 n) { return (n + 3u) & ~3u; }

/* zlib's CRC32 through a table on the stack */
struct crc { u32 table[256]; u32 value; };

static void crc_table(struct crc *c)
{
    u32 i, bit, v;
    for (i = 0; i < 256; i++) {
        for (v = i, bit = 0; bit < 8; bit++)
            v = (v >> 1) ^ (0xEDB88320u & (0u - (v & 1u)));
        c->table[i] = v;
    }
}

static void crc_begin(struct crc *c) { c->value = 0xFFFFFFFFu; }

static void crc_add(struct crc *c, const u8 *p, u32 n)
{
    u32 i, v = c->value;
    for (i = 0; i < n; i++)
        v = c->table[(v ^ p[i]) & 0xFFu] ^ (v >> 8);
    c->value = v;
}

static void crc_zeros(struct crc *c, u32 n)
{
    u32 i, v = c->value;
    for (i = 0; i < n; i++)
        v = c->table[v & 0xFFu] ^ (v >> 8);
    c->value = v;
}

static u32 crc_end(const struct crc *c) { return ~c->value; }

/* A Felyne record's fingerprint (extras.py FINGERPRINT) */
static u32 fingerprint(struct crc *c, const u8 *record)
{
    crc_begin(c);
    crc_add(c, record + HF_EXTRAS_PRINT_A_AT, HF_EXTRAS_PRINT_A_SIZE);
    crc_add(c, record + HF_EXTRAS_PRINT_B_AT, HF_EXTRAS_PRINT_B_SIZE);
    return crc_end(c);
}

/* ---- the table -------------------------------------------------------------------------------------------------- */

static int field_get(u32 wanted, struct field *f)
{
    u32 row = 0;
#define HFH_ROW(file_, kind_, at_, count_, stride_, groups_, group_stride_, first_, rule_, strip_) \
    if (row++ == wanted) { \
        f->file = file_; f->kind = kind_; f->at = at_; f->count = count_; f->stride = stride_; f->groups = groups_; \
        f->group_stride = group_stride_; f->first = first_; f->rule = rule_; f->strip = strip_; \
        return 1; \
    }
    HF_HEAV_FIELDS(HFH_ROW)
#undef HFH_ROW
    return 0;
}

static u32 gear_count(u32 type)                 /* 0: not a type of the table */
{
#define HFH_GEAR(type_, count_, from_, end_) if (type == type_) return count_;
    HF_HEAV_GEAR(HFH_GEAR)
#undef HFH_GEAR
    return 0;
}

static u32 felyne_count(u32 type)
{
#define HFH_FELYNE(type_, count_) if (type == type_) return count_;
    HF_HEAV_FELYNE(HFH_FELYNE)
#undef HFH_FELYNE
    return 0;
}

static u32 kind_of(u32 size)
{
#ifndef HF_HEAV_NO_MAIN
    if (size == HF_HEAV_SHARED_SIZE)
        return HF_HEAV_SHARED;
#endif
    return size == HF_EXTRAS_USER_SIZE ? HF_EXTRAS_USER : size == HF_EXTRAS_CARD_SIZE ? HF_EXTRAS_CARD : 0;
}

static u32 total(const struct field *f) { return f->count * f->groups; }

/* Entry `index`'s place (a record: its hunts), and the book card it is in */
static u32 place_of(const struct field *f, u32 index, u32 *card)
{
    u32 n = index - f->first, group = 0;
    if (f->kind == HF_HEAV_RECORDS)
        return f->at + 2u * index;
    if (f->kind == HF_HEAV_TAIL || f->kind == HF_HEAV_REGION)
        return f->at;
    while (n >= f->count) {
        n -= f->count;
        group++;
    }
    if (card != 0)
        *card = group;
    return f->at + f->group_stride * group + f->stride * n;
}

static u32 data_size(const struct field *f)
{
    u32 size;
    if (f->kind == HF_HEAV_REFS)
        size = HF_HEAV_REF;
    else if (f->kind == HF_HEAV_LOG)
        size = HF_HEAV_LOG_SIZE;
    else if (f->kind == HF_HEAV_FELYNE_BOX)
        size = 4;
    else if (f->kind == HF_HEAV_FELYNE_WORN)
        size = HF_HEAV_GROUP_SIZE + 4;
    else if (f->kind == HF_HEAV_MARKS)
        size = HF_HEAV_MARK_BYTES;
    else if (f->kind == HF_HEAV_FELYNE_MARKS)
        size = HF_HEAV_FELYNE_MARK_BYTES;
    else if (f->kind == HF_HEAV_QUEST_WORD)
        size = 4;
    else if (f->kind == HF_HEAV_TAIL)
        size = HF_HEAV_TAIL_SIZE;
    else if (f->kind == HF_HEAV_REGION)
        size = HF_HEAV_REGION_BYTES;
    else if (f->kind == HF_HEAV_EXPEDITION)
        size = HF_HEAV_EXPEDITION_DATA;
    else if (IS_MAIN(f, HF_HEAV_LEARNED))
        size = 1;
    else if (IS_MAIN(f, HF_HEAV_ORDER))
        size = HF_HEAV_COMBO_PLACES;
    else if (f->kind == HF_HEAV_GUILD)
        size = HF_HEAV_GUILD_DATA;
    else if (f->kind == HF_HEAV_INBOX)
        size = HF_HEAV_INBOX_DATA;
    else
        size = 8;
    return size + (f->rule == HF_HEAV_BOOK ? 4u : 0u);
}

/* What MH4U holds of the expedition species: none of the new ones, and their hosts (written by code: no data) */
static void mh4u_species(struct everwood_species *s)
{
    zero((u8 *)s, sizeof *s);
#define HFH_HOST(species_, host_) s->host[(species_) - EVERWOOD_FIRST_NEW] = (u8)(host_);
    HF_HEAV_HOSTS(HFH_HOST)
#undef HFH_HOST
}

/* ---- what MH4U lacks -------------------------------------------------------------------------------------------- */

static int ref_past(const u8 *ref)
{
    u32 count = gear_count(ref[0]);
    return count != 0 && rd16(ref + 2) >= count;
}

static void placeholder(const u8 *ref, u8 *out)
{
    out[0] = ref[0];
    out[1] = 0;
    wr16(out + 2, HF_HEAV_PLACEHOLDER_ID);
    zero(out + 4, HF_HEAV_REF - 4);
}

static int past_the_count(const u8 *piece)
{
    u32 count = felyne_count(piece[0]);
    return count != 0 && rd16(piece + 2) >= count;
}

/* A Felyne piece MH4U has no record of, or no model of (it would wait for the file for ever). Heavenfall Beta's game
 * sets the second kind apart itself (gameplay/felyne_save/felyne_save.c), so its build asks the counts alone. */
static int felyne_past(const u8 *piece)
{
#ifndef HF_HEAV_NO_MAIN
#define HFH_LACKED(type_, piece_) if (piece[0] == type_ && rd16(piece + 2) == piece_) return 1;
    HF_HEAV_FELYNE_LACKED(HFH_LACKED)
#undef HFH_LACKED
#else
    /* Beta has safe records for the raw ids beyond an old full stash. */
    u32 count = felyne_count(piece[0]);
    if (count && rd16(piece + 2) < count + (piece[0] == 1 ? 38u : 41u))
        return 0;
#endif
    return past_the_count(piece);
}

static int raw_piece(u8 *p, int japan, int encode)
{
    u32 count = felyne_count(p[0]), id = rd16(p + 2), code = 0;
    if (encode < 0 && count && p[1] && id == HF_HEAV_DERRING) {
        u32 real = hf_extras_palico(p);
        if (real == HF_HEAV_DERRING) return 0;
        p[1] = 0;
        wr16(p+2,real);
        return 1;
    }
    if (!count || p[1] || encode < 0)
        return 0;
    if (id >= count && id < count + (p[0] == 1 ? 38u : 41u))
        code = id - count + 1;
#define HFH_CODE(type_, piece_, code_) if (p[0] == type_ && id == piece_ && (japan ? type_ == 1 && (code_ == 53 || code_ == 55) : !(type_ == 1 && code_ == 55))) code = code_;
    HF_HEAV_FELYNE_CODES(HFH_CODE)
#undef HFH_CODE
    if (encode && code) {
        p[1] = (u8)code;
        wr16(p + 2, HF_HEAV_DERRING);
    }
    return code != 0;
}

int hf_heav_raw_palicos(u8 *user, int japan, int encode)
{
    u32 i, k;
    int found = 0;
    u8 *data = user + HF_EXTRAS_DATA_AT;
    for (i = 0; i < 600; ++i)
        found |= raw_piece(data + 0xBB4E + i * 4, japan, encode);
    for (i = 0; i < HF_EXTRAS_CAT_CAPACITY; ++i) {
        u8 *gear = data + (i ? 0xF338 + (i - 1) * HF_EXTRAS_RECORD_SIZE : 0xC4B0) + 0x34;
        for (k = 0; k < 3; ++k)
            found |= raw_piece(gear + k * 4, japan, encode);
    }
    return found;
}

void hf_heav_encode_palicos(u8 *user)
{
    hf_heav_raw_palicos(user, 0, 1);
}

static int group_past(const u8 *group)
{
    u32 k;
    for (k = 0; k < HF_HEAV_GROUP_SIZE; k += 4)
        if (felyne_past(group + k))
            return 1;
    return 0;
}

static void group_clean(u8 *group)
{
    u32 k;
    for (k = 0; k < HF_HEAV_GROUP_SIZE; k += 4)
        if (felyne_past(group + k)) {
            group[k + 1] = 0;
            wr16(group + k + 2, HF_HEAV_DERRING);
        }
}

/* `now` is `was` cleaned, or cleaned by the counts alone */
static int group_is_clean_by(const u8 *now, const u8 *was, int counts_alone)
{
    u32 k;
    for (k = 0; k < HF_HEAV_GROUP_SIZE; k += 4) {
        if (counts_alone ? past_the_count(was + k) : felyne_past(was + k)) {
            if (now[k] != was[k] || now[k + 1] != 0 || rd16(now + k + 2) != HF_HEAV_DERRING)
                return 0;
        } else if (!same(now + k, was + k, 4)) {
            return 0;
        }
    }
    return 1;
}

/* `now` is `was` cleaned, by this build or by one from before the pieces with no model were set apart */
static int group_is_clean_of(const u8 *now, const u8 *was)
{
    return group_is_clean_by(now, was, 0) || group_is_clean_by(now, was, 1);
}

/* The save's own stash has the piece of `place` (record << 2 | kind): the game puts that one on, over the Derring the
 * file has there */
static int in_the_stash(const u8 *file, u32 place)
{
    const u8 *stash = file + HF_HEAV_STASH_AT;
    u32 n, count = rd16(stash + 2);
    if (rd16(stash) != HF_HEAV_STASH_MARK)
        return 0;
    for (n = 0; n < count && n < HF_HEAV_STASH_ENTRIES; n++)
        if (rd16(stash + 4 + 4 * n) == place)
            return 1;
    return 0;
}

static int quest_ours(u32 quest)
{
    return quest >= HF_HEAV_FIRST_QUEST && quest < HF_HEAV_FIRST_QUEST + HF_HEAV_QUEST_ROOM;
}

static int ours_at(const u8 *log, u32 n) { return quest_ours(rd16(log + n * HF_HEAV_LOG_ENTRY + HF_HEAV_LOG_QUEST)); }

static int log_past(const u8 *log)
{
    u32 n;
    for (n = 0; n < HF_HEAV_LOG_ENTRIES; n++)
        if (ours_at(log, n))
            return 1;
    return 0;
}

static void log_clean(u8 *log)
{
    u32 n, to = 0;
    for (n = 0; n < HF_HEAV_LOG_ENTRIES; n++)
        if (!ours_at(log, n)) {
            if (to != n)
                copy(log + to * HF_HEAV_LOG_ENTRY, log + n * HF_HEAV_LOG_ENTRY, HF_HEAV_LOG_ENTRY);
            to++;
        }
    zero(log + to * HF_HEAV_LOG_ENTRY, (HF_HEAV_LOG_ENTRIES - to) * HF_HEAV_LOG_ENTRY);
}

static int log_is_clean_of(const u8 *now, const u8 *was)
{
    u32 n, to = 0;
    for (n = 0; n < HF_HEAV_LOG_ENTRIES; n++)
        if (!ours_at(was, n)) {
            if (!same(now + to * HF_HEAV_LOG_ENTRY, was + n * HF_HEAV_LOG_ENTRY, HF_HEAV_LOG_ENTRY))
                return 0;
            to++;
        }
    return !any(now + to * HF_HEAV_LOG_ENTRY, (HF_HEAV_LOG_ENTRIES - to) * HF_HEAV_LOG_ENTRY);
}

static void log_clean_crc(struct crc *c, const u8 *log)
{
    u32 n, kept = 0;
    for (n = 0; n < HF_HEAV_LOG_ENTRIES; n++)
        if (!ours_at(log, n)) {
            crc_add(c, log + n * HF_HEAV_LOG_ENTRY, HF_HEAV_LOG_ENTRY);
            kept++;
        }
    crc_zeros(c, (HF_HEAV_LOG_ENTRIES - kept) * HF_HEAV_LOG_ENTRY);
}

/* Type `type`'s bits MH4U lacks in the equipment marks, [*from, *end); 0 when the type is not of the table */
static int mark_range(u32 type, u32 *from, u32 *end)
{
#define HFH_RANGE(type_, count_, from_, end_) if (type == type_) { *from = from_; *end = end_; return 1; }
    HF_HEAV_GEAR(HFH_RANGE)
#undef HFH_RANGE
    return 0;
}

/* The bits of byte `n` of a mark array (of `kind`: the equipment's, or the region) that Heavenfall Beta's game leaves
 * in MH4U's files: the marks of the pieces it has (heav.py BETA_KEPT), which no code of MH4U reads */
static u8 beta_kept(u32 kind, u32 n)
{
#define HFH_KEPT(kind_, byte_, bits_) if (kind == kind_ && n == byte_) return bits_;
    HF_HEAV_BETA_KEPT(HFH_KEPT)
#undef HFH_KEPT
    return 0;
}

/* The marks: `op` 0 asks whether a bit MH4U lacks is set, 1 clears them, 2 copies them (only) into `out`. `beta`:
 * without the bits Heavenfall Beta's game leaves */
static int marks(u8 *arr, u32 op, u8 *out, int beta)
{
    u32 n, t, from, end;
    int found = 0;
    if (op == 2)
        zero(out, HF_HEAV_MARK_BYTES);
    for (t = 0; t <= 20; t++)
        if (mark_range(t, &from, &end))
            for (n = from; n < end; n++) {
                u32 bit = 1u << (n & 7u);
                if (arr[n >> 3] & bit) {
                    if (beta && (beta_kept(HF_HEAV_MARKS, n >> 3) & bit))
                        continue;
                    found = 1;
                    if (op == 1)
                        arr[n >> 3] &= (u8)~bit;
                    if (op == 2)
                        out[n >> 3] |= (u8)bit;
                }
            }
    return found;
}

/* The region of the sets block, `op` and `beta` as `marks` */
static int region(u8 *at, u32 op, u8 *out, int beta)
{
    u32 n;
    int found = 0;
    for (n = 0; n < HF_HEAV_REGION_BYTES; n++) {
        u8 ours = beta ? (u8)(at[n] & ~beta_kept(HF_HEAV_REGION, n)) : at[n];
        found |= ours != 0;
        if (op == 1)
            at[n] ^= ours;
        if (op == 2)
            out[n] = ours;
    }
    return found;
}

static int felyne_marks(u8 *arr, u32 op, u8 *out)
{
    u32 n, t;
    int found = 0;
    if (op == 2)
        zero(out, HF_HEAV_FELYNE_MARK_BYTES);
    for (t = 0; t < 3; t++)
        for (n = HF_HEAV_FELYNE_WINDOW * t + felyne_count(t); n < HF_HEAV_FELYNE_WINDOW * (t + 1); n++) {
            u32 bit = 1u << (n & 7u);
            if (arr[n >> 3] & bit) {
                found = 1;
                if (op == 1)
                    arr[n >> 3] &= (u8)~bit;
                if (op == 2)
                    out[n >> 3] |= (u8)bit;
            }
        }
    return found;
}

/* A hunter's own order of the Combo List: whether it names a row MH4U lacks; the order without them, in place (the
 * others closed up, then zeros); whether `now` is `was` cleaned so */
static int order_past(const u8 *order)
{
    u32 n;
    for (n = 0; n < HF_HEAV_COMBO_PLACES; n++)
        if (order[n] >= HF_HEAV_COMBO_ROWS)
            return 1;
    return 0;
}

static void order_clean(u8 *order)
{
    u32 n, to = 0;
    for (n = 0; n < HF_HEAV_COMBO_PLACES; n++)
        if (order[n] < HF_HEAV_COMBO_ROWS)
            order[to++] = order[n];
    zero(order + to, HF_HEAV_COMBO_PLACES - to);
}

static int order_is_clean_of(const u8 *now, const u8 *was)
{
    u32 n, to = 0;
    for (n = 0; n < HF_HEAV_COMBO_PLACES; n++)
        if (was[n] < HF_HEAV_COMBO_ROWS && now[to++] != was[n])
            return 0;
    return !any(now + to, HF_HEAV_COMBO_PLACES - to);
}

static void record_get(const u8 *file, const struct field *f, u32 index, u8 *out)
{
    u32 at = f->at + 2u * index;
    copy(out, file + at, 2);
    copy(out + 2, file + at + HF_HEAV_CAPTURES_FROM, 2);
    copy(out + 4, file + f->at + HF_HEAV_SIZES_FROM + 4u * index, 4);
}

static void record_put(u8 *file, const struct field *f, u32 index, const u8 *data)
{
    u32 at = f->at + 2u * index;
    copy(file + at, data, 2);
    copy(file + at + HF_HEAV_CAPTURES_FROM, data + 2, 2);
    copy(file + f->at + HF_HEAV_SIZES_FROM + 4u * index, data + 4, 4);
}

/* The user file's tail holds the main edition's records of the new ids 128-255: its header checks (magic, version, the
 * byte sum of the records) and a record is set */
static int tail_past(const u8 *tail)
{
    u32 sum = 0, i;
    for (i = HF_HEAV_TAIL_HEADER; i < HF_HEAV_TAIL_SIZE; i++)
        sum += tail[i];
    return rd16(tail) == HF_HEAV_TAIL_MAGIC && rd16(tail + 2) == HF_HEAV_TAIL_VERSION && rd32(tail + 4) == sum &&
           any(tail + HF_HEAV_TAIL_HEADER, HF_HEAV_TAIL_SIZE - HF_HEAV_TAIL_HEADER);
}

/* ---- Guild Quests set apart (kinds GUILD, INBOX: heav.py _quest_past, _clean_at, _data) --------------------------- */

#ifdef HF_HEAV_NO_MAIN              /* no file is the rows': nothing reaches these */
#define guild_past(record) 0
#define guild_remove(file, f, index) ((void)0)
#define guild_clean_crc(c, file, f) 0u
#define quest_get(file, f, slot, out) ((void)0)
#else
/* What a slot of a list holds is a record and, in the inbox, its sender's row (heav.py _lists): part 0, 1. 0: no more */
static int quest_part(const struct field *f, u32 part, u32 *at, u32 *stride)
{
    *at = part == 0 ? f->at : HF_HEAV_INBOX_ROWS_AT;
    *stride = part == 0 ? f->stride : HF_HEAV_INBOX_ROW;
    return part == 0 || (part == 1 && f->kind == HF_HEAV_INBOX);
}

static void quest_get(const u8 *file, const struct field *f, u32 slot, u8 *out)
{
    u32 part, at, stride;
    for (part = 0; quest_part(f, part, &at, &stride); part++, out += part == 1 ? GQ_RECORD_SIZE : 0)
        copy(out, file + at + stride * slot, stride);
}

static void quest_put(u8 *file, const struct field *f, u32 slot, const u8 *quest)
{
    u32 part, at, stride;
    for (part = 0; quest_part(f, part, &at, &stride); part++, quest += part == 1 ? GQ_RECORD_SIZE : 0)
        copy(file + at + stride * slot, quest, stride);
}

/* 1 when slot `slot` of the list holds the quest `record` */
static int quest_there(const u8 *file, const struct field *f, u32 slot, const u8 *record)
{
    const u8 *there = file + f->at + f->stride * slot;
    return guild_quest_used(there) && guild_quest_same(there, record);
}

/* The quest into the first empty slot of its list, unless the list holds it already; 0 when it finds no room */
static int quest_place(u8 *file, const struct field *f, const u8 *quest)
{
    u32 i;
    for (i = 0; i < f->count; i++)
        if (quest_there(file, f, i, quest))
            return 1;
    for (i = 0; i < f->count; i++)
        if (!guild_quest_used(file + f->at + f->stride * i)) {
            quest_put(file, f, i, quest);
            return 1;
        }
    return 0;
}

/* A Guild Quest the retail game cannot play: a slot that holds a quest its check refuses */
static int guild_past(const u8 *record)
{
    return guild_quest_used(record) && !guild_record_retail_storable(record);
}

/* The record of `index` out of its list and the list closed up: every later record one slot up, the last slot empty */
static void guild_remove(u8 *file, const struct field *f, u32 index)
{
    u32 part, start, stride, at, end;
    for (part = 0; quest_part(f, part, &start, &stride); part++) {
        at = start + stride * (index - f->first);
        end = start + stride * f->count;
        copy(file + at, file + at + stride, end - at - stride);
        zero(file + end - stride, stride);
    }
}

/* The CRC32 of a list as it is */
static u32 guild_crc(struct crc *c, const u8 *file, const struct field *f)
{
    u32 part, at, stride;
    crc_begin(c);
    for (part = 0; quest_part(f, part, &at, &stride); part++)
        crc_add(c, file + at, stride * f->count);
    return crc_end(c);
}

/* The CRC32 of a list as hf_heav_clean leaves it: the records it keeps, in their order, then the empty slots */
static u32 guild_clean_crc(struct crc *c, const u8 *file, const struct field *f)
{
    u32 part, at, stride, i, out;
    crc_begin(c);
    for (part = 0; quest_part(f, part, &at, &stride); part++) {
        for (i = 0, out = 0; i < f->count; i++)
            if (guild_past(file + f->at + f->stride * i))
                out++;
            else
                crc_add(c, file + at + stride * i, stride);
        crc_zeros(c, out * stride);
    }
    return crc_end(c);
}
#endif

/* Whether entry `index` holds something MH4U lacks and is set apart (`file` is only read: the marks' op 0 writes
 * nothing). A field that does not strip (the Guild Quests' rows, B380) never is. `beta`: as Heavenfall Beta's game
 * writes the file */
static int past(const u8 *file, const struct field *f, u32 index, int beta)
{
    u32 at = place_of(f, index, 0);
    u8 record[8];
    if (!f->strip)
        return 0;
    if (GUILDS(f->kind))
        return guild_past(file + at);
    if (f->kind == HF_HEAV_TAIL)
        return tail_past(file + at);
    if (f->kind == HF_HEAV_REFS)
        return ref_past(file + at);
    if (f->kind == HF_HEAV_LOG)
        return log_past(file + at);
    if (f->kind == HF_HEAV_FELYNE_BOX)
        return felyne_past(file + at);
    if (f->kind == HF_HEAV_FELYNE_WORN)
        return group_past(file + at);
    if (f->kind == HF_HEAV_MARKS)
        return marks((u8 *)file + at, 0, 0, beta);
    if (f->kind == HF_HEAV_FELYNE_MARKS)
        return felyne_marks((u8 *)file + at, 0, 0);
    if (f->kind == HF_HEAV_QUEST_WORD)
        return (rd32(file + at) & HF_HEAV_QUEST_MASK) != 0;
    if (f->kind == HF_HEAV_REGION)
        return region((u8 *)file + at, 0, 0, beta);
    if (f->kind == HF_HEAV_EXPEDITION) {
        struct everwood_species s;
        mh4u_species(&s);
        return everwood_lacks(file + at, &s);
    }
    if (IS_MAIN(f, HF_HEAV_LEARNED))
        return (file[at] & HF_HEAV_LEARNED_MASK) != 0;
    if (IS_MAIN(f, HF_HEAV_ORDER))
        return order_past(file + at);
    record_get(file, f, index, record);
    return any(record, 8);
}

static void clean_at(u8 *file, const struct field *f, u32 index)
{
    u32 at = place_of(f, index, 0);
    if (f->kind == HF_HEAV_EXPEDITION) {
        struct everwood_species s;
        mh4u_species(&s);
        everwood_clean(file + at, file + at, &s);
    } else if (GUILDS(f->kind))
        guild_remove(file, f, index);
    else if (f->kind == HF_HEAV_REFS)
        placeholder(file + at, file + at);
    else if (f->kind == HF_HEAV_LOG)
        log_clean(file + at);
    else if (f->kind == HF_HEAV_FELYNE_BOX) {
        file[at + 1] = 0;
        wr16(file + at + 2, HF_HEAV_DERRING);
    } else if (f->kind == HF_HEAV_FELYNE_WORN)
        group_clean(file + at);
    else if (f->kind == HF_HEAV_MARKS)
        marks(file + at, 1, 0, IN_BETA);
    else if (f->kind == HF_HEAV_FELYNE_MARKS)
        felyne_marks(file + at, 1, 0);
    else if (f->kind == HF_HEAV_QUEST_WORD)
        wr32(file + at, rd32(file + at) & ~HF_HEAV_QUEST_MASK);
    else if (f->kind == HF_HEAV_TAIL)
        zero(file + at, HF_HEAV_TAIL_SIZE);
    else if (f->kind == HF_HEAV_REGION)
        region(file + at, 1, 0, IN_BETA);
    else if (IS_MAIN(f, HF_HEAV_LEARNED))
        file[at] &= (u8)~HF_HEAV_LEARNED_MASK;
    else if (IS_MAIN(f, HF_HEAV_ORDER))
        order_clean(file + at);
    else {
        u8 none[8];
        zero(none, 8);
        record_put(file, f, index, none);
    }
}

/* A book card's record without its looks, as hf_heav_clean leaves it: the CRC32 the sidecar keeps */
static u32 book_clean_crc(struct crc *c, const u8 *file, u32 card)
{
    const u8 *record = file + HF_HEAV_BOOK_AT + HF_HEAV_CARD_RECORD * card;
    struct field f;
    u32 row, pos = 0, k;
    u8 ref[HF_HEAV_REF];
    crc_begin(c);
    for (row = 0; field_get(row, &f); row++) {         /* the book's rows, in the order of their places */
        u32 at;
        if (f.rule != HF_HEAV_BOOK)
            continue;
        at = f.at - HF_HEAV_BOOK_AT;
        crc_add(c, record + pos, at - pos);
        if (f.kind == HF_HEAV_REFS) {
            for (k = 0; k < f.count; k++) {
                const u8 *now = record + at + f.stride * k;
                if (ref_past(now)) {
                    placeholder(now, ref);
                    crc_add(c, ref, HF_HEAV_REF);
                } else {
                    crc_add(c, now, HF_HEAV_REF);
                }
            }
            pos = at + f.stride * f.count;
        } else {
            log_clean_crc(c, record + at);
            pos = at + HF_HEAV_LOG_SIZE;
        }
    }
    crc_add(c, record + pos, HF_HEAV_BOOK_CRC_SIZE - pos);
    return crc_end(c);
}

static u32 book_crc(struct crc *c, const u8 *file, u32 card)
{
    crc_begin(c);
    crc_add(c, file + HF_HEAV_BOOK_AT + HF_HEAV_CARD_RECORD * card, HF_HEAV_BOOK_CRC_SIZE);
    return crc_end(c);
}

/* What an entry keeps of the file's place (heav.py _data); its size */
static u32 entry_data(struct crc *c, const u8 *file, const struct field *f, u32 index, u8 *out)
{
    u32 card = 0, at = place_of(f, index, &card);
    u8 *p = out;
    if (f->rule == HF_HEAV_BOOK) {
        wr32(p, book_clean_crc(c, file, card));
        p += 4;
    }
    if (f->kind == HF_HEAV_REFS)
        copy(p, file + at, HF_HEAV_REF);
    else if (f->kind == HF_HEAV_LOG)
        copy(p, file + at, HF_HEAV_LOG_SIZE);
    else if (f->kind == HF_HEAV_FELYNE_BOX)
        copy(p, file + at, 4);
    else if (f->kind == HF_HEAV_FELYNE_WORN) {
        copy(p, file + at, HF_HEAV_GROUP_SIZE);
        wr32(p + HF_HEAV_GROUP_SIZE, fingerprint(c, file + at - HF_HEAV_GROUP_AT));
    } else if (f->kind == HF_HEAV_MARKS)
        marks((u8 *)file + at, 2, p, IN_BETA);
    else if (f->kind == HF_HEAV_FELYNE_MARKS)
        felyne_marks((u8 *)file + at, 2, p);
    else if (f->kind == HF_HEAV_QUEST_WORD)
        wr32(p, rd32(file + at) & HF_HEAV_QUEST_MASK);
    else if (f->kind == HF_HEAV_TAIL)
        copy(p, file + at, HF_HEAV_TAIL_SIZE);
    else if (f->kind == HF_HEAV_REGION)
        region((u8 *)file + at, 2, p, IN_BETA);
    else if (f->kind == HF_HEAV_EXPEDITION) {   /* the CRC32 of the record as clean_at leaves it, then the record */
        struct everwood_species s;
        mh4u_species(&s);
        everwood_clean(p + 4, file + at, &s);
        crc_begin(c);
        crc_add(c, p + 4, EVERWOOD_RECORD_SIZE);
        wr32(p, crc_end(c));
        copy(p + 4, file + at, EVERWOOD_RECORD_SIZE);
    } else if (IS_MAIN(f, HF_HEAV_LEARNED)) {
        p[0] = file[at] & HF_HEAV_LEARNED_MASK;
    } else if (IS_MAIN(f, HF_HEAV_ORDER)) {
        copy(p, file + at, HF_HEAV_COMBO_PLACES);
    } else if (GUILDS(f->kind)) {               /* the CRC32 of its list as hf_heav_clean leaves it, then the record */
        wr32(p, guild_clean_crc(c, file, f));
        quest_get(file, f, index - f->first, p + 4);
    } else
        record_get(file, f, index, p);
    return data_size(f);
}

/* The hunter of a file (the shared file's blocks name nobody: zeros) */
static void identity_of(const u8 *file, u32 kind, u8 *out)
{
#ifndef HF_HEAV_NO_MAIN
    if (kind == HF_HEAV_SHARED) {
        zero(out, HF_EXTRAS_IDENTITY_SIZE);
        return;
    }
#endif
    copy(out, file + (kind == HF_EXTRAS_USER ? HF_EXTRAS_USER_IDENTITY_AT : HF_EXTRAS_CARD_IDENTITY_AT),
         HF_EXTRAS_IDENTITY_SIZE);
}

/* ---- the file --------------------------------------------------------------------------------------------------- */

/* hf_heav_has over the table's rows; `guild` 0: as Heavenfall Beta knows a file, without the Guild Quests' and the
 * marks its game leaves */
static int has_past(const u8 *file, u32 size, int guild)
{
    struct field f;
    u32 row, i, kind = kind_of(size);
    if (file == 0)
        return HF_EXTRAS_E_ARG;
    if (kind == 0)
        return HF_EXTRAS_E_SIZE;
    for (row = 0; field_get(row, &f); row++)
        if (f.file == kind && (guild || !GUILDS(f.kind)))
            for (i = 0; i < total(&f); i++)
                if (past(file, &f, f.first + i, IN_BETA || !guild))
                    return 1;
    return 0;
}

int hf_heav_has(const uint8_t *file, uint32_t size)
{
    return has_past(file, size, 1);
}

int hf_heav_clean(uint8_t *file, uint32_t size)
{
    struct field f;
    u32 row, i, kind = kind_of(size);
    int n = 0;
    if (file == 0)
        return HF_EXTRAS_E_ARG;
    if (kind == 0)
        return HF_EXTRAS_E_SIZE;
    for (row = 0; field_get(row, &f); row++)
        if (f.file == kind)
            for (i = 0; i < total(&f); i++) {
                /* a list of Guild Quests closes up at each record taken out: from its last slot */
                u32 index = f.first + (GUILDS(f.kind) ? total(&f) - 1u - i : i);
                if (past(file, &f, index, IN_BETA)) {
                    clean_at(file, &f, index);
                    n++;
                }
            }
    return n;
}

static int all_known(const u8 *file, u32 size, int guild)
{
    u32 kind = kind_of(size);
    int r;
    if (file == 0)
        return HF_EXTRAS_E_ARG;
    if (kind == 0)
        return HF_EXTRAS_E_SIZE;
    r = kind == HF_EXTRAS_USER ? hf_extras_user_has(file, size)
        : kind == HF_EXTRAS_CARD ? hf_extras_card_has(file, size) : 0;
    if (r != 0)
        return r < 0 ? r : 0;
    r = has_past(file, size, guild);
    return r < 0 ? r : !r;
}

int hf_heav_mh4u_clean(const uint8_t *file, uint32_t size)
{
    return all_known(file, size, 1);
}

#ifndef HF_HEAV_NO_MAIN
int hf_heav_beta_clean(const uint8_t *file, uint32_t size)
{
    return all_known(file, size, 0);
}
#endif

/* ---- the sidecar ------------------------------------------------------------------------------------------------ */

static int header_valid(struct crc *c, const u8 *heav, u32 slot)
{
    crc_begin(c);
    crc_add(c, heav, 12);
    return rd32(heav) == HF_HEAV_MAGIC && rd16(heav + 4) == HF_HEAV_VERSION && rd32(heav + 12) == crc_end(c) &&
           (slot == ANY_SLOT || heav[6] == slot);
}

/* 1 for the kinds of files a block can be of */
static int block_kind(u32 kind)
{
#ifndef HF_HEAV_NO_MAIN
    if (kind == HF_HEAV_SHARED)
        return 1;
#endif
    return kind == HF_EXTRAS_USER || kind == HF_EXTRAS_CARD;
}

/* The end of the valid blocks (where the next one goes); their number in *blocks */
static u32 walk_end(struct crc *c, const u8 *heav, u32 *blocks)
{
    u32 at = HF_HEAV_HEADER_SIZE, n = 0;
    while (at + HF_HEAV_BLOCK_SIZE <= HF_HEAV_SIZE) {
        u32 kind = rd16(heav + at), count = rd16(heav + at + 2), size = rd32(heav + at + 4), pos, k, end;
        if (!block_kind(kind) || size > HF_HEAV_SIZE - at - HF_HEAV_BLOCK_SIZE)
            break;
        end = at + HF_HEAV_BLOCK_SIZE + size;
        crc_begin(c);
        crc_add(c, heav + at, HF_HEAV_BLOCK_SIZE - 4);
        crc_add(c, heav + at + HF_HEAV_BLOCK_SIZE, size);
        if (crc_end(c) != rd32(heav + at + HF_HEAV_BLOCK_SIZE - 4))
            break;
        for (pos = at + HF_HEAV_BLOCK_SIZE, k = 0; k < count; k++) {
            if (pos + HF_HEAV_ENTRY_SIZE > end || pos + HF_HEAV_ENTRY_SIZE + pad4(rd16(heav + pos + 4)) > end)
                break;
            pos += HF_HEAV_ENTRY_SIZE + pad4(rd16(heav + pos + 4));
        }
        if (k != count || pos != end)
            break;
        n++;
        at = end;
    }
    if (blocks != 0)
        *blocks = n;
    return at;
}

static u32 block_end(const u8 *heav, u32 at) { return at + HF_HEAV_BLOCK_SIZE + rd32(heav + at + 4); }

static int block_of(const u8 *heav, u32 at, u32 kind, const u8 *identity)
{
    return rd16(heav + at) == kind && same(heav + at + 8, identity, HF_EXTRAS_IDENTITY_SIZE);
}

static u32 next_entry(const u8 *heav, u32 e) { return e + HF_HEAV_ENTRY_SIZE + pad4(rd16(heav + e + 4)); }

/* Whether a block of `kind` and `identity` from `from` on (to `end`) holds an entry of `field` and `index` */
static int later_has(const u8 *heav, u32 from, u32 end, u32 kind, const u8 *identity, u32 field, u32 index)
{
    u32 b, e;
    for (b = from; b < end; b = block_end(heav, b))
        if (block_of(heav, b, kind, identity))
            for (e = b + HF_HEAV_BLOCK_SIZE; e < block_end(heav, b); e = next_entry(heav, e))
                if (heav[e] == field && rd16(heav + e + 2) == index)
                    return 1;
    return 0;
}

/* The newest entry of `field` and `index` (its offset, 0: none) */
static u32 newest(const u8 *heav, u32 end, u32 kind, const u8 *identity, u32 field, u32 index)
{
    u32 b, e, found = 0;
    for (b = HF_HEAV_HEADER_SIZE; b < end; b = block_end(heav, b))
        if (block_of(heav, b, kind, identity))
            for (e = b + HF_HEAV_BLOCK_SIZE; e < block_end(heav, b); e = next_entry(heav, e))
                if (heav[e] == field && rd16(heav + e + 2) == index)
                    found = e;
    return found;
}

int hf_heav_blocks(const uint8_t *heav, uint32_t heav_size)
{
    struct crc c;
    u32 n;
    if (heav == 0)
        return HF_EXTRAS_E_ARG;
    if (heav_size != HF_HEAV_SIZE)
        return HF_EXTRAS_E_SIZE;
    crc_table(&c);
    if (!header_valid(&c, heav, ANY_SLOT))
        return 0;
    walk_end(&c, heav, &n);
    return (int)n;
}

int hf_heav_append(const uint8_t *file, uint32_t size, uint8_t *heav, uint32_t heav_size, uint32_t slot)
{
    struct crc c;
    struct field f;
    u8 data[DATA_MAX];
    u32 kind = kind_of(size), row, i, count = 0, body = 0, end = HF_HEAV_HEADER_SIZE, at, n;
    u8 identity[HF_EXTRAS_IDENTITY_SIZE];
    int valid, already = 1;
    if (file == 0 || heav == 0 || slot > 255 || overlap(file, size, heav, heav_size))
        return HF_EXTRAS_E_ARG;
    if (kind == 0 || heav_size != HF_HEAV_SIZE)
        return HF_EXTRAS_E_SIZE;
    identity_of(file, kind, identity);
    for (row = 0; field_get(row, &f); row++)
        if (f.file == kind)
            for (i = 0; i < total(&f); i++)
                if (past(file, &f, f.first + i, IN_BETA)) {
                    count++;
                    body += HF_HEAV_ENTRY_SIZE + pad4(data_size(&f));
                }
    if (count == 0)
        return HF_HEAV_NOTHING;
    crc_table(&c);
    valid = header_valid(&c, heav, slot);
    if (valid)
        end = walk_end(&c, heav, 0);
    else
        already = 0;
    for (row = 0; already && field_get(row, &f); row++)
        if (f.file == kind)
            for (i = 0; already && i < total(&f); i++)
                if (past(file, &f, f.first + i, IN_BETA)) {
                    u32 e = newest(heav, end, kind, identity, row + 1, f.first + i);
                    n = entry_data(&c, file, &f, f.first + i, data);
                    if (e == 0 || rd16(heav + e + 4) != n || !same(heav + e + HF_HEAV_ENTRY_SIZE, data, n))
                        already = 0;
                }
    if (already)
        return HF_HEAV_ALREADY;
    if (end + HF_HEAV_BLOCK_SIZE + body > HF_HEAV_SIZE)
        return HF_EXTRAS_E_FULL;
    if (!valid) {
        wr32(heav, HF_HEAV_MAGIC);
        wr16(heav + 4, HF_HEAV_VERSION);
        heav[6] = (u8)slot;
        heav[7] = 0;
        wr32(heav + 8, 0);
        crc_begin(&c);
        crc_add(&c, heav, 12);
        wr32(heav + 12, crc_end(&c));
    }
    at = end + HF_HEAV_BLOCK_SIZE;
    for (row = 0; field_get(row, &f); row++)
        if (f.file == kind)
            for (i = 0; i < total(&f); i++)
                if (past(file, &f, f.first + i, IN_BETA)) {
                    n = entry_data(&c, file, &f, f.first + i, data);
                    heav[at] = (u8)(row + 1);
                    heav[at + 1] = 0;
                    wr16(heav + at + 2, f.first + i);
                    wr16(heav + at + 4, n);
                    wr16(heav + at + 6, 0);
                    copy(heav + at + HF_HEAV_ENTRY_SIZE, data, n);
                    zero(heav + at + HF_HEAV_ENTRY_SIZE + n, pad4(n) - n);
                    at += HF_HEAV_ENTRY_SIZE + pad4(n);
                }
    zero(heav + at, HF_HEAV_SIZE - at);
    wr16(heav + end, kind);
    wr16(heav + end + 2, count);
    wr32(heav + end + 4, body);
    copy(heav + end + 8, identity, HF_EXTRAS_IDENTITY_SIZE);
    wr32(heav + end + 16, kind == HF_EXTRAS_USER ? rd32(file + HF_EXTRAS_PLAY_TIME_AT) : 0);
    zero(heav + end + 20, 8);
    crc_begin(&c);
    crc_add(&c, heav + end, HF_HEAV_BLOCK_SIZE - 4);
    crc_add(&c, heav + end + HF_HEAV_BLOCK_SIZE, body);
    wr32(heav + end + HF_HEAV_BLOCK_SIZE - 4, crc_end(&c));
    return HF_HEAV_APPENDED;
}

int hf_heav_without(const uint8_t *heav, uint32_t heav_size, const uint8_t *identities, uint32_t count, uint32_t slot,
                    uint8_t *out)
{
    struct crc c;
    u32 end, at, put = HF_HEAV_HEADER_SIZE, kept = 0, k, e;
    if (heav == 0 || out == 0 || (count != 0 && identities == 0) || slot > 255 ||
        overlap(heav, heav_size, out, HF_HEAV_SIZE))
        return HF_EXTRAS_E_ARG;
    if (heav_size != HF_HEAV_SIZE)
        return HF_EXTRAS_E_SIZE;
    crc_table(&c);
    zero(out, HF_HEAV_SIZE);
    if (!header_valid(&c, heav, slot))
        return 0;
    end = walk_end(&c, heav, 0);
    for (at = HF_HEAV_HEADER_SIZE; at < end; at = block_end(heav, at)) {
        u32 size = rd32(heav + at + 4);
        for (k = 0; k < count && !same(heav + at + 8, identities + k * HF_EXTRAS_IDENTITY_SIZE,
                                       HF_EXTRAS_IDENTITY_SIZE); k++)
            ;
        if (k < count)
            continue;
        /* made again as heav.py's _block: the reserved bytes, the entries' and their padding zero, the CRC anew */
        copy(out + put, heav + at, HF_HEAV_BLOCK_SIZE + size);
        zero(out + put + 20, 8);
        for (e = put + HF_HEAV_BLOCK_SIZE; e < put + HF_HEAV_BLOCK_SIZE + size; e = next_entry(out, e)) {
            u32 n = rd16(out + e + 4);
            out[e + 1] = 0;
            wr16(out + e + 6, 0);
            zero(out + e + HF_HEAV_ENTRY_SIZE + n, pad4(n) - n);
        }
        crc_begin(&c);
        crc_add(&c, out + put, HF_HEAV_BLOCK_SIZE - 4);
        crc_add(&c, out + put + HF_HEAV_BLOCK_SIZE, size);
        wr32(out + put + HF_HEAV_BLOCK_SIZE - 4, crc_end(&c));
        put += HF_HEAV_BLOCK_SIZE + size;
        kept++;
    }
    if (kept == 0) {
        zero(out, HF_HEAV_SIZE);
        return 0;
    }
    wr32(out, HF_HEAV_MAGIC);
    wr16(out + 4, HF_HEAV_VERSION);
    out[6] = (u8)slot;
    out[7] = 0;
    wr32(out + 8, 0);
    crc_begin(&c);
    crc_add(&c, out, 12);
    wr32(out + 12, crc_end(&c));
    return 1;
}

/* ---- join (Bring) ----------------------------------------------------------------------------------------------- */

struct join {
    u8 *file;
    const u8 *heav, *identity;
    u32 end, kind;
};

/* The newest entries of `field` (oldest block first, then in order) are those no later block replaces */
#define EACH_NEWEST(j, field, b, e) \
    for (b = HF_HEAV_HEADER_SIZE; b < (j)->end; b = block_end((j)->heav, b)) \
        if (block_of((j)->heav, b, (j)->kind, (j)->identity)) \
            for (e = b + HF_HEAV_BLOCK_SIZE; e < block_end((j)->heav, b); e = next_entry((j)->heav, e)) \
                if ((j)->heav[e] == (field) && \
                    !later_has((j)->heav, block_end((j)->heav, b), (j)->end, (j)->kind, (j)->identity, (field), \
                               rd16((j)->heav + e + 2)))

static int usable(const struct field *f, const u8 *heav, u32 e)
{
    u32 index = rd16(heav + e + 2);
    return index >= f->first && index < f->first + total(f) && rd16(heav + e + 4) == data_size(f);
}

static u32 shown(const u8 *file, u32 base, u32 step)
{
    u32 flags = rd32(file + HF_HEAV_BOX_SHOWN_AT);
    return base + ((flags & HF_HEAV_BOX_GROWN_A) ? step : 0u) + ((flags & HF_HEAV_BOX_GROWN_B) ? step : 0u);
}

/* The tester sometimes put raw overflow into hfheav. Only its own placeholder
 * and the slot, hunter and play time `played` of the image it was saved with can associate that row with this file.
 * A piece whose placeholder moved goes to the first free place. How many must wait: no place is free, or `before`
 * (the file as read) holds a piece like it. */
int hf_heav_tester(u8 *user, const u8 *before, const u8 *heav, u32 slot, u32 played)
{
    struct crc c;
    struct join state, *j = &state;
    struct field f;
    u32 row, b, e, i, slots = shown(user, HF_HEAV_FELYNE_SHOWN, HF_HEAV_FELYNE_STEP);
    int left = 0;
    crc_table(&c);
    if (!header_valid(&c,heav,slot)) return 0;
    j->file = user;
    j->identity = user+HF_EXTRAS_USER_IDENTITY_AT;
    j->kind = HF_EXTRAS_USER;
    j->heav = heav;
    j->end = walk_end(&c,heav,0);
    for (row = 0; field_get(row,&f); row++) {
        if (f.kind != HF_HEAV_FELYNE_BOX) continue;
        EACH_NEWEST(j,row+1,b,e) {
            const u8 *was = heav+e+HF_HEAV_ENTRY_SIZE;
            u8 *p;
            if (rd32(heav+b+16)!=played || !usable(&f,heav,e)) continue;
            p = user+place_of(&f,rd16(heav+e+2),0);
            if (p[0]!=was[0] || p[1] || rd16(p+2)!=HF_HEAV_DERRING) {
                if (same(p,was,4)) continue;
                for (i = 0; i < f.count; i++) {
                    const u8 *there = before+place_of(&f,f.first+i,0);
                    if (there[0]==was[0] && hf_extras_palico(there)==rd16(was+2)) break;
                }
                if (i < f.count) { left++; continue; }
                for (i = 0; i < slots && user[place_of(&f,f.first+i,0)] != HF_HEAV_FELYNE_FREE; i++)
                    ;
                if (i == slots) { left++; continue; }
                p = user+place_of(&f,f.first+i,0);
            }
            copy(p,was,4);
        }
    }
    return left;
}

/* The box and the Felyne box: each piece to its own slot when that slot holds it, its placeholder, or nothing; then
 * the others to the first empty shown slot. The pieces left over. */
static u32 place_pieces(const struct join *j, const struct field *f, u32 field, u32 size, u32 slots)
{
    u32 b, e, i, left = 0;
    int felyne = f->kind == HF_HEAV_FELYNE_BOX;
    u8 mark[HF_HEAV_REF];
    EACH_NEWEST(j, field, b, e) {
        const u8 *was = j->heav + e + HF_HEAV_ENTRY_SIZE;
        u8 *now;
        if (!usable(f, j->heav, e))
            continue;
        now = j->file + place_of(f, rd16(j->heav + e + 2), 0);
        if (felyne) {
            copy(mark, was, 4);
            mark[1] = 0;
            wr16(mark + 2, HF_HEAV_DERRING);
        } else {
            placeholder(was, mark);
        }
        if (same(now, was, size) || same(now, mark, size) || now[0] == (felyne ? HF_HEAV_FELYNE_FREE : 0u))
            copy(now, was, size);
    }
    EACH_NEWEST(j, field, b, e) {
        const u8 *was = j->heav + e + HF_HEAV_ENTRY_SIZE;
        const u8 *now;
        if (!usable(f, j->heav, e))
            continue;
        now = j->file + place_of(f, rd16(j->heav + e + 2), 0);
        if (same(now, was, size))
            continue;
        if (felyne && now[1]) {
            copy(mark, was, 4);
            raw_piece(mark, 0, 1);
            if (same(now, mark, 4))
                continue;
        }
        for (i = 0; i < slots; i++) {
            u8 *there = j->file + place_of(f, f->first + i, 0);
            if (there[0] == (felyne ? HF_HEAV_FELYNE_FREE : 0u)) {
                copy(there, was, size);
                break;
            }
        }
        if (i == slots)
            left++;
    }
    return left;
}

#ifdef HF_HEAV_NO_MAIN
#define guild_join(c, j, f, field) 0u
#else
/* The entry of a list's slot `slot` in the block at `block` (its offset, 0: none): the first that names it */
static u32 guild_entry(const struct join *j, const struct field *f, u32 field, u32 block, u32 slot)
{
    u32 e;
    for (e = block + HF_HEAV_BLOCK_SIZE; e < block_end(j->heav, block); e = next_entry(j->heav, e))
        if (j->heav[e] == field && usable(f, j->heav, e) && rd16(j->heav + e + 2) == f->first + slot)
            return e;
    return 0;
}

/* The hunter's newest block that holds any record of the list (its offset, 0: none): an export keeps a list whole in one
 * block (heav.py _one_export) */
static u32 guild_block(const struct join *j, const struct field *f, u32 field)
{
    u32 b, e, block = 0;
    for (b = HF_HEAV_HEADER_SIZE; b < j->end; b = block_end(j->heav, b))
        if (block_of(j->heav, b, j->kind, j->identity))
            for (e = b + HF_HEAV_BLOCK_SIZE; e < block_end(j->heav, b); e = next_entry(j->heav, e))
                if (j->heav[e] == field && usable(f, j->heav, e))
                    block = b;
    return block;
}

/* A list of Guild Quests with the records an export set apart in the hunter's newest block (heav.py _join_quests). While the list is as that
 * export left it (every entry's CRC is the list's) each record goes back to its own slot, the later ones one slot
 * down: the list as it was. Otherwise each goes to the first empty slot, unless the list holds that quest already.
 * The records left over. */
static u32 guild_join(struct crc *c, const struct join *j, const struct field *f, u32 field)
{
    u32 e, block = guild_block(j, f, field), slot, i, now, left = 0, part, at, stride;
    int exact = 1;
    if (block == 0)
        return 0;
    now = guild_crc(c, j->file, f);
    for (slot = 0; slot < f->count; slot++) {
        e = guild_entry(j, f, field, block, slot);
        if (e != 0 && rd32(j->heav + e + HF_HEAV_ENTRY_SIZE) != now)
            exact = 0;
    }
    for (slot = 0; slot < f->count; slot++) {
        const u8 *was;
        e = guild_entry(j, f, field, block, slot);
        if (e == 0)
            continue;
        was = j->heav + e + HF_HEAV_ENTRY_SIZE + 4;
        if (exact) {                /* the records from its slot on one slot down: the last one, empty, falls out */
            for (part = 0; quest_part(f, part, &at, &stride); part++)
                for (i = f->count * stride; i > (slot + 1u) * stride; i--)
                    j->file[at + i - 1u] = j->file[at + i - 1u - stride];
            quest_put(j->file, f, slot, was);
        } else if (!quest_place(j->file, f, was)) {
            left++;
        }
    }
    return left;
}
#endif

int hf_heav_join(uint8_t *file, uint32_t size, const uint8_t *heav, uint32_t heav_size)
{
    return hf_heav_join_after(file,size,heav,heav_size,0,0);
}

int hf_heav_join_after(uint8_t *file, uint32_t size, const uint8_t *heav, uint32_t heav_size, int imported, int *pieces)
{
    struct crc c;
    struct field f, box;
    struct join j;
    u32 crcs[BOOK_CARDS];
    u8 identity[HF_EXTRAS_IDENTITY_SIZE], mark[HF_HEAV_REF], record[8];
    u32 kind = kind_of(size), row, b, e, n, card;
    int left = 0, quests = 0;
    if (file == 0 || (heav != 0 && overlap(file, size, heav, heav_size)))
        return HF_EXTRAS_E_ARG;
    if (kind == 0)
        return HF_EXTRAS_E_SIZE;
    if (heav == 0)
        return 0;
    if (heav_size != HF_HEAV_SIZE)
        return HF_EXTRAS_E_SIZE;
    crc_table(&c);
    if (!header_valid(&c, heav, ANY_SLOT))
        return 0;
    identity_of(file, kind, identity);
    j.file = file;
    j.heav = heav;
    j.identity = identity;
    j.kind = kind;
    j.end = walk_end(&c, heav, 0);
    if (kind == HF_EXTRAS_CARD)
        for (card = 0; card < BOOK_CARDS; card++)
            crcs[card] = book_crc(&c, file, card);
    field_get(0, &box);
    for (row = 0; field_get(row, &f); row++) {
        u32 field = row + 1;
        if (f.file != kind)
            continue;
        if (imported && (f.kind == HF_HEAV_FELYNE_BOX || f.kind == HF_HEAV_FELYNE_WORN))
            continue;
        if (f.kind == HF_HEAV_REFS && f.rule == HF_HEAV_BOX) {
            left += (int)place_pieces(&j, &f, field, HF_HEAV_REF, shown(file, HF_HEAV_BOX_SHOWN, HF_HEAV_BOX_STEP));
        } else if (f.kind == HF_HEAV_FELYNE_BOX) {
            left += (int)place_pieces(&j, &f, field, 4, shown(file, HF_HEAV_FELYNE_SHOWN, HF_HEAV_FELYNE_STEP));
        } else if (f.kind == HF_HEAV_MARKS || f.kind == HF_HEAV_FELYNE_MARKS || f.kind == HF_HEAV_QUEST_WORD ||
                   IS_MAIN(&f, HF_HEAV_LEARNED)) {
            u32 bytes = data_size(&f);
            for (b = HF_HEAV_HEADER_SIZE; b < j.end; b = block_end(heav, b))
                if (block_of(heav, b, kind, identity))
                    for (e = b + HF_HEAV_BLOCK_SIZE; e < block_end(heav, b); e = next_entry(heav, e))
                        if (heav[e] == field && usable(&f, heav, e)) {
                            u8 *to = file + place_of(&f, rd16(heav + e + 2), 0);
                            for (n = 0; n < bytes; n++)
                                to[n] |= heav[e + HF_HEAV_ENTRY_SIZE + n];
                        }
        } else if (GUILDS(f.kind)) {
            quests += (int)guild_join(&c, &j, &f, field);
        } else {
            EACH_NEWEST(&j, field, b, e) {
                const u8 *was = heav + e + HF_HEAV_ENTRY_SIZE;
                u32 index = rd16(heav + e + 2), at;
                if (!usable(&f, heav, e))
                    continue;
                at = place_of(&f, index, &card);
                if (f.rule == HF_HEAV_BOOK) {
                    if (rd32(was) == crcs[card])
                        copy(file + at, was + 4, data_size(&f) - 4);
                } else if (f.kind == HF_HEAV_REFS && f.rule == HF_HEAV_WORN) {
                    u32 slot = rd16(file + HF_HEAV_WORN_INDICES + 2u * (index - f.first));
                    placeholder(was, mark);
                    if (same(file + at, mark, HF_HEAV_REF) && slot < box.count &&
                        same(file + place_of(&box, box.first + slot, 0), was, HF_HEAV_REF))
                        copy(file + at, was, HF_HEAV_REF);
                } else if (f.kind == HF_HEAV_REFS) {
                    placeholder(was, mark);
                    if (same(file + at, mark, HF_HEAV_REF))
                        copy(file + at, was, HF_HEAV_REF);
                } else if (f.kind == HF_HEAV_LOG) {
                    if (log_is_clean_of(file + at, was))
                        copy(file + at, was, HF_HEAV_LOG_SIZE);
                } else if (f.kind == HF_HEAV_FELYNE_WORN) {
                    if (fingerprint(&c, file + at - HF_HEAV_GROUP_AT) == rd32(was + HF_HEAV_GROUP_SIZE) &&
                        group_is_clean_of(file + at, was))
                        for (n = 0; n < HF_HEAV_GROUP_SIZE; n += 4)
                            if (!(f.file == HF_EXTRAS_USER && in_the_stash(file, index << 2 | n >> 2)))
                                copy(file + at + n, was + n, 4);
                } else if (f.kind == HF_HEAV_RECORDS) {
                    record_get(file, &f, index, record);
                    if (!any(record, 8))
                        record_put(file, &f, index, was);
                } else if (f.kind == HF_HEAV_TAIL) {
                    if (!tail_past(file + at))
                        copy(file + at, was, HF_HEAV_TAIL_SIZE);
                } else if (f.kind == HF_HEAV_REGION) {
                    for (n = 0; n < HF_HEAV_REGION_BYTES; n++)
                        file[at + n] |= was[n];
                } else if (f.kind == HF_HEAV_EXPEDITION) {
                    crc_begin(&c);              /* only while the record is the one the export left (no quest since) */
                    crc_add(&c, file + at, EVERWOOD_RECORD_SIZE);
                    if (crc_end(&c) == rd32(was))
                        copy(file + at, was + 4, EVERWOOD_RECORD_SIZE);
                } else if (IS_MAIN(&f, HF_HEAV_ORDER)) {
                    if (order_is_clean_of(file + at, was))  /* the order the export left (no row moved since) */
                        copy(file + at, was, HF_HEAV_COMBO_PLACES);
                }
            }
        }
    }
    if (pieces)
        *pieces = left;
    return left + quests;
}

#ifndef HF_HEAV_NO_MAIN
/* ---- the Guild Quests that wait (heav.py pending, put_pending, wait_file) ------------------------------------------ */

uint32_t hf_heav_source(uint32_t value, const uint8_t *part, uint32_t size)
{
    struct crc c;
    crc_table(&c);
    c.value = ~value;
    crc_add(&c, part, part == 0 ? 0 : size);
    return crc_end(&c);
}

/* 1 when one of the entries of `list` from `from` to `end` is of the quest `record` */
static int listed(const u8 *list, u32 from, u32 end, const u8 *record)
{
    u32 e;
    for (e = from; e < end; e = next_entry(list, e))
        if (guild_quest_same(list + e + HF_HEAV_ENTRY_SIZE + 4u, record))
            return 1;
    return 0;
}

static u32 list_add(u8 *out, u32 at, const u8 *entry, u32 apart)
{
    copy(out + at, entry, HF_HEAV_ENTRY_SIZE + pad4(rd16(entry + 4)));
    out[at + 1] = (u8)apart;
    wr16(out + at + 6, 0);
    return next_entry(out, at);
}

int hf_heav_pending(const uint8_t *file, uint32_t kind, const uint8_t *heav, const uint8_t *wait, const uint8_t *identity,
                    uint32_t source, uint8_t *out, uint32_t out_size)
{
    struct crc c;
    struct field f;
    struct join j;
    u32 row, slot, i, b, e, end = 0, wait_end = 0, from;
    if (out == 0 || identity == 0 || out_size < 2u * HF_HEAV_SIZE)      /* both files' entries, whatever they are */
        return HF_EXTRAS_E_ARG;
    crc_table(&c);
    j.file = 0;
    j.heav = heav;
    j.identity = identity;
    j.kind = kind;
    j.end = heav != 0 && header_valid(&c, heav, ANY_SLOT) ? walk_end(&c, heav, 0) : 0;
    if (wait != 0 && header_valid(&c, wait, ANY_SLOT))
        wait_end = walk_end(&c, wait, 0);
    for (row = 0; field_get(row, &f); row++) {
        u32 field = row + 1;
        if (f.file != kind || !GUILDS(f.kind))
            continue;
        from = end;
        b = guild_block(&j, &f, field);
        for (slot = 0; b != 0 && slot < f.count; slot++) {
            if ((e = guild_entry(&j, &f, field, b, slot)) == 0)
                continue;
            for (i = 0; file != 0 && i < f.count; i++)
                if (quest_there(file, &f, i, heav + e + HF_HEAV_ENTRY_SIZE + 4u))
                    break;
            if (file == 0 || i == f.count)
                end = list_add(out, end, heav + e, 1);
        }
        for (b = HF_HEAV_HEADER_SIZE; b < wait_end; b = block_end(wait, b))
            if (block_of(wait, b, kind, identity))
                for (e = b + HF_HEAV_BLOCK_SIZE; e < block_end(wait, b); e = next_entry(wait, e)) {
                    const u8 *data = wait + e + HF_HEAV_ENTRY_SIZE;
                    if (wait[e] == field && rd16(wait + e + 4) == data_size(&f) &&
                        (rd32(data) == 0 || rd32(data) == source) && !listed(out, from, end, data + 4))
                        end = list_add(out, end, wait + e, 0);
                }
    }
    return (int)end;
}

uint8_t *hf_heav_pending_next(uint8_t *list, uint32_t size, uint32_t *at, uint32_t *field)
{
    u8 *entry = list + *at;
    if (*at >= size)
        return 0;
    *at = next_entry(list, *at);
    if (field != 0)
        *field = entry[0];
    return entry;
}

void hf_heav_put_pending(uint8_t *file, uint8_t *list, uint32_t size)
{
    struct field f;
    u32 at = 0, field;
    u8 *entry;
    while ((entry = hf_heav_pending_next(list, size, &at, &field)) != 0)
        if (field_get(field - 1u, &f) && quest_place(file, &f, entry + HF_HEAV_ENTRY_SIZE + 4u))
            entry[1] |= HF_HEAV_PLACED;
}

int hf_heav_wait_begin(const uint8_t *old, uint32_t slot, const uint8_t *identity, uint8_t *out)
{
    struct crc c;
    if (old != 0 && hf_heav_without(old, HF_HEAV_SIZE, identity, 1, slot, out) == 1)
        return 1;
    crc_table(&c);
    zero(out, HF_HEAV_SIZE);
    wr32(out, HF_HEAV_MAGIC);
    wr16(out + 4, HF_HEAV_VERSION);
    out[6] = (u8)slot;
    crc_begin(&c);
    crc_add(&c, out, 12);
    wr32(out + 12, crc_end(&c));
    return 0;
}

int hf_heav_wait_add(uint8_t *out, uint32_t kind, const uint8_t *identity, uint8_t *list, uint32_t size, uint32_t source,
                     uint32_t *waits)
{
    struct crc c;
    u32 at = 0, block, to, count = 0;
    u8 *entry;
    crc_table(&c);
    block = walk_end(&c, out, 0);
    to = block + HF_HEAV_BLOCK_SIZE;
    while ((entry = hf_heav_pending_next(list, size, &at, 0)) != 0) {
        u32 placed = entry[1] & HF_HEAV_PLACED, room = HF_HEAV_ENTRY_SIZE + pad4(rd16(entry + 4));
        *waits += placed == 0;
        if (placed != 0 && (entry[1] & HF_HEAV_APART) != 0)
            continue;                           /* the export's sidecar holds it: brought again, it is found there */
        if (to + room > HF_HEAV_SIZE)
            return HF_EXTRAS_E_FULL;
        copy(out + to, entry, room);
        out[to + 1] = 0;
        wr32(out + to + HF_HEAV_ENTRY_SIZE, placed != 0 ? source : 0);
        to += room;
        count++;
    }
    if (count == 0)
        return 0;
    wr16(out + block, kind);
    wr16(out + block + 2, count);
    wr32(out + block + 4, to - block - HF_HEAV_BLOCK_SIZE);
    copy(out + block + 8, identity, HF_EXTRAS_IDENTITY_SIZE);
    crc_begin(&c);
    crc_add(&c, out + block, HF_HEAV_BLOCK_SIZE - 4);
    crc_add(&c, out + block + HF_HEAV_BLOCK_SIZE, to - block - HF_HEAV_BLOCK_SIZE);
    wr32(out + block + HF_HEAV_BLOCK_SIZE - 4, crc_end(&c));
    return 1;
}
#endif
