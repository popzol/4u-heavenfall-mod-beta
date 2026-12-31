/* The Japanese keyboard beside MH4U's own (interface/japanese_text/keyboard.py).
 *
 * MH4U's keyboard (sSoftwareKeyboard) still holds MH4G's: the kana keys, romaji to kana and the conversion all run
 * when its region is Japan. The region, the labels' language and the dictionary are three words of the keyboard; this
 * block changes them while it is open, so the usual keyboard is the game's in every other moment:
 *
 *   japanese_keyboard_tab      for keyboard_page_for_mode (FUN_003d3494) where FUN_003d38d0 calls it, a tab pressed:
 *                              Kana and Mobile turn the Japanese keyboard on. ABC turns it off unless its script
 *                              key is a kana one: then it shows the keys that write in romaji;
 *   japanese_keyboard_script   for QwertyKeySet_set_script (FUN_00670d60) where FUN_006729b4 ends on it, one of the
 *                              three script keys (letters, hiragana, katakana): a kana one turns the Japanese keyboard
 *                              on and the letters' turns it off, on the same page;
 *   japanese_keyboard_keys     for the full keys' page where FUN_00670e8c ends on it, the keys just made: the usual
 *                              ones show the three script keys too, and the space key ends where the language's begins;
 *                              the Japanese ones get the label of the conversion, which MH4U no longer writes on the
 *                              space key while a word is being composed;
 *   japanese_keyboard_phone    the same label on the phone's keys, where FUN_00675198 ends on their page. The usual page
 *                              loses the space key's: the game writes it there too, over the return key;
 *   japanese_keyboard_frame    at the end of each update of the scene of the tabs (FUN_003d374c): the dictionary asked for
 *                              again once the keys are out of the memory it needs;
 *   japanese_keyboard_free     for game_keyboard_free (FUN_003ae5b8) where FUN_003ae4ec calls it, the keyboard closed
 *                              or about to open: the region goes back, so every keyboard opens as the usual one.
 *
 * The Japanese dictionary is loaded only if the extra letters are in memory and it has room (letters.c), asked each time
 * the Japanese keyboard comes on, once the usual one is out: its room is part of it. Without it the usual one is the
 * dictionary. Without a donor, kanji.h adds exact matches ahead of the kana forms when the font fits.
 * The game makes the keys of a page before those of the last one are out of memory, so after a visit to another page some
 * pieces of them lie across the free block. Then the keys go first, for a few frames, and the usual dictionary after them;
 * the keys are made again in its place, and the Japanese one finds the free block whole.
 *
 * The region changes only between two loads of a dictionary: the loading thread reads it at every file it opens
 * (FUN_0063e300), and a wrong folder stops the game.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with keyboard.ld where it places the block); the
 * game's functions and variables are named in blocks/ GAME_SYMBOLS.
 */

typedef unsigned int u32;
typedef unsigned char u8;
typedef unsigned short u16;
typedef float f32;

/* sSoftwareKeyboard, the variable keyboard_pointer */
#define K_DICTIONARY 0x420      /* the language predicted: 0 Japanese */
#define K_MODE 0x424            /* the page shown: 0 the full keys, 1 the kana, 2 the signs, 4 the phone's keys */
#define K_SCRIPT 0x428          /* the full keys' script: 0 letters, 1 hiragana, 2 katakana */
#define K_KANA 0x42C            /* the kana page: 0 hiragana */
#define K_PHONE 0x430           /* the phone keys' page: 0 hiragana, 2 letters */
#define K_SIGNS 0x438           /* the signs' page */
#define K_PREDICTS 0x498        /* u8: the bar of words is on */
#define K_REGION 0x4F8          /* 0 Japan, 1 America, 2 Europe */
#define K_LABELS 0x500          /* the labels' language, numbered as the dictionaries */
#define K_SCENES 0x510
#define K_TEXT 0x518
#define K_WORDS 0x51C           /* nSwkbd::ConversionManager, 0 without predictions */

