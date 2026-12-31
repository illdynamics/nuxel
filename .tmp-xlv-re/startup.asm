488368:	sub	sp, sp, #0x140
48836c:	stp	x28, x21, [sp, #0x110]
488370:	stp	x20, x19, [sp, #0x120]
488374:	stp	x29, x30, [sp, #0x130]
488378:	add	x29, sp, #0x130
48837c:	mrs	x21, tpidr_el0
488380:	ldr	x8, [x21, #0x28]
488384:	mov	x20, x1
488388:	adrp	x1, #0xd1000
48838c:	mov	x19, x0
488390:	add	x0, x0, #8
488394:	add	x1, x1, #0x254
488398:	mov	x2, x20
48839c:	stur	x8, [x29, #-0x28]
4883a0:	bl	#0x39bedc
4883a4:	ldrb	w8, [x20]
4883a8:	sub	w8, w8, #2
4883ac:	cmp	w8, #0xa
4883b0:	b.hi	#0x4883e8
4883b4:	adrp	x9, #0x154000
4883b8:	add	x9, x9, #0xd9f
4883bc:	adr	x10, #0x4883d0
4883c0:	ldrb	w11, [x9, x8]
4883c4:	add	x10, x10, x11, lsl #2
4883c8:	mov	x0, xzr
4883cc:	br	x10
4883d0:	ldr	x8, [x19, #0x98]
4883d4:	add	x0, x19, #0x2b8
4883d8:	ldrb	w8, [x8, #0x346]
4883dc:	cbz	w8, #0x48866c
4883e0:	mov	w2, #7
4883e4:	b	#0x488670
4883e8:	adrp	x0, #0x7ab000
4883ec:	ldr	x0, [x0, #0x10]
4883f0:	b	#0x488684
4883f4:	adrp	x8, #0x7aa000
4883f8:	ldr	x8, [x8, #0x7a8]
4883fc:	ldrb	w8, [x8]
488400:	cbz	w8, #0x48842c
488404:	mov	w0, #0x4f
488408:	bl	#0x2fd15c
48840c:	tbz	w0, #0, #0x48842c
488410:	adrp	x8, #0x7aa000
488414:	ldr	x8, [x8, #0x7b0]
488418:	adrp	x2, #0xb1000
48841c:	add	x2, x2, #0xce2
488420:	mov	w1, #0x4f
488424:	ldr	x0, [x8]
488428:	bl	#0x2fe5e4
48842c:	adrp	x8, #0x155000
