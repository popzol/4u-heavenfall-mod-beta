@ The hooks of the menus' placement in the PC and Android app (cheats/aspect_app.py): three of aspect_stub.s's sites,
@ with the same rules. Each site's instruction becomes a `bl` to its
@ stub, and lr is free at each. r0-r3, r12 and d0-d7 are saved, as the C may use them, 88 bytes, so the stack stays 8-byte
@ aligned. The logic is in aspect_ratio.c, built with ASPECT_APP.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .arch armv6k
    .fpu vfp
    .arm
    .global _start
    .global app_gui, app_sub_view, app_group

    .equ SAVED, 88              @ the bytes saved below

_start:

@ FUN_00af3db0: bl FUN_00b70fc0(r0 = the matrix, s0, s1 = the sides of the view's rectangle, s2, s3), as the game has it:
@ the rectangle is the app's wider one already. app_picture writes the variables of the picture's width; FUN_00b70fc0
@ returns to the instruction after the hooked `bl`.
app_gui:
    push    {r0-r3, r12, lr}
    vpush   {d0-d7}
    bl      app_picture
    vpop    {d0-d7}
    pop     {r0-r3, r12, lr}
    b       gui_projection

@ FUN_00c042ec: str r2, [sp, #4]. r2 = the rectangle, read by FUN_00aee0f0 through that stack word.
app_sub_view:
    push    {r0-r3, r12, lr}
    vpush   {d0-d7}
    mov     r0, r2
    bl      app_rect
    str     r0, [sp, #SAVED + 4]
    vpop    {d0-d7}
    pop     {r0-r3, r12, pc}

@ FUN_00ae65f8: vldr s2, [r4, #0x34]. r4 = the group, r5 = the draw's context. s2 is what the function adds to the group's
@ place; app_group_x's answer goes into the saved s2, the third word of d0-d7.
app_group:
    push    {r0-r3, r12, lr}
    vpush   {d0-d7}
    mov     r0, r4
    mov     r1, r5
    bl      app_group_x
    str     r0, [sp, #8]
    vpop    {d0-d7}
    pop     {r0-r3, r12, pc}
