00367d40  fadd     d1, d13, d1
00367d44  mov      x8, #0x404e000000000000
00367d48  fdiv     d10, d1, d0
00367d4c  fmul     d1, d9, d2
00367d50  fmov     d0, x8
00367d54  fsub     d1, d1, d10
00367d58  mov      x8, #0x4054000000000000
00367d5c  fmul     d0, d1, d0
00367d60  fmov     d1, x8
00367d64  fcmp     d0, d1
00367d68  fmul     d9, d10, d2
00367d6c  str      d10, [x20]
00367d70  b.gt     #0x367da4
00367d74  adrp     x8, #0xe3000
00367d78  ldr      d8, [x8, #0x810]
00367d7c  mov      x8, #-0x3fac000000000000
00367d80  fmov     d1, x8
00367d84  fcmp     d0, d1
00367d88  b.lt     #0x367da4
00367d8c  mov      x8, #0x4054000000000000
00367d90  fmov     d1, x8
00367d94  fcmp     d0, d1
00367d98  b.hi     #0x367da4
00367d9c  bl       #0x2fabb0
00367da0  mov      v8.16b, v0.16b
00367da4  adrp     x8, #0xe3000
00367da8  fmul     d0, d10, d8
00367dac  ldr      d3, [x8, #0x320]
00367db0  fadd     d1, d8, d11
00367db4  fadd     d0, d9, d0
00367db8  adrp     x8, #0xe2000
00367dbc  fdiv     d0, d0, d1
00367dc0  ldr      d1, [x8, #0xbc0]
00367dc4  fmov     d2, xzr
00367dc8  fcmp     d0, d3
00367dcc  fcsel    d0, d2, d0, mi
00367dd0  fmul     d1, d0, d1
00367dd4  str      d0, [x20]
00367dd8  fmul     d0, d0, d1
00367ddc  str      d0, [x19]
00367de0  ldp      x29, x30, [sp, #0x50]
00367de4  ldp      x20, x19, [sp, #0x40]
00367de8  ldp      d9, d8, [sp, #0x30]
00367dec  ldp      d11, d10, [sp, #0x20]
00367df0  ldp      d13, d12, [sp, #0x10]
00367df4  ldr      d14, [sp], #0x60
00367df8  ret      
00367dfc  stp      d15, d14, [sp, #-0xa0]!
00367e00  stp      d13, d12, [sp, #0x10]
00367e04  stp      d11, d10, [sp, #0x20]
00367e08  stp      d9, d8, [sp, #0x30]
00367e0c  stp      x28, x27, [sp, #0x40]
00367e10  stp      x26, x25, [sp, #0x50]
00367e14  stp      x24, x23, [sp, #0x60]
00367e18  stp      x22, x21, [sp, #0x70]
00367e1c  stp      x20, x19, [sp, #0x80]
00367e20  stp      x29, x30, [sp, #0x90]
00367e24  add      x29, sp, #0x90
00367e28  sub      sp, sp, #3, lsl #12
00367e2c  sub      sp, sp, #0x1c0
00367e30  str      q2, [sp, #0x10]
00367e34  mrs      x23, tpidr_el0
00367e38  ldr      x8, [x23, #0x28]
00367e3c  mov      x22, x0
00367e40  mov      x20, x1
00367e44  mov      x21, x2
00367e48  str      x8, [sp, #0x20]
00367e4c  ldr      x0, [x0, #0xa8]
00367e50  add      x2, sp, #0x28
00367e54  mov      x19, x3
00367e58  mov      v8.16b, v1.16b
00367e5c  ldr      w1, [x0, #0x9b8]
00367e60  mov      v13.16b, v0.16b
00367e64  add      x24, sp, #0x110
00367e68  bl       #0x3389a4
00367e6c  mov      x0, x22
00367e70  mov      v0.16b, v13.16b
00367e74  mov      v1.16b, v8.16b
00367e78  bl       #0x3676f8
00367e7c  add      x0, sp, #1, lsl #12
00367e80  add      x0, x0, #0x2c8
00367e84  mov      w2, #0x1ee0
00367e88  add      x22, sp, #1, lsl #12
00367e8c  mov      w1, wzr
00367e90  mov      v10.16b, v0.16b
00367e94  add      x22, x22, #0x2c8
00367e98  bl       #0x75d050
00367e9c  add      x0, sp, #0x500
00367ea0  mov      w2, #0xdc8
00367ea4  mov      w1, wzr
00367ea8  bl       #0x75d050
00367eac  ldrh     w8, [sp, #0x2a]
00367eb0  ldr      q16, [sp, #0x10]
00367eb4  sub      w8, w8, #1
00367eb8  cmp      w8, #0xb
00367ebc  b.hi     #0x368e04
00367ec0  adrp     x9, #0xea000
00367ec4  add      x9, x9, #0xb42
00367ec8  adr      x10, #0x367ed8
00367ecc  ldrh     w11, [x9, x8, lsl #1]
00367ed0  add      x10, x10, x11, lsl #2
00367ed4  br       x10
00367ed8  mov      x11, #-0x3fa7000000000000
00367edc  fmov     d1, x11
00367ee0  fmov     d0, #1.00000000
00367ee4  adrp     x9, #0xed000
00367ee8  add      x10, sp, #1, lsl #12
00367eec  fdiv     d1, d16, d1
00367ef0  mov      x8, xzr
00367ef4  add      x9, x9, #0xae8
00367ef8  add      x10, x10, #0x2c8
00367efc  fadd     d0, d1, d0
00367f00  mov      x11, #0x4059000000000000
00367f04  mov      x12, xzr
00367f08  add      x13, x9, x12
00367f0c  ldr      d2, [x13, #0x1ee0]
00367f10  ldr      d1, [x13]
00367f14  fmov     d3, x11
00367f18  fmul     d2, d2, d16
00367f1c  fmul     d1, d0, d1
00367f20  fdiv     d2, d2, d3
00367f24  fadd     d1, d1, d2
00367f28  str      d1, [x10, x12]
00367f2c  add      x12, x12, #8
00367f30  cmp      x12, #0x68
00367f34  b.ne     #0x367f08
00367f38  add      x8, x8, #1
00367f3c  add      x9, x9, #0x68
00367f40  cmp      x8, #0x4c
00367f44  add      x10, x10, #0x68
00367f48  b.ne     #0x367f04
00367f4c  adrp     x9, #0xf1000
00367f50  mov      x10, #0x4059000000000000
00367f54  mov      x8, xzr
00367f58  dup      v1.2d, v0.d[0]
00367f5c  dup      v2.2d, v16.d[0]
00367f60  add      x9, x9, #0x8a8
00367f64  dup      v3.2d, x10
00367f68  add      x11, sp, #0x500
00367f6c  add      x12, x9, x8
00367f70  ldr      d4, [x12, #0xe08]
00367f74  add      x14, x12, #0xdc8
00367f78  fmov     d5, x10
00367f7c  ldr      q6, [x14]
00367f80  fmul     d4, d4, d16
00367f84  fdiv     d4, d4, d5
00367f88  ldp      q7, q5, [x12]
00367f8c  fmul     v6.2d, v2.2d, v6.2d
00367f90  fdiv     v6.2d, v6.2d, v3.2d
00367f94  add      x13, x11, x8
00367f98  fmul     v7.2d, v1.2d, v7.2d
00367f9c  fadd     v6.2d, v7.2d, v6.2d
00367fa0  add      x14, x12, #0xdd8
00367fa4  str      q6, [x13]
00367fa8  ldr      q6, [x14]
00367fac  ldr      d7, [x12, #0x40]
00367fb0  fmul     v5.2d, v1.2d, v5.2d
00367fb4  add      x14, x12, #0xde8
00367fb8  fmul     v6.2d, v2.2d, v6.2d
00367fbc  fdiv     v6.2d, v6.2d, v3.2d
00367fc0  fadd     v5.2d, v5.2d, v6.2d
00367fc4  str      q5, [x13, #0x10]
00367fc8  fmul     d7, d0, d7
00367fcc  ldr      q6, [x14]
00367fd0  fadd     d4, d7, d4
00367fd4  ldp      q5, q7, [x12, #0x20]
00367fd8  add      x12, x12, #0xdf8
00367fdc  fmul     v6.2d, v2.2d, v6.2d
00367fe0  fdiv     v6.2d, v6.2d, v3.2d
00367fe4  fmul     v5.2d, v1.2d, v5.2d
00367fe8  fadd     v5.2d, v5.2d, v6.2d
00367fec  str      q5, [x13, #0x20]
00367ff0  ldr      q5, [x12]
00367ff4  add      x8, x8, #0x48
00367ff8  fmul     v6.2d, v1.2d, v7.2d
00367ffc  cmp      x8, #0xdc8
00368000  fmul     v5.2d, v2.2d, v5.2d
00368004  fdiv     v5.2d, v5.2d, v3.2d
00368008  fadd     v5.2d, v6.2d, v5.2d
0036800c  str      q5, [x13, #0x30]
00368010  str      d4, [x13, #0x40]
00368014  b.ne     #0x367f6c
00368018  b        #0x368e04
0036801c  mov      x11, #-0x3fa7000000000000
00368020  fmov     d1, x11
00368024  fmov     d0, #1.00000000
00368028  adrp     x9, #0x12b000
0036802c  add      x10, sp, #1, lsl #12
00368030  fdiv     d1, d16, d1
00368034  mov      x8, xzr
00368038  add      x9, x9, #0x158
0036803c  add      x10, x10, #0x2c8
00368040  fadd     d0, d1, d0
00368044  mov      x11, #0x4059000000000000
00368048  mov      x12, xzr
0036804c  add      x13, x9, x12
00368050  ldr      d2, [x13, #0x1ee0]
00368054  ldr      d1, [x13]
00368058  fmov     d3, x11
0036805c  fmul     d2, d2, d16
00368060  fmul     d1, d0, d1
00368064  fdiv     d2, d2, d3
00368068  fadd     d1, d1, d2
0036806c  str      d1, [x10, x12]
00368070  add      x12, x12, #8
00368074  cmp      x12, #0x68
00368078  b.ne     #0x36804c
0036807c  add      x8, x8, #1
00368080  add      x9, x9, #0x68
00368084  cmp      x8, #0x4c
00368088  add      x10, x10, #0x68
0036808c  b.ne     #0x368048
00368090  adrp     x9, #0x12e000
00368094  mov      x10, #0x4059000000000000
00368098  mov      x8, xzr
0036809c  dup      v1.2d, v0.d[0]
003680a0  dup      v2.2d, v16.d[0]
003680a4  add      x9, x9, #0xf18
003680a8  dup      v3.2d, x10
003680ac  add      x11, sp, #0x500
003680b0  add      x12, x9, x8
003680b4  ldr      d4, [x12, #0xe08]
003680b8  add      x14, x12, #0xdc8
003680bc  fmov     d5, x10
003680c0  ldr      q6, [x14]
003680c4  fmul     d4, d4, d16
003680c8  fdiv     d4, d4, d5
003680cc  ldp      q7, q5, [x12]
003680d0  fmul     v6.2d, v2.2d, v6.2d
003680d4  fdiv     v6.2d, v6.2d, v3.2d
003680d8  add      x13, x11, x8
003680dc  fmul     v7.2d, v1.2d, v7.2d
003680e0  fadd     v6.2d, v7.2d, v6.2d
003680e4  add      x14, x12, #0xdd8
003680e8  str      q6, [x13]
003680ec  ldr      q6, [x14]
003680f0  ldr      d7, [x12, #0x40]
003680f4  fmul     v5.2d, v1.2d, v5.2d
003680f8  add      x14, x12, #0xde8
003680fc  fmul     v6.2d, v2.2d, v6.2d
00368100  fdiv     v6.2d, v6.2d, v3.2d
00368104  fadd     v5.2d, v5.2d, v6.2d
00368108  str      q5, [x13, #0x10]
0036810c  fmul     d7, d0, d7
00368110  ldr      q6, [x14]
00368114  fadd     d4, d7, d4
00368118  ldp      q5, q7, [x12, #0x20]
0036811c  add      x12, x12, #0xdf8
00368120  fmul     v6.2d, v2.2d, v6.2d
00368124  fdiv     v6.2d, v6.2d, v3.2d
00368128  fmul     v5.2d, v1.2d, v5.2d
0036812c  fadd     v5.2d, v5.2d, v6.2d
00368130  str      q5, [x13, #0x20]
00368134  ldr      q5, [x12]
00368138  add      x8, x8, #0x48
0036813c  fmul     v6.2d, v1.2d, v7.2d
00368140  cmp      x8, #0xdc8
00368144  fmul     v5.2d, v2.2d, v5.2d
00368148  fdiv     v5.2d, v5.2d, v3.2d
0036814c  fadd     v5.2d, v6.2d, v5.2d
00368150  str      q5, [x13, #0x30]
00368154  str      d4, [x13, #0x40]
00368158  b.ne     #0x3680b0
0036815c  b        #0x368e04
00368160  mov      x11, #-0x3fa7000000000000
00368164  fmov     d1, x11
00368168  fmov     d0, #1.00000000
0036816c  adrp     x9, #0x104000
00368170  add      x10, sp, #1, lsl #12
00368174  fdiv     d1, d16, d1
00368178  mov      x8, xzr
0036817c  add      x9, x9, #0x28
00368180  add      x10, x10, #0x2c8
00368184  fadd     d0, d1, d0
00368188  mov      x11, #0x4059000000000000
0036818c  mov      x12, xzr
00368190  add      x13, x9, x12
00368194  ldr      d2, [x13, #0x1ee0]
00368198  ldr      d1, [x13]
0036819c  fmov     d3, x11
003681a0  fmul     d2, d2, d16
003681a4  fmul     d1, d0, d1
003681a8  fdiv     d2, d2, d3
003681ac  fadd     d1, d1, d2
003681b0  str      d1, [x10, x12]
003681b4  add      x12, x12, #8
003681b8  cmp      x12, #0x68
003681bc  b.ne     #0x368190
003681c0  add      x8, x8, #1
003681c4  add      x9, x9, #0x68
003681c8  cmp      x8, #0x4c
003681cc  add      x10, x10, #0x68
003681d0  b.ne     #0x36818c
003681d4  adrp     x9, #0x107000
003681d8  mov      x10, #0x4059000000000000
003681dc  mov      x8, xzr
003681e0  dup      v1.2d, v0.d[0]
003681e4  dup      v2.2d, v16.d[0]
003681e8  add      x9, x9, #0xde8
003681ec  dup      v3.2d, x10
003681f0  add      x11, sp, #0x500
003681f4  add      x12, x9, x8
003681f8  ldr      d4, [x12, #0xe08]
003681fc  add      x14, x12, #0xdc8
00368200  fmov     d5, x10
00368204  ldr      q6, [x14]
00368208  fmul     d4, d4, d16
0036820c  fdiv     d4, d4, d5
00368210  ldp      q7, q5, [x12]
00368214  fmul     v6.2d, v2.2d, v6.2d
00368218  fdiv     v6.2d, v6.2d, v3.2d
0036821c  add      x13, x11, x8
00368220  fmul     v7.2d, v1.2d, v7.2d
00368224  fadd     v6.2d, v7.2d, v6.2d
00368228  add      x14, x12, #0xdd8
0036822c  str      q6, [x13]
00368230  ldr      q6, [x14]
00368234  ldr      d7, [x12, #0x40]
00368238  fmul     v5.2d, v1.2d, v5.2d
0036823c  add      x14, x12, #0xde8
00368240  fmul     v6.2d, v2.2d, v6.2d
00368244  fdiv     v6.2d, v6.2d, v3.2d
00368248  fadd     v5.2d, v5.2d, v6.2d
0036824c  str      q5, [x13, #0x10]
00368250  fmul     d7, d0, d7
00368254  ldr      q6, [x14]
00368258  fadd     d4, d7, d4
0036825c  ldp      q5, q7, [x12, #0x20]
00368260  add      x12, x12, #0xdf8
00368264  fmul     v6.2d, v2.2d, v6.2d
00368268  fdiv     v6.2d, v6.2d, v3.2d
0036826c  fmul     v5.2d, v1.2d, v5.2d
00368270  fadd     v5.2d, v5.2d, v6.2d
00368274  str      q5, [x13, #0x20]
00368278  ldr      q5, [x12]
0036827c  add      x8, x8, #0x48
00368280  fmul     v6.2d, v1.2d, v7.2d
00368284  cmp      x8, #0xdc8
00368288  fmul     v5.2d, v2.2d, v5.2d
0036828c  fdiv     v5.2d, v5.2d, v3.2d
00368290  fadd     v5.2d, v6.2d, v5.2d
00368294  str      q5, [x13, #0x30]
00368298  str      d4, [x13, #0x40]
0036829c  b.ne     #0x3681f4
003682a0  b        #0x368e04
003682a4  mov      x11, #-0x3fa7000000000000
003682a8  fmov     d1, x11
003682ac  fmov     d0, #1.00000000
003682b0  adrp     x9, #0x11f000
003682b4  add      x10, sp, #1, lsl #12
003682b8  fdiv     d1, d16, d1
003682bc  mov      x8, xzr
003682c0  add      x9, x9, #0xeb8
003682c4  add      x10, x10, #0x2c8
003682c8  fadd     d0, d1, d0
003682cc  mov      x11, #0x4059000000000000
003682d0  mov      x12, xzr
003682d4  add      x13, x9, x12
003682d8  ldr      d2, [x13, #0x1ee0]
003682dc  ldr      d1, [x13]
003682e0  fmov     d3, x11
003682e4  fmul     d2, d2, d16
003682e8  fmul     d1, d0, d1
003682ec  fdiv     d2, d2, d3
003682f0  fadd     d1, d1, d2
003682f4  str      d1, [x10, x12]
003682f8  add      x12, x12, #8
003682fc  cmp      x12, #0x68
00368300  b.ne     #0x3682d4
00368304  add      x8, x8, #1
00368308  add      x9, x9, #0x68
0036830c  cmp      x8, #0x4c
00368310  add      x10, x10, #0x68
00368314  b.ne     #0x3682d0
00368318  adrp     x9, #0x123000
0036831c  mov      x10, #0x4059000000000000
00368320  mov      x8, xzr
00368324  dup      v1.2d, v0.d[0]
00368328  dup      v2.2d, v16.d[0]
0036832c  add      x9, x9, #0xc78
00368330  dup      v3.2d, x10
00368334  add      x11, sp, #0x500
00368338  add      x12, x9, x8
0036833c  ldr      d4, [x12, #0xe08]
00368340  add      x14, x12, #0xdc8
00368344  fmov     d5, x10
00368348  ldr      q6, [x14]
0036834c  fmul     d4, d4, d16
00368350  fdiv     d4, d4, d5
00368354  ldp      q7, q5, [x12]
00368358  fmul     v6.2d, v2.2d, v6.2d
0036835c  fdiv     v6.2d, v6.2d, v3.2d
00368360  add      x13, x11, x8
00368364  fmul     v7.2d, v1.2d, v7.2d
00368368  fadd     v6.2d, v7.2d, v6.2d
0036836c  add      x14, x12, #0xdd8
00368370  str      q6, [x13]
00368374  ldr      q6, [x14]
00368378  ldr      d7, [x12, #0x40]
0036837c  fmul     v5.2d, v1.2d, v5.2d
00368380  add      x14, x12, #0xde8
00368384  fmul     v6.2d, v2.2d, v6.2d
00368388  fdiv     v6.2d, v6.2d, v3.2d
0036838c  fadd     v5.2d, v5.2d, v6.2d
00368390  str      q5, [x13, #0x10]
00368394  fmul     d7, d0, d7
00368398  ldr      q6, [x14]
0036839c  fadd     d4, d7, d4
003683a0  ldp      q5, q7, [x12, #0x20]
003683a4  add      x12, x12, #0xdf8
003683a8  fmul     v6.2d, v2.2d, v6.2d
003683ac  fdiv     v6.2d, v6.2d, v3.2d
003683b0  fmul     v5.2d, v1.2d, v5.2d
003683b4  fadd     v5.2d, v5.2d, v6.2d
003683b8  str      q5, [x13, #0x20]
003683bc  ldr      q5, [x12]
003683c0  add      x8, x8, #0x48
003683c4  fmul     v6.2d, v1.2d, v7.2d
003683c8  cmp      x8, #0xdc8
003683cc  fmul     v5.2d, v2.2d, v5.2d
003683d0  fdiv     v5.2d, v5.2d, v3.2d
003683d4  fadd     v5.2d, v6.2d, v5.2d
003683d8  str      q5, [x13, #0x30]
003683dc  str      d4, [x13, #0x40]
003683e0  b.ne     #0x368338
003683e4  b        #0x368e04
003683e8  mov      x11, #-0x3fa7000000000000
003683ec  fmov     d1, x11
003683f0  fmov     d0, #1.00000000
003683f4  adrp     x9, #0xf8000
003683f8  add      x10, sp, #1, lsl #12
003683fc  fdiv     d1, d16, d1
00368400  mov      x8, xzr
00368404  add      x9, x9, #0xd88
00368408  add      x10, x10, #0x2c8
0036840c  fadd     d0, d1, d0
00368410  mov      x11, #0x4059000000000000
00368414  mov      x12, xzr
00368418  add      x13, x9, x12
0036841c  ldr      d2, [x13, #0x1ee0]
00368420  ldr      d1, [x13]
00368424  fmov     d3, x11
00368428  fmul     d2, d2, d16
0036842c  fmul     d1, d0, d1
00368430  fdiv     d2, d2, d3
00368434  fadd     d1, d1, d2
00368438  str      d1, [x10, x12]
0036843c  add      x12, x12, #8
00368440  cmp      x12, #0x68
00368444  b.ne     #0x368418
00368448  add      x8, x8, #1
0036844c  add      x9, x9, #0x68
00368450  cmp      x8, #0x4c
00368454  add      x10, x10, #0x68
00368458  b.ne     #0x368414
0036845c  adrp     x9, #0xfc000
00368460  mov      x10, #0x4059000000000000
00368464  mov      x8, xzr
00368468  dup      v1.2d, v0.d[0]
0036846c  dup      v2.2d, v16.d[0]
00368470  add      x9, x9, #0xb48
00368474  dup      v3.2d, x10
00368478  add      x11, sp, #0x500
0036847c  add      x12, x9, x8
00368480  ldr      d4, [x12, #0xe08]
00368484  add      x14, x12, #0xdc8
00368488  fmov     d5, x10
0036848c  ldr      q6, [x14]
00368490  fmul     d4, d4, d16
00368494  fdiv     d4, d4, d5
00368498  ldp      q7, q5, [x12]
0036849c  fmul     v6.2d, v2.2d, v6.2d
003684a0  fdiv     v6.2d, v6.2d, v3.2d
003684a4  add      x13, x11, x8
003684a8  fmul     v7.2d, v1.2d, v7.2d
003684ac  fadd     v6.2d, v7.2d, v6.2d
003684b0  add      x14, x12, #0xdd8
003684b4  str      q6, [x13]
003684b8  ldr      q6, [x14]
003684bc  ldr      d7, [x12, #0x40]
003684c0  fmul     v5.2d, v1.2d, v5.2d
003684c4  add      x14, x12, #0xde8
003684c8  fmul     v6.2d, v2.2d, v6.2d
003684cc  fdiv     v6.2d, v6.2d, v3.2d
003684d0  fadd     v5.2d, v5.2d, v6.2d
003684d4  str      q5, [x13, #0x10]
003684d8  fmul     d7, d0, d7
003684dc  ldr      q6, [x14]
003684e0  fadd     d4, d7, d4
003684e4  ldp      q5, q7, [x12, #0x20]
003684e8  add      x12, x12, #0xdf8
003684ec  fmul     v6.2d, v2.2d, v6.2d
003684f0  fdiv     v6.2d, v6.2d, v3.2d
003684f4  fmul     v5.2d, v1.2d, v5.2d
003684f8  fadd     v5.2d, v5.2d, v6.2d
003684fc  str      q5, [x13, #0x20]
00368500  ldr      q5, [x12]
00368504  add      x8, x8, #0x48
00368508  fmul     v6.2d, v1.2d, v7.2d
0036850c  cmp      x8, #0xdc8
00368510  fmul     v5.2d, v2.2d, v5.2d
00368514  fdiv     v5.2d, v5.2d, v3.2d
00368518  fadd     v5.2d, v6.2d, v5.2d
0036851c  str      q5, [x13, #0x30]
00368520  str      d4, [x13, #0x40]
00368524  b.ne     #0x36847c
00368528  b        #0x368e04
0036852c  mov      x11, #-0x3fa7000000000000
00368530  fmov     d1, x11
00368534  fmov     d0, #1.00000000
00368538  adrp     x9, #0xfe000
0036853c  add      x10, sp, #1, lsl #12
00368540  fdiv     d1, d16, d1
00368544  mov      x8, xzr
00368548  add      x9, x9, #0x6d8
0036854c  add      x10, x10, #0x2c8
00368550  fadd     d0, d1, d0
00368554  mov      x11, #0x4059000000000000
00368558  mov      x12, xzr
0036855c  add      x13, x9, x12
00368560  ldr      d2, [x13, #0x1ee0]
00368564  ldr      d1, [x13]
00368568  fmov     d3, x11
0036856c  fmul     d2, d2, d16
00368570  fmul     d1, d0, d1
00368574  fdiv     d2, d2, d3
00368578  fadd     d1, d1, d2
0036857c  str      d1, [x10, x12]
00368580  add      x12, x12, #8
00368584  cmp      x12, #0x68
00368588  b.ne     #0x36855c
0036858c  add      x8, x8, #1
00368590  add      x9, x9, #0x68
00368594  cmp      x8, #0x4c
00368598  add      x10, x10, #0x68
0036859c  b.ne     #0x368558
003685a0  adrp     x9, #0x102000
003685a4  mov      x10, #0x4059000000000000
003685a8  mov      x8, xzr
003685ac  dup      v1.2d, v0.d[0]
003685b0  dup      v2.2d, v16.d[0]
003685b4  add      x9, x9, #0x498
003685b8  dup      v3.2d, x10
003685bc  add      x11, sp, #0x500
003685c0  add      x12, x9, x8
003685c4  ldr      d4, [x12, #0xe08]
003685c8  add      x14, x12, #0xdc8
003685cc  fmov     d5, x10
003685d0  ldr      q6, [x14]
003685d4  fmul     d4, d4, d16
003685d8  fdiv     d4, d4, d5
003685dc  ldp      q7, q5, [x12]
003685e0  fmul     v6.2d, v2.2d, v6.2d
003685e4  fdiv     v6.2d, v6.2d, v3.2d
003685e8  add      x13, x11, x8
003685ec  fmul     v7.2d, v1.2d, v7.2d
003685f0  fadd     v6.2d, v7.2d, v6.2d
003685f4  add      x14, x12, #0xdd8
003685f8  str      q6, [x13]
003685fc  ldr      q6, [x14]
00368600  ldr      d7, [x12, #0x40]
00368604  fmul     v5.2d, v1.2d, v5.2d
00368608  add      x14, x12, #0xde8
0036860c  fmul     v6.2d, v2.2d, v6.2d
00368610  fdiv     v6.2d, v6.2d, v3.2d
00368614  fadd     v5.2d, v5.2d, v6.2d
00368618  str      q5, [x13, #0x10]
0036861c  fmul     d7, d0, d7
00368620  ldr      q6, [x14]
00368624  fadd     d4, d7, d4
00368628  ldp      q5, q7, [x12, #0x20]
0036862c  add      x12, x12, #0xdf8
00368630  fmul     v6.2d, v2.2d, v6.2d
00368634  fdiv     v6.2d, v6.2d, v3.2d
00368638  fmul     v5.2d, v1.2d, v5.2d
0036863c  fadd     v5.2d, v5.2d, v6.2d
00368640  str      q5, [x13, #0x20]
00368644  ldr      q5, [x12]
00368648  add      x8, x8, #0x48
0036864c  fmul     v6.2d, v1.2d, v7.2d
00368650  cmp      x8, #0xdc8
00368654  fmul     v5.2d, v2.2d, v5.2d
00368658  fdiv     v5.2d, v5.2d, v3.2d
0036865c  fadd     v5.2d, v6.2d, v5.2d
00368660  str      q5, [x13, #0x30]
00368664  str      d4, [x13, #0x40]
00368668  b.ne     #0x3685c0
0036866c  b        #0x368e04
00368670  mov      x11, #-0x3fa7000000000000
00368674  fmov     d1, x11
00368678  fmov     d0, #1.00000000
0036867c  adrp     x9, #0xf3000
00368680  add      x10, sp, #1, lsl #12
00368684  fdiv     d1, d16, d1
00368688  mov      x8, xzr
0036868c  add      x9, x9, #0x438
00368690  add      x10, x10, #0x2c8
00368694  fadd     d0, d1, d0
00368698  mov      x11, #0x4059000000000000
0036869c  mov      x12, xzr
003686a0  add      x13, x9, x12
003686a4  ldr      d2, [x13, #0x1ee0]
003686a8  ldr      d1, [x13]
003686ac  fmov     d3, x11
003686b0  fmul     d2, d2, d16
003686b4  fmul     d1, d0, d1
003686b8  fdiv     d2, d2, d3
003686bc  fadd     d1, d1, d2
003686c0  str      d1, [x10, x12]
003686c4  add      x12, x12, #8
003686c8  cmp      x12, #0x68
003686cc  b.ne     #0x3686a0
003686d0  add      x8, x8, #1
003686d4  add      x9, x9, #0x68
003686d8  cmp      x8, #0x4c
003686dc  add      x10, x10, #0x68
003686e0  b.ne     #0x36869c
003686e4  adrp     x9, #0xf7000
003686e8  mov      x10, #0x4059000000000000
003686ec  mov      x8, xzr
003686f0  dup      v1.2d, v0.d[0]
003686f4  dup      v2.2d, v16.d[0]
003686f8  add      x9, x9, #0x1f8
003686fc  dup      v3.2d, x10
00368700  add      x11, sp, #0x500
00368704  add      x12, x9, x8
00368708  ldr      d4, [x12, #0xe08]
0036870c  add      x14, x12, #0xdc8
00368710  fmov     d5, x10
00368714  ldr      q6, [x14]
00368718  fmul     d4, d4, d16
0036871c  fdiv     d4, d4, d5
00368720  ldp      q7, q5, [x12]
00368724  fmul     v6.2d, v2.2d, v6.2d
00368728  fdiv     v6.2d, v6.2d, v3.2d
0036872c  add      x13, x11, x8
00368730  fmul     v7.2d, v1.2d, v7.2d
00368734  fadd     v6.2d, v7.2d, v6.2d
00368738  add      x14, x12, #0xdd8
0036873c  str      q6, [x13]
00368740  ldr      q6, [x14]
00368744  ldr      d7, [x12, #0x40]
00368748  fmul     v5.2d, v1.2d, v5.2d
0036874c  add      x14, x12, #0xde8
00368750  fmul     v6.2d, v2.2d, v6.2d
00368754  fdiv     v6.2d, v6.2d, v3.2d
00368758  fadd     v5.2d, v5.2d, v6.2d
0036875c  str      q5, [x13, #0x10]
00368760  fmul     d7, d0, d7
00368764  ldr      q6, [x14]
00368768  fadd     d4, d7, d4
0036876c  ldp      q5, q7, [x12, #0x20]
00368770  add      x12, x12, #0xdf8
00368774  fmul     v6.2d, v2.2d, v6.2d
00368778  fdiv     v6.2d, v6.2d, v3.2d
0036877c  fmul     v5.2d, v1.2d, v5.2d
00368780  fadd     v5.2d, v5.2d, v6.2d
00368784  str      q5, [x13, #0x20]
00368788  ldr      q5, [x12]
0036878c  add      x8, x8, #0x48
00368790  fmul     v6.2d, v1.2d, v7.2d
00368794  cmp      x8, #0xdc8
00368798  fmul     v5.2d, v2.2d, v5.2d
0036879c  fdiv     v5.2d, v5.2d, v3.2d
003687a0  fadd     v5.2d, v6.2d, v5.2d
003687a4  str      q5, [x13, #0x30]
003687a8  str      d4, [x13, #0x40]
003687ac  b.ne     #0x368704
003687b0  b        #0x368e04
003687b4  mov      x11, #-0x3fa7000000000000
003687b8  fmov     d1, x11
003687bc  fmov     d0, #1.00000000
003687c0  adrp     x9, #0x114000
003687c4  add      x10, sp, #1, lsl #12
003687c8  fdiv     d1, d16, d1
003687cc  mov      x8, xzr
003687d0  add      x9, x9, #0xc18
003687d4  add      x10, x10, #0x2c8
003687d8  fadd     d0, d1, d0
003687dc  mov      x11, #0x4059000000000000
003687e0  mov      x12, xzr
003687e4  add      x13, x9, x12
003687e8  ldr      d2, [x13, #0x1ee0]
003687ec  ldr      d1, [x13]
003687f0  fmov     d3, x11
003687f4  fmul     d2, d2, d16
003687f8  fmul     d1, d0, d1
003687fc  fdiv     d2, d2, d3
00368800  fadd     d1, d1, d2
00368804  str      d1, [x10, x12]
00368808  add      x12, x12, #8
0036880c  cmp      x12, #0x68
00368810  b.ne     #0x3687e4
00368814  add      x8, x8, #1
00368818  add      x9, x9, #0x68
0036881c  cmp      x8, #0x4c
00368820  add      x10, x10, #0x68
00368824  b.ne     #0x3687e0
00368828  adrp     x9, #0x118000
0036882c  mov      x10, #0x4059000000000000
00368830  mov      x8, xzr
00368834  dup      v1.2d, v0.d[0]
00368838  dup      v2.2d, v16.d[0]
0036883c  add      x9, x9, #0x9d8
00368840  dup      v3.2d, x10
00368844  add      x11, sp, #0x500
00368848  add      x12, x9, x8
0036884c  ldr      d4, [x12, #0xe08]
00368850  add      x14, x12, #0xdc8
00368854  fmov     d5, x10
00368858  ldr      q6, [x14]
0036885c  fmul     d4, d4, d16
00368860  fdiv     d4, d4, d5
00368864  ldp      q7, q5, [x12]
00368868  fmul     v6.2d, v2.2d, v6.2d
0036886c  fdiv     v6.2d, v6.2d, v3.2d
00368870  add      x13, x11, x8
00368874  fmul     v7.2d, v1.2d, v7.2d
00368878  fadd     v6.2d, v7.2d, v6.2d
0036887c  add      x14, x12, #0xdd8
00368880  str      q6, [x13]
00368884  ldr      q6, [x14]
00368888  ldr      d7, [x12, #0x40]
0036888c  fmul     v5.2d, v1.2d, v5.2d
00368890  add      x14, x12, #0xde8
00368894  fmul     v6.2d, v2.2d, v6.2d
00368898  fdiv     v6.2d, v6.2d, v3.2d
0036889c  fadd     v5.2d, v5.2d, v6.2d
003688a0  str      q5, [x13, #0x10]
003688a4  fmul     d7, d0, d7
003688a8  ldr      q6, [x14]
003688ac  fadd     d4, d7, d4
003688b0  ldp      q5, q7, [x12, #0x20]
003688b4  add      x12, x12, #0xdf8
003688b8  fmul     v6.2d, v2.2d, v6.2d
003688bc  fdiv     v6.2d, v6.2d, v3.2d
003688c0  fmul     v5.2d, v1.2d, v5.2d
003688c4  fadd     v5.2d, v5.2d, v6.2d
003688c8  str      q5, [x13, #0x20]
003688cc  ldr      q5, [x12]
003688d0  add      x8, x8, #0x48
003688d4  fmul     v6.2d, v1.2d, v7.2d
003688d8  cmp      x8, #0xdc8
003688dc  fmul     v5.2d, v2.2d, v5.2d
003688e0  fdiv     v5.2d, v5.2d, v3.2d
003688e4  fadd     v5.2d, v6.2d, v5.2d
003688e8  str      q5, [x13, #0x30]
003688ec  str      d4, [x13, #0x40]
003688f0  b.ne     #0x368848
003688f4  b        #0x368e04
003688f8  mov      x11, #-0x3fa7000000000000
003688fc  fmov     d1, x11
00368900  fmov     d0, #1.00000000
00368904  adrp     x9, #0x109000
00368908  add      x10, sp, #1, lsl #12
0036890c  fdiv     d1, d16, d1
00368910  mov      x8, xzr
00368914  add      x9, x9, #0x978
00368918  add      x10, x10, #0x2c8
0036891c  fadd     d0, d1, d0
00368920  mov      x11, #0x4059000000000000
00368924  mov      x12, xzr
00368928  add      x13, x9, x12
0036892c  ldr      d2, [x13, #0x1ee0]
00368930  ldr      d1, [x13]
00368934  fmov     d3, x11
00368938  fmul     d2, d2, d16
0036893c  fmul     d1, d0, d1
00368940  fdiv     d2, d2, d3
00368944  fadd     d1, d1, d2
00368948  str      d1, [x10, x12]
0036894c  add      x12, x12, #8
00368950  cmp      x12, #0x68
00368954  b.ne     #0x368928
00368958  add      x8, x8, #1
0036895c  add      x9, x9, #0x68
00368960  cmp      x8, #0x4c
00368964  add      x10, x10, #0x68
00368968  b.ne     #0x368924
0036896c  adrp     x9, #0x10d000
00368970  mov      x10, #0x4059000000000000
00368974  mov      x8, xzr
00368978  dup      v1.2d, v0.d[0]
0036897c  dup      v2.2d, v16.d[0]
00368980  add      x9, x9, #0x738
00368984  dup      v3.2d, x10
00368988  add      x11, sp, #0x500
0036898c  add      x12, x9, x8
00368990  ldr      d4, [x12, #0xe08]
00368994  add      x14, x12, #0xdc8
00368998  fmov     d5, x10
0036899c  ldr      q6, [x14]
003689a0  fmul     d4, d4, d16
003689a4  fdiv     d4, d4, d5
003689a8  ldp      q7, q5, [x12]
003689ac  fmul     v6.2d, v2.2d, v6.2d
003689b0  fdiv     v6.2d, v6.2d, v3.2d
003689b4  add      x13, x11, x8
003689b8  fmul     v7.2d, v1.2d, v7.2d
003689bc  fadd     v6.2d, v7.2d, v6.2d
003689c0  add      x14, x12, #0xdd8
003689c4  str      q6, [x13]
003689c8  ldr      q6, [x14]
003689cc  ldr      d7, [x12, #0x40]
003689d0  fmul     v5.2d, v1.2d, v5.2d
003689d4  add      x14, x12, #0xde8
003689d8  fmul     v6.2d, v2.2d, v6.2d
003689dc  fdiv     v6.2d, v6.2d, v3.2d
003689e0  fadd     v5.2d, v5.2d, v6.2d
003689e4  str      q5, [x13, #0x10]
003689e8  fmul     d7, d0, d7
003689ec  ldr      q6, [x14]
003689f0  fadd     d4, d7, d4
003689f4  ldp      q5, q7, [x12, #0x20]
003689f8  add      x12, x12, #0xdf8
003689fc  fmul     v6.2d, v2.2d, v6.2d
00368a00  fdiv     v6.2d, v6.2d, v3.2d
00368a04  fmul     v5.2d, v1.2d, v5.2d
00368a08  fadd     v5.2d, v5.2d, v6.2d
00368a0c  str      q5, [x13, #0x20]
00368a10  ldr      q5, [x12]
00368a14  add      x8, x8, #0x48
00368a18  fmul     v6.2d, v1.2d, v7.2d
00368a1c  cmp      x8, #0xdc8
00368a20  fmul     v5.2d, v2.2d, v5.2d
00368a24  fdiv     v5.2d, v5.2d, v3.2d
00368a28  fadd     v5.2d, v6.2d, v5.2d
00368a2c  str      q5, [x13, #0x30]
00368a30  str      d4, [x13, #0x40]
00368a34  b.ne     #0x36898c
00368a38  b        #0x368e04
00368a3c  mov      x11, #-0x3fa7000000000000
00368a40  fmov     d1, x11
00368a44  fmov     d0, #1.00000000
00368a48  adrp     x9, #0x10f000
00368a4c  add      x10, sp, #1, lsl #12
00368a50  fdiv     d1, d16, d1
00368a54  mov      x8, xzr
00368a58  add      x9, x9, #0x2c8
00368a5c  add      x10, x10, #0x2c8
00368a60  fadd     d0, d1, d0
00368a64  mov      x11, #0x4059000000000000
00368a68  mov      x12, xzr
00368a6c  add      x13, x9, x12
00368a70  ldr      d2, [x13, #0x1ee0]
00368a74  ldr      d1, [x13]
00368a78  fmov     d3, x11
00368a7c  fmul     d2, d2, d16
00368a80  fmul     d1, d0, d1
00368a84  fdiv     d2, d2, d3
00368a88  fadd     d1, d1, d2
00368a8c  str      d1, [x10, x12]
00368a90  add      x12, x12, #8
00368a94  cmp      x12, #0x68
00368a98  b.ne     #0x368a6c
00368a9c  add      x8, x8, #1
00368aa0  add      x9, x9, #0x68
00368aa4  cmp      x8, #0x4c
00368aa8  add      x10, x10, #0x68
00368aac  b.ne     #0x368a68
00368ab0  adrp     x9, #0x113000
00368ab4  mov      x10, #0x4059000000000000
00368ab8  mov      x8, xzr
00368abc  dup      v1.2d, v0.d[0]
00368ac0  dup      v2.2d, v16.d[0]
00368ac4  add      x9, x9, #0x88
00368ac8  dup      v3.2d, x10
00368acc  add      x11, sp, #0x500
00368ad0  add      x12, x9, x8
00368ad4  ldr      d4, [x12, #0xe08]
00368ad8  add      x14, x12, #0xdc8
00368adc  fmov     d5, x10
00368ae0  ldr      q6, [x14]
00368ae4  fmul     d4, d4, d16
00368ae8  fdiv     d4, d4, d5
00368aec  ldp      q7, q5, [x12]
00368af0  fmul     v6.2d, v2.2d, v6.2d
00368af4  fdiv     v6.2d, v6.2d, v3.2d
00368af8  add      x13, x11, x8
00368afc  fmul     v7.2d, v1.2d, v7.2d
00368b00  fadd     v6.2d, v7.2d, v6.2d
00368b04  add      x14, x12, #0xdd8
00368b08  str      q6, [x13]
00368b0c  ldr      q6, [x14]
00368b10  ldr      d7, [x12, #0x40]
00368b14  fmul     v5.2d, v1.2d, v5.2d
00368b18  add      x14, x12, #0xde8
00368b1c  fmul     v6.2d, v2.2d, v6.2d
00368b20  fdiv     v6.2d, v6.2d, v3.2d
00368b24  fadd     v5.2d, v5.2d, v6.2d
00368b28  str      q5, [x13, #0x10]
00368b2c  fmul     d7, d0, d7
00368b30  ldr      q6, [x14]
00368b34  fadd     d4, d7, d4
00368b38  ldp      q5, q7, [x12, #0x20]
00368b3c  add      x12, x12, #0xdf8
00368b40  fmul     v6.2d, v2.2d, v6.2d
00368b44  fdiv     v6.2d, v6.2d, v3.2d
00368b48  fmul     v5.2d, v1.2d, v5.2d
00368b4c  fadd     v5.2d, v5.2d, v6.2d
00368b50  str      q5, [x13, #0x20]
00368b54  ldr      q5, [x12]
00368b58  add      x8, x8, #0x48
00368b5c  fmul     v6.2d, v1.2d, v7.2d
00368b60  cmp      x8, #0xdc8
00368b64  fmul     v5.2d, v2.2d, v5.2d
00368b68  fdiv     v5.2d, v5.2d, v3.2d
00368b6c  fadd     v5.2d, v6.2d, v5.2d
00368b70  str      q5, [x13, #0x30]
00368b74  str      d4, [x13, #0x40]
00368b78  b.ne     #0x368ad0
00368b7c  b        #0x368e04
