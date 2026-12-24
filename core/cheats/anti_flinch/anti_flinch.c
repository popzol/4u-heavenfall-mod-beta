/* Anti Flinch by JamoMH. for the Gateway codes' timer and weapon classes. */
typedef unsigned char u8;
typedef unsigned int u32;

#define H_STATUS 0xE30
#define H_WORK   0xA29C
#define P_CLASS  0x31
#define P_ACTION 0x370
#define W_ARMOR  0x1B4

/* Original timer words. Compare the bits as unsigned words, as the Gateway conditions do. */
#define ONE      0x3F800000u
#define CUTOFF   0x45A8C000u
#define ARMOR    0x45BB8000u

extern u8 *player_manager;
extern u8 *local_hunter(u8 *manager);
extern const u32 anti_flinch_data[15];
extern u8 *anti_flinch_work;

static int supplied(const u8 *work, u32 timer)
{
    return work == anti_flinch_work && timer > CUTOFF && timer <= ARMOR;
}

/* The icon sees no timer for the injected effect, even between two frame updates. */
u32 anti_flinch_visible(const u8 *work, u32 timer)
{
    return supplied(work, timer) ? 0 : timer;
}

__attribute__((used, section(".text.entry"))) void anti_flinch_frame(int enabled)
{
    u8 *hunter, *work, *p;
    u32 *timer, action, weapon;

    if (!enabled && !anti_flinch_work)
        return;
    hunter = player_manager ? local_hunter(player_manager) : 0;
    work = hunter ? *(u8 **)(hunter + H_WORK) : 0;
    if (!work) {
        anti_flinch_work = 0;
        return;
    }

    /* Never dereference the previous frame's pointer. A new buff may have replaced our timer. */
    timer = (u32 *)(work + W_ARMOR);
    if (supplied(work, *timer))
        *timer = 0;
    anti_flinch_work = 0;
    p = *(u8 **)(hunter + H_STATUS);
    if (!enabled || !p || *timer >= ONE)
        return;
    action = *(const u32 *)(p + P_ACTION);
    weapon = p[P_CLASS];
    if ((action & 0xFFFF) != 0x0400 || (action >> 16) >= 32 || weapon >= 15 ||
        !(anti_flinch_data[weapon] & (1u << (action >> 16))))
        return;
    anti_flinch_work = work;
    *timer = ARMOR;
}
