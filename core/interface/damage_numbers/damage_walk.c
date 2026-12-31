/* Damage Numbers' uncached pass in gui_draw_group. A hidden null still submits all its
 * children as degenerate sprites. Only hf_dmg has the fixed rows and no redraw queue. */
typedef unsigned int u32;
typedef unsigned char u8;

#define W(p, off) (*(volatile u32 *)((p) + (off)))
#define B(p, off) (*(volatile u8 *)((p) + (off)))
#define SLOTS 16
#define SPRITES 8       /* layout.py EFFECTS + DIGITS */
#define SHOWN 0x400
#define CACHED 0x100

extern void group_draw_walk(u32 group, u32 ctx, u32 state, u32 pane);
extern const u32 damage_numbers_state[];  /* first word: dmg_state.group, checked by find_group */

/* Validate before the first draw. Each row ends its own batch. The last primitive,
 * even in a hidden row, sets the end of the range the game flushes for the GPU. */
static __attribute__((noinline)) void draw_rows(u32 group, u32 ctx, u32 state, u32 first)
{
    u32 pane = first, last = 0, order = 0, data, end, row[9];
    int i;

    for (i = 0; i < SLOTS; i++) {
        if (!pane || B(pane, 0x10) != 1 || !(data = W(pane, 8)) || !(last = W(pane, 0x20)))
            goto original;
        if (i == 0)
            order = W(data, 0x28);
        else if (W(data, 0x28) != order)
            goto original;
        pane = W(pane, 0x14);
    }
    if (pane)
        goto original;
    for (i = 1; i < SPRITES; i++) {
        last = W(last, 0x14);
        if (!last)
            goto original;
    }
    if (W(last, 0x14) || B(last, 0x10) != 0 || !(data = W(last, 8)))
        goto original;
    end = (W(data, 0x58) >> 8) + 1;

    for (pane = first; pane; pane = W(pane, 0x14)) {
        if (!(W(W(pane, 8), 0x24) & 1))
            continue;
        /* The walk reads the null synchronously. Keep its actual children and transform,
         * and terminate just this local sibling list. The live tree stays linked. */
        for (i = 0; i < 9; i++)
            row[i] = W(pane, i * 4);
        row[0x14 / 4] = 0;
        group_draw_walk(group, ctx, state, (u32)row);
    }
    W(state, 0x1C) = end;
    return;
original:
    group_draw_walk(group, ctx, state, first);
}

void dmg_walk(u32 group, u32 ctx, u32 state, u32 first)
{
    u32 flags = W(group, 0x44);
    if ((flags >> 18) == 0x5D0 && (flags & (SHOWN | CACHED)) == SHOWN &&
            group == damage_numbers_state[0] && first == W(group, 8) && W(group, 0) == 0x63DDCC9F) /* hf_dmg */
        draw_rows(group, ctx, state, first);
    else
        group_draw_walk(group, ctx, state, first);
}
