    .text
    .globl _start
_start:
    bti c
    mov x0, #-100
    adr x1, path
    mov x2, #0x80000
    mov x8, #56
    svc #0
    ret
path:
    .asciz "/dev/ion"
