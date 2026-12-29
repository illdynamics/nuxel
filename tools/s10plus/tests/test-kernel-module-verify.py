#!/usr/bin/env python3
"""Mission 24A R3 — offline kernel module ABI verifier regression gate.

Exercises tools/s10plus/verify-kernel-modules.py against synthetic ELF64
AArch64 objects (no kernel build required) plus the real built modules when
they exist in the local build tree. No device access.
"""
import importlib.util
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
TOOL = ROOT / 'tools/s10plus/verify-kernel-modules.py'

spec = importlib.util.spec_from_file_location('verify_kernel_modules', TOOL)
vkm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vkm)


def _elf(sections):
    """Build a minimal ELF64 little-endian AArch64 ET_REL with named sections."""
    names = [''] + [name for name in sections] + ['.shstrtab']
    shstr = b'\x00'
    offsets = {}
    for n in names[1:]:
        offsets[n] = len(shstr)
        shstr += n.encode() + b'\x00'
    shstr_off = len(shstr)
    names.append('.shstrtab')
    offsets['.shstrtab'] = shstr_off
    shstr += b'.shstrtab\x00'
    body = b'\x00' * 64
    sec_datas = {}
    for name, data in sections.items():
        sec_datas[name] = (len(body), data)
        body += data
    shstr_start = len(body)
    body += shstr
    while len(body) % 8:
        body += b'\x00'
    shoff = len(body)
    shnum = 1 + len(sections) + 1
    ehdr = bytearray(64)
    ehdr[0:4] = b'\x7fELF'
    ehdr[4] = 2  # ELFCLASS64
    ehdr[5] = 1  # little endian
    struct.pack_into('<H', ehdr, 0x10, 1)      # ET_REL
    struct.pack_into('<H', ehdr, 0x12, vkm.EM_AARCH64)
    struct.pack_into('<Q', ehdr, 0x28, shoff)
    struct.pack_into('<H', ehdr, 0x3A, 64)     # e_shentsize
    struct.pack_into('<H', ehdr, 0x3C, shnum)
    struct.pack_into('<H', ehdr, 0x3E, shnum - 1)  # shstrndx
    shdrs = bytearray(64)  # null section
    for name in sections:
        off, data = sec_datas[name]
        shdrs += struct.pack('<IIQQQQIIQQ', offsets[name], 1, 0, 0,
                             off, len(data), 0, 0, 1, 0)
    shdrs += struct.pack('<IIQQQQIIQQ', offsets['.shstrtab'], 3, 0, 0,
                         shstr_start, len(shstr), 0, 0, 1, 0)
    return bytes(ehdr) + body[64:] + bytes(shdrs)


def _modinfo(*pairs):
    return b''.join(('%s=%s' % (k, val)).encode() + b'\x00' for k, val in pairs)


def _modversion(crc, name):
    return struct.pack('<Q', crc) + name.encode().ljust(56, b'\x00')


class VerifyKernelModules(unittest.TestCase):
    def _write(self, d, name, blob):
        p = pathlib.Path(d) / name
        if isinstance(blob, str):
            p.write_text(blob)
        else:
            p.write_bytes(blob)
        return p

    def test_good_module_matches_symvers(self):
        with tempfile.TemporaryDirectory() as td:
            sym = self._write(td, 'Module.symvers',
                              '0x1234abcd\tclk_get\tvmlinux\tEXPORT_SYMBOL\n')
            ko = self._write(td, 'm.ko', _elf({
                '.modinfo': _modinfo(('name', 'm'), ('vermagic',
                                 '4.14.253 SMP preempt modversions aarch64'),
                                 ('depends', '')),
                '__versions': _modversion(0x1234abcd, 'clk_get'),
            }))
            res = vkm.verify(str(ko), [str(sym)])
            self.assertEqual(res['problems'], [])
            self.assertEqual(res['imported_crc_count'], 1)

    def test_crc_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            sym = self._write(td, 'Module.symvers',
                              '0xdeadbeef\tclk_get\tvmlinux\tEXPORT_SYMBOL\n')
            ko = self._write(td, 'm.ko', _elf({
                '.modinfo': _modinfo(('vermagic', 'modversions aarch64')),
                '__versions': _modversion(0x1234abcd, 'clk_get'),
            }))
            res = vkm.verify(str(ko), [str(sym)])
            self.assertTrue(any('CRC mismatch' in p for p in res['problems']))

    def test_missing_export_row_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            sym = self._write(td, 'Module.symvers', '')
            ko = self._write(td, 'm.ko', _elf({
                '.modinfo': _modinfo(('vermagic', 'modversions aarch64')),
                '__versions': _modversion(0x1, 'unknown_sym'),
            }))
            res = vkm.verify(str(ko), [str(sym)])
            self.assertTrue(any('unversioned import' in p for p in res['problems']))

    def test_missing_modversions_vermagic_fails(self):
        with tempfile.TemporaryDirectory() as td:
            sym = self._write(td, 'Module.symvers', '')
            ko = self._write(td, 'm.ko', _elf({
                '.modinfo': _modinfo(('vermagic', '4.14.253 SMP aarch64')),
                '__versions': _modversion(0x1, 'x'),
            }))
            res = vkm.verify(str(ko), [str(sym)])
            self.assertTrue(any('lacks modversions' in p for p in res['problems']))

    def test_wrong_elf_machine_fails(self):
        with tempfile.TemporaryDirectory() as td:
            sym = self._write(td, 'Module.symvers', '')
            blob = bytearray(_elf({'.modinfo': _modinfo(('vermagic', 'modversions')),
                                   '__versions': _modversion(1, 'x')}))
            struct.pack_into('<H', blob, 0x12, 62)  # x86_64
            ko = self._write(td, 'm.ko', bytes(blob))
            with self.assertRaises(SystemExit):
                vkm.verify(str(ko), [str(sym)])

    def test_real_built_modules_when_present(self):
        out = ROOT / 'kernel/s10plus/.build/out'
        cam = out / 'drivers/media/platform/s10-camera-v4l2'
        mux = out / 'drivers/mux'
        kos = sorted(cam.glob('*.ko'))
        if not kos:
            self.skipTest('no local kernel build output (CI/host without build)')
        symvers = [str(out / 'Module.symvers')]
        if (mux / 'Module.symvers').exists():
            symvers.append(str(mux / 'Module.symvers'))
        for ko in kos:
            res = vkm.verify(str(ko), symvers)
            self.assertEqual(res['problems'], [], ko.name)
            self.assertIn('modversions', res['vermagic'])


if __name__ == '__main__':
    unittest.main()
