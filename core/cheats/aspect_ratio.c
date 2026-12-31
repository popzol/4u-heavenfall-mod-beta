/* The shape of the emulator's picture (cheats/aspect_ratio.py): what the hooks of
 * aspect_stub.s ask. The ratio is read each time, so a choice in the game's list (interface/mod_settings/aspect_list.c)
 * shows at once: the byte of the character's save zone, else the installer's. While the Cheats group's row of the
 * extra ratio is on (its value in mod_options_state, which mod_options.c writes each frame; 0 in a mod without the
 * row), that ratio, which no list has, is the one in use.
 *
 * With ASPECT_APP (the block `aspect_app_code`, cheats/aspect_app.py) this is the placement alone, for the app, which
 * draws the wider picture itself: the groups' sides, the
 * grounds' growth, the sub-views' and the shared variables. The width is then the app's (mod_mailbox.h struct hud_view),
 * any number of pixels and never narrower than the game's, and the files are the game's own frame's.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with aspect_ratio.ld where it places the block).
 */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "../game/executable/save_layout.h"       /* SAVE_DATA: where the save object's data starts */
#ifdef ASPECT_APP
#include "../interface/mod_settings/mod_mailbox.h"  /* struct hud_view: what the app shows of the top screen */

/* The names of this block's own (another block's code finds a label by its name: only one may define it) */
#define aspect_group_x app_group_x
#define aspect_draw app_draw
#define aspect_rect app_rect
#endif

#define MAX_RATIOS 8            /* aspect_ratio.py MAX_RATIOS: the list's and, after them, the Cheats group's */
#define NO_OPTION 0xFF          /* no row of the extra ratio */
#define ZONE_WORDS 12           /* the save zone's size (curated mod_settings.json) */
#define ZONE_VERSION 4          /* its u16 */
#define ZONE_ASPECT 8           /* its high half: 0 the installer's ratio, else its place + 1 (the low half: the wheel's
                                 * text size; byte 9 is the Android mailbox's serial) */
#define HUD_CODES 16            /* interface/hud/anchors.py hud_code: an entry from here on is the HUD's */
#define CORNER_CODES 32         /* anchors.py corner_code: from here on, a corner the data names, from the game's frame */
#define BOTTOM_SCREEN_VIEW 7    /* FUN_00aeee7c's view that draws on the bottom screen */
#define CAMERA_ASPECT 0x38      /* the camera's aspect, which uMhCamera's projection reads */
#define VIEW_SHORT_SIDE 240.0f  /* the whole top screen's view, turned as the hardware has it: the screen's height */
#define VIEW_LONG_SIDE 400.0f   /* and its width; the bottom screen's is 320 */
#define CENTRE_X 200
#define CENTRE_Y 120
#define PANEL_MINIMAP 5         /* FUN_00b972d8's panel kind of every map layout and icon */
#define GROUP_X 0x28            /* a GUI group's place */
#define GROUP_Y 0x2C
#define GROUP_SECOND_X 0x34     /* the second translate FUN_00ae65f8 adds to the place */
#define GROUP_SECOND_Y 0x38
#define GROUP_FIRST_PANE 0x08
#define GROUP_FLAGS 0x44
#define GROUP_CACHED 0x100
#define GROUP_WORLD 0x800
#define PANE_DATA 0x08          /* a run-time pane: its data, which holds a null's place first */
#define PANE_KIND 0x10
#define PANE_DEPTH 0x11
#define PANE_NEXT 0x14
#define PANE_PARENT 0x1C
#define PANE_FIRST_CHILD 0x20
#define KIND_SPRITE 0
#define KIND_NULL 1
#define NULL_VISIBLE 0x24
#define SPRITE_X 0x10
#define SPRITE_WIDTH 0x20
#define SPRITE_FLAGS 0x58
#define SPRITE_SHOWN 0x80
#define NULL_SCALE_X 0x10
#define CONTEXT_VIEW 0x1BC      /* the draw's context: eye | view << 1 */
#define TOP_SCREEN_VIEW 0
#define FRAME_WIDTH 400.0f
#define SIDE_LEFT (-1)
#define SIDE_CENTRE 0
#define SIDE_RIGHT 1
#define WORLD_NULLS 2           /* anchors.py WORLD_NULLS: the group's first-level panes are points of the world */

