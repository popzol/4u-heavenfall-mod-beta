/* A hall with both games, MH4U and MH4G: each member gets our gear in the ids of
 * his game, and we read his in ours. Linked into the block of ../new_gear/felyne_wire.c, whose two stubs enter here.
 *
 * Only an emulator's room holds both games. A console with the mod says which it is in every message with gear, the first
 * included (online.h, SAYS_). A plain one's is told by the Guild Card that follows the join: MH4G keeps the hunter's id
 * CARD_GAP bytes earlier than MH4U, and the member's info has the same id. That card turns his record to our ids;
 * online_town.c dresses his hunter again and has our gear and our post sent again. From then on:
 *
 *   out   a member's info, a change of gear and one of the Palico's (kinds 1, 7 and 8) go to him in his ids, and say so.
 *         A Guild Card goes in his game's layout too, a line of the chat in lines of the length his game reads, a posted
 *         quest with its tickets in his ids, Layered Gear's looks with the models in his numbers. A message to all goes
 *         one by one while such a member is here, so that everyone gets his own. A console that lacks a piece the hunter
 *         wears, of either game, gets online_plain.c's form of his gear.
 *   in    a message of his that does not say its ids are ours, a plain game's or an older build's, is turned to them; a
 *         Guild Card in his layout to ours; a line of his chat (exclusives_online_chat, in the place of FUN_00242960) to
 *         ours.
 *
 * With no such member every message leaves as it came, but for the byte that says who we are. MH4U has no file for some of
 * MH4G's models and would wait for them for ever, so until a member's game is known MH4G sends him the forms that MH4U
 * can show; online_town.c sends him the real ones when his card says he plays MH4G too. */
#include "online.h"
#include "../../gameplay/caravan_hall/board_record.h"

#define TYPE_LOOKS 0x4C                     /* Layered Gear's message (../layered/layered_online.c): */
#define LOOKS_FLAGS 12
#define LOOKS_ASK 4                         /* "please send yours" */
#define LOOKS_MODELS 14                     /* the five of armor (u16), then a weapon's of each class */
#define LOOKS_CHECK 43                      /* makes the bytes from [2] to it add up to 0 */
#define LOOK_PARTS 5
#define LOOK_CLASSES 14
#define TO_ALL 0x80                         /* the transport's receiver of a message for every member */
#define ALL_REFS 0x3F                       /* a bit for the weapon and one for each of the five armor slots */
/* A Guild Card: the seven references, the greeting (27 letters on MH4G, 63 on MH4U), then the hunter's gender and the
 * rest, CARD_GAP bytes earlier on MH4G. What follows the last field is the mod's, at the same place in both games */
#define CARD_REFS 0x30
#define CARD_REST 0x17A                     /* on MH4U */
#define CARD_END 0x1172
#define CARD_GAP 0x48
#define CARD_LOOKS 0x11D0                   /* Layered Gear's (../layered/layered_card.c): "HL", */
#define CARD_LOOKS_MODELS (CARD_LOOKS + 6)  /* as in its message, */
#define CARD_LOOKS_CHECK (CARD_LOOKS + 0x2F)        /* and its check */
#define INFO_ID 0x187                       /* in the info: the hunter's id */
#define ID_SIZE 8
#define THEIR_CARD_ID (0x18C + 0x144 - CARD_ID)     /* where the other game's card has it: CARD_ID is one of the two */

/* A line of the chat: the names, then the text: 27 letters on MH4U, 16 on MH4G, whose game loses a line with no zero */
#define CHAT_TEXT 0x28
#define CHAT_LONG 27
#define CHAT_SHORT 16
#define ON_MH4U (save_layout.card == 0)

#define FILE_LOOT 0x1C                      /* in a quest file: its loot tables A, B and C, or 0: */
#define LOOT_TABLES 3
#define LOOT_ROW 8                          /* [0] 0xFFFF ends them, + 4 the row's list: */
#define LOOT_ITEM 6                         /* [0] the chance, 0xFFFF ends it, + 2 the item, + 4 how many */
#define DONE 0x8000                         /* no item has it: a list two rows share is turned once */

