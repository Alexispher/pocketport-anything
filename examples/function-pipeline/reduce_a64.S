.text
.global reduce
.type reduce,%function
reduce:
    stp x29,x30,[sp,#-16]!
    mov x29,sp
    mov x2,x0
    mov x0,#0
    cbz x1,2f
1:  ldr w3,[x2],#4
    add x0,x0,x3,lsl #1
    subs x1,x1,#1
    b.ne 1b
2:  bl 3f
    ldp x29,x30,[sp],#16
    ret
3:  add x0,x0,#3
    ret
.section .note.GNU-stack,"",%progbits
