/* Single-screen mode: the cameras of the new game's character creation and of the boot's save list, whose 3D models stand
 * beside the menus (interface/single_screen/executable/single_screen_creation.py). The hooks' stubs are
 * single_screen_creation.s.
 *
 * On a picture taller than 5:3 the interface has h times the units (cheats/aspect_ratio.c: h = 1 / view), so the same 3D
 * view fills h times as many of them: a model beside a menu was h times as far from the middle and h times as big, half
 * off the left edge at 4:3. The eye goes h times as far back, the target staying: the model keeps the place and the size
 * it has at 5:3. On a wider picture h is 1, and so it is without the aspect ratio's option.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, linked with single_screen_creation.ld).
 */

typedef unsigned int u32;

#define MODES 6                 /* FUN_00b74748's modes the creation uses */
#define GOAL_EYE_Z 0xC0         /* the scene's goal eye, its z */
#define CAMERA_EYE_Z 0x48       /* a camera's eye (+0x40), its z */
#define HALF_HEIGHT 120.0f      /* the interface's units above the middle at 5:3 */

struct goal {                   /* single_screen_creation.py camera_table */
    float target_x, eye_z;
};

extern const struct goal single_screen_creation_camera[MODES];
extern float aspect_side_rise;  /* cheats/aspect_ratio.c: 120 (h - 1) */

static void back_off(float *eye_z, float distance)
{
    *eye_z = distance + distance * (aspect_side_rise / HALF_HEIGHT);
}

/* FUN_00b74748(scene, mode): the goal target x, the game's own (`target`) for a mode that is not the creation's; the goal
 * eye z of the others is the table's */
float creation_goal(char *scene, u32 mode, const float *target)
{
    if (mode >= MODES)
        return *target;
    back_off((float *)(scene + GOAL_EYE_Z), single_screen_creation_camera[mode].eye_z);
    return single_screen_creation_camera[mode].target_x;
}

/* FUN_00be1078, the save list's camera, its eye and target just written */
void characters_camera(char *camera)
{
    float *eye_z = (float *)(camera + CAMERA_EYE_Z);

    back_off(eye_z, *eye_z);
}
