3e358:	stp	x20, x19, [sp, #-0x20]!
3e35c:	stp	x29, x30, [sp, #0x10]
3e360:	add	x29, sp, #0x10
3e364:	mov	x20, x0
3e368:	mov	x19, x0
3e36c:	ldr	x0, [x20], #0x18
3e370:	mov	w1, #1
3e374:	ldr	x8, [x0]
3e378:	ldr	x8, [x8, #0x40]
3e37c:	blr	x8
3e380:	mov	x0, x20
3e384:	bl	#0x3f1f8
3e388:	ldr	x0, [x19]
3e38c:	ldp	x29, x30, [sp, #0x10]
3e390:	mov	w1, wzr
3e394:	ldr	x8, [x0]
3e398:	ldr	x2, [x8, #0x40]
3e39c:	ldp	x20, x19, [sp], #0x20
3e3a0:	br	x2
3e3a4:	stp	x20, x19, [sp, #-0x20]!
3e3a8:	stp	x29, x30, [sp, #0x10]
3e3ac:	add	x29, sp, #0x10
3e3b0:	mov	x20, x0
3e3b4:	mov	x19, x0
3e3b8:	ldr	x0, [x20], #0x18
3e3bc:	mov	w1, #1
3e3c0:	ldr	x8, [x0]
3e3c4:	ldr	x8, [x8, #0x40]
3e3c8:	blr	x8
3e3cc:	mov	x0, x20
3e3d0:	bl	#0x3f0fc
3e3d4:	ldr	x0, [x19]
3e3d8:	ldp	x29, x30, [sp, #0x10]
3e3dc:	mov	w1, wzr
3e3e0:	ldr	x8, [x0]
3e3e4:	ldr	x2, [x8, #0x40]
3e3e8:	ldp	x20, x19, [sp], #0x20
3e3ec:	br	x2
3e3f0:	add	x0, x0, #0x18
3e3f4:	b	#0x3f0f4
3e3f8:	add	x0, x0, #0x18
3e3fc:	b	#0x40f3c
3e400:	add	x0, x0, #0x18
3e404:	b	#0x4008c
3e408:	str	x21, [sp, #-0x30]!
3e40c:	stp	x20, x19, [sp, #0x10]
3e410:	stp	x29, x30, [sp, #0x20]
3e414:	add	x29, sp, #0x20
3e418:	mov	x19, x0
3e41c:	ldr	x0, [x0]
3e420:	mov	w1, #1
3e424:	mov	w20, #1
3e428:	ldr	x8, [x0]
3e42c:	ldr	x8, [x8, #0x40]
3e430:	blr	x8
3e434:	mov	w8, #0x3d70
3e438:	add	x21, x19, x8
3e43c:	ldrb	w8, [x21]
3e440:	cbz	w8, #0x3e460
3e444:	ldr	x0, [x19]
