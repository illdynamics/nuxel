; === CopyPacketIntoBuffer @004bf47c ===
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
; === SetNextBlock-alt-path @004bec30 ===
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
004bec5c  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f|T]
004bec60  ldr        x0, [x8]
004bec64  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374|F]
004bec68  add        x8, x8, #0x665
004bec6c  add        x9, x9, #0x325
004bec70  cmp        w3, w4
004bec74  adrp       x2, #0x66000 -> 000665c0 [476c4d655372644173696349|GlMeSrdAsicInitPatchLoad]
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