/* The pieces whose id the games do not share (online.py pieces_table), 0-ended:
 * type | genders << 5 (bit 0 male, bit 1 female) | SWAP | the id here << 8 | the id there << 20 */
extern const u32 exclusives_online_pieces[];
#define SWAP 0x80                           /* and the id there is here the one here is there */
extern const u16 exclusives_online_items[][2];      /* the items whose id the games swap, 0-ended */
/* The looks that a build of each game has under another number (online.py looks_table), 0-ended: the number here | the
 * number there << 10 | the parts of armor (a bit each) or the weapon's class << 20 | LOOK_ */
extern const u32 exclusives_online_looks[];
#define LOOK_WEAPON (1u << 25)
#define LOOK_COMES (1u << 26)               /* one has two numbers for it: this is only for what comes, */
#define LOOK_GOES (1u << 27)                /* or for what goes */

GAME ARM void felyne_wire_plain(void *net, const void *message, u32 size, u32 to, u32 flags, u32 channel);  /* unhooked */
GAME ARM void exclusives_online_file_line(u8 *session, u32 type, const void *line);        /* FUN_00242960, unhooked */
GAME ARM u32 net_destination_includes(void *net, u32 slot, u32 to);    /* is what goes to `to` for this slot, ours too */

#define OWN (*(const u32 *)(session_control + OWN_SLOT))

/* Who we are, in [0] of what we say. */
static u32 who(void)
{
    return SAYS_GAME | (ON_MH4U ? 0 : SAYS_MH4G) | (exclusives_online_plain.build ? SAYS_PIECES : 0);
}

/* The members here but us: a bit each. */
static u32 present(void)
{
    u32 slot, bits = 0;

    for (slot = 0; slot < MEMBERS; slot++)
        if (slot != OWN && session_control[slot * MEMBER_SIZE + MEMBER_PRESENT])
            bits |= 1u << slot;
    return bits;
}

/* Does the member of this slot play the other game? Ours can keep the bit of who had it before. */
static u32 of_other(u32 slot)
{
    return slot != OWN && exclusives_online.others >> slot & 1;
}

static u32 piece_in(u32 type, u32 id, u32 gender, u32 home)
{
    const u32 *at;
    u32 row;

    for (at = exclusives_online_pieces; (row = *at) != 0; at++) {
        u32 ours = row << 12 >> 20, theirs = row >> 20;

        if ((row & 31) != type || !(row >> (5 + gender) & 1))
            continue;
        if (id == (home ? theirs : ours))
            return home ? ours : theirs;
        if (row & SWAP && id == (home ? ours : theirs))
            return home ? theirs : ours;
    }
    return id;
}

/* For a reciprocal pair turning either way exchanges the two pieces. */
u32 exclusives_online_pair(u32 type, u32 id)
{
    return piece_in(type, id, 0, 0);
}

static void turn_refs(u8 *ref, u32 gender, u32 home, u32 slots)
{
    for (; slots; slots >>= 1, ref += REF_SIZE)
        if (slots & 1)
            *(u16 *)(ref + 2) = piece_in(ref[0], *(u16 *)(ref + 2), gender, home);
}

static u8 *refs_of(const u8 *message, u32 kind)
{
    return (u8 *)message + (kind == KIND_GEAR ? GEAR_REFS : kind == KIND_CARD ? CARD_AT + CARD_REFS :
                            INFO_AT + INFO_REFS);
}

/* Same-game references for a reader without imports. A paired import has to
 * go back to its retail number, while a native piece keeps its number. */
static void retail_refs(u8 *refs, u32 gender, u32 card)
{
    u32 pairs = exclusives_online_substitute(refs, ON_MH4U, gender, card, 0);

    turn_refs(refs, gender, 0, pairs);
}

void exclusives_online_street(u8 *page)
{
    retail_refs(page + CARD_REFS, page[SAVE_CARD_AT(CARD_REST)] & 1, 1);
}

/* ----- Layered Gear's looks ----- */

