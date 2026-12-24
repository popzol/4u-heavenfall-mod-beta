/* The bowgun's ammunition in the scope, for the HUD size and aspect ratio options (interface/hud/code_patch.py
 * patch_scope_ammo).
 *
 * While a gunner looks through the scope the game moves three groups of the HUD's top left corner under the crosshair,
 * the middle of the picture: ui202_reload ("Reload", FUN_00b96ef0), ui202_tamakazu30 (the rounds left of the heavy
 * bowgun's siege mode, FUN_00ba131c) and ui202_b_tama (the loaded bullets, FUN_00b94f18), in the units of the game's
 * own files. The files the mod writes hold each group's panes under one null, `<group>_frame`, with the HUD size as its
 * scale and the way to the installer's corner as its place (build.HUD_WRAPPED), and aspect_ratio.c adds the way from
 * there to the corner of the ratio in use as it draws the group: both would take the readout off the crosshair. In the
 * scope this block takes them back, and the readout keeps its HUD size about the place of "Reload", straight under the
 * crosshair: nothing scales the scope, so nearer the middle it would lie on the crosshair's lower mark.
 *
 * Hook: FUN_00b8105c, which draws the bowguns' and the Gunlance's ammunition each frame, ends with a call of
 * FUN_00ba2794(bullets, row, in the scope), after it has placed the three groups; that call is a `bl` to scope_ammo,
 * which makes it. The move is each group's second translate (+ 0x34, + 0x38), which the game adds to its place as it draws it
 * (FUN_00ae65f8) and leaves at 0: out of the scope it is 0 again. Without the aspect ratio aspect_way and aspect_rise
 * are 0; at full size at the game's own ratio the files have no such null, and nothing moves.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with scope_ammo.ld where it places the block); the
 * game's functions and variables are named in blocks GAME_SYMBOLS.
 */

typedef unsigned int u32;
typedef unsigned char u8;

#define GROUPS 3                /* ui202's binder from ui202_reload on: it, ui202_tamakazu30, ui202_b_tama */

#define W(p, off) (*(u32 *)((p) + (off)))
#define F(p, off) (*(float *)((p) + (off)))
#define GROUP_FIRST_PANE 0x08
#define GROUP_X 0x28
#define GROUP_Y 0x2C
#define GROUP_SECOND_X 0x34
#define GROUP_SECOND_Y 0x38
#define PANE_DATA 0x08
#define PANE_KIND 0x10
#define PANE_NEXT 0x14
#define KIND_NULL 1
#define RELOAD_Y (-60.0f)       /* FUN_00b96ef0's literal: "Reload" in the scope, from the middle of the picture */
#define NULL_X 0x00
#define NULL_Y 0x04
#define NULL_SCALE_X 0x10

extern const u32 reload_binder[GROUPS];
extern const float aspect_way, aspect_rise;    /* .bss, cheats/aspect_ratio.c: from the installed corner to the drawn */
extern void ammo_groups_show(u32 bullets, u32 row, int scope);      /* FUN_00ba2794 */

/* The null build.HUD_WRAPPED puts around a group's panes: its only first-level pane (the game's files have several, or
 * begin with a sprite). Its data, 0 without one. */
static u32 frame_null(u32 group)
{
    u32 pane = W(group, GROUP_FIRST_PANE);

    return pane && *(u8 *)(pane + PANE_KIND) == KIND_NULL && !W(pane, PANE_NEXT) ? W(pane, PANE_DATA) : 0;
}

__attribute__((used, section(".text.entry"))) void scope_ammo(u32 bullets, u32 row, int scope)
{
    ammo_groups_show(bullets, row, scope);
    for (int i = 0; i < GROUPS; i++) {
        u32 group = reload_binder[i];
        float x = 0.0f, y = 0.0f;

        if (!group)
            continue;
        if (scope) {
            u32 frame = frame_null(group);

            x = -aspect_way;
            y = -aspect_rise;
            if (frame) {
                float less = F(frame, NULL_SCALE_X) - 1.0f;     /* the group's own place is above the null */

                x += less * F(group, GROUP_X) - F(frame, NULL_X);
                y += less * (F(group, GROUP_Y) - RELOAD_Y) - F(frame, NULL_Y);
            }
        }
        F(group, GROUP_SECOND_X) = x;
        F(group, GROUP_SECOND_Y) = y;
    }
}
