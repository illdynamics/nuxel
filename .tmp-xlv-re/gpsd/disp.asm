47b050:	ldp	x20, x19, [sp, #0x20]
47b054:	ldp	x22, x21, [sp, #0x10]
47b058:	ldp	x24, x23, [sp], #0x40
47b05c:	b	#0x47fd10
47b060:	mov	x0, x21
47b064:	mov	x1, x19
47b068:	mov	w2, w20
47b06c:	ldp	x29, x30, [sp, #0x30]
47b070:	ldp	x20, x19, [sp, #0x20]
47b074:	ldp	x22, x21, [sp, #0x10]
47b078:	ldp	x24, x23, [sp], #0x40
47b07c:	b	#0x47e420
47b080:	mov	x0, x21
47b084:	mov	x1, x19
47b088:	mov	w2, w20
47b08c:	ldp	x29, x30, [sp, #0x30]
47b090:	ldp	x20, x19, [sp, #0x20]
47b094:	ldp	x22, x21, [sp, #0x10]
47b098:	ldp	x24, x23, [sp], #0x40
47b09c:	b	#0x47fc10
47b0a0:	mov	x0, x21
47b0a4:	mov	x1, x19
47b0a8:	mov	w2, w20
47b0ac:	ldp	x29, x30, [sp, #0x30]
47b0b0:	ldp	x20, x19, [sp, #0x20]
47b0b4:	ldp	x22, x21, [sp, #0x10]
47b0b8:	ldp	x24, x23, [sp], #0x40
47b0bc:	b	#0x47ec44
47b0c0:	mov	x0, x21
47b0c4:	mov	x1, x19
47b0c8:	mov	w2, w20
47b0cc:	ldp	x29, x30, [sp, #0x30]
47b0d0:	ldp	x20, x19, [sp, #0x20]
47b0d4:	ldp	x22, x21, [sp, #0x10]
47b0d8:	ldp	x24, x23, [sp], #0x40
47b0dc:	b	#0x47ee28
47b0e0:	mov	x0, x21
47b0e4:	mov	x1, x19
47b0e8:	mov	w2, w20
47b0ec:	ldp	x29, x30, [sp, #0x30]
47b0f0:	ldp	x20, x19, [sp, #0x20]
47b0f4:	ldp	x22, x21, [sp, #0x10]
47b0f8:	ldp	x24, x23, [sp], #0x40
47b0fc:	b	#0x47f6d0
47b100:	mov	x0, x21
47b104:	mov	x1, x19
47b108:	mov	w2, w20
47b10c:	ldp	x29, x30, [sp, #0x30]
47b110:	ldp	x20, x19, [sp, #0x20]
47b114:	ldp	x22, x21, [sp, #0x10]
47b118:	ldp	x24, x23, [sp], #0x40
47b11c:	b	#0x47ffe4
47b120:	mov	x0, x21
47b124:	mov	x1, x19
47b128:	mov	w2, w20
47b12c:	ldp	x29, x30, [sp, #0x30]
47b130:	ldp	x20, x19, [sp, #0x20]
47b134:	ldp	x22, x21, [sp, #0x10]
47b138:	ldp	x24, x23, [sp], #0x40
47b13c:	b	#0x47e934
47b140:	mov	x0, x21
47b144:	mov	x1, x19
47b148:	mov	w2, w20
47b14c:	ldp	x29, x30, [sp, #0x30]
47b150:	ldp	x20, x19, [sp, #0x20]
47b154:	ldp	x22, x21, [sp, #0x10]
47b158:	ldp	x24, x23, [sp], #0x40
47b15c:	b	#0x47f604
47b160:	mov	x0, x21
47b164:	mov	x1, x19
47b168:	mov	w2, w20
47b16c:	ldp	x29, x30, [sp, #0x30]
47b170:	ldp	x20, x19, [sp, #0x20]
47b174:	ldp	x22, x21, [sp, #0x10]
47b178:	ldp	x24, x23, [sp], #0x40
47b17c:	b	#0x47ead4
47b180:	str	x19, [sp, #-0x20]!
47b184:	stp	x29, x30, [sp, #0x10]
47b188:	add	x29, sp, #0x10
47b18c:	and	w19, w0, #0xffff
47b190:	subs	w8, w19, #8, lsl #12
47b194:	b.lt	#0x47b1cc
47b198:	mov	w9, #-0x8100
47b19c:	add	w9, w19, w9
47b1a0:	cmp	w9, #0xa1
47b1a4:	b.hi	#0x47b1f8
47b1a8:	adrp	x8, #0x154000
47b1ac:	add	x8, x8, #0xbf4
47b1b0:	adr	x10, #0x47b1c0
47b1b4:	ldrb	w11, [x8, x9]
47b1b8:	add	x10, x10, x11, lsl #2
47b1bc:	br	x10
47b1c0:	adrp	x0, #0x92000
47b1c4:	add	x0, x0, #0x561
47b1c8:	b	#0x47b480
47b1cc:	cmp	w19, #0x16
47b1d0:	b.hi	#0x47b334
47b1d4:	adrp	x8, #0x154000
47b1d8:	add	x8, x8, #0xbd8
47b1dc:	adr	x9, #0x47b1ec
47b1e0:	ldrb	w10, [x8, x19]
47b1e4:	add	x9, x9, x10, lsl #2
47b1e8:	br	x9
47b1ec:	adrp	x0, #0xbf000
47b1f0:	add	x0, x0, #0xda3
47b1f4:	b	#0x47b480
47b1f8:	cmp	w8, #4
47b1fc:	b.hi	#0x47b22c
47b200:	adrp	x9, #0x154000
47b204:	add	x9, x9, #0xbef
47b208:	adr	x10, #0x47b220
47b20c:	ldrb	w11, [x9, x8]
47b210:	add	x10, x10, x11, lsl #2
47b214:	adrp	x0, #0x6f000
47b218:	add	x0, x0, #0x152
47b21c:	br	x10
47b220:	adrp	x0, #0x97000
47b224:	add	x0, x0, #0x17
47b228:	b	#0x47b480
47b22c:	mov	w8, #0x81d0
47b230:	cmp	w19, w8
47b234:	b.ne	#0x47b334
47b238:	adrp	x0, #0xa4000
47b23c:	add	x0, x0, #0x7ea
47b240:	b	#0x47b480
47b244:	adrp	x0, #0xd5000
47b248:	add	x0, x0, #0x3eb
47b24c:	b	#0x47b480
47b250:	adrp	x0, #0x6a000
47b254:	add	x0, x0, #0x34d
47b258:	b	#0x47b480
47b25c:	adrp	x0, #0x97000
47b260:	add	x0, x0, #0x4e
47b264:	b	#0x47b480
47b268:	adrp	x0, #0xd1000
47b26c:	add	x0, x0, #0x1c2
47b270:	b	#0x47b480
47b274:	adrp	x0, #0xd1000
47b278:	add	x0, x0, #0x1aa
47b27c:	b	#0x47b480
47b280:	adrp	x0, #0xd5000
47b284:	add	x0, x0, #0x408
47b288:	b	#0x47b480
47b28c:	adrp	x0, #0x8e000
47b290:	add	x0, x0, #0x4c0
47b294:	b	#0x47b480
47b298:	adrp	x0, #0xbf000
47b29c:	add	x0, x0, #0xde4
47b2a0:	b	#0x47b480
47b2a4:	adrp	x0, #0xad000
47b2a8:	add	x0, x0, #0x2f4
47b2ac:	b	#0x47b480
47b2b0:	adrp	x0, #0x54000
47b2b4:	add	x0, x0, #0xcb2
47b2b8:	b	#0x47b480
47b2bc:	adrp	x0, #0xbb000
47b2c0:	add	x0, x0, #0x261
47b2c4:	b	#0x47b480
47b2c8:	adrp	x0, #0x73000
47b2cc:	add	x0, x0, #0x20a
47b2d0:	b	#0x47b480
47b2d4:	adrp	x0, #0x5d000
47b2d8:	add	x0, x0, #0x331
47b2dc:	b	#0x47b480
47b2e0:	adrp	x0, #0x73000
47b2e4:	add	x0, x0, #0x222
47b2e8:	b	#0x47b480
47b2ec:	adrp	x0, #0x6a000
47b2f0:	add	x0, x0, #0x36c
47b2f4:	b	#0x47b480
47b2f8:	adrp	x0, #0xa8000
47b2fc:	add	x0, x0, #0xe16
47b300:	b	#0x47b480
47b304:	adrp	x0, #0xdf000
47b308:	add	x0, x0, #0x527
47b30c:	b	#0x47b480
47b310:	adrp	x0, #0x73000
47b314:	add	x0, x0, #0x236
47b318:	b	#0x47b480
47b31c:	adrp	x0, #0x9b000
47b320:	add	x0, x0, #0x708
47b324:	b	#0x47b480
47b328:	adrp	x0, #0xad000
47b32c:	add	x0, x0, #0x2e7
47b330:	b	#0x47b480
47b334:	adrp	x8, #0x7aa000
47b338:	ldr	x8, [x8, #0x7a8]
47b33c:	ldrb	w8, [x8]
47b340:	cbz	w8, #0x47b370
47b344:	mov	w0, #0x4f
47b348:	bl	#0x2fd15c
47b34c:	tbz	w0, #0, #0x47b370
47b350:	adrp	x8, #0x7aa000
47b354:	ldr	x8, [x8, #0x7b0]
47b358:	adrp	x2, #0xad000
47b35c:	add	x2, x2, #0x30c
47b360:	mov	w1, #0x4f
47b364:	ldr	x0, [x8]
47b368:	mov	w3, w19
47b36c:	bl	#0x2fe5e4
47b370:	adrp	x0, #0xa4000
47b374:	add	x0, x0, #0x7f8
47b378:	b	#0x47b480
47b37c:	adrp	x0, #0xbf000
47b380:	add	x0, x0, #0xdb0
47b384:	b	#0x47b480
47b388:	adrp	x0, #0x97000
47b38c:	add	x0, x0, #0x2f
47b390:	b	#0x47b480
47b394:	adrp	x0, #0xbf000
47b398:	add	x0, x0, #0xdbe
47b39c:	b	#0x47b480
47b3a0:	adrp	x0, #0x6f000
47b3a4:	add	x0, x0, #0x163
47b3a8:	b	#0x47b480
47b3ac:	adrp	x0, #0x85000
47b3b0:	add	x0, x0, #0x47d
47b3b4:	b	#0x47b480
47b3b8:	adrp	x0, #0x9b000
47b3bc:	add	x0, x0, #0x6f4
47b3c0:	b	#0x47b480
47b3c4:	adrp	x0, #0x8e000
47b3c8:	add	x0, x0, #0x49d
47b3cc:	b	#0x47b480
47b3d0:	adrp	x0, #0xcc000
47b3d4:	add	x0, x0, #0xd6c
47b3d8:	b	#0x47b480
47b3dc:	adrp	x0, #0x97000
47b3e0:	add	x0, x0, #0x3e
47b3e4:	b	#0x47b480
47b3e8:	adrp	x0, #0x92000
47b3ec:	add	x0, x0, #0x530
47b3f0:	b	#0x47b480
47b3f4:	adrp	x0, #0x81000
47b3f8:	add	x0, x0, #0x4d
47b3fc:	b	#0x47b480
47b400:	adrp	x0, #0x66000
47b404:	add	x0, x0, #0x2d2
47b408:	b	#0x47b480
47b40c:	adrp	x0, #0x8e000
47b410:	add	x0, x0, #0x4b1
47b414:	b	#0x47b480
47b418:	adrp	x0, #0xd5000
47b41c:	add	x0, x0, #0x3d5
47b420:	b	#0x47b480
47b424:	adrp	x0, #0xbf000
47b428:	add	x0, x0, #0xdcf
47b42c:	b	#0x47b480
47b430:	adrp	x0, #0xd1000
47b434:	add	x0, x0, #0x182
47b438:	b	#0x47b480
47b43c:	adrp	x0, #0x89000
47b440:	add	x0, x0, #0x5fa
47b444:	b	#0x47b480
47b448:	adrp	x0, #0xc4000
47b44c:	add	x0, x0, #0x203
47b450:	b	#0x47b480
47b454:	adrp	x0, #0x92000
47b458:	add	x0, x0, #0x545
47b45c:	b	#0x47b480
