@ On MH4G, the Varia Suit on a woman and the Zero Suit on a man as MH4U has them (core/equipment/exclusives/costume.py).
@ Their models are MH4U's 582, here 799, and MH4U's code
@ gives 582 what both games give 566, the same suits on the other gender. Every hook is of MH4G's executable alone, at its
@ own addresses.
@
@ FUN_002f9bbc, FUN_00b44500 and FUN_0065e60c count the parts that are model 566: with four, the hunter wears the whole
@ costume. Each reads 566 from its pool after the first part's model, and here gets 799 when that is the first part's, so
@ four parts of either suit count and a mixture does not, as in MH4U.
@
@   ex_costume_sound_quest  a call in place of `ldr fp, =566` at 0x2ECB6C: the part asked for in r7 (0xFFFF none, sl) and the
@                           one worn in r0.
@   ex_costume_sound_town   the same at 0x2ECC5C, r6 and r0, 566 in r7.
@   ex_costume_event_quest  `ldr r8, =566` at 0xB20BA0, the part in r0.
@   ex_costume_event_town   `ldr r7, =566` at 0xB20C40, the part in r0.
@   ex_costume_load         a jump in place of `ldr r1, =566` at 0x63AF9C (a leaf), the part in r2.
@
@ The Varia Suit's right arm shows the hand or the cannon as the weapon is drawn: only 566 on a man (582 on a woman).
@
@   ex_costume_arms_r0      a call in place of `cmp r2, #0` (the hunter's gender) at 0xAE4868 (FUN_00b08644) and 0xB0DDE4
@                           (FUN_00b31d6c), before the test of the arms' model in r0 against 566, made only when equal: a
@                           woman's 799 goes on as a man's 566. Any other woman stays unequal.
@   ex_costume_arms_r7      the same for `cmp r1, #0` at 0xAF0DF8 (FUN_00b1471c), the model in r7.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch armv6k
    .arm
    .text

    .equ    SUITS, 799                  @ MH4U's 582 here (costume.py checks it)
    .equ    APART, 799 - 566

    .macro entry name
    .global \name
\name:
    .endm

    .macro whole part number            @ number: 799 if the first part is, else 566
    ldr     \number, =SUITS
    cmp     \part, \number
    subne   \number, \number, #APART
    .endm

entry ex_costume_sound_quest
    cmp     r7, r10
    movne   r12, r7
    uxtheq  r12, r0
    whole   r12, r11
    bx      lr

entry ex_costume_sound_town
    cmp     r6, r10
    movne   r12, r6
    uxtheq  r12, r0
    whole   r12, r7
    bx      lr

entry ex_costume_event_quest
    uxth    r12, r0
    whole   r12, r8
    bx      lr

entry ex_costume_event_town
    uxth    r12, r0
    whole   r12, r7
    bx      lr

entry ex_costume_load
    whole   r2, r1
    b       lobby_part_costume_rest

entry ex_costume_arms_r0
    cmp     r2, #0
    bxeq    lr
    sub     r12, r0, #0x300
    cmp     r12, #(SUITS - 0x300)
    subeq   r0, r0, #APART
    bx      lr

entry ex_costume_arms_r7
    cmp     r1, #0
    bxeq    lr
    sub     r12, r7, #0x300
    cmp     r12, #(SUITS - 0x300)
    subeq   r7, r7, #APART
    bx      lr
