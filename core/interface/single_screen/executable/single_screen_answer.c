/* Single-screen mode: a question's two buttons are moved between with the pad's left and right where they stand side by
 * side (interface/single_screen/executable/single_screen.py, `patch_answer_pad`; emulator only).
 *
 * Every question of two ui006 buttons (Confirm / Cancel, Yes / No) is answered through FUN_00a66e60(scene, &answer, pad,
 * sound), which gives the pad to FUN_009e00ac(scene, &answer, pad, back, next, sound) (`bl` at 0xA66E80, back = up, next =
 * down): A confirms, B cancels, `back` goes to the first button and `next` to the second, with no wrap; left and right
 * are in `pad` and do nothing. The game stacks the two buttons on the touch screen. On the top screen a place may set
 * them in a row (the curated help_top, creation_prompt), where up and down are the wrong keys.
 *
 * That call becomes a call here. While the two buttons are in a row, left also counts as `back` and right as `next`; up,
 * down and every other key stay as they are. The row is read from what the prompt block wrote (single_screen_prompt.s):
 * the game's column is one shift for both groups, so shifts of a different height are a row, whose first button is the
 * left one (test_single_screen_pay.py holds the curated places to it).
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with single_screen_answer.ld where it places the
 * block).
 */

typedef unsigned int u32;

#define KEY_LEFT 0x04u
#define KEY_RIGHT 0x08u

typedef struct {
    u32 header[10];
    u32 x, y;                       /* +0x28, +0x2C: the group's shift (floats, compared as words: no negative zero) */
} Group;

extern Group *const prompt_owner[]; /* ui006's owner: its groups in the binder table's order, button00 and button01 first */
int answer_cursor(u32 scene, int *answer, u32 pad, u32 back, u32 next, u32 sound);     /* FUN_009e00ac */

__attribute__((section(".text.entry"))) int answer_pad(u32 scene, int *answer, u32 pad, u32 back, u32 next, u32 sound)
{
    const Group *first = prompt_owner[0], *second = prompt_owner[1];

    if (first && second && first->y != second->y) {
        if (pad & KEY_LEFT)
            pad |= back;
        if (pad & KEY_RIGHT)
            pad |= next;
    }
    return answer_cursor(scene, answer, pad, back, next, sound);
}
