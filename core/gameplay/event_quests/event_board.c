/* Event quests from the game's files on the event board.
 *
 * The quests load with the Gathering Hall's list (event_board.py puts their numbers in it), so they are in the quest
 * manager's list from the moment the player enters a hall, with or without downloads in the save. The game puts only
 * the downloads it has just read on the event board's pages (FUN_006ba210), and takes a downloaded quest at the counter
 * only when its reward and monsters are the ones its number had. Three calls change that:
 *
 *   0x9D9168  FUN_009d90fc's `bl FUN_006ae940` (the event board opens: the reading of the downloads starts, 2 when
 *             they were read before) -> event_board_read_start
 *   0x9D91AC  FUN_009d90fc's `bl FUN_0069dfb0` (the reading, a frame: more than 0 when it is over) ->
 *             event_board_read_step
 *   0x9B8678  FUN_009b8544's `bl FUN_0069d4c0` (a downloaded quest taken at the counter: its file is genuine) ->
 *             event_board_genuine
 *
 * When the reading is over the pages are made again from every quest in the list: ours, then the downloads (one the
 * game dropped because ours has its number is not in the list, and the save keeps it). A quest the player cannot take
 * now is left out, so that a page never outgrows its 64 places: the twelve story quests of the G Rank downloads are
 * closed in the Elder Hall, the only place with a G Rank counter (FUN_00a15b60). The game counts and draws the pages as
 * it did.
 *
 * The code is the town's pack's: with the pack out each call is the game's.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with event_board.ld).
 */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;

#define READ_BEFORE 2             /* FUN_006ae940: the downloads are in the list already */

/* The quest manager's fields, from the word that holds its list's table (event_board_data.table) */
#define LIST 0x4                  /* the loaded files: an array of rQuestData *, */
#define LIST_COUNT 0xC            /* and how many */
#define PAGES 0xE0                /* the counter's categories: u16[23][64] quest numbers, */
#define PAGE_COUNTS 0xC60         /* and u16[23] how many each holds */
#define LIST_FLAGS 0xC98
#define FLAG_LOBBY 4              /* the list ends with the four places of the quests the room has posted */
#define LOBBY_PLACES 4
#define PAGE_BYTES 0x80

#define FILE_DATA 0x64            /* rQuestData: the quest file; its first word is its header's offset */
#define HEADER_QUEST 0x20

#define PAGE_LOW 0x10             /* the event board's categories: Low Rank, */
#define PAGE_HIGH 0x11            /* High Rank, */
#define PAGE_G 0x12               /* G Rank, */
#define PAGE_ARENA 0x13           /* and the Arena counter's */
#define EVENT_PAGES 4

struct event_board_data {
    u32 table;                    /* the quest manager's field of the list's table: the version's */
};

extern const struct event_board_data event_board_data;
extern const u16 event_board_ids[];                       /* our quests' numbers, 0-ended */
extern u8 *lobby_scene;

extern void quest_list_lobby_drop(u8 *manager);                             /* FUN_006b8ad4 */
extern s32 quest_dlc_read_start(u8 *manager, u32 arena);                    /* FUN_006ae940 */
extern s32 quest_dlc_read_step(u8 *manager);                                /* FUN_0069dfb0 */
extern u32 quest_file_is_genuine(u8 *manager, u8 *file, u32 c, u32 d);      /* FUN_0069d4c0 */
extern u32 quest_available(u8 *lobby, u32 quest, u32 card, u32 offers);     /* FUN_00a15b60 */
extern void quest_category_add(u8 *manager, u32 quest, u32 page, u8 *file); /* FUN_0069caa8 */
extern void mt_memclr(void *at, u32 size);

s32 event_board_read_start(u8 *manager, u32 arena) __attribute__((section(".text.entry")));

/* The number of a quest file of the list, 0 without one */
static u32 quest_number(const u8 *file)
{
    const u8 *data;

    if (file == 0 || (data = *(u8 *const *)(file + FILE_DATA)) == 0)
        return 0;
    return *(const u16 *)(data + *(const u32 *)data + HEADER_QUEST);
}

/* The page of an event quest by its number, as FUN_006ba210 gives it to a download; 0 for any other quest */
static u32 event_page(u32 quest)
{
    if (quest < 60000 || (quest > 61999 && quest < 62101))
        return 0;
    if (quest < 60100)
        return PAGE_LOW;
    if (quest < 60201 || (quest > 62100 && quest < 62201))
        return PAGE_HIGH;
    if (quest < 61001 || quest > 62200)
        return PAGE_G;
    return PAGE_ARENA;
}

/* The event board's pages again, from the quests of the list */
static void make_pages(u8 *manager)
{
    u8 *fields = manager + event_board_data.table;
    u8 **list = *(u8 ***)(fields + LIST);
    s32 count = *(s32 *)(fields + LIST_COUNT);
    u32 quest, page;
    s32 i;

    if (list == 0)
        return;
    if (*(u32 *)(fields + LIST_FLAGS) & FLAG_LOBBY)
        count -= LOBBY_PLACES;
    mt_memclr(fields + PAGES + PAGE_LOW * PAGE_BYTES, EVENT_PAGES * PAGE_BYTES);
    mt_memclr(fields + PAGE_COUNTS + PAGE_LOW * 2, EVENT_PAGES * 2);
    for (i = 0; i < count; i++) {
        quest = quest_number(list[i]);
        page = event_page(quest);
        if (page == 0 || (page != PAGE_ARENA && quest_available(lobby_scene, quest, 0, 1) == 0))
            continue;
        quest_category_add(manager, quest, page, list[i]);
    }
}

/* 0x9D9168: the event board opens (the drop: host_file.c) */
s32 event_board_read_start(u8 *manager, u32 arena)
{
    s32 state;

    quest_list_lobby_drop(manager);
    state = quest_dlc_read_start(manager, arena);
    if (state == READ_BEFORE)
        make_pages(manager);
    return state;
}

/* 0x9D91AC: a frame of the downloads' reading */
s32 event_board_read_step(u8 *manager)
{
    s32 state = quest_dlc_read_step(manager);

    if (state > 0)
        make_pages(manager);
    return state;
}

/* 0x9B8678: one of our numbers in the counter's list is our file (the game drops a download with the number of a
   loaded quest), which is what the game's test asks of a download */
u32 event_board_genuine(u8 *manager, u8 *file, u32 c, u32 d)
{
    u32 quest = quest_number(file);
    const u16 *id;

    for (id = event_board_ids; *id != 0; id++)
        if (*id == quest)
            return 1;
    return quest_file_is_genuine(manager, file, c, d);
}
