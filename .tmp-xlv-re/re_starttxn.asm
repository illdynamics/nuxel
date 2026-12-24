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
3e448:	adrp	x1, #0x8000
3e44c:	add	x1, x1, #0x151
3e450:	mov	w2, #0x6a
3e454:	ldr	x8, [x0]
3e458:	ldr	x8, [x8, #0x30]
3e45c:	blr	x8
3e460:	strb	w20, [x21]
3e464:	ldp	x29, x30, [sp, #0x20]
3e468:	ldp	x20, x19, [sp, #0x10]
3e46c:	ldr	x21, [sp], #0x30
3e470:	ret	
3e474:	str	x23, [sp, #-0x40]!
3e478:	stp	x22, x21, [sp, #0x10]
3e47c:	stp	x20, x19, [sp, #0x20]
3e480:	stp	x29, x30, [sp, #0x30]
3e484:	add	x29, sp, #0x30
3e488:	mov	w8, #0x3d70
3e48c:	ldrb	w8, [x0, x8]
3e490:	mov	x20, x2
3e494:	mov	x19, x0
3e498:	mov	w21, w1
3e49c:	cbnz	w8, #0x3e4bc
3e4a0:	ldr	x0, [x19]
3e4a4:	adrp	x1, #0x8000
