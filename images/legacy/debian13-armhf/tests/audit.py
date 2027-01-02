import os
import sys

for directory, _, files in os.walk(sys.argv[1]):
    for name in files:
        path = os.path.join(directory, name)
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        with open(path, 'rb') as binary:
            header = binary.read(52)
        if header.startswith(b'\x7fELF'):
            if len(header) != 52 or header[4:6] != b'\x01\x01' or header[18:20] != b'\x28\x00':
                sys.exit('Unexpected ELF ' + path)
            if int.from_bytes(header[36:40], 'little') & 0x200:
                sys.exit('Soft float ' + path)
