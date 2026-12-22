3e474:	str	x23, [sp, #-0x40]!
3e478:	stp	x22, x21, [sp, #0x10]
3e47c:	stp	x20, x19, [sp, #0x20]
3e480:	stp	x29, x30, [sp, #0x30]
3e484:	add	x29, sp, #0x30
3e488:	mov	w8, #0x3d70
3e48c:	ldrb	w8, [x0, x8]
3e490:	mov	x20, x2
3e494:	mov	x19, x0
3e498:	mov	w21, w1
3e49c:	cbnz	w8, #0x3e4bc
3e4a0:	ldr	x0, [x19]
3e4a4:	adrp	x1, #0x8000
3e4a8:	add	x1, x1, #0x151
3e4ac:	mov	w2, #0x70
3e4b0:	ldr	x8, [x0]
3e4b4:	ldr	x8, [x8, #0x30]
3e4b8:	blr	x8
3e4bc:	mov	x0, x20
3e4c0:	bl	#0x41068
3e4c4:	tbz	w0, #0, #0x3e4e4
3e4c8:	ldr	x0, [x19]
3e4cc:	adrp	x1, #0x8000
3e4d0:	add	x1, x1, #0x151
3e4d4:	mov	w2, #0x71
3e4d8:	ldr	x8, [x0]
3e4dc:	ldr	x8, [x8, #0x30]
3e4e0:	blr	x8
3e4e4:	mov	x0, x20
3e4e8:	bl	#0x41000
3e4ec:	and	w9, w21, #0xffff
3e4f0:	ldr	w8, [x19, #0x3d6c]
3e4f4:	mov	w10, #2
3e4f8:	cmp	w9, #0x80
3e4fc:	and	w23, w0, #0xffff
3e500:	cinc	w10, w10, hi
3e504:	add	w10, w23, w10
3e508:	cmp	w23, #0x80
3e50c:	add	w10, w10, w8
3e510:	cinc	w10, w10, hi
3e514:	cmp	w10, #0x400
3e518:	b.lo	#0x3e53c
3e51c:	ldr	x0, [x19]
3e520:	adrp	x1, #0x8000
3e524:	add	x1, x1, #0x151
3e528:	mov	w2, #0x80
3e52c:	ldr	x8, [x0]
3e530:	ldr	x8, [x8, #0x30]
3e534:	blr	x8
3e538:	b	#0x3e5f0
3e53c:	cmp	w9, #0x80
3e540:	b.lo	#0x3e564
3e544:	lsr	w9, w21, #8
3e548:	add	w10, w8, #1
3e54c:	add	x8, x19, x8
3e550:	orr	w9, w9, #0x80
3e554:	str	w10, [x19, #0x3d6c]
3e558:	mov	w10, #0x396c
3e55c:	strb	w9, [x8, x10]
3e560:	ldr	w8, [x19, #0x3d6c]
3e564:	add	w9, w8, #1
3e568:	add	x8, x19, w8, uxtw
3e56c:	mov	w10, #0x396c
3e570:	cmp	w23, #0x80
3e574:	str	w9, [x19, #0x3d6c]
3e578:	strb	w21, [x8, x10]
3e57c:	b.lo	#0x3e5a0
3e580:	ldr	w8, [x19, #0x3d6c]
3e584:	lsr	w9, w0, #8
3e588:	mov	w10, #0x396c
3e58c:	orr	w9, w9, #0x80
3e590:	add	w11, w8, #1
3e594:	add	x8, x19, x8
3e598:	str	w11, [x19, #0x3d6c]
3e59c:	strb	w9, [x8, x10]
3e5a0:	ldr	w8, [x19, #0x3d6c]
3e5a4:	mov	w9, #0x396c
3e5a8:	add	x9, x19, x9
3e5ac:	add	w10, w8, #1
3e5b0:	str	w10, [x19, #0x3d6c]
3e5b4:	strb	w0, [x9, x8]
3e5b8:	ldr	w8, [x19, #0x3d6c]
3e5bc:	mov	x0, x20
3e5c0:	add	x21, x9, x8
3e5c4:	bl	#0x41050
3e5c8:	mov	x22, x0
3e5cc:	mov	x0, x20
3e5d0:	bl	#0x41000
3e5d4:	mov	w2, w0
3e5d8:	mov	x0, x21
