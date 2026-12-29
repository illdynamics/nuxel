3d364:	str	x25, [sp, #-0x50]!
3d368:	stp	x24, x23, [sp, #0x10]
3d36c:	stp	x22, x21, [sp, #0x20]
3d370:	stp	x20, x19, [sp, #0x30]
3d374:	stp	x29, x30, [sp, #0x40]
3d378:	add	x29, sp, #0x40
3d37c:	and	w8, w1, #0xffff
3d380:	mov	x20, x2
3d384:	mov	x19, x0
3d388:	cmp	w8, #0x18
3d38c:	mov	w0, wzr
3d390:	b.gt	#0x3d458
3d394:	cmp	w8, #0x17
3d398:	b.eq	#0x3d4b8
3d39c:	cmp	w8, #0x18
3d3a0:	b.ne	#0x3d558
3d3a4:	ldr	x8, [x20]
3d3a8:	mov	x0, x20
3d3ac:	ldr	x8, [x8, #0x70]
3d3b0:	blr	x8
3d3b4:	ldr	x8, [x20]
3d3b8:	mov	w21, w0
3d3bc:	mov	x0, x20
3d3c0:	ldr	x8, [x8, #0x70]
3d3c4:	blr	x8
3d3c8:	ldr	x8, [x20]
3d3cc:	mov	w22, w0
3d3d0:	mov	x0, x20
3d3d4:	ldr	x8, [x8, #0x70]
3d3d8:	blr	x8
3d3dc:	ldr	x8, [x20]
3d3e0:	mov	w23, w0
3d3e4:	mov	x0, x20
3d3e8:	ldr	x8, [x8, #0x70]
3d3ec:	blr	x8
3d3f0:	ldr	x8, [x20]
3d3f4:	mov	w24, w0
3d3f8:	mov	x0, x20
3d3fc:	ldr	x8, [x8, #0x70]
3d400:	blr	x8
3d404:	ldr	x8, [x20]
3d408:	mov	w25, w0
3d40c:	mov	x0, x20
3d410:	ldr	x8, [x8, #0x48]
3d414:	blr	x8
3d418:	ldr	x8, [x20]
3d41c:	and	w1, w0, #0xff
3d420:	mov	x0, x20
3d424:	ldr	x8, [x8, #0x78]
3d428:	blr	x8
3d42c:	ldr	x8, [x19, #0x10]!
3d430:	mov	x1, x0
3d434:	mov	w2, w21
3d438:	mov	w3, w22
3d43c:	ldr	x8, [x8, #0x18]
3d440:	mov	x0, x19
3d444:	mov	w4, w23
3d448:	mov	w5, w24
3d44c:	mov	w6, w25
3d450:	blr	x8
3d454:	b	#0x3d554
3d458:	cmp	w8, #0x19
3d45c:	b.eq	#0x3d500
3d460:	cmp	w8, #0x402
3d464:	b.ne	#0x3d558
3d468:	ldr	x8, [x20]
3d46c:	mov	x0, x20
3d470:	ldr	x8, [x8, #0x58]
3d474:	blr	x8
3d478:	ldr	x8, [x20]
3d47c:	and	w1, w0, #0xffff
3d480:	mov	x0, x20
3d484:	ldr	x8, [x8, #0x78]
3d488:	blr	x8
3d48c:	ldr	x8, [x20]
3d490:	mov	x21, x0
3d494:	mov	x0, x20
3d498:	ldr	x8, [x8, #0x48]
3d49c:	blr	x8
3d4a0:	ldr	x8, [x19, #0x10]!
