4880c8:	mov      w8, #0x100
4880cc:	movk     w8, #0x101, lsl #16
4880d0:	str      w8, [x19, #0x2fc]
4880d4:	mov      w8, #1
4880d8:	strb     w8, [x19, #0x2e6]
4880dc:	add      x8, x19, #0x2e7
4880e0:	strb     wzr, [x19, #0x2f9]
4880e4:	strh     wzr, [x19, #0x2a0]
4880e8:	strh     wzr, [x19, #0x2e0]
4880ec:	strb     wzr, [x19, #0x2e2]
4880f0:	strh     wzr, [x19, #0x2fa]
4880f4:	strb     wzr, [x19, #0x2a3]
4880f8:	strh     wzr, [x8]
4880fc:	ldr      x8, [x19, #0x98]
488100:	mov      x0, xzr
488104:	strb     wzr, [x19, #0x2e9]
488108:	strh     wzr, [x19, #0x2e4]
48810c:	strb     wzr, [x8, #0x349]
488110:	b        #0x488180
488114:	adrp     x0, #0x7ab000
488118:	ldr      x0, [x0, #0x10]
48811c:	b        #0x488180
488120:	ldr      x0, [x19, #0x98]
488124:	strb     wzr, [x19, #0x2e8]
488128:	b        #0x488138
48812c:	ldr      x0, [x19, #0x98]
488130:	mov      w8, #1
488134:	strb     w8, [x19, #0x2e8]
488138:	ldr      x8, [x0]
48813c:	ldr      x8, [x8, #0x60]
488140:	blr      x8
488144:	tbz      w0, #0, #0x488164
488148:	mov      w8, #0x3e8
48814c:	str      w8, [x19, #0x300]
488150:	adrp     x1, #0x7ab000
488154:	ldr      x1, [x1, #0x6c8]
488158:	adrp     x2, #0xbb000
48815c:	add      x2, x2, #0x34c   ; "&GlMeSrdAsicinit::meif_wait4passthrough"
488160:	b        #0x488174
488164:	adrp     x1, #0x7ab000
488168:	ldr      x1, [x1, #0x6d0]
48816c:	adrp     x2, #0x54000
488170:	add      x2, x2, #0xe37   ; "&GlMeSrdAsicinit::bri_startup_asic"
488174:	mov      x0, x19
488178:	bl       #0x3d4ebc
48817c:	mov      x0, xzr
488180:	ldp      x29, x30, [sp, #0x10]
488184:	ldp      x20, x19, [sp], #0x20
488188:	ret      
48818c:	stp      x20, x19, [sp, #-0x20]!
488190:	stp      x29, x30, [sp, #0x10]
488194:	add      x29, sp, #0x10
488198:	mov      x20, x1
48819c:	adrp     x1, #0x92000
4881a0:	mov      x19, x0
4881a4:	add      x0, x0, #8
4881a8:	add      x1, x1, #0x76d   ; "meif_wait4passthrough"
4881ac:	mov      x2, x20
4881b0:	bl       #0x39bedc
4881b4:	ldrb     w8, [x20]
