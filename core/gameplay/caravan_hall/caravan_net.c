/* The Caravan's quests in the Hall, unseen by players without the option.
 *
 * A Caravan quest posted in the Hall travels on the game's own Quest Board messages, which every member of the room
 * receives: a console without the Caravan's quests would show a "(No Quest)" sheet, play the post's sound, show the
 * poster's ticket and could join a quest it cannot set up. Here:
 *   * every modded console tells each member, in a message of its own (type 0x4D, which a game without the mod drops at
 *     its type switch), which of the bits it has (caravan_net.h): CARAVAN_NET_VISIBLE (the Caravan's quests are on and
 *     its quest list holds them), CARAVAN_NET_SEAMLESS (Multijugador total on), CARAVAN_NET_STORY (story cutscenes
 *     together: gameplay/story_cutscenes/ reads it per quest player), CARAVAN_NET_EXPEDITIONS (the posted
 *     expeditions' current payload, which a post of their quests needs beside SEAMLESS: B709) and CARAVAN_NET_GUILD
 *     (the build holds Guild Quests the retail game refuses: gameplay/guild_quests/); and, in a tail an older build
 *     never looks at, the species whose Guild Quests it holds (they vary with the ported monsters and the quests a
 *     build was made with) and the hunter's chain of hunts (caravan_net_data.chain; none in a build that keeps no
 *     chains). It sends it after the session's join request or answer to a member, to every member when its bits or
 *     the chain change, and to a member that asks for it;
 *   * the board's sends that can carry this console's own record (the 17 `bl FUN_00bb4a44` below) go, while that
 *     record holds a quest some bits are needed for (caravan_net.py QUEST_FILTERS: the Caravan's quests need
 *     VISIBLE; a posted Guild Quest whose record the retail game's check refuses needs GUILD and its species, by the
 *     record's content), member by member to the members with all of it; the others get nothing, but a state-0 kind 4
 *     (10 bytes, as the game's kind 4 of a member with no post) in place of a kind 4 or of the departure's kind 8, so
 *     that their board starts and its count of our departures stays the game's;
 *   * the board's frame (the tick) sends the whole record (a kind 4, as the game builds it) to a member that gains the
 *     bits after it got the state-0 one, or after it told us it lacked them (it emptied our record then: a place change
 *     drops a member's VISIBLE while its quest list is reloaded), announces our bits when they change, and empties the
 *     records of others whose quest needs bits we lack;
 *   * the three sends of a hunter's ticket word (kinds 1, 0xE and 2 of the hall) go member by member while our ticket is
 *     for such a quest: the members without the bits get the word with the ticket's bits cleared;
 *   * a quest whose hunters wear its own gear dresses, in a group, a player who chose no set (the Caravan's training
 *     quests never ask) in its first set, never in a set past the quest's (B597).
 * A member that has not told its bits counts as without them; an entry counts only while the slot's member info holds
 * the hunter id it came with (a slot another hunter took is never counted).
 *
 * The game functions it changes (caravan_net.py; canonical addresses, the version maps carry them):
 *   0x236FC4 0x23A664 0x23AB34 0x23A1D0 0x238258 0x236AA8 0x23A984 0x237904 0x2379F0 0x238680 0x238758 0x238B80
 *   0x238C58 0x238FC0 0x239098 0x239580 0x23973C  the Quest Board's `bl FUN_00bb4a44` (kinds 4, 6, 7, 8, 9, 0x11, 0x1D,
 *             a join's answers and notices) -> caravan_net_board_send
 *   0x24A754  FUN_0024a6xx's `blne FUN_00236398` (the board's frame)     -> caravan_net_tick
 *   0x2C6F34  FUN_002c6df4's `bl FUN_002466f8` (kind 1; seamless co-op's seamless_motion_send when the build has it)
 *             -> caravan_net_ticket_motion
 *   0x2C72C0  FUN_002c719c's `bl FUN_002466f8` (kind 0xE)                 -> caravan_net_ticket_resync
 *   0x2C7050  FUN_002c6f48's `bl FUN_00244b10` (kind 2; seamless co-op's seamless_position_send when the build has it)
 *             -> caravan_net_ticket_position
 *   0x2466D4  FUN_002463d8's `bl FUN_0024a2a8` (a join request or answer; Layered Gear's layered_net_answer when the
 *             build has it)                                              -> caravan_net_answer
 *   0x2497F0  FUN_002497d4's `b 0x2498A0` (types 0x18 and up; Layered Gear's layered_net_receive_hook when the build
 *             has it)                                                     -> caravan_net_receive_hook
 *   0x2B382C  FUN_002b3664's `bl FUN_00248a20` (the set of a quest's own gear a player wears in a group: a player with
 *             none chosen, as in the Caravan's training quests played together, wears the first; B597)
 *             -> caravan_net_member_set
 * The block is resident: the board runs in the hall and in a quest, the receiver on the network's path.
 *
 * Fix mode: nothing is saved and no id changes, so a repaired game has nothing of this to repair.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with caravan_net.ld).
 */

#include "caravan_net.h"
#include "../../game/executable/save_layout.h"
#include "../../save/c/guild_quest_record.h"

#define GAME __attribute__((long_call))
#include "board_record.h"

