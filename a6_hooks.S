.syntax unified
.cpu cortex-m3
.thumb
.section .text.wrap,"ax",%progbits
.global wrap
.thumb_func
wrap:
    // Instead of the 3 calls at 35F0..35FB. No persistent state.
    // r6 is unused by 4160 and 10940. Both restore routines preserve it.
    push {r6,lr}
    movs r6,#0
    ldr r3,=0x08004215
    blx r3
    ldr r3,=0x080040c5
    blx r3
    ldr r3,=0x08007c39
    blx r3
    cbz r6,done
    mov r0,r6
    bl release_usb
done:
    pop {r6,lr}
    ldr r3,=0x080035fd
    bx r3
    .ltorg
.section .text.deep,"ax",%progbits
.thumb_func
deep:
    str r3,[r4,#16]
    push {r4,lr}
    bl wait_usb
    mov r6,r0
    pop {r4,pc}
