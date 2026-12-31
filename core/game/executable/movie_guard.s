@ Movie packet buffer guard: hook stub at 0x968318 (game/executable/movie_guard.py; B1023).
@ Replaces `ldr r0, [r4, #0x58]` in movie_audio_step (0x9682A4; r4 = decoder, r5 = pending video pictures;
@ r1-r3, ip, lr free; r4-r11 preserved).

    .arch armv6k
    .arm
    .section .text.movie_guard_stubs, "ax", %progbits
    .global movie_backlog_hook

movie_backlog_hook:
    mov     r0, r4
    mov     r1, r5
    b       movie_backlog