struct ratio {
    float view;                 /* a 3D view's aspect is multiplied by this */
    float gui_width, gui_height; /* the interface's units are multiplied by these */
};

struct aspect_data {            /* aspect_ratio.py aspect_data */
    u32 zone_at;                /* the save zone in the save data */
    u32 magic;                  /* what marks it written */
    u8 fallback;                /* the installer's ratio, by place: what the files were fitted to */
    u8 count;                   /* the list's ratios; the Cheats group's is the one after them */
    u16 version;                /* the zone's */
    float edge_margin, half_margin, dead_zone; /* interface/hud/anchors.py AnchorRules */
    float sub_view_margin;      /* a sub-view this close to the frame's side goes to it, with its frame */
    struct ratio ratios[MAX_RATIOS];
    u8 cheat_option;            /* mod_options.py OPTION_IDS of the Cheats group's row of the extra ratio */
    u8 unused[3];
};

_Static_assert(sizeof(struct aspect_data) == 128, "blocks.py ASPECT_DATA_SIZE");
_Static_assert(MAX_RATIOS < 16, "a ratio's place + 1 fits the zone's half byte");

struct anchor {                 /* interface/hud/anchors.py anchor_table */
    unsigned hash;              /* the root group's name */
    short low, high;            /* its box in the frame's pixels at a translate of 0; twice one number: that side, or
                                   from HUD_CODES on the HUD's anchor, whose files are fitted to the installer's ratio,
                                   or from CORNER_CODES on a corner's, whose files are the game's */
};

struct anchors {
    unsigned count;
    struct anchor entries[];    /* sorted by hash */
};

struct rect {                   /* a sub-view's, in the top screen's pixels */
    int left, top, right, bottom;
};

extern const struct aspect_data aspect_data;
extern const struct anchors aspect_anchors;
extern struct rect aspect_state;
extern float aspect_way;        /* what game_gui_engine.c adds to a place at the side: the way past the installer's */
extern float aspect_rise;       /* the same at the top and the bottom; with aspect_way, HUD Layout's bound (B366) */
extern float aspect_side_way;   /* what aspect_group_x moves a group to a side: the single-screen frames' way (B450) */
extern u32 aspect_view_centred; /* a screen's word while it places a view that keeps to the middle of the picture */
extern float aspect_side_rise;  /* absolute counterpart on the vertical axis, for the touch overlay */
extern u32 save_control;        /* the variable holding the save object */
extern u32 camera_control;
extern u32 gui_draw_group(u8 *group, u8 *context, u32 state);
extern void gui_group_changed(u8 *group);
extern const volatile u8 mod_options_state[];   /* interface/mod_settings/mod_options.c: values[] first, a byte each */

#ifdef ASPECT_APP
/* The picture in use: the game's height, and the width app_picture wrote to the variables */
#define in_use() (&(const struct ratio){1.0f, 1.0f + aspect_side_way / (float)CENTRE_X, 1.0f})
#else
/* The save zone of the character in play, 0 without a save */
static u8 *save_zone(void)
{
    return save_control != 0 ? (u8 *)save_control + SAVE_DATA + aspect_data.zone_at : 0;
}

int aspect_saved(void)
{
    return save_zone() != 0;
}

/* The zone holds the mod's choices: its magic and the mod's version (an older zone's bytes are no choice) */
static int zone_ours(const u8 *zone)
{
    return zone != 0 && *(const u32 *)zone == aspect_data.magic &&
           *(const u16 *)(zone + ZONE_VERSION) == aspect_data.version;
}

int aspect_ratios(void)
{
    return aspect_data.count;
}

