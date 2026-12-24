3d4b8:	ldr	x8, [x20]
3d4bc:	mov	x0, x20
3d4c0:	ldr	x8, [x8, #0x68]
3d4c4:	blr	x8
3d4c8:	ldr	x8, [x20]
3d4cc:	mov	w21, w0
3d4d0:	mov	x0, x20
3d4d4:	ldr	x8, [x8, #0x48]
3d4d8:	blr	x8
3d4dc:	ldr	x8, [x20]
3d4e0:	and	w1, w0, #0xff
3d4e4:	mov	x0, x20
3d4e8:	ldr	x8, [x8, #0x78]
3d4ec:	blr	x8
3d4f0:	ldr	x8, [x19, #0x10]!
3d4f4:	mov	x1, x0
3d4f8:	ldr	x8, [x8, #0x10]
3d4fc:	b	#0x3d548
3d500:	ldr	x8, [x20]
3d504:	mov	x0, x20
3d508:	ldr	x8, [x8, #0x58]
3d50c:	blr	x8
3d510:	ldr	x8, [x20]
3d514:	mov	w21, w0
3d518:	and	w1, w0, #0xffff
3d51c:	mov	x0, x20
3d520:	ldr	x8, [x8, #0x78]
3d524:	blr	x8
3d528:	ldr	x8, [x20]
3d52c:	mov	x22, x0
3d530:	mov	x0, x20
3d534:	ldr	x8, [x8, #0x48]
3d538:	blr	x8
3d53c:	ldr	x8, [x19, #0x10]!
3d540:	mov	x1, x22
3d544:	ldr	x8, [x8, #0x20]
3d548:	mov	x0, x19
3d54c:	mov	w2, w21
3d550:	blr	x8
3d554:	mov	w0, #1
