47c480:	sub      sp, sp, #0x610
47c484:	mrs      x20, tpidr_el0
47c488:	ldr      x8, [x20, #0x28]
47c48c:	mov      x19, x0
47c490:	stur     x8, [x29, #-0x28]
47c494:	adrp     x8, #0x7aa000
47c498:	ldr      x8, [x8, #0x7a8]
47c49c:	ldrb     w8, [x8]
47c4a0:	cbz      w8, #0x47c4cc
47c4a4:	mov      w0, #0x4f
47c4a8:	bl       #0x2fd15c
47c4ac:	tbz      w0, #0, #0x47c4cc
47c4b0:	adrp     x8, #0x7aa000
47c4b4:	ldr      x8, [x8, #0x7b0]
47c4b8:	adrp     x2, #0x9b000
47c4bc:	add      x2, x2, #0x776   ; "Pe to Me send config set"
47c4c0:	mov      w1, #0x4f
47c4c4:	ldr      x0, [x8]
47c4c8:	bl       #0x2fe5e4
47c4cc:	mov      w21, #6
47c4d0:	mov      x0, x19
47c4d4:	strh     w21, [sp]
47c4d8:	bl       #0x47b808
47c4dc:	adrp     x8, #0xe2000
47c4e0:	ldr      d0, [x8, #0xb20]
47c4e4:	mov      w8, #0x300
47c4e8:	strh     w0, [sp, #4]
47c4ec:	strh     w8, [sp, #0x10]
47c4f0:	str      d0, [sp, #8]
47c4f4:	ldr      x8, [x19, #0x650]
47c4f8:	adrp     x9, #0xe2000
47c4fc:	ldr      d0, [x9, #0xa48]
47c500:	adrp     x12, #0xe2000
47c504:	ldrb     w11, [x8, #0x70]
47c508:	mov      x10, sp
47c50c:	stur     d0, [sp, #0x14]
47c510:	ldr      d0, [x12, #0x978]
47c514:	cmp      w11, #0
47c518:	cinc     w9, w21, ne
47c51c:	strh     w9, [sp, #0x12]
47c520:	ldr      w9, [x8, #0x60]
47c524:	mov      w12, #2
47c528:	str      w9, [sp, #0x1c]
47c52c:	ldr      d1, [x8, #0x68]
47c530:	mov      w9, #0x24
47c534:	strh     w9, [sp, #2]
47c538:	strh     w11, [sp, #0x22]
47c53c:	fmul     d1, d1, d0
47c540:	fcvtzs   w9, d1, #8
47c544:	strh     w9, [sp, #0x20]
47c548:	add      x9, x10, #0x24
47c54c:	strh     w12, [sp, #6]
47c550:	cbz      w11, #0x47c58c
47c554:	ldrh     w11, [x8, #0x328]
47c558:	cbz      w11, #0x47c58c
47c55c:	add      x9, x10, #0x18
47c560:	mov      w10, #0x8004
47c564:	movk     w10, #8, lsl #16
47c568:	strh     w11, [sp, #0x28]
47c56c:	mov      w11, #0x2c
