489460:	add	x29, sp, #0x50
489464:	mrs	x21, tpidr_el0
489468:	ldr	x8, [x21, #0x28]
48946c:	mov	x20, x1
489470:	adrp	x1, #0xcc000
489474:	mov	x19, x0
489478:	add	x0, x0, #8
48947c:	add	x1, x1, #0xebc
489480:	mov	x2, x20
489484:	str	x8, [sp, #0x28]
489488:	bl	#0x39bedc
48948c:	ldrb	w8, [x20]
489490:	cmp	w8, #5
489494:	b.eq	#0x48956c
489498:	cmp	w8, #3
48949c:	b.eq	#0x489558
4894a0:	cmp	w8, #2
4894a4:	b.ne	#0x489598
4894a8:	add	x0, x19, #0x2b8
4894ac:	mov	w2, #5
4894b0:	mov	w4, #0x12c
4894b4:	mov	x1, x19
4894b8:	mov	w3, wzr
4894bc:	strb	wzr, [x19, #0x2fe]
4894c0:	bl	#0x3e1844
4894c4:	ldr	x0, [x19, #0x90]
4894c8:	ldr	x8, [x0]
4894cc:	ldr	x8, [x8, #0x48]
4894d0:	blr	x8
4894d4:	mov	x1, x0
4894d8:	mov	x0, sp
4894dc:	bl	#0x49538c
4894e0:	adrp	x8, #0x7aa000
4894e4:	ldr	x8, [x8, #0x7a8]
4894e8:	ldrb	w8, [x8]
4894ec:	cbz	w8, #0x489518
4894f0:	mov	w0, #0xe
4894f4:	bl	#0x2fd15c
4894f8:	tbz	w0, #0, #0x489518
4894fc:	adrp	x8, #0x7aa000
489500:	ldr	x8, [x8, #0x7b0]
489504:	adrp	x2, #0xc8000
489508:	add	x2, x2, #0x946
48950c:	mov	w1, #0xe
489510:	ldr	x0, [x8]
489514:	bl	#0x2fe5e4
489518:	ldr	x0, [sp, #0x18]
48951c:	ldr	x8, [x0]
489520:	ldr	x8, [x8, #0x30]
489524:	blr	x8
489528:	ldr	x8, [x0]
48952c:	ldr	x8, [x8, #0x10]
489530:	blr	x8
489534:	ldr	x8, [x0]
489538:	mov	x1, sp
48953c:	ldr	x8, [x8, #0x90]
489540:	blr	x8
489544:	mov	x0, sp
489548:	bl	#0x495674
48954c:	mov	x0, sp
489550:	bl	#0x495718
489554:	b	#0x4895bc
489558:	mov	w8, #1
48955c:	add	x0, x19, #0x2b8
489560:	strb	w8, [x19, #0x2fe]
489564:	bl	#0x3e1974
489568:	b	#0x4895bc
48956c:	ldr	x0, [x19, #0x98]
489570:	bl	#0x4a8948
489574:	tbnz	w0, #0, #0x489584
489578:	ldr	x0, [x19, #0x98]
48957c:	bl	#0x4a8938
489580:	tbz	w0, #0, #0x4895a4
489584:	adrp	x1, #0x7ab000
489588:	ldr	x1, [x1, #0x6d8]
48958c:	adrp	x2, #0x89000
489590:	add	x2, x2, #0x703
489594:	b	#0x4895b4
489598:	adrp	x0, #0x7ab000
48959c:	ldr	x0, [x0, #0x6e8]
4895a0:	b	#0x4895c0
4895a4:	adrp	x1, #0x7ab000
4895a8:	ldr	x1, [x1, #0x6e0]
4895ac:	adrp	x2, #0xbb000
4895b0:	add	x2, x2, #0x3a7
4895b4:	mov	x0, x19
4895b8:	bl	#0x3d4ebc
4895bc:	mov	x0, xzr
4895c0:	ldr	x8, [x21, #0x28]
4895c4:	ldr	x9, [sp, #0x28]
4895c8:	cmp	x8, x9
4895cc:	b.ne	#0x4895e4
4895d0:	ldp	x29, x30, [sp, #0x50]
4895d4:	ldp	x20, x19, [sp, #0x40]
4895d8:	ldr	x21, [sp, #0x30]
4895dc:	add	sp, sp, #0x60
4895e0:	ret	
4895e4:	bl	#0x75cd40
4895e8:	sub	sp, sp, #0x40
4895ec:	stp	x20, x19, [sp, #0x20]
