/* MH4G's letters in MH4U come and go with the memory (interface/japanese_text/letters.py).
 *
 * The game's font has its own page and a small one of the mod's, with what the Japanese keyboard shows (font.py). An
 * archive of the mod's own holds a second font with the letters of both games, whose first pages are those two, by name.
 * While that font is in the slot of the texts' font (gui_font 0) every text has the letters; while it is out the game
 * draws a "？" for those its own lacks, as without the mod.
 *
 *   letters_frame   for sCollision_frame_end where sMhMain's frame calls it (0xAF5364), on the main thread, before the
 *                   scenes move: the letters come in once a scene has loaded and the memory has room, go out as the
 *                   next scene is about to load, and the texts already laid out get the letters or the "？";
 *   letters_film    for sMovie_player_claim where movie_player_open calls it (0x965588), before a film asks for
 *                   memory: they go out first (B643);
 *   letters_alloc, letters_alloc_back   the two real allocations of the heaps' class (its slots + 0x28 and + 0x34):
 *                   when the Resource heap has no room they ask again if the main thread let the letters go;
 *   letters_glyph   for font_find_glyph where text_glyphs_place calls it (0xAE40B8; r1 the character, fp the glyph's
 *                   sprite): notes the character in a word of the sprite that nothing uses. The game keeps no text once
 *                   it is laid out: with it the glyph finds its cell in the other font;
 *   letters_measure for gui_font where FUN_00cffcc8 ends on it (0xCFFCE8): the open keyboard's parts keep that font to
 *                   measure with, without holding it, so they get the game's, which never goes. It gives a letter it
 *                   lacks the width of the "？", which is the letter's.
 *
 *   letters_typing  for the Japanese keyboard (keyboard.c): whether the letters are in and its dictionary has room.
 *
 * A letter the game lacks is as wide as the "？" that stands for it (14 of advance, a cell of 16 x 16), so the glyph
 * changes its page and cell and nothing moves. Where the heap is large (letters_data.always: a New 3DS, the recompiled
 * game) they stay in, films and scenes included.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with letters.ld); the game's functions and variables
 * are named in blocks/ GAME_SYMBOLS.
 */

typedef unsigned char u8;
typedef unsigned int u32;
typedef float f32;

/* letters.py letters_data */
struct letters_data {
    u32 size;                   /* what the second font takes of Resource */
    u32 reserve;                /* the free block left after it, or it does not come in */
    u32 always;                 /* a Resource heap this large keeps it for ever */
    u32 quiet;                  /* frames without a load before it comes in */
    u32 again;                  /* the same after a block took its room */
    u32 dictionary;             /* the free block the Japanese dictionary's largest file takes ... */
    u32 dictionary_rest;        /* ... and what the others do, most of them before it */
    char archive[32];
    char font[32];
};

struct letters_state {
    u8 *font;                   /* the second font while it is in (keyboard.c reads it) */
    u8 *base;                   /* the game's, held meanwhile */
    u8 *archive;                /* its archive while it loads */
    u8 *shown;                  /* the font the texts were last given */
    void *main;                 /* the main thread */
    u32 quiet;
    u8 wanted;                  /* another thread needs the memory */
    u8 kept_out;                /* NEEDED or NO_FONT; 0 again with the next scene */
    u8 held;                    /* published to the loader until release has finished */
    u8 busy;                    /* main thread inside a font change or a layout walk */
};
#define NEEDED 1                /* a block took the room: in again later */
#define NO_FONT 2               /* the archive has no font: not in this scene */

extern const struct letters_data letters_data;
extern struct letters_state letters_state;

#define WORD(base, at) (*(u32 *)((u8 *)(base) + (at)))
#define PART(base, at) (*(u8 **)((u8 *)(base) + (at)))

