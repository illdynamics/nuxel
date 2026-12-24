004be11c  mov        w8, #-1
004be120  strh       wzr, [x0, #0x24]
004be124  str        wzr, [x0, #0x28]
004be128  stp        xzr, xzr, [x0, #0x38]
004be12c  str        xzr, [x0, #0x30]
004be130  strb       wzr, [x0, #0x48]
004be134  stur       xzr, [x0, #0x54]
004be138  stur       xzr, [x0, #0x4c]
004be13c  str        wzr, [x0, #0x1a8]
004be140  str        w8, [x0, #0x20]
004be144  str        xzr, [x0, #0x1a0]
004be148  ret        
004be14c  stp        x26, x25, [sp, #-0x50]!
004be150  stp        x24, x23, [sp, #0x10]
004be154  stp        x22, x21, [sp, #0x20]
004be158  stp        x20, x19, [sp, #0x30]
004be15c  stp        x29, x30, [sp, #0x40]
004be160  add        x29, sp, #0x40
004be164  and        w8, w2, #0xffff
004be168  mov        w24, w5
004be16c  mov        w25, w4
004be170  mov        w20, w3
004be174  mov        w22, w2
004be178  mov        w23, w1
004be17c  mov        x19, x0
004be180  cmp        w8, #7
004be184  and        w26, w3, #1
004be188  b.hi       #0x4be1a8
004be18c  adrp       x8, #0x7aa000 -> 007aa7b0
004be190  ldr        x8, [x8, #0x7b0]
004be194  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004be198  add        x1, x1, #0x79d
004be19c  mov        w2, #0x49
004be1a0  ldr        x0, [x8]
004be1a4  bl         #0x2fd008
004be1a8  mov        x21, x19
004be1ac  str        wzr, [x21, #0x28]!
004be1b0  sturh      w22, [x21, #-4]
004be1b4  mov        x22, x21
004be1b8  cmp        w25, #3
004be1bc  stur       w23, [x21, #-8]
004be1c0  stp        xzr, xzr, [x21, #0x10]
004be1c4  add        x8, x21, #0x17b
004be1c8  str        xzr, [x22, #8]!
004be1cc  strb       wzr, [x21, #0x20]
004be1d0  stur       xzr, [x21, #0x2c]
004be1d4  stur       xzr, [x21, #0x24]
004be1d8  str        wzr, [x21, #0x178]
004be1dc  str        wzr, [x8]
004be1e0  strb       w26, [x21, #0x17f]
004be1e4  str        w25, [x21, #0x180]
004be1e8  b.eq       #0x4be230
004be1ec  cmp        w25, #2
004be1f0  b.ne       #0x4be278
004be1f4  mov        w8, #0xfffe
004be1f8  movk       w8, #0xf000, lsl #16
004be1fc  mov        w9, #0xe
004be200  and        w8, w23, w8
004be204  movk       w9, #0x3000, lsl #16
004be208  cmp        w8, w9
004be20c  b.ne       #0x4be29c
004be210  adrp       x0, #0x85000 -> 00085870 [343737355f4646006d616b652d636172 | 4775_FF]
004be214  add        x0, x0, #0x870
004be218  and        w1, w20, #1
004be21c  mov        x2, x21
004be220  mov        x3, x22
004be224  str        x0, [x19, #0x38]
004be228  bl         #0x4bfae8
004be22c  b          #0x4be328
004be230  mov        w25, #0xfffe
004be234  movk       w25, #0xf000, lsl #16
004be238  mov        w26, #0xe
004be23c  movk       w26, #0x3000, lsl #16
004be240  and        w8, w23, w25
004be244  cmp        w8, w26
004be248  b.eq       #0x4be268
004be24c  adrp       x8, #0x7aa000 -> 007aa7b0
004be250  ldr        x8, [x8, #0x7b0]
004be254  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004be258  add        x1, x1, #0x79d
004be25c  mov        w2, #0x77
004be260  ldr        x0, [x8]
004be264  bl         #0x2fd008
004be268  tbz        w24, #0, #0x4be2fc
004be26c  adrp       x0, #0x81000 -> 000811e2 [343737355f423000343735335f464600 | 4775_B0]
004be270  add        x0, x0, #0x1e2
004be274  b          #0x4be314
004be278  adrp       x8, #0x7aa000 -> 007aa7b0
004be27c  ldr        x8, [x8, #0x7b0]
004be280  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004be284  add        x1, x1, #0x79d
004be288  mov        w2, #0x7f
004be28c  ldr        x0, [x8]
004be290  bl         #0x2fd008
004be294  mov        w20, wzr
004be298  b          #0x4be32c
004be29c  mov        w8, #6
004be2a0  movk       w8, #0x3403, lsl #16
004be2a4  cmp        w23, w8
004be2a8  b.gt       #0x4be41c
004be2ac  mov        w8, #7
004be2b0  movk       w8, #0x3003, lsl #16
004be2b4  adrp       x0, #0xc4000 -> 000c43fe [343735335f4131004c3200476c4d6553 | 4753_A1]
004be2b8  cmp        w23, w8
004be2bc  add        x0, x0, #0x3fe
004be2c0  b.gt       #0x4be468
004be2c4  mov        w8, #0xfff8
004be2c8  movk       w8, #0xcffe, lsl #16
004be2cc  add        w8, w23, w8
004be2d0  cmp        w8, #2
004be2d4  b.lo       #0x4be45c
004be2d8  mov        w8, #6
004be2dc  movk       w8, #0x3001, lsl #16
004be2e0  cmp        w23, w8
004be2e4  b.eq       #0x4be218
004be2e8  mov        w8, #6
004be2ec  movk       w8, #0x3003, lsl #16
004be2f0  cmp        w23, w8
004be2f4  b.eq       #0x4be52c
004be2f8  b          #0x4be5ec
004be2fc  ldr        w8, [x19, #0x20]
004be300  and        w9, w8, w25
004be304  cmp        w9, w26
004be308  b.ne       #0x4be3bc
004be30c  adrp       x0, #0x85000 -> 00085870 [343737355f4646006d616b652d636172 | 4775_FF]
004be310  add        x0, x0, #0x870
004be314  and        w1, w20, #1
004be318  mov        x2, x21
004be31c  mov        x3, x22
004be320  str        x0, [x19, #0x38]
004be324  bl         #0x4bfff0
004be328  mov        w20, w0
004be32c  adrp       x8, #0x7aa000 -> 007aa7a8
004be330  ldr        x8, [x8, #0x7a8]
004be334  ldrb       w8, [x8]
004be338  cbz        w8, #0x4be378
004be33c  mov        w0, #0x97
004be340  bl         #0x2fd15c
004be344  tbz        w20, #0, #0x4be380
004be348  tbz        w0, #0, #0x4be368
004be34c  adrp       x8, #0x7aa000 -> 007aa7b0
004be350  ldr        x8, [x8, #0x7b0]
004be354  adrp       x2, #0x89000 -> 000899f3 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be358  add        x2, x2, #0x9f3
004be35c  mov        w1, #0x97
004be360  ldr        x0, [x8]
004be364  bl         #0x2fe5e4
004be368  mov        x0, x19
004be36c  bl         #0x4be634
004be370  mov        w0, #1
004be374  b          #0x4be3a4
004be378  mov        w0, wzr
004be37c  tbnz       w20, #0, #0x4be348
004be380  tbz        w0, #0, #0x4be3a0
004be384  adrp       x8, #0x7aa000 -> 007aa7b0
004be388  ldr        x8, [x8, #0x7b0]
004be38c  adrp       x2, #0x6a000 -> 0006a492 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be390  add        x2, x2, #0x492
004be394  mov        w1, #0x97
004be398  ldr        x0, [x8]
004be39c  bl         #0x2fe5e4
004be3a0  mov        w0, wzr
004be3a4  ldp        x29, x30, [sp, #0x40]
004be3a8  ldp        x20, x19, [sp, #0x30]
004be3ac  ldp        x22, x21, [sp, #0x20]
004be3b0  ldp        x24, x23, [sp, #0x10]
004be3b4  ldp        x26, x25, [sp], #0x50
004be3b8  ret        
004be3bc  mov        w9, #6
004be3c0  movk       w9, #0x3403, lsl #16
004be3c4  cmp        w8, w9
004be3c8  b.gt       #0x4be4a0
004be3cc  mov        w9, #7
004be3d0  movk       w9, #0x3003, lsl #16
004be3d4  adrp       x0, #0xc4000 -> 000c43fe [343735335f4131004c3200476c4d6553 | 4753_A1]
004be3d8  cmp        w8, w9
004be3dc  add        x0, x0, #0x3fe
004be3e0  b.gt       #0x4be544
004be3e4  mov        w9, #0xfff8
004be3e8  movk       w9, #0xcffe, lsl #16
004be3ec  add        w9, w8, w9
004be3f0  cmp        w9, #2
004be3f4  b.lo       #0x4be4e0
004be3f8  mov        w9, #6
004be3fc  movk       w9, #0x3001, lsl #16
004be400  cmp        w8, w9
004be404  b.eq       #0x4be314
004be408  mov        w9, #6
004be40c  movk       w9, #0x3003, lsl #16
004be410  cmp        w8, w9
004be414  b.eq       #0x4be5d4
004be418  b          #0x4be61c
004be41c  mov        w8, #6
004be420  movk       w8, #0x3803, lsl #16
004be424  cmp        w23, w8
004be428  b.gt       #0x4be4ec
004be42c  mov        w8, #7
004be430  movk       w8, #0x3403, lsl #16
004be434  cmp        w23, w8
004be438  b.eq       #0x4be52c
004be43c  mov        w8, #7
004be440  movk       w8, #0x34ff, lsl #16
004be444  cmp        w23, w8
004be448  b.eq       #0x4be538
004be44c  mov        w8, #7
004be450  movk       w8, #0x3801, lsl #16
004be454  cmp        w23, w8
004be458  b.ne       #0x4be5ec
004be45c  adrp       x0, #0x81000 -> 000811f2 [34373533315f4131006d616b652d6361 | 47531_A1]
004be460  add        x0, x0, #0x1f2
004be464  b          #0x4be218
004be468  mov        w8, #0xfff8
004be46c  movk       w8, #0xcffc, lsl #16
004be470  add        w8, w23, w8
004be474  cmp        w8, #2
004be478  b.lo       #0x4be57c
004be47c  mov        w8, #6
004be480  movk       w8, #0x30ff, lsl #16
004be484  cmp        w23, w8
004be488  b.eq       #0x4be538
004be48c  mov        w8, #7
004be490  movk       w8, #0x3401, lsl #16
004be494  cmp        w23, w8
004be498  b.eq       #0x4be218
004be49c  b          #0x4be5ec
004be4a0  mov        w9, #6
004be4a4  movk       w9, #0x3803, lsl #16
004be4a8  cmp        w8, w9
004be4ac  b.gt       #0x4be588
004be4b0  mov        w9, #7
004be4b4  movk       w9, #0x3403, lsl #16
004be4b8  cmp        w8, w9
004be4bc  b.eq       #0x4be5d4
004be4c0  mov        w9, #7
004be4c4  movk       w9, #0x34ff, lsl #16
004be4c8  cmp        w8, w9
004be4cc  b.eq       #0x4be5e0
004be4d0  mov        w9, #7
004be4d4  movk       w9, #0x3801, lsl #16
004be4d8  cmp        w8, w9
004be4dc  b.ne       #0x4be61c
004be4e0  adrp       x0, #0x81000 -> 000811f2 [34373533315f4131006d616b652d6361 | 47531_A1]
004be4e4  add        x0, x0, #0x1f2
004be4e8  b          #0x4be314
004be4ec  mov        w8, #0xfff8
004be4f0  movk       w8, #0xc3fc, lsl #16
004be4f4  add        w8, w23, w8
004be4f8  cmp        w8, #2
004be4fc  b.lo       #0x4be5c8
004be500  mov        w8, #7
004be504  movk       w8, #0x3803, lsl #16
004be508  cmp        w23, w8
004be50c  b.eq       #0x4be604
004be510  mov        w8, #7
004be514  movk       w8, #0x38ff, lsl #16
004be518  cmp        w23, w8
004be51c  b.ne       #0x4be5ec
004be520  adrp       x0, #0xa4000 -> 000a4cbb [34373533315f46460053764d67723a3a | 47531_FF]
004be524  add        x0, x0, #0xcbb
004be528  b          #0x4be218
004be52c  adrp       x0, #0x8e000 -> 0008e70a [343735335f41330048616c664379636c | 4753_A3]
004be530  add        x0, x0, #0x70a
004be534  b          #0x4be218
004be538  adrp       x0, #0x81000 -> 000811ea [343735335f46460034373533315f4131 | 4753_FF]
004be53c  add        x0, x0, #0x1ea
004be540  b          #0x4be218
004be544  mov        w9, #0xfff8
004be548  movk       w9, #0xcffc, lsl #16
004be54c  add        w9, w8, w9
004be550  cmp        w9, #2
004be554  b.lo       #0x4be5f8
004be558  mov        w9, #6
004be55c  movk       w9, #0x30ff, lsl #16
004be560  cmp        w8, w9
004be564  b.eq       #0x4be5e0
004be568  mov        w9, #7
004be56c  movk       w9, #0x3401, lsl #16
004be570  cmp        w8, w9
004be574  b.eq       #0x4be314
004be578  b          #0x4be61c
004be57c  adrp       x0, #0x9b000 -> 0009bb35 [343737345f41310054524b5f50524542 | 4774_A1]
004be580  add        x0, x0, #0xb35
004be584  b          #0x4be218
004be588  mov        w9, #0xfff8
004be58c  movk       w9, #0xc3fc, lsl #16
004be590  add        w9, w8, w9
004be594  cmp        w9, #2
004be598  b.lo       #0x4be610
004be59c  mov        w9, #7
004be5a0  movk       w9, #0x3803, lsl #16
004be5a4  cmp        w8, w9
004be5a8  b.eq       #0x4be628
004be5ac  mov        w9, #7
004be5b0  movk       w9, #0x38ff, lsl #16
004be5b4  cmp        w8, w9
004be5b8  b.ne       #0x4be61c
004be5bc  adrp       x0, #0xa4000 -> 000a4cbb [34373533315f46460053764d67723a3a | 47531_FF]
004be5c0  add        x0, x0, #0xcbb
004be5c4  b          #0x4be314
004be5c8  adrp       x0, #0xdb000 -> 000db067 [343737335f413300476c4d6553726441 | 4773_A3]
004be5cc  add        x0, x0, #0x67
004be5d0  b          #0x4be218
004be5d4  adrp       x0, #0x8e000 -> 0008e70a [343735335f41330048616c664379636c | 4753_A3]
004be5d8  add        x0, x0, #0x70a
004be5dc  b          #0x4be314
004be5e0  adrp       x0, #0x81000 -> 000811ea [343735335f46460034373533315f4131 | 4753_FF]
004be5e4  add        x0, x0, #0x1ea
004be5e8  b          #0x4be314
004be5ec  adrp       x0, #0xcb000 -> 000cb19e [0025733a202573203d2025730a004c62 | ]
004be5f0  add        x0, x0, #0x19e
004be5f4  b          #0x4be218
004be5f8  adrp       x0, #0x9b000 -> 0009bb35 [343737345f41310054524b5f50524542 | 4774_A1]
004be5fc  add        x0, x0, #0xb35
004be600  b          #0x4be314
004be604  adrp       x0, #0xa4000 -> 000a4cb2 [34373533315f41330034373533315f46 | 47531_A3]
004be608  add        x0, x0, #0xcb2
004be60c  b          #0x4be218
004be610  adrp       x0, #0xdb000 -> 000db067 [343737335f413300476c4d6553726441 | 4773_A3]
004be614  add        x0, x0, #0x67
004be618  b          #0x4be314
004be61c  adrp       x0, #0xcb000 -> 000cb19e [0025733a202573203d2025730a004c62 | ]
004be620  add        x0, x0, #0x19e
004be624  b          #0x4be314
004be628  adrp       x0, #0xa4000 -> 000a4cb2 [34373533315f41330034373533315f46 | 47531_A3]
004be62c  add        x0, x0, #0xcb2
004be630  b          #0x4be314
004be634  str        x19, [sp, #-0x20]!
004be638  stp        x29, x30, [sp, #0x10]
004be63c  add        x29, sp, #0x10
004be640  adrp       x8, #0x7aa000 -> 007aa7a8
004be644  ldr        x8, [x8, #0x7a8]
004be648  mov        x19, x0
004be64c  ldrb       w8, [x8]
004be650  cbz        w8, #0x4be67c
004be654  mov        w0, #0x97
004be658  bl         #0x2fd15c
004be65c  tbz        w0, #0, #0x4be67c
004be660  adrp       x8, #0x7aa000 -> 007aa7b0
004be664  ldr        x8, [x8, #0x7b0]
004be668  adrp       x2, #0xc8000 -> 000c8a60 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be66c  add        x2, x2, #0xa60
004be670  mov        w1, #0x97
004be674  ldr        x0, [x8]
004be678  bl         #0x2fe5e4
004be67c  ldr        w8, [x19, #0x1a8]
004be680  str        wzr, [x19, #0x44]
004be684  cmp        w8, #3
004be688  b.eq       #0x4be6b8
004be68c  cmp        w8, #2
004be690  b.ne       #0x4be6dc
004be694  ldr        x0, [x19, #0x38]
004be698  ldrb       w1, [x19, #0x1a7]
004be69c  ldr        w2, [x19, #0x40]
004be6a0  add        x3, x19, #0x4c
004be6a4  add        x4, x19, #0x50
004be6a8  add        x5, x19, #0x58
004be6ac  bl         #0x4bfcf8
004be6b0  tbz        w0, #0, #0x4be6f8
004be6b4  b          #0x4be714
004be6b8  ldr        x0, [x19, #0x38]
004be6bc  ldrb       w1, [x19, #0x1a7]
004be6c0  ldr        w2, [x19, #0x40]
004be6c4  add        x3, x19, #0x4c
004be6c8  add        x4, x19, #0x50
004be6cc  add        x5, x19, #0x58
004be6d0  bl         #0x4c00c0
004be6d4  tbz        w0, #0, #0x4be6f8
004be6d8  b          #0x4be714
004be6dc  adrp       x8, #0x7aa000 -> 007aa7b0
004be6e0  ldr        x8, [x8, #0x7b0]
004be6e4  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004be6e8  add        x1, x1, #0x79d
004be6ec  mov        w2, #0xef
004be6f0  ldr        x0, [x8]
004be6f4  bl         #0x2fd008
004be6f8  adrp       x8, #0x7aa000 -> 007aa7b0
004be6fc  ldr        x8, [x8, #0x7b0]
004be700  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004be704  add        x1, x1, #0x79d
004be708  mov        w2, #0xf3
004be70c  ldr        x0, [x8]
004be710  bl         #0x2fd008
004be714  ldr        w8, [x19, #0x58]
004be718  cmp        w8, #3
004be71c  b.ls       #0x4be72c
004be720  ldp        x29, x30, [sp, #0x10]
004be724  ldr        x19, [sp], #0x20
004be728  ret        
004be72c  adrp       x8, #0x7aa000 -> 007aa7b0
004be730  ldr        x8, [x8, #0x7b0]
004be734  ldp        x29, x30, [sp, #0x10]
004be738  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004be73c  add        x1, x1, #0x79d
004be740  ldr        x0, [x8]
004be744  mov        w2, #0xf4
004be748  ldr        x19, [sp], #0x20
004be74c  b          #0x2fd008
004be750  ldr        x0, [x0, #0x30]
004be754  ret        
004be758  str        x19, [sp, #-0x20]!
004be75c  stp        x29, x30, [sp, #0x10]
004be760  add        x29, sp, #0x10
004be764  adrp       x8, #0x7aa000 -> 007aa7a8
004be768  ldr        x8, [x8, #0x7a8]
004be76c  mov        x19, x0
004be770  ldrb       w8, [x8]
004be774  cbz        w8, #0x4be7c0
004be778  mov        w0, #0x97
004be77c  bl         #0x2fd15c
004be780  tbz        w0, #0, #0x4be7c0
004be784  adrp       x8, #0x7aa000 -> 007aa7b0
004be788  ldr        x8, [x8, #0x7b0]
004be78c  ldr        w3, [x19, #0x40]
004be790  ldr        w4, [x19, #0x28]
004be794  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | T]
004be798  ldr        x0, [x8]
004be79c  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | F]
004be7a0  add        x8, x8, #0x665
004be7a4  add        x9, x9, #0x325
004be7a8  cmp        w3, w4
004be7ac  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be7b0  csel       x5, x9, x8, lo
004be7b4  add        x2, x2, #0x5c0
004be7b8  mov        w1, #0x97
004be7bc  bl         #0x2fe5e4
004be7c0  ldr        w8, [x19, #0x40]
004be7c4  ldr        w9, [x19, #0x28]
004be7c8  ldp        x29, x30, [sp, #0x10]
004be7cc  cmp        w8, w9
004be7d0  cset       w0, lo
004be7d4  ldr        x19, [sp], #0x20
004be7d8  ret        
004be7dc  stp        x22, x21, [sp, #-0x30]!
004be7e0  stp        x20, x19, [sp, #0x10]
004be7e4  stp        x29, x30, [sp, #0x20]
004be7e8  add        x29, sp, #0x20
004be7ec  ldr        w10, [x0, #0x58]
004be7f0  ldr        w8, [x0, #0x44]
004be7f4  ldrh       w9, [x0, #0x24]
004be7f8  mov        x19, x0
004be7fc  sub        w20, w10, w8
004be800  subs       w10, w20, w9
004be804  b.ls       #0x4be814
004be808  sub        w11, w9, #4
004be80c  cmp        w10, #4
004be810  csel       w20, w11, w9, lo
004be814  adrp       x22, #0x7aa000 -> 007aa7a8
004be818  ldr        x22, [x22, #0x7a8]
004be81c  ldrb       w9, [x22]
004be820  cbz        w9, #0x4be85c
004be824  mov        w0, #0x97
004be828  bl         #0x2fd15c
004be82c  tbz        w0, #0, #0x4be868
004be830  adrp       x8, #0x7aa000 -> 007aa7b0
004be834  ldr        x8, [x8, #0x7b0]
004be838  and        w21, w20, #0xffff
004be83c  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be840  add        x2, x2, #0xb00
004be844  ldr        x0, [x8]
004be848  mov        w1, #0x97
004be84c  mov        w3, w21
004be850  mov        w4, w20
004be854  bl         #0x2fe5e4
004be858  b          #0x4be86c
004be85c  add        w8, w8, w20, uxth
004be860  str        w8, [x19, #0x44]
004be864  b          #0x4be8b0
004be868  and        w21, w20, #0xffff
004be86c  ldr        w8, [x19, #0x44]
004be870  ldrb       w9, [x22]
004be874  add        w8, w8, w21
004be878  str        w8, [x19, #0x44]
004be87c  cbz        w9, #0x4be8b0
004be880  mov        w0, #0x97
004be884  bl         #0x2fd15c
004be888  tbz        w0, #0, #0x4be8b0
004be88c  adrp       x8, #0x7aa000 -> 007aa7b0
004be890  ldr        x8, [x8, #0x7b0]
004be894  ldr        w3, [x19, #0x44]
004be898  ldr        w4, [x19, #0x58]
004be89c  adrp       x2, #0xa9000 -> 000a91cb [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be8a0  ldr        x0, [x8]
004be8a4  add        x2, x2, #0x1cb
004be8a8  mov        w1, #0x97
004be8ac  bl         #0x2fe5e4
004be8b0  ldr        w8, [x19, #0x44]
004be8b4  ldr        w9, [x19, #0x58]
004be8b8  cmp        w8, w9
004be8bc  b.lo       #0x4be934
004be8c0  ldr        w8, [x19, #0x40]
004be8c4  add        w8, w8, #1
004be8c8  str        w8, [x19, #0x40]
004be8cc  ldrb       w8, [x22]
004be8d0  cbz        w8, #0x4be91c
004be8d4  mov        w0, #0x97
004be8d8  bl         #0x2fd15c
004be8dc  tbz        w0, #0, #0x4be91c
004be8e0  adrp       x8, #0x7aa000 -> 007aa7b0
004be8e4  ldr        x8, [x8, #0x7b0]
004be8e8  ldr        w3, [x19, #0x40]
004be8ec  ldr        w4, [x19, #0x28]
004be8f0  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | T]
004be8f4  ldr        x0, [x8]
004be8f8  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | F]
004be8fc  add        x8, x8, #0x665
004be900  add        x9, x9, #0x325
004be904  cmp        w3, w4
004be908  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be90c  csel       x5, x9, x8, lo
004be910  add        x2, x2, #0x5c0
004be914  mov        w1, #0x97
004be918  bl         #0x2fe5e4
004be91c  ldr        w8, [x19, #0x40]
004be920  ldr        w9, [x19, #0x28]
004be924  cmp        w8, w9
004be928  b.hs       #0x4be934
004be92c  mov        x0, x19
004be930  bl         #0x4be634
004be934  ldrb       w8, [x22]
004be938  cbz        w8, #0x4be9b8
004be93c  mov        w0, #0x97
004be940  bl         #0x2fd15c
004be944  tbz        w0, #0, #0x4be968
004be948  adrp       x8, #0x7aa000 -> 007aa7b0
004be94c  ldr        x8, [x8, #0x7b0]
004be950  ldr        w3, [x19, #0x40]
004be954  adrp       x2, #0x6a000 -> 0006a4bd [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be958  add        x2, x2, #0x4bd
004be95c  ldr        x0, [x8]
004be960  mov        w1, #0x97
004be964  bl         #0x2fe5e4
004be968  ldrb       w8, [x22]
004be96c  cbz        w8, #0x4be9b8
004be970  mov        w0, #0x97
004be974  bl         #0x2fd15c
004be978  tbz        w0, #0, #0x4be9b8
004be97c  adrp       x8, #0x7aa000 -> 007aa7b0
004be980  ldr        x8, [x8, #0x7b0]
004be984  ldr        w3, [x19, #0x40]
004be988  ldr        w4, [x19, #0x28]
004be98c  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | T]
004be990  ldr        x0, [x8]
004be994  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | F]
004be998  add        x8, x8, #0x665
004be99c  add        x9, x9, #0x325
004be9a0  cmp        w3, w4
004be9a4  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004be9a8  csel       x5, x9, x8, lo
004be9ac  add        x2, x2, #0x5c0
004be9b0  mov        w1, #0x97
004be9b4  bl         #0x2fe5e4
004be9b8  ldr        w8, [x19, #0x40]
004be9bc  ldr        w9, [x19, #0x28]
004be9c0  ldp        x29, x30, [sp, #0x20]
004be9c4  ldp        x20, x19, [sp, #0x10]
004be9c8  cmp        w8, w9
004be9cc  cset       w0, lo
004be9d0  ldp        x22, x21, [sp], #0x30
004be9d4  ret        
004be9d8  str        x19, [sp, #-0x20]!
004be9dc  stp        x29, x30, [sp, #0x10]
004be9e0  add        x29, sp, #0x10
004be9e4  ldr        w9, [x0, #0x58]
004be9e8  ldr        w10, [x0, #0x44]
004be9ec  ldrh       w8, [x0, #0x24]
004be9f0  sub        w19, w9, w10
004be9f4  subs       w9, w19, w8
004be9f8  b.ls       #0x4bea08
004be9fc  sub        w10, w8, #4
004bea00  cmp        w9, #4
004bea04  csel       w19, w10, w8, lo
004bea08  adrp       x8, #0x7aa000 -> 007aa7a8
004bea0c  ldr        x8, [x8, #0x7a8]
004bea10  ldrb       w8, [x8]
004bea14  cbz        w8, #0x4bea48
004bea18  mov        w0, #0x97
004bea1c  bl         #0x2fd15c
004bea20  tbz        w0, #0, #0x4bea48
004bea24  adrp       x8, #0x7aa000 -> 007aa7b0
004bea28  ldr        x8, [x8, #0x7b0]
004bea2c  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bea30  and        w3, w19, #0xffff
004bea34  add        x2, x2, #0xb00
004bea38  ldr        x0, [x8]
004bea3c  mov        w1, #0x97
004bea40  mov        w4, w19
004bea44  bl         #0x2fe5e4
004bea48  ldp        x29, x30, [sp, #0x10]
004bea4c  mov        w0, w19
004bea50  ldr        x19, [sp], #0x20
004bea54  ret        
004bea58  stp        x22, x21, [sp, #-0x30]!
004bea5c  stp        x20, x19, [sp, #0x10]
004bea60  stp        x29, x30, [sp, #0x20]
004bea64  add        x29, sp, #0x20
004bea68  ldrb       w8, [x0, #0x1a0]
004bea6c  mov        x19, x0
004bea70  cbz        w8, #0x4bec30
004bea74  ldr        w10, [x19, #0x58]
004bea78  ldr        w8, [x19, #0x44]
004bea7c  ldrh       w9, [x19, #0x24]
004bea80  sub        w20, w10, w8
004bea84  subs       w10, w20, w9
004bea88  b.ls       #0x4bea98
004bea8c  sub        w11, w9, #4
004bea90  cmp        w10, #4
004bea94  csel       w20, w11, w9, lo
004bea98  adrp       x22, #0x7aa000 -> 007aa7a8
004bea9c  ldr        x22, [x22, #0x7a8]
004beaa0  ldrb       w9, [x22]
004beaa4  cbz        w9, #0x4beae0
004beaa8  mov        w0, #0x97
004beaac  bl         #0x2fd15c
004beab0  tbz        w0, #0, #0x4beaec
004beab4  adrp       x8, #0x7aa000 -> 007aa7b0
004beab8  ldr        x8, [x8, #0x7b0]
004beabc  and        w21, w20, #0xffff
004beac0  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004beac4  add        x2, x2, #0xb00
004beac8  ldr        x0, [x8]
004beacc  mov        w1, #0x97
004bead0  mov        w3, w21
004bead4  mov        w4, w20
004bead8  bl         #0x2fe5e4
004beadc  b          #0x4beaf0
004beae0  add        w8, w8, w20, uxth
004beae4  str        w8, [x19, #0x44]
004beae8  b          #0x4beb34
004beaec  and        w21, w20, #0xffff
004beaf0  ldr        w8, [x19, #0x44]
004beaf4  ldrb       w9, [x22]
004beaf8  add        w8, w8, w21
004beafc  str        w8, [x19, #0x44]
004beb00  cbz        w9, #0x4beb34
004beb04  mov        w0, #0x97
004beb08  bl         #0x2fd15c
004beb0c  tbz        w0, #0, #0x4beb34
004beb10  adrp       x8, #0x7aa000 -> 007aa7b0
004beb14  ldr        x8, [x8, #0x7b0]
004beb18  ldr        w3, [x19, #0x44]
004beb1c  ldr        w4, [x19, #0x58]
004beb20  adrp       x2, #0xa9000 -> 000a91cb [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004beb24  ldr        x0, [x8]
004beb28  add        x2, x2, #0x1cb
004beb2c  mov        w1, #0x97
004beb30  bl         #0x2fe5e4
004beb34  ldr        w8, [x19, #0x44]
004beb38  ldr        w9, [x19, #0x58]
004beb3c  cmp        w8, w9
004beb40  b.lo       #0x4bebb8
004beb44  ldr        w8, [x19, #0x40]
004beb48  add        w8, w8, #1
004beb4c  str        w8, [x19, #0x40]
004beb50  ldrb       w8, [x22]
004beb54  cbz        w8, #0x4beba0
004beb58  mov        w0, #0x97
004beb5c  bl         #0x2fd15c
004beb60  tbz        w0, #0, #0x4beba0
004beb64  adrp       x8, #0x7aa000 -> 007aa7b0
004beb68  ldr        x8, [x8, #0x7b0]
004beb6c  ldr        w3, [x19, #0x40]
004beb70  ldr        w4, [x19, #0x28]
004beb74  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | T]
004beb78  ldr        x0, [x8]
004beb7c  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | F]
004beb80  add        x8, x8, #0x665
004beb84  add        x9, x9, #0x325
004beb88  cmp        w3, w4
004beb8c  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004beb90  csel       x5, x9, x8, lo
004beb94  add        x2, x2, #0x5c0
004beb98  mov        w1, #0x97
004beb9c  bl         #0x2fe5e4
004beba0  ldr        w8, [x19, #0x40]
004beba4  ldr        w9, [x19, #0x28]
004beba8  cmp        w8, w9
004bebac  b.hs       #0x4bebb8
004bebb0  mov        x0, x19
004bebb4  bl         #0x4be634
004bebb8  ldrb       w8, [x22]
004bebbc  cbz        w8, #0x4bec2c
004bebc0  mov        w0, #0x97
004bebc4  bl         #0x2fd15c
004bebc8  tbz        w0, #0, #0x4bebec
004bebcc  adrp       x8, #0x7aa000 -> 007aa7b0
004bebd0  ldr        x8, [x8, #0x7b0]
004bebd4  ldr        w3, [x19, #0x40]
004bebd8  adrp       x2, #0x6a000 -> 0006a4bd [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bebdc  add        x2, x2, #0x4bd
004bebe0  ldr        x0, [x8]
004bebe4  mov        w1, #0x97
004bebe8  bl         #0x2fe5e4
004bebec  ldrb       w8, [x22]
004bebf0  cbz        w8, #0x4bec2c
004bebf4  mov        w0, #0x97
004bebf8  bl         #0x2fd15c
004bebfc  tbz        w0, #0, #0x4bec2c
004bec00  adrp       x8, #0x7aa000 -> 007aa7b0
004bec04  ldr        x8, [x8, #0x7b0]
004bec08  ldp        w3, w4, [x19, #0x40]
004bec0c  ldr        w5, [x19, #0x4c]
004bec10  ldrb       w6, [x19, #0x48]
004bec14  ldr        x0, [x8]
004bec18  ldr        w7, [x19, #0x58]
004bec1c  adrp       x2, #0xad000 -> 000ad5be [5365744e6578745061636b65743a2049 | SetNextPacket: Idx %d Of]
004bec20  add        x2, x2, #0x5be
004bec24  mov        w1, #0x97
004bec28  bl         #0x2fe5e4
004bec2c  strb       wzr, [x19, #0x1a0]
004bec30  adrp       x8, #0x7aa000 -> 007aa7a8
004bec34  ldr        x8, [x8, #0x7a8]
004bec38  ldrb       w8, [x8]
004bec3c  cbz        w8, #0x4bec88
004bec40  mov        w0, #0x97
004bec44  bl         #0x2fd15c
004bec48  tbz        w0, #0, #0x4bec88
004bec4c  adrp       x8, #0x7aa000 -> 007aa7b0
004bec50  ldr        x8, [x8, #0x7b0]
004bec54  ldr        w3, [x19, #0x40]
004bec58  ldr        w4, [x19, #0x28]
004bec5c  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | T]
004bec60  ldr        x0, [x8]
004bec64  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | F]
004bec68  add        x8, x8, #0x665
004bec6c  add        x9, x9, #0x325
004bec70  cmp        w3, w4
004bec74  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bec78  csel       x5, x9, x8, lo
004bec7c  add        x2, x2, #0x5c0
004bec80  mov        w1, #0x97
004bec84  bl         #0x2fe5e4
004bec88  ldr        w8, [x19, #0x40]
004bec8c  ldr        w9, [x19, #0x28]
004bec90  ldp        x29, x30, [sp, #0x20]
004bec94  ldp        x20, x19, [sp, #0x10]
004bec98  cmp        w8, w9
004bec9c  cset       w0, lo
004beca0  ldp        x22, x21, [sp], #0x30
004beca4  ret        
004beca8  str        x19, [sp, #-0x20]!
004becac  stp        x29, x30, [sp, #0x10]
004becb0  add        x29, sp, #0x10
004becb4  adrp       x8, #0x7aa000 -> 007aa7a8
004becb8  ldr        x8, [x8, #0x7a8]
004becbc  mov        x19, x0
004becc0  ldrb       w8, [x8]
004becc4  cbz        w8, #0x4becf4
004becc8  mov        w0, #0x97
004beccc  bl         #0x2fd15c
004becd0  tbz        w0, #0, #0x4becf4
004becd4  adrp       x8, #0x7aa000 -> 007aa7b0
004becd8  ldr        x8, [x8, #0x7b0]
004becdc  ldrb       w3, [x19, #0x48]
004bece0  adrp       x2, #0x62000 -> 00062429 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bece4  add        x2, x2, #0x429
004bece8  ldr        x0, [x8]
004becec  mov        w1, #0x97
004becf0  bl         #0x2fe5e4
004becf4  ldrb       w0, [x19, #0x48]
004becf8  ldp        x29, x30, [sp, #0x10]
004becfc  ldr        x19, [sp], #0x20
004bed00  ret        
004bed04  str        x19, [sp, #-0x20]!
004bed08  stp        x29, x30, [sp, #0x10]
004bed0c  add        x29, sp, #0x10
004bed10  adrp       x8, #0x7aa000 -> 007aa7a8
004bed14  ldr        x8, [x8, #0x7a8]
004bed18  mov        x19, x0
004bed1c  ldrb       w8, [x8]
004bed20  cbz        w8, #0x4bed58
004bed24  mov        w0, #0x97
004bed28  bl         #0x2fd15c
004bed2c  tbz        w0, #0, #0x4bed58
004bed30  adrp       x8, #0x7aa000 -> 007aa7b0
004bed34  ldr        x8, [x8, #0x7b0]
004bed38  ldr        w9, [x19, #0x4c]
004bed3c  ldr        w10, [x19, #0x44]
004bed40  adrp       x2, #0xdb000 -> 000db035 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bed44  ldr        x0, [x8]
004bed48  add        x2, x2, #0x35
004bed4c  add        w3, w10, w9
004bed50  mov        w1, #0x97
004bed54  bl         #0x2fe5e4
004bed58  ldr        w8, [x19, #0x4c]
004bed5c  ldr        w9, [x19, #0x44]
004bed60  ldp        x29, x30, [sp, #0x10]
004bed64  add        w0, w9, w8
004bed68  ldr        x19, [sp], #0x20
004bed6c  ret        
004bed70  stp        x24, x23, [sp, #-0x40]!
004bed74  stp        x22, x21, [sp, #0x10]
004bed78  stp        x20, x19, [sp, #0x20]
004bed7c  stp        x29, x30, [sp, #0x30]
004bed80  add        x29, sp, #0x30
004bed84  adrp       x22, #0x7aa000 -> 007aa7a8
004bed88  ldr        x22, [x22, #0x7a8]
004bed8c  mov        x20, x0
004bed90  ldrb       w8, [x22]
004bed94  cbz        w8, #0x4bedc4
004bed98  mov        w0, #0x97
004bed9c  bl         #0x2fd15c
004beda0  tbz        w0, #0, #0x4bedc4
004beda4  adrp       x8, #0x7aa000 -> 007aa7b0
004beda8  ldr        x8, [x8, #0x7b0]
004bedac  ldr        w3, [x20, #0x44]
004bedb0  adrp       x2, #0x78000 -> 00078540 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bedb4  add        x2, x2, #0x540
004bedb8  ldr        x0, [x8]
004bedbc  mov        w1, #0x97
004bedc0  bl         #0x2fe5e4
004bedc4  ldr        w23, [x20, #0x44]
004bedc8  ldr        w9, [x20, #0x58]
004bedcc  ldrh       w8, [x20, #0x24]
004bedd0  ldr        x24, [x20, #0x50]
004bedd4  sub        w21, w9, w23
004bedd8  subs       w9, w21, w8
004beddc  b.ls       #0x4bedec
004bede0  sub        w10, w8, #4
004bede4  cmp        w9, #4
004bede8  csel       w21, w10, w8, lo
004bedec  ldrb       w8, [x22]
004bedf0  cbz        w8, #0x4bee34
004bedf4  mov        w0, #0x97
004bedf8  bl         #0x2fd15c
004bedfc  tbz        w0, #0, #0x4bee3c
004bee00  adrp       x8, #0x7aa000 -> 007aa7b0
004bee04  ldr        x8, [x8, #0x7b0]
004bee08  and        w19, w21, #0xffff
004bee0c  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bee10  add        x2, x2, #0xb00
004bee14  ldr        x0, [x8]
004bee18  mov        w1, #0x97
004bee1c  mov        w3, w19
004bee20  mov        w4, w21
004bee24  bl         #0x2fe5e4
004bee28  ldrb       w8, [x22]
004bee2c  cbnz       w8, #0x4bee48
004bee30  b          #0x4bee7c
004bee34  and        w19, w21, #0xffff
004bee38  b          #0x4bee7c
004bee3c  and        w19, w21, #0xffff
004bee40  ldrb       w8, [x22]
004bee44  cbz        w8, #0x4bee7c
004bee48  mov        w0, #0x97
004bee4c  bl         #0x2fd15c
004bee50  tbz        w0, #0, #0x4bee7c
004bee54  adrp       x8, #0x7aa000 -> 007aa7b0
004bee58  ldr        x8, [x8, #0x7b0]
004bee5c  ldr        w9, [x20, #0x4c]
004bee60  ldr        w10, [x20, #0x44]
004bee64  adrp       x2, #0xdb000 -> 000db035 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bee68  ldr        x0, [x8]
004bee6c  add        x2, x2, #0x35
004bee70  add        w3, w10, w9
004bee74  mov        w1, #0x97
004bee78  bl         #0x2fe5e4
004bee7c  ldr        w8, [x20, #0x4c]
004bee80  ldr        w9, [x20, #0x44]
004bee84  add        w8, w9, w8
004bee88  mov        w9, #0xfdf0
004bee8c  movk       w9, #5, lsl #16
004bee90  cmp        w8, w9
004bee94  b.ne       #0x4beea0
004bee98  subs       w19, w19, #0x10
004bee9c  b.eq       #0x4bef1c
004beea0  cbz        w19, #0x4bef38
004beea4  cmp        w19, #1
004beea8  b.ne       #0x4beeb8
004beeac  mov        x8, xzr
004beeb0  mov        w20, wzr
004beeb4  b          #0x4beef4
004beeb8  and        x8, x19, #0xfffffffe
004beebc  add        x11, x24, x23
004beec0  mov        w9, wzr
004beec4  mov        w10, wzr
004beec8  add        x11, x11, #1
004beecc  mov        x12, x8
004beed0  ldurb      w13, [x11, #-1]
004beed4  ldrb       w14, [x11], #2
004beed8  subs       x12, x12, #2
004beedc  add        w9, w9, w13
004beee0  add        w10, w10, w14
004beee4  b.ne       #0x4beed0
004beee8  cmp        x8, x19
004beeec  add        w20, w10, w9
004beef0  b.eq       #0x4bef10
004beef4  add        x9, x8, x23
004beef8  add        x9, x24, x9
004beefc  sub        x8, x19, x8
004bef00  ldrb       w10, [x9], #1
004bef04  subs       x8, x8, #1
004bef08  add        w20, w20, w10
004bef0c  b.ne       #0x4bef00
004bef10  ldrb       w8, [x22]
004bef14  cbnz       w8, #0x4bef44
004bef18  b          #0x4bef70
004bef1c  adrp       x8, #0x7aa000 -> 007aa7b0
004bef20  ldr        x8, [x8, #0x7b0]
004bef24  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004bef28  add        x1, x1, #0x79d
004bef2c  mov        w2, #0x131
004bef30  ldr        x0, [x8]
004bef34  bl         #0x2fd008
004bef38  mov        w20, wzr
004bef3c  ldrb       w8, [x22]
004bef40  cbz        w8, #0x4bef70
004bef44  mov        w0, #0x97
004bef48  bl         #0x2fd15c
004bef4c  tbz        w0, #0, #0x4bef70
004bef50  adrp       x8, #0x7aa000 -> 007aa7b0
004bef54  ldr        x8, [x8, #0x7b0]
004bef58  adrp       x2, #0xb2000 -> 000b203e [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bef5c  add        x2, x2, #0x3e
004bef60  mov        w1, #0x97
004bef64  ldr        x0, [x8]
004bef68  mov        w3, w20
004bef6c  bl         #0x2fe5e4
004bef70  mov        w0, w20
004bef74  ldp        x29, x30, [sp, #0x30]
004bef78  ldp        x20, x19, [sp, #0x20]
004bef7c  ldp        x22, x21, [sp, #0x10]
004bef80  ldp        x24, x23, [sp], #0x40
004bef84  ret        
004bef88  sub        sp, sp, #0x50
004bef8c  str        x23, [sp, #0x10]
004bef90  stp        x22, x21, [sp, #0x20]
004bef94  stp        x20, x19, [sp, #0x30]
004bef98  stp        x29, x30, [sp, #0x40]
004bef9c  add        x29, sp, #0x40
004befa0  mrs        x22, tpidr_el0
004befa4  ldr        x8, [x22, #0x28]
004befa8  mov        x19, x0
004befac  mov        x0, sp
004befb0  str        x8, [sp, #8]
004befb4  bl         #0x4985fc
004befb8  adrp       x23, #0x7aa000 -> 007aa7a8
004befbc  ldr        x23, [x23, #0x7a8]
004befc0  ldrb       w8, [x23]
004befc4  cbz        w8, #0x4beff4
004befc8  mov        w0, #0x97
004befcc  bl         #0x2fd15c
004befd0  tbz        w0, #0, #0x4beff4
004befd4  adrp       x8, #0x7aa000 -> 007aa7b0
004befd8  ldr        x8, [x8, #0x7b0]
004befdc  ldr        w3, [x19, #0x44]
004befe0  adrp       x2, #0x78000 -> 00078540 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004befe4  add        x2, x2, #0x540
004befe8  ldr        x0, [x8]
004befec  mov        w1, #0x97
004beff0  bl         #0x2fe5e4
004beff4  ldr        w8, [x19, #0x44]
004beff8  ldr        w11, [x19, #0x58]
004beffc  ldrh       w10, [x19, #0x24]
004bf000  ldr        x9, [x19, #0x50]
004bf004  sub        w21, w11, w8
004bf008  subs       w11, w21, w10
004bf00c  b.ls       #0x4bf01c
004bf010  sub        w12, w10, #4
004bf014  cmp        w11, #4
004bf018  csel       w21, w12, w10, lo
004bf01c  ldrb       w10, [x23]
004bf020  add        x20, x9, x8
004bf024  cbz        w10, #0x4bf094
004bf028  mov        w0, #0x97
004bf02c  bl         #0x2fd15c
004bf030  tbz        w0, #0, #0x4bf058
004bf034  adrp       x8, #0x7aa000 -> 007aa7b0
004bf038  ldr        x8, [x8, #0x7b0]
004bf03c  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf040  and        w3, w21, #0xffff
004bf044  add        x2, x2, #0xb00
004bf048  ldr        x0, [x8]
004bf04c  mov        w1, #0x97
004bf050  mov        w4, w21
004bf054  bl         #0x2fe5e4
004bf058  ldrb       w8, [x23]
004bf05c  cbz        w8, #0x4bf094
004bf060  mov        w0, #0x97
004bf064  bl         #0x2fd15c
004bf068  tbz        w0, #0, #0x4bf094
004bf06c  adrp       x8, #0x7aa000 -> 007aa7b0
004bf070  ldr        x8, [x8, #0x7b0]
004bf074  ldr        w9, [x19, #0x4c]
004bf078  ldr        w10, [x19, #0x44]
004bf07c  adrp       x2, #0xdb000 -> 000db035 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf080  ldr        x0, [x8]
004bf084  add        x2, x2, #0x35
004bf088  add        w3, w10, w9
004bf08c  mov        w1, #0x97
004bf090  bl         #0x2fe5e4
004bf094  ldr        w8, [x19, #0x4c]
004bf098  ldr        w9, [x19, #0x44]
004bf09c  add        w8, w9, w8
004bf0a0  mov        w9, #0xfdf0
004bf0a4  movk       w9, #5, lsl #16
004bf0a8  cmp        w8, w9
004bf0ac  b.ne       #0x4bf0dc
004bf0b0  sub        w21, w21, #0x10
004bf0b4  tst        w21, #0xffff
004bf0b8  b.ne       #0x4bf0dc
004bf0bc  adrp       x8, #0x7aa000 -> 007aa7b0
004bf0c0  ldr        x8, [x8, #0x7b0]
004bf0c4  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | /home/ubuntu/workspace/b]
004bf0c8  add        x1, x1, #0x79d
004bf0cc  mov        w2, #0x14e
004bf0d0  ldr        x0, [x8]
004bf0d4  bl         #0x2fd008
004bf0d8  mov        w21, wzr
004bf0dc  mov        x0, sp
004bf0e0  mov        x1, x20
004bf0e4  mov        w2, w21
004bf0e8  bl         #0x49866c
004bf0ec  ldrb       w8, [x23]
004bf0f0  cbz        w8, #0x4bf12c
004bf0f4  mov        w0, #0x97
004bf0f8  bl         #0x2fd15c
004bf0fc  tbz        w0, #0, #0x4bf12c
004bf100  adrp       x8, #0x7aa000 -> 007aa7b0
004bf104  ldr        x8, [x8, #0x7b0]
004bf108  mov        x0, sp
004bf10c  ldr        x19, [x8]
004bf110  bl         #0x4986a8
004bf114  adrp       x2, #0x62000 -> 00062457 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf118  and        w3, w0, #0xff
004bf11c  add        x2, x2, #0x457
004bf120  mov        w1, #0x97
004bf124  mov        x0, x19
004bf128  bl         #0x2fe5e4
004bf12c  mov        x0, sp
004bf130  bl         #0x4986a8
004bf134  ldr        x8, [x22, #0x28]
004bf138  ldr        x9, [sp, #8]
004bf13c  cmp        x8, x9
004bf140  b.ne       #0x4bf15c
004bf144  ldp        x29, x30, [sp, #0x40]
004bf148  ldp        x20, x19, [sp, #0x30]
004bf14c  ldp        x22, x21, [sp, #0x20]
004bf150  ldr        x23, [sp, #0x10]
004bf154  add        sp, sp, #0x50
004bf158  ret        
004bf15c  bl         #0x75cd40
004bf160  sub        sp, sp, #0x50
004bf164  str        x21, [sp, #0x20]
004bf168  stp        x20, x19, [sp, #0x30]
004bf16c  stp        x29, x30, [sp, #0x40]
004bf170  add        x29, sp, #0x40
004bf174  ldrb       w8, [x0, #0x1a1]
004bf178  mov        x19, x0
004bf17c  cbz        w8, #0x4bf1a4
004bf180  sub        w8, w8, #1
004bf184  strb       w8, [x19, #0x1a1]
004bf188  mov        w20, #1
004bf18c  mov        w0, w20
004bf190  ldp        x29, x30, [sp, #0x40]
004bf194  ldp        x20, x19, [sp, #0x30]
004bf198  ldr        x21, [sp, #0x20]
004bf19c  add        sp, sp, #0x50
004bf1a0  ret        
004bf1a4  ldrb       w8, [x19, #0x1a5]
004bf1a8  cbz        w8, #0x4bf2c4
004bf1ac  ldrb       w9, [x19, #0x1a2]
004bf1b0  mov        w10, #0x28
004bf1b4  ldrb       w8, [x19, #0x48]
004bf1b8  nop        
004bf1bc  madd       x9, x9, x10, x19
004bf1c0  ldrb       w9, [x9, #0x68]
004bf1c4  cmp        w8, w9
004bf1c8  b.ne       #0x4bf364
004bf1cc  ldrb       w9, [x19, #0x1a3]
004bf1d0  mov        w10, #7
004bf1d4  mov        w11, #0x28
004bf1d8  sub        w9, w9, #1
004bf1dc  sxtb       w12, w9
004bf1e0  cmp        w12, #0
004bf1e4  csel       w9, w10, w9, lt
004bf1e8  sxtb       x9, w9
004bf1ec  madd       x10, x9, x11, x19
004bf1f0  ldr        w10, [x10, #0x64]
004bf1f4  ldr        w11, [x19, #0x44]
004bf1f8  cmp        w10, w11
004bf1fc  b.ne       #0x4bf25c
004bf200  mov        w10, #0x28
004bf204  madd       x10, x9, x10, x19
004bf208  ldrb       w10, [x10, #0x68]
004bf20c  cmp        w10, w8
004bf210  b.ne       #0x4bf25c
004bf214  mov        w8, #0x28
004bf218  madd       x8, x9, x8, x19
004bf21c  ldr        w8, [x8, #0x60]
004bf220  ldr        w10, [x19, #0x40]
004bf224  cmp        w8, w10
004bf228  b.ne       #0x4bf25c
004bf22c  mov        w8, #0x28
004bf230  madd       x8, x9, x8, x19
004bf234  ldr        w8, [x8, #0x6c]
004bf238  ldr        w10, [x19, #0x4c]
004bf23c  cmp        w8, w10
004bf240  b.ne       #0x4bf25c
004bf244  mov        w8, #0x28
004bf248  madd       x8, x9, x8, x19
004bf24c  ldr        w8, [x8, #0x78]
004bf250  ldr        w9, [x19, #0x58]
004bf254  cmp        w8, w9
004bf258  b.eq       #0x4bf374
004bf25c  adrp       x8, #0x7aa000 -> 007aa7a8
004bf260  ldr        x8, [x8, #0x7a8]
004bf264  ldrb       w8, [x8]
004bf268  cbz        w8, #0x4bf2b4
004bf26c  mov        w0, #0x97
004bf270  bl         #0x2fd15c
004bf274  tbz        w0, #0, #0x4bf2b4
004bf278  adrp       x8, #0x7aa000 -> 007aa7b0
004bf27c  ldr        x8, [x8, #0x7b0]
004bf280  ldr        w3, [x19, #0x40]
004bf284  ldr        w4, [x19, #0x28]
004bf288  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | T]
004bf28c  ldr        x0, [x8]
004bf290  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | F]
004bf294  add        x8, x8, #0x665
004bf298  add        x9, x9, #0x325
004bf29c  cmp        w3, w4
004bf2a0  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf2a4  csel       x5, x9, x8, lo
004bf2a8  add        x2, x2, #0x5c0
004bf2ac  mov        w1, #0x97
004bf2b0  bl         #0x2fe5e4
004bf2b4  ldr        w8, [x19, #0x40]
004bf2b8  ldr        w9, [x19, #0x28]
004bf2bc  cmp        w8, w9
004bf2c0  b.hs       #0x4bf34c
004bf2c4  ldrb       w21, [x19, #0x1a3]
004bf2c8  mov        w20, #1
004bf2cc  mov        x0, x19
004bf2d0  strb       w20, [x19, #0x1a0]
004bf2d4  mov        w1, w21
004bf2d8  bl         #0x4bf47c
004bf2dc  adrp       x8, #0x7aa000 -> 007aa7a8
004bf2e0  ldr        x8, [x8, #0x7a8]
004bf2e4  ldrb       w8, [x8]
004bf2e8  cbz        w8, #0x4bf18c
004bf2ec  mov        w0, #0x4f
004bf2f0  bl         #0x2fd15c
004bf2f4  tbz        w0, #0, #0x4bf188
004bf2f8  adrp       x8, #0x7aa000 -> 007aa7b0
004bf2fc  ldr        x8, [x8, #0x7b0]
004bf300  mov        w10, #0x28
004bf304  ldr        w9, [x19, #0x58]
004bf308  ldp        w4, w5, [x19, #0x40]
004bf30c  ldr        x0, [x8]
004bf310  nop        
004bf314  umaddl     x8, w21, w10, x19
004bf318  ldrb       w10, [x8, #0x7c]
004bf31c  ldr        w8, [x8, #0x80]
004bf320  ldr        w6, [x19, #0x4c]
004bf324  ldrb       w7, [x19, #0x48]
004bf328  adrp       x2, #0x97000 -> 00097370 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf32c  str        w8, [sp, #0x10]
004bf330  str        w10, [sp, #8]
004bf334  add        x2, x2, #0x370
004bf338  mov        w1, #0x4f
004bf33c  str        w9, [sp]
004bf340  mov        w3, w21
004bf344  bl         #0x2fe5e4
004bf348  b          #0x4bf188
004bf34c  ldrb       w9, [x19, #0x1a2]
004bf350  mov        w10, #0x28
004bf354  ldrb       w8, [x19, #0x48]
004bf358  nop        
004bf35c  madd       x9, x9, x10, x19
004bf360  ldrb       w9, [x9, #0x68]
004bf364  cmp        w8, w9
004bf368  b.eq       #0x4bf374
004bf36c  ldrb       w8, [x19, #0x1a4]
004bf370  cbz        w8, #0x4bf37c
004bf374  mov        w20, wzr
004bf378  b          #0x4bf18c
004bf37c  mov        w20, #1
004bf380  mov        x0, x19
004bf384  mov        w1, wzr
004bf388  str        wzr, [x19, #0x6c]
004bf38c  str        wzr, [x19, #0x78]
004bf390  str        wzr, [x19, #0x94]
004bf394  str        wzr, [x19, #0xa0]
004bf398  str        wzr, [x19, #0xbc]
004bf39c  str        wzr, [x19, #0xc8]
004bf3a0  str        wzr, [x19, #0xe4]
004bf3a4  str        wzr, [x19, #0xf0]
004bf3a8  str        wzr, [x19, #0x10c]
004bf3ac  str        wzr, [x19, #0x118]
004bf3b0  str        wzr, [x19, #0x134]
004bf3b4  str        wzr, [x19, #0x140]
004bf3b8  str        wzr, [x19, #0x15c]
004bf3bc  str        wzr, [x19, #0x168]
004bf3c0  str        wzr, [x19, #0x184]
004bf3c4  str        wzr, [x19, #0x190]
004bf3c8  strb       wzr, [x19, #0x68]
004bf3cc  str        xzr, [x19, #0x60]
004bf3d0  strb       wzr, [x19, #0x90]
004bf3d4  str        xzr, [x19, #0x88]
004bf3d8  strb       wzr, [x19, #0xb8]
004bf3dc  str        xzr, [x19, #0xb0]
004bf3e0  strb       wzr, [x19, #0xe0]
004bf3e4  str        xzr, [x19, #0xd8]
004bf3e8  strb       wzr, [x19, #0x108]
004bf3ec  str        xzr, [x19, #0x100]
004bf3f0  strb       wzr, [x19, #0x130]
004bf3f4  str        xzr, [x19, #0x128]
004bf3f8  strb       wzr, [x19, #0x158]
004bf3fc  str        xzr, [x19, #0x150]
004bf400  strb       wzr, [x19, #0x180]
004bf404  str        xzr, [x19, #0x178]
004bf408  strh       wzr, [x19, #0x1a2]
004bf40c  strb       wzr, [x19, #0x1a4]
004bf410  strb       wzr, [x19, #0x1a6]
004bf414  strb       w20, [x19, #0x1a0]
004bf418  bl         #0x4bf47c
004bf41c  adrp       x8, #0x7aa000 -> 007aa7a8
004bf420  ldr        x8, [x8, #0x7a8]
004bf424  ldrb       w8, [x8]
004bf428  cbz        w8, #0x4bf18c
004bf42c  mov        w0, #0x4f
004bf430  bl         #0x2fd15c
004bf434  tbz        w0, #0, #0x4bf188
004bf438  adrp       x8, #0x7aa000 -> 007aa7b0
004bf43c  ldr        x8, [x8, #0x7b0]
004bf440  ldp        w4, w5, [x19, #0x40]
004bf444  ldr        w6, [x19, #0x4c]
004bf448  ldrb       w7, [x19, #0x48]
004bf44c  ldr        w9, [x19, #0x58]
004bf450  ldrb       w10, [x19, #0x7c]
004bf454  ldr        x0, [x8]
004bf458  ldr        w8, [x19, #0x80]
004bf45c  adrp       x2, #0x97000 -> 00097370 [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf460  add        x2, x2, #0x370
004bf464  mov        w1, #0x4f
004bf468  mov        w3, wzr
004bf46c  str        w8, [sp, #0x10]
004bf470  str        w10, [sp, #8]
004bf474  str        w9, [sp]
004bf478  b          #0x4bf344
004bf47c  sub        sp, sp, #0x50
004bf480  stp        x24, x23, [sp, #0x10]
004bf484  stp        x22, x21, [sp, #0x20]
004bf488  stp        x20, x19, [sp, #0x30]
004bf48c  stp        x29, x30, [sp, #0x40]
004bf490  add        x29, sp, #0x40
004bf494  mrs        x20, tpidr_el0
004bf498  ldr        x8, [x20, #0x28]
004bf49c  and        x21, x1, #0xff
004bf4a0  mov        w9, #0x28
004bf4a4  madd       x23, x21, x9, x0
004bf4a8  str        x8, [sp, #8]
004bf4ac  ldr        x8, [x0, #0x40]
004bf4b0  mov        x22, x23
004bf4b4  mov        x19, x0
004bf4b8  mov        x24, x23
004bf4bc  str        x8, [x23, #0x60]
004bf4c0  ldrb       w8, [x0, #0x48]
004bf4c4  strb       w8, [x23, #0x68]
004bf4c8  ldr        w8, [x0, #0x4c]
004bf4cc  str        w8, [x23, #0x6c]
004bf4d0  ldr        x8, [x0, #0x50]
004bf4d4  str        x8, [x22, #0x70]!
004bf4d8  ldr        w8, [x0, #0x58]
004bf4dc  mov        x0, sp
004bf4e0  str        w8, [x24, #0x78]!
004bf4e4  bl         #0x4985fc
004bf4e8  ldr        w10, [x23, #0x64]!
004bf4ec  ldr        w9, [x24]
004bf4f0  ldrh       w8, [x19, #0x24]
004bf4f4  ldr        x11, [x22]
004bf4f8  sub        w2, w9, w10
004bf4fc  subs       w9, w2, w8
004bf500  add        x1, x11, x10
004bf504  b.ls       #0x4bf514
004bf508  sub        w10, w8, #4
004bf50c  cmp        w9, #4
004bf510  csel       w2, w10, w8, lo
004bf514  mov        x0, sp
004bf518  bl         #0x49866c
004bf51c  mov        x0, sp
004bf520  bl         #0x4986a8
004bf524  mov        w8, #0x28
004bf528  madd       x8, x21, x8, x19
004bf52c  strb       w0, [x8, #0x7c]
004bf530  ldr        w8, [x23]
004bf534  ldr        w10, [x24]
004bf538  ldrh       w11, [x19, #0x24]
004bf53c  ldr        x9, [x22]
004bf540  sub        w10, w10, w8
004bf544  subs       w12, w10, w11
004bf548  b.ls       #0x4bf558
004bf54c  sub        w10, w11, #4
004bf550  cmp        w12, #4
004bf554  csel       w10, w10, w11, lo
004bf558  ands       w10, w10, #0xffff
004bf55c  b.eq       #0x4bf574
004bf560  cmp        w10, #1
004bf564  b.ne       #0x4bf57c
004bf568  mov        x11, xzr
004bf56c  mov        w12, wzr
004bf570  b          #0x4bf5b8
004bf574  mov        w12, wzr
004bf578  b          #0x4bf5d4
004bf57c  and        x11, x10, #0xfffe
004bf580  add        x14, x9, x8
004bf584  mov        w12, wzr
004bf588  mov        w13, wzr
004bf58c  add        x14, x14, #1
004bf590  mov        x15, x11
004bf594  ldurb      w16, [x14, #-1]
004bf598  ldrb       w17, [x14], #2
004bf59c  subs       x15, x15, #2
004bf5a0  add        w12, w12, w16
004bf5a4  add        w13, w13, w17
004bf5a8  b.ne       #0x4bf594
004bf5ac  cmp        x11, x10
004bf5b0  add        w12, w13, w12
004bf5b4  b.eq       #0x4bf5d4
004bf5b8  add        x8, x11, x8
004bf5bc  sub        x10, x10, x11
004bf5c0  add        x8, x9, x8
004bf5c4  ldrb       w9, [x8], #1
004bf5c8  subs       x10, x10, #1
004bf5cc  add        w12, w12, w9
004bf5d0  b.ne       #0x4bf5c4
004bf5d4  mov        w8, #0x28
004bf5d8  madd       x8, x21, x8, x19
004bf5dc  str        w12, [x8, #0x80]
004bf5e0  ldr        x8, [x20, #0x28]
004bf5e4  ldr        x9, [sp, #8]
004bf5e8  cmp        x8, x9
004bf5ec  b.ne       #0x4bf608
004bf5f0  ldp        x29, x30, [sp, #0x40]
004bf5f4  ldp        x20, x19, [sp, #0x30]
004bf5f8  ldp        x22, x21, [sp, #0x20]
004bf5fc  ldp        x24, x23, [sp, #0x10]
004bf600  add        sp, sp, #0x50
004bf604  ret        
004bf608  bl         #0x75cd40
004bf60c  str        x19, [sp, #-0x20]!
004bf610  stp        x29, x30, [sp, #0x10]
004bf614  add        x29, sp, #0x10
004bf618  adrp       x8, #0x7aa000 -> 007aa7a8
004bf61c  ldr        x8, [x8, #0x7a8]
004bf620  mov        x19, x0
004bf624  ldrb       w8, [x8]
004bf628  cbz        w8, #0x4bf65c
004bf62c  mov        w0, #0x4f
004bf630  bl         #0x2fd15c
004bf634  tbz        w0, #0, #0x4bf65c
004bf638  adrp       x8, #0x7aa000 -> 007aa7b0
004bf63c  ldr        x8, [x8, #0x7b0]
004bf640  ldrb       w3, [x19, #0x1a2]
004bf644  ldrb       w4, [x19, #0x1a4]
004bf648  adrp       x2, #0x97000 -> 000973fe [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf64c  ldr        x0, [x8]
004bf650  add        x2, x2, #0x3fe
004bf654  mov        w1, #0x4f
004bf658  bl         #0x2fe5e4
004bf65c  ldrb       w8, [x19, #0x1a4]
004bf660  ldrb       w9, [x19, #0x1a2]
004bf664  sub        w8, w8, #1
004bf668  add        w9, w9, #1
004bf66c  strb       w8, [x19, #0x1a4]
004bf670  and        w8, w9, #7
004bf674  strb       w8, [x19, #0x1a2]
004bf678  ldp        x29, x30, [sp, #0x10]
004bf67c  ldr        x19, [sp], #0x20
004bf680  ret        
004bf684  sub        sp, sp, #0x80
004bf688  stp        x28, x27, [sp, #0x20]
004bf68c  stp        x26, x25, [sp, #0x30]
004bf690  stp        x24, x23, [sp, #0x40]
004bf694  stp        x22, x21, [sp, #0x50]
004bf698  stp        x20, x19, [sp, #0x60]
004bf69c  stp        x29, x30, [sp, #0x70]
004bf6a0  add        x29, sp, #0x70
004bf6a4  mrs        x23, tpidr_el0
004bf6a8  ldr        x8, [x23, #0x28]
004bf6ac  str        x8, [sp, #0x18]
004bf6b0  ldrb       w8, [x0, #0x1a4]
004bf6b4  cbz        w8, #0x4bf81c
004bf6b8  ldrb       w8, [x0, #0x1a2]
004bf6bc  mov        w20, w3
004bf6c0  mov        w21, w2
004bf6c4  mov        x19, x0
004bf6c8  mov        w22, w1
004bf6cc  mov        w24, wzr
004bf6d0  mov        w25, #0x28
004bf6d4  str        x23, [sp, #8]
004bf6d8  and        x26, x8, #0xff
004bf6dc  madd       x27, x26, x25, x19
004bf6e0  ldr        w8, [x27, #0x64]!
004bf6e4  ldr        w9, [x27, #8]
004bf6e8  add        w8, w8, w9
004bf6ec  cmp        w8, w20
004bf6f0  b.ne       #0x4bf800
004bf6f4  add        x0, sp, #0x10
004bf6f8  bl         #0x4985fc
004bf6fc  madd       x28, x26, x25, x19
004bf700  ldr        w9, [x28, #0x78]!
004bf704  mov        x23, x28
004bf708  ldr        x10, [x23, #-8]!
004bf70c  ldr        w11, [x27]
004bf710  ldrh       w8, [x19, #0x24]
004bf714  sub        w2, w9, w11
004bf718  subs       w9, w2, w8
004bf71c  add        x1, x10, x11
004bf720  b.ls       #0x4bf730
004bf724  sub        w10, w8, #4
004bf728  cmp        w9, #4
004bf72c  csel       w2, w10, w8, lo
004bf730  add        x0, sp, #0x10
004bf734  bl         #0x49866c
004bf738  add        x0, sp, #0x10
004bf73c  bl         #0x4986a8
004bf740  and        w8, w0, #0xff
004bf744  cmp        w8, w22, uxtb
004bf748  b.ne       #0x4bf800
004bf74c  ldr        w8, [x27]
004bf750  ldr        w10, [x28]
004bf754  ldrh       w11, [x19, #0x24]
004bf758  ldr        x9, [x23]
004bf75c  sub        w10, w10, w8
004bf760  subs       w12, w10, w11
004bf764  b.ls       #0x4bf774
004bf768  sub        w10, w11, #4
004bf76c  cmp        w12, #4
004bf770  csel       w10, w10, w11, lo
004bf774  ands       w10, w10, #0xffff
004bf778  b.eq       #0x4bf790
004bf77c  cmp        w10, #1
004bf780  b.ne       #0x4bf7a0
004bf784  mov        x11, xzr
004bf788  mov        w12, wzr
004bf78c  b          #0x4bf7dc
004bf790  mov        w12, wzr
004bf794  cmp        w12, w21
004bf798  b.ne       #0x4bf800
004bf79c  b          #0x4bf850
004bf7a0  and        x11, x10, #0xfffe
004bf7a4  add        x14, x9, x8
004bf7a8  mov        w12, wzr
004bf7ac  mov        w13, wzr
004bf7b0  add        x14, x14, #1
004bf7b4  mov        x15, x11
004bf7b8  ldurb      w16, [x14, #-1]
004bf7bc  ldrb       w17, [x14], #2
004bf7c0  subs       x15, x15, #2
004bf7c4  add        w12, w12, w16
004bf7c8  add        w13, w13, w17
004bf7cc  b.ne       #0x4bf7b8
004bf7d0  cmp        x11, x10
004bf7d4  add        w12, w13, w12
004bf7d8  b.eq       #0x4bf7f8
004bf7dc  add        x8, x11, x8
004bf7e0  sub        x10, x10, x11
004bf7e4  add        x8, x9, x8
004bf7e8  ldrb       w9, [x8], #1
004bf7ec  subs       x10, x10, #1
004bf7f0  add        w12, w12, w9
004bf7f4  b.ne       #0x4bf7e8
004bf7f8  cmp        w12, w21
004bf7fc  b.eq       #0x4bf850
004bf800  ldrb       w8, [x19, #0x1a4]
004bf804  add        w24, w24, #1
004bf808  add        w9, w26, #1
004bf80c  cmp        w8, w24, uxtb
004bf810  and        w8, w9, #7
004bf814  b.hi       #0x4bf6d8
004bf818  ldr        x23, [sp, #8]
004bf81c  mov        w0, wzr
004bf820  ldr        x8, [x23, #0x28]
004bf824  ldr        x9, [sp, #0x18]
004bf828  cmp        x8, x9
004bf82c  b.ne       #0x4bf8f8
004bf830  ldp        x29, x30, [sp, #0x70]
004bf834  ldp        x20, x19, [sp, #0x60]
004bf838  ldp        x22, x21, [sp, #0x50]
004bf83c  ldp        x24, x23, [sp, #0x40]
004bf840  ldp        x26, x25, [sp, #0x30]
004bf844  ldp        x28, x27, [sp, #0x20]
004bf848  add        sp, sp, #0x80
004bf84c  ret        
004bf850  tst        w24, #0xff
004bf854  b.eq       #0x4bf884
004bf858  mov        w20, wzr
004bf85c  mov        x0, x19
004bf860  bl         #0x4bf918
004bf864  ldrb       w8, [x19, #0x1a4]
004bf868  add        w20, w20, #1
004bf86c  and        w9, w24, #0xff
004bf870  cmp        w9, w20, uxtb
004bf874  add        w8, w8, #1
004bf878  strb       w8, [x19, #0x1a4]
004bf87c  b.hi       #0x4bf85c
004bf880  b          #0x4bf888
004bf884  ldrb       w8, [x19, #0x1a4]
004bf888  sub        w8, w8, w24
004bf88c  strb       w8, [x19, #0x1a4]
004bf890  adrp       x8, #0x7aa000 -> 007aa7a8
004bf894  ldr        x23, [sp, #8]
004bf898  ldr        x8, [x8, #0x7a8]
004bf89c  ldrb       w8, [x8]
004bf8a0  cbz        w8, #0x4bf8d4
004bf8a4  mov        w0, #0x4f
004bf8a8  bl         #0x2fd15c
004bf8ac  tbz        w0, #0, #0x4bf8d4
004bf8b0  adrp       x8, #0x7aa000 -> 007aa7b0
004bf8b4  ldr        x8, [x8, #0x7b0]
004bf8b8  ldrb       w3, [x19, #0x1a2]
004bf8bc  ldrb       w4, [x19, #0x1a4]
004bf8c0  adrp       x2, #0x97000 -> 000973fe [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf8c4  ldr        x0, [x8]
004bf8c8  add        x2, x2, #0x3fe
004bf8cc  mov        w1, #0x4f
004bf8d0  bl         #0x2fe5e4
004bf8d4  ldrb       w8, [x19, #0x1a4]
004bf8d8  ldrb       w9, [x19, #0x1a2]
004bf8dc  mov        w0, #1
004bf8e0  sub        w8, w8, #1
004bf8e4  add        w9, w9, #1
004bf8e8  strb       w8, [x19, #0x1a4]
004bf8ec  and        w8, w9, #7
004bf8f0  strb       w8, [x19, #0x1a2]
004bf8f4  b          #0x4bf820
004bf8f8  bl         #0x75cd40
004bf8fc  and        x8, x1, #0xff
004bf900  mov        w9, #0x28
004bf904  madd       x8, x8, x9, x0
004bf908  ldr        w9, [x8, #0x6c]
004bf90c  ldr        w8, [x8, #0x64]
004bf910  add        w0, w8, w9
004bf914  ret        
004bf918  stp        x20, x19, [sp, #-0x20]!
004bf91c  stp        x29, x30, [sp, #0x10]
004bf920  add        x29, sp, #0x10
004bf924  ldrb       w8, [x0, #0x1a2]
004bf928  ldrb       w9, [x0, #0x1a4]
004bf92c  mov        w10, #0x28
004bf930  add        x11, x0, #0x60
004bf934  mul        x12, x8, x10
004bf938  ldr        w12, [x11, x12]
004bf93c  add        w8, w9, w8
004bf940  and        w20, w8, #7
004bf944  umaddl     x8, w20, w10, x11
004bf948  str        w12, [x8]
004bf94c  ldrb       w9, [x0, #0x1a2]
004bf950  mov        x19, x0
004bf954  madd       x9, x9, x10, x11
004bf958  ldr        w12, [x9, #4]
004bf95c  str        w12, [x8, #4]
004bf960  ldrb       w12, [x9, #8]
004bf964  strb       w12, [x8, #8]
004bf968  ldr        w12, [x9, #0xc]
004bf96c  str        w12, [x8, #0xc]
004bf970  ldr        x9, [x9, #0x10]
004bf974  str        x9, [x8, #0x10]
004bf978  ldrb       w9, [x0, #0x1a2]
004bf97c  nop        
004bf980  madd       x9, x9, x10, x11
004bf984  ldr        w9, [x9, #0x18]
004bf988  str        w9, [x8, #0x18]
004bf98c  ldrb       w9, [x0, #0x1a2]
004bf990  nop        
004bf994  madd       x9, x9, x10, x11
004bf998  ldrb       w10, [x9, #0x1c]
004bf99c  strb       w10, [x8, #0x1c]
004bf9a0  ldr        w9, [x9, #0x20]
004bf9a4  str        w9, [x8, #0x20]
004bf9a8  adrp       x8, #0x7aa000 -> 007aa7a8
004bf9ac  ldr        x8, [x8, #0x7a8]
004bf9b0  ldrb       w8, [x8]
004bf9b4  cbz        w8, #0x4bf9e8
004bf9b8  mov        w0, #0x4f
004bf9bc  bl         #0x2fd15c
004bf9c0  tbz        w0, #0, #0x4bf9e8
004bf9c4  adrp       x8, #0x7aa000 -> 007aa7b0
004bf9c8  ldr        x8, [x8, #0x7b0]
004bf9cc  ldrb       w3, [x19, #0x1a2]
004bf9d0  adrp       x2, #0xdb000 -> 000db06f [476c4d6553726441736963496e697450 | GlMeSrdAsicInitPatchLoad]
004bf9d4  add        x2, x2, #0x6f
004bf9d8  ldr        x0, [x8]
004bf9dc  mov        w1, #0x4f
004bf9e0  mov        w4, w20
004bf9e4  bl         #0x2fe5e4
004bf9e8  ldrb       w8, [x19, #0x1a4]
004bf9ec  ldrb       w9, [x19, #0x1a2]
004bf9f0  ldrb       w10, [x19, #0x1a1]
004bf9f4  sub        w8, w8, #1
004bf9f8  add        w9, w9, #1
004bf9fc  add        w10, w10, #1
004bfa00  strb       w8, [x19, #0x1a4]
004bfa04  and        w8, w9, #7
004bfa08  strb       w8, [x19, #0x1a2]
004bfa0c  strb       w10, [x19, #0x1a1]
004bfa10  ldp        x29, x30, [sp, #0x10]
004bfa14  ldp        x20, x19, [sp], #0x20
004bfa18  ret        
004bfa1c  ldrb       w8, [x0, #0x1a4]
004bfa20  ldrb       w9, [x0, #0x1a5]
004bfa24  ldrb       w10, [x0, #0x1a6]
004bfa28  add        w8, w8, #1
004bfa2c  strb       w8, [x0, #0x1a4]
004bfa30  ldrb       w8, [x0, #0x1a3]
004bfa34  add        w9, w9, #1
004bfa38  strb       w9, [x0, #0x1a5]
004bfa3c  add        w9, w10, #1
004bfa40  add        w8, w8, #1
004bfa44  strb       w9, [x0, #0x1a6]
004bfa48  and        w9, w9, #0xff
004bfa4c  and        w8, w8, #7
004bfa50  cmp        w9, #7
004bfa54  strb       w8, [x0, #0x1a3]
004bfa58  b.hi       #0x4bfa64
004bfa5c  ldrb       w8, [x0, #0x1a1]
004bfa60  cbz        w8, #0x4bfa68
004bfa64  ret        
004bfa68  b          #0x4bea58
004bfa6c  ldrb       w8, [x0, #0x1a4]
004bfa70  ldrb       w9, [x0, #0x1a1]
004bfa74  add        w8, w9, w8
004bfa78  cmp        w8, #8
004bfa7c  cset       w0, eq
004bfa80  ret        
004bfa84  and        x8, x1, #0xff
004bfa88  mov        w9, #0x28
004bfa8c  madd       x8, x8, x9, x0
004bfa90  ldrb       w0, [x8, #0x68]
004bfa94  ret        
004bfa98  and        x8, x1, #0xff
004bfa9c  mov        w9, #0x28
004bfaa0  madd       x8, x8, x9, x0
004bfaa4  ldr        x9, [x8, #0x70]
004bfaa8  ldr        w8, [x8, #0x64]
004bfaac  add        x0, x9, x8
004bfab0  ret        
004bfab4  and        x8, x1, #0xff
004bfab8  mov        w9, #0x28
004bfabc  madd       x8, x8, x9, x0
004bfac0  ldr        w9, [x8, #0x78]
004bfac4  ldr        w10, [x8, #0x64]
004bfac8  ldrh       w8, [x0, #0x24]
004bfacc  sub        w0, w9, w10
004bfad0  subs       w9, w0, w8
004bfad4  b.ls       #0x4bfae4
004bfad8  sub        w10, w8, #4
004bfadc  cmp        w9, #4
004bfae0  csel       w0, w10, w8, lo
004bfae4  ret        
004bfae8  stp        x22, x21, [sp, #-0x30]!
004bfaec  stp        x20, x19, [sp, #0x10]
004bfaf0  stp        x29, x30, [sp, #0x20]
004bfaf4  add        x29, sp, #0x20
004bfaf8  adrp       x22, #0x7ab000 -> 007ab920
004bfafc  ldr        x22, [x22, #0x920]
004bfb00  mov        x19, x3
004bfb04  mov        x20, x2
004bfb08  mov        x21, x0
004bfb0c  ldr        x8, [x22]
004bfb10  cbnz       x8, #0x4bfb20
004bfb14  adrp       x8, #0x6f000 -> 0006f664 [6d616b652d636172703a3a2f2f646570 | make-carp:://depot/clien]
004bfb18  add        x8, x8, #0x664
