48e330:	stp	x28, x27, [sp, #-0x60]!
48e334:	stp	x26, x25, [sp, #0x10]
48e338:	stp	x24, x23, [sp, #0x20]
48e33c:	stp	x22, x21, [sp, #0x30]
48e340:	stp	x20, x19, [sp, #0x40]
48e344:	stp	x29, x30, [sp, #0x50]
48e348:	add	x29, sp, #0x50
48e34c:	sub	sp, sp, #1, lsl #12
48e350:	sub	sp, sp, #0x30
48e354:	mrs	x23, tpidr_el0
48e358:	ldr	x8, [x23, #0x28]
48e35c:	mov	w20, w2
48e360:	mov	x19, x0
48e364:	mov	x21, x1
48e368:	stur	x8, [x29, #-0x60]
48e36c:	ldrb	w8, [x0, #0x2e2]
48e370:	cbz	w8, #0x48e424
48e374:	tst	w20, #0xffff
48e378:	add	x24, sp, #0x20
48e37c:	b.eq	#0x48e41c
48e380:	adrp	x27, #0x7aa000
48e384:	ldr	x27, [x27, #0x7b0]
48e388:	adrp	x22, #0xb6000
48e38c:	and	x25, x20, #0xffff
48e390:	mov	w26, #0xe0
48e394:	add	x22, x22, #0x7b4
48e398:	mov	w20, wzr
48e39c:	ldrb	w8, [x21]
48e3a0:	cmp	w8, #0xe0
48e3a4:	b.ne	#0x48e3b0
48e3a8:	mov	w8, #2
48e3ac:	b	#0x48e3d4
48e3b0:	ldrb	w9, [x19, #0x2e0]
48e3b4:	cmp	w8, w9
48e3b8:	b.ne	#0x48e3c4
48e3bc:	mov	w8, #3
48e3c0:	b	#0x48e3d4
48e3c4:	ldrb	w9, [x19, #0x2e1]
48e3c8:	cmp	w8, w9
48e3cc:	b.ne	#0x48e3e4
48e3d0:	mov	w8, #4
48e3d4:	add	w10, w20, #1
48e3d8:	and	x9, x20, #0xffff
48e3dc:	mov	w20, w10
48e3e0:	strb	w26, [x24, x9]
48e3e4:	and	x9, x20, #0xffff
48e3e8:	add	w20, w20, #1
48e3ec:	and	w10, w20, #0xffff
48e3f0:	cmp	w10, #1, lsl #12
48e3f4:	strb	w8, [x24, x9]
48e3f8:	b.lo	#0x48e40c
48e3fc:	ldr	x0, [x27]
48e400:	mov	w2, #0x138b
48e404:	mov	x1, x22
48e408:	bl	#0x2fd008
48e40c:	subs	x25, x25, #1
48e410:	add	x21, x21, #1
48e414:	b.ne	#0x48e39c
48e418:	b	#0x48e420
48e41c:	mov	w20, wzr
48e420:	add	x21, sp, #0x20
48e424:	ldrb	w8, [x19, #0x2fd]
48e428:	cbz	w8, #0x48e454
48e42c:	adrp	x8, #0x7ab000
48e430:	ldr	x8, [x8, #0x748]
48e434:	add	x0, sp, #8
48e438:	mov	x1, xzr
48e43c:	mov	w2, wzr
48e440:	add	x8, x8, #0x10
48e444:	strh	w20, [sp, #0x10]
48e448:	str	x8, [sp, #8]
48e44c:	str	x21, [sp, #0x18]
48e450:	bl	#0x36bfe8
48e454:	ldr	w8, [x19, #0x304]
48e458:	ldr	x0, [x19, #0x88]
48e45c:	mov	x1, x21
48e460:	mov	w2, w20
48e464:	add	w8, w8, w20, uxth
48e468:	str	w8, [x19, #0x304]
48e46c:	ldr	x8, [x0]
48e470:	ldr	x8, [x8, #0x28]
48e474:	blr	x8
48e478:	ldr	x8, [x23, #0x28]
48e47c:	ldur	x9, [x29, #-0x60]
48e480:	cmp	x8, x9
48e484:	b.ne	#0x48e4ac
48e488:	add	sp, sp, #1, lsl #12
48e48c:	add	sp, sp, #0x30
48e490:	ldp	x29, x30, [sp, #0x50]
48e494:	ldp	x20, x19, [sp, #0x40]
48e498:	ldp	x22, x21, [sp, #0x30]
48e49c:	ldp	x24, x23, [sp, #0x20]
48e4a0:	ldp	x26, x25, [sp, #0x10]
48e4a4:	ldp	x28, x27, [sp], #0x60
48e4a8:	ret	
48e4ac:	bl	#0x75cd40
48e4b0:	sub	sp, sp, #0x80
48e4b4:	str	x27, [sp, #0x20]
48e4b8:	stp	x26, x25, [sp, #0x30]
48e4bc:	stp	x24, x23, [sp, #0x40]