/* The game's (blocks/ GAME_SYMBOLS) */
extern u8 *gui_control, *resource_manager, *mh_area, *movie_manager, *sunit, *texture_memory;
extern const u8 layout_font_dti[], archive_dti[];
extern void layout_draw(void);
extern u8 *gui_font(u8 *gui, u32 slot);
extern void gui_set_font(u8 *gui, u32 slot, u8 *font);
extern void layout_font_blank(u8 *font, u32 code);
extern const u32 *font_find_glyph(u8 *font, u32 code);
extern u32 text_outline_count(const u8 *style);
extern void gui_group_changed(u8 *group);
extern void resource_add_ref(u8 *resource);
extern void resource_release(u8 *resource);
extern void mt_cs_enter(void *lock);
extern void mt_cs_leave(void *lock);
extern void svc_sleep_thread(u32 low, u32 high);
extern void collision_frame_end(void *collision);
extern u32 movie_player_claim(void *movies, void *player);
extern void *heap_alloc_first_fit(u8 *heap, u32 size, u32 align, const char *name, u32 kind);
extern void *heap_alloc_last_fit(u8 *heap, u32 size, u32 align, u32 owner, u32 kind);

#define TEXT_SLOT 0
#define BLANK 0xFF1F            /* "？", as load_language_step picks it */

/* sResource */
#define LOAD_SLOT (0x38 / 4)
#define LOAD_NOW 1
#define LOAD_LATER 2            /* on the loader's thread */
#define LOADER_QUEUED 0xA488
#define LOADER_BUSY 0xA4D0
#define RESOURCE_FLAGS 0x50
#define LOADED 1
#define FAILED 0x10

/* rLayoutFont: its file, and there the pages (0x24 bytes: rTexture, name, nDraw::Texture, scale of x and of y) */
#define FONT_FILE 0x64
#define FILE_PAGE_COUNT 0x0C
#define FILE_PAGES 0x20
#define PAGE_WORDS 9
#define LAST_FRAME 4            /* nDraw::Resource: the frame the GPU last used it */

/* MtExHeapAllocator */
#define HEAP_SIZE 0x0C
#define HEAP_LOCK 0x3C
#define HEAP_FREE 0x54          /* its first free block: + 4 the next, + 0x14 its size */

/* sMhArea's stack of scenes */
#define AREA_NEXT 0x381C
#define AREA_SLOTS 0x3820
#define AREA_COUNT 8
#define AREA_STARTED 0x14
#define MOVIE_PLAYER 0x14

/* sUnit's lines, uLayout, its groups, their panes */
#define UNIT_LINE(n) (0x20 + 0x18 * (n))
#define UNIT_LINES 0x614
#define UNIT_NEXT 0x0C
#define DRAW_SLOT (0x30 / 4)
#define LAYOUT_GROUPS 0x154
#define LAYOUT_COUNT 0x160
#define GROUP_PANES 8
#define PANE_DATA 8
#define PANE_KIND 0x10
#define PANE_NEXT 0x14
#define PANE_CHILD 0x20
#define KIND_TEXT 2
#define TEXT_STYLE 8
#define TEXT_SPRITES 0x74

/* A glyph's sprite, in words */
#define SPRITE_PAGE 1           /* 0x80000000 | the font's slot << 24 | the page */
#define SPRITE_CODE 3           /* the character: letters_glyph's */
#define SPRITE_WIDTH 8          /* 0 for a line break */
#define SPRITE_UV 12
#define FIRST_LETTER 0x2010     /* the lowest letter the game's font lacks */

#define NAP (5 * 1000 * 1000u)  /* 5 ms, in ns */
#define NAPS_LOAD 200           /* a load of its own is waited for a second at most */
#define NAPS_MAIN 60            /* the main thread: nine frames */

static void *thread(void)
{
    void *local;
    __asm__("mrc p15, 0, %0, c13, c0, 3" : "=r"(local));
    return local;
}

static u8 *resource_heap(void)
{
    return PART(texture_memory, 4);
}

static u32 stays(void)
{
    return WORD(resource_heap(), HEAP_SIZE) >= letters_data.always;
}

