00864860: asrs     r4, r7, #1
00864862: movs     r2, #1
00864864: mov      r1, r7
00864866: add      r0, sp, r0
00864868: bl       #0x8636f8
0086486c: movs     r2, #2
0086486e: vstr     s19, [r0]
00864872: movw     r0, #0x117c
00864876: mov      r1, r7
00864878: add      r0, sp, r0
0086487a: bl       #0x8636f8
0086487e: movs     r2, #3
00864880: vstr     s20, [r0]
00864884: movw     r0, #0x117c
00864888: mov      r1, r7
0086488a: add      r0, sp, r0
0086488c: bl       #0x8636f8
00864890: movs     r2, #4
00864892: vstr     s21, [r0]
00864896: movw     r0, #0x117c
0086489a: mov      r1, r7
0086489c: add      r0, sp, r0
0086489e: bl       #0x8636f8
008648a2: movs     r2, #5
008648a4: vstr     s22, [r0]
008648a8: movw     r0, #0x117c
008648ac: mov      r1, r7
008648ae: add      r0, sp, r0
008648b0: bl       #0x8636f8
008648b4: cmp.w    fp, #0
008648b8: vstr     s23, [r0]
008648bc: movw     r0, #0xf04
008648c0: mov      r2, r7
008648c2: mov      r1, r7
008648c4: add      r0, sp, r0
008648c6: beq      #0x8648fc
008648c8: bl       #0x8636f8
008648cc: mov      sl, r0
008648ce: vldr     d0, [r6]
008648d2: vmov     r2, r3, d0
008648d6: vmov     r0, r1, d0
008648da: bl       #0x8025ac
008648de: mov      r2, r0
008648e0: mov      r3, r1
008648e2: movs     r0, #0
008648e4: ldr      r1, [pc, #0x390]
008648e6: bl       #0x808ce0
008648ea: bl       #0x803ce8
008648ee: str.w    r0, [sl]
008648f2: b        #0x864904
008648f4: movs     r0, r0
008648f6: add      sl, pc
008648f8: movs     r0, r0
008648fa: cmn      r6, r0
008648fc: bl       #0x8636f8
00864900: vstr     s18, [r0]
00864904: adds     r7, r7, #1
00864906: adds     r6, #0x30
00864908: cmp      r5, r7
0086490a: bge.w    #0x8647dc
0086490e: movw     r0, #0x117c
00864912: movs     r2, #5
00864914: mov      r1, r5
00864916: add      r0, sp, r0
00864918: bl       #0x8644d8
0086491c: cmp      r4, #0
0086491e: beq      #0x8649d2
00864920: cmp      r5, #0xc
00864922: bge      #0x8649d2
00864924: movw     r0, #0x117c
00864928: add      r0, sp, r0
0086492a: bl       #0x8644e0
0086492e: movw     r0, #0x117c
00864932: add      r0, sp, r0
00864934: bl       #0x8644e8
00864938: mov      r5, r0
0086493a: movw     r0, #0x117c
0086493e: movs     r2, #1
00864940: mov      r1, r5
00864942: add      r0, sp, r0
00864944: bl       #0x8636f8
00864948: movs     r1, #0
0086494a: str      r1, [r0]
0086494c: movw     r0, #0x117c
00864950: movs     r2, #2
00864952: mov      r1, r5
00864954: add      r0, sp, r0
00864956: bl       #0x8636f8
0086495a: movs     r1, #0
0086495c: str      r1, [r0]
0086495e: movw     r0, #0x117c
00864962: movs     r2, #3
00864964: mov      r1, r5
00864966: add      r0, sp, r0
00864968: bl       #0x8636f8
0086496c: vmov.f32 s0, #1.000000e+01
00864970: vdiv.f32 s0, s0, s17
00864974: vstr     s0, [r0]
00864978: movw     r0, #0x117c
0086497c: movs     r2, #4
0086497e: mov      r1, r5
00864980: add      r0, sp, r0
00864982: bl       #0x8636f8
00864986: movs     r1, #0
00864988: str      r1, [r0]
0086498a: movw     r0, #0x117c
0086498e: movs     r2, #5
00864990: mov      r1, r5
00864992: add      r0, sp, r0
00864994: bl       #0x8636f8
00864998: movs     r1, #0
0086499a: str      r1, [r0]
0086499c: cmp.w    fp, #0
008649a0: movw     r0, #0xf04
008649a4: mov      r2, r5
008649a6: mov      r1, r5
008649a8: add      r0, sp, r0
008649aa: beq      #0x8649ca
008649ac: bl       #0x8636f8
008649b0: vmul.f32 s0, s17, s17
008649b4: vmov.f32 s1, #1.000000e+00
008649b8: vdiv.f32 s0, s1, s0
008649bc: vstr     s0, [r0]
008649c0: movw     r0, #0x117c
008649c4: movs     r2, #3
008649c6: mov      r1, r5
008649c8: add      r0, sp, r0
008649ca: bl       #0x8636f8
008649ce: vstr     s18, [r0]
008649d2: add.w    r0, sp, #0x1c00
008649d6: movs     r1, #0
008649d8: ldr.w    r0, [r0, #0xe4]
008649dc: bl       #0x85a574
008649e0: cbz      r0, #0x8649fe
008649e2: movw     r0, #0x117c
008649e6: add      r0, sp, r0
008649e8: bl       #0x8644e8
008649ec: mov      r1, r0
008649ee: movw     r0, #0x117c
008649f2: movs     r2, #4
008649f4: add      r0, sp, r0
008649f6: bl       #0x8644d8
008649fa: mov.w    sb, #4
008649fe: movw     r0, #0xc8c
00864a02: add      r0, sp, r0
00864a04: bl       #0x8636e0
00864a08: movw     r0, #0xa14
00864a0c: mov      r2, sb
00864a0e: mov      r1, sb
00864a10: add      r0, sp, r0
00864a12: bl       #0x8636d0
00864a16: movw     r0, #0x79c
00864a1a: mov      r2, sb
00864a1c: mov      r1, sb
00864a1e: add      r0, sp, r0
00864a20: bl       #0x8636d0
00864a24: add      r0, sp, #0x3fc
00864a26: adds     r0, #0xff
00864a28: mov      r2, sb
00864a2a: mov      r1, sb
00864a2c: adds     r0, #0x29
00864a2e: bl       #0x8636d0
00864a32: movw     r3, #0x117c
00864a36: movw     r2, #0x117c
00864a3a: movw     r0, #0xc8c
00864a3e: add      r3, sp, r3
00864a40: add      r2, sp, r2
00864a42: movs     r1, #1
00864a44: add      r0, sp, r0
00864a46: bl       #0x863700
00864a4a: add      r0, sp, #0x2ac
00864a4c: bl       #0x8636e0
00864a50: movw     r3, #0xf04
00864a54: movw     r2, #0x117c
00864a58: add      r3, sp, r3
00864a5a: add      r2, sp, r2
00864a5c: movs     r1, #1
00864a5e: bl       #0x863700
00864a62: movw     r2, #0x117c
00864a66: movw     r0, #0xa14
00864a6a: add      r2, sp, r2
00864a6c: add      r1, sp, #0x2ac
00864a6e: add      r0, sp, r0
00864a70: bl       #0x863708
00864a74: movs     r6, #0
00864a76: add      r5, sp, #0x14
00864a78: add      r7, sp, #0x34
00864a7a: add      r4, sp, #0x14
00864a7c: b        #0x864adc
00864a7e: adds     r6, r6, #1
00864a80: movw     r0, #0x79c
00864a84: mov      r2, r6
00864a86: movs     r1, #1
00864a88: add      r0, sp, r0
00864a8a: bl       #0x8636f8
00864a8e: ldr      r1, [sp, #0x34]
00864a90: str      r1, [r0]
00864a92: movw     r0, #0x79c
00864a96: mov      r2, r6
00864a98: movs     r1, #2
00864a9a: add      r0, sp, r0
00864a9c: bl       #0x8636f8
00864aa0: ldr      r1, [r7, #4]
00864aa2: str      r1, [r0]
00864aa4: movw     r0, #0x79c
00864aa8: mov      r2, r6
00864aaa: movs     r1, #3
00864aac: add      r0, sp, r0
00864aae: bl       #0x8636f8
00864ab2: ldr      r1, [r7, #8]
00864ab4: str      r1, [r0]
00864ab6: movw     r0, #0x79c
00864aba: mov      r2, r6
00864abc: movs     r1, #4
00864abe: add      r0, sp, r0
00864ac0: bl       #0x8636f8
00864ac4: ldr      r1, [r7, #0xc]
00864ac6: str      r1, [r0]
00864ac8: movw     r0, #0x79c
00864acc: mov      r2, r6
00864ace: movs     r1, #5
00864ad0: add      r0, sp, r0
00864ad2: bl       #0x8636f8
00864ad6: ldr      r1, [r7, #0x10]
00864ad8: str      r1, [r0]
00864ada: adds     r5, r5, #4
00864adc: cmp      r6, sb
00864ade: bge      #0x864b04
00864ae0: movs     r0, #0
00864ae2: str      r0, [sp, #0x14]
00864ae4: str      r0, [r4, #4]
00864ae6: str      r0, [r4, #8]
00864ae8: str      r0, [r4, #0xc]
00864aea: str      r0, [r4, #0x10]
00864aec: vstr     s18, [r5]
00864af0: movw     r0, #0xa14
00864af4: add      r2, sp, #0x34
00864af6: add      r1, sp, #0x14
00864af8: add      r0, sp, r0
00864afa: bl       #0x863710
00864afe: cmp      r0, #0
00864b00: bne      #0x864a7e
00864b02: b        #0x864c56
00864b04: add      r0, sp, #0x34
00864b06: bl       #0x8636e0
00864b0a: movw     r2, #0x79c
00864b0e: movw     r1, #0xc8c
00864b12: add      r2, sp, r2
00864b14: add      r1, sp, r1
00864b16: bl       #0x863708
00864b1a: add      r0, sp, #0x3fc
00864b1c: movw     r1, #0x79c
00864b20: adds     r0, #0xff
00864b22: add      r2, sp, #0x34
00864b24: add      r1, sp, r1
00864b26: adds     r0, #0x29
00864b28: bl       #0x863708
00864b2c: add      r0, sp, #0x3fc
00864b2e: adds     r0, #0xff
00864b30: movs     r2, #1
00864b32: movs     r1, #1
00864b34: adds     r0, #0x29
00864b36: bl       #0x8636f8
00864b3a: vldr     s0, [r0]
00864b3e: bl       #0x850724
00864b42: add      r0, sp, #0x3fc
00864b44: adds     r0, #0xff
00864b46: vstr     s0, [r8, #0x34]
00864b4a: movs     r2, #2
00864b4c: movs     r1, #2
00864b4e: adds     r0, #0x29
00864b50: bl       #0x8636f8
00864b54: vldr     s0, [r0]
00864b58: bl       #0x850724
00864b5c: add      r0, sp, #0x3fc
00864b5e: adds     r0, #0xff
00864b60: vstr     s0, [r8, #0x38]
00864b64: movs     r2, #1
00864b66: movs     r1, #1
00864b68: adds     r0, #0x29
00864b6a: bl       #0x8636f8
00864b6e: mov      r5, r0
00864b70: add      r0, sp, #0x3fc
00864b72: adds     r0, #0xff
00864b74: movs     r2, #2
00864b76: movs     r1, #2
00864b78: adds     r0, #0x29
00864b7a: bl       #0x8636f8
00864b7e: vldr     s0, [r5]
00864b82: vldr     s1, [r0]
00864b86: vadd.f32 s0, s0, s1
00864b8a: bl       #0x850724
00864b8e: add      r0, sp, #0x3fc
00864b90: adds     r0, #0xff
00864b92: vstr     s0, [r8, #0x30]
00864b96: movs     r2, #3
00864b98: movs     r1, #3
00864b9a: adds     r0, #0x29
00864b9c: bl       #0x8636f8
00864ba0: vldr     s0, [r0]
00864ba4: bl       #0x850724
00864ba8: add      r0, sp, #0x3fc
00864baa: adds     r0, #0xff
00864bac: vstr     s0, [r8, #0x3c]
00864bb0: movs     r2, #4
00864bb2: movs     r1, #4
00864bb4: adds     r0, #0x29
00864bb6: bl       #0x8636f8
00864bba: vldr     s0, [r0]
00864bbe: bl       #0x850724
00864bc2: cmp.w    sb, #5
00864bc6: vstr     s0, [r8, #0x40]
00864bca: bne      #0x864be8
00864bcc: add      r0, sp, #0x3fc
00864bce: adds     r0, #0xff
00864bd0: movs     r2, #5
00864bd2: movs     r1, #5
00864bd4: adds     r0, #0x29
00864bd6: bl       #0x8636f8
00864bda: vldr     s0, [r0]
00864bde: bl       #0x850724
00864be2: vstr     s0, [r8, #0x44]
00864be6: b        #0x864bec
00864be8: vstr     s16, [r8, #0x44]
00864bec: cmp.w    fp, #0
00864bf0: it       ne
00864bf2: vldrne   s16, [pc, #0x80]
00864bf6: vmov.f32 s1, s16
00864bfa: vldr     s0, [r8, #0x30]
00864bfe: bl       #0x85077c
00864c02: vstr     s0, [r8, #0x30]
00864c06: vmov.f32 s1, s16
00864c0a: vldr     s0, [r8, #0x34]
00864c0e: bl       #0x85077c
00864c12: vstr     s0, [r8, #0x34]
00864c16: vmov.f32 s1, s16
00864c1a: vldr     s0, [r8, #0x38]
00864c1e: bl       #0x85077c
00864c22: vstr     s0, [r8, #0x38]
00864c26: vmov.f32 s1, s16
00864c2a: vldr     s0, [r8, #0x3c]
00864c2e: bl       #0x85077c
00864c32: vstr     s0, [r8, #0x3c]
00864c36: vmov.f32 s1, s16
00864c3a: vldr     s0, [r8, #0x40]
00864c3e: bl       #0x85077c
00864c42: vstr     s0, [r8, #0x40]
00864c46: vmov.f32 s1, s16
00864c4a: vldr     s0, [r8, #0x44]
00864c4e: bl       #0x85077c
00864c52: vstr     s0, [r8, #0x44]
00864c56: add.w    r0, sp, #0x1c00
00864c5a: mov      r1, r8
00864c5c: ldr.w    r0, [r0, #0xac]
00864c60: bl       #0x863718
00864c64: add      sp, #0x88
00864c66: add.w    sp, sp, #0x1c00
00864c6a: vpop     {d8, d9, d10, d11}
00864c6e: add      sp, #0xc
00864c70: pop.w    {r4, r5, r6, r7, r8, sb, sl, fp, pc}
00864c74: movs     r0, r0
00864c76: mvns     r0, r1
00864c78: movs     r0, r0
00864c7a: subs     r7, #0xf0
00864c7c: ldr      r7, [r0, #0x44]
00864c7e: str      r0, [r2, #0x54]
00864c80: ldr      r4, [r0, #0x74]
00864c82: strb     r0, [r6, #0xd]
00864c84: subs     r2, #0x3a
00864c86: str      r7, [r0, #0x54]
00864c88: add      r4, lr
00864c8a: strb     r7, [r5, #1]
00864c8c: movs     r0, #0x73
00864c8e: str      r3, [r4, #0x14]
00864c90: ldr      r4, [r5, #0x44]
00864c92: strb     r0, [r4, #0x10]
00864c94: movs     r0, #0x6f
00864c96: ldr      r7, [r0, #0x44]
00864c98: str      r0, [r2, #0x54]
00864c9a: ldr      r3, [r0, #0x74]
00864c9c: strb     r5, [r5, #1]
00864c9e: strb     r5, [r6, #0x11]
00864ca0: ldrh     r5, [r4, r1]
00864ca2: ldr      r0, [pc, #0x148]
00864ca4: str      r1, [r1, #0x64]
00864ca6: subs     r2, #0x3a
00864ca8: ldr      r3, [r0, #0x74]
00864caa: strb     r5, [r5, #1]
00864cac: strb     r5, [r6, #0x11]
00864cae: movs     r0, #0x65
00864cb0: str      r6, [r4, #0x14]
00864cb2: ldr      r1, [r5, #0x44]
00864cb4: str      r5, [r4, #0x44]
00864cb6: strb     r0, [r4, #0x1c]
00864cb8: strb     r1, [r5, #0x11]
00864cba: movs     r0, #0x68
00864cbc: str      r5, [r4, #0x40]
00864cbe: str      r0, [r4, #0x60]
00864cc0: strb     r7, [r5, #9]
00864cc2: movs     r5, #0x20
00864cc4: lsrs     r4, r4, #9
00864cc6: movs     r0, r0
00864cc8: push     {r4, lr}
00864cca: mov      r4, r1
00864ccc: bl       #0x808030
00864cd0: mov      r1, r4
00864cd2: pop.w    {r4, lr}
00864cd6: b.w      #0x808164
00864cda: movs     r0, r0
00864cdc: nop      
00864cde: nop      
00864ce0: push     {r4, lr}
00864ce2: mov      r4, r0
00864ce4: movs     r1, #1
00864ce6: bl       #0x864cc8
00864cea: ldrb.w   r0, [r4, #0x82c]
00864cee: cbz      r0, #0x864cfe
00864cf0: ldr      r0, [r4]
00864cf2: addw     r1, pc, #0x54
00864cf6: ldr      r3, [r0]
00864cf8: ldr      r3, [r3, #8]
00864cfa: movs     r2, #0x2f
00864cfc: blx      r3
00864cfe: movs     r0, #1
00864d00: strb.w   r0, [r4, #0x82c]
00864d04: pop      {r4, pc}
00864d06: movs     r0, r0
00864d08: nop      
00864d0a: nop      
00864d0c: push     {r3, r4, r5, lr}
00864d0e: mov      r4, r0
00864d10: addw     r5, r4, #0x828
00864d14: ldrb     r0, [r5, #4]
00864d16: cbnz     r0, #0x864d26
00864d18: ldr      r0, [r4]
00864d1a: addw     r1, pc, #0x2c
00864d1e: ldr      r3, [r0]
00864d20: ldr      r3, [r3, #8]
00864d22: movs     r2, #0x3c
00864d24: blx      r3
00864d26: movs     r0, #0
00864d28: strb     r0, [r5, #4]
00864d2a: add.w    r1, r4, #0x428
00864d2e: ldr      r0, [r4]
00864d30: ldr      r3, [r0]
00864d32: ldr      r2, [r5]
00864d34: ldr      r3, [r3, #0x10]
00864d36: uxth     r2, r2
00864d38: blx      r3
00864d3a: movs     r0, #0
00864d3c: str      r0, [r5]
00864d3e: movs     r1, #0
00864d40: mov      r0, r4
00864d42: pop.w    {r2, r4, r5, lr}
00864d46: b        #0x864cc8
00864d48: str      r0, [r6, #0x14]
00864d4a: str      r4, [r6, #0x34]
00864d4c: ldrsh    r0, [r5, r5]
00864d4e: strb     r2, [r6, #1]
00864d50: ldrsh    r3, [r4, r5]
00864d52: ldr      r5, [r4, #0x64]
00864d54: ldr      r7, [r4, #0x14]
00864d56: str      r6, [r5, #0x54]
00864d58: str      r6, [r5, #0x30]
00864d5a: strb     r0, [r6, #1]
00864d5c: movs     r0, r0
00864d5e: movs     r0, r0
00864d60: ldr.w    pc, [pc, #0]
00864d64: lsrs     r5, r3, #0x11
00864d66: movs     r2, r0
00864d68: ldr.w    pc, [pc, #0]
00864d6c: lsrs     r1, r3, #0xf
00864d6e: movs     r2, r0
00864d70: ldr.w    pc, [pc, #0]
00864d74: lsrs     r7, r3, #0xc
00864d76: movs     r2, r0
00864d78: push     {r3, r4, r5, lr}
00864d7a: mov      r4, r0
00864d7c: movs     r0, #0
00864d7e: cmp      r4, #2
00864d80: str      r0, [sp]
00864d82: bge      #0x864dce
00864d84: ldr      r5, [pc, #0x184]
00864d86: ldr      r0, [r5, #0x40]
00864d88: lsrs     r0, r0, #1
00864d8a: lsls     r0, r0, #1
00864d8c: str      r0, [r5, #0x40]
00864d8e: bl       #0x864d60
00864d92: ldr      r0, [r5, #0x48]
00864d94: orr      r0, r0, #1
00864d98: str      r0, [r5, #0x48]
00864d9a: ldr      r0, [r5, #0x40]
00864d9c: bic      r0, r0, #0x400000
00864da0: str      r0, [r5, #0x40]
00864da2: ldr      r0, [r5, #0x40]
00864da4: str      r0, [sp]
00864da6: ldr      r0, [sp]
00864da8: bic      r0, r0, #0x2000000
00864dac: str      r0, [sp]
00864dae: ldr      r0, [sp]
00864db0: orr.w    r0, r0, r4, lsl #25
00864db4: str      r0, [sp]
00864db6: ldr      r0, [sp]
00864db8: str      r0, [r5, #0x40]
00864dba: ldr      r0, [r5]
00864dbc: orr      r0, r0, #1
00864dc0: str      r0, [r5]
00864dc2: bl       #0x864d68
00864dc6: subs     r0, r0, #1
00864dc8: sbcs     r0, r0
00864dca: mvns     r0, r0
00864dcc: lsrs     r0, r0, #0x1f
00864dce: pop      {r1, r4, r5, pc}
00864dd0: push.w   {r4, r5, r6, r7, r8, sl, fp, lr}
00864dd4: mov      r6, r0
00864dd6: movs     r7, #1
00864dd8: cmp      r6, #0
00864dda: sub      sp, #8
00864ddc: beq.w    #0x864f06
00864de0: bl       #0x864d70
00864de4: ldr.w    r8, [pc, #0x124]
00864de8: add.w    sl, r0, #0x3e8
00864dec: ldr.w    r0, [r8, #0x40]
00864df0: orr      r0, r0, #4
00864df4: str.w    r0, [r8, #0x40]
00864df8: mov.w    fp, #0
00864dfc: ldr.w    r0, [r8, #0x50]
00864e00: orr      r0, r0, #1
00864e04: str.w    r0, [r8, #0x50]
00864e08: ldr.w    r0, [r8, #0x40]
00864e0c: orr      r0, r0, #0x400000
00864e10: str.w    r0, [r8, #0x40]
00864e14: movs     r0, #0xa
00864e16: bl       #0x800e90
00864e1a: ldr.w    r0, [r8, #0x40]
00864e1e: orr      r0, r0, #1
00864e22: str.w    r0, [r8, #0x40]
00864e26: bl       #0x80b444
00864e2a: mov      r4, r0
00864e2c: mov      r5, r1
00864e2e: ldr.w    r0, [r8]
00864e32: lsls     r0, r0, #0x1f
00864e34: bmi      #0x864e48
00864e36: bl       #0x80b444
00864e3a: subs     r0, r0, r4
00864e3c: sbcs     r1, r5
00864e3e: cmp      r1, fp
00864e40: bhi      #0x864e46
00864e42: cmp      r0, sl
00864e44: blo      #0x864e2e
00864e46: movs     r7, #0
00864e48: str.w    fp, [sp]
00864e4c: ldr.w    r0, [r8, #0x40]
00864e50: str      r0, [sp]
00864e52: ldr      r0, [sp]
00864e54: orr      r0, r0, #0x8000
00864e58: str      r0, [sp]
00864e5a: ldr      r0, [sp]
00864e5c: orr      r0, r0, #0x40
00864e60: str      r0, [sp]
00864e62: ldr      r0, [sp]
00864e64: bic      r0, r0, #0x80
00864e68: str      r0, [sp]
00864e6a: ldr      r0, [sp]
00864e6c: bic      r0, r0, #0x4000
00864e70: str      r0, [sp]
00864e72: ldr      r0, [sp]
00864e74: str.w    r0, [r8, #0x40]
00864e78: cbz      r7, #0x864ed8
00864e7a: ldr.w    r0, [r8, #8]
00864e7e: lsls     r1, r0, #0x14
00864e80: lsrs     r1, r1, #0x14
00864e82: strh     r1, [r6]
00864e84: movw     r0, #0x654
00864e88: smulbb   r1, r0, r1
00864e8c: movw     r2, #0x5dc
00864e90: sdiv     r1, r1, r2
00864e94: cmp.w    r1, #0x1000
00864e98: it       ge
00864e9a: movwge   r1, #0xfff
00864e9e: strh     r1, [r6]
00864ea0: ldr.w    r1, [r8, #0x40]
00864ea4: lsls     r1, r1, #0x1e
00864ea6: bpl      #0x864ed8
00864ea8: movs     r1, #0
00864eaa: ldr      r2, [pc, #0x64]
00864eac: movw     r3, #0xfff
00864eb0: movw     r5, #0x5dc
00864eb4: ldr.w    r4, [r2, r1, lsl #2]
00864eb8: lsls     r4, r4, #0x14
00864eba: lsrs     r4, r4, #0x14
00864ebc: strh     r4, [r6, #2]!
00864ec0: smulbb   r4, r0, r4
00864ec4: sdiv     r4, r4, r5
00864ec8: cmp.w    r4, #0x1000
00864ecc: it       ge
00864ece: movge    r4, r3
00864ed0: adds     r1, r1, #1
00864ed2: cmp      r1, #9
00864ed4: strh     r4, [r6]
00864ed6: blt      #0x864eb4
00864ed8: movs     r0, #1
00864eda: str.w    r0, [r8]
00864ede: bl       #0x864d68
00864ee2: cbnz     r0, #0x864ee6
00864ee4: movs     r7, #0
00864ee6: ldr.w    r0, [r8, #0x40]
00864eea: lsrs     r0, r0, #1
00864eec: lsls     r0, r0, #1
00864eee: str.w    r0, [r8, #0x40]
00864ef2: movs     r0, #0x64
00864ef4: bl       #0x800e90
00864ef8: ldr.w    r0, [r8, #0x50]
00864efc: lsrs     r0, r0, #1
00864efe: lsls     r0, r0, #1
00864f00: str.w    r0, [r8, #0x50]
00864f04: mov      r0, r7
00864f06: pop.w    {r1, r2, r4, r5, r6, r7, r8, sl, fp, pc}
00864f0a: movs     r0, r0
00864f0c: asrs     r0, r0, #0x20
00864f0e: ands     r0, r4
00864f10: asrs     r4, r1, #0x20
00864f12: ands     r0, r4
00864f14: ldr.w    pc, [pc, #0]
00864f18: ldrh     r1, [r5, #0x36]
00864f1a: movs     r1, r0
00864f1c: ldr.w    pc, [pc, #0]
00864f20: ldrh     r5, [r1, #0x2a]
00864f22: movs     r1, r0
00864f24: ldr.w    pc, [pc, #0]
00864f28: ldrh     r3, [r5, #0x28]
00864f2a: movs     r1, r0
00864f2c: ldr.w    pc, [pc, #0]
00864f30: str      r6, [sp, #0x304]
00864f32: movs     r1, r0
00864f34: ldr.w    pc, [pc, #0]
00864f38: ldrh     r3, [r1, #0x34]
00864f3a: movs     r1, r0
00864f3c: ldr.w    pc, [pc, #0]
00864f40: ldrh     r3, [r0, #0x2c]
00864f42: movs     r1, r0
00864f44: ldr.w    pc, [pc, #0]
00864f48: strb     r7, [r4, #2]
00864f4a: movs     r1, r0
00864f4c: ldr.w    pc, [pc, #0]
00864f50: strb     r3, [r6, #0x1f]
00864f52: movs     r1, r0
00864f54: ldr.w    pc, [pc, #0]
00864f58: strb     r3, [r3, #0x1a]
00864f5a: movs     r1, r0
00864f5c: ldr.w    pc, [pc, #0]
00864f60: ldrh     r3, [r2, #0x36]
00864f62: movs     r1, r0
00864f64: ldr.w    pc, [pc, #0]
00864f68: ldrh     r7, [r7, #0x34]
00864f6a: movs     r1, r0
00864f6c: ldr.w    pc, [pc, #0]
00864f70: ldrb     r3, [r5, #7]
00864f72: movs     r1, r0
00864f74: ldr.w    pc, [pc, #0]
00864f78: ldrh     r7, [r0, #0x3a]
00864f7a: movs     r1, r0
00864f7c: ldr.w    pc, [pc, #0]
00864f80: strb     r7, [r0, #4]
00864f82: movs     r1, r0
00864f84: ldr.w    pc, [pc, #0]
00864f88: ldrh     r5, [r0, r6]
00864f8a: movs     r1, r0
00864f8c: ldr.w    pc, [pc, #0]
00864f90: ldrh     r7, [r5, #0x22]
00864f92: movs     r1, r0
00864f94: ldr.w    pc, [pc, #0]
00864f98: strb     r5, [r0, #0x17]
00864f9a: movs     r1, r0
00864f9c: ldr.w    pc, [pc, #0]
00864fa0: strb     r5, [r0, #1]
00864fa2: movs     r1, r0
00864fa4: ldr.w    pc, [pc, #0]
00864fa8: ldrb     r1, [r2, #1]
00864faa: movs     r1, r0
00864fac: ldr.w    pc, [pc, #0]
00864fb0: ldrb     r3, [r2, #4]
00864fb2: movs     r1, r0
00864fb4: ldr.w    pc, [pc, #0]
00864fb8: strb     r7, [r4, #5]
00864fba: movs     r1, r0
00864fbc: ldr.w    pc, [pc, #0]
00864fc0: strb     r5, [r5, #9]
00864fc2: movs     r1, r0
00864fc4: ldr.w    pc, [pc, #0]
00864fc8: asrs     r3, r5, #0x14
00864fca: movs     r1, r0
00864fcc: ldr.w    pc, [pc, #0]
00864fd0: ldrh     r1, [r3, #0x32]
00864fd2: movs     r1, r0
00864fd4: ldr.w    pc, [pc, #0]
00864fd8: strb     r7, [r7, #7]
00864fda: movs     r1, r0
00864fdc: ldr.w    pc, [pc, #0]
00864fe0: ldrb     r3, [r4, #1]
00864fe2: movs     r1, r0
00864fe4: ldr.w    pc, [pc, #0]
00864fe8: asrs     r1, r6, #0x14
00864fea: movs     r1, r0
00864fec: movs     r1, #1
00864fee: and      r2, r0, #0x1f
00864ff2: lsls     r1, r2
00864ff4: ldr.w    r2, [pc, #0x69c]
00864ff8: b        #0x865008
00864ffa: movs     r0, r0
00864ffc: movs     r1, #1
00864ffe: and      r2, r0, #0x1f
00865002: lsls     r1, r2
00865004: ldr.w    r2, [pc, #0x690]
00865008: lsrs     r0, r0, #5
0086500a: str.w    r1, [r2, r0, lsl #2]
0086500e: bx       lr
00865010: movs     r1, #1
00865012: and      r2, r0, #0x1f
00865016: lsls     r1, r2
00865018: ldr.w    r2, [pc, #0x680]
0086501c: b        #0x865008
0086501e: movs     r0, r0
00865020: push.w   {r4, r5, r6, r7, r8, lr}
00865024: mov      r4, r0
00865026: cmp      r2, #0
00865028: mov      r8, r1
0086502a: ite      ne
0086502c: movne.w  r0, #0x3200000
00865030: moveq.w  r0, #0x1900000
00865034: bl       #0x8025c4
00865038: mov      r6, r0
0086503a: mov      r7, r1
0086503c: mov      r0, r4
0086503e: bl       #0x8025cc
00865042: mov      r4, r0
00865044: mov      r5, r1
00865046: mov      r0, r8
00865048: bl       #0x8025cc
0086504c: movs     r2, #0
0086504e: ldr.w    r3, [pc, #0x650]
00865052: bl       #0x8025ac
00865056: mov      r2, r4
00865058: mov      r3, r5
0086505a: bl       #0x8025b4
0086505e: movs     r2, #0
00865060: ldr.w    r3, [pc, #0x640]
00865064: bl       #0x8025ac
00865068: mov      r2, r0
0086506a: mov      r3, r1
0086506c: mov      r0, r6
0086506e: mov      r1, r7
00865070: bl       #0x808ce0
00865074: pop.w    {r4, r5, r6, r7, r8, lr}
00865078: b.w      #0x8125a0
0086507c: push     {r3, r4, r5, lr}
0086507e: mov      r4, r0
00865080: movs     r1, #1
00865082: movs     r0, #1
00865084: bl       #0x864f14
00865088: ldr.w    r5, [pc, #0x61c]
0086508c: ldr      r1, [r5, #0x24]
0086508e: ldr      r0, [r5, #0x20]
00865090: bl       #0x864f1c
00865094: ldr      r1, [r5, #0x64]
00865096: ldr      r0, [r5, #0x60]
00865098: bl       #0x864f24
0086509c: ands     r0, r4, #3
008650a0: itt      ne
008650a2: movne    r0, #7
008650a4: blne     #0x864f2c
008650a8: ldr.w    r0, [pc, #0x600]
008650ac: ldr      r1, [r0]
008650ae: and      r2, r4, #3
008650b2: orrs     r1, r2
008650b4: str      r1, [r0]
008650b6: pop      {r0, r4, r5, pc}
008650b8: push     {r7, lr}
008650ba: ands     r0, r0, #3
008650be: beq      #0x8650ca
008650c0: cmp      r0, #2
008650c2: beq      #0x8650ee
008650c4: cmp      r0, #3
008650c6: beq      #0x8650fc
008650c8: pop      {r0, pc}
008650ca: bl       #0x864f34
008650ce: ldr.w    r0, [pc, #0x5d8]
008650d2: ldrh     r0, [r0, #4]
008650d4: bl       #0x864f3c
008650d8: ldr.w    r0, [pc, #0x5d0]
008650dc: ldr      r1, [r0]
008650de: orr      r1, r1, #0x200000
008650e2: str      r1, [r0]
008650e4: ldr      r1, [r0, #0x28]
008650e6: orr      r1, r1, #0x28
008650ea: str      r1, [r0, #0x28]
008650ec: pop      {r0, pc}
008650ee: ldr.w    r0, [pc, #0x5b8]
008650f2: ldrh     r0, [r0, #4]
008650f4: pop.w    {r1, lr}
008650f8: b.w      #0x864f3c
008650fc: pop.w    {r1, lr}
