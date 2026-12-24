484e28:	stp	x28, x23, [sp, #-0x40]!
484e2c:	stp	x22, x21, [sp, #0x10]
484e30:	stp	x20, x19, [sp, #0x20]
484e34:	stp	x29, x30, [sp, #0x30]
484e38:	add	x29, sp, #0x30
484e3c:	sub	sp, sp, #1, lsl #12
484e40:	sub	sp, sp, #0x20
484e44:	mrs	x22, tpidr_el0
484e48:	tst	w2, #0xff
484e4c:	ldr	x8, [x22, #0x28]
484e50:	mov	w9, #3
484e54:	csel	w21, w9, w2, eq
484e58:	and	w9, w21, #0xff
484e5c:	mov	x19, x1
484e60:	mov	x20, x0
484e64:	cmp	w9, #3
484e68:	stur	x8, [x29, #-0x38]
484e6c:	b.eq	#0x484e8c
484e70:	adrp	x8, #0x7aa000
484e74:	ldr	x8, [x8, #0x7b0]
484e78:	adrp	x1, #0xdf000
484e7c:	add	x1, x1, #0x5c7
484e80:	mov	w2, #0x5a
484e84:	ldr	x0, [x8]
484e88:	bl	#0x2fd008
484e8c:	cbz	x19, #0x484f48
484e90:	mov	x0, sp
484e94:	mov	w1, #7
484e98:	mov	w2, w21
484e9c:	mov	x23, sp
484ea0:	bl	#0x309964
484ea4:	adrp	x8, #0x7aa000
484ea8:	ldr	x8, [x8, #0xc68]
484eac:	ldrh	w9, [sp, #0x16]
484eb0:	ldrb	w10, [sp, #0xc]
484eb4:	mov	x0, sp
484eb8:	add	x8, x8, #0x10
484ebc:	str	x8, [sp]
484ec0:	add	w8, w9, #1
484ec4:	add	x9, x23, x9
484ec8:	strh	w8, [sp, #0x16]
484ecc:	strb	w10, [x9, #0x18]
484ed0:	ldr	w1, [x20, #0x1c]
484ed4:	bl	#0x30a048
484ed8:	ldr	d0, [x20, #8]
484edc:	mov	x0, sp
484ee0:	bl	#0x30b144
484ee4:	ldr	d0, [x20, #0x10]
484ee8:	mov	x0, sp
484eec:	bl	#0x30b144
484ef0:	ldrh	w1, [x20, #0x24]
484ef4:	mov	x0, sp
484ef8:	bl	#0x309e88
484efc:	ldrh	w1, [x20, #0x26]
484f00:	mov	x0, sp
484f04:	bl	#0x309e88
484f08:	mov	x0, sp
484f0c:	mov	w2, #4
484f10:	mov	x1, x19
484f14:	bl	#0x309984
484f18:	ldr	x8, [x22, #0x28]
484f1c:	ldur	x9, [x29, #-0x38]
484f20:	cmp	x8, x9
484f24:	b.ne	#0x484f64
484f28:	mov	w0, #1
484f2c:	add	sp, sp, #1, lsl #12
484f30:	add	sp, sp, #0x20
484f34:	ldp	x29, x30, [sp, #0x30]
484f38:	ldp	x20, x19, [sp, #0x20]
484f3c:	ldp	x22, x21, [sp, #0x10]
484f40:	ldp	x28, x23, [sp], #0x40
484f44:	ret	
484f48:	adrp	x8, #0x7aa000
484f4c:	ldr	x8, [x8, #0x7b0]
484f50:	ldr	x8, [x8]
484f54:	cbz	x8, #0x484f18
484f58:	ldrb	w8, [x8, #0x1aa]
484f5c:	cbnz	w8, #0x484e90
484f60:	b	#0x484f18
484f64:	bl	#0x75cd40
484f68:	stp	x20, x19, [sp, #-0x20]!
484f6c:	stp	x29, x30, [sp, #0x10]
484f70:	add	x29, sp, #0x10
484f74:	ldr	w8, [x1, #8]
484f78:	cmp	w8, #7
484f7c:	b.ne	#0x485028
484f80:	ldrb	w8, [x1, #0xc]
484f84:	mov	x19, x1
484f88:	and	w8, w8, #0xfe
484f8c:	cmp	w8, #2
484f90:	b.ne	#0x485028
484f94:	mov	x20, x0
484f98:	mov	x0, x19
484f9c:	bl	#0x30a810
484fa0:	str	w0, [x20, #0x1c]
484fa4:	mov	x0, x19
484fa8:	bl	#0x30b2e4
484fac:	adrp	x8, #0xe3000
484fb0:	ldr	d1, [x8, #0x210]
484fb4:	str	d0, [x20, #8]
