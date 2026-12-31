/* The trip to the character creation and back (patched by edit_trip.py).
 *
 * The town ends, the title and the character creation start in its place, as in a new game, and the town is built again as
 * after the Gallery. No save file is read or written on the way. By the state's phase:
 *
 *   ASKED     edit_ask: the box is closing. FUN_00b7f0e4 (the town's frame) asks for a departure through edit_depart_check,
 *             which sends the town to its state 9, the departure to the Gallery's scenes, once the hunter walks free. An
 *             event, another screen or a line closed by then drop the edit: nothing happens
 *   LEAVING   state 9 of FUN_00b7e290 (the town's update) ends with two calls, both ours for the edit: the director is
 *             told nothing (edit_town_request) and the next scene is aNewGame, not the one below (edit_town_pop)
 *   AWAY      aNewGame's parent is the title, which the game makes under it. edit_title_start leaves the title as a new game
 *             does while the creation runs: in state 4, where it does nothing, on the page that draws the rug behind the
 *             creation. Its state 0 would read the slots over the save in memory, so edit_slots_read refuses it too. The creation's two ends that write a new save
 *             (edit_save_data_new, edit_felyne_from_compact) do not, and any way out of its menus (edit_hunter_step,
 *             edit_felyne_step) asks for the town. The creation opens on what the save holds (edit_creation_looks,
 *             edit_palico_dress, edit_creation_start), shows the edit's own words (edit_message_open), and "yes" writes into
 *             the save what the player changed and nothing else
 *   BACK      FUN_00b7e290 puts the hunter where the Gallery's trip left him (edit_town_restore): here, where he stood
 *
 * With no edit on, every one of them is the game's own call.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, ARM); the game's functions and
 * variables are named in blocks/symbols_edit_trip.py.
 */

#include "edit_character.h"
#include "../../game/executable/save_layout.h"

#define U8(p, off)  (*(volatile u8 *)((p) + (off)))
#define U16(p, off) (*(volatile u16 *)((p) + (off)))
#define U32(p, off) (*(volatile u32 *)((p) + (off)))
#define PTR(p, off) (*(u8 *volatile *)((p) + (off)))

/* A scene (aVillage, aDemo, aNewGame): its state, and the town's step in its state 1 */
#define STATE           4
#define STEP            6
#define TOWN_WALK       2           /* the step in which the hunter walks and uses the town's facilities */
#define TOWN_TRIP       9           /* the town's state: fade out, then the Gallery's scenes */
#define TITLE_HELD      4           /* aDemo's state while the creation runs */
#define TITLE_RUG       5           /* and its page: it draws the creation's backdrop and nothing else */
#define CREATION_PALICO 1           /* aNewGame's state: the Palico's half */
#define CREATION_OVER   0x20        /* no state of aNewGame: it draws its last frame until the town comes */

/* cLbMain, the town */
#define FACILITY        0x9788      /* u8: the facility in use, 0 none */
#define STAGE           0x978B      /* u8: the place of the town */
#define QUEST_MODE      0x97C6      /* u8: how the quest accepted was taken, 0 none */
#define EVENT_WAITING   0x982F      /* u8 */
#define EVENT_RUNNING   0x984C      /* u8 */
#define MEAL_EATEN      0xDDC8      /* u8 */

/* sGameControl */
#define INFO            0xA8        /* the hunter's info, which the creation uses as its own */
#define INFO_MEAL       0x228       /* u8[4]: the last four of the meal's, in the info */
#define QUEST_TAKEN     0xD30       /* u16: 0 none */
#define MEAL            0xD38       /* u8[14] */
#define MEAL_IN_INFO    10          /* ... and those of INFO_MEAL */
#define REBUILT         0xD72       /* u8: not 0, the town is only built again: no day goes by. 1 to 3 are the Gallery's */
#define REBUILT_EDIT    4

