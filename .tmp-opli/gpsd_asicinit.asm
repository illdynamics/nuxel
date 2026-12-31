; region 0x488300-0x48c200 GlMeSrdAsicinit flow
00488300  ldr        x8, [x8, #0x7b0]
00488304  ldrb       w3, [x19, #0x2fb]
00488308  adrp       x2, #0x5d000
0048830c  add        x2, x2, #0x425
00488310  ldr        x0, [x8]
00488314  mov        w1, #0xe
00488318  bl         #0x2fe5e4
0048831c  adrp       x1, #0x7ab000
00488320  ldr        x1, [x1, #0x6c8]
00488324  adrp       x2, #0xbb000
00488328  add        x2, x2, #0x34c
0048832c  mov        x0, x19
00488330  bl         #0x3d4ebc
00488334  mov        x0, xzr
00488338  ldp        x29, x30, [sp, #0x10]
0048833c  ldp        x20, x19, [sp], #0x20
00488340  ret        
00488344  add        x0, x19, #0x2b8
00488348  mov        w2, #0x22
0048834c  mov        w4, #0xc8
00488350  mov        x1, x19
00488354  mov        w3, wzr
00488358  bl         #0x3e1844
0048835c  mov        x0, xzr
00488360  strb       wzr, [x19, #0x2fb]
00488364  b          #0x488338
00488368  sub        sp, sp, #0x140
0048836c  stp        x28, x21, [sp, #0x110]
00488370  stp        x20, x19, [sp, #0x120]
00488374  stp        x29, x30, [sp, #0x130]
00488378  add        x29, sp, #0x130
0048837c  mrs        x21, tpidr_el0
00488380  ldr        x8, [x21, #0x28]
00488384  mov        x20, x1
00488388  adrp       x1, #0xd1000
0048838c  mov        x19, x0
00488390  add        x0, x0, #8
00488394  add        x1, x1, #0x254
00488398  mov        x2, x20
0048839c  stur       x8, [x29, #-0x28]
004883a0  bl         #0x39bedc
004883a4  ldrb       w8, [x20]
004883a8  sub        w8, w8, #2
004883ac  cmp        w8, #0xa
004883b0  b.hi       #0x4883e8
004883b4  adrp       x9, #0x154000
004883b8  add        x9, x9, #0xd9f
004883bc  adr        x10, #0x4883d0
004883c0  ldrb       w11, [x9, x8]
004883c4  add        x10, x10, x11, lsl #2
004883c8  mov        x0, xzr
004883cc  br         x10
004883d0  ldr        x8, [x19, #0x98]
004883d4  add        x0, x19, #0x2b8
004883d8  ldrb       w8, [x8, #0x346]
004883dc  cbz        w8, #0x48866c
004883e0  mov        w2, #7
004883e4  b          #0x488670
004883e8  adrp       x0, #0x7ab000
004883ec  ldr        x0, [x0, #0x10]
004883f0  b          #0x488684
004883f4  adrp       x8, #0x7aa000
004883f8  ldr        x8, [x8, #0x7a8]
004883fc  ldrb       w8, [x8]
00488400  cbz        w8, #0x48842c
00488404  mov        w0, #0x4f
00488408  bl         #0x2fd15c
0048840c  tbz        w0, #0, #0x48842c
00488410  adrp       x8, #0x7aa000
00488414  ldr        x8, [x8, #0x7b0]
00488418  adrp       x2, #0xb1000
0048841c  add        x2, x2, #0xce2
00488420  mov        w1, #0x4f
00488424  ldr        x0, [x8]
00488428  bl         #0x2fe5e4
0048842c  adrp       x8, #0x155000
00488430  add        x8, x8, #0x689
00488434  ldp        q0, q1, [x8]
00488438  ldp        q2, q3, [x8, #0x20]
0048843c  ldur       q4, [x8, #0x49]
00488440  ldr        q5, [x8, #0x40]
00488444  adrp       x8, #0x155000
00488448  add        x8, x8, #0x6e2
0048844c  stp        q0, q1, [x29, #-0x90]
00488450  ldp        q0, q1, [x8]
00488454  stur       q4, [x29, #-0x47]
00488458  stp        q3, q5, [x29, #-0x60]
0048845c  ldp        q3, q4, [x8, #0x40]
00488460  stur       q2, [x29, #-0x70]
00488464  stp        q0, q1, [sp]
00488468  ldp        q0, q2, [x8, #0x20]
0048846c  stp        q3, q4, [sp, #0x40]
00488470  ldp        q4, q3, [x8, #0x70]
00488474  stp        q0, q2, [sp, #0x20]
00488478  ldr        q2, [x8, #0x60]
0048847c  mov        w8, #0x9705
00488480  movk       w8, #0x1b0, lsl #16
00488484  stp        q4, q3, [sp, #0x70]
00488488  str        w8, [sp, #0x90]
0048848c  str        q2, [sp, #0x60]
00488490  ldr        x8, [x19, #0x98]
00488494  ldr        w8, [x8, #0x3b4]
00488498  cmp        w8, #2
0048849c  b.ne       #0x4884ac
004884a0  sub        x1, x29, #0x90
004884a4  mov        w2, #0x59
004884a8  b          #0x4884b4
004884ac  mov        x1, sp
004884b0  mov        w2, #0x94
004884b4  mov        x0, x19
004884b8  bl         #0x48e330
004884bc  add        x0, x19, #0x2b8
004884c0  mov        w2, #6
004884c4  mov        w4, #0x21
004884c8  mov        x1, x19
004884cc  mov        w3, wzr
004884d0  bl         #0x3e1844
004884d4  ldr        x0, [x19, #0x98]
004884d8  ldr        w8, [x0, #8]
004884dc  sub        w9, w8, #1
004884e0  cmp        w9, #3
004884e4  b.lo       #0x488514
004884e8  adrp       x8, #0x7aa000
004884ec  ldr        x8, [x8, #0x7b0]
004884f0  adrp       x1, #0xb6000
004884f4  adrp       x3, #0xbb000
004884f8  add        x1, x1, #0x7b4
004884fc  ldr        x0, [x8]
00488500  add        x3, x3, #0x374
00488504  mov        w2, #0x213
00488508  bl         #0x2fe71c
0048850c  ldr        x0, [x19, #0x98]
00488510  ldr        w8, [x0, #8]
00488514  and        w8, w8, #0xfffffffe
00488518  cmp        w8, #2
0048851c  b.ne       #0x488528
00488520  strb       wzr, [x19, #0x2a2]
00488524  b          #0x488550
00488528  adrp       x8, #0x7aa000
0048852c  ldr        x8, [x8, #0x7b0]
00488530  adrp       x1, #0xb6000
00488534  adrp       x3, #0xbb000
00488538  add        x1, x1, #0x7b4
0048853c  ldr        x0, [x8]
00488540  add        x3, x3, #0x374
00488544  mov        w2, #0x225
00488548  bl         #0x2fe71c
0048854c  ldr        x0, [x19, #0x98]
00488550  add        x1, x19, #0x2e0
00488554  add        x2, x19, #0x2e1
00488558  bl         #0x4a8958
0048855c  and        w8, w0, #1
00488560  strb       w8, [x19, #0x2e2]
00488564  tbz        w0, #0, #0x488580
00488568  ldr        x0, [x19, #0x90]
0048856c  ldrb       w2, [x19, #0x2e1]
00488570  ldrb       w1, [x19, #0x2e0]
00488574  ldr        x8, [x0]
00488578  ldr        x8, [x8, #0x10]
0048857c  blr        x8
00488580  mov        w8, #1
00488584  strb       w8, [x19, #0x2fe]
00488588  adrp       x8, #0x7aa000
0048858c  ldr        x8, [x8, #0x7a8]
00488590  ldrb       w8, [x8]
00488594  cbz        w8, #0x4885c0
00488598  mov        w0, #0x4f
0048859c  bl         #0x2fd15c
004885a0  tbz        w0, #0, #0x4885c0
004885a4  adrp       x8, #0x7aa000
004885a8  ldr        x8, [x8, #0x7b0]
004885ac  adrp       x2, #0x78000
004885b0  add        x2, x2, #0x243
004885b4  mov        w1, #0x4f
004885b8  ldr        x0, [x8]
004885bc  bl         #0x2fe5e4
004885c0  mov        x8, #-0x7f7f7f7f7f7f7f80
004885c4  mov        x1, sp
004885c8  mov        w2, #0x10
004885cc  mov        x0, x19
004885d0  stp        x8, x8, [sp]
004885d4  bl         #0x48e330
004885d8  ldr        x0, [x19, #0x98]
004885dc  bl         #0x4a8948
004885e0  tbnz       w0, #0, #0x4885f0
004885e4  ldr        x0, [x19, #0x98]
004885e8  bl         #0x4a8938
004885ec  tbz        w0, #0, #0x488650
004885f0  ldr        x0, [x19, #0x98]
004885f4  bl         #0x4a8948
004885f8  tbz        w0, #0, #0x488608
004885fc  ldr        x0, [x19, #0x98]
00488600  bl         #0x4a8938
00488604  tbz        w0, #0, #0x48863c
00488608  ldr        x0, [x19, #0x98]
0048860c  bl         #0x4a8948
00488610  tbnz       w0, #0, #0x488620
00488614  ldr        x0, [x19, #0x98]
00488618  bl         #0x4a8938
0048861c  tbnz       w0, #0, #0x48863c
00488620  adrp       x8, #0x7aa000
00488624  ldr        x8, [x8, #0x7b0]
00488628  adrp       x1, #0xb6000
0048862c  add        x1, x1, #0x7b4
00488630  mov        w2, #0x23d
00488634  ldr        x0, [x8]
00488638  bl         #0x2fd008
0048863c  adrp       x1, #0x7ab000
00488640  ldr        x1, [x1, #0x6d8]
00488644  adrp       x2, #0x89000
00488648  add        x2, x2, #0x703
0048864c  b          #0x488660
00488650  adrp       x1, #0x7ab000
00488654  ldr        x1, [x1, #0x6e0]
00488658  adrp       x2, #0xbb000
0048865c  add        x2, x2, #0x3a7
00488660  mov        x0, x19
00488664  bl         #0x3d4ebc
00488668  b          #0x488680
0048866c  mov        w2, #6
00488670  mov        w4, #0x21
00488674  mov        x1, x19
00488678  mov        w3, wzr
0048867c  bl         #0x3e1844
00488680  mov        x0, xzr
00488684  ldr        x8, [x21, #0x28]
00488688  ldur       x9, [x29, #-0x28]
0048868c  cmp        x8, x9
00488690  b.ne       #0x4886a8
00488694  ldp        x29, x30, [sp, #0x130]
00488698  ldp        x20, x19, [sp, #0x120]
0048869c  ldp        x28, x21, [sp, #0x110]
004886a0  add        sp, sp, #0x140
004886a4  ret        
004886a8  bl         #0x75cd40
004886ac  sub        sp, sp, #0x50
004886b0  stp        x22, x21, [sp, #0x20]
004886b4  stp        x20, x19, [sp, #0x30]
004886b8  stp        x29, x30, [sp, #0x40]
004886bc  add        x29, sp, #0x40
004886c0  mrs        x22, tpidr_el0
004886c4  ldr        x8, [x22, #0x28]
004886c8  mov        x20, x1
004886cc  adrp       x1, #0x97000
004886d0  mov        x19, x0
004886d4  add        x0, x0, #8
004886d8  add        x1, x1, #0x1ee
004886dc  mov        x2, x20
004886e0  str        x8, [sp, #0x18]
004886e4  bl         #0x39bedc
004886e8  ldrb       w8, [x20]
004886ec  adrp       x0, #0x7ab000
004886f0  ldr        x0, [x0, #0x6e8]
004886f4  sub        w8, w8, #2
004886f8  cmp        w8, #0xa
004886fc  b.hi       #0x488a9c
00488700  adrp       x9, #0x154000
00488704  add        x9, x9, #0xdaa
00488708  adr        x10, #0x488718
0048870c  ldrb       w11, [x9, x8]
00488710  add        x10, x10, x11, lsl #2
00488714  br         x10
00488718  ldr        x0, [x19, #0x98]
0048871c  bl         #0x4a8948
00488720  tbz        w0, #0, #0x4888e8
00488724  mov        x0, x19
00488728  bl         #0x489014
0048872c  b          #0x4888f0
00488730  ldrb       w8, [x19, #0x2fa]
00488734  add        w8, w8, #1
00488738  and        w9, w8, #0xff
0048873c  cmp        w9, #2
00488740  strb       w8, [x19, #0x2fa]
00488744  b.lo       #0x488894
00488748  ldr        x0, [x19, #0x88]
0048874c  ldr        x8, [x0]
00488750  ldr        x8, [x8, #0x10]
00488754  blr        x8
00488758  adrp       x1, #0x7ab000
0048875c  ldr        x1, [x1, #0x6b8]
00488760  adrp       x2, #0xc4000
00488764  add        x2, x2, #0x28f
00488768  b          #0x4888dc
0048876c  add        x0, x19, #0x2b8
00488770  bl         #0x3e1974
00488774  b          #0x488a98
00488778  ldrb       w8, [x20, #1]
0048877c  cmp        w8, #1
00488780  b.hi       #0x488904
00488784  adrp       x8, #0x7aa000
00488788  ldr        x8, [x8, #0x7a8]
0048878c  ldrb       w8, [x8]
00488790  cbz        w8, #0x4887bc
00488794  mov        w0, #0x4f
00488798  bl         #0x2fd15c
0048879c  tbz        w0, #0, #0x4887bc
004887a0  adrp       x8, #0x7aa000
004887a4  ldr        x8, [x8, #0x7b0]
004887a8  adrp       x2, #0x78000
004887ac  add        x2, x2, #0x243
004887b0  mov        w1, #0x4f
004887b4  ldr        x0, [x8]
004887b8  bl         #0x2fe5e4
004887bc  mov        x8, #-0x7f7f7f7f7f7f7f80
004887c0  add        x1, sp, #8
004887c4  mov        w2, #0x10
004887c8  mov        x0, x19
004887cc  stp        x8, x8, [sp, #8]
004887d0  bl         #0x48e330
004887d4  ldr        x0, [x19, #0x98]
004887d8  bl         #0x4a8948
004887dc  tbz        w0, #0, #0x488920
004887e0  mov        x0, x19
004887e4  bl         #0x489014
004887e8  b          #0x488928
004887ec  ldrb       w8, [x20, #1]
004887f0  cmp        w8, #0xf
004887f4  b.ne       #0x488a98
004887f8  adrp       x20, #0x7aa000
004887fc  ldr        x20, [x20, #0x7a8]
00488800  ldrb       w8, [x20]
00488804  cbz        w8, #0x488840
00488808  mov        w0, #0x4f
0048880c  bl         #0x2fd15c
00488810  tbz        w0, #0, #0x488840
00488814  adrp       x8, #0x7aa000
00488818  ldr        x8, [x8, #0x7b0]
0048881c  ldrb       w3, [x19, #0x31c]
00488820  ldrb       w4, [x19, #0x31d]
00488824  ldrb       w5, [x19, #0x31e]
00488828  ldr        x0, [x8]
0048882c  ldrb       w6, [x19, #0x31f]
00488830  adrp       x2, #0x78000
00488834  add        x2, x2, #0x108
00488838  mov        w1, #0x4f
0048883c  bl         #0x2fe5e4
00488840  ldr        x0, [x19, #0x98]
00488844  bl         #0x4a8948
00488848  ldrb       w8, [x19, #0x31c]
0048884c  tbz        w0, #0, #0x488948
00488850  cmp        w8, #2
00488854  b.ne       #0x4889dc
00488858  ldrb       w8, [x19, #0x2e2]
0048885c  cbz        w8, #0x4889dc
00488860  ldrb       w8, [x19, #0x31d]
00488864  ldrb       w9, [x19, #0x31e]
00488868  ldrb       w10, [x19, #0x2e0]
0048886c  and        w11, w8, #0xf
00488870  add        w9, w11, w9
00488874  cmp        w9, w10
00488878  b.ne       #0x4889dc
0048887c  ldrb       w9, [x19, #0x31f]
00488880  ldrb       w10, [x19, #0x2e1]
00488884  add        w8, w9, w8, lsr #4
00488888  cmp        w8, w10
0048888c  b.eq       #0x488974
00488890  b          #0x4889dc
00488894  adrp       x8, #0x7aa000
00488898  ldr        x8, [x8, #0x7a8]
0048889c  ldrb       w8, [x8]
004888a0  cbz        w8, #0x4888cc
004888a4  mov        w0, #0xc
004888a8  bl         #0x2fd15c
004888ac  tbz        w0, #0, #0x4888cc
004888b0  adrp       x8, #0x7aa000
004888b4  ldr        x8, [x8, #0x7b0]
004888b8  adrp       x2, #0x7c000
004888bc  add        x2, x2, #0xa96
004888c0  mov        w1, #0xc
004888c4  ldr        x0, [x8]
004888c8  bl         #0x2fe5e4
004888cc  adrp       x1, #0x7ab000
004888d0  ldr        x1, [x1, #0x6f0]
004888d4  adrp       x2, #0xc4000
004888d8  add        x2, x2, #0x2a8
004888dc  mov        x0, x19
004888e0  bl         #0x3d4ebc
004888e4  b          #0x488a98
004888e8  mov        x0, x19
004888ec  bl         #0x489300
004888f0  ldr        w8, [x19, #0x300]
004888f4  add        x0, x19, #0x2b8
004888f8  mov        w2, #6
004888fc  add        w4, w8, #0x12c
00488900  b          #0x488910
00488904  add        x0, x19, #0x2b8
00488908  mov        w2, #5
0048890c  mov        w4, #0x12c
00488910  mov        x1, x19
00488914  mov        w3, wzr
00488918  bl         #0x3e1844
0048891c  b          #0x488a98
00488920  mov        x0, x19
00488924  bl         #0x489300
00488928  ldrb       w8, [x20, #1]
0048892c  add        x0, x19, #0x2b8
00488930  mov        w2, #6
00488934  mov        w4, #0xc8
00488938  add        w3, w8, #1
0048893c  mov        x1, x19
00488940  bl         #0x3e1844
00488944  b          #0x488a98
00488948  cmp        w8, #1
0048894c  b.ne       #0x4889dc
00488950  ldrb       w8, [x19, #0x31e]
00488954  cmp        w8, #0xe
00488958  b.ne       #0x4889dc
0048895c  ldrb       w8, [x19, #0x31f]
00488960  cmp        w8, #0x10
00488964  b.ne       #0x4889dc
00488968  ldrb       w8, [x19, #0x31d]
0048896c  cmp        w8, #0x33
00488970  b.ne       #0x4889dc
00488974  ldrb       w8, [x20]
00488978  cbz        w8, #0x4889c8
0048897c  mov        w0, #0xe
00488980  bl         #0x2fd15c
00488984  tbz        w0, #0, #0x4889c8
00488988  adrp       x8, #0x7aa000
0048898c  ldr        x8, [x8, #0x7b0]
00488990  ldr        x0, [x19, #0x98]
00488994  ldr        x20, [x8]
00488998  bl         #0x4a8948
0048899c  adrp       x8, #0xc4000
004889a0  adrp       x9, #0x6f000
004889a4  add        x8, x8, #0x2a5
004889a8  add        x9, x9, #0x362
004889ac  tst        w0, #1
004889b0  adrp       x2, #0xad000
004889b4  csel       x3, x9, x8, ne
004889b8  add        x2, x2, #0x3d9
004889bc  mov        w1, #0xe
004889c0  mov        x0, x20
004889c4  bl         #0x2fe5e4
004889c8  adrp       x1, #0x7ab000
004889cc  ldr        x1, [x1, #0x6e0]
004889d0  adrp       x2, #0xbb000
004889d4  add        x2, x2, #0x3a7
004889d8  b          #0x4888dc
004889dc  ldrb       w8, [x20]
004889e0  ldrb       w20, [x19, #0x2d0]
004889e4  cbz        w8, #0x488a4c
004889e8  mov        w0, #0xe
004889ec  bl         #0x2fd15c
004889f0  cbz        w20, #0x488a54
004889f4  add        x20, x19, #0x2b8
004889f8  tbz        w0, #0, #0x488a3c
004889fc  adrp       x8, #0x7aa000
00488a00  ldr        x8, [x8, #0x7b0]
00488a04  ldr        x0, [x19, #0x98]
00488a08  ldr        x21, [x8]
00488a0c  bl         #0x4a8948
00488a10  adrp       x8, #0xc4000
00488a14  adrp       x9, #0x6f000
00488a18  add        x8, x8, #0x2a5
00488a1c  add        x9, x9, #0x362
00488a20  tst        w0, #1
00488a24  adrp       x2, #0x59000
00488a28  csel       x3, x9, x8, ne
00488a2c  add        x2, x2, #0x69
00488a30  mov        w1, #0xe
00488a34  mov        x0, x21
00488a38  bl         #0x2fe5e4
00488a3c  mov        x0, x20
00488a40  mov        w1, wzr
00488a44  bl         #0x3e18e0
00488a48  b          #0x488a98
00488a4c  mov        w0, wzr
00488a50  cbnz       w20, #0x4889f4
00488a54  tbz        w0, #0, #0x488a98
00488a58  adrp       x8, #0x7aa000
00488a5c  ldr        x8, [x8, #0x7b0]
00488a60  ldr        x0, [x19, #0x98]
00488a64  ldr        x20, [x8]
00488a68  bl         #0x4a8948
00488a6c  adrp       x8, #0xc4000
00488a70  adrp       x9, #0x6f000
00488a74  add        x8, x8, #0x2a5
00488a78  add        x9, x9, #0x362
00488a7c  tst        w0, #1
00488a80  adrp       x2, #0x73000
00488a84  csel       x3, x9, x8, ne
00488a88  add        x2, x2, #0x348
00488a8c  mov        w1, #0xe
00488a90  mov        x0, x20
00488a94  bl         #0x2fe5e4
00488a98  mov        x0, xzr
00488a9c  ldr        x8, [x22, #0x28]
00488aa0  ldr        x9, [sp, #0x18]
00488aa4  cmp        x8, x9
00488aa8  b.ne       #0x488ac0
00488aac  ldp        x29, x30, [sp, #0x40]
00488ab0  ldp        x20, x19, [sp, #0x30]
00488ab4  ldp        x22, x21, [sp, #0x20]
00488ab8  add        sp, sp, #0x50
00488abc  ret        
00488ac0  bl         #0x75cd40
00488ac4  sub        sp, sp, #0x60
00488ac8  str        x23, [sp, #0x20]
00488acc  stp        x22, x21, [sp, #0x30]
00488ad0  stp        x20, x19, [sp, #0x40]
00488ad4  stp        x29, x30, [sp, #0x50]
00488ad8  add        x29, sp, #0x50
00488adc  mrs        x21, tpidr_el0
00488ae0  ldr        x8, [x21, #0x28]
00488ae4  mov        x20, x1
00488ae8  adrp       x1, #0xc8000
00488aec  mov        x19, x0
00488af0  add        x0, x0, #8
00488af4  add        x1, x1, #0x970
00488af8  mov        x2, x20
00488afc  str        x8, [sp, #0x18]
00488b00  bl         #0x39bedc
00488b04  ldrb       w8, [x20]
00488b08  adrp       x0, #0x7ab000
00488b0c  ldr        x0, [x0, #0x6e8]
00488b10  sub        w8, w8, #2
00488b14  cmp        w8, #0xa
00488b18  b.hi       #0x488d5c
00488b1c  adrp       x9, #0x154000
00488b20  add        x9, x9, #0xdb5
00488b24  adr        x10, #0x488b34
00488b28  ldrb       w11, [x9, x8]
00488b2c  add        x10, x10, x11, lsl #2
00488b30  br         x10
00488b34  mov        x0, x19
00488b38  bl         #0x4895e8
00488b3c  ldr        w8, [x19, #0x300]
00488b40  add        x0, x19, #0x2b8
00488b44  mov        w2, #6
00488b48  mov        x1, x19
00488b4c  add        w4, w8, #0x12c
00488b50  mov        w3, wzr
00488b54  bl         #0x3e1844
00488b58  add        x0, x19, #0x290
00488b5c  bl         #0x30bc70
00488b60  b          #0x488d58
00488b64  ldrb       w8, [x19, #0x2fa]
00488b68  add        w8, w8, #1
00488b6c  and        w9, w8, #0xff
00488b70  cmp        w9, #2
00488b74  strb       w8, [x19, #0x2fa]
00488b78  b.lo       #0x488d24
00488b7c  ldr        x0, [x19, #0x88]
00488b80  ldr        x8, [x0]
00488b84  ldr        x8, [x8, #0x10]
00488b88  blr        x8
00488b8c  adrp       x1, #0x7ab000
00488b90  ldr        x1, [x1, #0x6b8]
00488b94  adrp       x2, #0xc4000
00488b98  add        x2, x2, #0x28f
00488b9c  b          #0x488d34
00488ba0  add        x0, x19, #0x2b8
00488ba4  bl         #0x3e1974
00488ba8  b          #0x488d58
00488bac  ldrb       w8, [x20, #1]
00488bb0  cmp        w8, #1
00488bb4  b.hi       #0x488d40
00488bb8  adrp       x8, #0x7aa000
00488bbc  ldr        x8, [x8, #0x7a8]
00488bc0  ldrb       w8, [x8]
00488bc4  cbz        w8, #0x488bf0
00488bc8  mov        w0, #0x4f
00488bcc  bl         #0x2fd15c
00488bd0  tbz        w0, #0, #0x488bf0
00488bd4  adrp       x8, #0x7aa000
00488bd8  ldr        x8, [x8, #0x7b0]
00488bdc  adrp       x2, #0x78000
00488be0  add        x2, x2, #0x243
00488be4  mov        w1, #0x4f
00488be8  ldr        x0, [x8]
00488bec  bl         #0x2fe5e4
00488bf0  mov        x8, #-0x7f7f7f7f7f7f7f80
00488bf4  add        x1, sp, #8
00488bf8  mov        w2, #0x10
00488bfc  mov        x0, x19
00488c00  stp        x8, x8, [sp, #8]
00488c04  bl         #0x48e330
00488c08  mov        x0, x19
00488c0c  bl         #0x4895e8
00488c10  ldrb       w8, [x20, #1]
00488c14  ldr        w9, [x19, #0x300]
00488c18  add        x0, x19, #0x2b8
00488c1c  mov        w2, #6
00488c20  add        w3, w8, #1
00488c24  add        w4, w9, #0xc8
00488c28  mov        x1, x19
00488c2c  b          #0x488d54
00488c30  ldrb       w8, [x20, #1]
00488c34  cmp        w8, #0xc
00488c38  b.ne       #0x488d58
00488c3c  ldrb       w8, [x19, #0x31c]
00488c40  cbnz       w8, #0x488d58
00488c44  ldr        x0, [x19, #0x88]
00488c48  ldr        w20, [x19, #0x320]
00488c4c  ldr        x8, [x0]
00488c50  mov        w1, w20
00488c54  ldr        x8, [x8, #0x30]
00488c58  blr        x8
00488c5c  ldr        x0, [x19, #0x98]
00488c60  mov        w1, w20
00488c64  ldr        x8, [x0]
00488c68  ldr        x8, [x8, #0xa0]
00488c6c  blr        x8
00488c70  ldr        x8, [x19, #0x98]
00488c74  mov        w9, #1
00488c78  adrp       x22, #0x7aa000
00488c7c  strb       w9, [x8, #0x349]
00488c80  ldr        x22, [x22, #0x7a8]
00488c84  ldrb       w8, [x22]
00488c88  cbz        w8, #0x488cb8
00488c8c  mov        w0, #0x4f
00488c90  bl         #0x2fd15c
00488c94  tbz        w0, #0, #0x488cb8
00488c98  adrp       x8, #0x7aa000
00488c9c  ldr        x8, [x8, #0x7b0]
00488ca0  adrp       x2, #0xcc000
00488ca4  add        x2, x2, #0xec9
00488ca8  mov        w1, #0x4f
00488cac  ldr        x0, [x8]
00488cb0  mov        w3, w20
00488cb4  bl         #0x2fe5e4
00488cb8  mov        w8, #0xfffe
00488cbc  movk       w8, #0xf000, lsl #16
00488cc0  and        w23, w20, w8
00488cc4  mov        w8, #0xe
00488cc8  movk       w8, #0x3000, lsl #16
00488ccc  cmp        w23, w8
00488cd0  b.ne       #0x488d84
00488cd4  mov        w8, #0xfff8
00488cd8  movk       w8, #0xcffe, lsl #16
00488cdc  add        w8, w20, w8
00488ce0  cmp        w8, #2
00488ce4  b.lo       #0x488eb8
00488ce8  mov        w8, #0xfff8
00488cec  movk       w8, #0xcffc, lsl #16
00488cf0  add        w8, w20, w8
00488cf4  cmp        w8, #2
00488cf8  b.lo       #0x488eb8
00488cfc  mov        w8, #0xfff8
00488d00  movk       w8, #0xc3fc, lsl #16
00488d04  add        w8, w20, w8
00488d08  cmp        w8, #2
00488d0c  b.lo       #0x488eb8
00488d10  mov        w8, #0xe
00488d14  movk       w8, #0x3000, lsl #16
00488d18  cmp        w23, w8
00488d1c  b.ne       #0x488ec4
00488d20  b          #0x488eb8
00488d24  adrp       x1, #0x7ab000
00488d28  ldr        x1, [x1, #0x6f0]
00488d2c  adrp       x2, #0xc4000
00488d30  add        x2, x2, #0x2a8
00488d34  mov        x0, x19
00488d38  bl         #0x3d4ebc
00488d3c  b          #0x488d58
00488d40  add        x0, x19, #0x2b8
00488d44  mov        w2, #5
00488d48  mov        w4, #0x12c
00488d4c  mov        x1, x19
00488d50  mov        w3, wzr
00488d54  bl         #0x3e1844
00488d58  mov        x0, xzr
00488d5c  ldr        x8, [x21, #0x28]
00488d60  ldr        x9, [sp, #0x18]
00488d64  cmp        x8, x9
00488d68  b.ne       #0x488f84
00488d6c  ldp        x29, x30, [sp, #0x50]
00488d70  ldp        x20, x19, [sp, #0x40]
00488d74  ldp        x22, x21, [sp, #0x30]
00488d78  ldr        x23, [sp, #0x20]
00488d7c  add        sp, sp, #0x60
00488d80  ret        
00488d84  mov        w8, #6
00488d88  movk       w8, #0x3403, lsl #16
00488d8c  cmp        w20, w8
00488d90  b.gt       #0x488ddc
00488d94  mov        w8, #7
00488d98  movk       w8, #0x3003, lsl #16
00488d9c  cmp        w20, w8
00488da0  b.gt       #0x488e20
00488da4  mov        w8, #0xfff8
00488da8  movk       w8, #0xcffe, lsl #16
00488dac  add        w8, w20, w8
00488db0  cmp        w8, #2
00488db4  b.lo       #0x488eb8
00488db8  mov        w8, #6
00488dbc  movk       w8, #0x3001, lsl #16
00488dc0  cmp        w20, w8
00488dc4  b.eq       #0x488ec4
00488dc8  mov        w8, #6
00488dcc  movk       w8, #0x3003, lsl #16
00488dd0  cmp        w20, w8
00488dd4  b.eq       #0x488ec4
00488dd8  b          #0x488e8c
00488ddc  mov        w8, #6
00488de0  movk       w8, #0x3803, lsl #16
00488de4  cmp        w20, w8
00488de8  b.gt       #0x488e58
00488dec  mov        w8, #7
00488df0  movk       w8, #0x3403, lsl #16
00488df4  cmp        w20, w8
00488df8  b.eq       #0x488ec4
00488dfc  mov        w8, #7
00488e00  movk       w8, #0x34ff, lsl #16
00488e04  cmp        w20, w8
00488e08  b.eq       #0x488ec4
00488e0c  mov        w8, #7
00488e10  movk       w8, #0x3801, lsl #16
00488e14  cmp        w20, w8
00488e18  b.eq       #0x488ec4
00488e1c  b          #0x488e8c
00488e20  mov        w8, #0xfff8
00488e24  movk       w8, #0xcffc, lsl #16
00488e28  add        w8, w20, w8
00488e2c  cmp        w8, #2
00488e30  b.lo       #0x488eb8
00488e34  mov        w8, #6
00488e38  movk       w8, #0x30ff, lsl #16
00488e3c  cmp        w20, w8
00488e40  b.eq       #0x488ec4
00488e44  mov        w8, #7
00488e48  movk       w8, #0x3401, lsl #16
00488e4c  cmp        w20, w8
00488e50  b.eq       #0x488ec4
00488e54  b          #0x488e8c
00488e58  mov        w8, #0xfff8
00488e5c  movk       w8, #0xc3fc, lsl #16
00488e60  add        w8, w20, w8
00488e64  cmp        w8, #2
00488e68  b.lo       #0x488eb8
00488e6c  mov        w8, #7
00488e70  movk       w8, #0x3803, lsl #16
00488e74  cmp        w20, w8
00488e78  b.eq       #0x488ec4
00488e7c  mov        w8, #7
00488e80  movk       w8, #0x38ff, lsl #16
00488e84  cmp        w20, w8
00488e88  b.eq       #0x488ec4
00488e8c  adrp       x8, #0x7aa000
00488e90  ldr        x8, [x8, #0x7b0]
00488e94  adrp       x1, #0xb6000
00488e98  adrp       x3, #0xa4000
00488e9c  add        x1, x1, #0x7b4
00488ea0  ldr        x0, [x8]
00488ea4  add        x3, x3, #0x9c7
00488ea8  mov        w2, #0x3aa
00488eac  mov        w4, w20
00488eb0  bl         #0x2fe71c
00488eb4  b          #0x488cd4
00488eb8  ldr        x0, [x19, #0x98]
00488ebc  bl         #0x4a8938
00488ec0  tbz        w0, #0, #0x488f2c
00488ec4  ldr        x0, [x19, #0x98]
00488ec8  mov        x1, xzr
00488ecc  mov        w2, wzr
00488ed0  ldr        x8, [x0]
00488ed4  ldr        x8, [x8, #0xb8]
00488ed8  blr        x8
00488edc  ldr        x8, [x19, #0x98]
00488ee0  ldr        w8, [x8, #8]
00488ee4  sub        w8, w8, #1
00488ee8  cmp        w8, #2
00488eec  b.hi       #0x488f04
00488ef0  adrp       x1, #0x7ab000
00488ef4  ldr        x1, [x1, #0x6f8]
00488ef8  adrp       x2, #0xb6000
00488efc  add        x2, x2, #0x87b
00488f00  b          #0x488d34
00488f04  adrp       x8, #0x7aa000
00488f08  ldr        x8, [x8, #0x7b0]
00488f0c  adrp       x1, #0xb6000
00488f10  adrp       x3, #0xa4000
00488f14  add        x1, x1, #0x7b4
00488f18  ldr        x0, [x8]
00488f1c  add        x3, x3, #0x9fe
00488f20  mov        w2, #0x3da
00488f24  bl         #0x2fe71c
00488f28  b          #0x488d58
00488f2c  ldr        x0, [x19, #0x98]
00488f30  mov        w1, #1
00488f34  mov        w2, #0x11
00488f38  mov        w3, #0x13
00488f3c  bl         #0x4a8914
00488f40  ldrb       w8, [x22]
00488f44  cbz        w8, #0x488f70
00488f48  mov        w0, #0x4c
00488f4c  bl         #0x2fd15c
00488f50  tbz        w0, #0, #0x488f70
00488f54  adrp       x8, #0x7aa000
00488f58  ldr        x8, [x8, #0x7b0]
00488f5c  adrp       x2, #0x6f000
00488f60  add        x2, x2, #0x365
00488f64  mov        w1, #0x4c
00488f68  ldr        x0, [x8]
00488f6c  bl         #0x2fe5e4
00488f70  adrp       x1, #0x7ab000
00488f74  ldr        x1, [x1, #0x6d8]
00488f78  adrp       x2, #0x89000
00488f7c  add        x2, x2, #0x703
00488f80  b          #0x488d34
00488f84  bl         #0x75cd40
00488f88  stp        x20, x19, [sp, #-0x20]!
00488f8c  stp        x29, x30, [sp, #0x10]
00488f90  add        x29, sp, #0x10
00488f94  mov        x20, x1
00488f98  adrp       x1, #0x7c000
00488f9c  mov        x19, x0
00488fa0  add        x0, x0, #8
00488fa4  add        x1, x1, #0xa8e
00488fa8  mov        x2, x20
00488fac  bl         #0x39bedc
00488fb0  ldrb       w8, [x20]
00488fb4  sub        w9, w8, #2
00488fb8  cmp        w9, #2
00488fbc  b.lo       #0x488ff8
00488fc0  cmp        w8, #0x19
00488fc4  b.eq       #0x488fe0
00488fc8  cmp        w8, #5
00488fcc  b.ne       #0x489000
00488fd0  ldr        x0, [x19, #0x88]
00488fd4  ldr        x8, [x0]
00488fd8  ldr        x8, [x8, #0x10]
00488fdc  blr        x8
00488fe0  adrp       x1, #0x7ab000
00488fe4  ldr        x1, [x1, #0x6b8]
00488fe8  adrp       x2, #0xc4000
00488fec  add        x2, x2, #0x28f
00488ff0  mov        x0, x19
00488ff4  bl         #0x3d4ebc
00488ff8  mov        x0, xzr
00488ffc  b          #0x489008
00489000  adrp       x0, #0x7ab000
00489004  ldr        x0, [x0, #0x10]
00489008  ldp        x29, x30, [sp, #0x10]
0048900c  ldp        x20, x19, [sp], #0x20
00489010  ret        
00489014  sub        sp, sp, #0x70
00489018  str        x25, [sp, #0x20]
0048901c  stp        x24, x23, [sp, #0x30]
00489020  stp        x22, x21, [sp, #0x40]
00489024  stp        x20, x19, [sp, #0x50]
00489028  stp        x29, x30, [sp, #0x60]
0048902c  add        x29, sp, #0x60
00489030  mrs        x22, tpidr_el0
00489034  ldr        x8, [x22, #0x28]
00489038  mov        x19, x0
0048903c  str        x8, [sp, #0x18]
00489040  ldrb       w8, [x0, #0x2e2]
00489044  cbz        w8, #0x489058
00489048  ldrb       w8, [x19, #0x2e0]
0048904c  ldrb       w9, [x19, #0x2e1]
00489050  cmp        w8, w9
00489054  b.ne       #0x489078
00489058  adrp       x8, #0x7aa000
0048905c  ldr        x8, [x8, #0x7b0]
00489060  adrp       x1, #0xb6000
00489064  add        x1, x1, #0x7b4
00489068  mov        w2, #0x12c5
0048906c  ldr        x0, [x8]
00489070  bl         #0x2fd008
00489074  ldrb       w8, [x19, #0x2e0]
00489078  sub        w9, w8, #5
0048907c  and        w9, w9, #0xff
00489080  cmp        w9, #0xf6
00489084  b.hi       #0x489098
00489088  cmp        w8, #0xe0
0048908c  b.eq       #0x489098
00489090  cmp        w8, #0x21
00489094  b.ne       #0x4890b4
00489098  adrp       x8, #0x7aa000
0048909c  ldr        x8, [x8, #0x7b0]
004890a0  adrp       x1, #0xb6000
004890a4  add        x1, x1, #0x7b4
004890a8  mov        w2, #0x12c6
004890ac  ldr        x0, [x8]
004890b0  bl         #0x2fd008
004890b4  ldrb       w8, [x19, #0x2e1]
004890b8  sub        w9, w8, #5
004890bc  and        w9, w9, #0xff
004890c0  cmp        w9, #0xf6
004890c4  b.hi       #0x4890d8
004890c8  cmp        w8, #0xe0
004890cc  b.eq       #0x4890d8
004890d0  cmp        w8, #0x21
004890d4  b.ne       #0x4890f8
004890d8  adrp       x8, #0x7aa000
004890dc  ldr        x8, [x8, #0x7b0]
004890e0  adrp       x1, #0xb6000
004890e4  add        x1, x1, #0x7b4
004890e8  mov        w2, #0x12c7
004890ec  ldr        x0, [x8]
004890f0  bl         #0x2fd008
004890f4  ldrb       w8, [x19, #0x2e1]
004890f8  ldrb       w9, [x19, #0x2e0]
004890fc  mov        w10, wzr
00489100  mov        w23, wzr
00489104  mov        w24, w8
00489108  mov        w25, w9
0048910c  cmp        w9, w25, uxtb
00489110  b.ne       #0x489124
00489114  add        w11, w23, #1
00489118  sub        w25, w25, #1
0048911c  bfxil      w23, w11, #0, #4
00489120  b          #0x489178
00489124  and        w11, w23, #0xff
00489128  cmp        w11, #0xe0
0048912c  b.eq       #0x489114
00489130  cmp        w8, w23, uxtb
00489134  b.eq       #0x489114
00489138  cmp        w9, w23, uxtb
0048913c  b.eq       #0x489114
00489140  cmp        w8, w25, uxtb
00489144  b.eq       #0x489114
00489148  and        w11, w25, #0xff
0048914c  cmp        w11, #0xe0
00489150  b.eq       #0x489114
00489154  and        w11, w24, #0xff
00489158  cmp        w11, #0xe0
0048915c  b.eq       #0x489170
00489160  cmp        w9, w24, uxtb
00489164  b.eq       #0x489170
00489168  cmp        w8, w24, uxtb
0048916c  b.ne       #0x489184
00489170  sub        w24, w24, #1
00489174  add        w23, w23, #0x10
00489178  add        w10, w10, #1
0048917c  cmp        w10, #0x14
00489180  b.lo       #0x48910c
00489184  and        w20, w25, #0xff
00489188  and        w10, w23, #0xf
0048918c  add        w10, w10, w20
00489190  cmp        w10, w9
00489194  and        w21, w23, #0xff
00489198  b.ne       #0x4891ac
0048919c  lsr        w9, w21, #4
004891a0  add        w9, w9, w24, uxtb
004891a4  cmp        w9, w8
004891a8  b.eq       #0x4891c8
004891ac  adrp       x8, #0x7aa000
004891b0  ldr        x8, [x8, #0x7b0]
004891b4  adrp       x1, #0xb6000
004891b8  add        x1, x1, #0x7b4
004891bc  mov        w2, #0x12e2
004891c0  ldr        x0, [x8]
004891c4  bl         #0x2fd008
004891c8  adrp       x8, #0x7aa000
004891cc  ldr        x8, [x8, #0x7a8]
004891d0  ldrb       w8, [x8]
004891d4  cbz        w8, #0x489210
004891d8  mov        w0, #0x4f
004891dc  bl         #0x2fd15c
004891e0  tbz        w0, #0, #0x489210
004891e4  adrp       x8, #0x7aa000
004891e8  ldr        x8, [x8, #0x7b0]
004891ec  adrp       x2, #0x85000
004891f0  and        w6, w24, #0xff
004891f4  add        x2, x2, #0x5c1
004891f8  ldr        x0, [x8]
004891fc  mov        w1, #0x4f
00489200  mov        w3, #2
00489204  mov        w4, w21
00489208  mov        w5, w20
0048920c  bl         #0x2fe5e4
00489210  ldr        x8, [x19, #0x98]
00489214  strb       wzr, [x19, #0x2e2]
00489218  ldr        w8, [x8, #8]
0048921c  sub        w9, w8, #2
00489220  cmp        w9, #2
00489224  b.hs       #0x48925c
00489228  mov        w8, #0xff
0048922c  movk       w8, #0xffd, lsl #16
00489230  mov        w9, #2
00489234  mov        w10, #0xfc
00489238  add        x1, sp, #0xc
0048923c  mov        w2, #9
00489240  strb       w23, [sp, #0x11]
00489244  strb       w25, [sp, #0x12]
00489248  strb       w24, [sp, #0x13]
0048924c  str        w8, [sp, #0xc]
00489250  strb       w9, [sp, #0x10]
00489254  strb       w10, [sp, #0x14]
00489258  b          #0x489294
0048925c  cmp        w8, #1
00489260  b.ne       #0x4892ac
00489264  mov        w8, #0xfe
00489268  movk       w8, #0x21fd, lsl #16
0048926c  mov        w9, #0x200
00489270  mov        w10, #0xfc
00489274  strb       w23, [sp, #0x12]
00489278  strb       w25, [sp, #0x13]
0048927c  strb       w24, [sp, #0x14]
00489280  str        w8, [sp, #0xc]
00489284  strh       w9, [sp, #0x10]
00489288  strb       w10, [sp, #0x15]
0048928c  add        x1, sp, #0xc
00489290  mov        w2, #0xa
00489294  mov        x0, x19
00489298  bl         #0x48e330
0048929c  ldr        w8, [x19, #0x308]
004892a0  add        w8, w8, #1
004892a4  str        w8, [x19, #0x308]
004892a8  b          #0x4892c8
004892ac  adrp       x8, #0x7aa000
004892b0  ldr        x8, [x8, #0x7b0]
004892b4  adrp       x1, #0xb6000
004892b8  add        x1, x1, #0x7b4
004892bc  mov        w2, #0x12fb
004892c0  ldr        x0, [x8]
004892c4  bl         #0x2fd008
004892c8  mov        w8, #1
004892cc  strb       w8, [x19, #0x2e2]
004892d0  ldr        x8, [x22, #0x28]
004892d4  ldr        x9, [sp, #0x18]
004892d8  cmp        x8, x9
004892dc  b.ne       #0x4892fc
004892e0  ldp        x29, x30, [sp, #0x60]
004892e4  ldp        x20, x19, [sp, #0x50]
004892e8  ldp        x22, x21, [sp, #0x40]
004892ec  ldp        x24, x23, [sp, #0x30]
004892f0  ldr        x25, [sp, #0x20]
004892f4  add        sp, sp, #0x70
004892f8  ret        
004892fc  bl         #0x75cd40
00489300  sub        sp, sp, #0x60
00489304  str        x21, [sp, #0x30]
00489308  stp        x20, x19, [sp, #0x40]
0048930c  stp        x29, x30, [sp, #0x50]
00489310  add        x29, sp, #0x50
00489314  mrs        x20, tpidr_el0
00489318  ldr        x8, [x20, #0x28]
0048931c  mov        x19, x0
00489320  str        x8, [sp, #0x28]
00489324  adrp       x8, #0x7aa000
00489328  ldr        x8, [x8, #0x7a8]
0048932c  ldrb       w8, [x8]
00489330  cbz        w8, #0x48936c
00489334  mov        w0, #0x4f
00489338  bl         #0x2fd15c
0048933c  tbz        w0, #0, #0x48936c
00489340  adrp       x8, #0x7aa000
00489344  ldr        x8, [x8, #0x7b0]
00489348  adrp       x2, #0x5d000
0048934c  add        x2, x2, #0x507
00489350  mov        w1, #0x4f
00489354  ldr        x0, [x8]
00489358  mov        w3, #1
0048935c  mov        w4, #0x33
00489360  mov        w5, #0xe
00489364  mov        w6, #0x10
00489368  bl         #0x2fe5e4
0048936c  ldr        x8, [x19, #0x98]
00489370  ldr        w8, [x8, #8]
00489374  sub        w9, w8, #2
00489378  cmp        w9, #2
0048937c  b.hs       #0x4893d0
00489380  adrp       x8, #0xe3000
00489384  ldr        d0, [x8, #0xc68]
00489388  mov        w21, #0xfc
0048938c  add        x1, sp, #0x18
00489390  mov        w2, #9
00489394  mov        x0, x19
00489398  str        d0, [sp, #0x18]
0048939c  strb       w21, [sp, #0x20]
004893a0  bl         #0x48e330
004893a4  adrp       x9, #0x155000
004893a8  ldr        w8, [x19, #0x308]
004893ac  add        x9, x9, #0x792
004893b0  ldr        q0, [x9]
004893b4  mov        x1, sp
004893b8  add        w8, w8, #1
004893bc  str        w8, [x19, #0x308]
004893c0  strb       w21, [sp, #0x10]
004893c4  str        q0, [sp]
004893c8  mov        w2, #0x11
004893cc  b          #0x4893f4
004893d0  cmp        w8, #1
004893d4  b.ne       #0x48940c
004893d8  adrp       x8, #0xe3000
004893dc  ldr        d0, [x8, #0x428]
004893e0  mov        w8, #0xfc10
004893e4  mov        x1, sp
004893e8  mov        w2, #0xa
004893ec  str        d0, [sp]
004893f0  strh       w8, [sp, #8]
004893f4  mov        x0, x19
004893f8  bl         #0x48e330
004893fc  ldr        w8, [x19, #0x308]
00489400  add        w8, w8, #1
00489404  str        w8, [x19, #0x308]
00489408  b          #0x489428
0048940c  adrp       x8, #0x7aa000
00489410  ldr        x8, [x8, #0x7b0]
00489414  adrp       x1, #0xb6000
00489418  add        x1, x1, #0x7b4
0048941c  mov        w2, #0x132f
00489420  ldr        x0, [x8]
00489424  bl         #0x2fd008
00489428  ldr        x8, [x20, #0x28]
0048942c  ldr        x9, [sp, #0x28]
00489430  cmp        x8, x9
00489434  b.ne       #0x48944c
00489438  ldp        x29, x30, [sp, #0x50]
0048943c  ldp        x20, x19, [sp, #0x40]
00489440  ldr        x21, [sp, #0x30]
00489444  add        sp, sp, #0x60
00489448  ret        
0048944c  bl         #0x75cd40
00489450  sub        sp, sp, #0x60
00489454  str        x21, [sp, #0x30]
00489458  stp        x20, x19, [sp, #0x40]
0048945c  stp        x29, x30, [sp, #0x50]
00489460  add        x29, sp, #0x50
00489464  mrs        x21, tpidr_el0
00489468  ldr        x8, [x21, #0x28]
0048946c  mov        x20, x1
00489470  adrp       x1, #0xcc000
00489474  mov        x19, x0
00489478  add        x0, x0, #8
0048947c  add        x1, x1, #0xebc
00489480  mov        x2, x20
00489484  str        x8, [sp, #0x28]
00489488  bl         #0x39bedc
0048948c  ldrb       w8, [x20]
00489490  cmp        w8, #5
00489494  b.eq       #0x48956c
00489498  cmp        w8, #3
0048949c  b.eq       #0x489558
004894a0  cmp        w8, #2
004894a4  b.ne       #0x489598
004894a8  add        x0, x19, #0x2b8
004894ac  mov        w2, #5
004894b0  mov        w4, #0x12c
004894b4  mov        x1, x19
004894b8  mov        w3, wzr
004894bc  strb       wzr, [x19, #0x2fe]
004894c0  bl         #0x3e1844
004894c4  ldr        x0, [x19, #0x90]
004894c8  ldr        x8, [x0]
004894cc  ldr        x8, [x8, #0x48]
004894d0  blr        x8
004894d4  mov        x1, x0
004894d8  mov        x0, sp
004894dc  bl         #0x49538c
004894e0  adrp       x8, #0x7aa000
004894e4  ldr        x8, [x8, #0x7a8]
004894e8  ldrb       w8, [x8]
004894ec  cbz        w8, #0x489518
004894f0  mov        w0, #0xe
004894f4  bl         #0x2fd15c
004894f8  tbz        w0, #0, #0x489518
004894fc  adrp       x8, #0x7aa000
00489500  ldr        x8, [x8, #0x7b0]
00489504  adrp       x2, #0xc8000
00489508  add        x2, x2, #0x946
0048950c  mov        w1, #0xe
00489510  ldr        x0, [x8]
00489514  bl         #0x2fe5e4
00489518  ldr        x0, [sp, #0x18]
0048951c  ldr        x8, [x0]
00489520  ldr        x8, [x8, #0x30]
00489524  blr        x8
00489528  ldr        x8, [x0]
0048952c  ldr        x8, [x8, #0x10]
00489530  blr        x8
00489534  ldr        x8, [x0]
00489538  mov        x1, sp
0048953c  ldr        x8, [x8, #0x90]
00489540  blr        x8
00489544  mov        x0, sp
00489548  bl         #0x495674
0048954c  mov        x0, sp
00489550  bl         #0x495718
00489554  b          #0x4895bc
00489558  mov        w8, #1
0048955c  add        x0, x19, #0x2b8
00489560  strb       w8, [x19, #0x2fe]
00489564  bl         #0x3e1974
00489568  b          #0x4895bc
0048956c  ldr        x0, [x19, #0x98]
00489570  bl         #0x4a8948
00489574  tbnz       w0, #0, #0x489584
00489578  ldr        x0, [x19, #0x98]
0048957c  bl         #0x4a8938
00489580  tbz        w0, #0, #0x4895a4
00489584  adrp       x1, #0x7ab000
00489588  ldr        x1, [x1, #0x6d8]
0048958c  adrp       x2, #0x89000
00489590  add        x2, x2, #0x703
00489594  b          #0x4895b4
00489598  adrp       x0, #0x7ab000
0048959c  ldr        x0, [x0, #0x6e8]
004895a0  b          #0x4895c0
004895a4  adrp       x1, #0x7ab000
004895a8  ldr        x1, [x1, #0x6e0]
004895ac  adrp       x2, #0xbb000
004895b0  add        x2, x2, #0x3a7
004895b4  mov        x0, x19
004895b8  bl         #0x3d4ebc
004895bc  mov        x0, xzr
004895c0  ldr        x8, [x21, #0x28]
004895c4  ldr        x9, [sp, #0x28]
004895c8  cmp        x8, x9
004895cc  b.ne       #0x4895e4
004895d0  ldp        x29, x30, [sp, #0x50]
004895d4  ldp        x20, x19, [sp, #0x40]
004895d8  ldr        x21, [sp, #0x30]
004895dc  add        sp, sp, #0x60
004895e0  ret        
004895e4  bl         #0x75cd40
004895e8  sub        sp, sp, #0x40
004895ec  stp        x20, x19, [sp, #0x20]
004895f0  stp        x29, x30, [sp, #0x30]
004895f4  add        x29, sp, #0x30
004895f8  mrs        x20, tpidr_el0
004895fc  ldr        x8, [x20, #0x28]
00489600  mov        x19, x0
00489604  str        x8, [sp, #0x18]
00489608  adrp       x8, #0x7aa000
0048960c  ldr        x8, [x8, #0x7a8]
00489610  ldrb       w8, [x8]
00489614  cbz        w8, #0x489640
00489618  mov        w0, #0x4f
0048961c  bl         #0x2fd15c
00489620  tbz        w0, #0, #0x489640
00489624  adrp       x8, #0x7aa000
00489628  ldr        x8, [x8, #0x7b0]
0048962c  adrp       x2, #0x78000
00489630  add        x2, x2, #0x268
00489634  mov        w1, #0x4f
00489638  ldr        x0, [x8]
0048963c  bl         #0x2fe5e4
00489640  ldr        x8, [x19, #0x98]
00489644  ldr        w8, [x8, #8]
00489648  sub        w9, w8, #2
0048964c  cmp        w9, #2
00489650  b.hs       #0x489678
00489654  adrp       x8, #0x155000
00489658  add        x8, x8, #0x789
0048965c  ldr        x8, [x8]
00489660  mov        w9, #0xfc
00489664  strb       w9, [sp, #0x10]
00489668  add        x1, sp, #8
0048966c  str        x8, [sp, #8]
00489670  mov        w2, #9
00489674  b          #0x48969c
00489678  cmp        w8, #1
0048967c  b.ne       #0x4896b4
00489680  mov        w9, #0xff
00489684  mov        w8, #0xfc00
00489688  movk       w9, #0xfd, lsl #16
0048968c  add        x1, sp, #8
00489690  mov        w2, #6
00489694  strh       w8, [sp, #0xc]
00489698  str        w9, [sp, #8]
0048969c  mov        x0, x19
004896a0  bl         #0x48e330
004896a4  ldr        w8, [x19, #0x308]
004896a8  add        w8, w8, #1
004896ac  str        w8, [x19, #0x308]
004896b0  b          #0x4896d0
004896b4  adrp       x8, #0x7aa000
004896b8  ldr        x8, [x8, #0x7b0]
004896bc  adrp       x1, #0xb6000
004896c0  add        x1, x1, #0x7b4
004896c4  mov        w2, #0x12ba
004896c8  ldr        x0, [x8]
004896cc  bl         #0x2fd008
004896d0  ldr        x8, [x20, #0x28]
004896d4  ldr        x9, [sp, #0x18]
004896d8  cmp        x8, x9
004896dc  b.ne       #0x4896f0
004896e0  ldp        x29, x30, [sp, #0x30]
004896e4  ldp        x20, x19, [sp, #0x20]
004896e8  add        sp, sp, #0x40
004896ec  ret        
004896f0  bl         #0x75cd40
004896f4  stp        x20, x19, [sp, #-0x20]!
004896f8  stp        x29, x30, [sp, #0x10]
004896fc  add        x29, sp, #0x10
00489700  mov        x20, x1
00489704  adrp       x1, #0x54000
00489708  mov        x19, x0
0048970c  add        x0, x0, #8
00489710  add        x1, x1, #0xe5a
00489714  mov        x2, x20
00489718  bl         #0x39bedc
0048971c  ldrb       w8, [x20]
00489720  adrp       x0, #0x7ab000
00489724  ldr        x0, [x0, #0x6e8]
00489728  sub        w8, w8, #2
0048972c  cmp        w8, #0xa
00489730  b.hi       #0x4899dc
00489734  adrp       x9, #0x154000
00489738  add        x9, x9, #0xdc0
0048973c  adr        x10, #0x48974c
00489740  ldrb       w11, [x9, x8]
00489744  add        x10, x10, x11, lsl #2
00489748  br         x10
0048974c  add        x0, x19, #0x40
00489750  mov        w1, #6
00489754  mov        w2, wzr
00489758  bl         #0x39b9b0
0048975c  b          #0x4899d8
00489760  add        x0, x19, #0x2b8
00489764  bl         #0x3e1974
00489768  b          #0x4899d8
0048976c  ldrb       w8, [x20, #1]
00489770  cmp        w8, #3
00489774  b.lo       #0x48981c
00489778  ldr        x0, [x19, #0x88]
0048977c  ldr        x8, [x0]
00489780  ldr        x8, [x8, #0x10]
00489784  blr        x8
00489788  adrp       x1, #0x7ab000
0048978c  ldr        x1, [x1, #0x6b8]
00489790  adrp       x2, #0xc4000
00489794  add        x2, x2, #0x28f
00489798  b          #0x4899d0
0048979c  mov        x0, x19
004897a0  bl         #0x4899fc
004897a4  ldrb       w3, [x20, #1]
004897a8  add        x0, x19, #0x2b8
004897ac  mov        w2, #5
004897b0  mov        w4, #0x1f4
004897b4  mov        x1, x19
004897b8  bl         #0x3e1844
004897bc  b          #0x4899d8
004897c0  ldrb       w8, [x20, #1]
004897c4  cmp        w8, #0xd
004897c8  b.ne       #0x48988c
004897cc  ldrb       w8, [x19, #0x31c]
004897d0  cmp        w8, #0x95
004897d4  b.ne       #0x489888
004897d8  ldrb       w9, [x19, #0x31d]
004897dc  ldr        w8, [x19, #0x29c]
004897e0  tbnz       w9, #2, #0x489840
004897e4  orr        w8, w8, #0x40000
004897e8  str        w8, [x19, #0x29c]
004897ec  adrp       x8, #0x7aa000
004897f0  ldr        x8, [x8, #0x7a8]
004897f4  ldrb       w8, [x8]
004897f8  cbz        w8, #0x489888
004897fc  mov        w0, #0x4f
00489800  bl         #0x2fd15c
00489804  tbz        w0, #0, #0x489888
00489808  adrp       x8, #0x7aa000
0048980c  ldr        x8, [x8, #0x7b0]
00489810  adrp       x2, #0xc4000
00489814  add        x2, x2, #0x2c7
00489818  b          #0x48987c
0048981c  ldr        w8, [x19, #0x29c]
00489820  add        x0, x19, #0x40
00489824  mov        w1, #6
00489828  and        w8, w8, #0xff81ffff
0048982c  str        w8, [x19, #0x29c]
00489830  ldrb       w8, [x20, #1]
00489834  add        w2, w8, #1
00489838  bl         #0x39b9b0
0048983c  b          #0x4899d8
00489840  orr        w8, w8, #0x20000
00489844  mov        w9, #1
00489848  str        w8, [x19, #0x29c]
0048984c  strb       w9, [x19, #0x2a0]
00489850  adrp       x8, #0x7aa000
00489854  ldr        x8, [x8, #0x7a8]
00489858  ldrb       w8, [x8]
0048985c  cbz        w8, #0x489888
00489860  mov        w0, #0x4f
00489864  bl         #0x2fd15c
00489868  tbz        w0, #0, #0x489888
0048986c  adrp       x8, #0x7aa000
00489870  ldr        x8, [x8, #0x7b0]
00489874  adrp       x2, #0x85000
00489878  add        x2, x2, #0x529
0048987c  ldr        x0, [x8]
00489880  mov        w1, #0x4f
00489884  bl         #0x2fe5e4
00489888  ldrb       w8, [x20, #1]
0048988c  cmp        w8, #0xc
00489890  b.ne       #0x4898f4
00489894  ldrb       w8, [x19, #0x31c]
00489898  cmp        w8, #0x4d
0048989c  b.ne       #0x4898f4
004898a0  ldr        w8, [x19, #0x320]
004898a4  mov        w9, #0xf7
004898a8  and        w9, w8, w9
004898ac  cmp        w9, #0x80
004898b0  b.eq       #0x4898d0
004898b4  cmp        w9, #0x40
004898b8  b.ne       #0x4898f4
004898bc  ldr        w9, [x19, #0x29c]
004898c0  tst        w8, #8
004898c4  mov        w8, #0x400000
004898c8  mov        w10, #0x200000
004898cc  b          #0x4898e8
004898d0  ldr        w9, [x19, #0x29c]
004898d4  tst        w9, #0x600000
004898d8  b.eq       #0x4898f4
004898dc  tst        w8, #8
004898e0  mov        w8, #0x100000
004898e4  mov        w10, #0x80000
004898e8  csel       w8, w10, w8, eq
004898ec  orr        w8, w9, w8
004898f0  str        w8, [x19, #0x29c]
004898f4  ldr        w8, [x19, #0x29c]
004898f8  tbnz       w8, #0x11, #0x489980
004898fc  tbz        w8, #0x12, #0x4899d8
00489900  ldr        x8, [x19, #0x98]
00489904  ldrb       w8, [x8, #0x228]
00489908  cbz        w8, #0x489980
0048990c  adrp       x8, #0x7aa000
00489910  ldr        x8, [x8, #0x7a8]
00489914  ldrb       w8, [x8]
00489918  cbz        w8, #0x489944
0048991c  mov        w0, #0xc
00489920  bl         #0x2fd15c
00489924  tbz        w0, #0, #0x489944
00489928  adrp       x8, #0x7aa000
0048992c  ldr        x8, [x8, #0x7b0]
00489930  adrp       x2, #0xbb000
00489934  add        x2, x2, #0x3ca
00489938  mov        w1, #0xc
0048993c  ldr        x0, [x8]
00489940  bl         #0x2fe5e4
00489944  ldr        x0, [x19, #0x98]
00489948  ldr        x8, [x0]
0048994c  ldr        x8, [x8, #0xf0]
00489950  blr        x8
00489954  tbz        w0, #0, #0x48996c
00489958  ldr        x0, [x19, #0x98]
0048995c  ldr        x8, [x0]
00489960  ldr        x8, [x8, #0x20]
00489964  blr        x8
00489968  tbz        w0, #0, #0x4899e8
0048996c  adrp       x1, #0x7ab000
00489970  ldr        x1, [x1, #0x700]
00489974  adrp       x2, #0x7c000
00489978  add        x2, x2, #0xb0d
0048997c  b          #0x4899d0
00489980  adrp       x8, #0x7aa000
00489984  ldr        x8, [x8, #0x7a8]
00489988  ldrb       w8, [x8]
0048998c  cbz        w8, #0x4899b8
00489990  mov        w0, #0xc
00489994  bl         #0x2fd15c
00489998  tbz        w0, #0, #0x4899b8
0048999c  adrp       x8, #0x7aa000
004899a0  ldr        x8, [x8, #0x7b0]
004899a4  adrp       x2, #0x5d000
004899a8  add        x2, x2, #0x463
004899ac  mov        w1, #0xc
004899b0  ldr        x0, [x8]
004899b4  bl         #0x2fe5e4
004899b8  mov        x0, x19
004899bc  bl         #0x489b08
004899c0  adrp       x1, #0x7ab000
004899c4  ldr        x1, [x1, #0x708]
004899c8  adrp       x2, #0xb6000
004899cc  add        x2, x2, #0x8a1
004899d0  mov        x0, x19
004899d4  bl         #0x3d4ebc
004899d8  mov        x0, xzr
004899dc  ldp        x29, x30, [sp, #0x10]
004899e0  ldp        x20, x19, [sp], #0x20
004899e4  ret        
004899e8  adrp       x1, #0x7ab000
004899ec  ldr        x1, [x1, #0x710]
004899f0  adrp       x2, #0xbb000
004899f4  add        x2, x2, #0x3fc
004899f8  b          #0x4899d0
004899fc  sub        sp, sp, #0x40
00489a00  stp        x20, x19, [sp, #0x20]
00489a04  stp        x29, x30, [sp, #0x30]
00489a08  add        x29, sp, #0x30
00489a0c  mrs        x20, tpidr_el0
00489a10  ldr        x8, [x20, #0x28]
00489a14  mov        x19, x0
00489a18  str        x8, [sp, #0x18]
00489a1c  adrp       x8, #0x7aa000
00489a20  ldr        x8, [x8, #0x7a8]
00489a24  ldrb       w8, [x8]
00489a28  cbz        w8, #0x489a54
00489a2c  mov        w0, #0x4f
00489a30  bl         #0x2fd15c
00489a34  tbz        w0, #0, #0x489a54
00489a38  adrp       x8, #0x7aa000
00489a3c  ldr        x8, [x8, #0x7b0]
00489a40  adrp       x2, #0x5d000
00489a44  add        x2, x2, #0x4df
00489a48  mov        w1, #0x4f
00489a4c  ldr        x0, [x8]
00489a50  bl         #0x2fe5e4
00489a54  ldr        x8, [x19, #0x98]
00489a58  ldr        w8, [x8, #8]
00489a5c  sub        w9, w8, #2
00489a60  cmp        w9, #2
00489a64  b.hs       #0x489a8c
00489a68  adrp       x8, #0x155000
00489a6c  add        x8, x8, #0x680
00489a70  ldr        x8, [x8]
00489a74  mov        w9, #0xfc
00489a78  strb       w9, [sp, #0x10]
00489a7c  add        x1, sp, #8
00489a80  str        x8, [sp, #8]
00489a84  mov        w2, #9
00489a88  b          #0x489ab0
00489a8c  cmp        w8, #1
00489a90  b.ne       #0x489ac8
00489a94  mov        w9, #0xff
00489a98  mov        w8, #0xfc95
00489a9c  movk       w9, #0x1ffd, lsl #16
00489aa0  add        x1, sp, #8
00489aa4  mov        w2, #6
00489aa8  strh       w8, [sp, #0xc]
00489aac  str        w9, [sp, #8]
00489ab0  mov        x0, x19
00489ab4  bl         #0x48e330
00489ab8  ldr        w8, [x19, #0x308]
00489abc  add        w8, w8, #1
00489ac0  str        w8, [x19, #0x308]
00489ac4  b          #0x489ae4
00489ac8  adrp       x8, #0x7aa000
00489acc  ldr        x8, [x8, #0x7b0]
00489ad0  adrp       x1, #0xb6000
00489ad4  add        x1, x1, #0x7b4
00489ad8  mov        w2, #0x1216
00489adc  ldr        x0, [x8]
00489ae0  bl         #0x2fd008
00489ae4  ldr        x8, [x20, #0x28]
00489ae8  ldr        x9, [sp, #0x18]
00489aec  cmp        x8, x9
00489af0  b.ne       #0x489b04
00489af4  ldp        x29, x30, [sp, #0x30]
00489af8  ldp        x20, x19, [sp, #0x20]
00489afc  add        sp, sp, #0x40
00489b00  ret        
00489b04  bl         #0x75cd40
00489b08  sub        sp, sp, #0x40
00489b0c  stp        x20, x19, [sp, #0x20]
00489b10  stp        x29, x30, [sp, #0x30]
00489b14  add        x29, sp, #0x30
00489b18  mrs        x20, tpidr_el0
00489b1c  ldr        x8, [x20, #0x28]
00489b20  mov        x19, x0
00489b24  str        x8, [sp, #0x18]
00489b28  adrp       x8, #0x7aa000
00489b2c  ldr        x8, [x8, #0x7a8]
00489b30  ldrb       w8, [x8]
00489b34  cbz        w8, #0x489b60
00489b38  mov        w0, #0x4f
00489b3c  bl         #0x2fd15c
00489b40  tbz        w0, #0, #0x489b60
00489b44  adrp       x8, #0x7aa000
00489b48  ldr        x8, [x8, #0x7b0]
00489b4c  adrp       x2, #0x73000
00489b50  add        x2, x2, #0x3d2
00489b54  mov        w1, #0x4f
00489b58  ldr        x0, [x8]
00489b5c  bl         #0x2fe5e4
00489b60  ldr        x8, [x19, #0x98]
00489b64  ldr        w8, [x8, #8]
00489b68  sub        w9, w8, #2
00489b6c  cmp        w9, #2
00489b70  b.hs       #0x489b98
00489b74  adrp       x8, #0x155000
00489b78  add        x8, x8, #0x776
00489b7c  ldr        x8, [x8]
00489b80  mov        w9, #0xfc
00489b84  add        x1, sp, #8
00489b88  mov        w2, #9
00489b8c  strb       w9, [sp, #0x10]
00489b90  str        x8, [sp, #8]
00489b94  b          #0x489bc0
00489b98  cmp        w8, #1
00489b9c  b.ne       #0x489bd8
00489ba0  adrp       x8, #0x155000
00489ba4  add        x8, x8, #0x77f
00489ba8  ldr        x8, [x8]
00489bac  mov        w9, #0xfcff
00489bb0  strh       w9, [sp, #0x10]
00489bb4  add        x1, sp, #8
00489bb8  str        x8, [sp, #8]
00489bbc  mov        w2, #0xa
00489bc0  mov        x0, x19
00489bc4  bl         #0x48e330
00489bc8  ldr        w8, [x19, #0x308]
00489bcc  add        w8, w8, #1
00489bd0  str        w8, [x19, #0x308]
00489bd4  b          #0x489bf4
00489bd8  adrp       x8, #0x7aa000
00489bdc  ldr        x8, [x8, #0x7b0]
00489be0  adrp       x1, #0xb6000
00489be4  add        x1, x1, #0x7b4
00489be8  mov        w2, #0x129d
00489bec  ldr        x0, [x8]
00489bf0  bl         #0x2fd008
00489bf4  ldr        x8, [x20, #0x28]
00489bf8  ldr        x9, [sp, #0x18]
00489bfc  cmp        x8, x9
00489c00  b.ne       #0x489c14
00489c04  ldp        x29, x30, [sp, #0x30]
00489c08  ldp        x20, x19, [sp, #0x20]
00489c0c  add        sp, sp, #0x40
00489c10  ret        
00489c14  bl         #0x75cd40
00489c18  sub        sp, sp, #0x70
00489c1c  str        x23, [sp, #0x30]
00489c20  stp        x22, x21, [sp, #0x40]
00489c24  stp        x20, x19, [sp, #0x50]
00489c28  stp        x29, x30, [sp, #0x60]
00489c2c  add        x29, sp, #0x60
00489c30  mrs        x22, tpidr_el0
00489c34  ldr        x8, [x22, #0x28]
00489c38  mov        x20, x1
00489c3c  adrp       x1, #0xad000
00489c40  mov        x19, x0
00489c44  add        x0, x0, #8
00489c48  add        x1, x1, #0x457
00489c4c  mov        x2, x20
00489c50  str        x8, [sp, #0x28]
00489c54  bl         #0x39bedc
00489c58  ldrb       w8, [x20]
00489c5c  adrp       x0, #0x7ab000
00489c60  ldr        x0, [x0, #0x718]
00489c64  sub        w8, w8, #2
00489c68  cmp        w8, #6
00489c6c  b.hi       #0x48a0a4
00489c70  adrp       x9, #0x154000
00489c74  add        x9, x9, #0xdcc
00489c78  adr        x10, #0x489c88
00489c7c  ldrh       w11, [x9, x8, lsl #1]
00489c80  add        x10, x10, x11, lsl #2
00489c84  br         x10
00489c88  ldr        w8, [x19, #0x300]
00489c8c  add        x0, x19, #0x2b8
00489c90  mov        w2, #6
00489c94  add        w4, w8, #0x1f4
00489c98  b          #0x489ea4
00489c9c  adrp       x8, #0x7aa000
00489ca0  ldr        x8, [x8, #0x7a8]
00489ca4  ldrb       w8, [x8]
00489ca8  cbz        w8, #0x489ce0
00489cac  mov        w0, #0xb
00489cb0  bl         #0x2fd15c
00489cb4  tbz        w0, #0, #0x489ce0
00489cb8  adrp       x9, #0x7aa000
00489cbc  ldr        x8, [x19, #0x98]
00489cc0  ldr        x9, [x9, #0x7b0]
00489cc4  adrp       x2, #0xd1000
00489cc8  add        x2, x2, #0x2d7
00489ccc  ldrb       w3, [x8, #0x227]
00489cd0  ldr        x0, [x9]
00489cd4  ldrb       w4, [x8, #0x228]
00489cd8  mov        w1, #0xb
00489cdc  bl         #0x2fe5e4
00489ce0  ldr        x0, [x19, #0x88]
00489ce4  ldr        x8, [x0]
00489ce8  ldr        x8, [x8, #0x10]
00489cec  b          #0x48a084
00489cf0  add        x0, x19, #0x2b8
00489cf4  bl         #0x3e1974
00489cf8  b          #0x48a0a0
00489cfc  ldrb       w8, [x20, #1]
00489d00  cmp        w8, #3
00489d04  b.hi       #0x489e94
00489d08  ldr        x0, [x19, #0x90]
00489d0c  ldr        x8, [x0]
00489d10  ldr        x8, [x8, #0x48]
00489d14  blr        x8
00489d18  mov        x1, x0
00489d1c  mov        x0, sp
00489d20  bl         #0x49538c
00489d24  adrp       x21, #0x7aa000
00489d28  ldr        x21, [x21, #0x7a8]
00489d2c  ldrb       w8, [x21]
00489d30  cbz        w8, #0x489d64
00489d34  mov        w0, #0xc
00489d38  bl         #0x2fd15c
00489d3c  tbz        w0, #0, #0x489d64
00489d40  adrp       x8, #0x7aa000
00489d44  ldr        x8, [x8, #0x7b0]
00489d48  ldrb       w9, [x20, #1]
00489d4c  adrp       x2, #0xbb000
00489d50  add        x2, x2, #0x420
00489d54  ldr        x0, [x8]
00489d58  add        w3, w9, #1
00489d5c  mov        w1, #0xc
00489d60  bl         #0x2fe5e4
00489d64  ldr        x0, [sp, #0x18]
00489d68  ldr        x8, [x0]
00489d6c  ldr        x8, [x8, #0x30]
00489d70  blr        x8
00489d74  ldr        x8, [x0]
00489d78  ldr        x8, [x8, #0x10]
00489d7c  blr        x8
00489d80  ldr        x8, [x0]
00489d84  mov        x1, sp
00489d88  ldr        x8, [x8, #0x10]
00489d8c  blr        x8
00489d90  mov        x0, sp
00489d94  bl         #0x495674
00489d98  ldrb       w8, [x20, #1]
00489d9c  cmp        w8, #2
00489da0  b.lo       #0x489de8
00489da4  ldrb       w8, [x21]
00489da8  cbz        w8, #0x489ddc
00489dac  mov        w0, #0xc
00489db0  bl         #0x2fd15c
00489db4  tbz        w0, #0, #0x489ddc
00489db8  adrp       x8, #0x7aa000
00489dbc  ldr        x8, [x8, #0x7b0]
00489dc0  ldrb       w9, [x20, #1]
00489dc4  adrp       x2, #0xcc000
00489dc8  add        x2, x2, #0xf1d
00489dcc  ldr        x0, [x8]
00489dd0  sub        w3, w9, #1
00489dd4  mov        w1, #0xc
00489dd8  bl         #0x2fe5e4
00489ddc  mov        x0, x19
00489de0  bl         #0x489b08
00489de4  ldrb       w8, [x20, #1]
00489de8  ldr        w9, [x19, #0x300]
00489dec  mov        w10, #0x12c
00489df0  add        w3, w8, #1
00489df4  add        x0, x19, #0x2b8
00489df8  madd       w8, w8, w10, w9
00489dfc  add        w4, w8, #0x32
00489e00  mov        w2, #6
00489e04  mov        x1, x19
00489e08  bl         #0x3e1844
00489e0c  mov        x0, sp
00489e10  bl         #0x495718
00489e14  b          #0x48a0a0
00489e18  ldrb       w8, [x20, #1]
00489e1c  cmp        w8, #3
00489e20  b.ne       #0x489eb4
00489e24  ldr        w8, [x19, #0x29c]
00489e28  add        x0, x19, #0x290
00489e2c  mov        w1, #0x11
00489e30  orr        w8, w8, #8
00489e34  str        w8, [x19, #0x29c]
00489e38  bl         #0x30c5ec
00489e3c  tbz        w0, #0, #0x489fbc
00489e40  ldr        x0, [x19, #0x98]
00489e44  ldr        x8, [x0]
00489e48  ldr        x8, [x8, #0xe8]
00489e4c  blr        x8
00489e50  ldr        x8, [x19, #0x98]
00489e54  tbz        w0, #0, #0x489ef4
00489e58  ldr        x9, [x8]
00489e5c  mov        x0, x8
00489e60  ldr        x9, [x9, #0x2d8]
00489e64  blr        x9
00489e68  cmp        w0, #0x81
00489e6c  b.eq       #0x489fbc
00489e70  adrp       x8, #0x7aa000
00489e74  ldr        x8, [x8, #0x7b0]
00489e78  adrp       x1, #0xb6000
00489e7c  adrp       x3, #0xc8000
00489e80  add        x1, x1, #0x7b4
00489e84  ldr        x0, [x8]
00489e88  add        x3, x3, #0x981
00489e8c  mov        w2, #0x7e5
00489e90  b          #0x489fb8
00489e94  ldr        w8, [x19, #0x300]
00489e98  add        x0, x19, #0x2b8
00489e9c  mov        w2, #5
00489ea0  add        w4, w8, #0x3e8
00489ea4  mov        x1, x19
00489ea8  mov        w3, wzr
00489eac  bl         #0x3e1844
00489eb0  b          #0x48a0a0
00489eb4  adrp       x8, #0x7aa000
00489eb8  ldr        x8, [x8, #0x7a8]
00489ebc  ldrb       w8, [x8]
00489ec0  cbz        w8, #0x48a0a0
00489ec4  mov        w0, #0xc
00489ec8  bl         #0x2fd15c
00489ecc  tbz        w0, #0, #0x48a0a0
00489ed0  adrp       x8, #0x7aa000
00489ed4  ldr        x8, [x8, #0x7b0]
00489ed8  ldrb       w3, [x20, #1]
00489edc  adrp       x2, #0xdf000
00489ee0  add        x2, x2, #0x6f5
00489ee4  ldr        x0, [x8]
00489ee8  mov        w1, #0xc
00489eec  bl         #0x2fe5e4
00489ef0  b          #0x48a0a0
00489ef4  ldr        x9, [x8]
00489ef8  mov        x0, x8
00489efc  ldr        x9, [x9, #0xe0]
00489f00  blr        x9
00489f04  ldr        x8, [x19, #0x98]
00489f08  tbz        w0, #0, #0x489f48
00489f0c  ldr        x9, [x8]
00489f10  mov        x0, x8
00489f14  ldr        x9, [x9, #0x2d8]
00489f18  blr        x9
00489f1c  cmp        w0, #0x81
00489f20  b.eq       #0x489fbc
00489f24  adrp       x8, #0x7aa000
00489f28  ldr        x8, [x8, #0x7b0]
00489f2c  adrp       x1, #0xb6000
00489f30  adrp       x3, #0xc8000
00489f34  add        x1, x1, #0x7b4
00489f38  ldr        x0, [x8]
00489f3c  add        x3, x3, #0x981
00489f40  mov        w2, #0x7e9
00489f44  b          #0x489fb8
00489f48  ldr        x9, [x8]
00489f4c  mov        x0, x8
00489f50  ldr        x9, [x9, #0xf0]
00489f54  blr        x9
00489f58  tbz        w0, #0, #0x489f98
00489f5c  ldr        x0, [x19, #0x98]
00489f60  ldr        x8, [x0]
00489f64  ldr        x8, [x8, #0x2d8]
00489f68  blr        x8
00489f6c  cmp        w0, #0x84
00489f70  b.eq       #0x489fbc
00489f74  adrp       x8, #0x7aa000
00489f78  ldr        x8, [x8, #0x7b0]
00489f7c  adrp       x1, #0xb6000
00489f80  adrp       x3, #0xc8000
00489f84  add        x1, x1, #0x7b4
00489f88  ldr        x0, [x8]
00489f8c  add        x3, x3, #0x981
00489f90  mov        w2, #0x7ed
00489f94  b          #0x489fb8
00489f98  adrp       x8, #0x7aa000
00489f9c  ldr        x8, [x8, #0x7b0]
00489fa0  adrp       x1, #0xb6000
00489fa4  adrp       x3, #0xd1000
00489fa8  add        x1, x1, #0x7b4
00489fac  ldr        x0, [x8]
00489fb0  add        x3, x3, #0x357
00489fb4  mov        w2, #0x7f1
00489fb8  bl         #0x2fe71c
00489fbc  ldr        x0, [x19, #0x98]
00489fc0  bl         #0x4a71d8
00489fc4  ldr        x8, [x19, #0x98]
00489fc8  mov        w20, w0
00489fcc  mov        x1, xzr
00489fd0  mov        w2, wzr
00489fd4  ldr        x9, [x8]
00489fd8  mov        x0, x8
00489fdc  ldr        x9, [x9, #0xb8]
00489fe0  blr        x9
00489fe4  adrp       x23, #0x7aa000
00489fe8  ldr        x23, [x23, #0x7a8]
00489fec  ldrb       w8, [x23]
00489ff0  cbz        w8, #0x48a040
00489ff4  mov        w0, #0xc
00489ff8  bl         #0x2fd15c
00489ffc  tbz        w0, #0, #0x48a040
0048a000  ldr        x0, [x19, #0x98]
0048a004  adrp       x9, #0x7aa000
0048a008  ldr        x8, [x0]
0048a00c  ldr        x9, [x9, #0x7b0]
0048a010  ldr        x8, [x8, #0x2d8]
0048a014  ldr        x21, [x9]
0048a018  blr        x8
0048a01c  ldr        x8, [x19, #0x98]
0048a020  adrp       x2, #0x92000
0048a024  mov        w4, w0
0048a028  add        x2, x2, #0x7d9
0048a02c  ldrb       w5, [x8, #0x14]
0048a030  mov        w1, #0xc
0048a034  mov        x0, x21
0048a038  mov        w3, w20
0048a03c  bl         #0x2fe5e4
0048a040  ldrb       w8, [x19, #0x2e8]
0048a044  cbz        w8, #0x48a0cc
0048a048  ldrb       w8, [x23]
0048a04c  cbz        w8, #0x48a078
0048a050  mov        w0, #0xc
0048a054  bl         #0x2fd15c
0048a058  tbz        w0, #0, #0x48a078
0048a05c  adrp       x8, #0x7aa000
0048a060  ldr        x8, [x8, #0x7b0]
0048a064  adrp       x2, #0xb6000
0048a068  add        x2, x2, #0x8e6
0048a06c  mov        w1, #0xc
0048a070  ldr        x0, [x8]
0048a074  bl         #0x2fe5e4
0048a078  ldr        x0, [x19, #0x88]
0048a07c  ldr        x8, [x0]
0048a080  ldr        x8, [x8, #0x18]
0048a084  blr        x8
0048a088  adrp       x1, #0x7ab000
0048a08c  ldr        x1, [x1, #0x6b8]
0048a090  adrp       x2, #0xc4000
0048a094  add        x2, x2, #0x28f
0048a098  mov        x0, x19
0048a09c  bl         #0x3d4ebc
0048a0a0  mov        x0, xzr
0048a0a4  ldr        x8, [x22, #0x28]
0048a0a8  ldr        x9, [sp, #0x28]
0048a0ac  cmp        x8, x9
0048a0b0  b.ne       #0x48a0e0
0048a0b4  ldp        x29, x30, [sp, #0x60]
0048a0b8  ldp        x20, x19, [sp, #0x50]
0048a0bc  ldp        x22, x21, [sp, #0x40]
0048a0c0  ldr        x23, [sp, #0x30]
0048a0c4  add        sp, sp, #0x70
0048a0c8  ret        
0048a0cc  adrp       x1, #0x7ab000
0048a0d0  ldr        x1, [x1, #0x720]
0048a0d4  adrp       x2, #0x78000
0048a0d8  add        x2, x2, #0x1f0
0048a0dc  b          #0x48a098
0048a0e0  bl         #0x75cd40
0048a0e4  sub        sp, sp, #0x50
0048a0e8  str        x21, [sp, #0x20]
0048a0ec  stp        x20, x19, [sp, #0x30]
0048a0f0  stp        x29, x30, [sp, #0x40]
0048a0f4  add        x29, sp, #0x40
0048a0f8  mrs        x21, tpidr_el0
0048a0fc  ldr        x8, [x21, #0x28]
0048a100  mov        x20, x1
0048a104  adrp       x1, #0xa9000
0048a108  mov        x19, x0
0048a10c  add        x0, x0, #8
0048a110  add        x1, x1, #0x2b
0048a114  mov        x2, x20
0048a118  str        x8, [sp, #0x18]
0048a11c  bl         #0x39bedc
0048a120  ldrb       w8, [x20]
0048a124  adrp       x0, #0x7ab000
0048a128  ldr        x0, [x0, #0x6e8]
0048a12c  sub        w8, w8, #2
0048a130  cmp        w8, #0xa
0048a134  b.hi       #0x48a2e4
0048a138  adrp       x9, #0x154000
0048a13c  add        x9, x9, #0xdda
0048a140  adr        x10, #0x48a150
0048a144  ldrb       w11, [x9, x8]
0048a148  add        x10, x10, x11, lsl #2
0048a14c  br         x10
0048a150  ldr        x0, [x19, #0x98]
0048a154  ldr        x8, [x0]
0048a158  ldr        x8, [x8, #0xf0]
0048a15c  blr        x8
0048a160  tbnz       w0, #0, #0x48a180
0048a164  adrp       x8, #0x7aa000
0048a168  ldr        x8, [x8, #0x7b0]
0048a16c  adrp       x1, #0xb6000
0048a170  add        x1, x1, #0x7b4
0048a174  mov        w2, #0x6f0
0048a178  ldr        x0, [x8]
0048a17c  bl         #0x2fd008
0048a180  ldr        x0, [x19, #0x98]
0048a184  ldr        x8, [x0]
0048a188  ldr        x8, [x8, #0xf0]
0048a18c  blr        x8
0048a190  tbnz       w0, #0, #0x48a1b0
0048a194  adrp       x8, #0x7aa000
0048a198  ldr        x8, [x8, #0x7b0]
0048a19c  adrp       x1, #0xb6000
0048a1a0  add        x1, x1, #0x7b4
0048a1a4  mov        w2, #0x1167
0048a1a8  ldr        x0, [x8]
0048a1ac  bl         #0x2fd008
0048a1b0  adrp       x8, #0xe4000
0048a1b4  ldr        d0, [x8, #0x128]
0048a1b8  mov        w8, #0xfc
0048a1bc  add        x1, sp, #8
0048a1c0  mov        w2, #9
0048a1c4  mov        x0, x19
0048a1c8  str        d0, [sp, #8]
0048a1cc  strb       w8, [sp, #0x10]
0048a1d0  bl         #0x48e330
0048a1d4  ldr        w8, [x19, #0x308]
0048a1d8  mov        w9, #1
0048a1dc  strb       w9, [x19, #0x2e9]
0048a1e0  add        w8, w8, #1
0048a1e4  str        w8, [x19, #0x308]
0048a1e8  adrp       x8, #0x7aa000
0048a1ec  ldr        x8, [x8, #0x7a8]
0048a1f0  ldrb       w8, [x8]
0048a1f4  cbz        w8, #0x48a220
0048a1f8  mov        w0, #0x4f
0048a1fc  bl         #0x2fd15c
0048a200  tbz        w0, #0, #0x48a220
0048a204  adrp       x8, #0x7aa000
0048a208  ldr        x8, [x8, #0x7b0]
0048a20c  adrp       x2, #0xc4000
0048a210  add        x2, x2, #0x2ef
0048a214  mov        w1, #0x4f
0048a218  ldr        x0, [x8]
0048a21c  bl         #0x2fe5e4
0048a220  add        x0, x19, #0x2b8
0048a224  mov        w2, #5
0048a228  mov        w4, #0x1f4
0048a22c  mov        x1, x19
0048a230  mov        w3, wzr
0048a234  bl         #0x3e1844
0048a238  b          #0x48a2e0
0048a23c  adrp       x8, #0x7aa000
0048a240  ldr        x8, [x8, #0x7a8]
0048a244  ldrb       w8, [x8]
0048a248  cbz        w8, #0x48a2c8
0048a24c  mov        w0, #0xc
0048a250  bl         #0x2fd15c
0048a254  tbz        w0, #0, #0x48a2c8
0048a258  adrp       x8, #0x7aa000
0048a25c  ldr        x8, [x8, #0x7b0]
0048a260  adrp       x2, #0x59000
0048a264  add        x2, x2, #0xac
0048a268  mov        w1, #0xc
0048a26c  b          #0x48a2c0
0048a270  add        x0, x19, #0x2b8
0048a274  bl         #0x3e1974
0048a278  b          #0x48a2e0
0048a27c  ldrb       w8, [x20, #1]
0048a280  cmp        w8, #0x19
0048a284  b.ne       #0x48a2e0
0048a288  mov        w8, #1
0048a28c  strb       w8, [x19, #0x2e9]
0048a290  adrp       x8, #0x7aa000
0048a294  ldr        x8, [x8, #0x7a8]
0048a298  ldrb       w8, [x8]
0048a29c  cbz        w8, #0x48a2c8
0048a2a0  mov        w0, #0x4f
0048a2a4  bl         #0x2fd15c
0048a2a8  tbz        w0, #0, #0x48a2c8
0048a2ac  adrp       x8, #0x7aa000
0048a2b0  ldr        x8, [x8, #0x7b0]
0048a2b4  adrp       x2, #0xa4000
0048a2b8  add        x2, x2, #0xa3a
0048a2bc  mov        w1, #0x4f
0048a2c0  ldr        x0, [x8]
0048a2c4  bl         #0x2fe5e4
0048a2c8  adrp       x1, #0x7ab000
0048a2cc  ldr        x1, [x1, #0x700]
0048a2d0  adrp       x2, #0x7c000
0048a2d4  add        x2, x2, #0xb0d
0048a2d8  mov        x0, x19
0048a2dc  bl         #0x3d4ebc
0048a2e0  mov        x0, xzr
0048a2e4  ldr        x8, [x21, #0x28]
0048a2e8  ldr        x9, [sp, #0x18]
0048a2ec  cmp        x8, x9
0048a2f0  b.ne       #0x48a308
0048a2f4  ldp        x29, x30, [sp, #0x40]
0048a2f8  ldp        x20, x19, [sp, #0x30]
0048a2fc  ldr        x21, [sp, #0x20]
0048a300  add        sp, sp, #0x50
0048a304  ret        
0048a308  bl         #0x75cd40
0048a30c  str        x25, [sp, #-0x50]!
0048a310  stp        x24, x23, [sp, #0x10]
0048a314  stp        x22, x21, [sp, #0x20]
0048a318  stp        x20, x19, [sp, #0x30]
0048a31c  stp        x29, x30, [sp, #0x40]
0048a320  add        x29, sp, #0x40
0048a324  mov        x20, x1
0048a328  adrp       x1, #0xad000
0048a32c  mov        x19, x0
0048a330  add        x0, x0, #8
0048a334  add        x1, x1, #0x3ff
0048a338  mov        x2, x20
0048a33c  bl         #0x39bedc
0048a340  ldrb       w8, [x20]
0048a344  cmp        w8, #3
0048a348  b.eq       #0x48a390
0048a34c  cmp        w8, #2
0048a350  b.eq       #0x48a3e8
0048a354  cmp        w8, #1
0048a358  b.ne       #0x48a42c
0048a35c  ldrb       w8, [x19, #0x2a2]
0048a360  cbz        w8, #0x48a5f4
0048a364  adrp       x8, #0x7aa000
0048a368  ldr        x8, [x8, #0x7b0]
0048a36c  adrp       x1, #0xb6000
0048a370  adrp       x3, #0xbf000
0048a374  add        x1, x1, #0x7b4
0048a378  ldr        x0, [x8]
0048a37c  add        x3, x3, #0xeda
0048a380  mov        w2, #0x57d
0048a384  bl         #0x2fe71c
0048a388  mov        x0, xzr
0048a38c  b          #0x48a6cc
0048a390  adrp       x20, #0x7aa000
0048a394  ldr        x20, [x20, #0x7a8]
0048a398  ldrb       w8, [x20]
0048a39c  cbz        w8, #0x48a67c
0048a3a0  mov        w0, #0x4f
0048a3a4  bl         #0x2fd15c
0048a3a8  tbnz       w0, #0, #0x48a684
0048a3ac  ldrb       w8, [x20]
0048a3b0  mov        w9, #1
0048a3b4  strb       w9, [x19, #0x2fd]
0048a3b8  cbz        w8, #0x48a684
0048a3bc  mov        w0, #0xc
0048a3c0  bl         #0x2fd15c
0048a3c4  tbz        w0, #0, #0x48a684
0048a3c8  adrp       x8, #0x7aa000
0048a3cc  ldr        x8, [x8, #0x7b0]
0048a3d0  adrp       x2, #0x9f000
0048a3d4  add        x2, x2, #0xe7b
0048a3d8  mov        w1, #0xc
0048a3dc  ldr        x0, [x8]
0048a3e0  bl         #0x2fe5e4
0048a3e4  b          #0x48a684
0048a3e8  ldr        x0, [x19, #0x98]
0048a3ec  bl         #0x4a71d8
0048a3f0  mov        w8, #5
0048a3f4  movk       w8, #0x3002, lsl #16
0048a3f8  cmp        w0, w8
0048a3fc  b.ne       #0x48a438
0048a400  ldr        x0, [x19, #0x98]
0048a404  ldr        x8, [x0]
0048a408  ldr        x8, [x8, #0xa8]
0048a40c  blr        x8
0048a410  ldr        x8, [x19, #0x98]
0048a414  mov        w20, w0
0048a418  mov        x0, x8
0048a41c  bl         #0x4a71d8
0048a420  cmp        w20, w0
0048a424  cset       w23, eq
0048a428  b          #0x48a43c
0048a42c  adrp       x0, #0x7ab000
0048a430  ldr        x0, [x0, #0x6e8]
0048a434  b          #0x48a6cc
0048a438  mov        w23, wzr
0048a43c  ldr        x0, [x19, #0x98]
0048a440  ldr        x8, [x0]
0048a444  ldr        x8, [x8, #0xf0]
0048a448  blr        x8
0048a44c  ldr        x8, [x19, #0x98]
0048a450  tbz        w0, #0, #0x48a470
0048a454  ldrb       w9, [x8, #0x227]
0048a458  ldrb       w10, [x8, #0x22b]
0048a45c  cmp        w9, #0
0048a460  cset       w24, ne
0048a464  cmp        w10, #0
0048a468  cset       w20, ne
0048a46c  b          #0x48a478
0048a470  mov        w24, wzr
0048a474  mov        w20, wzr
0048a478  ldr        x9, [x8]
0048a47c  mov        x0, x8
0048a480  ldr        x9, [x9, #0xf0]
0048a484  blr        x9
0048a488  tbz        w0, #0, #0x48a4b0
0048a48c  ldrb       w8, [x19, #0x2ff]
0048a490  mov        w22, #0x3fc
0048a494  cbz        w8, #0x48a4b4
0048a498  ldr        x8, [x19, #0x98]
0048a49c  ldrb       w8, [x8, #0x227]
0048a4a0  cmp        w8, #0
0048a4a4  mov        w8, #0x1000
0048a4a8  csel       w22, w22, w8, eq
0048a4ac  b          #0x48a4b4
0048a4b0  mov        w22, #0x3fc
0048a4b4  ldr        x0, [x19, #0x98]
0048a4b8  add        x21, x19, #0xe0
0048a4bc  bl         #0x4a71d8
0048a4c0  ldr        x8, [x19, #0x98]
0048a4c4  mov        w1, w0
0048a4c8  orr        w3, w23, w24
0048a4cc  mov        x0, x21
0048a4d0  ldr        w4, [x8, #8]
0048a4d4  mov        w2, w22
0048a4d8  mov        w5, w20
0048a4dc  bl         #0x4be14c
0048a4e0  tbnz       w0, #0, #0x48a500
0048a4e4  adrp       x8, #0x7aa000
0048a4e8  ldr        x8, [x8, #0x7b0]
0048a4ec  adrp       x1, #0xb6000
0048a4f0  add        x1, x1, #0x7b4
0048a4f4  mov        w2, #0x5a9
0048a4f8  ldr        x0, [x8]
0048a4fc  bl         #0x2fd008
0048a500  adrp       x25, #0x7aa000
0048a504  ldr        x25, [x25, #0x7a8]
0048a508  ldrb       w8, [x25]
0048a50c  cbz        w8, #0x48a564
0048a510  mov        w0, #0xc
0048a514  bl         #0x2fd15c
0048a518  tbz        w0, #0, #0x48a564
0048a51c  adrp       x8, #0x7aa000
0048a520  ldr        x8, [x8, #0x7b0]
0048a524  adrp       x9, #0x9b000
0048a528  add        x9, x9, #0x80b
0048a52c  cmp        w24, #0
0048a530  ldr        x20, [x8]
0048a534  adrp       x8, #0xd5000
0048a538  add        x8, x8, #0x5ce
0048a53c  mov        x0, x21
0048a540  csel       x22, x9, x8, ne
0048a544  bl         #0x4be750
0048a548  adrp       x2, #0xb6000
0048a54c  mov        x4, x0
0048a550  add        x2, x2, #0x8c4
0048a554  mov        w1, #0xc
0048a558  mov        x0, x20
0048a55c  mov        x3, x22
0048a560  bl         #0x2fe5e4
0048a564  cbz        w23, #0x48a598
0048a568  ldrb       w8, [x25]
0048a56c  cbz        w8, #0x48a6c0
0048a570  mov        w0, #0xc
0048a574  bl         #0x2fd15c
0048a578  tbz        w0, #0, #0x48a598
0048a57c  adrp       x8, #0x7aa000
0048a580  ldr        x8, [x8, #0x7b0]
0048a584  adrp       x2, #0x78000
0048a588  add        x2, x2, #0x18e
0048a58c  mov        w1, #0xc
0048a590  ldr        x0, [x8]
0048a594  bl         #0x2fe5e4
0048a598  ldrb       w8, [x25]
0048a59c  strb       wzr, [x19, #0x2fa]
0048a5a0  cbz        w8, #0x48a6c4
0048a5a4  mov        w0, #0x4f
0048a5a8  bl         #0x2fd15c
0048a5ac  tbnz       w0, #0, #0x48a5ec
0048a5b0  ldrb       w8, [x25]
0048a5b4  strb       wzr, [x19, #0x2fd]
0048a5b8  cbz        w8, #0x48a5ec
0048a5bc  mov        w0, #0xc
0048a5c0  bl         #0x2fd15c
0048a5c4  tbz        w0, #0, #0x48a5ec
0048a5c8  adrp       x8, #0x7aa000
0048a5cc  ldr        x8, [x8, #0x7b0]
0048a5d0  adrp       x2, #0x8e000
0048a5d4  add        x2, x2, #0x55d
0048a5d8  mov        w1, #0xc
0048a5dc  ldr        x0, [x8]
0048a5e0  bl         #0x2fe5e4
0048a5e4  mov        x0, xzr
0048a5e8  b          #0x48a6cc
0048a5ec  mov        x0, xzr
0048a5f0  b          #0x48a6cc
0048a5f4  ldr        x0, [x19, #0x98]
0048a5f8  ldr        x8, [x0]
0048a5fc  ldr        x8, [x8, #0xf0]
0048a600  blr        x8
0048a604  tbz        w0, #0, #0x48a690
0048a608  ldr        x8, [x19, #0x98]
0048a60c  ldrb       w8, [x8, #0x227]
0048a610  cbz        w8, #0x48a690
0048a614  ldrb       w8, [x19, #0x2ff]
0048a618  cbz        w8, #0x48a690
0048a61c  adrp       x8, #0x7aa000
0048a620  ldr        x8, [x8, #0x7a8]
0048a624  ldrb       w8, [x8]
0048a628  cbz        w8, #0x48a654
0048a62c  mov        w0, #0xc
0048a630  bl         #0x2fd15c
0048a634  tbz        w0, #0, #0x48a654
0048a638  adrp       x8, #0x7aa000
0048a63c  ldr        x8, [x8, #0x7b0]
0048a640  adrp       x2, #0xcc000
0048a644  add        x2, x2, #0xef5
0048a648  mov        w1, #0xc
0048a64c  ldr        x0, [x8]
0048a650  bl         #0x2fe5e4
0048a654  ldp        x8, x9, [x19, #0x28]
0048a658  adrp       x10, #0x7ab000
0048a65c  ldr        x10, [x10, #0x728]
0048a660  cmp        x9, x8
0048a664  str        x10, [x19, #0x20]
0048a668  b.eq       #0x48a670
0048a66c  str        x8, [x19, #0x30]
0048a670  adrp       x8, #0x78000
0048a674  add        x8, x8, #0x164
0048a678  b          #0x48a6b4
0048a67c  mov        w8, #1
0048a680  strb       w8, [x19, #0x2fd]
0048a684  mov        x0, xzr
0048a688  strb       wzr, [x19, #0x2fa]
0048a68c  b          #0x48a6cc
0048a690  ldp        x8, x9, [x19, #0x28]
0048a694  adrp       x10, #0x7ab000
0048a698  ldr        x10, [x10, #0x730]
0048a69c  cmp        x9, x8
0048a6a0  str        x10, [x19, #0x20]
0048a6a4  b.eq       #0x48a6ac
0048a6a8  str        x8, [x19, #0x30]
0048a6ac  adrp       x8, #0xda000
0048a6b0  add        x8, x8, #0xccd
0048a6b4  mov        x0, xzr
0048a6b8  str        x8, [x19, #0x28]
0048a6bc  b          #0x48a6cc
0048a6c0  strb       wzr, [x19, #0x2fa]
0048a6c4  mov        x0, xzr
0048a6c8  strb       wzr, [x19, #0x2fd]
0048a6cc  ldp        x29, x30, [sp, #0x40]
0048a6d0  ldp        x20, x19, [sp, #0x30]
0048a6d4  ldp        x22, x21, [sp, #0x20]
0048a6d8  ldp        x24, x23, [sp, #0x10]
0048a6dc  ldr        x25, [sp], #0x50
0048a6e0  ret        
0048a6e4  str        x21, [sp, #-0x30]!
0048a6e8  stp        x20, x19, [sp, #0x10]
0048a6ec  stp        x29, x30, [sp, #0x20]
0048a6f0  add        x29, sp, #0x20
0048a6f4  mov        x20, x1
0048a6f8  adrp       x1, #0x6f000
0048a6fc  mov        x19, x0
0048a700  add        x0, x0, #8
0048a704  add        x1, x1, #0x3a6
0048a708  mov        x2, x20
0048a70c  bl         #0x39bedc
0048a710  ldrb       w8, [x20]
0048a714  adrp       x0, #0x7ab000
0048a718  ldr        x0, [x0, #0x700]
0048a71c  sub        w8, w8, #2
0048a720  cmp        w8, #0xa
0048a724  b.hi       #0x48a874
0048a728  adrp       x9, #0x154000
0048a72c  add        x9, x9, #0xde5
0048a730  adr        x10, #0x48a740
0048a734  ldrb       w11, [x9, x8]
0048a738  add        x10, x10, x11, lsl #2
0048a73c  br         x10
0048a740  add        x0, x19, #0xe0
0048a744  bl         #0x4be758
0048a748  tbnz       w0, #0, #0x48a768
0048a74c  adrp       x8, #0x7aa000
0048a750  ldr        x8, [x8, #0x7b0]
0048a754  adrp       x1, #0xb6000
0048a758  add        x1, x1, #0x7b4
0048a75c  mov        w2, #0x666
0048a760  ldr        x0, [x8]
0048a764  bl         #0x2fd008
0048a768  add        x1, x19, #0x2e6
0048a76c  mov        x0, x19
0048a770  bl         #0x48b720
0048a774  add        x0, x19, #0x2b8
0048a778  mov        w2, #5
0048a77c  mov        w4, #0x5dc
0048a780  mov        x1, x19
0048a784  mov        w3, wzr
0048a788  bl         #0x3e1844
0048a78c  b          #0x48a870
0048a790  add        x0, x19, #0x2b8
0048a794  bl         #0x3e1974
0048a798  b          #0x48a870
0048a79c  ldrb       w8, [x20, #1]
0048a7a0  cmp        w8, #0xe
0048a7a4  b.ne       #0x48a868
0048a7a8  ldrb       w9, [x19, #0x2e4]
0048a7ac  ldrb       w10, [x19, #0x2e5]
0048a7b0  ldr        w11, [x19, #0xe4]
0048a7b4  ldr        w8, [x19, #0x31c]
0048a7b8  add        w9, w9, #1
0048a7bc  sub        w10, w10, #1
0048a7c0  strb       w9, [x19, #0x2e4]
0048a7c4  cmp        w11, w8
0048a7c8  strb       w10, [x19, #0x2e5]
0048a7cc  b.ne       #0x48a7f8
0048a7d0  ldrb       w9, [x19, #0xe0]
0048a7d4  ldrb       w10, [x19, #0x324]
0048a7d8  mov        w11, #-1
0048a7dc  str        w11, [x19, #0xe4]
0048a7e0  cmp        w9, w10
0048a7e4  b.ne       #0x48a7f8
0048a7e8  ldr        w9, [x19, #0xf0]
0048a7ec  ldr        w10, [x19, #0x320]
0048a7f0  cmp        w9, w10
0048a7f4  b.eq       #0x48a860
0048a7f8  ldr        w9, [x19, #0xe8]
0048a7fc  cmp        w9, w8
0048a800  b.ne       #0x48a82c
0048a804  ldrb       w9, [x19, #0xe1]
0048a808  ldrb       w10, [x19, #0x324]
0048a80c  mov        w11, #-1
0048a810  str        w11, [x19, #0xe8]
0048a814  cmp        w9, w10
0048a818  b.ne       #0x48a82c
0048a81c  ldr        w9, [x19, #0xf4]
0048a820  ldr        w10, [x19, #0x320]
0048a824  cmp        w9, w10
0048a828  b.eq       #0x48a860
0048a82c  ldr        w9, [x19, #0xec]
0048a830  cmp        w9, w8
0048a834  b.ne       #0x48a884
0048a838  ldrb       w8, [x19, #0xe2]
0048a83c  ldrb       w9, [x19, #0x324]
0048a840  mov        w10, #-1
0048a844  str        w10, [x19, #0xec]
0048a848  cmp        w8, w9
0048a84c  b.ne       #0x48a884
0048a850  ldr        w8, [x19, #0xf8]
0048a854  ldr        w9, [x19, #0x320]
0048a858  cmp        w8, w9
0048a85c  b.ne       #0x48a884
0048a860  mov        w20, #1
0048a864  b          #0x48a890
0048a868  mov        x0, x19
0048a86c  bl         #0x48ba10
0048a870  mov        x0, xzr
0048a874  ldp        x29, x30, [sp, #0x20]
0048a878  ldp        x20, x19, [sp, #0x10]
0048a87c  ldr        x21, [sp], #0x30
0048a880  ret        
0048a884  mov        w20, wzr
0048a888  mov        w8, #1
0048a88c  strb       w8, [x19, #0x2e7]
0048a890  adrp       x21, #0x7aa000
0048a894  ldr        x21, [x21, #0x7a8]
0048a898  ldrb       w8, [x21]
0048a89c  cbz        w8, #0x48a914
0048a8a0  mov        w0, #0x4f
0048a8a4  bl         #0x2fd15c
0048a8a8  tbz        w0, #0, #0x48a8e0
0048a8ac  adrp       x8, #0x7aa000
0048a8b0  ldr        x8, [x8, #0x7b0]
0048a8b4  ldrb       w3, [x19, #0x324]
0048a8b8  ldr        w4, [x19, #0x320]
0048a8bc  cmp        w20, #0
0048a8c0  ldr        x0, [x8]
0048a8c4  mov        w8, #0x49
0048a8c8  mov        w9, #0x56
0048a8cc  adrp       x2, #0x9b000
0048a8d0  csel       w5, w9, w8, ne
0048a8d4  add        x2, x2, #0x81b
0048a8d8  mov        w1, #0x4f
0048a8dc  bl         #0x2fe5e4
0048a8e0  ldrb       w8, [x21]
0048a8e4  cbz        w8, #0x48a914
0048a8e8  mov        w0, #0x4f
0048a8ec  bl         #0x2fd15c
0048a8f0  tbz        w0, #0, #0x48a914
0048a8f4  adrp       x8, #0x7aa000
0048a8f8  ldr        x8, [x8, #0x7b0]
0048a8fc  ldrb       w3, [x19, #0x2e5]
0048a900  adrp       x2, #0xad000
0048a904  add        x2, x2, #0x412
0048a908  ldr        x0, [x8]
0048a90c  mov        w1, #0x4f
0048a910  bl         #0x2fe5e4
0048a914  cbz        w20, #0x48a920
0048a918  ldrb       w8, [x19, #0x2e7]
0048a91c  cbz        w8, #0x48aa20
0048a920  ldrb       w8, [x21]
0048a924  cbz        w8, #0x48a970
0048a928  mov        w0, #0x4f
0048a92c  bl         #0x2fd15c
0048a930  tbz        w0, #0, #0x48a970
0048a934  adrp       x8, #0x7aa000
0048a938  ldr        x8, [x8, #0x7b0]
0048a93c  ldrb       w4, [x19, #0x2e4]
0048a940  ldrb       w5, [x19, #0x2e5]
0048a944  adrp       x9, #0xd1000
0048a948  ldr        x0, [x8]
0048a94c  adrp       x8, #0xcb000
0048a950  add        x9, x9, #0x265
0048a954  add        x8, x8, #0x19e
0048a958  cmp        w20, #0
0048a95c  adrp       x2, #0xdf000
0048a960  csel       x3, x8, x9, ne
0048a964  add        x2, x2, #0x692
0048a968  mov        w1, #0x4f
0048a96c  bl         #0x2fe5e4
0048a970  ldrb       w8, [x19, #0x2e5]
0048a974  cbnz       w8, #0x48a870
0048a978  ldr        x0, [x19, #0x98]
0048a97c  add        x20, x19, #0xe0
0048a980  bl         #0x4a71d8
0048a984  ldr        x8, [x19, #0x98]
0048a988  mov        w1, w0
0048a98c  mov        w2, #0x3fc
0048a990  mov        w3, #1
0048a994  ldr        w4, [x8, #8]
0048a998  ldrb       w5, [x8, #0x22b]
0048a99c  mov        x0, x20
0048a9a0  bl         #0x4be14c
0048a9a4  ldrb       w8, [x21]
0048a9a8  cbz        w8, #0x48aa40
0048a9ac  mov        w0, #0xf
0048a9b0  bl         #0x2fd15c
0048a9b4  tbz        w0, #0, #0x48a9d8
0048a9b8  adrp       x8, #0x7aa000
0048a9bc  ldr        x8, [x8, #0x7b0]
0048a9c0  ldrb       w3, [x19, #0x2e4]
0048a9c4  adrp       x2, #0x6f000
0048a9c8  add        x2, x2, #0x3be
0048a9cc  ldr        x0, [x8]
0048a9d0  mov        w1, #0xf
0048a9d4  bl         #0x2fe5e4
0048a9d8  ldrb       w8, [x21]
0048a9dc  strb       wzr, [x19, #0x2ff]
0048a9e0  cbz        w8, #0x48aa44
0048a9e4  mov        w0, #0xc
0048a9e8  bl         #0x2fd15c
0048a9ec  tbz        w0, #0, #0x48aa44
0048a9f0  adrp       x8, #0x7aa000
0048a9f4  ldr        x8, [x8, #0x7b0]
0048a9f8  mov        x0, x20
0048a9fc  ldr        x21, [x8]
0048aa00  bl         #0x4be750
0048aa04  adrp       x2, #0xd5000
0048aa08  mov        x3, x0
0048aa0c  add        x2, x2, #0x5dc
0048aa10  mov        w1, #0xc
0048aa14  mov        x0, x21
0048aa18  bl         #0x2fe5e4
0048aa1c  b          #0x48aa44
0048aa20  add        x0, x19, #0xe0
0048aa24  bl         #0x4be7dc
0048aa28  tbz        w0, #0, #0x48aa60
0048aa2c  adrp       x1, #0x7ab000
0048aa30  ldr        x1, [x1, #0x728]
0048aa34  adrp       x2, #0x78000
0048aa38  add        x2, x2, #0x164
0048aa3c  b          #0x48aa54
0048aa40  strb       wzr, [x19, #0x2ff]
0048aa44  adrp       x1, #0x7ab000
0048aa48  ldr        x1, [x1, #0x700]
0048aa4c  adrp       x2, #0x7c000
0048aa50  add        x2, x2, #0xb0d
0048aa54  mov        x0, x19
0048aa58  bl         #0x3d4ebc
0048aa5c  b          #0x48a870
0048aa60  ldrb       w8, [x21]
0048aa64  ldrb       w20, [x19, #0x2e5]
0048aa68  cbz        w8, #0x48aa9c
0048aa6c  mov        w0, #0xf
0048aa70  bl         #0x2fd15c
0048aa74  cbz        w20, #0x48aaa4
0048aa78  tbz        w0, #0, #0x48a870
0048aa7c  adrp       x8, #0x7aa000
0048aa80  ldr        x8, [x8, #0x7b0]
0048aa84  adrp       x2, #0x85000
0048aa88  add        x2, x2, #0x54d
0048aa8c  mov        w1, #0xf
0048aa90  ldr        x0, [x8]
0048aa94  bl         #0x2fe5e4
0048aa98  b          #0x48a870
0048aa9c  mov        w0, wzr
0048aaa0  cbnz       w20, #0x48aa78
0048aaa4  tbz        w0, #0, #0x48aac4
0048aaa8  adrp       x8, #0x7aa000
0048aaac  ldr        x8, [x8, #0x7b0]
0048aab0  adrp       x2, #0x7c000
0048aab4  add        x2, x2, #0xb32
0048aab8  mov        w1, #0xf
0048aabc  ldr        x0, [x8]
0048aac0  bl         #0x2fe5e4
0048aac4  adrp       x1, #0x7ab000
0048aac8  ldr        x1, [x1, #0x738]
0048aacc  adrp       x2, #0x5d000
0048aad0  add        x2, x2, #0x4bb
0048aad4  b          #0x48aa54
0048aad8  stp        x24, x23, [sp, #-0x40]!
0048aadc  stp        x22, x21, [sp, #0x10]
0048aae0  stp        x20, x19, [sp, #0x20]
0048aae4  stp        x29, x30, [sp, #0x30]
0048aae8  add        x29, sp, #0x30
0048aaec  mov        x20, x1
0048aaf0  adrp       x1, #0x92000
0048aaf4  mov        x19, x0
0048aaf8  add        x0, x0, #8
0048aafc  add        x1, x1, #0x783
0048ab00  mov        x2, x20
0048ab04  bl         #0x39bedc
0048ab08  ldrb       w8, [x20]
0048ab0c  adrp       x0, #0x7ab000
0048ab10  ldr        x0, [x0, #0x700]
0048ab14  sub        w8, w8, #2
0048ab18  cmp        w8, #0xa
0048ab1c  b.hi       #0x48ad14
0048ab20  adrp       x9, #0x154000
0048ab24  add        x9, x9, #0xdf0
0048ab28  adr        x10, #0x48ab38
0048ab2c  ldrb       w11, [x9, x8]
0048ab30  add        x10, x10, x11, lsl #2
0048ab34  br         x10
0048ab38  add        x20, x19, #0xe0
0048ab3c  add        x21, x19, #0x2b8
0048ab40  mov        x0, x20
0048ab44  bl         #0x4bf160
0048ab48  tst        w0, #0xff
0048ab4c  b.eq       #0x48ac4c
0048ab50  ldrb       w22, [x19, #0x283]
0048ab54  mov        x0, x20
0048ab58  mov        w1, w22
0048ab5c  bl         #0x4bfa98
0048ab60  mov        x23, x0
0048ab64  mov        x0, x20
0048ab68  mov        w1, w22
0048ab6c  bl         #0x4bf8fc
0048ab70  mov        w24, w0
0048ab74  mov        x0, x20
0048ab78  mov        w1, w22
0048ab7c  bl         #0x4bfab4
0048ab80  and        w3, w0, #0xffff
0048ab84  mov        x0, x19
0048ab88  mov        x1, x23
0048ab8c  mov        w2, w24
0048ab90  bl         #0x48ae00
0048ab94  mov        x0, x20
0048ab98  bl         #0x4bfa1c
0048ab9c  mov        w2, #5
0048aba0  mov        w4, #0x5dc
0048aba4  mov        x0, x21
0048aba8  mov        x1, x19
0048abac  mov        w3, wzr
0048abb0  bl         #0x3e1844
0048abb4  mov        x0, x20
0048abb8  bl         #0x4bfa6c
0048abbc  tbz        w0, #0, #0x48ab40
0048abc0  b          #0x48ad10
0048abc4  add        x0, x19, #0x2b8
0048abc8  bl         #0x3e1974
0048abcc  b          #0x48ad10
0048abd0  ldrb       w8, [x20, #1]
0048abd4  cmp        w8, #0xe
0048abd8  b.ne       #0x48ad10
0048abdc  ldrb       w1, [x19, #0x282]
0048abe0  add        x20, x19, #0xe0
0048abe4  mov        w8, #0x28
0048abe8  ldrb       w9, [x19, #0x324]
0048abec  nop        
0048abf0  madd       x8, x1, x8, x20
0048abf4  ldrb       w8, [x8, #0x7c]
0048abf8  cmp        w8, w9
0048abfc  b.ne       #0x48ac58
0048ac00  mov        w9, #0x28
0048ac04  madd       x9, x1, x9, x19
0048ac08  ldr        w8, [x19, #0x320]
0048ac0c  ldr        w9, [x9, #0x160]
0048ac10  ldrb       w10, [x19, #0x2a2]
0048ac14  cmp        w9, w8
0048ac18  cset       w11, eq
0048ac1c  cmp        w10, #0
0048ac20  cset       w12, ne
0048ac24  and        w21, w11, w12
0048ac28  cbnz       w10, #0x48ac5c
0048ac2c  cmp        w9, w8
0048ac30  b.ne       #0x48ac5c
0048ac34  mov        x0, x20
0048ac38  bl         #0x4bf8fc
0048ac3c  ldr        w8, [x19, #0x31c]
0048ac40  cmp        w0, w8
0048ac44  cset       w21, eq
0048ac48  b          #0x48ac5c
0048ac4c  mov        x0, x20
0048ac50  bl         #0x4bfa6c
0048ac54  b          #0x48ad10
0048ac58  mov        w21, wzr
0048ac5c  adrp       x22, #0x7aa000
0048ac60  ldr        x22, [x22, #0x7a8]
0048ac64  ldrb       w8, [x22]
0048ac68  cbz        w8, #0x48acb0
0048ac6c  mov        w0, #0x4f
0048ac70  bl         #0x2fd15c
0048ac74  tbz        w0, #0, #0x48acb0
0048ac78  adrp       x8, #0x7aa000
0048ac7c  ldr        x8, [x8, #0x7b0]
0048ac80  ldrb       w3, [x19, #0x324]
0048ac84  ldr        w4, [x19, #0x320]
0048ac88  ldr        w5, [x19, #0x31c]
0048ac8c  ldr        x0, [x8]
0048ac90  cmp        w21, #0
0048ac94  mov        w8, #0x49
0048ac98  mov        w9, #0x56
0048ac9c  adrp       x2, #0x92000
0048aca0  csel       w6, w9, w8, ne
0048aca4  add        x2, x2, #0x79b
0048aca8  mov        w1, #0x4f
0048acac  bl         #0x2fe5e4
0048acb0  cbz        w21, #0x48ad08
0048acb4  ldrb       w1, [x19, #0x282]
0048acb8  mov        x0, x20
0048acbc  bl         #0x4bfa84
0048acc0  mov        w21, w0
0048acc4  mov        x0, x20
0048acc8  bl         #0x4bf60c
0048accc  ldrb       w8, [x19, #0x2a3]
0048acd0  cbz        w8, #0x48ad28
0048acd4  ldrb       w8, [x19, #0x284]
0048acd8  cbnz       w8, #0x48ad10
0048acdc  strb       wzr, [x19, #0x2a3]
0048ace0  adrp       x8, #0x7aa000
0048ace4  ldr        x8, [x8, #0x7b0]
0048ace8  adrp       x1, #0xb6000
0048acec  adrp       x3, #0xbf000
0048acf0  add        x1, x1, #0x7b4
0048acf4  ldr        x0, [x8]
0048acf8  add        x3, x3, #0xeda
0048acfc  mov        w2, #0x627
0048ad00  bl         #0x2fe71c
0048ad04  b          #0x48ad10
0048ad08  mov        x0, x19
0048ad0c  bl         #0x48b584
0048ad10  mov        x0, xzr
0048ad14  ldp        x29, x30, [sp, #0x30]
0048ad18  ldp        x20, x19, [sp, #0x20]
0048ad1c  ldp        x22, x21, [sp, #0x10]
0048ad20  ldp        x24, x23, [sp], #0x40
0048ad24  ret        
0048ad28  mov        x0, x20
0048ad2c  bl         #0x4bea58
0048ad30  tbz        w0, #0, #0x48ad5c
0048ad34  mov        x0, x20
0048ad38  bl         #0x4beca8
0048ad3c  and        w8, w21, #0xff
0048ad40  cmp        w8, w0, uxtb
0048ad44  b.ne       #0x48ad10
0048ad48  adrp       x1, #0x7ab000
0048ad4c  ldr        x1, [x1, #0x730]
0048ad50  adrp       x2, #0xda000
0048ad54  add        x2, x2, #0xccd
0048ad58  b          #0x48adf4
0048ad5c  ldrb       w8, [x19, #0x284]
0048ad60  cbnz       w8, #0x48ad10
0048ad64  ldr        x0, [x19, #0x98]
0048ad68  ldr        x8, [x0]
0048ad6c  ldr        x8, [x8, #0xf0]
0048ad70  blr        x8
0048ad74  tbz        w0, #0, #0x48ad8c
0048ad78  ldr        x0, [x19, #0x98]
0048ad7c  ldr        x8, [x0]
0048ad80  ldr        x8, [x8, #0x20]
0048ad84  blr        x8
0048ad88  tbz        w0, #0, #0x48ada8
0048ad8c  mov        x0, x19
0048ad90  bl         #0x489b08
0048ad94  adrp       x1, #0x7ab000
0048ad98  ldr        x1, [x1, #0x708]
0048ad9c  adrp       x2, #0xb6000
0048ada0  add        x2, x2, #0x8a1
0048ada4  b          #0x48adf4
0048ada8  ldr        x8, [x19, #0x98]
0048adac  mov        w9, #1
0048adb0  strb       w9, [x8, #0x227]
0048adb4  ldrb       w8, [x22]
0048adb8  cbz        w8, #0x48ade4
0048adbc  mov        w0, #0xe
0048adc0  bl         #0x2fd15c
0048adc4  tbz        w0, #0, #0x48ade4
0048adc8  adrp       x8, #0x7aa000
0048adcc  ldr        x8, [x8, #0x7b0]
0048add0  adrp       x2, #0x78000
0048add4  add        x2, x2, #0x1b8
0048add8  mov        w1, #0xe
0048addc  ldr        x0, [x8]
0048ade0  bl         #0x2fe5e4
0048ade4  adrp       x1, #0x7ab000
0048ade8  ldr        x1, [x1, #0x738]
0048adec  adrp       x2, #0x5d000
0048adf0  add        x2, x2, #0x4bb
0048adf4  mov        x0, x19
0048adf8  bl         #0x3d4ebc
0048adfc  b          #0x48ad10
0048ae00  sub        sp, sp, #0x90
0048ae04  stp        x28, x27, [sp, #0x30]
0048ae08  stp        x26, x25, [sp, #0x40]
0048ae0c  stp        x24, x23, [sp, #0x50]
0048ae10  stp        x22, x21, [sp, #0x60]
0048ae14  stp        x20, x19, [sp, #0x70]
0048ae18  stp        x29, x30, [sp, #0x80]
0048ae1c  add        x29, sp, #0x80
0048ae20  mrs        x8, tpidr_el0
0048ae24  str        x8, [sp, #8]
0048ae28  ldr        x8, [x8, #0x28]
0048ae2c  mov        w20, w3
0048ae30  mov        w28, w2
0048ae34  mov        x22, x1
0048ae38  mov        x19, x0
0048ae3c  cmp        w3, #3
0048ae40  str        x8, [sp, #0x28]
0048ae44  b.hi       #0x48ae64
0048ae48  adrp       x8, #0x7aa000
0048ae4c  ldr        x8, [x8, #0x7b0]
0048ae50  adrp       x1, #0xb6000
0048ae54  add        x1, x1, #0x7b4
0048ae58  mov        w2, #0x1174
0048ae5c  ldr        x0, [x8]
0048ae60  bl         #0x2fd008
0048ae64  adrp       x8, #0x7aa000
0048ae68  ldr        x8, [x8, #0x7a8]
0048ae6c  ldrb       w8, [x8]
0048ae70  cbz        w8, #0x48aea4
0048ae74  mov        w0, #0x4f
0048ae78  bl         #0x2fd15c
0048ae7c  tbz        w0, #0, #0x48aea4
0048ae80  adrp       x8, #0x7aa000
0048ae84  ldr        x8, [x8, #0x7b0]
0048ae88  adrp       x2, #0x62000
0048ae8c  add        x2, x2, #0x391
0048ae90  mov        w1, #0x4f
0048ae94  ldr        x0, [x8]
0048ae98  mov        w3, w28
0048ae9c  mov        w4, w20
0048aea0  bl         #0x2fe5e4
0048aea4  str        w20, [sp, #0x14]
0048aea8  cbz        w20, #0x48b190
0048aeac  ldr        w26, [sp, #0x14]
0048aeb0  mov        w25, #0x800
0048aeb4  mov        w21, w28
0048aeb8  cmp        w26, #0x3fc
0048aebc  mov        w8, #0x3fc
0048aec0  csel       w27, w26, w8, lo
0048aec4  and        w20, w27, #3
0048aec8  sub        w23, w27, w20
0048aecc  cmp        w23, #3
0048aed0  b.hi       #0x48aef0
0048aed4  adrp       x8, #0x7aa000
0048aed8  ldr        x8, [x8, #0x7b0]
0048aedc  adrp       x1, #0xb6000
0048aee0  mov        w2, #0x1186
0048aee4  add        x1, x1, #0x7b4
0048aee8  ldr        x0, [x8]
0048aeec  bl         #0x2fd008
0048aef0  tst        w23, #3
0048aef4  b.eq       #0x48af14
0048aef8  adrp       x8, #0x7aa000
0048aefc  ldr        x8, [x8, #0x7b0]
0048af00  adrp       x1, #0xb6000
0048af04  mov        w2, #0x1187
0048af08  add        x1, x1, #0x7b4
0048af0c  ldr        x0, [x8]
0048af10  bl         #0x2fd008
0048af14  ldr        x8, [x19, #0x98]
0048af18  ldr        w8, [x8, #8]
0048af1c  sub        w9, w8, #2
0048af20  cmp        w9, #2
0048af24  b.hs       #0x48afc8
0048af28  add        w24, w23, #3
0048af2c  tst        w24, #0x3fc
0048af30  b.ne       #0x48af50
0048af34  adrp       x8, #0x7aa000
0048af38  ldr        x8, [x8, #0x7b0]
0048af3c  adrp       x1, #0xb6000
0048af40  mov        w2, #0x1191
0048af44  add        x1, x1, #0x7b4
0048af48  ldr        x0, [x8]
0048af4c  bl         #0x2fd008
0048af50  mov        w9, #0xfe
0048af54  lsr        w8, w24, #2
0048af58  strb       w9, [sp, #0x1c]
0048af5c  mov        w9, #0x4cfd
0048af60  strh       w9, [sp, #0x1e]
0048af64  lsr        w9, w21, #8
0048af68  lsr        w10, w21, #0x10
0048af6c  lsr        w11, w21, #0x18
0048af70  sub        w8, w8, #1
0048af74  add        x1, sp, #0x1c
0048af78  mov        w2, #8
0048af7c  mov        x0, x19
0048af80  strb       w21, [sp, #0x20]
0048af84  strb       w9, [sp, #0x21]
0048af88  strb       w10, [sp, #0x22]
0048af8c  strb       w8, [sp, #0x1d]
0048af90  strb       w11, [sp, #0x23]
0048af94  bl         #0x48e330
0048af98  cbz        w23, #0x48b040
0048af9c  cmp        w23, #0x800
0048afa0  sub        w8, w21, w28
0048afa4  csel       w24, w23, w25, lo
0048afa8  add        x1, x22, x8
0048afac  mov        x0, x19
0048afb0  mov        w2, w24
0048afb4  bl         #0x48e330
0048afb8  subs       w23, w23, w24
0048afbc  add        w21, w24, w21
0048afc0  b.ne       #0x48af9c
0048afc4  b          #0x48b040
0048afc8  cmp        w8, #1
0048afcc  b.ne       #0x48b074
0048afd0  mov        w9, #0x61fd
0048afd4  mov        w8, #0xfe
0048afd8  movk       w9, #0xde17, lsl #16
0048afdc  strb       w8, [sp, #0x1c]
0048afe0  add        w8, w23, #3
0048afe4  stur       w9, [sp, #0x1e]
0048afe8  mov        w9, #0xc0
0048afec  strb       w9, [sp, #0x22]
0048aff0  lsr        w9, w21, #8
0048aff4  lsr        w8, w8, #2
0048aff8  add        x1, sp, #0x1c
0048affc  mov        w2, #9
0048b000  mov        x0, x19
0048b004  strb       w21, [sp, #0x23]
0048b008  strb       w8, [sp, #0x1d]
0048b00c  strb       w9, [sp, #0x24]
0048b010  bl         #0x48e330
0048b014  cbz        w23, #0x48b040
0048b018  cmp        w23, #0x800
0048b01c  sub        w8, w21, w28
0048b020  csel       w24, w23, w25, lo
0048b024  add        x1, x22, x8
0048b028  mov        x0, x19
0048b02c  mov        w2, w24
0048b030  bl         #0x48e330
0048b034  subs       w23, w23, w24
0048b038  add        w21, w24, w21
0048b03c  b.ne       #0x48b018
0048b040  mov        w8, #0xfc
0048b044  add        x1, sp, #0x18
0048b048  mov        w2, #1
0048b04c  mov        x0, x19
0048b050  strb       w8, [sp, #0x18]
0048b054  bl         #0x48e330
0048b058  ldr        w8, [x19, #0x308]
0048b05c  add        w8, w8, #1
0048b060  str        w8, [x19, #0x308]
0048b064  sub        w26, w26, w27
0048b068  cbnz       w20, #0x48b098
0048b06c  cbnz       w26, #0x48aeb8
0048b070  b          #0x48b190
0048b074  adrp       x8, #0x7aa000
0048b078  ldr        x8, [x8, #0x7b0]
0048b07c  adrp       x1, #0xb6000
0048b080  mov        w2, #0x11c2
0048b084  add        x1, x1, #0x7b4
0048b088  ldr        x0, [x8]
0048b08c  bl         #0x2fd008
0048b090  sub        w26, w26, w27
0048b094  cbz        w20, #0x48b06c
0048b098  ldr        x8, [x19, #0x98]
0048b09c  orr        w9, w20, #0xfffffffc
0048b0a0  add        w20, w21, w9
0048b0a4  ldr        w8, [x8, #8]
0048b0a8  sub        w10, w8, #2
0048b0ac  cmp        w10, #2
0048b0b0  b.hs       #0x48b0f0
0048b0b4  mov        w8, #0xfe
0048b0b8  movk       w8, #0x4cfd, lsl #16
0048b0bc  str        w8, [sp, #0x1c]
0048b0c0  lsr        w8, w20, #8
0048b0c4  lsr        w9, w21, #0x10
0048b0c8  lsr        w10, w21, #0x18
0048b0cc  strb       w8, [sp, #0x21]
0048b0d0  mov        w8, #0xfc
0048b0d4  strb       w20, [sp, #0x20]
0048b0d8  strb       w9, [sp, #0x22]
0048b0dc  strb       w10, [sp, #0x23]
0048b0e0  strb       w8, [sp, #0x18]
0048b0e4  add        x1, sp, #0x1c
0048b0e8  mov        w2, #8
0048b0ec  b          #0x48b130
0048b0f0  cmp        w8, #1
0048b0f4  b.ne       #0x48b170
0048b0f8  mov        w8, #0x1fe
0048b0fc  movk       w8, #0x61fd, lsl #16
0048b100  str        w8, [sp, #0x1c]
0048b104  mov        w8, #0xde17
0048b108  strh       w8, [sp, #0x20]
0048b10c  mov        w8, #0xc0
0048b110  strb       w8, [sp, #0x22]
0048b114  lsr        w8, w20, #8
0048b118  strb       w8, [sp, #0x24]
0048b11c  mov        w8, #0xfc
0048b120  add        x1, sp, #0x1c
0048b124  mov        w2, #9
0048b128  strb       w20, [sp, #0x23]
0048b12c  strb       w8, [sp, #0x18]
0048b130  mov        x0, x19
0048b134  bl         #0x48e330
0048b138  sub        w8, w20, w28
0048b13c  add        x1, x22, x8
0048b140  mov        w2, #4
0048b144  mov        x0, x19
0048b148  bl         #0x48e330
0048b14c  add        x1, sp, #0x18
0048b150  mov        w2, #1
0048b154  mov        x0, x19
0048b158  bl         #0x48e330
0048b15c  ldr        w8, [x19, #0x308]
0048b160  add        w8, w8, #1
0048b164  str        w8, [x19, #0x308]
0048b168  cbnz       w26, #0x48aeb8
0048b16c  b          #0x48b190
0048b170  adrp       x8, #0x7aa000
0048b174  ldr        x8, [x8, #0x7b0]
0048b178  adrp       x1, #0xb6000
0048b17c  mov        w2, #0x11e1
0048b180  add        x1, x1, #0x7b4
0048b184  ldr        x0, [x8]
0048b188  bl         #0x2fd008
0048b18c  cbnz       w26, #0x48aeb8
0048b190  ldr        x8, [x19, #0x98]
0048b194  ldr        w8, [x8, #8]
0048b198  sub        w9, w8, #2
0048b19c  cmp        w9, #2
0048b1a0  b.hs       #0x48b1f0
0048b1a4  ldr        w12, [sp, #0x14]
0048b1a8  mov        w8, #0xfe
0048b1ac  movk       w8, #0x4afd, lsl #16
0048b1b0  lsr        w9, w28, #8
0048b1b4  lsr        w10, w28, #0x10
0048b1b8  lsr        w11, w28, #0x18
0048b1bc  strb       w12, [sp, #0x24]
0048b1c0  lsr        w12, w12, #8
0048b1c4  mov        w13, #0xfc
0048b1c8  strb       w28, [sp, #0x20]
0048b1cc  str        w8, [sp, #0x1c]
0048b1d0  strb       w9, [sp, #0x21]
0048b1d4  strb       w10, [sp, #0x22]
0048b1d8  strb       w11, [sp, #0x23]
0048b1dc  strb       w12, [sp, #0x25]
0048b1e0  strb       w13, [sp, #0x26]
0048b1e4  add        x1, sp, #0x1c
0048b1e8  mov        w2, #0xb
0048b1ec  b          #0x48b238
0048b1f0  ldr        w11, [sp, #0x14]
0048b1f4  cmp        w8, #1
0048b1f8  b.ne       #0x48b250
0048b1fc  mov        w8, #0xfe
0048b200  movk       w8, #0x21fd, lsl #16
0048b204  mov        w9, #0x18
0048b208  lsr        w10, w28, #8
0048b20c  strb       w11, [sp, #0x23]
0048b210  lsr        w11, w11, #8
0048b214  mov        w12, #0xfc
0048b218  add        x1, sp, #0x1c
0048b21c  mov        w2, #0xa
0048b220  strb       w28, [sp, #0x21]
0048b224  str        w8, [sp, #0x1c]
0048b228  strb       w9, [sp, #0x20]
0048b22c  strb       w10, [sp, #0x22]
0048b230  strb       w11, [sp, #0x24]
0048b234  strb       w12, [sp, #0x25]
0048b238  mov        x0, x19
0048b23c  bl         #0x48e330
0048b240  ldr        w8, [x19, #0x308]
0048b244  add        w8, w8, #1
0048b248  str        w8, [x19, #0x308]
0048b24c  b          #0x48b26c
0048b250  adrp       x8, #0x7aa000
0048b254  ldr        x8, [x8, #0x7b0]
0048b258  adrp       x1, #0xb6000
0048b25c  add        x1, x1, #0x7b4
0048b260  mov        w2, #0x11fa
0048b264  ldr        x0, [x8]
0048b268  bl         #0x2fd008
0048b26c  ldr        x8, [sp, #8]
0048b270  ldr        x8, [x8, #0x28]
0048b274  ldr        x9, [sp, #0x28]
0048b278  cmp        x8, x9
0048b27c  b.ne       #0x48b2a0
0048b280  ldp        x29, x30, [sp, #0x80]
0048b284  ldp        x20, x19, [sp, #0x70]
0048b288  ldp        x22, x21, [sp, #0x60]
0048b28c  ldp        x24, x23, [sp, #0x50]
0048b290  ldp        x26, x25, [sp, #0x40]
0048b294  ldp        x28, x27, [sp, #0x30]
0048b298  add        sp, sp, #0x90
0048b29c  ret        
0048b2a0  bl         #0x75cd40
0048b2a4  sub        sp, sp, #0x50
0048b2a8  str        x21, [sp, #0x20]
0048b2ac  stp        x20, x19, [sp, #0x30]
0048b2b0  stp        x29, x30, [sp, #0x40]
0048b2b4  add        x29, sp, #0x40
0048b2b8  mrs        x21, tpidr_el0
0048b2bc  ldr        x8, [x21, #0x28]
0048b2c0  mov        x20, x1
0048b2c4  adrp       x1, #0xbf000
0048b2c8  mov        x19, x0
0048b2cc  add        x0, x0, #8
0048b2d0  add        x1, x1, #0xeee
0048b2d4  mov        x2, x20
0048b2d8  str        x8, [sp, #0x18]
0048b2dc  bl         #0x39bedc
0048b2e0  ldrb       w8, [x20]
0048b2e4  adrp       x0, #0x7ab000
0048b2e8  ldr        x0, [x0, #0x6e8]
0048b2ec  sub        w8, w8, #2
0048b2f0  cmp        w8, #0xa
0048b2f4  b.hi       #0x48b55c
0048b2f8  adrp       x9, #0x154000
0048b2fc  add        x9, x9, #0xdfb
0048b300  adr        x10, #0x48b310
0048b304  ldrb       w11, [x9, x8]
0048b308  add        x10, x10, x11, lsl #2
0048b30c  br         x10
0048b310  ldr        x0, [x19, #0x98]
0048b314  ldr        x8, [x0]
0048b318  ldr        x8, [x8, #0xf0]
0048b31c  blr        x8
0048b320  tbnz       w0, #0, #0x48b340
0048b324  adrp       x8, #0x7aa000
0048b328  ldr        x8, [x8, #0x7b0]
0048b32c  adrp       x1, #0xb6000
0048b330  add        x1, x1, #0x7b4
0048b334  mov        w2, #0x71c
0048b338  ldr        x0, [x8]
0048b33c  bl         #0x2fd008
0048b340  ldr        x0, [x19, #0x98]
0048b344  ldr        x8, [x0]
0048b348  ldr        x8, [x8, #0xf0]
0048b34c  blr        x8
0048b350  tbnz       w0, #0, #0x48b370
0048b354  adrp       x8, #0x7aa000
0048b358  ldr        x8, [x8, #0x7b0]
0048b35c  adrp       x1, #0xb6000
0048b360  add        x1, x1, #0x7b4
0048b364  mov        w2, #0x1167
0048b368  ldr        x0, [x8]
0048b36c  bl         #0x2fd008
0048b370  adrp       x8, #0xe2000
0048b374  ldr        d0, [x8, #0xcf0]
0048b378  mov        w8, #0xfc
0048b37c  add        x1, sp, #8
0048b380  mov        w2, #9
0048b384  mov        x0, x19
0048b388  str        d0, [sp, #8]
0048b38c  strb       w8, [sp, #0x10]
0048b390  bl         #0x48e330
0048b394  ldr        w8, [x19, #0x308]
0048b398  strb       wzr, [x19, #0x2e9]
0048b39c  add        w8, w8, #1
0048b3a0  str        w8, [x19, #0x308]
0048b3a4  adrp       x8, #0x7aa000
0048b3a8  ldr        x8, [x8, #0x7a8]
0048b3ac  ldrb       w8, [x8]
0048b3b0  cbz        w8, #0x48b3dc
0048b3b4  mov        w0, #0x4f
0048b3b8  bl         #0x2fd15c
0048b3bc  tbz        w0, #0, #0x48b3dc
0048b3c0  adrp       x8, #0x7aa000
0048b3c4  ldr        x8, [x8, #0x7b0]
0048b3c8  adrp       x2, #0xd1000
0048b3cc  add        x2, x2, #0x273
0048b3d0  mov        w1, #0x4f
0048b3d4  ldr        x0, [x8]
0048b3d8  bl         #0x2fe5e4
0048b3dc  add        x0, x19, #0x2b8
0048b3e0  mov        w2, #5
0048b3e4  mov        w4, #0x1f4
0048b3e8  mov        x1, x19
0048b3ec  mov        w3, wzr
0048b3f0  bl         #0x3e1844
0048b3f4  b          #0x48b558
0048b3f8  ldrb       w8, [x20, #1]
0048b3fc  cmp        w8, #1
0048b400  b.hi       #0x48b4f8
0048b404  ldr        x0, [x19, #0x98]
0048b408  ldr        x8, [x0]
0048b40c  ldr        x8, [x8, #0xf0]
0048b410  blr        x8
0048b414  tbnz       w0, #0, #0x48b434
0048b418  adrp       x8, #0x7aa000
0048b41c  ldr        x8, [x8, #0x7b0]
0048b420  adrp       x1, #0xb6000
0048b424  add        x1, x1, #0x7b4
0048b428  mov        w2, #0x1167
0048b42c  ldr        x0, [x8]
0048b430  bl         #0x2fd008
0048b434  adrp       x8, #0xe2000
0048b438  ldr        d0, [x8, #0xcf0]
0048b43c  mov        w8, #0xfc
0048b440  add        x1, sp, #8
0048b444  mov        w2, #9
0048b448  mov        x0, x19
0048b44c  str        d0, [sp, #8]
0048b450  strb       w8, [sp, #0x10]
0048b454  bl         #0x48e330
0048b458  ldr        w8, [x19, #0x308]
0048b45c  strb       wzr, [x19, #0x2e9]
0048b460  add        x0, x19, #0x2b8
0048b464  mov        w2, #5
0048b468  add        w8, w8, #1
0048b46c  str        w8, [x19, #0x308]
0048b470  ldrb       w8, [x20, #1]
0048b474  mov        w4, #0x1f4
0048b478  mov        x1, x19
0048b47c  add        w3, w8, #1
0048b480  bl         #0x3e1844
0048b484  b          #0x48b558
0048b488  add        x0, x19, #0x2b8
0048b48c  bl         #0x3e1974
0048b490  b          #0x48b558
0048b494  ldrb       w8, [x20, #1]
0048b498  cmp        w8, #0x1a
0048b49c  b.ne       #0x48b558
0048b4a0  strb       wzr, [x19, #0x2e9]
0048b4a4  adrp       x8, #0x7aa000
0048b4a8  ldr        x8, [x8, #0x7a8]
0048b4ac  ldrb       w8, [x8]
0048b4b0  cbz        w8, #0x48b4dc
0048b4b4  mov        w0, #0x4f
0048b4b8  bl         #0x2fd15c
0048b4bc  tbz        w0, #0, #0x48b4dc
0048b4c0  adrp       x8, #0x7aa000
0048b4c4  ldr        x8, [x8, #0x7b0]
0048b4c8  adrp       x2, #0x62000
0048b4cc  add        x2, x2, #0x340
0048b4d0  mov        w1, #0x4f
0048b4d4  ldr        x0, [x8]
0048b4d8  bl         #0x2fe5e4
0048b4dc  mov        x0, x19
0048b4e0  bl         #0x489b08
0048b4e4  adrp       x1, #0x7ab000
0048b4e8  ldr        x1, [x1, #0x708]
0048b4ec  adrp       x2, #0xb6000
0048b4f0  add        x2, x2, #0x8a1
0048b4f4  b          #0x48b550
0048b4f8  adrp       x8, #0x7aa000
0048b4fc  ldr        x8, [x8, #0x7a8]
0048b500  ldrb       w8, [x8]
0048b504  cbz        w8, #0x48b530
0048b508  mov        w0, #0xc
0048b50c  bl         #0x2fd15c
0048b510  tbz        w0, #0, #0x48b530
0048b514  adrp       x8, #0x7aa000
0048b518  ldr        x8, [x8, #0x7b0]
0048b51c  adrp       x2, #0x9f000
0048b520  add        x2, x2, #0xe8a
0048b524  mov        w1, #0xc
0048b528  ldr        x0, [x8]
0048b52c  bl         #0x2fe5e4
0048b530  ldr        x0, [x19, #0x88]
0048b534  ldr        x8, [x0]
0048b538  ldr        x8, [x8, #0x10]
0048b53c  blr        x8
0048b540  adrp       x1, #0x7ab000
0048b544  ldr        x1, [x1, #0x6b8]
0048b548  adrp       x2, #0xc4000
0048b54c  add        x2, x2, #0x28f
0048b550  mov        x0, x19
0048b554  bl         #0x3d4ebc
0048b558  mov        x0, xzr
0048b55c  ldr        x8, [x21, #0x28]
0048b560  ldr        x9, [sp, #0x18]
0048b564  cmp        x8, x9
0048b568  b.ne       #0x48b580
0048b56c  ldp        x29, x30, [sp, #0x40]
0048b570  ldp        x20, x19, [sp, #0x30]
0048b574  ldr        x21, [sp, #0x20]
0048b578  add        sp, sp, #0x50
0048b57c  ret        
0048b580  bl         #0x75cd40
0048b584  str        x21, [sp, #-0x30]!
0048b588  stp        x20, x19, [sp, #0x10]
0048b58c  stp        x29, x30, [sp, #0x20]
0048b590  add        x29, sp, #0x20
0048b594  ldrb       w8, [x0, #0x2fa]
0048b598  mov        x19, x0
0048b59c  add        w8, w8, #1
0048b5a0  and        w9, w8, #0xff
0048b5a4  cmp        w9, #4
0048b5a8  strb       w8, [x0, #0x2fa]
0048b5ac  b.hi       #0x48b600
0048b5b0  ldrb       w8, [x19, #0x2a2]
0048b5b4  cbz        w8, #0x48b624
0048b5b8  ldr        x0, [x19, #0x98]
0048b5bc  strb       wzr, [x19, #0x2a3]
0048b5c0  bl         #0x4a71d8
0048b5c4  mov        w8, #5
0048b5c8  movk       w8, #0x3002, lsl #16
0048b5cc  cmp        w0, w8
0048b5d0  b.ne       #0x48b66c
0048b5d4  ldr        x0, [x19, #0x98]
0048b5d8  ldr        x8, [x0]
0048b5dc  ldr        x8, [x8, #0xa8]
0048b5e0  blr        x8
0048b5e4  ldr        x8, [x19, #0x98]
0048b5e8  mov        w20, w0
0048b5ec  mov        x0, x8
0048b5f0  bl         #0x4a71d8
0048b5f4  cmp        w20, w0
0048b5f8  cset       w20, eq
0048b5fc  b          #0x48b68c
0048b600  ldr        x0, [x19, #0x88]
0048b604  ldr        x8, [x0]
0048b608  ldr        x8, [x8, #0x10]
0048b60c  blr        x8
0048b610  adrp       x1, #0x7ab000
0048b614  ldr        x1, [x1, #0x6b8]
0048b618  adrp       x2, #0xc4000
0048b61c  add        x2, x2, #0x28f
0048b620  b          #0x48b658
0048b624  ldr        w2, [x19, #0x320]
0048b628  ldr        w3, [x19, #0x31c]
0048b62c  ldrb       w1, [x19, #0x324]
0048b630  add        x20, x19, #0xe0
0048b634  mov        x0, x20
0048b638  bl         #0x4bf684
0048b63c  tbnz       w0, #0, #0x48b648
0048b640  mov        x0, x20
0048b644  bl         #0x4bf918
0048b648  adrp       x1, #0x7ab000
0048b64c  ldr        x1, [x1, #0x730]
0048b650  adrp       x2, #0xda000
0048b654  add        x2, x2, #0xccd
0048b658  mov        x0, x19
0048b65c  ldp        x29, x30, [sp, #0x20]
0048b660  ldp        x20, x19, [sp, #0x10]
0048b664  ldr        x21, [sp], #0x30
0048b668  b          #0x3d4ebc
0048b66c  adrp       x8, #0x7aa000
0048b670  ldr        x8, [x8, #0x7b0]
0048b674  adrp       x1, #0xb6000
0048b678  add        x1, x1, #0x7b4
0048b67c  mov        w2, #0x15c3
0048b680  ldr        x0, [x8]
0048b684  bl         #0x2fd008
0048b688  mov        w20, wzr
0048b68c  adrp       x8, #0x7aa000
0048b690  ldr        x8, [x8, #0x7a8]
0048b694  ldrb       w8, [x8]
0048b698  cbz        w8, #0x48b6c4
0048b69c  mov        w0, #0x4f
0048b6a0  bl         #0x2fd15c
0048b6a4  tbz        w0, #0, #0x48b6c4
0048b6a8  adrp       x8, #0x7aa000
0048b6ac  ldr        x8, [x8, #0x7b0]
0048b6b0  adrp       x2, #0x6a000
0048b6b4  add        x2, x2, #0x3b8
0048b6b8  mov        w1, #0x4f
0048b6bc  ldr        x0, [x8]
0048b6c0  bl         #0x2fe5e4
0048b6c4  ldr        x0, [x19, #0x98]
0048b6c8  add        x21, x19, #0xe0
0048b6cc  bl         #0x4a71d8
0048b6d0  ldr        x8, [x19, #0x98]
0048b6d4  mov        w1, w0
0048b6d8  mov        w2, #0x3fc
0048b6dc  mov        x0, x21
0048b6e0  ldr        w4, [x8, #8]
0048b6e4  mov        w3, w20
0048b6e8  mov        w5, wzr
0048b6ec  bl         #0x4be14c
0048b6f0  adrp       x8, #0x7aa000
0048b6f4  ldr        x8, [x8, #0x7b0]
0048b6f8  ldp        x29, x30, [sp, #0x20]
0048b6fc  ldp        x20, x19, [sp, #0x10]
0048b700  adrp       x1, #0xb6000
0048b704  ldr        x0, [x8]
0048b708  adrp       x3, #0xbf000
0048b70c  add        x1, x1, #0x7b4
0048b710  add        x3, x3, #0xeda
0048b714  mov        w2, #0x15c8
0048b718  ldr        x21, [sp], #0x30
0048b71c  b          #0x2fe71c
0048b720  sub        sp, sp, #0xa0
0048b724  stp        x28, x27, [sp, #0x40]
0048b728  stp        x26, x25, [sp, #0x50]
0048b72c  stp        x24, x23, [sp, #0x60]
0048b730  stp        x22, x21, [sp, #0x70]
0048b734  stp        x20, x19, [sp, #0x80]
0048b738  stp        x29, x30, [sp, #0x90]
0048b73c  add        x29, sp, #0x90
0048b740  mrs        x8, tpidr_el0
0048b744  str        x8, [sp, #8]
0048b748  ldr        x8, [x8, #0x28]
0048b74c  mov        x19, x1
0048b750  mov        x20, x0
0048b754  mov        w22, #1
0048b758  str        x8, [sp, #0x38]
0048b75c  ldrb       w8, [x1]
0048b760  cbz        w8, #0x48b790
0048b764  ldrb       w8, [x20, #0x2e5]
0048b768  cbz        w8, #0x48b788
0048b76c  adrp       x8, #0x7aa000
0048b770  ldr        x8, [x8, #0x7b0]
0048b774  adrp       x1, #0xb6000
0048b778  add        x1, x1, #0x7b4
0048b77c  mov        w2, #0x1118
0048b780  ldr        x0, [x8]
0048b784  bl         #0x2fd008
0048b788  mov        w28, #3
0048b78c  b          #0x48b794
0048b790  mov        w28, #1
0048b794  add        x8, x20, #0xe8
0048b798  str        x8, [sp, #0x18]
0048b79c  add        x8, x20, #0xec
0048b7a0  str        x8, [sp, #0x10]
0048b7a4  adrp       x27, #0x7aa000
0048b7a8  ldr        x27, [x27, #0x7b0]
0048b7ac  add        x21, x20, #0xe0
0048b7b0  add        x26, x20, #0xe4
0048b7b4  str        x26, [sp, #0x20]
0048b7b8  mov        x0, x21
0048b7bc  bl         #0x4bed04
0048b7c0  mov        w24, w0
0048b7c4  mov        x0, x21
0048b7c8  bl         #0x4be9d8
0048b7cc  mov        w8, #0xfdf0
0048b7d0  movk       w8, #5, lsl #16
0048b7d4  cmp        w24, w8
0048b7d8  and        w25, w0, #0xffff
0048b7dc  b.ne       #0x48b7fc
0048b7e0  subs       w25, w25, #0x10
0048b7e4  b.ne       #0x48b7fc
0048b7e8  ldr        x0, [x27]
0048b7ec  adrp       x1, #0xb6000
0048b7f0  mov        w2, #0x1123
0048b7f4  add        x1, x1, #0x7b4
0048b7f8  bl         #0x2fd008
0048b7fc  adrp       x8, #0x7aa000
0048b800  ldr        x8, [x8, #0x7a8]
0048b804  ldrb       w8, [x8]
0048b808  cbz        w8, #0x48b834
0048b80c  mov        w0, #0x4f
0048b810  bl         #0x2fd15c
0048b814  tbz        w0, #0, #0x48b834
0048b818  ldr        x0, [x27]
0048b81c  adrp       x2, #0xbb000
0048b820  mov        w1, #0x4f
0048b824  add        x2, x2, #0x45c
0048b828  mov        w3, w24
0048b82c  mov        w4, w25
0048b830  bl         #0x2fe5e4
0048b834  ldr        x0, [x20, #0x98]
0048b838  ldr        x8, [x0]
0048b83c  ldr        x8, [x8, #0xf0]
0048b840  blr        x8
0048b844  tbnz       w0, #0, #0x48b85c
0048b848  ldr        x0, [x27]
0048b84c  adrp       x1, #0xb6000
0048b850  mov        w2, #0x1128
0048b854  add        x1, x1, #0x7b4
0048b858  bl         #0x2fd008
0048b85c  ldrb       w8, [x19]
0048b860  sub        w28, w28, #1
0048b864  cbz        w8, #0x48b8b0
0048b868  mov        x0, x21
0048b86c  bl         #0x4bef88
0048b870  ldrb       w8, [x20, #0x2e5]
0048b874  add        x23, x20, #0xe0
0048b878  strb       w0, [x23, x8]
0048b87c  ldrb       w8, [x20, #0x2e5]
0048b880  mov        x0, x21
0048b884  add        x8, x23, x8, lsl #2
0048b888  str        w24, [x8, #4]
0048b88c  bl         #0x4bed70
0048b890  ldrb       w8, [x20, #0x2e5]
0048b894  tst        w28, #0xff
0048b898  add        x8, x23, x8, lsl #2
0048b89c  str        w0, [x8, #0x10]
0048b8a0  b.eq       #0x48b938
0048b8a4  mov        x0, x21
0048b8a8  bl         #0x4be7dc
0048b8ac  b          #0x48b938
0048b8b0  ldr        w8, [x26]
0048b8b4  cmn        w8, #1
0048b8b8  b.eq       #0x48b8f4
0048b8bc  ldr        x9, [sp, #0x18]
0048b8c0  ldr        w8, [x9]
0048b8c4  cmn        w8, #1
0048b8c8  b.eq       #0x48b8fc
0048b8cc  ldr        x9, [sp, #0x10]
0048b8d0  ldr        w8, [x9]
0048b8d4  cmn        w8, #1
0048b8d8  b.eq       #0x48b904
0048b8dc  ldr        x0, [x27]
0048b8e0  adrp       x1, #0xb6000
0048b8e4  mov        w2, #0x114c
0048b8e8  add        x1, x1, #0x7b4
0048b8ec  bl         #0x2fd008
0048b8f0  b          #0x48b938
0048b8f4  mov        x23, xzr
0048b8f8  b          #0x48b90c
0048b8fc  mov        w23, #1
0048b900  b          #0x48b908
0048b904  mov        w23, #2
0048b908  mov        x26, x9
0048b90c  mov        x0, x21
0048b910  bl         #0x4bef88
0048b914  add        x22, x20, #0xe0
0048b918  strb       w0, [x22, x23]
0048b91c  mov        x0, x21
0048b920  str        w24, [x26]
0048b924  bl         #0x4bed70
0048b928  ldr        x26, [sp, #0x20]
0048b92c  add        x8, x22, x23, lsl #2
0048b930  mov        w22, #1
0048b934  str        w0, [x8, #0x10]
0048b938  mov        w8, #0xfe
0048b93c  movk       w8, #0x4afd, lsl #16
0048b940  str        w8, [sp, #0x2c]
0048b944  lsr        w8, w24, #8
0048b948  lsr        w9, w24, #0x10
0048b94c  lsr        w10, w24, #0x18
0048b950  lsr        w11, w25, #8
0048b954  mov        w12, #0xfc
0048b958  add        x1, sp, #0x2c
0048b95c  mov        w2, #0xb
0048b960  mov        x0, x20
0048b964  strb       w24, [sp, #0x30]
0048b968  strb       w25, [sp, #0x34]
0048b96c  strb       w12, [sp, #0x36]
0048b970  strb       w8, [sp, #0x31]
0048b974  strb       w9, [sp, #0x32]
0048b978  strb       w10, [sp, #0x33]
0048b97c  strb       w11, [sp, #0x35]
0048b980  strb       w22, [x20, #0x2fd]
0048b984  bl         #0x48e330
0048b988  ldr        w8, [x20, #0x308]
0048b98c  ldrb       w9, [x20, #0x2e5]
0048b990  strb       wzr, [x20, #0x2fd]
0048b994  add        w8, w8, #1
0048b998  add        w9, w9, #1
0048b99c  str        w8, [x20, #0x308]
0048b9a0  and        w8, w9, #0xff
0048b9a4  cmp        w8, #4
0048b9a8  strb       w9, [x20, #0x2e5]
0048b9ac  b.lo       #0x48b9c4
0048b9b0  ldr        x0, [x27]
0048b9b4  adrp       x1, #0xb6000
0048b9b8  mov        w2, #0x1159
0048b9bc  add        x1, x1, #0x7b4
0048b9c0  bl         #0x2fd008
0048b9c4  tst        w28, #0xff
0048b9c8  b.ne       #0x48b7b8
0048b9cc  ldrb       w8, [x19]
0048b9d0  cbz        w8, #0x48b9d8
0048b9d4  strb       wzr, [x19]
0048b9d8  ldr        x8, [sp, #8]
0048b9dc  ldr        x8, [x8, #0x28]
0048b9e0  ldr        x9, [sp, #0x38]
0048b9e4  cmp        x8, x9
0048b9e8  b.ne       #0x48ba0c
0048b9ec  ldp        x29, x30, [sp, #0x90]
0048b9f0  ldp        x20, x19, [sp, #0x80]
0048b9f4  ldp        x22, x21, [sp, #0x70]
0048b9f8  ldp        x24, x23, [sp, #0x60]
0048b9fc  ldp        x26, x25, [sp, #0x50]
0048ba00  ldp        x28, x27, [sp, #0x40]
0048ba04  add        sp, sp, #0xa0
0048ba08  ret        
0048ba0c  bl         #0x75cd40
0048ba10  stp        x20, x19, [sp, #-0x20]!
0048ba14  stp        x29, x30, [sp, #0x10]
0048ba18  add        x29, sp, #0x10
0048ba1c  ldrb       w8, [x0, #0x2fa]
0048ba20  mov        w9, #0x10000
0048ba24  str        w9, [x0, #0x2e4]
0048ba28  mov        x19, x0
0048ba2c  add        w8, w8, #1
0048ba30  and        w9, w8, #0xff
0048ba34  cmp        w9, #1
0048ba38  strb       wzr, [x0, #0x2e9]
0048ba3c  strb       w8, [x0, #0x2fa]
0048ba40  b.hi       #0x48babc
0048ba44  adrp       x8, #0x7aa000
0048ba48  ldr        x8, [x8, #0x7a8]
0048ba4c  ldrb       w8, [x8]
0048ba50  cbz        w8, #0x48ba7c
0048ba54  mov        w0, #0xc
0048ba58  bl         #0x2fd15c
0048ba5c  tbz        w0, #0, #0x48ba7c
0048ba60  adrp       x8, #0x7aa000
0048ba64  ldr        x8, [x8, #0x7b0]
0048ba68  adrp       x2, #0xbf000
0048ba6c  add        x2, x2, #0xf66
0048ba70  mov        w1, #0xc
0048ba74  ldr        x0, [x8]
0048ba78  bl         #0x2fe5e4
0048ba7c  ldr        x0, [x19, #0x98]
0048ba80  add        x20, x19, #0xe0
0048ba84  bl         #0x4a71d8
0048ba88  ldr        x8, [x19, #0x98]
0048ba8c  mov        w1, w0
0048ba90  mov        w2, #0x1000
0048ba94  mov        w3, #1
0048ba98  ldr        w4, [x8, #8]
0048ba9c  ldrb       w5, [x8, #0x22b]
0048baa0  mov        x0, x20
0048baa4  bl         #0x4be14c
0048baa8  adrp       x1, #0x7ab000
0048baac  ldr        x1, [x1, #0x700]
0048bab0  adrp       x2, #0x7c000
0048bab4  add        x2, x2, #0xb0d
0048bab8  b          #0x48badc
0048babc  ldr        x0, [x19, #0x88]
0048bac0  ldr        x8, [x0]
0048bac4  ldr        x8, [x8, #0x10]
0048bac8  blr        x8
0048bacc  adrp       x1, #0x7ab000
0048bad0  ldr        x1, [x1, #0x6b8]
0048bad4  adrp       x2, #0xc4000
0048bad8  add        x2, x2, #0x28f
0048badc  ldp        x29, x30, [sp, #0x10]
0048bae0  mov        x0, x19
0048bae4  ldp        x20, x19, [sp], #0x20
0048bae8  b          #0x3d4ebc
0048baec  stp        x20, x19, [sp, #-0x20]!
0048baf0  stp        x29, x30, [sp, #0x10]
0048baf4  add        x29, sp, #0x10
0048baf8  mov        x20, x1
0048bafc  adrp       x1, #0xd1000
0048bb00  mov        x19, x0
0048bb04  add        x0, x0, #8
0048bb08  add        x1, x1, #0x2cb
0048bb0c  mov        x2, x20
0048bb10  bl         #0x39bedc
0048bb14  ldrb       w8, [x20]
0048bb18  cmp        w8, #3
0048bb1c  b.eq       #0x48bb54
0048bb20  cmp        w8, #2
0048bb24  b.ne       #0x48bb70
0048bb28  ldr        x0, [x19, #0x90]
0048bb2c  strb       wzr, [x19, #0x2fe]
0048bb30  add        x1, x19, #0xb0
0048bb34  ldr        x8, [x0]
0048bb38  ldr        x8, [x8, #0x50]
0048bb3c  blr        x8
0048bb40  ldr        x0, [x19, #0x90]
0048bb44  ldr        x8, [x0]
0048bb48  ldr        x8, [x8, #0x30]
0048bb4c  blr        x8
0048bb50  b          #0x48bb68
0048bb54  ldr        x0, [x19, #0x90]
0048bb58  add        x1, x19, #0xb0
0048bb5c  ldr        x8, [x0]
0048bb60  ldr        x8, [x8, #0x58]
0048bb64  blr        x8
0048bb68  mov        x0, xzr
0048bb6c  b          #0x48bb78
0048bb70  adrp       x0, #0x7ab000
0048bb74  ldr        x0, [x0, #0x6e8]
0048bb78  ldp        x29, x30, [sp, #0x10]
0048bb7c  ldp        x20, x19, [sp], #0x20
0048bb80  ret        
0048bb84  stp        d11, d10, [sp, #-0x80]!
0048bb88  stp        d9, d8, [sp, #0x10]
0048bb8c  str        x28, [sp, #0x20]
0048bb90  stp        x26, x25, [sp, #0x30]
0048bb94  stp        x24, x23, [sp, #0x40]
0048bb98  stp        x22, x21, [sp, #0x50]
0048bb9c  stp        x20, x19, [sp, #0x60]
0048bba0  stp        x29, x30, [sp, #0x70]
0048bba4  add        x29, sp, #0x70
0048bba8  sub        sp, sp, #0x730
0048bbac  mrs        x24, tpidr_el0
0048bbb0  ldr        x8, [x24, #0x28]
0048bbb4  mov        x20, x1
0048bbb8  adrp       x1, #0x8e000
0048bbbc  mov        x19, x0
0048bbc0  add        x25, sp, #0xa0
0048bbc4  add        x0, x0, #8
0048bbc8  add        x1, x1, #0x56c
0048bbcc  mov        x2, x20
0048bbd0  str        x8, [x25, #0x688]
0048bbd4  bl         #0x39bedc
0048bbd8  ldrb       w8, [x20]
0048bbdc  sub        w8, w8, #2
0048bbe0  cmp        w8, #0xb
0048bbe4  b.hi       #0x48bf68
0048bbe8  adrp       x9, #0x154000
0048bbec  add        x9, x9, #0xe06
0048bbf0  adr        x10, #0x48bc04
0048bbf4  ldrh       w11, [x9, x8, lsl #1]
0048bbf8  add        x10, x10, x11, lsl #2
0048bbfc  mov        x0, xzr
0048bc00  br         x10
0048bc04  ldrb       w8, [x20, #1]
0048bc08  cmp        w8, #8
0048bc0c  b.ne       #0x48bc58
0048bc10  adrp       x8, #0x7aa000
0048bc14  ldr        x8, [x8, #0x7a8]
0048bc18  ldrb       w8, [x8]
0048bc1c  cbz        w8, #0x48bc48
0048bc20  mov        w0, #0xc
0048bc24  bl         #0x2fd15c
0048bc28  tbz        w0, #0, #0x48bc48
0048bc2c  adrp       x8, #0x7aa000
0048bc30  ldr        x8, [x8, #0x7b0]
0048bc34  adrp       x2, #0xcc000
0048bc38  add        x2, x2, #0xf4d
0048bc3c  mov        w1, #0xc
0048bc40  ldr        x0, [x8]
0048bc44  bl         #0x2fe5e4
0048bc48  ldr        w8, [x19, #0x29c]
0048bc4c  orr        w8, w8, #0x100
0048bc50  str        w8, [x19, #0x29c]
0048bc54  ldrb       w8, [x20, #1]
0048bc58  sub        w8, w8, #1
0048bc5c  cmp        w8, #9
0048bc60  b.hi       #0x48c210
0048bc64  adrp       x9, #0x154000
0048bc68  add        x9, x9, #0xe1e
0048bc6c  adr        x10, #0x48bc7c
0048bc70  ldrh       w11, [x9, x8, lsl #1]
0048bc74  add        x10, x10, x11, lsl #2
0048bc78  br         x10
0048bc7c  adrp       x8, #0x7aa000
0048bc80  ldr        x8, [x8, #0x7a8]
0048bc84  ldrb       w8, [x8]
0048bc88  cbz        w8, #0x48bcb4
0048bc8c  mov        w0, #0xc
0048bc90  bl         #0x2fd15c
0048bc94  tbz        w0, #0, #0x48bcb4
0048bc98  adrp       x8, #0x7aa000
0048bc9c  ldr        x8, [x8, #0x7b0]
0048bca0  adrp       x2, #0xd5000
0048bca4  add        x2, x2, #0x61b
0048bca8  mov        w1, #0xc
0048bcac  ldr        x0, [x8]
0048bcb0  bl         #0x2fe5e4
0048bcb4  ldr        w8, [x19, #0x29c]
0048bcb8  orr        w8, w8, #2
0048bcbc  b          #0x48c20c
0048bcc0  stp        xzr, xzr, [x25]
0048bcc4  str        xzr, [x25, #0x10]
0048bcc8  ldr        x8, [x19, #0x98]
0048bccc  ldr        w9, [x8, #8]
0048bcd0  cmp        w9, #1
0048bcd4  b.ne       #0x48bce8
0048bcd8  add        x1, sp, #0xa0
0048bcdc  mov        x0, x19
0048bce0  bl         #0x48c5e0
0048bce4  ldr        x8, [x19, #0x98]
0048bce8  ldrb       w8, [x8, #0x22a]
0048bcec  cbz        w8, #0x48bcf8
0048bcf0  mov        x0, x19
0048bcf4  bl         #0x48c9a4
0048bcf8  adrp       x20, #0x7aa000
0048bcfc  ldr        x20, [x20, #0x7a8]
0048bd00  ldrb       w8, [x20]
0048bd04  cbz        w8, #0x48bd30
0048bd08  mov        w0, #0xc
0048bd0c  bl         #0x2fd15c
0048bd10  tbz        w0, #0, #0x48bd30
0048bd14  adrp       x8, #0x7aa000
0048bd18  ldr        x8, [x8, #0x7b0]
0048bd1c  adrp       x2, #0xda000
0048bd20  add        x2, x2, #0xcf7
0048bd24  mov        w1, #0xc
0048bd28  ldr        x0, [x8]
0048bd2c  bl         #0x2fe5e4
0048bd30  ldr        x0, [x19, #0x90]
0048bd34  ldr        x8, [x0]
0048bd38  ldr        x8, [x8, #0x48]
0048bd3c  blr        x8
0048bd40  adrp       x2, #0x7ab000
0048bd44  ldr        x2, [x2, #0x740]
0048bd48  mov        x1, x0
0048bd4c  add        x0, sp, #0x78
0048bd50  mov        w4, #8
0048bd54  mov        x3, x19
0048bd58  bl         #0x4953e8
0048bd5c  ldr        x8, [x19, #0x98]
0048bd60  ldr        w8, [x8, #8]
0048bd64  cmp        w8, #3
0048bd68  b.ne       #0x48bd80
0048bd6c  add        x1, sp, #0x78
0048bd70  mov        x0, x19
0048bd74  bl         #0x48d33c
0048bd78  ldr        x8, [x19, #0x98]
0048bd7c  ldr        w8, [x8, #8]
0048bd80  cmp        w8, #2
0048bd84  b.ne       #0x48bd94
0048bd88  add        x1, sp, #0x78
0048bd8c  mov        x0, x19
0048bd90  bl         #0x48d9b0
0048bd94  add        x0, sp, #0x78
0048bd98  bl         #0x495674
0048bd9c  ldr        x8, [x19, #0x98]
0048bda0  ldr        w8, [x8, #8]
0048bda4  cmp        w8, #3
0048bda8  b.ne       #0x48bdd4
0048bdac  mov        x0, x19
0048bdb0  mov        x1, x19
0048bdb4  bl         #0x48ca7c
0048bdb8  ldr        x0, [x19, #0x98]
0048bdbc  add        x1, sp, #0xb8
0048bdc0  bl         #0x4abe3c
0048bdc4  tbz        w0, #0, #0x48bdd4
0048bdc8  ldr        x1, [x25, #0x18]
0048bdcc  mov        x0, x19
0048bdd0  bl         #0x48cefc
0048bdd4  mov        x0, x19
0048bdd8  mov        x1, x19
0048bddc  bl         #0x48cfd0
0048bde0  ldrb       w8, [x20]
0048bde4  cbz        w8, #0x48be10
0048bde8  mov        w0, #0xc
0048bdec  bl         #0x2fd15c
0048bdf0  tbz        w0, #0, #0x48be10
0048bdf4  adrp       x8, #0x7aa000
0048bdf8  ldr        x8, [x8, #0x7b0]
0048bdfc  adrp       x2, #0x59000
0048be00  add        x2, x2, #0xf1
0048be04  mov        w1, #0xc
0048be08  ldr        x0, [x8]
0048be0c  bl         #0x2fe5e4
0048be10  ldr        x0, [x19, #0x90]
0048be14  ldr        x8, [x0]
0048be18  ldr        x8, [x8, #0x48]
0048be1c  blr        x8
0048be20  adrp       x2, #0x7ab000
0048be24  ldr        x2, [x2, #0x740]
0048be28  mov        x1, x0
0048be2c  add        x0, sp, #0x50
0048be30  mov        w4, #0xa
0048be34  mov        x3, x19
0048be38  bl         #0x4953e8
0048be3c  ldr        x0, [sp, #0x68]
0048be40  ldr        x8, [x0]
0048be44  ldr        x8, [x8, #0x30]
0048be48  blr        x8
0048be4c  ldr        x8, [x0]
0048be50  ldr        x8, [x8, #0x28]
0048be54  blr        x8
0048be58  ldr        x8, [x0]
0048be5c  add        x1, sp, #0x50
0048be60  mov        w2, #1
0048be64  mov        w4, #5
0048be68  ldr        x8, [x8, #0x50]
0048be6c  mov        w3, wzr
0048be70  mov        w20, #1
0048be74  blr        x8
0048be78  ldr        x0, [sp, #0x68]
0048be7c  ldr        x8, [x0]
0048be80  ldr        x8, [x8, #0x30]
0048be84  blr        x8
0048be88  ldr        x8, [x0]
0048be8c  ldr        x8, [x8, #0x10]
0048be90  blr        x8
0048be94  ldr        x8, [x0]
0048be98  add        x1, sp, #0x50
0048be9c  mov        w3, #6
0048bea0  mov        w2, wzr
0048bea4  ldr        x8, [x8, #0x78]
0048bea8  blr        x8
0048beac  adrp       x8, #0xe2000
0048beb0  ldr        q0, [x8, #0x120]
0048beb4  ldr        x0, [sp, #0x68]
0048beb8  str        q0, [sp, #0x10]
0048bebc  ldr        x8, [x0]
0048bec0  ldr        x8, [x8, #0x30]
0048bec4  blr        x8
0048bec8  ldr        x8, [x0]
0048becc  ldr        x8, [x8, #0x28]
0048bed0  blr        x8
0048bed4  ldr        x8, [x0]
0048bed8  add        x1, sp, #0x50
0048bedc  add        x2, sp, #0x10
0048bee0  ldr        x8, [x8, #0x10]
0048bee4  blr        x8
0048bee8  ldr        x8, [x19, #0x98]
0048beec  ldrb       w9, [x8, #0x17]
0048bef0  cbz        w9, #0x48bfa4
0048bef4  adrp       x9, #0xe3000
0048bef8  ldr        d0, [x9, #0x58]
0048befc  strb       w20, [sp, #0xb8]
0048bf00  stur       d0, [x25, #0x1c]
0048bf04  str        wzr, [sp, #0xc4]
0048bf08  ldr        w9, [x8, #8]
0048bf0c  cmp        w9, #3
0048bf10  b.ne       #0x48bf74
0048bf14  ldrb       w20, [x8, #0x344]
0048bf18  tbz        w20, #0, #0x48bf4c
0048bf1c  ldr        x0, [sp, #0x68]
0048bf20  ldr        x8, [x0]
0048bf24  ldr        x8, [x8, #0x30]
0048bf28  blr        x8
0048bf2c  ldr        x8, [x0]
0048bf30  ldr        x8, [x8, #0x10]
0048bf34  blr        x8
0048bf38  ldr        x8, [x0]
0048bf3c  add        x1, sp, #0x50
0048bf40  add        x2, sp, #0xb8
0048bf44  ldr        x8, [x8, #0x88]
0048bf48  blr        x8
0048bf4c  tbz        w20, #1, #0x48bfa4
0048bf50  ldr        x0, [sp, #0x68]
0048bf54  mov        w8, #1
0048bf58  mov        w9, #5
0048bf5c  str        w8, [sp, #0xc4]
0048bf60  str        w9, [sp, #0xbc]
0048bf64  b          #0x48bf78
0048bf68  adrp       x0, #0x7ab000
0048bf6c  ldr        x0, [x0, #0x718]
0048bf70  b          #0x48c5a4
0048bf74  ldr        x0, [sp, #0x68]
0048bf78  ldr        x8, [x0]
0048bf7c  ldr        x8, [x8, #0x30]
0048bf80  blr        x8
0048bf84  ldr        x8, [x0]
0048bf88  ldr        x8, [x8, #0x10]
0048bf8c  blr        x8
0048bf90  ldr        x8, [x0]
0048bf94  add        x1, sp, #0x50
0048bf98  add        x2, sp, #0xb8
0048bf9c  ldr        x8, [x8, #0x88]
0048bfa0  blr        x8
0048bfa4  ldr        x0, [sp, #0x68]
0048bfa8  str        wzr, [sp, #0xc]
0048bfac  ldr        x8, [x0]
0048bfb0  ldr        x8, [x8, #0x30]
0048bfb4  blr        x8
0048bfb8  ldr        x8, [x0]
0048bfbc  ldr        x8, [x8, #0x10]
0048bfc0  blr        x8
0048bfc4  ldr        x8, [x0]
0048bfc8  add        x1, sp, #0x50
0048bfcc  mov        w2, #7
0048bfd0  mov        w3, #1
0048bfd4  ldr        x8, [x8, #0x78]
0048bfd8  blr        x8
0048bfdc  ldr        x0, [sp, #0x68]
0048bfe0  ldr        x8, [x0]
0048bfe4  ldr        x8, [x8, #0x30]
0048bfe8  blr        x8
0048bfec  ldr        x8, [x0]
0048bff0  ldr        x8, [x8, #0x10]
0048bff4  blr        x8
0048bff8  ldr        x8, [x0]
0048bffc  add        x1, sp, #0x50
0048c000  add        x4, sp, #0xc
0048c004  mov        w2, #7
0048c008  ldr        x8, [x8, #0x70]
0048c00c  mov        w3, #1
0048c010  blr        x8
0048c014  add        x0, sp, #0x50
0048c018  bl         #0x495674
0048c01c  ldr        x0, [x19, #0x98]
0048c020  bl         #0x48d1b8
0048c024  tbz        w0, #0, #0x48c310
0048c028  ldr        x8, [x19, #0x98]
0048c02c  ldr        w8, [x8, #8]
0048c030  and        w8, w8, #0xfffffffe
0048c034  cmp        w8, #2
0048c038  b.ne       #0x48c310
0048c03c  ldr        x0, [x19, #0x90]
0048c040  ldr        x8, [x0]
0048c044  ldr        x8, [x8, #0x48]
0048c048  blr        x8
0048c04c  mov        x1, x0
0048c050  add        x0, sp, #0x28
0048c054  bl         #0x49538c
0048c058  ldr        x0, [x19, #0x98]
0048c05c  ldr        w8, [x0, #8]
0048c060  cmp        w8, #2
0048c064  b.ne       #0x48c2f4
0048c068  ldr        x8, [x0]
0048c06c  ldr        x8, [x8, #0x50]
0048c070  blr        x8
0048c074  add        x0, sp, #0xb8
0048c078  mov        w1, wzr
0048c07c  mov        w2, wzr
0048c080  bl         #0x4ae55c
0048c084  ldr        x8, [x19, #0x98]
0048c088  add        x0, sp, #0xb8
0048c08c  mov        w2, #0x18
0048c090  add        x1, x8, #0x4c
0048c094  bl         #0x4ba140
0048c098  add        x0, sp, #0xb8
0048c09c  add        x1, sp, #0x28
0048c0a0  bl         #0x4ba14c
0048c0a4  b          #0x48c300
0048c0a8  adrp       x8, #0x7aa000
0048c0ac  ldr        x8, [x8, #0x7a8]
0048c0b0  ldrb       w8, [x8]
0048c0b4  cbz        w8, #0x48c0e0
0048c0b8  mov        w0, #0xc
0048c0bc  bl         #0x2fd15c
0048c0c0  tbz        w0, #0, #0x48c0e0
0048c0c4  adrp       x8, #0x7aa000
0048c0c8  ldr        x8, [x8, #0x7b0]
0048c0cc  adrp       x2, #0xcc000
0048c0d0  add        x2, x2, #0xf60
0048c0d4  mov        w1, #0xc
0048c0d8  ldr        x0, [x8]
0048c0dc  bl         #0x2fe5e4
0048c0e0  ldr        w8, [x19, #0x29c]
0048c0e4  orr        w8, w8, #0x20
0048c0e8  b          #0x48c20c
0048c0ec  adrp       x8, #0x7aa000
0048c0f0  ldr        x8, [x8, #0x7a8]
0048c0f4  ldrb       w8, [x8]
0048c0f8  cbz        w8, #0x48c124
0048c0fc  mov        w0, #0xc
0048c100  bl         #0x2fd15c
0048c104  tbz        w0, #0, #0x48c124
0048c108  adrp       x8, #0x7aa000
0048c10c  ldr        x8, [x8, #0x7b0]
0048c110  adrp       x2, #0xad000
0048c114  add        x2, x2, #0x468
0048c118  mov        w1, #0xc
0048c11c  ldr        x0, [x8]
0048c120  bl         #0x2fe5e4
0048c124  ldr        w8, [x19, #0x29c]
0048c128  orr        w8, w8, #0x400
0048c12c  b          #0x48c20c
0048c130  adrp       x8, #0x7aa000
0048c134  ldr        x8, [x8, #0x7a8]
0048c138  ldrb       w8, [x8]
0048c13c  cbz        w8, #0x48c168
0048c140  mov        w0, #0xc
0048c144  bl         #0x2fd15c
0048c148  tbz        w0, #0, #0x48c168
0048c14c  adrp       x8, #0x7aa000
0048c150  ldr        x8, [x8, #0x7b0]
0048c154  adrp       x2, #0x97000
0048c158  add        x2, x2, #0x203
0048c15c  mov        w1, #0xc
0048c160  ldr        x0, [x8]
0048c164  bl         #0x2fe5e4
0048c168  ldr        w8, [x19, #0x29c]
0048c16c  orr        w8, w8, #0x10
0048c170  b          #0x48c20c
0048c174  adrp       x8, #0x7aa000
0048c178  ldr        x8, [x8, #0x7a8]
0048c17c  ldrb       w8, [x8]
0048c180  cbz        w8, #0x48c1ac
0048c184  mov        w0, #0xc
0048c188  bl         #0x2fd15c
0048c18c  tbz        w0, #0, #0x48c1ac
0048c190  adrp       x8, #0x7aa000
0048c194  ldr        x8, [x8, #0x7b0]
0048c198  adrp       x2, #0x9b000
0048c19c  add        x2, x2, #0x861
0048c1a0  mov        w1, #0xc
0048c1a4  ldr        x0, [x8]
0048c1a8  bl         #0x2fe5e4
0048c1ac  ldr        w8, [x19, #0x29c]
0048c1b0  orr        w8, w8, #0x40
0048c1b4  b          #0x48c20c
0048c1b8  ldrb       w8, [x19, #0x2e3]
0048c1bc  add        w8, w8, #1
0048c1c0  cmp        w8, #3
0048c1c4  strb       w8, [x19, #0x2e3]
0048c1c8  b.ne       #0x48c210
0048c1cc  adrp       x8, #0x7aa000
0048c1d0  ldr        x8, [x8, #0x7a8]
0048c1d4  ldrb       w8, [x8]
0048c1d8  cbz        w8, #0x48c204
0048c1dc  mov        w0, #0xc
0048c1e0  bl         #0x2fd15c
0048c1e4  tbz        w0, #0, #0x48c204
0048c1e8  adrp       x8, #0x7aa000
0048c1ec  ldr        x8, [x8, #0x7b0]
0048c1f0  adrp       x2, #0x81000
0048c1f4  add        x2, x2, #0x157
0048c1f8  mov        w1, #0xc
0048c1fc  ldr        x0, [x8]
; region 0x4bde00-0x4bf600 PatchLoader::Init area
004bde00  mov        x0, sp
004bde04  mov        w2, #6
004bde08  mov        x1, x20
004bde0c  bl         #0x498604
004bde10  cmp        w23, w0, uxtb
004bde14  b.eq       #0x4bde1c
004bde18  strb       wzr, [x19]
004bde1c  ldr        w8, [x20]
004bde20  and        w9, w8, #0xff0000
004bde24  cmp        w9, #0x30, lsl #12
004bde28  b.eq       #0x4bde30
004bde2c  strb       wzr, [x19]
004bde30  and        w9, w21, #0xff000000
004bde34  orr        w8, w8, w9
004bde38  str        w8, [x20]
004bde3c  ldr        x8, [x22, #0x28]
004bde40  ldr        x9, [sp, #8]
004bde44  cmp        x8, x9
004bde48  b.ne       #0x4bde64
004bde4c  ldp        x29, x30, [sp, #0x40]
004bde50  ldp        x20, x19, [sp, #0x30]
004bde54  ldp        x22, x21, [sp, #0x20]
004bde58  ldr        x23, [sp, #0x10]
004bde5c  add        sp, sp, #0x50
004bde60  ret        
004bde64  bl         #0x75cd40
004bde68  mov        w0, #3
004bde6c  ret        
004bde70  str        x19, [sp, #-0x20]!
004bde74  stp        x29, x30, [sp, #0x10]
004bde78  add        x29, sp, #0x10
004bde7c  ldrb       w8, [x0]
004bde80  mov        x19, x0
004bde84  cbnz       w8, #0x4bdea4
004bde88  adrp       x8, #0x7aa000
004bde8c  ldr        x8, [x8, #0x7b0]
004bde90  adrp       x1, #0x78000
004bde94  add        x1, x1, #0x47c
004bde98  mov        w2, #0x9b
004bde9c  ldr        x0, [x8]
004bdea0  bl         #0x2fd008
004bdea4  ldrb       w8, [x19, #4]
004bdea8  ldp        x29, x30, [sp, #0x10]
004bdeac  ubfx       w0, w8, #1, #1
004bdeb0  ldr        x19, [sp], #0x20
004bdeb4  ret        
004bdeb8  str        x19, [sp, #-0x20]!
004bdebc  stp        x29, x30, [sp, #0x10]
004bdec0  add        x29, sp, #0x10
004bdec4  ldrb       w8, [x0]
004bdec8  mov        x19, x0
004bdecc  cbnz       w8, #0x4bdeec
004bded0  adrp       x8, #0x7aa000
004bded4  ldr        x8, [x8, #0x7b0]
004bded8  adrp       x1, #0x78000
004bdedc  add        x1, x1, #0x47c
004bdee0  mov        w2, #0xa2
004bdee4  ldr        x0, [x8]
004bdee8  bl         #0x2fd008
004bdeec  ldr        w8, [x19, #4]
004bdef0  ldp        x29, x30, [sp, #0x10]
004bdef4  ubfx       w0, w8, #5, #0xb
004bdef8  ldr        x19, [sp], #0x20
004bdefc  ret        
004bdf00  str        x19, [sp, #-0x20]!
004bdf04  stp        x29, x30, [sp, #0x10]
004bdf08  add        x29, sp, #0x10
004bdf0c  ldrb       w8, [x0]
004bdf10  mov        x19, x0
004bdf14  cbnz       w8, #0x4bdf34
004bdf18  adrp       x8, #0x7aa000
004bdf1c  ldr        x8, [x8, #0x7b0]
004bdf20  adrp       x1, #0x78000
004bdf24  add        x1, x1, #0x47c
004bdf28  mov        w2, #0xaa
004bdf2c  ldr        x0, [x8]
004bdf30  bl         #0x2fd008
004bdf34  ldr        w0, [x19, #8]
004bdf38  ldp        x29, x30, [sp, #0x10]
004bdf3c  ldr        x19, [sp], #0x20
004bdf40  ret        
004bdf44  str        x19, [sp, #-0x20]!
004bdf48  stp        x29, x30, [sp, #0x10]
004bdf4c  add        x29, sp, #0x10
004bdf50  ldrb       w8, [x0]
004bdf54  mov        x19, x0
004bdf58  cbnz       w8, #0x4bdf78
004bdf5c  adrp       x8, #0x7aa000
004bdf60  ldr        x8, [x8, #0x7b0]
004bdf64  adrp       x1, #0x78000
004bdf68  add        x1, x1, #0x47c
004bdf6c  mov        w2, #0xb2
004bdf70  ldr        x0, [x8]
004bdf74  bl         #0x2fd008
004bdf78  ldr        w0, [x19, #0xc]
004bdf7c  ldp        x29, x30, [sp, #0x10]
004bdf80  ldr        x19, [sp], #0x20
004bdf84  ret        
004bdf88  str        x19, [sp, #-0x20]!
004bdf8c  stp        x29, x30, [sp, #0x10]
004bdf90  add        x29, sp, #0x10
004bdf94  ldrb       w8, [x0]
004bdf98  mov        x19, x0
004bdf9c  cbnz       w8, #0x4bdfbc
004bdfa0  adrp       x8, #0x7aa000
004bdfa4  ldr        x8, [x8, #0x7b0]
004bdfa8  adrp       x1, #0x78000
004bdfac  add        x1, x1, #0x47c
004bdfb0  mov        w2, #0xba
004bdfb4  ldr        x0, [x8]
004bdfb8  bl         #0x2fd008
004bdfbc  ldr        w0, [x19, #0x10]
004bdfc0  ldp        x29, x30, [sp, #0x10]
004bdfc4  ldr        x19, [sp], #0x20
004bdfc8  ret        
004bdfcc  str        x19, [sp, #-0x20]!
004bdfd0  stp        x29, x30, [sp, #0x10]
004bdfd4  add        x29, sp, #0x10
004bdfd8  ldrb       w8, [x0]
004bdfdc  mov        x19, x0
004bdfe0  cbnz       w8, #0x4be000
004bdfe4  adrp       x8, #0x7aa000
004bdfe8  ldr        x8, [x8, #0x7b0]
004bdfec  adrp       x1, #0x78000
004bdff0  add        x1, x1, #0x47c
004bdff4  mov        w2, #0xc2
004bdff8  ldr        x0, [x8]
004bdffc  bl         #0x2fd008
004be000  ldr        w0, [x19, #0x14]
004be004  ldp        x29, x30, [sp, #0x10]
004be008  ldr        x19, [sp], #0x20
004be00c  ret        
004be010  ldp        w8, w9, [x0]
004be014  ubfiz      w10, w2, #5, #0xb
004be018  orr        w8, w8, w10
004be01c  orr        w9, w9, w1
004be020  stp        w8, w9, [x0]
004be024  ret        
004be028  str        w1, [x0, #0x10]
004be02c  ret        
004be030  sub        sp, sp, #0x40
004be034  stp        x22, x21, [sp, #0x10]
004be038  stp        x20, x19, [sp, #0x20]
004be03c  stp        x29, x30, [sp, #0x30]
004be040  add        x29, sp, #0x30
004be044  mrs        x22, tpidr_el0
004be048  ldr        x8, [x22, #0x28]
004be04c  mov        w21, w2
004be050  mov        x19, x0
004be054  mov        x20, x1
004be058  str        x8, [sp, #8]
004be05c  ldrb       w8, [x0, #3]
004be060  cbz        w8, #0x4be080
004be064  adrp       x8, #0x7aa000
004be068  ldr        x8, [x8, #0x7b0]
004be06c  adrp       x1, #0x78000
004be070  add        x1, x1, #0x47c
004be074  mov        w2, #0x106
004be078  ldr        x0, [x8]
004be07c  bl         #0x2fd008
004be080  ldr        w8, [x19]
004be084  tbz        w21, #0, #0x4be090
004be088  orr        w8, w8, #2
004be08c  str        w8, [x19]
004be090  orr        w8, w8, #0x30000
004be094  mov        x0, sp
004be098  str        w8, [x19]
004be09c  bl         #0x4985fc
004be0a0  mov        x0, sp
004be0a4  mov        w2, #6
004be0a8  mov        x1, x19
004be0ac  bl         #0x498604
004be0b0  ldr        w8, [x19]
004be0b4  orr        w8, w8, w0, lsl #24
004be0b8  str        w8, [x19]
004be0bc  ldr        x0, [x20, #0x18]
004be0c0  ldr        x8, [x0]
004be0c4  ldr        x8, [x8, #0x30]
004be0c8  blr        x8
004be0cc  ldr        x8, [x0]
004be0d0  ldr        x8, [x8, #0x10]
004be0d4  blr        x8
004be0d8  ldr        x8, [x0]
004be0dc  mov        w3, #6
004be0e0  mov        x1, x20
004be0e4  mov        w2, wzr
004be0e8  ldr        x8, [x8, #0x70]
004be0ec  mov        x4, x19
004be0f0  blr        x8
004be0f4  ldr        x8, [x22, #0x28]
004be0f8  ldr        x9, [sp, #8]
004be0fc  cmp        x8, x9
004be100  b.ne       #0x4be118
004be104  ldp        x29, x30, [sp, #0x30]
004be108  ldp        x20, x19, [sp, #0x20]
004be10c  ldp        x22, x21, [sp, #0x10]
004be110  add        sp, sp, #0x40
004be114  ret        
004be118  bl         #0x75cd40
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
004be63c  add        x29, sp, #0x10
004be640  adrp       x8, #0x7aa000
004be644  ldr        x8, [x8, #0x7a8]
004be648  mov        x19, x0
004be64c  ldrb       w8, [x8]
004be650  cbz        w8, #0x4be67c
004be654  mov        w0, #0x97
004be658  bl         #0x2fd15c
004be65c  tbz        w0, #0, #0x4be67c
004be660  adrp       x8, #0x7aa000
004be664  ldr        x8, [x8, #0x7b0]
004be668  adrp       x2, #0xc8000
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
004be6dc  adrp       x8, #0x7aa000
004be6e0  ldr        x8, [x8, #0x7b0]
004be6e4  adrp       x1, #0x85000
004be6e8  add        x1, x1, #0x79d
004be6ec  mov        w2, #0xef
004be6f0  ldr        x0, [x8]
004be6f4  bl         #0x2fd008
004be6f8  adrp       x8, #0x7aa000
004be6fc  ldr        x8, [x8, #0x7b0]
004be700  adrp       x1, #0x85000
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
004be72c  adrp       x8, #0x7aa000
004be730  ldr        x8, [x8, #0x7b0]
004be734  ldp        x29, x30, [sp, #0x10]
004be738  adrp       x1, #0x85000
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
004be764  adrp       x8, #0x7aa000
004be768  ldr        x8, [x8, #0x7a8]
004be76c  mov        x19, x0
004be770  ldrb       w8, [x8]
004be774  cbz        w8, #0x4be7c0
004be778  mov        w0, #0x97
004be77c  bl         #0x2fd15c
004be780  tbz        w0, #0, #0x4be7c0
004be784  adrp       x8, #0x7aa000
004be788  ldr        x8, [x8, #0x7b0]
004be78c  ldr        w3, [x19, #0x40]
004be790  ldr        w4, [x19, #0x28]
004be794  adrp       x9, #0x64000
004be798  ldr        x0, [x8]
004be79c  adrp       x8, #0x90000
004be7a0  add        x8, x8, #0x665
004be7a4  add        x9, x9, #0x325
004be7a8  cmp        w3, w4
004be7ac  adrp       x2, #0x66000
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
004be814  adrp       x22, #0x7aa000
004be818  ldr        x22, [x22, #0x7a8]
004be81c  ldrb       w9, [x22]
004be820  cbz        w9, #0x4be85c
004be824  mov        w0, #0x97
004be828  bl         #0x2fd15c
004be82c  tbz        w0, #0, #0x4be868
004be830  adrp       x8, #0x7aa000
004be834  ldr        x8, [x8, #0x7b0]
004be838  and        w21, w20, #0xffff
004be83c  adrp       x2, #0x9b000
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
004be88c  adrp       x8, #0x7aa000
004be890  ldr        x8, [x8, #0x7b0]
004be894  ldr        w3, [x19, #0x44]
004be898  ldr        w4, [x19, #0x58]
004be89c  adrp       x2, #0xa9000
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
004be8e0  adrp       x8, #0x7aa000
004be8e4  ldr        x8, [x8, #0x7b0]
004be8e8  ldr        w3, [x19, #0x40]
004be8ec  ldr        w4, [x19, #0x28]
004be8f0  adrp       x9, #0x64000
004be8f4  ldr        x0, [x8]
004be8f8  adrp       x8, #0x90000
004be8fc  add        x8, x8, #0x665
004be900  add        x9, x9, #0x325
004be904  cmp        w3, w4
004be908  adrp       x2, #0x66000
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
004be948  adrp       x8, #0x7aa000
004be94c  ldr        x8, [x8, #0x7b0]
004be950  ldr        w3, [x19, #0x40]
004be954  adrp       x2, #0x6a000
004be958  add        x2, x2, #0x4bd
004be95c  ldr        x0, [x8]
004be960  mov        w1, #0x97
004be964  bl         #0x2fe5e4
004be968  ldrb       w8, [x22]
004be96c  cbz        w8, #0x4be9b8
004be970  mov        w0, #0x97
004be974  bl         #0x2fd15c
004be978  tbz        w0, #0, #0x4be9b8
004be97c  adrp       x8, #0x7aa000
004be980  ldr        x8, [x8, #0x7b0]
004be984  ldr        w3, [x19, #0x40]
004be988  ldr        w4, [x19, #0x28]
004be98c  adrp       x9, #0x64000
004be990  ldr        x0, [x8]
004be994  adrp       x8, #0x90000
004be998  add        x8, x8, #0x665
004be99c  add        x9, x9, #0x325
004be9a0  cmp        w3, w4
004be9a4  adrp       x2, #0x66000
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
004bea08  adrp       x8, #0x7aa000
004bea0c  ldr        x8, [x8, #0x7a8]
004bea10  ldrb       w8, [x8]
004bea14  cbz        w8, #0x4bea48
004bea18  mov        w0, #0x97
004bea1c  bl         #0x2fd15c
004bea20  tbz        w0, #0, #0x4bea48
004bea24  adrp       x8, #0x7aa000
004bea28  ldr        x8, [x8, #0x7b0]
004bea2c  adrp       x2, #0x9b000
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
004bea98  adrp       x22, #0x7aa000
004bea9c  ldr        x22, [x22, #0x7a8]
004beaa0  ldrb       w9, [x22]
004beaa4  cbz        w9, #0x4beae0
004beaa8  mov        w0, #0x97
004beaac  bl         #0x2fd15c
004beab0  tbz        w0, #0, #0x4beaec
004beab4  adrp       x8, #0x7aa000
004beab8  ldr        x8, [x8, #0x7b0]
004beabc  and        w21, w20, #0xffff
004beac0  adrp       x2, #0x9b000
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
004beb10  adrp       x8, #0x7aa000
004beb14  ldr        x8, [x8, #0x7b0]
004beb18  ldr        w3, [x19, #0x44]
004beb1c  ldr        w4, [x19, #0x58]
004beb20  adrp       x2, #0xa9000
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
004beb64  adrp       x8, #0x7aa000
004beb68  ldr        x8, [x8, #0x7b0]
004beb6c  ldr        w3, [x19, #0x40]
004beb70  ldr        w4, [x19, #0x28]
004beb74  adrp       x9, #0x64000
004beb78  ldr        x0, [x8]
004beb7c  adrp       x8, #0x90000
004beb80  add        x8, x8, #0x665
004beb84  add        x9, x9, #0x325
004beb88  cmp        w3, w4
004beb8c  adrp       x2, #0x66000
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
004bebcc  adrp       x8, #0x7aa000
004bebd0  ldr        x8, [x8, #0x7b0]
004bebd4  ldr        w3, [x19, #0x40]
004bebd8  adrp       x2, #0x6a000
004bebdc  add        x2, x2, #0x4bd
004bebe0  ldr        x0, [x8]
004bebe4  mov        w1, #0x97
004bebe8  bl         #0x2fe5e4
004bebec  ldrb       w8, [x22]
004bebf0  cbz        w8, #0x4bec2c
004bebf4  mov        w0, #0x97
004bebf8  bl         #0x2fd15c
004bebfc  tbz        w0, #0, #0x4bec2c
004bec00  adrp       x8, #0x7aa000
004bec04  ldr        x8, [x8, #0x7b0]
004bec08  ldp        w3, w4, [x19, #0x40]
004bec0c  ldr        w5, [x19, #0x4c]
004bec10  ldrb       w6, [x19, #0x48]
004bec14  ldr        x0, [x8]
004bec18  ldr        w7, [x19, #0x58]
004bec1c  adrp       x2, #0xad000
004bec20  add        x2, x2, #0x5be
004bec24  mov        w1, #0x97
004bec28  bl         #0x2fe5e4
004bec2c  strb       wzr, [x19, #0x1a0]
004bec30  adrp       x8, #0x7aa000
004bec34  ldr        x8, [x8, #0x7a8]
004bec38  ldrb       w8, [x8]
004bec3c  cbz        w8, #0x4bec88
004bec40  mov        w0, #0x97
004bec44  bl         #0x2fd15c
004bec48  tbz        w0, #0, #0x4bec88
004bec4c  adrp       x8, #0x7aa000
004bec50  ldr        x8, [x8, #0x7b0]
004bec54  ldr        w3, [x19, #0x40]
004bec58  ldr        w4, [x19, #0x28]
004bec5c  adrp       x9, #0x64000
004bec60  ldr        x0, [x8]
004bec64  adrp       x8, #0x90000
004bec68  add        x8, x8, #0x665
004bec6c  add        x9, x9, #0x325
004bec70  cmp        w3, w4
004bec74  adrp       x2, #0x66000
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
004becb8  ldr        x8, [x8, #0x7a8]
004becbc  mov        x19, x0
004becc0  ldrb       w8, [x8]
004becc4  cbz        w8, #0x4becf4
004becc8  mov        w0, #0x97
004beccc  bl         #0x2fd15c
004becd0  tbz        w0, #0, #0x4becf4
004becd4  adrp       x8, #0x7aa000
004becd8  ldr        x8, [x8, #0x7b0]
004becdc  ldrb       w3, [x19, #0x48]
004bece0  adrp       x2, #0x62000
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
004bed10  adrp       x8, #0x7aa000
004bed14  ldr        x8, [x8, #0x7a8]
004bed18  mov        x19, x0
004bed1c  ldrb       w8, [x8]
004bed20  cbz        w8, #0x4bed58
004bed24  mov        w0, #0x97
004bed28  bl         #0x2fd15c
004bed2c  tbz        w0, #0, #0x4bed58
004bed30  adrp       x8, #0x7aa000
004bed34  ldr        x8, [x8, #0x7b0]
004bed38  ldr        w9, [x19, #0x4c]
004bed3c  ldr        w10, [x19, #0x44]
004bed40  adrp       x2, #0xdb000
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
004bed84  adrp       x22, #0x7aa000
004bed88  ldr        x22, [x22, #0x7a8]
004bed8c  mov        x20, x0
004bed90  ldrb       w8, [x22]
004bed94  cbz        w8, #0x4bedc4
004bed98  mov        w0, #0x97
004bed9c  bl         #0x2fd15c
004beda0  tbz        w0, #0, #0x4bedc4
004beda4  adrp       x8, #0x7aa000
004beda8  ldr        x8, [x8, #0x7b0]
004bedac  ldr        w3, [x20, #0x44]
004bedb0  adrp       x2, #0x78000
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
004bee00  adrp       x8, #0x7aa000
004bee04  ldr        x8, [x8, #0x7b0]
004bee08  and        w19, w21, #0xffff
004bee0c  adrp       x2, #0x9b000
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
004bee54  adrp       x8, #0x7aa000
004bee58  ldr        x8, [x8, #0x7b0]
004bee5c  ldr        w9, [x20, #0x4c]
004bee60  ldr        w10, [x20, #0x44]
004bee64  adrp       x2, #0xdb000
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
004bef1c  adrp       x8, #0x7aa000
004bef20  ldr        x8, [x8, #0x7b0]
004bef24  adrp       x1, #0x85000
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
004bef50  adrp       x8, #0x7aa000
004bef54  ldr        x8, [x8, #0x7b0]
004bef58  adrp       x2, #0xb2000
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
004befb8  adrp       x23, #0x7aa000
004befbc  ldr        x23, [x23, #0x7a8]
004befc0  ldrb       w8, [x23]
004befc4  cbz        w8, #0x4beff4
004befc8  mov        w0, #0x97
004befcc  bl         #0x2fd15c
004befd0  tbz        w0, #0, #0x4beff4
004befd4  adrp       x8, #0x7aa000
004befd8  ldr        x8, [x8, #0x7b0]
004befdc  ldr        w3, [x19, #0x44]
004befe0  adrp       x2, #0x78000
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
004bf034  adrp       x8, #0x7aa000
004bf038  ldr        x8, [x8, #0x7b0]
004bf03c  adrp       x2, #0x9b000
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
004bf06c  adrp       x8, #0x7aa000
004bf070  ldr        x8, [x8, #0x7b0]
004bf074  ldr        w9, [x19, #0x4c]
004bf078  ldr        w10, [x19, #0x44]
004bf07c  adrp       x2, #0xdb000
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
004bf0bc  adrp       x8, #0x7aa000
004bf0c0  ldr        x8, [x8, #0x7b0]
004bf0c4  adrp       x1, #0x85000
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
004bf100  adrp       x8, #0x7aa000
004bf104  ldr        x8, [x8, #0x7b0]
004bf108  mov        x0, sp
004bf10c  ldr        x19, [x8]
004bf110  bl         #0x4986a8
004bf114  adrp       x2, #0x62000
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
004bf25c  adrp       x8, #0x7aa000
004bf260  ldr        x8, [x8, #0x7a8]
004bf264  ldrb       w8, [x8]
004bf268  cbz        w8, #0x4bf2b4
004bf26c  mov        w0, #0x97
004bf270  bl         #0x2fd15c
004bf274  tbz        w0, #0, #0x4bf2b4
004bf278  adrp       x8, #0x7aa000
004bf27c  ldr        x8, [x8, #0x7b0]
004bf280  ldr        w3, [x19, #0x40]
004bf284  ldr        w4, [x19, #0x28]
004bf288  adrp       x9, #0x64000
004bf28c  ldr        x0, [x8]
004bf290  adrp       x8, #0x90000
004bf294  add        x8, x8, #0x665
004bf298  add        x9, x9, #0x325
004bf29c  cmp        w3, w4
004bf2a0  adrp       x2, #0x66000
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