#define W_READY 8               /* u8: a dictionary is in, it may be asked for words */
#define W_ENGINE 0x0C           /* the predictor's engine, in the ConversionManager */
#define W_LOCK 0x6957C          /* its critical section: held while it predicts and while a dictionary changes */
#define W_LOADED 0x6916C        /* the dictionary it has, by its own number, or NONE */
#define NONE 0xFFFF
#define W_LOADER 0x69578        /* the dictionary's loading thread */
#define THREAD_WAIT 0x20        /* its method that returns once it has ended */

#define SCENE_KEYS 2            /* uSwkbdFullKeyScene, the scene with the tabs */
#define S_SHOWN 0x50            /* the key set it has: 0 the full keys, 1 the kana, 2 the signs, 3 the phone's */
#define S_SET 0x54              /* the key set to build on its next update, -1 none */
#define S_TABS 0x58             /* KeytopModeSelect */
#define S_CONTROLS 0x68         /* its four tabs */
#define ENABLED 0x18
#define MENU_LAYOUT 0x48
#define MENU_LANGUAGE 0x7C      /* -1 on cancel */
#define S_KEYS 0x84             /* the set, 0 without one */
#define SETS 4
#define SET_GONE 4              /* no set has this number: the one there is goes and none is made */
#define FREED_FRAMES 2          /* its layouts are freed in the frame after, and one more */

/* nSwkbd::GUI::QwertyKeySet, the full keys (the phone's keep their layout at the same place) */
#define Q_LAYOUT 0x108
#define Q_KEYS 0x10C            /* its controls, in the order of the game's table */
#define Q_SHOWN 0x20C           /* u8[keys][8]: whether a key is drawn on each of the pages */
#define Q_PAGES 8
#define PAGE_CAPITALS 1         /* its page with the capitals on, for letters, */
#define PAGE_KANA_CAPITALS 4    /* and for kana. Shift's, 2, is the same for both */
#define Q_SCRIPTS 50            /* the first of the three script keys in the game's table (0xE50020) */
#define Q_LANGUAGE 53

/* uSwkbdLayout: its keys by name, and there the boundary each is touched by. x grows to the left of the screen */
#define C_SPACE 0x34            /* the phone's: its space key, 12 in the game's table (0xE4F65C) */
#define C_PAGES 7
#define KEY_TEXTS 0x9C          /* what a key (nSwkbd::GUI::Key) says on each page: copies of its own, which it frees */
#define L_KEYS 0x2A0
#define E_FIRST 0x1C
#define N_PANE 0x0C
#define GROUP_PANES 8
#define PANE_DATA 8
#define PANE_REDRAW 0x0C        /* the node that asks for it, once there is one: + 0x12 the draw buffers left */
#define B_WIDTH 2               /* a boundary's data, in words */
#define B_RIGHT 8
#define B_LEFT 10
#define P_X 4                   /* a picture's */
#define P_WIDTH 8
#define QWERTY_CONVERT 0x04991B09       /* ... of Keytop_qwerty_T_key_Tra, the space key's other label */
#define PHONE_CONVERT 0x59A9BFCC        /* ... of Keytop_cellphone_T_key_Tra */
#define SPACE_PICTURE 0x80025F2E     /* the name's hash of Keytop_qwerty_P_key_Spc */

#define JAPAN 0
#define JAPANESE 0
#define MODE_LETTERS 0
#define MODE_KANA 1
#define MODE_MORE 3             /* what the second tab stands for outside Japan */
#define MODE_PHONE 4
#define SET_LETTERS 0

/* The messages the game looks up by the same name in both keyboards, in its tables of names: the signs' (twice: the
 * list of pages and their keys), the full keys' with shift, the phone keys' letters and what each writes */
#define SIGN_PAGES 3
#define SHIFTED 2
#define PHONE_LETTERS 2         /* small and capital, after the two of the kana */
#define PHONE_WRITES 7          /* the same pages' second table, after the first */
#define NAMES 8                 /* keyboard.py SWAPPED */
#define READING 24
#define CHOICES 6
#define WORD_LENGTH 16
#define PAGE_BYTES 640

