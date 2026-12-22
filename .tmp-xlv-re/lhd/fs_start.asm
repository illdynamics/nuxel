3a4b4:	sub	sp, sp, #0x60
3a4b8:	stp	x26, x25, [sp, #0x10]
3a4bc:	stp	x24, x23, [sp, #0x20]
3a4c0:	stp	x22, x21, [sp, #0x30]
3a4c4:	stp	x20, x19, [sp, #0x40]
3a4c8:	stp	x29, x30, [sp, #0x50]
3a4cc:	add	x29, sp, #0x50
3a4d0:	ldr	w8, [x0, #0x4c]
3a4d4:	mov	w23, w7
3a4d8:	mov	w21, w6
3a4dc:	mov	w20, w5
3a4e0:	mov	w22, w4
3a4e4:	mov	w24, w3
3a4e8:	mov	x25, x2
3a4ec:	mov	x19, x0
3a4f0:	mov	w26, w1
3a4f4:	cbz	w8, #0x3a514
3a4f8:	ldr	x0, [x19, #0x10]
3a4fc:	adrp	x1, #0xd000
3a500:	adrp	x2, #0x8000
3a504:	add	x1, x1, #0x44
3a508:	add	x2, x2, #0x47f
3a50c:	mov	w3, #0xab
3a510:	bl	#0x34f80
3a514:	ldr	x8, [x19, #0x10]
3a518:	ldr	x0, [x8, #0x10]
3a51c:	ldr	x8, [x0]
3a520:	ldr	x8, [x8, #0x18]
3a524:	blr	x8
3a528:	ldr	x8, [x19, #0x10]
3a52c:	mov	w9, #0x4998
3a530:	str	w0, [x8, x9]
3a534:	ldr	x8, [x19, #0x10]
3a538:	ldr	x0, [x8, #0x10]
3a53c:	ldr	x8, [x0]
3a540:	ldr	x8, [x8, #0x68]
3a544:	blr	x8
3a548:	and	w8, w0, #1
3a54c:	mov	x0, x19
3a550:	mov	w1, w26
3a554:	strb	w8, [x19, #0x55]
3a558:	bl	#0x3a6c8
3a55c:	ldrb	w8, [x19, #0x56]
3a560:	cbz	w8, #0x3a584
3a564:	mov	x0, x25
3a568:	bl	#0x44f00
3a56c:	cmp	x0, #0x21
3a570:	b.lo	#0x3a584
3a574:	mov	x0, x25
3a578:	bl	#0x44f00
3a57c:	add	x8, x25, x0
3a580:	sub	x25, x8, #0x20
3a584:	tbnz	w24, #0x1f, #0x3a5cc
3a588:	sub	w8, w24, #2
3a58c:	cmp	w8, #4
3a590:	b.ls	#0x3a5cc
3a594:	ldr	x8, [x19, #0x10]
3a598:	mov	w9, #0x49ac
3a59c:	adrp	x3, #0x9000
3a5a0:	add	x3, x3, #0xcf
3a5a4:	add	x0, x8, x9
3a5a8:	mov	w1, #0x200
3a5ac:	mov	w2, #0x200
3a5b0:	mov	x4, x25
3a5b4:	mov	w5, w24
3a5b8:	mov	w6, w22
3a5bc:	mov	w7, w20
3a5c0:	str	w23, [sp, #8]
3a5c4:	str	w21, [sp]
3a5c8:	b	#0x3a620
3a5cc:	and	x8, x24, #0xf
3a5d0:	sub	x8, x8, #1
3a5d4:	cmp	w8, #4
3a5d8:	b.hi	#0x3a5ec
3a5dc:	adrp	x9, #0x48000
3a5e0:	add	x9, x9, #0xc38
3a5e4:	ldr	x4, [x9, x8, lsl #3]
3a5e8:	b	#0x3a5f4
3a5ec:	adrp	x4, #0xa000
3a5f0:	add	x4, x4, #0xd04
3a5f4:	ldr	x8, [x19, #0x10]
3a5f8:	mov	w9, #0x49ac
3a5fc:	adrp	x3, #0x8000
3a600:	add	x3, x3, #0xd9c
3a604:	add	x0, x8, x9
3a608:	mov	w1, #0x200
3a60c:	mov	w2, #0x200
3a610:	str	w23, [sp]
3a614:	mov	w5, w22
3a618:	mov	w6, w20
3a61c:	mov	w7, w21
3a620:	bl	#0x19d60
3a624:	ldr	x0, [x19, #0x10]
3a628:	mov	w1, #2
3a62c:	mov	w2, #4
3a630:	bl	#0x34d78
3a634:	tbz	w0, #0, #0x3a658
3a638:	ldr	x0, [x19, #0x10]
3a63c:	mov	w8, #0x49ac
3a640:	adrp	x3, #0xd000
3a644:	add	x3, x3, #0x6f5
3a648:	add	x4, x0, x8
3a64c:	mov	w1, #2
3a650:	mov	w2, #4
3a654:	bl	#0x34da4
3a658:	ldrb	w8, [x19, #0x56]
3a65c:	cbnz	w8, #0x3a694
3a660:	ldr	x8, [x19, #0x10]
3a664:	ldr	x20, [x19]
3a668:	mov	w9, #0x49ac
3a66c:	add	x21, x8, x9
3a670:	mov	x0, x21
3a674:	bl	#0x44f00
3a678:	adrp	x1, #0xa000
3a67c:	mov	x3, x0
3a680:	add	x1, x1, #0x7db
3a684:	mov	x0, x20
3a688:	mov	w2, wzr
3a68c:	mov	x4, x21
3a690:	bl	#0x3a85c
3a694:	ldr	x0, [x19, #8]
3a698:	mov	w8, #1
3a69c:	str	w8, [x19, #0x4c]
3a6a0:	ldp	x29, x30, [sp, #0x50]
3a6a4:	ldr	x8, [x0]
3a6a8:	ldp	x20, x19, [sp, #0x40]
3a6ac:	ldp	x22, x21, [sp, #0x30]
3a6b0:	ldp	x24, x23, [sp, #0x20]
3a6b4:	ldr	x2, [x8, #0x18]
3a6b8:	ldp	x26, x25, [sp, #0x10]
3a6bc:	mov	w1, wzr
3a6c0:	add	sp, sp, #0x60
3a6c4:	br	x2
3a6c8:	str	x19, [sp, #-0x20]!
3a6cc:	stp	x29, x30, [sp, #0x10]
