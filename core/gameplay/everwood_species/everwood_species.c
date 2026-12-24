/* New species in the Everwood: the guard of the expedition records (A2). Every read of a rank's record that a hunt or
the expedition window starts from gets a copy
 * in which each species this build does not hold is its host (the monster it is copied from), or the empty entry when
 * the build knows no host for it (save/c/everwood_record.c); a record of species the build holds is read unchanged.
 * The save is never written: the draw's own read and write of the record (FUN_006ab4bc) stay the game's.
 *
 * The game functions it changes (everwood_species.py; canonical addresses, the version maps carry them):
 *   0xA6C944  FUN_00a6c234's `bl FUN_00c1e46c` (the map's expedition window)  -> everwood_record
 *   0x69B9FC  FUN_0069b504's `bl FUN_00c1e46c` (Low Rank's record)            -> everwood_record
 *   0x69BA28  FUN_0069b504's `bl FUN_00c1e46c` (High Rank's)                  -> everwood_record
 *   0x69BA54  FUN_0069b504's `bl FUN_00c1e46c` (G Rank's)                     -> everwood_record
 * The three set-up reads only in a build without posted expeditions: with them, expedition_post.c's expedition_record
 * holds those sites and calls everwood_guarded, as its post (expedition_post_send) does.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with everwood_species.ld; the guard's unit
 * save/c/everwood_record.c).
 */

#include "../../save/c/everwood_record.h"

typedef unsigned int u32;
typedef unsigned char u8;

#define RANKS 3                   /* the Everwood's three ranks: one guarded copy each */

/* The blocks (blocks.py): what this build holds (everwood_species.py species_data) and the guarded copies */
extern const struct everwood_species everwood_species;
extern u8 everwood_species_records[RANKS][EVERWOOD_RECORD_SIZE];
_Static_assert(sizeof(struct everwood_species) == 88, "blocks.py EVERWOOD_SPECIES_SIZE");

/* The game's (blocks.py GAME_SYMBOLS) */
extern u8 *expedition_record_of(u8 *save, u32 rank);                 /* FUN_00c1e46c: the rank's record */

/* The record of rank `rank` as this build plays it: the guarded copy of `record` in the rank's buffer, which stays
   until that rank's record is read again (the expedition window keeps the pointer while it is open). A rank past the
   three, or no record, is the game's own. */
u8 *everwood_guarded(const u8 *record, u32 rank)
{
    u8 *out;

    if (record == 0 || rank >= RANKS)
        return (u8 *)record;
    out = everwood_species_records[rank];
    everwood_clean(out, record, &everwood_species);
    return out;
}

/* A posted record (expedition_post.c's join gate, A4): 1 when it names a species this build does
   not hold, the guard's own test */
int everwood_lacks_species(const u8 *record)
{
    return everwood_lacks(record, &everwood_species);
}

/* 0xA6C944 (and the three set-up reads without posts): the save's record of the rank, guarded */
u8 *everwood_record(u8 *save, u32 rank)
{
    return everwood_guarded(expedition_record_of(save, rank), rank);
}
