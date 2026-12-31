3e60c:	stp	x20, x19, [sp, #-0x20]!
3e610:	stp	x29, x30, [sp, #0x10]
3e614:	add	x29, sp, #0x10
3e618:	mov	w8, #0x3d70
3e61c:	add	x20, x0, x8
3e620:	ldrb	w8, [x20]
3e624:	mov	x19, x0
3e628:	cbnz	w8, #0x3e648
3e62c:	ldr	x0, [x19]
3e630:	adrp	x1, #0x8000
3e634:	add	x1, x1, #0x151
3e638:	mov	w2, #0x99
3e63c:	ldr	x8, [x0]
3e640:	ldr	x8, [x8, #0x30]
3e644:	blr	x8
3e648:	strb	wzr, [x20]
3e64c:	ldr	w2, [x19, #0x3d6c]
3e650:	mov	w8, #0x396c
3e654:	add	x0, x19, #0x18
3e658:	add	x1, x19, x8
3e65c:	bl	#0x3f994
3e660:	ldr	x0, [x19]
3e664:	str	wzr, [x19, #0x3d6c]
3e668:	ldp	x29, x30, [sp, #0x10]
3e66c:	mov	w1, wzr
3e670:	ldr	x8, [x0]
3e674:	ldr	x2, [x8, #0x40]
3e678:	ldp	x20, x19, [sp], #0x20
3e67c:	br	x2
3e680:	str	x23, [sp, #-0x40]!
3e684:	stp	x22, x21, [sp, #0x10]
3e688:	stp	x20, x19, [sp, #0x20]
3e68c:	stp	x29, x30, [sp, #0x30]
3e690:	add	x29, sp, #0x30
3e694:	mov	w8, #0x3d70
3e698:	add	x23, x0, x8
3e69c:	ldrb	w8, [x23]
3e6a0:	mov	w20, w3
3e6a4:	mov	x21, x2
3e6a8:	mov	x19, x0
3e6ac:	mov	x22, x1
3e6b0:	cbnz	w8, #0x3e6d0
3e6b4:	ldr	x0, [x19]
3e6b8:	adrp	x1, #0x8000
3e6bc:	add	x1, x1, #0x151
3e6c0:	mov	w2, #0xa3
3e6c4:	ldr	x8, [x0]
3e6c8:	ldr	x8, [x8, #0x30]
3e6cc:	blr	x8
3e6d0:	strb	wzr, [x23]
3e6d4:	ldr	w2, [x19, #0x3d6c]
3e6d8:	mov	w8, #0x396c
3e6dc:	add	x0, x19, #0x18
3e6e0:	add	x1, x19, x8
3e6e4:	mov	x3, x22
3e6e8:	mov	x4, x21
3e6ec:	mov	w5, w20
3e6f0:	bl	#0x3fa24
3e6f4:	ldr	x0, [x19]
3e6f8:	str	wzr, [x19, #0x3d6c]
