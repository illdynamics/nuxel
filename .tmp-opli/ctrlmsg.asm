47b820:	stp      x20, x19, [sp, #-0x20]!
47b824:	stp      x29, x30, [sp, #0x10]
47b828:	add      x29, sp, #0x10
47b82c:	mov      w20, w2
47b830:	mov      x19, x1
47b834:	tbz      w2, #0, #0x47b854
47b838:	adrp     x8, #0x7aa000
47b83c:	ldr      x8, [x8, #0x7b0]
47b840:	adrp     x1, #0xa4000
47b844:	add      x1, x1, #0x701   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
47b848:	mov      w2, #0x251
47b84c:	ldr      x0, [x8]
47b850:	bl       #0x2fd008
47b854:	subs     w8, w20, #1
47b858:	b.lt     #0x47b878
47b85c:	add      x8, x8, #1
47b860:	cmp      x8, #0xf
47b864:	b.hi     #0x47b884
47b868:	mov      w11, wzr
47b86c:	mov      w10, wzr
47b870:	mov      x9, x19
47b874:	b        #0x47b8c8
47b878:	mov      w10, wzr
47b87c:	mov      x8, x19
47b880:	b        #0x47b8e0
47b884:	and      w12, w20, #0xf
47b88c:	add      x10, x19, #8
47b890:	movi     v0.2d, #0000000000000000
47b894:	add      x9, x19, x11
47b898:	mov      x13, x11
47b89c:	movi     v1.2d, #0000000000000000
47b8a0:	ldp      d2, d3, [x10, #-8]
47b8a4:	subs     x13, x13, #0x10
47b8a8:	add      x10, x10, #0x10
47b8ac:	uaddw    v0.8h, v0.8h, v2.8b
47b8b0:	uaddw    v1.8h, v1.8h, v3.8b
47b8b4:	b.ne     #0x47b8a0
47b8b8:	add      v0.8h, v1.8h, v0.8h
47b8bc:	addv     h0, v0.8h
47b8c0:	fmov     w10, s0
47b8c4:	cbz      w12, #0x47b8dc
47b8c8:	sub      w11, w20, w11
47b8cc:	ldrb     w12, [x9], #1
47b8d0:	subs     w11, w11, #1
47b8d4:	add      w10, w10, w12
47b8d8:	b.ne     #0x47b8cc
47b8dc:	add      x8, x19, x8
47b8e0:	strh     w10, [x8]
47b8e4:	adrp     x8, #0x7aa000
47b8e8:	ldr      x8, [x8, #0x7a8]
47b8ec:	ldrb     w8, [x8]
47b8f0:	cbz      w8, #0x47b938
47b8f4:	mov      w0, #0x4f
47b8f8:	bl       #0x2fd15c
47b8fc:	tbz      w0, #0, #0x47b938
47b900:	adrp     x8, #0x7aa000
47b904:	ldr      x8, [x8, #0x7b0]
47b908:	ldrh     w0, [x19]
47b90c:	ldr      x20, [x8]
47b910:	bl       #0x47b180
47b914:	ldrh     w4, [x19, #2]
47b918:	ldp      x29, x30, [sp, #0x10]
47b91c:	adrp     x2, #0xbf000
47b920:	add      x2, x2, #0xd7a   ; "MeIf MsgFlow Pe->Me: sent %s length %hu"
47b924:	mov      w1, #0x4f
47b928:	mov      x3, x0
47b92c:	mov      x0, x20
47b930:	ldp      x20, x19, [sp], #0x20
47b934:	b        #0x2fe5e4
47b938:	ldp      x29, x30, [sp, #0x10]
47b93c:	ldp      x20, x19, [sp], #0x20
47b940:	ret      
47b944:	stp      x20, x19, [sp, #-0x20]!
47b948:	stp      x29, x30, [sp, #0x10]
47b94c:	add      x29, sp, #0x10
47b950:	mov      x20, x0
47b954:	mov      x0, x1
47b958:	mov      x19, x1
47b95c:	bl       #0x75cce0
47b960:	cmp      x0, #0x101
47b964:	b.lo     #0x47b984
47b968:	adrp     x8, #0x7aa000
47b96c:	ldr      x8, [x8, #0x7b0]
47b970:	adrp     x1, #0xa4000
47b974:	add      x1, x1, #0x701   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
47b978:	mov      w2, #0x2e4
47b97c:	ldr      x0, [x8]
47b980:	bl       #0x2fd008
47b984:	mov      x0, x19
47b988:	bl       #0x75cce0
47b98c:	ldp      x29, x30, [sp, #0x10]
47b990:	mov      x4, x0
47b994:	mov      w1, #0x8000
47b998:	mov      x0, x20
47b99c:	mov      w2, wzr
47b9a0:	mov      x3, x19
47b9a4:	ldp      x20, x19, [sp], #0x20
47b9a8:	b        #0x47cc74
47b9ac:	mov      w8, #0x1d50
47b9b0:	add      x0, x0, x8
47b9b4:	b        #0x47d974
47b9b8:	str      x25, [sp, #-0x50]!
47b9bc:	stp      x24, x23, [sp, #0x10]
47b9c0:	stp      x22, x21, [sp, #0x20]
47b9c4:	stp      x20, x19, [sp, #0x30]
47b9c8:	stp      x29, x30, [sp, #0x40]
47b9cc:	add      x29, sp, #0x40
47b9d0:	mov      x19, x1
47b9d4:	adrp     x3, #0x6c000
47b9d8:	mov      w20, w2
47b9dc:	mov      x22, x0
47b9e0:	sub      w2, w2, #1
47b9e4:	add      x3, x3, #0xc3f   ; "ME_STATE="
47b9e8:	mov      x1, #-1
47b9ec:	mov      x0, x19
47b9f0:	bl       #0x276490
47b9f4:	adrp     x24, #0x7aa000
47b9f8:	ldr      x24, [x24, #0x7b0]
47b9fc:	mov      w8, #0x1d98