/* A hunter and a creation */
#define BASE            0xE30       /* a hunter's base work: shown + 1, place + 0x10, angle + 0x24 */
#define HUNTER_SHOWN    0xD2C       /* u8 */
#define HUNTER_PLACE    0xA338      /* f32[3], 0 after them */
#define HUNTER_ANGLE    0xA358
#define BASE_SHOWN      1
#define BASE_PLACE      0x10
#define BASE_ANGLE      0x24
#define PALICO_CAMERA   3

/* The creation's area. Its looks and colours are in the tables below */
#define PANEL           0x150       /* the creation's menu; the place of its bar's slider is at + 0x30 */
#define SLIDER          0x180       /* u16 */
#define SKIN_PLACE      0x122       /* u16: where the skin's bar opens */
#define SKIN_LAST       0xEF
#define SKIN            0x20
#define SEX             0x69
#define HUNTER_NAME     0x4F        /* u16[13], on no word */
#define PALICO_NAME     0x78        /* u16[13] */
#define PALICO_LEFT     2           /* the Palico's step: B in its menu */

/* The save data: the hunter's name first, his worn armor and its places in the equipment box */
#define NAME_BYTES      24
#define SAVE_SEX        0x18
#define SAVE_ARMOR      0x5C        /* body, arms, waist, legs, head */
#define SAVE_ARMOR_BOX  0x106       /* u16 of each, 0xFFFF none */
#define ARMOR_PIECES    5
#define ARMOR_SIZE      0x1C
#define ARMOR_SEXES     4           /* u8 in an armor's record: 1 a man wears it, 2 a woman */
#define SLOT            0xA4        /* sGameControl, u8: the save slot in play */
#define CARD_SIZE       0x1200
#define SLOT_IN_PLAY    0xFF

/* A hired Palico's tags: the two hunters it remembers, as they were that day: id, name, rank, quests */
#define HIRED           50
#define TAGS            2
#define TAG             0x78
#define TAG_SIZE        0x38
#define TAG_NAME        8

/* The Palico's model: its record */
#define MODEL_BASE      0xE2C
#define MODEL_RECORD    0x160

#define DISCARD_WINDOW  0x51        /* the system window that asks to leave the creation; its words are CharMake's */
#define CHARMAKE        1           /* the title's text files: Title, CharMake */
#define FINISH_MESSAGE  127         /* CharMake: the hunter's last question */
#define LOADER_WORKS    0xA68
#define FIRST_HUNTER    0xC

enum phase { IDLE, ASKED, LEAVING, AWAY, BACK };
enum menu { MENU_RUNS, MENU_ASKS, MENU_OVER };      /* the creation's menus in an edit */

struct look {                       /* a value of the creation, `size` bytes: in its area, in the save, in the hunter's info */
    u8 area, save, info, size;
};
/* The save data's; a colour is three bytes there and a word, its top byte 0xFF, in the area and the info */
static const struct look hunter_looks[] = {
    {SEX, SAVE_SEX, 0, 1}, {0x6C, 0x19, 1, 1}, {0x6F, 0x1A, 3, 1}, {0x6A, 0x1B, 4, 1}, {0x71, 0x1C, 2, 1},
    {0x72, 0x1D, 6, 1}, {0x70, 0x1E, 7, 1},                 /* sex, face, hair, clothing, voice, eyes, features */
    {0x28, 0x1F, 0x14, 3}, {0x24, 0x22, 8, 3}, {0x1C, 0x25, 0xC, 3}, {SKIN, 0x28, 0x10, 3},  /* features, hair, clothing */
};
/* The main Palico's record's: coat, clothing, eyes, ears, tail, voice; the colours of the first two */
static const struct look palico_looks[] = {
    {0x92, 0x28, 0, 6}, {0x2C, 0x20, 0, 4}, {0x30, 0x24, 0, 4},
};
#define COUNT(table) (sizeof(table) / sizeof((table)[0]))

struct edit_state {                 /* blocks/edit_character.py EDIT_STATE_SIZE */
    u8 who, phase;                  /* enum edit_who, enum phase */
    u8 facility;                    /* the facility the edit was asked from */
    u8 stage;                       /* what the town is given back: its place, */
    u32 place[3], angle;            /* where the hunter stood in it */
    u8 meal[14], eaten;             /* and the meal */
    u8 menu;                        /* enum menu */
    u8 *area;                       /* the creation */
};
_Static_assert(sizeof(struct edit_state) <= 64, "EDIT_STATE_SIZE");

