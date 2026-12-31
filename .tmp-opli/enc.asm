4862c0:	cmp      w8, #0x68
4862c4:	b.ne     #0x4862dc
4862c8:	ldrh     w2, [x20, #0xc]
4862cc:	mov      x0, x20
4862d0:	mov      x1, x21
4862d4:	mov      w3, w22
4862d8:	bl       #0x486584
4862dc:	mov      w8, wzr
4862e0:	str      wzr, [x20, #8]
4862e4:	strh     wzr, [x20, #0xc]
4862e8:	b        #0x486358
4862ec:	strh     wzr, [x20, #0xc]
4862f0:	mov      w8, #2
4862f4:	str      w8, [x20, #8]
4862f8:	b        #0x486358
4862fc:	ldrh     w9, [x20, #0xc]
486300:	cmp      x9, #0xbff
486304:	b.hi     #0x48634c
486308:	add      w10, w9, #1
48630c:	add      x9, x20, x9
486310:	strh     w10, [x20, #0xc]
486314:	strb     w8, [x9, #0x20]
486318:	b        #0x486354
48631c:	mov      w8, wzr
486320:	b        #0x486358
486324:	mov      w8, #3
486328:	b        #0x486358
48632c:	ldrh     w8, [x20, #0xc]
486330:	cmp      x8, #0xbff
486334:	b.hi     #0x486230
486338:	add      w9, w8, #1
48633c:	add      x8, x20, x8
486340:	strh     w9, [x20, #0xc]
486344:	strb     w25, [x8, #0x20]
486348:	b        #0x4862f0
48634c:	add      w8, w9, #1
486350:	strh     w8, [x20, #0xc]
486354:	mov      w8, #2
486358:	subs     x23, x23, #1
48635c:	add      x19, x19, #1
486360:	b.ne     #0x48623c
486364:	ldp      x29, x30, [sp, #0x40]
486368:	ldp      x20, x19, [sp, #0x30]
48636c:	ldp      x22, x21, [sp, #0x20]
486370:	ldp      x24, x23, [sp, #0x10]
486374:	ldr      x25, [sp], #0x50
486378:	ret      
48637c:	stp      x28, x27, [sp, #-0x60]!
486380:	stp      x26, x25, [sp, #0x10]
486384:	stp      x24, x23, [sp, #0x20]
486388:	stp      x22, x21, [sp, #0x30]
48638c:	stp      x20, x19, [sp, #0x40]
486390:	stp      x29, x30, [sp, #0x50]
486394:	add      x29, sp, #0x50
486398:	sub      sp, sp, #1, lsl #12
48639c:	sub      sp, sp, #0x30
4863a0:	mrs      x22, tpidr_el0
4863a4:	ldr      x8, [x22, #0x28]
4863a8:	mov      x20, x0
4863ac:	mov      w19, w2
4863b0:	mov      x21, x1
4863b4:	stur     x8, [x29, #-0x60]
4863b8:	ldr      x0, [x0, #0x18]
4863bc:	ldr      x8, [x0]
4863c0:	ldr      x8, [x8, #0x60]
4863c4:	blr      x8
4863c8:	tbz      w0, #0, #0x486548
4863cc:	add      x0, sp, #8
4863d0:	mov      w2, #0x1018
4863d4:	mov      w1, wzr
4863d8:	str      x22, [sp]
4863dc:	add      x27, sp, #8
4863e0:	bl       #0x75d050
4863e4:	tst      w19, #0xffff
4863e8:	b.eq     #0x48653c
4863ec:	add      x22, x27, #8
4863f0:	add      x23, x27, #4
4863f4:	mov      w28, #0x800
4863f8:	mov      w26, #0x8002
4863fc:	and      w8, w19, #0xffff
486400:	cmp      w8, #0x800
486404:	mov      w2, #0x1014
486408:	mov      x0, x23
48640c:	mov      w1, wzr
486410:	csel     w25, w8, w28, lo
486414:	bl       #0x75d050
486418:	add      w8, w25, #8
48641c:	mov      w3, #0x1010
486420:	mov      x0, x22
486424:	mov      x1, x21
486428:	mov      x2, x25
48642c:	strh     w26, [sp, #8]
486430:	strh     w25, [sp, #0xe]
486434:	strh     w8, [sp, #0xa]
486438:	bl       #0x75d040
48643c:	ldrh     w8, [sp, #0xa]
486440:	tbz      w8, #0, #0x48644c
486444:	add      w8, w8, #1
486448:	strh     w8, [sp, #0xa]
48644c:	ldrh     w9, [x20, #0xc20]
486450:	and      w24, w8, #0xffff
486454:	add      w10, w9, #1
486458:	bfxil    w9, w10, #0, #8
48645c:	strh     w9, [x20, #0xc20]
486460:	strh     w9, [sp, #0xc]
486464:	tbz      w8, #0, #0x486484
486468:	adrp     x8, #0x7aa000
48646c:	ldr      x8, [x8, #0x7b0]
486470:	adrp     x1, #0x92000
486474:	mov      w2, #0x127
486478:	add      x1, x1, #0x6a8   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
48647c:	ldr      x0, [x8]
486480:	bl       #0x2fd008
486484:	add      x21, x21, x25
486488:	sub      w19, w19, w25
48648c:	cbz      w24, #0x4864b0
486490:	sub      w8, w24, #1
486494:	add      x9, x8, #1
486498:	cmp      x9, #0xf
48649c:	b.hi     #0x4864bc
