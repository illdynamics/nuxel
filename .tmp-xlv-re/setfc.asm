3cf30:	stp	x22, x21, [sp, #-0x30]!
3cf34:	stp	x20, x19, [sp, #0x10]
3cf38:	stp	x29, x30, [sp, #0x20]
3cf3c:	add	x29, sp, #0x20
3cf40:	mov	x20, x0
3cf44:	ldr	x0, [x0, #8]
3cf48:	mov	w19, w2
3cf4c:	mov	w21, w1
3cf50:	bl	#0x3ec6c
3cf54:	ldr	x8, [x0]
3cf58:	tst	w19, #1
3cf5c:	mov	w9, #2
3cf60:	csel	w1, w9, wzr, ne
3cf64:	ldr	x8, [x8, #0x10]
3cf68:	bfxil	w1, w21, #0, #1
3cf6c:	mov	x22, x0
3cf70:	blr	x8
3cf74:	ldr	x0, [x20, #8]
3cf78:	ldp	x29, x30, [sp, #0x20]
3cf7c:	ldp	x20, x19, [sp, #0x10]
3cf80:	mov	w1, #0x2f
3cf84:	mov	x2, x22
3cf88:	ldp	x22, x21, [sp], #0x30
3cf8c:	b	#0x3ec44
3cf90:	stp	x22, x21, [sp, #-0x30]!
3cf94:	stp	x20, x19, [sp, #0x10]
3cf98:	stp	x29, x30, [sp, #0x20]
3cf9c:	add	x29, sp, #0x20
3cfa0:	mov	x20, x0
3cfa4:	ldr	x0, [x0, #8]
3cfa8:	mov	w19, w2
3cfac:	mov	w21, w1
3cfb0:	bl	#0x3ec6c
3cfb4:	ldr	x8, [x0]
3cfb8:	mov	w1, w21
3cfbc:	mov	x22, x0
3cfc0:	ldr	x8, [x8, #0x10]
3cfc4:	blr	x8
3cfc8:	ldr	x8, [x22]
3cfcc:	mov	x0, x22
