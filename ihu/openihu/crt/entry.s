@ OpenIHU SDK - ARM-mode process entry point.
@ The CE7 kernel starts a process's main thread in ARM state at the PE entry
@ address, so the entry must be ARM code (every MSVC-built CE binary has an
@ even, ARM-mode entry). clang's Windows target only assembles Thumb, so the
@ ARM instructions are emitted as words. The stub calls our Thumb C entry.
    .syntax unified
    .text
    .globl ihu_arm_entry
    .p2align 2
ihu_arm_entry:
    .word 0xE92D4010        @ push {r4, lr}
    @ palmsnipe 2026-12-27: realign the initial CE stack before entering C.
    .word 0xE1A0400D        @ mov r4, sp
    .word 0xE3CDD007        @ bic sp, sp, #7
    .word 0xE59FC00C        @ ldr r12, [pc, #12]
    .word 0xE38CC001        @ orr r12, r12, #1
    .word 0xE12FFF3C        @ blx r12
    .word 0xE1A0D004        @ mov sp, r4
    .word 0xE8BD8010        @ pop {r4, pc}
    .word WinMainCRTStartup
