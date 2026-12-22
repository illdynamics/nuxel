3d584:	str	x23, [sp, #-0x40]!
3d588:	stp	x22, x21, [sp, #0x10]
3d58c:	stp	x20, x19, [sp, #0x20]
3d590:	stp	x29, x30, [sp, #0x30]
3d594:	add	x29, sp, #0x30
3d598:	mov	x21, x0
3d59c:	ldr	x0, [x0, #8]
3d5a0:	mov	w19, w3
3d5a4:	mov	w20, w2
3d5a8:	mov	w22, w1
3d5ac:	bl	#0x3ec6c
3d5b0:	ldr	x8, [x0]
3d5b4:	and	w1, w22, #1
3d5b8:	mov	x23, x0
3d5bc:	ldr	x8, [x8, #0x10]
3d5c0:	blr	x8
3d5c4:	ldr	x8, [x23]
3d5c8:	mov	x0, x23
3d5cc:	mov	w1, w20
3d5d0:	ldr	x8, [x8, #0x30]
3d5d4:	blr	x8
3d5d8:	ldr	x8, [x23]
3d5dc:	mov	x0, x23
3d5e0:	mov	w1, w19
3d5e4:	ldr	x8, [x8, #0x20]
3d5e8:	blr	x8
3d5ec:	ldr	x0, [x21, #8]
3d5f0:	ldp	x29, x30, [sp, #0x30]
3d5f4:	ldp	x20, x19, [sp, #0x20]
3d5f8:	ldp	x22, x21, [sp, #0x10]
3d5fc:	mov	w1, #7
3d600:	mov	x2, x23
3d604:	ldr	x23, [sp], #0x40
3d608:	b	#0x3ec44
3d60c:	str	x23, [sp, #-0x40]!
3d610:	stp	x22, x21, [sp, #0x10]
3d614:	stp	x20, x19, [sp, #0x20]
3d618:	stp	x29, x30, [sp, #0x30]
3d61c:	add	x29, sp, #0x30
3d620:	mov	x21, x0
3d624:	ldr	x0, [x0, #8]
3d628:	mov	x19, x3
3d62c:	mov	w20, w2
3d630:	mov	w22, w1
3d634:	bl	#0x3ec6c
3d638:	ldr	x8, [x0]
3d63c:	mov	w1, w22
3d640:	mov	x23, x0
3d644:	ldr	x8, [x8, #0x30]
3d648:	blr	x8
3d64c:	ldr	x8, [x23]
3d650:	mov	x0, x23
3d654:	mov	w1, w20
3d658:	ldr	x8, [x8, #0x20]
3d65c:	blr	x8
3d660:	ldr	x8, [x23]
3d664:	and	w2, w20, #0xffff
3d668:	mov	x0, x23
3d66c:	mov	x1, x19
3d670:	ldr	x8, [x8, #0x40]