static u32 look_in(u32 place, u32 number, u32 home)
{
    const u32 *at;
    u32 row;

    for (at = exclusives_online_looks; (row = *at) != 0; at++) {
        u32 ours = row & 0x3FF, theirs = row >> 10 & 0x3FF;

        if (row & (home ? LOOK_GOES : LOOK_COMES) || number != (home ? theirs : ours))
            continue;
        if (place < LOOK_PARTS ? !(row & LOOK_WEAPON) && row >> (20 + place) & 1
                               : row & LOOK_WEAPON && (row >> 20 & 31) == place - LOOK_PARTS)
            return home ? ours : theirs;
    }
    return number;
}

/* The models at `at` turned to our numbers (`home`) or to the other game's; `check` keeps the sum of the bytes. */
static __attribute__((noinline)) void turn_looks(u8 *at, u8 *check, u32 home)
{
    u32 n, number;

    for (n = 0; n < LOOK_PARTS + LOOK_CLASSES; n++) {
        u32 size = n < LOOK_PARTS ? 2 : 1, high = size - 1;

        number = look_in(n, at[0] | (high ? at[1] << 8 : 0), home);
        *check += at[0] - (u8)number;
        at[0] = (u8)number;
        if (high) {
            *check += at[1] - (u8)(number >> 8);
            at[1] = (u8)(number >> 8);
        }
        at += size;
    }
}

/* A looks message before layered_online.c files it: that of a member of the other game who did not turn it, an older
 * build's or one sent before he knew our game. */
ARM void exclusives_online_looks_come(u8 *message)
{
    if (exclusives_online.others >> (message[1] & 31) & 1 && !(message[0] & SAYS_TURNED))
        turn_looks(message + LOOKS_MODELS, message + LOOKS_CHECK, 1);
    COMES_BACK;
}

/* ----- Guild Cards ----- */

/* A card between the two layouts: to ours (`home`) or to the other game's. A long greeting loses its end on MH4G. */
static void lay_out(u8 *card, u32 home)
{
    u8 *rest = card + CARD_REST;
    u32 n;

    if (ON_MH4U == home) {                                  /* from MH4G's to MH4U's */
        for (n = CARD_END - CARD_REST; n-- > 0;)
            rest[n] = rest[(int)n - CARD_GAP];
        for (n = 0; n < CARD_GAP; n++)
            rest[(int)n - CARD_GAP] = 0;
    } else {
        for (n = 0; n < CARD_END - CARD_REST; n++)
            rest[(int)n - CARD_GAP] = rest[n];
        for (; n < CARD_END - CARD_REST + CARD_GAP; n++)
            rest[(int)n - CARD_GAP] = 0;
        rest[-CARD_GAP - 1] = rest[-CARD_GAP - 2] = 0;
    }
}

static u32 is_card(const u8 *message)
{
    return message[3] == KIND_CARD && (message[4] == 0 || message[4] == 3);
}

/* Whether a member's card has his id where the cards of a game have it, at `id`. */
static u32 card_has_id(const u8 *info, const u8 *id)
{
    u32 n, differ = 0;

    for (n = 0; n < ID_SIZE; n++)
        differ |= info[INFO_ID + n] ^ id[n];
    return !differ;
}

/* Every gear message, including both Palicos on a card. Incoming gear from the other game
 * (to == MEMBERS) is translated before substitution. Outgoing gear is translated afterwards,
 * so the skill and weapon routines always work in local ids. */