static u8 *load(const void *dti, const char *path, u32 how)
{
    u8 *manager = resource_manager;

    return (*(u8 *(***)(u8 *, const void *, const char *, u32))manager)[LOAD_SLOT](manager, dti, path, how);
}

static u32 *pages(u8 *font)
{
    return (u32 *)PART(PART(font, FONT_FILE), FILE_PAGES);
}

/* The second font out of the slot and out of memory on the main thread alone. Its pages
 * are given back at once instead of a frame later: the GPU, still on the last picture, may draw a letter wrong in it */
static void drop(void)
{
    u8 *font = letters_state.font, *base = letters_state.base;
    u32 *page, n;

    if (!font)
        return;
    letters_state.font = 0;
    if (gui_font(gui_control, TEXT_SLOT) == font)
        gui_set_font(gui_control, TEXT_SLOT, base);
    page = pages(font);
    n = WORD(PART(font, FONT_FILE), FILE_PAGE_COUNT);
    while (n-- > WORD(PART(base, FONT_FILE), FILE_PAGE_COUNT))          /* all but the game's, which come first */
        WORD(page[n * PAGE_WORDS + 2], LAST_FRAME) = ~0u;
    resource_release(font);
    resource_release(base);
}

/* The main thread's: a load of its own on its way ends first */
static void out(void)
{
    u8 *archive = letters_state.archive;
    u32 n;

    if (archive) {
        for (n = 0; n < NAPS_LOAD && !(WORD(archive, RESOURCE_FLAGS) & (LOADED | FAILED)); n++)
            svc_sleep_thread(NAP, 0);
        letters_state.archive = 0;
        resource_release(archive);
    }
    drop();
    __atomic_store_n(&letters_state.wanted, 0, __ATOMIC_RELAXED);
    __atomic_store_n(&letters_state.held, 0, __ATOMIC_RELEASE);
    letters_state.quiet = 0;
}

/* The archive has loaded: its font in the slot. The font keeps its pages, and the archive goes */
static void in(u8 *archive)
{
    u8 *font = 0, *base = gui_font(gui_control, TEXT_SLOT);

    if (WORD(archive, RESOURCE_FLAGS) & LOADED)
        font = load(layout_font_dti, letters_data.font, LOAD_NOW);
    letters_state.archive = 0;
    resource_release(archive);
    if (!font) {
        letters_state.kept_out = NO_FONT;
        return;
    }
    if (!base || pages(base)[0] != pages(font)[0]) {        /* the staff roll's font: later */
        resource_release(font);
        return;
    }
    layout_font_blank(font, BLANK);
    resource_add_ref(base);
    letters_state.base = base;
    letters_state.font = font;
}

/* Whether a block of Resource has room for `wanted` bytes once the first that holds `before` has taken them: the heap
 * gives the first one that is large enough */
static u32 room(u32 wanted, u32 before)
{
    u8 *heap = resource_heap();
    const u32 *block;

    mt_cs_enter(heap + HEAP_LOCK);
    for (block = (const u32 *)WORD(heap, HEAP_FREE); block && block[5] < wanted + before;
         block = (const u32 *)block[1])
        if (block[5] >= before)
            before = 0;
    mt_cs_leave(heap + HEAP_LOCK);
    return block != 0;
}

/* A scene is about to load: one waits for its turn, or has not started */
static u32 leaving(void)
{
    u8 *area, *areas = mh_area;
    u32 n;

    if (!areas || PART(areas, AREA_NEXT))
        return 1;
    for (n = 0; n < AREA_COUNT && (area = PART(areas, AREA_SLOTS + 4 * n)); n++)
        if (!area[AREA_STARTED])
            return 1;
    return 0;
}

