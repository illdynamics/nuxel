501c74:	str	x21, [sp, #-0x30]!
501c78:	stp	x20, x19, [sp, #0x10]
501c7c:	stp	x29, x30, [sp, #0x20]
501c80:	add	x29, sp, #0x20
501c84:	ldr	x8, [x0, #8]
501c88:	mov	w10, #0x11c0
501c8c:	mov	x21, x0
501c90:	mov	w20, w2
501c94:	ldr	x9, [x8, #0x11c0]
501c98:	add	x0, x8, x10
501c9c:	mov	x19, x1
501ca0:	ldr	x9, [x9, #0x18]
501ca4:	blr	x9
501ca8:	tbz	w0, #0, #0x501cbc
501cac:	ldp	x29, x30, [sp, #0x20]
501cb0:	ldp	x20, x19, [sp, #0x10]
501cb4:	ldr	x21, [sp], #0x30
501cb8:	ret	
501cbc:	ldr	x8, [x21, #8]
501cc0:	and	w2, w20, #0xffff
501cc4:	mov	x1, x19
501cc8:	ldp	x29, x30, [sp, #0x20]
501ccc:	ldr	x0, [x8, #0xb8]
501cd0:	ldp	x20, x19, [sp, #0x10]
501cd4:	ldr	x8, [x0]
501cd8:	ldr	x3, [x8, #0x70]
501cdc:	ldr	x21, [sp], #0x30
501ce0:	br	x3
501ce4:	ldr	x8, [x0, #8]
501ce8:	ldr	x0, [x8, #0xb8]
501cec:	ldr	x8, [x0]
501cf0:	ldr	x2, [x8, #0x78]
501cf4:	br	x2
501cf8:	ldr	x8, [x0, #8]
501cfc:	ldr	x9, [x8, #0x11c0]
501d00:	ldr	x1, [x9, #0x28]
501d04:	mov	w9, #0x11c0
501d08:	add	x0, x8, x9
501d0c:	br	x1
501d10:	ldr	x8, [x0, #8]
501d14:	ldr	x9, [x8, #0x11c0]
501d18:	ldr	x1, [x9, #0x20]
501d1c:	mov	w9, #0x11c0
501d20:	add	x0, x8, x9
501d24:	br	x1
501d28:	sub	sp, sp, #0x50
501d2c:	str	x21, [sp, #0x20]
501d30:	stp	x20, x19, [sp, #0x30]
501d34:	stp	x29, x30, [sp, #0x40]
501d38:	add	x29, sp, #0x40
501d3c:	mrs	x20, tpidr_el0
501d40:	ldr	x8, [x20, #0x28]
501d44:	mov	w9, #0xf
501d48:	str	x8, [sp, #0x18]
501d4c:	strh	w9, [sp, #8]
501d50:	ldr	x19, [x0, #8]
501d54:	ldr	x0, [x19, #0x20]
501d58:	ldr	x21, [x19, #0x38]
501d5c:	str	x0, [x19, #0x38]
501d60:	add	x2, sp, #8
