/* The Palicos' gear a copy of the game without the mod lacks, on its way to other consoles
(core/equipment/new_gear/felyne_wire.py). Nothing in the game bounds a Palico
 * piece's id nor asks whether its model is there: a console that lacks the piece asks for a file that does not exist and
 * waits for it for ever before the camp (B1035).
 *
 * Changes, through the stubs (felyne_wire.s) and the patcher:
 *   FUN_00bb4a44 (the transport's send)       use a retail counterpart or an event piece for exclusive gear, and
 *                                             Derring for missing ports. Spare bits preserve extended ids.
 *   FUN_002497d4 (the session's receiver)     a hall message with them gets the real pieces back before the game reads
 *                                             it. A missing import uses the same substitute here.
 *   FUN_0065dcc8 (the StreetPass message)     its copy of the own Guild Card goes to a retail peer of the same game
 * A message without such a piece keeps every byte. The first two enter through ../exclusives/online.c, which is in this
 * block and turns the ids for a member who plays the other game.
 *
 * The bytes used: no code of the game reads them but to copy a whole block. A piece takes six
 * bits there: 0 none, n below WIRE_LACKED the n-th id past the game's count, WIRE_LACKED + n the n-th of its kind's list.
 */
#include "../exclusives/online.h"
#include "felyne_wire.h"

GAME void mt_memcpy(void *to, const void *from, u32 size);                                /* FUN_0010ed68 */

#define BITS 6
#define PIECES 5

struct carrier {
    u16 piece[PIECES];                      /* where the ids are: weapon, body, head, the second Palico's body, head */
    u16 spare[4];                           /* the bytes that take the real ones, the low bits first */
    u8 pieces, spares;
};
static const struct carrier carriers[] = {
    {{0x1BE, 0x1C2, 0x1C6}, {0x1BD, 0x1C1, 0x1C5}, 3, 3},                               /* KIND_INFO */
    {{0x2C, 0x2D, 0x2E}, {4, 5, 6}, 3, 3},                                              /* KIND_FELYNE */
    {{CARD_AT + 0x10C2, CARD_AT + 0x1107, CARD_AT + 0x1106, CARD_AT + 0x1151, CARD_AT + 0x1150}, {0, 5, 6, 7}, 5, 4},
};
#define INFO_CARRIER (carriers + 0)
#define GEAR_CARRIER (carriers + 1)
#define CARD_CARRIER (carriers + 2)

/* What a hall message of `kind` carries: 0 for one with no Palico. */
static __attribute__((noinline)) const struct carrier *carrier_of(const u8 *message, u32 kind)
{
    if (kind == KIND_INFO)
        return INFO_CARRIER;
    if (kind == KIND_FELYNE)
        return GEAR_CARRIER;
    return kind == KIND_CARD && (message[4] == 0 || message[4] == 3) ? CARD_CARRIER : 0;
}

static u8 *piece_at(u8 *message, const struct carrier *in, u32 n)
{
    u32 at = in->piece[n];

    return message + (in == CARD_CARRIER ? SAVE_CARD_AT(at) : at);
}

static u32 kind_of(u32 n)
{
    return n < WIRE_KINDS ? n : n - (WIRE_KINDS - 1);
}

static u32 piece_of(u32 kind, u32 bits)
{
    const struct felyne_wire_table *t = &felyne_wire_table;

    if (bits < WIRE_LACKED)
        return t->count[kind] + bits - 1;
    bits += t->lacked_at[kind] - WIRE_LACKED;
    return bits < t->lacked_at[kind + 1] ? t->lacked[bits] : WIRE_STARTER;
}

/* A known retail peer gets only a named piece. Before identification, cover
 * missing records on either side while keeping the real number in the spare bits. */
static u32 counterpart(u32 part, u32 id, u32 mode)
{
    u32 k, other = exclusives_online_pair(PALICO + part, id);

    if (mode == CAT_SWAP || other < id)
        return other;
    for (k = 0; id && k < PLAIN_CATS; k++) {
        const u8 *row = exclusives_online_plain.palico[k];

        if (row[1] == id && (row[0] & 3) == part &&
            (mode == CAT_UNKNOWN || (row[0] >> 2) == (mode == CAT_RETAIL_U)))
            return row[2];
    }
    return id;
}

