/* Expeditions posted as quests: the quest's part. A posted expedition plays the
 * poster's record, and the rare bit of the poster's rank, on every console; the quest asks the game for that bit
 * through the calls below, which the town's block (expedition_post.c) answered with the poster's.
 *
 * After the quest, FUN_006ab4bc (each rank's record made anew, after every quest not given up) resets the played
 * rank's level to 0 when that rank's rare bit is set, adds the level-up, then writes a new record and rare bit over the
 * save's. A hunter who joined another hunter's post keeps their own record of the rank instead, its level only raised:
 * the result's rare read answers 0 for them (no reset), its record write keeps only the level (byte 0: the level-up
 * stays) and its rare-bit write is skipped. The poster, the solo expedition and every other rank go as the game does.
 *
 * The game functions it changes (expedition_post.py; canonical addresses, the version maps carry them):
 *   0x25A77C  FUN_0025a698's `bl FUN_00c22b5c` (the forest's first quest mark)   -> expedition_rare
 *   0x25A7D4  FUN_0025a698's `bl FUN_00c22b5c` (the second)                       -> expedition_rare
 *   0x25A834  FUN_0025a698's `bl FUN_00c22b5c` (the third)                        -> expedition_rare
 *   0x6AB62C  FUN_006ab4bc's `bl FUN_00c22b5c` (the result's level reset)         -> expedition_result_rare
 *   0x6AB79C  FUN_006ab4bc's `bl FUN_0010ed68` (the new record written)           -> expedition_result_record
 *   0x6AB7AC  FUN_006ab4bc's `bl FUN_00c23400` (the new rare bit written)         -> expedition_result_rare_bit
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with expedition_post_quest.ld).
 */

#include "expedition_post.h"

#define RECORD_LEVEL 0                                      /* the record's expedition level (0-4) */

extern struct expedition_post_state expedition_post_state;
extern u8 *save_control;                                    /* the variable holding the save object */
extern int expedition_rare_of(u8 *save, u32 rank);          /* FUN_00c22b5c(save, rank): the rank's rare bit */
extern void expedition_rare_put(u8 *save, u32 rank, u32 rare);  /* FUN_00c23400: the rank's rare bit written */
extern u8 *expedition_record_of(u8 *save, u32 rank);        /* FUN_00c1e46c: the rank's record */
extern void mem_copy(void *to, const void *from, u32 length);   /* FUN_0010ed68 */

/* The rank's rare bit: the poster's while this quest is a posted expedition of that rank, else the save's */
int expedition_rare(u8 *save, u32 rank)
{
    const struct expedition_post_state *s = &expedition_post_state;

    if (s->valid && rank == s->rank)
        return s->rare;
    return expedition_rare_of(save, rank);
}

/* This quest is a posted expedition of `rank` that another hunter posted and this console joined */
static int joined(const struct expedition_post_state *s, u32 rank)
{
    return s->valid && s->joined && rank == s->rank;
}

/* 0x6AB62C: the result's rare read, which resets the played rank's level to 0 when set: 0 for a joiner's rank (its
   level is never reset by the poster's rare record, or on a joined story expedition 1250/1251 by the joiner's own
   unplayed Low Rank rare bit), else as expedition_rare */
int expedition_result_rare(u8 *save, u32 rank)
{
    const struct expedition_post_state *s = &expedition_post_state;

    if (joined(s, rank) || (s->story && s->joined && rank == 0))
        return 0;
    return expedition_rare(save, rank);
}

/* 0x6AB79C: the result writes the rank's new record (0x107 bytes from its stack) over the save's: a joiner's rank keeps
   its own record and takes the new one's level alone (byte 0: the level-up, never the reset) */
void expedition_result_record(u8 *to, const u8 *from, u32 length)
{
    const struct expedition_post_state *s = &expedition_post_state;

    if (s->valid && s->joined && save_control != 0 && to == expedition_record_of(save_control, s->rank)) {
        to[RECORD_LEVEL] = from[RECORD_LEVEL];
        return;
    }
    mem_copy(to, from, length);
}

/* 0x6AB7AC: the result writes the rank's new rare bit: a joiner's rank keeps its own */
void expedition_result_rare_bit(u8 *save, u32 rank, u32 rare)
{
    if (joined(&expedition_post_state, rank))
        return;
    expedition_rare_put(save, rank, rare);
}
