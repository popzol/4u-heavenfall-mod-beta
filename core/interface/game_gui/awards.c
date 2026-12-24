/* Controller navigation on the Guild Card Awards grid and the optional scroll on its detail page. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "awards.h"
#include "game_gui.h"

#define W(p, n) (*(volatile u32 *)((p) + (n)))
#define P(p, n) (*(u8 *volatile *)((p) + (n)))
#define F(p, n) (*(volatile float *)((p) + (n)))
#define H(p, n) (*(volatile u16 *)((p) + (n)))
#define UP 0x10
#define RIGHT 0x20
#define DOWN 0x40
#define LEFT 0x80
#define ACCEPT 0x2000
#define BACK 0x4000
#define PAGE 0x300
#define TOUCH (1u << 24)
#define HELD 0x8c
#define RAW_X 0xb6
#define RAW_Y 0xb8
#define HID_CANCEL (0x2 | 0x100 | 0x200 | 0x800) /* B, R, L or Y */

enum { IDLE, DOWN_PENDING, UP_PENDING };

void pane_redraw(u8 *group, u8 *pane);

extern u8 *pad_control;
extern void pad_raw_read(u8 *pad, u8 *base, u8 *status);

/* Feed the game's raw read a sample before it builds touch history. The GUI derives its press and
 * release from that history. A real sample always wins, including between A and the next read. */
void awards_read(u8 *pad, u8 *base, u8 *status)
{
    struct award_state *s = &game_gui_awards;
    u32 action = s->tapping;
    s->tapping = IDLE;
    if (!action || pad != pad_control || !status)
        goto ordinary;
    u32 count = W(status, 0x50);
    if (count > 7 || (action == DOWN_PENDING && (!s->active || (W(status, 8) & HID_CANCEL))))
        goto ordinary;
    /* Only the byte following x and y is the touch flag. Ignore the rest of each sample. */
    for (u32 i = 0; i < count; i++)
        if (status[0x1c + 8 * i])
            goto ordinary;
    u32 point = W(status, 0x18);
    u8 held = status[0x1c];
    W(status, 0x18) = s->x | ((u32)s->y << 16);
    status[0x1c] = action == DOWN_PENDING;
    W(status, 0x50) = 1;
    pad_raw_read(pad, base, status);
    W(status, 0x18) = point;
    status[0x1c] = held;
    W(status, 0x50) = count;
    if (action == DOWN_PENDING)
        s->tapping = UP_PENDING;
    return;
ordinary:
    pad_raw_read(pad, base, status);
}

static void tint(u8 *group, gg_pane *p, u32 color)
{
    if (p->kind != GG_SPRITE || !p->data)
        return;
    gg_sprite *sprite = (gg_sprite *)p->data;
    if (sprite->colors[0] != color) {
        for (u32 i = 0; i < 4; i++)
            sprite->colors[i] = color;
        pane_redraw(group, (u8 *)p);
    }
}

/* Change the central seal and wings only. The three progress pieces following the wings retain
 * their own colours and visibility, even for an empty or completed category. */
static void emblem(u8 *group, gg_pane *category, const struct award_tile *tile, u32 glow)
{
    for (gg_pane *p = (gg_pane *)category->child; p; p = (gg_pane *)p->next) {
        if (p->hash == tile->mark)
            tint(group, p, glow ? glow : tile->mark_color);
        if (p->hash == tile->wings && p->kind == GG_NULL) {
            gg_pane *wing = (gg_pane *)p->child;
            for (u32 i = 0; i < 3 && wing; i++, wing = (gg_pane *)wing->next)
                tint(group, wing, glow ? glow | 0xff000000 : tile->wing_color);
        }
    }
}

/* The game supplies both the parchment and its monster icons. Only a visible paper can be opened. */
static u32 has_scroll(const struct award_names *names, u8 *group)
{
    for (gg_pane *p = (gg_pane *)P(group, GG_GROUP_FIRST_PANE); p; p = (gg_pane *)p->next)
        if (p->hash == names->paper && p->kind == GG_NULL && p->data)
            return ((gg_null *)p->data)->flags & 1;
    return 0;
}

static void display_hint(const struct award_names *names, u8 *group, u32 available)
{
    for (gg_pane *p = (gg_pane *)P(group, GG_GROUP_FIRST_PANE); p; p = (gg_pane *)p->next) {
        if (p->hash != names->icon || p->kind != GG_SPRITE || !p->data)
            continue;
        gg_sprite *icon = (gg_sprite *)p->data;
        float u = available ? names->accept_u : names->photo_u;
        float v = available ? names->accept_v : names->photo_v;
        if (icon->u != u || icon->v != v) {
            icon->u = u;
            icon->v = v;
            pane_redraw(group, (u8 *)p);
        }
        return;
    }
}

