; InitializeAsic 0x48764c + LoadAsicEswFw 0x4876f0
0048764c  sub        sp, sp, #0x50
00487650  str        x21, [sp, #0x20]
00487654  stp        x20, x19, [sp, #0x30]
00487658  stp        x29, x30, [sp, #0x40]
0048765c  add        x29, sp, #0x40
00487660  mrs        x20, tpidr_el0
00487664  ldr        x8, [x20, #0x28]
00487668  mov        w9, #0x18
0048766c  mov        x19, x0
00487670  str        x8, [sp, #0x18]
00487674  strh       w9, [sp, #8]
00487678  ldr        x0, [x0, #0x20]
0048767c  ldr        x21, [x19, #0x38]
00487680  str        x0, [x19, #0x38]
00487684  add        x2, sp, #8
00487688  add        x3, sp, #0x10
0048768c  mov        x1, x19
00487690  str        xzr, [sp, #0x10]
00487694  bl         #0x39b744
00487698  tbz        w0, #0, #0x4876ac
0048769c  ldr        x0, [sp, #0x10]
004876a0  str        x0, [x19, #0x38]
004876a4  cbnz       x0, #0x487684
004876a8  b          #0x4876c4
004876ac  ldr        x8, [x19, #0x38]
004876b0  add        x1, sp, #8
004876b4  mov        x0, x19
004876b8  blr        x8
004876bc  str        x0, [x19, #0x38]
004876c0  cbnz       x0, #0x487684
004876c4  str        x21, [x19, #0x38]
004876c8  ldr        x8, [x20, #0x28]
004876cc  ldr        x9, [sp, #0x18]
004876d0  cmp        x8, x9
004876d4  b.ne       #0x4876ec
004876d8  ldp        x29, x30, [sp, #0x40]
004876dc  ldp        x20, x19, [sp, #0x30]
004876e0  ldr        x21, [sp, #0x20]
004876e4  add        sp, sp, #0x50
004876e8  ret        
004876ec  bl         #0x75cd40
004876f0  sub        sp, sp, #0x50
004876f4  str        x21, [sp, #0x20]
004876f8  stp        x20, x19, [sp, #0x30]
004876fc  stp        x29, x30, [sp, #0x40]
00487700  add        x29, sp, #0x40
00487704  mrs        x20, tpidr_el0
00487708  ldr        x8, [x20, #0x28]
0048770c  mov        w9, #0x1a
00487710  mov        x19, x0
00487714  str        x8, [sp, #0x18]
00487718  strh       w9, [sp, #8]
0048771c  ldr        x0, [x0, #0x20]
00487720  ldr        x21, [x19, #0x38]
00487724  str        x0, [x19, #0x38]
00487728  add        x2, sp, #8
0048772c  add        x3, sp, #0x10
00487730  mov        x1, x19
00487734  str        xzr, [sp, #0x10]
00487738  bl         #0x39b744
0048773c  tbz        w0, #0, #0x487750
00487740  ldr        x0, [sp, #0x10]
00487744  str        x0, [x19, #0x38]
00487748  cbnz       x0, #0x487728
0048774c  b          #0x487768
00487750  ldr        x8, [x19, #0x38]
00487754  add        x1, sp, #8
00487758  mov        x0, x19
0048775c  blr        x8
00487760  str        x0, [x19, #0x38]
00487764  cbnz       x0, #0x487728
00487768  str        x21, [x19, #0x38]
0048776c  ldr        x8, [x20, #0x28]
00487770  ldr        x9, [sp, #0x18]
00487774  cmp        x8, x9
00487778  b.ne       #0x487790
0048777c  ldp        x29, x30, [sp, #0x40]
00487780  ldp        x20, x19, [sp, #0x30]
00487784  ldr        x21, [sp, #0x20]
00487788  add        sp, sp, #0x50
0048778c  ret        
00487790  bl         #0x75cd40
00487794  sub        sp, sp, #0x50
00487798  str        x21, [sp, #0x20]
0048779c  stp        x20, x19, [sp, #0x30]
004877a0  stp        x29, x30, [sp, #0x40]
004877a4  add        x29, sp, #0x40
004877a8  mrs        x20, tpidr_el0
004877ac  ldr        x8, [x20, #0x28]
004877b0  mov        w9, #0x19
004877b4  mov        x19, x0
004877b8  str        x8, [sp, #0x18]
004877bc  strh       w9, [sp, #8]
004877c0  ldr        x0, [x0, #0x20]
004877c4  ldr        x21, [x19, #0x38]
004877c8  str        x0, [x19, #0x38]
004877cc  add        x2, sp, #8
004877d0  add        x3, sp, #0x10
004877d4  mov        x1, x19
004877d8  str        xzr, [sp, #0x10]
004877dc  bl         #0x39b744
004877e0  tbz        w0, #0, #0x4877f4
004877e4  ldr        x0, [sp, #0x10]
004877e8  str        x0, [x19, #0x38]
004877ec  cbnz       x0, #0x4877cc
004877f0  b          #0x48780c
004877f4  ldr        x8, [x19, #0x38]
004877f8  add        x1, sp, #8
004877fc  mov        x0, x19
00487800  blr        x8
00487804  str        x0, [x19, #0x38]
00487808  cbnz       x0, #0x4877cc
0048780c  str        x21, [x19, #0x38]
00487810  ldr        x8, [x20, #0x28]
00487814  ldr        x9, [sp, #0x18]
00487818  cmp        x8, x9
0048781c  b.ne       #0x487834
00487820  ldp        x29, x30, [sp, #0x40]
00487824  ldp        x20, x19, [sp, #0x30]
00487828  ldr        x21, [sp, #0x20]
0048782c  add        sp, sp, #0x50
00487830  ret        
00487834  bl         #0x75cd40
00487838  sub        sp, sp, #0x40
0048783c  stp        x20, x19, [sp, #0x20]
00487840  stp        x29, x30, [sp, #0x30]
00487844  add        x29, sp, #0x30
00487848  mrs        x20, tpidr_el0
0048784c  ldr        x8, [x20, #0x28]
00487850  mov        x19, x0
00487854  str        x8, [sp, #0x18]
00487858  bl         #0x4878d8
0048785c  adrp       x8, #0x7aa000
00487860  ldr        x8, [x8, #0x7a8]
00487864  ldrb       w8, [x8]
00487868  cbz        w8, #0x487894
0048786c  mov        w0, #0x4f
00487870  bl         #0x2fd15c
00487874  tbz        w0, #0, #0x487894
00487878  adrp       x8, #0x7aa000
0048787c  ldr        x8, [x8, #0x7b0]
00487880  adrp       x2, #0x78000
00487884  add        x2, x2, #0x243
00487888  mov        w1, #0x4f
0048788c  ldr        x0, [x8]
00487890  bl         #0x2fe5e4
00487894  mov        x8, #-0x7f7f7f7f7f7f7f80
00487898  add        x1, sp, #8
0048789c  mov        w2, #0x10
004878a0  mov        x0, x19
004878a4  stp        x8, x8, [sp, #8]
004878a8  bl         #0x48e330
004878ac  mov        x0, x19
004878b0  bl         #0x4878d8
004878b4  ldr        x8, [x20, #0x28]
004878b8  ldr        x9, [sp, #0x18]
004878bc  cmp        x8, x9
004878c0  b.ne       #0x4878d4
004878c4  ldp        x29, x30, [sp, #0x30]
004878c8  ldp        x20, x19, [sp, #0x20]
004878cc  add        sp, sp, #0x40
004878d0  ret        
004878d4  bl         #0x75cd40
004878d8  sub        sp, sp, #0x70
004878dc  str        x21, [sp, #0x40]
004878e0  stp        x20, x19, [sp, #0x50]
004878e4  stp        x29, x30, [sp, #0x60]
004878e8  add        x29, sp, #0x60
004878ec  mrs        x20, tpidr_el0
004878f0  ldr        x8, [x20, #0x28]
004878f4  mov        x19, x0
004878f8  stur       x8, [x29, #-0x28]
004878fc  adrp       x8, #0x7aa000
00487900  ldr        x8, [x8, #0x7a8]
00487904  ldrb       w8, [x8]
00487908  cbz        w8, #0x487934
0048790c  mov        w0, #0x4f
00487910  bl         #0x2fd15c
00487914  tbz        w0, #0, #0x487934
00487918  adrp       x8, #0x7aa000
0048791c  ldr        x8, [x8, #0x7b0]
00487920  adrp       x2, #0xcc000
00487924  add        x2, x2, #0xf86
00487928  mov        w1, #0x4f
0048792c  ldr        x0, [x8]
00487930  bl         #0x2fe5e4
00487934  ldr        x8, [x19, #0x98]
00487938  ldr        w8, [x8, #8]
0048793c  sub        w9, w8, #2
00487940  cmp        w9, #2
00487944  b.hs       #0x4879d0
00487948  adrp       x8, #0x155000
0048794c  add        x8, x8, #0x7a3
00487950  ldur       x9, [x8, #5]
00487954  ldr        x8, [x8]
00487958  add        x1, sp, #0x28
0048795c  mov        w2, #0xd
00487960  mov        x0, x19
00487964  stur       x9, [sp, #0x2d]
00487968  str        x8, [sp, #0x28]
0048796c  bl         #0x48e330
00487970  adrp       x9, #0x155000
00487974  ldr        w8, [x19, #0x308]
00487978  add        x9, x9, #0x7b0
0048797c  ldr        x9, [x9]
00487980  mov        w21, #0xfc
00487984  add        w8, w8, #1
00487988  add        x1, sp, #0x18
0048798c  mov        w2, #9
00487990  mov        x0, x19
00487994  str        w8, [x19, #0x308]
00487998  strb       w21, [sp, #0x20]
0048799c  str        x9, [sp, #0x18]
004879a0  bl         #0x48e330
004879a4  adrp       x9, #0x155000
004879a8  ldr        w8, [x19, #0x308]
004879ac  add        x9, x9, #0x7b9
004879b0  ldr        x9, [x9]
004879b4  add        x1, sp, #8
004879b8  add        w8, w8, #1
004879bc  str        w8, [x19, #0x308]
004879c0  strb       w21, [sp, #0x10]
004879c4  str        x9, [sp, #8]
004879c8  mov        w2, #9
004879cc  b          #0x487a58
004879d0  cmp        w8, #1
004879d4  b.ne       #0x487a70
004879d8  mov        x9, #0xfe
004879dc  movk       x9, #0xfd, lsl #16
004879e0  mov        w8, #0xfc00
004879e4  movk       x9, #0x71b, lsl #32
004879e8  add        x1, sp, #0x28
004879ec  mov        w2, #0xa
004879f0  mov        x0, x19
004879f4  strh       w8, [sp, #0x30]
004879f8  str        x9, [sp, #0x28]
; Bri_EswLoadBlockAndRequestCrc 0x48ae00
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
