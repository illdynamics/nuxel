3e740:	stp	x22, x21, [sp, #-0x30]!
3e744:	stp	x20, x19, [sp, #0x10]
3e748:	stp	x29, x30, [sp, #0x20]
3e74c:	add	x29, sp, #0x20
3e750:	ands	w9, w2, #0xffff
3e754:	b.eq	#0x3e874
3e758:	mov	x19, x0
3e75c:	mov	w8, #1
3e760:	mov	w10, #-2
3e764:	mov	w13, w9
3e768:	mov	x11, x1
3e76c:	ldrsb	w12, [x11]
3e770:	cmp	w12, #0
3e774:	cinc	x12, x8, lt
3e778:	add	x12, x11, x12
3e77c:	ldrsb	w14, [x12]
3e780:	cinc	w11, w10, ge
3e784:	add	w13, w11, w13
3e788:	and	w11, w14, #0xff
3e78c:	tbnz	w14, #0x1f, #0x3e79c
3e790:	sub	w13, w13, #1
3e794:	mov	w14, #1
3e798:	b	#0x3e7b0
3e79c:	and	w14, w11, #0x7f
3e7a0:	ldrb	w11, [x12, #1]
3e7a4:	sub	w13, w13, #2
3e7a8:	bfi	w11, w14, #8, #7
3e7ac:	mov	w14, #2
3e7b0:	add	x12, x12, x14
3e7b4:	sub	w13, w13, w11
3e7b8:	cmp	w13, #0
3e7bc:	add	x11, x12, x11
3e7c0:	b.gt	#0x3e76c
3e7c4:	cbz	w13, #0x3e7f0
3e7c8:	ldr	x0, [x19]
3e7cc:	ldp	x29, x30, [sp, #0x20]
3e7d0:	ldp	x20, x19, [sp, #0x10]
3e7d4:	adrp	x1, #0x8000
3e7d8:	ldr	x8, [x0]
3e7dc:	add	x1, x1, #0x151
3e7e0:	mov	w2, #0xdd
3e7e4:	ldr	x3, [x8, #0x30]
3e7e8:	ldp	x22, x21, [sp], #0x30
3e7ec:	br	x3
3e7f0:	tst	w2, #0xffff
3e7f4:	b.eq	#0x3e874
3e7f8:	mov	x10, x1
3e7fc:	ldrsb	w11, [x10], #1
3e800:	and	w8, w11, #0xff
3e804:	tbnz	w11, #0x1f, #0x3e810
3e808:	sub	w9, w9, #1
3e80c:	b	#0x3e824
3e810:	and	w11, w8, #0x7f
3e814:	ldrb	w8, [x1, #1]
3e818:	add	x10, x1, #2
3e81c:	sub	w9, w9, #2
3e820:	bfi	w8, w11, #8, #7
3e824:	mov	x20, x10
3e828:	ldrsb	w11, [x20], #1
3e82c:	and	w21, w11, #0xff
3e830:	tbnz	w11, #0x1f, #0x3e83c
3e834:	sub	w22, w9, #1
3e838:	b	#0x3e850
3e83c:	and	w11, w21, #0x7f
3e840:	ldrb	w21, [x10, #1]
3e844:	add	x20, x10, #2
3e848:	sub	w22, w9, #2
3e84c:	bfi	w21, w11, #8, #7
3e850:	mov	x0, x19
3e854:	mov	w1, w8
3e858:	mov	x2, x20
3e85c:	mov	w3, w21
3e860:	bl	#0x3e884
3e864:	sub	w9, w22, w21
3e868:	cmp	w9, #0
3e86c:	add	x1, x20, x21
3e870:	b.gt	#0x3e7f8
3e874:	ldp	x29, x30, [sp, #0x20]
3e878:	ldp	x20, x19, [sp, #0x10]
3e87c:	ldp	x22, x21, [sp], #0x30
3e880:	ret	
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
3e9ec:	mov	w2, #0x122
3e9f0:	ldr	x8, [x0]
3e9f4:	ldr	x8, [x8, #0x30]
3e9f8:	blr	x8
3e9fc:	mov	w8, #0x3d71
3ea00:	ldrb	w8, [x19, x8]
3ea04:	cbz	w8, #0x3ea9c
3ea08:	ldr	x8, [x20, #8]
3ea0c:	cbz	x8, #0x3ea2c
3ea10:	ldr	x0, [x19]
3ea14:	adrp	x1, #0x8000
3ea18:	add	x1, x1, #0x151
3ea1c:	mov	w2, #0x124
3ea20:	ldr	x8, [x0]
3ea24:	ldr	x8, [x8, #0x30]
3ea28:	blr	x8
3ea2c:	ldr	x22, [x19, #0x3540]
3ea30:	cbz	x22, #0x3ea74
3ea34:	adrp	x21, #0x8000
3ea38:	add	x21, x21, #0x151
3ea3c:	cmp	x22, x20
3ea40:	b.eq	#0x3ea50
3ea44:	ldr	x22, [x22, #8]
3ea48:	cbnz	x22, #0x3ea3c
3ea4c:	b	#0x3ea70
3ea50:	ldr	x0, [x19]
3ea54:	mov	w2, #0x129
3ea58:	mov	x1, x21
3ea5c:	ldr	x8, [x0]
