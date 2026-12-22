3dbd4:	stp	x22, x21, [sp, #-0x30]!
3dbd8:	stp	x20, x19, [sp, #0x10]
3dbdc:	stp	x29, x30, [sp, #0x20]
3dbe0:	add	x29, sp, #0x20
3dbe4:	mov	x20, x0
3dbe8:	ldr	x0, [x0, #8]
3dbec:	mov	x19, x2
3dbf0:	mov	w21, w1
3dbf4:	bl	#0x3ec6c
3dbf8:	ldr	x8, [x0]
3dbfc:	mov	w1, w21
3dc00:	mov	x22, x0
3dc04:	ldr	x8, [x8, #0x20]
3dc08:	blr	x8
3dc0c:	ldr	x8, [x22]
3dc10:	and	w2, w21, #0xffff
3dc14:	mov	x0, x22
3dc18:	mov	x1, x19
3dc1c:	ldr	x8, [x8, #0x40]
3dc20:	blr	x8
3dc24:	ldr	x0, [x20, #8]
3dc28:	ldp	x29, x30, [sp, #0x20]
3dc2c:	ldp	x20, x19, [sp, #0x10]
3dc30:	mov	w1, #0x1e
3dc34:	mov	x2, x22
3dc38:	ldp	x22, x21, [sp], #0x30
3dc3c:	b	#0x3ec44
3dc40:	and	w8, w1, #0xffff
3dc44:	cmp	w8, #0x1f
3dc48:	b.ne	#0x3dcb8
3dc4c:	str	x21, [sp, #-0x30]!
3dc50:	stp	x20, x19, [sp, #0x10]
3dc54:	stp	x29, x30, [sp, #0x20]
3dc58:	add	x29, sp, #0x20
3dc5c:	ldr	x8, [x2]
3dc60:	mov	x19, x0
3dc64:	mov	x0, x2
3dc68:	mov	x20, x2
3dc6c:	ldr	x8, [x8, #0x58]
3dc70:	blr	x8
3dc74:	ldr	x8, [x20]
3dc78:	mov	w21, w0
3dc7c:	and	w1, w0, #0xffff
3dc80:	mov	x0, x20
3dc84:	ldr	x8, [x8, #0x78]
3dc88:	blr	x8
3dc8c:	ldr	x8, [x19, #0x10]!
3dc90:	mov	x2, x0
3dc94:	mov	w1, w21
3dc98:	ldr	x8, [x8, #0x10]
3dc9c:	mov	x0, x19
3dca0:	blr	x8
3dca4:	ldp	x29, x30, [sp, #0x20]
3dca8:	ldp	x20, x19, [sp, #0x10]
3dcac:	mov	w0, #1
3dcb0:	ldr	x21, [sp], #0x30
3dcb4:	ret	
3dcb8:	mov	w0, wzr
3dcbc:	ret	
3dcc0:	adrp	x8, #0x49000
3dcc4:	ldr	x8, [x8, #0x540]
3dcc8:	add	x8, x8, #0x10
3dccc:	stp	x8, x1, [x0]
3dcd0:	ret	
3dcd4:	stp	x22, x21, [sp, #-0x30]!
3dcd8:	stp	x20, x19, [sp, #0x10]
3dcdc:	stp	x29, x30, [sp, #0x20]
3dce0:	add	x29, sp, #0x20
3dce4:	mov	x20, x0
3dce8:	ldr	x0, [x0, #8]
3dcec:	mov	x19, x2
3dcf0:	mov	w21, w1
3dcf4:	bl	#0x3ec6c
3dcf8:	ldr	x8, [x0]
3dcfc:	mov	w1, w21
3dd00:	mov	x22, x0
3dd04:	ldr	x8, [x8, #0x20]
3dd08:	blr	x8
3dd0c:	ldr	x8, [x22]
3dd10:	and	w2, w21, #0xffff
3dd14:	mov	x0, x22
3dd18:	mov	x1, x19
3dd1c:	ldr	x8, [x8, #0x40]
3dd20:	blr	x8
3dd24:	ldr	x0, [x20, #8]
3dd28:	ldp	x29, x30, [sp, #0x20]
3dd2c:	ldp	x20, x19, [sp, #0x10]
3dd30:	mov	w1, #0x20
3dd34:	mov	x2, x22
3dd38:	ldp	x22, x21, [sp], #0x30
3dd3c:	b	#0x3ec44
3dd40:	and	w8, w1, #0xffff
3dd44:	cmp	w8, #0x21
3dd48:	b.ne	#0x3ddb8
3dd4c:	str	x21, [sp, #-0x30]!
3dd50:	stp	x20, x19, [sp, #0x10]
3dd54:	stp	x29, x30, [sp, #0x20]
3dd58:	add	x29, sp, #0x20
3dd5c:	ldr	x8, [x2]
3dd60:	mov	x19, x0