struct japanese_keyboard_state {
    u32 on;
    u32 region;                 /* what the usual keyboard had */
    u32 labels;
    u32 dictionary;
    u32 phone;
    u32 signs;
    const char *usual[NAMES];   /* the names the tables had */
    u32 pressed;                /* a script key the pad pressed has the full keys made again: its finger stays on it */
    u32 again;                  /* the dictionary is still to be asked for: 1 the keys go first, then their set + 2, and
                                 * SETS more a frame until they are made again */
    u32 menu;                   /* 0 MH4G, 1 language menu alone, 2 language menu with MH XX's dictionary */
    u32 added, length;          /* independent candidates for the current reading (kanji.h) */
    u8 reading[READING];
    u16 choices[CHOICES][WORD_LENGTH + 1];
    u32 cached, pending;        /* matches for reading (even zero), refresh after key release */
    u32 bucket, bytes;          /* last verified index page, bucket + 1 or zero when absent */
    u8 page[PAGE_BYTES];
};

_Static_assert(sizeof(struct japanese_keyboard_state) == 960, "JAPANESE_KEYBOARD_STATE_SIZE");
extern struct japanese_keyboard_state japanese_keyboard_state;
extern u32 letters_typing(u32 dictionary);      /* letters.c */
extern void mt_cs_enter(void *section);
extern void mt_cs_leave(void *section);
extern u8 *keyboard_pointer;
extern u8 *pad_control;
extern u32 keyboard_finger[2];                  /* single_screen_keyboard.s: the control under the pad's finger, 1 lit */
#define FINGER_PRESSED 2                        /* ... or the pad pressed it just now: a real touch leaves it */
#define FINGER_WAITS 3                          /* ... or it stays away from every control */
extern const char *keyboard_page_names[];       /* the messages FUN_003d3598 looks for, the signs' three first */
extern const char *keyboard_grid_names[];       /* the messages of the signs' keys (FUN_0066cfc8), the same */
extern const char *keyboard_cell_names[];       /* the messages of the phone's keys: labels, then what they write */
extern const char *keyboard_key_names[];        /* the messages of the full keys */

extern void keyboard_page_for_mode(u8 *scene, u32 mode);
extern void keyboard_tabs_build(u8 *scene);
extern const u32 keyboard_tab_panes[4][4];
extern void keyboard_menu_build(u8 *menu);
extern void keyboard_menu_closed(u8 *menu);
extern void keyboard_menu_button(u8 *menu, u8 *control, u32 event);
extern void keyboard_scene_pages(u8 *scene);
extern u8 *keyboard_scene_find(void *scenes, u32 kind);
extern void keyboard_script_set(void *keys, u32 script);
extern int keyboard_accept_all(void *text, int keep);
extern void keyboard_predict_again(void *words);
extern void keyboard_dictionary_4u(u8 *keyboard, u32 language);
extern int keyboard_dictionary_close(u8 *engine, u32 dictionary);
extern void keyboard_parts_free(u8 *keyboard);
extern u8 *gui_named_group(void *list, const char *name);
extern u8 *group_at(void *layout, u32 index);
extern u8 *gui_node_find(void *panes, const u32 *hash);
extern void pane_redraw(u8 *group, u8 *pane);
extern void keyboard_label(u8 *layout, const char *message, const u32 *pane, const u32 *text, u32 a, u32 b);

#define WORD(base, at) (*(u32 *)((u8 *)(base) + (at)))
#define PART(base, at) (*(u8 **)((u8 *)(base) + (at)))

#define ENTRY __attribute__((section(".text.entry"), used))
#define USED __attribute__((used))

static const char japanese[NAMES][20] = {
    "sign_keytop_jp_00", "sign_keytop_jp_01", "sign_keytop_jp_02", "qwerty_keytop_jp_s",
    "cell_keytop_jp", "cell_keytop_jp_c", "cell_input_jp", "cell_input_jp_c"};

/* The place in the game's tables of the name `i` of `japanese` */
static const char **name_place(u32 i)
{
    if (i < SIGN_PAGES)
        return &keyboard_grid_names[i];
    if (i == SIGN_PAGES)
        return &keyboard_key_names[SHIFTED];
    i -= SIGN_PAGES + 1;
    return &keyboard_cell_names[PHONE_LETTERS + (i & 1) + (i >> 1) * PHONE_WRITES];
}

static void name(u32 i, const char *text)
{
    *name_place(i) = text;
    if (i < SIGN_PAGES)
        keyboard_page_names[i] = text;
}