static u32 pairs(u8 *message, const struct carrier *in, u32 mode)
{
    u32 n;

    for (n = 0; in && n < in->pieces; n++) {
        u8 *id = piece_at(message, in, n);
        u32 other = counterpart(kind_of(n), *id, mode == CAT_CHECK ? CAT_UNKNOWN : mode);

        if (mode == CAT_CHECK) {
            if (other != *id)
                return 1;
        } else {
            *id = (u8)other;
        }
    }
    return 0;
}

u32 felyne_wire_pairs(u8 *message, u32 kind, u32 mode)
{
    return pairs(message, carrier_of(message, kind), mode);
}

/* Save the six bits for each extended id and, with listed, each missing MH4U model.
 * An unidentified guest gets a named substitute where possible, even before the first card. */
static __attribute__((noinline)) u32 dress_plain(u8 *message, const struct carrier *in, const u8 *bound, u32 listed)
{
    const struct felyne_wire_table *t = &felyne_wire_table;
    u32 n, k, taken = 0;

    for (n = 0; n < in->pieces; n++) {
        u8 *id = piece_at(message, in, n);
        u32 kind = kind_of(n), bits = 0;
        u32 shown = listed == CAT_UNKNOWN ? counterpart(kind, *id, CAT_UNKNOWN) : *id;

        if (*id >= bound[kind])
            bits = *id - t->count[kind] + 1;
        else if (listed)
            for (k = t->lacked_at[kind]; k < t->lacked_at[kind + 1]; k++)
                if (t->lacked[k] == *id)
                    bits = WIRE_LACKED + k - t->lacked_at[kind];
        taken |= bits << (BITS * n);
        *id = bits && shown == *id ? WIRE_STARTER : (u8)shown;
    }
    return taken;
}

/* On the way out, to this game (`to_other` 0) or the other: no piece that a plain copy of it lacks. A message may pass
 * more than once (the hall's card goes to one member after another): the second time it has nothing to take and keeps
 * the bytes of the first. */
void felyne_wire_take(u8 *message, u32 to_other)
{
    const struct carrier *in = carrier_of(message, message[3]);
    u32 listed = to_other == CAT_UNKNOWN ? CAT_UNKNOWN : (save_layout.card == 0) != to_other;
    u32 n, taken = in ? dress_plain(message, in, felyne_wire_table.count, listed) : 0;

    for (n = 0; taken && n < in->spares; n++)
        message[in->spare[n]] = (u8)(taken >> (8 * n));
}

/* On the way in: the real pieces again, in the ids of whoever sent it. */
void felyne_wire_put_back(u8 *message)
{
    const struct carrier *in = carrier_of(message, message[3]);
    u32 n, bits = 0;

    if (!in)
        return;
    for (n = 0; n < in->spares; n++) {
        bits |= (u32)message[in->spare[n]] << (8 * n);
        message[in->spare[n]] = 0;
    }
    for (n = 0; n < in->pieces; n++, bits >>= BITS) {
        u8 *id = piece_at(message, in, n);
        u32 mine = bits & ((1u << BITS) - 1);

        if (mine) {
            u32 real = piece_of(kind_of(n), mine);

            if (*id == WIRE_STARTER || *id == counterpart(kind_of(n), real, CAT_UNKNOWN))
                *id = (u8)real;
        }
    }
}

/* Resolve imports before checking this build's upper bound. */
void felyne_wire_known(u8 *message, u32 kind)
{
    const struct carrier *in = carrier_of(message, kind);

    if (in) {
        if (!exclusives_online_plain.build)
            felyne_wire_pairs(message, kind, save_layout.card ? CAT_RETAIL_G : CAT_RETAIL_U);
        dress_plain(message, in, felyne_wire_table.limit, 0);
    }
}

/* In the place of FUN_0065dcc8's copy of the own Guild Card. */
ARM void felyne_wire_street_card(u8 *to, const u8 *from, u32 size)
{
    mt_memcpy(to, from, size);
    exclusives_online_street(to);
    pairs(to - CARD_AT, CARD_CARRIER, save_layout.card ? CAT_RETAIL_G : CAT_RETAIL_U);
    dress_plain(to - CARD_AT, CARD_CARRIER, felyne_wire_table.count, save_layout.card == 0);
    COMES_BACK;
}
