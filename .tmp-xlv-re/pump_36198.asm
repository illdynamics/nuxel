36198:	stp	x28, x27, [sp, #-0x60]!
3619c:	stp	x26, x25, [sp, #0x10]
361a0:	stp	x24, x23, [sp, #0x20]
361a4:	stp	x22, x21, [sp, #0x30]
361a8:	stp	x20, x19, [sp, #0x40]
361ac:	stp	x29, x30, [sp, #0x50]
361b0:	add	x29, sp, #0x50
361b4:	sub	sp, sp, #0x440
361b8:	mrs	x13, tpidr_el0
361bc:	adrp	x21, #0x49000
361c0:	ldr	x21, [x21, #0x4c8]
361c4:	str	x13, [sp, #8]
361c8:	ldr	x13, [x13, #0x28]
361cc:	mov	w9, #0x4bb0
361d0:	mov	w10, #0x4bb8
361d4:	mov	w11, #0x4bc0
361d8:	mov	w12, #0x4bc8
361dc:	mov	w8, #0x497c
361e0:	movk	w9, #2, lsl #16
361e4:	movk	w10, #2, lsl #16
361e8:	movk	w11, #2, lsl #16
361ec:	movk	w12, #2, lsl #16
361f0:	mov	x19, x0
361f4:	add	x20, x0, #0x30
361f8:	add	x23, x0, x8
361fc:	add	x22, x0, x9
36200:	add	x26, x0, x10
36204:	add	x28, x0, x11
36208:	add	x27, x0, x12
3620c:	stur	x13, [x29, #-0x60]
36210:	b	#0x36264
36214:	add	x0, sp, #0x20
36218:	mov	x1, x20
3621c:	mov	x2, x21
36220:	mov	x3, x19
36224:	mov	w4, wzr
36228:	bl	#0x3ed54
3622c:	add	x0, sp, #0x10
36230:	add	x1, sp, #0x20
36234:	bl	#0x3dad0
36238:	add	x0, sp, #0x10
3623c:	add	x2, sp, #0x48
36240:	mov	w1, w24
36244:	bl	#0x3dbd4
36248:	add	x0, sp, #0x20
3624c:	bl	#0x3ec4c
36250:	mov	x0, x22
36254:	mov	x1, x24
36258:	bl	#0x28e7c
3625c:	add	x0, sp, #0x20
36260:	bl	#0x18050
36264:	ldr	x8, [x26]
36268:	ldr	x9, [x28]
3626c:	ldr	x10, [x27]
36270:	add	x9, x9, x8
36274:	sub	x9, x9, x10
36278:	udiv	x10, x9, x8
3627c:	msub	x9, x10, x8, x9
36280:	add	x9, x8, x9
36284:	sub	x9, x9, #1
36288:	udiv	x10, x9, x8
3628c:	msub	x9, x10, x8, x9
36290:	add	x9, x9, #1
36294:	cmp	x8, x9
36298:	b.eq	#0x36340
3629c:	ldr	w8, [x23]
362a0:	cmp	w8, #5
362a4:	b.ne	#0x36340
362a8:	mov	x0, x20
362ac:	bl	#0x3e3f8
362b0:	and	w25, w0, #0xffff
362b4:	cmp	w25, #0xdee
362b8:	b.lo	#0x36340
362bc:	add	x1, sp, #0x48
362c0:	mov	w2, #0x3e8
362c4:	mov	x0, x22
362c8:	bl	#0x28db8
362cc:	ldr	x8, [x19, #8]
362d0:	mov	w9, #0x496c
362d4:	mov	x24, x0
362d8:	ldrb	w9, [x8, x9]
362dc:	tbz	w9, #1, #0x36214
362e0:	mov	w9, #0x4968
362e4:	ldrb	w9, [x8, x9]
362e8:	tbz	w9, #1, #0x36214
362ec:	ldr	x9, [x26]
362f0:	ldr	x10, [x28]
362f4:	ldr	x11, [x27]
362f8:	adrp	x3, #0x9000
362fc:	mov	w2, #2
36300:	add	x10, x10, x9
36304:	sub	x10, x10, x11
36308:	udiv	x11, x10, x9
3630c:	msub	x10, x11, x9, x10
36310:	add	x10, x9, x10
36314:	sub	x10, x10, #1
36318:	udiv	x11, x10, x9
3631c:	msub	x6, x11, x9, x10
36320:	mvn	x10, x6
36324:	add	x5, x9, x10
36328:	mov	x0, x8
3632c:	add	x3, x3, #0x5a
36330:	mov	x4, x24
36334:	mov	w7, w25
36338:	bl	#0x34da4
3633c:	b	#0x36214
36340:	ldr	x8, [sp, #8]
36344:	ldr	x8, [x8, #0x28]
36348:	ldur	x9, [x29, #-0x60]
3634c:	cmp	x8, x9
36350:	b.ne	#0x36374
36354:	add	sp, sp, #0x440
36358:	ldp	x29, x30, [sp, #0x50]
3635c:	ldp	x20, x19, [sp, #0x40]
36360:	ldp	x22, x21, [sp, #0x30]
36364:	ldp	x24, x23, [sp, #0x20]
36368:	ldp	x26, x25, [sp, #0x10]
3636c:	ldp	x28, x27, [sp], #0x60
36370:	ret	
36374:	bl	#0x44e80
36378:	sub	sp, sp, #0x90
3637c:	str	x25, [sp, #0x40]
36380:	stp	x24, x23, [sp, #0x50]
36384:	stp	x22, x21, [sp, #0x60]
36388:	stp	x20, x19, [sp, #0x70]
3638c:	stp	x29, x30, [sp, #0x80]
36390:	add	x29, sp, #0x80
36394:	mrs	x24, tpidr_el0
36398:	ldr	x8, [x24, #0x28]
3639c:	mov	w9, #0x498c
363a0:	add	x22, x0, x9
363a4:	mov	w20, w2
363a8:	str	x8, [sp, #0x38]
363ac:	ldr	w8, [x22]
363b0:	mov	x19, x0
363b4:	mov	x21, x1
363b8:	cbnz	w8, #0x363d8
363bc:	ldr	x0, [x19, #0x10]
363c0:	ldr	x8, [x0]
363c4:	ldr	x8, [x8, #0x18]