#define MEMBERS 4
#define NO_OPTION 0xFF              /* a feature's data: the build has no row (always on) */

/* caravan_net_data.parts (caravan_net.py PARTS): what else the build has */
#define PART_CARAVAN 0x01u          /* the Caravan's quests in the Hall (caravan_hall_data is placed) */
#define PART_SEAMLESS 0x02u         /* seamless co-op: its block, and its hooks at 0x2C6F34 and 0x2C7050 */
#define PART_LAYERED 0x04u          /* Layered Gear: its hooks at 0x2466D4 and 0x2497F0 */
#define PART_STORY 0x08u            /* story cutscenes together (gameplay/story_cutscenes/: its hook at 0x2497F0 goes on
                                       to this block's) */
#define PART_EXPEDITIONS 0x10u      /* the Hall's list takes the posted expeditions' quests (caravan_hall_data is placed
                                       with them): SEAMLESS waits for a list holding them (B589) */
#define PART_GUILD 0x20u            /* the Guild Quest guards (gameplay/guild_quests/share.py): GUILD is announced,
                                       and a posted Guild Quest is filtered by its record */

/* sGameControl (game_control) */
#define GAME_MODE 0x2B              /* 2: a town scene */
#define MODE_TOWN 2
#define GAME_CARD 0xA4              /* which own Guild Card is the hunter's */
#define CARD_SIZE 0x1200

/* The session S (session_control) */
#define SESSION_SLOT 0x87B8         /* u32: this console's slot */
#define SESSION_MEMBER 0x208        /* a member's record, from slot 0: */
#define MEMBER_INFO 0x87F0          /* its info, */
#define INFO_ID 0x187               /* whose hunter id (8 bytes) is here, */
#define MEMBER_PRESENT 0x89F2       /* present, */
#define MEMBER_VALID 0x89F3         /* its info valid */
#define ID_SIZE 8

/* The network system (net_system) and its stations (FUN_00d0a624) */
#define STATIONS_OWN 0x8474         /* u32: this console's member number */

/* The Quest Board: board_record.h, and in a record */
#define RECORD_GUILD_LEVEL (RECORD_DATA + 5)    /* a posted Guild Quest: the Registered slot's initial level, */
#define RECORD_GUILD (RECORD_DATA + 8)          /* then its record as a quest is built from it (0x128 bytes) */
#define GUILD_QUEST_SIZE 0x128
#define GUILD_POST_FIRST 45200u     /* the quests of the posted Guild Quests: 45200 + 4 x slot + k */
#define GUILD_POST_LAST 45215u
#define RECORD_DATA_ROOM 0x2008     /* what the kind 7 case clears */

/* The board's kinds and sends */
#define KIND_DEPART 8
#define STATE0_SIZE 10              /* [4][identity][departures][0] */
#define DEST_OTHERS 0x80            /* a destination of every other member (0x80, 0xC0) */

/* The hall's messages (types 1-4) with a hunter's ticket word: (hunter + 0xA2A0) << 24 | (u16 + 0xA2A2) << 8 |
   + 0xA2A4, the ticket's bits are the word's 8-10 (byte + 1 of the word, 0-2) */
#define TICKET_MOTION 0x60          /* FUN_002c6df4's kind 1 (0x88 bytes) */
#define TICKET_RESYNC 0x24          /* FUN_002c719c's kind 0xE (0x30) */
#define TICKET_POSITION 0x28        /* FUN_002c6f48's kind 2 (0x30, sent with flags 4) */
#define TICKET_BITS 0x07
#define FLAGS_POSITION 4            /* FUN_00244b10's flags */
#define HALL_CHANNEL 6
#define SENT_MARK 0x80              /* [1] |= this: the game's senders mark what they send */
#define MESSAGE_ROOM 0x88           /* the longest of the three */
#define HUNTER_TICKET 0xA2A2        /* the player's hunter: u16, the ticket's bits */
#define LOBBY_QUEST 0x97C4          /* the town: the quest taken (u16) */
#define QUEST_SETS 5                /* a quest's own gear: its sets 0-4 (aArena's bound at 0x64F7B8) */
#define SEAMLESS_EVERY 0x80000000u  /* seamless_coop.c: every member */

/* The capability message */
#define MSG_TYPE 0x4D
#define MSG_VERSION 1
#define MSG_SIZE 16
#define TAIL_MARK 0x53              /* the tail's first byte: the species map, format 1 (caravan_net.py TAIL_MARK) */
#define ASK_YOURS 0x01              /* requests: "please send yours" */
#define SLOT_MASK 0x7F

struct caravan_net_msg {
    u8 zero, slot, type, version;
    u8 id[ID_SIZE];                 /* the sender's hunter id (its own Guild Card's, as the member info carries it) */
    u8 bits;                        /* CARAVAN_NET_* */
    u8 requests;                    /* ASK_YOURS */
    u8 pad;
    u8 check;                       /* bytes [2] to [15] add up to 0 */
} __attribute__((aligned(4)));
_Static_assert(sizeof(struct caravan_net_msg) == MSG_SIZE, "the capability message");

