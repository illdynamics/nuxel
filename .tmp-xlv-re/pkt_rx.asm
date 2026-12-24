40098:	sub	sp, sp, #0x80
4009c:	stp	x28, x27, [sp, #0x20]
400a0:	stp	x26, x25, [sp, #0x30]
400a4:	stp	x24, x23, [sp, #0x40]
400a8:	stp	x22, x21, [sp, #0x50]
400ac:	stp	x20, x19, [sp, #0x60]
400b0:	stp	x29, x30, [sp, #0x70]
400b4:	add	x29, sp, #0x70
400b8:	mrs	x24, tpidr_el0
400bc:	ldr	x9, [x24, #0x28]
400c0:	mov	w8, #0x3494
400c4:	mov	w10, #0x349c
400c8:	mov	w11, #0x34a4
400cc:	mov	x19, x0
400d0:	add	x28, x0, x8
400d4:	str	x9, [sp, #0x18]
400d8:	str	xzr, [x0, x10]
400dc:	str	xzr, [x0, x11]
400e0:	add	x0, sp, #0x10
400e4:	str	xzr, [x28]
400e8:	bl	#0x40f90
400ec:	ldr	w8, [x19, #0x424]
400f0:	cmp	w8, #4
400f4:	b.lo	#0x402c4
400f8:	add	x1, x19, #0x15
400fc:	sub	w2, w8, #2
40100:	add	x0, sp, #0x10
40104:	bl	#0x40fbc
40108:	ldr	w8, [x19, #0x424]
4010c:	ubfx	w10, w0, #4, #4
40110:	bfi	w10, w0, #4, #0x1c
40114:	sub	w9, w8, #1
40118:	add	x9, x19, x9
4011c:	ldrb	w9, [x9, #0x14]
40120:	cmp	w9, w10, uxtb
40124:	b.ne	#0x402c4
40128:	mov	w11, #0x34aa
4012c:	strb	w10, [x19, x11]
40130:	sub	w9, w8, #4
40134:	ldrb	w8, [x19, #0x14]
40138:	ldrb	w21, [x19, #0x15]
4013c:	ldrb	w10, [x19, #0x16]
40140:	mov	w13, wzr
40144:	add	x20, x19, #0x17
40148:	mov	w11, #0x34a6
4014c:	mov	w12, #0x34a8
40150:	strb	w8, [x19, x11]
40154:	strh	w21, [x19, x12]
40158:	cbz	w10, #0x402f8
4015c:	tst	w9, #0xffff
40160:	b.eq	#0x402f8
40164:	mov	w13, #0x3496
40168:	adrp	x17, #0xe000
4016c:	mov	x14, xzr
40170:	mov	w12, wzr
40174:	mov	w5, wzr
40178:	mov	w11, wzr
4017c:	mov	w22, wzr
40180:	mov	w26, wzr
40184:	mov	w23, wzr
40188:	mov	w27, wzr
4018c:	mov	w0, wzr
40190:	mov	w1, wzr
40194:	mov	w15, #1
40198:	add	x16, x19, x13
4019c:	add	x17, x17, #0x9d
401a0:	lsl	w13, w15, w14
401a4:	and	w13, w10, w13
401a8:	tst	w13, #0xffff
401ac:	b.eq	#0x402b0
401b0:	ldrh	w2, [x28]
401b4:	eor	w10, w13, w10
401b8:	sub	w9, w9, #1
401bc:	orr	w2, w2, w13
401c0:	strh	w2, [x28]
401c4:	ldrb	w2, [x20], #1
401c8:	and	w13, w13, #0xffff
401cc:	cmp	w13, #0x7f
401d0:	strb	w2, [x16, x14]
401d4:	b.gt	#0x40208
401d8:	sub	w13, w13, #1
401dc:	cmp	w13, #0x3f
401e0:	b.hi	#0x402c4
401e4:	adr	x3, #0x401fc
401e8:	ldrb	w4, [x17, x13]
401ec:	add	x3, x3, x4, lsl #2
401f0:	mov	w13, #1
401f4:	mov	w25, w2
401f8:	br	x3
401fc:	strb	w2, [x19, #0x430]
40200:	mov	w11, #1
40204:	b	#0x402b0
40208:	cmp	w13, #0x80
4020c:	b.eq	#0x402a4
40210:	cmp	w13, #0x100
40214:	b.eq	#0x402ac
40218:	cmp	w13, #0x200
4021c:	b.ne	#0x402c4
40220:	mov	w12, #1
40224:	b	#0x402b0
