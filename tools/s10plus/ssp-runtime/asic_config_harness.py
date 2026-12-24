#!/usr/bin/env python3
"""Relocated execution of the vendor GlMeSrdAsicConfig construction graph.

The previous reference harness loads the hash-matched DTK9 gpsd by copying
PT_LOAD segments verbatim, leaving the .data.rel.ro vtables and .got entries as
relocation placeholders (zeros).  That is why the receiver-parameters driver
walk (0x54ade8) needed synthetic interface objects and produced zero
GlMeSrdTransaction::Add() calls: every real vtable slot was null.

This module loads the image *with* R_AARCH64_RELATIVE relocations applied
(gnss_elf_reloc) so the real vtables are populated, then executes, under
AArch64 Unicorn, the exact vendor functions that build the standalone
configuration object graph from /etc/gnss/gps.xml + firmware/NV state:

    GlMeSrdAsicConfig::GlMeSrdAsicConfig(unsigned)   0x4a6538  (0x500)
    GlMeSrdAsicConfig::SetRfType(GL_RF_TYPE)         0x4a6a38  (0x360)
    GlMeSrdAsicConfig::SetHwAsicVersion(unsigned)    0x4a7210  (0x160c)
    GlMeSrdAsicConfig::SetConfigParameters(char*)    0x4a8c68  (0x31a4, gps.xml)

The resulting ``GlMeSrdAsicConfig`` object is written to a host-owned bytearray
so the serializer driver can consume it as the real (non-stub) configuration
instead of a zero-filled object graph.

Offline, hardware-denied: no device is opened and nothing is transmitted.
"""
from __future__ import annotations

import os
import struct
from pathlib import Path

import gnss_elf_reloc

# Virtual addresses in the matched DTK9 gpsd (verified via .gnu_debugdata).
FN_ASIC_CONFIG_CTOR = 0x4A6538
FN_SET_RF_TYPE = 0x4A6A38
FN_SET_HW_ASIC_VERSION = 0x4A7210
FN_SET_CONFIG_PARAMETERS = 0x4A8C68
FN_GET_RF_TYPE = 0x4A6D98
FN_GET_HW_ASIC_VERSION = 0x4A71D0
FN_GET_IMAGE_ASIC_VERSION = 0x40F07C
FN_GET_CLOCK_FREQUENCY_HZ = 0x4A88D0

# GlMeSrdAsicConfig object size: the constructor writes fields up to offset
# ~0x397 (919); the SetHwAsicVersion frequency-plan setup writes well past 0x3a0.
# 0x400 (1024) is a conservative, verified-safe allocation.
ASIC_CONFIG_SIZE = 0x400

# gps.xml -> enum values recovered from the matched gpsd string tables
# (see asic_config_tables.py).  Samsung beyond2lte gps.xml resolves:
#   RfType       = GL_RF_4755_BRCM_EXT_LNA          -> 0x23
#   FrqPlan      = FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB -> 0x2f
#   MultiCarrRFMode = GL_MULTI_CARR_RF_MODE_L1      -> 0x1
ENUM_GL_RF_TYPE_4755_EXT_LNA = 0x23
ASIC_VERSION_BCM47752 = 0x004775B0

# GlDbgMath logging sinks (dereference the process-global proxy, absent in a
# relocated static image).  Stubbed so the config loader's debug arithmetic
# still evaluates (the math PLT leaves are handled by the harness) without
# following a null/absent global.
GLDBG_DLOG = 0x2FD008    # GlDbgMath sink (debug-only)
GLDBG_PREDICATE = 0x2FD15C  # logging-enabled predicate (returns 0 when gated)
GLDBG_ASSTRING = 0x2FE5E4  # GlDbgMath helper (used for log formatting)

# gl_dbg_math global proxy pointer (relocation-filled -> 0).  Point at an
# empty page so the GlDbgMath helpers skip logging rather than dereference 0.
GLDBG_GLOBAL_PROXY = 0x7AA7C0

EXPECTED_GPSD_SHA256 = gnss_elf_reloc.EXPECTED_GPSD_SHA256


