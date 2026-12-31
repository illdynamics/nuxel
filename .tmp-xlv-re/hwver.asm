4895e8:	sub	sp, sp, #0x40
4895ec:	stp	x20, x19, [sp, #0x20]
4895f0:	stp	x29, x30, [sp, #0x30]
4895f4:	add	x29, sp, #0x30
4895f8:	mrs	x20, tpidr_el0
4895fc:	ldr	x8, [x20, #0x28]
489600:	mov	x19, x0
489604:	str	x8, [sp, #0x18]
489608:	adrp	x8, #0x7aa000
48960c:	ldr	x8, [x8, #0x7a8]
489610:	ldrb	w8, [x8]
489614:	cbz	w8, #0x489640
489618:	mov	w0, #0x4f
48961c:	bl	#0x2fd15c
489620:	tbz	w0, #0, #0x489640
489624:	adrp	x8, #0x7aa000
489628:	ldr	x8, [x8, #0x7b0]
48962c:	adrp	x2, #0x78000
489630:	add	x2, x2, #0x268
489634:	mov	w1, #0x4f
489638:	ldr	x0, [x8]
48963c:	bl	#0x2fe5e4
489640:	ldr	x8, [x19, #0x98]
489644:	ldr	w8, [x8, #8]
489648:	sub	w9, w8, #2
48964c:	cmp	w9, #2
489650:	b.hs	#0x489678
489654:	adrp	x8, #0x155000
489658:	add	x8, x8, #0x789
48965c:	ldr	x8, [x8]
489660:	mov	w9, #0xfc
489664:	strb	w9, [sp, #0x10]
489668:	add	x1, sp, #8
48966c:	str	x8, [sp, #8]
489670:	mov	w2, #9
489674:	b	#0x48969c
489678:	cmp	w8, #1
48967c:	b.ne	#0x4896b4
489680:	mov	w9, #0xff
489684:	mov	w8, #0xfc00
489688:	movk	w9, #0xfd, lsl #16
48968c:	add	x1, sp, #8
489690:	mov	w2, #6
489694:	strh	w8, [sp, #0xc]
489698:	str	w9, [sp, #8]
48969c:	mov	x0, x19
4896a0:	bl	#0x48e330
4896a4:	ldr	w8, [x19, #0x308]
4896a8:	add	w8, w8, #1
4896ac:	str	w8, [x19, #0x308]
4896b0:	b	#0x4896d0
4896b4:	adrp	x8, #0x7aa000
4896b8:	ldr	x8, [x8, #0x7b0]
4896bc:	adrp	x1, #0xb6000
4896c0:	add	x1, x1, #0x7b4
4896c4:	mov	w2, #0x12ba
4896c8:	ldr	x0, [x8]
4896cc:	bl	#0x2fd008
4896d0:	ldr	x8, [x20, #0x28]
4896d4:	ldr	x9, [sp, #0x18]
4896d8:	cmp	x8, x9
4896dc:	b.ne	#0x4896f0
4896e0:	ldp	x29, x30, [sp, #0x30]
4896e4:	ldp	x20, x19, [sp, #0x20]
4896e8:	add	sp, sp, #0x40
4896ec:	ret	
4896f0:	bl	#0x75cd40
4896f4:	stp	x20, x19, [sp, #-0x20]!
4896f8:	stp	x29, x30, [sp, #0x10]
4896fc:	add	x29, sp, #0x10
