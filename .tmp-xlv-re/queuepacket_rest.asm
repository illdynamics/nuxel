004bf2c4  ldrb       w21, [x19, #0x1a3]
004bf2c8  mov        w20, #1
004bf2cc  mov        x0, x19
004bf2d0  strb       w20, [x19, #0x1a0]
004bf2d4  mov        w1, w21
004bf2d8  bl         #0x4bf47c
004bf2dc  adrp       x8, #0x7aa000
004bf2e0  ldr        x8, [x8, #0x7a8]
004bf2e4  ldrb       w8, [x8]
004bf2e8  cbz        w8, #0x4bf18c
004bf2ec  mov        w0, #0x4f
004bf2f0  bl         #0x2fd15c
004bf2f4  tbz        w0, #0, #0x4bf188
004bf2f8  adrp       x8, #0x7aa000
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
004bf328  adrp       x2, #0x97000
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
004bf41c  adrp       x8, #0x7aa000
004bf420  ldr        x8, [x8, #0x7a8]
004bf424  ldrb       w8, [x8]
004bf428  cbz        w8, #0x4bf18c
004bf42c  mov        w0, #0x4f
004bf430  bl         #0x2fd15c
004bf434  tbz        w0, #0, #0x4bf188
004bf438  adrp       x8, #0x7aa000
004bf43c  ldr        x8, [x8, #0x7b0]
004bf440  ldp        w4, w5, [x19, #0x40]
004bf444  ldr        w6, [x19, #0x4c]
004bf448  ldrb       w7, [x19, #0x48]
004bf44c  ldr        w9, [x19, #0x58]
004bf450  ldrb       w10, [x19, #0x7c]
004bf454  ldr        x0, [x8]
004bf458  ldr        w8, [x19, #0x80]
004bf45c  adrp       x2, #0x97000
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