static void turn(u8 *message, u32 kind, u32 to)
{
    u32 home = to == MEMBERS, card = kind == KIND_CARD;
    u32 bit = home ? 0 : 1u << to;
    u32 other = !!(exclusives_online.others & bit);
    u32 plain = home ? !exclusives_online_plain.build : !(exclusives_online.pieces & bit);
    u32 unsure = !home && !(exclusives_online.known & bit);
    u32 translate = other || (unsure && !ON_MH4U);
    u32 target_u = ON_MH4U ^ translate;
    u8 *page = message + CARD_AT;

    if (!home)
        felyne_wire_put_back(message);       /* sent to one of ours before */
    if (kind != KIND_FELYNE) {
        u8 *refs = refs_of(message, kind);
        u32 gender = (card ? page[SAVE_CARD_AT(CARD_REST)] : message[INFO_AT]) & 1;
        u32 slots = translate ? ALL_REFS : 0;

        if (home)
            turn_refs(refs, gender, 1, ALL_REFS);
        /* A shared retail id needs the opposite translation of an ordinary slot. */
        if (plain)
            slots ^= exclusives_online_substitute(refs, target_u, gender, card, unsure);
        turn_refs(refs, gender, 0, slots);
    }
    if (plain && !unsure)
        felyne_wire_pairs(message, kind, target_u ? CAT_RETAIL_U : CAT_RETAIL_G);
    else if (home || other)
        felyne_wire_pairs(message, kind, CAT_SWAP);
    if (card && (home || other) && page[CARD_LOOKS] == 'H' && page[CARD_LOOKS + 1] == 'L')
        turn_looks(page + CARD_LOOKS_MODELS, page + CARD_LOOKS_CHECK, home);
    if (home)
        return;

    if (unsure)
        exclusives_online.unsure |= bit;
    felyne_wire_take(message, unsure ? CAT_UNKNOWN : translate);
    if (!card)
        message[0] = (u8)(who() | (other ? SAYS_TURNED : 0));
    else if (other)
        lay_out(page, 0);
}

static __attribute__((noinline)) void send_card(void *net, const u8 *message, u32 to, u32 flags)
{
    u8 theirs[CARD_AT + CARD_SIZE] __attribute__((aligned(4)));

    mt_memcpy_any(theirs, message, sizeof theirs);
    turn(theirs, KIND_CARD, to);
    felyne_wire_plain(net, theirs, sizeof theirs, to, flags, CHANNEL);
}

/* ----- the chat ----- */

/* A line's names and its letters from `at` on, as many as a line of `room` letters holds with its zero, to `part`: up to
 * the last space when more follow. Where the next part starts, 0 for none. */
static __attribute__((noinline)) u32 line_part(u8 *part, const u8 *line, u32 at, u32 room)
{
    const u16 *text = (const u16 *)(line + CHAT_TEXT);
    u16 *to = (u16 *)(part + CHAT_TEXT);
    u32 n, end = CHAT_LONG + CHAT_SHORT - room;             /* a line of the game that sent it */

    for (n = 0; n < CHAT_TEXT; n++)
        part[n] = line[n];
    for (n = 0; n < room - 1 && at < end && text[at]; n++)
        to[n] = text[at++];
    if (at == end || !text[at]) {
        at = 0;
    } else {
        u32 word = n, left = 0;

        while (word && to[word - 1] != ' ')
            word--;
        while (at + left < end && text[at + left])
            left++;
        if (word && n - word + left < room) {               /* at a space, if the rest still fits in one line */
            at -= n - word;
            n = word;
        }
    }
    for (; n < CHAT_LONG; n++)
        to[n] = 0;
    return at;
}

/* ----- the tickets of a posted quest ----- */

static u32 half(const u8 *at)
{
    return at[0] | at[1] << 8;
}

/* Retail recipients need the lower number of a pair. Only MH4U also needs
 * substitutes for the Japanese event materials with no retail name there. */
#define RETAIL 1
#define MISSING_U 2

static u32 item_there(u32 item, u32 mode, u32 *found)
{
    const u16 (*row)[2];

    for (row = exclusives_online_items; (*row)[0]; row++) {
        if ((*row)[0] & DONE) {
            if ((item | DONE) == (*row)[0]) {
                *found |= MISSING_U;
                return mode & MISSING_U ? (*row)[1] : item;
            }
        } else if (mode != MISSING_U && (item == (*row)[0] || item == (*row)[1])) {
            *found |= RETAIL;
            return !(mode & RETAIL) && item == (*row)[0] ? (*row)[1] : (*row)[0];
        }
    }
    return item;
}

/* Turn each ticket once even when several loot tables share a list. A plain receiver gets the
 * retail id for both. In a message the file starts at any byte. */
