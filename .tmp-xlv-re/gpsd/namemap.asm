47b180:	str	x19, [sp, #-0x20]!
47b184:	stp	x29, x30, [sp, #0x10]
47b188:	add	x29, sp, #0x10
47b18c:	and	w19, w0, #0xffff
47b190:	subs	w8, w19, #8, lsl #12
47b194:	b.lt	#0x47b1cc
47b198:	mov	w9, #-0x8100
47b19c:	add	w9, w19, w9
47b1a0:	cmp	w9, #0xa1
47b1a4:	b.hi	#0x47b1f8
47b1a8:	adrp	x8, #0x154000
47b1ac:	add	x8, x8, #0xbf4
47b1b0:	adr	x10, #0x47b1c0
47b1b4:	ldrb	w11, [x8, x9]
47b1b8:	add	x10, x10, x11, lsl #2
47b1bc:	br	x10
47b1c0:	adrp	x0, #0x92000
47b1c4:	add	x0, x0, #0x561
47b1c8:	b	#0x47b480
47b1cc:	cmp	w19, #0x16
47b1d0:	b.hi	#0x47b334
47b1d4:	adrp	x8, #0x154000
47b1d8:	add	x8, x8, #0xbd8
47b1dc:	adr	x9, #0x47b1ec
47b1e0:	ldrb	w10, [x8, x19]
47b1e4:	add	x9, x9, x10, lsl #2
47b1e8:	br	x9
47b1ec:	adrp	x0, #0xbf000
47b1f0:	add	x0, x0, #0xda3
47b1f4:	b	#0x47b480
47b1f8:	cmp	w8, #4
47b1fc:	b.hi	#0x47b22c
47b200:	adrp	x9, #0x154000
47b204:	add	x9, x9, #0xbef
47b208:	adr	x10, #0x47b220
47b20c:	ldrb	w11, [x9, x8]
47b210:	add	x10, x10, x11, lsl #2
47b214:	adrp	x0, #0x6f000
47b218:	add	x0, x0, #0x152
47b21c:	br	x10
47b220:	adrp	x0, #0x97000
47b224:	add	x0, x0, #0x17
47b228:	b	#0x47b480
47b22c:	mov	w8, #0x81d0
47b230:	cmp	w19, w8
47b234:	b.ne	#0x47b334
47b238:	adrp	x0, #0xa4000
47b23c:	add	x0, x0, #0x7ea
47b240:	b	#0x47b480
47b244:	adrp	x0, #0xd5000
47b248:	add	x0, x0, #0x3eb
47b24c:	b	#0x47b480
47b250:	adrp	x0, #0x6a000
47b254:	add	x0, x0, #0x34d
47b258:	b	#0x47b480
47b25c:	adrp	x0, #0x97000
47b260:	add	x0, x0, #0x4e
47b264:	b	#0x47b480
47b268:	adrp	x0, #0xd1000
47b26c:	add	x0, x0, #0x1c2
47b270:	b	#0x47b480
47b274:	adrp	x0, #0xd1000
47b278:	add	x0, x0, #0x1aa
47b27c:	b	#0x47b480
47b280:	adrp	x0, #0xd5000
47b284:	add	x0, x0, #0x408
47b288:	b	#0x47b480
47b28c:	adrp	x0, #0x8e000
47b290:	add	x0, x0, #0x4c0
47b294:	b	#0x47b480
47b298:	adrp	x0, #0xbf000
47b29c:	add	x0, x0, #0xde4
47b2a0:	b	#0x47b480
47b2a4:	adrp	x0, #0xad000
47b2a8:	add	x0, x0, #0x2f4
47b2ac:	b	#0x47b480
47b2b0:	adrp	x0, #0x54000
47b2b4:	add	x0, x0, #0xcb2
47b2b8:	b	#0x47b480
47b2bc:	adrp	x0, #0xbb000
47b2c0:	add	x0, x0, #0x261
47b2c4:	b	#0x47b480
47b2c8:	adrp	x0, #0x73000
47b2cc:	add	x0, x0, #0x20a
47b2d0:	b	#0x47b480
47b2d4:	adrp	x0, #0x5d000
47b2d8:	add	x0, x0, #0x331
47b2dc:	b	#0x47b480
47b2e0:	adrp	x0, #0x73000
47b2e4:	add	x0, x0, #0x222
47b2e8:	b	#0x47b480
47b2ec:	adrp	x0, #0x6a000
47b2f0:	add	x0, x0, #0x36c
47b2f4:	b	#0x47b480
47b2f8:	adrp	x0, #0xa8000
47b2fc:	add	x0, x0, #0xe16
47b300:	b	#0x47b480
47b304:	adrp	x0, #0xdf000
47b308:	add	x0, x0, #0x527
47b30c:	b	#0x47b480
47b310:	adrp	x0, #0x73000
47b314:	add	x0, x0, #0x236
47b318:	b	#0x47b480
47b31c:	adrp	x0, #0x9b000
47b320:	add	x0, x0, #0x708
47b324:	b	#0x47b480
47b328:	adrp	x0, #0xad000
47b32c:	add	x0, x0, #0x2e7
47b330:	b	#0x47b480
47b334:	adrp	x8, #0x7aa000
47b338:	ldr	x8, [x8, #0x7a8]
47b33c:	ldrb	w8, [x8]
47b340:	cbz	w8, #0x47b370
47b344:	mov	w0, #0x4f
47b348:	bl	#0x2fd15c
47b34c:	tbz	w0, #0, #0x47b370
47b350:	adrp	x8, #0x7aa000
47b354:	ldr	x8, [x8, #0x7b0]
47b358:	adrp	x2, #0xad000
47b35c:	add	x2, x2, #0x30c
47b360:	mov	w1, #0x4f
47b364:	ldr	x0, [x8]
47b368:	mov	w3, w19
47b36c:	bl	#0x2fe5e4
47b370:	adrp	x0, #0xa4000
47b374:	add	x0, x0, #0x7f8
47b378:	b	#0x47b480
47b37c:	adrp	x0, #0xbf000
47b380:	add	x0, x0, #0xdb0
47b384:	b	#0x47b480
47b388:	adrp	x0, #0x97000
47b38c:	add	x0, x0, #0x2f
47b390:	b	#0x47b480
47b394:	adrp	x0, #0xbf000
47b398:	add	x0, x0, #0xdbe
47b39c:	b	#0x47b480
47b3a0:	adrp	x0, #0x6f000
47b3a4:	add	x0, x0, #0x163
47b3a8:	b	#0x47b480
47b3ac:	adrp	x0, #0x85000
47b3b0:	add	x0, x0, #0x47d
47b3b4:	b	#0x47b480
47b3b8:	adrp	x0, #0x9b000
47b3bc:	add	x0, x0, #0x6f4
47b3c0:	b	#0x47b480
47b3c4:	adrp	x0, #0x8e000
47b3c8:	add	x0, x0, #0x49d
47b3cc:	b	#0x47b480
47b3d0:	adrp	x0, #0xcc000
47b3d4:	add	x0, x0, #0xd6c
47b3d8:	b	#0x47b480
47b3dc:	adrp	x0, #0x97000
47b3e0:	add	x0, x0, #0x3e
47b3e4:	b	#0x47b480
47b3e8:	adrp	x0, #0x92000
47b3ec:	add	x0, x0, #0x530
47b3f0:	b	#0x47b480
47b3f4:	adrp	x0, #0x81000
47b3f8:	add	x0, x0, #0x4d
47b3fc:	b	#0x47b480
47b400:	adrp	x0, #0x66000
47b404:	add	x0, x0, #0x2d2
47b408:	b	#0x47b480
47b40c:	adrp	x0, #0x8e000
47b410:	add	x0, x0, #0x4b1
47b414:	b	#0x47b480
47b418:	adrp	x0, #0xd5000
47b41c:	add	x0, x0, #0x3d5
47b420:	b	#0x47b480
47b424:	adrp	x0, #0xbf000
47b428:	add	x0, x0, #0xdcf
47b42c:	b	#0x47b480
47b430:	adrp	x0, #0xd1000
47b434:	add	x0, x0, #0x182
47b438:	b	#0x47b480
47b43c:	adrp	x0, #0x89000
47b440:	add	x0, x0, #0x5fa
47b444:	b	#0x47b480
47b448:	adrp	x0, #0xc4000
47b44c:	add	x0, x0, #0x203
47b450:	b	#0x47b480
47b454:	adrp	x0, #0x92000
47b458:	add	x0, x0, #0x545
47b45c:	b	#0x47b480
47b460:	adrp	x0, #0xcc000
47b464:	add	x0, x0, #0xd83
47b468:	b	#0x47b480
47b46c:	adrp	x0, #0x85000
47b470:	add	x0, x0, #0x493
47b474:	b	#0x47b480
47b478:	adrp	x0, #0xd1000
47b47c:	add	x0, x0, #0x195
47b480:	ldp	x29, x30, [sp, #0x10]
47b484:	ldr	x19, [sp], #0x20
47b488:	ret	
47b48c:	str	x19, [sp, #-0x20]!
47b490:	stp	x29, x30, [sp, #0x10]
47b494:	add	x29, sp, #0x10
47b498:	mov	w1, wzr
47b49c:	mov	x19, x0
47b4a0:	bl	#0x47bb6c
47b4a4:	mov	w8, #1
47b4a8:	strb	w8, [x19, #0x1b]
47b4ac:	ldp	x29, x30, [sp, #0x10]
47b4b0:	ldr	x19, [sp], #0x20
47b4b4:	ret	
47b4b8:	adrp	x8, #0x7aa000
47b4bc:	ldr	x8, [x8, #0x7b0]
47b4c0:	adrp	x1, #0xa4000
47b4c4:	add	x1, x1, #0x701
47b4c8:	mov	w2, #0x1be
47b4cc:	ldr	x0, [x8]
47b4d0:	b	#0x2fd008
47b4d4:	stp	x20, x19, [sp, #-0x20]!
47b4d8:	stp	x29, x30, [sp, #0x10]
47b4dc:	add	x29, sp, #0x10
47b4e0:	ldr	w8, [x0, #8]
47b4e4:	mov	x19, x0
47b4e8:	cmp	w8, #4
47b4ec:	b.ne	#0x47b4f8
47b4f0:	ldrb	w8, [x19, #0x19]
47b4f4:	cbz	w8, #0x47b520
47b4f8:	mov	w1, #4
47b4fc:	mov	x0, x19
47b500:	mov	w20, #4
47b504:	bl	#0x47bb6c
47b508:	mov	w8, #0x100
47b50c:	str	w20, [x19, #0xc]
47b510:	sturh	w8, [x19, #0x19]
47b514:	ldp	x29, x30, [sp, #0x10]
47b518:	ldp	x20, x19, [sp], #0x20
47b51c:	ret	
47b520:	ldp	x29, x30, [sp, #0x10]
47b524:	mov	w1, #3
47b528:	mov	x0, x19
47b52c:	ldp	x20, x19, [sp], #0x20
47b530:	b	#0x47bb6c
47b534:	ldrb	w8, [x0, #0x1a]
47b538:	cbz	w8, #0x47b540
47b53c:	ret	
47b540:	ldr	w8, [x0, #8]
47b544:	cmp	w1, #1
47b548:	str	w1, [x0, #0x10]
47b54c:	b.ne	#0x47b560
47b550:	cmp	w8, #5
47b554:	b.ne	#0x47b560
47b558:	mov	w1, #6
47b55c:	b	#0x47bb6c
47b560:	cbnz	w1, #0x47b53c
47b564:	cmp	w8, #6
47b568:	b.ne	#0x47b53c
47b56c:	mov	w1, #5
47b570:	b	#0x47bb6c
47b574:	stp	x20, x19, [sp, #-0x20]!
47b578:	stp	x29, x30, [sp, #0x10]
47b57c:	add	x29, sp, #0x10
47b580:	adrp	x20, #0x7ab000
47b584:	ldr	x20, [x20, #0x608]
47b588:	ldr	x0, [x20]
47b58c:	cbz	x0, #0x47b5c8
47b590:	ldr	x8, [x0]
47b594:	mov	x19, x1
47b598:	ldr	x8, [x8]
47b59c:	blr	x8
47b5a0:	cbz	x19, #0x47b5b0
47b5a4:	ldr	x0, [x20]
47b5a8:	blr	x19
47b5ac:	b	#0x47b5c4
47b5b0:	adrp	x0, #0x7ab000
47b5b4:	ldr	x0, [x0, #0x610]
47b5b8:	mov	w1, #0xa5
47b5bc:	mov	w2, #0x1df8
47b5c0:	bl	#0x75d050
47b5c4:	str	xzr, [x20]
47b5c8:	ldp	x29, x30, [sp, #0x10]
47b5cc:	ldp	x20, x19, [sp], #0x20
47b5d0:	ret	
47b5d4:	str	x19, [sp, #-0x20]!
47b5d8:	stp	x29, x30, [sp, #0x10]
47b5dc:	add	x29, sp, #0x10
47b5e0:	ldr	w8, [x0, #8]
47b5e4:	and	w9, w1, #1
47b5e8:	strb	w9, [x0, #0x18]
47b5ec:	cmp	w8, #4
47b5f0:	b.ne	#0x47b610
47b5f4:	ldrb	w8, [x0, #0x17]
47b5f8:	mov	x19, x0
47b5fc:	cbz	w8, #0x47b610
47b600:	mov	w1, #5
47b604:	mov	x0, x19
47b608:	bl	#0x47bb6c
47b60c:	strb	wzr, [x19, #0x17]
47b610:	ldp	x29, x30, [sp, #0x10]
47b614:	ldr	x19, [sp], #0x20
47b618:	ret	
47b61c:	str	x21, [sp, #-0x30]!
47b620:	stp	x20, x19, [sp, #0x10]
47b624:	stp	x29, x30, [sp, #0x20]
47b628:	add	x29, sp, #0x20
47b62c:	ldrh	w9, [x0, #0x65c]
47b630:	and	w20, w2, #0xffff
47b634:	mov	x21, x0
47b638:	mov	w19, w1
47b63c:	cmp	w9, w20
47b640:	b.ne	#0x47b650
47b644:	ldr	w8, [x21, #0x658]
47b648:	cmp	w8, w19
47b64c:	b.ls	#0x47b668
47b650:	sub	w8, w20, w9
47b654:	cmp	w8, #1
47b658:	b.ne	#0x47b678
47b65c:	ldr	w8, [x21, #0x658]
47b660:	cmp	w8, w19
47b664:	b.ls	#0x47b678
47b668:	ldr	w9, [x21, #0x664]
47b66c:	sub	w8, w19, w8
47b670:	add	w0, w8, w9
47b674:	b	#0x47b6e0
47b678:	adrp	x8, #0x7aa000
47b67c:	ldr	x8, [x8, #0x7a8]
47b680:	ldrb	w8, [x8]
47b684:	cbz	w8, #0x47b6c0
47b688:	mov	w0, #0x4b
47b68c:	bl	#0x2fd15c
47b690:	tbz	w0, #0, #0x47b6c0
47b694:	adrp	x8, #0x7aa000
47b698:	ldr	x8, [x8, #0x7b0]
47b69c:	ldrh	w5, [x21, #0x65c]
47b6a0:	ldr	w6, [x21, #0x658]
47b6a4:	adrp	x2, #0xd5000
47b6a8:	ldr	x0, [x8]
47b6ac:	add	x2, x2, #0x3a8
47b6b0:	mov	w1, #0x4b
47b6b4:	mov	w3, w19
47b6b8:	mov	w4, w20
47b6bc:	bl	#0x2fe5e4
47b6c0:	adrp	x8, #0x7aa000
47b6c4:	ldr	x8, [x8, #0x7b0]
47b6c8:	adrp	x1, #0xa4000
47b6cc:	add	x1, x1, #0x701
47b6d0:	mov	w2, #0x200
47b6d4:	ldr	x0, [x8]
47b6d8:	bl	#0x2fd008
47b6dc:	mov	w0, wzr
47b6e0:	ldp	x29, x30, [sp, #0x20]
47b6e4:	ldp	x20, x19, [sp, #0x10]
47b6e8:	ldr	x21, [sp], #0x30
47b6ec:	ret	
47b6f0:	str	x21, [sp, #-0x30]!
47b6f4:	stp	x20, x19, [sp, #0x10]
47b6f8:	stp	x29, x30, [sp, #0x20]
47b6fc:	add	x29, sp, #0x20
47b700:	ldr	w9, [x0, #0x664]
47b704:	ldr	w8, [x0, #0x658]
47b708:	mov	x20, x3
47b70c:	mov	w19, w1
47b710:	cmp	w9, w1
47b714:	mov	x21, x2
47b718:	b.ls	#0x47b728
47b71c:	str	w8, [x21]
47b720:	ldrh	w8, [x0, #0x65c]
47b724:	b	#0x47b744
47b728:	sub	w9, w19, w9
47b72c:	add	w8, w9, w8
47b730:	str	w8, [x21]
47b734:	ldr	w9, [x0, #0x658]
47b738:	ldrh	w10, [x0, #0x65c]
47b73c:	cmp	w8, w9
47b740:	cinc	w8, w10, lo
47b744:	strh	w8, [x20]
47b748:	adrp	x8, #0x7aa000
47b74c:	ldr	x8, [x8, #0x7a8]
47b750:	ldrb	w8, [x8]
47b754:	cbz	w8, #0x47b798
47b758:	mov	w0, #0x4f
47b75c:	bl	#0x2fd15c
47b760:	tbz	w0, #0, #0x47b798
47b764:	adrp	x8, #0x7aa000
47b768:	ldr	x8, [x8, #0x7b0]
47b76c:	ldr	w4, [x21]
47b770:	ldrh	w5, [x20]
47b774:	mov	w3, w19
47b778:	ldr	x0, [x8]
47b77c:	ldp	x29, x30, [sp, #0x20]
47b780:	ldp	x20, x19, [sp, #0x10]
47b784:	adrp	x2, #0x6a000
47b788:	add	x2, x2, #0x322
47b78c:	mov	w1, #0x4f
47b790:	ldr	x21, [sp], #0x30
47b794:	b	#0x2fe5e4
47b798:	ldp	x29, x30, [sp, #0x20]
47b79c:	ldp	x20, x19, [sp, #0x10]
47b7a0:	ldr	x21, [sp], #0x30
47b7a4:	ret	
47b7a8:	add	x9, x0, #0x6ac
47b7ac:	str	xzr, [x9]
47b7b0:	add	x9, x0, #0x69c
47b7b4:	movi	v0.2d, #0000000000000000
47b7b8:	str	q0, [x9]
47b7bc:	add	x9, x0, #0x68c
47b7c0:	str	q0, [x9]
47b7c4:	add	x9, x0, #0x67c
47b7c8:	str	q0, [x9]
47b7cc:	mov	w9, #-1
47b7d0:	str	w9, [x0, #0x1d40]
47b7d4:	mov	w9, #0x1d4c
47b7d8:	mov	x8, xzr
47b7dc:	str	wzr, [x0, #0x678]
47b7e0:	strb	wzr, [x0, x9]
47b7e4:	mov	w9, #0x30
47b7e8:	ldr	x10, [x0, #0x1d38]
47b7ec:	subs	x9, x9, #1
47b7f0:	add	x10, x10, x8
47b7f4:	add	x8, x8, #0x78
47b7f8:	strb	wzr, [x10]
47b7fc:	str	wzr, [x10, #4]
47b800:	b.ne	#0x47b7e8
47b804:	ret	
47b808:	ldrh	w8, [x0, #0x26]
47b80c:	add	w9, w8, #1
