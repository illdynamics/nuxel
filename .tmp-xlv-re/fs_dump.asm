3a85c:	stp	x28, x25, [sp, #-0x50]!
3a860:	stp	x24, x23, [sp, #0x10]
3a864:	stp	x22, x21, [sp, #0x20]
3a868:	stp	x20, x19, [sp, #0x30]
3a86c:	stp	x29, x30, [sp, #0x40]
3a870:	add	x29, sp, #0x40
3a874:	sub	sp, sp, #0x4b0
3a878:	mrs	x24, tpidr_el0
3a87c:	ldr	x8, [x24, #0x28]
3a880:	str	x8, [sp]
3a884:	ldrb	w8, [x0, #0x55]
3a888:	cbz	w8, #0x3aa9c
3a88c:	sub	x8, x29, #0x70
3a890:	movi	v0.2d, #0000000000000000
3a894:	sub	w9, w3, #1
3a898:	stur	xzr, [x8, #0x1f]
3a89c:	stp	q0, q0, [x8]
3a8a0:	and	w8, w9, #0xffff
3a8a4:	mov	w21, w3
3a8a8:	mov	x19, x0
3a8ac:	cmp	w8, #0x170
3a8b0:	and	w22, w3, #0xffff
3a8b4:	b.lo	#0x3a8ec
3a8b8:	ldr	x0, [x19, #0x10]
3a8bc:	mov	w1, #2
3a8c0:	mov	w2, #4
3a8c4:	bl	#0x34d78
3a8c8:	tbz	w0, #0, #0x3aa9c
3a8cc:	ldr	x0, [x19, #0x10]
3a8d0:	adrp	x3, #0xc000
3a8d4:	add	x3, x3, #0x4a9
3a8d8:	mov	w1, #2
3a8dc:	mov	w2, #4
3a8e0:	mov	w4, w22
3a8e4:	bl	#0x34da4
3a8e8:	b	#0x3aa9c
3a8ec:	mov	x20, x4
3a8f0:	mov	x23, x1
3a8f4:	cbz	x1, #0x3a948
3a8f8:	mov	x0, x23
3a8fc:	bl	#0x44f00
3a900:	cmp	x0, #0x21
3a904:	b.lo	#0x3a96c
3a908:	ldr	x0, [x19, #0x10]
3a90c:	mov	w1, #2
3a910:	mov	w2, #4
3a914:	bl	#0x34d78
3a918:	tbz	w0, #0, #0x3aa9c
3a91c:	ldr	x19, [x19, #0x10]
3a920:	mov	x0, x23
3a924:	bl	#0x44f00
3a928:	adrp	x3, #0xb000
3a92c:	mov	x4, x0
3a930:	add	x3, x3, #0x8fc
3a934:	mov	w1, #2
3a938:	mov	w2, #4
3a93c:	mov	x0, x19
3a940:	bl	#0x34da4
3a944:	b	#0x3aa9c
3a948:	adrp	x3, #0xb000
3a94c:	mov	w4, w2
3a950:	add	x3, x3, #0xb72
3a954:	sub	x0, x29, #0x70
3a958:	mov	w1, #0x27
3a95c:	mov	w2, #0x26
3a960:	mov	w5, w22
3a964:	bl	#0x19d60
3a968:	b	#0x3a98c
3a96c:	adrp	x3, #0xb000
3a970:	add	x3, x3, #0x48d
3a974:	sub	x0, x29, #0x70
3a978:	mov	w1, #0x27
3a97c:	mov	w2, #0x26
3a980:	mov	x4, x23
3a984:	mov	w5, w22
3a988:	bl	#0x19d60
3a98c:	add	x0, sp, #8
3a990:	mov	w2, #0x477
3a994:	mov	w1, wzr
3a998:	add	x25, sp, #8
3a99c:	bl	#0x45050
3a9a0:	sub	x0, x29, #0x70
3a9a4:	mov	w1, #0x27
3a9a8:	bl	#0x44f50
3a9ac:	and	x8, x0, #0xfffe
3a9b0:	mov	x22, x0
3a9b4:	cmp	x8, #0x476
3a9b8:	b.lo	#0x3a9d8
3a9bc:	ldr	x0, [x19, #0x10]
3a9c0:	adrp	x1, #0xd000
3a9c4:	adrp	x2, #0x8000
3a9c8:	add	x1, x1, #0x44
3a9cc:	add	x2, x2, #0x47f
3a9d0:	mov	w3, #0x1c0
3a9d4:	bl	#0x34f80
3a9d8:	and	x23, x22, #0xffff
3a9dc:	add	x0, sp, #8
3a9e0:	sub	x1, x29, #0x70
3a9e4:	mov	w3, #0x477
3a9e8:	mov	x2, x23
3a9ec:	bl	#0x45430
3a9f0:	add	w12, w22, #1
3a9f4:	and	w9, w12, #0xffff
3a9f8:	mov	w8, #0x3a
3a9fc:	cmp	w9, #0x475
3aa00:	strb	w8, [x25, x23]
3aa04:	b.hi	#0x3aa70
3aa08:	add	x8, sp, #8
3aa0c:	adrp	x9, #0xb000
3aa10:	add	x9, x9, #0x8b6
3aa14:	add	x10, x8, w12, uxth
3aa18:	mov	w11, #0x20
3aa1c:	ldrb	w12, [x20]
3aa20:	mov	w14, w22
3aa24:	add	w15, w22, #2
3aa28:	sub	w21, w21, #1
3aa2c:	lsr	x12, x12, #4
3aa30:	ldrb	w12, [x9, x12]
3aa34:	and	x14, x15, #0xffff
3aa38:	tst	w21, #0xffff
