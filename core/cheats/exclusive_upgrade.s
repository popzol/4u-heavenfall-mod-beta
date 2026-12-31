@ Beta's stock Upgrade list. Same site and registers as nw_upgrade in new_weapons.s.
@ r1 = version's bound, r2 = id, r3 = tree, r4 = type. Return the empty record
@ at the start of the tree for a locked parent. No reads of the player's box.
    .arch armv6k
    .arm
    .text
    .global _start
_start:
    cmp     r2, r1
    bhs     upgrade_lookup_done
    ldr     r0, =mod_options_state
    ldrb    r0, [r0, #124]      @ mod_options.value_offset(69)
    cmp     r0, #0
    bne     normal
    ldr     r12, =exclusive_tree_ids
    orr     r0, r4, r2, lsl #8
next:
    ldrh    r1, [r12], #2
    cmp     r1, r0
    beq     upgrade_lookup_done
    cmp     r1, #0
    bne     next
normal:
    add     r0, r2, r2, lsl #1
    add     r3, r3, r0, lsl #3
    b       upgrade_lookup_done
    .ltorg
