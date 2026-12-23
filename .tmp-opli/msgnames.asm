47b100:	mov      x0, x21
47b104:	mov      x1, x19
47b108:	mov      w2, w20
47b10c:	ldp      x29, x30, [sp, #0x30]
47b110:	ldp      x20, x19, [sp, #0x20]
47b114:	ldp      x22, x21, [sp, #0x10]
47b118:	ldp      x24, x23, [sp], #0x40
47b11c:	b        #0x47ffe4
47b120:	mov      x0, x21
47b124:	mov      x1, x19
47b128:	mov      w2, w20
47b12c:	ldp      x29, x30, [sp, #0x30]
47b130:	ldp      x20, x19, [sp, #0x20]
47b134:	ldp      x22, x21, [sp, #0x10]
47b138:	ldp      x24, x23, [sp], #0x40
47b13c:	b        #0x47e934
47b140:	mov      x0, x21
47b144:	mov      x1, x19
47b148:	mov      w2, w20
47b14c:	ldp      x29, x30, [sp, #0x30]
47b150:	ldp      x20, x19, [sp, #0x20]
47b154:	ldp      x22, x21, [sp, #0x10]
47b158:	ldp      x24, x23, [sp], #0x40
47b15c:	b        #0x47f604
47b160:	mov      x0, x21
47b164:	mov      x1, x19
47b168:	mov      w2, w20
47b16c:	ldp      x29, x30, [sp, #0x30]
47b170:	ldp      x20, x19, [sp, #0x20]
47b174:	ldp      x22, x21, [sp, #0x10]
47b178:	ldp      x24, x23, [sp], #0x40
47b17c:	b        #0x47ead4
47b180:	str      x19, [sp, #-0x20]!
47b184:	stp      x29, x30, [sp, #0x10]
47b188:	add      x29, sp, #0x10
47b18c:	and      w19, w0, #0xffff
47b190:	subs     w8, w19, #8, lsl #12
47b194:	b.lt     #0x47b1cc
47b198:	mov      w9, #-0x8100
47b19c:	add      w9, w19, w9
47b1a0:	cmp      w9, #0xa1
47b1a4:	b.hi     #0x47b1f8
47b1a8:	adrp     x8, #0x154000
47b1ac:	add      x8, x8, #0xbf4
47b1b0:	adr      x10, #0x47b1c0
47b1b4:	ldrb     w11, [x8, x9]
47b1b8:	add      x10, x10, x11, lsl #2
47b1bc:	br       x10
47b1c0:	adrp     x0, #0x92000
47b1c4:	add      x0, x0, #0x561   ; "MEIF_PROPRIETARY_GLPP2"
47b1c8:	b        #0x47b480
47b1cc:	cmp      w19, #0x16
47b1d0:	b.hi     #0x47b334
47b1d4:	adrp     x8, #0x154000
47b1d8:	add      x8, x8, #0xbd8
47b1dc:	adr      x9, #0x47b1ec
47b1e0:	ldrb     w10, [x8, x19]
47b1e4:	add      x9, x9, x10, lsl #2
47b1e8:	br       x9
47b1ec:	adrp     x0, #0xbf000
47b1f0:	add      x0, x0, #0xda3   ; "MEIF_ACK_MSG"
47b1f4:	b        #0x47b480
47b1f8:	cmp      w8, #4
47b1fc:	b.hi     #0x47b22c
47b200:	adrp     x9, #0x154000
47b204:	add      x9, x9, #0xbef   ; "b'\x98E'"
47b208:	adr      x10, #0x47b220
47b20c:	ldrb     w11, [x9, x8]
47b210:	add      x10, x10, x11, lsl #2
47b214:	adrp     x0, #0x6f000
47b218:	add      x0, x0, #0x152   ; "MEIF_LOGGING_MSG"
47b21c:	br       x10
47b220:	adrp     x0, #0x97000
47b224:	add      x0, x0, #0x17   ; "MEIF_PASS_THRU_MODE_MSG"
47b228:	b        #0x47b480
47b22c:	mov      w8, #0x81d0
47b230:	cmp      w19, w8
47b234:	b.ne     #0x47b334
47b238:	adrp     x0, #0xa4000
47b23c:	add      x0, x0, #0x7ea   ; "PEX_NVRAM_MSG"
47b240:	b        #0x47b480
47b244:	adrp     x0, #0xd5000
47b248:	add      x0, x0, #0x3eb   ; "MEIF_PROPRIETARY_COMPACTMEAS"
47b24c:	b        #0x47b480
47b250:	adrp     x0, #0x6a000
47b254:	add      x0, x0, #0x34d   ; "MEIF_PROPRIETARY_TIME_TRANSFER"
47b258:	b        #0x47b480
47b25c:	adrp     x0, #0x97000
47b260:	add      x0, x0, #0x4e   ; "MEIF_PROPRIETARY_GPS_TIME_REPORT_MSG"
47b264:	b        #0x47b480
47b268:	adrp     x0, #0xd1000
47b26c:	add      x0, x0, #0x1c2   ; "PEX_MICRO_NAV_AIDING_MSG"
47b270:	b        #0x47b480
47b274:	adrp     x0, #0xd1000
47b278:	add      x0, x0, #0x1aa   ; "PEX_UTC_TIME_AIDING_MSG"
47b27c:	b        #0x47b480
47b280:	adrp     x0, #0xd5000
47b284:	add      x0, x0, #0x408   ; "PEX_MICRO_NAV_LTO_MSG"
47b288:	b        #0x47b480
47b28c:	adrp     x0, #0x8e000
47b290:	add      x0, x0, #0x4c0   ; "PEX_MICRO_NAV_CONFIG_MSG"
47b294:	b        #0x47b480
47b298:	adrp     x0, #0xbf000
47b29c:	add      x0, x0, #0xde4   ; "MEIF_PROPRIETARY_HOST_ME_HB"
47b2a0:	b        #0x47b480
47b2a4:	adrp     x0, #0xad000
47b2a8:	add      x0, x0, #0x2f4   ; "PEX_TIME_INJECT_UTC_MSG"
47b2ac:	b        #0x47b480
47b2b0:	adrp     x0, #0x54000
47b2b4:	add      x0, x0, #0xcb2   ; "PEX_TIME_INJECT_GPS_TIME_MSG"
47b2b8:	b        #0x47b480
47b2bc:	adrp     x0, #0xbb000
47b2c0:	add      x0, x0, #0x261   ; "PEX_SENSOR_INJECT_STEP_COUNT_MSG"
47b2c4:	b        #0x47b480
47b2c8:	adrp     x0, #0x73000
47b2cc:	add      x0, x0, #0x20a   ; "PEX_SPEEDY_ONLY_REQ_MSG"
47b2d0:	b        #0x47b480
47b2d4:	adrp     x0, #0x5d000
47b2d8:	add      x0, x0, #0x331   ; "PEX_WEARABLE_LTO_MSG"
47b2dc:	b        #0x47b480
47b2e0:	adrp     x0, #0x73000
47b2e4:	add      x0, x0, #0x222   ; "PEX_INITIAL_POS_MSG"
47b2e8:	b        #0x47b480
47b2ec:	adrp     x0, #0x6a000
47b2f0:	add      x0, x0, #0x36c   ; "PEX_HOST_MICRO_NAV_FIX_STATUS"
47b2f4:	b        #0x47b480
47b2f8:	adrp     x0, #0xa8000
47b2fc:	add      x0, x0, #0xe16   ; "PEX_SENSOR_INJECT_RAW_MSG"
47b300:	b        #0x47b480
47b304:	adrp     x0, #0xdf000
47b308:	add      x0, x0, #0x527   ; "PEX_TIME_REPORT_MSG"
47b30c:	b        #0x47b480
47b310:	adrp     x0, #0x73000
47b314:	add      x0, x0, #0x236   ; "PEX_STATUS_REPORT_MSG"
47b318:	b        #0x47b480
47b31c:	adrp     x0, #0x9b000
47b320:	add      x0, x0, #0x708   ; "MEIF_DEBUG_CONFIG_MSG"
47b324:	b        #0x47b480
47b328:	adrp     x0, #0xad000
47b32c:	add      x0, x0, #0x2e7   ; "MEIF_DAC_MSG"
47b330:	b        #0x47b480
47b334:	adrp     x8, #0x7aa000
47b338:	ldr      x8, [x8, #0x7a8]
47b33c:	ldrb     w8, [x8]
47b340:	cbz      w8, #0x47b370
47b344:	mov      w0, #0x4f
47b348:	bl       #0x2fd15c
47b34c:	tbz      w0, #0, #0x47b370
47b350:	adrp     x8, #0x7aa000
47b354:	ldr      x8, [x8, #0x7b0]
47b358:	adrp     x2, #0xad000
47b35c:	add      x2, x2, #0x30c   ; "Unknown MeIf MsgId %hu"
47b360:	mov      w1, #0x4f
47b364:	ldr      x0, [x8]
47b368:	mov      w3, w19
47b36c:	bl       #0x2fe5e4
47b370:	adrp     x0, #0xa4000
47b374:	add      x0, x0, #0x7f8   ; "MEIF_UNKNOWN_MSG"
47b378:	b        #0x47b480
47b37c:	adrp     x0, #0xbf000
47b380:	add      x0, x0, #0xdb0   ; "MEIF_NACK_MSG"
47b384:	b        #0x47b480
47b388:	adrp     x0, #0x97000
47b38c:	add      x0, x0, #0x2f   ; "MEIF_ERROR_MSG"
47b390:	b        #0x47b480
47b394:	adrp     x0, #0xbf000
47b398:	add      x0, x0, #0xdbe   ; "MEIF_CONTROL_MSG"
47b39c:	b        #0x47b480
47b3a0:	adrp     x0, #0x6f000
47b3a4:	add      x0, x0, #0x163   ; "MEIF_STATE_REPORT_MSG"
47b3a8:	b        #0x47b480
47b3ac:	adrp     x0, #0x85000
47b3b0:	add      x0, x0, #0x47d   ; "MEIF_EVENT_REPORT_MSG"
47b3b4:	b        #0x47b480
47b3b8:	adrp     x0, #0x9b000
47b3bc:	add      x0, x0, #0x6f4   ; "MEIF_CONFIG_SET_MSG"
47b3c0:	b        #0x47b480
47b3c4:	adrp     x0, #0x8e000
47b3c8:	add      x0, x0, #0x49d   ; "MEIF_CONFIG_GET_MSG"
47b3cc:	b        #0x47b480
47b3d0:	adrp     x0, #0xcc000
47b3d4:	add      x0, x0, #0xd6c   ; "MEIF_CONFIG_VALUES_MSG"
47b3d8:	b        #0x47b480
47b3dc:	adrp     x0, #0x97000
47b3e0:	add      x0, x0, #0x3e   ; "MEIF_AIDING_MSG"
47b3e4:	b        #0x47b480
47b3e8:	adrp     x0, #0x92000
47b3ec:	add      x0, x0, #0x530   ; "MEIF_DATA_AIDING_MSG"
47b3f0:	b        #0x47b480
47b3f4:	adrp     x0, #0x81000
47b3f8:	add      x0, x0, #0x4d   ; "MEIF_MEASUREMENT_MSG"
47b3fc:	b        #0x47b480
47b400:	adrp     x0, #0x66000
47b404:	add      x0, x0, #0x2d2   ; "MEIF_DATA_MSG"
47b408:	b        #0x47b480
47b40c:	adrp     x0, #0x8e000
47b410:	add      x0, x0, #0x4b1   ; "MEIF_DEBUG_MSG"
47b414:	b        #0x47b480
47b418:	adrp     x0, #0xd5000
47b41c:	add      x0, x0, #0x3d5   ; "MEIF_TEST_REQUEST_MSG"
47b420:	b        #0x47b480
47b424:	adrp     x0, #0xbf000
47b428:	add      x0, x0, #0xdcf   ; "MEIF_TEST_RESULT_MSG"
47b42c:	b        #0x47b480
47b430:	adrp     x0, #0xd1000
47b434:	add      x0, x0, #0x182   ; "MEIF_SW_UPLOAD_MSG"
47b438:	b        #0x47b480
47b43c:	adrp     x0, #0x89000
47b440:	add      x0, x0, #0x5fa   ; "MEIF_SENSOR_CONTROL_MSG"
47b444:	b        #0x47b480
47b448:	adrp     x0, #0xc4000
47b44c:	add      x0, x0, #0x203   ; "MEIF_SENSOR_EVENT_REPORT_MSG"
47b450:	b        #0x47b480
47b454:	adrp     x0, #0x92000
47b458:	add      x0, x0, #0x545   ; "MEIF_SENSOR_MEASUREMENT_MSG"
47b45c:	b        #0x47b480
47b460:	adrp     x0, #0xcc000
47b464:	add      x0, x0, #0xd83   ; "MEIF_ASIC_CFG_MSG"
47b468:	b        #0x47b480
47b46c:	adrp     x0, #0x85000
47b470:	add      x0, x0, #0x493   ; "MEIF_ASIC_MSG"
47b474:	b        #0x47b480
47b478:	adrp     x0, #0xd1000
47b47c:	add      x0, x0, #0x195   ; "MEIF_PLATF_STATS_MSG"
47b480:	ldp      x29, x30, [sp, #0x10]
47b484:	ldr      x19, [sp], #0x20
47b488:	ret      
47b48c:	str      x19, [sp, #-0x20]!
47b490:	stp      x29, x30, [sp, #0x10]
47b494:	add      x29, sp, #0x10
47b498:	mov      w1, wzr
47b49c:	mov      x19, x0
47b4a0:	bl       #0x47bb6c
47b4a4:	mov      w8, #1
47b4a8:	strb     w8, [x19, #0x1b]
47b4ac:	ldp      x29, x30, [sp, #0x10]
47b4b0:	ldr      x19, [sp], #0x20
47b4b4:	ret      
47b4b8:	adrp     x8, #0x7aa000
47b4bc:	ldr      x8, [x8, #0x7b0]
47b4c0:	adrp     x1, #0xa4000
47b4c4:	add      x1, x1, #0x701   ; "/home/ubuntu/workspace/bod/477604404_456960/customers/samsung/StarFlag"
47b4c8:	mov      w2, #0x1be
47b4cc:	ldr      x0, [x8]
47b4d0:	b        #0x2fd008
47b4d4:	stp      x20, x19, [sp, #-0x20]!
47b4d8:	stp      x29, x30, [sp, #0x10]
47b4dc:	add      x29, sp, #0x10
47b4e0:	ldr      w8, [x0, #8]
47b4e4:	mov      x19, x0
47b4e8:	cmp      w8, #4
47b4ec:	b.ne     #0x47b4f8
47b4f0:	ldrb     w8, [x19, #0x19]
47b4f4:	cbz      w8, #0x47b520
47b4f8:	mov      w1, #4
47b4fc:	mov      x0, x19
47b500:	mov      w20, #4
47b504:	bl       #0x47bb6c
47b508:	mov      w8, #0x100
47b50c:	str      w20, [x19, #0xc]
