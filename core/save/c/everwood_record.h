/* The Everwood's expedition record and its guard:
 * the copy of a record in which every species the build does not hold is replaced, so that a build meets only
 * records its own draw could make. Shared by the game (core/gameplay/everwood_species/everwood_species.c, at the
 * quest's set-up, the expedition window and the post) and the programs (the export and Bring); the twin of
 * core/save/everwood_record.py.
 *
 * Freestanding: no libc, no globals, no data of its own but the empty entry, byte-wise access.
 *
 * A record (0x108 bytes; save data + 0xE8A8 + 0x108 * rank, userN + 0xE8B0 + 0x108 * rank) holds five monster
 * entries of 0x28 bytes at +0x08, each starting with its u32 species, and their per-monster records of 7 bytes at
 * +0xD0. */

#ifndef HEAVENFALL_SAVE_EVERWOOD_RECORD_H
#define HEAVENFALL_SAVE_EVERWOOD_RECORD_H

#include <stdint.h>

#define EVERWOOD_RECORD_SIZE 0x108
#define EVERWOOD_ENTRIES 5
#define EVERWOOD_ENTRY_AT 0x08        /* entry k at +0x08 + 0x28 k, its u32 species first */
#define EVERWOOD_ENTRY_SIZE 0x28
#define EVERWOOD_AREAS_AT 0xD0        /* entry k's per-monster record at +0xD0 + 7 k */
#define EVERWOOD_AREA_SIZE 7
#define EVERWOOD_FIRST_NEW 124        /* new_id_data.FIRST_NEW_ID: the game knows species 0-123 */
#define EVERWOOD_ID_LIMIT 200         /* new_id_data.ID_LIMIT */
#define EVERWOOD_NEW_IDS (EVERWOOD_ID_LIMIT - EVERWOOD_FIRST_NEW)
#define EVERWOOD_NO_HOST 0            /* a host table's entry of an id whose host is not known */

/* The empty entry: the 0x28 bytes the draw starts every entry from (the executable's 0xFC9530, MH4G's 0xF9B038):
 * species 0 (none), u32 1, area 0xFF, 7 at +0x0A, the rest 0 */
#define EVERWOOD_EMPTY_ENTRY {0, 0, 0, 0, 1, 0, 0, 0, 0xFF, 0, 7}

/* What a build holds (the game's block everwood_species, core/gameplay/everwood_species/everwood_species.py
 * species_data): bit (id - 124) of `built` set for each species the build has; `host` [id - 124] the species that id is
 * copied from (EVERWOOD_NO_HOST: none known) */
struct everwood_species {
    uint8_t built[(EVERWOOD_NEW_IDS + 7) / 8];
    uint8_t host[EVERWOOD_NEW_IDS];
    uint8_t pad[2];
};
_Static_assert(sizeof(struct everwood_species) == 88, "everwood_species.py SPECIES_SIZE");

/* 1 when the build holds `species`: one of the game's (below 124) or a bit of `built` */
int everwood_holds(const struct everwood_species *species, uint32_t id);

/* 1 when `record` names a species the build does not hold (the guard would replace it; the join gate's test, docs/game/
 * everwood.md), else 0 */
int everwood_lacks(const uint8_t *record, const struct everwood_species *species);

/* `record` (EVERWOOD_RECORD_SIZE bytes) into `out` (the same size, or `record` itself), each species the build does not
 * hold replaced: by its host when the table knows it (the u32 alone), else by the empty entry; then, if entry 0 became
 * empty that way and entry 1 is not empty, entries 0 and 1 swap with their per-monster records (the draw's own rule
 * when monster 1 drew none). Returns the number of entries replaced (0: `out` is `record` byte for byte). */
int everwood_clean(uint8_t *out, const uint8_t *record, const struct everwood_species *species);

#endif
