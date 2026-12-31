0x00864a40: 6a44                   add r2, sp, r2
0x00864a42: 0121                   movs r1, #1
0x00864a44: 6844                   add r0, sp, r0
0x00864a46: fef75bfe               bl #0x863700
0x00864a4a: aba8                   add r0, sp, #0x2ac
0x00864a4c: fef748fe               bl #0x8636e0
0x00864a50: 40f60473               movw r3, #0xf04
0x00864a54: 41f27c12               movw r2, #0x117c
0x00864a58: 6b44                   add r3, sp, r3
0x00864a5a: 6a44                   add r2, sp, r2
0x00864a5c: 0121                   movs r1, #1
0x00864a5e: fef74ffe               bl #0x863700
0x00864a62: 41f27c12               movw r2, #0x117c
0x00864a66: 40f61420               movw r0, #0xa14
0x00864a6a: 6a44                   add r2, sp, r2
0x00864a6c: aba9                   add r1, sp, #0x2ac
0x00864a6e: 6844                   add r0, sp, r0
0x00864a70: fef74afe               bl #0x863708
0x00864a74: 0026                   movs r6, #0
0x00864a76: 05ad                   add r5, sp, #0x14
0x00864a78: 0daf                   add r7, sp, #0x34
0x00864a7a: 05ac                   add r4, sp, #0x14
0x00864a7c: 2ee0                   b #0x864adc
0x00864a7e: 761c                   adds r6, r6, #1
0x00864a80: 40f29c70               movw r0, #0x79c
0x00864a84: 3246                   mov r2, r6
0x00864a86: 0121                   movs r1, #1
0x00864a88: 6844                   add r0, sp, r0
0x00864a8a: fef735fe               bl #0x8636f8
0x00864a8e: 0d99                   ldr r1, [sp, #0x34]
0x00864a90: 0160                   str r1, [r0]
0x00864a92: 40f29c70               movw r0, #0x79c
0x00864a96: 3246                   mov r2, r6
0x00864a98: 0221                   movs r1, #2
0x00864a9a: 6844                   add r0, sp, r0
0x00864a9c: fef72cfe               bl #0x8636f8
0x00864aa0: 7968                   ldr r1, [r7, #4]
0x00864aa2: 0160                   str r1, [r0]
0x00864aa4: 40f29c70               movw r0, #0x79c
0x00864aa8: 3246                   mov r2, r6
0x00864aaa: 0321                   movs r1, #3
0x00864aac: 6844                   add r0, sp, r0
0x00864aae: fef723fe               bl #0x8636f8
0x00864ab2: b968                   ldr r1, [r7, #8]
0x00864ab4: 0160                   str r1, [r0]
0x00864ab6: 40f29c70               movw r0, #0x79c
0x00864aba: 3246                   mov r2, r6
0x00864abc: 0421                   movs r1, #4
0x00864abe: 6844                   add r0, sp, r0
0x00864ac0: fef71afe               bl #0x8636f8
0x00864ac4: f968                   ldr r1, [r7, #0xc]
0x00864ac6: 0160                   str r1, [r0]
0x00864ac8: 40f29c70               movw r0, #0x79c
0x00864acc: 3246                   mov r2, r6
0x00864ace: 0521                   movs r1, #5
0x00864ad0: 6844                   add r0, sp, r0
0x00864ad2: fef711fe               bl #0x8636f8
0x00864ad6: 3969                   ldr r1, [r7, #0x10]
0x00864ad8: 0160                   str r1, [r0]
0x00864ada: 2d1d                   adds r5, r5, #4
0x00864adc: 4e45                   cmp r6, sb
0x00864ade: 11da                   bge #0x864b04
0x00864ae0: 0020                   movs r0, #0
0x00864ae2: 0590                   str r0, [sp, #0x14]
0x00864ae4: 6060                   str r0, [r4, #4]
0x00864ae6: a060                   str r0, [r4, #8]
0x00864ae8: e060                   str r0, [r4, #0xc]
0x00864aea: 2061                   str r0, [r4, #0x10]
0x00864aec: 85ed009a               vstr s18, [r5]
0x00864af0: 40f61420               movw r0, #0xa14
0x00864af4: 0daa                   add r2, sp, #0x34
0x00864af6: 05a9                   add r1, sp, #0x14
0x00864af8: 6844                   add r0, sp, r0
0x00864afa: fef709fe               bl #0x863710
0x00864afe: 0028                   cmp r0, #0
0x00864b00: bdd1                   bne #0x864a7e
0x00864b02: a8e0                   b #0x864c56
0x00864b04: 0da8                   add r0, sp, #0x34
0x00864b06: fef7ebfd               bl #0x8636e0
0x00864b0a: 40f29c72               movw r2, #0x79c
0x00864b0e: 40f68c41               movw r1, #0xc8c
0x00864b12: 6a44                   add r2, sp, r2
0x00864b14: 6944                   add r1, sp, r1
0x00864b16: fef7f7fd               bl #0x863708
0x00864b1a: ffa8                   add r0, sp, #0x3fc
0x00864b1c: 40f29c71               movw r1, #0x79c
0x00864b20: ff30                   adds r0, #0xff
0x00864b22: 0daa                   add r2, sp, #0x34
0x00864b24: 6944                   add r1, sp, r1
0x00864b26: 2930                   adds r0, #0x29
0x00864b28: fef7eefd               bl #0x863708
0x00864b2c: ffa8                   add r0, sp, #0x3fc
0x00864b2e: ff30                   adds r0, #0xff
0x00864b30: 0122                   movs r2, #1
0x00864b32: 0121                   movs r1, #1
0x00864b34: 2930                   adds r0, #0x29
0x00864b36: fef7dffd               bl #0x8636f8
0x00864b3a: 90ed000a               vldr s0, [r0]
0x00864b3e: ebf7f1fd               bl #0x850724
0x00864b42: ffa8                   add r0, sp, #0x3fc
0x00864b44: ff30                   adds r0, #0xff
0x00864b46: 88ed0d0a               vstr s0, [r8, #0x34]
0x00864b4a: 0222                   movs r2, #2
0x00864b4c: 0221                   movs r1, #2
0x00864b4e: 2930                   adds r0, #0x29
0x00864b50: fef7d2fd               bl #0x8636f8
0x00864b54: 90ed000a               vldr s0, [r0]
0x00864b58: ebf7e4fd               bl #0x850724
0x00864b5c: ffa8                   add r0, sp, #0x3fc
0x00864b5e: ff30                   adds r0, #0xff
0x00864b60: 88ed0e0a               vstr s0, [r8, #0x38]
0x00864b64: 0122                   movs r2, #1
0x00864b66: 0121                   movs r1, #1
0x00864b68: 2930                   adds r0, #0x29
0x00864b6a: fef7c5fd               bl #0x8636f8
0x00864b6e: 0546                   mov r5, r0
0x00864b70: ffa8                   add r0, sp, #0x3fc
0x00864b72: ff30                   adds r0, #0xff
0x00864b74: 0222                   movs r2, #2
0x00864b76: 0221                   movs r1, #2
0x00864b78: 2930                   adds r0, #0x29
0x00864b7a: fef7bdfd               bl #0x8636f8
0x00864b7e: 95ed000a               vldr s0, [r5]
0x00864b82: d0ed000a               vldr s1, [r0]
0x00864b86: 30ee200a               vadd.f32 s0, s0, s1
0x00864b8a: ebf7cbfd               bl #0x850724
0x00864b8e: ffa8                   add r0, sp, #0x3fc
0x00864b90: ff30                   adds r0, #0xff
0x00864b92: 88ed0c0a               vstr s0, [r8, #0x30]
0x00864b96: 0322                   movs r2, #3
0x00864b98: 0321                   movs r1, #3
0x00864b9a: 2930                   adds r0, #0x29
0x00864b9c: fef7acfd               bl #0x8636f8
0x00864ba0: 90ed000a               vldr s0, [r0]
0x00864ba4: ebf7befd               bl #0x850724
0x00864ba8: ffa8                   add r0, sp, #0x3fc
0x00864baa: ff30                   adds r0, #0xff
0x00864bac: 88ed0f0a               vstr s0, [r8, #0x3c]
0x00864bb0: 0422                   movs r2, #4
0x00864bb2: 0421                   movs r1, #4
0x00864bb4: 2930                   adds r0, #0x29
0x00864bb6: fef79ffd               bl #0x8636f8
0x00864bba: 90ed000a               vldr s0, [r0]
0x00864bbe: ebf7b1fd               bl #0x850724
0x00864bc2: b9f1050f               cmp.w sb, #5
0x00864bc6: 88ed100a               vstr s0, [r8, #0x40]
0x00864bca: 0dd1                   bne #0x864be8
0x00864bcc: ffa8                   add r0, sp, #0x3fc
0x00864bce: ff30                   adds r0, #0xff
0x00864bd0: 0522                   movs r2, #5
0x00864bd2: 0521                   movs r1, #5
0x00864bd4: 2930                   adds r0, #0x29
0x00864bd6: fef78ffd               bl #0x8636f8
0x00864bda: 90ed000a               vldr s0, [r0]
0x00864bde: ebf7a1fd               bl #0x850724
0x00864be2: 88ed110a               vstr s0, [r8, #0x44]
0x00864be6: 01e0                   b #0x864bec
0x00864be8: 88ed118a               vstr s16, [r8, #0x44]
0x00864bec: bbf1000f               cmp.w fp, #0
0x00864bf0: 18bf                   it ne
0x00864bf2: 9fed208a               vldrne s16, [pc, #0x80]
0x00864bf6: f0ee480a               vmov.f32 s1, s16
0x00864bfa: 98ed0c0a               vldr s0, [r8, #0x30]
0x00864bfe: ebf7bdfd               bl #0x85077c
0x00864c02: 88ed0c0a               vstr s0, [r8, #0x30]
0x00864c06: f0ee480a               vmov.f32 s1, s16
0x00864c0a: 98ed0d0a               vldr s0, [r8, #0x34]
0x00864c0e: ebf7b5fd               bl #0x85077c
0x00864c12: 88ed0d0a               vstr s0, [r8, #0x34]
0x00864c16: f0ee480a               vmov.f32 s1, s16
0x00864c1a: 98ed0e0a               vldr s0, [r8, #0x38]
0x00864c1e: ebf7adfd               bl #0x85077c
0x00864c22: 88ed0e0a               vstr s0, [r8, #0x38]
0x00864c26: f0ee480a               vmov.f32 s1, s16
0x00864c2a: 98ed0f0a               vldr s0, [r8, #0x3c]
0x00864c2e: ebf7a5fd               bl #0x85077c
0x00864c32: 88ed0f0a               vstr s0, [r8, #0x3c]
0x00864c36: f0ee480a               vmov.f32 s1, s16
0x00864c3a: 98ed100a               vldr s0, [r8, #0x40]
0x00864c3e: ebf79dfd               bl #0x85077c
0x00864c42: 88ed100a               vstr s0, [r8, #0x40]
0x00864c46: f0ee480a               vmov.f32 s1, s16
0x00864c4a: 98ed110a               vldr s0, [r8, #0x44]
0x00864c4e: ebf795fd               bl #0x85077c
0x00864c52: 88ed110a               vstr s0, [r8, #0x44]
0x00864c56: 0df5e050               add.w r0, sp, #0x1c00
0x00864c5a: 4146                   mov r1, r8
0x00864c5c: d0f8ac00               ldr.w r0, [r0, #0xac]
0x00864c60: fef75afd               bl #0x863718
0x00864c64: 22b0                   add sp, #0x88
0x00864c66: 0df5e05d               add.w sp, sp, #0x1c00
0x00864c6a: bdec088b               vpop {d8, d9, d10, d11}
0x00864c6e: 03b0                   add sp, #0xc
0x00864c70: bde8f08f               pop.w {r4, r5, r6, r7, r8, sb, sl, fp, pc}
0x00864c74: 0000                   movs r0, r0
0x00864c76: c843                   mvns r0, r1
0x00864c78: 0000                   movs r0, r0
0x00864c7a: f03f                   subs r7, #0xf0
0x00864c7c: 476c                   ldr r7, [r0, #0x44]
0x00864c7e: 5065                   str r0, [r2, #0x54]
0x00864c80: 446f                   ldr r4, [r0, #0x74]
0x00864c82: 7073                   strb r0, [r6, #0xd]
0x00864c84: 3a3a                   subs r2, #0x3a
0x00864c86: 4765                   str r7, [r0, #0x54]
0x00864c88: 7444                   add r4, lr
0x00864c8a: 6f70                   strb r7, [r5, #1]
0x00864c8c: 7320                   movs r0, #0x73
0x00864c8e: 6361                   str r3, [r4, #0x14]
0x00864c90: 6c6c                   ldr r4, [r5, #0x44]
0x00864c92: 2074                   strb r0, [r4, #0x10]
0x00864c94: 6f20                   movs r0, #0x6f
0x00864c96: 476c                   ldr r7, [r0, #0x44]
0x00864c98: 5065                   str r0, [r2, #0x54]
0x00864c9a: 436f                   ldr r3, [r0, #0x74]
0x00864c9c: 6d70                   strb r5, [r5, #1]
0x00864c9e: 7574                   strb r5, [r6, #0x11]
0x00864ca0: 655a                   ldrh r5, [r4, r1]
0x00864ca2: 5248                   ldr r0, [pc, #0x148]
0x00864ca4: 4966                   str r1, [r1, #0x64]
0x00864ca6: 3a3a                   subs r2, #0x3a
0x00864ca8: 436f                   ldr r3, [r0, #0x74]
0x00864caa: 6d70                   strb r5, [r5, #1]
0x00864cac: 7574                   strb r5, [r6, #0x11]
0x00864cae: 6520                   movs r0, #0x65
0x00864cb0: 6661                   str r6, [r4, #0x14]
0x00864cb2: 696c                   ldr r1, [r5, #0x44]
0x00864cb4: 6564                   str r5, [r4, #0x44]
0x00864cb6: 2077                   strb r0, [r4, #0x1c]
0x00864cb8: 6974                   strb r1, [r5, #0x11]
0x00864cba: 6820                   movs r0, #0x68
0x00864cbc: 2564                   str r5, [r4, #0x40]
0x00864cbe: 2066                   str r0, [r4, #0x60]
0x00864cc0: 6f72                   strb r7, [r5, #9]
0x00864cc2: 2025                   movs r5, #0x20
0x00864cc4: 640a                   lsrs r4, r4, #9
0x00864cc6: 0000                   movs r0, r0
0x00864cc8: 10b5                   push {r4, lr}
0x00864cca: 0c46                   mov r4, r1
0x00864ccc: a3f7b0f9               bl #0x808030
0x00864cd0: 2146                   mov r1, r4
0x00864cd2: bde81040               pop.w {r4, lr}
0x00864cd6: a3f745ba               b.w #0x808164
0x00864cda: 0000                   movs r0, r0
0x00864cdc: 00bf                   nop 
0x00864cde: 00bf                   nop 
0x00864ce0: 10b5                   push {r4, lr}
0x00864ce2: 0446                   mov r4, r0
0x00864ce4: 0121                   movs r1, #1
0x00864ce6: fff7efff               bl #0x864cc8
0x00864cea: 94f82c08               ldrb.w r0, [r4, #0x82c]
0x00864cee: 30b1                   cbz r0, #0x864cfe
0x00864cf0: 2068                   ldr r0, [r4]
0x00864cf2: 0ff25401               addw r1, pc, #0x54
0x00864cf6: 0368                   ldr r3, [r0]
0x00864cf8: 9b68                   ldr r3, [r3, #8]
0x00864cfa: 2f22                   movs r2, #0x2f
0x00864cfc: 9847                   blx r3
0x00864cfe: 0120                   movs r0, #1
0x00864d00: 84f82c08               strb.w r0, [r4, #0x82c]
0x00864d04: 10bd                   pop {r4, pc}
0x00864d06: 0000                   movs r0, r0
0x00864d08: 00bf                   nop 
0x00864d0a: 00bf                   nop 
0x00864d0c: 38b5                   push {r3, r4, r5, lr}
0x00864d0e: 0446                   mov r4, r0
0x00864d10: 04f62805               addw r5, r4, #0x828
0x00864d14: 2879                   ldrb r0, [r5, #4]
0x00864d16: 30b9                   cbnz r0, #0x864d26
0x00864d18: 2068                   ldr r0, [r4]
0x00864d1a: 0ff22c01               addw r1, pc, #0x2c
0x00864d1e: 0368                   ldr r3, [r0]
0x00864d20: 9b68                   ldr r3, [r3, #8]
0x00864d22: 3c22                   movs r2, #0x3c
0x00864d24: 9847                   blx r3
0x00864d26: 0020                   movs r0, #0
0x00864d28: 2871                   strb r0, [r5, #4]
0x00864d2a: 04f58561               add.w r1, r4, #0x428
0x00864d2e: 2068                   ldr r0, [r4]
0x00864d30: 0368                   ldr r3, [r0]
0x00864d32: 2a68                   ldr r2, [r5]
0x00864d34: 1b69                   ldr r3, [r3, #0x10]
0x00864d36: 92b2                   uxth r2, r2
0x00864d38: 9847                   blx r3
0x00864d3a: 0020                   movs r0, #0
0x00864d3c: 2860                   str r0, [r5]
0x00864d3e: 0021                   movs r1, #0
0x00864d40: 2046                   mov r0, r4
0x00864d42: bde83440               pop.w {r2, r4, r5, lr}
0x00864d46: bfe7                   b #0x864cc8
0x00864d48: 7061                   str r0, [r6, #0x14]
0x00864d4a: 7463                   str r4, [r6, #0x34]
0x00864d4c: 685f                   ldrsh r0, [r5, r5]
0x00864d4e: 7270                   strb r2, [r6, #1]
0x00864d50: 635f                   ldrsh r3, [r4, r5]
0x00864d52: 656e                   ldr r5, [r4, #0x64]
0x00864d54: 6769                   ldr r7, [r4, #0x14]
0x00864d56: 6e65                   str r6, [r5, #0x54]
0x00864d58: 2e63                   str r6, [r5, #0x30]
0x00864d5a: 7070                   strb r0, [r6, #1]
0x00864d5c: 0000                   movs r0, r0
0x00864d5e: 0000                   movs r0, r0
0x00864d60: dff800f0               ldr.w pc, [pc, #0]
0x00864d64: 5d0c                   lsrs r5, r3, #0x11
0x00864d66: 0200                   movs r2, r0
0x00864d68: dff800f0               ldr.w pc, [pc, #0]
0x00864d6c: d90b                   lsrs r1, r3, #0xf
0x00864d6e: 0200                   movs r2, r0
0x00864d70: dff800f0               ldr.w pc, [pc, #0]
0x00864d74: 1f0b                   lsrs r7, r3, #0xc
0x00864d76: 0200                   movs r2, r0
0x00864d78: 38b5                   push {r3, r4, r5, lr}
0x00864d7a: 0446                   mov r4, r0
0x00864d7c: 0020                   movs r0, #0
0x00864d7e: 022c                   cmp r4, #2
0x00864d80: 0090                   str r0, [sp]
0x00864d82: 24da                   bge #0x864dce
0x00864d84: 614d                   ldr r5, [pc, #0x184]
0x00864d86: 286c                   ldr r0, [r5, #0x40]
0x00864d88: 4008                   lsrs r0, r0, #1
0x00864d8a: 4000                   lsls r0, r0, #1
0x00864d8c: 2864                   str r0, [r5, #0x40]
0x00864d8e: fff7e7ff               bl #0x864d60
0x00864d92: a86c                   ldr r0, [r5, #0x48]
0x00864d94: 40f00100               orr r0, r0, #1
0x00864d98: a864                   str r0, [r5, #0x48]
0x00864d9a: 286c                   ldr r0, [r5, #0x40]
0x00864d9c: 20f48000               bic r0, r0, #0x400000
0x00864da0: 2864                   str r0, [r5, #0x40]
0x00864da2: 286c                   ldr r0, [r5, #0x40]
0x00864da4: 0090                   str r0, [sp]
0x00864da6: 0098                   ldr r0, [sp]
0x00864da8: 20f00070               bic r0, r0, #0x2000000
0x00864dac: 0090                   str r0, [sp]
0x00864dae: 0098                   ldr r0, [sp]
0x00864db0: 40ea4460               orr.w r0, r0, r4, lsl #25
0x00864db4: 0090                   str r0, [sp]
0x00864db6: 0098                   ldr r0, [sp]
0x00864db8: 2864                   str r0, [r5, #0x40]
0x00864dba: 2868                   ldr r0, [r5]
0x00864dbc: 40f00100               orr r0, r0, #1
0x00864dc0: 2860                   str r0, [r5]
0x00864dc2: fff7d1ff               bl #0x864d68
0x00864dc6: 401e                   subs r0, r0, #1
0x00864dc8: 8041                   sbcs r0, r0
0x00864dca: c043                   mvns r0, r0
0x00864dcc: c00f                   lsrs r0, r0, #0x1f
0x00864dce: 32bd                   pop {r1, r4, r5, pc}
0x00864dd0: 2de9f04d               push.w {r4, r5, r6, r7, r8, sl, fp, lr}
0x00864dd4: 0646                   mov r6, r0
0x00864dd6: 0127                   movs r7, #1
0x00864dd8: 002e                   cmp r6, #0
0x00864dda: 82b0                   sub sp, #8
0x00864ddc: 00f09380               beq.w #0x864f06
0x00864de0: fff7c6ff               bl #0x864d70
0x00864de4: dff82481               ldr.w r8, [pc, #0x124]
0x00864de8: 00f57a7a               add.w sl, r0, #0x3e8
0x00864dec: d8f84000               ldr.w r0, [r8, #0x40]
0x00864df0: 40f00400               orr r0, r0, #4
0x00864df4: c8f84000               str.w r0, [r8, #0x40]
0x00864df8: 4ff0000b               mov.w fp, #0
0x00864dfc: d8f85000               ldr.w r0, [r8, #0x50]
0x00864e00: 40f00100               orr r0, r0, #1
0x00864e04: c8f85000               str.w r0, [r8, #0x50]
0x00864e08: d8f84000               ldr.w r0, [r8, #0x40]
0x00864e0c: 40f48000               orr r0, r0, #0x400000
0x00864e10: c8f84000               str.w r0, [r8, #0x40]
0x00864e14: 0a20                   movs r0, #0xa
0x00864e16: 9cf73bf8               bl #0x800e90
0x00864e1a: d8f84000               ldr.w r0, [r8, #0x40]
0x00864e1e: 40f00100               orr r0, r0, #1
0x00864e22: c8f84000               str.w r0, [r8, #0x40]
0x00864e26: a6f70dfb               bl #0x80b444
0x00864e2a: 0446                   mov r4, r0
0x00864e2c: 0d46                   mov r5, r1
0x00864e2e: d8f80000               ldr.w r0, [r8]
0x00864e32: c007                   lsls r0, r0, #0x1f
0x00864e34: 08d4                   bmi #0x864e48
0x00864e36: a6f705fb               bl #0x80b444
0x00864e3a: 001b                   subs r0, r0, r4
0x00864e3c: a941                   sbcs r1, r5
0x00864e3e: 5945                   cmp r1, fp
0x00864e40: 01d8                   bhi #0x864e46
0x00864e42: 5045                   cmp r0, sl
0x00864e44: f3d3                   blo #0x864e2e
0x00864e46: 0027                   movs r7, #0
0x00864e48: cdf800b0               str.w fp, [sp]
0x00864e4c: d8f84000               ldr.w r0, [r8, #0x40]
0x00864e50: 0090                   str r0, [sp]
0x00864e52: 0098                   ldr r0, [sp]
0x00864e54: 40f40040               orr r0, r0, #0x8000
0x00864e58: 0090                   str r0, [sp]
0x00864e5a: 0098                   ldr r0, [sp]
0x00864e5c: 40f04000               orr r0, r0, #0x40
0x00864e60: 0090                   str r0, [sp]
0x00864e62: 0098                   ldr r0, [sp]
0x00864e64: 20f08000               bic r0, r0, #0x80
0x00864e68: 0090                   str r0, [sp]
0x00864e6a: 0098                   ldr r0, [sp]
0x00864e6c: 20f48040               bic r0, r0, #0x4000
0x00864e70: 0090                   str r0, [sp]
0x00864e72: 0098                   ldr r0, [sp]
0x00864e74: c8f84000               str.w r0, [r8, #0x40]
0x00864e78: 77b3                   cbz r7, #0x864ed8
0x00864e7a: d8f80800               ldr.w r0, [r8, #8]
0x00864e7e: 0105                   lsls r1, r0, #0x14
0x00864e80: 090d                   lsrs r1, r1, #0x14
0x00864e82: 3180                   strh r1, [r6]
0x00864e84: 40f25460               movw r0, #0x654
0x00864e88: 10fb01f1               smulbb r1, r0, r1
0x00864e8c: 40f2dc52               movw r2, #0x5dc
0x00864e90: 91fbf2f1               sdiv r1, r1, r2
0x00864e94: b1f5805f               cmp.w r1, #0x1000
0x00864e98: a8bf                   it ge
0x00864e9a: 40f6ff71               movwge r1, #0xfff
0x00864e9e: 3180                   strh r1, [r6]
0x00864ea0: d8f84010               ldr.w r1, [r8, #0x40]
0x00864ea4: 8907                   lsls r1, r1, #0x1e
0x00864ea6: 17d5                   bpl #0x864ed8
0x00864ea8: 0021                   movs r1, #0
0x00864eaa: 194a                   ldr r2, [pc, #0x64]
0x00864eac: 40f6ff73               movw r3, #0xfff
0x00864eb0: 40f2dc55               movw r5, #0x5dc
0x00864eb4: 52f82140               ldr.w r4, [r2, r1, lsl #2]
0x00864eb8: 2405                   lsls r4, r4, #0x14
0x00864eba: 240d                   lsrs r4, r4, #0x14
0x00864ebc: 26f8024f               strh r4, [r6, #2]!
0x00864ec0: 10fb04f4               smulbb r4, r0, r4
0x00864ec4: 94fbf5f4               sdiv r4, r4, r5
0x00864ec8: b4f5805f               cmp.w r4, #0x1000
0x00864ecc: a8bf                   it ge
0x00864ece: 1c46                   movge r4, r3
0x00864ed0: 491c                   adds r1, r1, #1
0x00864ed2: 0929                   cmp r1, #9
0x00864ed4: 3480                   strh r4, [r6]
0x00864ed6: eddb                   blt #0x864eb4
0x00864ed8: 0120                   movs r0, #1
0x00864eda: c8f80000               str.w r0, [r8]
0x00864ede: fff743ff               bl #0x864d68
0x00864ee2: 00b9                   cbnz r0, #0x864ee6
0x00864ee4: 0027                   movs r7, #0
0x00864ee6: d8f84000               ldr.w r0, [r8, #0x40]
0x00864eea: 4008                   lsrs r0, r0, #1
0x00864eec: 4000                   lsls r0, r0, #1
0x00864eee: c8f84000               str.w r0, [r8, #0x40]
0x00864ef2: 6420                   movs r0, #0x64
0x00864ef4: 9bf7ccff               bl #0x800e90
0x00864ef8: d8f85000               ldr.w r0, [r8, #0x50]
0x00864efc: 4008                   lsrs r0, r0, #1
0x00864efe: 4000                   lsls r0, r0, #1
0x00864f00: c8f85000               str.w r0, [r8, #0x50]
0x00864f04: 3846                   mov r0, r7
0x00864f06: bde8f68d               pop.w {r1, r2, r4, r5, r6, r7, r8, sl, fp, pc}
0x00864f0a: 0000                   movs r0, r0
0x00864f0c: 0010                   asrs r0, r0, #0x20
0x00864f0e: 2040                   ands r0, r4
0x00864f10: 0c10                   asrs r4, r1, #0x20
0x00864f12: 2040                   ands r0, r4
0x00864f14: dff800f0               ldr.w pc, [pc, #0]
0x00864f18: e98e                   ldrh r1, [r5, #0x36]
0x00864f1a: 0100                   movs r1, r0
0x00864f1c: dff800f0               ldr.w pc, [pc, #0]
0x00864f20: 4d8d                   ldrh r5, [r1, #0x2a]
0x00864f22: 0100                   movs r1, r0
0x00864f24: dff800f0               ldr.w pc, [pc, #0]
0x00864f28: 2b8d                   ldrh r3, [r5, #0x28]
0x00864f2a: 0100                   movs r1, r0
0x00864f2c: dff800f0               ldr.w pc, [pc, #0]
0x00864f30: c196                   str r6, [sp, #0x304]
0x00864f32: 0100                   movs r1, r0
0x00864f34: dff800f0               ldr.w pc, [pc, #0]
0x00864f38: 8b8e                   ldrh r3, [r1, #0x34]
0x00864f3a: 0100                   movs r1, r0
0x00864f3c: dff800f0               ldr.w pc, [pc, #0]
0x00864f40: 838d                   ldrh r3, [r0, #0x2c]
0x00864f42: 0100                   movs r1, r0
0x00864f44: dff800f0               ldr.w pc, [pc, #0]
0x00864f48: a770                   strb r7, [r4, #2]
0x00864f4a: 0100                   movs r1, r0
0x00864f4c: dff800f0               ldr.w pc, [pc, #0]
0x00864f50: f377                   strb r3, [r6, #0x1f]
0x00864f52: 0100                   movs r1, r0
0x00864f54: dff800f0               ldr.w pc, [pc, #0]
0x00864f58: 9b76                   strb r3, [r3, #0x1a]
0x00864f5a: 0100                   movs r1, r0
0x00864f5c: dff800f0               ldr.w pc, [pc, #0]
0x00864f60: d38e                   ldrh r3, [r2, #0x36]
0x00864f62: 0100                   movs r1, r0
0x00864f64: dff800f0               ldr.w pc, [pc, #0]
0x00864f68: bf8e                   ldrh r7, [r7, #0x34]
0x00864f6a: 0100                   movs r1, r0
0x00864f6c: dff800f0               ldr.w pc, [pc, #0]
0x00864f70: eb79                   ldrb r3, [r5, #7]
0x00864f72: 0100                   movs r1, r0
0x00864f74: dff800f0               ldr.w pc, [pc, #0]
0x00864f78: 478f                   ldrh r7, [r0, #0x3a]
0x00864f7a: 0100                   movs r1, r0
0x00864f7c: dff800f0               ldr.w pc, [pc, #0]
0x00864f80: 0771                   strb r7, [r0, #4]
0x00864f82: 0100                   movs r1, r0
0x00864f84: dff800f0               ldr.w pc, [pc, #0]
0x00864f88: 855b                   ldrh r5, [r0, r6]
0x00864f8a: 0100                   movs r1, r0
0x00864f8c: dff800f0               ldr.w pc, [pc, #0]
0x00864f90: 6f8c                   ldrh r7, [r5, #0x22]
0x00864f92: 0100                   movs r1, r0
0x00864f94: dff800f0               ldr.w pc, [pc, #0]
0x00864f98: c575                   strb r5, [r0, #0x17]
0x00864f9a: 0100                   movs r1, r0
0x00864f9c: dff800f0               ldr.w pc, [pc, #0]
0x00864fa0: 4570                   strb r5, [r0, #1]
0x00864fa2: 0100                   movs r1, r0
0x00864fa4: dff800f0               ldr.w pc, [pc, #0]
0x00864fa8: 5178                   ldrb r1, [r2, #1]
0x00864faa: 0100                   movs r1, r0
0x00864fac: dff800f0               ldr.w pc, [pc, #0]
0x00864fb0: 1379                   ldrb r3, [r2, #4]
0x00864fb2: 0100                   movs r1, r0
0x00864fb4: dff800f0               ldr.w pc, [pc, #0]
0x00864fb8: 6771                   strb r7, [r4, #5]
0x00864fba: 0100                   movs r1, r0
0x00864fbc: dff800f0               ldr.w pc, [pc, #0]
0x00864fc0: 6d72                   strb r5, [r5, #9]
0x00864fc2: 0100                   movs r1, r0
0x00864fc4: dff800f0               ldr.w pc, [pc, #0]
0x00864fc8: 2b15                   asrs r3, r5, #0x14
0x00864fca: 0100                   movs r1, r0
0x00864fcc: dff800f0               ldr.w pc, [pc, #0]
0x00864fd0: 598e                   ldrh r1, [r3, #0x32]
0x00864fd2: 0100                   movs r1, r0
0x00864fd4: dff800f0               ldr.w pc, [pc, #0]
0x00864fd8: ff71                   strb r7, [r7, #7]
0x00864fda: 0100                   movs r1, r0
0x00864fdc: dff800f0               ldr.w pc, [pc, #0]
0x00864fe0: 6378                   ldrb r3, [r4, #1]
0x00864fe2: 0100                   movs r1, r0
0x00864fe4: dff800f0               ldr.w pc, [pc, #0]
0x00864fe8: 3115                   asrs r1, r6, #0x14
0x00864fea: 0100                   movs r1, r0
0x00864fec: 0121                   movs r1, #1
0x00864fee: 00f01f02               and r2, r0, #0x1f
0x00864ff2: 9140                   lsls r1, r2
0x00864ff4: dff89c26               ldr.w r2, [pc, #0x69c]
0x00864ff8: 06e0                   b #0x865008
0x00864ffa: 0000                   movs r0, r0
0x00864ffc: 0121                   movs r1, #1
0x00864ffe: 00f01f02               and r2, r0, #0x1f
0x00865002: 9140                   lsls r1, r2
0x00865004: dff89026               ldr.w r2, [pc, #0x690]
0x00865008: 4009                   lsrs r0, r0, #5
0x0086500a: 42f82010               str.w r1, [r2, r0, lsl #2]
0x0086500e: 7047                   bx lr
0x00865010: 0121                   movs r1, #1
0x00865012: 00f01f02               and r2, r0, #0x1f
0x00865016: 9140                   lsls r1, r2
0x00865018: dff88026               ldr.w r2, [pc, #0x680]
0x0086501c: f4e7                   b #0x865008
0x0086501e: 0000                   movs r0, r0
0x00865020: 2de9f041               push.w {r4, r5, r6, r7, r8, lr}
0x00865024: 0446                   mov r4, r0
0x00865026: 002a                   cmp r2, #0
0x00865028: 8846                   mov r8, r1
0x0086502a: 14bf                   ite ne
0x0086502c: 4ff04870               movne.w r0, #0x3200000
0x00865030: 4ff0c870               moveq.w r0, #0x1900000
0x00865034: 9df7c6fa               bl #0x8025c4
0x00865038: 0646                   mov r6, r0
0x0086503a: 0f46                   mov r7, r1
0x0086503c: 2046                   mov r0, r4
0x0086503e: 9df7c5fa               bl #0x8025cc
0x00865042: 0446                   mov r4, r0
0x00865044: 0d46                   mov r5, r1
0x00865046: 4046                   mov r0, r8
0x00865048: 9df7c0fa               bl #0x8025cc
0x0086504c: 0022                   movs r2, #0
0x0086504e: dff85036               ldr.w r3, [pc, #0x650]
0x00865052: 9df7abfa               bl #0x8025ac
0x00865056: 2246                   mov r2, r4
0x00865058: 2b46                   mov r3, r5
0x0086505a: 9df7abfa               bl #0x8025b4
0x0086505e: 0022                   movs r2, #0
0x00865060: dff84036               ldr.w r3, [pc, #0x640]
0x00865064: 9df7a2fa               bl #0x8025ac
0x00865068: 0246                   mov r2, r0
0x0086506a: 0b46                   mov r3, r1
0x0086506c: 3046                   mov r0, r6
0x0086506e: 3946                   mov r1, r7
0x00865070: a3f736fe               bl #0x808ce0
0x00865074: bde8f041               pop.w {r4, r5, r6, r7, r8, lr}
0x00865078: adf792ba               b.w #0x8125a0
0x0086507c: 38b5                   push {r3, r4, r5, lr}
0x0086507e: 0446                   mov r4, r0
0x00865080: 0121                   movs r1, #1
0x00865082: 0120                   movs r0, #1
0x00865084: fff746ff               bl #0x864f14
0x00865088: dff81c56               ldr.w r5, [pc, #0x61c]
0x0086508c: 696a                   ldr r1, [r5, #0x24]
0x0086508e: 286a                   ldr r0, [r5, #0x20]
0x00865090: fff744ff               bl #0x864f1c
0x00865094: 696e                   ldr r1, [r5, #0x64]
0x00865096: 286e                   ldr r0, [r5, #0x60]
0x00865098: fff744ff               bl #0x864f24
0x0086509c: 14f00300               ands r0, r4, #3
0x008650a0: 1cbf                   itt ne
0x008650a2: 0720                   movne r0, #7
0x008650a4: fff742ff               blne #0x864f2c
0x008650a8: dff80006               ldr.w r0, [pc, #0x600]
0x008650ac: 0168                   ldr r1, [r0]
0x008650ae: 04f00302               and r2, r4, #3
0x008650b2: 1143                   orrs r1, r2
0x008650b4: 0160                   str r1, [r0]
0x008650b6: 31bd                   pop {r0, r4, r5, pc}
0x008650b8: 80b5                   push {r7, lr}
0x008650ba: 10f00300               ands r0, r0, #3
0x008650be: 04d0                   beq #0x8650ca
0x008650c0: 0228                   cmp r0, #2
0x008650c2: 14d0                   beq #0x8650ee
0x008650c4: 0328                   cmp r0, #3
0x008650c6: 19d0                   beq #0x8650fc
0x008650c8: 01bd                   pop {r0, pc}
0x008650ca: fff733ff               bl #0x864f34
0x008650ce: dff8d805               ldr.w r0, [pc, #0x5d8]
0x008650d2: 8088                   ldrh r0, [r0, #4]
0x008650d4: fff732ff               bl #0x864f3c
0x008650d8: dff8d005               ldr.w r0, [pc, #0x5d0]
0x008650dc: 0168                   ldr r1, [r0]
0x008650de: 41f40011               orr r1, r1, #0x200000
0x008650e2: 0160                   str r1, [r0]
0x008650e4: 816a                   ldr r1, [r0, #0x28]
0x008650e6: 41f02801               orr r1, r1, #0x28
0x008650ea: 8162                   str r1, [r0, #0x28]
0x008650ec: 01bd                   pop {r0, pc}
0x008650ee: dff8b805               ldr.w r0, [pc, #0x5b8]
0x008650f2: 8088                   ldrh r0, [r0, #4]
0x008650f4: bde80240               pop.w {r1, lr}
0x008650f8: fff720bf               b.w #0x864f3c
0x008650fc: bde80240               pop.w {r1, lr}
0x00865100: dff8ac05               ldr.w r0, [pc, #0x5ac]
0x00865104: fff716bf               b.w #0x864f34
0x00865108: 10b5                   push {r4, lr}
0x0086510a: dff8a845               ldr.w r4, [pc, #0x5a8]
0x0086510e: 2078                   ldrb r0, [r4]
0x00865110: b8b1                   cbz r0, #0x865142
0x00865112: dff89405               ldr.w r0, [pc, #0x594]
0x00865116: 0078                   ldrb r0, [r0]
0x00865118: fff7ceff               bl #0x8650b8
0x0086511c: 0e20                   movs r0, #0xe
0x0086511e: fff777ff               bl #0x865010
0x00865122: dff89405               ldr.w r0, [pc, #0x594]
0x00865126: dff89415               ldr.w r1, [pc, #0x594]
0x0086512a: 0068                   ldr r0, [r0]
0x0086512c: 0840                   ands r0, r1
0x0086512e: dff89015               ldr.w r1, [pc, #0x590]
0x00865132: 0860                   str r0, [r1]
0x00865134: 0020                   movs r0, #0
0x00865136: 2070                   strb r0, [r4]
0x00865138: 6070                   strb r0, [r4, #1]
0x0086513a: 0e20                   movs r0, #0xe
0x0086513c: bde81040               pop.w {r4, lr}
0x00865140: 54e7                   b #0x864fec
0x00865142: 10bd                   pop {r4, pc}
0x00865144: 70b5                   push {r4, r5, r6, lr}
0x00865146: dff86045               ldr.w r4, [pc, #0x560]
0x0086514a: 04f15800               add.w r0, r4, #0x58
0x0086514e: fff7f9fe               bl #0x864f44
0x00865152: 28b9                   cbnz r0, #0x865160
0x00865154: dff85c55               ldr.w r5, [pc, #0x55c]
0x00865158: 2870                   strb r0, [r5]
0x0086515a: 6870                   strb r0, [r5, #1]
0x0086515c: 0120                   movs r0, #1
0x0086515e: 70bd                   pop {r4, r5, r6, pc}
0x00865160: dff86065               ldr.w r6, [pc, #0x560]
0x00865164: 306a                   ldr r0, [r6, #0x20]
0x00865166: 0004                   lsls r0, r0, #0x10
0x00865168: 04d0                   beq #0x865174
0x0086516a: e421                   movs r1, #0xe4
0x0086516c: 0ff27c50               addw r0, pc, #0x57c
0x00865170: 9bf74cf9               bl #0x80040c
0x00865174: dff83c55               ldr.w r5, [pc, #0x53c]
0x00865178: 0020                   movs r0, #0
0x0086517a: 2870                   strb r0, [r5]
0x0086517c: 00f018fa               bl #0x8655b0
0x00865180: 58b1                   cbz r0, #0x86519a
0x00865182: 3068                   ldr r0, [r6]
0x00865184: 0004                   lsls r0, r0, #0x10
0x00865186: 08d1                   bne #0x86519a
0x00865188: 00f028fa               bl #0x8655dc
0x0086518c: 28b1                   cbz r0, #0x86519a
0x0086518e: 2078                   ldrb r0, [r4]
0x00865190: 0328                   cmp r0, #3
0x00865192: 04d1                   bne #0x86519e
0x00865194: fff7dafe               bl #0x864f4c
0x00865198: 08b9                   cbnz r0, #0x86519e
0x0086519a: 0020                   movs r0, #0
0x0086519c: 70bd                   pop {r4, r5, r6, pc}
0x0086519e: 2078                   ldrb r0, [r4]
0x008651a0: 0328                   cmp r0, #3
0x008651a2: 04bf                   itt eq
0x008651a4: 0121                   moveq r1, #1
0x008651a6: fff7d5fe               bleq #0x864f54
0x008651aa: 0120                   movs r0, #1
0x008651ac: 6870                   strb r0, [r5, #1]
0x008651ae: 70bd                   pop {r4, r5, r6, pc}
0x008651b0: 70b5                   push {r4, r5, r6, lr}
0x008651b2: dff8f444               ldr.w r4, [pc, #0x4f4]
0x008651b6: 04f15800               add.w r0, r4, #0x58
0x008651ba: fff7c3fe               bl #0x864f44
0x008651be: 20b9                   cbnz r0, #0x8651ca
0x008651c0: dff8f004               ldr.w r0, [pc, #0x4f0]
0x008651c4: 0021                   movs r1, #0
0x008651c6: 0170                   strb r1, [r0]
0x008651c8: 4de0                   b #0x865266
0x008651ca: dff8f454               ldr.w r5, [pc, #0x4f4]
0x008651ce: 686c                   ldr r0, [r5, #0x44]
0x008651d0: 0004                   lsls r0, r0, #0x10
0x008651d2: 05d0                   beq #0x8651e0
0x008651d4: 40f20b11               movw r1, #0x10b
0x008651d8: 0ff21050               addw r0, pc, #0x510
0x008651dc: 9bf716f9               bl #0x80040c
0x008651e0: 00f0e6f9               bl #0x8655b0
0x008651e4: 10b1                   cbz r0, #0x8651ec
0x008651e6: 686a                   ldr r0, [r5, #0x24]
0x008651e8: 0004                   lsls r0, r0, #0x10
0x008651ea: 07d0                   beq #0x8651fc
0x008651ec: 2078                   ldrb r0, [r4]
0x008651ee: 0328                   cmp r0, #3
0x008651f0: 04bf                   itt eq
0x008651f2: 0021                   moveq r1, #0
0x008651f4: fff7aefe               bleq #0x864f54
0x008651f8: 0020                   movs r0, #0
0x008651fa: 70bd                   pop {r4, r5, r6, pc}
0x008651fc: 0e20                   movs r0, #0xe
0x008651fe: fff7fdfe               bl #0x864ffc
0x00865202: 2868                   ldr r0, [r5]
0x00865204: dff8b064               ldr.w r6, [pc, #0x4b0]
0x00865208: dff8b014               ldr.w r1, [pc, #0x4b0]
0x0086520c: 0840                   ands r0, r1
0x0086520e: 3060                   str r0, [r6]
0x00865210: dff8b414               ldr.w r1, [pc, #0x4b4]
0x00865214: 2868                   ldr r0, [r5]
0x00865216: 0843                   orrs r0, r1
0x00865218: 2860                   str r0, [r5]
0x0086521a: 0020                   movs r0, #0
0x0086521c: fff79efe               bl #0x864f5c
0x00865220: 0020                   movs r0, #0
0x00865222: fff79ffe               bl #0x864f64
0x00865226: a869                   ldr r0, [r5, #0x18]
0x00865228: 80b2                   uxth r0, r0
0x0086522a: b060                   str r0, [r6, #8]
0x0086522c: 6869                   ldr r0, [r5, #0x14]
0x0086522e: 80b2                   uxth r0, r0
0x00865230: 7060                   str r0, [r6, #4]
0x00865232: 686b                   ldr r0, [r5, #0x34]
0x00865234: 80b2                   uxth r0, r0
0x00865236: f060                   str r0, [r6, #0xc]
0x00865238: 2078                   ldrb r0, [r4]
0x0086523a: 0328                   cmp r0, #3
0x0086523c: 0ed1                   bne #0x86525c
0x0086523e: dff88c04               ldr.w r0, [pc, #0x48c]
0x00865242: 0068                   ldr r0, [r0]
0x00865244: 000a                   lsrs r0, r0, #8
0x00865246: 00f00100               and r0, r0, #1
0x0086524a: 80f00101               eor r1, r0, #1
0x0086524e: 0020                   movs r0, #0
0x00865250: fff78cfe               bl #0x864f6c
0x00865254: 0121                   movs r1, #1
0x00865256: 0120                   movs r0, #1
0x00865258: fff788fe               bl #0x864f6c
0x0086525c: dff85404               ldr.w r0, [pc, #0x454]
0x00865260: 0121                   movs r1, #1
0x00865262: 0170                   strb r1, [r0]
0x00865264: 0021                   movs r1, #0
0x00865266: 4170                   strb r1, [r0, #1]
0x00865268: 0120                   movs r0, #1
0x0086526a: 70bd                   pop {r4, r5, r6, pc}
0x0086526c: 38b5                   push {r3, r4, r5, lr}
0x0086526e: dff83844               ldr.w r4, [pc, #0x438]
0x00865272: dff84054               ldr.w r5, [pc, #0x440]
0x00865276: 04f15800               add.w r0, r4, #0x58
0x0086527a: fff763fe               bl #0x864f44
0x0086527e: 08b9                   cbnz r0, #0x865284
0x00865280: 2870                   strb r0, [r5]
0x00865282: 08e0                   b #0x865296
0x00865284: 2878                   ldrb r0, [r5]
0x00865286: 40b9                   cbnz r0, #0x86529a
0x00865288: 2078                   ldrb r0, [r4]
0x0086528a: 0328                   cmp r0, #3
0x0086528c: 04bf                   itt eq
0x0086528e: 0021                   moveq r1, #0
0x00865290: fff760fe               bleq #0x864f54
0x00865294: 0020                   movs r0, #0
0x00865296: 6870                   strb r0, [r5, #1]
0x00865298: 31bd                   pop {r0, r4, r5, pc}
0x0086529a: 0e20                   movs r0, #0xe
0x0086529c: fff7aefe               bl #0x864ffc
0x008652a0: fff768fe               bl #0x864f74
0x008652a4: 0020                   movs r0, #0
0x008652a6: fff759fe               bl #0x864f5c
0x008652aa: 0020                   movs r0, #0
0x008652ac: fff75afe               bl #0x864f64
0x008652b0: dff80c54               ldr.w r5, [pc, #0x40c]
0x008652b4: dff81014               ldr.w r1, [pc, #0x410]
0x008652b8: 2868                   ldr r0, [r5]
0x008652ba: 0843                   orrs r0, r1
0x008652bc: 2860                   str r0, [r5]
0x008652be: 2078                   ldrb r0, [r4]
0x008652c0: fff7dcfe               bl #0x86507c
0x008652c4: dff8f003               ldr.w r0, [pc, #0x3f0]
0x008652c8: 8168                   ldr r1, [r0, #8]
0x008652ca: 89b2                   uxth r1, r1
0x008652cc: a961                   str r1, [r5, #0x18]
0x008652ce: 4168                   ldr r1, [r0, #4]
0x008652d0: 89b2                   uxth r1, r1
0x008652d2: 6961                   str r1, [r5, #0x14]
0x008652d4: c068                   ldr r0, [r0, #0xc]
0x008652d6: 80b2                   uxth r0, r0
0x008652d8: 6863                   str r0, [r5, #0x34]
0x008652da: 04f15800               add.w r0, r4, #0x58
0x008652de: fff74dfe               bl #0x864f7c
0x008652e2: 04f11800               add.w r0, r4, #0x18
0x008652e6: b7e1                   b #0x865658
0x008652e8: 80b5                   push {r7, lr}
0x008652ea: fff743fe               bl #0x864f74
0x008652ee: dff8e003               ldr.w r0, [pc, #0x3e0]
0x008652f2: dff8e013               ldr.w r1, [pc, #0x3e0]
0x008652f6: 8160                   str r1, [r0, #8]
0x008652f8: dff8dc13               ldr.w r1, [pc, #0x3dc]
0x008652fc: 4161                   str r1, [r0, #0x14]
0x008652fe: bde80240               pop.w {r1, lr}
0x00865302: fff73fbe               b.w #0x864f84
0x00865306: 0000                   movs r0, r0
0x00865308: 2de9f041               push.w {r4, r5, r6, r7, r8, lr}
0x0086530c: 0700                   movs r7, r0
0x0086530e: 0c46                   mov r4, r1
0x00865310: 18bf                   it ne
0x00865312: 002c                   cmpne r4, #0
0x00865314: 1546                   mov r5, r2
0x00865316: 9846                   mov r8, r3
0x00865318: 2bd0                   beq #0x865372
0x0086531a: 55b3                   cbz r5, #0x865372
0x0086531c: a188                   ldrh r1, [r4, #4]
0x0086531e: 2068                   ldr r0, [r4]
0x00865320: fff734fe               bl #0x864f8c
0x00865324: 28b3                   cbz r0, #0x865372
0x00865326: a988                   ldrh r1, [r5, #4]
0x00865328: 2868                   ldr r0, [r5]
0x0086532a: fff72ffe               bl #0x864f8c
0x0086532e: 00b3                   cbz r0, #0x865372
0x00865330: 3878                   ldrb r0, [r7]
0x00865332: 70b1                   cbz r0, #0x865352
0x00865334: 7969                   ldr r1, [r7, #0x14]
0x00865336: e1b9                   cbnz r1, #0x865372
0x00865338: 0328                   cmp r0, #3
0x0086533a: 14d0                   beq #0x865366
0x0086533c: dff86863               ldr.w r6, [pc, #0x368]
0x00865340: 06f15800               add.w r0, r6, #0x58
0x00865344: fff7fefd               bl #0x864f44
0x00865348: b8b1                   cbz r0, #0x86537a
0x0086534a: 6ff00100               mvn r0, #1
0x0086534e: bde8f081               pop.w {r4, r5, r6, r7, r8, pc}
0x00865352: f868                   ldr r0, [r7, #0xc]
0x00865354: dff88413               ldr.w r1, [pc, #0x384]
0x00865358: a0f51650               sub.w r0, r0, #0x2580
0x0086535c: 8842                   cmp r0, r1
0x0086535e: 24bf                   itt hs
0x00865360: 4ff46120               movhs.w r0, #0xe1000
0x00865364: f860                   strhs r0, [r7, #0xc]
0x00865366: 07f10800               add.w r0, r7, #8
0x0086536a: fff713fe               bl #0x864f94
0x0086536e: 0028                   cmp r0, #0
0x00865370: e4d1                   bne #0x86533c
0x00865372: 4ff0ff30               mov.w r0, #-1
0x00865376: bde8f081               pop.w {r4, r5, r6, r7, r8, pc}
0x0086537a: 0e20                   movs r0, #0xe
0x0086537c: fff73efe               bl #0x864ffc
0x00865380: fff7f8fd               bl #0x864f74
0x00865384: 97ec060b               vldmia r7, {d0, d1, d2}
0x00865388: 86ec060b               vstmia r6, {d0, d1, d2}
0x0086538c: 3778                   ldrb r7, [r6]
0x0086538e: 4346                   mov r3, r8
0x00865390: 0022                   movs r2, #0
0x00865392: 2146                   mov r1, r4
0x00865394: 06f15800               add.w r0, r6, #0x58
0x00865398: fff700fe               bl #0x864f9c
0x0086539c: 0023                   movs r3, #0
0x0086539e: 0122                   movs r2, #1
0x008653a0: 2946                   mov r1, r5
0x008653a2: 06f11800               add.w r0, r6, #0x18
0x008653a6: fff7f9fd               bl #0x864f9c
0x008653aa: 3846                   mov r0, r7
0x008653ac: fff766fe               bl #0x86507c
0x008653b0: 3846                   mov r0, r7
0x008653b2: fff781fe               bl #0x8650b8
0x008653b6: 8024                   movs r4, #0x80
0x008653b8: 17b9                   cbnz r7, #0x8653c0
0x008653ba: 4ff42074               mov.w r4, #0x280
0x008653be: 0de0                   b #0x8653dc
0x008653c0: 032f                   cmp r7, #3
0x008653c2: 0bd1                   bne #0x8653dc
0x008653c4: 317c                   ldrb r1, [r6, #0x10]
0x008653c6: c64c                   ldr r4, [pc, #0x318]
0x008653c8: ff29                   cmp r1, #0xff
0x008653ca: 1cbf                   itt ne
0x008653cc: 0320                   movne r0, #3
0x008653ce: fff7e9fd               blne #0x864fa4
0x008653d2: b17a                   ldrb r1, [r6, #0xa]
0x008653d4: 0122                   movs r2, #1
0x008653d6: 0320                   movs r0, #3
0x008653d8: fff7e8fd               bl #0x864fac
0x008653dc: b848                   ldr r0, [pc, #0x2e0]
0x008653de: 0168                   ldr r1, [r0]
0x008653e0: a143                   bics r1, r4
0x008653e2: 0160                   str r1, [r0]
0x008653e4: 0e20                   movs r0, #0xe
0x008653e6: fff701fe               bl #0x864fec
0x008653ea: 0020                   movs r0, #0
0x008653ec: bde8f081               pop.w {r4, r5, r6, r7, r8, pc}
0x008653f0: f8b5                   push {r3, r4, r5, r6, r7, lr}
0x008653f2: 0446                   mov r4, r0
0x008653f4: 0d46                   mov r5, r1
0x008653f6: 1646                   mov r6, r2
0x008653f8: a4f7c6fc               bl #0x809d88
0x008653fc: aa4f                   ldr r7, [pc, #0x2a8]
0x008653fe: 3346                   mov r3, r6
0x00865400: 2a46                   mov r2, r5
0x00865402: 2146                   mov r1, r4
0x00865404: 07f15800               add.w r0, r7, #0x58
0x00865408: fff7d4fd               bl #0x864fb4
0x0086540c: 0400                   movs r4, r0
0x0086540e: 08d1                   bne #0x865422
0x00865410: b86d                   ldr r0, [r7, #0x58]
0x00865412: c0f34000               ubfx r0, r0, #1, #1
0x00865416: 20b1                   cbz r0, #0x865422
0x00865418: a948                   ldr r0, [pc, #0x2a4]
0x0086541a: 0168                   ldr r1, [r0]
0x0086541c: 21f48171               bic r1, r1, #0x102
0x00865420: 0160                   str r1, [r0]
0x00865422: a4f7b5fc               bl #0x809d90
0x00865426: 2046                   mov r0, r4
0x00865428: f2bd                   pop {r1, r4, r5, r6, r7, pc}
0x0086542a: 0000                   movs r0, r0
0x0086542c: 30b4                   push {r4, r5}
0x0086542e: 9e4c                   ldr r4, [pc, #0x278]
0x00865430: a36d                   ldr r3, [r4, #0x58]
0x00865432: c3f34003               ubfx r3, r3, #1, #1
0x00865436: 23b1                   cbz r3, #0x865442
0x00865438: a14b                   ldr r3, [pc, #0x284]
0x0086543a: 1d68                   ldr r5, [r3]
0x0086543c: 25f48175               bic r5, r5, #0x102
0x00865440: 1d60                   str r5, [r3]
0x00865442: 1346                   mov r3, r2
0x00865444: 0a46                   mov r2, r1
0x00865446: 0146                   mov r1, r0
0x00865448: 04f15800               add.w r0, r4, #0x58
0x0086544c: 30bc                   pop {r4, r5}
0x0086544e: fff7b5bd               b.w #0x864fbc
0x00865452: 0000                   movs r0, r0
0x00865454: 7cb5                   push {r2, r3, r4, r5, r6, lr}
0x00865456: fff7b5fd               bl #0x864fc4
0x0086545a: 994c                   ldr r4, [pc, #0x264]
0x0086545c: 9749                   ldr r1, [pc, #0x25c]
0x0086545e: 6068                   ldr r0, [r4, #4]
0x00865460: 2268                   ldr r2, [r4]
0x00865462: 0840                   ands r0, r1
0x00865464: 1140                   ands r1, r2
0x00865466: 40f21312               movw r2, #0x113
0x0086546a: 0240                   ands r2, r0
0x0086546c: 8843                   bics r0, r1
0x0086546e: 42ea0005               orr.w r5, r2, r0
0x00865472: 12b1                   cbz r2, #0x86547a
0x00865474: 2068                   ldr r0, [r4]
0x00865476: 1043                   orrs r0, r2
0x00865478: 2060                   str r0, [r4]
0x0086547a: 9a48                   ldr r0, [pc, #0x268]
0x0086547c: 0268                   ldr r2, [r0]
0x0086547e: 1000                   movs r0, r2
0x00865480: 1cbf                   itt ne
0x00865482: 2846                   movne r0, r5
0x00865484: 9047                   blxne r2
0x00865486: a805                   lsls r0, r5, #0x16
0x00865488: 874e                   ldr r6, [pc, #0x21c]
0x0086548a: 48d5                   bpl #0x86551e
0x0086548c: 2068                   ldr r0, [r4]
0x0086548e: 40f40070               orr r0, r0, #0x200
0x00865492: 2060                   str r0, [r4]
0x00865494: 206f                   ldr r0, [r4, #0x70]
0x00865496: 00f00300               and r0, r0, #3
0x0086549a: 0328                   cmp r0, #3
0x0086549c: 3070                   strb r0, [r6]
0x0086549e: 20d1                   bne #0x8654e2
0x008654a0: b07a                   ldrb r0, [r6, #0xa]
0x008654a2: fff793fd               bl #0x864fcc
0x008654a6: 2068                   ldr r0, [r4]
0x008654a8: 20f40030               bic r0, r0, #0x20000
0x008654ac: 2060                   str r0, [r4]
0x008654ae: 317c                   ldrb r1, [r6, #0x10]
0x008654b0: ff29                   cmp r1, #0xff
0x008654b2: 1cbf                   itt ne
0x008654b4: 0320                   movne r0, #3
0x008654b6: fff775fd               blne #0x864fa4
0x008654ba: b17a                   ldrb r1, [r6, #0xa]
0x008654bc: 0122                   movs r2, #1
0x008654be: 0320                   movs r0, #3
0x008654c0: fff774fd               bl #0x864fac
0x008654c4: a06f                   ldr r0, [r4, #0x78]
0x008654c6: 0203                   lsls r2, r0, #0xc
0x008654c8: 120b                   lsrs r2, r2, #0xc
0x008654ca: d004                   lsls r0, r2, #0x13
0x008654cc: c2f34531               ubfx r1, r2, #0xd, #6
0x008654d0: c00c                   lsrs r0, r0, #0x13
0x008654d2: d20c                   lsrs r2, r2, #0x13
0x008654d4: 521e                   subs r2, r2, #1
0x008654d6: 9241                   sbcs r2, r2
0x008654d8: d243                   mvns r2, r2
0x008654da: d20f                   lsrs r2, r2, #0x1f
0x008654dc: fff7a0fd               bl #0x865020
0x008654e0: f060                   str r0, [r6, #0xc]
0x008654e2: 7169                   ldr r1, [r6, #0x14]
0x008654e4: 0800                   movs r0, r1
0x008654e6: 1ad0                   beq #0x86551e
0x008654e8: 3078                   ldrb r0, [r6]
0x008654ea: 8df80000               strb.w r0, [sp]
0x008654ee: 0328                   cmp r0, #3
0x008654f0: 0fd1                   bne #0x865512
0x008654f2: 606f                   ldr r0, [r4, #0x74]
0x008654f4: 0005                   lsls r0, r0, #0x14
0x008654f6: 000d                   lsrs r0, r0, #0x14
0x008654f8: adf80200               strh.w r0, [sp, #2]
0x008654fc: 606f                   ldr r0, [r4, #0x74]
0x008654fe: 0002                   lsls r0, r0, #8
0x00865500: 000d                   lsrs r0, r0, #0x14
0x00865502: adf80400               strh.w r0, [sp, #4]
0x00865506: 206f                   ldr r0, [r4, #0x70]
0x00865508: c003                   lsls r0, r0, #0xf
0x0086550a: 400c                   lsrs r0, r0, #0x11
0x0086550c: adf80600               strh.w r0, [sp, #6]
0x00865510: 03e0                   b #0x86551a
0x00865512: 0020                   movs r0, #0
0x00865514: adf80200               strh.w r0, [sp, #2]
0x00865518: 0190                   str r0, [sp, #4]
0x0086551a: 6846                   mov r0, sp
0x0086551c: 8847                   blx r1
0x0086551e: 40f20310               movw r0, #0x103
0x00865522: 0542                   tst r5, r0
0x00865524: 1cbf                   itt ne
0x00865526: 06f15800               addne.w r0, r6, #0x58
0x0086552a: fff753fd               blne #0x864fd4
0x0086552e: 15f0900f               tst.w r5, #0x90
0x00865532: 1cbf                   itt ne
0x00865534: 06f11800               addne.w r0, r6, #0x18
0x00865538: fff74cfd               blne #0x864fd4
0x0086553c: a803                   lsls r0, r5, #0xe
0x0086553e: 0cd5                   bpl #0x86555a
0x00865540: 3078                   ldrb r0, [r6]
0x00865542: 0328                   cmp r0, #3
0x00865544: 09d1                   bne #0x86555a
0x00865546: 307c                   ldrb r0, [r6, #0x10]
0x00865548: ff28                   cmp r0, #0xff
0x0086554a: 06d0                   beq #0x86555a
0x0086554c: 606c                   ldr r0, [r4, #0x44]
0x0086554e: 0004                   lsls r0, r0, #0x10
0x00865550: 03d1                   bne #0x86555a
0x00865552: 0021                   movs r1, #0
0x00865554: 0320                   movs r0, #3
0x00865556: fff741fd               bl #0x864fdc
0x0086555a: 6560                   str r5, [r4, #4]
0x0086555c: fff742fd               bl #0x864fe4
0x00865560: 73bd                   pop {r0, r1, r4, r5, r6, pc}
0x00865562: 0000                   movs r0, r0
0x00865564: 80b5                   push {r7, lr}
0x00865566: 0120                   movs r0, #1
0x00865568: 554a                   ldr r2, [pc, #0x154]
0x0086556a: 19b9                   cbnz r1, #0x865574
0x0086556c: 516c                   ldr r1, [r2, #0x44]
0x0086556e: 0904                   lsls r1, r1, #0x10
0x00865570: 1cd1                   bne #0x8655ac
0x00865572: 1ae0                   b #0x8655aa
0x00865574: 11f1010f               cmn.w r1, #1
0x00865578: 0cd0                   beq #0x865594
0x0086557a: 8bb2                   uxth r3, r1
0x0086557c: 5363                   str r3, [r2, #0x34]
0x0086557e: 1368                   ldr r3, [r2]
0x00865580: 23f01003               bic r3, r3, #0x10
0x00865584: 1360                   str r3, [r2]
0x00865586: 536c                   ldr r3, [r2, #0x44]
0x00865588: 9bb2                   uxth r3, r3
0x0086558a: 9942                   cmp r1, r3
0x0086558c: 02d2                   bhs #0x865594
0x0086558e: 5168                   ldr r1, [r2, #4]
0x00865590: c906                   lsls r1, r1, #0x1b
0x00865592: 0bd5                   bpl #0x8655ac
0x00865594: 1068                   ldr r0, [r2]
0x00865596: 40f01000               orr r0, r0, #0x10
0x0086559a: 1060                   str r0, [r2]
0x0086559c: 0020                   movs r0, #0
0x0086559e: 5063                   str r0, [r2, #0x34]
0x008655a0: 1020                   movs r0, #0x10
0x008655a2: 5060                   str r0, [r2, #4]
0x008655a4: 0e20                   movs r0, #0xe
0x008655a6: fff733fd               bl #0x865010
0x008655aa: 0020                   movs r0, #0
0x008655ac: 02bd                   pop {r1, pc}
0x008655ae: 0000                   movs r0, r0
0x008655b0: 3d49                   ldr r1, [pc, #0xf4]
0x008655b2: 0978                   ldrb r1, [r1]
0x008655b4: 0020                   movs r0, #0
0x008655b6: 0129                   cmp r1, #1
0x008655b8: 07d0                   beq #0x8655ca
0x008655ba: 07d3                   blo #0x8655cc
0x008655bc: 0329                   cmp r1, #3
0x008655be: 02d0                   beq #0x8655c6
0x008655c0: 38bf                   it lo
0x008655c2: 0420                   movlo r0, #4
0x008655c4: 02e0                   b #0x8655cc
0x008655c6: 0220                   movs r0, #2
0x008655c8: 00e0                   b #0x8655cc
0x008655ca: 0120                   movs r0, #1
0x008655cc: 4649                   ldr r1, [pc, #0x118]
0x008655ce: 0968                   ldr r1, [r1]
0x008655d0: 0140                   ands r1, r0
0x008655d2: 8142                   cmp r1, r0
0x008655d4: 0cbf                   ite eq
0x008655d6: 0120                   moveq r0, #1
0x008655d8: 0020                   movne r0, #0
0x008655da: 7047                   bx lr
0x008655dc: 3249                   ldr r1, [pc, #0xc8]
0x008655de: 0978                   ldrb r1, [r1]
0x008655e0: 0020                   movs r0, #0
0x008655e2: 0129                   cmp r1, #1
0x008655e4: 07d0                   beq #0x8655f6
0x008655e6: 07d3                   blo #0x8655f8
0x008655e8: 0329                   cmp r1, #3
0x008655ea: 02d0                   beq #0x8655f2
0x008655ec: 38bf                   it lo
0x008655ee: 0420                   movlo r0, #4
0x008655f0: 02e0                   b #0x8655f8
0x008655f2: 0220                   movs r0, #2
0x008655f4: 00e0                   b #0x8655f8
0x008655f6: 0120                   movs r0, #1
0x008655f8: 3b49                   ldr r1, [pc, #0xec]
0x008655fa: 0968                   ldr r1, [r1]
0x008655fc: 0140                   ands r1, r0
0x008655fe: 8142                   cmp r1, r0