static __attribute__((noinline)) u32 loot(u8 *file, u32 size, u32 mode)
{
    u32 pass, n, row, at, tickets = 0;

    for (pass = 0; pass < 2; pass++)
        for (n = 0; n < LOOT_TABLES; n++) {
            row = half(file + FILE_LOOT + 4 * n);
            for (; row && row + LOOT_ROW < size && half(file + row) != 0xFFFF; row += LOOT_ROW)
                for (at = half(file + row + 4); at + LOOT_ITEM < size && half(file + at) != 0xFFFF; at += LOOT_ITEM) {
                    u32 item = half(file + at + 2);

                    if (pass) {
                        item &= DONE - 1;
                    } else if (!(item & DONE)) {
                        item = item_there(item, mode, &tickets) | DONE;
                    }
                    file[at + 2] = (u8)item;
                    file[at + 3] = (u8)(item >> 8);
                }
        }
    return tickets;
}

ARM void exclusives_online_loot(u8 *file, u32 other)
{
    if (other)
        loot(file, FILE_SIZE, exclusives_online_plain.build ? 0 : RETAIL | (ON_MH4U ? MISSING_U : 0));
    else if (ON_MH4U && !exclusives_online_plain.build)
        loot(file, FILE_SIZE, MISSING_U);
    COMES_BACK;
}

/* A board message ends in a copy of the poster's record. Keep the record intact: both
 * ticket ids become the same one for a member without the pieces, so a second swap cannot undo it. */
static __attribute__((noinline)) u32 send_post(void *net, u8 *message, u32 size, u32 to, u32 flags, u32 channel)
{
    const u8 *board = *(const u8 *const *)(session_control + SESSION_BOARD), *record;
    u32 here, slot, held, tickets, change;
    u8 *data;

    if (!board || channel != *(const u32 *)(board + BOARD_CHANNEL) || (to >= MEMBERS && !(to & TO_ALL)) ||
        (message[0] != KIND_STATE && message[0] != KIND_POST))
        return 0;
    record = board + BOARD_RECORD + OWN * RECORD_STRIDE;
    held = *(const u16 *)(record + RECORD_DATA_SIZE);
    if (*(const u16 *)(record + RECORD_QUEST) < WITH_FILE || held <= POST_FILE ||
        held > POST_FILE + FILE_SIZE || size <= held)
        return 0;                           /* a member with no post answers in a few bytes */
    data = message + size - held;
    tickets = loot(data + POST_FILE, held - POST_FILE, 0);
    mt_memcpy_any(data, record + RECORD_DATA, held);
    here = to & TO_ALL ? present() : 1u << to;
    if (exclusives_online.raw_post != *(const u16 *)(record + RECORD_KEY))
        exclusives_online.raw = 0;
    exclusives_online.raw_post = *(const u16 *)(record + RECORD_KEY);
    exclusives_online.raw &= ~here;
    if (!tickets)
        return 0;
    exclusives_online.raw |= here & ~exclusives_online.known;
    change = here & exclusives_online.known & (exclusives_online.others | ~exclusives_online.pieces);
    if (!(tickets & RETAIL))
        change &= ~exclusives_online.pieces & (ON_MH4U ? ~exclusives_online.others : exclusives_online.others);
    if (!change)
        return 0;
    for (slot = 0; slot < MEMBERS; slot++) {
        u32 plain = !(exclusives_online.pieces >> slot & 1);
        u32 target_u = ON_MH4U ^ of_other(slot);

        if (!(here >> slot & 1))
            continue;
        if (change >> slot & 1) {
            data[POST_TURNED] = 1;
            loot(data + POST_FILE, held - POST_FILE, plain ? RETAIL | (target_u ? MISSING_U : 0) : 0);
        }
        felyne_wire_plain(net, message, size, slot, flags, channel);
        mt_memcpy_any(data, record + RECORD_DATA, held);
    }
    return 1;
}

/* His gear, laid out as in a message of `kind`, turned to our ids. */
ARM void exclusives_online_home(u8 *message, u32 kind)
{
    turn(message, kind, MEMBERS);
    felyne_wire_known(message, kind);
    COMES_BACK;
}

/* Another hunter has the slot. `raw` and `unsure` stay: his greetings may have been answered already. */
static void forget(u32 bit)
{
    exclusives_online.others &= ~bit;
    exclusives_online.told &= ~bit;
    exclusives_online.undressed &= ~bit;
    exclusives_online.pieces &= ~bit;
    exclusives_online.known &= ~bit;
}

