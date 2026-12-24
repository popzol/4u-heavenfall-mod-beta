/* The Everwood record's guard (everwood_record.h; A2).
 * The twin of core/save/everwood_record.py. */

#include "everwood_record.h"

static uint32_t species_at(const uint8_t *record, uint32_t entry)
{
    const uint8_t *at = record + EVERWOOD_ENTRY_AT + entry * EVERWOOD_ENTRY_SIZE;

    return (uint32_t)at[0] | (uint32_t)at[1] << 8 | (uint32_t)at[2] << 16 | (uint32_t)at[3] << 24;
}

static void swap_bytes(uint8_t *a, uint8_t *b, uint32_t length)
{
    for (uint32_t i = 0; i < length; i++) {
        uint8_t t = a[i];

        a[i] = b[i];
        b[i] = t;
    }
}

int everwood_holds(const struct everwood_species *species, uint32_t id)
{
    uint32_t bit = id - EVERWOOD_FIRST_NEW;

    if (id < EVERWOOD_FIRST_NEW)
        return 1;
    return bit < EVERWOOD_NEW_IDS && (species->built[bit >> 3] >> (bit & 7) & 1);
}

int everwood_lacks(const uint8_t *record, const struct everwood_species *species)
{
    for (uint32_t entry = 0; entry < EVERWOOD_ENTRIES; entry++)
        if (!everwood_holds(species, species_at(record, entry)))
            return 1;
    return 0;
}

int everwood_clean(uint8_t *out, const uint8_t *record, const struct everwood_species *species)
{
    static const uint8_t empty[EVERWOOD_ENTRY_SIZE] = EVERWOOD_EMPTY_ENTRY;
    int replaced = 0, first_emptied = 0;

    if (out != record)
        for (uint32_t i = 0; i < EVERWOOD_RECORD_SIZE; i++)
            out[i] = record[i];
    for (uint32_t entry = 0; entry < EVERWOOD_ENTRIES; entry++) {
        uint8_t *at = out + EVERWOOD_ENTRY_AT + entry * EVERWOOD_ENTRY_SIZE;
        uint32_t id = species_at(out, entry), host;

        if (everwood_holds(species, id))
            continue;
        replaced++;
        host = id < EVERWOOD_ID_LIMIT ? species->host[id - EVERWOOD_FIRST_NEW] : EVERWOOD_NO_HOST;
        if (host != EVERWOOD_NO_HOST && host < EVERWOOD_FIRST_NEW) {
            at[0] = (uint8_t)host;              /* the u32 alone: every other byte of the entry stays */
            at[1] = at[2] = at[3] = 0;
            continue;
        }
        for (uint32_t i = 0; i < EVERWOOD_ENTRY_SIZE; i++)
            at[i] = empty[i];
        if (entry == 0)
            first_emptied = 1;
    }
    if (first_emptied && species_at(out, 1) != 0) {
        swap_bytes(out + EVERWOOD_ENTRY_AT, out + EVERWOOD_ENTRY_AT + EVERWOOD_ENTRY_SIZE, EVERWOOD_ENTRY_SIZE);
        swap_bytes(out + EVERWOOD_AREAS_AT, out + EVERWOOD_AREAS_AT + EVERWOOD_AREA_SIZE, EVERWOOD_AREA_SIZE);
    }
    return replaced;
}
