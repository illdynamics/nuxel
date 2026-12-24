4867a0:	add      x1, x1, #0x6a8
4867a4:	mov      w2, #0x18c
4867a8:	ldr      x0, [x8]
4867ac:	bl       #0x2fd008
4867b0:	ldr      x8, [x23, #0x28]
4867b4:	ldr      x9, [sp, #0x38]
4867b8:	cmp      x8, x9
4867bc:	b.ne     #0x486ac8
4867c0:	ldp      x29, x30, [sp, #0x70]
4867c4:	ldp      x20, x19, [sp, #0x60]
4867c8:	ldp      x22, x21, [sp, #0x50]
4867cc:	ldp      x24, x23, [sp, #0x40]
4867d0:	add      sp, sp, #0x80
4867d4:	ret      
4867d8:	mov      w9, #0x8100
4867dc:	cmp      w8, w9
4867e0:	b.gt     #0x48681c
4867e4:	mov      w9, #0x8002
4867e8:	cmp      w8, w9
4867ec:	b.eq     #0x486994
4867f0:	mov      w9, #0x8004
4867f4:	cmp      w8, w9
4867f8:	b.eq     #0x4869e4
4867fc:	mov      w9, #0x8100
486800:	cmp      w8, w9
486804:	b.ne     #0x48671c
486808:	ldrh     w1, [x19, #6]
48680c:	add      x0, x19, #8
486810:	mov      w2, wzr
486814:	bl       #0x2fd244
486818:	b        #0x4867b0
48681c:	mov      w9, #0x8101
486820:	cmp      w8, w9
486824:	b.eq     #0x486a18
486828:	mov      w9, #0x8102
48682c:	cmp      w8, w9
486830:	b.eq     #0x486a28
486834:	mov      w9, #0x81a2
486838:	cmp      w8, w9
48683c:	b.ne     #0x48671c
486840:	ldr      x0, [x20, #0xc28]
486844:	ldr      w1, [x19, #8]
486848:	ldr      x8, [x0]
48684c:	ldr      x8, [x8, #0x120]
486850:	blr      x8
486854:	b        #0x4867b0
486858:	ldrb     w8, [x22]
48685c:	cbz      w8, #0x4867b0
486860:	mov      w0, #0x4f
486864:	bl       #0x2fd15c
486868:	tbz      w0, #0, #0x4867b0
48686c:	adrp     x8, #0x7aa000
486870:	ldr      x8, [x8, #0x7b0]
486874:	adrp     x2, #0x73000
486878:	add      x2, x2, #0x31c   ; "GlMeMeifCodec::SetInputPacket MEIF_ACK_MSG"
48687c:	b        #0x486a08
486880:	ldrb     w8, [x22]
486884:	cbz      w8, #0x486a80
486888:	mov      w0, #0x4f
48688c:	bl       #0x2fd15c
486890:	tbz      w0, #0, #0x4868b0
486894:	adrp     x8, #0x7aa000
486898:	ldr      x8, [x8, #0x7b0]
48689c:	adrp     x2, #0x89000
4868a0:	add      x2, x2, #0x6d6   ; "GlMeMeifCodec::SetInputPacket MEIF_NACK_MSG"
4868a4:	mov      w1, #0x4f
4868a8:	ldr      x0, [x8]
4868ac:	bl       #0x2fe5e4
4868b0:	ldrb     w8, [x22]
4868b4:	ldrh     w21, [x19, #6]
4868b8:	cbz      w8, #0x486ab4
4868bc:	mov      w0, #0x4f
4868c0:	bl       #0x2fd15c
4868c4:	tbz      w0, #0, #0x486ab4
4868c8:	adrp     x8, #0x7aa000
4868cc:	ldr      x8, [x8, #0x7b0]
4868d0:	and      w5, w21, #0xff
4868d4:	cmp      w5, #3
4868d8:	lsr      w3, w21, #8
4868dc:	ldr      x0, [x8]
4868e0:	b.hs     #0x486a90
4868e4:	adrp     x9, #0x79d000
4868e8:	sxtb     x8, w21
4868ec:	add      x9, x9, #0xcb8
4868f0:	ldr      x4, [x9, x8, lsl #3]
4868f4:	b        #0x486aa4
4868f8:	mov      x0, x20
4868fc:	mov      x1, x19
486900:	bl       #0x486d88
486904:	b        #0x4867b0
486908:	ldrb     w8, [x22]
48690c:	cbz      w8, #0x486938
486910:	mov      w0, #0x4f
486914:	bl       #0x2fd15c
486918:	tbz      w0, #0, #0x486938
48691c:	adrp     x8, #0x7aa000
486920:	ldr      x8, [x8, #0x7b0]
486924:	adrp     x2, #0x73000
486928:	add      x2, x2, #0x2ee   ; "GlMeMeifCodec::SetInputPacket MEIF_DEBUG_MSG"
48692c:	mov      w1, #0x4f
486930:	ldr      x0, [x8]
486934:	bl       #0x2fe5e4
486938:	mov      x1, x19
48693c:	bl       #0x486acc
486940:	b        #0x4867b0
486944:	ldrb     w8, [x22]
486948:	cbz      w8, #0x486974
48694c:	mov      w0, #0x4f
486950:	bl       #0x2fd15c
486954:	tbz      w0, #0, #0x486974
486958:	adrp     x8, #0x7aa000
48695c:	ldr      x8, [x8, #0x7b0]
486960:	adrp     x2, #0xb6000
486964:	add      x2, x2, #0x77f   ; "GlMeMeifCodec::SetInputPacket MEIF_STATE_REPORT_MSG"
486968:	mov      w1, #0x4f
48696c:	ldr      x0, [x8]
486970:	bl       #0x2fe5e4
486974:	ldrh     w8, [x19, #8]
486978:	cmp      w8, #0xa
48697c:	b.ne     #0x4867b0
486980:	ldr      x0, [x20, #0x10]
486984:	ldr      x8, [x0]
486988:	ldr      x8, [x8, #0x18]
48698c:	blr      x8
486990:	b        #0x4867b0
486994:	ldrb     w8, [x22]
486998:	cbz      w8, #0x4869c4
48699c:	mov      w0, #0x4f
4869a0:	bl       #0x2fd15c
4869a4:	tbz      w0, #0, #0x4869c4
4869a8:	adrp     x8, #0x7aa000
4869ac:	ldr      x8, [x8, #0x7b0]
4869b0:	adrp     x2, #0x54000
4869b4:	add      x2, x2, #0xda1   ; "GlMeMeifCodec::SetInputPacket MEIF_PASS_THRU_MODE_MS"
4869b8:	mov      w1, #0x4f
4869bc:	ldr      x0, [x8]
4869c0:	bl       #0x2fe5e4
4869c4:	ldr      x0, [x20, #0x10]
4869c8:	ldrh     w2, [x19, #6]
4869cc:	add      x1, x19, #8
4869d0:	and      w3, w21, #1
4869d4:	ldr      x8, [x0]
4869d8:	ldr      x8, [x8, #0x10]
4869dc:	blr      x8
4869e0:	b        #0x4867b0
4869e4:	ldrb     w8, [x22]
4869e8:	cbz      w8, #0x4867b0
4869ec:	mov      w0, #0x4f
4869f0:	bl       #0x2fd15c
4869f4:	tbz      w0, #0, #0x4867b0
4869f8:	adrp     x8, #0x7aa000
4869fc:	ldr      x8, [x8, #0x7b0]
486a00:	adrp     x2, #0x54000
486a04:	add      x2, x2, #0xdd8   ; "GlMeMeifCodec::SetInputPacket MEIF_DAC_MSG"
486a08:	ldr      x0, [x8]
486a0c:	mov      w1, #0x4f
486a10:	bl       #0x2fe5e4
486a14:	b        #0x4867b0
486a18:	mov      x0, x20
486a1c:	mov      x1, x19
486a20:	bl       #0x486ca4
486a24:	b        #0x4867b0
486a28:	adrp     x8, #0x7aa000
486a2c:	ldr      x8, [x8, #0x7b0]