class AsicConfigHarness:
    """Execute the real vendor GlMeSrdAsicConfig construction under Unicorn."""

    STACK = 0x200000000
    STACKSZ = 0x400000
    HEAP = 0x300000000
    HEAPSZ = 0x400000
    STUBPAGE = 0x6000000

    def __init__(self, gpsd_path: str):
        try:
            from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
        except ImportError as exc:
            raise RuntimeError("unicorn required") from exc
        path = Path(gpsd_path).expanduser()
        self._path = path
        # Relocated image + program headers.
        self._mem, self._phdrs, self._data = gnss_elf_reloc.load_image(path)
        # Lowest mapped vaddr (bias-0 layout).
        self._lo = min(p["vaddr"] & ~0xFFF for p in self._phdrs if p["type"] == 1)
        self._hi = max((p["vaddr"] + p["memsz"] + 0xFFF) & ~0xFFF
                       for p in self._phdrs if p["type"] == 1)
        self._Uc = Uc
        self._arch = (UC_ARCH_ARM64, UC_MODE_ARM)
        self._build()

    # -- image mapping --------------------------------------------------------
    def va_to_img(self, va: int) -> int:
        return va - self._lo

    def _build(self):
        u = self._Uc(*self._arch)
        # Map the whole image (bias 0) once.
        lo = self._lo & ~0xFFF
        hi = (self._hi + 0xFFF) & ~0xFFF
        u.mem_map(lo, hi - lo)
        u.mem_write(lo, bytes(self._mem))
        u.mem_map(self.STACK, self.STACKSZ)
        u.mem_map(self.HEAP, self.HEAPSZ)
        u.mem_map(self.STUBPAGE, 0x2000)
        self.uc = u
        self._install_hooks()

    def _put64(self, addr, value):
        self.uc.mem_write(addr, struct.pack("<Q", value))

    def _install_hooks(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.arm64_const import (
            UC_ARM64_REG_X0, UC_ARM64_REG_X30, UC_ARM64_REG_PC,
        )

        # Silence the GlDbgMath global proxy so debug logging is skipped.
        zero = self.HEAP + 0x3F000
        self.uc.mem_write(zero, b"\x00" * 64)
        self.uc.mem_write(GLDBG_GLOBAL_PROXY, struct.pack("<Q", zero))

        # PLT entries: map name -> handler.  Resolve names from .dynsym via the
        # .rela.plt (same as reference_harness._plt_symbols).
        self.plt = self._plt_names()

        def _safe(fn, *a):
            try:
                return fn(*a)
            except (ValueError, OverflowError, ZeroDivisionError):
                return float("nan")

        def hook(uc, addr, size, user):
            name = self.plt.get(addr)
            if name is not None:
                self._plt_call(uc, name)
                return
            # GlDbgMath sink + predicate: skip (debug-only).
            if addr == GLDBG_DLOG:
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
                return
            if addr == GLDBG_PREDICATE:
                uc.reg_write(UC_ARM64_REG_X0, 0)
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
                return
            if addr == GLDBG_ASSTRING:
                # Return a valid empty/NUL string pointer.
                uc.reg_write(UC_ARM64_REG_X0, self.HEAP + 0x3F040)
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
                return
            if addr == 0x2FCD80:
                # GlDbgMath debug-counter logging helper (0x2fcd80): it
                # dereferences the debug global proxy (null in the relocated
                # image) and would call through a null vtable. Skip it — it is
                # debug-only and never affects the serialized transaction.
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
                return
            # GlDbgMath / GlMath FP helpers (direct bl range): they are
            # implemented with Python math to keep the config arithmetic valid.
            if addr in self._DBG_MATH:
                self._dbg_math(uc, addr)
                return
            # The harness-owned stub page (0x6000000..0x6002000) is used by
            # subclasses (acquisition_driver_harness) to hold return-value and
            # stop sentinels; allow it.  Anything else outside the reviewed
            # .text boundary is a real error.
            if self.STUBPAGE <= addr < self.STUBPAGE + 0x2000:
                return
            if addr < 0x274000 or addr > 0x75CE00:
                raise RuntimeError("unreviewed execution at %#x" % addr)

        self.uc.hook_add(UC_HOOK_CODE, hook)

    def _plt_names(self):
        from elftools.elf.elffile import ELFFile
        with self._path.open("rb") as f:
            elf = ELFFile(f)
            dyn = elf.get_section_by_name(".dynsym")
            plt = elf.get_section_by_name(".plt")
            rela = elf.get_section_by_name(".rela.plt")
            names = {}
            base = plt["sh_addr"]
            for i, entry in enumerate(rela.iter_relocations()):
                r = entry.entry
                names[base + 32 + i * 16] = dyn.get_symbol(r["r_info_sym"]).name
        return names

    def _plt_call(self, uc, name):
        from unicorn.arm64_const import (
            UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2,
            UC_ARM64_REG_X3, UC_ARM64_REG_X4, UC_ARM64_REG_X30, UC_ARM64_REG_PC,
        )
        if name == "memset":
            ptr = uc.reg_read(UC_ARM64_REG_X0)
            val = uc.reg_read(UC_ARM64_REG_X1) & 0xFF
            n = uc.reg_read(UC_ARM64_REG_X2)
            uc.mem_write(ptr, bytes([val]) * n)
            uc.reg_write(UC_ARM64_REG_X0, ptr)
        elif name in ("memcpy", "__memcpy_chk", "memmove"):
            dst = uc.reg_read(UC_ARM64_REG_X0)
            src = uc.reg_read(UC_ARM64_REG_X1)
            n = uc.reg_read(UC_ARM64_REG_X2)
            uc.mem_write(dst, bytes(uc.mem_read(src, n)))
            uc.reg_write(UC_ARM64_REG_X0, dst)
        elif name == "__strncpy_chk2":
            dst, src, count, dst_size, src_size = [uc.reg_read(r) for r in (
                UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2,
                UC_ARM64_REG_X3, UC_ARM64_REG_X4)]
            if count > dst_size or count > 0x100000:
                raise ValueError("checked string copy exceeds destination/budget")
            data = bytearray()
            for offset in range(count):
                if offset >= src_size:
                    raise ValueError("checked string copy exceeds source")
                byte = bytes(uc.mem_read(src + offset, 1))
                data.extend(byte)
                if byte == b"\x00":
                    data.extend(bytes(count - len(data)))
                    break
            if data:
                uc.mem_write(dst, bytes(data))
            uc.reg_write(UC_ARM64_REG_X0, dst)
        elif name == "strlen":
            ptr = uc.reg_read(UC_ARM64_REG_X0)
            data = bytes(uc.mem_read(ptr, 8192))
            uc.reg_write(UC_ARM64_REG_X0, data.index(0))
        elif name == "memcmp":
            a = uc.reg_read(UC_ARM64_REG_X0)
            b = uc.reg_read(UC_ARM64_REG_X1)
            n = uc.reg_read(UC_ARM64_REG_X2)
            aa = bytes(uc.mem_read(a, n))
            bb = bytes(uc.mem_read(b, n))
            rv = -1 if aa < bb else (1 if aa > bb else 0)
            uc.reg_write(UC_ARM64_REG_X0, rv)
        elif name in ("strchr", "__strchr_chk"):
            s = self._read_cstr(uc, uc.reg_read(UC_ARM64_REG_X0))
            c = uc.reg_read(UC_ARM64_REG_X1) & 0xFF
            idx = s.find(bytes([c]))
            uc.reg_write(UC_ARM64_REG_X0, (uc.reg_read(UC_ARM64_REG_X0) + idx)
                         if idx >= 0 else 0)
        elif name in ("strstr",):
            hay = uc.reg_read(UC_ARM64_REG_X0)
            needle = self._read_cstr(uc, uc.reg_read(UC_ARM64_REG_X1))
            hh = self._read_cstr(uc, hay)
            idx = hh.find(needle)
            uc.reg_write(UC_ARM64_REG_X0, (hay + idx) if idx >= 0 else 0)
        elif name in ("strcmp",):
            a = uc.reg_read(UC_ARM64_REG_X0)
            b = uc.reg_read(UC_ARM64_REG_X1)
            aa = self._read_cstr(uc, a)
            bb = self._read_cstr(uc, b)
            rv = -1 if aa < bb else (1 if aa > bb else 0)
            uc.reg_write(UC_ARM64_REG_X0, rv)
        elif name == "strncmp":
            a = uc.reg_read(UC_ARM64_REG_X0)
            b = uc.reg_read(UC_ARM64_REG_X1)
            n = uc.reg_read(UC_ARM64_REG_X2)
            aa = self._read_cstr(uc, a, n)
            bb = self._read_cstr(uc, b, n)
            rv = -1 if aa < bb else (1 if aa > bb else 0)
            uc.reg_write(UC_ARM64_REG_X0, rv)
        elif name == "strtoul":
            s = self._read_cstr(uc, uc.reg_read(UC_ARM64_REG_X0))
            endp = uc.reg_read(UC_ARM64_REG_X1)
            base = uc.reg_read(UC_ARM64_REG_X2)
            v = 0
            try:
                v = int(s, base or 10)
            except ValueError:
                v = 0
            if endp:
                uc.mem_write(endp, struct.pack("<Q", 0))
            uc.reg_write(UC_ARM64_REG_X0, v)
        elif name == "strtod":
            from unicorn.arm64_const import UC_ARM64_REG_D0 as _D0
            s = self._read_cstr(uc, uc.reg_read(UC_ARM64_REG_X0))
            v = 0.0
            try:
                v = float(s)
            except ValueError:
                v = 0.0
            uc.reg_write(_D0, struct.unpack("<Q", struct.pack("<d", v))[0])
        elif name == "__stack_chk_fail":
            raise RuntimeError("stack check failed")
        else:
            raise RuntimeError("unhandled PLT symbol %s" % name)
        uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))

    @staticmethod
    def _read_cstr(uc, ptr, n=None):
        data = bytes(uc.mem_read(ptr, 8192 if n is None else n))
        end = data.find(b"\x00")
        if end >= 0:
            data = data[:end]
        return data

    # -- GlDbgMath direct FP helpers (address table, same as reference_harness)
    _DBG_MATH = {
        0x2FA168: ("acos", "d"), 0x2FA2A0: ("asin", "d"), 0x2FA3D8: ("asin", "f"),
        0x2FA52C: ("atan", "d"), 0x2FA664: ("atan2", "dd"), 0x2FA7A4: ("atan2", "ff"),
        0x2FA924: ("cos", "d"), 0x2FAA5C: ("cos", "f"), 0x2FABB0: ("exp", "d"),
        0x2FACE8: ("exp", "f"), 0x2FAE54: ("log", "d"), 0x2FAF8C: ("log", "f"),
        0x2FB0E0: ("log10", "d"), 0x2FB218: ("log10", "f"), 0x2FB36C: ("pow", "dd"),
        0x2FB4AC: ("pow", "ff"), 0x2FB61C: ("sin", "d"), 0x2FB754: ("sin", "f"),
        0x2FB8A8: ("sqrt", "d"), 0x2FB8B0: ("sqrt", "f"), 0x2FB9F0: ("tan", "f"),
        0x2FA914: ("ceil", "d"), 0x2FAE3C: ("floor", "d"), 0x2FAE4C: ("fmod", "dd"),
        0x2FA16C: ("acos", "d"), 0x2FA2A4: ("asin", "d"), 0x2FA530: ("atan", "d"),
        0x2FA668: ("atan2", "dd"), 0x2FA928: ("cos", "d"), 0x2FAA60: ("cos", "f"),
        0x2FABB4: ("exp", "d"), 0x2FACEC: ("exp", "f"), 0x2FAE58: ("log", "d"),
        0x2FAF90: ("log", "f"), 0x2FB0E4: ("log10", "d"), 0x2FB21C: ("log10", "f"),
        0x2FB370: ("pow", "dd"), 0x2FB4B0: ("pow", "ff"), 0x2FB620: ("sin", "d"),
        0x2FB758: ("sin", "f"), 0x2FB8BC: ("tan", "d"), 0x2FA91C: ("ceil", "f"),
        0x2FAE44: ("floor", "f"), 0x2FAE50: ("fmod", "ff"), 0x2FB8A8: ("sqrt", "d"),
        0x2FB8B0: ("sqrt", "f"),
    }

    def _dbg_math(self, uc, addr):
        import math
        from unicorn.arm64_const import (
            UC_ARM64_REG_X30, UC_ARM64_REG_PC, UC_ARM64_REG_D0, UC_ARM64_REG_D1,
            UC_ARM64_REG_S0, UC_ARM64_REG_S1,
        )
        fn, sig = self._DBG_MATH[addr]
        f = getattr(math, fn)
        args = []
        for i, ch in enumerate(sig):
            if ch == "f":
                reg = UC_ARM64_REG_S0 if i == 0 else UC_ARM64_REG_S1
                bits = uc.reg_read(reg)
                args.append(struct.unpack("<f", struct.pack("<I", bits))[0])
            else:
                reg = UC_ARM64_REG_D0 if i == 0 else UC_ARM64_REG_D1
                bits = uc.reg_read(reg)
                args.append(struct.unpack("<d", struct.pack("<Q", bits))[0])
        try:
            rv = f(*args)
        except (ValueError, OverflowError, ZeroDivisionError):
            rv = float("nan")
        if sig[0] == "f":
            uc.reg_write(UC_ARM64_REG_S0, struct.unpack("<I", struct.pack("<f", rv))[0])
        else:
            uc.reg_write(UC_ARM64_REG_D0, struct.unpack("<Q", struct.pack("<d", rv))[0])
        uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))

    # -- public API -----------------------------------------------------------
    def alloc_cfg_object(self) -> int:
        """Allocate a fresh GlMeSrdAsicConfig-sized buffer in Unicorn memory."""
        return self.HEAP + 0x10000

    def _run_fn(self, fn, x0, x1=0, count=300000):
        from unicorn.arm64_const import (
            UC_ARM64_REG_SP, UC_ARM64_REG_LR, UC_ARM64_REG_X0, UC_ARM64_REG_X1,
            UC_ARM64_REG_TPIDR_EL0,
        )
        uc = self.uc
        # fresh stack + stack-guard
        sp = self.STACK + self.STACKSZ - 0x2000
        uc.reg_write(UC_ARM64_REG_SP, sp)
        tpidr = self.HEAP + 0x3F100
        uc.mem_write(tpidr + 0x28, struct.pack("<Q", 0))
        uc.mem_write(tpidr + 40, struct.pack("<Q", 0))
        uc.reg_write(UC_ARM64_REG_TPIDR_EL0, tpidr)
        uc.reg_write(UC_ARM64_REG_X0, x0)
        uc.reg_write(UC_ARM64_REG_X1, x1)
        # Return sentinel: set LR to a stop address; the callee's ret jumps
        # here and the code hook halts emulation.
        self._returned = False
        stop_at = self.STUBPAGE + 0x10
        self.uc.mem_write(stop_at, b"\x00" * 16)
        uc.reg_write(UC_ARM64_REG_LR, stop_at)

        def ret_hook(uc, addr, sz, user):
            if addr >= stop_at and addr < stop_at + 16:
                self._returned = True
                uc.emu_stop()
        from unicorn import UC_HOOK_CODE
        h = self.uc.hook_add(UC_HOOK_CODE, ret_hook)
        try:
            uc.emu_start(fn, stop_at, count=count)
        except Exception:
            if not self._returned:
                raise
        finally:
            self.uc.hook_del(h)
        return self._returned

    def construct_asic_config(self, asic_version: int = 0x004775B0) -> int:
        """Run the real GlMeSrdAsicConfig ctor (0x4a6538).

        Returns the object address.  The constructor stores the vtable pointer
        (the real relocated vtable at 0x7ab888) at [obj+0].
        """
        obj = self.alloc_cfg_object()
        self.uc.mem_write(obj, b"\x00" * ASIC_CONFIG_SIZE)
        # Call ctor: x0 = obj, w1 = asic_version.
        self._run_fn(FN_ASIC_CONFIG_CTOR, obj, asic_version & 0xFFFFFFFF, count=500000)
        return obj

    def set_rf_type(self, obj: int, rf_type: int) -> int:
        self._run_fn(FN_SET_RF_TYPE, obj, rf_type & 0xFFFFFFFF, count=500000)
        return obj

    def set_config_parameters(self, obj: int, xml_bytes: bytes) -> int:
        """Parse gps.xml content into the config object (0x4a8c68)."""
        addr = self.HEAP + 0x20000
        self.uc.mem_write(addr, xml_bytes + b"\x00")
        self._run_fn(FN_SET_CONFIG_PARAMETERS, obj, addr, count=2000000)
        return obj

    def drive_real_config(self, obj: int) -> int:
        """Apply the real beyond2lte gps.xml ASIC identity to the config object.

        Executes the vendor sequence a native acquisition must perform on the
        BCM47752: set the hardware ASIC version, then set the RF type to the
        gps.xml GL_RF_4755_BRCM_EXT_LNA (enum 0x23).  SetConfigParameters
        (the parser) does NOT populate RfType/FrqPlan by itself; they come
        from the GL settings layer, so they are driven explicitly here.
        """
        self._run_fn(FN_SET_HW_ASIC_VERSION, obj,
                     ASIC_VERSION_BCM47752 & 0xFFFFFFFF, count=2000000)
        self.set_rf_type(obj, ENUM_GL_RF_TYPE_4755_EXT_LNA)
        return obj

    def read_cfg_bytes(self, obj: int, n: int = ASIC_CONFIG_SIZE) -> bytes:
        return bytes(self.uc.mem_read(obj, n))

    def vtable_slot(self, obj: int, slot_off: int) -> int:
        """Read a relocated vtable slot through the object's [0] vtable."""
        vtable = struct.unpack("<Q", self.read_cfg_bytes(obj, 8))[0]
        raw = self.uc.mem_read(vtable + slot_off, 8)
        return struct.unpack("<Q", raw)[0]


if __name__ == "__main__":
    import json
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        "~/nuxel-gnss-artifacts-DTK9/gpsd")
    h = AsicConfigHarness(path)
    obj = h.construct_asic_config()
    print(json.dumps({
        "hardware_verified": False,
        "object": hex(obj),
        "vtable": hex(h.vtable_slot(obj, 0)),
        "note": "offline config construction only; no device opened",
    }, indent=2))
