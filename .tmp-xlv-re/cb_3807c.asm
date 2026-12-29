3807c:	ldr	x8, [x0]
38080:	mov	w3, wzr
38084:	mov	w4, wzr
38088:	mov	w5, wzr
3808c:	ldr	x7, [x8, #0x20]
38090:	mov	w6, wzr
38094:	br	x7
38098:	ldr	x8, [x0, #-0x10]!
3809c:	mov	w3, wzr
380a0:	mov	w4, wzr
380a4:	mov	w5, wzr
380a8:	ldr	x7, [x8, #0x20]
380ac:	mov	w6, wzr
380b0:	br	x7
380b4:	stp	x26, x25, [sp, #-0x50]!
380b8:	stp	x24, x23, [sp, #0x10]
380bc:	stp	x22, x21, [sp, #0x20]
380c0:	stp	x20, x19, [sp, #0x30]
380c4:	stp	x29, x30, [sp, #0x40]
380c8:	add	x29, sp, #0x40
380cc:	ldr	x26, [x0, #0x118]
380d0:	mov	w8, #0x497c
380d4:	mov	w19, w6
380d8:	mov	w20, w5
380dc:	ldr	w8, [x26, x8]
380e0:	mov	w21, w4
380e4:	mov	w22, w3
380e8:	mov	w23, w2
380ec:	mov	x25, x0
380f0:	cmp	w8, #6
380f4:	mov	x24, x1
380f8:	b.ne	#0x381b4
380fc:	ldr	x8, [x26, #8]
38100:	mov	w9, #0x497c
38104:	str	wzr, [x8, x9]
38108:	ldr	x0, [x26, #8]
3810c:	mov	w8, #0x496c
38110:	ldrb	w8, [x0, x8]
38114:	tbz	w8, #2, #0x38150
38118:	mov	w8, #0x4968
3811c:	ldrb	w8, [x0, x8]
38120:	tbz	w8, #1, #0x38150
38124:	adrp	x3, #0x8000
38128:	adrp	x5, #0xd000
3812c:	adrp	x6, #0x8000
38130:	add	x3, x3, #0x7af
38134:	add	x5, x5, #0x44
38138:	add	x6, x6, #0xfb4
3813c:	mov	w2, #2
38140:	mov	w4, #2
38144:	mov	w7, #0x4a4
38148:	bl	#0x34da4
3814c:	ldr	x0, [x26, #8]
38150:	ldr	x0, [x0, #0x10]
38154:	adrp	x2, #0xd000
38158:	adrp	x3, #0x8000
3815c:	add	x2, x2, #0x44
38160:	ldr	x8, [x0]
38164:	add	x3, x3, #0xfb4
38168:	mov	w1, #2
3816c:	mov	w4, #0x4a4
38170:	ldr	x8, [x8, #0x48]
38174:	blr	x8
38178:	ldr	x8, [x26, #8]
3817c:	mov	w1, #1
38180:	mov	w2, wzr
38184:	ldr	x0, [x8, #0x10]
38188:	ldr	x8, [x0]
3818c:	ldr	x8, [x8, #0x38]
38190:	blr	x8
38194:	ldr	x8, [x26, #8]
38198:	mov	w1, #2
3819c:	mov	w2, wzr
381a0:	ldr	x0, [x8, #0x10]
381a4:	ldr	x8, [x0]
381a8:	ldr	x8, [x8, #0x38]
381ac:	blr	x8
381b0:	ldr	x26, [x25, #0x118]
381b4:	mov	w8, #0x497c
381b8:	mov	w9, #6
381bc:	str	w9, [x26, x8]
381c0:	ldr	x8, [x25, #0x118]
381c4:	mov	w9, #0x4990
381c8:	mov	x2, x24
381cc:	mov	w3, w23
381d0:	ldr	w1, [x8, x9]
381d4:	mov	w4, w22
381d8:	mov	w5, w21
381dc:	mov	w6, w20
381e0:	mov	w7, w19
381e4:	ldp	x29, x30, [sp, #0x40]
381e8:	ldp	x20, x19, [sp, #0x30]
381ec:	ldp	x22, x21, [sp, #0x20]
381f0:	ldp	x24, x23, [sp, #0x10]
381f4:	mov	w9, #0x4718
381f8:	add	x0, x8, x9
381fc:	ldp	x26, x25, [sp], #0x50
38200:	b	#0x3a4b4
38204:	sub	x0, x0, #0x10
38208:	b	#0x380b4
3820c:	stp	x24, x23, [sp, #-0x40]!
38210:	stp	x22, x21, [sp, #0x10]
38214:	stp	x20, x19, [sp, #0x20]
38218:	stp	x29, x30, [sp, #0x30]
3821c:	add	x29, sp, #0x30
38220:	adrp	x23, #0x9000
38224:	mov	x20, x1
38228:	mov	x21, x0
3822c:	add	x19, x0, #0x18
38230:	add	x23, x23, #0xbb2
38234:	b	#0x38248
38238:	mvn	w8, w24
3823c:	add	w8, w8, w20
38240:	add	w2, w22, w8
38244:	add	x20, x24, #1
38248:	and	x22, x2, #0xffff
3824c:	mov	w1, #0xa
38250:	mov	x0, x20
38254:	mov	x2, x22
38258:	bl	#0x45710
