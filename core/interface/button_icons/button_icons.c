/* Button Icons (blocks `button_icons_code` and `button_icons_data`, variable
 * `button_icons_state`): the pictures of the buttons on the game's screens, of the pad the player chose.
 *
 * Every screen draws its button pictures from one texture, cmn_win00_ID, in core_common.arc, which stays loaded. The
 * mod adds a second one there with the seven cells of every style, the game's own first (art.py TEXTURE), and this
 * copies the chosen style's cells over the loaded sheet: the archive's own bytes are never changed, and the game's
 * style is put back the same way. A cell already right is only read, so the frames between two changes write nothing.
 * The sheet is looked at again now and then because the game can load its archive anew.
 *
 * Both are ETC1A4 in the linear heap, as the file has them: 8 x 8 tiles in rows, each four blocks of 4 x 4 texels in
 * the order (0, 0), (1, 0), (0, 1), (1, 1), 16 bytes a block. The GPU reads them past the data cache, so a change is
 * flushed with the call the game flushes its command lists with.
 *
 * Build: tools/build/build_code_space.py (ARM, linked with button_icons.ld); game addresses are blocks GAME_SYMBOLS.
 */

typedef unsigned int u32;
typedef unsigned char u8;

#define W(base, offset) (*(u32 *)((u32)(base) + (offset)))
#define B(base, offset) (*(u8 *)((u32)(base) + (offset)))

#define RESOURCE_GET 0x38           /* sResource's vtable: a resource by its type and name, referenced */
#define REGISTERED_ONLY 0x80        /* ... only one an archive has loaded: 0 for any other, no file looked for */
#define TEXTURE_OBJECT 0xD0         /* rTexture: its GPU texture, stored once its pixels are in place */
#define TEXTURE_MEMORY 0x11         /* the GPU texture: where its pixels are, 0 the linear heap */
#define TEXTURE_BYTES 0x14
#define TEXTURE_PIXELS 0x18

#define PATH_BYTES 36               /* button_icons.py */
#define CELLS 7                     /* art.py SHEET_CELLS */
#define BLOCK_WORDS 4
#define TILE_BYTES 64

struct button_icons_data {          /* button_icons.py icons_data */
    char sheet[PATH_BYTES], art[PATH_BYTES];
    u32 sheet_bytes, art_bytes;     /* their sizes: another texture is left alone */
    u8 sheet_tiles, art_tiles;      /* tiles in a row */
    u8 styles;                      /* the option's values, the game's first */
    u8 again;                       /* frames between two looks at the sheet */
    struct { u8 x, y, width, height; } cells[CELLS];        /* in the sheet, in blocks */
    struct { u8 x, y; } from[STYLES][CELLS];                /* each style's cells in the art, in blocks */
};

struct button_icons_state {
    u8 style;                       /* the style last asked for */
    u8 wait;                        /* frames until the next look */
};

extern const struct button_icons_data button_icons_data;
extern struct button_icons_state button_icons_state;
extern u32 resource_manager;            /* the variable holding sResource */
extern const u32 texture_dti[];         /* rTexture's type */
void resource_release(u32 resource);    /* FUN_00be2768 */
u32 gpu_flush(u32 address, u32 bytes);  /* FUN_0056cf08 */

typedef u32 (*resource_get)(u32 manager, const u32 *type, const char *name, u32 flags);

_Static_assert(sizeof(struct button_icons_data) <= DATA_SIZE, "blocks: button_icons_data");
_Static_assert(sizeof(struct button_icons_state) <= STATE_SIZE, "blocks: button_icons_state");

/* The pixels of a loaded texture of `bytes` bytes in the linear heap; 0 for any other */
static u32 pixels_of(u32 resource, u32 bytes)
{
    u32 texture = resource != 0 ? W(resource, TEXTURE_OBJECT) : 0;

    if (texture == 0 || B(texture, TEXTURE_MEMORY) != 0 || W(texture, TEXTURE_BYTES) != bytes)
        return 0;
    return W(texture, TEXTURE_PIXELS);
}

static u32 *block_at(u32 pixels, u32 tiles, u32 x, u32 y)
{
    return (u32 *)(pixels + ((y >> 1) * tiles + (x >> 1)) * TILE_BYTES + ((y & 1) * 2 + (x & 1)) * 16);
}

/* The cells of `style` over the sheet's: 1 when a block changed */
static int copy_cells(u32 sheet, u32 art, u32 style)
{
    const struct button_icons_data *data = &button_icons_data;
    u32 cell, x, y, word;
    int changed = 0;

    for (cell = 0; cell < CELLS; cell++)
        for (y = 0; y < data->cells[cell].height; y++)
            for (x = 0; x < data->cells[cell].width; x++) {
                u32 *to = block_at(sheet, data->sheet_tiles, data->cells[cell].x + x, data->cells[cell].y + y);
                const u32 *from = block_at(art, data->art_tiles, data->from[style][cell].x + x,
                                           data->from[style][cell].y + y);

                for (word = 0; word < BLOCK_WORDS; word++)
                    if (to[word] != from[word]) {
                        to[word] = from[word];
                        changed = 1;
                    }
            }
    return changed;
}

/* mod_options.c mod_frame, each frame of every scene, with the option's value */
void button_icons_frame(u32 style)
{
    const struct button_icons_data *data = &button_icons_data;
    struct button_icons_state *state = &button_icons_state;
    resource_get get;
    u32 sheet, art, to, from;

    if (style >= data->styles || resource_manager == 0)
        return;
    if (state->style == style && state->wait != 0) {
        state->wait--;
        return;
    }
    state->style = (u8)style;
    state->wait = data->again;
    get = (resource_get)W(W(resource_manager, 0), RESOURCE_GET);
    sheet = get(resource_manager, texture_dti, data->sheet, REGISTERED_ONLY);
    art = get(resource_manager, texture_dti, data->art, REGISTERED_ONLY);
    to = pixels_of(sheet, data->sheet_bytes);
    from = pixels_of(art, data->art_bytes);
    if (to != 0 && from != 0 && copy_cells(to, from, style))
        gpu_flush(to, data->sheet_bytes);
    if (art != 0)
        resource_release(art);
    if (sheet != 0)
        resource_release(sheet);
}
