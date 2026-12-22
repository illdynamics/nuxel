18d30:	stp	x29, x30, [sp, #0xc0]
18d34:	add	x29, sp, #0xc0
18d38:	mrs	x24, tpidr_el0
18d3c:	ldr	x8, [x24, #0x28]
18d40:	mov	x20, x0
18d44:	adrp	x0, #0xb000
18d48:	movi	v0.2d, #0000000000000000
18d4c:	add	x0, x0, #0x134
18d50:	mov	w1, #1
18d54:	stur	x8, [x29, #-0x38]
18d58:	stp	q0, q0, [sp, #0x60]
18d5c:	stp	q0, q0, [sp, #0x40]
18d60:	stp	q0, q0, [sp, #0x20]
18d64:	stp	q0, q0, [sp]
18d68:	bl	#0x44f40
18d6c:	tbnz	w0, #0x1f, #0x18e1c
18d70:	mov	w19, w0
18d74:	mov	x0, sp
18d78:	mov	x3, x20
18d7c:	bl	#0x19860
18d80:	mov	x0, sp
18d84:	mov	w1, #0x80
18d88:	bl	#0x44f50
18d8c:	mov	x2, x0
18d90:	mov	x1, sp
18d94:	mov	w3, #0x80
18d98:	mov	w0, w19
18d9c:	bl	#0x44f60
18da0:	adrp	x1, #0xa000
18da4:	adrp	x2, #0xd000
18da8:	mov	x21, x0
18dac:	add	x1, x1, #0xae6
18db0:	add	x2, x2, #0x32
18db4:	mov	w0, #3
18db8:	mov	x3, x20
18dbc:	bl	#0x1c340
18dc0:	tbz	w21, #0x1f, #0x18e10
18dc4:	bl	#0x44e70
18dc8:	ldr	w3, [x0]
18dcc:	adrp	x21, #0xb000
18dd0:	adrp	x22, #0xd000
18dd4:	adrp	x23, #0xb000
18dd8:	add	x21, x21, #0x6cf
18ddc:	add	x22, x22, #0x32
18de0:	add	x23, x23, #0x134
18de4:	mov	x20, x0
18de8:	mov	w0, wzr
18dec:	mov	x1, x21
18df0:	mov	x2, x22
18df4:	mov	x4, x23
18df8:	bl	#0x1c340
18dfc:	ldr	w2, [x20]
18e00:	mov	x0, x21
18e04:	mov	x1, x22
18e08:	mov	x3, x23
18e0c:	bl	#0x44f30
18e10:	mov	w0, w19
18e14:	bl	#0x44f80
18e18:	b	#0x18e44
18e1c:	bl	#0x44e70
18e20:	ldr	w3, [x0]
18e24:	adrp	x1, #0xc000
18e28:	adrp	x2, #0xd000
18e2c:	adrp	x4, #0xb000
18e30:	add	x1, x1, #0x50c
18e34:	add	x2, x2, #0x32
18e38:	add	x4, x4, #0x134
18e3c:	mov	w0, wzr
18e40:	bl	#0x1c340
18e44:	ldr	x8, [x24, #0x28]
18e48:	ldur	x9, [x29, #-0x38]
18e4c:	cmp	x8, x9
18e50:	b.ne	#0x18e6c
18e54:	ldp	x29, x30, [sp, #0xc0]
18e58:	ldp	x20, x19, [sp, #0xb0]
18e5c:	ldp	x22, x21, [sp, #0xa0]
18e60:	ldp	x24, x23, [sp, #0x90]
18e64:	add	sp, sp, #0xd0
18e68:	ret	
18e6c:	bl	#0x44e80
18e70:	str	x25, [sp, #-0x50]!
18e74:	stp	x24, x23, [sp, #0x10]
18e78:	stp	x22, x21, [sp, #0x20]
18e7c:	stp	x20, x19, [sp, #0x30]
18e80:	stp	x29, x30, [sp, #0x40]
18e84:	add	x29, sp, #0x40
18e88:	ldr	x1, [x0, #0x20]
18e8c:	adrp	x2, #0x7000
18e90:	add	x2, x2, #0xc00
18e94:	mov	x23, x0
