/* The hunter's gear for a console that lacks a piece of it. When the receiver has a safe piece at the same retail id,
show that one. A console that controls
 * a monster uses its own tables for the blow. Adjust the difference in skills in the transmitted references alone.
 * A build without the pieces does the same to a plain hunter's incoming gear. */
#include "online.h"

#define ARMOR 5                             /* the references 1 to 5 */
#define BODY 1
#define CHARM 6                             /* the talisman's, whose type is also 6 */
#define JEWELS 6                            /* in a reference: three decorations (u16) */
#define JEWEL_PLACES 3
#define CHARM_SKILLS 0xC                    /* in a talisman's: twice a tree and its points, a u16 each */
#define RECORD_SKILLS 0x1E                  /* in an armor's record: five times a tree and its points */
#define SKILLS 5
#define TORSO_UP 1                          /* the tree of the pieces that count the body's points once more */
#define JEWEL_COUNT 0x122                   /* the game's decorations; in the record of one: */
#define JEWEL_TREE 3
#define JEWEL_POINTS 4
#define JEWEL_SECOND 5                      /* another tree, which it takes points from */
#define ROWS 0xC                            /* in a weapon's: what a customizable one is, then its looks */
#define LOOKS 3
#define GLAIVE 19                           /* the type whose reference has a kinsect: [1] its level, from 0, */
#define KINSECT_LEVEL 11                    /* the last one, where no training is cut */
#define TRAINING 0x14                       /* and its training: power, stamina and speed */

extern void *equipment_control;

GAME const u8 *armor_record(void *control, const u8 *ref);                                /* FUN_002f5874 */
GAME const u8 *decoration_record(void *control, u32 number);                             /* FUN_002f0ebc */
GAME int equip_skill_points(void *control, const u8 *ref, u32 tree);                      /* FUN_002f2d90 */

static u32 id_of(const u8 *ref)
{
    u32 id = *(const u16 *)(ref + 2);

    /* A foreign hunter or card can still contain the original Coil number on MH4U.
     * Match its local row for substitution without rewriting the source reference. */
    return ref[0] == 3 && id == 848 && !save_layout.card ? 402 : id;
}

static const struct plain_weapon *weapon_of(const u8 *ref, u32 home)
{
    const struct plain_weapon *w;

    for (w = exclusives_online_plain.weapons; w->piece; w++)
        if (w->piece == (id_of(ref) | ref[0] << 8 | home << 13))
            return w;
    return 0;
}

static const struct plain_armor *armor_of(const u8 *ref, u32 home)
{
    const struct plain_armor *a;

    for (a = exclusives_online_plain.armor; a->type; a++)
        if (a->type == (ref[0] | home << 3) && id_of(ref) - a->first < a->count)
            return a;
    return 0;
}

/* Whether the hunter wears a piece of game `home` (1 MH4G) that the other game lacks. */
u32 exclusives_online_lacked(const u8 *refs, u32 home)
{
    u32 n;

    if (weapon_of(refs, home))
        return 1;
    for (n = 1; n <= ARMOR; n++)
        if (armor_of(refs + n * REF_SIZE, home))
            return 1;
    return 0;
}

/* Later trees can still be corrected. A tree that does not matter comes last. */
static const u8 *priority(u32 tree)
{
    const u8 *t = exclusives_online_plain.trees;

    while (*t && *t != tree)
        t++;
    return t;
}

/* A row of points from the retail tables. Row zero gives none. */
static int table_points(u32 row, u32 tree)
{
    const struct plain_skills *skills = exclusives_online_plain.skills + row;
    u32 k;

    for (k = 0; k < PLAIN_POINTS; k++)
        if (skills->of[k].tree == tree)
            return skills->of[k].points;
    return 0;
}

/* The points the local record gives, without its decorations. */
static int own_points(const u8 *ref, u32 tree)
{
    const u8 *record = armor_record(equipment_control, ref);
    int sum = 0;
    u32 k;

    for (k = 0; record && k < SKILLS; k++)
        if (record[RECORD_SKILLS + 2 * k] == tree)
            sum += (signed char)record[RECORD_SKILLS + 2 * k + 1];
    return sum;
}

/* `points` of a tree in decorations, in the free places of the `pieces`; what is left of them. */
static int set_jewels(u8 *refs, u32 pieces, u32 tree, int points, const u8 *through)
{
    u32 n, k, jewel;

    for (n = 0; points > 0 && n <= ARMOR; n++, refs += REF_SIZE)
        for (k = 0; k < JEWEL_PLACES; k++) {
            u16 *place = (u16 *)(refs + JEWELS) + k;
            int best = 0;

            if (!(pieces >> n & 1) || !id_of(refs) || *place)
                continue;
            for (jewel = 1; jewel < JEWEL_COUNT; jewel++) {
                const u8 *record = decoration_record(equipment_control, jewel);

                if (record[JEWEL_TREE] == tree && record[JEWEL_POINTS] > best && record[JEWEL_POINTS] <= points &&
                    priority(record[JEWEL_SECOND]) > through) {
                    best = record[JEWEL_POINTS];
                    *place = (u16)jewel;
                }
            }
            points -= best;
        }
    return points;
}

/* The same when they come out even; else nothing is done. */
static u32 even_jewels(u8 *refs, u32 pieces, u32 tree, int points)
{
    u8 tried[(CHARM + 1) * REF_SIZE] __attribute__((aligned(4)));

    mt_memcpy_any(tried, refs, sizeof tried);
    if (set_jewels(tried, pieces, tree, points, priority(0) - 1))
        return 0;
    mt_memcpy_any(refs, tried, sizeof tried);
    return 1;
}