/* The species a Guild Quest may name in a build: a bit per monster id */
#define SPECIES_BYTES 32
#define SPECIES_LAST 0xFFu          /* no monster: what an id past a byte counts as, so that no build holds it */

/* The message with its tail. The first MSG_SIZE bytes are the whole message of an older build, their check byte
   included: it takes any message at least that long and never looks past them */
struct caravan_net_long {
    struct caravan_net_msg head;
    u8 mark;                        /* TAIL_MARK */
    u8 line, links;                 /* the sender's chain of hunts (caravan_net_data.chain); 0, 0 none, and from a
                                       build without chains, which adds them up and looks no further */
    u8 check;                       /* the tail's bytes add up to 0 */
    u8 species[SPECIES_BYTES];
};
#define LONG_SIZE 52
_Static_assert(sizeof(struct caravan_net_long) == LONG_SIZE, "the capability message's tail");

#define FILTERS 4
struct caravan_net_filter {         /* a range of quests and the bits a member needs to see their posts */
    u16 first, last;
    u8 bits, pad[3];
};
struct caravan_net_data {           /* the block caravan_net_data (caravan_net.py net_data) */
    u8 parts;                       /* PART_* */
    u8 filters;                     /* the rows of `filter` in use */
    u16 list_room;                  /* the most ids of a quest list scanned (the combined list's room) */
    u16 caravan_last;               /* the Caravan's quests: 1 to this (curated difficulty.json caravan_hall) */
    u16 pad;
    struct caravan_net_filter filter[FILTERS];
    u8 species[SPECIES_BYTES];      /* whose Guild Quests this build holds (gameplay/guild_quests/share.py) */
    u32 chain;                      /* the function that answers our hunter's chain of hunts, line | links << 8, written
                                       by the feature that keeps one; 0: a build that keeps none */
};
_Static_assert(sizeof(struct caravan_net_data) == 76, "caravan_net.py DATA_SIZE");

struct caravan_net_peer {           /* what the last 0x4D of a session slot said */
    u8 id[ID_SIZE];
    u8 bits;
    u8 used;                        /* 1: an entry (cleared when the slot empties) */
    u8 line, links;                 /* its tail's chain, */
    u8 species[SPECIES_BYTES];      /* ... and species; none for a message without one */
};
struct caravan_net_state {          /* the variable caravan_net_state */
    struct caravan_net_peer peer[MEMBERS];
    u8 bits;                        /* our bits, as the tick last worked them out (and announced them) */
    u8 owed;                        /* a bit per member: it lacks our filtered record (the tick sends it) */
    u8 listed;                      /* the bits of the quests the list `table` holds (caravan_net_quest_bits) */
    u8 pad;
    const u16 *table;               /* the quest list last scanned */
    u8 line, links;                 /* our hunter's chain, as the tick last read it (and announced it) */
    u8 pad_end[2];
};
_Static_assert(sizeof(struct caravan_net_state) == 188, "blocks.py caravan_net_state size");

struct hall_data {                  /* caravan_hall.c struct caravan_hall_data */
    u8 option, seamless, expeditions, expedition_option;
    u32 holder_table;
};
struct coop_data {                  /* seamless_coop.c struct seamless_coop_data */
    u8 option, pad[3];
};

extern const struct caravan_net_data caravan_net_data;
extern struct caravan_net_state caravan_net_state;
extern const struct hall_data caravan_hall_data;     /* read only with PART_CARAVAN */
extern const struct coop_data seamless_coop_data;    /* read only with PART_SEAMLESS */

/* The game's (blocks.py GAME_SYMBOLS) */
extern u8 *game_control;
extern u8 *session_control;
extern u8 *lobby_scene;
extern u8 *player_hunter;
extern u8 *quest_manager_4u;
extern u32 save_control;
extern u32 net_active;                                                               /* 0xFB813C */
GAME u8 *station_list(u8 *system);                                                   /* FUN_00d0a624 */
GAME int station_present(u8 *stations, u32 member);                                  /* FUN_00d082d4 */
GAME void board_update(u8 *board);                                                   /* FUN_00236398 */
GAME void board_build(u8 *board);                                                    /* FUN_002363b8 */
GAME void memory_clear(void *at, u32 size);                                          /* FUN_0010b91c */
GAME void session_send_to(u8 *session, u32 member, const u8 *buffer, u32 size);      /* FUN_0024a2a8 */
GAME void session_send_town(u8 *session, u8 *buffer, u32 size);                      /* FUN_002466f8 */
GAME void lobby_send(u8 *session, u8 *buffer, u32 size);                             /* FUN_00244b10 */
GAME int chosen_set(const u8 *session, u32 player);                                  /* FUN_00248a20 */
/* interface/mod_settings/mod_options.c: only with a row, whose build has them */
extern int mod_option_value(int id);
extern int mod_option_count(int id);
/* The blocks this one goes on to (read only with their PART_*) */
GAME void layered_net_answer(u8 *session, u32 member, const u8 *buffer, u32 size);   /* layered_online.c */
GAME void seamless_motion_send(u8 *session, u8 *buffer, u32 size);                   /* seamless_coop.c */
GAME void seamless_position_send(u8 *session, u8 *buffer, u32 size);
GAME u32 seamless_motion_members(u8 *session);
GAME void seamless_position_mark(u8 *buffer, u32 size);

