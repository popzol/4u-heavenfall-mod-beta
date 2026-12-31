/* Expeditions posted as quests: the quest's network gates. FUN_0069b504 sets the quest word's bit 0x40000000 on every
expedition, and the
 * game reads that bit beside the room's test as "this quest is played alone": the console sets the quest up offline,
 * sends the room nothing, waits for no one, clears the room's answers to an arrival, offers no Shoutouts and never
 * withdraws its board post. A posted expedition set off from the board with a room up is one quest of the room:
 * these gates read it as a networked quest. The bit's other readers (the expedition's own rules: when arrivals come,
 * gathering, results, the Guild Quests it finds) keep it.
 *
 * The game functions it changes (expedition_post.py NET_TESTS and NET_CALLS; canonical addresses, the version maps
 * carry them): each `tst r0, #0x40000000` there becomes `bl expedition_net_tst` (the `ands` of FUN_006b1c48
 * `bl expedition_net_ands`; expedition_post_net.s) and each `bl FUN_0069aef8` there `bl expedition_local`:
 *   FUN_0069b384 (the quest scene's set-up: FUN_002b50d0 or FUN_002b4e50; the hunters' count), FUN_0069cd98 (an
 *   arrival's handshake: its step 1 clearing the members' answers, its step 6 waiting for them),
 *   FUN_0069f2f8, FUN_006a162c, FUN_006a92d0, FUN_006a9f74, FUN_006a9ff4, FUN_006ab1c8, FUN_006aba40 (the quest
 *   failed: the board post withdrawn; not the quest over, which each hunter's console reaches alone: B712), FUN_006ac148, FUN_006ad61c, FUN_006ad6a0, FUN_006b04e4,
 *   FUN_006b1c48, FUN_006b2830, FUN_006b5f44, FUN_006b7028, FUN_006bc3f0, FUN_006bc764, FUN_006bcb70 (story quest
 *   give-up withdrawing the board post: B1022); FUN_002466f8 and
 *   FUN_00244b10 (the quest messages' broadcast), FUN_006832c8, FUN_0068907c, FUN_0068545c (the room's members),
 *   FUN_0097e060, FUN_00661a30, FUN_006638d8, FUN_00696bc0, the quest scene's steps (0x65B9FC, 0x65BFF4; its end
 *   0x65C624: the board post withdrawn), FUN_00b670c0 and FUN_00610658 (the communication menu's Shoutouts).
 *
 * A teammate's cart: FUN_006a162c's answer 7 (the host's message to the room that a hunter
 * fainted, which every console handles) ends with `b FUN_006a1c30(quest manager, the fainted hunter)`; that branch
 * (expedition_post.py CART_SITE) becomes `b expedition_cart`. FUN_006a1c30's branch for the bit, made for a hunter alone,
 * counts every cart as the console's own: its own faints, "you fainted" and the cart music. expedition_cart answers a
 * teammate's cart there with the game's notice for a teammate, as FUN_006a1c30's networked branch does, and nothing
 * else: an expedition has no reward to cut and no faint limit.
 *
 * The arrivals: FUN_006bb458's call of FUN_006ae9bc (0x6BB834), the machine that decides when the next
 * large monster comes, goes to expedition_arrivals. Every console runs the machine on its own clock and its own rolls,
 * and only the host's spawns the monster and sends its record; a member of a posted expedition waits for that record.
 *
 * The bit is read through the game's own FUN_0069aef8; the machine's three fields, which MH4G keeps elsewhere, at the
 * offsets of expedition_qm_fields (expedition_post.py QM_FIELDS).
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with expedition_post_net.ld).
 */

#include "expedition_post.h"

extern struct expedition_post_state expedition_post_state;
extern u8 *game_control;                                    /* the variable holding the game control */
extern u32 game_online(const u8 *game);                     /* FUN_002b5ac8: the game is networked (a room is up) */
extern int quest_no_box_rewards(const u8 *manager);        /* FUN_0069aef8: the quest word's bit 0x40000000, 0/1 */
extern void quest_notice(u32 kind, u32 value);              /* FUN_005aa0f0(kind, value): a quest notice */
extern void quest_cart(u8 *manager, u32 hunter);            /* FUN_006a1c30(quest manager, hunter): a cart counted */

extern void quest_arrivals(u8 *manager);                    /* FUN_006ae9bc: the arrivals' machine, one frame */

#define GAME_HOST 0x2E              /* game control + 0x2E: the host's number in the room (s8; FUN_002afc38 moves it when
                                       the host leaves the quest), */
#define GAME_HUNTER 0x2F            /* + 0x2F: this console's hunter's (s8): the same on the host (FUN_00244754) */
#define NOTICE_TEAMMATE_CART 4      /* FUN_005aa0f0's kind 4: hunter `value` fainted (FUN_006a1c30, 0x6A1CD8) */

/* 1 while this quest is a posted expedition (45000-45002 or co-op story expedition 1250/1251) set off from the board
   (expedition_start, at every quest's start) and a room is up: the room plays it together */
int expedition_networked(void)
{
    return (expedition_post_state.valid || expedition_post_state.story) &&
           game_control != 0 && game_online(game_control) != 0;
}

/* The calls of FUN_0069aef8 at the gates: the bit, unless the quest is a posted expedition the room plays */
int expedition_local(const u8 *manager)
{
    return quest_no_box_rewards(manager) && !expedition_networked();
}

/* FUN_006a162c's answer 7, a hunter's cart told by the host: in a posted expedition the room plays, another hunter's
   cart shows the game's notice for a teammate; the console's own cart, and every other quest, go to FUN_006a1c30 */
void expedition_cart(u8 *manager, u32 hunter)
{
    if (quest_no_box_rewards(manager) && expedition_networked() && (int)hunter != (s8)game_control[GAME_HUNTER]) {
        quest_notice(NOTICE_TEAMMATE_CART, hunter);
        return;
    }
    quest_cart(manager, hunter);
}

/* Where the quest manager keeps the arrivals' machine's step, the next arrival's index and, by index, whether the host's
   record of that arrival came (message 0x10): the update's; the rebase writes a version's own */
enum { FIELD_STEP, FIELD_NEXT, FIELD_RECEIVED, FIELDS };
const volatile u32 expedition_qm_fields[FIELDS] = {0xAD1F, 0xE1EF, 0xE6A0};
enum { STEP_WAIT = 1, STEP_ROLL = 2, STEP_ARRIVE = 3 };     /* FUN_006ae9bc's steps: the time, the rolls, the arrival */

/* 0x6BB834: the arrivals' machine. A member of a posted expedition the room plays neither waits out the time nor rolls:
   it stays at the first step until the host's record of the next arrival comes, then arrives with it. So every console
   takes the host's moment, and a member the room makes the host (the host left) still has the next arrival to make */
void expedition_arrivals(u8 *manager)
{
    u8 *step = manager + expedition_qm_fields[FIELD_STEP];

    if (quest_no_box_rewards(manager) && expedition_networked() && game_control[GAME_HOST] != game_control[GAME_HUNTER] &&
        (*step == STEP_WAIT || *step == STEP_ROLL)) {
        if (!manager[expedition_qm_fields[FIELD_RECEIVED] + manager[expedition_qm_fields[FIELD_NEXT]]])
            return;
        *step = STEP_ARRIVE;
    }
    quest_arrivals(manager);
}
