3f3d8:	sub	sp, sp, #0x80
3f3dc:	stp	x28, x27, [sp, #0x20]
3f3e0:	stp	x26, x25, [sp, #0x30]
3f3e4:	stp	x24, x23, [sp, #0x40]
3f3e8:	stp	x22, x21, [sp, #0x50]
3f3ec:	stp	x20, x19, [sp, #0x60]
3f3f0:	stp	x29, x30, [sp, #0x70]
3f3f4:	add	x29, sp, #0x70
3f3f8:	and	w8, w3, #0xffff
3f3fc:	cmp	w8, #0x401
3f400:	mov	x20, x0
3f404:	str	w4, [sp, #0x1c]
3f408:	b.hs	#0x3f4bc
3f40c:	ldrb	w25, [x20, #0xc56]
3f410:	mov	w8, #0x3520
3f414:	add	x9, x20, x8
3f418:	str	x9, [sp, #0x10]
3f41c:	add	w8, w25, #1
3f420:	strb	w8, [x20, #0xc56]
3f424:	ldrb	w8, [x9]
3f428:	ubfx	w9, w3, #8, #8
3f42c:	str	w9, [sp, #0xc]
3f430:	add	x22, x20, #0xc57
3f434:	cmp	w8, #0
3f438:	cset	w8, ne
3f43c:	orr	w8, w8, w1
3f440:	cmp	w9, #0
3f444:	orr	w9, w8, #0x40
3f448:	csel	w8, w8, w9, eq
3f44c:	and	w9, w8, #0xffff
3f450:	orr	w10, w8, #0x80
3f454:	cmp	w9, #0xff
3f458:	mov	x0, x22
3f45c:	mov	w23, w3
3f460:	mov	x21, x2
3f464:	csel	w19, w10, w8, hi
3f468:	bl	#0x40f90
3f46c:	ldr	w8, [x20, #0x34ac]
3f470:	ldr	w9, [x20, #0x3468]
3f474:	ldr	w11, [x20, #0x34b0]
3f478:	ldr	w12, [x20, #0x346c]
3f47c:	orr	w10, w19, #0x20
3f480:	cmp	w8, w9
3f484:	csel	w8, w19, w10, eq
3f488:	cmp	w11, w12
3f48c:	orr	w9, w8, #0x10
3f490:	mov	w13, #0xb0
3f494:	csel	w26, w8, w9, eq
3f498:	cmp	w25, #0x11
3f49c:	strh	w13, [x20, #0x436]
3f4a0:	b.eq	#0x3f4e0
3f4a4:	cmp	w25, #0x13
3f4a8:	b.eq	#0x3f4e8
3f4ac:	cmp	w25, #0xb0
3f4b0:	b.ne	#0x3f4f8
3f4b4:	mov	w8, #0x3b0
3f4b8:	b	#0x3f4ec
3f4bc:	ldr	x0, [x20, #8]
3f4c0:	adrp	x1, #0xa000
3f4c4:	add	x1, x1, #0x242
3f4c8:	mov	w2, #0x16a
3f4cc:	ldr	x8, [x0]
3f4d0:	ldr	x8, [x8, #0x38]
3f4d4:	blr	x8
3f4d8:	mov	w21, wzr
3f4dc:	b	#0x3f970
3f4e0:	mov	w8, #0x4b0
3f4e4:	b	#0x3f4ec
3f4e8:	mov	w8, #0x5b0
3f4ec:	strh	w8, [x20, #0x438]
3f4f0:	mov	w19, #4
3f4f4:	b	#0x3f500
3f4f8:	mov	w19, #3
3f4fc:	strb	w25, [x20, #0x438]
3f500:	add	x8, x20, x19
3f504:	mov	x0, x22
3f508:	mov	w1, w23
3f50c:	add	x24, x8, #0x436
3f510:	bl	#0x40f98
3f514:	and	w8, w23, #0xff
3f518:	cmp	w8, #0x11
3f51c:	b.eq	#0x3f538
3f520:	cmp	w8, #0x13
3f524:	b.eq	#0x3f540
3f528:	cmp	w8, #0xb0
3f52c:	b.ne	#0x3f550
3f530:	mov	w8, #0x3b0
3f534:	b	#0x3f544
3f538:	mov	w8, #0x4b0
3f53c:	b	#0x3f544
3f540:	mov	w8, #0x5b0
3f544:	strh	w8, [x24]
3f548:	mov	w8, #2
3f54c:	b	#0x3f558
3f550:	mov	w8, #1
3f554:	strb	w23, [x24]
3f558:	add	w19, w8, w19
3f55c:	add	x8, x20, x19
3f560:	mov	x0, x22
3f564:	mov	w1, w26
3f568:	add	x24, x8, #0x436
3f56c:	bl	#0x40f98
3f570:	and	w8, w26, #0xff
3f574:	cmp	w8, #0x11
3f578:	str	w25, [sp, #0x18]
3f57c:	b.eq	#0x3f598
3f580:	cmp	w8, #0x13
3f584:	b.eq	#0x3f5a0
3f588:	cmp	w8, #0xb0
3f58c:	b.ne	#0x3f5b0
3f590:	mov	w8, #0x3b0
3f594:	b	#0x3f5a4
3f598:	mov	w8, #0x4b0
3f59c:	b	#0x3f5a4
3f5a0:	mov	w8, #0x5b0
3f5a4:	strh	w8, [x24]
3f5a8:	mov	w8, #2
3f5ac:	b	#0x3f5b8
3f5b0:	mov	w8, #1
3f5b4:	strb	w26, [x24]