extern volatile struct edit_state edit_state;
extern u8 *game_control;            /* the variable holding sGameControl */
extern u8 *lobby_scene;             /* the variable holding the town */
extern u8 *save_control;            /* the variable holding the save object */
extern u8 dti_new_game;             /* aNewGame's class */
extern u8 lobby_hunter_loader[];    /* the hunters' loader; what it holds of the scene, at LOADER_WORKS */

extern int game_online(u8 *game);
extern int felyne_story_locked(u8 *save);
extern u8 *local_player_hunter(u8 *scene);
extern void player_info_build(u8 *save, u8 *info);
extern u32 town_depart_check(u8 *area);
extern void scene_request_event(u8 *game, u32 kind);
extern void scene_request_lobby(u8 *game);
extern void area_stack_pop(void *areas);
extern void area_set_next(void *areas, void *dti);
extern void town_travel_restore(u8 *game);
extern void title_start(u8 *title);
extern int title_slots_read(u8 *title, u32 pressed);
extern void creation_scene_start(u8 *area);
extern int creation_hunter_step(u8 *area);
extern int creation_felyne_step(u8 *area);
extern void creation_camera_set(u8 *area, u32 mode, float frames) __attribute__((pcs("aapcs-vfp")));
extern void felyne_from_compact(u8 *save, void *compact, u32 kind);
extern void lobby_clear_town(void *loader);
extern int lobby_hunter_ready(void *loader, u32 slot);
extern void lobby_party_step(void *loader);
extern void creation_felyne_model(u8 *area);
extern void creation_bar_colour_at(u32 *colour, u8 *panel);
extern void felyne_model_dress(void *loader, u8 *felyne, u32 gear, u32 how);
extern u8 *felyne_main_record(u8 *save);
extern void message_open(void *renderer, void *group, void *pane, void *file, u32 message, u32 how);
extern void *lobby_files[];         /* the scene's text files */
extern int msgwin_open(u32 window);
extern int msgwin_answer(u32 window, u32 answer);
extern int msgwin_close(u32 window);
extern void *equipment_control;     /* the variable holding the equipment's data */
extern u8 *armor_record(void *equipment, const u8 *piece);
extern void equip_from_box(u8 *save, u8 *data, u32 how);
extern void own_card_refresh(u8 *save, u32 slot, u32 how);
extern u8 *felyne_card_record(u8 *save, u32 index);

/* Fields MH4G keeps elsewhere (edit_trip.py FIELDS): the town's characters of this visit, two bytes of sGameControl, and
 * the page of aDemo */
extern const volatile u32 edit_town_set, edit_title_page;
__attribute__((used)) const volatile u32 edit_town_set = 0x30E4;
__attribute__((used)) const volatile u32 edit_title_page = 0x42C7C;

/* The first entry: a line of the box is closed now, and why */
__attribute__((section(".text.entry"))) u32 edit_closed(u32 who)
{
    u8 *game = game_control;

    if (game_online(game))
        return EDIT_ONLINE;
    if (U16(game, QUEST_TAKEN) != 0 || U8(lobby_scene, QUEST_MODE) != 0)
        return EDIT_QUEST;
    if (who == EDIT_PALICO && felyne_story_locked(save_control))
        return EDIT_PALICO_AWAY;
    return EDIT_OPEN;
}

void edit_ask(u32 who)
{
    edit_state.who = who;
    edit_state.facility = U8(lobby_scene, FACILITY);
    edit_state.phase = ASKED;
}

static void forget(void)
{
    edit_state.phase = IDLE;
    edit_state.who = EDIT_NONE;
}

static int away(void)
{
    return edit_state.phase == AWAY;
}

static int leaving(void)
{
    return edit_state.phase == LEAVING || edit_state.phase == AWAY;
}

