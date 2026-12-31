/* The Insect Glaives of the other game and their kinsects (core/equipment/exclusives/kinsects.py). Three glaives of
each game (ids 38, 133 and 134) come with a kinsect of
 * their own (24, 33 and 34) that never changes, and the game names those ids in seven functions. With both games'
 * glaives present, glaive 135 is the other game's 133, whose kinsect 33 is another one than the base's.
 *
 * exclusive_kinsects.like: the glaive those functions take exclusive_kinsects.glaive for. Its save keeps kinsect 33, as
 *     its game's does, so what kinsect 33 is goes by the glaive: `row` is its record in its own game and `name` its
 *     message of InsectName.
 * exclusive_kinsect_last: whether the glaive whose kinsect the game asked for last is that one. The functions that take
 *     a kinsect's number and no glaive (its statistics, its name) are called right after it, on the same thread.
 *
 * The hooks are kinsects.s. Build: tools/build/build_code_space.py. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define INSECT_GLAIVE 0x13

enum { ROW_MODEL, ROW_POWER = 2, ROW_TRAITS = 6, ROW_WORDS };   /* a kinsect's record: model, ..., power, stamina,
                                                                   speed, class byte, traits */

struct exclusive_kinsects {
    u16 glaive, like, species, name;
    u16 row[ROW_WORDS];
    u16 unused;
    struct {
        u16 glaive, model;          /* the other game's glaives and their kinsects' models; glaive 0: none */
    } models[MODELS];
};

extern const struct exclusive_kinsects exclusive_kinsects;
extern u32 exclusive_kinsect_last;

static int ours(const u8 *ref)
{
    return ref[0] == INSECT_GLAIVE && *(const u16 *)(ref + 2) == exclusive_kinsects.glaive;
}

/* The glaive whose special cases `glaive` has. */
u32 exclusive_glaive_like(u32 glaive)
{
    return glaive == exclusive_kinsects.glaive ? exclusive_kinsects.like : glaive;
}

/* A glaive's id as its kinsect's functions read it (any other weapon's as it is). */
u32 exclusive_glaive_id(const u8 *ref)
{
    exclusive_kinsect_last = (u32)ours(ref);
    return ref[0] == INSECT_GLAIVE ? exclusive_glaive_like(*(const u16 *)(ref + 2)) : *(const u16 *)(ref + 2);
}

void exclusive_kinsect_note(const u8 *ref)
{
    exclusive_kinsect_last = (u32)ours(ref);
}

/* The model of a glaive's kinsect, `model` being the game's answer. */
u32 exclusive_kinsect_model(const u8 *ref, u32 model)
{
    u32 n;

    if (ref[0] == INSECT_GLAIVE)
        for (n = 0; n < MODELS; n++)
            if (exclusive_kinsects.models[n].glaive && exclusive_kinsects.models[n].glaive == *(const u16 *)(ref + 2))
                return exclusive_kinsects.models[n].model;
    return model;
}

/* The traits (extract colours, form) of a glaive's kinsect, `traits` being its record's in the base. */
u32 exclusive_kinsect_traits(const u8 *ref, u32 traits)
{
    return ours(ref) ? exclusive_kinsects.row[ROW_TRAITS] : traits;
}

/* Whether kinsect `species`, asked for now, is the other game's. */
static int borrowed(u32 species)
{
    return exclusive_kinsect_last && species == exclusive_kinsects.species;
}

/* Statistic 0-2 (power, stamina, speed) of a kinsect; -1: the base's own answers. */
int exclusive_kinsect_stat(u32 species, u32 stat)
{
    return borrowed(species) && stat < 3 ? exclusive_kinsects.row[ROW_POWER + stat] : -1;
}

/* The message with a kinsect's name. */
u32 exclusive_kinsect_name(u32 species)
{
    return borrowed(species) ? exclusive_kinsects.name : species;
}
