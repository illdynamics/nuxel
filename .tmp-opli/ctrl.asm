47ba80:	ldr      w8, [x8, #0x188]
47ba84:	sub      w5, w8, w9
47ba88:	bl       #0x276490
47ba8c:	add      w23, w23, #1
47ba90:	cmp      w23, #0xc
47ba94:	add      x25, x25, #8
47ba98:	b.lo     #0x47ba18
47ba9c:	b        #0x47babc
47baa0:	add      x0, x19, w8, uxtw
47baa4:	mvn      w8, w8
47baa8:	adrp     x3, #0x92000
47baac:	add      w2, w8, w20
47bab0:	add      x3, x3, #0x578   ; "@"
47bab4:	mov      x1, #-1
47bab8:	bl       #0x276490
47babc:	mov      x0, x19
47bac0:	ldp      x29, x30, [sp, #0x40]
47bac4:	ldp      x20, x19, [sp, #0x30]
47bac8:	ldp      x22, x21, [sp, #0x20]
47bacc:	ldp      x24, x23, [sp, #0x10]
47bad0:	ldr      x25, [sp], #0x50
47bad4:	ret      
47bad8:	adrp     x8, #0x7aa000
47badc:	ldr      x8, [x8, #0x7b0]
47bae0:	adrp     x1, #0xa8000
47bae4:	add      x1, x1, #0xe30   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
47bae8:	mov      w2, #0x71
47baec:	ldr      x0, [x8]
47baf0:	b        #0x2fd008
47baf4:	str      x19, [sp, #-0x20]!
47baf8:	stp      x29, x30, [sp, #0x10]
47bafc:	add      x29, sp, #0x10
47bb00:	adrp     x8, #0x7aa000
47bb04:	ldr      x8, [x8, #0x7a8]
47bb08:	mov      x19, x0
47bb0c:	ldrb     w8, [x8]
47bb10:	cbz      w8, #0x47bb3c
47bb14:	mov      w0, #0x4f
47bb18:	bl       #0x2fd15c
47bb1c:	tbz      w0, #0, #0x47bb3c
47bb20:	adrp     x8, #0x7aa000
47bb24:	ldr      x8, [x8, #0x7b0]
47bb28:	adrp     x2, #0x7c000
47bb2c:	add      x2, x2, #0x9a0   ; "Pe to Me send sataiding"
47bb30:	mov      w1, #0x4f
47bb34:	ldr      x0, [x8]
47bb38:	bl       #0x2fe5e4
47bb3c:	ldr      w8, [x19, #8]
47bb40:	cmp      w8, #4
47bb44:	b.ne     #0x47bb60
47bb48:	ldrb     w8, [x19, #0x17]
47bb4c:	cbz      w8, #0x47bb60
47bb50:	mov      w1, #5
47bb54:	mov      x0, x19
47bb58:	bl       #0x47bb6c
47bb5c:	strb     wzr, [x19, #0x17]
47bb60:	ldp      x29, x30, [sp, #0x10]
47bb64:	ldr      x19, [sp], #0x20
47bb68:	ret      
47bb6c:	sub      sp, sp, #0x60
47bb70:	str      x23, [sp, #0x20]
47bb74:	stp      x22, x21, [sp, #0x30]
47bb78:	stp      x20, x19, [sp, #0x40]
47bb7c:	stp      x29, x30, [sp, #0x50]
47bb80:	add      x29, sp, #0x50
47bb84:	mrs      x22, tpidr_el0
47bb88:	ldr      x8, [x22, #0x28]
47bb8c:	adrp     x23, #0x7aa000
47bb90:	mov      w20, w1
47bb94:	mov      x19, x0
47bb98:	str      x8, [sp, #0x18]
47bb9c:	ldr      x23, [x23, #0x7a8]
47bba0:	ldrb     w8, [x23]
47bba4:	cbz      w8, #0x47bbd0
47bba8:	mov      w0, #0x4f
47bbac:	bl       #0x2fd15c
47bbb0:	tbz      w0, #0, #0x47bbd0
47bbb4:	adrp     x8, #0x7aa000
47bbb8:	ldr      x8, [x8, #0x7b0]
47bbbc:	adrp     x2, #0x62000
47bbc0:	add      x2, x2, #0x245   ; "Pe to Me send control msg"
47bbc4:	mov      w1, #0x4f
47bbc8:	ldr      x0, [x8]
47bbcc:	bl       #0x2fe5e4
47bbd0:	mov      w8, #3
47bbd4:	movk     w8, #8, lsl #16
47bbd8:	mov      x0, x19
47bbdc:	str      w8, [sp, #4]
47bbe0:	bl       #0x47b808
47bbe4:	mov      w9, #0x1d98
47bbe8:	mov      w8, #0x1da0
47bbec:	add      x21, x19, x9
47bbf0:	strh     w0, [sp, #8]
47bbf4:	add      x0, x19, x8
47bbf8:	mov      w2, #0x58
47bbfc:	mov      x1, x21
47bc00:	strh     w20, [sp, #0xa]
47bc04:	bl       #0x75d260
47bc08:	mov      w8, #0xff
47bc0c:	mov      w9, #0x1d99
47bc10:	strb     w8, [x21]
47bc14:	strb     w20, [x19, x9]
47bc18:	adrp     x21, #0x7aa000
47bc1c:	ldr      x21, [x21, #0x7b0]
47bc20:	ldr      x8, [x21]
47bc24:	ldr      w8, [x8, #0x188]
47bc28:	str      w8, [x19, #0x1d9c]
47bc2c:	ldrb     w8, [x23]
47bc30:	cbz      w8, #0x47bc88
47bc34:	mov      w0, #0x4f
47bc38:	bl       #0x2fd15c
47bc3c:	tbz      w0, #0, #0x47bc88
47bc40:	ldr      x0, [x21]
47bc44:	and      w8, w20, #0xffff
47bc48:	cmp      w8, #0xb
47bc4c:	b.hs     #0x47bc64
47bc50:	adrp     x9, #0x79d000
47bc54:	sxth     x8, w20
47bc58:	add      x9, x9, #0xba8
47bc5c:	ldr      x3, [x9, x8, lsl #3]
47bc60:	b        #0x47bc78
47bc64:	adrp     x8, #0xb6000
47bc68:	adrp     x9, #0xbf000
47bc6c:	add      x8, x8, #0x61a   ; "MEIF_STATE_UNKNOWN"
47bc70:	add      x9, x9, #0xe09   ; "MEIF_STATE_REQ_CURRENT"
47bc74:	csel     x3, x9, x8, eq
47bc78:	adrp     x2, #0xa8000
47bc7c:	add      x2, x2, #0xeed   ; "meif_control_msg(%s)"
47bc80:	mov      w1, #0x4f
47bc84:	bl       #0x2fe5e4
47bc88:	and      w8, w20, #0xffff
47bc8c:	cmp      w8, #5
47bc90:	b.ne     #0x47bc9c
47bc94:	mov      w8, #1
47bc98:	strb     w8, [x19, #0x19]
47bc9c:	add      x1, sp, #4
47bca0:	mov      w2, #8
47bca4:	mov      x0, x19
47bca8:	bl       #0x47b820
47bcac:	ldrh     w8, [sp, #6]
47bcb0:	add      x1, sp, #4
47bcb4:	mov      x0, x19
47bcb8:	add      w2, w8, #2
47bcbc:	bl       #0x47a610
47bcc0:	ldr      x8, [x22, #0x28]
47bcc4:	ldr      x9, [sp, #0x18]
47bcc8:	cmp      x8, x9
47bccc:	b.ne     #0x47bce8
47bcd0:	ldp      x29, x30, [sp, #0x50]
47bcd4:	ldp      x20, x19, [sp, #0x40]
47bcd8:	ldp      x22, x21, [sp, #0x30]
47bcdc:	ldr      x23, [sp, #0x20]
47bce0:	add      sp, sp, #0x60
47bce4:	ret      
47bce8:	bl       #0x75cd40
47bcec:	stp      x28, x23, [sp, #-0x40]!
47bcf0:	stp      x22, x21, [sp, #0x10]
47bcf4:	stp      x20, x19, [sp, #0x20]
47bcf8:	stp      x29, x30, [sp, #0x30]
47bcfc:	add      x29, sp, #0x30
47bd00:	sub      sp, sp, #0x610
47bd04:	mrs      x22, tpidr_el0
47bd08:	ldr      x8, [x22, #0x28]
47bd0c:	mov      x19, x0
47bd10:	stur     x8, [x29, #-0x38]
47bd14:	ldr      w8, [x0, #8]
47bd18:	sub      w8, w8, #4
47bd1c:	cmp      w8, #2
47bd20:	b.hi     #0x47be38
47bd24:	mov      x8, sp
47bd28:	mov      w20, w2
47bd2c:	and      w23, w1, #1
47bd30:	add      x0, x8, #8   ; " 5 exceeded:%lu"
47bd34:	mov      w2, #0x600
47bd38:	mov      w1, wzr
47bd3c:	mov      w21, w3
47bd40:	bl       #0x75d050
47bd44:	mov      w8, #9
47bd48:	movk     w8, #0x10, lsl #16
47bd4c:	mov      x0, x19
47bd50:	str      w8, [sp]
47bd54:	bl       #0x47b808
47bd58:	mov      w8, #1
47bd5c:	movk     w8, #0x4004, lsl #16
47bd60:	mov      w9, #0x18
47bd64:	strh     w0, [sp, #4]
47bd68:	strh     wzr, [sp, #6]
47bd6c:	stur     w8, [sp, #0xe]
47bd70:	strh     w9, [sp, #0x12]
47bd74:	strb     w23, [sp, #0x14]
47bd78:	ldr      x0, [x19, #0x650]
47bd7c:	ldr      x8, [x0]
47bd80:	ldr      x8, [x8, #0x298]
47bd84:	blr      x8
47bd88:	ldr      x8, [x19, #0x650]
47bd8c:	mov      w9, wzr
47bd90:	tbnz     w0, #0, #0x47bd9c
47bd94:	mov      w9, #0x6558
47bd98:	ldr      w9, [x8, x9]
47bd9c:	strh     w9, [sp, #0x16]
