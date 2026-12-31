506b00:	add	x2, x2, #0x5e1
506b04:	mov	w1, #0x96
506b08:	ldr	x0, [x8]
506b0c:	bl	#0x2fe5e4
506b10:	add	x20, x19, #0x938
506b14:	mov	x0, x20
506b18:	bl	#0x53defc
506b1c:	mov	w21, w0
506b20:	mov	x0, x20
506b24:	bl	#0x53e014
506b28:	mov	w1, w0
506b2c:	mov	w0, w21
506b30:	bl	#0x2f9c98
506b34:	and	w8, w0, #0xffff
506b38:	add	w0, w8, w0, uxth #2
506b3c:	mov	w1, #0x4e20
506b40:	bl	#0x2f9c38
506b44:	add	w8, w0, #0xfa
506b48:	add	x0, x19, #0x3e8
506b4c:	and	w4, w8, #0xffff
506b50:	mov	w2, #5
506b54:	mov	x1, x19
506b58:	mov	w3, wzr
506b5c:	bl	#0x3e1844
506b60:	b	#0x506c20
506b64:	adrp	x0, #0x7ab000
506b68:	ldr	x0, [x0, #0xd50]
506b6c:	b	#0x506c24
506b70:	add	x0, x19, #0x3e8
506b74:	bl	#0x3e1974
506b78:	b	#0x506c20
506b7c:	ldrb	w8, [x20, #1]
506b80:	cmp	w8, #2
506b84:	b.ne	#0x506c20
506b88:	adrp	x1, #0x7ab000
506b8c:	ldr	x1, [x1, #0xd78]
506b90:	adrp	x2, #0xa0000
506b94:	add	x2, x2, #0x457
506b98:	mov	x0, x19
506b9c:	bl	#0x3d4ebc
506ba0:	b	#0x506c20
506ba4:	ldrh	w8, [x19, #0x3c6]
506ba8:	cbz	w8, #0x506c20
506bac:	ldr	x0, [x19, #0x90]
506bb0:	cbnz	x0, #0x506bb8
506bb4:	ldr	x0, [x19, #0x88]
506bb8:	ldr	x8, [x0]
506bbc:	ldr	x8, [x8, #0x48]
506bc0:	blr	x8
506bc4:	adrp	x2, #0x7ab000
506bc8:	ldr	x2, [x2, #0xd20]
506bcc:	mov	x1, x0
506bd0:	mov	x0, sp
506bd4:	mov	w4, #2
506bd8:	mov	x3, x19
506bdc:	bl	#0x4953e8
506be0:	ldr	x0, [sp, #0x18]
506be4:	ldr	x8, [x0]
506be8:	ldr	x8, [x8, #0x30]
506bec:	blr	x8
506bf0:	ldr	x8, [x0]
506bf4:	ldr	x8, [x8, #0x28]
506bf8:	blr	x8
506bfc:	ldr	x8, [x0]
506c00:	mov	x1, sp
506c04:	mov	w2, wzr
506c08:	ldr	x8, [x8, #0x58]
506c0c:	blr	x8
506c10:	mov	x0, sp
506c14:	bl	#0x495674
506c18:	mov	x0, sp
506c1c:	bl	#0x495718
506c20:	mov	x0, xzr
506c24:	ldr	x8, [x22, #0x28]
506c28:	ldr	x9, [sp, #0x28]
506c2c:	cmp	x8, x9
506c30:	b.ne	#0x506c48
506c34:	ldp	x29, x30, [sp, #0x50]
506c38:	ldp	x20, x19, [sp, #0x40]
506c3c:	ldp	x22, x21, [sp, #0x30]
506c40:	add	sp, sp, #0x60
506c44:	ret	
506c48:	bl	#0x75cd40
506c4c:	str	x21, [sp, #-0x30]!
506c50:	stp	x20, x19, [sp, #0x10]
506c54:	stp	x29, x30, [sp, #0x20]
506c58:	add	x29, sp, #0x20
506c5c:	mov	x20, x1
506c60:	adrp	x1, #0xad000
506c64:	mov	x19, x0
506c68:	add	x0, x0, #8
506c6c:	add	x1, x1, #0x9cf
506c70:	mov	x2, x20
506c74:	bl	#0x39bedc
506c78:	ldrb	w8, [x20]
506c7c:	cmp	w8, #0xf
506c80:	b.eq	#0x506d20
506c84:	cmp	w8, #3
506c88:	b.eq	#0x506d40
506c8c:	cmp	w8, #2
506c90:	b.ne	#0x506d50
506c94:	adrp	x8, #0x7aa000
506c98:	ldr	x8, [x8, #0x7a8]
506c9c:	ldrb	w8, [x8]
506ca0:	cbz	w8, #0x506ccc
506ca4:	mov	w0, #0x96
506ca8:	bl	#0x2fd15c
506cac:	tbz	w0, #0, #0x506ccc
506cb0:	adrp	x8, #0x7aa000
506cb4:	ldr	x8, [x8, #0x7b0]
506cb8:	adrp	x2, #0xa9000
506cbc:	add	x2, x2, #0x5e1
506cc0:	mov	w1, #0x96
506cc4:	ldr	x0, [x8]
506cc8:	bl	#0x2fe5e4
506ccc:	add	x20, x19, #0x938
506cd0:	mov	x0, x20
506cd4:	bl	#0x53defc
506cd8:	mov	w21, w0
506cdc:	mov	x0, x20
