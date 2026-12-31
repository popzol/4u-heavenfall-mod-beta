/* The "ever obtained" marks of the exclusive items (core/equipment/exclusives/marks.py). The save has one bit per item
id (data + 0xF220) and the bits of the empty ids
 * are lent to the ported monsters' materials, so an exclusive item, which takes an empty id, is marked on a bit of its
 * own in the free end of the sets block instead. exclusive_item_ids holds the run's items, each at its place's index
 * (0: that place's item is the base game's own here, so the game's bit is its mark).
 *
 *   FUN_00c1ac90(save, data, item), which marks an item as obtained: its second instruction asks exclusive_item_mark
 *       for the item to go on with, 0 (the game then marks nothing) when it was one of ours.
 *   FUN_00c1bef8(save, data, item), whether an item was obtained once: its second instruction asks
 *       exclusive_item_marked first and answers with it unless it is -1.
 *
 * The stubs are item_marks.s. Build: tools/build/build_code_space.py. */
#include "../../game/executable/save_layout.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#if !defined(ITEM_MARKS) || !defined(ITEM_MARKS_AT)
#error "item_marks.c is built with the macros of exclusives/room.py ITEM_MARK_DEFINES"
#endif

extern const u16 exclusive_item_ids[ITEM_MARKS];

/* The place of one of the run's exclusive items, ITEM_MARKS for any other. */
static u32 place_of(u32 item)
{
    u32 n;

    for (n = 0; n < ITEM_MARKS; n++)
        if (item && exclusive_item_ids[n] == item)
            break;
    return n;
}

/* Marks `item` if it is one of ours, and gives the item the game's function goes on with. */
u32 exclusive_item_mark(u8 *data, u32 item)
{
    u32 n = place_of(item);

    if (n >= ITEM_MARKS)
        return item;
    data[ITEM_MARKS_AT + save_layout.sets + (n >> 3)] |= (u8)(1 << (n & 7));
    return 0;
}

/* Whether one of ours was obtained once (1 or 0), -1 for any other item. */
int exclusive_item_marked(const u8 *data, u32 item)
{
    u32 n = place_of(item);

    if (n >= ITEM_MARKS)
        return -1;
    return data[ITEM_MARKS_AT + save_layout.sets + (n >> 3)] >> (n & 7) & 1;
}