/* `points` of a tree back to the hunter: where his talisman has that tree, else in decorations, else in a skill of the
 * talisman that is nothing to the others or that decorations can have instead. */
static void give(u8 *refs, u32 pieces, u32 tree, int points)
{
    u8 *charm = refs + CHARM * REF_SIZE, *skill = 0;
    u32 k;

    if (!id_of(charm)) {                                /* he wears none */
        for (k = 0; k < REF_SIZE; k++)
            charm[k] = 0;
        charm[0] = CHARM;
        charm[2] = 1;
    }
    charm += CHARM_SKILLS;
    for (k = 0; k < 8; k += 4)
        if (charm[k] == tree) {
            charm[k + 2] += points;
            return;
        }
    if (even_jewels(refs, pieces, tree, points))
        return;
    for (k = 0; k < 8 && !skill; k += 4)
        if (!*priority(charm[k]))
            skill = charm + k;
    for (k = 0; k < 8 && !skill; k += 4)
        if (even_jewels(refs, pieces, charm[k], (signed char)charm[k + 2]))
            skill = charm + k;
    if (skill) {
        *(u16 *)skill = (u16)tree;
        *(u16 *)(skill + 2) = (u8)points;
    } else {
        /* When the talisman is full, a penalty in a later tree can still be made good. */
        set_jewels(refs, pieces, tree, points, priority(tree));
    }
}

/* The reference `ref` of an exclusive weapon made that of its stand-in. A glaive's kinsect never changes nor grows (the
 * game refuses it for these), so its training is only what makes the other one its equal. */
static void swap_weapon(u8 *ref, const struct plain_weapon *w)
{
    const struct plain_kinsect *kinsect = exclusives_online_plain.kinsects;
    u32 n;

    *(u16 *)(ref + 2) = w->id;
    mt_memcpy_any(ref + 4, w->value, sizeof w->value);
    mt_memcpy_any(ref + ROWS, w->rows, sizeof w->rows);
    for (n = ROWS + sizeof w->rows; n < ROWS + sizeof w->rows + LOOKS; n++)
        ref[n] = 0;
    if (ref[0] == GLAIVE) {
        while (kinsect->glaive != (u8)w->piece)
            kinsect++;
        ref[1] = KINSECT_LEVEL;
        mt_memcpy_any(ref + TRAINING, kinsect->training, sizeof kinsect->training);
    }
}

/* The step of a tree's skills that `points` reach: the game's go by fives from 10 and from -10 (Expert's last is 30). */
static int step(int points)
{
    int n = 0;

    for (; points >= 10; points -= 5)
        n++;
    for (; points <= -10; points += 5)
        n--;
    return n;
}

/* Work in local ids. Return the slots that must keep their retail number across games, or get
 * it back within one game. Cards use the same gear without changing skills. */
u32 exclusives_online_substitute(u8 *refs, u32 home, u32 gender, u32 card, u32 unsure)
{
    const struct plain_weapon *w = weapon_of(refs, home);
    const struct plain_armor *a;
    u8 missing[CHARM + 1], shown[CHARM + 1];
    u8 real[(CHARM + 1) * REF_SIZE] __attribute__((aligned(4)));
    const u8 *tree;
    u32 n, changed = 0, paired = 0, here = 1, there = 1;

    /* Before a card identifies the game, cover unpaired weapons in either direction. */
    if (unsure && !w && exclusives_online_pair(refs[0], id_of(refs)) == id_of(refs))
        w = weapon_of(refs, !home);
    mt_memcpy_any(real, refs, sizeof real);
    if (w)
        swap_weapon(refs, w);
    for (n = 0; n <= CHARM; n++) {
        u8 *ref = refs + n * REF_SIZE;

        missing[n] = shown[n] = 0;
        if (!n || n == CHARM || !(a = armor_of(ref, home)))
            continue;
        if (a->suit && (id_of(ref) & 1) == gender)
            continue;                       /* the native Suit in MH4G */
        changed |= 1u << n;
        missing[n] = a->skills;
        if (a->paired) {
            paired |= 1u << n;
            shown[n] = a->twin;
        } else {
            *(u16 *)(ref + 2) = a->substitute + id_of(ref) - a->first;
        }
    }
    if (card || (!w && !changed))
        return paired;
    for (n = 0; n <= CHARM; n++) {
        int torso = equip_skill_points(equipment_control, real + n * REF_SIZE, TORSO_UP)
                    + table_points(missing[n], TORSO_UP);

        here += !!torso;
        there += paired >> n & 1 ? !!table_points(shown[n], TORSO_UP)
                                : !!equip_skill_points(equipment_control, refs + n * REF_SIZE, TORSO_UP);
    }
    for (tree = exclusives_online_plain.trees; *tree; tree++) {
        int all = w ? table_points(w->skills, *tree) : 0, received = 0;

        for (n = 0; n <= CHARM; n++) {
            const u8 *ref = real + n * REF_SIZE;
            int points = equip_skill_points(equipment_control, ref, *tree);

            all += (points + table_points(missing[n], *tree)) * (int)(n == BODY ? here : 1);
            ref = refs + n * REF_SIZE;
            points = equip_skill_points(equipment_control, ref, *tree);
            if (paired >> n & 1)
                points += table_points(shown[n], *tree) - own_points(ref, *tree);
            received += points * (int)(n == BODY ? there : 1);
        }
        if (step(all) != step(received))                /* a decoration in the body would count `there` times */
            give(refs, there > 1 ? ~(1u << BODY) : ~0u, *tree, all - received);
    }
    return paired;
}
