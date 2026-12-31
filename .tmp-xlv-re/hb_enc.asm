542264:	sub	sp, sp, #0xa0
542268:	str	d8, [sp, #0x40]
54226c:	stp	x26, x25, [sp, #0x50]
542270:	stp	x24, x23, [sp, #0x60]
542274:	stp	x22, x21, [sp, #0x70]
542278:	stp	x20, x19, [sp, #0x80]
54227c:	stp	x29, x30, [sp, #0x90]
542280:	add	x29, sp, #0x90
542284:	mrs	x26, tpidr_el0
542288:	ldr	x8, [x26, #0x28]
54228c:	mov	x19, x0
542290:	add	x0, sp, #8
542294:	mov	w21, w6
542298:	mov	w22, w5
54229c:	mov	w23, w4
5422a0:	mov	w24, w3
5422a4:	mov	w25, w2
5422a8:	mov	w20, w1
5422ac:	str	x8, [sp, #0x38]
5422b0:	bl	#0x484e04
5422b4:	adrp	x8, #0xe3000
5422b8:	ldr	d1, [x8, #0x6c0]
5422bc:	ucvtf	d0, w20
5422c0:	add	x0, sp, #8
5422c4:	mov	x1, xzr
5422c8:	fmul	d0, d0, d1
5422cc:	mov	w2, wzr
5422d0:	stp	w20, w25, [sp, #0x20]
5422d4:	str	w24, [sp, #0x28]
5422d8:	strh	w23, [sp, #0x2c]
5422dc:	strh	w22, [sp, #0x2e]
5422e0:	str	d0, [sp, #0x10]
5422e4:	strh	w21, [sp, #0x30]
5422e8:	bl	#0x36bfe8
5422ec:	ldr	x22, [x19, #8]
5422f0:	mov	w8, #0x1b48
5422f4:	mov	w21, w20
5422f8:	ldrb	w8, [x22, x8]
5422fc:	cbz	w8, #0x5423b8
542300:	mov	w8, #0x1b49
542304:	add	x23, x22, x8
542308:	ldrb	w8, [x23]
54230c:	cbnz	w8, #0x54234c
542310:	ldr	w8, [x22, #0x1b38]
542314:	mov	w9, #0x4dd3
542318:	movk	w9, #0x1062, lsl #16
54231c:	mov	w21, w20
542320:	sub	w10, w20, w8
542324:	subs	w8, w8, w20
542328:	csel	w8, w10, w8, lo
54232c:	umull	x9, w8, w9
542330:	lsr	x9, x9, #0x26
542334:	mov	w10, #0x3e8
542338:	msub	w8, w9, w10, w8
54233c:	cmp	w8, #0
542340:	cset	w9, ne
542344:	strb	w9, [x23]
542348:	cbz	w8, #0x5423b8
54234c:	mov	w8, #0x4dd3
542350:	movk	w8, #0x1062, lsl #16
542354:	umull	x8, w20, w8
542358:	lsr	x8, x8, #0x26
54235c:	mov	w9, #0x3e8
542360:	mul	w8, w8, w9
542364:	ucvtf	d8, w8
542368:	adrp	x8, #0xe3000
54236c:	ldr	d0, [x22, #0x1b40]
542370:	ldr	d1, [x8, #0x210]
542374:	bl	#0x2fae4c
542378:	bl	#0x2f9de4
54237c:	fadd	d0, d0, d8
542380:	bl	#0x2f9fb0
542384:	add	w8, w0, #0x1f4
542388:	cmp	w8, w20
54238c:	b.hs	#0x542398
542390:	add	w21, w0, #0x3e8
542394:	b	#0x5423ac
542398:	add	w8, w20, #0x1f4
54239c:	cmp	w0, #0x3e7
5423a0:	sub	w9, w0, #0x3e8
5423a4:	ccmp	w8, w0, #2, hi
5423a8:	csel	w21, w9, w0, lo
5423ac:	cmp	w21, w20
5423b0:	cset	w8, ne
5423b4:	strb	w8, [x23]
5423b8:	str	w21, [x22, #0x1b38]
5423bc:	ldr	x8, [x19, #8]
5423c0:	mov	w1, w21
5423c4:	ldr	x0, [x8, #0x30]
5423c8:	ldr	x8, [x0]
5423cc:	ldr	x8, [x8, #0x20]
5423d0:	blr	x8
5423d4:	cmp	w20, #0x1f5
5423d8:	b.lo	#0x5423f8
5423dc:	ldr	x8, [x19, #8]
5423e0:	mov	w2, #0x3e8
5423e4:	mov	w1, w21
5423e8:	ldr	x0, [x8, #0x68]
5423ec:	ldr	x8, [x0]
5423f0:	ldr	x8, [x8, #0x18]
5423f4:	blr	x8
5423f8:	ldr	x8, [x19, #8]
5423fc:	mov	w9, #0x1b4a
542400:	ldrb	w9, [x8, x9]
542404:	cbz	w9, #0x542414
542408:	add	x0, x8, #0xb8
54240c:	mov	w1, w21
542410:	bl	#0x50cc00
542414:	ldr	x8, [x26, #0x28]
542418:	ldr	x9, [sp, #0x38]
54241c:	cmp	x8, x9
542420:	b.ne	#0x542444
542424:	ldp	x29, x30, [sp, #0x90]
542428:	ldp	x20, x19, [sp, #0x80]
54242c:	ldp	x22, x21, [sp, #0x70]
542430:	ldp	x24, x23, [sp, #0x60]
542434:	ldp	x26, x25, [sp, #0x50]
542438:	ldr	d8, [sp, #0x40]
54243c:	add	sp, sp, #0xa0
542440:	ret	
