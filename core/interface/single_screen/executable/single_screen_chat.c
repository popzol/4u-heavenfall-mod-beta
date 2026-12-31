/* Single-screen chat. The native selection covers the two phrase columns. Keep the third
 * column in the game's own touch path so disabled commands, editing and sending remain the
 * game's decisions. No GUI pointers survive a frame. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#include "single_screen_chat.h"

#define W(p, n) (*(volatile u32 *)((p) + (n)))
#define P(p, n) (*(u8 *volatile *)((p) + (n)))
#define F(p, n) (*(volatile float *)((p) + (n)))
#define H(p, n) (*(volatile u16 *)((p) + (n)))
#define NULL_KIND 1
#define BOUNDARY 3
#define PAD_HELD 0x8c
#define PAD_PRESS 0x94
#define PAD_RELEASE 0x98
#define PAD_CHANGE 0x9c
#define PAD_REPEAT 0xa0
#define UP 0x10
#define RIGHT 0x20
#define DOWN 0x40
#define LEFT 0x80
#define ACCEPT 0x2000
#define CANCEL 0x4000
#define TOUCH (1u << 24)
#define RAW_X 0xb6
#define RAW_Y 0xb8
/* The HID's last 32 samples, 6 bytes each (x, y, touched), and the newest one's index. After this
 * hook the pad update (FUN_00694ccc, 0x6951e0) takes the menus' touch from the newest sample alone. */
#define RING 0xc0
#define RING_NEWEST 0x180
#define SAMPLE_TOUCHED 4

extern u8 *pad_control;
extern u32 game_gui_keyboard;
extern float aspect_side_way, aspect_side_rise;
void pane_redraw(u8 *group, u8 *record);

struct point { float x, y; };

/* The game's boundary test subtracts the group's two translations from (160 - x, 120 - y).
 * Derive the rectangle from the placed panes every time, never from last frame's hit box.
 * ui038 uses top-left boundaries immediately under the frame null. */
static struct point region(u8 *group, u8 *frame, u8 *box)
{
    float tx = F(group, 0x28) + F(group, 0x34), ty = F(group, 0x2c) + F(group, 0x38);
    float rx = 160.0f / (200.0f + aspect_side_way), ry = 120.0f / (120.0f + aspect_side_rise);
    float sx = F(frame, 0x10), sy = F(frame, 0x14);
    float left = (tx + F(frame, 0) + sx * F(box, 0)) * rx;
    float top = (ty + F(frame, 4) + sy * F(box, 4)) * ry;
    float width = F(box, 8) * sx * rx, height = F(box, 12) * sy * ry;
    F(box, 0x20) = left - width - tx;
    F(box, 0x24) = top - height - ty;
    F(box, 0x28) = left - tx;
    F(box, 0x2c) = top - ty;
    return (struct point){160.0f - left + width * 0.5f, 120.0f - top + height * 0.5f};
}

/* The third column's row *i* and the grid's column 2, row *i*, have different pitches.
 * Compare the native cursor's corner with the grid and carry only its wrapper to the right. */
static u8 *column(u8 *group, u32 marker, const u32 *ids, u32 count, u8 **boxes)
{
    u8 *root = group ? P(group, 8) : 0, *found = 0;
    u32 seen = 0;
    if (!root || root[0x10] != NULL_KIND || !P(root, 8))
        return 0;
    for (u8 *node = P(root, 0x20); node; node = P(node, 0x14)) {
        u8 *data = P(node, 8);
        if (!data)
            continue;
        if (node[0x10] == NULL_KIND && W(node, 0) == marker)
            found = node;
        if (node[0x10] != BOUNDARY || !(F(data, 8) > 0) || !(F(data, 12) > 0))
            continue;
        struct point pt = region(group, P(root, 8), data);
        for (u32 i = 0; i < count; i++) {
            if (W(node, 0) != ids[i])
                continue;
            if (count == 3) {
                if (!(pt.x >= 1 && pt.x < 319 && pt.y >= 1 && pt.y < 239))
                    return 0;
                chat_state.tap[i][0] = (u16)(pt.x + 0.5f);
                chat_state.tap[i][1] = (u16)(pt.y + 0.5f);
            }
            boxes[i] = data;
            seen |= 1u << i;
        }
    }
    return seen == (1u << count) - 1 ? found : 0;
}

