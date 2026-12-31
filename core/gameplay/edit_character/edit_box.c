/* The two lines at the end of Change Appearance's list, Edit Character and Edit Palico. They are the last choices of
the item box menu's line 6, from edit_character_data.first_choice: after the
 * game's five, and after Remove Layered Gear when the mod has it. Their panes are in the layout (rows.py); the texts,
 * the grey of a closed line and the help are written here, after the game's own drawing of the menu.
 *
 * Hooks (ARM, below; edit_box.py SITES). None is one of Layered Gear's (layered_equipment.py BOX_*), whose stubs run
 * before these on the same path, and a menu whose line 6 is the Layered Gear line never opens a column of choices:
 *   edit_box_count  0xA46768  "mov r0, #1", FUN_00a46694 (the menu's input) after the opened line's count was stored:
 *                   line 6's gets our two
 *   edit_box_key    0xA468C4  "ldr r0, [sl]", FUN_00a46694 where every A on a choice is accepted (the decide sound,
 *                   return 1): a closed line of ours is refused there, before anything begins
 *   edit_box_taken  0x9CA0A4  "mov r1, r4", FUN_009c9ee0 (the box's frame) with a choice accepted: ours is asked for,
 *                   and the box closes as when an event closes it (0x9C9FB8), its menu still up
 *   edit_box_drawn  0x9FD8D4  "b 0x9FD96C", FUN_009fd87c after its call of the menu's commands (FUN_00a55a20)
 */

#include "edit_character.h"
#include "../../interface/screen_kit/screen_kit.h"

#define STR2(x) #x
#define STR(x) STR2(x)

GAME void text_lobby(void *ref, u32 file, u32 message);                         /* FUN_005a882c */
GAME void sets_help_line(u32 frame, u32 kind, u32 file, u32 message);           /* FUN_00589e2c */
GAME void sound_play(u32 manager, u32 sound);                                   /* FUN_0031294c */
extern u32 sound_control;

#define MENU_LINE 6              /* the box menu (scene + 0xE8B8): the cursor's line, */
#define MENU_CHOICE 7            /* its choice in the line's list, */
#define MENU_COLUMN 9            /* the column it is in (1: the list of choices), */
#define MENU_CHOICES 0xB         /* the choices of the line opened, */
#define MENU_FRAME 0x1D54        /* the frame object of the help line, */
#define MENU_QUEUE 0x1D64        /* the commands of this frame: a byte each, then a word each from + 8, */
#define MENU_QUEUED 0x1D8C       /* and how many */
#define QUEUE_ROOM 8
#define CMD_SHOW 2               /* the menu drawn */
#define CMD_CURSOR 3             /* the cursor on its line, and the help */
#define WORD_CHOICES 2           /* a command's word: the opened line's choices */
#define APPEARANCE_LINE 6        /* Change Appearance */
#define ADDED 2                  /* EDIT_LINES, for the assembler */
#define HELP_LOBBY 1             /* the help's kind: a message of the town's files */
#define ITEMBOX 0x16             /* ItemBox among them */
#define SOUND_REFUSED 3
#define TX_COLOUR 14             /* a text's data, and its holder's: the colour FUN_00588124 and FUN_00588414 write, */
#define HOLDER_COLOUR 6
#define COLOUR_OPEN 0xFFF0F0F0   /* the game's of a choice open */
#define COLOUR_CLOSED 0xFF646464 /* and closed */

#define D edit_character_data

_Static_assert(ADDED == EDIT_LINES, "the lines added to the list");

/* The line of ours the cursor is on (enum edit_who), or EDIT_NONE. */
static u32 line_of(const u8 *menu)
{
    u32 line = menu[MENU_CHOICE] - D.first_choice;
    return menu[MENU_LINE] == APPEARANCE_LINE && menu[MENU_COLUMN] == 1 && line < EDIT_LINES ? line + 1 : EDIT_NONE;
}

/* A on a choice, about to be accepted: 1 when it is a closed line of ours (the game's refusal sound). The cursor's
   command is asked for again, so that a line closed since it was drawn turns grey and its help says why. */
u32 edit_box_refused(u8 *menu)
{
    u32 who = line_of(menu), *queued = (u32 *)(menu + MENU_QUEUED);
    if (!who || !edit_closed(who))
        return 0;
    sound_play(sound_control, SOUND_REFUSED);
    if (*queued < QUEUE_ROOM) {
        menu[MENU_QUEUE + *queued] = CMD_CURSOR;
        *(u32 *)(menu + MENU_QUEUE + 8 + 4 * *queued) = WORD_CHOICES;
        ++*queued;
    }
    return 1;
}

