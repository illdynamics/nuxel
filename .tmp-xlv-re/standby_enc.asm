4996e0:	mov	w2, #0xd
4996e4:	mov	x0, x1
4996e8:	mov	w1, wzr
4996ec:	mov	x3, xzr
4996f0:	mov	w4, wzr
4996f4:	b	#0x49541c
4996f8:	stp	x28, x21, [sp, #-0x30]!
4996fc:	stp	x20, x19, [sp, #0x10]
499700:	stp	x29, x30, [sp, #0x20]
499704:	add	x29, sp, #0x20
499708:	sub	sp, sp, #0x4e0
49970c:	mrs	x21, tpidr_el0
499710:	ldr	x8, [x21, #0x28]
499714:	mov	x20, x2
499718:	mov	x19, x1
49971c:	stur	x8, [x29, #-0x28]
499720:	ldr	x0, [x0, #8]
499724:	ldr	x8, [x0]
499728:	ldr	x8, [x8, #0x198]
49972c:	blr	x8
