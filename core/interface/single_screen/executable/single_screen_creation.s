@ Single-screen mode: the hooks of the cameras whose 3D models stand beside the menus (single_screen_creation.c;
@ interface/single_screen/executable/single_screen_creation.py).
@ The logic is in the C.
@
@ Build: tools/build/build_code_space.py, as a unit of the block single_screen_creation.

    .arch armv6k
    .fpu vfp
    .arm
    .text

@ FUN_00B74748(scene, mode) writes the camera's goal for the creation's modes: the eye (scene + 0xB8 / 0xBC / 0xC0), then
@ the target (+0xC8 / 0xCC / 0xD0) read from the stack's table at r2, and the fov. Its `ldr r3, [r2]` (0xB74850, the target
@ x, stored to +0xC8 right after) becomes a branch here.
@ Live: r0 the scene, r1 the mode, r2 the target, ip the eye x, s0 the lerp's time, s1 zero, and lr (the function is a
@ leaf); r3 takes the answer and the flags are free.
    .global creation_hook
creation_hook:
    push    {r0-r3, ip, lr}
    vpush   {d0-d7}
    bl      creation_goal
    str     r0, [sp, #64 + 12]        @ the target x, into the saved r3
    vpop    {d0-d7}
    pop     {r0-r3, ip, lr}
    b       creation_resume

@ FUN_00BE1078, the save list's camera: `ldr r0, [r4, #0x34]` (0xBE11D0, the camera, whose eye and target were just
@ written) becomes a call of this, which answers the same r0.
@ Live: r1 (a pointer) and s2-s4 (the values it stores next); lr is free (the function saved it).
    .global characters_hook
characters_hook:
    push    {r1, lr}
    vpush   {d0-d7}
    ldr     r0, [r4, #0x34]
    bl      characters_camera
    ldr     r0, [r4, #0x34]
    vpop    {d0-d7}
    pop     {r1, pc}
