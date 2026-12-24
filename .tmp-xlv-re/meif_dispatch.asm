008159c0: lsls       r4, r4, #1
008159c2: movs       r0, r0
008159c4: ldr        r7, [r1, #0x64]
008159c6: ldr        r5, [r0, #0x64]
008159c8: str        r1, [r4, #0x24]
008159ca: str        r4, [r5, #0x54]
008159cc: ldr        r1, [r1, #0x64]
008159ce: ldr        r4, [r4, #0x74]
008159d0: strb       r7, [r5, #9]
008159d2: str        r4, [r0, #0x54]
008159d4: str        r4, [r6, #0x54]
008159d6: strb       r3, [r4, #0x11]
008159d8: ldr        r1, [r5, #0x74]
008159da: lsls       r6, r5, #1
008159dc: ldr        r7, [r1, #0x64]
008159de: ldr        r4, [r0, #0x14]
008159e0: str        r3, [r6, #0x14]
008159e2: ldr        r2, [r4, #0x44]
008159e4: ldr        r1, [pc, #0x194]
008159e6: str        r6, [r5, #0x44]
008159e8: ldr        r7, [r5, #0x74]
008159ea: add        r2, lr
008159ec: strb       r5, [r4, #0x11]
008159ee: str        r5, [r4, #0x34]
008159f0: ldr        r4, [r6, #0x14]
008159f2: ldr        r7, [r5, #0x64]
008159f4: movs       r0, r0
008159f6: movs       r0, r0
008159f8: str        r7, [r0, #0x54]
008159fa: muls       r4, r6, r4
008159fc: strb       r7, [r5, #0x15]
008159fe: strb       r6, [r5, #0x11]
00815a00: strb       r5, [r4, #9]
00815a02: movs       r0, r0
00815a04: str        r7, [r0, #0x54]
00815a06: muls       r4, r6, r4
00815a08: strb       r7, [r5, #0x15]
00815a0a: strb       r6, [r5, #0x11]
00815a0c: strb       r5, [r4, #9]
00815a0e: ldr        r6, [r1, #0x74]
00815a10: lsls       r7, r6, #1
00815a12: movs       r0, r0
00815a14: str        r7, [r0, #0x54]
00815a16: adcs       r4, r6
00815a18: ldr        r3, [r6, #0x14]
00815a1a: ldr        r4, [pc, #0x18c]
00815a1c: strb       r5, [r5, #0xd]
00815a1e: movs       r0, r0
00815a20: ldr        r7, [r0, #0x44]
00815a22: str        r5, [r1, #0x54]
00815a24: str        r7, [r3, r1]
00815a26: ldr        r1, [pc, #0x194]
00815a28: ldr        r1, [pc, #0x198]
00815a2a: strb       r5, [r5, #1]
00815a2c: movs       r0, #0x6c
00815a2e: cmp        r5, sb
00815a30: mov        r1, sb
00815a32: bx         r7
00815a34: strb       r5, [r4, #0x11]
00815a36: strb       r1, [r0, #0xd]
00815a38: str        r1, [r5, #0x34]
00815a3a: ldr        r4, [r1, #0x54]
00815a3c: cmp        r0, #0x73
00815a3e: ldr        r5, [r4, #0x40]
00815a40: cmp        r4, #0x75
00815a42: movs       r5, #0x20
00815a44: strb       r4, [r5, #0x15]
00815a46: movs       r0, #0x29
00815a48: movs       r5, #0x5b
00815a4a: strb       r4, [r5, #0x15]
00815a4c: movs       r0, #0x2c
00815a4e: ldr        r5, [r4, #0x40]
00815a50: ldrb       r5, [r6, r5]
00815a52: ldrh       r0, [r4, r4]
00815a54: ldr        r5, [r4, #0x40]
00815a56: ldrb       r5, [r6, r5]
00815a58: movs       r2, r1
00815a5a: movs       r0, r0
00815a5c: str        r3, [r2, #0x14]
00815a5e: ldr        r6, [r5, #0x14]
00815a60: ldrb       r4, [r6, #5]
00815a62: ldr        r3, [r0, #4]
00815a64: str        r5, [r4, #0x34]
00815a66: lsls       r3, r5, #1
00815a68: ldr        r3, [r0, #4]
00815a6a: str        r5, [r4, #0x34]
00815a6c: ldr        r5, [pc, #0x1ac]
00815a6e: str        r3, [r6, #0x74]
00815a70: ldr        r3, [r0, #4]
00815a72: str        r5, [r4, #0x34]
00815a74: strb       r3, [r5, #0xd]
00815a76: ldr        r5, [r6, #0x54]
00815a78: movs       r0, r0
00815a7a: movs       r0, r0
00815a7c: ldr        r7, [r0, #0x44]
00815a7e: str        r5, [r1, #0x54]
00815a80: str        r7, [r3, r1]
00815a82: ldr        r1, [pc, #0x194]
00815a84: ldr        r1, [pc, #0x198]
00815a86: strb       r5, [r5, #1]
00815a88: subs       r2, #0x6c
00815a8a: orrs       r2, r7
00815a8c: str        r0, [r5, #0x54]
00815a8e: ldr        r3, [r4, #0x34]
00815a90: strb       r5, [r1, #0xd]
00815a92: muls       r7, r4, r7
00815a94: str        r0, [r5, #0x54]
00815a96: ldr        r3, [r4, #0x34]
00815a98: strb       r3, [r6, #0x15]
00815a9a: movs       r0, #0x6d
00815a9c: strb       r5, [r5, #0xd]
00815a9e: ldrsh      r7, [r4, r5]
00815aa0: str        r1, [r5, #0x44]
00815aa2: movs       r5, #0x28
00815aa4: cmp        r1, #0x64
00815aa6: ldr        r0, [r4, #0x50]
00815aa8: str        r3, [r6, #0x74]
00815aaa: ldr        r7, [r3, #0x44]
00815aac: ldr        r5, [r4, #0x64]
00815aae: strb       r7, [r4, #0x11]
00815ab0: cmp        r0, #0x68
00815ab2: str        r5, [r4, #0x40]
00815ab4: movs       r0, #0x29
00815ab6: strb       r5, [r5, #0xd]
00815ab8: ldrsh      r7, [r4, r5]
00815aba: ldr        r3, [r4, #4]
00815abc: str        r5, [r4, #0x34]
00815abe: strb       r3, [r5, #0xd]
00815ac0: ldr        r5, [r6, #0x54]
00815ac2: movs       r5, #0x28
00815ac4: cmp        r1, #0x78
00815ac6: str        r0, [r4, #0x30]
00815ac8: ldr        r7, [r5, #0x54]
00815aca: strb       r0, [r6, #0x15]
00815acc: str        r4, [r6, #0x54]
00815ace: ldrsh      r4, [r4, r5]
00815ad0: ldr        r3, [r4, #4]
00815ad2: str        r5, [r4, #0x34]
00815ad4: strb       r3, [r5, #0xd]
00815ad6: ldr        r5, [r6, #0x54]
00815ad8: movs       r5, #0x28
00815ada: cmp        r1, #0x78
00815adc: ldr        r0, [r4, #0x50]
00815ade: str        r3, [r6, #0x74]
00815ae0: strb       r7, [r3, #0xd]
00815ae2: strb       r5, [r4, #9]
00815ae4: str        r1, [r5, #0x14]
00815ae6: cmp        r0, #0x6c
00815ae8: str        r5, [r4, #0x40]
00815aea: lsrs       r1, r5, #8
00815aec: movs       r0, r0
00815aee: movs       r0, r0
00815af0: strb       r1, [r0, #9]
00815af2: strb       r5, [r5, r1]
00815af4: ldr        r1, [r5, #0x54]
00815af6: strb       r5, [r4, #9]
00815af8: movs       r0, r0
00815afa: movs       r0, r0
00815afc: ldr        r4, [r0, #0x14]
00815afe: str        r3, [r6, #0x14]
00815b00: ldr        r2, [r6, #0x54]
00815b02: ldr        r4, [r2, #0x14]
00815b04: str        r5, [r5, #0x54]
00815b06: lsls       r2, r6, #1
00815b08: ldr        r4, [r2, #0x14]
00815b0a: str        r5, [r5, #0x54]
00815b0c: cmp        r2, lr
00815b0e: str        r4, [r5, #0x14]
00815b10: strb       r0, [r6, #0xd]
00815b12: str        r5, [r4, #0x44]
00815b14: movs       r0, r0
00815b16: movs       r0, r0
00815b18: ldr        r7, [r0, #0x44]
00815b1a: str        r5, [r1, #0x54]
00815b1c: str        r7, [r3, r1]
00815b1e: ldr        r1, [pc, #0x194]
00815b20: ldr        r1, [pc, #0x198]
00815b22: strb       r5, [r5, #1]
00815b24: subs       r2, #0x6c
00815b26: movs       r5, #0x3a
00815b28: movs       r0, #0x73
00815b2a: cmp        r5, sb
00815b2c: cmp        r0, sl
00815b2e: mov        r1, sb
00815b30: ldr        r7, [pc, #0x17c]
00815b32: muls       r3, r2, r3
00815b34: ldr        r5, [pc, #0x17c]
00815b36: strh       r7, [r0, r1]
00815b38: strb       r7, [r3, r1]
00815b3a: ldr        r5, [pc, #0x124]
00815b3c: strh       r5, [r0, r1]
00815b3e: movs       r2, r1
00815b40: ldr        r7, [r0, #0x44]
00815b42: str        r5, [r1, #0x54]
00815b44: str        r7, [r3, r1]
00815b46: ldr        r1, [pc, #0x194]
00815b48: ldr        r1, [pc, #0x198]
00815b4a: strb       r5, [r5, #1]
00815b4c: subs       r2, #0x6c
00815b4e: movs       r5, #0x3a
00815b50: movs       r0, #0x73
00815b52: str        r4, [r4, #0x54]
00815b54: str        r6, [r4, #0x14]
00815b56: ldr        r5, [r6, #0x44]
00815b58: lsrs       r4, r6, #9
00815b5a: movs       r0, r0
00815b5c: ldr.w      pc, [pc, #0]
00815b60: strh       r7, [r5, r2]
00815b62: movs       r0, r1
00815b64: ldr.w      pc, [pc, #0]
00815b68: str        r1, [r1, #0x44]
00815b6a: movs       r0, r1
00815b6c: ldr.w      pc, [pc, #0]
00815b70: adr        r0, #0x294
00815b72: movs       r6, r0
00815b74: ldr.w      pc, [pc, #0]
00815b78: add        sp, #0x114
00815b7a: movs       r6, r0
00815b7c: ldr.w      pc, [pc, #0]
00815b80: cmp        r2, #0x71
00815b82: movs       r3, r0
00815b84: ldr.w      pc, [pc, #0]
00815b88: str        r1, [r7, #0xc]
00815b8a: movs       r3, r0
00815b8c: ldr.w      pc, [pc, #0]
00815b90: str        r5, [r4, #0x48]
00815b92: movs       r0, r1
00815b94: ldr.w      pc, [pc, #0]
00815b98: adr        r6, #0x8c
00815b9a: movs       r6, r0
00815b9c: ldr.w      pc, [pc, #0]
00815ba0: strh       r3, [r4, r6]
00815ba2: movs       r0, r1
00815ba4: push       {r4, r5, r6, lr}
00815ba6: mov        r4, r0
00815ba8: sub        sp, #0x28
00815baa: ldr        r0, [pc, #0x7c]
00815bac: ldr        r6, [pc, #0x7c]
00815bae: str        r0, [r4]
00815bb0: mov        r1, r4
00815bb2: add.w      r0, r4, #8
00815bb6: bl         #0x815b5c
00815bba: add.w      r0, r4, #0x2800
00815bbe: movs       r1, #0
00815bc0: str        r1, [r0, #0xd8]!
00815bc4: str        r1, [r0, #4]
00815bc6: add.w      r0, r4, #0x2800
00815bca: adds       r0, #0xe0
00815bcc: bl         #0x815b64
00815bd0: add.w      r5, r4, #0x2940
00815bd4: mov        r0, r5
00815bd6: bl         #0x815b6c
00815bda: movw       r1, #0x66c0
00815bde: movs       r0, #0
00815be0: strb       r0, [r1, r4]
00815be2: movs       r1, #1
00815be4: mov        r0, r5
00815be6: bl         #0x815b74
00815bea: mov        r0, sp
00815bec: bl         #0x815b7c
00815bf0: movs       r1, #0
00815bf2: mov        r0, r6
00815bf4: bl         #0x815b84
00815bf8: mov        r1, r0
00815bfa: mov        r0, sp
00815bfc: bl         #0x815b8c
00815c00: movs       r1, #1
00815c02: mov        r0, r6
00815c04: bl         #0x815b84
00815c08: mov        r1, r0
00815c0a: mov        r0, sp
00815c0c: bl         #0x815b8c
00815c10: mov        r1, sp
00815c12: mov        r0, r5
00815c14: bl         #0x815b94
00815c18: movw       r1, #0x293c
00815c1c: movs       r0, #0
00815c1e: strb       r0, [r1, r4]
00815c20: add        sp, #0x28
00815c22: mov        r0, r4
00815c24: pop        {r4, r5, r6, pc}
00815c26: movs       r0, r0
00815c28: b          #0x815df4
00815c2a: lsls       r2, r0, #2
00815c2c: b          #0x816080
00815c2e: lsls       r1, r2, #2
00815c30: adds       r0, #8
00815c32: b.w        #0x815b9c
00815c36: movs       r0, r0
00815c38: push       {r3, r4, r5, lr}
00815c3a: mov        r4, r0
00815c3c: mov        r5, r1
00815c3e: movs       r0, #0xe
00815c40: bl         #0x803d40
00815c44: cbz        r0, #0x815c56
00815c46: bl         #0x803cf8
00815c4a: mov        r3, r5
00815c4c: addw       r2, pc, #0x60
00815c50: movs       r1, #0xe
00815c52: bl         #0x803d00
00815c56: movw       r0, #0x28d8
00815c5a: ldr        r0, [r0, r4]
00815c5c: cbnz       r0, #0x815c70
00815c5e: cbz        r5, #0x815c8a
00815c60: movw       r1, #0x293c
00815c64: strb       r0, [r1, r4]
00815c66: movw       r1, #0x66c1
00815c6a: movs       r0, #1
00815c6c: strb       r0, [r1, r4]
00815c6e: pop        {r0, r4, r5, pc}
00815c70: movs       r0, #0xe
00815c72: bl         #0x803d40
00815c76: cbz        r0, #0x815c8a
00815c78: bl         #0x803cf8
00815c7c: pop.w      {r3, r4, r5, lr}
00815c80: addw       r2, pc, #0x54
00815c84: movs       r1, #0xe
00815c86: b.w        #0x803d00
00815c8a: pop        {r0, r4, r5, pc}
00815c8c: movw       r3, #0x28d8
00815c90: ldr        r0, [r3, r0]
00815c92: cmp        r0, #0
00815c94: it         ne
00815c96: bne.w      #0x824904
00815c9a: bx         lr
00815c9c: movw       r2, #0x28d8
00815ca0: str        r1, [r2, r0]
00815ca2: movs       r1, #1
00815ca4: adds       r0, #8
00815ca6: b.w        #0x825054
00815caa: movs       r0, r0
00815cac: b          #0x815c9c
00815cae: movs       r0, r0
00815cb0: strb       r7, [r0, #0x15]
00815cb2: strb       r4, [r5, #1]
00815cb4: ldr        r5, [r1, #0x14]
00815cb6: strb       r3, [r4, #9]
00815cb8: cmp        r7, sp
00815cba: str        r6, [r5, #0x74]
00815cbc: subs       r2, #0x3a
00815cbe: str        r4, [r0, #0x54]
00815cc0: str        r4, [r5, #0x54]
00815cc2: str        r4, [r6, #0x54]
00815cc4: ldr        r7, [r1, #0x64]
00815cc6: ldr        r3, [r0, #4]
00815cc8: strb       r1, [r5, #1]
00815cca: ldr        r1, [r0, #0x14]
00815ccc: ldr        r4, [r4, #0x14]
00815cce: str        r6, [r5, #0x74]
00815cd0: movs       r5, #0x20
00815cd2: strb       r4, [r5, #0x15]
00815cd4: movs       r2, r1
00815cd6: movs       r0, r0
00815cd8: str        r4, [r0, #0x54]
00815cda: str        r4, [r5, #0x54]
00815cdc: str        r4, [r6, #0x54]
00815cde: ldr        r7, [r1, #0x64]
00815ce0: ldr        r3, [r0, #4]
00815ce2: strb       r1, [r5, #1]
00815ce4: ldr        r1, [r0, #0x14]
00815ce6: ldr        r4, [r4, #0x14]
00815ce8: str        r6, [r5, #0x74]
00815cea: subs       r2, #0x20
00815cec: str        r0, [r4, #0x30]
00815cee: ldr        r1, [r4, #0x64]
00815cf0: strb       r7, [r4, #0x10]
00815cf2: str        r0, [r4, #0x40]
00815cf4: ldr        r5, [r4, #0x44]
00815cf6: strb       r5, [r4, #0x11]
00815cf8: movs       r0, #0x65
00815cfa: ldr        r1, [r4, #0x14]
00815cfc: ldr        r4, [r4, #0x14]
00815cfe: str        r6, [r5, #0x74]
00815d00: str        r0, [r4, #0x20]
00815d02: str        r5, [r4, #0x34]
00815d04: strb       r1, [r4, #0x15]
00815d06: str        r3, [r6, #0x54]
00815d08: str        r0, [r4, #0x10]
00815d0a: ldr        r3, [r6, #0x14]
00815d0c: movs       r0, #0x63
00815d0e: strb       r1, [r5, #0xd]
00815d10: strb       r0, [r4, #8]
00815d12: ldr        r5, [r6, #0x64]
00815d14: ldr        r6, [r5, #0x14]
00815d16: str        r6, [r5, #0x74]
00815d18: lsrs       r6, r5, #8
00815d1a: movs       r0, r0
00815d1c: movw       r2, #0x66c1
00815d20: strb       r1, [r2, r0]
00815d22: bx         lr
00815d24: ldr        r2, [pc, #4]
00815d26: str        r1, [r2, r0]
00815d28: bx         lr
00815d2a: nop        
