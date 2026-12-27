3dfc4:	str	x23, [sp, #-0x40]!
3dfc8:	stp	x22, x21, [sp, #0x10]
3dfcc:	stp	x20, x19, [sp, #0x20]
3dfd0:	stp	x29, x30, [sp, #0x30]
3dfd4:	add	x29, sp, #0x30
3dfd8:	and	w8, w1, #0xffff
3dfdc:	mov	x20, x2
3dfe0:	cmp	w8, #0x26
3dfe4:	mov	x19, x0
3dfe8:	b.eq	#0x3e038
3dfec:	cmp	w8, #0x25
3dff0:	b.ne	#0x3e0b0
3dff4:	ldr	x8, [x20]
3dff8:	mov	x0, x20
3dffc:	ldr	x8, [x8, #0x58]
3e000:	blr	x8
3e004:	ldr	x8, [x20]
3e008:	mov	w21, w0
3e00c:	and	w1, w0, #0xffff
3e010:	mov	x0, x20
3e014:	ldr	x8, [x8, #0x78]
3e018:	blr	x8
3e01c:	ldr	x8, [x19, #0x10]!
3e020:	mov	x2, x0
3e024:	mov	w1, w21
3e028:	ldr	x8, [x8, #0x10]
3e02c:	mov	x0, x19
3e030:	blr	x8
3e034:	b	#0x3e0a8
3e038:	ldr	x8, [x20]
3e03c:	mov	x0, x20
3e040:	ldr	x8, [x8, #0x68]
3e044:	blr	x8
3e048:	ldr	x8, [x20]
3e04c:	mov	w21, w0
3e050:	mov	x0, x20
3e054:	ldr	x8, [x8, #0x58]
3e058:	blr	x8
3e05c:	ldr	x8, [x20]
3e060:	mov	w22, w0
3e064:	mov	x0, x20
3e068:	ldr	x8, [x8, #0x48]
3e06c:	blr	x8
3e070:	ldr	x8, [x20]
3e074:	mov	w23, w0
3e078:	and	w1, w22, #0xffff
3e07c:	mov	x0, x20
3e080:	ldr	x8, [x8, #0x78]
3e084:	blr	x8
3e088:	ldr	x8, [x19, #0x10]!
3e08c:	mov	x4, x0
3e090:	mov	w1, w21
3e094:	mov	w2, w22
3e098:	ldr	x8, [x8, #0x18]
3e09c:	mov	x0, x19
3e0a0:	mov	w3, w23
3e0a4:	blr	x8
3e0a8:	mov	w0, #1
3e0ac:	b	#0x3e0b4
3e0b0:	mov	w0, wzr
3e0b4:	ldp	x29, x30, [sp, #0x30]
3e0b8:	ldp	x20, x19, [sp, #0x20]
3e0bc:	ldp	x22, x21, [sp, #0x10]
3e0c0:	ldr	x23, [sp], #0x40
3e0c4:	ret	
