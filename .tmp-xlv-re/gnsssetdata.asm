35ef4:	stp	x28, x27, [sp, #-0x60]!
35ef8:	stp	x26, x25, [sp, #0x10]
35efc:	stp	x24, x23, [sp, #0x20]
35f00:	stp	x22, x21, [sp, #0x30]
35f04:	stp	x20, x19, [sp, #0x40]
35f08:	stp	x29, x30, [sp, #0x50]
35f0c:	add	x29, sp, #0x50
35f10:	mov	w8, #0x498c
35f14:	add	x22, x0, x8
35f18:	ldr	w8, [x22]
35f1c:	mov	w19, w2
35f20:	mov	x20, x0
35f24:	mov	x21, x1
35f28:	cbnz	w8, #0x35f48
35f2c:	ldr	x0, [x20, #0x10]
35f30:	ldr	x8, [x0]
35f34:	ldr	x8, [x8, #0x18]
35f38:	blr	x8
35f3c:	mov	w8, #0x4988
35f40:	str	w0, [x20, x8]
35f44:	ldr	w8, [x22]
35f48:	add	w8, w8, #1
35f4c:	str	w8, [x22]
35f50:	ldr	x22, [x20, #8]
35f54:	mov	w8, #0x497c
35f58:	ldr	w8, [x22, x8]
35f5c:	cmp	w8, #5
35f60:	b.ne	#0x36178
35f64:	mov	w8, #0x49a1
35f68:	ldrb	w8, [x20, x8]
35f6c:	cbnz	w8, #0x36024
35f70:	ldr	x8, [x22, #8]
35f74:	mov	w9, #0x497c
35f78:	str	wzr, [x8, x9]
35f7c:	ldr	x0, [x22, #8]
35f80:	mov	w8, #0x496c
35f84:	ldrb	w8, [x0, x8]
35f88:	tbz	w8, #2, #0x35fc4
35f8c:	mov	w8, #0x4968
35f90:	ldrb	w8, [x0, x8]
35f94:	tbz	w8, #1, #0x35fc4
35f98:	adrp	x3, #0x8000
35f9c:	adrp	x5, #0xd000
35fa0:	adrp	x6, #0x8000
35fa4:	add	x3, x3, #0x7af
35fa8:	add	x5, x5, #0x44
35fac:	add	x6, x6, #0xfb4
35fb0:	mov	w2, #2
35fb4:	mov	w4, #2
35fb8:	mov	w7, #0x186
35fbc:	bl	#0x34da4
35fc0:	ldr	x0, [x22, #8]
35fc4:	ldr	x0, [x0, #0x10]
35fc8:	adrp	x2, #0xd000
35fcc:	adrp	x3, #0x8000
35fd0:	add	x2, x2, #0x44
35fd4:	ldr	x8, [x0]
35fd8:	add	x3, x3, #0xfb4
35fdc:	mov	w1, #2
35fe0:	mov	w4, #0x186
35fe4:	ldr	x8, [x8, #0x48]
35fe8:	blr	x8
35fec:	ldr	x8, [x22, #8]
35ff0:	mov	w1, #1
35ff4:	mov	w2, wzr
35ff8:	ldr	x0, [x8, #0x10]
35ffc:	ldr	x8, [x0]
36000:	ldr	x8, [x8, #0x38]
36004:	blr	x8
36008:	ldr	x8, [x22, #8]
3600c:	mov	w1, #2
36010:	mov	w2, wzr
36014:	ldr	x0, [x8, #0x10]
36018:	ldr	x8, [x0]
3601c:	ldr	x8, [x8, #0x38]
36020:	blr	x8
36024:	tst	w19, #0xffff
36028:	b.eq	#0x36178
3602c:	mov	w9, #0x49a3
36030:	ldrb	w11, [x20, x9]
36034:	mov	w8, #0x4bb8
36038:	mov	w10, #0x4bb0
3603c:	movk	w8, #2, lsl #16
36040:	movk	w10, #2, lsl #16
36044:	adrp	x22, #0xd000
36048:	adrp	x23, #0x8000
3604c:	mov	w27, #0x3e8
36050:	add	x22, x22, #0x44
36054:	add	x23, x23, #0xfb4
36058:	orr	w11, w11, #2
3605c:	add	x28, x20, x8
36060:	add	x24, x20, x10
36064:	strb	w11, [x20, x9]
36068:	ldp	x9, x10, [x28]
3606c:	ldr	x11, [x28, #0x10]
36070:	and	w8, w19, #0xffff
36074:	cmp	w8, #0x3e8
36078:	add	x10, x10, x9
3607c:	sub	x10, x10, x11
36080:	udiv	x11, x10, x9
36084:	msub	x10, x11, x9, x10
36088:	add	x10, x9, x10
3608c:	sub	x10, x10, #1
36090:	csel	w8, w19, w27, lo
36094:	udiv	x11, x10, x9
36098:	msub	x9, x11, x9, x10
3609c:	and	x26, x8, #0xffff
360a0:	cmp	x9, x26
360a4:	b.hi	#0x36150
360a8:	ldr	x25, [x20, #8]
360ac:	mov	w9, #0x497c
360b0:	ldr	x8, [x25, #8]
360b4:	str	wzr, [x8, x9]
360b8:	ldr	x0, [x25, #8]
360bc:	mov	w8, #0x496c
360c0:	ldrb	w8, [x0, x8]
360c4:	tbz	w8, #2, #0x360f8
360c8:	mov	w8, #0x4968
360cc:	ldrb	w8, [x0, x8]
360d0:	tbz	w8, #1, #0x360f8
