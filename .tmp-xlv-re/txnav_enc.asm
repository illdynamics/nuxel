3dad0:	adrp	x8, #0x49000
3dad4:	ldr	x8, [x8, #0x538]
3dad8:	add	x8, x8, #0x10
3dadc:	stp	x8, x1, [x0]
3dae0:	ret	
3dae4:	str	x21, [sp, #-0x30]!
3dae8:	stp	x20, x19, [sp, #0x10]
3daec:	stp	x29, x30, [sp, #0x20]
3daf0:	add	x29, sp, #0x20
3daf4:	mov	x19, x0
3daf8:	ldr	x0, [x0, #8]
3dafc:	mov	w20, w1
3db00:	bl	#0x3ec6c
3db04:	ldr	x8, [x0]
3db08:	and	w1, w20, #1
3db0c:	mov	x21, x0
3db10:	ldr	x8, [x8, #0x10]
3db14:	blr	x8
3db18:	ldr	x0, [x19, #8]
3db1c:	ldp	x29, x30, [sp, #0x20]
3db20:	ldp	x20, x19, [sp, #0x10]
3db24:	mov	w1, #0x1c
3db28:	mov	x2, x21
3db2c:	ldr	x21, [sp], #0x30
3db30:	b	#0x3ec44
3db34:	stp	x24, x23, [sp, #-0x40]!
3db38:	stp	x22, x21, [sp, #0x10]
3db3c:	stp	x20, x19, [sp, #0x20]
3db40:	stp	x29, x30, [sp, #0x30]
3db44:	add	x29, sp, #0x30
3db48:	mov	x22, x0
3db4c:	ldr	x0, [x0, #8]
3db50:	mov	w19, w4
3db54:	mov	w20, w3
3db58:	mov	w21, w2
3db5c:	mov	w23, w1
3db60:	bl	#0x3ec6c
3db64:	ldr	x8, [x0]
3db68:	and	w1, w23, #1
3db6c:	mov	x24, x0
3db70:	ldr	x8, [x8, #0x10]
3db74:	blr	x8
3db78:	ldr	x8, [x24]
3db7c:	and	w1, w21, #1
3db80:	mov	x0, x24
3db84:	ldr	x8, [x8, #0x10]
3db88:	blr	x8
3db8c:	ldr	x8, [x24]
3db90:	mov	x0, x24
3db94:	mov	w1, w20
3db98:	ldr	x8, [x8, #0x20]
3db9c:	blr	x8
3dba0:	ldr	x8, [x24]
3dba4:	mov	x0, x24
3dba8:	mov	w1, w19
3dbac:	ldr	x8, [x8, #0x20]
3dbb0:	blr	x8
3dbb4:	ldr	x0, [x22, #8]
3dbb8:	ldp	x29, x30, [sp, #0x30]
3dbbc:	ldp	x20, x19, [sp, #0x20]
3dbc0:	ldp	x22, x21, [sp, #0x10]
3dbc4:	mov	w1, #0x1d
3dbc8:	mov	x2, x24
3dbcc:	ldp	x24, x23, [sp], #0x40
3dbd0:	b	#0x3ec44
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
