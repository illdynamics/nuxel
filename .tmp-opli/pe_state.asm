47fc80:	ldr      x8, [x20, #0x640]
47fc84:	ldr      h0, [x19, #0xc]
47fc88:	mov      x10, #0x3ef0000000000000
47fc8c:	fmov     d2, x10
47fc90:	ldr      x9, [x8]
47fc94:	ucvtf    d0, d0
47fc98:	ucvtf    d1, w0
47fc9c:	fmul     d0, d0, d2
47fca0:	ldr      x9, [x9, #0xb0]
47fca4:	fadd     d8, d0, d1
47fca8:	mov      w1, #1
47fcac:	mov      x0, x8
47fcb0:	mov      v0.16b, v8.16b
47fcb4:	blr      x9
47fcb8:	ldrb     w8, [x21]
47fcbc:	cbz      w8, #0x47fcfc
47fcc0:	mov      w0, #0x4f
47fcc4:	bl       #0x2fd15c
47fcc8:	tbz      w0, #0, #0x47fcfc
47fccc:	adrp     x8, #0x7aa000
47fcd0:	ldr      x8, [x8, #0x7b0]
47fcd4:	ldp      x29, x30, [sp, #0x20]
47fcd8:	ldp      x20, x19, [sp, #0x10]
47fcdc:	ldr      x21, [sp, #8]
47fce0:	ldr      x0, [x8]
47fce4:	adrp     x2, #0xa4000
47fce8:	add      x2, x2, #0x833   ; "m_pGlPosEng->SetSyncinPulseLms(%fms)"
47fcec:	mov      w1, #0x4f
47fcf0:	mov      v0.16b, v8.16b
47fcf4:	ldr      d8, [sp], #0x30
47fcf8:	b        #0x2fe5e4
47fcfc:	ldp      x29, x30, [sp, #0x20]
47fd00:	ldp      x20, x19, [sp, #0x10]
47fd04:	ldr      x21, [sp, #8]
47fd08:	ldr      d8, [sp], #0x30
47fd0c:	ret      
47fd10:	str      x21, [sp, #-0x30]!
47fd14:	stp      x20, x19, [sp, #0x10]
47fd18:	stp      x29, x30, [sp, #0x20]
47fd1c:	add      x29, sp, #0x20
47fd20:	adrp     x21, #0x7aa000
47fd24:	ldr      x21, [x21, #0x7a8]
47fd28:	mov      x19, x1
47fd2c:	mov      x20, x0
47fd30:	ldrb     w8, [x21]
47fd34:	cbz      w8, #0x47fd60
47fd38:	mov      w0, #0x4b
47fd3c:	bl       #0x2fd15c
47fd40:	tbz      w0, #0, #0x47fd60
47fd44:	adrp     x8, #0x7aa000
47fd48:	ldr      x8, [x8, #0x7b0]
47fd4c:	adrp     x2, #0x9f000
47fd50:	add      x2, x2, #0xdee   ; "meif_error_msg:"
47fd54:	mov      w1, #0x4b
47fd58:	ldr      x0, [x8]
47fd5c:	bl       #0x2fe5e4
47fd60:	ldrh     w8, [x19, #6]
47fd64:	cmp      w8, #8, lsl #12
47fd68:	b.ge     #0x47fdc0
47fd6c:	mov      w9, #-0x1001
47fd70:	add      w8, w8, w9
47fd74:	cmp      w8, #7
47fd78:	b.hi     #0x47ff98
47fd7c:	adrp     x9, #0x154000
47fd80:	add      x9, x9, #0xcc5
47fd84:	adr      x10, #0x47fd94
47fd88:	ldrb     w11, [x9, x8]
47fd8c:	add      x10, x10, x11, lsl #2
47fd90:	br       x10
47fd94:	ldrb     w8, [x21]
47fd98:	cbz      w8, #0x47ffd4
47fd9c:	mov      w0, #0x4b
47fda0:	bl       #0x2fd15c
47fda4:	tbz      w0, #0, #0x47ffd4
47fda8:	adrp     x8, #0x7aa000
47fdac:	ldr      x8, [x8, #0x7b0]
47fdb0:	ldp      w3, w4, [x19, #8]
47fdb4:	adrp     x2, #0x58000
47fdb8:	add      x2, x2, #0xf91   ; "Illegal state transition %u->%u"
47fdbc:	b        #0x47ffbc
47fdc0:	b.eq     #0x47fe10
47fdc4:	mov      w9, #0x8001
47fdc8:	cmp      w8, w9
47fdcc:	b.eq     #0x47ff74
47fdd0:	mov      w9, #0x8006
47fdd4:	cmp      w8, w9
47fdd8:	b.ne     #0x47ff98
47fddc:	ldrb     w8, [x21]
47fde0:	cbz      w8, #0x47fe10
47fde4:	mov      w0, #0xb
47fde8:	bl       #0x2fd15c
47fdec:	tbz      w0, #0, #0x47fe10
47fdf0:	adrp     x8, #0x7aa000
47fdf4:	ldr      x8, [x8, #0x7b0]
47fdf8:	ldr      w3, [x19, #8]
47fdfc:	adrp     x2, #0x92000
47fe00:	add      x2, x2, #0x5c8   ; "COM Open Failure on COM%hu"
47fe04:	ldr      x0, [x8]
47fe08:	mov      w1, #0xb
47fe0c:	bl       #0x2fe5e4
47fe10:	ldr      x0, [x20, #0x640]
47fe14:	ldp      x29, x30, [sp, #0x20]
47fe18:	ldp      x20, x19, [sp, #0x10]
47fe1c:	ldr      x8, [x0]
47fe20:	ldr      x1, [x8, #0xb8]
47fe24:	ldr      x21, [sp], #0x30
47fe28:	br       x1
47fe2c:	ldrb     w8, [x21]
47fe30:	cbz      w8, #0x47ffd4
47fe34:	mov      w0, #0x4b
47fe38:	bl       #0x2fd15c
47fe3c:	tbz      w0, #0, #0x47ffd4
47fe40:	adrp     x8, #0x7aa000
47fe44:	ldr      x8, [x8, #0x7b0]
47fe48:	ldr      w3, [x19, #8]
47fe4c:	adrp     x2, #0xd5000
47fe50:	add      x2, x2, #0x43d   ; "Unsupported Configuration Sub Block 0x%04x "
47fe54:	b        #0x47ff30
47fe58:	ldrb     w8, [x21]
47fe5c:	cbz      w8, #0x47ffd4
