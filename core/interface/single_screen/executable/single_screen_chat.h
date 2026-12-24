/* The frames table's final words, written by single_screen_frames.py. */
struct chat_names {
    u32 scenes, commands, grid, tabs, alternate, home, marker, action[3], phrase[6];
};

struct chat_state {
    u32 muted;
    unsigned short tap[3][2];
    u8 active, edge, focus, tapping;
};
_Static_assert(sizeof(struct chat_state) == 20, "chat_state variable");
extern struct chat_state chat_state;

void chat_render(const struct chat_names *names, u8 *commands, u8 *grid, u8 *tabs, u8 *alternate);
void chat_pad(void);
