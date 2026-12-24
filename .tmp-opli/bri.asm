4883d0:	ldr      x8, [x19, #0x98]
4883d4:	add      x0, x19, #0x2b8
4883d8:	ldrb     w8, [x8, #0x346]
4883dc:	cbz      w8, #0x48866c
4883e0:	mov      w2, #7
4883e4:	b        #0x488670
4883e8:	adrp     x0, #0x7ab000
4883ec:	ldr      x0, [x0, #0x10]
4883f0:	b        #0x488684
4883f4:	adrp     x8, #0x7aa000
4883f8:	ldr      x8, [x8, #0x7a8]
4883fc:	ldrb     w8, [x8]
488400:	cbz      w8, #0x48842c
488404:	mov      w0, #0x4f
488408:	bl       #0x2fd15c
48840c:	tbz      w0, #0, #0x48842c
488410:	adrp     x8, #0x7aa000
488414:	ldr      x8, [x8, #0x7b0]
488418:	adrp     x2, #0xb1000
48841c:	add      x2, x2, #0xce2   ; "GlMeSrdAsicinit::Mcu_SendAutobaudBypassSequnce()"
488420:	mov      w1, #0x4f
488424:	ldr      x0, [x8]
488428:	bl       #0x2fe5e4
48842c:	adrp     x8, #0x155000
488430:	add      x8, x8, #0x689   ; "b'\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\xb0'"
488434:	ldp      q0, q1, [x8]
488438:	ldp      q2, q3, [x8, #0x20]
48843c:	ldur     q4, [x8, #0x49]
488440:	ldr      q5, [x8, #0x40]
488444:	adrp     x8, #0x155000
488448:	add      x8, x8, #0x6e2   ; "b'\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\x80\xb0'"
48844c:	stp      q0, q1, [x29, #-0x90]
488450:	ldp      q0, q1, [x8]
488454:	stur     q4, [x29, #-0x47]
488458:	stp      q3, q5, [x29, #-0x60]
48845c:	ldp      q3, q4, [x8, #0x40]
488460:	stur     q2, [x29, #-0x70]
488464:	stp      q0, q1, [sp]
488468:	ldp      q0, q2, [x8, #0x20]
48846c:	stp      q3, q4, [sp, #0x40]
488470:	ldp      q4, q3, [x8, #0x70]
488474:	stp      q0, q2, [sp, #0x20]
488478:	ldr      q2, [x8, #0x60]
48847c:	mov      w8, #0x9705
488480:	movk     w8, #0x1b0, lsl #16
488484:	stp      q4, q3, [sp, #0x70]
488488:	str      w8, [sp, #0x90]
48848c:	str      q2, [sp, #0x60]
488490:	ldr      x8, [x19, #0x98]
488494:	ldr      w8, [x8, #0x3b4]
488498:	cmp      w8, #2
48849c:	b.ne     #0x4884ac
4884a0:	sub      x1, x29, #0x90
4884a4:	mov      w2, #0x59
4884a8:	b        #0x4884b4
4884ac:	mov      x1, sp
4884b0:	mov      w2, #0x94
4884b4:	mov      x0, x19
4884b8:	bl       #0x48e330
4884bc:	add      x0, x19, #0x2b8
4884c0:	mov      w2, #6
4884c4:	mov      w4, #0x21
4884c8:	mov      x1, x19
4884cc:	mov      w3, wzr
4884d0:	bl       #0x3e1844
4884d4:	ldr      x0, [x19, #0x98]
4884d8:	ldr      w8, [x0, #8]
4884dc:	sub      w9, w8, #1
4884e0:	cmp      w9, #3
4884e4:	b.lo     #0x488514
4884e8:	adrp     x8, #0x7aa000
4884ec:	ldr      x8, [x8, #0x7b0]
4884f0:	adrp     x1, #0xb6000
4884f4:	adrp     x3, #0xbb000
4884f8:	add      x1, x1, #0x7b4   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
4884fc:	ldr      x0, [x8]
488500:	add      x3, x3, #0x374   ; "ERROR :Asic Type Not Supported: Check your RfType"
488504:	mov      w2, #0x213
488508:	bl       #0x2fe71c
48850c:	ldr      x0, [x19, #0x98]
488510:	ldr      w8, [x0, #8]
488514:	and      w8, w8, #0xfffffffe
488518:	cmp      w8, #2
48851c:	b.ne     #0x488528
488520:	strb     wzr, [x19, #0x2a2]
488524:	b        #0x488550
488528:	adrp     x8, #0x7aa000
48852c:	ldr      x8, [x8, #0x7b0]
488530:	adrp     x1, #0xb6000
488534:	adrp     x3, #0xbb000
488538:	add      x1, x1, #0x7b4   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
48853c:	ldr      x0, [x8]
488540:	add      x3, x3, #0x374   ; "ERROR :Asic Type Not Supported: Check your RfType"
488544:	mov      w2, #0x225
488548:	bl       #0x2fe71c
48854c:	ldr      x0, [x19, #0x98]
488550:	add      x1, x19, #0x2e0
488554:	add      x2, x19, #0x2e1
488558:	bl       #0x4a8958
48855c:	and      w8, w0, #1
488560:	strb     w8, [x19, #0x2e2]
488564:	tbz      w0, #0, #0x488580
488568:	ldr      x0, [x19, #0x90]
48856c:	ldrb     w2, [x19, #0x2e1]
488570:	ldrb     w1, [x19, #0x2e0]
488574:	ldr      x8, [x0]
488578:	ldr      x8, [x8, #0x10]
48857c:	blr      x8
488580:	mov      w8, #1
488584:	strb     w8, [x19, #0x2fe]
488588:	adrp     x8, #0x7aa000
48858c:	ldr      x8, [x8, #0x7a8]
488590:	ldrb     w8, [x8]
488594:	cbz      w8, #0x4885c0
488598:	mov      w0, #0x4f
48859c:	bl       #0x2fd15c
4885a0:	tbz      w0, #0, #0x4885c0
4885a4:	adrp     x8, #0x7aa000
4885a8:	ldr      x8, [x8, #0x7b0]
4885ac:	adrp     x2, #0x78000
4885b0:	add      x2, x2, #0x243   ; "GlMeSrdAsicinit::Bri_SendAutobaud()"
4885b4:	mov      w1, #0x4f
4885b8:	ldr      x0, [x8]
4885bc:	bl       #0x2fe5e4
4885c0:	mov      x8, #-0x7f7f7f7f7f7f7f80
4885c4:	mov      x1, sp
4885c8:	mov      w2, #0x10
4885cc:	mov      x0, x19
4885d4:	bl       #0x48e330
4885d8:	ldr      x0, [x19, #0x98]
4885dc:	bl       #0x4a8948
4885e0:	tbnz     w0, #0, #0x4885f0
4885e4:	ldr      x0, [x19, #0x98]
4885e8:	bl       #0x4a8938
4885ec:	tbz      w0, #0, #0x488650
4885f0:	ldr      x0, [x19, #0x98]
4885f4:	bl       #0x4a8948
4885f8:	tbz      w0, #0, #0x488608
4885fc:	ldr      x0, [x19, #0x98]
