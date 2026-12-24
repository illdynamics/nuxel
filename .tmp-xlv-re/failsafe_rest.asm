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
3a6d0:	add	x29, sp, #0x10
3a6d4:	mov	w8, #0x75af
3a6d8:	movk	w8, #0x447, lsl #16
3a6dc:	cmp	w1, w8
3a6e0:	mov	x19, x0
3a6e4:	b.gt	#0x3a744
3a6e8:	mov	w8, #0x8a60
3a6ec:	movk	w8, #0xffb8, lsl #16
3a6f0:	add	w8, w1, w8
3a6f4:	cmp	w8, #0x10
3a6f8:	b.ls	#0x3a7b8
3a6fc:	mov	w8, #0x8b60
3a700:	movk	w8, #0xffb8, lsl #16
3a704:	add	w8, w1, w8
3a708:	cmp	w8, #2
3a70c:	b.hs	#0x3a7f8
3a710:	ldrb	w8, [x19, #0x56]
3a714:	cbz	w8, #0x3a734
3a718:	ldr	x0, [x19, #0x10]
3a71c:	adrp	x1, #0xc000
3a720:	adrp	x2, #0x8000
3a724:	add	x1, x1, #0x479
3a728:	add	x2, x2, #0x47f
3a72c:	mov	w3, #0x16e
3a730:	bl	#0x34f80
3a734:	adrp	x8, #0x49000
3a738:	ldr	x8, [x8, #0x500]
3a73c:	str	x8, [x19, #0x58]
3a740:	b	#0x3a848
3a744:	mov	w8, #0x75af
3a748:	movk	w8, #0x747, lsl #16
3a74c:	cmp	w1, w8
3a750:	b.le	#0x3a7d4
3a754:	mov	w8, #0x75b0
3a758:	movk	w8, #0x747, lsl #16
3a75c:	cmp	w1, w8
3a760:	b.eq	#0x3a81c
