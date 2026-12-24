0x808350  push       {r4, lr}
0x808352  sub        sp, #0x20
0x808354  mov        r4, r0
0x808356  movs       r2, #9
0x808358  addw       r1, pc, #0x320
0x80835c  bl         #0x808278
0x808360  cbnz       r0, #0x80836a
0x808362  bl         #0x8029ac
0x808366  add        sp, #0x20
0x808368  pop        {r4, pc}
0x80836a  movs       r2, #0x10
0x80836c  addw       r1, pc, #0x318
0x808370  mov        r0, r4
0x808372  bl         #0x808278
0x808376  cbnz       r0, #0x808390
0x808378  mov.w      r0, #0x3e8
0x80837c  str        r0, [sp]
0x80837e  str        r0, [sp, #4]
0x808380  movs       r0, #0xa
0x808382  str        r0, [sp, #8]
0x808384  movs       r0, #0x32
0x808386  str        r0, [sp, #0xc]
0x808388  movs       r0, #0
0x80838a  strh.w     r0, [sp, #0x10]
0x80838e  b          #0x8083ba
0x808390  movs       r2, #0xa
0x808392  addw       r1, pc, #0x308
0x808396  mov        r0, r4
0x808398  bl         #0x808278
0x80839c  cbnz       r0, #0x8083ca
0x80839e  mov.w      r0, #0x3e8
0x8083a2  str        r0, [sp]
0x8083a4  str        r0, [sp, #4]
0x8083a6  movs       r0, #0xa
0x8083a8  str        r0, [sp, #8]
0x8083aa  movs       r0, #0x32
0x8083ac  str        r0, [sp, #0xc]
0x8083ae  movs       r0, #1
0x8083b0  strb.w     r0, [sp, #0x10]
0x8083b4  movs       r0, #0
0x8083b6  strb.w     r0, [sp, #0x11]
0x8083ba  str        r0, [sp, #0x14]
0x8083bc  str        r0, [sp, #0x18]
0x8083be  str        r0, [sp, #0x1c]
0x8083c0  mov        r0, sp
0x8083c2  bl         #0x802914
0x8083c6  add        sp, #0x20
0x8083c8  pop        {r4, pc}
0x8083ca  movs       r2, #0xf
0x8083cc  addw       r1, pc, #0x2d8
0x8083d0  mov        r0, r4
0x8083d2  bl         #0x808278
0x8083d6  cbnz       r0, #0x8083ee
0x8083d8  mov        r2, r4
0x8083da  addw       r1, pc, #0x2dc
0x8083de  movs       r0, #0x83
0x8083e0  bl         #0x801cbc
0x8083e4  ldr        r0, [pc, #0x19c]
0x8083e6  bl         #0x8029f8
0x8083ea  add        sp, #0x20
0x8083ec  pop        {r4, pc}
0x8083ee  movs       r2, #0xc
0x8083f0  addw       r1, pc, #0x2e8
0x8083f4  mov        r0, r4
0x8083f6  bl         #0x808278
0x8083fa  cbnz       r0, #0x808410
0x8083fc  mov        r2, r4
0x8083fe  addw       r1, pc, #0x2b8
0x808402  movs       r0, #0x83
0x808404  bl         #0x801cbc
0x808408  bl         #0x802a18
0x80840c  add        sp, #0x20
0x80840e  pop        {r4, pc}
0x808410  movs       r2, #0xd
0x808412  addw       r1, pc, #0x2d8
0x808416  mov        r0, r4
0x808418  bl         #0x808278
0x80841c  cbnz       r0, #0x80842e
0x80841e  mov        r2, r4
0x808420  addw       r1, pc, #0x294
0x808424  movs       r0, #0x83
0x808426  bl         #0x801cbc
0x80842a  movs       r0, #0
0x80842c  b          #0x80844a
0x80842e  movs       r2, #0xe
0x808430  addw       r1, pc, #0x2c8
0x808434  mov        r0, r4
0x808436  bl         #0x808278
0x80843a  cbnz       r0, #0x808452
0x80843c  mov        r2, r4
0x80843e  addw       r1, pc, #0x278
0x808442  movs       r0, #0x83
0x808444  bl         #0x801cbc
0x808448  movs       r0, #1
0x80844a  bl         #0x802a28
0x80844e  add        sp, #0x20
0x808450  pop        {r4, pc}
0x808452  movs       r2, #0xd
0x808454  addw       r1, pc, #0x2b4
0x808458  mov        r0, r4
0x80845a  bl         #0x808278
0x80845e  cbnz       r0, #0x808476
0x808460  mov        r2, r4
0x808462  addw       r1, pc, #0x254
0x808466  movs       r0, #0x83
0x808468  bl         #0x801cbc
0x80846c  movs       r0, #1
0x80846e  bl         #0x802a54
0x808472  add        sp, #0x20
0x808474  pop        {r4, pc}
0x808476  movs       r2, #0x13
0x808478  addw       r1, pc, #0x2a0
0x80847c  mov        r0, r4
0x80847e  bl         #0x808278
0x808482  cbnz       r0, #0x808498
0x808484  mov        r2, r4
0x808486  addw       r1, pc, #0x230
0x80848a  movs       r0, #0x83
0x80848c  bl         #0x801cbc
0x808490  movs       r2, #1
0x808492  movs       r1, #0
0x808494  movs       r0, #0
0x808496  b          #0x80851c
0x808498  movs       r2, #0x26
0x80849a  addw       r1, pc, #0x294
0x80849e  mov        r0, r4
0x8084a0  bl         #0x808278
0x8084a4  cbnz       r0, #0x8084ba
0x8084a6  mov        r2, r4
0x8084a8  addw       r1, pc, #0x20c
0x8084ac  movs       r0, #0x83
0x8084ae  bl         #0x801cbc
0x8084b2  movs       r2, #0
0x8084b4  addw       r1, pc, #0x2a0
0x8084b8  b          #0x80851a
0x8084ba  movs       r2, #0x2b
0x8084bc  addw       r1, pc, #0x2ac
0x8084c0  mov        r0, r4
0x8084c2  bl         #0x808278
0x8084c6  cbnz       r0, #0x8084dc
0x8084c8  mov        r2, r4
0x8084ca  addw       r1, pc, #0x1ec
0x8084ce  movs       r0, #0x83
0x8084d0  bl         #0x801cbc
0x8084d4  movs       r2, #4
0x8084d6  addw       r1, pc, #0x280
0x8084da  b          #0x80851a
0x8084dc  movs       r2, #0x25
0x8084de  addw       r1, pc, #0x2b8
0x8084e2  mov        r0, r4
0x8084e4  bl         #0x808278
0x8084e8  cbnz       r0, #0x8084fa
0x8084ea  mov        r2, r4
0x8084ec  addw       r1, pc, #0x1c8
0x8084f0  movs       r0, #0x83
0x8084f2  bl         #0x801cbc
0x8084f6  movs       r2, #0
0x8084f8  b          #0x808516
0x8084fa  movs       r2, #0x2a
0x8084fc  addw       r1, pc, #0x2d4
0x808500  mov        r0, r4
0x808502  bl         #0x808278
0x808506  cbnz       r0, #0x808524
0x808508  mov        r2, r4
0x80850a  addw       r1, pc, #0x1ac
0x80850e  movs       r0, #0x83
0x808510  bl         #0x801cbc
0x808514  movs       r2, #4
0x808516  addw       r1, pc, #0x2a8
0x80851a  movs       r0, #1
0x80851c  bl         #0x802a88
0x808520  add        sp, #0x20
0x808522  pop        {r4, pc}
0x808524  movs       r2, #0x58
0x808526  addw       r1, pc, #0x2d8
0x80852a  mov        r0, r4
0x80852c  bl         #0x808278
0x808530  cbnz       r0, #0x808544
0x808532  mov        r2, r4
0x808534  addw       r1, pc, #0x180
0x808538  movs       r0, #0x83
0x80853a  bl         #0x801cbc
0x80853e  movs       r1, #3
0x808540  movs       r0, #1
0x808542  b          #0x808564
0x808544  movs       r2, #0x53
0x808546  addw       r1, pc, #0x314
0x80854a  mov        r0, r4
0x80854c  bl         #0x808278
0x808550  cmp        r0, #0
0x808552  mov        r2, r4
0x808554  bne        #0x80856c
0x808556  addw       r1, pc, #0x160
0x80855a  movs       r0, #0x83
0x80855c  bl         #0x801cbc
0x808560  movs       r1, #2
0x808562  movs       r0, #2
0x808564  bl         #0x802c44
0x808568  add        sp, #0x20
0x80856a  pop        {r4, pc}
0x80856c  addw       r1, pc, #0x340
0x808570  movs       r0, #0x83
0x808572  bl         #0x801cbc
0x808576  add        sp, #0x20
0x808578  pop        {r4, pc}
0x80857a  movs       r0, r0
0x80857c  lsrs       r4, r0, #2
0x80857e  movs       r1, r0
0x808580  cmp        r1, #0xac
0x808582  lsls       r1, r2, #2
0x808584  strh       r5, [r0, #0x1a]
0x808586  lsls       r0, r0, #2
0x808588  ldr        r7, [r0, #0x64]
0x80858a  strb       r3, [r6, #0xd]
0x80858c  strb       r0, [r2, #0x19]
0x80858e  add        r4, lr
0x808590  strb       r1, [r4, #0x11]
0x808592  strh       r1, [r4, r5]
0x808594  str        r4, [r6, #0x14]
0x808596  strb       r2, [r6, #0x11]
0x808598  movs       r5, #0x28
0x80859a  cmp        r1, #0x63
0x80859c  movs       r2, r1
0x80859e  movs       r0, r0
0x8085a0  cmp        r0, #0x40
0x8085a2  cmp        r1, #0x23
0x8085a4  strb       r2, [r0, #9]
0x8085a6  str        r7, [r5, #0x14]
0x8085a8  str        r4, [r4, #0x34]
0x8085aa  ldr        r7, [r5, #0x54]
0x8085ac  adds       r4, #0x20
0x8085ae  adds       r7, #0x37
0x8085b0  cmp        r6, #0x35
0x8085b2  adds       r0, #0x42
0x8085b4  mov        r0, r4
0x8085b6  str        r4, [r5, #0x14]
0x8085b8  strb       r7, [r4, #0x11]
0x8085ba  ldr        r1, [r4, #0x14]
0x8085bc  str        r4, [r5, r1]
0x8085be  strb       r1, [r4, #0x11]
0x8085c0  ldr        r3, [r4, #4]
0x8085c2  strb       r0, [r4, #0x18]
0x8085c4  strb       r5, [r4, #9]
0x8085c6  movs       r0, #0x2e
0x8085c8  adds       r1, #0x34
0x8085ca  adds       r3, #0x30
0x8085cc  subs       r1, #0x39
0x8085ce  cmp        r4, #0x20
0x8085d0  movs       r4, #0x20
0x8085d2  ldr        r6, [r0, #0x14]
0x8085d4  str        r4, [r5, #0x54]
0x8085d6  movs       r0, #0x3a
0x8085d8  cmp        r7, #0x2f
0x8085da  str        r4, [r4, #0x54]
0x8085dc  ldr        r0, [r6, #0x74]
0x8085de  cmp        r7, #0x74
0x8085e0  ldr        r3, [r4, #0x44]
0x8085e2  str        r1, [r5, #0x54]
0x8085e4  strb       r6, [r5, #0x11]
0x8085e6  str        r7, [r5, #0x30]
0x8085e8  strb       r7, [r5, #9]
0x8085ea  cmp        r7, #0x65
0x8085ec  str        r2, [r6, #0x54]
0x8085ee  cmp        r7, #0x6c
0x8085f0  str        r3, [r2, #0x14]
0x8085f2  strb       r5, [r5, #0xd]
0x8085f4  ldr        r5, [r6, #0x64]
0x8085f6  cmp        r7, #0x67
0x8085f8  str        r2, [r0, #0x54]
0x8085fa  ldr        r1, [r7, #0x74]
0x8085fc  str        r6, [r5, #0x44]
0x8085fe  adds       r2, #0x2f
0x808600  cmp        r6, #0x30
0x808602  adds       r2, #0x32
0x808604  adds       r3, #0x2e
0x808606  adds       r1, #0x35
0x808608  adds       r2, #0x33
0x80860a  cmp        r7, #0x38
0x80860c  adds       r1, #0x76
0x80860e  cmp        r7, #0x30
0x808610  strb       r0, [r6, #9]
0x808612  strb       r7, [r5, #1]
0x808614  ldr        r2, [r6, #0x14]
0x808616  strb       r5, [r4, #0x11]
0x808618  strb       r1, [r4, #9]
0x80861a  cmp        r7, #0x79
0x80861c  str        r4, [r4, #0x54]
0x80861e  ldr        r4, [r5, #0x14]
0x808620  str        r6, [r6, #0x54]
0x808622  str        r2, [r6, #0x14]
0x808624  ldr        r2, [r4, #0x44]
0x808626  strb       r5, [r4, #0xd]
0x808628  ldr        r7, [r5, #0x50]
0x80862a  strb       r3, [r4, #0x15]
0x80862c  str        r7, [r3, #0x44]
0x80862e  strb       r5, [r4, #0x19]
0x808630  tst        r7, r5
0x808632  ldr        r5, [pc, #0x10c]
0x808634  adds       r7, #0x34
0x808636  adds       r5, #0x37
0x808638  str        r7, [r5, #0x30]
0x80863a  strb       r3, [r6, #1]
0x80863c  strb       r7, [r5, #0xc]
0x80863e  str        r0, [r5, #0x14]
0x808640  str        r2, [r6, #0x54]
0x808642  cmp        r7, #0x64
0x808644  ldr        r1, [r5, #0x64]
0x808646  ldr        r3, [r4, #0x44]
0x808648  str        r5, [r6, #0x44]
0x80864a  cmp        r7, #0x65
0x80864c  str        r2, [r4, #0x34]
0x80864e  ldrsh      r5, [r5, r5]
0x808650  str        r6, [r6, #0x54]
0x808652  strb       r2, [r6, #0xd]
0x808654  ldr        r1, [r5, #0x74]
0x808656  cmp        r6, #0x6e
0x808658  movs       r0, #0x68
0x80865a  lsrs       r4, r4, #8
0x80865c  movs       r0, r0
0x80865e  movs       r0, r0
0x808660  muls       r4, r0, r4
0x808662  movs       r0, r0
0x808664  strb       r0, [r6, #0x19]
0x808666  ldrsh      r4, [r6, r5]
0x808668  strb       r1, [r4, #1]
0x80866a  ldrsh      r1, [r5, r5]
0x80866c  ldr        r1, [r5, #0x64]
0x80866e  str        r4, [r6, #0x54]
0x808670  ldr        r2, [r6, #0x64]
0x808672  ldr        r1, [r4, #0x44]
0x808674  str        r6, [r5, #0x30]
0x808676  strb       r0, [r6, #1]
0x808678  movs       r0, r0
0x80867a  movs       r0, r0
0x80867c  ldr        r7, [r4, #0x64]
0x80867e  strb       r3, [r6, #0xd]
0x808680  strb       r7, [r3, #0xd]
0x808682  ldr        r4, [r6, #0x74]
0x808684  lsls       r0, r6, #1
0x808686  movs       r0, r0
0x808688  ldr        r7, [r4, #0x64]
0x80868a  strb       r3, [r6, #0xd]
0x80868c  strb       r7, [r3, #0xd]
0x80868e  str        r4, [r6, #0x14]
0x808690  strb       r2, [r6, #0x11]
0x808692  strb       r7, [r3, #0x1d]
0x808694  str        r7, [r3, #0x14]
0x808696  strb       r4, [r4, #9]
0x808698  movs       r0, r0
0x80869a  movs       r0, r0
0x80869c  ldr        r7, [r4, #0x64]
0x80869e  strb       r3, [r6, #0xd]
0x8086a0  strb       r7, [r3, #0xd]
0x8086a2  str        r4, [r6, #0x14]
0x8086a4  strb       r2, [r6, #0x11]
0x8086a6  movs       r0, r0
0x8086a8  str        r2, [r6, #0x54]
0x8086aa  ldr        r7, [r4, #0x14]
0x8086ac  strb       r3, [r6, #0x11]
0x8086ae  strb       r5, [r4, #9]
0x8086b0  ldr        r7, [r3, #0x14]
0x8086b2  str        r6, [r5, #0x44]
0x8086b4  ldr        r7, [r5, #0x74]
0x8086b6  lsls       r2, r6, #1
0x8086b8  ldr        r7, [r0, #0x64]
0x8086ba  strb       r3, [r6, #0xd]
0x8086bc  strb       r0, [r2, #0x19]
0x8086be  add        r4, lr
0x8086c0  str        r5, [r4, #0x24]
0x8086c2  str        r5, [r6, #0x74]
0x8086c4  str        r2, [r2, #0x54]
0x8086c6  strb       r1, [r6, #0x15]
0x8086c8  strb       r5, [r4, #0xd]
0x8086ca  movs       r0, #0x74
0x8086cc  strb       r5, [r4, #0xc]
0x8086ce  strb       r0, [r4, #8]
0x8086d0  str        r5, [r4, #0x34]
0x8086d2  ldr        r5, [r4, #0x14]
0x8086d4  str        r6, [r6, #0x54]
0x8086d6  cmp        r6, #0x64
0x8086d8  lsrs       r0, r4, #8
0x8086da  movs       r0, r0
0x8086dc  ldr        r3, [r4, #0x44]
0x8086de  str        r5, [r4, #0x14]
0x8086e0  ldrsh      r2, [r6, r5]
0x8086e2  ldr        r1, [r5, #0x64]
0x8086e4  ldr        r4, [r4, #0x74]
0x8086e6  strb       r7, [r5, #9]
0x8086e8  movs       r0, r0
0x8086ea  movs       r0, r0
0x8086ec  ldr        r5, [r4, #0x64]
0x8086ee  str        r1, [r4, #0x24]
0x8086f0  str        r4, [r5, #0x54]
0x8086f2  ldr        r7, [r3, #0x14]
0x8086f4  str        r6, [r5, #0x44]
0x8086f6  ldr        r7, [r5, #0x74]
0x8086f8  lsls       r2, r6, #1
0x8086fa  movs       r0, r0
0x8086fc  ldr        r4, [r4, #0x14]
0x8086fe  str        r3, [r6, #0x14]
0x808700  ldr        r2, [r4, #0x44]
0x808702  ldrsh      r5, [r4, r5]
0x808704  ldr        r1, [r5, #0x64]
0x808706  ldr        r4, [r4, #0x74]
0x808708  strb       r7, [r5, #9]
0x80870a  movs       r0, r0
0x80870c  str        r4, [r4, #0x54]
0x80870e  str        r4, [r5, #0x54]
0x808710  str        r4, [r6, #0x54]
0x808712  str        r7, [r3, #0x14]
0x808714  str        r1, [r5, #0x44]
0x808716  ldr        r1, [r5, #0x64]
0x808718  lsls       r7, r4, #1
0x80871a  movs       r0, r0
0x80871c  ldr        r4, [r4, #0x14]
0x80871e  str        r3, [r6, #0x14]
0x808720  ldr        r2, [r4, #0x44]
0x808722  ldrsh      r5, [r4, r5]
0x808724  ldr        r4, [r5, #0x74]
0x808726  ldrsh      r7, [r4, r5]
0x808728  ldr        r4, [r6, #0x74]
0x80872a  ldr        r7, [r3, #4]
0x80872c  strb       r7, [r5, #0xd]
0x80872e  lsls       r4, r6, #1
0x808730  ldr        r5, [r4, #0x64]
0x808732  str        r1, [r4, #0x24]
0x808734  str        r4, [r5, #0x54]
0x808736  ldr        r7, [r3, #0x44]
0x808738  str        r7, [r5, #0x74]
0x80873a  strb       r7, [r3, #0x11]
0x80873c  ldrsh      r7, [r5, r5]
0x80873e  ldr        r0, [r5, #0x74]
0x808740  strb       r3, [r6, #0x11]
0x808742  ldr        r4, [pc, #0x17c]
0x808744  bxns       sb
0x808746  add        r7, fp
0x808748  rsbs       r5, r0, #0
0x80874a  bxns       sl
0x80874c  ldr        r7, [pc, #0x17c]
0x80874e  str        r6, [r6, #0x54]
0x808750  strb       r2, [r6, #0x1d]
0x808752  ldr        r2, [r6, #0x14]
0x808754  str        r4, [r6, #0x54]
0x808756  movs       r0, r0
0x808758  strh       r2, [r0, r1]
0x80875a  ldr        r5, [pc, #0x10c]
0x80875c  ldr        r0, [pc, #0x17c]
0x80875e  ldr        r4, [pc, #0x104]
0x808760  ldr        r7, [pc, #0x130]
0x808762  ldrsh      r7, [r0, r5]
0x808764  cmp        r4, r8
0x808766  strb       r2, [r0, r5]
0x808768  lsls       r7, r0, #1
0x80876a  movs       r0, r0
0x80876c  ldr        r5, [r4, #0x64]
0x80876e  str        r1, [r4, #0x24]
0x808770  str        r4, [r5, #0x54]
0x808772  ldr        r7, [r3, #0x44]
0x808774  str        r7, [r5, #0x74]
0x808776  strb       r7, [r3, #0x11]
0x808778  ldrsh      r7, [r5, r5]
0x80877a  ldr        r0, [r5, #0x74]
0x80877c  strb       r3, [r6, #0x11]
0x80877e  ldr        r4, [pc, #0x17c]
0x808780  bxns       sb
0x808782  add        r7, fp
0x808784  rsbs       r5, r0, #0
0x808786  bxns       sl
0x808788  add        r7, fp
0x80878a  ldr        r7, [r5, #0x64]
0x80878c  ldrsh      r4, [r6, r5]
0x80878e  strb       r7, [r1, #0x19]
0x808790  strb       r5, [r4, #9]
0x808792  strb       r7, [r6, #9]
0x808794  strb       r1, [r5, #0x11]
0x808796  lsls       r5, r4, #1
0x808798  ldr        r5, [r4, #0x64]
0x80879a  str        r1, [r4, #0x24]
0x80879c  str        r4, [r5, #0x54]
0x80879e  ldr        r7, [r3, #0x44]
0x8087a0  str        r7, [r5, #0x74]
0x8087a2  strb       r7, [r3, #0x11]
0x8087a4  ldrsh      r7, [r5, r5]
0x8087a6  ldr        r0, [r5, #0x74]
0x8087a8  strb       r3, [r6, #0x11]
0x8087aa  ldr        r4, [pc, #0x17c]
0x8087ac  bxns       sb
0x8087ae  ldr        r1, [pc, #0x17c]
0x8087b0  mov        r6, sb
0x8087b2  ldrsh      r7, [r1, r5]
0x8087b4  strb       r7, [r1, #0x19]
0x8087b6  strb       r5, [r4, #9]
0x8087b8  strb       r7, [r6, #9]
0x8087ba  strb       r1, [r5, #0x11]
0x8087bc  lsls       r5, r4, #1
0x8087be  movs       r0, r0
0x8087c0  strh       r2, [r0, r1]
0x8087c2  ldr        r5, [pc, #0x10c]
0x8087c4  ldr        r0, [pc, #0x17c]
0x8087c6  ldr        r4, [pc, #0x104]
0x8087c8  ldr        r7, [pc, #0x130]
0x8087ca  ldrsh      r7, [r0, r5]
0x8087cc  ldr        r6, [pc, #0x124]
0x8087ce  ldr        r7, [pc, #0x118]
0x8087d0  movs       r0, r0
0x8087d2  movs       r0, r0
0x8087d4  ldr        r5, [r4, #0x64]
0x8087d6  str        r1, [r4, #0x24]
0x8087d8  str        r4, [r5, #0x54]
0x8087da  ldr        r7, [r3, #0x44]
0x8087dc  str        r7, [r5, #0x74]
0x8087de  strb       r7, [r3, #0x11]
0x8087e0  ldrsh      r7, [r5, r5]
0x8087e2  ldr        r0, [r5, #0x74]
0x8087e4  strb       r3, [r6, #0x11]
0x8087e6  ldr        r4, [pc, #0x17c]
0x8087e8  bxns       sb
0x8087ea  ldr        r1, [pc, #0x17c]
0x8087ec  mov        r6, sb
0x8087ee  ldrsh      r7, [r1, r5]
0x8087f0  ldr        r4, [r0, #0x74]
0x8087f2  strb       r6, [r5, #0x11]
0x8087f4  ldr        r7, [pc, #0x17c]
0x8087f6  str        r6, [r6, #0x54]
0x8087f8  strb       r2, [r6, #0x1d]
0x8087fa  ldr        r2, [r6, #0x14]
0x8087fc  str        r4, [r6, #0x54]
0x8087fe  movs       r0, r0
0x808800  strb       r2, [r0, #9]
0x808802  ldr        r3, [r4, #0x54]
0x808804  ldr        r7, [r0, #0x64]
0x808806  strb       r3, [r6, #0xd]
0x808808  str        r3, [r2, #0x54]
0x80880a  muls       r4, r6, r4
0x80880c  ldr        r7, [r5, #0x64]
0x80880e  str        r4, [r6, #0x54]
0x808810  strb       r0, [r7, #0x11]
0x808812  strb       r3, [r2, #0x11]
0x808814  strb       r1, [r4, #0x11]
0x808816  strb       r5, [r6, #0xd]
0x808818  rsbs       r7, r3, #0
0x80881a  muls       r2, r2, r2
0x80881c  ldrsh      r5, [r1, r5]
0x80881e  ldr        r6, [pc, #0x11c]
0x808820  strh       r3, [r2, r5]
0x808822  muls       r7, r3, r7
0x808824  ldr        r6, [pc, #0x13c]
0x808826  cmp        r4, sl
0x808828  strb       r0, [r3, r1]
0x80882a  strh       r7, [r3, r5]
0x80882c  adcs       r4, r2
0x80882e  strb       r4, [r2, r5]
0x808830  ldrsh      r3, [r2, r5]
0x808832  ldr        r7, [pc, #0x138]
0x808834  ldrsh      r4, [r2, r5]
0x808836  ldr        r7, [pc, #0x134]
0x808838  ldr        r1, [pc, #0x158]
0x80883a  bxns       sb
0x80883c  rsbs       r7, r3, #0
0x80883e  muls       r2, r2, r2
0x808840  ldrsh      r5, [r1, r5]
0x808842  ldr        r6, [pc, #0x11c]
0x808844  strh       r3, [r2, r5]
0x808846  muls       r7, r3, r7
0x808848  ldr        r6, [pc, #0x13c]
0x80884a  cmp        r4, sl
0x80884c  strb       r0, [r3, r1]
0x80884e  muls       r7, r3, r7
0x808850  ldr        r6, [pc, #0x13c]
0x808852  ldrsh      r6, [r0, r5]
0x808854  ldr        r1, [pc, #0x120]
0x808856  ldr        r0, [pc, #0x11c]
0x808858  movs       r0, r0
0x80885a  movs       r0, r0
0x80885c  strb       r2, [r0, #9]
0x80885e  ldr        r3, [r4, #0x54]
0x808860  ldr        r7, [r0, #0x64]
0x808862  strb       r3, [r6, #0xd]
0x808864  str        r3, [r2, #0x54]
0x808866  muls       r4, r6, r4
0x808868  ldr        r7, [r5, #0x64]
0x80886a  str        r4, [r6, #0x54]
0x80886c  strb       r0, [r7, #0x11]
0x80886e  strb       r3, [r2, #0x11]
0x808870  strb       r1, [r4, #0x11]
0x808872  strb       r5, [r6, #0xd]
0x808874  rsbs       r7, r3, #0
0x808876  muls       r2, r2, r2
0x808878  ldrsh      r5, [r1, r5]
0x80887a  ldr        r6, [pc, #0x11c]
0x80887c  strh       r3, [r2, r5]
0x80887e  muls       r7, r3, r7
0x808880  ldr        r6, [pc, #0x13c]
0x808882  cmp        r4, sl
0x808884  strb       r0, [r3, r1]
0x808886  strh       r7, [r3, r5]
0x808888  adcs       r4, r2
0x80888a  strb       r4, [r2, r5]
0x80888c  ldrsh      r3, [r2, r5]
0x80888e  ldr        r7, [pc, #0x134]
0x808890  ldr        r1, [pc, #0x158]
0x808892  bxns       sb
0x808894  rsbs       r7, r3, #0
0x808896  muls       r2, r2, r2
0x808898  ldrsh      r5, [r1, r5]
0x80889a  ldr        r6, [pc, #0x11c]
0x80889c  strh       r3, [r2, r5]
0x80889e  muls       r7, r3, r7
0x8088a0  ldr        r6, [pc, #0x13c]
0x8088a2  cmp        r4, sl
0x8088a4  strb       r0, [r3, r1]
0x8088a6  muls       r7, r3, r7
0x8088a8  ldr        r6, [pc, #0x13c]
0x8088aa  ldrsh      r6, [r0, r5]
0x8088ac  cmp        r5, sb
0x8088ae  lsls       r4, r0, #1
0x8088b0  ldr        r7, [r0, #0x64]
0x8088b2  strb       r3, [r6, #0xd]
0x8088b4  strb       r0, [r2, #0x19]
0x8088b6  add        r4, lr
0x8088b8  str        r5, [r4, #0x24]
0x8088ba  str        r5, [r6, #0x74]
0x8088bc  str        r2, [r2, #0x54]
0x8088be  strb       r1, [r6, #0x15]
0x8088c0  strb       r5, [r4, #0xd]
0x8088c2  movs       r0, #0x74
0x8088c4  strb       r5, [r4, #0xc]
0x8088c6  orrs       r0, r4
0x8088c8  ldr        r5, [pc, #0x13c]
0x8088ca  adcs       r5, r1
0x8088cc  add        r6, sb
0x8088ce  ldr        r6, [pc, #0x80]
0x8088d0  strb       r7, [r1, r1]
0x8088d2  strh       r0, [r4, r0]
0x8088d4  muls       r5, r0, r5
0x8088d6  bxns       sb
0x8088d8  ldr        r1, [pc, #0x138]
0x8088da  cmp        r2, fp
0x8088dc  cmp        r6, #0x44
0x8088de  lsrs       r0, r4, #8
0x8088e0  movs       r0, r0
0x8088e2  movs       r0, r0
0x8088e4  push       {r3, r4, r5, lr}
0x8088e6  mov        r4, r0
0x8088e8  add.w      r5, r4, #0xb800
0x8088ec  movs       r0, #0
0x8088ee  str        r0, [r5, #0x5c]!
0x8088f2  movs       r2, #0
0x8088f4  add.w      r0, r4, #0xb800
0x8088f8  movs       r1, #0
0x8088fa  adds       r0, #0x60
0x8088fc  bl         #0x810bf8
0x808900  add.w      r0, r4, #0xb800
0x808904  adds       r0, #0x68
0x808906  bl         #0x810c08
0x80890a  add.w      r0, r4, #0xb800
0x80890e  adds       r0, #0x6c
0x808910  bl         #0x810e60
0x808914  movs       r0, #0
0x808916  str        r0, [r5, #0x14]
0x808918  str        r0, [r5, #0x18]
0x80891a  add.w      r5, r4, #0xe200
0x80891e  adds       r5, #0x64
0x808920  mov        r0, r5
0x808922  bl         #0x8111ac
0x808926  add.w      r0, r4, #0x10200
0x80892a  ldr        r2, [pc, #0x20]
0x80892c  mov        r1, r5
0x80892e  adds       r0, #0x7c
0x808930  bl         #0x81127c
0x808934  add.w      r0, r4, #0x10800
0x808938  mov        r1, r4
0x80893a  adds       r0, #0x7c
0x80893c  bl         #0x809b24
0x808940  ldr        r1, [pc, #0xc]
0x808942  movs       r0, #0
0x808944  str        r0, [r1, r4]
0x808946  mov        r0, r4
0x808948  pop        {r1, r4, r5, pc}
0x80894a  nop        
0x80894c  ldrsh      r5, [r7, r0]
0x80894e  lsls       r0, r0, #2
