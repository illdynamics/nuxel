008132c0: bl         #0x803cf8
008132c4: ldr        r1, [r4, #8]
008132c6: addw       r2, pc, #0x2cc
008132ca: str        r1, [sp]
008132cc: movs       r1, #0x4b
008132ce: ldr        r3, [r4, #4]
008132d0: bl         #0x803d00
008132d4: b          #0x813338
008132d6: bl         #0x813654
008132da: cbz        r0, #0x8132e8
008132dc: bl         #0x803cf8
008132e0: addw       r2, pc, #0x2fc
008132e4: bl         #0x813642
008132e8: bl         #0x813676
008132ec: bl         #0x81f09c
008132f0: b          #0x813338
008132f2: bl         #0x813654
008132f6: cbz        r0, #0x813338
008132f8: bl         #0x803cf8
008132fc: addw       r2, pc, #0x2f0
00813300: bl         #0x813642
00813304: b          #0x813338
00813306: bl         #0x813654
0081330a: cbz        r0, #0x813318
0081330c: bl         #0x803cf8
00813310: addw       r2, pc, #0x2f8
00813314: bl         #0x813642
00813318: bl         #0x813676
0081331c: bl         #0x81f0fe
00813320: b          #0x813338
00813322: bl         #0x813654
00813326: cbz        r0, #0x813334
00813328: bl         #0x803cf8
0081332c: addw       r2, pc, #0x2f4
00813330: bl         #0x813642
00813334: bl         #0x81365a
00813338: bl         #0x813654
0081333c: cbz        r0, #0x81334a
0081333e: bl         #0x803cf8
00813342: addw       r2, pc, #0x2f0
00813346: bl         #0x813642
0081334a: mov        r0, r4
0081334c: bl         #0x812a5c
00813350: pop.w      {r0, r1, r4, r5, r6, r7, r8, sb, sl, pc}
00813354: b          #0x8135a8
00813356: lsls       r2, r0, #2
00813358: movs       r0, r0
0081335a: movs       r0, r0
0081335c: b          #0x8137a0
0081335e: lsls       r1, r2, #2
00813360: ldr        r7, [r0, #0x44]
00813362: str        r5, [r1, #0x54]
00813364: str        r7, [r3, r1]
00813366: ldr        r1, [pc, #0x194]
00813368: ldr        r1, [pc, #0x198]
0081336a: strb       r5, [r5, #1]
0081336c: movs       r0, #0x6c
0081336e: str        r3, [r2, #0x54]
00813370: str        r4, [r6, r1]
00813372: adds       r2, #0x65
00813374: str        r5, [r1, #0x54]
00813376: str        r0, [r2, #0x14]
00813378: ldr        r3, [r4, #0x34]
0081337a: strb       r5, [r4, #0x11]
0081337c: strb       r0, [r4, #0xc]
0081337e: ldrb       r1, [r5, #9]
00813380: subs       r5, #0x65
00813382: str        r5, [r4, #0x40]
00813384: str        r0, [r4, #0x10]
00813386: movs       r0, #0x74
00813388: ldr        r5, [r4, #0x40]
0081338a: lsrs       r5, r6, #9
0081338c: movs       r0, r0
0081338e: movs       r0, r0
00813390: ldr        r1, [r1, #0x44]
00813392: str        r4, [r5, #0x54]
00813394: str        r7, [r4, #0x14]
00813396: movs       r0, #0x6c
00813398: cmp        r5, sb
0081339a: mov        r1, sb
0081339c: ldr        r5, [pc, #0x80]
0081339e: str        r3, [r6, #0x74]
008133a0: ldr        r4, [pc, #0x80]
008133a2: ldr        r5, [r4, #0x64]
008133a4: strb       r7, [r4, #0x11]
008133a6: subs       r2, #0x68
008133a8: movs       r5, #0x20
008133aa: lsrs       r4, r4, #9
008133ac: movs       r0, r0
008133ae: movs       r0, r0
008133b0: str        r7, [r0, #0x14]
008133b2: str        r2, [r6, #0x24]
008133b4: str        r1, [r4, #0x74]
008133b6: movs       r0, #0x65
008133b8: str        r4, [r0, #0x14]
008133ba: str        r4, [r6, #0x14]
008133bc: movs       r0, #0x3a
008133be: str        r5, [r4, #0x40]
008133c0: movs       r2, r1
008133c2: movs       r0, r0
008133c4: cmp        r5, sb
008133c6: mov        r1, sb
008133c8: orrs       r0, r4
008133ca: str        r0, [r5, #0x54]
008133cc: ldr        r3, [r4, #0x34]
008133ce: strb       r3, [r6, #0x15]
008133d0: movs       r0, #0x6d
008133d2: strb       r5, [r0, #9]
008133d4: ldr        r2, [r6, #0x74]
008133d6: lsrs       r2, r6, #9
008133d8: movs       r0, r0
008133da: movs       r0, r0
008133dc: ldr        r7, [r0, #0x44]
008133de: str        r5, [r1, #0x54]
008133e0: str        r7, [r3, r1]
008133e2: ldr        r1, [pc, #0x194]
008133e4: ldr        r1, [pc, #0x198]
008133e6: strb       r5, [r5, #1]
008133e8: movs       r0, #0x6c
008133ea: str        r3, [r2, #0x54]
008133ec: str        r4, [r6, r1]
008133ee: adds       r2, #0x65
008133f0: str        r5, [r1, #0x54]
008133f2: str        r0, [r2, #0x14]
008133f4: ldr        r3, [r4, #0x34]
008133f6: strb       r5, [r4, #0x11]
008133f8: ldr        r5, [pc, #0x80]
008133fa: ldr        r1, [pc, #0x114]
008133fc: ldrsh      r6, [r0, r5]
008133fe: ldrsb      r3, [r2, r5]
00813400: strb       r7, [r3, r5]
00813402: ldr        r4, [pc, #0x140]
00813404: adcs       r7, r1
00813406: ldrsh      r4, [r0, r5]
00813408: strh       r5, [r1, r5]
0081340a: lsrs       r7, r0, #9
0081340c: movs       r0, r0
0081340e: movs       r0, r0
00813410: cmp        r5, sb
00813412: mov        r1, sb
00813414: strh       r7, [r3, r5]
00813416: ldrsh      r7, [r2, r5]
00813418: str        r5, [r2, r1]
0081341a: ldr        r7, [pc, #0x130]
0081341c: add        r1, r8
0081341e: ldr        r5, [pc, #0x17c]
00813420: bx         sl
00813422: ldr        r0, [r4, #0x10]
00813424: movs       r0, #0x6e
00813426: cmp        r5, sb
00813428: mov        r1, sb
0081342a: strh       r7, [r3, r5]
0081342c: adcs       r4, r2
0081342e: cmp        r4, sl
00813430: cmp        r7, fp
00813432: strh       r2, [r2, r1]
00813434: strh       r7, [r1, r1]
00813436: lsrs       r1, r4, #8
00813438: movs       r0, r0
0081343a: movs       r0, r0
0081343c: str        r3, [r2, #0x54]
0081343e: str        r4, [r6, r1]
00813440: adds       r2, #0x65
00813442: str        r5, [r1, #0x54]
00813444: str        r4, [r0, #0x14]
00813446: str        r4, [r6, #0x14]
00813448: ldr        r1, [pc, #0x80]
0081344a: ldr        r6, [pc, #0x11c]
0081344c: strh       r7, [r1, r1]
0081344e: add        r5, r8
00813450: str        r0, [r4, #0x10]
00813452: movs       r0, #0x73
00813454: cmp        r5, sb
00813456: ldr        r0, [r4, #0x10]
00813458: movs       r0, #0x73
0081345a: str        r2, [r6, #0x54]
0081345c: str        r3, [r6, #0x54]
0081345e: ldr        r4, [r6, #0x14]
00813460: str        r6, [r5, #0x74]
00813462: movs       r2, r1
00813464: cmp        r5, sb
00813466: mov        r1, sb
00813468: cmp        r0, r4
0081346a: strb       r0, [r7, #0x11]
0081346c: strb       r5, [r4, #9]
0081346e: str        r6, [r5, #0x14]
00813470: movs       r0, #0x6c
00813472: str        r0, [r5, #0x14]
00813474: str        r6, [r5, #0x44]
00813476: str        r4, [r5, #0x54]
00813478: movs       r0, #0x72
0081347a: ldr        r3, [r4, #0x74]
0081347c: strb       r5, [r5, #1]
0081347e: str        r4, [r5, #0x54]
00813480: str        r4, [r6, #0x54]
00813482: ldrb       r4, [r5, #5]
00813484: ldr        r0, [r4]
00813486: ldr        r1, [r4, #0x64]
00813488: ldr        r4, [r4, #0x44]
0081348a: str        r5, [r4, #0x44]
0081348c: ldr        r0, [r4, #0x50]
0081348e: strb       r5, [r4, #0xd]
00813490: str        r3, [r6, #0x14]
00813492: str        r7, [r4, #0x54]
00813494: ldr        r0, [r4, #0x10]
00813496: movs       r0, #0x64
00813498: str        r5, [r4, #0x40]
0081349a: movs       r2, r1
0081349c: cmp        r5, sb
0081349e: mov        r1, sb
008134a0: muls       r7, r3, r7
008134a2: ldr        r6, [pc, #0x13c]
008134a4: strh       r4, [r2, r1]
008134a6: ldr        r4, [pc, #0x13c]
008134a8: ldr        r5, [pc, #0x17c]
008134aa: bx         sl
008134ac: movs       r2, r1
008134ae: movs       r0, r0
008134b0: str        r0, [r2, #0x54]
008134b2: subs       r6, #0x2d
008134b4: str        r5, [r1, #0x54]
008134b6: movs       r0, #0x3a
008134b8: str        r2, [r6, #0x54]
008134ba: str        r3, [r4, #0x54]
008134bc: strb       r1, [r5, #0x19]
008134be: str        r5, [r4, #0x44]
008134c0: movs       r0, r4
008134c2: movs       r0, r0
008134c4: str        r0, [r2, #0x14]
008134c6: strb       r3, [r6, #0xd]
008134c8: ldr        r4, [r6, #4]
008134ca: ldr        r2, [r6, #0x74]
008134cc: str        r5, [r6, #0x74]
008134ce: lsrs       r0, r5, #9
008134d0: movs       r0, r0
008134d2: movs       r0, r0
008134d4: cmp        r5, sb
008134d6: mov        r1, sb
008134d8: muls       r7, r3, r7
008134da: ldr        r6, [pc, #0x13c]
008134dc: ldr        r1, [pc, #0x118]
008134de: ldrsh      r7, [r0, r5]
008134e0: cmp        r3, sl
008134e2: ldrsh      r4, [r2, r5]
008134e4: strh       r5, [r1, r5]
008134e6: lsrs       r7, r0, #9
008134e8: movs       r0, r0
008134ea: movs       r0, r0
008134ec: cmp        r5, sb
008134ee: mov        r1, sb
008134f0: muls       r7, r3, r7
008134f2: ldr        r6, [pc, #0x13c]
008134f4: ldr        r1, [pc, #0x118]
008134f6: ldrsh      r7, [r0, r5]
008134f8: cmp        r7, r8
008134fa: ldrsh      r4, [r2, r5]
008134fc: strh       r5, [r1, r5]
008134fe: lsrs       r7, r0, #9
00813500: movs       r0, r0
00813502: movs       r0, r0
00813504: cmp        r5, sb
00813506: mov        r1, sb
00813508: adcs       r7, r3
0081350a: add        r1, sb
0081350c: ldr        r6, [pc, #0x124]
0081350e: ldrsh      r7, [r0, r5]
00813510: strh       r5, [r1, r5]
00813512: lsrs       r7, r0, #9
00813514: movs       r0, r0
00813516: movs       r0, r0
00813518: cmp        r5, sb
0081351a: mov        r1, sb
0081351c: add        r7, fp
0081351e: strb       r1, [r0, r1]
00813520: ldrsh      r1, [r0, r5]
00813522: ldr        r1, [pc, #0x104]
00813524: ldr        r1, [pc, #0x110]
00813526: bxns       sb
00813528: ldr        r5, [pc, #0x17c]
0081352a: bx         sl
0081352c: cmp        r5, #0x20
0081352e: ldr        r0, [r4, #0x10]
00813530: ldr        r7, [r4, #0x64]
00813532: strb       r7, [r5, #9]
00813534: str        r5, [r4, #0x44]
00813536: movs       r2, r1
00813538: cmp        r5, sb
0081353a: mov        r1, sb
0081353c: strb       r7, [r3, r1]
0081353e: strh       r5, [r0, r5]
00813540: ldrsh      r4, [r2, r5]
00813542: cmp        r2, sl
00813544: strb       r1, [r2, r5]
00813546: strh       r5, [r0, r5]
00813548: ldrsh      r4, [r2, r5]
0081354a: strh       r5, [r1, r5]
0081354c: lsrs       r7, r0, #9
0081354e: movs       r0, r0
00813550: cmp        r5, sb
00813552: mov        r1, sb
00813554: strh       r7, [r3, r5]
00813556: ldrsh      r7, [r2, r5]
00813558: str        r5, [r2, r1]
0081355a: ldr        r7, [pc, #0x130]
0081355c: add        r1, r8
0081355e: ldr        r5, [pc, #0x17c]
00813560: bx         sl
00813562: movs       r2, r1
00813564: cmp        r5, sb
00813566: mov        r1, sb
00813568: ldr        r4, [pc, #0x17c]
0081356a: bxns       sb
0081356c: ldr        r1, [pc, #0x11c]
0081356e: bxns       sb
00813570: ldr        r5, [pc, #0x17c]
00813572: bx         sl
00813574: movs       r2, r1
00813576: movs       r0, r0
00813578: cmp        r5, sb
0081357a: mov        r1, sb
0081357c: str        r7, [r3, r1]
0081357e: strh       r1, [r0, r5]
00813580: ldrsh      r3, [r2, r5]
00813582: ldr        r0, [pc, #0x150]
00813584: strb       r2, [r2, r5]
00813586: ldr        r5, [pc, #0x17c]
00813588: add        r7, sb
0081358a: ldrsh      r5, [r0, r5]
0081358c: strh       r5, [r1, r5]
0081358e: lsrs       r7, r0, #9
00813590: movs       r0, r0
00813592: movs       r0, r0
00813594: strb       r5, [r1, #0x15]
00813596: strb       r3, [r6, #0x11]
00813598: str        r0, [r4, #0x20]
0081359a: movs       r0, #0x65
0081359c: ldr        r1, [r5, #0x64]
0081359e: strb       r0, [r4]
008135a0: strb       r1, [r4, #0xd]
008135a2: strb       r3, [r6, #0x11]
008135a4: strb       r0, [r5, #9]
008135a6: strb       r7, [r5, #0x15]
008135a8: ldr        r7, [r4, #4]
008135aa: ldr        r0, [r4, #0x50]
008135ac: str        r7, [r5, #0x44]
008135ae: movs       r0, #0x65
008135b0: ldr        r4, [r6, #0x74]
008135b2: strb       r0, [r4, #0xc]
008135b4: ldr        r5, [r4, #0x64]
008135b6: movs       r0, #0x64
008135b8: str        r0, [r6, #0x14]
008135ba: strb       r3, [r6, #0xd]
008135bc: ldr        r4, [r6, #4]
008135be: ldr        r2, [r6, #0x74]
008135c0: str        r5, [r6, #0x74]
008135c2: movs       r0, #0x68
008135c4: str        r0, [r6, #0x14]
008135c6: ldr        r3, [r4, #0x34]
008135c8: strb       r5, [r4, #0x11]
008135ca: movs       r0, #0x73
008135cc: strb       r3, [r6, #0x11]
008135ce: strb       r1, [r4, #0x11]
008135d0: movs       r0, #0x65
008135d2: str        r5, [r4, #0x40]
008135d4: movs       r0, #0x2c
008135d6: strb       r4, [r6, #9]
008135d8: ldr        r1, [r4, #0x64]
008135da: movs       r5, #0x20
008135dc: lsrs       r4, r4, #9
008135de: movs       r0, r0
008135e0: cmp        r5, sb
008135e2: mov        r1, sb
008135e4: add        r7, fp
008135e6: muls       r1, r0, r1
008135e8: ldr        r5, [pc, #0x17c]
008135ea: bx         sl
008135ec: movs       r2, r1
008135ee: movs       r0, r0
008135f0: cmp        r5, sb
008135f2: mov        r1, sb
008135f4: strh       r7, [r3, r5]
008135f6: ldr        r6, [pc, #0x114]
008135f8: ldr        r7, [pc, #0x14c]
008135fa: ldrsh      r2, [r2, r5]
008135fc: ldr        r7, [pc, #0x10c]
008135fe: strb       r6, [r1, r1]
00813600: ldr        r7, [pc, #0x148]
00813602: ldrsh      r4, [r1, r5]
00813604: strh       r5, [r1, r5]
00813606: lsrs       r7, r0, #9
00813608: movs       r0, r0
0081360a: movs       r0, r0
0081360c: cmp        r5, sb
0081360e: mov        r1, sb
00813610: ldr        r7, [pc, #0x17c]
00813612: muls       r6, r1, r6
00813614: ldr        r1, [pc, #0x120]
00813616: ldrsh      r0, [r2, r5]
00813618: ldr        r7, [pc, #0x10c]
0081361a: mov        r6, sb
0081361c: bx         sb
0081361e: ldr        r5, [pc, #0x17c]
00813620: bx         sl
00813622: movs       r2, r1
00813624: str        r4, [r4, #0x54]
00813626: str        r6, [r4, #0x14]
00813628: ldr        r5, [r6, #0x44]
0081362a: movs       r0, #0x74
0081362c: strb       r5, [r5, #0xd]
0081362e: lsrs       r7, r4, #9
00813630: movs       r0, r0
00813632: movs       r0, r0
00813634: strb       r0, [r2, #0x15]
00813636: strb       r5, [r5, #1]
00813638: strb       r5, [r0, #0x19]
0081363a: ldr        r5, [r4, #0x64]
0081363c: strb       r4, [r6, #0xd]
0081363e: movs       r2, r1
00813640: mov        r2, sl
00813642: movs       r1, #0x97
00813644: b.w        #0x803d00
00813648: movs       r1, #0x4f
0081364a: b.w        #0x803d00
0081364e: movs       r0, #0x4b
00813650: b.w        #0x803d40
00813654: movs       r0, #0x97
00813656: b.w        #0x803d40
0081365a: str        r6, [sp]
0081365c: movs       r3, #0
0081365e: ldrh       r2, [r5]
00813660: ldr        r5, [r4]
00813662: ldr.w      r5, [r5, #0x118]
00813666: mov        r1, r7
00813668: mov        r0, r4
0081366a: bx         r5
0081366c: mov        r3, r6
0081366e: mov        r2, r7
00813670: movs       r1, #0x4b
00813672: b.w        #0x803d00
00813676: mov        r2, r8
00813678: mov        r1, r5
0081367a: mov        r0, r4
0081367c: bx         lr
0081367e: push.w     {r4, r5, r6, r7, r8, sb, lr}
00813682: mov        r8, r0
00813684: sub        sp, #0x14
00813686: bl         #0x814e5a
0081368a: cbz        r0, #0x8136a4
0081368c: bl         #0x803cf8
00813690: bl         #0x803d58
00813694: mov        r4, r0
00813696: bl         #0x803cf8
0081369a: mov        r3, r4
0081369c: addw       r2, pc, #0x144
008136a0: bl         #0x814ea4
008136a4: mov.w      sb, #0x1780
008136a8: ldrb.w     r0, [sb, r8]
008136ac: cmp        r0, #0
008136ae: bne.w      #0x8137e0
008136b2: add.w      r6, r8, #0x1500
008136b6: movs       r1, #8
008136b8: ldr        r0, [r6, #0x50]!
008136bc: ldr        r2, [r0]
008136be: ldr        r2, [r2, #0x2c]
008136c0: blx        r2
008136c2: movs       r0, #0
008136c4: bl         #0x813818
008136c8: add.w      r7, r8, #0x1600
008136cc: bl         #0x808bd0
008136d0: adds       r7, #0xc8
008136d2: mov        r3, r8
008136d4: ldr        r1, [r7, #0x50]
008136d6: str        r1, [sp, #4]
008136d8: movs       r1, #0
008136da: str        r1, [sp]
008136dc: ldr        r4, [r0]
008136de: ldr        r2, [r6, #0xc]
008136e0: ldr.w      ip, [r4, #0x14]
008136e4: ldr.w      r4, [pc, #0xd54]
008136e8: blx        ip
008136ea: cbz        r0, #0x8136f0
008136ec: str        r0, [r6, #8]
008136ee: b          #0x8136fe
008136f0: bl         #0x803cf8
008136f4: movw       r2, #0x2cd
008136f8: mov        r1, r4
008136fa: bl         #0x811c88
008136fe: add.w      r2, r8, #0x1500
00813702: ldr        r1, [r6, #8]
00813704: adds       r2, #0x68
00813706: add        r0, sp, #4
00813708: bl         #0x81f484
0081370c: mov        r1, r0
0081370e: ldr        r0, [r6]
00813710: ldr        r2, [r0]
00813712: ldr        r2, [r2, #0x14]
00813714: blx        r2
00813716: ldr        r0, [r6, #0x48]
00813718: ldr.w      r1, [pc, #0xd24]
0081371c: cmp        r0, r1
0081371e: bhs        #0x81372e
00813720: bl         #0x803cf8
00813724: movw       r2, #0x2d5
00813728: mov        r1, r4
0081372a: bl         #0x811c88
0081372e: mov        r0, r8
00813730: bl         #0x813824
00813734: ldr        r4, [r6, #8]
00813736: cbz        r4, #0x813790
00813738: ldrh       r0, [r7, #2]
0081373a: subs       r5, r0, #1
0081373c: ldrh       r0, [r7, #4]
0081373e: sbcs       r5, r5
00813740: bl         #0x8025cc
00813744: movs       r2, #0
00813746: ldr.w      r3, [pc, #0xcfc]
0081374a: bl         #0x8025ac
0081374e: movs       r2, #0
00813750: ldr.w      r3, [pc, #0xcf4]
00813754: bl         #0x8025ac
00813758: bl         #0x8125a0
0081375c: ldr        r3, [r4]
0081375e: ldr        r3, [r3, #0x34]
00813760: mov        r2, r0
00813762: lsrs       r1, r5, #0x1f
00813764: mov        r0, r4
00813766: blx        r3
00813768: ldr        r0, [r6, #8]
0081376a: cbz        r0, #0x813790
0081376c: ldrh       r1, [r7]
0081376e: cmp        r1, #1
00813770: ite        eq
00813772: moveq      r1, #0
00813774: movne      r1, #1
00813776: ldr        r2, [r0]
00813778: ldr        r2, [r2, #0x38]
0081377a: blx        r2
0081377c: ldr        r0, [r6, #8]
0081377e: cbz        r0, #0x813790
00813780: ldrh       r1, [r7, #0x34]
00813782: str        r1, [sp]
00813784: ldrh       r3, [r7, #0x32]
00813786: ldrh       r2, [r7, #0x30]
00813788: ldrh       r1, [r7, #0x2e]
0081378a: ldr        r7, [r0]
0081378c: ldr        r7, [r7, #0x3c]
0081378e: blx        r7
00813790: ldr        r1, [r6, #8]
00813792: add.w      r0, r8, #0x1700
00813796: movs       r2, #0
00813798: bl         #0x812a56
0081379c: movs       r0, #1
0081379e: strb.w     r0, [sb, r8]
008137a2: bl         #0x814e5a
008137a6: cbz        r0, #0x8137b4
008137a8: bl         #0x803cf8
008137ac: addw       r2, pc, #0x5c
008137b0: bl         #0x8148d4
008137b4: movw       r1, #0x159c
008137b8: ldrb.w     r0, [r1, r8]
008137bc: cmp        r0, #0
008137be: itt        ne
008137c0: ldrne      r0, [r6, #8]
008137c2: cmpne      r0, #0
008137c4: beq        #0x8137ce
008137c6: ldr        r2, [r0]
008137c8: ldr        r2, [r2, #0x28]
008137ca: add        r1, r8
008137cc: blx        r2
008137ce: add.w      r0, r8, #0x1c00
008137d2: movs       r1, #1
008137d4: adds       r0, #0xf0
008137d6: bl         #0x804f6c
008137da: add        r0, sp, #4
008137dc: bl         #0x812608
008137e0: b.w        #0x814e0c
008137e4: ldr        r7, [r0, #0x44]
008137e6: str        r5, [r1, #0x54]
