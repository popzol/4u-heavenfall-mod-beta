/* Local equipment menus only. The box and the two set lists are always real.
 * The game's storage, sorting, network and card readers never use this view. */
#include "../game/executable/save_layout.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define ARM __attribute__((target("arm"), noinline))
#define GAME __attribute__((long_call))
#define NONE 0xffff
#define BOX 0x173e
#define CATS 0xbb4e

extern u8 *save_control;
extern void *equipment_control;
extern const u16 exclusive_view_ids[];   /* menu present, count, sorted (type << 10) | id */
extern const volatile u8 mod_options_state[];
extern u16 exclusive_requested_set[];
extern int GAME exclusive_at_title(int);
extern const u8 *GAME box_piece(u8 *, u32);
extern void GAME mt_memcpy_any(void *, const void *, u32);
extern const u8 *GAME felyne_box_piece(u8 *, u32);
extern int GAME armor_ref_allows(void *, const u8 *, u32);
extern u32 GAME deco_slot_count(void *, const u8 *);
extern void GAME felyne_sets_check(u8 *, u8 *);
extern void GAME felyne_refresh_gear(u8 *, u8 *);
extern u32 GAME facility_pressed(void *, u32);
extern u32 GAME box_slots(u8 *, u8 *);
extern void GAME box_piece_wear(u8 *, u8 *, u32, u8 *);
extern void GAME worn_slot_clear(void *, u32);
extern void GAME equip_from_box(u8 *, u8 *, u32);

static int unlocked(void)
{
    return exclusive_view_ids[0] && mod_options_state[124];  /* option 69 */
}

static int imported(const u8 *p, u32 offset)
{
    u32 lo = 0, hi = exclusive_view_ids[1];
    u32 id = *(const u16 *)(p + 2);
    if (!id || id >= 1024 || *p > (offset ? 2 : 20)) return 0;
    u32 key = ((*p + offset) << 10) | id;
    while (lo < hi) {
        u32 mid = (lo + hi) / 2, value = exclusive_view_ids[mid + 2];
        if (value == key) return 1;
        if (value < key) lo = mid + 1;
        else hi = mid;
    }
    return 0;
}

/* Only the title's My Sets validation, only without the second game.
 * Keep the stored choices. This grants no sockets or permission to equip. */
ARM u32 saved_set_slots(void *manager, const u8 *p)
{
    return imported(p, 0) ? 3 : deco_slot_count(manager, p);
}

/* MH4G's four shared suits per part gain the other gender with MH4U. */
static int shared_suit(const u8 *p)
{
    static const u16 first[] = {0, 870, 854, 0, 862, 866};
    return save_layout.card && *p < 6 && first[*p] && (u32)*(const u16 *)(p + 2) - first[*p] < 4;
}

ARM int saved_set_armor(void *manager, const u8 *p, u32 mask)
{
    if (imported(p, 0)) return 1;
    return armor_ref_allows(manager, p, shared_suit(p) ? mask & ~3u : mask);
}

/* Retain a shared suit in My Sets, but require the installed gender
 * when putting it on, including a hunter already wearing it at Continue. */
static int unavailable(const u8 *data, u32 slot)
{
    const u8 *p = data + BOX + slot * 28;
    return imported(p, 0) || (shared_suit(p) && !armor_ref_allows(equipment_control, p, data[0x18] ? 2 : 1));
}

const u8 *local_hunter_piece(const u8 *p)
{
    static const u8 empty[28] __attribute__((aligned(4)));
    /* The selected slot can be a sentinel while changing pages. */
    u8 *box = save_control + SAVE_DATA + BOX;
    u32 delta = (u32)p - (u32)box;
    /* The skills panel dereferences the weapon even on an empty part. */
    static const u8 no_weapon[28] __attribute__((aligned(4))) = {7};
    if (delta == NONE * 28 || delta == (NONE - 1) * 28) return no_weapon;
    return delta < 1500 * 28 && !unlocked() && imported(p, 0) ? empty : p;
}

ARM const u8 *local_relic_piece(u8 *save, u32 index)
{
    return local_hunter_piece(box_piece(save, index));
}

/* The box checks the quantity, the shop the id. Return the native empty
 * result for a ticket with no resale value in a one-game installation. */
u32 local_sell(u32 value, u32 id)
{
    const u16 *ids = exclusive_view_ids + 2 + exclusive_view_ids[1];
    while (*ids) if (*ids++ == id) return 0;
    return value;
}

ARM const u8 *local_cat_piece(u8 *save, u32 index)
{
    static const u8 empty[4] __attribute__((aligned(4))) = {255};
    const u8 *p = felyne_box_piece(save, index);
    return p && !unlocked() && imported(p, 21) ? empty : p;
}

/* The grid advances by four bytes even over empty rows. Never substitute
 * its page pointer, including during the game's temporary sort preview. */
u32 local_cat_id(const u8 *p)
{
    return !unlocked() && imported(p, 21) ? 0 : *(const u16 *)(p + 2);
}

/* The manual swap can start with an empty slot. Reject a hidden source
 * or destination at the button press. Auto-sort still sees every slot. */
