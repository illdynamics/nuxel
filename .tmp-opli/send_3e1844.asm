0x3e1844  str        x19, [sp, #-0x20]!
0x3e1848  stp        x29, x30, [sp, #0x10]
0x3e184c  add        x29, sp, #0x10
0x3e1850  str        x1, [x0, #0x20]
0x3e1854  mov        w1, w2
0x3e1858  mov        w2, w3
0x3e185c  mov        w3, w4
0x3e1860  mov        x19, x0
0x3e1864  bl         #0x3e1710
0x3e1868  mov        w8, #1
0x3e186c  strb       w8, [x19, #0x18]
0x3e1870  ldp        x29, x30, [sp, #0x10]
0x3e1874  ldr        x19, [sp], #0x20
0x3e1878  ret        
0x3e187c  stp        x20, x19, [sp, #-0x20]!
0x3e1880  stp        x29, x30, [sp, #0x10]
0x3e1884  add        x29, sp, #0x10
0x3e1888  ldrb       w8, [x0, #0x18]
0x3e188c  mov        x19, x0
0x3e1890  sub        w8, w8, #1
0x3e1894  cmp        w8, #2
0x3e1898  b.lo       #0x3e18b8
0x3e189c  adrp       x8, #0x7aa000
0x3e18a0  ldr        x8, [x8, #0x7b0]
0x3e18a4  adrp       x1, #0x58000
0x3e18a8  add        x1, x1, #0x4ca
0x3e18ac  mov        w2, #0x69
0x3e18b0  ldr        x0, [x8]
0x3e18b4  bl         #0x2fd008
0x3e18b8  adrp       x20, #0x7aa000
0x3e18bc  ldr        x20, [x20, #0x7b0]
0x3e18c0  ldr        x0, [x20]
0x3e18c4  bl         #0x2fcd6c
0x3e18c8  ldr        x8, [x20]
0x3e18cc  ldr        w8, [x8, #0x188]
0x3e18d0  str        w8, [x19, #0x14]
0x3e18d4  ldp        x29, x30, [sp, #0x10]
0x3e18d8  ldp        x20, x19, [sp], #0x20
0x3e18dc  ret        
0x3e18e0  str        x21, [sp, #-0x30]!
0x3e18e4  stp        x20, x19, [sp, #0x10]
0x3e18e8  stp        x29, x30, [sp, #0x20]
0x3e18ec  add        x29, sp, #0x20
0x3e18f0  ldrb       w8, [x0, #0x18]
0x3e18f4  mov        x19, x0
0x3e18f8  mov        w20, w1
0x3e18fc  sub        w8, w8, #1
0x3e1900  cmp        w8, #2
0x3e1904  b.lo       #0x3e1924
0x3e1908  adrp       x8, #0x7aa000
0x3e190c  ldr        x8, [x8, #0x7b0]
0x3e1910  adrp       x1, #0x58000
0x3e1914  add        x1, x1, #0x4ca
0x3e1918  mov        w2, #0x78
0x3e191c  ldr        x0, [x8]
0x3e1920  bl         #0x2fd008
0x3e1924  adrp       x21, #0x7aa000
0x3e1928  ldr        x21, [x21, #0x7b0]
0x3e192c  ldr        x0, [x21]
0x3e1930  bl         #0x2fcd6c
0x3e1934  ldr        x8, [x21]
0x3e1938  ldrb       w9, [x19, #0x18]
0x3e193c  ldr        w8, [x8, #0x188]
0x3e1940  cmp        w9, #1
0x3e1944  str        w8, [x19, #0x14]
0x3e1948  b.ne       #0x3e1954
0x3e194c  str        w20, [x19, #0x10]
0x3e1950  b          #0x3e1964
0x3e1954  ldr        w9, [x19, #0x10]
0x3e1958  add        w8, w8, w20
0x3e195c  sub        w8, w8, w9
0x3e1960  str        w8, [x19, #0x14]
0x3e1964  ldp        x29, x30, [sp, #0x20]
0x3e1968  ldp        x20, x19, [sp, #0x10]
0x3e196c  ldr        x21, [sp], #0x30
0x3e1970  ret        
0x3e1974  str        x19, [sp, #-0x20]!
0x3e1978  stp        x29, x30, [sp, #0x10]
0x3e197c  add        x29, sp, #0x10
0x3e1980  ldrb       w9, [x0, #0x18]
0x3e1984  cbz        w9, #0x3e19f4
0x3e1988  ldr        x8, [x0, #0x20]
0x3e198c  mov        x19, x0
0x3e1990  cbz        x8, #0x3e19f4
0x3e1994  sub        w9, w9, #1
0x3e1998  cmp        w9, #2
0x3e199c  b.lo       #0x3e19c0
0x3e19a0  adrp       x8, #0x7aa000
0x3e19a4  ldr        x8, [x8, #0x7b0]
0x3e19a8  adrp       x1, #0x58000
0x3e19ac  add        x1, x1, #0x4ca
0x3e19b0  mov        w2, #0x96
0x3e19b4  ldr        x0, [x8]
0x3e19b8  bl         #0x2fd008
0x3e19bc  ldr        x8, [x19, #0x20]
0x3e19c0  ldr        x10, [x8, #0x78]
0x3e19c4  ldr        x9, [x19, #8]
0x3e19c8  cmp        x10, x19
0x3e19cc  b.eq       #0x3e19ec
0x3e19d0  cbz        x9, #0x3e19e0
0x3e19d4  ldr        x8, [x19]
0x3e19d8  str        x8, [x9]
0x3e19dc  ldr        x9, [x19, #8]
0x3e19e0  ldr        x8, [x19]
0x3e19e4  str        x9, [x8, #8]
0x3e19e8  b          #0x3e19f0
0x3e19ec  str        x9, [x8, #0x78]
0x3e19f0  strb       wzr, [x19, #0x18]
0x3e19f4  ldp        x29, x30, [sp, #0x10]
0x3e19f8  ldr        x19, [sp], #0x20
0x3e19fc  ret        
0x3e1a00  sub        sp, sp, #0x140
0x3e1a04  stp        x28, x27, [sp, #0xe0]
0x3e1a08  stp        x26, x25, [sp, #0xf0]
0x3e1a0c  stp        x24, x23, [sp, #0x100]
0x3e1a10  stp        x22, x21, [sp, #0x110]
0x3e1a14  stp        x20, x19, [sp, #0x120]
0x3e1a18  stp        x29, x30, [sp, #0x130]
0x3e1a1c  add        x29, sp, #0x130
0x3e1a20  stur       x1, [x29, #-0x78]
0x3e1a24  adrp       x8, #0x7ab000
0x3e1a28  ldr        x8, [x8, #0x1d0]
0x3e1a2c  mov        w9, #0xd7b0
0x3e1a30  mov        w10, #0xea10
0x3e1a34  mov        w11, #0x41d0
0x3e1a38  mov        w12, #0xae80
0x3e1a3c  mov        w13, #0xada0
0x3e1a40  add        x8, x8, #0x10
0x3e1a44  movk       w9, #2, lsl #16
0x3e1a48  movk       w10, #2, lsl #16
0x3e1a4c  movk       w11, #4, lsl #16
0x3e1a50  movk       w12, #2, lsl #16
0x3e1a54  movk       w13, #2, lsl #16
0x3e1a58  str        x8, [x0]
0x3e1a5c  mov        w8, #0xb150
0x3e1a60  mov        x27, x2
0x3e1a64  add        x24, x0, #0x38
0x3e1a68  movk       w8, #2, lsl #16
0x3e1a6c  add        x25, x0, x9
0x3e1a70  add        x23, x0, x10
0x3e1a74  add        x20, x0, x11
0x3e1a78  add        x28, x0, x12
0x3e1a7c  add        x26, x0, x13
0x3e1a80  mov        x22, x3
0x3e1a84  mov        x19, x0
0x3e1a88  and        w21, w7, #1
0x3e1a8c  str        wzr, [x0, #8]
0x3e1a90  stp        x2, x3, [x0, #0x10]
0x3e1a94  stp        xzr, xzr, [x0, #0x28]
0x3e1a98  add        x7, x0, x8
0x3e1a9c  stur       x4, [x29, #-0x88]
0x3e1aa0  str        x4, [x0, #0x20]
0x3e1aa4  str        x0, [sp]
0x3e1aa8  mov        x0, x24
0x3e1aac  mov        x1, x25
0x3e1ab0  mov        x2, x23
0x3e1ab4  mov        x3, x27
0x3e1ab8  mov        x4, x20
0x3e1abc  mov        x5, x28
0x3e1ac0  mov        x6, x26
