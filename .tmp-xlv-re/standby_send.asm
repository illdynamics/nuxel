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
49556c:	adrp	x25, #0x7aa000
495570:	ldr	x25, [x25, #0x7b0]
495574:	adrp	x22, #0xbb000
495578:	mov	w24, w19
49557c:	add	x22, x22, #0x52b
495580:	mov	x26, x20
495584:	ldrh	w9, [x21, #0x20]
495588:	ldrh	w8, [x21, #0x22]
49558c:	add	w11, w9, #1
495590:	sub	w9, w9, w8
495594:	and	w10, w9, #0xffff
495598:	cmp	w10, #1
49559c:	strh	w11, [x21, #0x20]
4955a0:	b.eq	#0x4955b4
4955a4:	cbnz	w10, #0x495618
4955a8:	ldrb	w8, [x26]
4955ac:	strh	w8, [x21, #0x24]
4955b0:	b	#0x495638
4955b4:	ldrb	w8, [x26]
4955b8:	ldrh	w9, [x21, #0x24]
4955bc:	ldr	x0, [x21, #0x18]
4955c0:	and	w10, w8, #0xc0
4955c4:	and	w8, w8, #0x20
4955c8:	lsr	w10, w10, #6
4955cc:	lsl	w8, w8, #5
4955d0:	bfi	w8, w10, #8, #2
4955d4:	add	w8, w8, w9
4955d8:	strh	w8, [x21, #0x24]
4955dc:	ldr	x8, [x0]
4955e0:	ldrb	w9, [x26]
4955e4:	ldr	x8, [x8, #0x38]
4955e8:	and	w23, w9, #0x1f
4955ec:	blr	x8
4955f0:	ldr	x8, [x0]
4955f4:	mov	w1, w23
4955f8:	ldr	x8, [x8, #0x160]
4955fc:	blr	x8
495600:	tbnz	w0, #0, #0x495638
495604:	ldr	x0, [x25]
495608:	mov	w2, #0xa8
49560c:	mov	x1, x22
495610:	bl	#0x2fd008
495614:	b	#0x495638
495618:	ldrh	w10, [x21, #0x24]
49561c:	add	w11, w10, #2
495620:	cmp	w11, w9, uxth
495624:	b.ne	#0x495638
495628:	add	w8, w8, w10
49562c:	add	w8, w8, #3
495630:	strh	w8, [x21, #0x22]
495634:	strh	wzr, [x21, #0x24]
495638:	subs	x24, x24, #1
49563c:	add	x26, x26, #1
495640:	b.ne	#0x495584
495644:	ldr	x0, [x21, #0x18]
495648:	ldrb	w1, [x21, #0x11]
49564c:	mov	x2, x20
495650:	mov	w3, w19
495654:	ldr	x8, [x0]
495658:	ldp	x29, x30, [sp, #0x40]
49565c:	ldp	x20, x19, [sp, #0x30]
