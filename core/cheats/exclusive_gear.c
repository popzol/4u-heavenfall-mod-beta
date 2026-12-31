/* Smithy create recipes. The imports are the final run of each table. Keep the
 * records intact for Layered Gear and the retail lookup of other hunters. */
typedef unsigned char u8;
typedef unsigned int u32;

extern const volatile u8 mod_options_state[];
#define EXCLUSIVE_GEAR 124   /* mod_options.py value_offset(69) */
extern const u8 exclusive_armor_recipes[], exclusive_weapon_recipes[];
extern const u8 exclusive_palico_body_recipes[], exclusive_palico_head_recipes[], exclusive_palico_weapon_recipes[];
extern const unsigned short exclusive_recipe_limits[3];
static const u8 end[24] = {255};

/* FUN_002f210c and the Smithy's direct walk in FUN_00a38268 (new_recipes.s). */
const u8 *inserted_recipe(const u8 *run, u32 index)
{
    if ((run == exclusive_armor_recipes || run == exclusive_weapon_recipes) && !mod_options_state[EXCLUSIVE_GEAR])
        return end;
    return run + index * 24;
}

/* FUN_002f80c0, only when all three Palico lists have been moved. */
const u8 *palico_recipe(void *context, u32 type, u32 index)
{
    (void)context;
    if (type > 2 || (!mod_options_state[EXCLUSIVE_GEAR] && index >= exclusive_recipe_limits[type]))
        return end;
    const u8 *table = type == 0 ? exclusive_palico_body_recipes :
                      type == 1 ? exclusive_palico_head_recipes : exclusive_palico_weapon_recipes;
    return table + index * 24;
}
