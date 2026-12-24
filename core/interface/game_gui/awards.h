/* Guild Card Awards, single-screen only. awards.py orders the six bounds by position. */
struct award_tile {
    u32 box, category, mark, wings, mark_color, wing_color;
};

struct award_names {
    u32 screen, grid, detail, pulse_mask;
    u32 scroll, paper, sky, hint, icon;
    float photo_u, photo_v, accept_u, accept_v;
    struct award_tile tiles[6];
    u32 pulse[];
};

struct award_groups {
    u8 *grid, *scroll, *hint;
};

struct award_state {
    u16 x, y, slot;
    u8 focus, active : 1, tapping : 2, detail : 1, available : 1;
};
_Static_assert(sizeof(struct award_state) == 8, "game_gui_awards variable");
extern struct award_state game_gui_awards;

void awards_render(const struct award_names *names, const struct award_groups *groups, u32 detail, u32 frame);
u32 awards_pad(u8 *pad, u32 fresh, u32 busy);
