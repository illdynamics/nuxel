3ed54:	str	x19, [sp, #-0x20]!
3ed58:	stp	x29, x30, [sp, #0x10]
3ed5c:	add	x29, sp, #0x10
3ed60:	adrp	x8, #0x49000
3ed64:	ldr	x8, [x8, #0x570]
3ed68:	mov	w9, #1
3ed6c:	mov	x19, x0
3ed70:	stp	x2, x3, [x0, #0x10]
3ed74:	add	x8, x8, #0x10
3ed78:	str	w4, [x0, #0x20]
3ed7c:	stp	x8, x1, [x0]
3ed80:	strb	w9, [x0, #0x24]
3ed84:	mov	x0, x1
3ed88:	bl	#0x3e408
3ed8c:	adrp	x8, #0x49000
3ed90:	ldr	x8, [x8, #0x580]
3ed94:	add	x8, x8, #0x10
3ed98:	str	x8, [x19]
3ed9c:	ldp	x29, x30, [sp, #0x10]
3eda0:	ldr	x19, [sp], #0x20
3eda4:	ret	
3eda8:	movi	v0.2d, #0000000000000000
3edac:	stur	q0, [x0, #0x1c]
3edb0:	stp	q0, q0, [x0]
3edb4:	ret	
3edb8:	str	x23, [sp, #-0x40]!
3edbc:	stp	x22, x21, [sp, #0x10]
3edc0:	stp	x20, x19, [sp, #0x20]
3edc4:	stp	x29, x30, [sp, #0x30]
3edc8:	add	x29, sp, #0x30
3edcc:	adrp	x8, #0x49000
3edd0:	ldr	x8, [x8, #0x588]
3edd4:	mov	w21, #0xff
3edd8:	mov	w23, #0xff00
3eddc:	mov	x19, x0
3ede0:	add	x8, x8, #0x10
3ede4:	str	wzr, [x0, #0x10]
3ede8:	str	wzr, [x0, #0x424]
3edec:	str	wzr, [x0, #0x42c]
3edf0:	strb	wzr, [x0, #0x432]
3edf4:	strh	wzr, [x0, #0x434]
3edf8:	strb	wzr, [x0, #0xc56]
3edfc:	strb	w21, [x0, #0x428]
3ee00:	strh	w23, [x0, #0x430]
3ee04:	stp	x8, x1, [x0]
3ee08:	add	x0, x0, #0xc57
3ee0c:	mov	x20, x2
3ee10:	and	w22, w3, #1
3ee14:	bl	#0x40f90
3ee18:	add	x8, x19, #0xc58
3ee1c:	str	x8, [x19, #0x3458]
3ee20:	mov	w8, #0x3464
3ee24:	str	wzr, [x19, #0x3460]
3ee28:	movi	v0.2d, #0000000000000000
3ee2c:	strh	wzr, [x19, x8]
3ee30:	mov	w8, #0x3484
3ee34:	str	q0, [x19, x8]
3ee38:	mov	w8, #0x3478
3ee3c:	str	q0, [x19, x8]
3ee40:	mov	w8, #0x3468
3ee44:	str	q0, [x19, x8]
3ee48:	mov	w8, #0x34c8
3ee4c:	str	q0, [x19, x8]
3ee50:	mov	w8, #0x34bc
3ee54:	str	q0, [x19, x8]
3ee58:	mov	w8, #0x34ac
3ee5c:	str	q0, [x19, x8]
3ee60:	mov	w8, #0x34f8
3ee64:	str	xzr, [x19, #0x3510]
3ee68:	str	q0, [x19, x8]
3ee6c:	mov	w8, #0x3506
3ee70:	str	xzr, [x19, x8]
3ee74:	mov	w8, #0x3520
3ee78:	mov	w9, #0x3521
3ee7c:	str	x20, [x19, #0x3518]
3ee80:	strb	wzr, [x19, x8]
3ee84:	mov	w8, #0x34f1
3ee88:	strb	w22, [x19, x9]
3ee8c:	mov	w9, #0x34f0
3ee90:	mov	w10, #0x350c
3ee94:	str	wzr, [x19, #0x10]
3ee98:	str	wzr, [x19, #0x424]
3ee9c:	str	wzr, [x19, #0x42c]
3eea0:	strb	w21, [x19, #0x428]
3eea4:	strh	w23, [x19, #0x430]
3eea8:	strb	wzr, [x19, #0x432]
3eeac:	strh	wzr, [x19, #0x434]
3eeb0:	strb	wzr, [x19, #0xc56]
3eeb4:	strb	w21, [x19, x8]
3eeb8:	strb	wzr, [x19, x9]
3eebc:	strb	wzr, [x19, x10]
3eec0:	ldp	x29, x30, [sp, #0x30]
3eec4:	ldp	x20, x19, [sp, #0x20]
3eec8:	ldp	x22, x21, [sp, #0x10]
3eecc:	ldr	x23, [sp], #0x40
3eed0:	ret	
3eed4:	stp	x20, x19, [sp, #-0x20]!
3eed8:	stp	x29, x30, [sp, #0x10]
3eedc:	add	x29, sp, #0x10
3eee0:	adrp	x8, #0x49000
3eee4:	ldr	x1, [x0, #0x34f8]
3eee8:	ldr	x8, [x8, #0x588]
3eeec:	mov	x19, x0
3eef0:	add	x8, x8, #0x10
3eef4:	str	x8, [x0]
3eef8:	cbz	x1, #0x3ef34
3eefc:	ldr	x8, [x1, #0x38]
3ef00:	ldr	w9, [x19, #0x3508]
3ef04:	mov	x0, x19
3ef08:	str	x8, [x19, #0x34f8]
3ef0c:	ldrh	w8, [x1, #0x18]
3ef10:	sub	w8, w9, w8
3ef14:	str	w8, [x19, #0x3508]
3ef18:	ldr	x20, [x1, #8]
3ef1c:	bl	#0x3ef6c
3ef20:	mov	x0, x19
3ef24:	mov	x1, x20
3ef28:	bl	#0x3ef6c
3ef2c:	ldr	x1, [x19, #0x34f8]
3ef30:	cbnz	x1, #0x3eefc
3ef34:	ldr	w8, [x19, #0x3508]
3ef38:	cbz	w8, #0x3ef60
3ef3c:	ldr	x0, [x19, #8]
3ef40:	ldp	x29, x30, [sp, #0x10]
3ef44:	adrp	x1, #0xa000
3ef48:	add	x1, x1, #0x242
3ef4c:	ldr	x8, [x0]
3ef50:	mov	w2, #0x127
3ef54:	ldr	x3, [x8, #0x38]
3ef58:	ldp	x20, x19, [sp], #0x20
3ef5c:	br	x3
3ef60:	ldp	x29, x30, [sp, #0x10]
3ef64:	ldp	x20, x19, [sp], #0x20
3ef68:	ret	
3ef6c:	str	x23, [sp, #-0x40]!
3ef70:	stp	x22, x21, [sp, #0x10]
3ef74:	stp	x20, x19, [sp, #0x20]
3ef78:	stp	x29, x30, [sp, #0x30]
3ef7c:	add	x29, sp, #0x30
3ef80:	mov	w8, #0x3462
3ef84:	mov	x20, x1
3ef88:	mov	x19, x0
3ef8c:	add	x21, x0, x8
3ef90:	cbz	x1, #0x3f0cc
3ef94:	tst	x20, #3
3ef98:	b.eq	#0x3efb8
3ef9c:	ldr	x0, [x19, #8]
3efa0:	adrp	x1, #0xa000
3efa4:	add	x1, x1, #0x242
3efa8:	mov	w2, #0x5ef
3efac:	ldr	x8, [x0]
3efb0:	ldr	x8, [x8, #0x38]
3efb4:	blr	x8
3efb8:	ldr	x8, [x19, #0x3458]
3efbc:	ldrh	w9, [x21]
3efc0:	sub	x10, x20, #8
3efc4:	add	x8, x8, x9
3efc8:	cmp	x10, x8
3efcc:	b.eq	#0x3efec
3efd0:	ldr	x0, [x19, #8]
3efd4:	adrp	x1, #0xa000
3efd8:	add	x1, x1, #0x242
3efdc:	mov	w2, #0x5f8
3efe0:	ldr	x8, [x0]
3efe4:	ldr	x8, [x8, #0x38]
3efe8:	blr	x8
3efec:	ldurh	w22, [x20, #-8]
3eff0:	ldurh	w23, [x20, #-6]
3eff4:	add	x8, x22, x20
3eff8:	ldrh	w9, [x8]
3effc:	ldrh	w20, [x8, #2]
3f000:	cmp	w22, w9
3f004:	b.eq	#0x3f024
3f008:	ldr	x0, [x19, #8]
3f00c:	adrp	x1, #0xa000
3f010:	add	x1, x1, #0x242
3f014:	mov	w2, #0x609
3f018:	ldr	x8, [x0]
3f01c:	ldr	x8, [x8, #0x38]
3f020:	blr	x8
