/* The default dyes of the exclusive armor pieces that wear another one per gender, or one the base's palette lacks
 * (core/equipment/exclusives/dyes.py). The game takes a piece's default
 * from its record, one for both genders, in FUN_002f869c(out, manager, piece). The four calls of it for an armor piece
 * come here instead: FUN_002f7a18's two, which write a piece's colour as it is made, and the two that colour a part's
 * model while the piece keeps its default (dyes.s), by the gender of the hunter who wears it.
 *
 * Build: tools/build/build_code_space.py. */
#include "../../game/executable/save_layout.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define GENDER 0x18                 /* in the save data: 1 female */

struct exclusive_dye {
    u16 id;
    u8 type, female;                /* type 0: the end */
    u8 rgb[3];
    u8 unused;
};

extern const struct exclusive_dye exclusive_dyes[DYES];
extern u8 *save_control;
extern void equip_default_color(u32 *out, void *manager, const u8 *piece);

/* The default colour (RGB from the low byte up, opaque) of a piece on a hunter of that gender. */
void exclusive_dye_worn(u32 *out, void *manager, const u8 *piece, u32 female)
{
    const struct exclusive_dye *d;

    for (d = exclusive_dyes; d < exclusive_dyes + DYES && d->type; d++)
        if (d->type == piece[0] && d->id == *(const u16 *)(piece + 2) && d->female == (female != 0)) {
            *out = d->rgb[0] | (u32)d->rgb[1] << 8 | (u32)d->rgb[2] << 16 | 0xFF000000u;
            return;
        }
    equip_default_color(out, manager, piece);
}

/* The same for a piece the player's hunter gets. */
void exclusive_dye_own(u32 *out, void *manager, const u8 *piece)
{
    exclusive_dye_worn(out, manager, piece, save_control[SAVE_DATA + GENDER]);
}