static void wait(u8 *words)
{
    u8 *loader = PART(words, W_LOADER);
    if (loader)
        ((void (*)(u8 *))WORD(WORD(loader, 0), THREAD_WAIT))(loader);
}

/* What is being composed goes into the text and the dictionary's thread ends, as the language key does it */
static void settle(u8 *keyboard)
{
    u8 *words = PART(keyboard, K_WORDS);
    keyboard_accept_all(PART(keyboard, K_TEXT), 1);
    if (!words)
        return;
    if (keyboard[K_PREDICTS])
        keyboard_predict_again(words);
    wait(words);
}

/* The usual dictionary goes out. Until the next is in the predictor is as when the keyboard opens: it asks for nothing.
 * With another number as the dictionary's, turning off then loads the usual one again */
static void leave_dictionary(u8 *keyboard)
{
    u8 *words = PART(keyboard, K_WORDS);
    if (WORD(words, W_LOADED) == NONE)
        return;
    mt_cs_enter(words + W_LOCK);
    words[W_READY] = 0;
    keyboard_dictionary_close(words + W_ENGINE, WORD(words, W_LOADED) & 0xFF);
    WORD(words, W_LOADED) = NONE;
    mt_cs_leave(words + W_LOCK);
    WORD(keyboard, K_DICTIONARY) = JAPANESE;
}

/* The Japanese dictionary in the place of the usual one if it fits; else the usual one again, read in its own region */
static void change_dictionary(u8 *keyboard)
{
    leave_dictionary(keyboard);
    if (letters_typing(1)) {
        keyboard_dictionary_4u(keyboard, JAPANESE);
        return;
    }
    WORD(keyboard, K_REGION) = japanese_keyboard_state.region;
    keyboard_dictionary_4u(keyboard, japanese_keyboard_state.dictionary);
    wait(PART(keyboard, K_WORDS));
    WORD(keyboard, K_REGION) = JAPAN;
}

static void turn_on(u8 *keyboard, u8 *scene, u32 script)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    u32 i;
    settle(keyboard);
    state->on = 1;
    state->region = WORD(keyboard, K_REGION);
    state->labels = WORD(keyboard, K_LABELS);
    state->dictionary = WORD(keyboard, K_DICTIONARY);
    state->phone = WORD(keyboard, K_PHONE);
    state->signs = WORD(keyboard, K_SIGNS);
    WORD(keyboard, K_REGION) = JAPAN;
    WORD(keyboard, K_LABELS) = JAPANESE;
    WORD(keyboard, K_SCRIPT) = script;
    WORD(keyboard, K_KANA) = 0;
    WORD(keyboard, K_PHONE) = 0;
    WORD(keyboard, K_SIGNS) = 0;
    for (i = 0; i < NAMES; i++) {
        state->usual[i] = *name_place(i);
        name(i, japanese[i]);
    }
    keyboard_scene_pages(scene);
    if (state->menu != 1 && PART(keyboard, K_WORDS) && letters_typing(0)) {
        if (letters_typing(2))
            change_dictionary(keyboard);
        else
            state->again = 1;
    }
}

/* The dictionary is asked for no more: the pad's finger has its keys */
static void asked(void)
{
    if (japanese_keyboard_state.again)
        japanese_keyboard_state.again = keyboard_finger[1] = 0;
}

static void restore(u8 *keyboard)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    u32 i;
    WORD(keyboard, K_REGION) = state->region;
    WORD(keyboard, K_LABELS) = state->labels;
    for (i = 0; i < NAMES; i++)
        name(i, state->usual[i]);
    state->on = 0;
    state->length = state->added = state->pending = 0;
    asked();
}

static void turn_off(u8 *keyboard, u8 *scene)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    settle(keyboard);
    restore(keyboard);
    WORD(keyboard, K_SCRIPT) = 0;
    WORD(keyboard, K_PHONE) = state->phone;
    WORD(keyboard, K_SIGNS) = state->signs;
    keyboard_scene_pages(scene);
    if (WORD(keyboard, K_DICTIONARY) != state->dictionary)
        keyboard_dictionary_4u(keyboard, state->dictionary);
}

