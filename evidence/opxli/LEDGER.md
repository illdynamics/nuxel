# Operation XLI execution ledger

Branch: cs/pwn-gnss-final @ 4ba56148 (origin equal). Handset 10.11.12.99,
SM-G975F beyond2lte, kernel 4.14.253-g73727632c863-dirty #18. At start:
healthy flash instance, camera pipeline concurrently active (nuxel-isp,
camera, gst-count). Pre-existing untracked evidence/notes kept untouched.

| ID | Track | Status | Evidence |
|----|-------|--------|----------|
| XLI-0 | Reconcile repo/handset | DONE | this run, HEAD/origin equal, #18 |
| XLI-1 | 0036 TL contract + tests | IN PROGRESS | bbd_rpc_lh.c, nuxel_bbd_tl.py, nuxel_ssp_bridge.py |
| XLI-2 | RPC-24 transaction semantics | IN PROGRESS | vendor lhd RE + hardware |
| XLI-3 | SSI RX-zero deadlock fix | PENDING | bounded instrumentation |
| XLI-4 | BAM1 sustained transport | PENDING | hardware |
| XLI-5 | BAM2 BRI/MEIF init | PENDING | hardware |
| XLI-6..A36 | acquisition/fix/apps/36 gates | PENDING | see final matrix |
