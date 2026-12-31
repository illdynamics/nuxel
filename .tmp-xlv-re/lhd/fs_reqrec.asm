3ad68:	sub	sp, sp, #0x70
3ad6c:	stp	x22, x21, [sp, #0x40]
3ad70:	stp	x20, x19, [sp, #0x50]
3ad74:	stp	x29, x30, [sp, #0x60]
3ad78:	add	x29, sp, #0x60
3ad7c:	mrs	x21, tpidr_el0
3ad80:	ldr	x8, [x21, #0x28]
3ad84:	stur	x8, [x29, #-0x28]
3ad88:	ldr	w8, [x0, #0x64]
3ad8c:	cmp	w8, #1
3ad90:	b.lt	#0x3ae1c
3ad94:	ldr	w9, [x0, #0x68]
3ad98:	mov	x19, x0
3ad9c:	sub	w9, w9, w8
3ada0:	cmp	w9, #0x9ff
3ada4:	b.hi	#0x3ae1c
3ada8:	mov	w22, #0x100
3adac:	ldr	x1, [x19, #0x18]
3adb0:	cmp	w8, #0x100
3adb4:	add	x0, sp, #0x10
3adb8:	csel	w20, w8, w22, lt
3adbc:	bl	#0x3ecb4
3adc0:	mov	x0, sp
3adc4:	add	x1, sp, #0x10
3adc8:	bl	#0x3dec0
3adcc:	ldr	w1, [x19, #0x60]
3add0:	mov	x0, sp
3add4:	mov	w3, #4
3add8:	mov	w2, w20
3addc:	bl	#0x3df3c
3ade0:	add	x0, sp, #0x10
3ade4:	bl	#0x3ec4c
3ade8:	ldp	w8, w9, [x19, #0x60]
3adec:	add	x0, sp, #0x10
3adf0:	add	w8, w8, w20
3adf4:	sub	w9, w9, w20
3adf8:	stp	w8, w9, [x19, #0x60]
3adfc:	bl	#0x18050
3ae00:	ldr	w8, [x19, #0x64]
3ae04:	cmp	w8, #1
3ae08:	b.lt	#0x3ae1c
3ae0c:	ldr	w9, [x19, #0x68]
3ae10:	sub	w9, w9, w8
3ae14:	cmp	w9, #0xa00
3ae18:	b.lo	#0x3adac
3ae1c:	ldr	x8, [x21, #0x28]
3ae20:	ldur	x9, [x29, #-0x28]
3ae24:	cmp	x8, x9
3ae28:	b.ne	#0x3ae40
3ae2c:	ldp	x29, x30, [sp, #0x60]
3ae30:	ldp	x20, x19, [sp, #0x50]
3ae34:	ldp	x22, x21, [sp, #0x40]
3ae38:	add	sp, sp, #0x70
3ae3c:	ret	
3ae40:	bl	#0x44e80
