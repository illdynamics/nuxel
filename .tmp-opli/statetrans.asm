486d88:	str      x21, [sp, #-0x30]!
486d8c:	stp      x20, x19, [sp, #0x10]
486d90:	stp      x29, x30, [sp, #0x20]
486d94:	add      x29, sp, #0x20
486d98:	adrp     x21, #0x7aa000
486d9c:	ldr      x21, [x21, #0x7a8]
486da0:	mov      x19, x1
486da4:	mov      x20, x0
486da8:	ldrb     w8, [x21]
486dac:	cbz      w8, #0x486dd8
486db0:	mov      w0, #0xb
486db4:	bl       #0x2fd15c
486db8:	tbz      w0, #0, #0x486dd8
486dbc:	adrp     x8, #0x7aa000
486dc0:	ldr      x8, [x8, #0x7b0]
486dc4:	adrp     x2, #0x9f000
486dc8:	add      x2, x2, #0xdee   ; "meif_error_msg:"
486dcc:	mov      w1, #0xb
486dd0:	ldr      x0, [x8]
486dd4:	bl       #0x2fe5e4
486dd8:	ldrh     w8, [x19, #6]
486ddc:	cmp      w8, #8, lsl #12
486de0:	b.ge     #0x486e38
486de4:	mov      w9, #-0x1001
486de8:	add      w8, w8, w9
486dec:	cmp      w8, #7
486df0:	b.hi     #0x487010
486df4:	adrp     x9, #0x154000
486df8:	add      x9, x9, #0xcc5
486dfc:	adr      x10, #0x486e0c
486e00:	ldrb     w11, [x9, x8]
486e04:	add      x10, x10, x11, lsl #2
486e08:	br       x10
486e0c:	ldrb     w8, [x21]
486e10:	cbz      w8, #0x48704c
486e14:	mov      w0, #0xb
486e18:	bl       #0x2fd15c
486e1c:	tbz      w0, #0, #0x48704c
486e20:	adrp     x8, #0x7aa000
486e24:	ldr      x8, [x8, #0x7b0]
486e28:	ldp      w3, w4, [x19, #8]
486e2c:	adrp     x2, #0x58000
486e30:	add      x2, x2, #0xf91   ; "Illegal state transition %u->%u"
486e34:	b        #0x487034
486e38:	b.eq     #0x486e88
486e3c:	mov      w9, #0x8001
486e40:	cmp      w8, w9
486e44:	b.eq     #0x486fec
486e48:	mov      w9, #0x8006
486e4c:	cmp      w8, w9
486e50:	b.ne     #0x487010
486e54:	ldrb     w8, [x21]
486e58:	cbz      w8, #0x486e88
486e5c:	mov      w0, #0xb
486e60:	bl       #0x2fd15c
486e64:	tbz      w0, #0, #0x486e88
486e68:	adrp     x8, #0x7aa000
486e6c:	ldr      x8, [x8, #0x7b0]
486e70:	ldr      w3, [x19, #8]
486e74:	adrp     x2, #0x92000
486e78:	add      x2, x2, #0x5c8   ; "COM Open Failure on COM%hu"
486e7c:	ldr      x0, [x8]
486e80:	mov      w1, #0xb
486e84:	bl       #0x2fe5e4
486e88:	ldr      x0, [x20, #0xc28]
486e8c:	ldp      x29, x30, [sp, #0x20]
486e90:	ldp      x20, x19, [sp, #0x10]
486e94:	ldr      x8, [x0]
486e98:	ldr      x1, [x8, #0xb8]
486e9c:	ldr      x21, [sp], #0x30
486ea0:	br       x1
486ea4:	ldrb     w8, [x21]
486ea8:	cbz      w8, #0x48704c
486eac:	mov      w0, #0xb
486eb0:	bl       #0x2fd15c
486eb4:	tbz      w0, #0, #0x48704c
486eb8:	adrp     x8, #0x7aa000
486ebc:	ldr      x8, [x8, #0x7b0]
486ec0:	ldr      w3, [x19, #8]
486ec4:	adrp     x2, #0xd5000
486ec8:	add      x2, x2, #0x43d   ; "Unsupported Configuration Sub Block 0x%04x "
486ecc:	b        #0x486fa8
486ed0:	ldrb     w8, [x21]
486ed4:	cbz      w8, #0x48704c
486ed8:	mov      w0, #0xb
486edc:	bl       #0x2fd15c
486ee0:	tbz      w0, #0, #0x48704c
486ee4:	adrp     x8, #0x7aa000
486ee8:	ldr      x8, [x8, #0x7b0]
486eec:	ldr      w3, [x19, #8]
486ef0:	adrp     x2, #0xb6000
486ef4:	add      x2, x2, #0x665   ; "Unsupported Sub Block for Configuration Get 0x%04x "
486ef8:	b        #0x486fa8
486efc:	ldrb     w8, [x21]
486f00:	cbz      w8, #0x48704c
486f04:	mov      w0, #0xb
486f08:	bl       #0x2fd15c
486f0c:	tbz      w0, #0, #0x48704c
486f10:	adrp     x8, #0x7aa000
486f14:	ldr      x8, [x8, #0x7b0]
486f18:	ldr      w3, [x19, #8]
486f1c:	adrp     x2, #0xd1000
486f20:	add      x2, x2, #0x20e   ; "Test 0x%04x not supported "
486f24:	b        #0x486fa8
486f28:	ldrb     w8, [x21]
486f2c:	cbz      w8, #0x48704c
486f30:	mov      w0, #0xb
486f34:	bl       #0x2fd15c
486f38:	tbz      w0, #0, #0x48704c
486f3c:	adrp     x8, #0x7aa000
486f40:	ldr      x8, [x8, #0x7b0]
486f44:	ldr      w3, [x19, #8]
486f48:	adrp     x2, #0xb6000
486f4c:	add      x2, x2, #0x69a   ; "Test 0x%04x denied "
486f50:	b        #0x486fa8
486f54:	ldrb     w8, [x21]
486f58:	cbz      w8, #0x48704c
486f5c:	mov      w0, #0xb
486f60:	bl       #0x2fd15c
486f64:	tbz      w0, #0, #0x48704c
486f68:	adrp     x8, #0x7aa000
486f6c:	ldr      x8, [x8, #0x7b0]
486f70:	ldr      w3, [x19, #8]
486f74:	adrp     x2, #0x92000
486f78:	add      x2, x2, #0x5ae   ; "Test 0x%04x not running "
486f7c:	b        #0x486fa8
486f80:	ldrb     w8, [x21]
486f84:	cbz      w8, #0x48704c
486f88:	mov      w0, #0xb
486f8c:	bl       #0x2fd15c
486f90:	tbz      w0, #0, #0x48704c
486f94:	adrp     x8, #0x7aa000
486f98:	ldr      x8, [x8, #0x7b0]
486f9c:	ldr      w3, [x19, #8]
486fa0:	adrp     x2, #0x77000
486fa4:	add      x2, x2, #0xf32   ; "Unsupported message 0x%04x received "
486fa8:	ldr      x0, [x8]
486fac:	ldp      x29, x30, [sp, #0x20]
486fb0:	ldp      x20, x19, [sp, #0x10]
486fb4:	mov      w1, #0xb
486fb8:	ldr      x21, [sp], #0x30
486fbc:	b        #0x2fe5e4
486fc0:	ldrb     w8, [x21]
486fc4:	cbz      w8, #0x48704c
486fc8:	mov      w0, #0xb
486fcc:	bl       #0x2fd15c
486fd0:	tbz      w0, #0, #0x48704c
486fd4:	adrp     x8, #0x7aa000
486fd8:	ldr      x8, [x8, #0x7b0]
486fdc:	ldp      w3, w4, [x19, #8]
486fe0:	adrp     x2, #0xa4000
486fe4:	add      x2, x2, #0x859   ; "Unsupported configuration value: Sub Block 0x%04x, byte offset %u "
486fe8:	b        #0x487034
486fec:	adrp     x8, #0x7aa000
486ff0:	ldr      x8, [x8, #0x7b0]
486ff4:	ldr      w2, [x19, #8]
486ff8:	add      x1, x19, #0x10
486ffc:	ldp      x29, x30, [sp, #0x20]
487000:	ldr      x0, [x8]
487004:	ldp      x20, x19, [sp, #0x10]
487008:	ldr      x21, [sp], #0x30
48700c:	b        #0x2fd008
487010:	ldrb     w8, [x21]
487014:	cbz      w8, #0x48704c
487018:	mov      w0, #0xb
48701c:	bl       #0x2fd15c
487020:	tbz      w0, #0, #0x48704c
487024:	adrp     x8, #0x7aa000
487028:	ldr      x8, [x8, #0x7b0]
48702c:	ldp      w3, w4, [x19, #8]
487030:	add      x2, x19, #0x10
487034:	ldr      x0, [x8]
487038:	ldp      x29, x30, [sp, #0x20]
48703c:	ldp      x20, x19, [sp, #0x10]
487040:	mov      w1, #0xb
487044:	ldr      x21, [sp], #0x30
487048:	b        #0x2fe5e4
48704c:	ldp      x29, x30, [sp, #0x20]
487050:	ldp      x20, x19, [sp, #0x10]
487054:	ldr      x21, [sp], #0x30
487058:	ret      
48705c:	str      x28, [sp, #-0x30]!
487060:	stp      x20, x19, [sp, #0x10]
487064:	stp      x29, x30, [sp, #0x20]
487068:	add      x29, sp, #0x20
48706c:	sub      sp, sp, #0x610
487070:	mrs      x20, tpidr_el0
487074:	ldr      x8, [x20, #0x28]
487078:	mov      x19, x0
48707c:	mov      x0, sp
