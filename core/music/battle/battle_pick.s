@ The stubs of the battle pick's hooks (music/battle/patch.py), a unit of the
@ block battle_music (battle_pick.c).
@
@ battle_weigh_stub   bl from FUN_00308744 (the engaged monsters weighed) at 0x309420, in place of the theme's call
@ battle_record_stub  bl from FUN_002fa778 (player 0's music), event 7, at 0x305BF8, in place of the theme's call
@ battle_play_stub    bl from FUN_002fa778, every frame of a fight, at 0x306394, in place of the theme's call
@                     The three get FUN_0030e16c's arguments, r0-r3, and hold the monster table's entry each its own
@                     way (in r8; in the byte r10 or r5 points at): battle_pick(r0-r3, the entry, the site).
@ battle_engage_stub  bl from FUN_00308744 at 0x30914C, in place of its `ldr r0, [sp, #0x44]` (not 0: Khezu may
@                     engage here): r1 the monster's work. r0 = 1 when he has a song of his own, else that word; r1-r3
@                     and ip kept.
@ battle_fade_stub    bl from FUN_002fa778 at 0x3064C0 (Speartip Crag's theme at the map's level), in place of
@                     FUN_00bcce60: r1 the map's queue, r4 the manager. r1 becomes bgm_bat when player 0 plays from it;
@                     r0, r2, r3, s0-s2 and the stack go on as they came.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch armv6k
    .arm
    .global battle_weigh_stub
    .global battle_record_stub
    .global battle_play_stub
    .global battle_engage_stub
    .global battle_fade_stub

    .equ    WEIGH, 0                    @ battle_pick.h
    .equ    RECORD, 1
    .equ    PLAY, 2
    .equ    MODE_WORD, 0x44             @ FUN_00308744's own word at 0x30914C
    .equ    MANAGER_HIGH, 0x1600        @ the manager's fields: + 0x7C bgm_bat's handle, + 0xA0 player 0's queue
    .equ    BATTLE_HANDLE, 0x7C
    .equ    PLAYER0_QUEUE, 0xA0
    .equ    BATTLE_QUEUE, 2

    .section .text.battle_weigh_stub, "ax", %progbits
    .type   battle_weigh_stub, %function
battle_weigh_stub:
    push    {r4, lr}
    mov     r12, r8
    mov     lr, #WEIGH
    push    {r12, lr}                   @ the fifth and sixth arguments
    bl      battle_pick
    add     sp, sp, #8
    pop     {r4, pc}

    .section .text.battle_record_stub, "ax", %progbits
    .type   battle_record_stub, %function
battle_record_stub:
    push    {r4, lr}
    ldrb    r12, [r10]
    mov     lr, #RECORD
    push    {r12, lr}
    bl      battle_pick
    add     sp, sp, #8
    pop     {r4, pc}

    .section .text.battle_play_stub, "ax", %progbits
    .type   battle_play_stub, %function
battle_play_stub:
    push    {r4, lr}
    ldrb    r12, [r5]
    mov     lr, #PLAY
    push    {r12, lr}
    bl      battle_pick
    add     sp, sp, #8
    pop     {r4, pc}

    .section .text.battle_engage_stub, "ax", %progbits
    .type   battle_engage_stub, %function
battle_engage_stub:
    push    {r1-r4, r12, lr}
    mov     r0, r1
    bl      battle_breaks_silence
    cmp     r0, #0
    ldreq   r0, [sp, #(MODE_WORD + 6 * 4)]
    pop     {r1-r4, r12, pc}

    .section .text.battle_fade_stub, "ax", %progbits
    .type   battle_fade_stub, %function
battle_fade_stub:
    add     r12, r4, #MANAGER_HIGH
    ldrb    r12, [r12, #PLAYER0_QUEUE]
    cmp     r12, #BATTLE_QUEUE
    addeq   r12, r4, #MANAGER_HIGH
    ldreq   r1, [r12, #BATTLE_HANDLE]
    b       sound_fade_in
