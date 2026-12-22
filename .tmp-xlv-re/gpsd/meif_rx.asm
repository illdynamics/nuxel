47a300:	bl	#0x2e7d4c
47a304:	ldr	x0, [x19, #8]
47a308:	mov	w1, #1
47a30c:	ldr	x8, [x0]
47a310:	ldr	x8, [x8, #0x20]
47a314:	blr	x8
47a318:	ldr	x0, [x19, #0x10]
47a31c:	mov	x1, x20
47a320:	ldr	x8, [x0]
47a324:	ldr	x8, [x8, #0xf8]
47a328:	blr	x8
47a32c:	ldr	x0, [x19, #8]
47a330:	mov	w1, #0x121b
47a334:	bl	#0x2e8ad4
47a338:	ldr	x0, [x19, #8]
47a33c:	mov	w1, #1
47a340:	ldr	x8, [x0]
47a344:	ldr	x8, [x8, #0x20]
47a348:	blr	x8
47a34c:	b	#0x47a37c
47a350:	ldr	x0, [x19, #8]
47a354:	mov	x1, x20
47a358:	bl	#0x2e5eb0
47a35c:	ldr	x0, [x19, #0x10]
47a360:	mov	x1, x20
47a364:	ldr	x8, [x0]
47a368:	ldr	x8, [x8, #0xf8]
47a36c:	blr	x8
47a370:	ldr	x0, [x19, #8]
47a374:	mov	w1, #0x921b
47a378:	bl	#0x2ce8ac
47a37c:	ldr	x8, [x22, #0x28]
47a380:	ldur	x9, [x29, #-0x28]
47a384:	cmp	x8, x9
47a388:	b.ne	#0x47a3a0
47a38c:	ldp	x29, x30, [sp, #0x60]
47a390:	ldp	x20, x19, [sp, #0x50]
47a394:	ldp	x22, x21, [sp, #0x40]
47a398:	add	sp, sp, #0x70
47a39c:	ret	
47a3a0:	bl	#0x75cd40
47a3a4:	ldr	x0, [x0, #0x10]
47a3a8:	ldr	x8, [x0]
47a3ac:	ldr	x1, [x8, #0x90]
47a3b0:	br	x1
47a3b4:	stp	x24, x23, [sp, #-0x40]!
47a3b8:	stp	x22, x21, [sp, #0x10]
47a3bc:	stp	x20, x19, [sp, #0x20]
47a3c0:	stp	x29, x30, [sp, #0x30]
47a3c4:	add	x29, sp, #0x30
47a3c8:	mov	x19, x3
47a3cc:	mov	x20, x2
47a3d0:	mov	x21, x1
47a3d4:	mov	x22, x0
47a3d8:	cbz	x2, #0x47a444
47a3dc:	cbnz	x19, #0x47a3fc
47a3e0:	adrp	x8, #0x7aa000
47a3e4:	ldr	x8, [x8, #0x7b0]
47a3e8:	adrp	x1, #0xa4000
47a3ec:	add	x1, x1, #0x701
47a3f0:	mov	w2, #0x26
47a3f4:	ldr	x0, [x8]
47a3f8:	bl	#0x2fd008
47a3fc:	ldr	x8, [x20]
47a400:	mov	x0, x20
47a404:	ldr	x8, [x8, #0x58]
47a408:	blr	x8
47a40c:	adrp	x24, #0x7ab000
47a410:	ldr	x24, [x24, #0x608]
47a414:	ldr	x23, [x24]
47a418:	cbnz	x23, #0x47a49c
47a41c:	cbz	x0, #0x47a468
47a420:	adrp	x8, #0x7aa000
47a424:	ldr	x8, [x8, #0x7b0]
47a428:	adrp	x1, #0xa4000
47a42c:	add	x1, x1, #0x701
47a430:	mov	w2, #0x3a
47a434:	ldr	x0, [x8]
47a438:	bl	#0x2fd008
47a43c:	ldr	x23, [x24]
47a440:	b	#0x47a49c
47a444:	adrp	x8, #0x7aa000
47a448:	ldr	x8, [x8, #0x7b0]
47a44c:	adrp	x1, #0xa4000
47a450:	add	x1, x1, #0x701
47a454:	mov	w2, #0x25
47a458:	ldr	x0, [x8]
47a45c:	bl	#0x2fd008
47a460:	cbnz	x19, #0x47a3fc
47a464:	b	#0x47a3e0
47a468:	adrp	x23, #0x7ab000
47a46c:	ldr	x23, [x23, #0x610]
47a470:	mov	w1, #0xa5
47a474:	mov	w2, #0x1df8
47a478:	mov	x0, x23
47a47c:	bl	#0x75d050
47a480:	mov	x0, x23
47a484:	mov	x1, x22
47a488:	mov	x2, x21
47a48c:	mov	x3, x20
47a490:	mov	x4, x19
47a494:	bl	#0x47a4b4
47a498:	str	x23, [x24]
47a49c:	ldp	x29, x30, [sp, #0x30]
47a4a0:	ldp	x20, x19, [sp, #0x20]
47a4a4:	ldp	x22, x21, [sp, #0x10]
47a4a8:	mov	x0, x23
47a4ac:	ldp	x24, x23, [sp], #0x40
47a4b0:	ret	
47a4b4:	str	x21, [sp, #-0x30]!
47a4b8:	stp	x20, x19, [sp, #0x10]
47a4bc:	stp	x29, x30, [sp, #0x20]
47a4c0:	add	x29, sp, #0x20
47a4c4:	adrp	x8, #0x7ab000
47a4c8:	adrp	x9, #0xe3000
47a4cc:	ldr	x8, [x8, #0x618]
47a4d0:	ldr	d0, [x9, #0xd58]
47a4d4:	mov	x19, x0
47a4d8:	str	x1, [x0, #0x638]
47a4dc:	str	wzr, [x0, #0x20]
47a4e0:	strb	wzr, [x0, #0x24]
47a4e4:	strh	wzr, [x0, #0x26]
47a4e8:	strh	wzr, [x0, #0x630]
47a4ec:	str	wzr, [x0, #0x634]
47a4f0:	stur	xzr, [x0, #0x16]
47a4f4:	str	xzr, [x0, #0x10]
47a4f8:	str	x2, [x0, #0x640]
47a4fc:	str	x3, [x0, #0x648]
47a500:	str	x4, [x0, #0x650]
47a504:	str	wzr, [x0, #0x658]
47a508:	strh	wzr, [x0, #0x65c]
47a50c:	add	x0, x0, #0x678
47a510:	str	d0, [x19, #8]
47a514:	movi	v0.2d, #0000000000000000
47a518:	add	x8, x8, #0x10
47a51c:	mov	x20, x2
47a520:	str	q0, [x19, #0x660]
47a524:	str	x8, [x19]
47a528:	str	wzr, [x19, #0x670]
47a52c:	bl	#0x324518
47a530:	mov	w8, #0x1d50
47a534:	add	x21, x19, x8
47a538:	mov	x0, x21
47a53c:	mov	x1, x19
47a540:	bl	#0x47d490
47a544:	ldr	x8, [x20]
47a548:	mov	x0, x20
47a54c:	mov	x1, x21
47a550:	ldr	x8, [x8, #0xf0]
47a554:	blr	x8
47a558:	movi	v0.2d, #0000000000000000
47a55c:	str	xzr, [x19, #0x1d90]
47a560:	str	q0, [x19, #0x1d80]
47a564:	str	q0, [x19, #0x1d70]
47a568:	str	q0, [x19, #0x1d60]
47a56c:	adrp	x8, #0x7aa000
47a570:	ldr	x8, [x8, #0x7a8]
47a574:	ldrb	w8, [x8]
47a578:	cbz	w8, #0x47a5a4
47a57c:	mov	w0, #0x4f
47a580:	bl	#0x2fd15c
47a584:	tbz	w0, #0, #0x47a5a4
47a588:	adrp	x8, #0x7aa000
47a58c:	ldr	x8, [x8, #0x7b0]
47a590:	adrp	x2, #0x9b000
47a594:	add	x2, x2, #0x687
47a598:	mov	w1, #0x4f
47a59c:	ldr	x0, [x8]
47a5a0:	bl	#0x2fe5e4
47a5a4:	movi	v0.2d, #0xffffffffffffffff
47a5a8:	mov	w8, #0x1de8
47a5ac:	mov	w9, #0x1dd8
47a5b0:	mov	w10, #0x1dc8
47a5b4:	mov	w11, #0x1db8
47a5b8:	mov	w12, #0x1da8
47a5bc:	mov	w13, #0x1d98
47a5c0:	str	q0, [x19, x8]
47a5c4:	str	q0, [x19, x9]
47a5c8:	str	q0, [x19, x10]
47a5cc:	str	q0, [x19, x11]
47a5d0:	str	q0, [x19, x12]
47a5d4:	str	q0, [x19, x13]
47a5d8:	ldp	x29, x30, [sp, #0x20]
47a5dc:	ldp	x20, x19, [sp, #0x10]
47a5e0:	ldr	x21, [sp], #0x30
47a5e4:	ret	
47a5e8:	adrp	x9, #0x7ab000
47a5ec:	ldr	x8, [x0, #0x640]
47a5f0:	ldr	x9, [x9, #0x618]
47a5f4:	mov	x1, xzr
47a5f8:	add	x9, x9, #0x10
47a5fc:	str	x9, [x0]
47a600:	ldr	x9, [x8]
47a604:	mov	x0, x8
47a608:	ldr	x2, [x9, #0xf0]
47a60c:	br	x2
47a610:	str	x19, [sp, #-0x20]!
47a614:	stp	x29, x30, [sp, #0x10]
47a618:	add	x29, sp, #0x10
47a61c:	mov	x19, x0
47a620:	bl	#0x47a674
47a624:	adrp	x8, #0x7aa000
47a628:	ldr	x8, [x8, #0x7a8]
47a62c:	ldrb	w8, [x8]
47a630:	cbz	w8, #0x47a668
47a634:	mov	w0, #0xe
47a638:	bl	#0x2fd15c
47a63c:	tbz	w0, #0, #0x47a668
47a640:	adrp	x8, #0x7aa000
47a644:	ldr	x8, [x8, #0x7b0]
47a648:	ldrb	w3, [x19, #0x26]
47a64c:	ldp	x29, x30, [sp, #0x10]
47a650:	adrp	x2, #0xa4000
47a654:	ldr	x0, [x8]
47a658:	add	x2, x2, #0x7b6
47a65c:	mov	w1, #0xe
47a660:	ldr	x19, [sp], #0x20
47a664:	b	#0x2fe5e4
47a668:	ldp	x29, x30, [sp, #0x10]
47a66c:	ldr	x19, [sp], #0x20
47a670:	ret	
47a674:	stp	x28, x27, [sp, #-0x60]!
47a678:	stp	x26, x25, [sp, #0x10]
47a67c:	stp	x24, x23, [sp, #0x20]
47a680:	stp	x22, x21, [sp, #0x30]
47a684:	stp	x20, x19, [sp, #0x40]
47a688:	stp	x29, x30, [sp, #0x50]
47a68c:	add	x29, sp, #0x50
47a690:	sub	sp, sp, #0x810
47a694:	mrs	x22, tpidr_el0
47a698:	ldr	x8, [x22, #0x28]
47a69c:	mov	x19, x0
47a6a0:	tst	w2, #0xffff
47a6a4:	mov	w9, #0x93a5
47a6a8:	stur	x8, [x29, #-0x60]
47a6ac:	strh	w9, [sp]
47a6b0:	b.eq	#0x47a810
47a6b4:	adrp	x24, #0x7aa000
47a6b8:	adrp	x23, #0x7aa000
47a6bc:	ldr	x24, [x24, #0x7a8]
47a6c0:	ldr	x23, [x23, #0x7b0]
47a6c4:	adrp	x21, #0xb6000
47a6c8:	mov	x20, x1
47a6cc:	and	x25, x2, #0xffff
47a6d0:	mov	w8, #2
47a6d4:	mov	x26, sp
47a6d8:	add	x21, x21, #0x5d9
47a6dc:	mov	w27, #0xa5
47a6e0:	ldrb	w9, [x20]
47a6e4:	add	w10, w8, #1
47a6e8:	cmp	w10, #0x800
47a6ec:	strb	w9, [x26, w8, uxtw]
47a6f0:	mov	w8, w10
47a6f4:	b.ne	#0x47a73c
47a6f8:	ldr	x0, [x19, #0x648]
47a6fc:	mov	x1, sp
47a700:	mov	w2, #0x800
47a704:	ldr	x8, [x0]
47a708:	ldr	x8, [x8, #0x10]
47a70c:	blr	x8
47a710:	ldrb	w8, [x24]
47a714:	cbz	w8, #0x47a73c
47a718:	mov	w0, #0x4f
47a71c:	bl	#0x2fd15c
47a720:	tbz	w0, #0, #0x47a738
47a724:	ldr	x0, [x23]
47a728:	mov	w1, #0x4f
47a72c:	mov	w3, #0x800
47a730:	mov	x2, x21
47a734:	bl	#0x2fe5e4
47a738:	mov	w8, wzr
47a73c:	ldrb	w9, [x20]
47a740:	cmp	w9, #0xa5
47a744:	b.ne	#0x47a7a0
47a748:	add	w9, w8, #1
47a74c:	cmp	w9, #0x800
47a750:	strb	w27, [x26, w8, uxtw]
47a754:	mov	w8, w9
47a758:	b.ne	#0x47a7a0
47a75c:	ldr	x0, [x19, #0x648]
47a760:	mov	x1, sp
47a764:	mov	w2, #0x800
47a768:	ldr	x8, [x0]
47a76c:	ldr	x8, [x8, #0x10]
47a770:	blr	x8
47a774:	ldrb	w8, [x24]
47a778:	cbz	w8, #0x47a7a0
47a77c:	mov	w0, #0x4f
47a780:	bl	#0x2fd15c
47a784:	tbz	w0, #0, #0x47a79c
47a788:	ldr	x0, [x23]
47a78c:	mov	w1, #0x4f
47a790:	mov	w3, #0x800
47a794:	mov	x2, x21
47a798:	bl	#0x2fe5e4
47a79c:	mov	w8, wzr
47a7a0:	subs	x25, x25, #1
47a7a4:	add	x20, x20, #1
47a7a8:	b.ne	#0x47a6e0
47a7ac:	add	w9, w8, #1
47a7b0:	mov	x10, sp
47a7b4:	mov	w11, #0xa5
47a7b8:	cmp	w9, #0x800
47a7bc:	strb	w11, [x10, w8, uxtw]
47a7c0:	b.ne	#0x47a81c
47a7c4:	ldr	x0, [x19, #0x648]
47a7c8:	mov	x1, sp
47a7cc:	mov	w2, #0x800
47a7d0:	ldr	x8, [x0]
47a7d4:	ldr	x8, [x8, #0x10]
47a7d8:	blr	x8
47a7dc:	ldrb	w8, [x24]
47a7e0:	cbz	w8, #0x47a808
47a7e4:	mov	w0, #0x4f
47a7e8:	bl	#0x2fd15c
47a7ec:	tbz	w0, #0, #0x47a808
47a7f0:	ldr	x0, [x23]
47a7f4:	adrp	x2, #0xb6000
47a7f8:	add	x2, x2, #0x5d9
47a7fc:	mov	w1, #0x4f
47a800:	mov	w3, #0x800
47a804:	bl	#0x2fe5e4
47a808:	mov	w9, wzr
47a80c:	b	#0x47a81c
47a810:	mov	w8, #0xa5
47a814:	strb	w8, [sp, #2]
47a818:	mov	w9, #3
47a81c:	mov	x8, sp
47a820:	mov	w10, #0x68
47a824:	strb	w10, [x8, w9, uxtw]
47a828:	ldr	x0, [x19, #0x648]
47a82c:	add	w19, w9, #1
47a830:	mov	x1, sp
47a834:	mov	w2, w19
47a838:	ldr	x8, [x0]
47a83c:	ldr	x8, [x8, #0x10]
47a840:	blr	x8
47a844:	adrp	x8, #0x7aa000
47a848:	ldr	x8, [x8, #0x7a8]
47a84c:	ldrb	w8, [x8]
47a850:	cbz	w8, #0x47a880
47a854:	mov	w0, #0x4f
47a858:	bl	#0x2fd15c
47a85c:	tbz	w0, #0, #0x47a880
47a860:	adrp	x8, #0x7aa000
47a864:	ldr	x8, [x8, #0x7b0]
47a868:	adrp	x2, #0xb6000
47a86c:	add	x2, x2, #0x5d9
47a870:	mov	w1, #0x4f
47a874:	ldr	x0, [x8]
47a878:	mov	w3, w19
47a87c:	bl	#0x2fe5e4
47a880:	ldr	x8, [x22, #0x28]
47a884:	ldur	x9, [x29, #-0x60]
47a888:	cmp	x8, x9
47a88c:	b.ne	#0x47a8b0
47a890:	add	sp, sp, #0x810
47a894:	ldp	x29, x30, [sp, #0x50]
47a898:	ldp	x20, x19, [sp, #0x40]
47a89c:	ldp	x22, x21, [sp, #0x30]
47a8a0:	ldp	x24, x23, [sp, #0x20]
47a8a4:	ldp	x26, x25, [sp, #0x10]
47a8a8:	ldp	x28, x27, [sp], #0x60
47a8ac:	ret	
47a8b0:	bl	#0x75cd40
47a8b4:	str	x23, [sp, #-0x40]!
47a8b8:	stp	x22, x21, [sp, #0x10]
47a8bc:	stp	x20, x19, [sp, #0x20]
47a8c0:	stp	x29, x30, [sp, #0x30]
47a8c4:	add	x29, sp, #0x30
47a8c8:	adrp	x8, #0x7aa000
47a8cc:	ldr	x8, [x8, #0x7a8]
47a8d0:	ldrb	w8, [x8]
47a8d4:	cbz	w8, #0x47a938
47a8d8:	mov	w0, #0x4f
47a8dc:	mov	w20, w5
47a8e0:	mov	w22, w4
47a8e4:	mov	w23, w3
47a8e8:	mov	w19, w2
47a8ec:	mov	w21, w1
47a8f0:	bl	#0x2fd15c
47a8f4:	tbz	w0, #0, #0x47a938
47a8f8:	adrp	x8, #0x7aa000
47a8fc:	ldr	x8, [x8, #0x7b0]
47a900:	and	w6, w22, #0xff
47a904:	and	w7, w20, #1
47a908:	mov	w3, w21
47a90c:	ldr	x0, [x8]
47a910:	mov	w4, w19
47a914:	ldp	x29, x30, [sp, #0x30]
47a918:	ldp	x20, x19, [sp, #0x20]
47a91c:	ldp	x22, x21, [sp, #0x10]
47a920:	adrp	x2, #0xad000
47a924:	and	w5, w23, #0xffff
47a928:	add	x2, x2, #0x2ba
47a92c:	mov	w1, #0x4f
47a930:	ldr	x23, [sp], #0x40
47a934:	b	#0x2fe5e4
47a938:	ldp	x29, x30, [sp, #0x30]
47a93c:	ldp	x20, x19, [sp, #0x20]
47a940:	ldp	x22, x21, [sp, #0x10]
47a944:	ldr	x23, [sp], #0x40
47a948:	ret	
47a94c:	str	x27, [sp, #-0x60]!
47a950:	stp	x26, x25, [sp, #0x10]
47a954:	stp	x24, x23, [sp, #0x20]
47a958:	stp	x22, x21, [sp, #0x30]
47a95c:	stp	x20, x19, [sp, #0x40]
47a960:	stp	x29, x30, [sp, #0x50]
47a964:	add	x29, sp, #0x50
47a968:	adrp	x8, #0x7aa000
47a96c:	ldr	x8, [x8, #0x7a8]
47a970:	mov	w22, w2
47a974:	mov	x19, x1
47a978:	mov	x20, x0
47a97c:	ldrb	w8, [x8]
47a980:	cbz	w8, #0x47a9b0
47a984:	mov	w0, #0xe
47a988:	bl	#0x2fd15c
47a98c:	tbz	w0, #0, #0x47a9b0
47a990:	adrp	x8, #0x7aa000
47a994:	ldr	x8, [x8, #0x7b0]
47a998:	adrp	x2, #0xbb000
47a99c:	sxth	w3, w22
47a9a0:	add	x2, x2, #0x240
47a9a4:	ldr	x0, [x8]
47a9a8:	mov	w1, #0xe
47a9ac:	bl	#0x2fe5e4
47a9b0:	tst	w22, #0xffff
47a9b4:	b.eq	#0x47aadc
47a9b8:	adrp	x23, #0x154000
47a9bc:	add	x21, x20, #0x2c
47a9c0:	and	x22, x22, #0xffff
47a9c4:	add	x23, x23, #0xbb8
47a9c8:	mov	w24, #3
47a9cc:	mov	w25, #0xa5
47a9d0:	mov	w26, #2
47a9d4:	mov	w27, #1
47a9d8:	b	#0x47a9e8
47a9dc:	add	w8, w8, #1
47a9e0:	strh	w8, [x20, #0x630]
47a9e4:	b	#0x47aa7c
47a9e8:	ldr	w8, [x20, #0x634]
47a9ec:	cmp	w8, #3
47a9f0:	b.hi	#0x47aad0
47a9f4:	adr	x9, #0x47aa04
47a9f8:	ldrb	w10, [x23, x8]
47a9fc:	add	x9, x9, x10, lsl #2
47aa00:	br	x9
47aa04:	ldrb	w8, [x19]
47aa08:	cmp	w8, #0xa5
47aa0c:	b.ne	#0x47aad0
47aa10:	str	w24, [x20, #0x634]
47aa14:	b	#0x47aa48
47aa18:	ldrb	w8, [x19]
47aa1c:	cmp	w8, #0xa5
47aa20:	b.eq	#0x47aaac
47aa24:	cmp	w8, #0x93
47aa28:	b.eq	#0x47aa78
47aa2c:	cmp	w8, #0x68
47aa30:	b.ne	#0x47aa44
47aa34:	ldrh	w2, [x20, #0x630]
47aa38:	mov	x0, x20
47aa3c:	mov	x1, x21
47aa40:	bl	#0x47aaf8
47aa44:	str	wzr, [x20, #0x634]
47aa48:	strh	wzr, [x20, #0x630]
47aa4c:	b	#0x47aad0
47aa50:	ldrb	w8, [x19]
47aa54:	cmp	w8, #0xa5
47aa58:	b.ne	#0x47aa84
47aa5c:	str	w27, [x20, #0x634]
47aa60:	b	#0x47aad0
47aa64:	ldrb	w8, [x19]
47aa68:	cmp	w8, #0xa5
47aa6c:	b.eq	#0x47aad0
47aa70:	cmp	w8, #0x93
47aa74:	b.ne	#0x47aaa0
47aa78:	strh	wzr, [x20, #0x630]
47aa7c:	str	w26, [x20, #0x634]
47aa80:	b	#0x47aad0
47aa84:	ldrsh	x9, [x20, #0x630]
47aa88:	cmp	x9, #0x603
47aa8c:	b.hi	#0x47aac8
47aa90:	add	w10, w9, #1
47aa94:	strh	w10, [x20, #0x630]
47aa98:	strb	w8, [x21, x9]
47aa9c:	b	#0x47aad0
47aaa0:	strh	wzr, [x20, #0x630]
47aaa4:	str	wzr, [x20, #0x634]
47aaa8:	b	#0x47aad0
47aaac:	ldrsh	x8, [x20, #0x630]
47aab0:	cmp	x8, #0x603
47aab4:	b.hi	#0x47a9dc
47aab8:	add	w9, w8, #1
47aabc:	strh	w9, [x20, #0x630]
47aac0:	strb	w25, [x21, x8]
47aac4:	b	#0x47aa7c
47aac8:	add	w8, w9, #1
47aacc:	strh	w8, [x20, #0x630]
47aad0:	subs	x22, x22, #1
47aad4:	add	x19, x19, #1
47aad8:	b.ne	#0x47a9e8
47aadc:	ldp	x29, x30, [sp, #0x50]
47aae0:	ldp	x20, x19, [sp, #0x40]
47aae4:	ldp	x22, x21, [sp, #0x30]
47aae8:	ldp	x24, x23, [sp, #0x20]
47aaec:	ldp	x26, x25, [sp, #0x10]
47aaf0:	ldr	x27, [sp], #0x60
47aaf4:	ret	
47aaf8:	stp	x24, x23, [sp, #-0x40]!
47aafc:	stp	x22, x21, [sp, #0x10]
47ab00:	stp	x20, x19, [sp, #0x20]
47ab04:	stp	x29, x30, [sp, #0x30]
47ab08:	add	x29, sp, #0x30
47ab0c:	mov	x19, x1
47ab10:	sxth	w22, w2
47ab14:	tbnz	w22, #0, #0x47ab58
47ab18:	sub	w9, w22, #2
47ab1c:	mov	w20, w2
47ab20:	mov	x21, x0
47ab24:	cmp	w9, #1
47ab28:	b.lt	#0x47abb0
47ab2c:	mov	w8, wzr
47ab30:	sub	w10, w22, #3
47ab34:	mov	x11, x19
47ab38:	ldrb	w12, [x11], #1
47ab3c:	subs	w9, w9, #1
47ab40:	add	w8, w8, w12
47ab44:	and	w8, w8, #0xffff
47ab48:	b.ne	#0x47ab38
47ab4c:	add	x9, x19, x10
47ab50:	add	x9, x9, #1
47ab54:	b	#0x47abb8
47ab58:	adrp	x8, #0x7aa000
47ab5c:	ldr	x8, [x8, #0x7a8]
47ab60:	ldrb	w8, [x8]
47ab64:	cbz	w8, #0x47ab98
47ab68:	mov	w0, #0x4b
47ab6c:	bl	#0x2fd15c
47ab70:	tbz	w0, #0, #0x47ab98
47ab74:	adrp	x8, #0x7aa000
47ab78:	ldr	x8, [x8, #0x7b0]
47ab7c:	ldrh	w3, [x19]
47ab80:	adrp	x2, #0x85000
47ab84:	add	x2, x2, #0x453
47ab88:	ldr	x0, [x8]
47ab8c:	mov	w1, #0x4b
47ab90:	mov	w4, w22
47ab94:	bl	#0x2fe5e4
47ab98:	adrp	x8, #0x7aa000
47ab9c:	ldr	x8, [x8, #0x7b0]
47aba0:	adrp	x1, #0xa4000
47aba4:	add	x1, x1, #0x701
47aba8:	mov	w2, #0x10c
47abac:	b	#0x47adcc
47abb0:	mov	w8, wzr
47abb4:	mov	x9, x19
47abb8:	adrp	x23, #0x7aa000
47abbc:	ldrh	w10, [x9]
47abc0:	ldr	x23, [x23, #0x7a8]
47abc4:	cmp	w8, w10
47abc8:	ldrb	w9, [x23]
47abcc:	b.ne	#0x47ad84
47abd0:	cbz	w9, #0x47ac10
47abd4:	mov	w0, #0x4f
47abd8:	bl	#0x2fd15c
47abdc:	tbz	w0, #0, #0x47ac10
47abe0:	adrp	x8, #0x7aa000
47abe4:	ldr	x8, [x8, #0x7b0]
47abe8:	ldrh	w0, [x19]
47abec:	ldr	x22, [x8]
47abf0:	bl	#0x47b180
47abf4:	ldrh	w4, [x19, #2]
47abf8:	adrp	x2, #0x92000
47abfc:	mov	x3, x0
47ac00:	add	x2, x2, #0x502
47ac04:	mov	w1, #0x4f
47ac08:	mov	x0, x22
47ac0c:	bl	#0x2fe5e4
47ac10:	ldrh	w8, [x19, #4]
47ac14:	adrp	x22, #0x760000
47ac18:	strb	w8, [x21, #0x28]
47ac1c:	ldr	w9, [x22, #0x568]
47ac20:	cmp	w9, #0x100
47ac24:	b.eq	#0x47ac48
47ac28:	and	w8, w8, #0xff
47ac2c:	add	w9, w9, #1
47ac30:	cmp	w8, w9, uxtb
47ac34:	b.eq	#0x47ac48
47ac38:	adrp	x8, #0x957000
47ac3c:	ldr	w9, [x8, #0xa08]
47ac40:	add	w9, w9, #1
47ac44:	str	w9, [x8, #0xa08]
47ac48:	ldrb	w8, [x23]
47ac4c:	ldrh	w24, [x19, #4]
47ac50:	cbz	w8, #0x47ac94
47ac54:	mov	w0, #0xe
47ac58:	bl	#0x2fd15c
47ac5c:	tbz	w0, #0, #0x47ac94
47ac60:	adrp	x8, #0x7aa000
47ac64:	ldr	x8, [x8, #0x7b0]
47ac68:	adrp	x9, #0x957000
47ac6c:	ldrb	w3, [x21, #0x28]
47ac70:	ldrb	w5, [x22, #0x568]
47ac74:	ldr	x0, [x8]
47ac78:	ldr	w4, [x9, #0xa08]
47ac7c:	ldrh	w7, [x19]
47ac80:	adrp	x2, #0x9b000
47ac84:	lsr	w6, w24, #8
47ac88:	add	x2, x2, #0x69f
47ac8c:	mov	w1, #0xe
47ac90:	bl	#0x2fe5e4
47ac94:	ldrb	w8, [x21, #0x28]
47ac98:	str	w8, [x22, #0x568]
47ac9c:	ldrb	w8, [x21, #0x1c]
47aca0:	cbz	w8, #0x47acc8
47aca4:	ldrb	w8, [x21, #0x24]
47aca8:	cmp	w8, w24, lsr #8
47acac:	b.hi	#0x47acc8
47acb0:	ldrb	w8, [x21, #0x1d]
47acb4:	cbnz	w8, #0x47acc8
47acb8:	ldr	w8, [x21, #0x660]
47acbc:	mov	w9, #1
47acc0:	strb	w9, [x21, #0x1d]
47acc4:	str	w8, [x21, #0x20]
47acc8:	ldrb	w8, [x21, #0x1d]
47accc:	cbz	w8, #0x47adf8
47acd0:	ldr	w8, [x21, #0x660]
47acd4:	ldr	w9, [x21, #0x20]
47acd8:	sub	w8, w8, w9
47acdc:	cmp	w8, #0x5dd
47ace0:	b.lo	#0x47adf8
47ace4:	ldrh	w8, [x19]
47ace8:	cmp	w8, #0xd
47acec:	b.ls	#0x47ade4
47acf0:	mov	w9, #-0x8100
47acf4:	add	w9, w8, w9
47acf8:	cmp	w9, #4
47acfc:	b.hi	#0x47ad08
47ad00:	cmp	w9, #2
47ad04:	b.ne	#0x47adf8
47ad08:	mov	w9, #-0x81a0
47ad0c:	add	w8, w8, w9
47ad10:	cmp	w8, #0x30
47ad14:	b.hi	#0x47ad30
47ad18:	mov	w9, #1
47ad1c:	lsl	x8, x9, x8
47ad20:	mov	x9, #3
47ad24:	movk	x9, #1, lsl #48
47ad28:	tst	x8, x9
47ad2c:	b.ne	#0x47adf8
47ad30:	ldrb	w8, [x23]
47ad34:	cbz	w8, #0x47ad64
47ad38:	mov	w0, #0xe
47ad3c:	bl	#0x2fd15c
47ad40:	tbz	w0, #0, #0x47ad64
47ad44:	adrp	x8, #0x7aa000
47ad48:	ldr	x8, [x8, #0x7b0]
47ad4c:	ldrh	w3, [x19]
47ad50:	adrp	x2, #0xd1000
47ad54:	add	x2, x2, #0x162
47ad58:	ldr	x0, [x8]
47ad5c:	mov	w1, #0xe
47ad60:	bl	#0x2fe5e4
47ad64:	adrp	x8, #0x7aa000
47ad68:	ldr	x8, [x8, #0x7b0]
47ad6c:	adrp	x1, #0xa4000
47ad70:	add	x1, x1, #0x701
47ad74:	mov	w2, #0x14b
47ad78:	ldr	x0, [x8]
47ad7c:	bl	#0x2fd008
47ad80:	b	#0x47adf8
47ad84:	cbz	w9, #0x47adb8
47ad88:	mov	w0, #0x4b
47ad8c:	bl	#0x2fd15c
47ad90:	tbz	w0, #0, #0x47adb8
47ad94:	adrp	x8, #0x7aa000
47ad98:	ldr	x8, [x8, #0x7b0]
47ad9c:	ldrh	w3, [x19]
47ada0:	adrp	x2, #0xa4000
47ada4:	add	x2, x2, #0x7c5
47ada8:	ldr	x0, [x8]
47adac:	mov	w1, #0x4b
47adb0:	mov	w4, w22
47adb4:	bl	#0x2fe5e4
47adb8:	adrp	x8, #0x7aa000
47adbc:	ldr	x8, [x8, #0x7b0]
47adc0:	adrp	x1, #0xa4000
47adc4:	add	x1, x1, #0x701
47adc8:	mov	w2, #0x113
47adcc:	ldr	x0, [x8]
47add0:	ldp	x29, x30, [sp, #0x30]
47add4:	ldp	x20, x19, [sp, #0x20]
47add8:	ldp	x22, x21, [sp, #0x10]
47addc:	ldp	x24, x23, [sp], #0x40
47ade0:	b	#0x2fd008
47ade4:	mov	w9, #1
47ade8:	lsl	w9, w9, w8
47adec:	mov	w10, #0x2007
47adf0:	tst	w9, w10
47adf4:	b.eq	#0x47acf0
47adf8:	ldrh	w8, [x19]
47adfc:	mov	w9, #0x8003
47ae00:	cmp	w8, w9
47ae04:	b.gt	#0x47ae48
47ae08:	cmp	w8, #0x16
47ae0c:	b.hi	#0x47af18
47ae10:	adrp	x9, #0x154000
47ae14:	add	x9, x9, #0xbbc
47ae18:	adr	x10, #0x47ae28
47ae1c:	ldrb	w11, [x9, x8]
47ae20:	add	x10, x10, x11, lsl #2
47ae24:	br	x10
47ae28:	mov	x0, x21
47ae2c:	mov	x1, x19
47ae30:	mov	w2, w20
47ae34:	ldp	x29, x30, [sp, #0x30]
47ae38:	ldp	x20, x19, [sp, #0x20]
47ae3c:	ldp	x22, x21, [sp, #0x10]
47ae40:	ldp	x24, x23, [sp], #0x40
47ae44:	b	#0x47eca4
47ae48:	mov	w9, #0x819f
47ae4c:	cmp	w8, w9
47ae50:	b.gt	#0x47ae9c
47ae54:	mov	w9, #-0x8100
47ae58:	add	w9, w8, w9
47ae5c:	cmp	w9, #4
47ae60:	b.hi	#0x47af3c
47ae64:	adrp	x8, #0x154000
47ae68:	add	x8, x8, #0xbd3
47ae6c:	adr	x10, #0x47ae7c
47ae70:	ldrb	w11, [x8, x9]
47ae74:	add	x10, x10, x11, lsl #2
47ae78:	br	x10
47ae7c:	mov	x0, x21
47ae80:	mov	x1, x19
47ae84:	mov	w2, w20
47ae88:	ldp	x29, x30, [sp, #0x30]
47ae8c:	ldp	x20, x19, [sp, #0x20]
47ae90:	ldp	x22, x21, [sp, #0x10]
47ae94:	ldp	x24, x23, [sp], #0x40
47ae98:	b	#0x48025c
47ae9c:	mov	w9, #0x81a1
47aea0:	cmp	w8, w9
47aea4:	b.gt	#0x47aee0
47aea8:	mov	w9, #0x81a0
47aeac:	cmp	w8, w9
47aeb0:	b.eq	#0x47afe8
47aeb4:	mov	w9, #0x81a1
47aeb8:	cmp	w8, w9
47aebc:	b.ne	#0x47b008
47aec0:	mov	x0, x21
47aec4:	mov	x1, x19
47aec8:	mov	w2, w20
47aecc:	ldp	x29, x30, [sp, #0x30]
47aed0:	ldp	x20, x19, [sp, #0x20]
47aed4:	ldp	x22, x21, [sp, #0x10]
47aed8:	ldp	x24, x23, [sp], #0x40
47aedc:	b	#0x4805ec
47aee0:	mov	w9, #0x81a2
47aee4:	cmp	w8, w9
47aee8:	b.eq	#0x47af28
47aeec:	mov	w9, #0x81d0
47aef0:	cmp	w8, w9
47aef4:	b.ne	#0x47b008
47aef8:	mov	x0, x21
47aefc:	mov	x1, x19
47af00:	mov	w2, w20
47af04:	ldp	x29, x30, [sp, #0x30]
47af08:	ldp	x20, x19, [sp, #0x20]
47af0c:	ldp	x22, x21, [sp, #0x10]
47af10:	ldp	x24, x23, [sp], #0x40
47af14:	b	#0x48066c
47af18:	mov	w9, #-0x8001
47af1c:	add	w8, w8, w9
47af20:	cmp	w8, #2
47af24:	b.hs	#0x47b008
47af28:	ldp	x29, x30, [sp, #0x30]
47af2c:	ldp	x20, x19, [sp, #0x20]
47af30:	ldp	x22, x21, [sp, #0x10]
47af34:	ldp	x24, x23, [sp], #0x40
47af38:	ret	
47af3c:	mov	w9, #0x8004
47af40:	cmp	w8, w9
47af44:	b.ne	#0x47b008
47af48:	mov	x0, x21
47af4c:	mov	x1, x19
47af50:	mov	w2, w20
47af54:	ldp	x29, x30, [sp, #0x30]
47af58:	ldp	x20, x19, [sp, #0x20]
47af5c:	ldp	x22, x21, [sp, #0x10]
47af60:	ldp	x24, x23, [sp], #0x40
47af64:	b	#0x4801bc
47af68:	mov	x0, x21
47af6c:	mov	x1, x19
47af70:	mov	w2, w20
47af74:	ldp	x29, x30, [sp, #0x30]
47af78:	ldp	x20, x19, [sp, #0x20]
47af7c:	ldp	x22, x21, [sp, #0x10]
47af80:	ldp	x24, x23, [sp], #0x40
47af84:	b	#0x480270
47af88:	mov	x0, x21
47af8c:	mov	x1, x19
47af90:	mov	w2, w20
47af94:	ldp	x29, x30, [sp, #0x30]
47af98:	ldp	x20, x19, [sp, #0x20]
47af9c:	ldp	x22, x21, [sp, #0x10]
47afa0:	ldp	x24, x23, [sp], #0x40
47afa4:	b	#0x48035c
47afa8:	mov	x0, x21
47afac:	mov	x1, x19
47afb0:	mov	w2, w20
47afb4:	ldp	x29, x30, [sp, #0x30]
47afb8:	ldp	x20, x19, [sp, #0x20]
47afbc:	ldp	x22, x21, [sp, #0x10]
47afc0:	ldp	x24, x23, [sp], #0x40
47afc4:	b	#0x4803fc
47afc8:	mov	x0, x21
47afcc:	mov	x1, x19
47afd0:	mov	w2, w20
47afd4:	ldp	x29, x30, [sp, #0x30]
47afd8:	ldp	x20, x19, [sp, #0x20]
47afdc:	ldp	x22, x21, [sp, #0x10]
47afe0:	ldp	x24, x23, [sp], #0x40
47afe4:	b	#0x480478
47afe8:	mov	x0, x21
47afec:	mov	x1, x19
47aff0:	mov	w2, w20
47aff4:	ldp	x29, x30, [sp, #0x30]
47aff8:	ldp	x20, x19, [sp, #0x20]
47affc:	ldp	x22, x21, [sp, #0x10]
47b000:	ldp	x24, x23, [sp], #0x40
47b004:	b	#0x4805b4
47b008:	adrp	x8, #0x7aa000
47b00c:	ldr	x8, [x8, #0x7b0]
47b010:	adrp	x1, #0xa4000
47b014:	add	x1, x1, #0x701
47b018:	mov	w2, #0x1ad
47b01c:	b	#0x47adcc
47b020:	mov	x0, x21
47b024:	mov	x1, x19
47b028:	mov	w2, w20
47b02c:	ldp	x29, x30, [sp, #0x30]
47b030:	ldp	x20, x19, [sp, #0x20]
47b034:	ldp	x22, x21, [sp, #0x10]
47b038:	ldp	x24, x23, [sp], #0x40
47b03c:	b	#0x47ed7c
47b040:	mov	x0, x21
47b044:	mov	x1, x19
47b048:	mov	w2, w20
47b04c:	ldp	x29, x30, [sp, #0x30]
47b050:	ldp	x20, x19, [sp, #0x20]
47b054:	ldp	x22, x21, [sp, #0x10]
47b058:	ldp	x24, x23, [sp], #0x40
47b05c:	b	#0x47fd10
47b060:	mov	x0, x21
47b064:	mov	x1, x19
47b068:	mov	w2, w20
47b06c:	ldp	x29, x30, [sp, #0x30]
47b070:	ldp	x20, x19, [sp, #0x20]
47b074:	ldp	x22, x21, [sp, #0x10]
47b078:	ldp	x24, x23, [sp], #0x40
47b07c:	b	#0x47e420
47b080:	mov	x0, x21
47b084:	mov	x1, x19
47b088:	mov	w2, w20
47b08c:	ldp	x29, x30, [sp, #0x30]
47b090:	ldp	x20, x19, [sp, #0x20]
47b094:	ldp	x22, x21, [sp, #0x10]
47b098:	ldp	x24, x23, [sp], #0x40
47b09c:	b	#0x47fc10
47b0a0:	mov	x0, x21
47b0a4:	mov	x1, x19
47b0a8:	mov	w2, w20
47b0ac:	ldp	x29, x30, [sp, #0x30]
47b0b0:	ldp	x20, x19, [sp, #0x20]
47b0b4:	ldp	x22, x21, [sp, #0x10]
47b0b8:	ldp	x24, x23, [sp], #0x40
47b0bc:	b	#0x47ec44
47b0c0:	mov	x0, x21
47b0c4:	mov	x1, x19
47b0c8:	mov	w2, w20
47b0cc:	ldp	x29, x30, [sp, #0x30]
47b0d0:	ldp	x20, x19, [sp, #0x20]
47b0d4:	ldp	x22, x21, [sp, #0x10]
47b0d8:	ldp	x24, x23, [sp], #0x40
47b0dc:	b	#0x47ee28
47b0e0:	mov	x0, x21
47b0e4:	mov	x1, x19
47b0e8:	mov	w2, w20
47b0ec:	ldp	x29, x30, [sp, #0x30]
47b0f0:	ldp	x20, x19, [sp, #0x20]
47b0f4:	ldp	x22, x21, [sp, #0x10]
47b0f8:	ldp	x24, x23, [sp], #0x40
47b0fc:	b	#0x47f6d0
47b100:	mov	x0, x21
47b104:	mov	x1, x19
47b108:	mov	w2, w20
47b10c:	ldp	x29, x30, [sp, #0x30]
