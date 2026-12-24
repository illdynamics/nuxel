487cfc:	sub	sp, sp, #0x50
487d00:	str	x21, [sp, #0x20]
487d04:	stp	x20, x19, [sp, #0x30]
487d08:	stp	x29, x30, [sp, #0x40]
487d0c:	add	x29, sp, #0x40
487d10:	mrs	x20, tpidr_el0
487d14:	ldr	x8, [x20, #0x28]
487d18:	mov	w9, #0x408
487d1c:	mov	x19, x0
487d20:	str	x8, [sp, #0x18]
487d24:	strh	w9, [sp, #8]
487d28:	ldr	x0, [x0, #0x20]
487d2c:	ldr	x21, [x19, #0x38]
487d30:	str	x0, [x19, #0x38]
487d34:	add	x2, sp, #8
487d38:	add	x3, sp, #0x10
487d3c:	mov	x1, x19
487d40:	str	xzr, [sp, #0x10]
487d44:	bl	#0x39b744
487d48:	tbz	w0, #0, #0x487d5c
487d4c:	ldr	x0, [sp, #0x10]
487d50:	str	x0, [x19, #0x38]
487d54:	cbnz	x0, #0x487d34
487d58:	b	#0x487d74
487d5c:	ldr	x8, [x19, #0x38]
487d60:	add	x1, sp, #8
487d64:	mov	x0, x19
487d68:	blr	x8
487d6c:	str	x0, [x19, #0x38]
487d70:	cbnz	x0, #0x487d34
487d74:	str	x21, [x19, #0x38]
487d78:	ldr	x8, [x20, #0x28]
487d7c:	ldr	x9, [sp, #0x18]
487d80:	cmp	x8, x9
487d84:	b.ne	#0x487d9c
487d88:	ldp	x29, x30, [sp, #0x40]
487d8c:	ldp	x20, x19, [sp, #0x30]
487d90:	ldr	x21, [sp, #0x20]
487d94:	add	sp, sp, #0x50
487d98:	ret	
487d9c:	bl	#0x75cd40
487da0:	sub	sp, sp, #0x50
487da4:	str	x21, [sp, #0x20]
487da8:	stp	x20, x19, [sp, #0x30]
487dac:	stp	x29, x30, [sp, #0x40]
487db0:	add	x29, sp, #0x40
487db4:	mrs	x20, tpidr_el0
487db8:	ldr	x8, [x20, #0x28]
487dbc:	mov	w9, #0x508
487dc0:	mov	x19, x0
487dc4:	str	x8, [sp, #0x18]
487dc8:	strh	w9, [sp, #8]
487dcc:	ldr	x0, [x0, #0x20]
487dd0:	ldr	x21, [x19, #0x38]
487dd4:	str	x0, [x19, #0x38]
487dd8:	add	x2, sp, #8
487ddc:	add	x3, sp, #0x10
487de0:	mov	x1, x19
487de4:	str	xzr, [sp, #0x10]
487de8:	bl	#0x39b744