static u32 carries_gear(u32 kind)
{
    return kind == KIND_INFO || kind == KIND_GEAR || kind == KIND_FELYNE;
}

/* A message for a member who plays the other game or lacks a piece the hunter wears. */
static __attribute__((noinline)) void send_other(void *net, const u8 *message, u32 size, u32 to, u32 flags)
{
    u8 theirs[INFO_SIZE] __attribute__((aligned(4)));
    u32 room = ON_MH4U ? CHAT_SHORT : CHAT_LONG, at = 0;

    if (message[2] == TYPE_CHAT) {
        do {
            at = line_part(theirs, message, at, room);
            felyne_wire_plain(net, theirs, CHAT_TEXT + 2 * room, to, flags, CHANNEL);
        } while (at);
        return;
    }
    mt_memcpy_any(theirs, message, size);
    if (theirs[2] == TYPE_LOOKS) {
        theirs[0] = SAYS_TURNED;
        turn_looks(theirs + LOOKS_MODELS, theirs + LOOKS_CHECK, 0);
        if (exclusives_online.only && !(theirs[LOOKS_FLAGS] & LOOKS_ASK)) {     /* an older build's came as his own */
            theirs[LOOKS_FLAGS] += LOOKS_ASK;
            theirs[LOOKS_CHECK] -= LOOKS_ASK;
        }
    } else {
        turn(theirs, theirs[3], to);
    }
    felyne_wire_plain(net, theirs, size, to, flags, CHANNEL);
}

/* A line of the chat, one by one to those it is for, in the hall or in a quest: each gets it in lines of his game. Ours
 * goes too, as it is, for the game shows it then, and last: see `send`. */
static __attribute__((noinline)) void send_line(void *net, const u8 *message, u32 size, u32 to, u32 flags)
{
    u32 n, slot;

    for (n = 1; n <= MEMBERS; n++) {
        slot = (OWN + n) % MEMBERS;
        if (!net_destination_includes(net, slot, to))
            continue;
        if (of_other(slot))
            send_other(net, message, size, slot, flags);
        else
            felyne_wire_plain(net, message, size, slot, flags, CHANNEL);
    }
}

static __attribute__((noinline)) u32 send(void *net, u8 *message, u32 size, u32 to, u32 flags)
{
    u32 hall = message[2] == TYPE_HALL, kind = message[3], here, others = 0, slot;

    if (message[2] == TYPE_CHAT && exclusives_online.others) {
        send_line(net, message, size, to, flags);
        return 1;
    }
    if (!hall && message[2] != TYPE_LOOKS)
        return 0;
    if (hall && kind == KIND_ASK && to < MEMBERS) {         /* what the game says first to one who has just come */
        forget(1u << to);
        exclusives_online.unsure &= ~(1u << to);
    }
    if (hall && (kind == KIND_ASK || carries_gear(kind)))
        message[0] = (u8)who();
    if (!hall || carries_gear(kind) || is_card(message))
        others = exclusives_online.others;
    if (hall && (kind == KIND_INFO || kind == KIND_GEAR || is_card(message)) &&
        exclusives_online_lacked(refs_of(message, kind), ON_MH4U))
        others |= ~exclusives_online.pieces;
    /* Even a full build needs a copy here. Taking its extended ids in place would leave
     * only Derring gear for the next recipient's check. */
    if (hall && felyne_wire_pairs(message, kind, CAT_CHECK))
        others = ~0u;
    if (hall && (carries_gear(kind) || is_card(message)) && (!ON_MH4U ||
        (kind != KIND_FELYNE && exclusives_online_lacked(refs_of(message, kind), 0))))
        others |= ~exclusives_online.known;
    here = present();
    if (to == TO_ALL && (exclusives_online.only || others & here)) {
        if (exclusives_online.only)
            here = exclusives_online.only;
        for (slot = 0; slot < MEMBERS; slot++)
            if (here >> slot & 1)
                net_send(net, message, size, slot, flags, CHANNEL);
        /* Ours too, and last, as the game's send does: it reads it on the spot and takes the hall's mark off [1]. Before,
         * the others would drop theirs; never, and the game puts the gear just sent on member 0x80 + our slot. */
        if (hall)
            felyne_wire_plain(net, message, size, OWN, flags, CHANNEL);
        return 1;
    }
    if (to < MEMBERS && others >> to & 1) {
        if (hall && is_card(message))
            send_card(net, message, to, flags);
        else
            send_other(net, message, size, to, flags);
        return 1;
    }
    if (hall)
        felyne_wire_take(message, 0);
    return 0;
}

