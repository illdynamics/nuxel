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
004be668  adrp       x2, #0xc8000 -> 000c8a60 [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::In]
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
004be6e4  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | u32:['0x6d6f682f', '0x62752f65', '0x75746e75', '0x726f772f'] | /home/ubuntu/workspace/bod/477]
004be6e8  add        x1, x1, #0x79d
004be6ec  mov        w2, #0xef
004be6f0  ldr        x0, [x8]
004be6f4  bl         #0x2fd008
004be6f8  adrp       x8, #0x7aa000 -> 007aa7b0
004be6fc  ldr        x8, [x8, #0x7b0]
004be700  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | u32:['0x6d6f682f', '0x62752f65', '0x75746e75', '0x726f772f'] | /home/ubuntu/workspace/bod/477]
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
004be738  adrp       x1, #0x85000 -> 0008579d [2f686f6d652f7562756e74752f776f72 | u32:['0x6d6f682f', '0x62752f65', '0x75746e75', '0x726f772f'] | /home/ubuntu/workspace/bod/477]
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
004be794  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | u32:['0x55530054', '0x455f4c50', '0x5f444943', '0x41504143'] | T]
004be798  ldr        x0, [x8]
004be79c  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | u32:['0x63540046', '0x6e6f4370', '0x7463656e', '0x546e6f69'] | F]
004be7a0  add        x8, x8, #0x665
004be7a4  add        x9, x9, #0x325
004be7a8  cmp        w3, w4
004be7ac  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::Ha]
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
004be83c  adrp       x2, #0x9b000 -> 0009bb00 [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::Ge]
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
004be89c  adrp       x2, #0xa9000 -> 000a91cb [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::Se]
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
004be8f0  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | u32:['0x55530054', '0x455f4c50', '0x5f444943', '0x41504143'] | T]
004be8f4  ldr        x0, [x8]
004be8f8  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | u32:['0x63540046', '0x6e6f4370', '0x7463656e', '0x546e6f69'] | F]
004be8fc  add        x8, x8, #0x665
004be900  add        x9, x9, #0x325
004be904  cmp        w3, w4
004be908  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::Ha]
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
004be954  adrp       x2, #0x6a000 -> 0006a4bd [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::Se]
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
004be98c  adrp       x9, #0x64000 -> 00064325 [54005355504c5f454349445f43415041 | u32:['0x55530054', '0x455f4c50', '0x5f444943', '0x41504143'] | T]
004be990  ldr        x0, [x8]
004be994  adrp       x8, #0x90000 -> 00090665 [4600546370436f6e6e656374696f6e54 | u32:['0x63540046', '0x6e6f4370', '0x7463656e', '0x546e6f69'] | F]
004be998  add        x8, x8, #0x665
004be99c  add        x9, x9, #0x325
004be9a0  cmp        w3, w4
004be9a4  adrp       x2, #0x66000 -> 000665c0 [476c4d6553726441736963496e697450 | u32:['0x654d6c47', '0x41647253', '0x49636973', '0x5074696e'] | GlMeSrdAsicInitPatchLoader::Ha]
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