/* Use the live touch bounds and the group's two translations. Leave real touch geometry alone. */
void awards_render(const struct award_names *names, const struct award_groups *groups, u32 detail, u32 frame)
{
    struct award_state *s = &game_gui_awards;
    u8 *group = groups ? groups->grid : 0;
    s->detail = detail;
    s->available = detail && groups && groups->scroll && has_scroll(names, groups->scroll);
    if (groups && groups->hint)
        display_hint(names, groups->hint, s->available);
    u32 synthetic = s->tapping;
    s->active = 0;
    if (!group || s->slot != (W(group, GG_GROUP_FLAGS) >> GG_INDEX_SHIFT)) {
        if (!detail || group) {
            s->focus = 0;
            if (s->tapping == DOWN_PENDING)
                s->tapping = IDLE;
        }
        if (!group)
            return;
        s->slot = W(group, GG_GROUP_FLAGS) >> GG_INDEX_SHIFT;
    }
    gg_pane *wrapper = (gg_pane *)P(group, GG_GROUP_FIRST_PANE);
    if (!wrapper || wrapper->kind != GG_NULL)
        return;
    const gg_boundary *tiles[6];
    gg_pane *categories[6];
    u32 seen = 0;
    for (gg_pane *p = (gg_pane *)wrapper->child; p; p = (gg_pane *)p->next) {
        if (!p->data)
            continue;
        for (u32 i = 0; i < 6; i++) {
            if (p->kind == GG_NULL && p->hash == names->tiles[i].category) {
                categories[i] = p;
                seen |= 1u << (6 + i);
            }
            if (p->kind == GG_BOUNDARY && p->hash == names->tiles[i].box) {
                tiles[i] = (const gg_boundary *)p->data;
                u32 bit = 1u << i;
                seen |= (seen & bit) ? 0x1000u : bit;
            }
        }
    }
    if (!detail && seen == 0xfff) {
        float tx = F(group, 0x28) + F(group, 0x34), ty = F(group, 0x2c) + F(group, 0x38);
        u8 *pad = pad_control;
        u32 touch = pad && !synthetic && (W(pad, HELD) & TOUCH);
        u32 focus = s->focus;
        for (u32 i = 0; i < 6; i++) {
            const gg_boundary *b = tiles[i];
            if (!(b->width > 0 && b->height > 0 && b->right > b->left && b->bottom > b->top))
                goto draw;
            float px = 160.0f - tx - (b->left + b->right) * 0.5f;
            float py = 120.0f - ty - (b->top + b->bottom) * 0.5f;
            if (!(px >= 0 && px < 319.5f && py >= 0 && py < 239.5f))
                goto draw;
            if (touch) {
                float u = 160.0f - tx - H(pad, RAW_X), v = 120.0f - ty - H(pad, RAW_Y);
                if (u >= b->left && u <= b->right && v >= b->top && v <= b->bottom)
                    focus = i;
            }
        }
        const gg_boundary *b = tiles[focus];
        s->focus = focus;
        s->x = (u16)(160.5f - tx - (b->left + b->right) * 0.5f);
        s->y = (u16)(120.5f - ty - (b->top + b->bottom) * 0.5f);
        s->active = 1;
    }
draw:
    for (u32 i = 0; i < 6; i++)
        if (seen & (1u << (6 + i)))
            emblem(group, categories[i], &names->tiles[i],
                   s->active && s->focus == i ? names->pulse[frame & names->pulse_mask] : 0);
}

/* Return the presses to suppress until release through the engine's existing button mask. */
u32 awards_pad(u8 *pad, u32 fresh, u32 busy)
{
    struct award_state *s = &game_gui_awards;
    u32 touch = W(pad, HELD) & TOUCH;
    if (busy)
        return 0;
    if (s->available)
        return touch || (fresh & (BACK | PAGE | LEFT | RIGHT | UP | DOWN)) ? 0 : fresh & ACCEPT;
    if (!s->active)
        return 0;
    s->active = 0;
    u32 buttons = fresh & (LEFT | RIGHT | UP | DOWN | ACCEPT);
    if (touch || (fresh & (BACK | PAGE)))
        return buttons;
    u32 i = s->focus;
    if (fresh & LEFT)
        s->focus -= i != 0 && i != 3;
    else if (fresh & RIGHT)
        s->focus += i != 2 && i != 5;
    else if (fresh & UP)
        s->focus = i >= 3 ? i - 3 : i;
    else if (fresh & DOWN)
        s->focus = i < 3 ? i + 3 : i;
    else if (fresh & ACCEPT)
        s->tapping = DOWN_PENDING;
    return buttons;
}
