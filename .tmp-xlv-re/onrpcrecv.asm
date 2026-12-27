3e884:	sub	sp, sp, #0x70
3e888:	str	x23, [sp, #0x30]
3e88c:	stp	x22, x21, [sp, #0x40]
3e890:	stp	x20, x19, [sp, #0x50]
3e894:	stp	x29, x30, [sp, #0x60]
3e898:	add	x29, sp, #0x60
3e89c:	mrs	x22, tpidr_el0
3e8a0:	ldr	x9, [x22, #0x28]
3e8a4:	mov	x8, x2
3e8a8:	mov	w20, w1
3e8ac:	mov	x19, x0
3e8b0:	and	w2, w3, #0xffff
3e8b4:	mov	x0, sp
3e8b8:	mov	x1, x8
3e8bc:	str	x9, [sp, #0x28]
3e8c0:	bl	#0x410a0
3e8c4:	mov	w8, #0x3d71
3e8c8:	add	x23, x19, x8
3e8cc:	ldr	x21, [x19, #0x3540]
3e8d0:	strb	wzr, [x23]
3e8d4:	ldr	x0, [x19]
3e8d8:	mov	w1, wzr
3e8dc:	ldr	x8, [x0]
3e8e0:	ldr	x8, [x8, #0x40]
3e8e4:	blr	x8
3e8e8:	cbz	x21, #0x3e910
3e8ec:	ldr	x8, [x21]
3e8f0:	mov	x2, sp
3e8f4:	mov	x0, x21
3e8f8:	mov	w1, w20
3e8fc:	ldr	x8, [x8, #0x10]
3e900:	blr	x8
3e904:	tbnz	w0, #0, #0x3e924
3e908:	ldr	x21, [x21, #8]
3e90c:	cbnz	x21, #0x3e8ec
3e910:	ldr	w8, [x19, #0x3d74]
3e914:	mov	x20, sp
3e918:	add	w8, w8, #1
3e91c:	str	w8, [x19, #0x3d74]
3e920:	b	#0x3e960
3e924:	mov	x0, sp
3e928:	bl	#0x41024
3e92c:	cbnz	w0, #0x3e940
3e930:	mov	x0, sp
3e934:	mov	x20, sp
3e938:	bl	#0x41068
3e93c:	tbz	w0, #0, #0x3e960
3e940:	ldr	x0, [x19]
3e944:	adrp	x1, #0x8000
3e948:	add	x1, x1, #0x151
3e94c:	mov	w2, #0x10e
3e950:	ldr	x8, [x0]
3e954:	mov	x20, sp
3e958:	ldr	x8, [x8, #0x30]
3e95c:	blr	x8
3e960:	ldr	x0, [x19]
3e964:	mov	w1, #1
3e968:	mov	w19, #1
3e96c:	ldr	x8, [x0]
3e970:	ldr	x8, [x8, #0x40]
3e974:	blr	x8
3e978:	mov	x0, x20
3e97c:	strb	w19, [x23]
3e980:	bl	#0x18050
3e984:	ldr	x8, [x22, #0x28]
3e988:	ldr	x9, [sp, #0x28]
3e98c:	cmp	x8, x9
3e990:	b.ne	#0x3e9ac
3e994:	ldp	x29, x30, [sp, #0x60]
3e998:	ldp	x20, x19, [sp, #0x50]
3e99c:	ldp	x22, x21, [sp, #0x40]
3e9a0:	ldr	x23, [sp, #0x30]
3e9a4:	add	sp, sp, #0x70
3e9a8:	ret	
3e9ac:	bl	#0x44e80
3e9b0:	stp	x22, x21, [sp, #-0x30]!
3e9b4:	stp	x20, x19, [sp, #0x10]
3e9b8:	stp	x29, x30, [sp, #0x20]
3e9bc:	add	x29, sp, #0x20
3e9c0:	mov	x19, x0
3e9c4:	ldr	x0, [x0]
3e9c8:	mov	x20, x1
3e9cc:	mov	w1, #1
3e9d0:	ldr	x8, [x0]
3e9d4:	ldr	x8, [x8, #0x40]
3e9d8:	blr	x8
3e9dc:	cbnz	x20, #0x3e9fc
3e9e0:	ldr	x0, [x19]
3e9e4:	adrp	x1, #0x8000
3e9e8:	add	x1, x1, #0x151
