import sys, struct
from capstone import *

DATA = open('/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd','rb').read()
TEXT_BASE, TEXT_SIZE = 0x275000, 0x4e7c08
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

targets = {'Unknown MeIf MsgId': 0xad30c, 'PE2MESEQ': 0xa47b6,
           'ChecksumDidntPass': 0xa47c5, 'MEIF_UNKNOWN_MSG': 0xa47f8,
           'meif_asic_message': 0xa4809, 'meif_event_report_msg': 0xa481c,
           'MEIF_DAC_MSG': 0xad2e7, 'MEIF_CONFIG_VALUES': 0xccd6c,
           'MEIF_ASIC_CFG': 0xccd83, 'ReliableAckReceived': 0xa4b5e,
           'SetRtc': 0xad2ba, 'meif_control_msg': 0xa8eed}

# linear sweep .text, track adrp per register
code = DATA[TEXT_BASE:TEXT_BASE+TEXT_SIZE]
adrp_reg = {}   # reg -> (pc, page)
hits = []
for i in md.disasm(code, TEXT_BASE):
    m = i.mnemonic
    if m == 'adrp':
        parts = i.op_str.split(', ')
        reg = parts[0]
        imm = int(parts[1].split('#')[1], 16) if '#' in parts[1] else int(parts[1])
        adrp_reg[reg] = (i.address, imm)
    elif m == 'add':
        parts = i.op_str.split(', ')
        if len(parts) == 3 and parts[0] != parts[1]:
            dst, a, b = parts
            if a in adrp_reg:
                pc, page = adrp_reg[a]
                try:
                    lo = int(b, 16) if b.startswith('#0x') else (int(b) if not b.startswith('#') else int(b[1:]))
                except ValueError:
                    continue
                addr = page + lo
                for name, t in targets.items():
                    if addr == t and i.address - pc < 40:
                        hits.append((i.address, name, hex(t)))
for h in hits:
    print("%x -> %s (%s)" % h)