/* The ratio in use, by place */
int aspect_selected(void)
{
    const u8 *zone = save_zone();

    if (zone_ours(zone)) {
        int chosen = zone[ZONE_ASPECT] >> 4;

        if (chosen != 0 && chosen <= aspect_data.count)
            return chosen - 1;
    }
    return aspect_data.fallback;
}

/* The game's list: this character's ratio from now on, the next frame's picture. A new character's zone is zeros; one
 * that is not the mod's (no magic, or an older version) is made anew first, as Mod Settings makes it */
void aspect_choose(int place)
{
    u8 *zone = save_zone();
    int word;

    if (zone == 0)
        return;
    if (!zone_ours(zone)) {
        for (word = 0; word < ZONE_WORDS; word++)
            ((u32 *)zone)[word] = 0;
        *(u32 *)zone = aspect_data.magic;
        *(u16 *)(zone + ZONE_VERSION) = aspect_data.version;
    }
    zone[ZONE_ASPECT] = (zone[ZONE_ASPECT] & 0x0F) | (place + 1) << 4;
}

/* The Cheats group's row of the extra ratio is on */
static int cheat_on(void)
{
    u32 id = aspect_data.cheat_option;

    return id != NO_OPTION && mod_options_state[id] != 0;
}

/* The row the game's list marks: the ratio in use, none while the Cheats group's is (it is in no list) */
int aspect_marked(void)
{
    return cheat_on() ? -1 : aspect_selected();
}

static const struct ratio *in_use(void)
{
    return &aspect_data.ratios[cheat_on() ? aspect_data.count : aspect_selected()];
}
#endif

static const struct ratio *installed(void)
{
    return &aspect_data.ratios[aspect_data.fallback];
}

/* uLayout::draw. Keep the original pane tree and restore all positions after each eye. See game_gui_engine.md,
 * "Panes placed in the world" and "Sprites made at run time". A sprite can have a different size each frame. */
#define DRAW_CAPACITY 16         /* anchors.py _DRAW_CAPACITY */
struct adjustment {
    float *point, *size;
    float x, y, z, width, height;
};

struct fit {                    /* anchors.py _FIT. A row has zero half extents and its side in origin_x. */
    u32 group, pane;
    float half_x, half_y, origin_x, origin_y;   /* half_x < 0: the layout turns the sprite on its side */
};

struct fits {
    u32 count;
    struct fit entries[];
};

static const struct anchor *find_anchor(unsigned hash);

static const struct fit *first_fit(const struct fits *table, u32 group)
{
    u32 lo = 0, hi = table->count;
    while (lo < hi) {
        u32 mid = (lo + hi) / 2;
        if (table->entries[mid].group < group)
            lo = mid + 1;
        else
            hi = mid;
    }
    return table->entries + lo;
}

/* Preserve the overscan measured in the original file. At the native ratio the installer leaves the file alone. */
static float growth(float extent, float half, const struct ratio *ratio)
{
    if (half <= 0.0f || extent <= half || (ratio->gui_width == 1.0f && ratio->gui_height == 1.0f))
        return 1.0f;
    return extent / half;
}

static void fit_sprite(struct adjustment *a, const struct fit *f, const struct ratio *r)
{
    const struct ratio *base = installed();
    int side = f->half_x < 0.0f;    /* on its side, its width lies along the screen's height */
    float half_x = side ? -f->half_x : f->half_x;
    float x = growth(CENTRE_X * r->gui_width, half_x, r) /
              growth(CENTRE_X * base->gui_width, half_x, base);
    float y = growth(CENTRE_Y * r->gui_height, f->half_y, r) /
              growth(CENTRE_Y * base->gui_height, f->half_y, base);
    a->point[0] = a->x * x + f->origin_x * (x - 1.0f);
    a->point[1] = a->y * y + f->origin_y * (y - 1.0f);
    a->size[0] = a->width * (side ? y : x);
    a->size[1] = a->height * (side ? x : y);
}