u32 local_move(void *scene, u32 button, const u8 *cursor, u32 cat)
{
    u32 pressed = facility_pressed(scene, button);
    if (!pressed || unlocked()) return pressed;
    u8 *data = save_control + SAVE_DATA;
    if (cat) {
        u32 slot = cursor[0x18] * 100 + cursor[0x17] * 10 + cursor[0x16];
        if (slot < 600 && imported(data + CATS + slot * 4, 21)) return 0;
    } else {
        const u16 *xy = (const u16 *)(cursor + 0x10);
        u32 slot = cursor[2] * 100 + xy[1] * 10 + xy[0];
        if (slot < 1500 && imported(data + BOX + slot * 28, 0)) return 0;
    }
    return pressed;
}

static u32 first_weapon(u8 *save, u8 *data)
{
    u32 count = box_slots(save, data);
    for (u32 i = 0; i < count; ++i) {
        u8 *p = data + BOX + 28 * i;
        if (*p >= 7 && *p <= 20 && !(p[16] & 1) && !imported(p, 0)) return i;
    }
    return *(u16 *)(data + 0x104);  /* no spare, keep wearing the original */
}

/* A request survives only through the menu action. A Palico confirmation
 * spans frames. In both menus keep the original set and its links intact. */
const u16 *local_set(const u16 *set, u32 mode)
{
    if (!set || unlocked()) return set;
    u32 cat = mode & 1, preview = mode & 2;
    u8 *data = save_control + SAVE_DATA;
    /* Drawing during a confirmation must never overwrite its request. */
    u16 *copy = exclusive_requested_set + (preview ? 44 : 0);
    for (u32 i = 0; i < (cat ? 18 : 43); ++i) copy[i] = set[i];
    for (u32 i = 0; i < (cat ? 3 : 6); ++i) {
        u32 slot = copy[i];
        if (cat) {
            if (slot < 600 && imported(data + CATS + slot * 4, 21)) copy[i] = NONE;
        } else if (slot < 1500 && (preview ? imported(data + BOX + slot * 28, 0) : unavailable(data, slot))) {
            copy[i] = NONE;
            if (preview) {
                for (u32 j = 0; j < 3; ++j) copy[21 + 3 * i + j] = 0;
            } else if (!i) {
                u32 next = first_weapon(save_control, data);
                if (next >= 1500) return copy;
                copy[0] = next;
                /* Keep the fallback weapon's own decorations. */
                const u16 *gems = (const u16 *)(data + BOX + 28 * next + 6);
                for (u32 j = 0; j < 3; ++j) copy[21 + j] = gems[j];
            }
        }
    }
    return copy;
}

/* Only the title actors change. The hunter call finishes the charm copy.
 * felyne_save_preview calls us after restoring the Palico's saved gear. */
void local_title_copy(u8 *dst, const u8 *src, u32 size, u32 slot)
{
    mt_memcpy_any(dst, src, size);
    if (exclusive_view_ids[0] && exclusive_at_title(slot)) return;
    u8 *p = dst - 6 * 28;
    for (u32 i = 0; i < 6; ++i, p += 28) {
        if (!imported(p, 0)) continue;
        for (u32 j = 1; j < 28; ++j) p[j] = 0;
        if (!i) *p = 7;
    }
}

void local_title_palico(u8 *actor, u32 slot)
{
    if (exclusive_view_ids[0] && exclusive_at_title(slot)) return;
    for (u32 i = 0; i < 3; ++i) {
        u8 *p = actor + 0x34 + 4 * i;
        if (imported(p, 21)) {
            p[1] = 0;
            *(u16 *)(p + 2) = 2;
        }
    }
}

/* After both native set checks, before entering the village. Only the worn
 * indices and their cached records change. Never give storage a substitute. */
ARM void local_equipment_start(u8 *save, u8 *data)
{
    felyne_sets_check(save, data);
    if (exclusive_view_ids[0] && exclusive_at_title(-1)) return;
    u16 *worn = (u16 *)(data + 0x104);
    u32 changed = 0;
    for (u32 i = 0; i < 6; ++i) {
        u32 slot = worn[i];
        if (slot >= 1500 || !unavailable(data, slot)) continue;
        if (i) worn_slot_clear(0, i);
        else {
            u32 next = first_weapon(save, data);
            u8 swap;
            if (next == slot) continue;
            box_piece_wear(save, data, next, &swap);
        }
        changed = 1;
    }
    if (changed && worn[0] < 1500) equip_from_box(save, data, 0);

    for (u32 n = 0; n <= 50; ++n) {
        u8 *cat = data + (n ? 0xf338 + (n - 1) * 232 : 0xc4b0);
        u16 *slots = (u16 *)(cat + 0x40);
        u32 mask = 0;
        for (u32 k = 0; k < 3; ++k) {
            if (!imported(cat + 0x34 + 4 * k, 21)) continue;
            slots[k] = NONE;
            mask |= 1u << k;
        }
        if (mask) {
            u32 before[3];
            for (u32 k = 0; k < 3; ++k) before[k] = *(u32 *)(cat + 0x34 + 4 * k);
            felyne_refresh_gear(save, cat);
            /* The game clears unlinked ids to zero. Use the same unlinked
             * Derring records as the clean save. */
            for (u32 k = 0; k < 3; ++k) {
                u8 *piece = cat + 0x34 + 4 * k;
                if (mask & (1u << k)) {
                    piece[1] = 0;
                    *(u16 *)(piece + 2) = 2;
                } else *(u32 *)piece = before[k];
            }
        }
    }
}
