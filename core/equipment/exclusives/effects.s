@ The hooks of the exclusives' effects into effects.c. Each takes the
@ place of one instruction and does its work. The four of weapons follow a call (FUN_00af7a18 or FUN_002f0fd4, the
@ model in r0), so r1-r3 and ip hold nothing there; lr is the site's.
@
@   ex_effect_model     `strb r0, [r4, #0x3e]` at 0x326E40 (FUN_00326df4, the bit of a weapon's own light): r4 the
@                       controller, its class at + 0x3C.
@   ex_bow_draw         `strb r0, [r4, #0x37]` at 0x324C80 (FUN_00324c30, the effect of a drawn bow).
@   ex_bow_model        `and r0, r0, #0xff` before the bow's `cmp r0, #0x11` at 0xC70040 (FUN_00c6ff30), 0xC711A8
@                       (FUN_00c71088), 0xC72170 (FUN_00c71fa4), 0xCB3C8C, 0xCB3D2C (FUN_00cb3ab8) and 0xCB4CF4
@                       (FUN_00cb4be0): the arrow, its marks, the charge and the shot.
@   ex_hands_sound      `cmp r0, #0x76` at 0x30C760 (FUN_0030c5b0, a weapon's sound files), dual blades.
@   ex_felyne_suit      a jump in place of `ldrh r0, [r1, #2]` at 0x2F8944 (FUN_002f8930, which saves nothing): a body's
@                       id. One of the exclusives' suits goes on as body 65, a whole suit in both games.
@   ex_felyne_case_r3   MH4G's `ldrb r0, [r3]` at its 0x67610C and 0x6764A8 (FUN_0069998c and FUN_00699d5c, what a
@                       piece needs in the town and in a quest): r3 the piece, kept in it.
@   ex_felyne_case_r2   MH4G's `ldrb r0, [r2]` at its 0x675F68 (FUN_006997c4, in a cutscene): the same in r2.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch armv6k
    .arm
    .text

    .macro entry name
    .global \name
    .type \name, %function
\name:
    .endm

    .equ    BOW, 10
    .equ    DUAL_BLADES, 11
    .equ    SUIT, 0x41

entry ex_effect_model
    push    {r3, lr}
    and     r1, r0, #0xff
    ldrb    r0, [r4, #0x3c]
    bl      exclusive_weapon_home
    strb    r0, [r4, #0x3e]
    pop     {r3, pc}

entry ex_bow_draw
    push    {r3, lr}
    bl      ex_bow_model
    strb    r0, [r4, #0x37]
    pop     {r3, pc}

entry ex_bow_model
    and     r1, r0, #0xff
    mov     r0, #BOW
    b       exclusive_weapon_home

entry ex_hands_sound
    push    {r3, lr}
    mov     r1, r0
    mov     r0, #DUAL_BLADES
    bl      exclusive_weapon_home
    cmp     r0, #0x76
    pop     {r3, pc}

entry ex_felyne_suit
    push    {r2, r3}
    ldrh    r0, [r1, #2]
    ldr     r2, =exclusive_effects
    ldrh    r3, [r2]
    cmp     r3, r0
    ldrhne  r3, [r2, #2]
    cmpne   r3, r0
    moveq   r0, #SUIT
    pop     {r2, r3}
    b       felyne_suit_rest

entry ex_felyne_case_r3
    push    {r0-r2, r4, r12, lr}
    mov     r0, r3
    bl      exclusive_felyne_case
    mov     r3, r0
    pop     {r0-r2, r4, r12, lr}
    ldrb    r0, [r3]
    bx      lr

entry ex_felyne_case_r2
    push    {r0, r1, r3, r4, r12, lr}
    mov     r0, r2
    bl      exclusive_felyne_case
    mov     r2, r0
    pop     {r0, r1, r3, r4, r12, lr}
    ldrb    r0, [r2]
    bx      lr
