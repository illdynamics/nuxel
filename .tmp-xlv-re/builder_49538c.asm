49538c:	stp	xzr, xzr, [x0]
495390:	stur	wzr, [x0, #0xf]
495394:	str	x1, [x0, #0x18]
495398:	str	wzr, [x0, #0x20]
49539c:	strh	wzr, [x0, #0x24]
4953a0:	ldr	x8, [x1]
4953a4:	mov	x0, x1
4953a8:	mov	w1, wzr
4953ac:	ldr	x2, [x8, #0x10]
4953b0:	br	x2
4953b4:	mov	w9, #0x100
4953b8:	stp	xzr, xzr, [x0]
4953bc:	strb	wzr, [x0, #0x12]
4953c0:	str	x1, [x0, #0x18]
4953c4:	str	wzr, [x0, #0x20]
4953c8:	strh	w9, [x0, #0x10]
4953cc:	strh	wzr, [x0, #0x24]
4953d0:	ldr	x9, [x1]
4953d4:	mov	x8, x1
4953d8:	mov	w1, #1
4953dc:	mov	x0, x8
4953e0:	ldr	x2, [x9, #0x10]
4953e4:	br	x2
4953e8:	mov	w9, #1
4953ec:	stp	x2, x3, [x0]
4953f0:	strb	w4, [x0, #0x10]
4953f4:	str	x1, [x0, #0x18]
4953f8:	str	wzr, [x0, #0x20]
4953fc:	sturh	w9, [x0, #0x11]
495400:	strh	wzr, [x0, #0x24]
495404:	ldr	x9, [x1]
495408:	mov	x8, x1
49540c:	mov	w1, #1
495410:	mov	x0, x8
495414:	ldr	x2, [x9, #0x10]
495418:	br	x2
49541c:	sub	sp, sp, #0x40
495420:	stp	x22, x21, [sp, #0x10]
495424:	stp	x20, x19, [sp, #0x20]
495428:	stp	x29, x30, [sp, #0x30]
49542c:	add	x29, sp, #0x30
495430:	mrs	x22, tpidr_el0
495434:	ldr	x9, [x22, #0x28]
495438:	lsr	w8, w4, #2
49543c:	and	w8, w8, #0xc0
495440:	lsr	w10, w4, #5
495444:	add	w8, w8, w1
495448:	and	w10, w10, #0x20
49544c:	add	w8, w8, w10
495450:	str	x9, [sp, #8]
495454:	strb	w2, [sp, #6]
495458:	add	x1, sp, #4
49545c:	mov	w2, #3
495460:	mov	w19, w4
495464:	mov	x20, x3
495468:	mov	x21, x0
49546c:	strb	w4, [sp, #4]
495470:	strb	w8, [sp, #5]
495474:	bl	#0x495520
495478:	mov	x0, x21
49547c:	mov	x1, x20
495480:	mov	w2, w19
495484:	bl	#0x495520
495488:	ldr	x8, [x22, #0x28]
49548c:	ldr	x9, [sp, #8]
495490:	cmp	x8, x9
495494:	b.ne	#0x4954ac
495498:	ldp	x29, x30, [sp, #0x30]
49549c:	ldp	x20, x19, [sp, #0x20]
4954a0:	ldp	x22, x21, [sp, #0x10]
4954a4:	add	sp, sp, #0x40
4954a8:	ret	
4954ac:	bl	#0x75cd40
4954b0:	sub	sp, sp, #0x30
4954b4:	str	x19, [sp, #0x10]
4954b8:	stp	x29, x30, [sp, #0x20]
4954bc:	add	x29, sp, #0x20
4954c0:	mrs	x19, tpidr_el0
4954c4:	ldr	x9, [x19, #0x28]
4954c8:	lsr	w8, w3, #2
4954cc:	and	w8, w8, #0xc0
4954d0:	lsr	w10, w3, #5
4954d4:	add	w8, w8, w1
4954d8:	and	w10, w10, #0x20
4954dc:	add	w8, w8, w10
4954e0:	str	x9, [sp, #8]
4954e4:	strb	w2, [sp, #6]
4954e8:	add	x1, sp, #4
4954ec:	mov	w2, #3
4954f0:	strb	w3, [sp, #4]
4954f4:	strb	w8, [sp, #5]
4954f8:	bl	#0x495520
4954fc:	ldr	x8, [x19, #0x28]
495500:	ldr	x9, [sp, #8]
495504:	cmp	x8, x9
495508:	b.ne	#0x49551c
49550c:	ldp	x29, x30, [sp, #0x20]
495510:	ldr	x19, [sp, #0x10]
495514:	add	sp, sp, #0x30
495518:	ret	
49551c:	bl	#0x75cd40
495520:	stp	x26, x25, [sp, #-0x50]!
495524:	stp	x24, x23, [sp, #0x10]
495528:	stp	x22, x21, [sp, #0x20]
49552c:	stp	x20, x19, [sp, #0x30]
495530:	stp	x29, x30, [sp, #0x40]
495534:	add	x29, sp, #0x40
495538:	ldrb	w8, [x0, #0x12]
49553c:	mov	w19, w2
495540:	mov	x21, x0
495544:	mov	x20, x1
495548:	cbz	w8, #0x495568
49554c:	adrp	x8, #0x7aa000
495550:	ldr	x8, [x8, #0x7b0]
495554:	adrp	x1, #0xbb000
495558:	add	x1, x1, #0x52b
49555c:	mov	w2, #0x94
495560:	ldr	x0, [x8]
495564:	bl	#0x2fd008
495568:	cbz	w19, #0x495644
