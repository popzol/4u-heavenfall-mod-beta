/* The save's marks of the Felyne pieces past the window (core/equipment/new_gear/felyne_marks.py). The game keeps a
Felyne piece's marks (had it once, seen, new) on bit
 * base[type] + id of three bit arrays, a window of 200 ids per type (base 0 body, 200 head, 400 weapon); none of its
 * four places that compute a mark bounds the id, so an id of 200 or more marks the next type's bits or the
 * quest-cleared bits after the arrays. Each place has a stub where it adds the base to the id (felyne_marks.s): it
 * asks felyne_mark_bit for the bit to use.
 *
 * Changes, through the stubs: FUN_00c1e998 (get), FUN_00c1fadc (set), FUN_00c226dc (clear) and FUN_00c23500 (puts a
 * piece in the Felyne's box and marks it had) use the bit felyne_mark_bit gives instead of base + id, which may be one
 * of the hunters' equipment arrays, and do nothing (get answers 0) when it gives none.
 *
 * felyne_marks_table (written by felyne_marks.py): per array, the first bit of the equipment array counted from the
 * Felynes' array of the same mark; per kind, the ids marked there and where their bits are in the entries, and its
 * first bit in the region of the sets block (new_weapon_room.MARK_REGION_AT: three arrays of FELYNE_REGION_SUB bytes,
 * a mark each), where the FELYNE_REGION_IDS ids after them are marked, one bit of FELYNE_KINDS each.
 *
 * FUN_00c234e4, which clears every "new" mark of the Felynes, ends with its memclr in felyne_marks_clear_new: the
 * region's too (the equipment's are cleared with them: FUN_00a1c620).
 */
#include "../../game/executable/save_layout.h"

typedef unsigned int u32;
typedef unsigned short u16;

#if !defined(FELYNE_WINDOW) || !defined(FELYNE_SPILL_BASE) || !defined(FELYNE_SPILL) || !defined(FELYNE_SPILL_TOP) || \
    !defined(FELYNE_KINDS) || !defined(FELYNE_ARRAYS) || !defined(FELYNE_ARRAY) || !defined(FELYNE_ARRAY_SIZE) || \
    !defined(FELYNE_REGION) || !defined(FELYNE_REGION_SUB) || !defined(FELYNE_REGION_FROM) || !defined(FELYNE_REGION_IDS)
#error "felyne_marks.c is built with the macros of felyne_data.MARK_DEFINES"
#endif

#define FELYNE_NO_BIT (-0x7FFFFFFF - 1)     /* no bit: the stubs leave by the function's own way out */
#define FELYNE_NEW 2                        /* the "new" mark's array */

extern void *memory_clear(void *dst, unsigned size);

struct felyne_kind {
    u16 base;           /* the kind's first bit in the Felynes' arrays (the game's table) */
    u16 first;          /* its first id marked in the equipment arrays */
    u16 count;          /* its ids marked there */
    u16 at;             /* the first of their entries */
    u16 region;         /* the kind's first bit in the region's arrays */
    u16 unused;
};

struct felyne_marks_table {
    int gear[FELYNE_ARRAYS];                /* the equipment array's first bit, from the Felynes' array's */
    struct felyne_kind kinds[FELYNE_KINDS];
    u16 bits[];                             /* an equipment bit per id */
};

extern const struct felyne_marks_table felyne_marks_table;

/* The bytes from the Felynes' array `array` to the region's array of the same mark. */
static int region_from_array(u32 array)
{
    return FELYNE_REGION + save_layout.sets + (int)(array * FELYNE_REGION_SUB) - FELYNE_ARRAY -
           (int)(array * FELYNE_ARRAY_SIZE);
}

/* The bit of a piece whose id is `id`, whose type's first bit is `base` (the game's table) and whose mark is in array
 * `array` (0 had it once, 1 seen, 2 new), counted from the first bit of the Felynes' array of that mark: base + id
 * inside the window; for a weapon id past it within the spill, the heads' window's bits counting down from its last;
 * from the kind's first id on the equipment arrays, its bit there (negative: those arrays lie before); then the
 * region's; FELYNE_NO_BIT for any other id. */
int felyne_mark_bit(u32 id, int base, u32 array)
{
    u32 k, n;

    for (k = 0; k < FELYNE_KINDS; k++) {
        const struct felyne_kind *kind = &felyne_marks_table.kinds[k];

        if (kind->base != base)
            continue;
        if (id < kind->first) {
            if (id < FELYNE_WINDOW)
                return base + (int)id;
            n = id - FELYNE_WINDOW;
            if (base == FELYNE_SPILL_BASE && n < FELYNE_SPILL)
                return FELYNE_SPILL_TOP - (int)n;
            return FELYNE_NO_BIT;
        }
        n = id - kind->first;
        if (array >= FELYNE_ARRAYS)
            return FELYNE_NO_BIT;
        if (n < kind->count)
            return felyne_marks_table.gear[array] + (int)felyne_marks_table.bits[kind->at + n];
        n -= kind->count;
        if (n < FELYNE_REGION_IDS)
            return region_from_array(array) * 8 + (int)(kind->region + n * FELYNE_KINDS);
        return FELYNE_NO_BIT;
    }
    return FELYNE_NO_BIT;
}

/* FUN_00c234e4's clear of the Felynes' whole "new" array (its tail call of memory_clear(array, size) comes here): the
 * game's clear, then the region's bytes from the Felynes' first bit on (a byte's own: FELYNE_REGION_FROM / 8). */
void felyne_marks_clear_new(unsigned char *array, u32 size)
{
    memory_clear(array, size);
    memory_clear(array + region_from_array(FELYNE_NEW) + FELYNE_REGION_FROM / 8,
              FELYNE_REGION_SUB - FELYNE_REGION_FROM / 8);
}
