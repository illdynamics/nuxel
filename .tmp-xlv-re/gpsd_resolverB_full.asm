; === resolver-B full @ 004c00c0 ===
004c00c0  str        x27, [sp, #-0x60]!
004c00c4  stp        x26, x25, [sp, #0x10]
004c00c8  stp        x24, x23, [sp, #0x20]
004c00cc  stp        x22, x21, [sp, #0x30]
004c00d0  stp        x20, x19, [sp, #0x40]
004c00d4  stp        x29, x30, [sp, #0x50]
004c00d8  add        x29, sp, #0x50
004c00dc  adrp       x25, #0x7ab000 -> 007ab9e8
004c00e0  ldr        x25, [x25, #0x9e8]
004c00e4  mov        x20, x5
004c00e8  mov        x19, x4
004c00ec  mov        x21, x3
004c00f0  ldr        x26, [x25]
004c00f4  mov        w22, w2
004c00f8  mov        w23, w1
004c00fc  mov        x24, x0
004c0100  cbnz       x26, #0x4c0110
004c0104  adrp       x26, #0x79f000 -> 0079f2b8
004c0108  add        x26, x26, #0x2b8
004c010c  str        x26, [x25]
004c0110  adrp       x8, #0x7ab000 -> 007ab9d8
004c0114  ldr        x8, [x8, #0x9d8]
004c0118  adrp       x1, #0x81000 -> 000811e2 [343737355f423000343735335f464600|4775_B0]
004c011c  add        x1, x1, #0x1e2
004c0120  mov        w2, #8
004c0124  ldr        w27, [x8]
004c0128  mov        x0, x24
004c012c  bl         #0x75cfe0
004c0130  cbnz       w0, #0x4c016c
004c0134  add        w8, w27, #1
004c0138  cmp        w22, w8, uxtb
004c013c  b.hs       #0x4c016c
004c0140  cmp        w27, w22
004c0144  b.hi       #0x4c01c0
004c0148  mov        w8, #0xfff0
004c014c  movk       w8, #5, lsl #16
004c0150  mov        w9, #0xc
004c0154  str        w8, [x21]
004c0158  str        w9, [x20]
004c015c  tbz        w23, #0, #0x4c0244
004c0160  adrp       x8, #0x1ab000 -> 001abfc4 [00000000000000030000000147d00000|]
004c0164  add        x8, x8, #0xfc4
004c0168  b          #0x4c0258
004c016c  adrp       x25, #0x7ab000 -> 007ab9f0
004c0170  ldr        x25, [x25, #0x9f0]
004c0174  ldr        x26, [x25]
004c0178  cbnz       x26, #0x4c0188
004c017c  adrp       x26, #0x79f000 -> 0079f2e8
004c0180  add        x26, x26, #0x2e8
004c0184  str        x26, [x25]
004c0188  adrp       x8, #0x7ab000 -> 007ab9e0
004c018c  ldr        x8, [x8, #0x9e0]
004c0190  adrp       x1, #0x85000 -> 00085870 [343737355f4646006d616b652d636172|4775_FF]
004c0194  add        x1, x1, #0x870
004c0198  mov        w2, #8
004c019c  ldr        w27, [x8]
004c01a0  mov        x0, x24
004c01a4  bl         #0x75cfe0
004c01a8  cbnz       w0, #0x4c0200
004c01ac  add        w8, w27, #1
004c01b0  cmp        w22, w8, uxtb
004c01b4  b.hs       #0x4c0200
004c01b8  cmp        w27, w22
004c01bc  b.ls       #0x4c0214
004c01c0  mov        w8, #0x18
004c01c4  umull      x9, w22, w8
004c01c8  ldr        w9, [x26, x9]
004c01cc  mov        w0, #1
004c01d0  str        w9, [x21]
004c01d4  ldr        x9, [x25]
004c01d8  nop        
004c01dc  umaddl     x9, w22, w8, x9
004c01e0  ldr        x9, [x9, #8]
004c01e4  str        x9, [x19]
004c01e8  ldr        x9, [x25]
004c01ec  nop        
004c01f0  umaddl     x8, w22, w8, x9
004c01f4  ldr        w8, [x8, #0x10]
004c01f8  str        w8, [x20]
004c01fc  b          #0x4c0260
004c0200  mov        w0, wzr
004c0204  str        wzr, [x21]
004c0208  str        xzr, [x19]
004c020c  str        wzr, [x20]
004c0210  b          #0x4c0260
004c0214  mov        w8, #0xfff0
004c0218  adrp       x10, #0x1ab000 -> 001abfa0 [00000000000000000000000100000000|]
004c021c  movk       w8, #5, lsl #16
004c0220  mov        w9, #0xc
004c0224  add        x10, x10, #0xfa0
004c0228  str        w8, [x21]
004c022c  str        w9, [x20]
004c0230  str        x10, [x19]
004c0234  tbz        w23, #0, #0x4c0250
004c0238  adrp       x8, #0x1ab000 -> 001abfac [00000000000000030000000000000000|]
004c023c  add        x8, x8, #0xfac
004c0240  b          #0x4c0258
004c0244  adrp       x8, #0x1ab000 -> 001abfa0 [00000000000000000000000100000000|]
004c0248  add        x8, x8, #0xfa0
004c024c  b          #0x4c0258
004c0250  adrp       x8, #0x1ab000 -> 001abfb8 [00000000000000000000000000000000|]
004c0254  add        x8, x8, #0xfb8
004c0258  str        x8, [x19]
004c025c  mov        w0, #1
004c0260  ldp        x29, x30, [sp, #0x50]
004c0264  ldp        x20, x19, [sp, #0x40]
004c0268  ldp        x22, x21, [sp, #0x30]
004c026c  ldp        x24, x23, [sp, #0x20]
004c0270  ldp        x26, x25, [sp, #0x10]
004c0274  ldr        x27, [sp], #0x60
004c0278  ret        
004c027c  sub        sp, sp, #0x60
004c0280  stp        x26, x25, [sp, #0x10]
004c0284  stp        x24, x23, [sp, #0x20]
004c0288  stp        x22, x21, [sp, #0x30]
004c028c  stp        x20, x19, [sp, #0x40]
004c0290  stp        x29, x30, [sp, #0x50]
004c0294  add        x29, sp, #0x50
004c0298  adrp       x8, #0x7aa000 -> 007aa7a8
004c029c  ldr        x8, [x8, #0x7a8]
004c02a0  mov        w19, w7
004c02a4  mov        w21, w6
004c02a8  mov        w22, w5
004c02ac  ldrb       w8, [x8]
004c02b0  mov        w23, w4
004c02b4  mov        w24, w3
004c02b8  mov        w25, w2
004c02bc  mov        w26, w1
004c02c0  mov        x20, x0
004c02c4  cbz        w8, #0x4c0314
004c02c8  mov        w0, #0x4f
004c02cc  bl         #0x2fd15c
004c02d0  tbz        w0, #0, #0x4c0314
004c02d4  adrp       x8, #0x7aa000 -> 007aa7b0
004c02d8  ldr        x8, [x8, #0x7b0]
004c02dc  adrp       x2, #0x6f000 -> 0006f6c4 [676c6c5f7379736576745f7270635f68|gll_sysevt_rpc_heartbeat(%lu, ]
004c02e0  and        w6, w23, #0xffff
004c02e4  and        w7, w22, #0xffff
004c02e8  ldr        x0, [x8]
004c02ec  and        w8, w21, #0xffff
004c02f0  and        w9, w19, #0xff
004c02f4  add        x2, x2, #0x6c4
004c02f8  mov        w1, #0x4f
004c02fc  mov        w3, w26
004c0300  mov        w4, w25
004c0304  mov        w5, w24
004c0308  str        w9, [sp, #8]
004c030c  str        w8, [sp]
004c0310  bl         #0x2fe5e4
004c0314  adrp       x9, #0xe3000 -> 000e36c0 [fca9f1d24d62503f0000000000308f40|]
004c0318  ldr        d0, [x9, #0x6c0]
004c031c  ldr        x8, [x20, #8]
004c0320  ucvtf      d1, w26
004c0324  mov        x1, xzr
004c0328  fmul       d0, d1, d0
004c032c  str        w26, [x8, #0xb0]
004c0330  str        d0, [x8, #0xa0]
004c0334  ldr        x8, [x20, #8]
004c0338  mov        w2, wzr
004c033c  str        w25, [x8, #0xb4]
004c0340  ldr        x8, [x20, #8]
004c0344  str        w24, [x8, #0xb8]
004c0348  ldr        x8, [x20, #8]
004c034c  strh       w23, [x8, #0xbc]
004c0350  ldr        x8, [x20, #8]
004c0354  strh       w22, [x8, #0xbe]
004c0358  ldr        x8, [x20, #8]
004c035c  strh       w21, [x8, #0xc0]
004c0360  ldr        x8, [x20, #8]
004c0364  strb       w19, [x8, #0xc2]
004c0368  ldr        x8, [x20, #8]
004c036c  add        x0, x8, #0x98
004c0370  bl         #0x36bfe8
004c0374  ldr        x8, [x20, #8]
004c0378  ldp        x29, x30, [sp, #0x50]
004c037c  ldp        x20, x19, [sp, #0x40]
004c0380  ldp        x22, x21, [sp, #0x30]
004c0384  ldr        x0, [x8, #0x88]
004c0388  ldp        x24, x23, [sp, #0x20]
004c038c  ldp        x26, x25, [sp, #0x10]
004c0390  ldr        x8, [x0]
004c0394  ldr        x1, [x8, #0x10]
004c0398  add        sp, sp, #0x60
004c039c  br         x1
004c03a0  stp        x20, x19, [sp, #-0x20]!
004c03a4  stp        x29, x30, [sp, #0x10]
004c03a8  add        x29, sp, #0x10
004c03ac  adrp       x8, #0x7aa000 -> 007aa7a8
004c03b0  ldr        x8, [x8, #0x7a8]
004c03b4  mov        w20, w1
004c03b8  mov        x19, x0
004c03bc  ldrb       w8, [x8]
004c03c0  cbz        w8, #0x4c03f0
004c03c4  mov        w0, #0x4f
004c03c8  bl         #0x2fd15c
004c03cc  tbz        w0, #0, #0x4c03f0
004c03d0  adrp       x8, #0x7aa000 -> 007aa7b0
004c03d4  ldr        x8, [x8, #0x7b0]
004c03d8  adrp       x2, #0x85000 -> 000858d8 [676c6c5f7379736576745f7270635f73|gll_sysevt_rpc_sub_heartbeat(%]
004c03dc  add        x2, x2, #0x8d8
004c03e0  mov        w1, #0x4f
004c03e4  ldr        x0, [x8]
004c03e8  mov        w3, w20
004c03ec  bl         #0x2fe5e4
004c03f0  adrp       x9, #0xe3000 -> 000e36c0 [fca9f1d24d62503f0000000000308f40|]
004c03f4  ldr        d0, [x9, #0x6c0]
004c03f8  ldr        x8, [x19, #8]
004c03fc  ucvtf      d1, w20
004c0400  mov        x1, xzr
004c0404  fmul       d0, d1, d0
004c0408  str        w20, [x8, #0xe0]
004c040c  str        d0, [x8, #0xd0]
004c0410  ldr        x8, [x19, #8]
004c0414  mov        w2, wzr
004c0418  add        x0, x8, #0xc8
004c041c  bl         #0x36bfe8
004c0420  ldr        x8, [x19, #8]
004c0424  ldp        x29, x30, [sp, #0x10]
004c0428  ldr        x0, [x8, #0x88]
004c042c  ldr        x8, [x0]
004c0430  ldr        x1, [x8, #0x18]
004c0434  ldp        x20, x19, [sp], #0x20
004c0438  br         x1
004c043c  sub        sp, sp, #0x90
004c0440  stp        d9, d8, [sp, #0x30]
004c0444  str        x25, [sp, #0x40]
004c0448  stp        x24, x23, [sp, #0x50]
004c044c  stp        x22, x21, [sp, #0x60]
004c0450  stp        x20, x19, [sp, #0x70]
004c0454  stp        x29, x30, [sp, #0x80]
004c0458  add        x29, sp, #0x80
004c045c  mov        w19, w4
004c0460  mov        x21, x3
004c0464  mov        w22, w2
004c0468  mov        w23, w1
004c046c  cmp        w2, #6
004c0470  mov        x20, x0
004c0474  b.hs       #0x4c0488
004c0478  adrp       x8, #0x79f000 -> 0079f3c8
004c047c  add        x8, x8, #0x3c8
004c0480  ldr        x24, [x8, w22, sxtw #3]
004c0484  b          #0x4c049c
004c0488  adrp       x8, #0x85000 -> 000858fb [5858585858585858006d65536d457674|XXXXXXXX]
004c048c  adrp       x9, #0x9e000 -> 0009e15a [4e4943005053465f44495341424c455f|NIC]
004c0490  add        x8, x8, #0x8fb
004c0494  add        x9, x9, #0x15a
004c0498  csel       x24, x9, x8, eq
004c049c  ldr        w25, [x21, #0xc]
004c04a0  mov        w9, #0x3b800000
004c04a4  fmov       s1, w9
004c04a8  fmov       d8, xzr
004c04ac  and        w8, w25, #0x1fff
004c04b0  ucvtf      s0, w8
004c04b4  fmul       s9, s0, s1
004c04b8  fcmp       s9, #0.0
004c04bc  b.le       #0x4c04d4
004c04c0  mov        v0.16b, v9.16b
004c04c4  bl         #0x2fb218
004c04c8  fmov       s1, #20.00000000
004c04cc  fmul       s0, s0, s1
004c04d0  fcvt       d8, s0
004c04d4  adrp       x8, #0x7aa000 -> 007aa7a8
004c04d8  ldr        x8, [x8, #0x7a8]
004c04dc  ldrb       w8, [x8]
004c04e0  cbz        w8, #0x4c0550
004c04e4  mov        w0, #0x4f
004c04e8  bl         #0x2fd15c
004c04ec  tbz        w0, #0, #0x4c0550
004c04f0  adrp       x9, #0x7aa000 -> 007aa7b0
004c04f4  ldr        x9, [x9, #0x7b0]
004c04f8  ldp        w6, w7, [x21]
004c04fc  ldp        w10, w11, [x21, #8]
004c0500  adrp       x2, #0x6f000 -> 0006f010 [6c6c5f6465762f70726f6a6563742f6d|ll_dev/project/make/../../glde]
004c0504  ldr        x0, [x9]
004c0508  ldr        w9, [x21, #0x10]
004c050c  ubfx       w8, w25, #8, #5
004c0510  and        w12, w25, #0xff
004c0514  fcvt       d0, s9
004c0518  and        w13, w19, #0xffff
004c051c  add        x2, x2, #0x6fd
004c0520  mov        w1, #0x4f
004c0524  mov        v1.16b, v8.16b
004c0528  mov        w3, w23
004c052c  mov        w4, w22
004c0530  mov        x5, x24
004c0534  str        w13, [sp, #0x28]
004c0538  str        w9, [sp, #0x20]
004c053c  str        w12, [sp, #0x18]
004c0540  str        w8, [sp, #0x10]
004c0544  str        w11, [sp, #8]
004c0548  str        w10, [sp]
004c054c  bl         #0x2fe5e4
004c0550  ldr        x8, [x20, #8]
004c0554  ldr        x25, [sp, #0x40]
004c0558  str        w23, [x8, #0x118]
004c055c  ldr        x8, [x20, #8]
004c0560  str        w22, [x8, #0x11c]
004c0564  ldr        x8, [x20, #8]
004c0568  ldr        w9, [x21, #0x10]
004c056c  ldr        q0, [x21]
004c0570  str        w9, [x8, #0x130]
004c0574  str        q0, [x8, #0x120]
004c0578  ldr        x8, [x20, #8]
004c057c  strh       w19, [x8, #0x134]
004c0580  ldr        x8, [x20, #8]
004c0584  ldp        x29, x30, [sp, #0x80]
004c0588  ldp        x20, x19, [sp, #0x70]
004c058c  ldp        x22, x21, [sp, #0x60]
004c0590  ldr        x0, [x8, #0x88]
004c0594  ldp        x24, x23, [sp, #0x50]
004c0598  ldp        d9, d8, [sp, #0x30]
004c059c  ldr        x8, [x0]
004c05a0  ldr        x1, [x8, #0x40]
004c05a4  add        sp, sp, #0x90
004c05a8  br         x1
004c05ac  sub        sp, sp, #0x70
004c05b0  str        d8, [sp, #0x10]
004c05b4  stp        x26, x25, [sp, #0x20]
004c05b8  stp        x24, x23, [sp, #0x30]
004c05bc  stp        x22, x21, [sp, #0x40]
004c05c0  stp        x20, x19, [sp, #0x50]
004c05c4  stp        x29, x30, [sp, #0x60]
004c05c8  add        x29, sp, #0x60
004c05cc  mov        x19, x0
004c05d0  ldr        x0, [x0, #0x10]
004c05d4  mov        w21, w6
004c05d8  mov        w20, w5
004c05dc  mov        w23, w4
004c05e0  ldr        x8, [x0]
004c05e4  mov        w24, w3
004c05e8  mov        w25, w2
004c05ec  mov        w22, w1
004c05f0  ldr        x8, [x8, #0x128]
004c05f4  and        w26, w4, #0xffff
004c05f8  blr        x8
004c05fc  and        w8, w0, #0xff
004c0600  ldr        x0, [x19, #0x10]
004c0604  adrp       x9, #0xe3000 -> 000e3c80 [0000000000f07f408dedb5a0f7c6903e|]
004c0608  ldr        d2, [x9, #0xc80]
004c060c  lsl        w9, w8, #0xa
004c0610  sub        w8, w9, w8
004c0614  ucvtf      d3, w8
004c0618  ldr        x8, [x0]
004c061c  ucvtf      d1, w26
; === GetBlockSize+SetNextBlock @ 004be9d8 ===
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
004bea2c  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Ge]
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
004beac0  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Ge]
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
004beb20  adrp       x2, #0xa9000 -> 000a91cb [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Se]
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
004beb74  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041|T]
004beb78  ldr        x0, [x8]
004beb7c  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54|F]
004beb80  add        x8, x8, #0x665
004beb84  add        x9, x9, #0x325
004beb88  cmp        w3, w4
004beb8c  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Ha]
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
004bebd8  adrp       x2, #0x6a000 -> 0006a4bd [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Se]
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
004bec1c  adrp       x2, #0xad000 -> 000ad5be [5365744e6578745061636b65743a2049|SetNextPacket: Idx %d Off %lu ]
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
004bec5c  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041|T]
004bec60  ldr        x0, [x8]
004bec64  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54|F]
004bec68  add        x8, x8, #0x665
004bec6c  add        x9, x9, #0x325
004bec70  cmp        w3, w4
004bec74  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Ha]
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
004becb4  adrp       x8, #0x7aa000
; === QueuePacketIntoBuffer+CopyPacketIntoBuffer @ 004bf160 ===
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
004bf288  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041|T]
004bf28c  ldr        x0, [x8]
004bf290  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54|F]
004bf294  add        x8, x8, #0x665
004bf298  add        x9, x9, #0x325
004bf29c  cmp        w3, w4
004bf2a0  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader::Ha]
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
004bf328  adrp       x2, #0x97000 -> 00097370 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader:: Q]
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
004bf45c  adrp       x2, #0x97000 -> 00097370 [476c4d6553726441736963496e697450|GlMeSrdAsicInitPatchLoader:: Q]
004bf460  add        x2, x2, #0x370
004bf464  mov        w1, #0x4f
004bf468  mov        w3, wzr
004bf46c  str        w8, [sp, #0x10]
004bf470  str        w10, [sp, #8]
004bf474  str        w9, [sp]
004bf478  b          #0x4bf344
004bf47c  sub        sp, sp, #0x50
