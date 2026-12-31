/* Edit Character and Edit Palico: what the box's lines (edit_box.c, the town's pack), the
 * trip to the character creation and back (edit_trip.c, resident) and the patch (edit_character.py) share. */
#ifndef EDIT_CHARACTER_H
#define EDIT_CHARACTER_H

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

enum edit_who { EDIT_NONE, EDIT_HUNTER, EDIT_PALICO, EDIT_LINES = EDIT_PALICO };

/* Why a line is closed now (edit_closed): 0 it is open, else a place of edit_data.closed + 1 */
enum edit_reason { EDIT_OPEN, EDIT_ONLINE, EDIT_QUEST, EDIT_PALICO_AWAY, EDIT_REASONS = EDIT_PALICO_AWAY };

enum { EDIT_SWAPS = 5, EDIT_FINISH_ARMOR = 1, EDIT_FINISH_NAME = 2, EDIT_NO_MESSAGE = 0xFFFF };

struct edit_swap {              /* one of CharMake's messages, and the one an edit shows in its place */
    u16 game, ours;
};

/* The block edit_character_data: numbers alone (edit_character.py data_block). Lines and texts by enum edit_who - 1. */
struct edit_data {
    u16 row[EDIT_LINES], help[EDIT_LINES];                  /* ItemBox: a line of the list, its help */
    u16 closed[EDIT_REASONS];                               /* ItemBox: the help of a closed line, by its reason */
    u16 first_choice;                                       /* our first line in the list: 5, or 6 after Remove Layered Gear */
    struct edit_swap swap[EDIT_LINES][EDIT_SWAPS];          /* CharMake; a place of no use has EDIT_NO_MESSAGE twice */
    u16 finish[4];                                          /* CharMake: the hunter's last question, by EDIT_FINISH_* bits */
    u32 list_group, row_text[EDIT_LINES];                   /* ui406: the list's group and our lines' texts (name hashes) */
};
extern const struct edit_data edit_character_data;

/* edit_trip.c, resident */
u32 edit_closed(u32 who);       /* enum edit_reason: whether the line of `who` is closed now, and why */
void edit_ask(u32 who);         /* the player chose an open line: the box closes, and the trip starts once the town may be left */

#endif
