3f3d8:	sub	sp, sp, #0x80
3f3dc:	stp	x28, x27, [sp, #0x20]
3f3e0:	stp	x26, x25, [sp, #0x30]
3f3e4:	stp	x24, x23, [sp, #0x40]
3f3e8:	stp	x22, x21, [sp, #0x50]
3f3ec:	stp	x20, x19, [sp, #0x60]
3f3f0:	stp	x29, x30, [sp, #0x70]
3f3f4:	add	x29, sp, #0x70
3f3f8:	and	w8, w3, #0xffff
3f3fc:	cmp	w8, #0x401
3f400:	mov	x20, x0
3f404:	str	w4, [sp, #0x1c]
3f408:	b.hs	#0x3f4bc
3f40c:	ldrb	w25, [x20, #0xc56]
3f410:	mov	w8, #0x3520
3f414:	add	x9, x20, x8
3f418:	str	x9, [sp, #0x10]
3f41c:	add	w8, w25, #1
3f420:	strb	w8, [x20, #0xc56]
3f424:	ldrb	w8, [x9]
3f428:	ubfx	w9, w3, #8, #8
3f42c:	str	w9, [sp, #0xc]
3f430:	add	x22, x20, #0xc57
3f434:	cmp	w8, #0
3f438:	cset	w8, ne
3f43c:	orr	w8, w8, w1
3f440:	cmp	w9, #0
3f444:	orr	w9, w8, #0x40
3f448:	csel	w8, w8, w9, eq
3f44c:	and	w9, w8, #0xffff
3f450:	orr	w10, w8, #0x80
3f454:	cmp	w9, #0xff
3f458:	mov	x0, x22
3f45c:	mov	w23, w3
3f460:	mov	x21, x2
3f464:	csel	w19, w10, w8, hi
3f468:	bl	#0x40f90
3f46c:	ldr	w8, [x20, #0x34ac]
3f470:	ldr	w9, [x20, #0x3468]
3f474:	ldr	w11, [x20, #0x34b0]
3f478:	ldr	w12, [x20, #0x346c]
3f47c:	orr	w10, w19, #0x20
3f480:	cmp	w8, w9
3f484:	csel	w8, w19, w10, eq
3f488:	cmp	w11, w12
3f48c:	orr	w9, w8, #0x10
3f490:	mov	w13, #0xb0
3f494:	csel	w26, w8, w9, eq
3f498:	cmp	w25, #0x11
3f49c:	strh	w13, [x20, #0x436]
3f4a0:	b.eq	#0x3f4e0
3f4a4:	cmp	w25, #0x13
3f4a8:	b.eq	#0x3f4e8
3f4ac:	cmp	w25, #0xb0
3f4b0:	b.ne	#0x3f4f8
3f4b4:	mov	w8, #0x3b0
3f4b8:	b	#0x3f4ec
3f4bc:	ldr	x0, [x20, #8]
3f4c0:	adrp	x1, #0xa000
3f4c4:	add	x1, x1, #0x242
3f4c8:	mov	w2, #0x16a
3f4cc:	ldr	x8, [x0]
3f4d0:	ldr	x8, [x8, #0x38]
3f4d4:	blr	x8
3f4d8:	mov	w21, wzr
3f4dc:	b	#0x3f970
3f4e0:	mov	w8, #0x4b0
3f4e4:	b	#0x3f4ec
3f4e8:	mov	w8, #0x5b0
3f4ec:	strh	w8, [x20, #0x438]
3f4f0:	mov	w19, #4
3f4f4:	b	#0x3f500
3f4f8:	mov	w19, #3
3f4fc:	strb	w25, [x20, #0x438]
3f500:	add	x8, x20, x19
3f504:	mov	x0, x22
3f508:	mov	w1, w23
3f50c:	add	x24, x8, #0x436
3f510:	bl	#0x40f98
3f514:	and	w8, w23, #0xff
3f518:	cmp	w8, #0x11
3f51c:	b.eq	#0x3f538
3f520:	cmp	w8, #0x13
3f524:	b.eq	#0x3f540
3f528:	cmp	w8, #0xb0
3f52c:	b.ne	#0x3f550
3f530:	mov	w8, #0x3b0
3f534:	b	#0x3f544
3f538:	mov	w8, #0x4b0
3f53c:	b	#0x3f544
3f540:	mov	w8, #0x5b0
3f544:	strh	w8, [x24]
3f548:	mov	w8, #2
3f54c:	b	#0x3f558
3f550:	mov	w8, #1
3f554:	strb	w23, [x24]
3f558:	add	w19, w8, w19
3f55c:	add	x8, x20, x19
3f560:	mov	x0, x22
3f564:	mov	w1, w26
3f568:	add	x24, x8, #0x436
3f56c:	bl	#0x40f98
3f570:	and	w8, w26, #0xff
3f574:	cmp	w8, #0x11
3f578:	str	w25, [sp, #0x18]
3f57c:	b.eq	#0x3f598
3f580:	cmp	w8, #0x13
3f584:	b.eq	#0x3f5a0
3f588:	cmp	w8, #0xb0
3f58c:	b.ne	#0x3f5b0
3f590:	mov	w8, #0x3b0
3f594:	b	#0x3f5a4
3f598:	mov	w8, #0x4b0
3f59c:	b	#0x3f5a4
3f5a0:	mov	w8, #0x5b0
3f5a4:	strh	w8, [x24]
3f5a8:	mov	w8, #2
3f5ac:	b	#0x3f5b8
3f5b0:	mov	w8, #1
3f5b4:	strb	w26, [x24]
3f5b8:	tst	w26, #0xffff
3f5bc:	add	w28, w8, w19
3f5c0:	b.eq	#0x3f84c
3f5c4:	mov	w24, wzr
3f5c8:	mov	w8, #1
3f5cc:	lsl	w8, w8, w24
3f5d0:	and	w19, w26, w8
3f5d4:	and	w8, w19, #0xffff
3f5d8:	cmp	w8, #0x7f
3f5dc:	b.gt	#0x3f634
3f5e0:	cmp	w8, #0x40
3f5e4:	b.hi	#0x3f830
3f5e8:	adrp	x11, #0xe000
3f5ec:	add	x11, x11, #0x52
3f5f0:	adr	x9, #0x3f600
3f5f4:	ldrb	w10, [x11, x8]
3f5f8:	add	x9, x9, x10, lsl #2
3f5fc:	br	x9
3f600:	ldrb	w27, [x20, #0x431]
3f604:	add	x8, x20, w28, uxtw
3f608:	mov	x0, x22
3f60c:	add	x25, x8, #0x436
3f610:	mov	w1, w27
3f614:	bl	#0x40f98
3f618:	cmp	w27, #0x11
3f61c:	b.eq	#0x3f7c8
3f620:	cmp	w27, #0x13
3f624:	b.eq	#0x3f7c0
3f628:	cmp	w27, #0xb0
3f62c:	b.ne	#0x3f744
3f630:	b	#0x3f7b8
3f634:	cmp	w8, #0x80
3f638:	b.eq	#0x3f788
3f63c:	cmp	w8, #0x100
3f640:	b.eq	#0x3f64c
3f644:	cmp	w8, #0x200
3f648:	b.ne	#0x3f830
3f64c:	mov	x0, x22
3f650:	mov	w1, wzr
3f654:	add	x25, x20, w28, uxtw
3f658:	bl	#0x40f98
3f65c:	strb	wzr, [x25, #0x436]
3f660:	mov	w8, #1
3f664:	b	#0x3f7d4
3f668:	ldrb	w27, [x20, #0x428]
3f66c:	add	x8, x20, w28, uxtw
3f670:	mov	x0, x22
3f674:	add	x25, x8, #0x436
3f678:	mov	w1, w27
3f67c:	bl	#0x40f98
3f680:	cmp	w27, #0x11
3f684:	b.eq	#0x3f7f4
3f688:	cmp	w27, #0x13
3f68c:	b.eq	#0x3f7fc
3f690:	cmp	w27, #0xb0
3f694:	b.ne	#0x3f80c
3f698:	mov	w8, #0x3b0
3f69c:	b	#0x3f800
3f6a0:	ldr	w27, [sp, #0x1c]
3f6a4:	add	x8, x20, w28, uxtw
3f6a8:	mov	x0, x22
3f6ac:	add	x25, x8, #0x436
3f6b0:	mov	w1, w27
3f6b4:	bl	#0x40f98
3f6b8:	and	w8, w27, #0xff
3f6bc:	cmp	w8, #0x11
3f6c0:	b.eq	#0x3f7c8
3f6c4:	cmp	w8, #0x13
3f6c8:	b.eq	#0x3f7c0
3f6cc:	cmp	w8, #0xb0
3f6d0:	b.eq	#0x3f7b8
3f6d4:	ldr	w8, [sp, #0x1c]
3f6d8:	b	#0x3f824
3f6dc:	ldr	w8, [x20, #0x346c]
3f6e0:	ldr	w9, [x20, #0x34b0]
3f6e4:	add	x10, x20, w28, uxtw
3f6e8:	str	w8, [x20, #0x34b0]
3f6ec:	sub	w27, w8, w9
3f6f0:	b	#0x3f718
3f6f4:	ldr	w8, [x20, #0x3468]
3f6f8:	ldr	w9, [x20, #0x34ac]
3f6fc:	mov	w11, #0xff
3f700:	add	x10, x20, w28, uxtw
3f704:	sub	w8, w8, w9
3f708:	cmp	w8, #0xff
3f70c:	csel	w27, w8, w11, lo
3f710:	add	w8, w27, w9
3f714:	str	w8, [x20, #0x34ac]
3f718:	mov	x0, x22
3f71c:	mov	w1, w27
3f720:	add	x25, x10, #0x436
3f724:	bl	#0x40f98
3f728:	and	w8, w27, #0xff
3f72c:	cmp	w8, #0x11
3f730:	b.eq	#0x3f7c8
3f734:	cmp	w8, #0x13
3f738:	b.eq	#0x3f7c0
3f73c:	cmp	w8, #0xb0
3f740:	b.eq	#0x3f7b8
3f744:	strb	w27, [x25]
3f748:	mov	w8, #1
3f74c:	b	#0x3f7d4
3f750:	ldr	w27, [sp, #0xc]
3f754:	add	x8, x20, w28, uxtw
3f758:	mov	x0, x22
3f75c:	add	x25, x8, #0x436
3f760:	mov	w1, w27
3f764:	bl	#0x40f98
3f768:	cmp	w27, #0x11
3f76c:	b.eq	#0x3f7c8
3f770:	cmp	w27, #0x13
3f774:	b.eq	#0x3f7c0
3f778:	cmp	w27, #0xb0
3f77c:	b.eq	#0x3f7b8
3f780:	lsr	w8, w23, #8
3f784:	b	#0x3f824
3f788:	ubfx	w27, w26, #8, #8
3f78c:	add	x8, x20, w28, uxtw
3f790:	mov	x0, x22
3f794:	mov	w1, w27
3f798:	add	x25, x8, #0x436
3f79c:	bl	#0x40f98
3f7a0:	cmp	w27, #0x11
3f7a4:	b.eq	#0x3f7c8
3f7a8:	cmp	w27, #0x13
3f7ac:	b.eq	#0x3f7c0
3f7b0:	cmp	w27, #0xb0
3f7b4:	b.ne	#0x3f820
3f7b8:	mov	w8, #0x3b0
3f7bc:	b	#0x3f7cc
3f7c0:	mov	w8, #0x5b0
3f7c4:	b	#0x3f7cc
3f7c8:	mov	w8, #0x4b0
3f7cc:	strh	w8, [x25]
3f7d0:	mov	w8, #2
3f7d4:	add	w28, w8, w28
3f7d8:	eor	w26, w19, w26
3f7dc:	add	w24, w24, #1
3f7e0:	cmp	w24, #0xf
3f7e4:	b.hi	#0x3f84c
3f7e8:	tst	w26, #0xffff
3f7ec:	b.ne	#0x3f5c8
3f7f0:	b	#0x3f84c
3f7f4:	mov	w8, #0x4b0
3f7f8:	b	#0x3f800
3f7fc:	mov	w8, #0x5b0
3f800:	strh	w8, [x25]
3f804:	mov	w8, #2
3f808:	b	#0x3f814
3f80c:	mov	w8, #1
3f810:	strb	w27, [x25]
3f814:	ldr	x9, [sp, #0x10]
3f818:	strb	wzr, [x9]
3f81c:	b	#0x3f7d4
3f820:	lsr	w8, w26, #8
3f824:	strb	w8, [x25]
3f828:	mov	w8, #1
3f82c:	b	#0x3f7d4
3f830:	ldr	x0, [x20, #8]
3f834:	adrp	x1, #0xa000
3f838:	add	x1, x1, #0x242
3f83c:	mov	w2, #0x1dd
3f840:	ldr	x8, [x0]
3f844:	ldr	x8, [x8, #0x38]
3f848:	blr	x8
3f84c:	mov	x0, x22
3f850:	mov	x1, x21
3f854:	mov	w2, w23
3f858:	add	x24, x20, #0x436
3f85c:	bl	#0x40fbc
3f860:	tst	w23, #0xffff
3f864:	b.eq	#0x3f8d0
3f868:	add	x10, x20, w28, uxtw
3f86c:	mov	w8, wzr
3f870:	and	x9, x23, #0xffff
3f874:	add	x10, x10, #0x436
3f878:	mov	w11, #0xb0
3f87c:	ldrb	w12, [x21]
3f880:	cmp	w12, #0xb0
3f884:	b.eq	#0x3f8a0
3f888:	cmp	w12, #0x13
3f88c:	b.eq	#0x3f8a8
3f890:	cmp	w12, #0x11
3f894:	b.ne	#0x3f8b8
3f898:	mov	w12, #4
3f89c:	b	#0x3f8ac
3f8a0:	mov	w12, #3
3f8a4:	b	#0x3f8ac
3f8a8:	mov	w12, #5
3f8ac:	add	w13, w8, #1
3f8b0:	strb	w11, [x10, w8, uxtw]
3f8b4:	mov	w8, w13
3f8b8:	strb	w12, [x10, w8, uxtw]
3f8bc:	add	w8, w8, #1
3f8c0:	subs	x9, x9, #1
3f8c4:	add	x21, x21, #1
3f8c8:	b.ne	#0x3f87c
3f8cc:	b	#0x3f8d4
3f8d0:	mov	w8, wzr
3f8d4:	mov	x0, x22
3f8d8:	add	w19, w8, w28
3f8dc:	bl	#0x40ff8
3f8e0:	ubfx	w8, w0, #4, #4
3f8e4:	bfi	w8, w0, #4, #0x1c
3f8e8:	add	x9, x20, x19
3f8ec:	and	w10, w8, #0xff
3f8f0:	cmp	w10, #0x11
3f8f4:	add	x9, x9, #0x436
3f8f8:	b.eq	#0x3f918
3f8fc:	cmp	w10, #0x13
3f900:	b.eq	#0x3f920
3f904:	ldr	w21, [sp, #0x18]
3f908:	cmp	w10, #0xb0
3f90c:	b.ne	#0x3f934
3f910:	mov	w8, #0x3b0
3f914:	b	#0x3f928
3f918:	mov	w8, #0x4b0
3f91c:	b	#0x3f924
3f920:	mov	w8, #0x5b0
3f924:	ldr	w21, [sp, #0x18]
3f928:	strh	w8, [x9]
3f92c:	mov	w8, #2
3f930:	b	#0x3f93c
3f934:	strb	w8, [x9]
3f938:	mov	w8, #1
3f93c:	add	w8, w8, w19
3f940:	add	x9, x20, #0x436
3f944:	mov	w10, #0xb0
3f948:	add	w11, w8, #1
3f94c:	strb	w10, [x9, w8, uxtw]
3f950:	mov	w10, #1
3f954:	strb	w10, [x9, w11, uxtw]
3f958:	ldr	x0, [x20, #8]
3f95c:	add	w2, w8, #2
3f960:	mov	x1, x24
3f964:	ldr	x9, [x0]
3f968:	ldr	x9, [x9, #0x20]
3f96c:	blr	x9
3f970:	mov	w0, w21
3f974:	ldp	x29, x30, [sp, #0x70]
3f978:	ldp	x20, x19, [sp, #0x60]
3f97c:	ldp	x22, x21, [sp, #0x50]
3f980:	ldp	x24, x23, [sp, #0x40]
3f984:	ldp	x26, x25, [sp, #0x30]
3f988:	ldp	x28, x27, [sp, #0x20]
3f98c:	add	sp, sp, #0x80
3f990:	ret	
3f994:	str	x19, [sp, #-0x20]!
3f998:	stp	x29, x30, [sp, #0x10]
3f99c:	add	x29, sp, #0x10
3f9a0:	and	w8, w2, #0xffff
3f9a4:	mov	w3, w2
3f9a8:	cmp	w8, #0x401
3f9ac:	mov	x19, x0
3f9b0:	b.hs	#0x3f9d4
3f9b4:	mov	w8, #0x350d
3f9b8:	ldrb	w8, [x19, x8]
3f9bc:	cbz	w8, #0x3f9f8
3f9c0:	ldr	x0, [x19, #8]
3f9c4:	adrp	x1, #0xa000
3f9c8:	add	x1, x1, #0x242
3f9cc:	mov	w2, #0x161
3f9d0:	b	#0x3f9e4
3f9d4:	ldr	x0, [x19, #8]
3f9d8:	adrp	x1, #0xa000
3f9dc:	add	x1, x1, #0x242
3f9e0:	mov	w2, #0x160
3f9e4:	ldr	x8, [x0]
3f9e8:	ldr	x3, [x8, #0x38]
3f9ec:	ldp	x29, x30, [sp, #0x10]
3f9f0:	ldr	x19, [sp], #0x20
3f9f4:	br	x3
3f9f8:	mov	x2, x1
3f9fc:	mov	x0, x19
3fa00:	mov	w1, wzr
3fa04:	mov	w4, wzr
3fa08:	bl	#0x3f3d8
3fa0c:	ldr	w8, [x19, #0x3478]
3fa10:	add	w8, w8, #1
3fa14:	str	w8, [x19, #0x3478]
3fa18:	ldp	x29, x30, [sp, #0x10]
3fa1c:	ldr	x19, [sp], #0x20
3fa20:	ret	
3fa24:	stp	x28, x27, [sp, #-0x60]!
3fa28:	stp	x26, x25, [sp, #0x10]
3fa2c:	stp	x24, x23, [sp, #0x20]
3fa30:	stp	x22, x21, [sp, #0x30]
3fa34:	stp	x20, x19, [sp, #0x40]
3fa38:	stp	x29, x30, [sp, #0x50]
3fa3c:	add	x29, sp, #0x50
3fa40:	and	w25, w2, #0xffff
3fa44:	cmp	w25, #0x401
3fa48:	mov	x19, x0
3fa4c:	b.hs	#0x3fa98
3fa50:	mov	w8, #0x3460
3fa54:	mov	w9, #0x34f1
3fa58:	add	x26, x19, x8
3fa5c:	ldrb	w8, [x26, #0x90]
3fa60:	ldrb	w9, [x19, x9]
3fa64:	sub	w8, w8, w9
3fa68:	and	w8, w8, #0xff
3fa6c:	sub	w8, w8, #1
3fa70:	cmp	w8, #0x96
3fa74:	b.hs	#0x3faac
3fa78:	mov	w8, #0x350d
3fa7c:	ldrb	w8, [x19, x8]
3fa80:	cbz	w8, #0x3fae0
3fa84:	ldr	x0, [x19, #8]
3fa88:	adrp	x1, #0xa000
3fa8c:	add	x1, x1, #0x242
3fa90:	mov	w2, #0x226
3fa94:	b	#0x3fabc
3fa98:	ldr	x0, [x19, #8]
3fa9c:	adrp	x1, #0xa000
3faa0:	add	x1, x1, #0x242
3faa4:	mov	w2, #0x224
3faa8:	b	#0x3fabc
3faac:	ldr	x0, [x19, #8]
3fab0:	adrp	x1, #0xa000
3fab4:	add	x1, x1, #0x242
3fab8:	mov	w2, #0x225
3fabc:	ldr	x8, [x0]
3fac0:	ldr	x3, [x8, #0x38]
3fac4:	ldp	x29, x30, [sp, #0x50]
3fac8:	ldp	x20, x19, [sp, #0x40]
3facc:	ldp	x22, x21, [sp, #0x30]
3fad0:	ldp	x24, x23, [sp, #0x20]
3fad4:	ldp	x26, x25, [sp, #0x10]
3fad8:	ldp	x28, x27, [sp], #0x60
3fadc:	br	x3
3fae0:	ldrh	w8, [x26]
3fae4:	ldrh	w9, [x26, #2]
3fae8:	mov	w20, w5
3faec:	mov	x21, x4
3faf0:	mov	x22, x3
3faf4:	mov	w23, w2
3faf8:	mov	x24, x1
3fafc:	cmp	w9, w8
3fb00:	b.ls	#0x3fb18
3fb04:	mvn	w10, w8
3fb08:	add	w9, w9, w10
3fb0c:	cmp	w9, #0x50
3fb10:	b.lo	#0x3fb4c
3fb14:	b	#0x3fb84
3fb18:	mov	w10, #0x2800
3fb1c:	sub	w10, w10, w8
3fb20:	cmp	w10, #0x4f
3fb24:	b.hi	#0x3fb40
3fb28:	cmp	w9, #0x51
3fb2c:	b.lo	#0x3fb4c
3fb30:	cmp	w8, w9
3fb34:	b.ne	#0x3fb74
3fb38:	strh	wzr, [x26, #2]
3fb3c:	b	#0x3fb7c
3fb40:	cbnz	w9, #0x3fb84
3fb44:	cmp	w10, #0x50
3fb48:	b.ne	#0x3fb84
3fb4c:	ldr	x0, [x19, #8]
3fb50:	adrp	x1, #0xa000
3fb54:	add	x1, x1, #0x242
3fb58:	mov	w2, #0x22a
3fb5c:	ldr	x8, [x0]
3fb60:	ldr	x8, [x8, #0x38]
3fb64:	blr	x8
3fb68:	mov	x28, xzr
3fb6c:	mov	x27, xzr
3fb70:	b	#0x3fc00
3fb74:	mov	w9, #0x3464
3fb78:	strh	w8, [x19, x9]
3fb7c:	mov	w8, wzr
3fb80:	strh	wzr, [x26]
3fb84:	ldr	x10, [x19, #0x3458]
3fb88:	add	w11, w8, #0x50
3fb8c:	mov	w9, #0x2800
3fb90:	cmp	w9, w11, uxth
3fb94:	add	x8, x10, x8
3fb98:	strh	w11, [x26]
3fb9c:	b.ne	#0x3fbac
3fba0:	mov	w10, #0x3464
3fba4:	strh	w9, [x19, x10]
3fba8:	strh	wzr, [x26]
3fbac:	adrp	x9, #0xd000
3fbb0:	adrp	x10, #0xd000
3fbb4:	ldr	d0, [x9, #0xe90]
3fbb8:	ldr	d1, [x10, #0xe50]
3fbbc:	mov	w11, #0x2800
3fbc0:	add	x10, x8, #0x50
3fbc4:	str	d0, [x8]
3fbc8:	str	d1, [x8, #0x48]
3fbcc:	ldr	x9, [x19, #0x3458]
3fbd0:	add	x27, x8, #8
3fbd4:	add	x9, x9, x11
3fbd8:	cmp	x10, x9
3fbdc:	b.ls	#0x3fbfc
3fbe0:	ldr	x0, [x19, #8]
3fbe4:	adrp	x1, #0xa000
3fbe8:	add	x1, x1, #0x242
3fbec:	mov	w2, #0x5e7
3fbf0:	ldr	x8, [x0]
3fbf4:	ldr	x8, [x8, #0x38]
3fbf8:	blr	x8
3fbfc:	mov	x28, x27
3fc00:	strh	wzr, [x28]
3fc04:	strb	wzr, [x28, #2]
3fc08:	strb	wzr, [x28, #0x10]
3fc0c:	str	wzr, [x28, #0x14]
3fc10:	strh	wzr, [x28, #0x18]
3fc14:	str	xzr, [x28, #8]
3fc18:	str	xzr, [x28, #0x38]
3fc1c:	str	wzr, [x28, #0x30]
3fc20:	stp	xzr, xzr, [x28, #0x20]
3fc24:	ldrb	w8, [x26, #0x90]
3fc28:	strb	w8, [x27]
3fc2c:	ldrb	w8, [x26, #0x90]
3fc30:	add	w8, w8, #1
3fc34:	strb	w8, [x26, #0x90]
3fc38:	ldr	x0, [x19, #8]
3fc3c:	ldr	x8, [x0]
3fc40:	ldr	x8, [x8, #0x18]
3fc44:	blr	x8
3fc48:	str	w0, [x27, #0x14]
3fc4c:	mov	w8, #1
3fc50:	mov	x0, x19
3fc54:	mov	w1, w23
3fc58:	strb	w8, [x27, #2]
3fc5c:	bl	#0x3fd24
3fc60:	str	x0, [x28, #8]
3fc64:	cbnz	x0, #0x3fc88
3fc68:	ldr	x0, [x19, #8]
3fc6c:	adrp	x1, #0xa000
3fc70:	add	x1, x1, #0x242
3fc74:	mov	w2, #0x231
3fc78:	ldr	x8, [x0]
3fc7c:	ldr	x8, [x8, #0x38]
3fc80:	blr	x8
3fc84:	ldr	x0, [x28, #8]
3fc88:	and	x2, x23, #0xffff
3fc8c:	mov	x1, x24
3fc90:	bl	#0x45150
3fc94:	strh	w23, [x27, #0x18]
3fc98:	stp	x22, x21, [x28, #0x20]
3fc9c:	str	w20, [x28, #0x30]
3fca0:	str	xzr, [x28, #0x38]
3fca4:	ldr	w8, [x19, #0x3508]
3fca8:	ldr	x9, [x19, #0x34f8]
3fcac:	add	w8, w8, w25
3fcb0:	str	w8, [x19, #0x3508]
3fcb4:	cbz	x9, #0x3fccc
3fcb8:	ldr	x9, [x19, #0x3500]
3fcbc:	mov	w8, #0x3500
3fcc0:	add	x8, x19, x8
3fcc4:	str	x28, [x9, #0x38]
3fcc8:	b	#0x3fcd8
3fccc:	mov	w8, #0x3500
3fcd0:	str	x27, [x19, #0x34f8]
3fcd4:	add	x8, x19, x8
3fcd8:	str	x27, [x8]
3fcdc:	ldr	x2, [x28, #8]
3fce0:	ldrb	w4, [x27]
3fce4:	ldrh	w3, [x27, #0x18]
3fce8:	mov	w1, #2
3fcec:	mov	x0, x19
3fcf0:	bl	#0x3f3d8
3fcf4:	strb	w0, [x27, #1]
3fcf8:	ldr	w8, [x19, #0x3484]
3fcfc:	mov	x0, x19
3fd00:	add	w8, w8, #1
3fd04:	str	w8, [x19, #0x3484]
3fd08:	ldp	x29, x30, [sp, #0x50]
3fd0c:	ldp	x20, x19, [sp, #0x40]
3fd10:	ldp	x22, x21, [sp, #0x30]
3fd14:	ldp	x24, x23, [sp, #0x20]
3fd18:	ldp	x26, x25, [sp, #0x10]
3fd1c:	ldp	x28, x27, [sp], #0x60
3fd20:	b	#0x3f1f8
3fd24:	str	x21, [sp, #-0x30]!
3fd28:	stp	x20, x19, [sp, #0x10]
3fd2c:	stp	x29, x30, [sp, #0x20]
3fd30:	add	x29, sp, #0x20
3fd34:	mov	w8, #0x3460