/* What the town loses with its scene and the creation wipes */
static void town_note(u8 *scene, const u8 *base)
{
    const u8 *meal = game_control + MEAL;
    u32 k;

    edit_state.stage = U8(scene, STAGE);
    for (k = 0; k < 3; k++)
        edit_state.place[k] = U32(base, BASE_PLACE + 4 * k);
    edit_state.angle = U32(base, BASE_ANGLE);
    for (k = 0; k < sizeof edit_state.meal; k++)
        edit_state.meal[k] = meal[k];
    edit_state.eaten = U8(scene, MEAL_EATEN);
}

/* FUN_00b7f0e4's last question of a frame: 1, the town ends */
__attribute__((used)) u32 edit_depart_check(u8 *area)
{
    u32 departs = town_depart_check(area);
    u8 *scene = lobby_scene, *hunter;

    if (edit_state.phase != ASKED)
        return departs;
    if (!departs && U8(scene, FACILITY) != 0 && U8(scene, FACILITY) == edit_state.facility)
        return 0;                                           /* the box is still closing */
    hunter = local_player_hunter(scene);
    if (departs || U8(area, STEP) != TOWN_WALK || U8(scene, FACILITY) != 0 || U8(scene, EVENT_WAITING) != 0 ||
        U8(scene, EVENT_RUNNING) != 0 || hunter == 0 || edit_closed(edit_state.who) != EDIT_OPEN) {
        forget();
        return departs;
    }
    town_note(scene, PTR(hunter, BASE));
    U32(area, STATE) = TOWN_TRIP;                           /* and its steps from the first */
    edit_state.phase = LEAVING;
    return 1;
}

/* The end of the town's state 9 */
__attribute__((used)) void edit_town_request(u8 *game, u32 kind)
{
    if (!leaving())
        scene_request_event(game, kind);
}

__attribute__((used)) void edit_town_pop(void *areas)
{
    if (!leaving()) {
        area_stack_pop(areas);
        return;
    }
    area_set_next(areas, &dti_new_game);
    edit_state.phase = AWAY;
}

/* aDemo's slot 7. The start puts the town's characters back to the first set, which only a loaded game sets again */
__attribute__((used)) void edit_title_start(u8 *title)
{
    volatile u8 *set = game_control + edit_town_set;
    u8 first = set[0], second = set[1];

    title_start(title);
    if (!away()) {
        forget();                                           /* the title of a game being started or left */
        return;
    }
    U8(title, STATE) = TITLE_HELD;
    U32(title, edit_title_page) = TITLE_RUG;
    set[0] = first;
    set[1] = second;
}

/* The title's state 0: reads the save files over the save in memory. 0, still reading */
__attribute__((used)) int edit_slots_read(u8 *title, u32 pressed)
{
    return edit_state.phase >= LEAVING ? 0 : title_slots_read(title, pressed);
}

static void copy(volatile u8 *to, const volatile u8 *from, u32 size)
{
    while (size--)
        *to++ = *from++;
}

/* `size` bytes of the save to the player's choice: 1 when it was another. What he left alone is not written */
static u32 choose(u8 *to, const u8 *from, u32 size)
{
    u32 k, changed = 0;

    for (k = 0; k < size; k++)
        changed |= to[k] != from[k];
    if (changed)
        copy(to, from, size);
    return changed;
}

static u32 letter(const u8 *name, u32 at)
{
    return name[at] | (u32)name[at + 1] << 8;
}

static u32 name_differs(const u8 *name, const u8 *typed)
{
    u32 at;

    for (at = 0; at < NAME_BYTES && letter(name, at) == letter(typed, at); at += 2)
        if (letter(name, at) == 0)
            return 0;
    return at < NAME_BYTES;
}

/* The name typed, zeros to its end: the game compares the whole of it */
static u32 choose_name(u8 *name, const u8 *typed)
{
    u32 at, ended = 0;

    if (!name_differs(name, typed))
        return 0;
    for (at = 0; at < NAME_BYTES; at += 2) {
        ended |= letter(typed, at) == 0;
        name[at] = ended ? 0 : typed[at];
        name[at + 1] = ended ? 0 : typed[at + 1];
    }
    return 1;
}