/* The glyphs of a text get their cells in `font`: 1 when one changed */
static u32 text_letters(const u8 *text, u8 *sprites, u8 *font)
{
    u32 layers = text_outline_count(text + TEXT_STYLE) + 1, left = WORD(text, TEXT_SPRITES), layer = 0, changed = 0;
    const u32 *glyph = 0;

    for (; sprites && left; sprites = PART(sprites, PANE_NEXT), left--) {
        u32 *sprite = (u32 *)PART(sprites, PANE_DATA);

        if (!layer) {                   /* a character's first sprite: its outline's follow, all of one cell */
            layer = layers;
            glyph = 0;
            if (sprite[SPRITE_CODE] >= FIRST_LETTER && sprite[SPRITE_WIDTH] && sprite[SPRITE_PAGE] >> 24 == 0x80)
                glyph = font_find_glyph(font, sprite[SPRITE_CODE]);
        }
        layer--;
        if (glyph && ((glyph[1] ^ sprite[SPRITE_PAGE]) & 0xFF)) {
            const f32 *scale = (const f32 *)(pages(font) + (glyph[1] & 0xFF) * PAGE_WORDS + 3);
            f32 *uv = (f32 *)sprite + SPRITE_UV;

            sprite[SPRITE_PAGE] = 0x80000000 | (glyph[1] & 0xFF);
            uv[0] = (f32)(glyph[1] >> 8 & 0xFFF) * scale[0];
            uv[1] = (f32)(glyph[1] >> 20) * scale[1];
            uv[2] = (f32)(glyph[2] & 0xFFF) * scale[0];
            uv[3] = (f32)(glyph[2] >> 12 & 0xFFF) * scale[1];
            changed = 1;
        }
    }
    return changed;
}

static u32 pane_letters(u8 *pane, u8 *font)
{
    u32 changed = 0;

    for (; pane; pane = PART(pane, PANE_NEXT)) {
        u8 *holder = PART(pane, PANE_NEXT);

        if (pane[PANE_KIND] == KIND_TEXT && holder) {   /* its glyphs hang from the pane after it */
            changed |= text_letters(PART(pane, PANE_DATA), PART(holder, PANE_CHILD), font);
            pane = holder;
        } else if (PART(pane, PANE_CHILD))
            changed |= pane_letters(PART(pane, PANE_CHILD), font);
    }
    return changed;
}

/* Every text on the screens. A group whose glyphs changed is recorded again: its ready list of commands names the
 * pages of the font it had */
static void texts_letters(u8 *font)
{
    u32 line, n;
    u8 *unit, *group;

    for (line = 0; line < WORD(sunit, UNIT_LINES); line++)
        for (unit = PART(sunit, UNIT_LINE(line)); unit; unit = PART(unit, UNIT_NEXT)) {
            if ((*(void (***)(void))unit)[DRAW_SLOT] != layout_draw)
                continue;
            for (n = 0; n < WORD(unit, LAYOUT_COUNT); n++) {
                group = PART(PART(unit, LAYOUT_GROUPS), 4 * n);
                if (group && pane_letters(PART(group, GROUP_PANES), font))
                    gui_group_changed(group);
            }
        }
}

static void step(void)
{
    u8 *manager = resource_manager, *archive = letters_state.archive, *font;
    u32 away, wanted;

    if (!gui_control || !manager || !texture_memory || !sunit)
        return;
    if (!letters_state.main)
        letters_state.main = thread();
    away = leaving();
    wanted = __atomic_load_n(&letters_state.wanted, __ATOMIC_RELAXED);
    if (wanted)
        letters_state.kept_out = NEEDED;
    if (away)
        letters_state.kept_out = 0;
    if (wanted || (away && !stays()))
        out();
    else if (archive) {
        if (WORD(archive, RESOURCE_FLAGS) & (LOADED | FAILED))
            in(archive);
    } else if (!letters_state.font) {
        /* without the game's font in the slot, its page, which the second one names, is not in memory yet */
        if (away || letters_state.kept_out == NO_FONT || !gui_font(gui_control, TEXT_SLOT)
                || WORD(manager, LOADER_QUEUED) || manager[LOADER_BUSY] || PART(movie_manager, MOVIE_PLAYER))
            letters_state.quiet = 0;
        else if (++letters_state.quiet >= (letters_state.kept_out ? letters_data.again : letters_data.quiet)) {
            letters_state.quiet = 0;
            letters_state.kept_out = 0;
            if (room(letters_data.size + letters_data.reserve, 0))
                letters_state.archive = load(archive_dti, letters_data.archive, LOAD_LATER);
        }
    }
    font = gui_font(gui_control, TEXT_SLOT);
    if (letters_state.font && font == letters_state.base) {     /* just in, or the game set its own again */
        font = letters_state.font;
        gui_set_font(gui_control, TEXT_SLOT, font);
        letters_state.shown = 0;
    }
    if (font != letters_state.shown && (letters_state.font ? font == letters_state.font
                                                           : letters_state.shown && font == letters_state.base)) {
        texts_letters(font);
        letters_state.shown = font;
    }
}

