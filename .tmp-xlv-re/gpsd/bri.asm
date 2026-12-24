487820:	ldp	x29, x30, [sp, #0x40]
487824:	ldp	x20, x19, [sp, #0x30]
487828:	ldr	x21, [sp, #0x20]
48782c:	add	sp, sp, #0x50
487830:	ret	
487834:	bl	#0x75cd40
487838:	sub	sp, sp, #0x40
48783c:	stp	x20, x19, [sp, #0x20]
487840:	stp	x29, x30, [sp, #0x30]
487844:	add	x29, sp, #0x30
487848:	mrs	x20, tpidr_el0
48784c:	ldr	x8, [x20, #0x28]
487850:	mov	x19, x0
487854:	str	x8, [sp, #0x18]
487858:	bl	#0x4878d8
48785c:	adrp	x8, #0x7aa000
487860:	ldr	x8, [x8, #0x7a8]
487864:	ldrb	w8, [x8]
487868:	cbz	w8, #0x487894
48786c:	mov	w0, #0x4f
487870:	bl	#0x2fd15c
487874:	tbz	w0, #0, #0x487894
487878:	adrp	x8, #0x7aa000
48787c:	ldr	x8, [x8, #0x7b0]
487880:	adrp	x2, #0x78000
487884:	add	x2, x2, #0x243
487888:	mov	w1, #0x4f
48788c:	ldr	x0, [x8]
487890:	bl	#0x2fe5e4
487894:	mov	x8, #-0x7f7f7f7f7f7f7f80
487898:	add	x1, sp, #8
48789c:	mov	w2, #0x10
4878a0:	mov	x0, x19
4878a4:	stp	x8, x8, [sp, #8]
4878a8:	bl	#0x48e330
4878ac:	mov	x0, x19
4878b0:	bl	#0x4878d8
4878b4:	ldr	x8, [x20, #0x28]
4878b8:	ldr	x9, [sp, #0x18]
4878bc:	cmp	x8, x9
4878c0:	b.ne	#0x4878d4
4878c4:	ldp	x29, x30, [sp, #0x30]
4878c8:	ldp	x20, x19, [sp, #0x20]
4878cc:	add	sp, sp, #0x40
4878d0:	ret	
4878d4:	bl	#0x75cd40
4878d8:	sub	sp, sp, #0x70
4878dc:	str	x21, [sp, #0x40]
4878e0:	stp	x20, x19, [sp, #0x50]
4878e4:	stp	x29, x30, [sp, #0x60]
4878e8:	add	x29, sp, #0x60
4878ec:	mrs	x20, tpidr_el0
4878f0:	ldr	x8, [x20, #0x28]
4878f4:	mov	x19, x0
4878f8:	stur	x8, [x29, #-0x28]
4878fc:	adrp	x8, #0x7aa000
487900:	ldr	x8, [x8, #0x7a8]
487904:	ldrb	w8, [x8]
487908:	cbz	w8, #0x487934
48790c:	mov	w0, #0x4f
487910:	bl	#0x2fd15c
487914:	tbz	w0, #0, #0x487934
487918:	adrp	x8, #0x7aa000
48791c:	ldr	x8, [x8, #0x7b0]
487920:	adrp	x2, #0xcc000
487924:	add	x2, x2, #0xf86
487928:	mov	w1, #0x4f
48792c:	ldr	x0, [x8]
487930:	bl	#0x2fe5e4
487934:	ldr	x8, [x19, #0x98]
487938:	ldr	w8, [x8, #8]
48793c:	sub	w9, w8, #2
487940:	cmp	w9, #2
487944:	b.hs	#0x4879d0
487948:	adrp	x8, #0x155000
48794c:	add	x8, x8, #0x7a3
487950:	ldur	x9, [x8, #5]
487954:	ldr	x8, [x8]
487958:	add	x1, sp, #0x28
48795c:	mov	w2, #0xd
487960:	mov	x0, x19
487964:	stur	x9, [sp, #0x2d]
487968:	str	x8, [sp, #0x28]
48796c:	bl	#0x48e330
487970:	adrp	x9, #0x155000
487974:	ldr	w8, [x19, #0x308]
487978:	add	x9, x9, #0x7b0
48797c:	ldr	x9, [x9]
487980:	mov	w21, #0xfc
487984:	add	w8, w8, #1
487988:	add	x1, sp, #0x18
48798c:	mov	w2, #9
487990:	mov	x0, x19
487994:	str	w8, [x19, #0x308]
487998:	strb	w21, [sp, #0x20]
48799c:	str	x9, [sp, #0x18]
4879a0:	bl	#0x48e330
4879a4:	adrp	x9, #0x155000
4879a8:	ldr	w8, [x19, #0x308]
4879ac:	add	x9, x9, #0x7b9
4879b0:	ldr	x9, [x9]
4879b4:	add	x1, sp, #8
4879b8:	add	w8, w8, #1
4879bc:	str	w8, [x19, #0x308]
4879c0:	strb	w21, [sp, #0x10]
4879c4:	str	x9, [sp, #8]
4879c8:	mov	w2, #9
4879cc:	b	#0x487a58
4879d0:	cmp	w8, #1
4879d4:	b.ne	#0x487a70
4879d8:	mov	x9, #0xfe
4879dc:	movk	x9, #0xfd, lsl #16
4879e0:	mov	w8, #0xfc00
4879e4:	movk	x9, #0x71b, lsl #32
4879e8:	add	x1, sp, #0x28
4879ec:	mov	w2, #0xa
4879f0:	mov	x0, x19
4879f4:	strh	w8, [sp, #0x30]
4879f8:	str	x9, [sp, #0x28]
4879fc:	bl	#0x48e330