/* A name of the save in the area, and its end: the area's constructor clears the first letter alone */
static void show_name(u8 *shown, const u8 *name)
{
    copy(shown, name, NAME_BYTES);
    shown[NAME_BYTES] = shown[NAME_BYTES + 1] = 0;
}

/* FUN_00b783bc's call of the loader, between the values it starts the area and the hunter's info with and the hunter it
 * makes of them: the save's instead. The area's colours come later (edit_creation_start) */
__attribute__((used)) void edit_creation_looks(void *loader, u8 *area)
{
    u8 *data, *info, *palico;
    const struct look *look;

    if (away()) {
        data = save_control + SAVE_DATA;
        info = game_control + INFO;
        for (look = hunter_looks; look < hunter_looks + COUNT(hunter_looks); look++) {
            copy(info + look->info, data + look->save, look->size);
            if (look->size == 1)
                area[look->area] = data[look->save];
            else
                info[look->info + 3] = 0xFF;
        }
        palico = felyne_main_record(save_control);
        copy(area + palico_looks[0].area, palico + palico_looks[0].save, palico_looks[0].size);
        show_name(area + HUNTER_NAME, data);
        show_name(area + PALICO_NAME, palico);
    }
    lobby_clear_town(loader);
}

/* The area is in r8 there, in every version; r1 to r3 are free */
__attribute__((used, naked)) void edit_creation_looks_stub(void)
{
    __asm__("mov r1, r8\n"
            "b edit_creation_looks\n");
}

/* FUN_00b783bc's call that dresses the creation's Palico */
__attribute__((used)) void edit_palico_dress(void *loader, u8 *felyne, u32 gear, u32 how)
{
    const struct look *look;

    if (away())
        for (look = palico_looks; look < palico_looks + COUNT(palico_looks); look++)
            copy(PTR(PTR(felyne, MODEL_BASE), MODEL_RECORD) + look->save, felyne_main_record(save_control) + look->save,
                 look->size);
    felyne_model_dress(loader, felyne, gear, how);
}

/* The skin's bar opens on the hunter's own colour, when the bar has it: else where the game opens it */
static void skin_place(u8 *area)
{
    u32 at, colour, was = U16(area, SLIDER);

    for (at = 0; at <= SKIN_LAST; at++) {
        U16(area, SLIDER) = at;
        creation_bar_colour_at(&colour, area + PANEL);
        if ((colour ^ U32(area, SKIN)) << 8 == 0) {         /* whatever their top bytes */
            U16(area, SKIN_PLACE) = at;
            break;
        }
    }
    U16(area, SLIDER) = was;
}

/* aNewGame's slot 7 */
__attribute__((used)) void edit_creation_start(u8 *area)
{
    const struct look *look;
    u8 *data, *palico, *hunter;

    creation_scene_start(area);
    if (!away())
        return;
    edit_state.area = area;
    edit_state.menu = MENU_RUNS;
    data = save_control + SAVE_DATA;
    palico = felyne_main_record(save_control);
    for (look = hunter_looks; look < hunter_looks + COUNT(hunter_looks); look++)
        if (look->size == 3) {
            copy(area + look->area, data + look->save, 3);
            area[look->area + 3] = 0xFF;
        }
    for (look = palico_looks + 1; look < palico_looks + COUNT(palico_looks); look++)
        copy(area + look->area, palico + look->save, look->size);
    if (edit_state.who == EDIT_HUNTER) {
        skin_place(area);
        return;
    }
    U8(area, STATE) = CREATION_PALICO;                      /* as FUN_00b7b488 goes on from the hunter's half */
    creation_camera_set(area, PALICO_CAMERA, 0.0f);
    hunter = PTR(PTR(lobby_hunter_loader, LOADER_WORKS), FIRST_HUNTER);
    if (hunter != 0) {
        U8(PTR(hunter, BASE), BASE_SHOWN) = 0;
        U8(hunter, HUNTER_SHOWN) = 0;
    }
}