__attribute__((section(".text.entry"), used)) void letters_frame(void *collision)
{
    letters_state.busy = 1;
    step();
    __atomic_store_n(&letters_state.held, letters_state.font || letters_state.archive, __ATOMIC_RELEASE);
    letters_state.busy = 0;
    collision_frame_end(collision);
}

__attribute__((used)) u32 letters_film(void *movies, void *player)
{
    if (!stays() && thread() == letters_state.main && !letters_state.busy) {
        letters_state.busy = 1;
        out();
        letters_state.busy = 0;
    }
    return movie_player_claim(movies, player);
}

__attribute__((used)) u8 *letters_measure(u8 *gui, u32 slot)
{
    u8 *font = gui_font(gui, slot);

    return font && font == letters_state.font ? letters_state.base : font;
}

/* With the keyboard open: whether the letters are in, and with `dictionary` whether the Japanese one fits too: 1 now, 2
 * its largest file while the usual one, whose room is for the others, is still in */
__attribute__((used)) u32 letters_typing(u32 dictionary)
{
    return letters_state.font && (!dictionary ||
                                  room(letters_data.dictionary, dictionary == 1 ? letters_data.dictionary_rest : 0));
}

/* A loader may itself be awaited by the main thread. Leave the request pending on timeout and return the heap's
 * failure. Only the main thread knows when it has finished reading the font (B1194). */
static u32 relieved(const u8 *heap)
{
    u32 n;

    if (!__atomic_load_n(&letters_state.held, __ATOMIC_ACQUIRE) || heap != resource_heap())
        return 0;
    if (thread() == letters_state.main) {
        if (letters_state.busy)
            return 0;
        letters_state.busy = 1;
        letters_state.kept_out = NEEDED;
        out();
        letters_state.busy = 0;
        return 1;
    }
    __atomic_store_n(&letters_state.wanted, 1, __ATOMIC_RELAXED);
    for (n = 0; n < NAPS_MAIN && __atomic_load_n(&letters_state.held, __ATOMIC_ACQUIRE); n++)
        svc_sleep_thread(NAP, 0);
    return !__atomic_load_n(&letters_state.held, __ATOMIC_ACQUIRE);
}

__attribute__((used)) void *letters_alloc(u8 *heap, u32 size, u32 align, const char *name, u32 kind)
{
    void *block = heap_alloc_first_fit(heap, size, align, name, kind);

    return block || !relieved(heap) ? block : heap_alloc_first_fit(heap, size, align, name, kind);
}

__attribute__((used)) void *letters_alloc_back(u8 *heap, u32 size, u32 align, u32 owner, u32 kind)
{
    void *block = heap_alloc_last_fit(heap, size, align, owner, kind);

    return block || !relieved(heap) ? block : heap_alloc_last_fit(heap, size, align, owner, kind);
}

__asm__(
    "    .section .text.letters_glyph, \"ax\", %progbits\n"
    "    .arm\n"
    "    .global letters_glyph\n"
    "    .type letters_glyph, %function\n"
    "letters_glyph:\n"
    "    str r1, [fp, #0x0C]\n"         /* SPRITE_CODE */
    "    b font_find_glyph\n"
    "    .size letters_glyph, . - letters_glyph\n"
    "    .previous\n"
);
