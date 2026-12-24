0081c430: stc2l     p8, c2, [pc, #0]!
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
