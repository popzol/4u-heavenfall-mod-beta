/* The town's half of a hall with both games (online.c has the messages).
 *
 *   0x240130  FUN_002400a0's `bl FUN_00c1eb84`, the Guild Card a member sends to the hall after the join ->
 *             exclusives_online_card
 *   0x6B75F0  FUN_006b75d8's `bl FUN_0023eb60`, the copy of the Quest Board whose files go into the quest list ->
 *             exclusives_online_board
 *
 * His first card tells which game a member plays (online.c): his record is in our ids since. The town puts it on his hunter
 * and his Palico, who are here in what came before, and sends him our gear, our card and what we posted in his. One of our
 * game who had our gear in the form for an unknown one gets it as it is. */
#include "online.h"
#include "../../gameplay/caravan_hall/board_record.h"

/* The Quest Board: four sheets, [0] 0 for an empty one */
#define SHEETS 4
#define SHEET_SIZE 0x2058
#define SHEET_DATA 0x14                     /* the post's data (online.h) */
#define SHEET_QUEST 0x16                    /* the quest's number, */
#define SHEET_PLAYERS 0x2020                /* how many, */
#define SHEET_PLAYER 0x2024                 /* and each: [0] 1 for the one who posted it, + 4 his slot */
#define PLAYER_SIZE 12

GAME u32 card_book_update(u32 save, const u8 *card);                                     /* FUN_00c1eb84 */
GAME void session_player_message(u8 *session, u32 type, u8 *message, u32 received);      /* FUN_00247a3c */
GAME u32 lobby_index(u8 *session, u32 slot);                                             /* FUN_0024339c */
GAME void hall_cat_redress(u32 scene, u32 index, const u8 *compact);                     /* FUN_00a47160 */
GAME void gear_send(u8 *session);                                                        /* FUN_00247f40 */
GAME void guild_card_send_hall(u8 *session, u32 slot);                                   /* FUN_002482fc */
GAME void felyne_send(u8 *session);                                                      /* FUN_002454f8 */
GAME u8 *session_view(u8 *session);                                                      /* FUN_0023eb60 */
extern u32 lobby_scene;

/* His record as a gear message would have it: the game puts it on his hunter as it does with any. */
static void dress(u32 slot, const u8 *info)
{
    static const u8 body[] = {0, 1, 3, 4, 2, 6, 7};         /* where bytes [4] to [10] of the message are in the info */
    u8 gear[GEAR_SIZE] __attribute__((aligned(4)));
    u32 n;

    gear[1] = (u8)slot;
    gear[2] = TYPE_HALL;
    gear[3] = KIND_GEAR;
    for (n = 0; n < sizeof body; n++)
        gear[INFO_AT + n] = info[body[n]];
    mt_memcpy_any(gear + 0xC, info + 8, 0x10);
    mt_memcpy_any(gear + GEAR_REFS, info + INFO_REFS, 7 * REF_SIZE);
    mt_memcpy_any(gear + 0xE0, info + 0x184, 2);                /* his rank */
    session_player_message(session_control, TYPE_HALL, gear, 0);
}

/* Our post once more, its tickets in his ids: his console was given it when he came, before we knew his game. Only that
 * one: another posted since may be of those that the Caravan's filter keeps from him (caravan_net.c), and this send goes
 * past it. */
static void post_again(u32 slot)
{
    u8 *board = *(u8 **)(session_control + SESSION_BOARD);
    u32 own = *(const u32 *)(session_control + OWN_SLOT);
    const u8 *record = board + BOARD_RECORD + own * RECORD_STRIDE;

    exclusives_online.raw &= ~(1u << slot);
    if (board && record[RECORD_STATE] == STATE_POSTED &&
        *(const u16 *)(record + RECORD_KEY) == exclusives_online.raw_post)
        board_send_record(board, own, slot);
}

static void gear_again(u32 slot)
{
    u32 bit = 1u << slot;

    exclusives_online.unsure &= ~bit;
    exclusives_online.only = (u8)bit;
    gear_send(session_control);
    felyne_send(session_control);
    exclusives_online.only = 0;
    guild_card_send_hall(session_control, slot);
}

static void meet(u32 slot)
{
    const u8 *info = session_control + slot * MEMBER_SIZE + MEMBER_INFO;
    u32 bit = 1u << slot;

    exclusives_online.told |= bit;
    if (exclusives_online.undressed & bit) {
        exclusives_online.undressed &= ~bit;
        dress(slot, info);
        hall_cat_redress(lobby_scene, lobby_index(session_control, slot), info + (MEMBER_COMPACT - MEMBER_INFO));
    }
    gear_again(slot);
}

ARM u32 exclusives_online_card(u32 save, const u8 *card)
{
    u32 slot = card[1 - CARD_AT], kept = card_book_update(save, card);

    if (slot < MEMBERS && (exclusives_online.others & ~exclusives_online.told) >> slot & 1)
        meet(slot);
    else if (slot < MEMBERS && (exclusives_online.unsure & exclusives_online.known) >> slot & 1)
        gear_again(slot);
    if (slot < MEMBERS && (exclusives_online.known & exclusives_online.raw &
                           (exclusives_online.others | ~exclusives_online.pieces)) >> slot & 1)
        post_again(slot);
    COMES_BACK;
    return kept;
}

/* A remote post may still contain items missing here even when it needs no swap of pairs. */
static __attribute__((noinline)) void turn_quests(u8 *sheet)
{
    u32 k, n;

    for (k = 0; k < SHEETS; k++, sheet += SHEET_SIZE) {
        const u8 *player = sheet + SHEET_PLAYER;
        u32 own = *(const u32 *)(session_control + OWN_SLOT);

        if (*(u32 *)sheet == 0 || *(u16 *)(sheet + SHEET_QUEST) < WITH_FILE)
            continue;
        for (n = 0; n < MEMBERS && n < *(u32 *)(sheet + SHEET_PLAYERS); n++, player += PLAYER_SIZE)
            if (player[0] == 1 && player[4] < MEMBERS && player[4] != own) {
                u32 other = !sheet[SHEET_DATA + POST_TURNED] && (exclusives_online.others >> player[4] & 1);

                exclusives_online_loot(sheet + SHEET_DATA + POST_FILE, other);
                break;
            }
    }
}

/* The game copies the board anew for each reading: what is turned here only goes into the quest list. */
ARM u8 *exclusives_online_board(u8 *session)
{
    u8 *board = session_view(session);

    if (board)
        turn_quests(board);
    COMES_BACK;
    return board;
}
