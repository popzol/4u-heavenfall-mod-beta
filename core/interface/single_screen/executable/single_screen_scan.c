/* Single-screen mode: the passes over the GUI manager's group list that the pad update's blocks make every frame
 * (interface/single_screen/executable/single_screen.py, which places this block with the prompt block, the first of
 * the pad update's chain).
 *
 * The list is *(*(gui + 0x100) + 0x154), 0x600 pointers (0: a free slot); a group's name hash is its word +0, its flags
 * the word +0x44 (bit 0x400: shown). The passes use it in three ways:
 *  - gui_first_named(hashes, count, list, found): for each of the `count` hashes (0: unused), the first group whose
 *    name hash is it, else 0, in found[]: the guild card's block (single_screen_card_info.s) and the town minimap's
 *    (single_screen_minimap.s). Both use lobby layouts only;
 *  - gui_shown_bits(table, manager): the bits of the shown groups' names in `table` ((hash, bits) pairs, a 0 hash after the
 *    last, indexed by the hash's high byte), or'd: the prompt block's modes after the first (single_screen_prompt.s).
 *  - gui_hint_hidden(manager, hash): a complete draw list can rule out a shown world map hint on a hunt.
 * Plain AAPCS functions with no floating point: they keep r4-r11 and every VFP register.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with single_screen_scan.ld where it places the
 * block).
 */

typedef unsigned int u32;
typedef unsigned char u8;

#include "../../game_gui/game_gui.h"
#include "single_screen_filter.h"

#define SLOTS 0x600                 /* the GUI manager's group list */

#define W(p, off) (*(volatile u32 *)((p) + (off)))
#define P(p, off) (*(u8 *volatile *)((p) + (off)))

/* single_screen.py help_tables, single_screen_prompt.s scan_first and scan_table */
struct entry { u32 hash, bits; };
struct prompt_table {
    u8 first[256];
    struct entry names[128 + 1];
};

void gui_first_named(const u32 *hashes, u32 count, u8 *list, u8 **found);
u32 gui_shown_bits(const struct prompt_table *table, const volatile gg_layout *manager);
int gui_hint_hidden(const volatile gg_layout *manager, u32 hash);
int gui_hunting(void);

extern u8 *game_control;
extern u8 *quest_manager_4u;
extern u8 *lobby_scene;
const volatile u32 gui_quest_state_at = 0xAD24;  /* 0xAD22 in MH4G, set by the patcher */

/* The town map, place name and Guild Card belong to the lobby. Keep the full
 * searches during transitions, including a lobby still bound on departure. */
int gui_hunting(void)
{
    return game_control && game_control[0x2B] == 1 && !lobby_scene &&
           quest_manager_4u && quest_manager_4u[gui_quest_state_at] == 2;
}

__attribute__((section(".text.entry"))) void gui_first_named(const u32 *hashes, u32 count, u8 *list, u8 **found)
{
    if (gui_hunting()) {
        for (u32 k = 0; k < count; k++)
            found[k] = 0;
        return;
    }
    struct filter f;
    filter_clear(&f);
    for (u32 k = 0; k < count; k++) {
        found[k] = 0;
        if (hashes[k])
            filter_add(&f, hashes[k]);
    }
    for (u32 i = 0; i < SLOTS; i++) {
        u8 *group = P(list, 4 * i);
        if (!group)
            continue;
        u32 hash = W(group, 0);
        if (!hash || !filter_may(&f, hash))
            continue;
        for (u32 k = 0; k < count; k++)
            if (hashes[k] == hash && !found[k])
                found[k] = group;
    }
}

static inline u32 name_bits(const struct prompt_table *table, u32 hash)
{
    u32 first = table->first[hash >> 24];
    if (!first)
        return 0;
    const struct entry *entry = table->names + (first - 1);
    while (entry->hash && entry->hash < hash)
        entry++;
    return entry->hash == hash ? entry->bits : 0;
}

/* Collect prompt bits, or check that no visible group has the hint hash. The draw list
 * links shown groups in increasing slot order (game_gui_engine.md, Root group).
 * A missing or inconsistent chain proves nothing. */
static inline int shown_pass(const volatile gg_layout *manager, const volatile u32 *list,
                             const struct prompt_table *table, u32 *bits, u32 hint)
{
    u32 first_slot = 0;
    for (u32 addr = manager->draw_first; addr;) {
        const volatile gg_group *group = (const volatile gg_group *)addr;
        u32 flags = group->flags;
        u32 slot = flags >> GG_INDEX_SHIFT;
        if (!(flags & GG_SHOWN) || slot < first_slot || slot >= SLOTS || list[slot] != addr)
            break;
        first_slot = slot + 1;
        if (table)
            *bits |= name_bits(table, group->hash);
        else if (group->hash == hint)
            return 0;
        u32 next = group->next;
        if (!next && addr == manager->draw_last)
            return 1;
        addr = next;
    }
    return 0;
}

int gui_hint_hidden(const volatile gg_layout *manager, u32 hash)
{
    const volatile u32 *list = (const volatile u32 *)manager->group_list;
    return list && gui_hunting() && shown_pass(manager, list, 0, 0, hash);
}

u32 gui_shown_bits(const struct prompt_table *table, const volatile gg_layout *manager)
{
    const volatile u32 *list = (const volatile u32 *)manager->group_list;
    u32 bits = 0;
    if (!list || shown_pass(manager, list, table, &bits, 0))
        return bits;

    /* Missing or inconsistent chain: rebuild the result from the live slots. */
    bits = 0;
    for (u32 i = 0; i < SLOTS; i++) {
        const volatile gg_group *group = (const volatile gg_group *)list[i];
        if (group && (group->flags & GG_SHOWN))
            bits |= name_bits(table, group->hash);
    }
    return bits;
}
