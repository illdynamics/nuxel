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
3d558:	ldp	x29, x30, [sp, #0x40]
3d55c:	ldp	x20, x19, [sp, #0x30]
3d560:	ldp	x22, x21, [sp, #0x20]
3d564:	ldp	x24, x23, [sp, #0x10]
3d568:	ldr	x25, [sp], #0x50
3d56c:	ret	
3d570:	adrp	x8, #0x49000
3d574:	ldr	x8, [x8, #0x528]
3d578:	add	x8, x8, #0x10
3d57c:	stp	x8, x1, [x0]
3d580:	ret	
3d584:	str	x23, [sp, #-0x40]!
3d588:	stp	x22, x21, [sp, #0x10]
3d58c:	stp	x20, x19, [sp, #0x20]
3d590:	stp	x29, x30, [sp, #0x30]
3d594:	add	x29, sp, #0x30
3d598:	mov	x21, x0
3d59c:	ldr	x0, [x0, #8]
