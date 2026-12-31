/* A stored Guild Quest (sections 3.6, 4.1 and 5): the 0x130 bytes the save, the card file and StreetPass keep for one
 * quest. The places every reader of Heavenfall needs, the one test of a guaranteed shiny quest, when two records are
 * the same quest, and which records the retail game accepts. Shared by the game (the award and the guards of
 * core/gameplay/guild_quests/, caravan_net.c) and the programs (the export and Bring: heav.c); the twin of
 * core/save/guild_quest_record.py.
 *
 * Freestanding: static functions over bytes (no struct read off a word: a real 3DS faults on some), no libc, no
 * globals; the only data is the table of the game's ranges in guild_quest_record.c.
 *
 * A stored record and the record a quest is built from (0x128 bytes) both hold the layout block at GQ_BLOCK_AT: five
 * monster entries of GQ_ENTRY_SIZE bytes, each starting with its u32 species. A stored record ends with its initial
 * and its current level. */

#ifndef HEAVENFALL_GUILD_QUEST_RECORD_H
#define HEAVENFALL_GUILD_QUEST_RECORD_H

#include <stdint.h>

#define GQ_RECORD_SIZE      0x130
#define GQ_FOUNDER_AT       0x00    /* the founder's name, 24 bytes */
#define GQ_FOUNDER_SIZE     0x18
#define GQ_STAMP_AT         0x18    /* the acquisition stamp, 8 bytes */
#define GQ_STAMP_SIZE       8
#define GQ_BLOCK_AT         0x20    /* the layout block, 0x108 bytes (the game copies 0x107 of them) */
#define GQ_BLOCK_SIZE       0x108
#define GQ_BLOCK_ENTRY_AT   0x08    /* in the block: five mib-style monster entries, GQ_ENTRY_SIZE each */
#define GQ_ENTRY_AT         (GQ_BLOCK_AT + GQ_BLOCK_ENTRY_AT)       /* the same in the record */
#define GQ_ENTRY_SIZE       0x28
#define GQ_ENTRY_FORCE      0x0E    /* an entry's byte Heavenfall reads: bit 0 forces a shiny monster (bits 1-7: 0) */
#define GQ_FORCE_SHINY      1u
#define GQ_BLOCK_FORCE_AT   (GQ_BLOCK_ENTRY_AT + GQ_ENTRY_FORCE)    /* in the block: monster 0's byte, + 0x16 */
#define GQ_BLOCK_SECOND_AT  (GQ_BLOCK_ENTRY_AT + GQ_ENTRY_SIZE)     /* in the block: monster 1's entry, + 0x30 */
#define GQ_INITIAL_LEVEL_AT 0x128   /* the level the quest was founded at */
#define GQ_LEVEL_AT         0x129   /* the current level, 1-140; 0: an empty slot */

/* 1 when the slot holds a quest */
static inline int guild_quest_used(const uint8_t *record)
{
    return record[GQ_LEVEL_AT] != 0;
}

/* Entry `entry`'s u32 species of a layout block */
static inline uint32_t guild_block_species(const uint8_t *block, uint32_t entry)
{
    const uint8_t *at = block + GQ_BLOCK_ENTRY_AT + entry * GQ_ENTRY_SIZE;

    return (uint32_t)at[0] | (uint32_t)at[1] << 8 | (uint32_t)at[2] << 16 | (uint32_t)at[3] << 24;
}

/* The one definition of the guarantee: 1 when a layout block guarantees a shiny monster 0, which is the forced-shiny
 * bit of monster 0's entry and no monster 1 (its entry's first word, the id, is zero). A block with the bit and a
 * second monster is an ordinary quest. Every reader of the bit (the award, the spawn, every list, filter and reward
 * test) asks this, or guild_record_guaranteed below */
static inline int guild_block_guaranteed(const uint8_t *block)
{
    return (block[GQ_BLOCK_FORCE_AT] & GQ_FORCE_SHINY) != 0 && guild_block_species(block, 1) == 0;
}

/* ... of a record, stored or the one a quest is built from */
static inline int guild_record_guaranteed(const uint8_t *record)
{
    return guild_block_guaranteed(record + GQ_BLOCK_AT);
}

/* 1 when two records are the same quest: the same stamp, layout block and founder. Two awards of one expedition can
 * share a stamp (its last bits are random and the game does not compare them when it founds a quest), so the block
 * and the founder count too. The level and the bytes after it are not compared: a quest levels up. */
static inline int guild_quest_same(const uint8_t *a, const uint8_t *b)
{
    uint32_t i;
    for (i = 0; i < GQ_BLOCK_AT + GQ_BLOCK_SIZE; i++)       /* the founder, the stamp and the block */
        if (a[i] != b[i])
            return 0;
    return 1;
}

/* 1 when the retail game's check of a Guild Quest (FUN_006b51b4) accepts the monsters of a layout block at the initial
 * level `level`: its last part, the rank tables, as its code decides. Monster 0's whole u32 species must be one of the
 * game's own species in the level's rank; with a second monster (the low byte of entry 1's species is not 0) the two
 * ranges are averaged, a monster 1 the tables do not name counting as lowest 0xFF and highest 0; the level must lie in
 * the range. The other parts of the check (the areas, the monsters' areas) are the same in every build */
int guild_block_retail_storable(const uint8_t *block, uint32_t level);

/* ... of a stored record: its block at its initial level. 0 for an empty slot */
int guild_record_retail_storable(const uint8_t *record);

#endif
