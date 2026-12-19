.text
.global reduce
.type reduce,@function
reduce:
    push %rbp
    mov %rsp,%rbp
    xor %eax,%eax
    test %rsi,%rsi
    jz 2f
1:  mov -4(%rdi,%rsi,4),%edx
    lea (%rax,%rdx,2),%rax
    dec %rsi
    jnz 1b
2:  call 3f
    leave
    ret
3:  add $3,%rax
    ret
.section .note.GNU-stack,"",@progbits
