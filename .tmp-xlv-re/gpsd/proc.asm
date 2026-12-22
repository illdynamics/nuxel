47ab04:	stp	x29, x30, [sp, #0x30]
47ab08:	add	x29, sp, #0x30
47ab0c:	mov	x19, x1
47ab10:	sxth	w22, w2
47ab14:	tbnz	w22, #0, #0x47ab58
47ab18:	sub	w9, w22, #2
47ab1c:	mov	w20, w2
47ab20:	mov	x21, x0
47ab24:	cmp	w9, #1
47ab28:	b.lt	#0x47abb0
47ab2c:	mov	w8, wzr
47ab30:	sub	w10, w22, #3
47ab34:	mov	x11, x19
47ab38:	ldrb	w12, [x11], #1
47ab3c:	subs	w9, w9, #1
47ab40:	add	w8, w8, w12
47ab44:	and	w8, w8, #0xffff
47ab48:	b.ne	#0x47ab38
47ab4c:	add	x9, x19, x10
47ab50:	add	x9, x9, #1
47ab54:	b	#0x47abb8
47ab58:	adrp	x8, #0x7aa000
47ab5c:	ldr	x8, [x8, #0x7a8]
47ab60:	ldrb	w8, [x8]
47ab64:	cbz	w8, #0x47ab98
47ab68:	mov	w0, #0x4b
47ab6c:	bl	#0x2fd15c
47ab70:	tbz	w0, #0, #0x47ab98
47ab74:	adrp	x8, #0x7aa000
47ab78:	ldr	x8, [x8, #0x7b0]
47ab7c:	ldrh	w3, [x19]
47ab80:	adrp	x2, #0x85000
47ab84:	add	x2, x2, #0x453
47ab88:	ldr	x0, [x8]
47ab8c:	mov	w1, #0x4b
47ab90:	mov	w4, w22
47ab94:	bl	#0x2fe5e4
47ab98:	adrp	x8, #0x7aa000
47ab9c:	ldr	x8, [x8, #0x7b0]
47aba0:	adrp	x1, #0xa4000
47aba4:	add	x1, x1, #0x701
47aba8:	mov	w2, #0x10c
47abac:	b	#0x47adcc
47abb0:	mov	w8, wzr
47abb4:	mov	x9, x19
47abb8:	adrp	x23, #0x7aa000
47abbc:	ldrh	w10, [x9]
47abc0:	ldr	x23, [x23, #0x7a8]
47abc4:	cmp	w8, w10
47abc8:	ldrb	w9, [x23]
47abcc:	b.ne	#0x47ad84
47abd0:	cbz	w9, #0x47ac10
47abd4:	mov	w0, #0x4f
47abd8:	bl	#0x2fd15c
47abdc:	tbz	w0, #0, #0x47ac10
47abe0:	adrp	x8, #0x7aa000
47abe4:	ldr	x8, [x8, #0x7b0]
47abe8:	ldrh	w0, [x19]
47abec:	ldr	x22, [x8]
47abf0:	bl	#0x47b180
47abf4:	ldrh	w4, [x19, #2]
47abf8:	adrp	x2, #0x92000
47abfc:	mov	x3, x0
47ac00:	add	x2, x2, #0x502
47ac04:	mov	w1, #0x4f
47ac08:	mov	x0, x22
47ac0c:	bl	#0x2fe5e4
47ac10:	ldrh	w8, [x19, #4]
47ac14:	adrp	x22, #0x760000
47ac18:	strb	w8, [x21, #0x28]
47ac1c:	ldr	w9, [x22, #0x568]
47ac20:	cmp	w9, #0x100
47ac24:	b.eq	#0x47ac48
47ac28:	and	w8, w8, #0xff
47ac2c:	add	w9, w9, #1
47ac30:	cmp	w8, w9, uxtb
47ac34:	b.eq	#0x47ac48
47ac38:	adrp	x8, #0x957000
47ac3c:	ldr	w9, [x8, #0xa08]
47ac40:	add	w9, w9, #1
47ac44:	str	w9, [x8, #0xa08]
47ac48:	ldrb	w8, [x23]
47ac4c:	ldrh	w24, [x19, #4]
47ac50:	cbz	w8, #0x47ac94
47ac54:	mov	w0, #0xe
47ac58:	bl	#0x2fd15c
47ac5c:	tbz	w0, #0, #0x47ac94
47ac60:	adrp	x8, #0x7aa000
47ac64:	ldr	x8, [x8, #0x7b0]
47ac68:	adrp	x9, #0x957000
47ac6c:	ldrb	w3, [x21, #0x28]
47ac70:	ldrb	w5, [x22, #0x568]
47ac74:	ldr	x0, [x8]
47ac78:	ldr	w4, [x9, #0xa08]
47ac7c:	ldrh	w7, [x19]
47ac80:	adrp	x2, #0x9b000
47ac84:	lsr	w6, w24, #8
47ac88:	add	x2, x2, #0x69f
47ac8c:	mov	w1, #0xe
47ac90:	bl	#0x2fe5e4
47ac94:	ldrb	w8, [x21, #0x28]
47ac98:	str	w8, [x22, #0x568]
47ac9c:	ldrb	w8, [x21, #0x1c]
47aca0:	cbz	w8, #0x47acc8
47aca4:	ldrb	w8, [x21, #0x24]
47aca8:	cmp	w8, w24, lsr #8
47acac:	b.hi	#0x47acc8
47acb0:	ldrb	w8, [x21, #0x1d]
47acb4:	cbnz	w8, #0x47acc8
47acb8:	ldr	w8, [x21, #0x660]
47acbc:	mov	w9, #1
47acc0:	strb	w9, [x21, #0x1d]
47acc4:	str	w8, [x21, #0x20]
47acc8:	ldrb	w8, [x21, #0x1d]
47accc:	cbz	w8, #0x47adf8
47acd0:	ldr	w8, [x21, #0x660]
47acd4:	ldr	w9, [x21, #0x20]
47acd8:	sub	w8, w8, w9
47acdc:	cmp	w8, #0x5dd
47ace0:	b.lo	#0x47adf8
