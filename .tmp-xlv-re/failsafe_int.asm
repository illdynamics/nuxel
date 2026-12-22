3a6c8:	str	x19, [sp, #-0x20]!
3a6cc:	stp	x29, x30, [sp, #0x10]
3a6d0:	add	x29, sp, #0x10
3a6d4:	mov	w8, #0x75af
3a6d8:	movk	w8, #0x447, lsl #16
3a6dc:	cmp	w1, w8
3a6e0:	mov	x19, x0
3a6e4:	b.gt	#0x3a744
3a6e8:	mov	w8, #0x8a60
3a6ec:	movk	w8, #0xffb8, lsl #16
3a6f0:	add	w8, w1, w8
3a6f4:	cmp	w8, #0x10
3a6f8:	b.ls	#0x3a7b8
3a6fc:	mov	w8, #0x8b60
3a700:	movk	w8, #0xffb8, lsl #16
3a704:	add	w8, w1, w8
3a708:	cmp	w8, #2
3a70c:	b.hs	#0x3a7f8
3a710:	ldrb	w8, [x19, #0x56]
3a714:	cbz	w8, #0x3a734
3a718:	ldr	x0, [x19, #0x10]
3a71c:	adrp	x1, #0xc000
3a720:	adrp	x2, #0x8000
3a724:	add	x1, x1, #0x479
3a728:	add	x2, x2, #0x47f
3a72c:	mov	w3, #0x16e
3a730:	bl	#0x34f80
3a734:	adrp	x8, #0x49000
3a738:	ldr	x8, [x8, #0x500]
3a73c:	str	x8, [x19, #0x58]
3a740:	b	#0x3a848
3a744:	mov	w8, #0x75af
3a748:	movk	w8, #0x747, lsl #16
3a74c:	cmp	w1, w8
3a750:	b.le	#0x3a7d4
3a754:	mov	w8, #0x75b0
3a758:	movk	w8, #0x747, lsl #16
3a75c:	cmp	w1, w8
3a760:	b.eq	#0x3a81c
3a764:	mov	w8, #0xa30
3a768:	movk	w8, #0x4773, lsl #16
3a76c:	cmp	w1, w8
3a770:	b.eq	#0x3a784
3a774:	mov	w8, #0xa20
3a778:	movk	w8, #0x4773, lsl #16
3a77c:	cmp	w1, w8
3a780:	b.ne	#0x3a808
3a784:	ldrb	w8, [x19, #0x56]
3a788:	cbz	w8, #0x3a7a8
3a78c:	ldr	x0, [x19, #0x10]
3a790:	adrp	x1, #0xd000
3a794:	adrp	x2, #0x8000
3a798:	add	x1, x1, #0x68f
3a79c:	add	x2, x2, #0x47f
3a7a0:	mov	w3, #0x166
3a7a4:	bl	#0x34f80
3a7a8:	adrp	x8, #0x49000
3a7ac:	ldr	x8, [x8, #0x508]
3a7b0:	str	x8, [x19, #0x58]
3a7b4:	b	#0x3a848
3a7b8:	mov	w9, #1
3a7bc:	lsl	w8, w9, w8
3a7c0:	mov	w9, #3
3a7c4:	movk	w9, #1, lsl #16
3a7c8:	tst	w8, w9
3a7cc:	b.ne	#0x3a81c
3a7d0:	b	#0x3a6fc
3a7d4:	mov	w8, #0x75b0
3a7d8:	movk	w8, #0x447, lsl #16
3a7dc:	cmp	w1, w8
3a7e0:	b.eq	#0x3a81c
3a7e4:	mov	w8, #0x75b0
3a7e8:	movk	w8, #0x547, lsl #16
3a7ec:	cmp	w1, w8
3a7f0:	b.eq	#0x3a81c
3a7f4:	b	#0x3a808
3a7f8:	mov	w8, #0x75b0
3a7fc:	movk	w8, #0x347, lsl #16
3a800:	cmp	w1, w8
3a804:	b.eq	#0x3a81c
3a808:	mov	w9, #0x75b0
3a80c:	and	w8, w1, #0xffffff
3a810:	movk	w9, #0x47, lsl #16
3a814:	cmp	w8, w9
3a818:	b.ne	#0x3a854
3a81c:	ldrb	w8, [x19, #0x56]
3a820:	adrp	x9, #0x49000
3a824:	adrp	x10, #0x49000
3a828:	ldr	x9, [x9, #0x510]
3a82c:	ldr	x10, [x10, #0x518]
