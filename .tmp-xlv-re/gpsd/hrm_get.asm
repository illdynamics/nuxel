499d80:	stp	x28, x21, [sp, #-0x30]!
499d84:	stp	x20, x19, [sp, #0x10]
499d88:	stp	x29, x30, [sp, #0x20]
499d8c:	add	x29, sp, #0x20
499d90:	sub	sp, sp, #0x4e0
499d94:	mrs	x21, tpidr_el0
499d98:	ldr	x8, [x21, #0x28]
499d9c:	mov	w20, w2
499da0:	mov	x19, x1
499da4:	stur	x8, [x29, #-0x28]
499da8:	ldr	x0, [x0, #8]
499dac:	ldr	x8, [x0]
499db0:	ldr	x8, [x8, #0x198]
499db4:	blr	x8
499db8:	cmp	w0, #0x4b1
499dbc:	b.lo	#0x499ddc
499dc0:	adrp	x8, #0x7aa000
499dc4:	ldr	x8, [x8, #0x7b0]
499dc8:	adrp	x1, #0xc0000
499dcc:	add	x1, x1, #0x56
499dd0:	mov	w2, #0x15d
499dd4:	ldr	x0, [x8]
499dd8:	bl	#0x2fd008
499ddc:	mov	x0, x19
499de0:	bl	#0x495708
499de4:	and	w3, w0, #1
499de8:	add	x0, sp, #8
499dec:	add	x1, sp, #0x28
499df0:	mov	w2, #0x4b0
499df4:	bl	#0x49e6f0
499df8:	add	x0, sp, #8
499dfc:	mov	w1, w20
499e00:	bl	#0x49eab8
499e04:	add	x0, sp, #8
499e08:	bl	#0x49e70c
499e0c:	mov	w4, w0
499e10:	add	x3, sp, #0x28
499e14:	mov	w2, #0xe
499e18:	mov	x0, x19
499e1c:	mov	w1, wzr
499e20:	bl	#0x49541c
499e24:	ldr	x8, [x21, #0x28]
499e28:	ldur	x9, [x29, #-0x28]
499e2c:	cmp	x8, x9
499e30:	b.ne	#0x499e48
499e34:	add	sp, sp, #0x4e0
499e38:	ldp	x29, x30, [sp, #0x20]
499e3c:	ldp	x20, x19, [sp, #0x10]
499e40:	ldp	x28, x21, [sp], #0x30
499e44:	ret	
499e48:	bl	#0x75cd40
499e4c:	str	x28, [sp, #-0x40]!
499e50:	stp	x22, x21, [sp, #0x10]
499e54:	stp	x20, x19, [sp, #0x20]
499e58:	stp	x29, x30, [sp, #0x30]
499e5c:	add	x29, sp, #0x30
499e60:	sub	sp, sp, #0x4e0
499e64:	mrs	x21, tpidr_el0
499e68:	ldr	x8, [x21, #0x28]
499e6c:	mov	x20, x2
499e70:	mov	x19, x1
499e74:	stur	x8, [x29, #-0x38]
499e78:	ldr	x0, [x0, #8]
499e7c:	ldr	x8, [x0]
499e80:	ldr	x8, [x8, #0x198]
499e84:	blr	x8
499e88:	cmp	w0, #0x4b1
499e8c:	b.lo	#0x499eac
499e90:	adrp	x8, #0x7aa000
499e94:	ldr	x8, [x8, #0x7b0]
499e98:	adrp	x1, #0xc0000
499e9c:	add	x1, x1, #0x56
499ea0:	mov	w2, #0x16c
499ea4:	ldr	x0, [x8]
499ea8:	bl	#0x2fd008
499eac:	mov	x0, x19
499eb0:	bl	#0x495708
499eb4:	and	w3, w0, #1
499eb8:	add	x0, sp, #8
499ebc:	add	x1, sp, #0x28