static int part(u32 which)
{
    return (caravan_net_data.parts & which) != 0;
}

static u32 be32(const u8 *at)
{
    return (u32)at[0] << 24 | (u32)at[1] << 16 | (u32)at[2] << 8 | at[3];
}

static void put_be32(u8 *at, u32 value)
{
    at[0] = (u8)(value >> 24);
    at[1] = (u8)(value >> 16);
    at[2] = (u8)(value >> 8);
    at[3] = (u8)value;
}

static u32 le16(const u8 *at)
{
    return at[0] | (u32)at[1] << 8;
}

/* ----- who has what ------------------------------------------------------------------------------------------------ */

u32 caravan_net_quest_bits(u32 quest)
{
    const struct caravan_net_data *d = &caravan_net_data;
    u32 bits = 0;

    for (u32 k = 0; k < d->filters && k < FILTERS; k++)
        if (quest >= d->filter[k].first && quest <= d->filter[k].last)
            bits |= d->filter[k].bits;
    return bits;
}

u32 caravan_net_local_bits(void)
{
    return caravan_net_state.bits;
}

static u32 own_slot(const u8 *session)
{
    return *(const u32 *)(session + SESSION_SLOT);
}

/* The session member in `slot` is there and its info filed */
static int member_here(const u8 *session, u32 slot)
{
    const u8 *member = session + slot * SESSION_MEMBER;

    return member[MEMBER_PRESENT] && member[MEMBER_VALID];
}

static int same_id(const u8 *a, const u8 *b)
{
    for (u32 i = 0; i < ID_SIZE; i++)
        if (a[i] != b[i])
            return 0;
    return 1;
}

u32 caravan_net_guild_need(const u8 *block)
{
    u32 first = guild_block_species(block, 0), second = guild_block_species(block, 1);

    return CARAVAN_NET_GUILD | (first < SPECIES_LAST ? first : SPECIES_LAST) << CARAVAN_NET_FIRST_SHIFT |
           (second < SPECIES_LAST ? second : SPECIES_LAST) << CARAVAN_NET_SECOND_SHIFT;
}

/* A build with `bits` that holds the Guild Quests of `species` (a map) has everything `need` asks */
static int meets(u32 need, u32 bits, const u8 *species)
{
    u32 first = need >> CARAVAN_NET_FIRST_SHIFT & 0xFF, second = need >> CARAVAN_NET_SECOND_SHIFT & 0xFF;

    return (need & CARAVAN_NET_BITS & ~bits) == 0 &&
           (first == 0 || (species[first >> 3] >> (first & 7) & 1)) &&
           (second == 0 || (species[second >> 3] >> (second & 7) & 1));
}

int caravan_net_has(u32 member, u32 need)
{
    const u8 *session = session_control;
    const struct caravan_net_peer *p;

    if (session == 0 || member >= MEMBERS || member == own_slot(session))
        return 0;
    p = &caravan_net_state.peer[member];
    if (!p->used || !meets(need, p->bits, p->species) || !member_here(session, member))
        return 0;
    return same_id(p->id, session + member * SESSION_MEMBER + MEMBER_INFO + INFO_ID);
}

u32 caravan_net_chain(u32 member)
{
    const struct caravan_net_peer *p = &caravan_net_state.peer[member & (MEMBERS - 1)];

    return caravan_net_has(member, 0) ? p->line | (u32)p->links << 8 : 0;
}

/* ----- our own bits ------------------------------------------------------------------------------------------------ */

/* A feature's row is on (the character's choice, or the installed default); a build without the row is on */
static int row_on(u32 id)
{
    return id == NO_OPTION || mod_option_count((int)id) == 0 || mod_option_value((int)id) != 0;
}

/* The bits of the quests the holder's list holds (caravan_net_quest_bits of each): VISIBLE with the Caravan's (the
   combined list in the Hall, the Caravan's own in a village), SEAMLESS and EXPEDITIONS with the posted expeditions'
   (the Hall's list loaded with Multijugador total on, a village's). Scanned again only when the holder's list
   changes. */
static u32 listed(void)
{
    const struct caravan_net_data *d = &caravan_net_data;
    struct caravan_net_state *s = &caravan_net_state;
    const u8 *holder = quest_manager_4u;
    const u16 *table;

    if (holder == 0)
        return 0;
    table = *(const u16 *const *)(holder + caravan_hall_data.holder_table);
    if (table == s->table)
        return s->listed;
    s->table = table;
    s->listed = 0;
    for (u32 k = 0; table != 0 && k < d->list_room && table[k] != 0; k++)
        s->listed |= (u8)caravan_net_quest_bits(table[k]);
    return s->listed;
}

static u8 *board_now(void)
{
    return session_control ? *(u8 **)(session_control + SESSION_BOARD) : 0;
}

static u8 *stations(void)
{
    return net_system ? station_list(net_system) : 0;
}

static u32 own_member(const u8 *list)
{
    return *(const u32 *)(list + STATIONS_OWN);
}

static u8 *record(u8 *board, u32 member)
{
    return board + BOARD_RECORD + member * RECORD_STRIDE;
}

