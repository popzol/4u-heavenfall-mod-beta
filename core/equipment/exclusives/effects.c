/* The exclusive weapons' and Palico pieces' effects that the game's code picks by a fixed number (docs/equipment/
 * exclusives.md, "Sounds and effects"; core/equipment/exclusives/effects.py).
 *
 * A weapon's model: a bow of number 17, 71 or 73 shoots arrows of another kind, the dual blades 118 are bare hands with
 * their own common sounds, and six classes have a byte per model that picks the weapon's own light. An imported model
 * under another number answers there as its number at home. A Palico piece's id: whole suits, a layer that takes the
 * coat's colour, a hidden part.
 *
 * The hooks are effects.s. Build: tools/build/build_code_space.py. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

struct felyne_piece {               /* as the game passes one: 0 body, 1 head, 2 weapon */
    u8 kind, unused;
    u16 id;
};

struct exclusive_effects {
    u16 suits[2];                   /* bodies that are whole suits (effects.s); 0xFFFF: none */
    struct {
        u8 kind, home;              /* the class's number (wNN) and the model at home */
        u16 model;                  /* the installed number, 0: the end */
    } weapons[WEAPONS];
    struct {
        struct felyne_piece piece, as;      /* piece.id 0: the end */
    } cases[CASES];
};

extern const struct exclusive_effects exclusive_effects;

/* The number the code knows weapon `model` of class `kind` by. */
u32 exclusive_weapon_home(u32 kind, u32 model)
{
    u32 n;

    for (n = 0; n < WEAPONS && exclusive_effects.weapons[n].model; n++)
        if (exclusive_effects.weapons[n].model == model && exclusive_effects.weapons[n].kind == kind)
            return exclusive_effects.weapons[n].home;
    return model;
}

/* The piece whose case in the code a Palico's piece has. */
const struct felyne_piece *exclusive_felyne_case(const struct felyne_piece *piece)
{
    u32 n;

    for (n = 0; n < CASES && exclusive_effects.cases[n].piece.id; n++)
        if (exclusive_effects.cases[n].piece.id == piece->id && exclusive_effects.cases[n].piece.kind == piece->kind)
            return &exclusive_effects.cases[n].as;
    return piece;
}
