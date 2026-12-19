"""Offline DTK9 transaction execution through the packet callback boundary.

Synthetic configuration is explicit; captures do not qualify handset writes.
No device access. Add, Complete and packet serialization execute vendor code.
"""
from pathlib import Path
from reference_harness import GpsdSerializerHarness, HarnessError


class TransactionWireHarness(GpsdSerializerHarness):
    def __init__(self, gpsd_path):
        super().__init__(gpsd_path)
        from elftools.elf.elffile import ELFFile
        from unicorn import UC_HOOK_CODE
        from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X30, UC_ARM64_REG_PC
        # Apply ELF relative relocations, including CRC table and vendor vtables.
        with Path(gpsd_path).open('rb') as stream:
            elf = ELFFile(stream)
            for section in elf.iter_sections():
                if section.name == '.rela.dyn':
                    for reloc in section.iter_relocations():
                        if reloc['r_info_type'] == 1027:
                            self._put64(reloc['r_offset'], reloc['r_addend'])
        self.packet = self.HEAP + 0x20000
        self.builder = self.HEAP + 0x25000
        self.transaction = self.HEAP + 0x26000
        config = self.HEAP + 0x27000
        config_vt = self.HEAP + 0x28000
        callback = self.HEAP + 0x29000
        callback_vt = self.HEAP + 0x2a000
        self._put64(config, config_vt)
        self._put64(callback, callback_vt)
        self._put64(callback_vt + 24, self._stub_send)
        self._put64(config_vt + 0x198, self.STUBPAGE + 0x800)
        self._put64(config_vt + 0x160, self._stub_predicate)
        self._put64(self.builder, self.HEAP + 0x2b000)
        for offset, target in [(16,0x495338),(24,0x495348),(32,0x495368),
                               (40,0x495384),(56,0x285948)]:
            self._put64(self.HEAP + 0x2b000 + offset, target)
        self._put64(self.builder + 8, self.packet)
        self._put64(self.builder + 24, config)
        def hook(uc, address, size, data):
            # Event-source and timer constructors have no bearing on packet bytes.
            if address in (0x39bb84, 0x3e16fc):
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
            if address == self.STUBPAGE + 0x800:
                uc.reg_write(UC_ARM64_REG_X0, 1024)
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
        self.uc.hook_add(UC_HOOK_CODE, hook)
        self.call(0x495740, self.packet, callback, config, 0)

    def call(self, address, *args):
        from unicorn import arm64_const as r
        self.uc.reg_write(r.UC_ARM64_REG_SP, self.STACK + self.STACKSZ - 0x1000)
        self.uc.reg_write(r.UC_ARM64_REG_LR, self._stub_stop)
        for index, value in enumerate(args):
            self.uc.reg_write(getattr(r, 'UC_ARM64_REG_X%d' % index), value)
        try:
            self.uc.emu_start(address, 0, count=200000)
        except Exception as exc:
            raise HarnessError('transaction execution at %#x: %s' %
                               (self.uc.reg_read(r.UC_ARM64_REG_PC), exc)) from exc
        if self.uc.reg_read(r.UC_ARM64_REG_PC) != self._stub_stop:
            raise HarnessError('transaction instruction budget exhausted')

    def capture_version(self):
        self.captured = []
        self.call(0x49538c, self.transaction, self.builder)
        self.call(0x498d70, 0, self.transaction)
        self.call(0x495674, self.transaction)
        if len(self.captured) != 1:
            raise HarnessError('expected one packet callback')
        return self.captured[0]

    def enable_meif_transport(self):
        """Execute the real packet callback and MEIF routing, offline only.

        Layout comes from 0x48088c: transport callback at receiver+0x17198,
        CtrlSm at +0x1eca8, codec at CtrlSm+0x11c0 (0x4ffb10).
        The config's MEIF-enabled predicate is explicitly synthetic/true.
        Capture remains at GlPeIf +0x70, NOT the ttyBCM boundary.
        """
        import struct
        def pointer(address):
            return struct.unpack('<Q', self.uc.mem_read(address, 8))[0]

        receiver = self.HEAP + 0x40000
        manager = self.HEAP + 0x30000
        callback = self.HEAP + 0x29000
        callback_vt = self.HEAP + 0x2a000
        transport_callback = receiver + 0x17198
        self.codec = receiver + 0x1fe68
        # Use relocated vendor vtables, including their actual slot targets.
        transport_vt = pointer(0x7ab640) + 16
        self._put64(transport_callback, transport_vt)
        self._put64(transport_callback + 8, receiver)
        if pointer(transport_vt + 24) != 0x483540:
            raise HarnessError('unexpected transport callback vtable')
        self._put64(callback_vt + 24, 0x494a6c)
        self._put64(callback + 8, manager)
        self._put64(manager + 0x3b48, transport_callback)
        terminal = self.HEAP + 0x5000
        self._put64(receiver + 8, terminal)
        self.call(0x486108, self.codec, 0, self.HEAP + 0x1000, terminal)
        if pointer(pointer(self.codec) + 24) != 0x48637c:
            raise HarnessError('unexpected MEIF encoder vtable')

    def decode_version_fields(self, payload):
        """Run Pike ParseMethod(0x10, 2) on synthetic test input.

        Captures both registered Misc callbacks. This is a decoder oracle,
        never a receiver response or a request-correlation oracle.
        """
        from unicorn import UC_HOOK_CODE
        from unicorn import arm64_const as r
        if not isinstance(payload, bytes) or len(payload) != 7:
            raise ValueError('version fields require exactly seven bytes')
        parser = self.HEAP + 0x70000
        manager = self.HEAP + 0x71000
        listener = self.HEAP + 0x76000
        vtable = self.HEAP + 0x77000
        buffer = self.HEAP + 0x78000
        sink = self.STUBPAGE + 0x900
        self.call(0x4a1ef0, parser, manager)
        self._put64(manager + 15192, listener)
        self._put64(manager + 15200, listener)
        self._put64(listener, vtable)
        self._put64(vtable + 32, sink)
        self.uc.mem_write(buffer, payload)
        captured = []
        def capture(uc, address, size, data):
            if address == sink:
                captured.append(tuple(uc.reg_read(getattr(r, 'UC_ARM64_REG_X%d' % i))
                                      for i in range(1, 5)))
        handle = self.uc.hook_add(UC_HOOK_CODE, capture)
        try:
            self.call(0x4a1f04, parser, 0x10, 2, buffer, len(payload))
        finally:
            self.uc.hook_del(handle)
        return captured


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gpsd', type=Path)
    args = parser.parse_args()
    print(TransactionWireHarness(args.gpsd).capture_version().hex())