ENTRY void japanese_keyboard_tab(u8 *scene, u32 mode)
{
    u8 *keyboard = keyboard_pointer;
    if (japanese_keyboard_state.menu && !japanese_keyboard_state.on) {
        keyboard_page_for_mode(scene, mode);
        return;
    }
    keyboard_accept_all(PART(keyboard, K_TEXT), 1);
    if (mode == MODE_PHONE) {
        if (!japanese_keyboard_state.on)
            turn_on(keyboard, scene, 0);
        else
            WORD(keyboard, K_PHONE) = 0;    /* another visit after the phone's own script or number keys */
    } else if (mode == MODE_MORE && !japanese_keyboard_state.on) {
        turn_on(keyboard, scene, 0);
        mode = MODE_KANA;
    } else if (mode == MODE_LETTERS && !japanese_keyboard_state.menu && japanese_keyboard_state.on &&
               !WORD(keyboard, K_SCRIPT))
        turn_off(keyboard, scene);
    keyboard_page_for_mode(scene, mode);
}

USED void japanese_keyboard_script(void *keys, u32 script)
{
    u8 *keyboard = keyboard_pointer, *scene;
    u32 pad = keyboard_finger[1] == FINGER_PRESSED;
    keyboard_accept_all(PART(keyboard, K_TEXT), 1);
    scene = keyboard_scene_find(PART(keyboard, K_SCENES), SCENE_KEYS);
    if (japanese_keyboard_state.menu || !scene || !script == !japanese_keyboard_state.on) {
        keyboard_script_set(keys, script);
        return;
    }
    if (script)
        turn_on(keyboard, scene, script);
    else
        turn_off(keyboard, scene);
    WORD(keyboard, K_MODE) = MODE_LETTERS;
    WORD(scene, S_SET) = SET_LETTERS;           /* the keys are made again, with their new labels */
    japanese_keyboard_state.pressed = pad;
}

/* Raw buttons and circle pad (held, repeat), plus a real touch. Single Screen uses the same pad. */
static int held(void)
{
    return pad_control && (((WORD(pad_control, 0x8C) | WORD(pad_control, 0xA0)) & 0xFFFFF) ||
                           (*(u16 *)(pad_control + 0xB6) && *(u16 *)(pad_control + 0xB8)));
}

/* The last instructions of FUN_003d374c, which reads the keyboard there */
USED u8 *japanese_keyboard_frame(u8 **keyboard)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    u8 *scene;
    if (state->pending && !held()) {
        state->pending = 0;
        if ((*keyboard)[K_PREDICTS] && PART(*keyboard, K_WORDS))
            keyboard_predict_again(PART(*keyboard, K_WORDS));
    }
    if (state->again && (scene = keyboard_scene_find(PART(*keyboard, K_SCENES), SCENE_KEYS)) &&
        (int)WORD(scene, S_SET) < 0) {
        if (state->again == 1) {
            state->again = WORD(scene, S_SHOWN) + 2;
            WORD(scene, S_SET) = SET_GONE;
            keyboard_finger[1] = FINGER_WAITS;      /* only the tabs are left: it would light one, or press it */
        } else if (!PART(scene, S_KEYS)) {
            state->again += SETS;
            if (state->again >= 2 + (FREED_FRAMES + 1) * SETS) {
                wait(PART(*keyboard, K_WORDS));
                leave_dictionary(*keyboard);        /* before the keys: they take its place, not the free block's */
                WORD(scene, S_SET) = (state->again - 2) % SETS;
            }
        } else {
            asked();
            state->pressed = 0;
            wait(PART(*keyboard, K_WORDS));
            change_dictionary(*keyboard);
        }
    }
    return *keyboard;
}

USED void japanese_keyboard_free(u8 *keyboard)
{
    keyboard_parts_free(keyboard);
    japanese_keyboard_state.pressed = 0;
    if (japanese_keyboard_state.on)
        restore(keyboard);
}

static f32 *touched(u8 *layout, const char *key)
{
    return (f32 *)PART(PART(PART(gui_named_group(layout + L_KEYS, key), E_FIRST), N_PANE), PANE_DATA);
}

static f32 *edit(u8 *group, u32 name)
{
    u32 hash[2] = {name, 0};
    u8 *pane = gui_node_find(group + GROUP_PANES, hash);
    if (PART(pane, PANE_REDRAW))
        PART(pane, PANE_REDRAW)[0x12] = 3;
    else
        pane_redraw(group, pane);
    return (f32 *)PART(pane, PANE_DATA);
}

