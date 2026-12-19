# Operation XXVIII execution ledger

- Fetched origin; feature branch remains based on 5dfe3028. Preserved existing untracked user files.
- Inspected bridge queue, RX and refusal paths. Production transmit gate remains closed.
- Added hardware-denied TransactionWireHarness: executes DTK9 get-version at 0x498d70 through real Add, Complete, builder methods, packet constructor, StartPacket, AppendData and SendPacket. Applies ELF relative relocations for CRC table and vendor vtables.
- Explicit synthetic configuration: normal transaction, little endian, maximum packet capacity 1024, method supported. Event-source/timer constructors stubbed; packet callback captured. These are offline inputs, not verified handset configuration.
- Captured callback packets for sequence 0, 1, 2: e000000000000000e001; e0000100000000a8e001; e000020000000095e001.
- Verified all 256 packet sequence values, XON/XOFF/ESC escaping, sequence wrap. Two new tests passed; all 12 existing reference-harness tests passed.
- Callback boundary traced: OnData2Asic at 0x494a6c forwards to transaction-manager +0x3b48 interface vtable +0x18. Downstream MEIF/TL wrapping and response dispatch still require qualification. Captures are not complete ttyBCM requests.
- No hardware ownership claimed, no handset mutation, no deployment, no service restart, no receiver request or response. Mandatory milestone not achieved.
