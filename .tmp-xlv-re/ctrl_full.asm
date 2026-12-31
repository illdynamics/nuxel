0x0081c164: 2de9fe4f                 push.w {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, lr}
0x0081c168: 02f069fe                 bl #0x81ee3e
0x0081c16c: 30b1                     cbz r0, #0x81c17c
0x0081c16e: e7f7c3fd                 bl #0x803cf8
0x0081c172: eb88                     ldrh r3, [r5, #6]
0x0081c174: 0ff2ac62                 addw r2, pc, #0x6ac
0x0081c178: 02f05efe                 bl #0x81ee38
0x0081c17c: a068                     ldr r0, [r4, #8]
0x0081c17e: 0028                     cmp r0, #0
0x0081c180: 24d0                     beq #0x81c1cc
0x0081c182: 10f1010f                 cmn.w r0, #1
0x0081c186: 1cbf                     itt ne
0x0081c188: e988                     ldrhne r1, [r5, #6]
0x0081c18a: 0029                     cmpne r1, #0
0x0081c18c: 0ff24008                 addw r8, pc, #0x40
0x0081c190: 20d0                     beq #0x81c1d4
0x0081c192: 8842                     cmp r0, r1
0x0081c194: 1ad0                     beq #0x81c1cc
0x0081c196: 02f0f4fe                 bl #0x81ef82
0x0081c19a: 58b1                     cbz r0, #0x81c1b4
0x0081c19c: e7f7acfd                 bl #0x803cf8
0x0081c1a0: e988                     ldrh r1, [r5, #6]
0x0081c1a2: 0ff29462                 addw r2, pc, #0x694
0x0081c1a6: 0191                     str r1, [sp, #4]
0x0081c1a8: a168                     ldr r1, [r4, #8]
0x0081c1aa: 0091                     str r1, [sp]
0x0081c1ac: 4b21                     movs r1, #0x4b
0x0081c1ae: 6368                     ldr r3, [r4, #4]
0x0081c1b0: e7f7a6fd                 bl #0x803d00
0x0081c1b4: 2046                     mov r0, r4
0x0081c1b6: cdf80080                 str.w r8, [sp]
0x0081c1ba: 4ff6ff72                 movw r2, #0xffff
0x0081c1be: 2468                     ldr r4, [r4]
0x0081c1c0: eb88                     ldrh r3, [r5, #6]
0x0081c1c2: d4f81841                 ldr.w r4, [r4, #0x118]
0x0081c1c6: 41f20101                 movw r1, #0x1001
0x0081c1ca: a047                     blx r4
0x0081c1cc: 22e3                     b #0x81c814
0x0081c1ce: 00bf                     nop 
0x0081c1d0: 0000                     movs r0, r0
0x0081c1d2: 0000                     movs r0, r0
0x0081c1d4: 00f0d5fd                 bl #0x81cd82
0x0081c1d8: 0ff29869                 addw sb, pc, #0x698
0x0081c1dc: 48b1                     cbz r0, #0x81c1f2
0x0081c1de: e7f78bfd                 bl #0x803cf8
0x0081c1e2: e988                     ldrh r1, [r5, #6]
0x0081c1e4: 0ff2a062                 addw r2, pc, #0x6a0
0x0081c1e8: 0091                     str r1, [sp]
0x0081c1ea: 4b46                     mov r3, sb
0x0081c1ec: 0e21                     movs r1, #0xe
0x0081c1ee: e7f787fd                 bl #0x803d00
0x0081c1f2: e888                     ldrh r0, [r5, #6]
0x0081c1f4: 0b28                     cmp r0, #0xb
0x0081c1f6: 70d8                     bhi #0x81c2da
0x0081c1f8: dfe800f0                 tbb [pc, r0]
0x0081c1fc: 060f                     lsrs r6, r0, #0x1c
0x0081c1fe: 1821                     movs r1, #0x18
0x0081c200: 2a33                     adds r3, #0x2a
0x0081c202: 3c45                     cmp r4, r7
0x0081c204: 4d55                     strb r5, [r1, r5]
0x0081c206: 5d65                     str r5, [r3, #0x54]
0x0081c208: 02f002ff                 bl #0x81f010
0x0081c20c: 0028                     cmp r0, #0
0x0081c20e: 64d0                     beq #0x81c2da
0x0081c210: e7f772fd                 bl #0x803cf8
0x0081c214: 0ff29862                 addw r2, pc, #0x698
0x0081c218: 5ce0                     b #0x81c2d4
0x0081c21a: 02f0f9fe                 bl #0x81f010
0x0081c21e: 0028                     cmp r0, #0
0x0081c220: 5bd0                     beq #0x81c2da
0x0081c222: e7f769fd                 bl #0x803cf8
0x0081c226: 0ff29c62                 addw r2, pc, #0x69c
0x0081c22a: 53e0                     b #0x81c2d4
0x0081c22c: 02f0f0fe                 bl #0x81f010
0x0081c230: 0028                     cmp r0, #0
0x0081c232: 52d0                     beq #0x81c2da
0x0081c234: e7f760fd                 bl #0x803cf8
0x0081c238: 0ff29c62                 addw r2, pc, #0x69c
0x0081c23c: 4ae0                     b #0x81c2d4
0x0081c23e: 02f0e7fe                 bl #0x81f010
0x0081c242: 0028                     cmp r0, #0
0x0081c244: 49d0                     beq #0x81c2da
0x0081c246: e7f757fd                 bl #0x803cf8
0x0081c24a: 0ff29c62                 addw r2, pc, #0x69c
0x0081c24e: 41e0                     b #0x81c2d4
0x0081c250: 02f0defe                 bl #0x81f010
0x0081c254: 0028                     cmp r0, #0
0x0081c256: 40d0                     beq #0x81c2da
0x0081c258: e7f74efd                 bl #0x803cf8
0x0081c25c: 0ff29c62                 addw r2, pc, #0x69c
0x0081c260: 38e0                     b #0x81c2d4
0x0081c262: 02f0d5fe                 bl #0x81f010
0x0081c266: 0028                     cmp r0, #0
0x0081c268: 37d0                     beq #0x81c2da
0x0081c26a: e7f745fd                 bl #0x803cf8
0x0081c26e: 0ff2a062                 addw r2, pc, #0x6a0
0x0081c272: 2fe0                     b #0x81c2d4
0x0081c274: 02f0ccfe                 bl #0x81f010
0x0081c278: 0028                     cmp r0, #0
0x0081c27a: 2ed0                     beq #0x81c2da
0x0081c27c: e7f73cfd                 bl #0x803cf8
0x0081c280: 0ff29c62                 addw r2, pc, #0x69c
0x0081c284: 26e0                     b #0x81c2d4
0x0081c286: 02f0c3fe                 bl #0x81f010
0x0081c28a: 30b3                     cbz r0, #0x81c2da
0x0081c28c: e7f734fd                 bl #0x803cf8
0x0081c290: 0ff2a462                 addw r2, pc, #0x6a4
0x0081c294: 1ee0                     b #0x81c2d4
0x0081c296: 02f0bbfe                 bl #0x81f010
0x0081c29a: f0b1                     cbz r0, #0x81c2da
0x0081c29c: e7f72cfd                 bl #0x803cf8
0x0081c2a0: 0ff2a862                 addw r2, pc, #0x6a8
0x0081c2a4: 16e0                     b #0x81c2d4
0x0081c2a6: 02f0b3fe                 bl #0x81f010
0x0081c2aa: b0b1                     cbz r0, #0x81c2da
0x0081c2ac: e7f724fd                 bl #0x803cf8
0x0081c2b0: 0ff2b062                 addw r2, pc, #0x6b0
0x0081c2b4: 0ee0                     b #0x81c2d4
0x0081c2b6: 02f0abfe                 bl #0x81f010
0x0081c2ba: 70b1                     cbz r0, #0x81c2da
0x0081c2bc: e7f71cfd                 bl #0x803cf8
0x0081c2c0: 0ff2b462                 addw r2, pc, #0x6b4
0x0081c2c4: 06e0                     b #0x81c2d4
0x0081c2c6: 02f0a3fe                 bl #0x81f010
0x0081c2ca: 30b1                     cbz r0, #0x81c2da
0x0081c2cc: e7f714fd                 bl #0x803cf8
0x0081c2d0: 0ff2bc62                 addw r2, pc, #0x6bc
0x0081c2d4: 4f21                     movs r1, #0x4f
0x0081c2d6: e7f713fd                 bl #0x803d00
0x0081c2da: e888                     ldrh r0, [r5, #6]
0x0081c2dc: 0528                     cmp r0, #5
0x0081c2de: 16bf                     itet ne
0x0081c2e0: 0628                     cmpne r0, #6
0x0081c2e2: 0121                     moveq r1, #1
0x0081c2e4: 0021                     movne r1, #0
0x0081c2e6: 04f5e050                 add.w r0, r4, #0x1c00
0x0081c2ea: f030                     adds r0, #0xf0
0x0081c2ec: e8f75dfe                 bl #0x804faa
0x0081c2f0: e888                     ldrh r0, [r5, #6]
0x0081c2f2: a060                     str r0, [r4, #8]
0x0081c2f4: 04f5a856                 add.w r6, r4, #0x1500
0x0081c2f8: 56f8500f                 ldr r0, [r6, #0x50]!
0x0081c2fc: 0268                     ldr r2, [r0]
0x0081c2fe: e988                     ldrh r1, [r5, #6]
0x0081c300: 526a                     ldr r2, [r2, #0x24]
0x0081c302: 9047                     blx r2
0x0081c304: e888                     ldrh r0, [r5, #6]
0x0081c306: 04f5bc57                 add.w r7, r4, #0x1780
0x0081c30a: 40bb                     cbnz r0, #0x81c35e
0x0081c30c: 02f080fe                 bl #0x81f010
0x0081c310: 60b1                     cbz r0, #0x81c32c
0x0081c312: 3878                     ldrb r0, [r7]
0x0081c314: 0028                     cmp r0, #0
0x0081c316: 14bf                     ite ne
0x0081c318: 5425                     movne r5, #0x54
0x0081c31a: 4625                     moveq r5, #0x46
0x0081c31c: e7f7ecfc                 bl #0x803cf8
0x0081c320: 0095                     str r5, [sp]
0x0081c322: 4b46                     mov r3, sb
0x0081c324: 0ff28062                 addw r2, pc, #0x680
0x0081c328: 02f064fd                 bl #0x81edf4
0x0081c32c: 3068                     ldr r0, [r6]
0x0081c32e: 0268                     ldr r2, [r0]
0x0081c330: d26f                     ldr r2, [r2, #0x7c]
0x0081c332: 0021                     movs r1, #0
0x0081c334: 9047                     blx r2
0x0081c336: 3068                     ldr r0, [r6]
0x0081c338: 0268                     ldr r2, [r0]
0x0081c33a: 926a                     ldr r2, [r2, #0x28]
0x0081c33c: 0021                     movs r1, #0
0x0081c33e: 9047                     blx r2
0x0081c340: 3878                     ldrb r0, [r7]
0x0081c342: 20b1                     cbz r0, #0x81c34e
0x0081c344: b068                     ldr r0, [r6, #8]
0x0081c346: 38b1                     cbz r0, #0x81c358
0x0081c348: 00f006fd                 bl #0x81cd58
0x0081c34c: 04e0                     b #0x81c358
0x0081c34e: 3068                     ldr r0, [r6]
0x0081c350: 0268                     ldr r2, [r0]
0x0081c352: d26a                     ldr r2, [r2, #0x2c]
0x0081c354: 0921                     movs r1, #9
0x0081c356: 9047                     blx r2
0x0081c358: 02f03efd                 bl #0x81edd8
0x0081c35c: 2de0                     b #0x81c3ba
0x0081c35e: 0a28                     cmp r0, #0xa
0x0081c360: 33d1                     bne #0x81c3ca
0x0081c362: 02f055fe                 bl #0x81f010
0x0081c366: 30b1                     cbz r0, #0x81c376
0x0081c368: e7f7c6fc                 bl #0x803cf8
0x0081c36c: 4b46                     mov r3, sb
0x0081c36e: 0ff28462                 addw r2, pc, #0x684
0x0081c372: 02f061fd                 bl #0x81ee38
0x0081c376: 3068                     ldr r0, [r6]
0x0081c378: 0268                     ldr r2, [r0]
0x0081c37a: d26f                     ldr r2, [r2, #0x7c]
0x0081c37c: 0a21                     movs r1, #0xa
0x0081c37e: 9047                     blx r2
0x0081c380: 3068                     ldr r0, [r6]
0x0081c382: 0268                     ldr r2, [r0]
0x0081c384: 926a                     ldr r2, [r2, #0x28]
0x0081c386: 0a21                     movs r1, #0xa
0x0081c388: 9047                     blx r2
0x0081c38a: 3878                     ldrb r0, [r7]
0x0081c38c: 0028                     cmp r0, #0
0x0081c38e: 1cbf                     itt ne
0x0081c390: b068                     ldrne r0, [r6, #8]
0x0081c392: 0028                     cmpne r0, #0
0x0081c394: 01d0                     beq #0x81c39a
0x0081c396: 00f0dffc                 bl #0x81cd58
0x0081c39a: 0120                     movs r0, #1
0x0081c39c: 7870                     strb r0, [r7, #1]
0x0081c39e: 02f02dfe                 bl #0x81effc
0x0081c3a2: 8847                     blx r1
0x0081c3a4: 00f0edfc                 bl #0x81cd82
0x0081c3a8: 38b1                     cbz r0, #0x81c3ba
0x0081c3aa: e7f7a5fc                 bl #0x803cf8
0x0081c3ae: dff86814                 ldr.w r1, [pc, #0x468]
0x0081c3b2: 0ff27462                 addw r2, pc, #0x674
0x0081c3b6: 00f0e0fc                 bl #0x81cd7a
0x0081c3ba: 2368                     ldr r3, [r4]
0x0081c3bc: d3f85031                 ldr.w r3, [r3, #0x150]
0x0081c3c0: 0522                     movs r2, #5
0x0081c3c2: 0021                     movs r1, #0
0x0081c3c4: 2046                     mov r0, r4
0x0081c3c6: 9847                     blx r3
0x0081c3c8: 24e2                     b #0x81c814
0x0081c3ca: 6268                     ldr r2, [r4, #4]
0x0081c3cc: 9042                     cmp r0, r2
0x0081c3ce: 0bd1                     bne #0x81c3e8
0x0081c3d0: 02f01efe                 bl #0x81f010
0x0081c3d4: 0028                     cmp r0, #0
0x0081c3d6: 06d0                     beq #0x81c3e6
0x0081c3d8: e7f78efc                 bl #0x803cf8
0x0081c3dc: 4b46                     mov r3, sb
0x0081c3de: 0ff26062                 addw r2, pc, #0x660
0x0081c3e2: 02f029fd                 bl #0x81ee38
0x0081c3e6: c2e1                     b #0x81c76e
0x0081c3e8: 0b28                     cmp r0, #0xb
0x0081c3ea: 0ed1                     bne #0x81c40a
0x0081c3ec: 02f010fe                 bl #0x81f010
0x0081c3f0: 30b1                     cbz r0, #0x81c400
0x0081c3f2: e7f781fc                 bl #0x803cf8
0x0081c3f6: 4b46                     mov r3, sb
0x0081c3f8: 0ff28862                 addw r2, pc, #0x688
0x0081c3fc: 02f01cfd                 bl #0x81ee38
0x0081c400: 6068                     ldr r0, [r4, #4]
0x0081c402: a060                     str r0, [r4, #8]
0x0081c404: 0023                     movs r3, #0
0x0081c406: 82b2                     uxth r2, r0
0x0081c408: b4e1                     b #0x81c774
0x0081c40a: 401e                     subs r0, r0, #1
0x0081c40c: 0728                     cmp r0, #7
0x0081c40e: 04f5706a                 add.w sl, r4, #0xf00
0x0081c412: 0ff2a46b                 addw fp, pc, #0x6a4
0x0081c416: 00f2e381                 bhi.w #0x81c7e0
0x0081c41a: dfe810f0                 tbh [pc, r0, lsl #1]
0x0081c41e: 0800                     movs r0, r1
0x0081c420: 3101                     lsls r1, r6, #4
0x0081c422: c300                     lsls r3, r0, #3
0x0081c424: 1400                     movs r4, r2
0x0081c426: 4401                     lsls r4, r0, #5
0x0081c428: 6401                     lsls r4, r4, #5
0x0081c42a: 9401                     lsls r4, r2, #6
0x0081c42c: b701                     lsls r7, r6, #6
0x0081c42e: 02f0effd                 bl #0x81f010
0x0081c432: 0028                     cmp r0, #0
0x0081c434: 06d0                     beq #0x81c444
0x0081c436: e7f75ffc                 bl #0x803cf8
0x0081c43a: 4b46                     mov r3, sb
0x0081c43c: 0ff2a862                 addw r2, pc, #0x6a8
0x0081c440: 02f0fafc                 bl #0x81ee38
0x0081c444: d8e1                     b #0x81c7f8
0x0081c446: 02f0e3fd                 bl #0x81f010
0x0081c44a: 30b1                     cbz r0, #0x81c45a
0x0081c44c: e7f754fc                 bl #0x803cf8
0x0081c450: 4b46                     mov r3, sb
0x0081c452: 0ff2c462                 addw r2, pc, #0x6c4
0x0081c456: 02f0effc                 bl #0x81ee38
0x0081c45a: 6068                     ldr r0, [r4, #4]
0x0081c45c: 401e                     subs r0, r0, #1
0x0081c45e: 0628                     cmp r0, #6
0x0081c460: 00f29a80                 bhi.w #0x81c598
0x0081c464: dfe800f0                 tbb [pc, r0]
0x0081c468: 040b                     lsrs r4, r0, #0xc
0x0081c46a: 1298                     ldr r0, [sp, #0x48]
0x0081c46c: 746d                     ldr r4, [r6, #0x54]
0x0081c46e: 4e00                     lsls r6, r1, #1
0x0081c470: 02f0cefd                 bl #0x81f010
0x0081c474: 18b1                     cbz r0, #0x81c47e
0x0081c476: e7f73ffc                 bl #0x803cf8
0x0081c47a: 02f0b5fc                 bl #0x81ede8
0x0081c47e: 02f0c7fd                 bl #0x81f010
0x0081c482: 18b1                     cbz r0, #0x81c48c
0x0081c484: e7f738fc                 bl #0x803cf8
0x0081c488: 02f0aefc                 bl #0x81ede8
0x0081c48c: 02f0c0fd                 bl #0x81f010
0x0081c490: 18b1                     cbz r0, #0x81c49a
0x0081c492: e7f731fc                 bl #0x803cf8
0x0081c496: 02f0a7fc                 bl #0x81ede8
0x0081c49a: 0020                     movs r0, #0
0x0081c49c: 8df80400                 strb.w r0, [sp, #4]
0x0081c4a0: adf80600                 strh.w r0, [sp, #6]
0x0081c4a4: 01aa                     add r2, sp, #4
0x0081c4a6: 3068                     ldr r0, [r6]
0x0081c4a8: 0368                     ldr r3, [r0]
0x0081c4aa: d3f88c30                 ldr.w r3, [r3, #0x8c]
0x0081c4ae: 0df10601                 add.w r1, sp, #6
0x0081c4b2: 9847                     blx r3
0x0081c4b4: 9df80400                 ldrb.w r0, [sp, #4]
0x0081c4b8: 60b9                     cbnz r0, #0x81c4d4
0x0081c4ba: 0ff28c60                 addw r0, pc, #0x68c
0x0081c4be: bdf80620                 ldrh.w r2, [sp, #6]
0x0081c4c2: 0090                     str r0, [sp]
0x0081c4c4: 0023                     movs r3, #0
0x0081c4c6: 2568                     ldr r5, [r4]
0x0081c4c8: d5f81851                 ldr.w r5, [r5, #0x118]
0x0081c4cc: 48f20601                 movw r1, #0x8006
0x0081c4d0: 2046                     mov r0, r4
0x0081c4d2: a847                     blx r5
0x0081c4d4: 2168                     ldr r1, [r4]
0x0081c4d6: d1f8e810                 ldr.w r1, [r1, #0xe8]
0x0081c4da: 2046                     mov r0, r4
0x0081c4dc: 8847                     blx r1
0x0081c4de: b068                     ldr r0, [r6, #8]
0x0081c4e0: 10b1                     cbz r0, #0x81c4e8
0x0081c4e2: 0168                     ldr r1, [r0]
0x0081c4e4: 896d                     ldr r1, [r1, #0x58]
0x0081c4e6: 8847                     blx r1
0x0081c4e8: 00f04bfc                 bl #0x81cd82
0x0081c4ec: 30b1                     cbz r0, #0x81c4fc
0x0081c4ee: e7f703fc                 bl #0x803cf8
0x0081c4f2: c949                     ldr r1, [pc, #0x324]
0x0081c4f4: 0ff27062                 addw r2, pc, #0x670
0x0081c4f8: 00f03ffc                 bl #0x81cd7a
0x0081c4fc: 0020                     movs r0, #0
0x0081c4fe: aaf81c00                 strh.w r0, [sl, #0x1c]
0x0081c502: 87e1                     b #0x81c814
0x0081c504: 02f084fd                 bl #0x81f010
0x0081c508: 40b1                     cbz r0, #0x81c51c
0x0081c50a: e7f7f5fb                 bl #0x803cf8
0x0081c50e: e988                     ldrh r1, [r5, #6]
0x0081c510: 0ff26062                 addw r2, pc, #0x660
0x0081c514: 0091                     str r1, [sp]
0x0081c516: 4b46                     mov r3, sb
0x0081c518: 02f06cfc                 bl #0x81edf4
0x0081c51c: 2268                     ldr r2, [r4]
0x0081c51e: d2f85421                 ldr.w r2, [r2, #0x154]
0x0081c522: 0221                     movs r1, #2
0x0081c524: 2046                     mov r0, r4
0x0081c526: 9047                     blx r2
0x0081c528: 2268                     ldr r2, [r4]
0x0081c52a: d2f85421                 ldr.w r2, [r2, #0x154]
0x0081c52e: 0321                     movs r1, #3
0x0081c530: 2046                     mov r0, r4
0x0081c532: 9047                     blx r2
0x0081c534: 2268                     ldr r2, [r4]
0x0081c536: d2f85421                 ldr.w r2, [r2, #0x154]
0x0081c53a: 0421                     movs r1, #4
0x0081c53c: 2046                     mov r0, r4
0x0081c53e: 9047                     blx r2
0x0081c540: 68e1                     b #0x81c814
0x0081c542: 02f065fd                 bl #0x81f010
0x0081c546: 18b1                     cbz r0, #0x81c550
0x0081c548: e7f7d6fb                 bl #0x803cf8
0x0081c54c: 02f04cfc                 bl #0x81ede8
0x0081c550: 02f05efd                 bl #0x81f010
0x0081c554: 18b1                     cbz r0, #0x81c55e
0x0081c556: e7f7cffb                 bl #0x803cf8
0x0081c55a: 02f045fc                 bl #0x81ede8
0x0081c55e: 0020                     movs r0, #0
