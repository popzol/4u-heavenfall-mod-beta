    .syntax unified
    .arch armv6k
    .arm
    .section .text.entry, "ax", %progbits
    .global _start, local_slot_r5, local_slot_r8, local_cat_cell
    .global local_hunter_set, local_palico_set

@ Each site completes the box address with add #0x3e. Preserve the other
@ inputs to the following call, including r1 (save data) on the grid.
    .macro slot number
    .global local_slot_r\number
local_slot_r\number:
    push    {r0-r12, lr}
    mov     r4, #(\number * 4)
    b       1f
    .endm
_start:
    slot    0
    slot    1
    slot    4
    slot    5
    slot    6
    slot    7
    slot    8
    slot    9
    slot    11
@ The part and detail panes jump on the bounds comparison before the add.
1:  mrs     r5, cpsr
    ldr     r0, [sp, r4]
    add     r0, r0, #0x3e
    bl      local_hunter_piece
    str     r0, [sp, r4]
    msr     cpsr_f, r5
    pop     {r0-r12, pc}

@ ldrh r0, [r6, #2], before cmp r0, #0. r6 must advance through all 100.
local_cat_cell:
    push    {r0-r3, ip, lr}
    mov     r0, r6
    bl      local_cat_id
    str     r0, [sp]
    pop     {r0-r3, ip, pc}

@ sets_equip_game: mov r4, r2. r2 still supplies the first index.
local_hunter_set:
    push    {r0-r3, ip, lr}
    mov     r0, r2
    mov     r1, #0
    bl      local_set
    mov     r4, r0
    str     r0, [sp, #8]
    pop     {r0-r3, ip, pc}

@ palico_set_use_step: str r0, [r4, #0x48]. Test the actual set for an
@ empty row, then activate the request using the ordinary confirmation.
local_palico_set:
    push    {r0-r3, ip, lr}
    mov     r1, #1
    bl      local_set
    str     r0, [r4, #0x48]
    pop     {r0-r3, ip, pc}

@ A on either half of a manual swap. The grid cursor is live in r4.
    .global local_hunter_move, local_palico_move
local_hunter_move:
    mov     r3, #0
    b       1f
local_palico_move:
    mov     r3, #1
1:  mov     r2, r4
    push    {r4, lr}
    bl      local_move
    pop     {r4, pc}

@ Local draw records, after the layered set lookup or on Palico draw entry.
    .macro preview name, reg, mode
    .global \name
\name:
    push    {r0-r3, ip, lr}
    mov     r1, #\mode
    bl      local_set
    mov     \reg, r0
    pop     {r0-r3, ip, pc}
    .endm
    preview local_hunter_preview, r6, 2
    preview local_cat_status, r4, 3
    preview local_cat_preview, r5, 3

    .global local_title, local_box_sale, local_shop_sale
local_title:
    mov     r3, r9
    push    {r4, lr}
    bl      local_title_copy
    pop     {r4, pc}

@ Preserve the quantity/id unless the selected ticket is protected.
local_box_sale:
    push    {r0-r3, ip, lr}
    add     r0, r0, r1
    ldrh    r1, [r0, #-2]
    ldrsh   r0, [r0]
    b       1f
local_shop_sale:
    push    {r0-r3, ip, lr}
    ldrh    r0, [r0, #0x54]
    mov     r1, r0
1:  bl      local_sell
    str     r0, [sp]
    pop     {r0-r3, ip, pc}
