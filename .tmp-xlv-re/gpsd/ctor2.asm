487490:	stp	x24, x23, [sp, #-0x40]!
487494:	stp	x22, x21, [sp, #0x10]
487498:	stp	x20, x19, [sp, #0x20]
48749c:	stp	x29, x30, [sp, #0x30]
4874a0:	add	x29, sp, #0x30
4874a4:	mov	x24, x1
4874a8:	adrp	x1, #0x54000
4874ac:	mov	x23, x2
4874b0:	add	x1, x1, #0xe2e
4874b4:	mov	w2, #0x4f
4874b8:	mov	x20, x5
4874bc:	mov	x21, x4
4874c0:	mov	x22, x3
4874c4:	mov	x19, x0
4874c8:	bl	#0x39bb84
4874cc:	adrp	x8, #0x7ab000
4874d0:	ldr	x8, [x8, #0x6a0]
4874d4:	stp	x24, x23, [x19, #0x88]
4874d8:	stp	x22, x21, [x19, #0x98]
4874dc:	adrp	x9, #0x7ab000
4874e0:	ldr	x9, [x9, #0x6a8]
4874e4:	add	x8, x8, #0x10
4874e8:	add	x0, x19, #0xc0
4874ec:	str	x8, [x19]
4874f0:	add	x9, x9, #0x10
4874f4:	str	x20, [x19, #0xa8]
4874f8:	stp	x9, x19, [x19, #0xb0]
4874fc:	bl	#0x4bdd64
487500:	add	x0, x19, #0xe0
487504:	bl	#0x4be11c
487508:	add	x0, x19, #0x290
48750c:	bl	#0x30da64
487510:	add	x8, x19, #0x2a8
487514:	add	x0, x19, #0x2b8
487518:	str	x8, [x19, #0x2b0]
48751c:	bl	#0x3e16fc
487520:	ldr	x8, [x19, #0x2b0]
487524:	strb	wzr, [x19, #0x2e3]
487528:	str	wzr, [x19, #0x300]
48752c:	add	x9, x19, #0x304
487530:	strh	wzr, [x8]
487534:	ldr	x8, [x19, #0x2b0]
487538:	movi	v0.2d, #0000000000000000
48753c:	adrp	x1, #0x7ab000
487540:	mov	x0, x19
487544:	strh	wzr, [x8, #2]
487548:	add	x8, x19, #0x314
48754c:	str	q0, [x9]
487550:	mov	w9, #0x101
487554:	str	xzr, [x8]
487558:	add	x8, x19, #0x2fa
48755c:	strh	w9, [x19, #0x2fe]
487560:	mov	w9, #0x1000000
487564:	strb	wzr, [x19, #0x2f9]
487568:	strh	wzr, [x19, #0x2a0]
48756c:	strh	wzr, [x19, #0x2e0]
487570:	strb	wzr, [x19, #0x2e2]
487574:	str	w9, [x8]
487578:	add	x8, x19, #0x2e5
48757c:	mov	w9, #0x100
487580:	strb	wzr, [x19, #0x2a3]
487584:	str	w9, [x8]
487588:	strb	wzr, [x19, #0x2e9]
48758c:	strb	wzr, [x19, #0x2e4]
487590:	ldr	x1, [x1, #0x6b0]
487594:	bl	#0x39b050
487598:	ldr	x2, [x19, #0x2b0]
48759c:	mov	w1, #0x81
4875a0:	mov	w3, #2
4875a4:	mov	x0, x19
4875a8:	mov	x4, xzr
4875ac:	bl	#0x39bc04
4875b0:	ldr	x0, [x19, #0xa0]
4875b4:	mov	x1, x19
4875b8:	ldp	x29, x30, [sp, #0x30]
4875bc:	ldp	x20, x19, [sp, #0x20]
4875c0:	ldp	x22, x21, [sp, #0x10]
4875c4:	ldp	x24, x23, [sp], #0x40
4875c8:	b	#0x39b318
4875cc:	str	x19, [sp, #-0x20]!
4875d0:	stp	x29, x30, [sp, #0x10]
4875d4:	add	x29, sp, #0x10
4875d8:	mov	x2, x1
4875dc:	adrp	x1, #0x9a000
4875e0:	mov	x19, x0