/* A choice accepted: 1 when it is ours (asked for: the box closes). */
u32 edit_box_asked(const u8 *menu)
{
    u32 who = line_of(menu);
    if (who)
        edit_ask(who);
    return who != EDIT_NONE;
}

/* A line of ours in the list: its colour, and its words when the list was shown. */
static void row_draw(u32 group, u32 who, u32 closed, u32 shown)
{
    struct ref r;
    u32 *text = kit_text(&r, group, D.row_text[who - 1]);
    if (!text)
        return;
    u32 *holder = *(u32 **)(*(u8 **)(r.node + NODE_NEXT) + NODE_DATA);
    text[TX_COLOUR] = holder[HOLDER_COLOUR] = closed ? COLOUR_CLOSED : COLOUR_OPEN;
    if (shown) {
        text_lobby(&r, ITEMBOX, D.row[who - 1]);
        text_show((u32)text, 1);
    }
    kit_text_changed(&r);
}

/* The menu's commands of this frame, done by the game: the list of line 6 shown or its cursor moved. The game's table
   of helps has five entries: for our lines it asked for another message, or for none, just before. */
void edit_box_commands(u8 *menu)
{
    u32 queued = *(u32 *)(menu + MENU_QUEUED), shown = 0, cursor = 0, on = line_of(menu);
    if (menu[MENU_LINE] != APPEARANCE_LINE || menu[MENU_COLUMN] != 1)
        return;
    for (u32 i = 0; i < queued && i < QUEUE_ROOM; i++) {
        u32 choices = *(u32 *)(menu + MENU_QUEUE + 8 + 4 * i) == WORD_CHOICES;
        shown |= choices && menu[MENU_QUEUE + i] == CMD_SHOW;
        cursor |= choices && menu[MENU_QUEUE + i] == CMD_CURSOR;
    }
    if (!shown && !cursor)
        return;
    u32 group = kit_group(D.list_group);
    for (u32 who = EDIT_HUNTER; who <= EDIT_LINES; who++) {
        u32 closed = edit_closed(who);
        row_draw(group, who, closed, shown);
        if (cursor && who == on)
            sets_help_line((u32)menu + MENU_FRAME, HELP_LOBBY, ITEMBOX,
                           closed ? D.closed[closed - 1] : D.help[who - 1]);
    }
}

__asm__(
    "   .section .text.entry, \"ax\", %progbits\n"
    "   .arm\n"
    "   .global edit_box_count, edit_box_key, edit_box_taken, edit_box_drawn\n"
    /* sb the line opened (7 for Layered Gear's: layered_box_key), r4 the menu, its count stored; r0 is 1 next */
    "edit_box_count:\n"
    "   cmp     sb, #" STR(APPEARANCE_LINE) "\n"
    "   ldreqb  r0, [r4, #" STR(MENU_CHOICES) "]\n"
    "   addeq   r0, r0, #" STR(ADDED) "\n"
    "   streqb  r0, [r4, #" STR(MENU_CHOICES) "]\n"
    "   mov     r0, #1\n"
    "   bx      lr\n"
    /* r4 the menu, sl the sound manager's variable; r5 the input's answer, still 0: a refusal goes to its end */
    "edit_box_key:\n"
    "   push    {r3, lr}\n"
    "   mov     r0, r4\n"
    "   bl      edit_box_refused\n"
    "   cmp     r0, #0\n"
    "   pop     {r3, lr}\n"
    "   ldreq   r0, [sl]\n"
    "   bxeq    lr\n"
    "   b       sets_column_done\n"
    /* r4 the menu, r5 the scene: the game's registers at its own forced close, in the same function */
    "edit_box_taken:\n"
    "   push    {r3, lr}\n"
    "   mov     r0, r4\n"
    "   bl      edit_box_asked\n"
    "   cmp     r0, #0\n"
    "   pop     {r3, lr}\n"
    "   moveq   r1, r4\n"
    "   bxeq    lr\n"
    "   b       box_close_forced\n"
    /* r4 the menu, whose commands the game (and Layered Gear) just did; on to where the game went */
    "edit_box_drawn:\n"
    "   mov     r0, r4\n"
    "   bl      edit_box_commands\n"
    "   b       box_state_drawn\n"
);
