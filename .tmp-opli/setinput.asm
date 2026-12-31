486500:	sub      w11, w24, w11
486504:	ldrb     w12, [x9], #1
486508:	subs     w11, w11, #1
48650c:	add      w10, w10, w12
486510:	b.ne     #0x486504
486514:	add      x8, x27, x8
486518:	add      x8, x8, #1
48651c:	strh     w10, [x8]
486520:	ldrh     w8, [sp, #0xa]
486524:	add      x1, sp, #8
486528:	mov      x0, x20
48652c:	add      w2, w8, #2
486530:	bl       #0x485b08
486534:	tst      w19, #0xffff
486538:	b.ne     #0x4863fc
48653c:	ldr      x22, [sp]
486540:	mov      w0, #1
486544:	b        #0x48654c
486548:	mov      w0, wzr
48654c:	ldr      x8, [x22, #0x28]
486550:	ldur     x9, [x29, #-0x60]
486554:	cmp      x8, x9
486558:	b.ne     #0x486580
48655c:	add      sp, sp, #1, lsl #12
486560:	add      sp, sp, #0x30
486564:	ldp      x29, x30, [sp, #0x50]
486568:	ldp      x20, x19, [sp, #0x40]
48656c:	ldp      x22, x21, [sp, #0x30]
486570:	ldp      x24, x23, [sp, #0x20]
486574:	ldp      x26, x25, [sp, #0x10]
486578:	ldp      x28, x27, [sp], #0x60
48657c:	ret      
486580:	bl       #0x75cd40
486584:	sub      sp, sp, #0x80
486588:	stp      x24, x23, [sp, #0x40]
48658c:	stp      x22, x21, [sp, #0x50]
486590:	stp      x20, x19, [sp, #0x60]
486594:	stp      x29, x30, [sp, #0x70]
486598:	add      x29, sp, #0x70
48659c:	mrs      x23, tpidr_el0
4865a0:	ldr      x8, [x23, #0x28]
4865a4:	mov      w22, w2
4865a8:	mov      x19, x1
4865ac:	str      x8, [sp, #0x38]
4865b0:	tbnz     w2, #0, #0x4865f4
4865b4:	sub      w9, w22, #2
4865b8:	mov      w21, w3
4865bc:	mov      x20, x0
4865c0:	cmp      w9, #1
4865c4:	b.lt     #0x48664c
4865c8:	mov      w8, wzr
4865cc:	sub      w10, w22, #3
4865d0:	mov      x11, x19
4865d4:	ldrb     w12, [x11], #1
4865d8:	subs     w9, w9, #1
4865dc:	add      w8, w8, w12
4865e0:	and      w8, w8, #0xffff
4865e4:	b.ne     #0x4865d4
4865e8:	add      x9, x19, x10
4865ec:	add      x9, x9, #1
4865f0:	b        #0x486654
4865f4:	adrp     x8, #0x7aa000
4865f8:	ldr      x8, [x8, #0x7a8]
4865fc:	ldrb     w8, [x8]
486600:	cbz      w8, #0x486634
486604:	mov      w0, #0x4b
486608:	bl       #0x2fd15c
48660c:	tbz      w0, #0, #0x486634
486610:	adrp     x8, #0x7aa000
486614:	ldr      x8, [x8, #0x7b0]
486618:	ldrh     w3, [x19]
48661c:	adrp     x2, #0x85000
486620:	add      x2, x2, #0x453
486624:	ldr      x0, [x8]
486628:	mov      w1, #0x4b
48662c:	mov      w4, w22
486630:	bl       #0x2fe5e4
486634:	adrp     x8, #0x7aa000
486638:	ldr      x8, [x8, #0x7b0]
48663c:	adrp     x1, #0x92000
486640:	add      x1, x1, #0x6a8
486644:	mov      w2, #0x185
486648:	b        #0x4867a8
48664c:	mov      w8, wzr
486650:	mov      x9, x19
486654:	ldrh     w9, [x9]
486658:	cmp      w8, w9
48665c:	b.ne     #0x486754
486660:	ldrh     w8, [x19, #4]
486664:	adrp     x24, #0x760000
486668:	strb     w8, [x20, #0xc30]
48666c:	ldr      w9, [x24, #0x56c]
486670:	cmp      w9, #0x100
486674:	b.eq     #0x486698
486678:	and      w8, w8, #0xff
48667c:	add      w9, w9, #1
486680:	cmp      w8, w9, uxtb
486684:	b.eq     #0x486698
486688:	adrp     x8, #0x9ab000
48668c:	ldr      w9, [x8, #0xb08]
486690:	add      w9, w9, #1
486694:	str      w9, [x8, #0xb08]
486698:	adrp     x22, #0x7aa000
48669c:	ldr      x22, [x22, #0x7a8]
4866a0:	ldrb     w8, [x22]
4866a4:	cbz      w8, #0x4866e4
4866a8:	mov      w0, #0xe
4866ac:	bl       #0x2fd15c
4866b0:	tbz      w0, #0, #0x4866e4
4866b4:	adrp     x8, #0x7aa000
4866b8:	ldr      x8, [x8, #0x7b0]
4866bc:	adrp     x9, #0x9ab000
4866c0:	ldrb     w3, [x20, #0xc30]
4866c4:	ldrb     w5, [x24, #0x56c]
4866c8:	ldr      x0, [x8]
4866cc:	ldr      w4, [x9, #0xb08]
4866d0:	ldrb     w6, [x19, #5]
4866d4:	adrp     x2, #0xcc000
4866d8:	add      x2, x2, #0xe72
4866dc:	mov      w1, #0xe
4866e0:	bl       #0x2fe5e4
4866e4:	ldrb     w8, [x20, #0xc30]
4866e8:	mov      w9, #0x8001
4866ec:	str      w8, [x24, #0x56c]
4866f0:	ldrh     w8, [x19]
4866f4:	cmp      w8, w9
4866f8:	b.gt     #0x4867d8
4866fc:	cmp      w8, #0x16
486700:	b.hi     #0x48671c
486704:	adrp     x9, #0x154000
486708:	add      x9, x9, #0xd40
48670c:	adr      x10, #0x48671c
486710:	ldrb     w11, [x9, x8]
486714:	add      x10, x10, x11, lsl #2
486718:	br       x10
48671c:	ldrb     w8, [x22]
486720:	cbz      w8, #0x4867b0
486724:	mov      w0, #0x4f
486728:	bl       #0x2fd15c
48672c:	tbz      w0, #0, #0x4867b0
486730:	adrp     x8, #0x7aa000
486734:	ldr      x8, [x8, #0x7b0]
486738:	ldrh     w3, [x19]
48673c:	adrp     x2, #0x54000
486740:	add      x2, x2, #0xe04   ; "GlMeMeifCodec::SetInputPacket msg_id=%hu
"
486744:	ldr      x0, [x8]
486748:	mov      w1, #0x4f
48674c:	bl       #0x2fe5e4
486750:	b        #0x4867b0
486754:	adrp     x8, #0x7aa000
486758:	ldr      x8, [x8, #0x7a8]
48675c:	ldrb     w8, [x8]
486760:	cbz      w8, #0x486794
486764:	mov      w0, #0x4b
486768:	bl       #0x2fd15c
48676c:	tbz      w0, #0, #0x486794
486770:	adrp     x8, #0x7aa000
486774:	ldr      x8, [x8, #0x7b0]
486778:	ldrh     w3, [x19]
48677c:	adrp     x2, #0xa4000
486780:	add      x2, x2, #0x7c5
486784:	ldr      x0, [x8]
486788:	mov      w1, #0x4b
48678c:	mov      w4, w22
486790:	bl       #0x2fe5e4
486794:	adrp     x8, #0x7aa000
486798:	ldr      x8, [x8, #0x7b0]
48679c:	adrp     x1, #0x92000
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
486878:	add      x2, x2, #0x31c   ; "GlMeMeifCodec::SetInputPacket MEIF_ACK_MSG
"
48687c:	b        #0x486a08
486880:	ldrb     w8, [x22]
486884:	cbz      w8, #0x486a80
486888:	mov      w0, #0x4f
48688c:	bl       #0x2fd15c
486890:	tbz      w0, #0, #0x4868b0
486894:	adrp     x8, #0x7aa000
486898:	ldr      x8, [x8, #0x7b0]
48689c:	adrp     x2, #0x89000
4868a0:	add      x2, x2, #0x6d6   ; "GlMeMeifCodec::SetInputPacket MEIF_NACK_MSG
"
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
486928:	add      x2, x2, #0x2ee   ; "GlMeMeifCodec::SetInputPacket MEIF_DEBUG_MSG
"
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
486964:	add      x2, x2, #0x77f   ; "GlMeMeifCodec::SetInputPacket MEIF_STATE_REPORT_"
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
4869b4:	add      x2, x2, #0xda1   ; "GlMeMeifCodec::SetInputPacket MEIF_PASS_THRU_MOD"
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
486a04:	add      x2, x2, #0xdd8   ; "GlMeMeifCodec::SetInputPacket MEIF_DAC_MSG
"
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
486a30:	ldr      w9, [x19, #8]
486a34:	add      x0, sp, #8
486a38:	mov      x1, xzr
486a3c:	ldr      x8, [x8]
486a40:	mov      w2, wzr
486a44:	ldr      w8, [x8, #0x188]
486a48:	stur     xzr, [sp, #0x24]
486a4c:	stur     xzr, [sp, #0x1c]
486a50:	str      wzr, [sp, #0x2c]
486a54:	sub      w19, w8, w9
486a58:	bl       #0x34ace0
486a5c:	ldr      x0, [x20, #0xc28]
486a60:	add      x4, sp, #8
486a64:	mov      w1, #0xc
486a68:	mov      w3, #6
486a6c:	ldr      x8, [x0]
486a70:	mov      w2, w19
486a74:	ldr      x8, [x8, #0x18]
486a78:	blr      x8
486a7c:	b        #0x4867b0
486a80:	ldrb     w21, [x19, #6]
486a84:	tst      w21, #0xff
486a88:	b.ne     #0x4867b0
486a8c:	b        #0x486abc
486a90:	adrp     x8, #0x7c000
486a94:	adrp     x9, #0xcc000
486a98:	add      x8, x8, #0x9e6
486a9c:	add      x9, x9, #0xd9f   ; "MEIF_NACK_GARBAGE_RECEIVED"
486aa0:	csel     x4, x9, x8, eq
486aa4:	adrp     x2, #0x6f000
486aa8:	add      x2, x2, #0x1be
486aac:	mov      w1, #0x4f
486ab0:	bl       #0x2fe5e4
486ab4:	tst      w21, #0xff
486ab8:	b.ne     #0x4867b0
486abc:	ldrb     w8, [x19, #5]
486ac0:	strb     w8, [x20, #0xc20]
486ac4:	b        #0x4867b0
486ac8:	bl       #0x75cd40
486acc:	str      x28, [sp, #-0x40]!
486ad0:	stp      x22, x21, [sp, #0x10]
486ad4:	stp      x20, x19, [sp, #0x20]
486ad8:	stp      x29, x30, [sp, #0x30]
486adc:	add      x29, sp, #0x30
486ae0:	sub      sp, sp, #0x810
486ae4:	mrs      x20, tpidr_el0
486ae8:	ldr      x8, [x20, #0x28]
486aec:	stur     x8, [x29, #-0x38]
486af0:	ldrh     w8, [x1, #0x10]
486af4:	cmp      w8, #1
486af8:	b.ne     #0x486c28
486afc:	ldrb     w8, [x1, #6]