/* Armor the hunter wears that the sex chosen may not */
static int armor_comes_off(const u8 *data)
{
    u32 piece, sex = edit_state.area[SEX];
    const u8 *record;

    if (sex == data[SAVE_SEX])
        return 0;
    for (piece = 0; piece < ARMOR_PIECES; piece++) {
        if (U16(data, SAVE_ARMOR_BOX + 2 * piece) == 0xFFFF)
            continue;
        record = armor_record(equipment_control, data + SAVE_ARMOR + ARMOR_SIZE * piece);
        if (record != 0 && (record[ARMOR_SEXES] & (sex ? 2 : 1)) == 0)
            return 1;
    }
    return 0;
}

/* The number of the message an edit shows for CharMake's `message` */
static u32 message_in_edit(u32 message)
{
    const struct edit_swap *swap = edit_character_data.swap[edit_state.who - 1];
    const u8 *data = save_control + SAVE_DATA;
    u32 k;

    if (message == FINISH_MESSAGE && edit_state.who == EDIT_HUNTER)
        return edit_character_data.finish[(armor_comes_off(data) ? EDIT_FINISH_ARMOR : 0) |
                                          (name_differs(data, edit_state.area + HUNTER_NAME) ? EDIT_FINISH_NAME : 0)];
    for (k = 0; k < EDIT_SWAPS; k++)
        if (swap[k].game == message)
            return swap[k].ours;
    return message;
}

/* FUN_005a89b8's call: every text of the title's own files goes through it, the creation's headings, helps and windows */
__attribute__((used)) void edit_message_open(void *renderer, void *group, void *pane, void *file, u32 message, u32 how)
{
    if (away() && file == lobby_files[CHARMAKE])
        message = message_in_edit(message);
    message_open(renderer, group, pane, file, message, how);
}

/* Back to the town */
static void leave(u8 *area)
{
    u8 *game = game_control;

    U8(area, STATE) = CREATION_OVER;
    player_info_build(save_control, game + INFO);
    U8(game, REBUILT) = REBUILT_EDIT;
    scene_request_lobby(game);
    edit_state.phase = BACK;
}

/* A frame of one of the creation's two halves, `step`. In an edit any end of its menus is the way back to the town, once the
 * files of the hunter's model are in: 0 until then, as while the menu goes on */
static int half_step(u8 *area, int (*step)(u8 *area))
{
    int ready, result;

    if (!away())
        return step(area);
    ready = lobby_hunter_ready(lobby_hunter_loader, 0);
    if (!ready && edit_state.who == EDIT_PALICO)
        lobby_party_step(lobby_hunter_loader);              /* the hunter's half does it itself */
    if (edit_state.menu == MENU_ASKS) {
        creation_felyne_model(area);
        if (msgwin_answer(DISCARD_WINDOW, 0))
            edit_state.menu = MENU_OVER;
        else if (msgwin_answer(DISCARD_WINDOW, 1))
            edit_state.menu = MENU_RUNS;                    /* the menu opens again from its first line */
        else
            return 0;
        msgwin_close(DISCARD_WINDOW);
        return 0;
    }
    if (edit_state.menu == MENU_RUNS) {
        result = step(area);
        if (result == 0)
            return 0;
        if (edit_state.who == EDIT_PALICO && result == PALICO_LEFT) {
            msgwin_open(DISCARD_WINDOW);                    /* the game asks it of the hunter alone */
            edit_state.menu = MENU_ASKS;
            return 0;
        }
        edit_state.menu = MENU_OVER;
    }
    if (ready)
        leave(area);
    return 0;
}

__attribute__((used)) int edit_hunter_step(u8 *area)
{
    return half_step(area, creation_hunter_step);
}

__attribute__((used)) int edit_felyne_step(u8 *area)
{
    return half_step(area, creation_felyne_step);
}