static void boundary(f32 *hit, f32 x, f32 width)
{
    hit[0] = x;
    hit[B_WIDTH] = width;
    hit[B_RIGHT] = x - width / 2;
    hit[B_LEFT] = x + width / 2;
}

/* Keep the same scene and its controls throughout. Outside Japanese use MH4U's three 104-pixel tabs.
 * The second tab must be out of the picture and out of the pad's list of choices. */
static void tabs(u8 *scene)
{
    static const short centres[2][4] = {{104, -512, 0, -104}, {116, 38, -38, -116}};
    u32 i, on = japanese_keyboard_state.on;
    u8 *group = group_at(PART(scene, S_TABS), 0);
    for (i = 0; i < 4; i++) {
        const u32 *panes = keyboard_tab_panes[i];
        f32 x = centres[on][i], width = on ? (i == 0 || i == 3 ? 80 : 76) : 104;
        edit(group, panes[0])[0] = x;
        edit(group, panes[1])[P_WIDTH] = width;
        boundary(edit(group, panes[2]), x, width);
    }
    PART(scene, S_CONTROLS + 4)[ENABLED] = on;
}

static void home(u8 *scene, u32 mode)
{
    japanese_keyboard_state.menu = mode;
    keyboard_tabs_build(scene);
    tabs(scene);
}

USED void japanese_keyboard_home(u8 *scene) { home(scene, 1); }
USED void japanese_keyboard_home_xx(u8 *scene) { home(scene, 2); }

/* The language numbers are in dictionary order (Italian before Spanish). ChangeDictionaryEU and US
 * have one white shadow and one dark face per choice. Change both, leaving title and Cancel alone. */
USED void japanese_keyboard_menu(u8 *menu)
{
    static const u32 panes[][2] = {
        {0x1D7D61C1, 0x921FF696}, {0x6A7A5157, 0xE518C600}, {0xF37300ED, 0x7C1197BA}, {0x8474307B, 0x0B16A72C},
        {0xF9D0467E, 0x76B2D129}, {0x8ED776E8, 0x01B5E1BF}, {0x17DE2752, 0x98BCB005}, {0xFEBD8267, 0x71DF1530},
        {0x60D917C4, 0xEFBB8093}, {0x89BAB2F1, 0x06D825A6}, {0x10B3E34B, 0x9FD1741C}, {0x67B4D3DD, 0xE8D6448A}};
    u8 *kb = keyboard_pointer;
    u32 language = WORD(kb, K_DICTIONARY), i;
    if (japanese_keyboard_state.on) {
        if (PART(kb, K_WORDS))
            wait(PART(kb, K_WORDS));
        WORD(kb, K_REGION) = japanese_keyboard_state.region;
        keyboard_menu_build(menu);
        WORD(kb, K_REGION) = JAPAN;
        return;
    }
    keyboard_menu_build(menu);
    if (language && language <= sizeof(panes) / sizeof(*panes))
        for (i = 0; i < 2; i++) {
            u32 pane[2] = {panes[language - 1][i], 0};
            keyboard_label(PART(menu, MENU_LAYOUT), "dlg_dic_ja", pane, 0, 0, 0);
        }
}

/* The game discards a choice equal to the current dictionary as if it were Cancel. Allow every choice
 * for this callback alone. It records the language, the dictionary is only changed after the dialog closes. */
USED void japanese_keyboard_button(u8 *menu, u8 *control, u32 event)
{
    u8 *kb = keyboard_pointer;
    u32 language = WORD(kb, K_DICTIONARY), region = WORD(kb, K_REGION);
    if (japanese_keyboard_state.on)
        WORD(kb, K_REGION) = japanese_keyboard_state.region;
    WORD(kb, K_DICTIONARY) = JAPANESE;
    keyboard_menu_button(menu, control, event);
    WORD(kb, K_DICTIONARY) = language;
    WORD(kb, K_REGION) = region;
}