/* The world transform uses the original half frame. Expand only the two offsets from the optical axis in the
 * camera's orthonormal basis (damage_numbers.c, project). Depth, local name spacing and glyph size stay intact. */
static void fit_marker(struct adjustment *a, const float *v, const struct ratio *r)
{
    float dx = (a->x * v[0] + a->y * v[4] + a->z * v[8] + v[12]) * (r->gui_width - 1.0f);
    float dy = (a->x * v[1] + a->y * v[5] + a->z * v[9] + v[13]) * (r->gui_height - 1.0f);
    for (int i = 0; i < 3; i++)
        a->point[i] += dx * v[4 * i] + dy * v[4 * i + 1];
}

/* A first-level pane the game shows: in a group of the world, a null and a sprite with no parent are points alike */
static int marker_shown(const u8 *pane, const u8 *data)
{
    if (pane[PANE_DEPTH] != 1)
        return 0;
    if (pane[PANE_KIND] == KIND_NULL)
        return data[NULL_VISIBLE] & 1;
    return pane[PANE_KIND] == KIND_SPRITE && (*(const u32 *)(data + SPRITE_FLAGS) & SPRITE_SHOWN);
}

static u8 *next_pane(u8 *pane)
{
    if (pane[PANE_KIND] == KIND_NULL && *(u8 **)(pane + PANE_FIRST_CHILD))
        return *(u8 **)(pane + PANE_FIRST_CHILD);
    while (pane && !*(u8 **)(pane + PANE_NEXT))
        pane = *(u8 **)(pane + PANE_PARENT);
    return pane ? *(u8 **)(pane + PANE_NEXT) : 0;
}

/* Only reserve a temporary buffer for a group with work. Walking the single-screen wrappers is necessary for
 * backdrops. The points of the world are always first-level siblings: the four separate hunter name tags (nulls), the
 * reticles and the villagers' bubbles (sprites). `view`, the camera's matrix, is given for them alone, and no fits. */
static __attribute__((noinline)) u32 draw_fitted(u8 *group, u8 *ctx, u32 state, const struct ratio *r,
                                                const float *view, const struct fit *first, const struct fit *end)
{
    struct adjustment saved[DRAW_CAPACITY];
    int count = 0;
    u8 *pane = *(u8 **)(group + GROUP_FIRST_PANE);
    for (; pane && count < DRAW_CAPACITY; pane = view ? *(u8 **)(pane + PANE_NEXT) : next_pane(pane)) {
        u8 *data = *(u8 **)(pane + PANE_DATA);
        const struct fit *f = first;
        int sprite = pane[PANE_KIND] == KIND_SPRITE;
        if (!data)
            continue;
        if (view) {
            if (!marker_shown(pane, data))
                continue;
        } else {
            while (f != end && f->pane != *(u32 *)pane)
                f++;
            if (f == end || (f->half_x ? !sprite : pane[PANE_KIND] != KIND_NULL))
                continue;
        }
        struct adjustment *a = &saved[count++];
        a->point = (float *)(data + (sprite ? SPRITE_X : 0));
        a->x = a->point[0];
        a->y = a->point[1];
        a->z = a->point[2];
        a->size = sprite && !view ? (float *)(data + SPRITE_WIDTH) : 0;
        if (view) {
            fit_marker(a, view, r);
        } else if (sprite) {
            a->width = a->size[0];
            a->height = a->size[1];
            fit_sprite(a, f, r);
        } else {
            a->point[0] -= f->origin_x * CENTRE_X * (r->gui_width - installed()->gui_width);
        }
    }
    /* A cached command list must reflect both the first changed draw and the first draw back at the original size. */
    int cached = count && (*(u32 *)(group + GROUP_FLAGS) & GROUP_CACHED);
    if (cached)
        gui_group_changed(group);
    u32 result = gui_draw_group(group, ctx, state);
    while (count) {
        struct adjustment *a = &saved[--count];
        a->point[0] = a->x;
        a->point[1] = a->y;
        a->point[2] = a->z;
        if (a->size) {
            a->size[0] = a->width;
            a->size[1] = a->height;
        }
    }
    if (cached)
        gui_group_changed(group);
    return result;
}