/* The hunter's new name in the Palicoes he hired. FUN_00c27448 would write today's rank and quests over that day's */
static void rename_in_tags(u8 *save, const u8 *name, const u8 *id)
{
    u32 k, t;
    u8 *record, *tag;

    for (k = 0; k < HIRED; k++) {
        record = felyne_card_record(save, k);
        for (t = 0; record != 0 && t < TAGS; t++) {
            tag = record + TAG + TAG_SIZE * t;
            if (U32(tag, 0) == U32(id, 0) && U32(tag, 4) == U32(id, 4))
                copy(tag + TAG_NAME, name, NAME_BYTES);
        }
    }
}

/* The hunter's "yes": 1 in an edit, whose menu then ends as the game's does, without the new save. Armor the new sex may
 * not wear goes back to the box (equip_from_box); the Guild Card and the Palicoes he hired follow him */
__attribute__((used)) u32 edit_accept_hunter(void)
{
    u8 *save = save_control, *data = save + SAVE_DATA, *area = edit_state.area;
    const struct look *look;
    u32 changed = 0, renamed;

    if (!away())
        return 0;
    renamed = choose_name(data, area + HUNTER_NAME);
    for (look = hunter_looks; look < hunter_looks + COUNT(hunter_looks); look++)
        if (choose(data + look->save, area + look->area, look->size)) {
            changed = 1;
            if (look->area == SEX)
                equip_from_box(save, data, 0);
        }
    if (changed | renamed)
        own_card_refresh(save, SLOT_IN_PLAY, 0);
    if (renamed)
        rename_in_tags(save, data, save + SAVE_OWN_IDS + U8(game_control, SLOT) * CARD_SIZE);
    return 1;
}

/* FUN_00b7961c's call of save_data_new(save), the first of those that make a new save */
__attribute__((used, naked)) void edit_save_data_new(void)
{
    __asm__("push {r0, lr}\n"
            "bl edit_accept_hunter\n"
            "cmp r0, #0\n"
            "pop {r0, lr}\n"
            "beq save_data_new\n"
            "ldr ip, =creation_hunter_accepted\n"           /* past them all: the menu ends */
            "bx ip\n"
            ".ltorg\n");
}

/* FUN_00b79128's: the Palico's "yes". The game's makes a new one: its gear, skills and level would start again */
__attribute__((used)) void edit_felyne_from_compact(u8 *save, void *compact, u32 kind)
{
    const struct look *look;
    u8 *palico, *area = edit_state.area;
    u32 changed;

    if (!away()) {
        felyne_from_compact(save, compact, kind);
        return;
    }
    palico = felyne_main_record(save);
    changed = choose_name(palico, area + PALICO_NAME);
    for (look = palico_looks; look < palico_looks + COUNT(palico_looks); look++)
        changed |= choose(palico + look->save, area + look->area, look->size);
    if (changed)
        own_card_refresh(save, SLOT_IN_PLAY, 0);
}

/* FUN_00b7e290, the town ready: the Gallery's return, and ours */
__attribute__((used)) void edit_town_restore(u8 *game)
{
    u8 *scene = lobby_scene, *hunter, *base;
    u32 k, back = edit_state.phase == BACK;

    town_travel_restore(game);
    forget();
    if (!back)
        return;
    for (k = 0; k < sizeof edit_state.meal; k++)
        U8(game, MEAL + k) = edit_state.meal[k];
    for (k = 0; k < sizeof edit_state.meal - MEAL_IN_INFO; k++)
        U8(game, INFO_MEAL + k) = edit_state.meal[MEAL_IN_INFO + k];
    U8(scene, MEAL_EATEN) = edit_state.eaten;
    hunter = local_player_hunter(scene);
    if (hunter == 0 || U8(scene, STAGE) != edit_state.stage)
        return;                                             /* the story moved him: where the town puts him */
    base = PTR(hunter, BASE);
    for (k = 0; k < 3; k++) {
        U32(base, BASE_PLACE + 4 * k) = edit_state.place[k];
        U32(hunter, HUNTER_PLACE + 4 * k) = edit_state.place[k];
    }
    U32(hunter, HUNTER_PLACE + 12) = 0;
    U32(base, BASE_ANGLE) = edit_state.angle;
    U32(hunter, HUNTER_ANGLE) = edit_state.angle;
}
