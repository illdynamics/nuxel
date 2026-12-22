5015c0:	mov	x1, x20
5015c4:	bl	#0x50b190
5015c8:	tbz	w0, #0, #0x5015e0
5015cc:	ldr	x0, [x19, #0xb0]
5015d0:	mov	x1, sp
5015d4:	ldr	x8, [x0]
5015d8:	ldr	x8, [x8, #0x10]
5015dc:	blr	x8
5015e0:	ldr	x8, [x21, #0x28]
5015e4:	ldur	x9, [x29, #-0x28]
5015e8:	cmp	x8, x9
5015ec:	b.ne	#0x501604
5015f0:	ldp	x29, x30, [sp, #0x60]
5015f4:	ldp	x20, x19, [sp, #0x50]
5015f8:	ldr	x21, [sp, #0x40]
5015fc:	add	sp, sp, #0x70
501600:	ret	
501604:	bl	#0x75cd40
501608:	add	x0, x0, #0x40
50160c:	mov	w1, #0x26
501610:	mov	w2, wzr
501614:	b	#0x39b9b0
501618:	ldr	x8, [x0, #8]
50161c:	mov	w1, #0x26
501620:	mov	w2, wzr
501624:	add	x0, x8, #0x40
501628:	b	#0x39b9b0
50162c:	stp	x20, x19, [sp, #-0x20]!
501630:	stp	x29, x30, [sp, #0x10]
501634:	add	x29, sp, #0x10
501638:	adrp	x8, #0x7aa000
50163c:	ldr	x8, [x8, #0x7a8]
501640:	ldr	x20, [x0, #8]
501644:	mov	x19, x0
501648:	ldrb	w8, [x8]
50164c:	cbz	w8, #0x501678
501650:	mov	w0, #0xc
501654:	bl	#0x2fd15c
501658:	tbz	w0, #0, #0x501678
50165c:	adrp	x8, #0x7aa000
501660:	ldr	x8, [x8, #0x7b0]
501664:	adrp	x2, #0xc9000
501668:	add	x2, x2, #0xd
50166c:	mov	w1, #0xc
501670:	ldr	x0, [x8]
501674:	bl	#0x2fe5e4
501678:	add	x0, x20, #0x40
50167c:	mov	w1, #0x1b
501680:	mov	w2, wzr
501684:	bl	#0x39b9b0
501688:	ldr	x8, [x19, #8]
50168c:	ldp	x29, x30, [sp, #0x10]
501690:	ldr	x0, [x8, #0xb8]
501694:	ldr	x8, [x0]
501698:	ldr	x1, [x8, #0x58]
50169c:	ldp	x20, x19, [sp], #0x20
5016a0:	br	x1
5016a4:	sub	sp, sp, #0x80
5016a8:	str	d8, [sp, #0x20]
5016ac:	stp	x26, x25, [sp, #0x30]
5016b0:	stp	x24, x23, [sp, #0x40]
5016b4:	stp	x22, x21, [sp, #0x50]
5016b8:	stp	x20, x19, [sp, #0x60]
5016bc:	stp	x29, x30, [sp, #0x70]
5016c0:	add	x29, sp, #0x70
5016c4:	mrs	x25, tpidr_el0
5016c8:	ldr	x8, [x25, #0x28]
5016cc:	mov	w9, #1
5016d0:	mov	x19, x0
5016d4:	mov	v8.16b, v0.16b
5016d8:	str	x8, [sp, #0x18]
5016dc:	ldr	x8, [x0, #8]
5016e0:	mov	w21, w4
5016e4:	mov	x20, x3
5016e8:	mov	w22, w2
5016ec:	strb	w9, [x8, #0xf3]
5016f0:	ldr	x0, [x0, #8]
5016f4:	mov	w23, w1
5016f8:	bl	#0x501a14
5016fc:	mov	w8, #0x23
501700:	strh	w8, [sp, #8]
501704:	ldr	x24, [x19, #8]
501708:	ldr	x0, [x24, #0x20]
50170c:	ldr	x26, [x24, #0x38]
501710:	str	x0, [x24, #0x38]
501714:	add	x2, sp, #8
501718:	add	x3, sp, #0x10
50171c:	mov	x1, x24
501720:	str	xzr, [sp, #0x10]
501724:	bl	#0x39b744
501728:	tbz	w0, #0, #0x50173c
50172c:	ldr	x0, [sp, #0x10]
501730:	str	x0, [x24, #0x38]
501734:	cbnz	x0, #0x501714
501738:	b	#0x501754
50173c:	ldr	x8, [x24, #0x38]
501740:	add	x1, sp, #8
501744:	mov	x0, x24
501748:	blr	x8
50174c:	str	x0, [x24, #0x38]
501750:	cbnz	x0, #0x501714
501754:	str	x26, [x24, #0x38]
501758:	ldr	x8, [x19, #8]
50175c:	and	w2, w22, #1
501760:	and	w4, w21, #1
501764:	mov	w1, w23
501768:	ldr	x0, [x8, #0xb8]
50176c:	mov	x3, x20
501770:	mov	v0.16b, v8.16b
501774:	ldr	x8, [x0]
501778:	ldr	x8, [x8, #0x50]
50177c:	blr	x8
501780:	ldr	x8, [x19, #8]
501784:	ldr	x0, [x8, #0x98]
501788:	ldr	x8, [x0]
50178c:	ldr	x8, [x8, #0x40]
501790:	blr	x8
501794:	ldr	x8, [x19, #8]
501798:	ldr	x0, [x8, #0xa0]
50179c:	ldr	x8, [x0]