/* What a member needs (caravan_net.h) for the record of `member` (0: nothing): a post or a group gone, of a quest that
   needs bits. A posted Guild Quest needs GUILD and its species when the retail game's check would refuse its record
   (guild_quest_record.h): by the record's content, never by the quest's id, so the game's own kind of Guild Quest goes
   to every member as always */
static u32 record_bits(u8 *board, u32 member)
{
    const u8 *rec = record(board, member);
    u32 quest, bits;

    if (member >= MEMBERS || (rec[RECORD_STATE] != STATE_POSTED && rec[RECORD_STATE] != STATE_DEPARTED))
        return 0;
    quest = le16(rec + RECORD_QUEST);
    bits = caravan_net_quest_bits(quest);
    if (part(PART_GUILD) && quest >= GUILD_POST_FIRST && quest <= GUILD_POST_LAST &&
            le16(rec + RECORD_DATA_SIZE) >= RECORD_GUILD - RECORD_DATA + GUILD_QUEST_SIZE &&
            !guild_block_retail_storable(rec + RECORD_GUILD + GQ_BLOCK_AT, rec[RECORD_GUILD_LEVEL]))
        bits |= caravan_net_guild_need(rec + RECORD_GUILD + GQ_BLOCK_AT);
    return bits;
}

/* What a member needs to see a ticket for quest `quest`: the bits of the quest's id and, for a posted Guild Quest,
   what the board record that holds it needs (it is in its record, not in its id; a posted one's id is its poster's
   alone, so one record holds it) */
static u32 ticket_bits(u32 quest)
{
    u8 *board = board_now();
    u32 bits = caravan_net_quest_bits(quest);

    if (board != 0 && part(PART_GUILD) && quest >= GUILD_POST_FIRST && quest <= GUILD_POST_LAST)
        for (u32 m = 0; m < MEMBERS; m++) {
            u32 need = le16(record(board, m) + RECORD_QUEST) == quest ? record_bits(board, m) : 0;

            if (need != 0)
                return bits | need;
        }
    return bits;
}

/* The bits we cannot lose now (no species: our build's never change): those of our own record, and of the quest our
   ticket is for */
static u32 engaged(void)
{
    u8 *board = board_now(), *list = stations();
    const u8 *hunter = player_hunter, *town = lobby_scene;
    u32 bits = 0;

    if (board != 0 && list != 0)
        bits |= record_bits(board, own_member(list));
    if (hunter != 0 && town != 0 && (le16(hunter + HUNTER_TICKET) & TICKET_BITS))
        bits |= ticket_bits(le16(town + LOBBY_QUEST));
    return bits;
}

/* Our bits now: worked out in a town (elsewhere, a quest or its loading, as they were); a bit stays while our post, our
   group or our ticket needs it */
static u32 local_bits(void)
{
    const u8 *game = game_control;
    u32 bits = 0, seamless;

    if (game == 0 || game[GAME_MODE] != MODE_TOWN)
        return caravan_net_state.bits;
    seamless = part(PART_SEAMLESS) && row_on(seamless_coop_data.option);
    /* a build posting expeditions: only while our list holds their quests (the row turned on in the Hall keeps the list
       loaded without them until the next load; a post of one would be a quest the list lacks: B589) */
    if (seamless && (!part(PART_EXPEDITIONS) || (listed() & CARAVAN_NET_SEAMLESS)))
        bits |= CARAVAN_NET_SEAMLESS;
    /* ... and this build's payload of their posts (B709): a build without the posts, or an older one, never has it */
    if (seamless && part(PART_EXPEDITIONS) && (listed() & CARAVAN_NET_EXPEDITIONS))
        bits |= CARAVAN_NET_EXPEDITIONS;
    if (part(PART_CARAVAN) && (seamless || row_on(caravan_hall_data.option)) && (listed() & CARAVAN_NET_VISIBLE))
        bits |= CARAVAN_NET_VISIBLE;
    if (part(PART_STORY) && (seamless || (part(PART_CARAVAN) && row_on(caravan_hall_data.option))))
        bits |= CARAVAN_NET_STORY;
    if (part(PART_GUILD))               /* no row turns it off: the build's own check holds those quests */
        bits |= CARAVAN_NET_GUILD;
    return bits | (caravan_net_state.bits & engaged());
}

/* Our hunter's chain is another than the one last announced: read again in a town, and kept as it was elsewhere (a quest
   tells its own party) */
static int chain_changed(void)
{
    struct caravan_net_state *s = &caravan_net_state;
    u32 (*read)(void) = (u32 (*)(void))caravan_net_data.chain;
    const u8 *game = game_control;
    u32 chain;

    if (read == 0 || game == 0 || game[GAME_MODE] != MODE_TOWN)
        return 0;
    chain = read();
    if (chain == (s->line | (u32)s->links << 8))
        return 0;
    s->line = (u8)chain;
    s->links = (u8)(chain >> 8);
    return 1;
}

/* ----- the capability message -------------------------------------------------------------------------------------- */

