489014:	sub	sp, sp, #0x70
489018:	str	x25, [sp, #0x20]
48901c:	stp	x24, x23, [sp, #0x30]
489020:	stp	x22, x21, [sp, #0x40]
489024:	stp	x20, x19, [sp, #0x50]
489028:	stp	x29, x30, [sp, #0x60]
48902c:	add	x29, sp, #0x60
489030:	mrs	x22, tpidr_el0
489034:	ldr	x8, [x22, #0x28]
489038:	mov	x19, x0
48903c:	str	x8, [sp, #0x18]
489040:	ldrb	w8, [x0, #0x2e2]
489044:	cbz	w8, #0x489058
489048:	ldrb	w8, [x19, #0x2e0]
48904c:	ldrb	w9, [x19, #0x2e1]
489050:	cmp	w8, w9
489054:	b.ne	#0x489078
489058:	adrp	x8, #0x7aa000
48905c:	ldr	x8, [x8, #0x7b0]
489060:	adrp	x1, #0xb6000
489064:	add	x1, x1, #0x7b4
489068:	mov	w2, #0x12c5
48906c:	ldr	x0, [x8]
489070:	bl	#0x2fd008
489074:	ldrb	w8, [x19, #0x2e0]
489078:	sub	w9, w8, #5
48907c:	and	w9, w9, #0xff
489080:	cmp	w9, #0xf6
489084:	b.hi	#0x489098
489088:	cmp	w8, #0xe0
48908c:	b.eq	#0x489098
489090:	cmp	w8, #0x21
489094:	b.ne	#0x4890b4
489098:	adrp	x8, #0x7aa000
48909c:	ldr	x8, [x8, #0x7b0]
4890a0:	adrp	x1, #0xb6000
4890a4:	add	x1, x1, #0x7b4
4890a8:	mov	w2, #0x12c6
4890ac:	ldr	x0, [x8]
4890b0:	bl	#0x2fd008
4890b4:	ldrb	w8, [x19, #0x2e1]
4890b8:	sub	w9, w8, #5
4890bc:	and	w9, w9, #0xff
4890c0:	cmp	w9, #0xf6
4890c4:	b.hi	#0x4890d8
4890c8:	cmp	w8, #0xe0
4890cc:	b.eq	#0x4890d8
4890d0:	cmp	w8, #0x21
4890d4:	b.ne	#0x4890f8
4890d8:	adrp	x8, #0x7aa000
4890dc:	ldr	x8, [x8, #0x7b0]
4890e0:	adrp	x1, #0xb6000
4890e4:	add	x1, x1, #0x7b4
4890e8:	mov	w2, #0x12c7
4890ec:	ldr	x0, [x8]
4890f0:	bl	#0x2fd008
4890f4:	ldrb	w8, [x19, #0x2e1]
4890f8:	ldrb	w9, [x19, #0x2e0]
4890fc:	mov	w10, wzr
489100:	mov	w23, wzr
489104:	mov	w24, w8
489108:	mov	w25, w9
48910c:	cmp	w9, w25, uxtb
489110:	b.ne	#0x489124
489114:	add	w11, w23, #1
489118:	sub	w25, w25, #1
48911c:	bfxil	w23, w11, #0, #4
489120:	b	#0x489178
489124:	and	w11, w23, #0xff
489128:	cmp	w11, #0xe0
48912c:	b.eq	#0x489114
489130:	cmp	w8, w23, uxtb
489134:	b.eq	#0x489114
489138:	cmp	w9, w23, uxtb
48913c:	b.eq	#0x489114
489140:	cmp	w8, w25, uxtb
489144:	b.eq	#0x489114
489148:	and	w11, w25, #0xff
48914c:	cmp	w11, #0xe0
489150:	b.eq	#0x489114
