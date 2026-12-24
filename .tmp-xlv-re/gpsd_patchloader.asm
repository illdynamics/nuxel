; PatchLoader ctor 0x4be11c + Init 0x4be14c + InitSegment 0x4be634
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
004be18c  adrp       x8, #0x7aa000
004be190  ldr        x8, [x8, #0x7b0]
004be194  adrp       x1, #0x85000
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
004be210  adrp       x0, #0x85000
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
004be24c  adrp       x8, #0x7aa000
004be250  ldr        x8, [x8, #0x7b0]
004be254  adrp       x1, #0x85000
004be258  add        x1, x1, #0x79d
004be25c  mov        w2, #0x77
004be260  ldr        x0, [x8]
004be264  bl         #0x2fd008
004be268  tbz        w24, #0, #0x4be2fc
004be26c  adrp       x0, #0x81000
004be270  add        x0, x0, #0x1e2
004be274  b          #0x4be314
004be278  adrp       x8, #0x7aa000
004be27c  ldr        x8, [x8, #0x7b0]
004be280  adrp       x1, #0x85000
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
004be2b4  adrp       x0, #0xc4000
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
004be30c  adrp       x0, #0x85000
004be310  add        x0, x0, #0x870
004be314  and        w1, w20, #1
004be318  mov        x2, x21
004be31c  mov        x3, x22
004be320  str        x0, [x19, #0x38]
004be324  bl         #0x4bfff0
004be328  mov        w20, w0
004be32c  adrp       x8, #0x7aa000
004be330  ldr        x8, [x8, #0x7a8]
004be334  ldrb       w8, [x8]
004be338  cbz        w8, #0x4be378
004be33c  mov        w0, #0x97
004be340  bl         #0x2fd15c
004be344  tbz        w20, #0, #0x4be380
004be348  tbz        w0, #0, #0x4be368
004be34c  adrp       x8, #0x7aa000
004be350  ldr        x8, [x8, #0x7b0]
004be354  adrp       x2, #0x89000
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
004be384  adrp       x8, #0x7aa000
004be388  ldr        x8, [x8, #0x7b0]
004be38c  adrp       x2, #0x6a000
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
004be3d4  adrp       x0, #0xc4000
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
004be45c  adrp       x0, #0x81000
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
004be4e0  adrp       x0, #0x81000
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
004be520  adrp       x0, #0xa4000
004be524  add        x0, x0, #0xcbb
004be528  b          #0x4be218
004be52c  adrp       x0, #0x8e000
004be530  add        x0, x0, #0x70a
004be534  b          #0x4be218
004be538  adrp       x0, #0x81000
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
004be57c  adrp       x0, #0x9b000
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
004be5bc  adrp       x0, #0xa4000
004be5c0  add        x0, x0, #0xcbb
004be5c4  b          #0x4be314
004be5c8  adrp       x0, #0xdb000
004be5cc  add        x0, x0, #0x67
004be5d0  b          #0x4be218
004be5d4  adrp       x0, #0x8e000
004be5d8  add        x0, x0, #0x70a
004be5dc  b          #0x4be314
004be5e0  adrp       x0, #0x81000
004be5e4  add        x0, x0, #0x1ea
004be5e8  b          #0x4be314
004be5ec  adrp       x0, #0xcb000
004be5f0  add        x0, x0, #0x19e
004be5f4  b          #0x4be218
004be5f8  adrp       x0, #0x9b000
004be5fc  add        x0, x0, #0xb35
004be600  b          #0x4be314
004be604  adrp       x0, #0xa4000
004be608  add        x0, x0, #0xcb2
004be60c  b          #0x4be218
004be610  adrp       x0, #0xdb000
004be614  add        x0, x0, #0x67
004be618  b          #0x4be314
004be61c  adrp       x0, #0xcb000
004be620  add        x0, x0, #0x19e
004be624  b          #0x4be314
004be628  adrp       x0, #0xa4000
004be62c  add        x0, x0, #0xcb2
004be630  b          #0x4be314
004be634  str        x19, [sp, #-0x20]!
004be638  stp        x29, x30, [sp, #0x10]
