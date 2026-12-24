3ec44:	ldr	x0, [x0, #8]
3ec48:	b	#0x3e474
3ec4c:	mov	x8, x0
3ec50:	ldrb	w9, [x0, #0x24]
3ec54:	ldr	x0, [x0, #8]
3ec58:	cbz	w9, #0x3ec68
3ec5c:	ldp	x1, x2, [x8, #0x10]
3ec60:	ldr	w3, [x8, #0x20]
3ec64:	b	#0x3e680
3ec68:	b	#0x3e60c
3ec6c:	ldr	x0, [x0, #8]
3ec70:	b	#0x3e734
3ec74:	str	x19, [sp, #-0x20]!
3ec78:	stp	x29, x30, [sp, #0x10]
3ec7c:	add	x29, sp, #0x10
3ec80:	mov	x19, x0
3ec84:	ldr	x0, [x0, #8]
3ec88:	bl	#0x3e71c
3ec8c:	cmp	w0, #5
3ec90:	b.hs	#0x3ec9c
3ec94:	mov	w0, wzr
3ec98:	b	#0x3eca8
3ec9c:	ldr	x0, [x19, #8]
3eca0:	bl	#0x3e71c
3eca4:	sub	w0, w0, #4
3eca8:	ldp	x29, x30, [sp, #0x10]
3ecac:	ldr	x19, [sp], #0x20
3ecb0:	ret	
3ecb4:	str	x19, [sp, #-0x20]!
3ecb8:	stp	x29, x30, [sp, #0x10]
3ecbc:	add	x29, sp, #0x10
3ecc0:	adrp	x8, #0x49000
3ecc4:	ldr	x8, [x8, #0x570]
3ecc8:	mov	x19, x0
3eccc:	stp	xzr, xzr, [x0, #0x10]
3ecd0:	stur	xzr, [x0, #0x1d]
3ecd4:	add	x8, x8, #0x10
3ecd8:	stp	x8, x1, [x0]
3ecdc:	mov	x0, x1
3ece0:	bl	#0x3e408
3ece4:	adrp	x8, #0x49000
3ece8:	ldr	x8, [x8, #0x578]
3ecec:	add	x8, x8, #0x10
3ecf0:	str	x8, [x19]
3ecf4:	ldp	x29, x30, [sp, #0x10]
3ecf8:	ldr	x19, [sp], #0x20
3ecfc:	ret	
3ed00:	str	x19, [sp, #-0x20]!
3ed04:	stp	x29, x30, [sp, #0x10]
3ed08:	add	x29, sp, #0x10
3ed0c:	adrp	x8, #0x49000
3ed10:	ldr	x8, [x8, #0x570]
3ed14:	mov	w9, #1
3ed18:	mov	x19, x0
3ed1c:	stp	xzr, xzr, [x0, #0x10]
3ed20:	add	x8, x8, #0x10
3ed24:	str	wzr, [x0, #0x20]
3ed28:	stp	x8, x1, [x0]
3ed2c:	strb	w9, [x0, #0x24]
3ed30:	mov	x0, x1