void chat_render(const struct chat_names *names, u8 *commands, u8 *grid, u8 *tabs, u8 *alternate)
{
    struct chat_state *s = &chat_state;
    u8 *actions[3], *phrases[6];
    u8 *base = column(commands, names->home, names->action, 3, actions);
    u8 *marker = column(grid, names->marker, names->phrase, 6, phrases);
    column(tabs, 0, 0, 0, 0);
    column(alternate, 0, 0, 0, 0);
    if (!base || !marker || !P(marker, 0x20) || P(marker, 0x20)[0x10] != NULL_KIND)
        return;
    u8 *home = P(base, 8), *wrapper = P(marker, 8), *native = P(P(marker, 0x20), 8);
    if (!native)
        return;
    float x = F(home, 0), y = F(home, 4), sx = F(home, 0x10);
    if (!game_gui_keyboard && (W(native, 0x24) & 1)) {
        float cx = x + sx * F(native, 0), cy = y + F(home, 0x14) * F(native, 4);
        float closest = 0;
        u32 slot = 0;
        for (u32 i = 0; i < 6; i++) {
            float dx = F(phrases[i], 0) - cx, dy = F(phrases[i], 4) - cy;
            float distance = dx * dx + dy * dy;
            if (!i || distance < closest) {
                closest = distance;
                slot = i;
            }
        }
        s->active = 1;
        s->edge = slot & 1 ? 1 + slot / 2 : 0;
        if (s->focus && s->focus <= 3) {
            u8 *to = actions[s->focus - 1], *from = phrases[slot];
            float stretch = F(to, 8) / F(from, 8);
            sx *= stretch;
            x = F(to, 0) + (cx - F(from, 0)) * stretch - sx * F(native, 0);
            y += F(to, 4) - F(from, 4);
        }
    }
    if (F(wrapper, 0) != x || F(wrapper, 4) != y || F(wrapper, 0x10) != sx) {
        F(wrapper, 0) = x;
        F(wrapper, 4) = y;
        F(wrapper, 0x10) = sx;
        pane_redraw(grid, marker);
    }
}

/* After the HID read and before the GUI keys are mapped. Consume a navigation press until
 * it is released (as for photo mode). Never send A to both a phrase and the keyboard. */
void chat_pad(void)
{
    struct chat_state *s = &chat_state;
    u8 *pad = pad_control;
    if (!pad)
        return;
    u32 held = W(pad, PAD_HELD);
    u32 mute = s->muted & held;
    u32 press = W(pad, PAD_PRESS) & ~mute;
    if (s->tapping && !(held & TOUCH)) {
        W(pad, PAD_RELEASE) |= TOUCH;
        W(pad, PAD_CHANGE) |= TOUCH;
    }
    s->tapping = 0;
    if (!s->active || game_gui_keyboard || (held & TOUCH) || (press & CANCEL)) {
        if (s->active && s->focus && !game_gui_keyboard)
            mute |= press & ACCEPT;
        s->focus = 0;
    } else if (s->focus) {
        mute |= press & (LEFT | RIGHT | UP | DOWN | ACCEPT);
        if (press & LEFT)
            s->focus = 0;
        else if (press & UP)
            s->focus = s->focus == 1 ? 3 : s->focus - 1;
        else if (press & DOWN)
            s->focus = s->focus == 3 ? 1 : s->focus + 1;
        else if (press & ACCEPT) {
            const u16 *tap = s->tap[s->focus - 1];
            u8 *newest = pad + RING + 6 * (W(pad, RING_NEWEST) & 31);
            H(pad, RAW_X) = H(newest, 0) = tap[0];
            H(pad, RAW_Y) = H(newest, 2) = tap[1];
            newest[SAMPLE_TOUCHED] = 1;
            W(pad, PAD_HELD) |= TOUCH;
            W(pad, PAD_PRESS) |= TOUCH;
            W(pad, PAD_CHANGE) |= TOUCH;
            s->tapping = 1;
        }
    } else if ((press & RIGHT) && s->edge) {
        s->focus = s->edge;
        mute |= press & (LEFT | RIGHT | UP | DOWN | ACCEPT);
    }
    s->active = 0;
    s->muted = mute;
    if (mute) {
        W(pad, PAD_HELD) &= ~mute;
        for (u32 offset = PAD_PRESS; offset <= PAD_REPEAT; offset += 4)
            W(pad, offset) &= ~mute;
    }
}