/* Ours to the member in session slot `member`, with `requests` */
static void send_mine(u8 *session, u32 member, u32 requests)
{
    const u8 *game = game_control;
    struct caravan_net_long whole;
    struct caravan_net_msg *m = &whole.head;
    const u8 *id;
    u32 sum = 0;

    if (game == 0 || save_control == 0)
        return;
    id = (const u8 *)(save_control + game[GAME_CARD] * CARD_SIZE + SAVE_OWN_IDS);
    m->zero = 0;
    m->slot = (u8)own_slot(session);
    m->type = MSG_TYPE;
    m->version = MSG_VERSION;
    for (u32 i = 0; i < ID_SIZE; i++)
        m->id[i] = id[i];
    m->bits = (u8)local_bits();
    m->requests = (u8)requests;
    m->pad = 0;
    m->check = 0;
    for (u32 i = 2; i < MSG_SIZE; i++)
        sum += ((const u8 *)m)[i];
    m->check = (u8)(0 - sum);
    whole.mark = TAIL_MARK;
    whole.line = caravan_net_state.line;
    whole.links = caravan_net_state.links;
    sum = TAIL_MARK + whole.line + whole.links;
    for (u32 i = 0; i < SPECIES_BYTES; i++)
        sum += whole.species[i] = caravan_net_data.species[i];
    whole.check = (u8)(0 - sum);
    session_send_to(session, member, (const u8 *)&whole, LONG_SIZE);
}

/* 0x2466D4: the game's join request (kind 0) or answer (kind 1) to one member, as it was (with Layered Gear's looks
   when the build has them); then ours to that member, a request asking for its own */
void caravan_net_answer(u8 *session, u32 member, const u8 *buffer, u32 size)
{
    if (part(PART_LAYERED))
        layered_net_answer(session, member, buffer, size);
    else
        session_send_to(session, member, buffer, size);
    if (buffer[3] <= 1)
        send_mine(session, member, buffer[3] == 0 ? ASK_YOURS : 0);
}

/* A member that says it lacks bits our record needs has emptied our record (caravan_net_tick's hide_unseen, on its
   side): it is owed our record, which our tick sends once it has them again. A member's bits drop for a while each time
   it changes place (the place change frees its quest list until the new place's loads) and while it stays where no
   list loads (the rooms, Sunsnug Isle, the Shrine); back at a board, it needs our post again (B581). */
static void owe_if_without(u32 slot)
{
    u8 *board = board_now(), *list = stations();
    u32 need;

    if (board == 0 || list == 0 || slot == own_member(list) || (need = record_bits(board, own_member(list))) == 0)
        return;
    if (!caravan_net_has(slot, need))
        caravan_net_state.owed |= (u8)(1u << slot);
}

/* The chain and the species map of a message's tail into the sender's entry: none for a message without a whole one (an
   older build's) */
static void read_tail(const u8 *buffer, u32 size, struct caravan_net_peer *p)
{
    u32 sum = 0, whole;

    for (u32 i = MSG_SIZE; size >= LONG_SIZE && i < LONG_SIZE; i++)
        sum += buffer[i];
    whole = size >= LONG_SIZE && buffer[MSG_SIZE] == TAIL_MARK && (sum & 0xFF) == 0;
    p->line = whole ? buffer[MSG_SIZE + 1] : 0;
    p->links = whole ? buffer[MSG_SIZE + 2] : 0;
    for (u32 i = 0; i < SPECIES_BYTES; i++)
        p->species[i] = whole ? buffer[LONG_SIZE - SPECIES_BYTES + i] : 0;
}

/* 0x2497F0 (through caravan_net_receive_hook): a message of type 0x4D, filed under the sender's slot (never our own),
   answered when it asks */
void caravan_net_receive(u8 *session, const u8 *buffer, u32 size)
{
    struct caravan_net_peer *p;
    u32 slot, sum = 0;

    if (session == 0 || size < MSG_SIZE || buffer[3] != MSG_VERSION)
        return;
    for (u32 i = 2; i < MSG_SIZE; i++)
        sum += buffer[i];
    slot = buffer[1] & SLOT_MASK;
    if ((sum & 0xFF) != 0 || slot >= MEMBERS || slot == own_slot(session))
        return;
    p = &caravan_net_state.peer[slot];
    for (u32 i = 0; i < ID_SIZE; i++)
        p->id[i] = buffer[4 + i];
    p->bits = buffer[4 + ID_SIZE];
    read_tail(buffer, size, p);
    p->used = 1;
    owe_if_without(slot);
    if ((buffer[5 + ID_SIZE] & ASK_YOURS) && member_here(session, slot))
        send_mine(session, slot, 0);
}

/* ----- the board ----------------------------------------------------------------------------------------------- */

/* A state-0 kind 4 to `member`: our board identity and departures' count, no record (the game's kind 4 of a member
   with no post), on the board's channel */
static void send_state0(void *net, u8 *board, u32 own, u32 member, u32 departures, u32 channel)
{
    u8 m[12] __attribute__((aligned(4)));

    m[0] = KIND_STATE;
    put_be32(m + 1, *(const u32 *)(board + BOARD_MEMBER + own * MEMBER_STRIDE));
    put_be32(m + 5, departures);
    m[9] = STATE_NONE;
    net_send(net, m, STATE0_SIZE, member, FLAGS_RELIABLE, channel);
}

