@ New create recipes among the game's.
@
@ FUN_002f210c(ctx, kind, index) returns the index-th create recipe of the armor (kind 0) or weapon (kind 1) table
@ (base + index * 24; kind 2, the items', is left alone). Its first instruction (`cmp r1, #0`, at 0x2F210C)
@ becomes a `b` to _start. The list as the game sees it is its own records with runs of new ones in between:
@ gear_armor_runs and gear_weapon_runs hold the runs in order, each (u16 first index in the whole list, u16
@ length, u32 address of its first record), ended by length 0. An index inside a run is read from there; any other
@ from the game's table, less the new records before it, so the game's last record (type 0xFF) stays the end.
@
@ The Smithy's create list (FUN_00a38268) walks the table by itself, `base + i * 24` at 0xA382B8 and 0xA382BC: those
@ two instructions become `bl recipe_walk` and `mov r6, r0`. recipe_walk: r4 the index, r5 the panel (its +0x24
@ is non-zero for armor); returns the record in r0 and changes no register but r0-r3 and r12.
@
@ In: r1 kind, r2 index (_start); out: r0 the record, back to the caller (lr).
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .section .text.entry, "ax"
    .arch armv6k
    .arm
    .global _start
    .global recipe_walk

    .equ ARMOR_RECIPES, armor_recipes @ the game's tables (the literals of FUN_002f210c)
    .equ WEAPON_RECIPES, weapon_recipes

_start:
    cmp     r1, #1
    bhi     other
    cmp     r1, #0
    ldreq   r12, =gear_armor_runs
    ldreq   r0, =ARMOR_RECIPES
    ldrne   r12, =gear_weapon_runs
    ldrne   r0, =WEAPON_RECIPES
    push    {r4}
    mov     r3, #0                    @ the new records before this index
next:
    ldrh    r4, [r12, #2]             @ the run's length
    cmp     r4, #0
    beq     game
    ldrh    r1, [r12]                 @ its first index
    cmp     r2, r1
    blo     game
    add     r4, r1, r4                @ its end
    cmp     r2, r4
    blo     inside
    sub     r4, r4, r1
    add     r3, r3, r4
    add     r12, r12, #8
    b       next
inside:
    sub     r2, r2, r1
    ldr     r0, [r12, #4]
    mov     r1, r2
    pop     {r4}
    b       inserted_recipe
game:
    sub     r2, r2, r3
    pop     {r4}
    add     r2, r2, r2, lsl #1
    add     r0, r0, r2, lsl #3        @ + index * 24
    bx      lr
other:
    cmp     r1, #0                    @ the replaced instruction
    b       recipe_body               @ FUN_002f210c goes on

recipe_walk:
    ldrh    r1, [r5, #0x24]
    cmp     r1, #0
    movne   r1, #0
    moveq   r1, #1
    mov     r2, r4
    b       _start                    @ returns to the walk's `mov r6, r0`
    .ltorg
