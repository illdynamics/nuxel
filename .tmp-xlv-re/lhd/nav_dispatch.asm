3d300:	mov	x0, x19
3d304:	mov	w3, w23
3d308:	mov	w4, w24
3d30c:	mov	x5, x25
3d310:	mov	w6, w26
3d314:	blr	x8
3d318:	b	#0x3d340
3d31c:	ldr	x8, [x20]
3d320:	mov	x0, x20
3d324:	ldr	x8, [x8, #0x68]
3d328:	blr	x8
3d32c:	ldr	x8, [x19, #0x10]!
3d330:	mov	w1, w0
3d334:	ldr	x8, [x8, #0x20]
3d338:	mov	x0, x19
3d33c:	blr	x8
3d340:	mov	w0, #1
3d344:	b	#0x3d34c
3d348:	mov	w0, wzr
3d34c:	ldp	x29, x30, [sp, #0x40]
3d350:	ldp	x20, x19, [sp, #0x30]
3d354:	ldp	x22, x21, [sp, #0x20]
3d358:	ldp	x24, x23, [sp, #0x10]
3d35c:	ldp	x26, x25, [sp], #0x50
3d360:	ret	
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
3d4a4:	mov	x1, x21
3d4a8:	ldr	x8, [x8, #0x28]
3d4ac:	mov	x0, x19
3d4b0:	blr	x8
3d4b4:	b	#0x3d554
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
3d5a0:	mov	w19, w3
3d5a4:	mov	w20, w2
3d5a8:	mov	w22, w1
3d5ac:	bl	#0x3ec6c
3d5b0:	ldr	x8, [x0]
3d5b4:	and	w1, w22, #1
3d5b8:	mov	x23, x0
3d5bc:	ldr	x8, [x8, #0x10]
3d5c0:	blr	x8
3d5c4:	ldr	x8, [x23]
3d5c8:	mov	x0, x23
3d5cc:	mov	w1, w20
3d5d0:	ldr	x8, [x8, #0x30]
3d5d4:	blr	x8
3d5d8:	ldr	x8, [x23]
3d5dc:	mov	x0, x23
3d5e0:	mov	w1, w19
3d5e4:	ldr	x8, [x8, #0x20]
3d5e8:	blr	x8
3d5ec:	ldr	x0, [x21, #8]
3d5f0:	ldp	x29, x30, [sp, #0x30]
3d5f4:	ldp	x20, x19, [sp, #0x20]
3d5f8:	ldp	x22, x21, [sp, #0x10]
3d5fc:	mov	w1, #7
3d600:	mov	x2, x23
3d604:	ldr	x23, [sp], #0x40
3d608:	b	#0x3ec44
3d60c:	str	x23, [sp, #-0x40]!
3d610:	stp	x22, x21, [sp, #0x10]
3d614:	stp	x20, x19, [sp, #0x20]
3d618:	stp	x29, x30, [sp, #0x30]
3d61c:	add	x29, sp, #0x30
3d620:	mov	x21, x0
3d624:	ldr	x0, [x0, #8]
3d628:	mov	x19, x3
3d62c:	mov	w20, w2
3d630:	mov	w22, w1
3d634:	bl	#0x3ec6c
3d638:	ldr	x8, [x0]
3d63c:	mov	w1, w22
3d640:	mov	x23, x0
3d644:	ldr	x8, [x8, #0x30]
3d648:	blr	x8
3d64c:	ldr	x8, [x23]
3d650:	mov	x0, x23
3d654:	mov	w1, w20
3d658:	ldr	x8, [x8, #0x20]
3d65c:	blr	x8
3d660:	ldr	x8, [x23]
3d664:	and	w2, w20, #0xffff
3d668:	mov	x0, x23
3d66c:	mov	x1, x19
3d670:	ldr	x8, [x8, #0x40]
3d674:	blr	x8
3d678:	ldr	x0, [x21, #8]
3d67c:	ldp	x29, x30, [sp, #0x30]
3d680:	ldp	x20, x19, [sp, #0x20]
3d684:	ldp	x22, x21, [sp, #0x10]
3d688:	mov	w1, #5
3d68c:	mov	x2, x23
3d690:	ldr	x23, [sp], #0x40
3d694:	b	#0x3ec44
3d698:	str	x23, [sp, #-0x40]!
3d69c:	stp	x22, x21, [sp, #0x10]
3d6a0:	stp	x20, x19, [sp, #0x20]
3d6a4:	stp	x29, x30, [sp, #0x30]
3d6a8:	add	x29, sp, #0x30
3d6ac:	mov	x21, x0
3d6b0:	ldr	x0, [x0, #8]
3d6b4:	mov	w19, w3
3d6b8:	mov	w20, w2
3d6bc:	mov	w22, w1
3d6c0:	bl	#0x3ec6c
3d6c4:	ldr	x8, [x0]
3d6c8:	mov	w1, w22
3d6cc:	mov	x23, x0
3d6d0:	ldr	x8, [x8, #0x30]
3d6d4:	blr	x8
3d6d8:	ldr	x8, [x23]
3d6dc:	mov	x0, x23
3d6e0:	mov	w1, w20
3d6e4:	ldr	x8, [x8, #0x30]
3d6e8:	blr	x8
3d6ec:	ldr	x8, [x23]
3d6f0:	mov	x0, x23
3d6f4:	mov	w1, w19
3d6f8:	ldr	x8, [x8, #0x30]
3d6fc:	blr	x8
3d700:	ldr	x0, [x21, #8]
3d704:	ldp	x29, x30, [sp, #0x30]
3d708:	ldp	x20, x19, [sp, #0x20]
3d70c:	ldp	x22, x21, [sp, #0x10]
3d710:	mov	w1, #6
3d714:	mov	x2, x23
3d718:	ldr	x23, [sp], #0x40
3d71c:	b	#0x3ec44
3d720:	stp	x22, x21, [sp, #-0x30]!
3d724:	stp	x20, x19, [sp, #0x10]
3d728:	stp	x29, x30, [sp, #0x20]
3d72c:	add	x29, sp, #0x20
3d730:	mov	x20, x0
3d734:	ldr	x0, [x0, #8]
3d738:	mov	w19, w2
3d73c:	mov	w21, w1
3d740:	bl	#0x3ec6c
3d744:	ldr	x8, [x0]
3d748:	mov	w1, w21
3d74c:	mov	x22, x0
3d750:	ldr	x8, [x8, #0x30]
3d754:	blr	x8
3d758:	ldr	x8, [x22]
3d75c:	mov	x0, x22
3d760:	mov	w1, w19
3d764:	ldr	x8, [x8, #0x30]
3d768:	blr	x8
3d76c:	ldr	x0, [x20, #8]
3d770:	ldp	x29, x30, [sp, #0x20]
3d774:	ldp	x20, x19, [sp, #0x10]
3d778:	mov	w1, #0x30
3d77c:	mov	x2, x22
3d780:	ldp	x22, x21, [sp], #0x30
3d784:	b	#0x3ec44
3d788:	stp	x22, x21, [sp, #-0x30]!
3d78c:	stp	x20, x19, [sp, #0x10]
3d790:	stp	x29, x30, [sp, #0x20]
3d794:	add	x29, sp, #0x20
3d798:	mov	x20, x0
3d79c:	ldr	x0, [x0, #8]
3d7a0:	mov	w19, w2
3d7a4:	mov	w21, w1
3d7a8:	bl	#0x3ec6c
3d7ac:	ldr	x8, [x0]
3d7b0:	mov	w1, w21
3d7b4:	mov	x22, x0
3d7b8:	ldr	x8, [x8, #0x30]
3d7bc:	blr	x8
3d7c0:	ldr	x8, [x22]
3d7c4:	mov	x0, x22
3d7c8:	mov	w1, w19
3d7cc:	ldr	x8, [x8, #0x30]
3d7d0:	blr	x8
3d7d4:	ldr	x0, [x20, #8]
3d7d8:	ldp	x29, x30, [sp, #0x20]
3d7dc:	ldp	x20, x19, [sp, #0x10]
3d7e0:	mov	w1, #0x31
3d7e4:	mov	x2, x22
3d7e8:	ldp	x22, x21, [sp], #0x30
3d7ec:	b	#0x3ec44
3d7f0:	stp	x22, x21, [sp, #-0x30]!
3d7f4:	stp	x20, x19, [sp, #0x10]
3d7f8:	stp	x29, x30, [sp, #0x20]
3d7fc:	add	x29, sp, #0x20
3d800:	and	w8, w1, #0xffff
3d804:	mov	x20, x2
3d808:	cmp	w8, #0x33
3d80c:	mov	x19, x0
3d810:	b.eq	#0x3d880
3d814:	cmp	w8, #0x32
3d818:	b.eq	#0x3d8c4
3d81c:	cmp	w8, #8
3d820:	b.ne	#0x3d920
3d824:	ldr	x8, [x20]
3d828:	mov	x0, x20
3d82c:	ldr	x8, [x8, #0x68]
3d830:	blr	x8
3d834:	ldr	x8, [x20]
3d838:	mov	w21, w0
3d83c:	mov	x0, x20
3d840:	ldr	x8, [x8, #0x58]
3d844:	blr	x8
3d848:	ldr	x8, [x20]
3d84c:	mov	w22, w0
3d850:	and	w1, w0, #0xffff
3d854:	mov	x0, x20
3d858:	ldr	x8, [x8, #0x78]
3d85c:	blr	x8
3d860:	ldr	x8, [x19, #0x10]!
3d864:	mov	x3, x0
3d868:	mov	w1, w21
3d86c:	mov	w2, w22
3d870:	ldr	x8, [x8, #0x10]
3d874:	mov	x0, x19
3d878:	blr	x8
3d87c:	b	#0x3d918
3d880:	ldr	x8, [x20]
3d884:	mov	x0, x20
3d888:	ldr	x8, [x8, #0x68]
3d88c:	blr	x8
3d890:	ldr	x8, [x20]
3d894:	mov	w21, w0
3d898:	mov	x0, x20
3d89c:	ldr	x8, [x8, #0x68]
3d8a0:	blr	x8
3d8a4:	ldr	x8, [x20]
3d8a8:	mov	w22, w0
3d8ac:	mov	x0, x20
3d8b0:	ldr	x8, [x8, #0x48]
3d8b4:	blr	x8
3d8b8:	ldr	x8, [x19, #0x10]!
3d8bc:	ldr	x8, [x8, #0x20]
3d8c0:	b	#0x3d904
3d8c4:	ldr	x8, [x20]
3d8c8:	mov	x0, x20
3d8cc:	ldr	x8, [x8, #0x68]
3d8d0:	blr	x8
3d8d4:	ldr	x8, [x20]
3d8d8:	mov	w21, w0
3d8dc:	mov	x0, x20
3d8e0:	ldr	x8, [x8, #0x68]
3d8e4:	blr	x8
3d8e8:	ldr	x8, [x20]
3d8ec:	mov	w22, w0
3d8f0:	mov	x0, x20
3d8f4:	ldr	x8, [x8, #0x68]
3d8f8:	blr	x8
3d8fc:	ldr	x8, [x19, #0x10]!
3d900:	ldr	x8, [x8, #0x18]
3d904:	mov	w3, w0
3d908:	mov	x0, x19
3d90c:	mov	w1, w21
3d910:	mov	w2, w22
3d914:	blr	x8
3d918:	mov	w0, #1
3d91c:	b	#0x3d924
3d920:	mov	w0, wzr
3d924:	ldp	x29, x30, [sp, #0x20]
3d928:	ldp	x20, x19, [sp, #0x10]
3d92c:	ldp	x22, x21, [sp], #0x30
3d930:	ret	
3d934:	adrp	x8, #0x49000
3d938:	ldr	x8, [x8, #0x530]
3d93c:	add	x8, x8, #0x10
