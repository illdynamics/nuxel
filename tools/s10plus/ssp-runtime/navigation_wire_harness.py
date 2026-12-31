"""Hardware-denied DTK9 navigation RPC/TL serialization oracle.

Explicit transaction selection and fresh transport state. No firmware acceptance
claim: executing an encoder does not establish receiver initialization state.
"""
from replay_lhd_response import (Replay, RPC, OWNER, PLATFORM, INPUT, STUBS,
                                 RETURN, LOCK, DIAG)
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2
from reference_harness import _plt_symbols


class NavigationWireHarness(Replay):
    def __init__(self, binary):
        from elftools.elf.elffile import ELFFile
        with open(binary, 'rb') as stream:
            self.plt = _plt_symbols(ELFFile(stream))
        self.captured = []
        super().__init__(binary)
        self.put64(PLATFORM + 0x120, STUBS + 12)
        self.put64(PLATFORM + 0x118, STUBS + 16)
        self.execute(0x3e250, [RPC, PLATFORM, 0])

    def _code(self, uc, addr, size, user):
        if addr == STUBS + 12:
            ptr = uc.reg_read(UC_ARM64_REG_X1)
            count = uc.reg_read(UC_ARM64_REG_X2)
            if count > 4096:
                raise RuntimeError('oversized capture')
            self.captured.append(bytes(uc.mem_read(ptr, count)))
            self._return()
            return
        if addr in (STUBS + 16, 0x3f1f8):
            # Synthetic time=0; timer scheduling is outside the emitted bytes.
            uc.reg_write(UC_ARM64_REG_X0, 0)
            self._return()
            return
        if addr in self.plt:
            name = self.plt[addr]
            if name != 'memcpy':
                raise RuntimeError('unreviewed PLT call: ' + name)
            dest, src, count = [uc.reg_read(r) for r in
                               (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2)]
            if count > 4096:
                raise RuntimeError('oversized memcpy')
            if count:
                uc.mem_write(dest, bytes(uc.mem_read(src, count)))
            self._return()
            return
        if addr == DIAG:
            raise RuntimeError('reference diagnostic: invalid harness state')
        allowed = ((0x3dad0, 0x3dc40), (0x3e250, 0x3e2c8),
                   (0x3e408, 0x3e740), (0x3ebc0, 0x3ebe8),
                   (0x3ec30, 0x3eed4), (0x3f3d8, 0x3fe80),
                   (0x40f90, 0x41480))
        if any(lo <= addr < hi for lo, hi in allowed):
            import struct
            if struct.unpack('<I', uc.mem_read(addr, 4))[0] & 0xff000000 == 0xd4000000:
                raise RuntimeError('exception instruction forbidden')
            return
        super()._code(uc, addr, size, user)

    def capture_navigation(self, payload, *, reliable=True):
        if not isinstance(payload, bytes) or not 1 <= len(payload) <= 1000:
            raise ValueError('navigation data must contain 1..1000 bytes')
        self.captured = []
        self.input_len = len(payload)
        self.uc.mem_write(INPUT, payload)
        self.execute(0x3ed54 if reliable else 0x3ecb4,
                     [OWNER + 0x2000, RPC, 0, 0, 0])
        self.execute(0x3dad0, [OWNER + 0x2100, OWNER + 0x2000])
        self.execute(0x3dbd4, [OWNER + 0x2100, len(payload), INPUT])
        self.execute(0x3ec4c, [OWNER + 0x2000])
        if len(self.captured) != 1:
            raise RuntimeError('expected one transport emission')
        return self.captured[0]
