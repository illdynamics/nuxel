47d1c0:	ldr      x8, [x8, #0x7a8]
47d1c4:	ldrb     w8, [x8]
47d1c8:	cbz      w8, #0x47d210
47d1cc:	mov      w0, #0x4f
47d1d0:	mov      w19, w1
47d1d4:	bl       #0x2fd15c
47d1d8:	tbz      w0, #0, #0x47d210
47d1dc:	adrp     x8, #0x7aa000
47d1e0:	ldr      x8, [x8, #0x7b0]
47d1e4:	ldp      x29, x30, [sp, #0x10]
47d1e8:	tst      w19, #1
47d1ec:	mov      w9, #0x46
47d1f0:	ldr      x0, [x8]
47d1f4:	mov      w8, #0x54
47d1f8:	adrp     x2, #0x5d000
47d1fc:	csel     w3, w8, w9, ne
47d200:	add      x2, x2, #0x37b   ; "Pe to Me set L5 MSB mode %c - THIS IS NOT IMLEMENED YET!"
47d204:	mov      w1, #0x4f
47d208:	ldr      x19, [sp], #0x20
47d20c:	b        #0x2fe5e4
47d210:	ldp      x29, x30, [sp, #0x10]
47d214:	ldr      x19, [sp], #0x20
47d218:	ret      
47d21c:	sub      sp, sp, #0x50
47d220:	stp      x22, x21, [sp, #0x20]
47d224:	stp      x20, x19, [sp, #0x30]
47d228:	stp      x29, x30, [sp, #0x40]
47d22c:	add      x29, sp, #0x40
47d230:	mrs      x21, tpidr_el0
47d234:	ldr      x8, [x21, #0x28]
47d238:	adrp     x22, #0x7aa000
47d23c:	mov      x20, x1
47d240:	mov      x19, x0
47d244:	str      x8, [sp, #0x18]
47d248:	ldr      x22, [x22, #0x7a8]
47d24c:	ldrb     w8, [x22]
47d250:	cbz      w8, #0x47d27c
47d254:	mov      w0, #0x96
47d258:	bl       #0x2fd15c
47d25c:	tbz      w0, #0, #0x47d27c
47d260:	adrp     x8, #0x7aa000
47d264:	ldr      x8, [x8, #0x7b0]
47d268:	adrp     x2, #0xa8000
47d26c:	add      x2, x2, #0xf03   ; "GlPe_MeIfImpl::SetGeofenceData"
47d270:	mov      w1, #0x96
47d274:	ldr      x0, [x8]
47d278:	bl       #0x2fe5e4
47d27c:	cbnz     x20, #0x47d2d8
47d280:	ldrb     w8, [x22]
47d284:	cbz      w8, #0x47d2b0
47d288:	mov      w0, #0xe
47d28c:	bl       #0x2fd15c
47d290:	tbz      w0, #0, #0x47d2b0
47d294:	adrp     x8, #0x7aa000
47d298:	ldr      x8, [x8, #0x7b0]
47d29c:	adrp     x2, #0x9b000
47d2a0:	add      x2, x2, #0x7cd   ; "GlPe_MeIfImpl::SetGeofenceData : PVT dump"
47d2a4:	mov      w1, #0xe
47d2a8:	ldr      x0, [x8]
47d2ac:	bl       #0x2fe5e4
47d2b0:	mov      w9, #0x1d50
47d2b4:	mov      w8, #0xfffd
47d2b8:	add      x0, x19, x9
47d2bc:	add      x1, sp, #8
47d2c0:	mov      w2, wzr
47d2c4:	mov      x3, xzr
47d2c8:	mov      x4, xzr
47d2cc:	mov      x5, xzr
47d2d0:	strh     w8, [sp, #8]
47d2d4:	bl       #0x47e0a8
47d2d8:	ldr      x8, [x21, #0x28]
47d2dc:	ldr      x9, [sp, #0x18]
47d2e0:	cmp      x8, x9
47d2e4:	b.ne     #0x47d2fc
47d2e8:	ldp      x29, x30, [sp, #0x40]
47d2ec:	ldp      x20, x19, [sp, #0x30]
47d2f0:	ldp      x22, x21, [sp, #0x20]
47d2f4:	add      sp, sp, #0x50
47d2f8:	ret      
47d2fc:	bl       #0x75cd40
47d300:	str      x28, [sp, #-0x50]!
47d304:	stp      x24, x23, [sp, #0x10]
47d308:	stp      x22, x21, [sp, #0x20]
47d30c:	stp      x20, x19, [sp, #0x30]
47d310:	stp      x29, x30, [sp, #0x40]
47d314:	add      x29, sp, #0x40
47d318:	sub      sp, sp, #0x610
47d31c:	mrs      x24, tpidr_el0
47d320:	ldr      x8, [x24, #0x28]
47d324:	adrp     x23, #0x7aa000
47d328:	mov      x20, x1
47d32c:	mov      x19, x0
47d330:	stur     x8, [x29, #-0x48]
47d334:	ldr      x23, [x23, #0x7a8]
47d338:	ldrb     w8, [x23]
47d33c:	cbz      w8, #0x47d36c
47d340:	mov      w0, #0x96
47d344:	bl       #0x2fd15c
47d348:	tbz      w0, #0, #0x47d36c
47d34c:	adrp     x8, #0x7aa000
47d350:	ldr      x8, [x8, #0x7b0]
47d354:	adrp     x2, #0x6f000
47d358:	add      x2, x2, #0x179   ; "GlPe_MeIfImpl::SetOnChipConfigParameters (%s)"
47d35c:	mov      w1, #0x96
47d360:	ldr      x0, [x8]
47d364:	mov      x3, x20
47d368:	bl       #0x2fe5e4
47d36c:	mov      x0, x20
47d370:	bl       #0x75cce0
47d374:	mov      x21, x0
47d378:	cbz      w21, #0x47d460
47d37c:	and      x22, x21, #0xffffffff
47d380:	cmp      x22, #0x5f7
47d384:	b.lo     #0x47d3c0
47d388:	ldrb     w8, [x23]
47d38c:	cbz      w8, #0x47d460
47d390:	mov      w0, #0x4b
47d394:	bl       #0x2fd15c
47d398:	tbz      w0, #0, #0x47d460
47d39c:	adrp     x8, #0x7aa000
47d3a0:	ldr      x8, [x8, #0x7b0]
47d3a4:	adrp     x2, #0xa8000
47d3a8:	add      x2, x2, #0xf23   ; "SetOnChipConfigParameters, size too big(%u)"
47d3ac:	mov      w1, #0x4b
47d3b0:	ldr      x0, [x8]
47d3b4:	mov      w3, w21
47d3b8:	bl       #0x2fe5e4
47d3bc:	b        #0x47d460
47d3c0:	mov      x8, sp
47d3c4:	add      x23, x8, #8
47d3c8:	mov      w2, #0x600
47d3cc:	mov      x0, x23
47d3d0:	mov      w1, wzr
47d3d4:	bl       #0x75d050
47d3d8:	mov      w8, #0x17
47d3dc:	movk     w8, #0xa, lsl #16
47d3e0:	mov      x0, x19
47d3e4:	str      w8, [sp]
47d3e8:	bl       #0x47b808
47d3ec:	strh     w0, [sp, #4]
47d3f0:	mov      w3, #0x600
47d3f4:	mov      x0, x23
47d3f8:	mov      x1, x20
47d3fc:	mov      x2, x22
47d400:	strh     w21, [sp, #6]
47d404:	bl       #0x75d040
47d408:	ldrh     w8, [sp, #2]
47d40c:	and      w9, w21, #3
47d410:	mov      w10, #4
47d414:	sub      w20, w10, w9
47d418:	add      w8, w8, w21
47d41c:	add      x0, x23, x22, lsl #1
47d420:	mov      w1, wzr
47d424:	mov      x2, x20
47d428:	strh     w8, [sp, #2]
47d42c:	bl       #0x75d050
47d430:	ldrh     w8, [sp, #2]
47d434:	mov      x1, sp
47d438:	mov      x0, x19
47d43c:	add      w8, w8, w20
47d440:	and      w2, w8, #0xffff
47d444:	strh     w8, [sp, #2]
47d448:	bl       #0x47b820
47d44c:	ldrh     w8, [sp, #2]
47d450:	mov      x1, sp
47d454:	mov      x0, x19
47d458:	add      w2, w8, #2
47d45c:	bl       #0x47a610
47d460:	ldr      x8, [x24, #0x28]
47d464:	ldur     x9, [x29, #-0x48]
47d468:	cmp      x8, x9
47d46c:	b.ne     #0x47d48c
47d470:	add      sp, sp, #0x610
47d474:	ldp      x29, x30, [sp, #0x40]
47d478:	ldp      x20, x19, [sp, #0x30]
47d47c:	ldp      x22, x21, [sp, #0x20]
47d480:	ldp      x24, x23, [sp, #0x10]
47d484:	ldr      x28, [sp], #0x50
47d488:	ret      
47d48c:	bl       #0x75cd40
