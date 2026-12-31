488100:	mov      x0, xzr
488104:	strb     wzr, [x19, #0x2e9]
488108:	strh     wzr, [x19, #0x2e4]
48810c:	strb     wzr, [x8, #0x349]
488110:	b        #0x488180
488114:	adrp     x0, #0x7ab000
488118:	ldr      x0, [x0, #0x10]
48811c:	b        #0x488180
488120:	ldr      x0, [x19, #0x98]
488124:	strb     wzr, [x19, #0x2e8]
488128:	b        #0x488138
48812c:	ldr      x0, [x19, #0x98]
488130:	mov      w8, #1
488134:	strb     w8, [x19, #0x2e8]
488138:	ldr      x8, [x0]
48813c:	ldr      x8, [x8, #0x60]
488140:	blr      x8
488144:	tbz      w0, #0, #0x488164
488148:	mov      w8, #0x3e8
48814c:	str      w8, [x19, #0x300]
488150:	adrp     x1, #0x7ab000
488154:	ldr      x1, [x1, #0x6c8]
488158:	adrp     x2, #0xbb000
48815c:	add      x2, x2, #0x34c   ; "&GlMeSrdAsicinit::meif_wait4passthrough"
488160:	b        #0x488174
488164:	adrp     x1, #0x7ab000
488168:	ldr      x1, [x1, #0x6d0]
48816c:	adrp     x2, #0x54000
488170:	add      x2, x2, #0xe37   ; "&GlMeSrdAsicinit::bri_startup_asic"
488174:	mov      x0, x19
488178:	bl       #0x3d4ebc
48817c:	mov      x0, xzr
488180:	ldp      x29, x30, [sp, #0x10]
488184:	ldp      x20, x19, [sp], #0x20
488188:	ret      
48818c:	stp      x20, x19, [sp, #-0x20]!
488190:	stp      x29, x30, [sp, #0x10]
488194:	add      x29, sp, #0x10
488198:	mov      x20, x1
48819c:	adrp     x1, #0x92000
4881a0:	mov      x19, x0
4881a4:	add      x0, x0, #8
4881a8:	add      x1, x1, #0x76d   ; "meif_wait4passthrough"
4881ac:	mov      x2, x20
4881b0:	bl       #0x39bedc
4881b4:	ldrb     w8, [x20]
4881b8:	adrp     x0, #0x7ab000
4881bc:	ldr      x0, [x0, #0x10]
4881c0:	sub      w8, w8, #2
4881c4:	cmp      w8, #0x20
4881c8:	b.hi     #0x488338
4881cc:	adrp     x9, #0x154000
4881d0:	add      x9, x9, #0xd7e
4881d4:	adr      x10, #0x4881e4
4881d8:	ldrb     w11, [x9, x8]
4881dc:	add      x10, x10, x11, lsl #2
4881e0:	br       x10
4881e4:	ldr      x0, [x19, #0x88]
4881e8:	ldr      x8, [x0]
4881ec:	ldr      x8, [x8, #0x38]
4881f0:	blr      x8
4881f4:	add      x0, x19, #0x2b8
4881f8:	mov      w2, #5
4881fc:	mov      w4, #0x1f4
488200:	mov      x1, x19
488204:	mov      w3, wzr
488208:	bl       #0x3e1844
48820c:	b        #0x488334
488210:	add      x0, x19, #0x2b8
488214:	bl       #0x3e1974
488218:	b        #0x488334
48821c:	ldrb     w8, [x19, #0x2fb]
488220:	add      w8, w8, #1
488224:	and      w9, w8, #0xff
488228:	cmp      w9, #4
48822c:	strb     w8, [x19, #0x2fb]
488230:	b.lo     #0x4882e0
488234:	ldr      x0, [x19, #0x88]
488238:	ldr      x8, [x0]
48823c:	ldr      x8, [x8, #0x10]
488240:	blr      x8
488244:	adrp     x1, #0x7ab000
488248:	ldr      x1, [x1, #0x6b8]
48824c:	adrp     x2, #0xc4000
488250:	add      x2, x2, #0x28f   ; "&GlMeSrdAsicinit::off"
488254:	b        #0x48829c
488258:	ldrb     w8, [x20, #1]
48825c:	cmp      w8, #0x17
488260:	b.ne     #0x488334
488264:	ldr      x8, [x19, #0x98]
488268:	ldr      w9, [x8, #8]
48826c:	cmp      w9, #3
488270:	b.ne     #0x488344
488274:	ldrb     w8, [x8, #0x22b]
488278:	cbz      w8, #0x488344
48827c:	ldr      x0, [x19, #0x88]
488280:	ldr      x8, [x0]
488284:	ldr      x8, [x8, #0x40]
488288:	blr      x8
48828c:	adrp     x1, #0x7ab000
488290:	ldr      x1, [x1, #0x6d0]
488294:	adrp     x2, #0x54000
488298:	add      x2, x2, #0xe37   ; "&GlMeSrdAsicinit::bri_startup_asic"
48829c:	mov      x0, x19
4882a0:	bl       #0x3d4ebc
4882a4:	b        #0x48835c
4882a8:	adrp     x1, #0x7ab000
4882ac:	ldr      x1, [x1, #0x6b8]
4882b0:	adrp     x2, #0xc4000
4882b4:	add      x2, x2, #0x28f   ; "&GlMeSrdAsicinit::off"
4882b8:	b        #0x48832c
4882bc:	ldr      x0, [x19, #0x88]
4882c0:	ldr      x8, [x0]
4882c4:	ldr      x8, [x8, #0x40]
4882c8:	blr      x8
4882cc:	adrp     x1, #0x7ab000
4882d0:	ldr      x1, [x1, #0x6d0]
4882d4:	adrp     x2, #0x54000
4882d8:	add      x2, x2, #0xe37   ; "&GlMeSrdAsicinit::bri_startup_asic"
4882dc:	b        #0x48832c
4882e0:	adrp     x8, #0x7aa000
4882e4:	ldr      x8, [x8, #0x7a8]
4882e8:	ldrb     w8, [x8]
4882ec:	cbz      w8, #0x48831c
4882f0:	mov      w0, #0xe
4882f4:	bl       #0x2fd15c
4882f8:	tbz      w0, #0, #0x48831c
4882fc:	adrp     x8, #0x7aa000
488300:	ldr      x8, [x8, #0x7b0]
488304:	ldrb     w3, [x19, #0x2fb]
488308:	adrp     x2, #0x5d000
48830c:	add      x2, x2, #0x425   ; "GlMeSrdAsicinit::meif_wait4passthrough init retry count = %d"
488310:	ldr      x0, [x8]
488314:	mov      w1, #0xe
488318:	bl       #0x2fe5e4
48831c:	adrp     x1, #0x7ab000
488320:	ldr      x1, [x1, #0x6c8]
488324:	adrp     x2, #0xbb000
488328:	add      x2, x2, #0x34c   ; "&GlMeSrdAsicinit::meif_wait4passthrough"
48832c:	mov      x0, x19
488330:	bl       #0x3d4ebc
488334:	mov      x0, xzr
488338:	ldp      x29, x30, [sp, #0x10]
48833c:	ldp      x20, x19, [sp], #0x20
488340:	ret      
488344:	add      x0, x19, #0x2b8
488348:	mov      w2, #0x22
48834c:	mov      w4, #0xc8
488350:	mov      x1, x19
488354:	mov      w3, wzr
488358:	bl       #0x3e1844
48835c:	mov      x0, xzr
488360:	strb     wzr, [x19, #0x2fb]
488364:	b        #0x488338
488368:	sub      sp, sp, #0x140
48836c:	stp      x28, x21, [sp, #0x110]
488370:	stp      x20, x19, [sp, #0x120]
488374:	stp      x29, x30, [sp, #0x130]
488378:	add      x29, sp, #0x130
48837c:	mrs      x21, tpidr_el0
488380:	ldr      x8, [x21, #0x28]
488384:	mov      x20, x1
488388:	adrp     x1, #0xd1000
48838c:	mov      x19, x0
488390:	add      x0, x0, #8
488394:	add      x1, x1, #0x254   ; "bri_startup_asic"
488398:	mov      x2, x20
48839c:	stur     x8, [x29, #-0x28]
4883a0:	bl       #0x39bedc
4883a4:	ldrb     w8, [x20]
4883a8:	sub      w8, w8, #2
4883ac:	cmp      w8, #0xa
4883b0:	b.hi     #0x4883e8
4883b4:	adrp     x9, #0x154000
4883b8:	add      x9, x9, #0xd9f
4883bc:	adr      x10, #0x4883d0
4883c0:	ldrb     w11, [x9, x8]
4883c4:	add      x10, x10, x11, lsl #2
4883c8:	mov      x0, xzr
4883cc:	br       x10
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
48841c:	add      x2, x2, #0xce2   ; "GlMeSrdAsicinit::Mcu_SendAutobaudBypassSequnce()
"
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
4884f8:	add      x1, x1, #0x7b4   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsun"
4884fc:	ldr      x0, [x8]
488500:	add      x3, x3, #0x374   ; "ERROR :Asic Type Not Supported: Check your RfType
"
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
488538:	add      x1, x1, #0x7b4   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsun"
48853c:	ldr      x0, [x8]
488540:	add      x3, x3, #0x374   ; "ERROR :Asic Type Not Supported: Check your RfType
"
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
4885b0:	add      x2, x2, #0x243   ; "GlMeSrdAsicinit::Bri_SendAutobaud()
"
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