void caravan_net_board_send(void *net, const u8 *buffer, u32 size, u32 dest, u32 flags, u32 channel)
{
    struct caravan_net_state *s = &caravan_net_state;
    u8 *board = board_now(), *list = stations();
    u32 own, need, kind, whole, departures = 0;

    if (board == 0 || list == 0 || size == 0 || (dest >= MEMBERS && !(dest & DEST_OTHERS)) ||
            (need = record_bits(board, own = own_member(list))) == 0) {
        net_send(net, buffer, size, dest, flags, channel);
        return;
    }
    kind = buffer[0];
    whole = kind == KIND_STATE || kind == KIND_POST;            /* the record itself, whole */
    if (kind == KIND_STATE && size >= 9)
        departures = be32(buffer + 5);
    else if (kind == KIND_DEPART && size >= 5)
        departures = be32(buffer + 1);
    for (u32 m = 0; m < MEMBERS; m++) {
        u32 bit = 1u << m;

        if (m == own || (dest < MEMBERS ? m != dest : !station_present(list, m)))
            continue;
        if (caravan_net_has(m, need) && (whole || !(s->owed & bit))) {
            net_send(net, buffer, size, m, flags, channel);
            if (whole)
                s->owed &= ~bit;
            continue;
        }
        s->owed |= bit;
        if (kind == KIND_STATE || kind == KIND_DEPART)
            send_state0(net, board, own, m, departures, channel);
    }
}

/* The records of others whose quest needs what we lack (bits, or a species of a Guild Quest), emptied as the kind 7
   case empties one (0x237D84); 1 if any */
static int hide_unseen(u8 *board, u32 own, u32 bits)
{
    int hidden = 0;

    for (u32 m = 0; m < MEMBERS; m++) {
        u8 *rec = record(board, m);
        u32 need;

        if (m == own || (need = record_bits(board, m)) == 0 || meets(need, bits, caravan_net_data.species))
            continue;
        rec[RECORD_STATE] = STATE_NONE;
        *(u32 *)(rec + RECORD_KEY) = 0;
        rec[RECORD_LIMIT] = rec[RECORD_JOINED] = rec[RECORD_READY] = 0;
        for (u32 i = 0; i < 4; i++)
            rec[RECORD_SLOTS + i] = 0;
        rec[RECORD_DATA_SIZE] = rec[RECORD_DATA_SIZE + 1] = 0;
        *(unsigned long long *)(rec + RECORD_START) = 0;
        *(u32 *)(rec + RECORD_EXTRA) = 0;
        memory_clear(rec + RECORD_DATA, RECORD_DATA_ROOM);
        hidden = 1;
    }
    return hidden;
}

/* 0x24A754: the board's frame (FUN_00236398), then ours: entries of slots that emptied go; our bits and our chain,
   announced to every member when they change; the records we may not see, emptied (and the board's view built again);
   our record to each member that lacks it and now has its bits */
void caravan_net_tick(u8 *board)
{
    struct caravan_net_state *s = &caravan_net_state;
    u8 *session = session_control, *list;
    u32 own, bits, need;
    int chain;

    board_update(board);
    if (session == 0 || (list = stations()) == 0)
        return;
    for (u32 slot = 0; slot < MEMBERS; slot++)
        if (!member_here(session, slot))
            s->peer[slot].used = 0;
    own = own_member(list);
    bits = local_bits();
    chain = chain_changed();
    if (bits != s->bits || chain) {
        s->bits = (u8)bits;
        for (u32 slot = 0; slot < MEMBERS; slot++)
            if (slot != own_slot(session) && member_here(session, slot))
                send_mine(session, slot, 0);
    }
    if (hide_unseen(board, own, bits))
        board_build(board);
    need = record_bits(board, own);
    if (need == 0) {
        s->owed = 0;
        return;
    }
    for (u32 m = 0; m < MEMBERS; m++) {
        u32 bit = 1u << m;

        if (!(s->owed & bit))
            continue;
        if (m == own || !station_present(list, m))
            s->owed &= ~bit;
        else if (board[BOARD_MEMBER + m * MEMBER_STRIDE + MEMBER_ANSWERED] && caravan_net_has(m, need)) {
            board_send_record(board, own, m);
            s->owed &= ~bit;
        }
    }
}

/* ----- the ticket over our head --------------------------------------------------------------------------------- */

/* The bits our ticket's word at `at` asks of a member: in a networked town, the ticket shown (its bits 8-10) for a
   quest that needs bits; else 0 */
static u32 ticket_need(const u8 *buffer, u32 size, u32 at)
{
    const u8 *game = game_control, *town = lobby_scene;

    if (size < at + 4 || size > MESSAGE_ROOM || !(buffer[at + 1] & TICKET_BITS) || game == 0 ||
            game[GAME_MODE] != MODE_TOWN || town == 0 || session_control == 0 || net_active == 0 || net_system == 0 ||
            *(u8 **)(net_system + NET_LINK) == 0)
        return 0;
    return ticket_bits(le16(town + LOBBY_QUEST));
}

