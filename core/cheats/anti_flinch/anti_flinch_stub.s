@ JamoMH's super armor icon site. Replay the original word and filter only the returned timer.
    .arch armv6k
    .arm
    .fpu vfp
    .global anti_flinch_icon
anti_flinch_icon:
    .inst   0xED900A6D
    push    {r0-r5, r12, lr}
    mrs     r4, cpsr
    mov     r5, sp
    bic     sp, sp, #7
    vmov    r1, s0
    bl      anti_flinch_visible
    vmov    s0, r0
    mov     sp, r5
    msr     cpsr_f, r4
    pop     {r0-r5, r12, lr}
    b       anti_flinch_resume
