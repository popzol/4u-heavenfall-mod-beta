@ The hooks of the other game's Insect Glaives into kinsects.c. Each but the
@ last is a call in place of one instruction of a function that saved lr, keeps what the code after it reads, does the
@ instruction's work and returns. In every one lr is the site's.
@
@   ex_glaive_id_r4     `ldrh r0, [r4, #2]` at 0x2F2740 (FUN_002f26c0, a kinsect's trained statistic) and 0x2F9A88
@                       (FUN_002f9930, whether a piece can be upgraded): r4 the piece. Out: r0 its id. r1, r2 kept.
@   ex_glaive_id_r7     `ldrh r0, [r7, #2]` at 0x2F3CAC (FUN_002f3c10, feeding a kinsect), r7 the piece.
@   ex_glaive_like_r5   `cmp r0, #0` at 0x2F2A4C (FUN_002f2a24, a glaive's first kinsect): r5 the id, which the three
@                       tests after it read. r0 and its flags as the game's.
@   ex_glaive_like_r8   the same at 0x2F2AE8 (FUN_002f2aa4, a new piece's reference), r8 the id.
@   ex_kinsect_note     `mov r4, r1` at 0x2F1EEC (FUN_002f1ed8) and 0x2F6C04 (FUN_002f6c00), which give a glaive's (r1)
@                       kinsect. r0, r1 kept for the call after it.
@   ex_kinsect_traits_r0  `ldrh r0, [r0, #0xc]` at 0x2F5328 (FUN_002f52c0, the extracts' colours), r4 the piece.
@   ex_kinsect_traits_r4  `ldrh r4, [r0, #0xc]` at 0x2F60B0 (FUN_002f603c, the form's bonus), r4 the piece until this
@                       word (MH4G holds it in r5 besides, MH4U in r6).
@   ex_kinsect_colour   `cmp sl, #0` at 0x2F259C (FUN_002f24fc, a glaive's light), where every way joins: r9 the piece, r7
@                       the kinsect's model, which it changes. r0-r3 are free there.
@   ex_kinsect_model    `mov r0, r6` at 0x2F547C (FUN_002f53f8, the kinsect's model): r4 the piece, r6 the model.
@   ex_kinsect_name     `sub sp, sp, #0xc` at 0x5A9718 (FUN_005a9710, a kinsect's name into a pane): r1 the message.
@   ex_kinsect_stat     a jump in place of `cmp r1, #0x23` at 0x2F6BBC (FUN_002f6bbc(m, kinsect, stat), which saves
@                       nothing): the other game's kinsect is answered here, any other by the function.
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

entry ex_glaive_id_r4
    push    {r1-r3, r12, lr}
    sub     sp, sp, #4
    mov     r0, r4
    b       1f
entry ex_glaive_id_r7
    push    {r1-r3, r12, lr}
    sub     sp, sp, #4
    mov     r0, r7
1:  bl      exclusive_glaive_id
    add     sp, sp, #4
    pop     {r1-r3, r12, pc}

entry ex_glaive_like_r5
    push    {r0-r3, r12, lr}
    mov     r0, r5
    bl      exclusive_glaive_like
    mov     r5, r0
    pop     {r0-r3, r12, lr}
    cmp     r0, #0
    bx      lr

entry ex_glaive_like_r8
    push    {r0-r3, r12, lr}
    mov     r0, r8
    bl      exclusive_glaive_like
    mov     r8, r0
    pop     {r0-r3, r12, lr}
    cmp     r0, #0
    bx      lr

entry ex_kinsect_note
    push    {r0-r3, r12, lr}
    mov     r4, r1
    mov     r0, r1
    bl      exclusive_kinsect_note
    pop     {r0-r3, r12, pc}

entry ex_kinsect_traits_r0
    push    {r4, lr}
    ldrh    r1, [r0, #0xc]
    mov     r0, r4
    bl      exclusive_kinsect_traits
    pop     {r4, pc}

entry ex_kinsect_traits_r4
    push    {r3, lr}
    ldrh    r1, [r0, #0xc]
    mov     r0, r4
    bl      exclusive_kinsect_traits
    mov     r4, r0
    pop     {r3, pc}

entry ex_kinsect_colour
    push    {r3, lr}
    mov     r0, r9
    mov     r1, r7
    bl      exclusive_kinsect_model
    mov     r7, r0
    pop     {r3, lr}
    cmp     r10, #0
    bx      lr

entry ex_kinsect_model
    push    {r3, lr}
    mov     r0, r4
    mov     r1, r6
    bl      exclusive_kinsect_model
    pop     {r3, pc}

entry ex_kinsect_name
    push    {r0, r2, r3, lr}
    mov     r0, r1
    bl      exclusive_kinsect_name
    mov     r1, r0
    pop     {r0, r2, r3, lr}
    sub     sp, sp, #0xc
    bx      lr

entry ex_kinsect_stat
    push    {r0-r2, lr}
    mov     r0, r1
    mov     r1, r2
    bl      exclusive_kinsect_stat
    mov     r3, r0
    pop     {r0-r2, lr}
    cmp     r3, #0
    movge   r0, r3
    bxge    lr
    cmp     r1, #0x23               @ the replaced instruction
    b       kinsect_base_stat_rest