/* One member's copy of a hall message, with flags 4 (FUN_00244b10's) or the session's 0x10 (FUN_0024a2a8's) */
static void hall_send_to(u8 *session, u32 member, u8 *buffer, u32 size, u32 flags)
{
    if (flags != FLAGS_POSITION) {
        session_send_to(session, member, buffer, size);
        return;
    }
    buffer[1] |= SENT_MARK;
    net_send(*(u8 **)(net_system + NET_LINK), buffer, size, member, flags, HALL_CHANNEL);
}

/* A message with our ticket's word at `at` to `members` (a bit per slot, or SEAMLESS_EVERY: every other member): as
   it is to the members with `need`, with the ticket's bits cleared to the others; the game's own send when every one
   of them has `need` and it goes to everyone */
static void send_ticket(u8 *session, u8 *buffer, u32 size, u32 at, u32 need, u32 members, u32 flags)
{
    u8 copy[MESSAGE_ROOM] __attribute__((aligned(4)));
    u8 *list = stations();
    u32 own = own_slot(session), every = members == SEAMLESS_EVERY, lacking = 0;

    if (list == 0)
        return;
    if (every) {
        members = 0;
        for (u32 m = 0; m < MEMBERS; m++)
            if (m != own && station_present(list, m))
                members |= 1u << m;
    }
    for (u32 m = 0; m < MEMBERS; m++)
        if ((members >> m & 1) && !caravan_net_has(m, need))
            lacking |= 1u << m;
    if (every && lacking == 0) {
        if (flags == FLAGS_POSITION)
            lobby_send(session, buffer, size);
        else
            session_send_town(session, buffer, size);
        return;
    }
    for (u32 i = 0; i < size; i++)
        copy[i] = buffer[i];
    copy[at + 1] &= ~TICKET_BITS;
    for (u32 m = 0; m < MEMBERS; m++)
        if (members >> m & 1)
            hall_send_to(session, m, (lacking >> m & 1) ? copy : buffer, size, flags);
}

/* 0x2C6F34: FUN_002c6df4's kind 1 to every member (seamless co-op's way when the build has it) */
void caravan_net_ticket_motion(u8 *session, u8 *buffer, u32 size)
{
    u32 need = ticket_need(buffer, size, TICKET_MOTION);

    if (need != 0)
        send_ticket(session, buffer, size, TICKET_MOTION, need,
                    part(PART_SEAMLESS) ? seamless_motion_members(session) : SEAMLESS_EVERY, FLAGS_RELIABLE);
    else if (part(PART_SEAMLESS))
        seamless_motion_send(session, buffer, size);
    else
        session_send_town(session, buffer, size);
}

/* 0x2C72C0: FUN_002c719c's kind 0xE to every member */
void caravan_net_ticket_resync(u8 *session, u8 *buffer, u32 size)
{
    u32 need = ticket_need(buffer, size, TICKET_RESYNC);

    if (need != 0)
        send_ticket(session, buffer, size, TICKET_RESYNC, need, SEAMLESS_EVERY, FLAGS_RELIABLE);
    else
        session_send_town(session, buffer, size);
}

/* 0x2C7050: FUN_002c6f48's kind 2 to every member (seamless co-op marks it first when the build has it) */
void caravan_net_ticket_position(u8 *session, u8 *buffer, u32 size)
{
    u32 need = ticket_need(buffer, size, TICKET_POSITION);

    if (need == 0) {
        if (part(PART_SEAMLESS))
            seamless_position_send(session, buffer, size);
        else
            lobby_send(session, buffer, size);
        return;
    }
    if (part(PART_SEAMLESS))
        seamless_position_mark(buffer, size);
    send_ticket(session, buffer, size, TICKET_POSITION, need, SEAMLESS_EVERY, FLAGS_POSITION);
}

/* 0x2B382C: FUN_002b3664's `bl FUN_00248a20`, the set of the quest's own gear a player wears in a group. A player who
chose none (the Caravan's training quests never ask) wears the quest's first set, as aArena's
 * start dresses our own hunter and as the game's choice falls back to on its timeout (FUN_00249610) */
int caravan_net_member_set(const u8 *session, u32 player)
{
    int set = chosen_set(session, player);

    return set >= 0 && set < QUEST_SETS ? set : 0;
}

__asm__(
    "   .section .text.caravan_net_hooks, \"ax\", %progbits\n"
    "   .arm\n"
    "   .global caravan_net_receive_hook\n"
    /* 0x2497F0, a branch from FUN_002497d4 for the types 0x18 and up: r5 S, r4 the message, r3 its size, r1 the
       station. Ours (0x4D) is handled here; the others go on to Layered Gear's hook (which reads the same registers)
       when the build has it, else to the dispatcher's end */
    "caravan_net_receive_hook:\n"
    "   ldrb    r0, [r4, #2]\n"
    "   cmp     r0, #0x4D\n"
    "   bne     1f\n"
    "   mov     r0, r5\n"
    "   mov     r1, r4\n"
    "   mov     r2, r3\n"
    "   bl      caravan_net_receive\n"
    "   b       net_receive_done\n"
    "1: ldr     r0, 2f\n"
    "   ldrb    r0, [r0]\n"
    "   tst     r0, #4\n"                   /* PART_LAYERED */
    "   bne     layered_net_receive_hook\n"
    "   b       net_receive_done\n"
    "2: .word   caravan_net_data\n"
    "   .text\n");
