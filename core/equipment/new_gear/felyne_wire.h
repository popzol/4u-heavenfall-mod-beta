/* Which Palico pieces a plain copy of the game lacks (felyne_wire.py table(): block felyne_wire_table, in every build).
 * Read by the messages (felyne_wire.c) and by the save (../../gameplay/felyne_save/felyne_save.c). */
#ifndef FELYNE_WIRE_H
#define FELYNE_WIRE_H

#if !defined(WIRE_LACKED) || !defined(WIRE_STARTER) || !defined(WIRE_KINDS)
#error "built with the macros of blocks/felyne_wire.py WIRE_DEFINES"
#endif

struct felyne_wire_table {
    unsigned char count[WIRE_KINDS];        /* weapon, body, head: the game's pieces */
    unsigned char limit[WIRE_KINDS];        /* the first id this build lacks */
    unsigned char lacked_at[WIRE_KINDS + 1];    /* a kind's ids below the count whose model a plain MH4U lacks */
    unsigned char lacked[];
};
extern const struct felyne_wire_table felyne_wire_table;

#endif
