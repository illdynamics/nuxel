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
489154:	and	w11, w24, #0xff
489158:	cmp	w11, #0xe0
48915c:	b.eq	#0x489170
489160:	cmp	w9, w24, uxtb
489164:	b.eq	#0x489170
489168:	cmp	w8, w24, uxtb
48916c:	b.ne	#0x489184
489170:	sub	w24, w24, #1
489174:	add	w23, w23, #0x10
489178:	add	w10, w10, #1
48917c:	cmp	w10, #0x14
489180:	b.lo	#0x48910c
489184:	and	w20, w25, #0xff
489188:	and	w10, w23, #0xf
48918c:	add	w10, w10, w20
489190:	cmp	w10, w9
489194:	and	w21, w23, #0xff
489198:	b.ne	#0x4891ac
48919c:	lsr	w9, w21, #4
4891a0:	add	w9, w9, w24, uxtb
4891a4:	cmp	w9, w8
4891a8:	b.eq	#0x4891c8
4891ac:	adrp	x8, #0x7aa000
4891b0:	ldr	x8, [x8, #0x7b0]
4891b4:	adrp	x1, #0xb6000
4891b8:	add	x1, x1, #0x7b4
4891bc:	mov	w2, #0x12e2
4891c0:	ldr	x0, [x8]
4891c4:	bl	#0x2fd008
4891c8:	adrp	x8, #0x7aa000
4891cc:	ldr	x8, [x8, #0x7a8]
4891d0:	ldrb	w8, [x8]
4891d4:	cbz	w8, #0x489210
4891d8:	mov	w0, #0x4f
4891dc:	bl	#0x2fd15c
4891e0:	tbz	w0, #0, #0x489210
4891e4:	adrp	x8, #0x7aa000
4891e8:	ldr	x8, [x8, #0x7b0]
4891ec:	adrp	x2, #0x85000
4891f0:	and	w6, w24, #0xff
4891f4:	add	x2, x2, #0x5c1
4891f8:	ldr	x0, [x8]
4891fc:	mov	w1, #0x4f
489200:	mov	w3, #2
489204:	mov	w4, w21
489208:	mov	w5, w20
48920c:	bl	#0x2fe5e4
489210:	ldr	x8, [x19, #0x98]
489214:	strb	wzr, [x19, #0x2e2]
489218:	ldr	w8, [x8, #8]
48921c:	sub	w9, w8, #2
489220:	cmp	w9, #2
489224:	b.hs	#0x48925c
489228:	mov	w8, #0xff
48922c:	movk	w8, #0xffd, lsl #16
489230:	mov	w9, #2
489234:	mov	w10, #0xfc
489238:	add	x1, sp, #0xc
48923c:	mov	w2, #9
489240:	strb	w23, [sp, #0x11]
489244:	strb	w25, [sp, #0x12]
489248:	strb	w24, [sp, #0x13]
48924c:	str	w8, [sp, #0xc]
489250:	strb	w9, [sp, #0x10]
489254:	strb	w10, [sp, #0x14]
489258:	b	#0x489294
48925c:	cmp	w8, #1
489260:	b.ne	#0x4892ac
489264:	mov	w8, #0xfe
489268:	movk	w8, #0x21fd, lsl #16
48926c:	mov	w9, #0x200
489270:	mov	w10, #0xfc
489274:	strb	w23, [sp, #0x12]
489278:	strb	w25, [sp, #0x13]
48927c:	strb	w24, [sp, #0x14]
489280:	str	w8, [sp, #0xc]
489284:	strh	w9, [sp, #0x10]
489288:	strb	w10, [sp, #0x15]
48928c:	add	x1, sp, #0xc
