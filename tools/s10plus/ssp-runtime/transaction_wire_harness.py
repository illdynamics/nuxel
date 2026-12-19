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


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gpsd', type=Path)
    args = parser.parse_args()
    print(TransactionWireHarness(args.gpsd).capture_version().hex())
