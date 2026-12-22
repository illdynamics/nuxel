00864a40: add        r2, sp, r2
00864a42: movs       r1, #1
00864a44: add        r0, sp, r0
00864a46: bl         #0x863700
00864a4a: add        r0, sp, #0x2ac
00864a4c: bl         #0x8636e0
00864a50: movw       r3, #0xf04
00864a54: movw       r2, #0x117c
00864a58: add        r3, sp, r3
00864a5a: add        r2, sp, r2
00864a5c: movs       r1, #1
00864a5e: bl         #0x863700
00864a62: movw       r2, #0x117c
00864a66: movw       r0, #0xa14
00864a6a: add        r2, sp, r2
00864a6c: add        r1, sp, #0x2ac
00864a6e: add        r0, sp, r0
00864a70: bl         #0x863708
00864a74: movs       r6, #0
00864a76: add        r5, sp, #0x14
00864a78: add        r7, sp, #0x34
00864a7a: add        r4, sp, #0x14
00864a7c: b          #0x864adc
00864a7e: adds       r6, r6, #1
00864a80: movw       r0, #0x79c
00864a84: mov        r2, r6
00864a86: movs       r1, #1
00864a88: add        r0, sp, r0
00864a8a: bl         #0x8636f8
00864a8e: ldr        r1, [sp, #0x34]
00864a90: str        r1, [r0]
00864a92: movw       r0, #0x79c
00864a96: mov        r2, r6
00864a98: movs       r1, #2
00864a9a: add        r0, sp, r0
00864a9c: bl         #0x8636f8
00864aa0: ldr        r1, [r7, #4]
00864aa2: str        r1, [r0]
00864aa4: movw       r0, #0x79c
00864aa8: mov        r2, r6
00864aaa: movs       r1, #3
00864aac: add        r0, sp, r0
00864aae: bl         #0x8636f8
00864ab2: ldr        r1, [r7, #8]
00864ab4: str        r1, [r0]
00864ab6: movw       r0, #0x79c
00864aba: mov        r2, r6
00864abc: movs       r1, #4
00864abe: add        r0, sp, r0
00864ac0: bl         #0x8636f8
00864ac4: ldr        r1, [r7, #0xc]
00864ac6: str        r1, [r0]
00864ac8: movw       r0, #0x79c
00864acc: mov        r2, r6
00864ace: movs       r1, #5
00864ad0: add        r0, sp, r0
00864ad2: bl         #0x8636f8
00864ad6: ldr        r1, [r7, #0x10]
00864ad8: str        r1, [r0]
00864ada: adds       r5, r5, #4
00864adc: cmp        r6, sb
00864ade: bge        #0x864b04
00864ae0: movs       r0, #0
00864ae2: str        r0, [sp, #0x14]
00864ae4: str        r0, [r4, #4]
00864ae6: str        r0, [r4, #8]
00864ae8: str        r0, [r4, #0xc]
00864aea: str        r0, [r4, #0x10]
00864aec: vstr       s18, [r5]
00864af0: movw       r0, #0xa14
00864af4: add        r2, sp, #0x34
00864af6: add        r1, sp, #0x14
00864af8: add        r0, sp, r0
00864afa: bl         #0x863710
00864afe: cmp        r0, #0
00864b00: bne        #0x864a7e
00864b02: b          #0x864c56
00864b04: add        r0, sp, #0x34
00864b06: bl         #0x8636e0
00864b0a: movw       r2, #0x79c
00864b0e: movw       r1, #0xc8c
00864b12: add        r2, sp, r2
00864b14: add        r1, sp, r1
00864b16: bl         #0x863708
00864b1a: add        r0, sp, #0x3fc
00864b1c: movw       r1, #0x79c
00864b20: adds       r0, #0xff
00864b22: add        r2, sp, #0x34
00864b24: add        r1, sp, r1
00864b26: adds       r0, #0x29
00864b28: bl         #0x863708
00864b2c: add        r0, sp, #0x3fc
00864b2e: adds       r0, #0xff
00864b30: movs       r2, #1
00864b32: movs       r1, #1
00864b34: adds       r0, #0x29
00864b36: bl         #0x8636f8
00864b3a: vldr       s0, [r0]
00864b3e: bl         #0x850724
00864b42: add        r0, sp, #0x3fc
00864b44: adds       r0, #0xff
00864b46: vstr       s0, [r8, #0x34]
00864b4a: movs       r2, #2
00864b4c: movs       r1, #2
00864b4e: adds       r0, #0x29
00864b50: bl         #0x8636f8
00864b54: vldr       s0, [r0]
00864b58: bl         #0x850724
00864b5c: add        r0, sp, #0x3fc
00864b5e: adds       r0, #0xff
00864b60: vstr       s0, [r8, #0x38]
00864b64: movs       r2, #1
00864b66: movs       r1, #1
00864b68: adds       r0, #0x29
00864b6a: bl         #0x8636f8
00864b6e: mov        r5, r0
00864b70: add        r0, sp, #0x3fc
00864b72: adds       r0, #0xff
00864b74: movs       r2, #2
00864b76: movs       r1, #2
00864b78: adds       r0, #0x29
00864b7a: bl         #0x8636f8
00864b7e: vldr       s0, [r5]
00864b82: vldr       s1, [r0]
00864b86: vadd.f32   s0, s0, s1
00864b8a: bl         #0x850724
00864b8e: add        r0, sp, #0x3fc
00864b90: adds       r0, #0xff
00864b92: vstr       s0, [r8, #0x30]
00864b96: movs       r2, #3
00864b98: movs       r1, #3
00864b9a: adds       r0, #0x29
00864b9c: bl         #0x8636f8
00864ba0: vldr       s0, [r0]
00864ba4: bl         #0x850724
00864ba8: add        r0, sp, #0x3fc
00864baa: adds       r0, #0xff
00864bac: vstr       s0, [r8, #0x3c]
00864bb0: movs       r2, #4
00864bb2: movs       r1, #4
00864bb4: adds       r0, #0x29
00864bb6: bl         #0x8636f8
00864bba: vldr       s0, [r0]
00864bbe: bl         #0x850724
00864bc2: cmp.w      sb, #5
00864bc6: vstr       s0, [r8, #0x40]
00864bca: bne        #0x864be8
00864bcc: add        r0, sp, #0x3fc
00864bce: adds       r0, #0xff
00864bd0: movs       r2, #5
00864bd2: movs       r1, #5
00864bd4: adds       r0, #0x29
00864bd6: bl         #0x8636f8
00864bda: vldr       s0, [r0]
00864bde: bl         #0x850724
00864be2: vstr       s0, [r8, #0x44]
00864be6: b          #0x864bec
00864be8: vstr       s16, [r8, #0x44]
00864bec: cmp.w      fp, #0
00864bf0: it         ne
00864bf2: vldrne     s16, [pc, #0x80]
00864bf6: vmov.f32   s1, s16
00864bfa: vldr       s0, [r8, #0x30]
00864bfe: bl         #0x85077c
00864c02: vstr       s0, [r8, #0x30]
00864c06: vmov.f32   s1, s16
00864c0a: vldr       s0, [r8, #0x34]
00864c0e: bl         #0x85077c
00864c12: vstr       s0, [r8, #0x34]
00864c16: vmov.f32   s1, s16
00864c1a: vldr       s0, [r8, #0x38]
00864c1e: bl         #0x85077c
00864c22: vstr       s0, [r8, #0x38]
00864c26: vmov.f32   s1, s16
00864c2a: vldr       s0, [r8, #0x3c]
00864c2e: bl         #0x85077c
00864c32: vstr       s0, [r8, #0x3c]
00864c36: vmov.f32   s1, s16
00864c3a: vldr       s0, [r8, #0x40]
00864c3e: bl         #0x85077c
00864c42: vstr       s0, [r8, #0x40]
00864c46: vmov.f32   s1, s16
00864c4a: vldr       s0, [r8, #0x44]
00864c4e: bl         #0x85077c
00864c52: vstr       s0, [r8, #0x44]
00864c56: add.w      r0, sp, #0x1c00
00864c5a: mov        r1, r8
00864c5c: ldr.w      r0, [r0, #0xac]
00864c60: bl         #0x863718
00864c64: add        sp, #0x88
00864c66: add.w      sp, sp, #0x1c00
00864c6a: vpop       {d8, d9, d10, d11}
00864c6e: add        sp, #0xc
00864c70: pop.w      {r4, r5, r6, r7, r8, sb, sl, fp, pc}
00864c74: movs       r0, r0
00864c76: mvns       r0, r1
00864c78: movs       r0, r0
00864c7a: subs       r7, #0xf0
00864c7c: ldr        r7, [r0, #0x44]
00864c7e: str        r0, [r2, #0x54]
00864c80: ldr        r4, [r0, #0x74]
00864c82: strb       r0, [r6, #0xd]
00864c84: subs       r2, #0x3a
00864c86: str        r7, [r0, #0x54]
00864c88: add        r4, lr
00864c8a: strb       r7, [r5, #1]
00864c8c: movs       r0, #0x73
00864c8e: str        r3, [r4, #0x14]
00864c90: ldr        r4, [r5, #0x44]
00864c92: strb       r0, [r4, #0x10]
00864c94: movs       r0, #0x6f
00864c96: ldr        r7, [r0, #0x44]
00864c98: str        r0, [r2, #0x54]
00864c9a: ldr        r3, [r0, #0x74]
00864c9c: strb       r5, [r5, #1]
00864c9e: strb       r5, [r6, #0x11]
00864ca0: ldrh       r5, [r4, r1]
00864ca2: ldr        r0, [pc, #0x148]
00864ca4: str        r1, [r1, #0x64]
00864ca6: subs       r2, #0x3a
00864ca8: ldr        r3, [r0, #0x74]
00864caa: strb       r5, [r5, #1]
00864cac: strb       r5, [r6, #0x11]
00864cae: movs       r0, #0x65
00864cb0: str        r6, [r4, #0x14]
00864cb2: ldr        r1, [r5, #0x44]
00864cb4: str        r5, [r4, #0x44]
00864cb6: strb       r0, [r4, #0x1c]
00864cb8: strb       r1, [r5, #0x11]
00864cba: movs       r0, #0x68
00864cbc: str        r5, [r4, #0x40]
00864cbe: str        r0, [r4, #0x60]
00864cc0: strb       r7, [r5, #9]
00864cc2: movs       r5, #0x20
00864cc4: lsrs       r4, r4, #9
00864cc6: movs       r0, r0
00864cc8: push       {r4, lr}
00864cca: mov        r4, r1
00864ccc: bl         #0x808030
00864cd0: mov        r1, r4
00864cd2: pop.w      {r4, lr}
00864cd6: b.w        #0x808164
00864cda: movs       r0, r0
00864cdc: nop        
00864cde: nop        
00864ce0: push       {r4, lr}
00864ce2: mov        r4, r0
00864ce4: movs       r1, #1
00864ce6: bl         #0x864cc8
00864cea: ldrb.w     r0, [r4, #0x82c]
00864cee: cbz        r0, #0x864cfe
00864cf0: ldr        r0, [r4]
00864cf2: addw       r1, pc, #0x54
00864cf6: ldr        r3, [r0]
00864cf8: ldr        r3, [r3, #8]
00864cfa: movs       r2, #0x2f
00864cfc: blx        r3
00864cfe: movs       r0, #1
00864d00: strb.w     r0, [r4, #0x82c]
00864d04: pop        {r4, pc}
00864d06: movs       r0, r0
00864d08: nop        
00864d0a: nop        
00864d0c: push       {r3, r4, r5, lr}
00864d0e: mov        r4, r0
00864d10: addw       r5, r4, #0x828
00864d14: ldrb       r0, [r5, #4]
00864d16: cbnz       r0, #0x864d26
00864d18: ldr        r0, [r4]
00864d1a: addw       r1, pc, #0x2c
00864d1e: ldr        r3, [r0]
00864d20: ldr        r3, [r3, #8]
00864d22: movs       r2, #0x3c
00864d24: blx        r3
00864d26: movs       r0, #0
00864d28: strb       r0, [r5, #4]
00864d2a: add.w      r1, r4, #0x428
00864d2e: ldr        r0, [r4]
00864d30: ldr        r3, [r0]
00864d32: ldr        r2, [r5]
00864d34: ldr        r3, [r3, #0x10]
00864d36: uxth       r2, r2
00864d38: blx        r3
00864d3a: movs       r0, #0
00864d3c: str        r0, [r5]
00864d3e: movs       r1, #0
00864d40: mov        r0, r4
00864d42: pop.w      {r2, r4, r5, lr}
00864d46: b          #0x864cc8
00864d48: str        r0, [r6, #0x14]
00864d4a: str        r4, [r6, #0x34]
00864d4c: ldrsh      r0, [r5, r5]
00864d4e: strb       r2, [r6, #1]
00864d50: ldrsh      r3, [r4, r5]
00864d52: ldr        r5, [r4, #0x64]
00864d54: ldr        r7, [r4, #0x14]
00864d56: str        r6, [r5, #0x54]
00864d58: str        r6, [r5, #0x30]
00864d5a: strb       r0, [r6, #1]
00864d5c: movs       r0, r0
00864d5e: movs       r0, r0
00864d60: ldr.w      pc, [pc, #0]
00864d64: lsrs       r5, r3, #0x11
00864d66: movs       r2, r0
00864d68: ldr.w      pc, [pc, #0]
00864d6c: lsrs       r1, r3, #0xf
00864d6e: movs       r2, r0
00864d70: ldr.w      pc, [pc, #0]
00864d74: lsrs       r7, r3, #0xc
00864d76: movs       r2, r0
00864d78: push       {r3, r4, r5, lr}
00864d7a: mov        r4, r0
00864d7c: movs       r0, #0
00864d7e: cmp        r4, #2
00864d80: str        r0, [sp]
00864d82: bge        #0x864dce
00864d84: ldr        r5, [pc, #0x184]
00864d86: ldr        r0, [r5, #0x40]
00864d88: lsrs       r0, r0, #1
00864d8a: lsls       r0, r0, #1
00864d8c: str        r0, [r5, #0x40]
00864d8e: bl         #0x864d60
00864d92: ldr        r0, [r5, #0x48]
00864d94: orr        r0, r0, #1
00864d98: str        r0, [r5, #0x48]
00864d9a: ldr        r0, [r5, #0x40]
00864d9c: bic        r0, r0, #0x400000
00864da0: str        r0, [r5, #0x40]
00864da2: ldr        r0, [r5, #0x40]
00864da4: str        r0, [sp]
00864da6: ldr        r0, [sp]
00864da8: bic        r0, r0, #0x2000000
00864dac: str        r0, [sp]
00864dae: ldr        r0, [sp]
00864db0: orr.w      r0, r0, r4, lsl #25
00864db4: str        r0, [sp]
00864db6: ldr        r0, [sp]
00864db8: str        r0, [r5, #0x40]
00864dba: ldr        r0, [r5]
00864dbc: orr        r0, r0, #1
00864dc0: str        r0, [r5]
00864dc2: bl         #0x864d68
00864dc6: subs       r0, r0, #1
00864dc8: sbcs       r0, r0
00864dca: mvns       r0, r0
00864dcc: lsrs       r0, r0, #0x1f
00864dce: pop        {r1, r4, r5, pc}
00864dd0: push.w     {r4, r5, r6, r7, r8, sl, fp, lr}
00864dd4: mov        r6, r0
00864dd6: movs       r7, #1
00864dd8: cmp        r6, #0
00864dda: sub        sp, #8
00864ddc: beq.w      #0x864f06
00864de0: bl         #0x864d70
00864de4: ldr.w      r8, [pc, #0x124]
00864de8: add.w      sl, r0, #0x3e8
00864dec: ldr.w      r0, [r8, #0x40]
00864df0: orr        r0, r0, #4
00864df4: str.w      r0, [r8, #0x40]
00864df8: mov.w      fp, #0
00864dfc: ldr.w      r0, [r8, #0x50]
00864e00: orr        r0, r0, #1
00864e04: str.w      r0, [r8, #0x50]
00864e08: ldr.w      r0, [r8, #0x40]
00864e0c: orr        r0, r0, #0x400000
00864e10: str.w      r0, [r8, #0x40]
00864e14: movs       r0, #0xa
00864e16: bl         #0x800e90
00864e1a: ldr.w      r0, [r8, #0x40]
00864e1e: orr        r0, r0, #1
00864e22: str.w      r0, [r8, #0x40]
00864e26: bl         #0x80b444
00864e2a: mov        r4, r0
00864e2c: mov        r5, r1
00864e2e: ldr.w      r0, [r8]
00864e32: lsls       r0, r0, #0x1f
00864e34: bmi        #0x864e48
00864e36: bl         #0x80b444
00864e3a: subs       r0, r0, r4
00864e3c: sbcs       r1, r5
00864e3e: cmp        r1, fp
00864e40: bhi        #0x864e46
00864e42: cmp        r0, sl
00864e44: blo        #0x864e2e
00864e46: movs       r7, #0
00864e48: str.w      fp, [sp]
00864e4c: ldr.w      r0, [r8, #0x40]
00864e50: str        r0, [sp]
00864e52: ldr        r0, [sp]
00864e54: orr        r0, r0, #0x8000
00864e58: str        r0, [sp]
00864e5a: ldr        r0, [sp]
00864e5c: orr        r0, r0, #0x40
00864e60: str        r0, [sp]
00864e62: ldr        r0, [sp]
00864e64: bic        r0, r0, #0x80
00864e68: str        r0, [sp]
00864e6a: ldr        r0, [sp]
00864e6c: bic        r0, r0, #0x4000
00864e70: str        r0, [sp]
00864e72: ldr        r0, [sp]
00864e74: str.w      r0, [r8, #0x40]
00864e78: cbz        r7, #0x864ed8
00864e7a: ldr.w      r0, [r8, #8]
00864e7e: lsls       r1, r0, #0x14
00864e80: lsrs       r1, r1, #0x14
00864e82: strh       r1, [r6]
00864e84: movw       r0, #0x654
00864e88: smulbb     r1, r0, r1
00864e8c: movw       r2, #0x5dc
00864e90: sdiv       r1, r1, r2
00864e94: cmp.w      r1, #0x1000
00864e98: it         ge
00864e9a: movwge     r1, #0xfff
00864e9e: strh       r1, [r6]
00864ea0: ldr.w      r1, [r8, #0x40]
00864ea4: lsls       r1, r1, #0x1e
00864ea6: bpl        #0x864ed8
00864ea8: movs       r1, #0
00864eaa: ldr        r2, [pc, #0x64]
00864eac: movw       r3, #0xfff
00864eb0: movw       r5, #0x5dc
00864eb4: ldr.w      r4, [r2, r1, lsl #2]
00864eb8: lsls       r4, r4, #0x14
00864eba: lsrs       r4, r4, #0x14
00864ebc: strh       r4, [r6, #2]!
00864ec0: smulbb     r4, r0, r4
00864ec4: sdiv       r4, r4, r5
00864ec8: cmp.w      r4, #0x1000
00864ecc: it         ge
00864ece: movge      r4, r3
00864ed0: adds       r1, r1, #1
00864ed2: cmp        r1, #9
00864ed4: strh       r4, [r6]
00864ed6: blt        #0x864eb4
00864ed8: movs       r0, #1
00864eda: str.w      r0, [r8]
00864ede: bl         #0x864d68
00864ee2: cbnz       r0, #0x864ee6
00864ee4: movs       r7, #0
00864ee6: ldr.w      r0, [r8, #0x40]
00864eea: lsrs       r0, r0, #1
00864eec: lsls       r0, r0, #1
00864eee: str.w      r0, [r8, #0x40]
00864ef2: movs       r0, #0x64
00864ef4: bl         #0x800e90
00864ef8: ldr.w      r0, [r8, #0x50]
00864efc: lsrs       r0, r0, #1
00864efe: lsls       r0, r0, #1
00864f00: str.w      r0, [r8, #0x50]
00864f04: mov        r0, r7
00864f06: pop.w      {r1, r2, r4, r5, r6, r7, r8, sl, fp, pc}
00864f0a: movs       r0, r0
00864f0c: asrs       r0, r0, #0x20
00864f0e: ands       r0, r4
00864f10: asrs       r4, r1, #0x20
00864f12: ands       r0, r4
00864f14: ldr.w      pc, [pc, #0]
00864f18: ldrh       r1, [r5, #0x36]
00864f1a: movs       r1, r0
00864f1c: ldr.w      pc, [pc, #0]
00864f20: ldrh       r5, [r1, #0x2a]
00864f22: movs       r1, r0
00864f24: ldr.w      pc, [pc, #0]
00864f28: ldrh       r3, [r5, #0x28]
00864f2a: movs       r1, r0
00864f2c: ldr.w      pc, [pc, #0]
00864f30: str        r6, [sp, #0x304]
00864f32: movs       r1, r0
00864f34: ldr.w      pc, [pc, #0]
00864f38: ldrh       r3, [r1, #0x34]
00864f3a: movs       r1, r0
00864f3c: ldr.w      pc, [pc, #0]
00864f40: ldrh       r3, [r0, #0x2c]
00864f42: movs       r1, r0
00864f44: ldr.w      pc, [pc, #0]
00864f48: strb       r7, [r4, #2]
00864f4a: movs       r1, r0
00864f4c: ldr.w      pc, [pc, #0]
00864f50: strb       r3, [r6, #0x1f]
00864f52: movs       r1, r0
00864f54: ldr.w      pc, [pc, #0]
00864f58: strb       r3, [r3, #0x1a]
00864f5a: movs       r1, r0
00864f5c: ldr.w      pc, [pc, #0]
00864f60: ldrh       r3, [r2, #0x36]
00864f62: movs       r1, r0
00864f64: ldr.w      pc, [pc, #0]
00864f68: ldrh       r7, [r7, #0x34]
00864f6a: movs       r1, r0
00864f6c: ldr.w      pc, [pc, #0]
00864f70: ldrb       r3, [r5, #7]
00864f72: movs       r1, r0
00864f74: ldr.w      pc, [pc, #0]
00864f78: ldrh       r7, [r0, #0x3a]
00864f7a: movs       r1, r0
00864f7c: ldr.w      pc, [pc, #0]
00864f80: strb       r7, [r0, #4]
00864f82: movs       r1, r0
00864f84: ldr.w      pc, [pc, #0]
00864f88: ldrh       r5, [r0, r6]
00864f8a: movs       r1, r0
00864f8c: ldr.w      pc, [pc, #0]
00864f90: ldrh       r7, [r5, #0x22]
00864f92: movs       r1, r0
00864f94: ldr.w      pc, [pc, #0]
00864f98: strb       r5, [r0, #0x17]
00864f9a: movs       r1, r0
00864f9c: ldr.w      pc, [pc, #0]
00864fa0: strb       r5, [r0, #1]
00864fa2: movs       r1, r0
00864fa4: ldr.w      pc, [pc, #0]
00864fa8: ldrb       r1, [r2, #1]
00864faa: movs       r1, r0
00864fac: ldr.w      pc, [pc, #0]
00864fb0: ldrb       r3, [r2, #4]
00864fb2: movs       r1, r0
00864fb4: ldr.w      pc, [pc, #0]
00864fb8: strb       r7, [r4, #5]
00864fba: movs       r1, r0
00864fbc: ldr.w      pc, [pc, #0]
00864fc0: strb       r5, [r5, #9]
00864fc2: movs       r1, r0
00864fc4: ldr.w      pc, [pc, #0]
00864fc8: asrs       r3, r5, #0x14
00864fca: movs       r1, r0
00864fcc: ldr.w      pc, [pc, #0]
00864fd0: ldrh       r1, [r3, #0x32]
00864fd2: movs       r1, r0
00864fd4: ldr.w      pc, [pc, #0]
00864fd8: strb       r7, [r7, #7]
00864fda: movs       r1, r0
00864fdc: ldr.w      pc, [pc, #0]
00864fe0: ldrb       r3, [r4, #1]
00864fe2: movs       r1, r0
00864fe4: ldr.w      pc, [pc, #0]
00864fe8: asrs       r1, r6, #0x14
00864fea: movs       r1, r0
00864fec: movs       r1, #1
00864fee: and        r2, r0, #0x1f
00864ff2: lsls       r1, r2
00864ff4: ldr.w      r2, [pc, #0x69c]
00864ff8: b          #0x865008
00864ffa: movs       r0, r0
00864ffc: movs       r1, #1
00864ffe: and        r2, r0, #0x1f
00865002: lsls       r1, r2
00865004: ldr.w      r2, [pc, #0x690]
00865008: lsrs       r0, r0, #5
0086500a: str.w      r1, [r2, r0, lsl #2]
0086500e: bx         lr
00865010: movs       r1, #1
00865012: and        r2, r0, #0x1f
00865016: lsls       r1, r2
00865018: ldr.w      r2, [pc, #0x680]
0086501c: b          #0x865008
0086501e: movs       r0, r0
00865020: push.w     {r4, r5, r6, r7, r8, lr}
00865024: mov        r4, r0
00865026: cmp        r2, #0
00865028: mov        r8, r1
0086502a: ite        ne
0086502c: movne.w    r0, #0x3200000
00865030: moveq.w    r0, #0x1900000
00865034: bl         #0x8025c4
00865038: mov        r6, r0
0086503a: mov        r7, r1
0086503c: mov        r0, r4
0086503e: bl         #0x8025cc
00865042: mov        r4, r0
00865044: mov        r5, r1
00865046: mov        r0, r8
00865048: bl         #0x8025cc
0086504c: movs       r2, #0
0086504e: ldr.w      r3, [pc, #0x650]
00865052: bl         #0x8025ac
00865056: mov        r2, r4
00865058: mov        r3, r5
0086505a: bl         #0x8025b4
0086505e: movs       r2, #0
00865060: ldr.w      r3, [pc, #0x640]
00865064: bl         #0x8025ac
00865068: mov        r2, r0
0086506a: mov        r3, r1
0086506c: mov        r0, r6
0086506e: mov        r1, r7
00865070: bl         #0x808ce0
00865074: pop.w      {r4, r5, r6, r7, r8, lr}
00865078: b.w        #0x8125a0
0086507c: push       {r3, r4, r5, lr}
0086507e: mov        r4, r0
00865080: movs       r1, #1
00865082: movs       r0, #1
00865084: bl         #0x864f14
00865088: ldr.w      r5, [pc, #0x61c]
0086508c: ldr        r1, [r5, #0x24]
0086508e: ldr        r0, [r5, #0x20]
00865090: bl         #0x864f1c
00865094: ldr        r1, [r5, #0x64]
00865096: ldr        r0, [r5, #0x60]
00865098: bl         #0x864f24
0086509c: ands       r0, r4, #3
008650a0: itt        ne
008650a2: movne      r0, #7
008650a4: blne       #0x864f2c
008650a8: ldr.w      r0, [pc, #0x600]
008650ac: ldr        r1, [r0]
008650ae: and        r2, r4, #3
008650b2: orrs       r1, r2
008650b4: str        r1, [r0]
008650b6: pop        {r0, r4, r5, pc}
008650b8: push       {r7, lr}
008650ba: ands       r0, r0, #3
008650be: beq        #0x8650ca
008650c0: cmp        r0, #2
008650c2: beq        #0x8650ee
008650c4: cmp        r0, #3
008650c6: beq        #0x8650fc
008650c8: pop        {r0, pc}
008650ca: bl         #0x864f34
008650ce: ldr.w      r0, [pc, #0x5d8]
008650d2: ldrh       r0, [r0, #4]
008650d4: bl         #0x864f3c
008650d8: ldr.w      r0, [pc, #0x5d0]
008650dc: ldr        r1, [r0]
008650de: orr        r1, r1, #0x200000
008650e2: str        r1, [r0]
008650e4: ldr        r1, [r0, #0x28]
008650e6: orr        r1, r1, #0x28
008650ea: str        r1, [r0, #0x28]
008650ec: pop        {r0, pc}
008650ee: ldr.w      r0, [pc, #0x5b8]
008650f2: ldrh       r0, [r0, #4]
008650f4: pop.w      {r1, lr}
008650f8: b.w        #0x864f3c
008650fc: pop.w      {r1, lr}
00865100: ldr.w      r0, [pc, #0x5ac]
00865104: b.w        #0x864f34
00865108: push       {r4, lr}
0086510a: ldr.w      r4, [pc, #0x5a8]
0086510e: ldrb       r0, [r4]
00865110: cbz        r0, #0x865142
00865112: ldr.w      r0, [pc, #0x594]
00865116: ldrb       r0, [r0]
00865118: bl         #0x8650b8
0086511c: movs       r0, #0xe
0086511e: bl         #0x865010
00865122: ldr.w      r0, [pc, #0x594]
00865126: ldr.w      r1, [pc, #0x594]
0086512a: ldr        r0, [r0]
0086512c: ands       r0, r1
0086512e: ldr.w      r1, [pc, #0x590]
00865132: str        r0, [r1]
00865134: movs       r0, #0
00865136: strb       r0, [r4]
00865138: strb       r0, [r4, #1]
0086513a: movs       r0, #0xe
0086513c: pop.w      {r4, lr}
00865140: b          #0x864fec
00865142: pop        {r4, pc}
00865144: push       {r4, r5, r6, lr}
00865146: ldr.w      r4, [pc, #0x560]
0086514a: add.w      r0, r4, #0x58
0086514e: bl         #0x864f44
00865152: cbnz       r0, #0x865160
00865154: ldr.w      r5, [pc, #0x55c]
00865158: strb       r0, [r5]
0086515a: strb       r0, [r5, #1]
0086515c: movs       r0, #1
0086515e: pop        {r4, r5, r6, pc}
00865160: ldr.w      r6, [pc, #0x560]
00865164: ldr        r0, [r6, #0x20]
00865166: lsls       r0, r0, #0x10
00865168: beq        #0x865174
0086516a: movs       r1, #0xe4
0086516c: addw       r0, pc, #0x57c
00865170: bl         #0x80040c
00865174: ldr.w      r5, [pc, #0x53c]
00865178: movs       r0, #0
0086517a: strb       r0, [r5]
0086517c: bl         #0x8655b0
00865180: cbz        r0, #0x86519a
00865182: ldr        r0, [r6]
00865184: lsls       r0, r0, #0x10
00865186: bne        #0x86519a
00865188: bl         #0x8655dc
0086518c: cbz        r0, #0x86519a
0086518e: ldrb       r0, [r4]
00865190: cmp        r0, #3
00865192: bne        #0x86519e
00865194: bl         #0x864f4c
00865198: cbnz       r0, #0x86519e
0086519a: movs       r0, #0
0086519c: pop        {r4, r5, r6, pc}
0086519e: ldrb       r0, [r4]
008651a0: cmp        r0, #3
008651a2: itt        eq
008651a4: moveq      r1, #1
008651a6: bleq       #0x864f54
008651aa: movs       r0, #1
008651ac: strb       r0, [r5, #1]
008651ae: pop        {r4, r5, r6, pc}
008651b0: push       {r4, r5, r6, lr}
008651b2: ldr.w      r4, [pc, #0x4f4]
008651b6: add.w      r0, r4, #0x58
008651ba: bl         #0x864f44
008651be: cbnz       r0, #0x8651ca
008651c0: ldr.w      r0, [pc, #0x4f0]
008651c4: movs       r1, #0
008651c6: strb       r1, [r0]
008651c8: b          #0x865266
008651ca: ldr.w      r5, [pc, #0x4f4]
008651ce: ldr        r0, [r5, #0x44]
008651d0: lsls       r0, r0, #0x10
008651d2: beq        #0x8651e0
008651d4: movw       r1, #0x10b
008651d8: addw       r0, pc, #0x510
008651dc: bl         #0x80040c
008651e0: bl         #0x8655b0
008651e4: cbz        r0, #0x8651ec
008651e6: ldr        r0, [r5, #0x24]
008651e8: lsls       r0, r0, #0x10
008651ea: beq        #0x8651fc
008651ec: ldrb       r0, [r4]
008651ee: cmp        r0, #3
008651f0: itt        eq
008651f2: moveq      r1, #0
008651f4: bleq       #0x864f54
008651f8: movs       r0, #0
008651fa: pop        {r4, r5, r6, pc}
008651fc: movs       r0, #0xe
008651fe: bl         #0x864ffc
00865202: ldr        r0, [r5]
00865204: ldr.w      r6, [pc, #0x4b0]
00865208: ldr.w      r1, [pc, #0x4b0]
0086520c: ands       r0, r1
0086520e: str        r0, [r6]
00865210: ldr.w      r1, [pc, #0x4b4]
00865214: ldr        r0, [r5]
00865216: orrs       r0, r1
00865218: str        r0, [r5]
0086521a: movs       r0, #0
0086521c: bl         #0x864f5c
00865220: movs       r0, #0
00865222: bl         #0x864f64
00865226: ldr        r0, [r5, #0x18]
00865228: uxth       r0, r0
0086522a: str        r0, [r6, #8]
0086522c: ldr        r0, [r5, #0x14]
0086522e: uxth       r0, r0
00865230: str        r0, [r6, #4]
00865232: ldr        r0, [r5, #0x34]
00865234: uxth       r0, r0
00865236: str        r0, [r6, #0xc]
00865238: ldrb       r0, [r4]
0086523a: cmp        r0, #3
0086523c: bne        #0x86525c
0086523e: ldr.w      r0, [pc, #0x48c]
00865242: ldr        r0, [r0]
00865244: lsrs       r0, r0, #8
00865246: and        r0, r0, #1
0086524a: eor        r1, r0, #1
0086524e: movs       r0, #0
00865250: bl         #0x864f6c
00865254: movs       r1, #1
00865256: movs       r0, #1
00865258: bl         #0x864f6c
0086525c: ldr.w      r0, [pc, #0x454]
00865260: movs       r1, #1
00865262: strb       r1, [r0]
00865264: movs       r1, #0
00865266: strb       r1, [r0, #1]
00865268: movs       r0, #1
0086526a: pop        {r4, r5, r6, pc}
0086526c: push       {r3, r4, r5, lr}
0086526e: ldr.w      r4, [pc, #0x438]
00865272: ldr.w      r5, [pc, #0x440]
00865276: add.w      r0, r4, #0x58
0086527a: bl         #0x864f44
0086527e: cbnz       r0, #0x865284
00865280: strb       r0, [r5]
00865282: b          #0x865296
00865284: ldrb       r0, [r5]
00865286: cbnz       r0, #0x86529a
00865288: ldrb       r0, [r4]
0086528a: cmp        r0, #3
0086528c: itt        eq
0086528e: moveq      r1, #0
00865290: bleq       #0x864f54
00865294: movs       r0, #0
00865296: strb       r0, [r5, #1]
00865298: pop        {r0, r4, r5, pc}
0086529a: movs       r0, #0xe
0086529c: bl         #0x864ffc
008652a0: bl         #0x864f74
008652a4: movs       r0, #0
008652a6: bl         #0x864f5c
008652aa: movs       r0, #0
008652ac: bl         #0x864f64
008652b0: ldr.w      r5, [pc, #0x40c]
008652b4: ldr.w      r1, [pc, #0x410]
008652b8: ldr        r0, [r5]
008652ba: orrs       r0, r1
008652bc: str        r0, [r5]
008652be: ldrb       r0, [r4]
008652c0: bl         #0x86507c
008652c4: ldr.w      r0, [pc, #0x3f0]
008652c8: ldr        r1, [r0, #8]
008652ca: uxth       r1, r1
008652cc: str        r1, [r5, #0x18]
008652ce: ldr        r1, [r0, #4]
008652d0: uxth       r1, r1
008652d2: str        r1, [r5, #0x14]
008652d4: ldr        r0, [r0, #0xc]
008652d6: uxth       r0, r0
008652d8: str        r0, [r5, #0x34]
008652da: add.w      r0, r4, #0x58
008652de: bl         #0x864f7c
008652e2: add.w      r0, r4, #0x18
008652e6: b          #0x865658
008652e8: push       {r7, lr}
008652ea: bl         #0x864f74
008652ee: ldr.w      r0, [pc, #0x3e0]
008652f2: ldr.w      r1, [pc, #0x3e0]
008652f6: str        r1, [r0, #8]
008652f8: ldr.w      r1, [pc, #0x3dc]
008652fc: str        r1, [r0, #0x14]
008652fe: pop.w      {r1, lr}
00865302: b.w        #0x864f84
00865306: movs       r0, r0
00865308: push.w     {r4, r5, r6, r7, r8, lr}
0086530c: movs       r7, r0
0086530e: mov        r4, r1
00865310: it         ne
00865312: cmpne      r4, #0
00865314: mov        r5, r2
00865316: mov        r8, r3
00865318: beq        #0x865372
0086531a: cbz        r5, #0x865372
0086531c: ldrh       r1, [r4, #4]
0086531e: ldr        r0, [r4]
00865320: bl         #0x864f8c
00865324: cbz        r0, #0x865372
00865326: ldrh       r1, [r5, #4]
00865328: ldr        r0, [r5]
0086532a: bl         #0x864f8c
0086532e: cbz        r0, #0x865372
00865330: ldrb       r0, [r7]
00865332: cbz        r0, #0x865352
00865334: ldr        r1, [r7, #0x14]
00865336: cbnz       r1, #0x865372
00865338: cmp        r0, #3
0086533a: beq        #0x865366
0086533c: ldr.w      r6, [pc, #0x368]
00865340: add.w      r0, r6, #0x58
00865344: bl         #0x864f44
00865348: cbz        r0, #0x86537a
0086534a: mvn        r0, #1
0086534e: pop.w      {r4, r5, r6, r7, r8, pc}
00865352: ldr        r0, [r7, #0xc]
00865354: ldr.w      r1, [pc, #0x384]
00865358: sub.w      r0, r0, #0x2580
0086535c: cmp        r0, r1
0086535e: itt        hs
00865360: movhs.w    r0, #0xe1000
00865364: strhs      r0, [r7, #0xc]
00865366: add.w      r0, r7, #8
0086536a: bl         #0x864f94
0086536e: cmp        r0, #0
00865370: bne        #0x86533c
00865372: mov.w      r0, #-1
00865376: pop.w      {r4, r5, r6, r7, r8, pc}
0086537a: movs       r0, #0xe
0086537c: bl         #0x864ffc
00865380: bl         #0x864f74
00865384: vldmia     r7, {d0, d1, d2}
00865388: vstmia     r6, {d0, d1, d2}
0086538c: ldrb       r7, [r6]
0086538e: mov        r3, r8
00865390: movs       r2, #0
00865392: mov        r1, r4
00865394: add.w      r0, r6, #0x58
00865398: bl         #0x864f9c
0086539c: movs       r3, #0
0086539e: movs       r2, #1
008653a0: mov        r1, r5
008653a2: add.w      r0, r6, #0x18
008653a6: bl         #0x864f9c
008653aa: mov        r0, r7
008653ac: bl         #0x86507c
008653b0: mov        r0, r7
008653b2: bl         #0x8650b8
008653b6: movs       r4, #0x80
008653b8: cbnz       r7, #0x8653c0
008653ba: mov.w      r4, #0x280
008653be: b          #0x8653dc
008653c0: cmp        r7, #3
008653c2: bne        #0x8653dc
008653c4: ldrb       r1, [r6, #0x10]
008653c6: ldr        r4, [pc, #0x318]
008653c8: cmp        r1, #0xff
008653ca: itt        ne
008653cc: movne      r0, #3
008653ce: blne       #0x864fa4
008653d2: ldrb       r1, [r6, #0xa]
008653d4: movs       r2, #1
008653d6: movs       r0, #3
008653d8: bl         #0x864fac
008653dc: ldr        r0, [pc, #0x2e0]
008653de: ldr        r1, [r0]
008653e0: bics       r1, r4
008653e2: str        r1, [r0]
008653e4: movs       r0, #0xe
008653e6: bl         #0x864fec
008653ea: movs       r0, #0
008653ec: pop.w      {r4, r5, r6, r7, r8, pc}
008653f0: push       {r3, r4, r5, r6, r7, lr}
008653f2: mov        r4, r0
008653f4: mov        r5, r1
008653f6: mov        r6, r2
008653f8: bl         #0x809d88
008653fc: ldr        r7, [pc, #0x2a8]
008653fe: mov        r3, r6
00865400: mov        r2, r5
00865402: mov        r1, r4
00865404: add.w      r0, r7, #0x58
00865408: bl         #0x864fb4
0086540c: movs       r4, r0
0086540e: bne        #0x865422
00865410: ldr        r0, [r7, #0x58]
00865412: ubfx       r0, r0, #1, #1
00865416: cbz        r0, #0x865422
00865418: ldr        r0, [pc, #0x2a4]
0086541a: ldr        r1, [r0]
0086541c: bic        r1, r1, #0x102
00865420: str        r1, [r0]
00865422: bl         #0x809d90
00865426: mov        r0, r4
00865428: pop        {r1, r4, r5, r6, r7, pc}
0086542a: movs       r0, r0
0086542c: push       {r4, r5}
0086542e: ldr        r4, [pc, #0x278]
00865430: ldr        r3, [r4, #0x58]
00865432: ubfx       r3, r3, #1, #1
00865436: cbz        r3, #0x865442
00865438: ldr        r3, [pc, #0x284]
0086543a: ldr        r5, [r3]
0086543c: bic        r5, r5, #0x102
00865440: str        r5, [r3]
00865442: mov        r3, r2
00865444: mov        r2, r1
00865446: mov        r1, r0
00865448: add.w      r0, r4, #0x58
0086544c: pop        {r4, r5}
0086544e: b.w        #0x864fbc
00865452: movs       r0, r0
00865454: push       {r2, r3, r4, r5, r6, lr}
00865456: bl         #0x864fc4
0086545a: ldr        r4, [pc, #0x264]
0086545c: ldr        r1, [pc, #0x25c]
0086545e: ldr        r0, [r4, #4]
00865460: ldr        r2, [r4]
00865462: ands       r0, r1
00865464: ands       r1, r2
00865466: movw       r2, #0x113
0086546a: ands       r2, r0
0086546c: bics       r0, r1
0086546e: orr.w      r5, r2, r0
00865472: cbz        r2, #0x86547a
00865474: ldr        r0, [r4]
00865476: orrs       r0, r2
00865478: str        r0, [r4]
0086547a: ldr        r0, [pc, #0x268]
0086547c: ldr        r2, [r0]
0086547e: movs       r0, r2
00865480: itt        ne
00865482: movne      r0, r5
00865484: blxne      r2
00865486: lsls       r0, r5, #0x16
00865488: ldr        r6, [pc, #0x21c]
0086548a: bpl        #0x86551e
0086548c: ldr        r0, [r4]
0086548e: orr        r0, r0, #0x200
00865492: str        r0, [r4]
00865494: ldr        r0, [r4, #0x70]
00865496: and        r0, r0, #3
0086549a: cmp        r0, #3
0086549c: strb       r0, [r6]
0086549e: bne        #0x8654e2
008654a0: ldrb       r0, [r6, #0xa]
008654a2: bl         #0x864fcc
008654a6: ldr        r0, [r4]
008654a8: bic        r0, r0, #0x20000
008654ac: str        r0, [r4]
008654ae: ldrb       r1, [r6, #0x10]
008654b0: cmp        r1, #0xff
008654b2: itt        ne
008654b4: movne      r0, #3
008654b6: blne       #0x864fa4
008654ba: ldrb       r1, [r6, #0xa]
008654bc: movs       r2, #1
008654be: movs       r0, #3
008654c0: bl         #0x864fac
008654c4: ldr        r0, [r4, #0x78]
008654c6: lsls       r2, r0, #0xc
008654c8: lsrs       r2, r2, #0xc
008654ca: lsls       r0, r2, #0x13
008654cc: ubfx       r1, r2, #0xd, #6
008654d0: lsrs       r0, r0, #0x13
008654d2: lsrs       r2, r2, #0x13
008654d4: subs       r2, r2, #1
008654d6: sbcs       r2, r2
008654d8: mvns       r2, r2
008654da: lsrs       r2, r2, #0x1f
008654dc: bl         #0x865020
008654e0: str        r0, [r6, #0xc]
008654e2: ldr        r1, [r6, #0x14]
008654e4: movs       r0, r1
008654e6: beq        #0x86551e
008654e8: ldrb       r0, [r6]
008654ea: strb.w     r0, [sp]
008654ee: cmp        r0, #3
008654f0: bne        #0x865512
008654f2: ldr        r0, [r4, #0x74]
008654f4: lsls       r0, r0, #0x14
008654f6: lsrs       r0, r0, #0x14
008654f8: strh.w     r0, [sp, #2]
008654fc: ldr        r0, [r4, #0x74]
008654fe: lsls       r0, r0, #8
00865500: lsrs       r0, r0, #0x14
00865502: strh.w     r0, [sp, #4]
00865506: ldr        r0, [r4, #0x70]
00865508: lsls       r0, r0, #0xf
0086550a: lsrs       r0, r0, #0x11
0086550c: strh.w     r0, [sp, #6]
00865510: b          #0x86551a
00865512: movs       r0, #0
00865514: strh.w     r0, [sp, #2]
00865518: str        r0, [sp, #4]
0086551a: mov        r0, sp
0086551c: blx        r1
0086551e: movw       r0, #0x103
00865522: tst        r5, r0
00865524: itt        ne
00865526: addne.w    r0, r6, #0x58
0086552a: blne       #0x864fd4
0086552e: tst.w      r5, #0x90
00865532: itt        ne
00865534: addne.w    r0, r6, #0x18
00865538: blne       #0x864fd4
0086553c: lsls       r0, r5, #0xe
0086553e: bpl        #0x86555a
00865540: ldrb       r0, [r6]
00865542: cmp        r0, #3
00865544: bne        #0x86555a
00865546: ldrb       r0, [r6, #0x10]
00865548: cmp        r0, #0xff
0086554a: beq        #0x86555a
0086554c: ldr        r0, [r4, #0x44]
0086554e: lsls       r0, r0, #0x10
00865550: bne        #0x86555a
00865552: movs       r1, #0
00865554: movs       r0, #3
00865556: bl         #0x864fdc
0086555a: str        r5, [r4, #4]
0086555c: bl         #0x864fe4
00865560: pop        {r0, r1, r4, r5, r6, pc}
00865562: movs       r0, r0
00865564: push       {r7, lr}
00865566: movs       r0, #1
00865568: ldr        r2, [pc, #0x154]
0086556a: cbnz       r1, #0x865574
0086556c: ldr        r1, [r2, #0x44]
0086556e: lsls       r1, r1, #0x10
00865570: bne        #0x8655ac
00865572: b          #0x8655aa
00865574: cmn.w      r1, #1
00865578: beq        #0x865594
0086557a: uxth       r3, r1
0086557c: str        r3, [r2, #0x34]
0086557e: ldr        r3, [r2]
00865580: bic        r3, r3, #0x10
00865584: str        r3, [r2]
00865586: ldr        r3, [r2, #0x44]
00865588: uxth       r3, r3
0086558a: cmp        r1, r3
0086558c: bhs        #0x865594
0086558e: ldr        r1, [r2, #4]
00865590: lsls       r1, r1, #0x1b
00865592: bpl        #0x8655ac
00865594: ldr        r0, [r2]
00865596: orr        r0, r0, #0x10
0086559a: str        r0, [r2]
0086559c: movs       r0, #0
0086559e: str        r0, [r2, #0x34]
008655a0: movs       r0, #0x10
008655a2: str        r0, [r2, #4]
008655a4: movs       r0, #0xe
008655a6: bl         #0x865010
008655aa: movs       r0, #0
008655ac: pop        {r1, pc}
008655ae: movs       r0, r0
008655b0: ldr        r1, [pc, #0xf4]
008655b2: ldrb       r1, [r1]
008655b4: movs       r0, #0
008655b6: cmp        r1, #1
008655b8: beq        #0x8655ca
008655ba: blo        #0x8655cc
008655bc: cmp        r1, #3
008655be: beq        #0x8655c6
008655c0: it         lo
008655c2: movlo      r0, #4
008655c4: b          #0x8655cc
008655c6: movs       r0, #2
008655c8: b          #0x8655cc
008655ca: movs       r0, #1
008655cc: ldr        r1, [pc, #0x118]
008655ce: ldr        r1, [r1]
008655d0: ands       r1, r0
008655d2: cmp        r1, r0
008655d4: ite        eq
008655d6: moveq      r0, #1
008655d8: movne      r0, #0
008655da: bx         lr
008655dc: ldr        r1, [pc, #0xc8]
008655de: ldrb       r1, [r1]
008655e0: movs       r0, #0
008655e2: cmp        r1, #1
008655e4: beq        #0x8655f6
008655e6: blo        #0x8655f8
008655e8: cmp        r1, #3
008655ea: beq        #0x8655f2
008655ec: it         lo
008655ee: movlo      r0, #4
008655f0: b          #0x8655f8
008655f2: movs       r0, #2
008655f4: b          #0x8655f8
008655f6: movs       r0, #1
008655f8: ldr        r1, [pc, #0xec]
008655fa: ldr        r1, [r1]
008655fc: ands       r1, r0
008655fe: cmp        r1, r0
00865600: ite        eq
00865602: moveq      r0, #1
00865604: movne      r0, #0
00865606: bx         lr
00865608: push       {r3, r4, r5, lr}
0086560a: movs       r0, #0xe
0086560c: bl         #0x864ffc
00865610: bl         #0x864f74
00865614: movs       r0, #0
00865616: bl         #0x864f5c
0086561a: movs       r0, #0
0086561c: bl         #0x864f64
00865620: ldr        r4, [pc, #0x9c]
00865622: ldr        r1, [pc, #0xa4]
00865624: ldr        r0, [r4]
00865626: ldr        r5, [pc, #0x80]
00865628: orrs       r0, r1
0086562a: str        r0, [r4]
0086562c: ldrb       r0, [r5]
0086562e: bl         #0x86507c
00865632: ldrb       r0, [r5]
00865634: bl         #0x8650b8
00865638: ldr        r0, [pc, #0x7c]
0086563a: ldr        r1, [r0, #8]
0086563c: uxth       r1, r1
0086563e: str        r1, [r4, #0x18]
00865640: ldr        r1, [r0, #4]
00865642: uxth       r1, r1
00865644: str        r1, [r4, #0x14]
00865646: ldr        r0, [r0, #0xc]
00865648: uxth       r0, r0
0086564a: str        r0, [r4, #0x34]
0086564c: add.w      r0, r5, #0x58
00865650: bl         #0x864f7c
00865654: add.w      r0, r5, #0x18
00865658: pop.w      {r1, r4, r5, lr}
0086565c: b.w        #0x864f7c
00865660: push       {r3, r4, r5, lr}
00865662: ldr        r4, [pc, #0x44]
00865664: add.w      r0, r4, #0x58
00865668: bl         #0x864f44
0086566c: cbz        r0, #0x865690
0086566e: movs       r0, #0xe
00865670: bl         #0x864ffc
00865674: ldr        r5, [pc, #0x3c]
00865676: ldrb       r0, [r5]
00865678: cbz        r0, #0x86567e
0086567a: bl         #0x865608
0086567e: ldrb       r0, [r5, #1]
00865680: cbz        r0, #0x86568e
00865682: ldrb       r0, [r4]
00865684: cmp        r0, #3
00865686: itt        eq
00865688: moveq      r1, #0
0086568a: bleq       #0x864f54
0086568e: movs       r0, #1
00865690: pop        {r1, r4, r5, pc}
00865692: movs       r0, r0
00865694: b          #0x865898
00865696: b          #0x86569a
00865698: b          #0x86599c
0086569a: b          #0x86569e
0086569c: b          #0x865ba0
0086569e: b          #0x8656a2
008656a0: movs       r0, r0
008656a2: subs       r7, #0x90
008656a4: movs       r0, r0
008656a6: ands       r0, r6
008656a8: cbz        r0, #0x8656e0
008656aa: lsls       r1, r2, #2
008656ac: lsls       r0, r4
008656ae: ands       r0, r2
008656b0: cbz        r0, #0x8656ea
008656b2: lsls       r1, r2, #2
008656b4: cmp        r1, #0xce
008656b6: lsls       r1, r2, #2
008656b8: stm        r5!, {r2, r3, r6, r7}
008656ba: lsls       r1, r2, #2
