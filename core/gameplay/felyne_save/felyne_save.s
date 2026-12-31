@ The hooks of the Felyne gear in the save file into felyne_save.c (core/gameplay/felyne_save/felyne_save.py).
@
@   _start                  a call in place of the `bl FUN_002abcac` (the file's checksum) at 0x2ABEC4 in FUN_002abe04,
@                           the save, which holds the file's buffer ready. In: r0-r3 the checksum's arguments (r1 the
@                           buffer). Edits the buffer and goes to the checksum with them.
@   felyne_save_early       the same edit in place of `mov r3, #1` at 0x2ABEB4 (r4 the buffer), before the split of
@                           Heavenfall Beta's sidecars at 0x2ABEB8.
@   felyne_save_load        a call in place of the spare `nop` at 0x5DD6F0 in FUN_005dd674, after the slot's buffer was
@                           copied over the save data. Keeps every register and the flags.
@   felyne_save_preview     a call in place of the `bl FUN_0010ed68` at 0xBE0204 in FUN_00bdfba0, which builds the
@                           save-select screen's hunters and Felynes: it copies the slot's main Felyne record (r1) into
@                           the actor's (r0). Makes that copy, then puts his pieces back on in it. Keeps every register
@                           and the flags.
@
@ Each site's sp is 8-aligned, and each stub keeps it so for the C.
@
@ felyne_save_pieces: struct felyne_save_pieces of felyne_save.c, filled in by felyne_save.py.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch armv6k
    .arm
    .section .text.entry, "ax", %progbits
    .global _start
    .global felyne_save_early
    .global felyne_save_load
    .global felyne_save_preview

    .equ DATA, 8                    @ the save data in the file's buffer

_start:
    push    {r0-r3, r12, lr}
    add     r0, r1, #DATA
    bl      felyne_save_store
    pop     {r0-r3, r12, lr}
    b       file_checksum           @ the game's call, with the game's arguments

felyne_save_early:
    push    {r0-r3, r12, lr}
    add     r0, r4, #DATA
    bl      felyne_save_store
    pop     {r0-r3, r12, lr}
    mov     r3, #1                  @ the replaced instruction
    bx      lr

felyne_save_load:
    push    {r0-r3, r12, lr}
    mrs     r0, cpsr
    push    {r0, r1}
    bl      felyne_save_put_back
    pop     {r0, r1}
    msr     cpsr_f, r0
    pop     {r0-r3, r12, pc}

felyne_save_preview:
    push    {r0-r3, r12, lr}
    mrs     r3, cpsr
    push    {r3, r4}
    bl      mem_copy                @ the game's call, with the game's arguments (r0-r2 are still its own)
    ldr     r0, [sp, #8]            @ the actor's record
    ldr     r1, [sp, #12]           @ the slot's
    bl      felyne_save_show
    @ Beta can hide a restored piece on this actor before Layered Gear reads it.
    ldr     r3, felyne_preview_filter
    cmp     r3, #0
    ldrne   r0, [sp, #8]
    movne   r1, r9                  @ slot being drawn
    blxne   r3
    pop     {r3, r4}
    msr     cpsr_f, r3
    pop     {r0-r3, r12, pc}

    .global felyne_preview_filter
felyne_preview_filter:
    .word   0

    .section .rodata, "a", %progbits
    .balign 4
    .global felyne_save_pieces
felyne_save_pieces:
    .space  28