u32 aspect_draw(u8 *group, u8 *ctx, u32 state)
{
    if (((*(u32 *)(ctx + CONTEXT_VIEW) >> 1) & 31) == TOP_SCREEN_VIEW) {
        const struct ratio *r = in_use();
#ifdef ASPECT_APP
        /* The game's projection of the world's points is of the view's own rectangle, which the app widens: they stand
         * where they should, and its table names none of them (hud/anchors.py) */
        if (r->gui_width != 1.0f) {
#else
        if (r->gui_width != 1.0f || r->gui_height != 1.0f) {
            const struct anchor *anchor = find_anchor(*(u32 *)group);
            if (anchor && anchor->low == anchor->high && anchor->low == WORLD_NULLS &&
                (*(u32 *)(group + GROUP_FLAGS) & GROUP_WORLD)) {
                u32 slot = camera_control;
                if (slot && *(u32 *)(slot + 0x1C))
                    return draw_fitted(group, ctx, state, r, (const float *)(slot + 0xB0), 0, 0);
            }
        }
        if (r != installed()) {
#endif
            const struct fits *table = (const struct fits *)(aspect_anchors.entries + aspect_anchors.count);
            const struct fit *first = first_fit(table, *(u32 *)group);
            const struct fit *end = first;
            while (end != table->entries + table->count && end->group == *(u32 *)group)
                end++;
            if (first != end)
                return draw_fitted(group, ctx, state, r, 0, first, end);
        }
    }
    return gui_draw_group(group, ctx, state);
}

#ifdef ASPECT_APP
/* Before FUN_00af3db0 builds a view's 2D projection, each frame: the ways of the picture the app shows now, half the
 * pixels past the game's 400 on each side (0 until the app writes it, and on a picture no wider). Its height is always
 * the game's, so aspect_rise and aspect_side_rise stay 0. An app that does not say it can (hud_request.wide_menus: one
 * older than 1.3.0, which takes this mod by itself) cuts what is past the 400 in a shop's list and leaves a preview
 * out of its frame: there the menus stay where the game has them. */
void app_picture(void)
{
    float way = (float)(hud_view.screen[2] - hud_view.screen[0]) * 0.5f - CENTRE_X;

    aspect_way = aspect_side_way = hud_request.wide_menus && way > 0.0f ? way : 0.0f;
}
#else
/* FUN_00aeee7c's store of a view's aspect */
void aspect_store(float aspect, int view, char *camera)
{
    *(float *)(camera + CAMERA_ASPECT) = view == BOTTOM_SCREEN_VIEW ? aspect : aspect * in_use()->view;
}

/* sizes: the s0, s1 FUN_00b70fc0 will get, the sides of the view's rectangle: s0 the screen's height, s1 its width. Only the
 * whole top screen changes: FUN_00af3db0 also serves the bottom screen and the sub-views */
void aspect_gui_sizes(float *sizes)
{
    if (sizes[0] == VIEW_SHORT_SIDE && sizes[1] == VIEW_LONG_SIDE) {
        const struct ratio *ratio = in_use();

        sizes[0] *= ratio->gui_height;
        sizes[1] *= ratio->gui_width;
        aspect_way = CENTRE_X * (ratio->gui_width - installed()->gui_width);
        aspect_side_way = CENTRE_X * (ratio->gui_width - 1.0f);
        aspect_side_rise = CENTRE_Y * (ratio->gui_height - 1.0f);
        aspect_rise = CENTRE_Y * (ratio->gui_height - installed()->gui_height);
    }
}

/* FUN_00b972d8's store of a panel's place on the top screen. The minimap goes to its corner, the top right, of the wider
 * interface: a layout's x grows to the left and its y upwards. */
void aspect_panel_place(float x, float y, char *group, int kind)
{
    if (kind == PANEL_MINIMAP) {
        const struct ratio *ratio = in_use();

        x -= CENTRE_X * (ratio->gui_width - 1.0f);
        y += CENTRE_Y * (ratio->gui_height - 1.0f);
    }
    *(float *)(group + GROUP_X) = x;
    *(float *)(group + GROUP_Y) = y;
}

/* FUN_00b9db98's place of a monster's minimap icon (its group's and its pane's, filled by FUN_00ba106c), which the
 * game then tests against the map's square in the game's frame: off it, FUN_00b954ec draws the icon under the map.
 * The icon moved with the minimap (aspect_panel_place: FUN_00b954ec places it through FUN_00b972d8 just before), so
 * the move is taken back from the place the test reads. */
void aspect_minimap_icon(float *place)
{
    const struct ratio *ratio = in_use();

    place[0] += CENTRE_X * (ratio->gui_width - 1.0f);
    place[1] -= CENTRE_Y * (ratio->gui_height - 1.0f);
}
#endif

/* The side a box from `low` to `high` pixels of the 400 wide frame keeps to: the rule of interface/hud/anchors.py side_of */
static int side_of(float low, float high)
{
    float centre;

    if (low <= aspect_data.edge_margin && high >= FRAME_WIDTH - aspect_data.edge_margin)
        return SIDE_CENTRE;
    if (high <= CENTRE_X + aspect_data.half_margin)
        return SIDE_LEFT;
    if (low >= CENTRE_X - aspect_data.half_margin)
        return SIDE_RIGHT;
    centre = (low + high) * 0.5f - CENTRE_X;
    if (centre < -aspect_data.dead_zone)
        return SIDE_LEFT;
    return centre > aspect_data.dead_zone ? SIDE_RIGHT : SIDE_CENTRE;
}

static const struct anchor *find_anchor(unsigned hash)
{
    unsigned low = 0, high = aspect_anchors.count;

    while (low < high) {
        unsigned middle = low + (high - low) / 2;
        unsigned found = aspect_anchors.entries[middle].hash;

        if (found == hash)
            return &aspect_anchors.entries[middle];
        if (found < hash)
            low = middle + 1;
        else
            high = middle;
    }
    return 0;
}

/* The side of a group the code moves by writing its first nulls (interface/hud/anchors.py follow_nulls): `low` and
 * `high` are the box under them with them at 0, `x` the group's translate. The walk stops at the first pane that is no
 * null, whose data has another shape. */
static int side_under_nulls(const char *group, float x, float low, float high)
{
    const char *pane = *(const char *const *)(group + GROUP_FIRST_PANE);
    float scale = 1.0f;

    while (pane != 0 && pane[PANE_KIND] == KIND_NULL) {
        const char *data = *(const char *const *)(pane + PANE_DATA);

        x += scale * *(const float *)data;
        scale *= *(const float *)(data + NULL_SCALE_X);
        pane = *(const char *const *)(pane + PANE_FIRST_CHILD);
    }
    return side_of(CENTRE_X - x - scale * (CENTRE_X - low), CENTRE_X - x - scale * (CENTRE_X - high));
}

/* The anchor's signs of a HUD or corner code (anchors.py hud_code, corner_code): x in bits 2-3, y in bits 0-1, each + 1 */
static int code_bits(int code)
{
    return code >= CORNER_CODES ? code - CORNER_CODES : code - HUD_CODES;
}

/* The interface's width and height its files were fitted to: the installer's ratio for the HUD's, the game's frame (1)
 * for a corner's */
static float fitted_width(int code)
{
    return code >= CORNER_CODES ? 1.0f : installed()->gui_width;
}

#ifndef ASPECT_APP
static float fitted_height(int code)
{
    return code >= CORNER_CODES ? 1.0f : installed()->gui_height;
}
#endif

/* FUN_00ae65f8's load of a group's second translate, which it adds to the group's place as it draws the group: that
 * translate, with the group's way to its side of the wider interface. A layout's x grows to the left, a pixel's to the
 * right. The side counts where the game has the group now, so a group the code moves to the other column follows it. The
 * HUD's files are at their sides of the installer's ratio: it takes the way from there; a corner's are the game's. */
float aspect_group_x(const char *group, const char *context)
{
    float second = *(const float *)(group + GROUP_SECOND_X);
    const struct anchor *anchor;
    int side;

    if (((*(const unsigned *)(context + CONTEXT_VIEW) >> 1) & 0x1F) != TOP_SCREEN_VIEW)
        return second;
    anchor = find_anchor(*(const unsigned *)group);
    if (!anchor)
        return second;
    if (anchor->low == anchor->high && anchor->low == WORLD_NULLS)
        return second;
    if (anchor->low == anchor->high && anchor->low >= HUD_CODES)
        return second + (float)((code_bits(anchor->low) >> 2) - 1) * CENTRE_X
            * (in_use()->gui_width - fitted_width(anchor->low));
    if (anchor->low == anchor->high) {
        side = anchor->low;
    } else {
        float translate = *(const float *)(group + GROUP_X) + second;

        side = anchor->low > anchor->high
            ? side_under_nulls(group, translate, (float)anchor->high, (float)anchor->low)
            : side_of((float)anchor->low - translate, (float)anchor->high - translate);
    }
    return second - (float)side * CENTRE_X * (in_use()->gui_width - 1.0f);
}

#ifdef ASPECT_APP
/* The rectangle FUN_00aee0f0 is to read, in the game's frame, which the app centres in its picture (viewport_region.h in
 * the app): a sub-view at a side goes with its frame, by the same way. The game's own stays as it is. */
const struct rect *aspect_rect(const struct rect *rect)
{
    int left = (float)rect->left <= aspect_data.sub_view_margin;
    int right = (float)rect->right >= FRAME_WIDTH - aspect_data.sub_view_margin;
    int shift = (right - left) * (int)(aspect_side_way + 0.5f);

    aspect_state = *rect;
    aspect_state.left += shift;
    aspect_state.right += shift;
    return &aspect_state;
}
#else
/* The same load of the second translate's y: only the HUD and the corners keep to the top and the bottom of a taller
 * interface. A layout's y grows upwards. */
float aspect_group_y(const char *group, const char *context)
{
    float second = *(const float *)(group + GROUP_SECOND_Y);
    const struct anchor *anchor;

    if (((*(const unsigned *)(context + CONTEXT_VIEW) >> 1) & 0x1F) != TOP_SCREEN_VIEW)
        return second;
    anchor = find_anchor(*(const unsigned *)group);
    if (!anchor || anchor->low != anchor->high || anchor->low < HUD_CODES)
        return second;
    return second + (float)((code_bits(anchor->low) & 3) - 1) * CENTRE_Y
        * (in_use()->gui_height - fitted_height(anchor->low));
}

static int moved(float at, int centre, float factor)
{
    return (int)((float)centre + (at - (float)centre) / factor + 0.5f);
}

/* The rectangle FUN_00aee0f0 is to read, which copies it: the same place of the interface, now that its units changed and
 * the frame around it went to its side. The game's own stays as it is: it may be a constant. */
const struct rect *aspect_rect(const struct rect *rect)
{
    const struct ratio *ratio = in_use();
    int left = !aspect_view_centred && (float)rect->left <= aspect_data.sub_view_margin;
    int right = !aspect_view_centred && (float)rect->right >= FRAME_WIDTH - aspect_data.sub_view_margin;
    float shift = (float)(right - left) * CENTRE_X * (ratio->gui_width - 1.0f);

    aspect_state.left = moved((float)rect->left + shift, CENTRE_X, ratio->gui_width);
    aspect_state.top = moved((float)rect->top, CENTRE_Y, ratio->gui_height);
    aspect_state.right = moved((float)rect->right + shift, CENTRE_X, ratio->gui_width);
    aspect_state.bottom = moved((float)rect->bottom, CENTRE_Y, ratio->gui_height);
    return &aspect_state;
}
#endif
