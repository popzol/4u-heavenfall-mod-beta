@ The hooks of the gear on its way to other consoles (core/equipment/new_gear/felyne_wire.c and ../exclusives/online.c).
@
@ felyne_wire_out     FUN_00bb4a44(net, buffer, size, dest, flags, channel), the transport's send: the `b` in the place
@                     of its first instruction (the push below). Hands its six arguments (the last two are on the
@                     stack) to exclusives_online_send, which says whether the message has left from there; if not, goes
@                     on with every register as it came. felyne_wire_plain is the function without the hook.
@ felyne_wire_in      FUN_002497d4(session, station, buffer, size), the session's receiver, where every message of the
@                     hall it takes meets again: the `bl` in the place of `ldrb r0, [r4, #3]` (the message's kind, r4
@                     the buffer). Keeps every register but r0, which it loads as the game does; the flags are set
@                     anew after (`cmp r0, #0x14`) and lr is saved by the function.
@ exclusives_online_file_line
@                     FUN_00242960(session, type, message) as the game has it: a `b` to exclusives_online_chat is in
@                     the place of its first instruction (the push below).
@
@ Build: tools/build/build_code_space.py (devkitARM), which places and links it.

    .syntax unified
    .arch   armv6k
    .arm
    .global _start, felyne_wire_out, felyne_wire_plain, felyne_wire_in, exclusives_online_file_line

    .equ    SAVED, 6 * 4                @ the registers the hooks keep

_start:
felyne_wire_out:
    push    {r0, r1, r2, r3, ip, lr}
    ldr     ip, [sp, #SAVED]            @ the flags
    ldr     lr, [sp, #SAVED + 4]        @ and the channel
    push    {ip, lr}
    bl      exclusives_online_send
    add     sp, sp, #8
    cmp     r0, #0
    pop     {r0, r1, r2, r3, ip, lr}
    bxne    lr
felyne_wire_plain:
    push    {r0-r8, sb, sl, fp, lr}     @ the instruction the hook replaced
    b       net_send_on

felyne_wire_in:
    push    {r0, r1, r2, r3, ip, lr}
    mov     r0, r4
    bl      exclusives_online_receive
    pop     {r0, r1, r2, r3, ip, lr}
    ldrb    r0, [r4, #3]                @ the instruction the hook replaced
    bx      lr

exclusives_online_file_line:
    push    {r4, r5, r6, lr}            @ the instruction the hook replaced
    b       chat_line_on
