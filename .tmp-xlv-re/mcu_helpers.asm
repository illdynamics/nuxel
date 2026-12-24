=== 8636e0 ===
008636e0: ldr.w    pc, [pc, #0]
008636e4: ldrsb    r1, [r4, r1]
008636e6: movs     r5, r0
008636e8: ldr.w    pc, [pc, #0]
008636ec: strh     r3, [r1, r7]
008636ee: movs     r5, r0
008636f0: ldr.w    pc, [pc, #0]
008636f4: strh     r3, [r2, r7]
008636f6: movs     r5, r0
008636f8: ldr.w    pc, [pc, #0]
008636fc: adds     r7, r5, #7
008636fe: movs     r7, r0
00863700: ldr.w    pc, [pc, #0]
00863704: adds     r1, #0x21
00863706: movs     r4, r0
00863708: ldr.w    pc, [pc, #0]
0086370c: cmp      r7, #0x5d
0086370e: movs     r4, r0
00863710: ldr.w    pc, [pc, #0]
00863714: adds     r3, #0x8d
00863716: movs     r4, r0
00863718: ldr.w    pc, [pc, #0]
0086371c: asrs     r3, r5, #0x19
0086371e: movs     r7, r0
00863720: nop      
00863722: nop      
00863724: push.w   {r0, r2, r4, r5, r6, r7, r8, sb, sl, fp, lr}
00863728: sub      sp, #4
0086372a: mov      r4, r1
0086372c: vpush    {d8, d9, d10, d11}
00863730: sub      sp, #0x30
00863732: sub.w    sp, sp, #0x1e00
00863736: add.w    r0, sp, #0x1c00
0086373a: ldr.w    r0, [r0, #0x254]
0086373e: ldr      r0, [r0, #8]
00863740: cbnz     r0, #0x863750
00863742: bl       #0x803cf8
00863746: movs     r2, #0x5e
00863748: addw     r1, pc, #0xa3c
0086374c: bl       #0x811c88
00863750: ldr      r5, [r4, #4]
00863752: add      r0, sp, #0xbc
00863754: bl       #0x82cbf8
00863758: movw     sl, #0x1bf0
0086375c: add      sl, sp, sl
0086375e: movs     r7, #0xc
00863760: mov      r1, sl
00863762: movs     r0, #0x30
00863764: bl       #0x808964
00863768: cbz      r0, #0x86376e
0086376a: bl       #0x850954
0086376e: subs     r7, r7, #1
00863770: add.w    sl, sl, #0x30
00863774: bne      #0x863760
00863776: cbz      r5, #0x863782
00863778: ldr      r0, [r4, #8]
0086377a: cbnz     r0, #0x863782
0086377c: mov.w    r8, #0
00863780: b        #0x8637a8
00863782: ldr      r0, [r4, #8]
00863784: mov.w    r8, #0
00863788: cbnz     r0, #0x8637a8
0086378a: add      r0, sp, #0xbc
0086378c: str      r0, [sp]
=== 850724 ===
00850724: ldr.w    pc, [pc, #0]
00850728: str      r1, [sp, #0x3dc]
0085072a: movs     r3, r0
0085072c: ldr.w    pc, [pc, #0]
00850730: ldr      r4, [sp, #0x54]
00850732: movs     r6, r1
00850734: ldr.w    pc, [pc, #0]
00850738: ldrh     r1, [r0, #0x3e]
0085073a: movs     r6, r1
0085073c: ldr.w    pc, [pc, #0]
00850740: ldrb     r5, [r6, #0x19]
00850742: movs     r6, r1
00850744: ldr.w    pc, [pc, #0]
00850748: ldr      r5, [sp, #0x21c]
0085074a: movs     r6, r1
0085074c: ldr.w    pc, [pc, #0]
00850750: add      r2, sp, #0x3bc
00850752: movs     r4, r1
00850754: ldr.w    pc, [pc, #0]
00850758: ldrb     r1, [r3, #0x1d]
0085075a: movs     r4, r1
0085075c: ldr.w    pc, [pc, #0]
00850760: str      r0, [sp, #0x44]
00850762: movs     r6, r1
00850764: ldr.w    pc, [pc, #0]
00850768: adr      r0, #0x13c
0085076a: movs     r6, r1
0085076c: ldr.w    pc, [pc, #0]
00850770: ldcl     p0, c0, [r5], #-0x18
00850774: ldr.w    pc, [pc, #0]
00850778: str      r0, [sp, #0xd4]
0085077a: movs     r6, r1
0085077c: ldr.w    pc, [pc, #0]
00850780: str      r1, [r7, #0x14]
00850782: movs     r3, r0
00850784: ldr.w    pc, [pc, #0]
00850788: ldrb     r5, [r0, #8]
0085078a: movs     r4, r1
0085078c: ldr.w    pc, [pc, #0]
00850790: bmi      #0x850696
00850792: movs     r1, r1
00850794: ldr.w    pc, [pc, #0]
00850798: ldr      r3, [sp, #0x214]
0085079a: movs     r6, r1
0085079c: ldr.w    pc, [pc, #0]
008507a0: cmp      r1, fp
008507a2: movs     r4, r1
008507a4: ldr.w    pc, [pc, #0]
008507a8: str      r3, [sp, #0xbc]
008507aa: movs     r6, r0
008507ac: ldr.w    pc, [pc, #0]
008507b0: add      r2, sp, #0x39c
008507b2: movs     r4, r1
008507b4: ldr.w    pc, [pc, #0]
008507b8: asrs     r5, r2, #0x14
008507ba: movs     r7, r0
008507bc: ldr.w    pc, [pc, #0]
008507c0: lsrs     r7, r4, #0x1b
008507c2: movs     r4, r1
008507c4: ldr.w    pc, [pc, #0]
008507c8: asrs     r7, r2, #0x15
008507ca: movs     r7, r0
008507cc: ldr.w    pc, [pc, #0]
008507d0: ldr      r3, [sp, #0x1b4]
008507d2: movs     r6, r1
008507d4: ldr.w    pc, [pc, #0]
008507d8: asrs     r5, r1, #0x19
008507da: movs     r7, r0
008507dc: ldr.w    pc, [pc, #0]
008507e0: asrs     r3, r4, #0x15
008507e2: movs     r7, r0
008507e4: ldr.w    pc, [pc, #0]
008507e8: asrs     r3, r1, #0x16
008507ea: movs     r7, r0
008507ec: ldr.w    pc, [pc, #0]
008507f0: asrs     r7, r4, #0x16
008507f2: movs     r7, r0
008507f4: ldr.w    pc, [pc, #0]
008507f8: ldrsh    r3, [r7, r3]
008507fa: movs     r3, r0
008507fc: ldr.w    pc, [pc, #0]
=== 808030 ===
00808030: ldr      r0, [pc, #0x20c]
00808032: bx       lr
00808034: addw     r0, r0, #0x844
00808038: ldrb     r1, [r0, #1]
0080803a: cmp      r1, #0
0080803c: it       ne
0080803e: bne.w    #0x807f78
00808042: ldrb     r0, [r0]
00808044: b.w      #0x807f80
00808048: push     {r7, lr}
0080804a: bl       #0x807f88
0080804e: cmp      r0, #1
00808050: beq      #0x80805c
00808052: blo      #0x808068
00808054: cmp      r0, #3
00808056: beq      #0x808064
00808058: blo      #0x808060
0080805a: b        #0x808068
0080805c: movs     r0, #3
0080805e: b        #0x80806a
00808060: movs     r0, #4
00808062: b        #0x80806a
00808064: movs     r0, #5
00808066: b        #0x80806a
00808068: movs     r0, #1
0080806a: pop.w    {r1, lr}
0080806e: b.w      #0x8001f8
00808072: movs     r0, r0
00808074: movs     r1, #0x69
00808076: b        #0x808218
00808078: nop      
0080807a: nop      
0080807c: push.w   {r4, r5, r6, r7, r8, sb, lr}
00808080: sub      sp, #0x84
00808082: mov      r4, r0
00808084: movs     r0, #0
00808086: strb.w   r0, [sp]
0080808a: movw     r6, #0xea60
0080808e: ldrb.w   r0, [r4, #0x83c]
00808092: cmp      r0, #1
00808094: it       eq
00808096: moveq    r5, #0
00808098: beq      #0x8080a8
0080809a: movs     r5, #1
0080809c: cbnz     r0, #0x8080a8
0080809e: movs     r1, #0x7c
008080a0: addw     r0, pc, #0x1bc
008080a4: bl       #0x80040c
008080a8: ldr.w    sb, [pc, #0x198]
008080ac: ldr      r1, [pc, #0x198]
008080ae: movw     r2, #0x5dc
008080b2: mov      r0, sb
008080b4: bl       #0x803184
008080b8: ldrb.w   r0, [r4, #0x83c]
008080bc: cmp      r0, #0
008080be: addw     r8, r4, #0x878
008080c2: beq      #0x808156
008080c4: ldrb.w   r0, [r4, #0x86c]
008080c8: cbz      r0, #0x8080ea
008080ca: mov      r0, r4
008080cc: bl       #0x807f90
008080d0: mov      r0, r4
008080d2: bl       #0x807f98
008080d6: movs     r0, #0
008080d8: strb.w   r0, [r4, #0x86c]
008080dc: ldrb.w   r0, [r4, #0x83c]
008080e0: cmp      r0, #0
008080e2: beq      #0x808156
008080e4: ldrb.w   r0, [r4, #0x86c]
008080e8: cbnz     r0, #0x808110
008080ea: movs     r2, #1
008080ec: mov      r1, sp
008080ee: mov      r0, r4
008080f0: bl       #0x807fa0
008080f4: cmp      r0, #1
008080f6: bne      #0x808146
008080f8: ldrb.w   r0, [sp]
008080fc: cmp      r0, #0x80
008080fe: beq      #0x808140
00808100: movs     r2, #1
00808102: mov      r1, sp
00808104: mov      r0, r8
00808106: bl       #0x807fa8
0080810a: ldrb.w   r0, [r4, #0x83c]
0080810e: cbz      r0, #0x808156
00808110: ldrb.w   r0, [r4, #0x86c]
00808114: cmp      r0, #0
00808116: bne      #0x8080c4
00808118: movs     r2, #0x80
0080811a: add      r1, sp, #4
0080811c: mov      r0, r4
0080811e: bl       #0x807fa0
00808122: mov      r7, r0
00808124: cmp      r7, #1
00808126: blt      #0x80810a
00808128: mov      r0, sb
0080812a: bl       #0x803698
0080812e: uxth     r2, r7
00808130: add      r1, sp, #4
00808132: mov      r0, r8
00808134: bl       #0x807fa8
00808138: mov      r0, sb
0080813a: bl       #0x803690
0080813e: b        #0x80810a
00808140: movs     r0, #0x16
00808142: bl       #0x807fb0
00808146: cmp      r5, #0
00808148: bne      #0x8080dc
0080814a: subs     r6, r6, #1
0080814c: bne      #0x8080dc
0080814e: bl       #0x808048
00808152: movs     r5, #1
00808154: b        #0x8080dc
00808156: mov      r0, sb
00808158: bl       #0x807fb8
0080815c: add      sp, #0x84
0080815e: pop.w    {r4, r5, r6, r7, r8, sb, pc}
00808162: movs     r0, r0
00808164: push     {r3, r4, r5, lr}
00808166: ldr      r5, [pc, #0xe4]
00808168: ldr      r0, [r5]
0080816a: mov      r4, r1
0080816c: cbnz     r0, #0x808180
0080816e: bl       #0x807fc0
00808172: str      r0, [r5]
00808174: cbnz     r0, #0x808180
00808176: movs     r1, #0xbc
00808178: addw     r0, pc, #0xe4
0080817c: bl       #0x80040c
00808180: ldr      r0, [r5]
00808182: cmp      r4, #0
00808184: itt      ne
00808186: popne.w  {r1, r4, r5, lr}
0080818a: bne.w    #0x807fc8
0080818e: pop.w    {r1, r4, r5, lr}
00808192: b.w      #0x807fd0
00808196: movs     r0, r0
00808198: ldr      r0, [pc, #0x94]
0080819a: bx       lr
0080819c: nop      
0080819e: nop      
