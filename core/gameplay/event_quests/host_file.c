/* The quest file a posted event quest is played from.
 *
 * The room's quest files lie in the four places at the end of the quest list, and the search by number goes from the last to
 * the first (event_board.py, patch_host_file). Two calls give it the right one, in every build:
 *
 *   0x6B7650  FUN_006b75d8's `bl FUN_006b2ef0` (a sheet of the Quest Board, its file into the place of its number) ->
 *             host_file_place: the places turn so that the sheet of our own group has the last one. Two hosts can have
 *             posted the same number with different files, so each place's file has a name of its own: the number that
 *             FUN_006b2ef0 takes only names it ("m%05d"), and the resource manager gives back what it has loaded with a
 *             name, whatever the new file is (FUN_00c160ac). With one name both places held the first host's.
 *   0x9D9168  FUN_009d90fc's `bl FUN_006ae940` (the event board opens) -> host_file_board, where no block `event_board` has
 *             that call (it does the same): the files stay when a group is left at the counter, and would pass for the
 *             player's own.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with host_file.ld).
 */

typedef unsigned char u8;
typedef unsigned int u32;
typedef int s32;

extern s32 board_own_sheet(u8 *session);                                        /* FUN_00246ddc: -1 in no group */
extern void quest_list_slot_set(u8 *manager, u32 place, u32 quest, const u8 *file, u32 size);   /* FUN_006b2ef0 */
extern void quest_list_lobby_drop(u8 *manager);                                 /* FUN_006b8ad4: nothing in a group */
extern s32 quest_dlc_read_start(u8 *manager, u32 arena);                        /* FUN_006ae940 */
extern u8 *session_control;

void host_file_place(u8 *manager, u32 sheet, u32 quest, const u8 *file, u32 size)
{
    u32 place = (sheet + 3 - board_own_sheet(session_control)) & 3;

    quest_list_slot_set(manager, place, quest + 100000 * (place + 1), file, size);
}

s32 host_file_board(u8 *manager, u32 arena)
{
    quest_list_lobby_drop(manager);
    return quest_dlc_read_start(manager, arena);
}
