3f994:	str	x19, [sp, #-0x20]!
3f998:	stp	x29, x30, [sp, #0x10]
3f99c:	add	x29, sp, #0x10
3f9a0:	and	w8, w2, #0xffff
3f9a4:	mov	w3, w2
3f9a8:	cmp	w8, #0x401
3f9ac:	mov	x19, x0
3f9b0:	b.hs	#0x3f9d4
3f9b4:	mov	w8, #0x350d
3f9b8:	ldrb	w8, [x19, x8]
3f9bc:	cbz	w8, #0x3f9f8
3f9c0:	ldr	x0, [x19, #8]
3f9c4:	adrp	x1, #0xa000
3f9c8:	add	x1, x1, #0x242
3f9cc:	mov	w2, #0x161
3f9d0:	b	#0x3f9e4
3f9d4:	ldr	x0, [x19, #8]
3f9d8:	adrp	x1, #0xa000
3f9dc:	add	x1, x1, #0x242
3f9e0:	mov	w2, #0x160
3f9e4:	ldr	x8, [x0]
3f9e8:	ldr	x3, [x8, #0x38]
3f9ec:	ldp	x29, x30, [sp, #0x10]
3f9f0:	ldr	x19, [sp], #0x20
3f9f4:	br	x3
3f9f8:	mov	x2, x1
3f9fc:	mov	x0, x19
3fa00:	mov	w1, wzr
3fa04:	mov	w4, wzr
3fa08:	bl	#0x3f3d8
3fa0c:	ldr	w8, [x19, #0x3478]
3fa10:	add	w8, w8, #1
3fa14:	str	w8, [x19, #0x3478]
3fa18:	ldp	x29, x30, [sp, #0x10]
3fa1c:	ldr	x19, [sp], #0x20
3fa20:	ret	
3fa24:	stp	x28, x27, [sp, #-0x60]!
3fa28:	stp	x26, x25, [sp, #0x10]
3fa2c:	stp	x24, x23, [sp, #0x20]
3fa30:	stp	x22, x21, [sp, #0x30]
3fa34:	stp	x20, x19, [sp, #0x40]
3fa38:	stp	x29, x30, [sp, #0x50]
3fa3c:	add	x29, sp, #0x50
3fa40:	and	w25, w2, #0xffff
3fa44:	cmp	w25, #0x401
3fa48:	mov	x19, x0
3fa4c:	b.hs	#0x3fa98
3fa50:	mov	w8, #0x3460
3fa54:	mov	w9, #0x34f1
3fa58:	add	x26, x19, x8
3fa5c:	ldrb	w8, [x26, #0x90]
3fa60:	ldrb	w9, [x19, x9]
3fa64:	sub	w8, w8, w9
3fa68:	and	w8, w8, #0xff
3fa6c:	sub	w8, w8, #1
3fa70:	cmp	w8, #0x96
3fa74:	b.hs	#0x3faac
3fa78:	mov	w8, #0x350d
3fa7c:	ldrb	w8, [x19, x8]
3fa80:	cbz	w8, #0x3fae0
3fa84:	ldr	x0, [x19, #8]
3fa88:	adrp	x1, #0xa000
3fa8c:	add	x1, x1, #0x242
3fa90:	mov	w2, #0x226
3fa94:	b	#0x3fabc
3fa98:	ldr	x0, [x19, #8]
3fa9c:	adrp	x1, #0xa000
3faa0:	add	x1, x1, #0x242
3faa4:	mov	w2, #0x224
3faa8:	b	#0x3fabc
3faac:	ldr	x0, [x19, #8]
3fab0:	adrp	x1, #0xa000
3fab4:	add	x1, x1, #0x242
3fab8:	mov	w2, #0x225
3fabc:	ldr	x8, [x0]
3fac0:	ldr	x3, [x8, #0x38]
3fac4:	ldp	x29, x30, [sp, #0x50]
3fac8:	ldp	x20, x19, [sp, #0x40]
3facc:	ldp	x22, x21, [sp, #0x30]
3fad0:	ldp	x24, x23, [sp, #0x20]
3fad4:	ldp	x26, x25, [sp, #0x10]
3fad8:	ldp	x28, x27, [sp], #0x60
3fadc:	br	x3
3fae0:	ldrh	w8, [x26]
3fae4:	ldrh	w9, [x26, #2]
3fae8:	mov	w20, w5
3faec:	mov	x21, x4
3faf0:	mov	x22, x3
3faf4:	mov	w23, w2
3faf8:	mov	x24, x1
3fafc:	cmp	w9, w8
3fb00:	b.ls	#0x3fb18
3fb04:	mvn	w10, w8
3fb08:	add	w9, w9, w10
3fb0c:	cmp	w9, #0x50
3fb10:	b.lo	#0x3fb4c
3fb14:	b	#0x3fb84
3fb18:	mov	w10, #0x2800
3fb1c:	sub	w10, w10, w8
3fb20:	cmp	w10, #0x4f
3fb24:	b.hi	#0x3fb40
3fb28:	cmp	w9, #0x51
3fb2c:	b.lo	#0x3fb4c
3fb30:	cmp	w8, w9
3fb34:	b.ne	#0x3fb74
3fb38:	strh	wzr, [x26, #2]
3fb3c:	b	#0x3fb7c
3fb40:	cbnz	w9, #0x3fb84
3fb44:	cmp	w10, #0x50
3fb48:	b.ne	#0x3fb84
3fb4c:	ldr	x0, [x19, #8]
3fb50:	adrp	x1, #0xa000
3fb54:	add	x1, x1, #0x242
3fb58:	mov	w2, #0x22a
3fb5c:	ldr	x8, [x0]
3fb60:	ldr	x8, [x8, #0x38]
3fb64:	blr	x8
3fb68:	mov	x28, xzr
3fb6c:	mov	x27, xzr
3fb70:	b	#0x3fc00
3fb74:	mov	w9, #0x3464
3fb78:	strh	w8, [x19, x9]
3fb7c:	mov	w8, wzr
3fb80:	strh	wzr, [x26]
3fb84:	ldr	x10, [x19, #0x3458]
3fb88:	add	w11, w8, #0x50
3fb8c:	mov	w9, #0x2800
3fb90:	cmp	w9, w11, uxth
3fb94:	add	x8, x10, x8
3fb98:	strh	w11, [x26]
3fb9c:	b.ne	#0x3fbac
3fba0:	mov	w10, #0x3464
3fba4:	strh	w9, [x19, x10]
3fba8:	strh	wzr, [x26]
3fbac:	adrp	x9, #0xd000
3fbb0:	adrp	x10, #0xd000
3fbb4:	ldr	d0, [x9, #0xe90]
3fbb8:	ldr	d1, [x10, #0xe50]
3fbbc:	mov	w11, #0x2800
3fbc0:	add	x10, x8, #0x50
3fbc4:	str	d0, [x8]
3fbc8:	str	d1, [x8, #0x48]
3fbcc:	ldr	x9, [x19, #0x3458]
3fbd0:	add	x27, x8, #8
3fbd4:	add	x9, x9, x11
3fbd8:	cmp	x10, x9
3fbdc:	b.ls	#0x3fbfc
3fbe0:	ldr	x0, [x19, #8]
3fbe4:	adrp	x1, #0xa000
3fbe8:	add	x1, x1, #0x242
3fbec:	mov	w2, #0x5e7
3fbf0:	ldr	x8, [x0]
3fbf4:	ldr	x8, [x8, #0x38]
3fbf8:	blr	x8
3fbfc:	mov	x28, x27
3fc00:	strh	wzr, [x28]
3fc04:	strb	wzr, [x28, #2]
3fc08:	strb	wzr, [x28, #0x10]
3fc0c:	str	wzr, [x28, #0x14]
3fc10:	strh	wzr, [x28, #0x18]
3fc14:	str	xzr, [x28, #8]
3fc18:	str	xzr, [x28, #0x38]
3fc1c:	str	wzr, [x28, #0x30]
3fc20:	stp	xzr, xzr, [x28, #0x20]
3fc24:	ldrb	w8, [x26, #0x90]
3fc28:	strb	w8, [x27]
3fc2c:	ldrb	w8, [x26, #0x90]
3fc30:	add	w8, w8, #1
3fc34:	strb	w8, [x26, #0x90]
3fc38:	ldr	x0, [x19, #8]
3fc3c:	ldr	x8, [x0]
3fc40:	ldr	x8, [x8, #0x18]
3fc44:	blr	x8
3fc48:	str	w0, [x27, #0x14]
3fc4c:	mov	w8, #1
3fc50:	mov	x0, x19
3fc54:	mov	w1, w23
3fc58:	strb	w8, [x27, #2]
3fc5c:	bl	#0x3fd24
3fc60:	str	x0, [x28, #8]
3fc64:	cbnz	x0, #0x3fc88
3fc68:	ldr	x0, [x19, #8]
3fc6c:	adrp	x1, #0xa000
3fc70:	add	x1, x1, #0x242
3fc74:	mov	w2, #0x231
3fc78:	ldr	x8, [x0]
3fc7c:	ldr	x8, [x8, #0x38]
3fc80:	blr	x8
3fc84:	ldr	x0, [x28, #8]
3fc88:	and	x2, x23, #0xffff
3fc8c:	mov	x1, x24
3fc90:	bl	#0x45150
3fc94:	strh	w23, [x27, #0x18]
3fc98:	stp	x22, x21, [x28, #0x20]
3fc9c:	str	w20, [x28, #0x30]
3fca0:	str	xzr, [x28, #0x38]
3fca4:	ldr	w8, [x19, #0x3508]
3fca8:	ldr	x9, [x19, #0x34f8]
3fcac:	add	w8, w8, w25
3fcb0:	str	w8, [x19, #0x3508]
3fcb4:	cbz	x9, #0x3fccc
3fcb8:	ldr	x9, [x19, #0x3500]
3fcbc:	mov	w8, #0x3500
3fcc0:	add	x8, x19, x8
3fcc4:	str	x28, [x9, #0x38]
3fcc8:	b	#0x3fcd8
3fccc:	mov	w8, #0x3500
3fcd0:	str	x27, [x19, #0x34f8]
3fcd4:	add	x8, x19, x8
3fcd8:	str	x27, [x8]
3fcdc:	ldr	x2, [x28, #8]
3fce0:	ldrb	w4, [x27]
3fce4:	ldrh	w3, [x27, #0x18]
3fce8:	mov	w1, #2
3fcec:	mov	x0, x19
3fcf0:	bl	#0x3f3d8
3fcf4:	strb	w0, [x27, #1]
3fcf8:	ldr	w8, [x19, #0x3484]
3fcfc:	mov	x0, x19
3fd00:	add	w8, w8, #1
3fd04:	str	w8, [x19, #0x3484]
3fd08:	ldp	x29, x30, [sp, #0x50]
3fd0c:	ldp	x20, x19, [sp, #0x40]
3fd10:	ldp	x22, x21, [sp, #0x30]
3fd14:	ldp	x24, x23, [sp, #0x20]
3fd18:	ldp	x26, x25, [sp, #0x10]
3fd1c:	ldp	x28, x27, [sp], #0x60
3fd20:	b	#0x3f1f8
3fd24:	str	x21, [sp, #-0x30]!
3fd28:	stp	x20, x19, [sp, #0x10]
3fd2c:	stp	x29, x30, [sp, #0x20]
3fd30:	add	x29, sp, #0x20
3fd34:	mov	w8, #0x3460
3fd38:	ubfx	w9, w1, #0xb, #5
3fd3c:	mov	w20, w1
3fd40:	mov	x19, x0
3fd44:	cmp	w9, #5
3fd48:	add	x21, x0, x8
3fd4c:	b.lo	#0x3fd6c
3fd50:	ldr	x0, [x19, #8]
