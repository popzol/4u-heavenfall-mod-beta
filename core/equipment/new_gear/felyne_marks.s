@ The stubs of the four places that compute a Felyne piece's mark in the save (core/equipment/new_gear/felyne_marks.py).
@ Each place's `add` of the id and its type's base (the bit)
@ becomes a `b` to its stub here, which asks felyne_mark_bit (felyne_marks.c) for the bit, counted from the first bit
@ of the Felynes' array the function reads (negative for the hunters' equipment arrays, which lie before): the stub
@ moves the save data the function adds the array to by the bit's whole bytes (arithmetic: the game's code divides a
@ negative bit toward zero) and leaves the bit in its byte where the game's code expects the bit, so that code finds
@ the mark at byte 0 of the moved data; the code goes on after the `add`. With no bit (FELYNE_NO_BIT) the function
@ leaves by its own way out, marking nothing.
@
@ felyne_mark_get     FUN_00c1e998(save, type, id, array), its `add r2, r2, r1`: data r0, base r1, id r2, array r3.
@ felyne_mark_set     FUN_00c1fadc, the same registers; FUN_00c226dc (clear) too, felyne_mark_clear. The three are
@ felyne_mark_clear   leaves (lr is their caller's): the stub keeps r3 and lr, moves r0, gives r2 the bit in its byte
@                     (r1 and ip are set anew after the `add`) and sets again the flags of the `cmp r3, #0` before it,
@                     which the code reads after. No bit: get goes to its `mov r0, #0; bx lr`, set and clear to their
@                     `bx lr`.
@ felyne_mark_had     FUN_00c23500(save, data, entry) puts a piece in the Felyne's box and writes its "had it once"
@                     mark itself: its `add r1, r1, r2` (id r1, base r2, data r3, the entry's index r0, its answer).
@                     The stub keeps r0 and lr, moves r3, gives r1 the bit in its byte (r2 and ip are set anew after).
@                     No bit: its `pop {r4, r5, pc}`, the index answered. The flags are free there (nothing after reads
@                     them).
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .arch armv6k
    .arm
    .global _start, felyne_mark_get, felyne_mark_set, felyne_mark_clear, felyne_mark_had

    .equ    NO_BIT, 0x80000000

    .macro by_type resume, none
    push    {r0, r3, ip, lr}            @ the data, the array (ip keeps the stack 8-aligned; it is set anew after)
    mov     r0, r2                      @ the id (r1: the base)
    mov     r2, r3                      @ the array
    bl      felyne_mark_bit
    mov     r2, r0                      @ the bit
    pop     {r0, r3, ip, lr}
    cmp     r2, #NO_BIT
    beq     \none
    add     r0, r0, r2, asr #3          @ the data moved by the bit's whole bytes
    and     r2, r2, #7                  @ the bit in its byte
    cmp     r3, #0                      @ the flags of the game's cmp r3, #0
    b       \resume
    .endm

_start:
felyne_mark_get:
    by_type felyne_mark_get_resume, felyne_mark_get_none
felyne_mark_set:
    by_type felyne_mark_set_resume, felyne_mark_set_none
felyne_mark_clear:
    by_type felyne_mark_clear_resume, felyne_mark_clear_none

felyne_mark_had:
    push    {r0, r2, r3, ip, lr}        @ five: the function pushed three, the stack stays 8-aligned
    mov     r0, r1                      @ the id
    mov     r1, r2                      @ the base
    mov     r2, #0                      @ the "had it once" array
    bl      felyne_mark_bit
    mov     r1, r0                      @ the bit
    pop     {r0, r2, r3, ip, lr}
    cmp     r1, #NO_BIT
    beq     felyne_mark_had_none
    add     r3, r3, r1, asr #3          @ the data moved by the bit's whole bytes
    and     r1, r1, #7                  @ the bit in its byte
    b       felyne_mark_had_resume
