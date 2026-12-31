@ On MH4G, the voices MH4U gives three Palico sets (core/equipment/exclusives/voices.py): 7 Chun-Li's, 8 Dante's, 9
@ Blanka's. MH4G's functions know sets 1 to 6. Every
@ hook is of MH4G's executable alone, at its own addresses.
@
@   ex_voice_by_id      a jump in place of `mov r3, #0`, the first word of FUN_0030b480(sound, body id, head id)
@                       (0x2FB658), a leaf: the set of a Palico in a quest or in the save.
@   ex_voice_by_model   a jump in place of `push {r4-r7}`, the first word of FUN_002fdd38(sound, cat) (0x2F00C0), a leaf:
@                       the set of a Palico in the town, by the models it shows (+ 0x13C body, + 0x140 head; -1: its
@                       pieces', + 0x12C and + 0x130).
@   ex_voice_REG        a call in place of `cmp REG, #6`, before a `moveq` that takes set 6's place in a table of paths:
@                       the bank's (0xECD874) at 0x2F1A84, 0x2FEB84 and 0x2FEC64, the archive's (0xF893E4) at 0xB9E150
@                       and 0xBA11E4. Sets 7 to 9 get the place of ours in exclusive_voices, counted from the game's
@                       table: ex_voice_banks and ex_voice_archives, written by voices.py. Flags as the `cmp` leaves them.
@   ex_voice_cue        a `bne` in place of the one at 0x1CEE14 (FUN_001d5d38(cat, condition), whether a motion's sound
@                       plays), which goes to the end for any condition past 3: 4, 5 and 6 are sets 7, 8 and 9. r5 the
@                       cat, r1 the condition; r4-r6 are saved.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch armv6k
    .arm
    .text

    .global ex_voice_by_id, ex_voice_by_model, ex_voice_cue, ex_voice_banks, ex_voice_archives

    .equ    CHUN_LI, 7
    .equ    DANTE, 8
    .equ    BLANKA, 9
    .equ    MODEL, 103                  @ body 110 - set 7, and so on

ex_voice_by_id:                         @ the ids of voices.py SETS
    cmp     r1, #214
    cmpeq   r2, #205
    moveq   r0, #CHUN_LI
    bxeq    lr
    cmp     r1, #211
    cmpeq   r2, #163
    moveq   r0, #DANTE
    bxeq    lr
    cmp     r1, #212
    moveq   r0, #BLANKA
    bxeq    lr
    mov     r3, #0                      @ the instruction the hook took the place of
    b       felyne_set_voice_rest

ex_voice_by_model:
    cmp     r1, #0
    beq     1f
    ldr     r2, [r1, #0xe2c]
    ldr     r2, [r2, #0x160]
    ldr     r0, [r2, #0x13c]
    cmn     r0, #1
    ldreq   r0, [r2, #0x12c]
    ldr     r3, [r2, #0x140]
    cmn     r3, #1
    ldreq   r3, [r2, #0x130]
    sub     r0, r0, #MODEL
    cmp     r0, #BLANKA
    bxeq    lr
    sub     r3, r3, #MODEL
    cmp     r0, r3
    bne     1f
    cmp     r0, #CHUN_LI
    cmpne   r0, #DANTE
    bxeq    lr
1:  push    {r4-r7}                     @ the instruction the hook took the place of
    b       felyne_set_voice_town_rest

    .macro voice name set place table
    .global \name
\name:
    sub     r12, \set, #CHUN_LI
    cmp     r12, #3
    ldrlo   \place, \table
    addlo   \place, \place, r12
    cmp     \set, #6
    bx      lr
    .endm

    voice   ex_voice_town, r0, r7, ex_voice_banks
    voice   ex_voice_load, r4, r10, ex_voice_banks
    voice   ex_voice_scene, r0, r10, ex_voice_banks
    voice   ex_voice_quest, r0, r5, ex_voice_archives
    voice   ex_voice_archive, r0, r4, ex_voice_archives

ex_voice_banks:     .word 0
ex_voice_archives:  .word 0

ex_voice_cue:
    ldr     r0, [r5, #0xe28]
    mov     r6, r1
    add     r0, r0, #0x2d00
    ldrh    r1, [r0, #0xf0]
    ldrh    r2, [r0, #0xf4]
    bl      ex_voice_by_id
    sub     r0, r0, #3
    cmp     r0, r6
    moveq   r4, #1
    mov     r0, r4
    pop     {r4-r6, pc}
