/* A Guild Quest's record: which records the retail game accepts (guild_quest_record.h;
 * section 4.1). The twin of core/save/guild_quest_record.py. */

#include "guild_quest_record.h"
#include "guild_quest_tables.h"

#define RANKS 3

struct retail_range {
    uint8_t species;
    uint8_t levels[2 * RANKS];      /* the lowest and the highest level of each rank; 0, 0: none */
};

/* The lowest and the highest initial level the game's tables give `species` in `rank`; 0 when they give none */
static int retail_range(uint32_t species, uint32_t rank, uint32_t *low, uint32_t *high)
{
    static const struct retail_range ranges[GUILD_RETAIL_SPECIES] = GUILD_RETAIL_RANGES;

    for (uint32_t k = 0; k < GUILD_RETAIL_SPECIES; k++)
        if (ranges[k].species == species && ranges[k].levels[2 * rank] != 0) {
            *low = ranges[k].levels[2 * rank];
            *high = ranges[k].levels[2 * rank + 1];
            return 1;
        }
    return 0;
}

int guild_block_retail_storable(const uint8_t *block, uint32_t level)
{
    uint32_t rank = level <= GUILD_RETAIL_LOW_MAX ? 0 : level <= GUILD_RETAIL_HIGH_MAX ? 1 : 2;
    uint32_t second = guild_block_species(block, 1), low, high;

    if (!retail_range(guild_block_species(block, 0), rank, &low, &high))
        return 0;
    if (second & 0xFF) {
        uint32_t other_low = 0xFF, other_high = 0;

        retail_range(second, rank, &other_low, &other_high);
        low = (low + other_low) >> 1;
        high = (high + other_high) >> 1;
    }
    return level >= low && level <= high;
}

int guild_record_retail_storable(const uint8_t *record)
{
    return guild_block_retail_storable(record + GQ_BLOCK_AT, record[GQ_INITIAL_LEVEL_AT]);
}
