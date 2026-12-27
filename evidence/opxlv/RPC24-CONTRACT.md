# Operation XLV: RPC-24 contract correction

Matched owner-local DTK9 `lhd` (SHA-256 `6362e80d…`), inspected offline on
2026-12-21. The offset leads were checked against this binary. No vendor
binary is included here.

## Verified receive path

The RPC dispatcher at 0x3d364 branches for ID 0x18 at 0x3d3a4. It reads five
little-endian 16-bit words and one length-prefixed source string and calls its
interface callback at vtable slot +24. The relocated dispatcher vtable entries
at 0x48828 and 0x48838 point to 0x3d364 and 0x380b4 respectively. Callback
0x380b4 passes the string and five words to 0x3a4b4 as source, line, Arg2,
Arg3, Arg4 and timestamp. The format string at 0x90cf is
`<Assert=%s line=%04u Arg2=%08X Arg3=%08X Arg4=%08X ts=%08X>`.

Thus the observed `de00` in the `rpc_engine.cpp` variant is line 222. The
`4a00` in the `pvt_api_internal.cpp` variant is line 74. The zero words are
diagnostic arguments, not `filled`, `remain` or a reliable credit count. The
`ReliableAvailableSize` string at 0x905a belongs to the distinct AP-side
navigation-data send loop at 0x36198. That loop reads its own queue size at
0x3e3f8, handles chunks of up to 1000 bytes, and calls the encoder at
0x3dbd4. It is not invoked by receiving RPC-24.

The callback at 0x3a4b4 formats/logs the diagnostic, sets local logging state,
and calls the interface's vtable +24 with zero. No navigation chunk or queue
retirement is visible on the RPC-24 receive path. The source-level assertion
condition at firmware `rpc_engine.cpp:222` is still unknown. RPC-24 is a
symptom/diagnostic; its exact firmware-side trigger remains to be established.

## Physical state and remaining blocker

Read-only SSH inspection found boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`,
kernel #18, firmware serial 2 loaded, shared bridge, Nuxel bridge and
orientation service active, sensor enable=3, and deployed shared bridge SHA-256
`b9aafd740680c1bae54b16df6f55c2afab7fdafdcc35d4a3807aaeef0590b952`.
The bridge had zero pending GNSS requests; the last five minutes of kernel
journal contained zero `RX length is still read to 0` messages. No GNSS
transmission, MCU reset or service restart was performed for this analysis.

Kernel `bcm_ssi_rx` reads the SSI length header and, if zero, substitutes 254
before a second SPI read. The RX/TX worker repeats while HOST_REQ remains
asserted. A zero length with HOST_REQ high therefore causes repeated reads.
This establishes the loop's mechanics, not why the firmware asserts HOST_REQ
or returns zero after a GNSS request. Suppressing that loop alone would not
establish a working transport. The next physical trial needs an independently
justified change or instrumentation that distinguishes firmware assert cause,
SSI header/flow-control state, and kernel frame sequencing.

The bridge decoder now records RPC-24 as a diagnostic and no longer publishes
false transaction fields. The 7284e8cd ACK suppression remains in place.
This correction does not pass sustained transport, receiver initialization,
satellite first light, or the GNSS fix gates.

## Flag correction and validation

The observed flags 0x280 decode to EXTENDED|IGNORE_SEQID, not INTERNAL.
The earlier test used 0x380 and a partial mask; the new regression checks
exact flags and the parsed internal=false value. The decoder rejects a
36-byte body with no source filename. The current handset is healthy and
no mutation was performed for this correction.

## Exact embedded patch check

Read `/dev/bbd_patch` without writing hardware. The 897113-byte export
matched SHA-256 `0b53f3b04bfb3d5c19727aac1e33e7a44693a2c01be37bfd1ea3b0ef4e859d72`;
the decoded 438895-byte F0–F5 patch blob matched SHA-256
`56e8b1ea4b34077f0c5c31b54c8619343d95d4f109c8ae54b99ed54a6b1e6d2d`.
Its sole `rpc_engine.cpp` string is the distinct `patch_rpc_engine.cpp`
inside an F1 record at destination 0x864a40. This does not reveal the
base firmware's assert predicate at rpc_engine.cpp:222. Neither patch data
nor private captures are committed.

Read-only follow-up: `/dev/ttyBCM` and `/dev/bbd_sensor` each had the sole
owner PID 319106; the latest five minutes of kernel journal had zero SSI
zero-length storm messages and zero reset_mcu messages. `mcu_test` reported
`BCM47752KUB1G,NG,OK`, which is recorded without treating it as complete
GNSS health. The diagnostic source change needs a coordinated bridge restart
before it can be called deployed.

## Kernel journal causality check

Read-only inspection of the Dec 21 failed-trial journal found an SSI
flow-control anomaly: `bcm_ssi_tx @ FC Bwritten 65535 of 30` at 18:19:16
and 18:20:41. The first `check_wait_event`/`reset_mcu` was earlier, at
18:18:37. The recorded RX-zero storm began at 18:19:29 and totaled 2140
messages through 18:19:36 before another reset at 18:19:37. Therefore
this FC error is a real kernel fault path, but it does not explain the
first reset in this trial. `bcm_ssi_tx` breaks on `Bwritten > Mwrite` while
retaining the SPI success return code; a future scoped patch should return
an error and retain unaccepted TX bytes. That change alone cannot be
claimed as the RPC-24 root-cause fix. No kernel changes or flash performed.
