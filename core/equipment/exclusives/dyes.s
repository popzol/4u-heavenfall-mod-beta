@ The hook of the default dyes into dyes.c for a hunter's model.
@
@   ex_dye_worn     in place of the `bl FUN_002f869c` at 0xB08A20 (FUN_00b08644, a part put on a hunter) and 0xB0AA78
@                   (FUN_00b0a978, a part's colour): r0 the colour's place, r1 the manager, r2 the piece, r5 the hunter,
@                   whose looks (+ 0xE30) hold his gender at + 0x34. Goes on to exclusive_dye_worn, which returns to the
@                   site.
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch armv6k
    .arm
    .text

    .global ex_dye_worn
    .type ex_dye_worn, %function
ex_dye_worn:
    ldr     r3, [r5, #0xe30]
    ldrb    r3, [r3, #0x34]
    b       exclusive_dye_worn
