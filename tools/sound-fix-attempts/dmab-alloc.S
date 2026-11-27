    .text
    .globl _start
_start:
    bti c
    sub sp, sp, #0x40
    mov w10, w3
    str x2, [sp, #0x0]
    str xzr, [sp, #0x8]
    mov w9, #1
    str w9, [sp, #0x10]
    str wzr, [sp, #0x14]
    str wzr, [sp, #0x18]
    mov w0, w10
    mov w1, #0x4900
    movk w1, #0xc020, lsl #16
    mov x2, sp
    mov x8, #29
    svc #0
    tbnz w0, #31, fail
    ldr w11, [sp, #0x18]
    str w11, [sp, #0x20]
    str wzr, [sp, #0x24]
    mov w0, w10
    mov w1, #0x4904
    movk w1, #0xc008, lsl #16
    add x2, sp, #0x20
    mov x8, #29
    svc #0
    tbnz w0, #31, fail_free
    ldr w12, [sp, #0x24]
    str w11, [sp, #0x28]
    mov w0, w10
    mov w1, #0x4901
    movk w1, #0xc004, lsl #16
    add x2, sp, #0x28
    mov x8, #29
    svc #0
    mov w0, w10
    mov x8, #57
    svc #0
    mov w0, w12
    add sp, sp, #0x40
    ret
fail_free:
    mov w13, w0
    str w11, [sp, #0x28]
    mov w0, w10
    mov w1, #0x4901
    movk w1, #0xc004, lsl #16
    add x2, sp, #0x28
    mov x8, #29
    svc #0
    mov w0, w13
fail:
    mov w13, w0
    mov w0, w10
    mov x8, #57
    svc #0
    mov w0, w13
    add sp, sp, #0x40
    ret
