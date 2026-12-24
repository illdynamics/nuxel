485b08:	str	x28, [sp, #-0x50]!
485b0c:	stp	x24, x23, [sp, #0x10]
485b10:	stp	x22, x21, [sp, #0x20]
485b14:	stp	x20, x19, [sp, #0x30]
485b18:	stp	x29, x30, [sp, #0x40]
485b1c:	add	x29, sp, #0x40
485b20:	sub	sp, sp, #0x810
485b24:	mrs	x21, tpidr_el0
485b28:	ldr	x8, [x21, #0x28]
485b2c:	mov	x19, x0
485b30:	tst	w2, #0xffff
485b34:	mov	w9, #0x93a5
485b38:	stur	x8, [x29, #-0x48]
485b3c:	strh	w9, [sp, #8]
485b40:	b.eq	#0x485c18
485b44:	mov	x20, x1
485b48:	and	x22, x2, #0xffff
485b4c:	mov	w8, #2
485b50:	add	x23, sp, #8
485b54:	mov	w24, #0xa5
485b58:	ldrb	w9, [x20]
485b5c:	add	w10, w8, #1
485b60:	cmp	w10, #0x800
485b64:	strb	w9, [x23, w8, uxtw]
485b68:	b.eq	#0x485b7c
485b6c:	mov	w8, w10
485b70:	cmp	w9, #0xa5
485b74:	b.eq	#0x485ba4
485b78:	b	#0x485bd4
485b7c:	ldr	x0, [x19, #0xc28]
485b80:	add	x1, sp, #8
485b84:	mov	w2, #0x800
485b88:	ldr	x8, [x0]
485b8c:	ldr	x8, [x8, #0x70]
485b90:	blr	x8
485b94:	ldrb	w9, [x20]
485b98:	mov	w8, wzr
485b9c:	cmp	w9, #0xa5
485ba0:	b.ne	#0x485bd4
485ba4:	add	w9, w8, #1
485ba8:	cmp	w9, #0x800
485bac:	strb	w24, [x23, w8, uxtw]
485bb0:	mov	w8, w9
485bb4:	b.ne	#0x485bd4
485bb8:	ldr	x0, [x19, #0xc28]
485bbc:	add	x1, sp, #8
485bc0:	mov	w2, #0x800
485bc4:	ldr	x8, [x0]
485bc8:	ldr	x8, [x8, #0x70]
485bcc:	blr	x8
485bd0:	mov	w8, wzr
485bd4:	subs	x22, x22, #1
485bd8:	add	x20, x20, #1
485bdc:	b.ne	#0x485b58
485be0:	add	w9, w8, #1
485be4:	add	x10, sp, #8
485be8:	mov	w11, #0xa5
485bec:	cmp	w9, #0x800
485bf0:	strb	w11, [x10, w8, uxtw]
485bf4:	b.ne	#0x485c24
485bf8:	ldr	x0, [x19, #0xc28]
485bfc:	add	x1, sp, #8
485c00:	mov	w2, #0x800
485c04:	ldr	x8, [x0]
485c08:	ldr	x8, [x8, #0x70]
485c0c:	blr	x8
485c10:	mov	w9, wzr
485c14:	b	#0x485c24
485c18:	mov	w8, #0xa5
485c1c:	strb	w8, [sp, #0xa]
485c20:	mov	w9, #3
485c24:	add	x8, sp, #8
485c28:	mov	w10, #0x68
485c2c:	strb	w10, [x8, w9, uxtw]
485c30:	ldr	x0, [x19, #0xc28]
485c34:	add	w2, w9, #1
485c38:	add	x1, sp, #8
485c3c:	ldr	x8, [x0]
485c40:	ldr	x8, [x8, #0x70]
485c44:	blr	x8
485c48:	ldr	x8, [x21, #0x28]
485c4c:	ldur	x9, [x29, #-0x48]
485c50:	cmp	x8, x9
485c54:	b.ne	#0x485c74
485c58:	add	sp, sp, #0x810
485c5c:	ldp	x29, x30, [sp, #0x40]
485c60:	ldp	x20, x19, [sp, #0x30]
485c64:	ldp	x22, x21, [sp, #0x20]
485c68:	ldp	x24, x23, [sp, #0x10]
485c6c:	ldr	x28, [sp], #0x50
485c70:	ret	
485c74:	bl	#0x75cd40
485c78:	sub	sp, sp, #0xe0
485c7c:	stp	d9, d8, [sp, #0xa0]
485c80:	stp	x22, x21, [sp, #0xb0]
485c84:	stp	x20, x19, [sp, #0xc0]
485c88:	stp	x29, x30, [sp, #0xd0]
485c8c:	add	x29, sp, #0xd0
485c90:	mrs	x21, tpidr_el0
485c94:	ldr	x8, [x21, #0x28]
