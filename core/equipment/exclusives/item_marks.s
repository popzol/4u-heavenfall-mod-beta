@ The hooks of the exclusive items' "ever obtained" marks into item_marks.c. Both sit on the second instruction of the
@ game's function, which the new items' own hook on the first one
@ (equipment/new_gear/item_obtained.s) goes on to for every id of the game, so each works with and without the other.
@
@   exclusive_item_set   a call in place of `movs r4, r2` at 0xC1AC94 (FUN_00c1ac90: r4, r5 and lr are saved). In: r0
@                        the save, r1 the data, r2 the item. Out: r4 the item the game marks, 0 (it marks nothing) for
@                        one of ours, with the flags of the game's instruction; r0-r2 as they were.
@   exclusive_item_get   a jump in place of `cmp r2, #0` at 0xC1BEFC (FUN_00c1bef8, which saves nothing). In: r0 the
@                        data + 0xF000, r1 the data, r2 the item, lr the caller. One of ours is answered here; for any
@                        other the instruction runs and the game's function goes on, r0-r2 as they were.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.
    .arch armv6k
    .arm
    .text
    .global exclusive_item_set
    .type exclusive_item_set, %function
exclusive_item_set:
    push    {r0-r2, lr}
    mov     r0, r1
    mov     r1, r2
    bl      exclusive_item_mark
    movs    r4, r0
    pop     {r0-r2, pc}
    .size exclusive_item_set, . - exclusive_item_set

    .global exclusive_item_get
    .type exclusive_item_get, %function
exclusive_item_get:
    push    {r0-r2, lr}
    mov     r0, r1
    mov     r1, r2
    bl      exclusive_item_marked
    mov     r3, r0
    pop     {r0-r2, lr}
    cmp     r3, #0
    movge   r0, r3
    bxge    lr
    cmp     r2, #0                  @ the replaced instruction
    b       item_get_rest
    .size exclusive_item_get, . - exclusive_item_get
