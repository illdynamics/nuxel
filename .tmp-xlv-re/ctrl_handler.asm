0081c164: push.w    {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, lr}
0081c168: bl        #0x81ee3e
0081c16c: cbz       r0, #0x81c17c
0081c16e: bl        #0x803cf8
0081c172: ldrh      r3, [r5, #6]
0081c174: addw      r2, pc, #0x6ac
0081c178: bl        #0x81ee38
0081c17c: ldr       r0, [r4, #8]
0081c17e: cmp       r0, #0
0081c180: beq       #0x81c1cc
0081c182: cmn.w     r0, #1
0081c186: itt       ne
0081c188: ldrhne    r1, [r5, #6]
0081c18a: cmpne     r1, #0
0081c18c: addw      r8, pc, #0x40
0081c190: beq       #0x81c1d4
0081c192: cmp       r0, r1
0081c194: beq       #0x81c1cc
0081c196: bl        #0x81ef82
0081c19a: cbz       r0, #0x81c1b4
0081c19c: bl        #0x803cf8
0081c1a0: ldrh      r1, [r5, #6]
0081c1a2: addw      r2, pc, #0x694
0081c1a6: str       r1, [sp, #4]
0081c1a8: ldr       r1, [r4, #8]
0081c1aa: str       r1, [sp]
0081c1ac: movs      r1, #0x4b
0081c1ae: ldr       r3, [r4, #4]
0081c1b0: bl        #0x803d00
0081c1b4: mov       r0, r4
0081c1b6: str.w     r8, [sp]
0081c1ba: movw      r2, #0xffff
0081c1be: ldr       r4, [r4]
0081c1c0: ldrh      r3, [r5, #6]
0081c1c2: ldr.w     r4, [r4, #0x118]
0081c1c6: movw      r1, #0x1001
0081c1ca: blx       r4
0081c1cc: b         #0x81c814
0081c1ce: nop       
0081c1d0: movs      r0, r0
0081c1d2: movs      r0, r0
0081c1d4: bl        #0x81cd82
0081c1d8: addw      sb, pc, #0x698
0081c1dc: cbz       r0, #0x81c1f2
0081c1de: bl        #0x803cf8
0081c1e2: ldrh      r1, [r5, #6]
0081c1e4: addw      r2, pc, #0x6a0
0081c1e8: str       r1, [sp]
0081c1ea: mov       r3, sb
0081c1ec: movs      r1, #0xe
0081c1ee: bl        #0x803d00
0081c1f2: ldrh      r0, [r5, #6]
0081c1f4: cmp       r0, #0xb
0081c1f6: bhi       #0x81c2da
0081c1f8: tbb       [pc, r0]
0081c1fc: lsrs      r6, r0, #0x1c
0081c1fe: movs      r1, #0x18
0081c200: adds      r3, #0x2a
0081c202: cmp       r4, r7
0081c204: strb      r5, [r1, r5]
0081c206: str       r5, [r3, #0x54]
0081c208: bl        #0x81f010
0081c20c: cmp       r0, #0
0081c20e: beq       #0x81c2da
0081c210: bl        #0x803cf8
0081c214: addw      r2, pc, #0x698
0081c218: b         #0x81c2d4
0081c21a: bl        #0x81f010
0081c21e: cmp       r0, #0
0081c220: beq       #0x81c2da
0081c222: bl        #0x803cf8
0081c226: addw      r2, pc, #0x69c
0081c22a: b         #0x81c2d4
0081c22c: bl        #0x81f010
0081c230: cmp       r0, #0
0081c232: beq       #0x81c2da
0081c234: bl        #0x803cf8
0081c238: addw      r2, pc, #0x69c
0081c23c: b         #0x81c2d4
0081c23e: bl        #0x81f010
0081c242: cmp       r0, #0
0081c244: beq       #0x81c2da
0081c246: bl        #0x803cf8
0081c24a: addw      r2, pc, #0x69c
0081c24e: b         #0x81c2d4
0081c250: bl        #0x81f010
0081c254: cmp       r0, #0
0081c256: beq       #0x81c2da
0081c258: bl        #0x803cf8
0081c25c: addw      r2, pc, #0x69c
0081c260: b         #0x81c2d4
0081c262: bl        #0x81f010
0081c266: cmp       r0, #0
0081c268: beq       #0x81c2da
0081c26a: bl        #0x803cf8
0081c26e: addw      r2, pc, #0x6a0
0081c272: b         #0x81c2d4
0081c274: bl        #0x81f010
0081c278: cmp       r0, #0
0081c27a: beq       #0x81c2da
0081c27c: bl        #0x803cf8
0081c280: addw      r2, pc, #0x69c
0081c284: b         #0x81c2d4
0081c286: bl        #0x81f010
0081c28a: cbz       r0, #0x81c2da
0081c28c: bl        #0x803cf8
0081c290: addw      r2, pc, #0x6a4
0081c294: b         #0x81c2d4
0081c296: bl        #0x81f010
0081c29a: cbz       r0, #0x81c2da
0081c29c: bl        #0x803cf8
0081c2a0: addw      r2, pc, #0x6a8
0081c2a4: b         #0x81c2d4
0081c2a6: bl        #0x81f010
0081c2aa: cbz       r0, #0x81c2da
0081c2ac: bl        #0x803cf8
0081c2b0: addw      r2, pc, #0x6b0
0081c2b4: b         #0x81c2d4
0081c2b6: bl        #0x81f010
0081c2ba: cbz       r0, #0x81c2da
0081c2bc: bl        #0x803cf8
0081c2c0: addw      r2, pc, #0x6b4
0081c2c4: b         #0x81c2d4
0081c2c6: bl        #0x81f010
0081c2ca: cbz       r0, #0x81c2da
0081c2cc: bl        #0x803cf8
0081c2d0: addw      r2, pc, #0x6bc
0081c2d4: movs      r1, #0x4f
0081c2d6: bl        #0x803d00
0081c2da: ldrh      r0, [r5, #6]
0081c2dc: cmp       r0, #5
0081c2de: itet      ne
0081c2e0: cmpne     r0, #6
0081c2e2: moveq     r1, #1
0081c2e4: movne     r1, #0
0081c2e6: add.w     r0, r4, #0x1c00
0081c2ea: adds      r0, #0xf0
0081c2ec: bl        #0x804faa
0081c2f0: ldrh      r0, [r5, #6]
0081c2f2: str       r0, [r4, #8]
0081c2f4: add.w     r6, r4, #0x1500
0081c2f8: ldr       r0, [r6, #0x50]!
0081c2fc: ldr       r2, [r0]
0081c2fe: ldrh      r1, [r5, #6]
0081c300: ldr       r2, [r2, #0x24]
0081c302: blx       r2
0081c304: ldrh      r0, [r5, #6]
0081c306: add.w     r7, r4, #0x1780
0081c30a: cbnz      r0, #0x81c35e
0081c30c: bl        #0x81f010
0081c310: cbz       r0, #0x81c32c
0081c312: ldrb      r0, [r7]
0081c314: cmp       r0, #0
0081c316: ite       ne
0081c318: movne     r5, #0x54
0081c31a: moveq     r5, #0x46
0081c31c: bl        #0x803cf8
0081c320: str       r5, [sp]
0081c322: mov       r3, sb
0081c324: addw      r2, pc, #0x680
0081c328: bl        #0x81edf4
0081c32c: ldr       r0, [r6]
0081c32e: ldr       r2, [r0]
0081c330: ldr       r2, [r2, #0x7c]
0081c332: movs      r1, #0
0081c334: blx       r2
0081c336: ldr       r0, [r6]
0081c338: ldr       r2, [r0]
0081c33a: ldr       r2, [r2, #0x28]
0081c33c: movs      r1, #0
0081c33e: blx       r2
0081c340: ldrb      r0, [r7]
0081c342: cbz       r0, #0x81c34e
0081c344: ldr       r0, [r6, #8]
0081c346: cbz       r0, #0x81c358
0081c348: bl        #0x81cd58
0081c34c: b         #0x81c358
0081c34e: ldr       r0, [r6]
0081c350: ldr       r2, [r0]
0081c352: ldr       r2, [r2, #0x2c]
0081c354: movs      r1, #9
0081c356: blx       r2
0081c358: bl        #0x81edd8
0081c35c: b         #0x81c3ba
0081c35e: cmp       r0, #0xa
0081c360: bne       #0x81c3ca
0081c362: bl        #0x81f010
0081c366: cbz       r0, #0x81c376
0081c368: bl        #0x803cf8
0081c36c: mov       r3, sb
0081c36e: addw      r2, pc, #0x684
0081c372: bl        #0x81ee38
0081c376: ldr       r0, [r6]
0081c378: ldr       r2, [r0]
0081c37a: ldr       r2, [r2, #0x7c]
0081c37c: movs      r1, #0xa
0081c37e: blx       r2
0081c380: ldr       r0, [r6]
0081c382: ldr       r2, [r0]
0081c384: ldr       r2, [r2, #0x28]
0081c386: movs      r1, #0xa
0081c388: blx       r2
0081c38a: ldrb      r0, [r7]
0081c38c: cmp       r0, #0
0081c38e: itt       ne
0081c390: ldrne     r0, [r6, #8]
0081c392: cmpne     r0, #0
0081c394: beq       #0x81c39a
0081c396: bl        #0x81cd58
0081c39a: movs      r0, #1
0081c39c: strb      r0, [r7, #1]
0081c39e: bl        #0x81effc
0081c3a2: blx       r1
0081c3a4: bl        #0x81cd82
0081c3a8: cbz       r0, #0x81c3ba
0081c3aa: bl        #0x803cf8
0081c3ae: ldr.w     r1, [pc, #0x468]
0081c3b2: addw      r2, pc, #0x674
0081c3b6: bl        #0x81cd7a
0081c3ba: ldr       r3, [r4]
0081c3bc: ldr.w     r3, [r3, #0x150]
0081c3c0: movs      r2, #5
0081c3c2: movs      r1, #0
0081c3c4: mov       r0, r4
0081c3c6: blx       r3
0081c3c8: b         #0x81c814
0081c3ca: ldr       r2, [r4, #4]
0081c3cc: cmp       r0, r2
0081c3ce: bne       #0x81c3e8
0081c3d0: bl        #0x81f010
0081c3d4: cmp       r0, #0
0081c3d6: beq       #0x81c3e6
0081c3d8: bl        #0x803cf8
0081c3dc: mov       r3, sb
0081c3de: addw      r2, pc, #0x660
0081c3e2: bl        #0x81ee38
0081c3e6: b         #0x81c76e
0081c3e8: cmp       r0, #0xb
0081c3ea: bne       #0x81c40a
0081c3ec: bl        #0x81f010
0081c3f0: cbz       r0, #0x81c400
0081c3f2: bl        #0x803cf8
0081c3f6: mov       r3, sb
0081c3f8: addw      r2, pc, #0x688
0081c3fc: bl        #0x81ee38
0081c400: ldr       r0, [r4, #4]
0081c402: str       r0, [r4, #8]
0081c404: movs      r3, #0
0081c406: uxth      r2, r0
0081c408: b         #0x81c774
0081c40a: subs      r0, r0, #1
0081c40c: cmp       r0, #7
0081c40e: add.w     sl, r4, #0xf00
0081c412: addw      fp, pc, #0x6a4
0081c416: bhi.w     #0x81c7e0
0081c41a: tbh       [pc, r0, lsl #1]
0081c41e: movs      r0, r1
0081c420: lsls      r1, r6, #4
0081c422: lsls      r3, r0, #3
0081c424: movs      r4, r2
0081c426: lsls      r4, r0, #5
0081c428: lsls      r4, r4, #5
0081c42a: lsls      r4, r2, #6
0081c42c: lsls      r7, r6, #6
0081c42e: bl        #0x81f010
0081c432: cmp       r0, #0
0081c434: beq       #0x81c444
0081c436: bl        #0x803cf8
0081c43a: mov       r3, sb
0081c43c: addw      r2, pc, #0x6a8
0081c440: bl        #0x81ee38
0081c444: b         #0x81c7f8
0081c446: bl        #0x81f010
0081c44a: cbz       r0, #0x81c45a
0081c44c: bl        #0x803cf8
0081c450: mov       r3, sb
0081c452: addw      r2, pc, #0x6c4
0081c456: bl        #0x81ee38
0081c45a: ldr       r0, [r4, #4]
0081c45c: subs      r0, r0, #1
0081c45e: cmp       r0, #6
0081c460: bhi.w     #0x81c598
0081c464: tbb       [pc, r0]
0081c468: lsrs      r4, r0, #0xc
0081c46a: ldr       r0, [sp, #0x48]
0081c46c: ldr       r4, [r6, #0x54]
0081c46e: lsls      r6, r1, #1
0081c470: bl        #0x81f010
0081c474: cbz       r0, #0x81c47e
0081c476: bl        #0x803cf8
0081c47a: bl        #0x81ede8
0081c47e: bl        #0x81f010
0081c482: cbz       r0, #0x81c48c
0081c484: bl        #0x803cf8
0081c488: bl        #0x81ede8
0081c48c: bl        #0x81f010
0081c490: cbz       r0, #0x81c49a
0081c492: bl        #0x803cf8
0081c496: bl        #0x81ede8
0081c49a: movs      r0, #0
0081c49c: strb.w    r0, [sp, #4]
0081c4a0: strh.w    r0, [sp, #6]
0081c4a4: add       r2, sp, #4
0081c4a6: ldr       r0, [r6]
0081c4a8: ldr       r3, [r0]
0081c4aa: ldr.w     r3, [r3, #0x8c]
0081c4ae: add.w     r1, sp, #6
0081c4b2: blx       r3
0081c4b4: ldrb.w    r0, [sp, #4]
0081c4b8: cbnz      r0, #0x81c4d4
0081c4ba: addw      r0, pc, #0x68c
0081c4be: ldrh.w    r2, [sp, #6]
0081c4c2: str       r0, [sp]
0081c4c4: movs      r3, #0
0081c4c6: ldr       r5, [r4]
0081c4c8: ldr.w     r5, [r5, #0x118]
0081c4cc: movw      r1, #0x8006
0081c4d0: mov       r0, r4
0081c4d2: blx       r5
0081c4d4: ldr       r1, [r4]
0081c4d6: ldr.w     r1, [r1, #0xe8]
0081c4da: mov       r0, r4
0081c4dc: blx       r1
0081c4de: ldr       r0, [r6, #8]
0081c4e0: cbz       r0, #0x81c4e8
0081c4e2: ldr       r1, [r0]
0081c4e4: ldr       r1, [r1, #0x58]
0081c4e6: blx       r1
0081c4e8: bl        #0x81cd82
0081c4ec: cbz       r0, #0x81c4fc
0081c4ee: bl        #0x803cf8
0081c4f2: ldr       r1, [pc, #0x324]
0081c4f4: addw      r2, pc, #0x670
0081c4f8: bl        #0x81cd7a
0081c4fc: movs      r0, #0
0081c4fe: strh.w    r0, [sl, #0x1c]
0081c502: b         #0x81c814
0081c504: bl        #0x81f010
0081c508: cbz       r0, #0x81c51c
0081c50a: bl        #0x803cf8
0081c50e: ldrh      r1, [r5, #6]
0081c510: addw      r2, pc, #0x660
0081c514: str       r1, [sp]
0081c516: mov       r3, sb
0081c518: bl        #0x81edf4
0081c51c: ldr       r2, [r4]
0081c51e: ldr.w     r2, [r2, #0x154]
0081c522: movs      r1, #2
0081c524: mov       r0, r4
0081c526: blx       r2
0081c528: ldr       r2, [r4]
0081c52a: ldr.w     r2, [r2, #0x154]
0081c52e: movs      r1, #3
0081c530: mov       r0, r4
0081c532: blx       r2
0081c534: ldr       r2, [r4]
0081c536: ldr.w     r2, [r2, #0x154]
0081c53a: movs      r1, #4
0081c53c: mov       r0, r4
0081c53e: blx       r2
0081c540: b         #0x81c814
0081c542: bl        #0x81f010
0081c546: cbz       r0, #0x81c550
0081c548: bl        #0x803cf8
0081c54c: bl        #0x81ede8
0081c550: bl        #0x81f010
0081c554: cbz       r0, #0x81c55e
0081c556: bl        #0x803cf8
0081c55a: bl        #0x81ede8
0081c55e: movs      r0, #0
0081c560: strh.w    r0, [sl, #0x1c]
0081c564: ldr       r0, [r6, #8]
0081c566: cbz       r0, #0x81c572
0081c568: ldr       r2, [r0]
0081c56a: ldr       r2, [r2, #0x60]
0081c56c: add.w     r1, r4, #0x6c
0081c570: blx       r2
0081c572: bl        #0x81cd5e
0081c576: bl        #0x81cd82
0081c57a: cmp       r0, #0
0081c57c: beq       #0x81c596
0081c57e: ldr       r0, [r6]
0081c580: ldr       r1, [r0]
0081c582: ldr       r1, [r1, #8]
0081c584: blx       r1
0081c586: mov       r4, r0
0081c588: bl        #0x803cf8
0081c58c: mov       r3, r4
0081c58e: addw      r2, pc, #0x604
0081c592: bl        #0x81cd7c
0081c596: b         #0x81c814
0081c598: bl        #0x81f010
0081c59c: cmp       r0, #0
0081c59e: beq.w     #0x81c7f8
0081c5a2: b         #0x81c7ce
0081c5a4: bl        #0x81f010
0081c5a8: cbz       r0, #0x81c5b8
0081c5aa: bl        #0x803cf8
0081c5ae: mov       r3, sb
0081c5b0: addw      r2, pc, #0x600
0081c5b4: bl        #0x81ee38
0081c5b8: ldr       r0, [r4, #4]
0081c5ba: cmp       r0, #4
0081c5bc: bne       #0x81c676
0081c5be: bl        #0x81f010
0081c5c2: cbz       r0, #0x81c5cc
0081c5c4: bl        #0x803cf8
0081c5c8: bl        #0x81ede8
0081c5cc: ldr.w     r0, [sl, #0xc]
0081c5d0: str       r0, [r6, #0x24]
0081c5d2: ldrh.w    r0, [sl, #0x10]
0081c5d6: strh      r0, [r6, #0x20]
0081c5d8: ldrh      r0, [r6, #0x38]
0081c5da: cbz       r0, #0x81c62e
0081c5dc: ldr       r0, [r7, #8]
0081c5de: ldr.w     r1, [sl, #4]
0081c5e2: cmp       r1, r0
0081c5e4: blo       #0x81c62e
0081c5e6: subs      r0, r1, r0
0081c5e8: ldr       r1, [r6, #0x3c]
0081c5ea: adds      r1, r0, r1
0081c5ec: str       r1, [r6, #0x3c]
0081c5ee: b         #0x81c5fc
0081c5f0: ldr       r2, [pc, #0x228]
0081c5f2: adds      r1, r2, r1
0081c5f4: str       r1, [r6, #0x3c]
0081c5f6: ldrh      r1, [r6, #0x38]
0081c5f8: adds      r1, r1, #1
0081c5fa: strh      r1, [r6, #0x38]
0081c5fc: ldr       r1, [r6, #0x3c]
0081c5fe: ldr       r2, [pc, #0x220]
0081c600: cmp       r1, r2
0081c602: bhs       #0x81c5f0
0081c604: movs      r2, #0x64
0081c606: ldr       r1, [r6, #0x40]
0081c608: muls      r0, r2, r0
0081c60a: subs      r0, r0, #6
0081c60c: adds      r0, r0, r1
0081c60e: str       r0, [r6, #0x40]
0081c610: bl        #0x81f010
0081c614: cbz       r0, #0x81c64e
0081c616: bl        #0x803cf8
0081c61a: ldr       r1, [r7, #8]
0081c61c: addw      r2, pc, #0x5c4
0081c620: str       r1, [sp, #8]
0081c622: ldr       r1, [r6, #0x40]
0081c624: str       r1, [sp, #4]
0081c626: ldr       r1, [r6, #0x3c]
0081c628: bl        #0x81cd70
0081c62c: b         #0x81c64e
0081c62e: bl        #0x81f010
0081c632: cbz       r0, #0x81c648
0081c634: bl        #0x803cf8
0081c638: ldr.w     r1, [sl, #4]
0081c63c: addw      r2, pc, #0x5d4
0081c640: str       r1, [sp, #4]
0081c642: ldr       r1, [r7, #8]
0081c644: bl        #0x81cd70
0081c648: movs      r0, #0
0081c64a: str       r0, [r6, #0x3c]
0081c64c: strh      r0, [r6, #0x38]
0081c64e: add.w     r0, r4, #0x1500
0081c652: adds      r0, #0x28
0081c654: bl        #0x8125f8
0081c658: ldr       r0, [r6, #8]
0081c65a: cbz       r0, #0x81c666
0081c65c: bl        #0x81cd58
0081c660: ldr       r0, [r6, #8]
0081c662: cmp       r0, #0
0081c664: bne       #0x81c674
0081c666: bl        #0x81cd5e
0081c66a: ldr       r0, [r6]
0081c66c: ldr       r2, [r0]
0081c66e: ldr       r2, [r2, #0x2c]
0081c670: movs      r1, #0xf
0081c672: blx       r2
0081c674: b         #0x81c814
0081c676: bl        #0x81f010
0081c67a: cmp       r0, #0
0081c67c: beq       #0x81c742
0081c67e: b         #0x81c7ce
0081c680: bl        #0x81f010
0081c684: cbz       r0, #0x81c694
0081c686: bl        #0x803cf8
0081c68a: mov       r3, sb
0081c68c: addw      r2, pc, #0x5b4
0081c690: bl        #0x81ee38
0081c694: ldr       r0, [r4, #4]
0081c696: cmp       r0, #4
0081c698: beq.w     #0x81c7a6
0081c69c: bl        #0x81f010
0081c6a0: cmp       r0, #0
0081c6a2: beq       #0x81c742
0081c6a4: b         #0x81c7ce
0081c6a6: bl        #0x81f010
0081c6aa: cbz       r0, #0x81c6ba
0081c6ac: bl        #0x803cf8
0081c6b0: mov       r3, sb
0081c6b2: addw      r2, pc, #0x5bc
0081c6b6: bl        #0x81ee38
0081c6ba: ldr       r0, [r4, #4]
0081c6bc: cmp       r0, #4
0081c6be: beq       #0x81c6c6
0081c6c0: cmp       r0, #6
0081c6c2: beq       #0x81c760
0081c6c4: b         #0x81c6dc
0081c6c6: bl        #0x81f010
0081c6ca: cbz       r0, #0x81c6d4
0081c6cc: bl        #0x803cf8
0081c6d0: bl        #0x81ede8
0081c6d4: mov       r0, r4
0081c6d6: bl        #0x814cc0
0081c6da: b         #0x81c76e
0081c6dc: bl        #0x81f010
0081c6e0: cmp       r0, #0
0081c6e2: beq       #0x81c742
0081c6e4: b         #0x81c7ce
0081c6e6: bl        #0x81f010
0081c6ea: cbz       r0, #0x81c6fa
0081c6ec: bl        #0x803cf8
0081c6f0: mov       r3, sb
0081c6f2: addw      r2, pc, #0x5a8
0081c6f6: bl        #0x81ee38
0081c6fa: ldr       r0, [r4, #4]
0081c6fc: cmp       r0, #5
0081c6fe: bne       #0x81c73c
0081c700: bl        #0x81f010
0081c704: cbz       r0, #0x81c70e
0081c706: bl        #0x803cf8
0081c70a: bl        #0x81ede8
0081c70e: ldrb      r0, [r4, #0xf]
0081c710: cbz       r0, #0x81c734
0081c712: movs      r0, #0
0081c714: strb      r0, [r4, #0xf]
0081c716: movs      r1, #3
0081c718: ldr       r0, [r6]
0081c71a: bl        #0x81da04
0081c71e: ldr       r0, [r6, #8]
0081c720: cmp       r0, #0
0081c722: beq       #0x81c814
0081c724: ldr       r3, [r0]
0081c726: ldrb.w    r2, [sl]
0081c72a: ldr.w     r3, [r3, #0x98]
0081c72e: movs      r1, #0
0081c730: blx       r3
0081c732: b         #0x81c814
0081c734: movs      r0, #1
0081c736: strb.w    r0, [r4, #0xf20]
0081c73a: b         #0x81c76e
0081c73c: bl        #0x81f010
0081c740: cmp       r0, #0
0081c742: beq       #0x81c7f8
0081c744: b         #0x81c7ce
0081c746: bl        #0x81f010
0081c74a: cbz       r0, #0x81c75a
0081c74c: bl        #0x803cf8
0081c750: mov       r3, sb
0081c752: addw      r2, pc, #0x57c
0081c756: bl        #0x81ee38
0081c75a: ldr       r0, [r4, #4]
0081c75c: cmp       r0, #4
0081c75e: bne       #0x81c782
0081c760: bl        #0x81f010
0081c764: cbz       r0, #0x81c76e
0081c766: bl        #0x803cf8
0081c76a: bl        #0x81ede8
0081c76e: ldrh      r2, [r5, #6]
0081c770: ldr       r0, [r4, #4]
0081c772: movs      r3, #0
0081c774: uxth      r1, r0
0081c776: mov       r0, r4
0081c778: ldr       r4, [r4]
0081c77a: ldr.w     r4, [r4, #0x114]
0081c77e: blx       r4
0081c780: b         #0x81c814
0081c782: bl        #0x81f010
0081c786: cmp       r0, #0
0081c788: beq       #0x81c7f8
0081c78a: b         #0x81c7ce
0081c78c: bl        #0x81f010
0081c790: cbz       r0, #0x81c7a0
0081c792: bl        #0x803cf8
0081c796: mov       r3, sb
0081c798: addw      r2, pc, #0x564
0081c79c: bl        #0x81ee38
0081c7a0: ldr       r0, [r4, #4]
0081c7a2: cmp       r0, #4
0081c7a4: bne       #0x81c7c8
0081c7a6: bl        #0x81f010
0081c7aa: cbz       r0, #0x81c7b4
0081c7ac: bl        #0x803cf8
0081c7b0: bl        #0x81ede8
0081c7b4: movs      r2, #1
0081c7b6: movs      r1, #1
0081c7b8: mov       r0, r4
0081c7ba: bl        #0x814cda
0081c7be: ldr       r0, [r6, #8]
0081c7c0: cbz       r0, #0x81c814
0081c7c2: bl        #0x81cd58
0081c7c6: b         #0x81c814
0081c7c8: bl        #0x81f010
0081c7cc: cbz       r0, #0x81c7f8
0081c7ce: bl        #0x803cf8
0081c7d2: ldr       r1, [r4, #4]
0081c7d4: str       r1, [sp, #4]
0081c7d6: mov       r3, sb
0081c7d8: ldrh      r1, [r5, #6]
0081c7da: str       r1, [sp]
0081c7dc: mov       r2, fp
0081c7de: b         #0x81c7f4
0081c7e0: bl        #0x81f010
0081c7e4: cbz       r0, #0x81c7f8
0081c7e6: bl        #0x803cf8
0081c7ea: ldrh      r1, [r5, #6]
0081c7ec: addw      r2, pc, #0x544
0081c7f0: str       r1, [sp]
0081c7f2: mov       r3, sb
0081c7f4: bl        #0x81edf4
0081c7f8: str.w     r8, [sp]
0081c7fc: movw      r1, #0x1001
0081c800: ldrh      r3, [r5, #6]
0081c802: ldr       r5, [r4]
0081c804: ldr       r2, [r4, #4]
0081c806: ldr.w     r5, [r5, #0x118]
0081c80a: mov       r0, r4
0081c80c: blx       r5
0081c80e: mov.w     r0, #-1
0081c812: str       r0, [r4, #8]
0081c814: pop.w     {r0, r1, r2, r4, r5, r6, r7, r8, sb, sl, fp, pc}
0081c818: ldrsh     r4, [r0, r5]
0081c81a: movs      r0, r0
0081c81c: ldrb      r0, [r0, #0x10]
0081c81e: blt       #0x81c808