/* The transport's send: 1 when the message has left from here. */
ARM u32 exclusives_online_send(void *net, u8 *message, u32 size, u32 to, u32 flags, u32 channel)
{
    u32 sent = 0;

    if (channel == CHANNEL)
        sent = send(net, message, size, to, flags);
    else
        sent = send_post(net, message, size, to, flags, channel);

    COMES_BACK;
    return sent;
}

static __attribute__((noinline)) void receive(u8 *message)
{
    u32 kind = message[3], slot = message[1], bit = 1u << (slot & 31), turned = 0;
    u32 unmarked = is_card(message) || (!message[0] && (kind == KIND_INFO || kind == KIND_GEAR));
    u8 *info = session_control + slot * MEMBER_SIZE + MEMBER_INFO;

    if ((kind == KIND_ASK || carries_gear(kind)) && slot < MEMBERS) {
        u32 said = message[0];

        message[0] = 0;
        exclusives_online.pieces &= ~bit;
        if (said & SAYS_GAME || !session_control[slot * MEMBER_SIZE + MEMBER_VALID])
            forget(bit);                            /* a plain one who is known stays what his card said */
        if (said & SAYS_GAME)
            exclusives_online.known |= bit;
        if (said & SAYS_PIECES)
            exclusives_online.pieces |= bit;
        if (said & SAYS_GAME && ON_MH4U == !!(said & SAYS_MH4G)) {
            exclusives_online.others |= bit;
            exclusives_online.told |= bit;          /* he gets everything in his ids from the start */
        }
        if (kind != KIND_ASK && !(said & SAYS_TURNED))      /* that one has four bytes and no gear */
            turned = exclusives_online.others & bit;
    } else if (is_card(message) && slot < MEMBERS && session_control[slot * MEMBER_SIZE + MEMBER_VALID]) {
        if (card_has_id(info, message + CARD_AT + CARD_ID)) {
            exclusives_online.known |= bit;
        } else if (card_has_id(info, message + CARD_AT + THEIR_CARD_ID)) {
            exclusives_online.known |= bit;
            turned = bit;
            lay_out(message + CARD_AT, 1);
            if (!(exclusives_online.others & bit)) {
                exclusives_online.others |= bit;
                exclusives_online.undressed |= bit;
                exclusives_online_home(info - INFO_AT, KIND_INFO);
            }
        }
    }
    felyne_wire_put_back(message);
    if (turned)
        turn(message, kind, MEMBERS);
    else if (unmarked && ON_MH4U && slot < MEMBERS && slot != OWN) {
        u8 *refs = refs_of(message, kind);
        u32 card = kind == KIND_CARD;
        u32 gender = message[card ? CARD_AT + CARD_REST : INFO_AT] & 1;

        /* No mode signal. The Coil is the only moved waist. All other
         * unambiguous imports already have their local numbers. */
        turn_refs(refs, gender, 1, 1u << 3);
        if (!exclusives_online_plain.build)
            retail_refs(refs, gender, card);
    }
    felyne_wire_known(message, kind);
}

/* A hall message before the game reads it. */
ARM void exclusives_online_receive(u8 *message)
{
    receive(message);
    COMES_BACK;
}

/* In the place of FUN_00242960, which files a line of the chat to be shown: a line of the other game in ours. */
ARM void exclusives_online_chat(u8 *session, u32 type, const u8 *line)
{
    u16 part[CHAT_TEXT / 2 + CHAT_LONG];
    u32 at = 0;

    if (!of_other(line[1] & 31)) {
        exclusives_online_file_line(session, type, line);
    } else {
        do {
            at = line_part((u8 *)part, line, at, ON_MH4U ? CHAT_LONG : CHAT_SHORT);
            exclusives_online_file_line(session, type, part);
        } while (at);
    }
    COMES_BACK;
}
