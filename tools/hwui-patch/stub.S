    .text
    .globl _start
_start:
    cbnz x0, back
    stp x29, x30, [sp, #-0xd0]!
    mov x29, sp
    stp x1, x2, [sp, #0x10]
    stp x3, x4, [sp, #0x20]
    stp x5, x6, [sp, #0x30]
    str x7, [sp, #0x40]
    stp q0, q1, [sp, #0x50]
    stp q2, q3, [sp, #0x70]
    stp q4, q5, [sp, #0x90]
    stp q6, q7, [sp, #0xb0]
    bl creator
    bl tlsthunk
    ldr x0, [x0]
    ldp q6, q7, [sp, #0xb0]
    ldp q4, q5, [sp, #0x90]
    ldp q2, q3, [sp, #0x70]
    ldp q0, q1, [sp, #0x50]
    ldr x7, [sp, #0x40]
    ldp x5, x6, [sp, #0x30]
    ldp x3, x4, [sp, #0x20]
    ldp x1, x2, [sp, #0x10]
    ldp x29, x30, [sp], #0xd0
    cbz x0, out
back:
    stp d15, d14, [sp, #-0xa0]!
    b cont
out:
    ret
