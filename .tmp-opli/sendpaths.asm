4870c0:	and      w12, w11, #0xff
4870c4:	strh     w8, [sp, #4]
4870c8:	ubfx     w8, w8, #8, #8
4870cc:	add      w8, w12, w8
4870d0:	ldr      w12, [x9, #0x18]
4870d4:	ldrb     w10, [sp, #9]
4870d8:	ldrb     w11, [sp, #0xb]
4870dc:	mov      x1, sp
4870e0:	str      w12, [sp, #0x10]
4870e4:	ldrb     w9, [x9, #0x1c]
4870e8:	add      w8, w8, w10
4870ec:	add      w8, w8, w11
4870f0:	mov      w11, #1
4870f4:	mov      w10, #0x18
4870f8:	strh     w11, [sp, #6]
4870fc:	ldrb     w11, [sp, #0xe]
487100:	strh     w10, [sp, #2]
487104:	strh     w9, [sp, #0xc]
487108:	ubfx     w10, w9, #8, #8
48710c:	add      w8, w8, w9
487110:	ldrb     w9, [sp, #0xf]
487114:	add      w8, w8, w10
487118:	add      w8, w8, w11
48711c:	ldrb     w10, [sp, #0x14]
487120:	add      w8, w8, w9
487124:	ubfx     w11, w12, #8, #8
487128:	add      w8, w8, w12, uxtb
48712c:	ubfx     w9, w12, #0x10, #8
487130:	add      w8, w8, w11
487134:	ldrb     w11, [sp, #0x15]
487138:	lsr      w12, w12, #0x18
48713c:	add      w8, w8, w9
487140:	ldrb     w9, [sp, #0x16]
487144:	add      w8, w8, w12
487148:	ldrb     w12, [sp, #0x17]
48714c:	add      w8, w8, w10
487150:	add      w8, w8, w11
487154:	add      w8, w8, w9
487158:	add      w8, w8, w12
48715c:	add      w8, w8, #0x30
487160:	mov      w2, #0x1a
487164:	mov      x0, x19
487168:	strh     w8, [sp, #0x18]
48716c:	bl       #0x485b08
487170:	ldr      x8, [x20, #0x28]
487174:	ldur     x9, [x29, #-0x28]
487178:	cmp      x8, x9
48717c:	b.ne     #0x487194
487180:	add      sp, sp, #0x610
487184:	ldp      x29, x30, [sp, #0x20]
487188:	ldp      x20, x19, [sp, #0x10]
48718c:	ldr      x28, [sp], #0x30
487190:	ret      
487194:	bl       #0x75cd40
487198:	sub      sp, sp, #0x40
48719c:	str      x19, [sp, #0x20]
4871a0:	stp      x29, x30, [sp, #0x30]
4871a4:	add      x29, sp, #0x30
4871a8:	adrp     x8, #0x154000
4871ac:	mrs      x19, tpidr_el0
4871b0:	add      x8, x8, #0xd57   ; "b'\xa5\x93\x03'"
4871b4:	ldr      x9, [x19, #0x28]
4871b8:	ldur     x10, [x8, #6]
4871bc:	ldr      x8, [x8]
4871c0:	add      x1, sp, #8
4871c4:	str      x9, [sp, #0x18]
4871c8:	stur     x10, [sp, #0xe]
4871cc:	str      x8, [sp, #8]
4871d0:	ldr      x0, [x0, #0xc28]
4871d4:	mov      w2, #0xe
4871d8:	ldr      x8, [x0]
4871dc:	ldr      x8, [x8, #0x70]
4871e0:	blr      x8
4871e4:	ldr      x8, [x19, #0x28]
4871e8:	ldr      x9, [sp, #0x18]
4871ec:	cmp      x8, x9
4871f0:	b.ne     #0x487204
4871f4:	ldp      x29, x30, [sp, #0x30]
4871f8:	ldr      x19, [sp, #0x20]
4871fc:	add      sp, sp, #0x40
487200:	ret      
487204:	bl       #0x75cd40
487208:	str      x28, [sp, #-0x40]!
48720c:	stp      x22, x21, [sp, #0x10]
487210:	stp      x20, x19, [sp, #0x20]
487214:	stp      x29, x30, [sp, #0x30]
487218:	add      x29, sp, #0x30
48721c:	sub      sp, sp, #0x610
487220:	mrs      x22, tpidr_el0
487224:	ldr      x8, [x22, #0x28]
487228:	mov      x19, x0
48722c:	mov      w20, w2
487230:	mov      w21, w1
487234:	stur     x8, [x29, #-0x38]
487238:	ldr      x0, [x0, #0x18]
48723c:	ldr      x8, [x0]
487240:	ldr      x8, [x8, #0x60]
487244:	blr      x8
487248:	tbz      w0, #0, #0x487330
48724c:	adrp     x8, #0x7aa000
487250:	ldr      x8, [x8, #0x7a8]
487254:	ldrb     w8, [x8]
487258:	cbz      w8, #0x487288
48725c:	mov      w0, #0x4f
487260:	bl       #0x2fd15c
487264:	tbz      w0, #0, #0x487288
487268:	adrp     x8, #0x7aa000
48726c:	ldr      x8, [x8, #0x7b0]
487270:	adrp     x2, #0xd1000
487274:	add      x2, x2, #0x1db   ; "SendMicroNavConfig %x"
487278:	mov      w1, #0x4f
48727c:	ldr      x0, [x8]
487280:	mov      w3, w21
487284:	bl       #0x2fe5e4
487288:	mov      x0, sp
48728c:	mov      w2, #0x608
487290:	mov      w1, wzr
487294:	bl       #0x75d050
487298:	mov      w8, #0x8183
48729c:	strh     w8, [sp]
4872a0:	ldrh     w8, [x19, #0xc20]
4872a4:	mov      w9, #0x10
4872a8:	ubfx     w11, w21, #0x10, #8
4872ac:	mov      x1, sp
4872b0:	add      w10, w8, #1
4872b4:	bfxil    w8, w10, #0, #8
4872b8:	strh     w8, [x19, #0xc20]
4872bc:	strh     w8, [sp, #4]
4872c0:	ubfx     w8, w8, #8, #8
4872c4:	and      w10, w10, #0xff
4872c8:	strh     w9, [sp, #2]
4872cc:	ldrb     w9, [sp, #6]
4872d0:	add      w8, w10, w8
4872d4:	ldrb     w10, [sp, #7]
4872d8:	mov      w2, #0x12
4872dc:	add      w8, w8, w9
4872e0:	ubfx     w9, w21, #8, #8
4872e4:	add      w8, w8, w10
4872e8:	add      w8, w8, w21, uxtb
4872ec:	add      w8, w8, w9
4872f0:	lsr      w9, w21, #0x18
4872f4:	add      w8, w8, w11
4872f8:	ldrb     w11, [sp, #0xe]
4872fc:	add      w8, w8, w9
487300:	ldrb     w9, [sp, #0xf]
487304:	and      w10, w20, #0xff00
487308:	add      w8, w8, w20, uxtb
48730c:	add      w8, w8, w10, lsr #8
487310:	add      w8, w8, w11
487314:	add      w8, w8, w9
487318:	add      w8, w8, #0x114
48731c:	mov      x0, x19
487320:	str      w21, [sp, #8]
487324:	strh     w20, [sp, #0xc]
487328:	strh     w8, [sp, #0x10]
48732c:	bl       #0x485b08
487330:	ldr      x8, [x22, #0x28]
487334:	ldur     x9, [x29, #-0x38]
487338:	cmp      x8, x9
48733c:	b.ne     #0x487358
487340:	add      sp, sp, #0x610
487344:	ldp      x29, x30, [sp, #0x30]
487348:	ldp      x20, x19, [sp, #0x20]
48734c:	ldp      x22, x21, [sp, #0x10]
487350:	ldr      x28, [sp], #0x40
487354:	ret      
487358:	bl       #0x75cd40
48735c:	sub      sp, sp, #0x60
487360:	str      x21, [sp, #0x30]
487364:	stp      x20, x19, [sp, #0x40]
487368:	stp      x29, x30, [sp, #0x50]
48736c:	add      x29, sp, #0x50
487370:	mrs      x21, tpidr_el0
487374:	ldr      x8, [x21, #0x28]
487378:	mov      x19, x0
48737c:	mov      w20, w1
487380:	str      x8, [sp, #0x28]
487384:	ldr      x0, [x0, #0x18]
487388:	ldr      x8, [x0]
48738c:	ldr      x8, [x8, #0x60]
487390:	blr      x8
487394:	tbz      w0, #0, #0x487450
487398:	adrp     x8, #0x7aa000
48739c:	ldr      x8, [x8, #0x7a8]
4873a0:	ldrb     w8, [x8]
4873a4:	cbz      w8, #0x4873d4
4873a8:	mov      w0, #0x4f
4873ac:	bl       #0x2fd15c
4873b0:	tbz      w0, #0, #0x4873d4
4873b4:	adrp     x8, #0x7aa000
4873b8:	ldr      x8, [x8, #0x7b0]
4873bc:	adrp     x2, #0xbf000
4873c0:	add      x2, x2, #0xec3   ; "Host ME HB to MCU %lu"
4873c4:	mov      w1, #0x4f
4873c8:	ldr      x0, [x8]
4873cc:	mov      w3, w20
4873d0:	bl       #0x2fe5e4
4873d4:	movi     v0.2d, #0000000000000000
4873d8:	mov      w8, #0x8185
4873dc:	stp      q0, q0, [sp]