USED void japanese_keyboard_closed(u8 *menu)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    u8 *kb = keyboard_pointer, *scene;
    u32 choice = WORD(menu, MENU_LANGUAGE);
    if ((int)choice >= 0 && (state->on || choice == WORD(kb, K_DICTIONARY)) &&
        (scene = keyboard_scene_find(PART(kb, K_SCENES), SCENE_KEYS))) {
        WORD(menu, MENU_LANGUAGE) = -1;
        if (state->on) {
            /* Leave Japanese straight for the chosen dictionary. Never launch two loaders on exit. */
            state->dictionary = choice;
            turn_off(kb, scene);
        } else {
            turn_on(kb, scene, 1);
        }
        if (state->menu)
            tabs(scene);
        keyboard_page_for_mode(scene, MODE_LETTERS);
        WORD(scene, S_SET) = SET_LETTERS;
        keyboard_finger[1] = 0;
    }
    keyboard_menu_closed(menu);
}

/* The space key gives its end to the language's key */
static void share(u8 *layout)
{
    f32 *space = touched(layout, "G_key_Spc"), *language = touched(layout, "G_dictionary"), *drawn;
    u8 *group = group_at(layout, 0);
    space[B_RIGHT] = language[B_LEFT];
    drawn = edit(group, SPACE_PICTURE);
    drawn[P_X] += language[B_WIDTH] / 2;
    drawn[P_WIDTH] -= language[B_WIDTH];
}

static void convert_label(u8 *keys, const char *message, u32 name)
{
    u32 pane[2] = {name, 0};
    keyboard_label(PART(keys, Q_LAYOUT), message, pane, 0, 0, 0);
}

USED void japanese_keyboard_keys(u8 *keys, u32 page, void (*set_page)(u8 *, u32))
{
    u32 i;
    if (japanese_keyboard_state.on) {
        convert_label(keys, "qwerty_conv", QWERTY_CONVERT);
        if (japanese_keyboard_state.menu) {
            u8 *layout = PART(keys, Q_LAYOUT), *group = group_at(layout, 0);
            for (i = 0; i < Q_PAGES; i++)
                keys[Q_SHOWN + Q_LANGUAGE * Q_PAGES + i] = 1;
            edit(group, 0xFECC79C3)[0] = -34;               /* N_Key_dictionary */
            edit(group, 0x1EFE2C7F)[P_WIDTH] = 40;         /* P_dictionary */
            edit(group, 0x96D9A7E7)[P_X] = 11;             /* P_dictionaryIcon */
            boundary(touched(layout, "G_dictionary"), -34, 40);
            convert_label(keys, "qwerty_dic_ja", 0x1DF81700);
            edit(group, 0x2BBDFF51)[0] += 20;              /* N_Key_Spc, including the conversion label */
            edit(group, SPACE_PICTURE)[P_WIDTH] = 60;
            touched(layout, "G_key_Spc")[B_RIGHT] = -14;
        }
        /* made again with the capitals on they keep them, but the letters' page would take the script back to ABC */
        if (page == PAGE_CAPITALS && WORD(keyboard_pointer, K_SCRIPT))
            page = PAGE_KANA_CAPITALS;
    } else if (!japanese_keyboard_state.menu) {
        for (i = 0; i < 3 * Q_PAGES; i++)
            keys[Q_SHOWN + Q_SCRIPTS * Q_PAGES + i] = 1;
        share(PART(keys, Q_LAYOUT));
    }
    if (japanese_keyboard_state.pressed) {
        japanese_keyboard_state.pressed = japanese_keyboard_state.again;    /* they are made twice */
        keyboard_finger[0] = WORD(keys, Q_KEYS + 4 * (Q_SCRIPTS + WORD(keyboard_pointer, K_SCRIPT)));
        keyboard_finger[1] = 0;
    }
    set_page(keys, page);
}

USED void japanese_keyboard_phone(u8 *keys, u32 page, void (*set_page)(u8 *, u32))
{
    u32 i;
    if (japanese_keyboard_state.on)
        convert_label(keys, "cell_conv", PHONE_CONVERT);
    else
        for (i = 0; i < C_PAGES; i++)
            *(u16 *)PART(PART(PART(keys, C_SPACE), KEY_TEXTS), 4 * i) = 0;
    set_page(keys, page);
}

#include "kanji.h"
