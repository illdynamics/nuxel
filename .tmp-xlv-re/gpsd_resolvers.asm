; === resolver-A (type2) @ 004bfcf8 ===
004bfcf8  stp        x26, x25, [sp, #-0x50]!
004bfcfc  stp        x24, x23, [sp, #0x10]
004bfd00  stp        x22, x21, [sp, #0x20]
004bfd04  stp        x20, x19, [sp, #0x30]
004bfd08  stp        x29, x30, [sp, #0x40]
004bfd0c  add        x29, sp, #0x40
004bfd10  adrp       x24, #0x7ab000 -> 007ab990
004bfd14  ldr        x24, [x24, #0x990]
004bfd18  mov        x19, x5
004bfd1c  mov        x20, x4
004bfd20  mov        x22, x3
004bfd24  ldr        x25, [x24]
004bfd28  mov        w21, w2
004bfd2c  mov        x23, x0
004bfd30  cbnz       x25, #0x4bfd40
004bfd34  adrp       x25, #0x79f000 -> 0079f138
004bfd38  add        x25, x25, #0x138
004bfd3c  str        x25, [x24]
004bfd40  adrp       x8, #0x7ab000 -> 007ab958
004bfd44  ldr        x8, [x8, #0x958]
004bfd48  adrp       x1, #0xc4000 -> 000c43fe [343735335f4131004c3200476c4d6553 | 4753_A1]
004bfd4c  add        x1, x1, #0x3fe
004bfd50  mov        w2, #8
004bfd54  ldr        w26, [x8]
004bfd58  mov        x0, x23
004bfd5c  bl         #0x75cfe0
004bfd60  cbnz       w0, #0x4bfd70
004bfd64  add        w8, w26, #1
004bfd68  cmp        w21, w8, uxtb
004bfd6c  b.lo       #0x4bff58
004bfd70  adrp       x24, #0x7ab000 -> 007ab998
004bfd74  ldr        x24, [x24, #0x998]
004bfd78  ldr        x25, [x24]
004bfd7c  cbnz       x25, #0x4bfd8c
004bfd80  adrp       x25, #0x79f000 -> 0079f168
004bfd84  add        x25, x25, #0x168
004bfd88  str        x25, [x24]
004bfd8c  adrp       x8, #0x7ab000 -> 007ab960
004bfd90  ldr        x8, [x8, #0x960]
004bfd94  adrp       x1, #0x81000 -> 000811ea [343735335f46460034373533315f4131 | 4753_FF]
004bfd98  add        x1, x1, #0x1ea
004bfd9c  mov        w2, #8
004bfda0  ldr        w26, [x8]
004bfda4  mov        x0, x23
004bfda8  bl         #0x75cfe0
004bfdac  cbnz       w0, #0x4bfdbc
004bfdb0  add        w8, w26, #1
004bfdb4  cmp        w21, w8, uxtb
004bfdb8  b.lo       #0x4bfe54
004bfdbc  adrp       x24, #0x7ab000 -> 007ab9a0
004bfdc0  ldr        x24, [x24, #0x9a0]
004bfdc4  ldr        x25, [x24]
004bfdc8  cbnz       x25, #0x4bfdd8
004bfdcc  adrp       x25, #0x79f000 -> 0079f1b0
004bfdd0  add        x25, x25, #0x1b0
004bfdd4  str        x25, [x24]
004bfdd8  adrp       x8, #0x7ab000 -> 007ab968
004bfddc  ldr        x8, [x8, #0x968]
004bfde0  adrp       x1, #0x81000 -> 000811f2 [34373533315f4131006d616b652d6361 | 47531_A1]
004bfde4  add        x1, x1, #0x1f2
004bfde8  mov        w2, #9
004bfdec  ldr        w26, [x8]
004bfdf0  mov        x0, x23
004bfdf4  bl         #0x75cfe0
004bfdf8  cbnz       w0, #0x4bfe08
004bfdfc  add        w8, w26, #1
004bfe00  cmp        w21, w8, uxtb
004bfe04  b.lo       #0x4bff58
004bfe08  adrp       x24, #0x7ab000 -> 007ab9a8
004bfe0c  ldr        x24, [x24, #0x9a8]
004bfe10  ldr        x25, [x24]
004bfe14  cbnz       x25, #0x4bfe24
004bfe18  adrp       x25, #0x79f000 -> 0079f1e0
004bfe1c  add        x25, x25, #0x1e0
004bfe20  str        x25, [x24]
004bfe24  adrp       x8, #0x7ab000 -> 007ab970
004bfe28  ldr        x8, [x8, #0x970]
004bfe2c  adrp       x1, #0xa4000 -> 000a4cbb [34373533315f46460053764d67723a3a | 47531_FF]
004bfe30  add        x1, x1, #0xcbb
004bfe34  mov        w2, #9
004bfe38  ldr        w26, [x8]
004bfe3c  mov        x0, x23
004bfe40  bl         #0x75cfe0
004bfe44  cbnz       w0, #0x4bfe74
004bfe48  add        w8, w26, #1
004bfe4c  cmp        w21, w8, uxtb
004bfe50  b.hs       #0x4bfe74
004bfe54  cmp        w26, w21
004bfe58  b.hi       #0x4bff60
004bfe5c  mov        w8, #0xfff8
004bfe60  adrp       x10, #0x156000 -> 00156914 [00000000000000010000000000008000 | ]
004bfe64  movk       w8, #5, lsl #16
004bfe68  mov        w9, #4
004bfe6c  add        x10, x10, #0x914
004bfe70  b          #0x4bffb4
004bfe74  adrp       x24, #0x7ab000 -> 007ab9b0
004bfe78  ldr        x24, [x24, #0x9b0]
004bfe7c  ldr        x25, [x24]
004bfe80  cbnz       x25, #0x4bfe90
004bfe84  adrp       x25, #0x79f000 -> 0079f228
004bfe88  add        x25, x25, #0x228
004bfe8c  str        x25, [x24]
004bfe90  adrp       x8, #0x7ab000 -> 007ab978
004bfe94  ldr        x8, [x8, #0x978]
004bfe98  adrp       x1, #0x9b000 -> 0009bb35 [343737345f41310054524b5f50524542 | 4774_A1]
004bfe9c  add        x1, x1, #0xb35
004bfea0  mov        w2, #8
004bfea4  ldr        w26, [x8]
004bfea8  mov        x0, x23
004bfeac  bl         #0x75cfe0
004bfeb0  cbnz       w0, #0x4bfec0
004bfeb4  add        w8, w26, #1
004bfeb8  cmp        w21, w8, uxtb
004bfebc  b.lo       #0x4bff58
004bfec0  adrp       x24, #0x7ab000 -> 007ab9b8
004bfec4  ldr        x24, [x24, #0x9b8]
004bfec8  ldr        x25, [x24]
004bfecc  cbnz       x25, #0x4bfedc
004bfed0  adrp       x25, #0x79f000 -> 0079f258
004bfed4  add        x25, x25, #0x258
004bfed8  str        x25, [x24]
004bfedc  adrp       x8, #0x7ab000 -> 007ab980
004bfee0  ldr        x8, [x8, #0x980]
004bfee4  adrp       x1, #0xbb000 -> 000bb7ce [343737335f4132006d616b652d636172 | 4773_A2]
004bfee8  add        x1, x1, #0x7ce
004bfeec  mov        w2, #8
004bfef0  ldr        w26, [x8]
004bfef4  mov        x0, x23
004bfef8  bl         #0x75cfe0
004bfefc  cbnz       w0, #0x4bff0c
004bff00  add        w8, w26, #1
004bff04  cmp        w21, w8, uxtb
004bff08  b.lo       #0x4bff58
004bff0c  adrp       x24, #0x7ab000 -> 007ab9c0
004bff10  ldr        x24, [x24, #0x9c0]
004bff14  ldr        x25, [x24]
004bff18  cbnz       x25, #0x4bff28
004bff1c  adrp       x25, #0x79f000 -> 0079f288
004bff20  add        x25, x25, #0x288
004bff24  str        x25, [x24]
004bff28  adrp       x8, #0x7ab000 -> 007ab988
004bff2c  ldr        x8, [x8, #0x988]
004bff30  adrp       x1, #0xdb000 -> 000db067 [343737335f413300476c4d6553726441 | 4773_A3]
004bff34  add        x1, x1, #0x67
004bff38  mov        w2, #8
004bff3c  ldr        w26, [x8]
004bff40  mov        x0, x23
004bff44  bl         #0x75cfe0
004bff48  cbnz       w0, #0x4bffc8
004bff4c  add        w8, w26, #1
004bff50  cmp        w21, w8, uxtb
004bff54  b.hs       #0x4bffc8
004bff58  cmp        w26, w21
004bff5c  b.ls       #0x4bffa0
004bff60  mov        w8, #0x18
004bff64  umull      x9, w21, w8
004bff68  ldr        w9, [x25, x9]
004bff6c  mov        w0, #1
004bff70  str        w9, [x22]
004bff74  ldr        x9, [x24]
004bff78  nop        
004bff7c  umaddl     x9, w21, w8, x9
004bff80  ldr        x9, [x9, #8]
004bff84  str        x9, [x20]
004bff88  ldr        x9, [x24]
004bff8c  nop        
004bff90  umaddl     x8, w21, w8, x9
004bff94  ldr        w8, [x8, #0x10]
004bff98  str        w8, [x19]
004bff9c  b          #0x4bffd8
004bffa0  mov        w8, #0xfff8
004bffa4  adrp       x10, #0x156000 -> 00156918 [0000000100000000000080000005855c | ]
004bffa8  movk       w8, #5, lsl #16
004bffac  mov        w9, #4
004bffb0  add        x10, x10, #0x918
004bffb4  str        w8, [x22]
004bffb8  str        w9, [x19]
004bffbc  str        x10, [x20]
004bffc0  mov        w0, #1
004bffc4  b          #0x4bffd8
004bffc8  mov        w0, wzr
004bffcc  str        wzr, [x22]
004bffd0  str        xzr, [x20]
004bffd4  str        wzr, [x19]
004bffd8  ldp        x29, x30, [sp, #0x40]
004bffdc  ldp        x20, x19, [sp, #0x30]
004bffe0  ldp        x22, x21, [sp, #0x20]
004bffe4  ldp        x24, x23, [sp, #0x10]
004bffe8  ldp        x26, x25, [sp], #0x50
004bffec  ret        
004bfff0  stp        x22, x21, [sp, #-0x30]!
004bfff4  stp        x20, x19, [sp, #0x10]
; === resolver-B (type3) @ 004c00c0 ===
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
004c0118  adrp       x1, #0x81000 -> 000811e2 [343737355f423000343735335f464600 | 4775_B0]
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
004c0160  adrp       x8, #0x1ab000 -> 001abfc4 [00000000000000030000000147d00000 | ]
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
004c0190  adrp       x1, #0x85000 -> 00085870 [343737355f4646006d616b652d636172 | 4775_FF]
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
004c0218  adrp       x10, #0x1ab000 -> 001abfa0 [00000000000000000000000100000000 | ]
004c021c  movk       w8, #5, lsl #16
004c0220  mov        w9, #0xc
004c0224  add        x10, x10, #0xfa0
004c0228  str        w8, [x21]
004c022c  str        w9, [x20]
004c0230  str        x10, [x19]
004c0234  tbz        w23, #0, #0x4c0250
004c0238  adrp       x8, #0x1ab000 -> 001abfac [00000000000000030000000000000000 | ]
004c023c  add        x8, x8, #0xfac
004c0240  b          #0x4c0258
004c0244  adrp       x8, #0x1ab000 -> 001abfa0 [00000000000000000000000100000000 | ]
004c0248  add        x8, x8, #0xfa0
004c024c  b          #0x4c0258
004c0250  adrp       x8, #0x1ab000 -> 001abfb8 [00000000000000000000000000000000 | ]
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
004c02dc  adrp       x2, #0x6f000 -> 0006f6c4 [676c6c5f7379736576745f7270635f68 | gll_sysevt_rpc_heartbeat(%lu, %l]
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
004c0314  adrp       x9, #0xe3000 -> 000e36c0 [fca9f1d24d62503f0000000000308f40 | ]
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
