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
47ace4:	ldrh	w8, [x19]
47ace8:	cmp	w8, #0xd
47acec:	b.ls	#0x47ade4
47acf0:	mov	w9, #-0x8100
47acf4:	add	w9, w8, w9
47acf8:	cmp	w9, #4
47acfc:	b.hi	#0x47ad08
47ad00:	cmp	w9, #2
47ad04:	b.ne	#0x47adf8
47ad08:	mov	w9, #-0x81a0
47ad0c:	add	w8, w8, w9
47ad10:	cmp	w8, #0x30
47ad14:	b.hi	#0x47ad30
47ad18:	mov	w9, #1
47ad1c:	lsl	x8, x9, x8
47ad20:	mov	x9, #3
47ad24:	movk	x9, #1, lsl #48
47ad28:	tst	x8, x9
47ad2c:	b.ne	#0x47adf8
47ad30:	ldrb	w8, [x23]
47ad34:	cbz	w8, #0x47ad64
47ad38:	mov	w0, #0xe
47ad3c:	bl	#0x2fd15c
47ad40:	tbz	w0, #0, #0x47ad64
47ad44:	adrp	x8, #0x7aa000
47ad48:	ldr	x8, [x8, #0x7b0]
47ad4c:	ldrh	w3, [x19]
47ad50:	adrp	x2, #0xd1000
47ad54:	add	x2, x2, #0x162
47ad58:	ldr	x0, [x8]
47ad5c:	mov	w1, #0xe
47ad60:	bl	#0x2fe5e4
47ad64:	adrp	x8, #0x7aa000
47ad68:	ldr	x8, [x8, #0x7b0]
47ad6c:	adrp	x1, #0xa4000
47ad70:	add	x1, x1, #0x701
47ad74:	mov	w2, #0x14b
47ad78:	ldr	x0, [x8]
47ad7c:	bl	#0x2fd008
47ad80:	b	#0x47adf8
47ad84:	cbz	w9, #0x47adb8
47ad88:	mov	w0, #0x4b
47ad8c:	bl	#0x2fd15c
47ad90:	tbz	w0, #0, #0x47adb8
47ad94:	adrp	x8, #0x7aa000
47ad98:	ldr	x8, [x8, #0x7b0]
47ad9c:	ldrh	w3, [x19]
47ada0:	adrp	x2, #0xa4000
47ada4:	add	x2, x2, #0x7c5
47ada8:	ldr	x0, [x8]
47adac:	mov	w1, #0x4b
47adb0:	mov	w4, w22
47adb4:	bl	#0x2fe5e4
47adb8:	adrp	x8, #0x7aa000
47adbc:	ldr	x8, [x8, #0x7b0]
47adc0:	adrp	x1, #0xa4000
47adc4:	add	x1, x1, #0x701
47adc8:	mov	w2, #0x113
47adcc:	ldr	x0, [x8]
47add0:	ldp	x29, x30, [sp, #0x30]
47add4:	ldp	x20, x19, [sp, #0x20]
47add8:	ldp	x22, x21, [sp, #0x10]
47addc:	ldp	x24, x23, [sp], #0x40
47ade0:	b	#0x2fd008
47ade4:	mov	w9, #1
47ade8:	lsl	w9, w9, w8
47adec:	mov	w10, #0x2007
47adf0:	tst	w9, w10
47adf4:	b.eq	#0x47acf0
47adf8:	ldrh	w8, [x19]
47adfc:	mov	w9, #0x8003
47ae00:	cmp	w8, w9
47ae04:	b.gt	#0x47ae48
47ae08:	cmp	w8, #0x16
47ae0c:	b.hi	#0x47af18
47ae10:	adrp	x9, #0x154000
47ae14:	add	x9, x9, #0xbbc
47ae18:	adr	x10, #0x47ae28
47ae1c:	ldrb	w11, [x9, x8]
47ae20:	add	x10, x10, x11, lsl #2
47ae24:	br	x10
47ae28:	mov	x0, x21
47ae2c:	mov	x1, x19
47ae30:	mov	w2, w20
47ae34:	ldp	x29, x30, [sp, #0x30]
47ae38:	ldp	x20, x19, [sp, #0x20]
47ae3c:	ldp	x22, x21, [sp, #0x10]
47ae40:	ldp	x24, x23, [sp], #0x40
47ae44:	b	#0x47eca4
47ae48:	mov	w9, #0x819f
47ae4c:	cmp	w8, w9
47ae50:	b.gt	#0x47ae9c
47ae54:	mov	w9, #-0x8100
47ae58:	add	w9, w8, w9
47ae5c:	cmp	w9, #4
47ae60:	b.hi	#0x47af3c
47ae64:	adrp	x8, #0x154000
47ae68:	add	x8, x8, #0xbd3
47ae6c:	adr	x10, #0x47ae7c
47ae70:	ldrb	w11, [x8, x9]
47ae74:	add	x10, x10, x11, lsl #2
47ae78:	br	x10
47ae7c:	mov	x0, x21
47ae80:	mov	x1, x19
47ae84:	mov	w2, w20
47ae88:	ldp	x29, x30, [sp, #0x30]
47ae8c:	ldp	x20, x19, [sp, #0x20]
47ae90:	ldp	x22, x21, [sp, #0x10]
47ae94:	ldp	x24, x23, [sp], #0x40
47ae98:	b	#0x48025c
47ae9c:	mov	w9, #0x81a1
47aea0:	cmp	w8, w9
47aea4:	b.gt	#0x47aee0
47aea8:	mov	w9, #0x81a0
47aeac:	cmp	w8, w9
47aeb0:	b.eq	#0x47afe8
47aeb4:	mov	w9, #0x81a1
47aeb8:	cmp	w8, w9
47aebc:	b.ne	#0x47b008
47aec0:	mov	x0, x21
47aec4:	mov	x1, x19
47aec8:	mov	w2, w20
47aecc:	ldp	x29, x30, [sp, #0x30]
47aed0:	ldp	x20, x19, [sp, #0x20]
47aed4:	ldp	x22, x21, [sp, #0x10]
47aed8:	ldp	x24, x23, [sp], #0x40
47aedc:	b	#0x4805ec
47aee0:	mov	w9, #0x81a2
47aee4:	cmp	w8, w9
47aee8:	b.eq	#0x47af28
47aeec:	mov	w9, #0x81d0
47aef0:	cmp	w8, w9
47aef4:	b.ne	#0x47b008
47aef8:	mov	x0, x21
47aefc:	mov	x1, x19
