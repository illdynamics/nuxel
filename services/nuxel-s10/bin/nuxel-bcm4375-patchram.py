#!/usr/bin/env python3
"""Nuxel S10+ BCM4375 patchram loader (recovered handset helper).

The handset implementation was recovered from /usr/lib/nuxel and its exact
hash was verified before integration.  It speaks the Broadcom HCI H4 command
protocol only: controller reset, Broadcom download-minidriver command
(0xFC2E), the verified BCM4375 HCD records, and a final reset.  It never
guesses GPIOs, baud parameters, or firmware contents.

A2DP throughput: the Samsung BT UART (ttySAC1) comes out of reset at the
115200 baud patchram speed.  A2DP SBC stereo needs ~24-43 KB/s while 115200
8N1 carries 11.5 KB/s, so the controller starves the link (audible "sped up"
stutter every 1-2 s).  After the HCD download the controller accepts the
Broadcom HCI "update UART baud rate" command (0xFC18, payload
`struct { le16 zero; le32 baud_rate; }`, from the upstream kernel's
drivers/bluetooth/hci_bcm.c bcm_set_baudrate).  We send it, wait for the
command-complete at the OLD speed (the controller answers before it switches),
then set the host tty to the new speed.  The H4 line discipline is attached
afterwards at the new speed by btattach (-S).
"""
import os
import termios
import time
import select
import struct

HCD = os.environ.get("NUXEL_BT_HCD", "/lib/firmware/BCM4375B1.hcd")
TTY = os.environ.get("NUXEL_BT_TTY", "/dev/ttySAC1")
# Operational UART speed, matching what the kernel's bcm_set_baudrate would ask
# for.  3000000 is the Broadcom default max speed for the BCM4375 UART.
# 115200 disables the switch (stays at the patchram speed).
BAUD = int(os.environ.get("NUXEL_BT_BAUD", "3000000") or "0")
PATCH_BAUD = 115200
HCI_BRCM_SET_BAUD_RATE = 0xFC18
# struct bcm_update_uart_baud_rate { __le16 zero; __le32 baud_rate; } __packed;
HCI_BRCM_SET_BAUD_RATE_PAYLOAD = "<HI"

# termios speed constants: Python exposes the numeric baud on Linux, but other
# builds expose the glibc Bxxx value.  Map numeric baud -> termios constant.
_BAUD_CONST = {}
for _name in dir(termios):
    if _name.startswith("B") and _name[1:].isdigit():
        _BAUD_CONST[int(_name[1:])] = getattr(termios, _name)


def _speed_const(baud):
    if baud in _BAUD_CONST:
        return _BAUD_CONST[baud]
    # Fall back to the glibc numeric value; termios.cfsetispeed() uses the
    # Bxxx encoded value, so 3000000 is accepted directly on aarch64 glibc.
    return baud


def open_tty(baud=PATCH_BAUD):
    fd = os.open(TTY, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = termios.IGNBRK
    a[1] = 0
    a[2] = termios.CLOCAL | termios.CREAD | termios.CS8 | termios.CRTSCTS
    a[3] = 0
    speed = _speed_const(baud)
    a[4] = speed
    a[5] = speed
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIFLUSH | termios.TCOFLUSH)
    return fd


def send_cmd(fd, opcode, payload=b""):
    pkt = bytes([0x01]) + struct.pack("<H", opcode) + bytes([len(payload)]) + payload
    os.write(fd, pkt)


def read_events(fd, opcode, timeout=3.0):
    buf = b""
    end = time.time() + timeout
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.1)
        if r:
            try:
                c = os.read(fd, 8192)
            except BlockingIOError:
                c = b""
            if c:
                buf += c
        while len(buf) >= 3 and buf[0] == 0x04:
            ev = buf[1]
            ln = buf[2]
            if len(buf) < 3 + ln:
                break
            data = buf[3:3 + ln]
            buf = buf[3 + ln:]
            if ev == 0x0E and len(data) >= 3:
                op = struct.unpack("<H", data[1:3])[0]
                if op == opcode:
                    return 0, data[3:]
        if buf and buf[0] != 0x04:
            buf = buf[1:]
    return -1, buf


def set_baud(fd, baud):
    """Ask the controller to switch its UART to `baud`, then switch the host.

    The command-complete event is sent by the controller at the OLD speed
    before the switch takes effect (upstream hci_bcm.c: __hci_cmd_sync() then
    host_set_baudrate()).  We therefore read the completion first.
    """
    if baud == PATCH_BAUD:
        return 0
    payload = struct.pack(HCI_BRCM_SET_BAUD_RATE_PAYLOAD, 0, baud)
    send_cmd(fd, HCI_BRCM_SET_BAUD_RATE, payload)
    rc, data = read_events(fd, HCI_BRCM_SET_BAUD_RATE, 3)
    if rc != 0:
        print("baud_switch", baud, "rc", rc, "failed", flush=True)
        return rc
    try:
        a = termios.tcgetattr(fd)
        speed = _speed_const(baud)
        a[4] = speed
        a[5] = speed
        termios.tcsetattr(fd, termios.TCSANOW, a)
    except termios.error as exc:
        print("baud_switch host", baud, "termios_error", exc, flush=True)
        return -1
    print("baud_switch", baud, "ok", flush=True)
    return 0


def main():
    fd = open_tty(PATCH_BAUD)
    time.sleep(0.2)
    send_cmd(fd, 0x0C03)
    rc, data = read_events(fd, 0x0C03, 3)
    print("reset", rc, data.hex() if isinstance(data, bytes) else data, flush=True)
    send_cmd(fd, 0xFC2E)
    rc, data = read_events(fd, 0xFC2E, 3)
    print("download_minidrv", rc, data.hex() if isinstance(data, bytes) else data, flush=True)
    time.sleep(0.05)
    d = open(HCD, "rb").read()
    i = 0
    ok = 0
    fail = 0
    t0 = time.time()
    while i + 3 <= len(d):
        op = struct.unpack("<H", d[i:i + 2])[0]
        plen = d[i + 2]
        payload = d[i + 3:i + 3 + plen]
        i += 3 + plen
        send_cmd(fd, op, payload)
        rc, data = read_events(fd, op, 3)
        if rc == 0:
            ok += 1
        else:
            fail += 1
            print("FAIL", ok + fail, "op", hex(op), "rc", rc, flush=True)
            if fail > 8:
                break
        if (ok + fail) % 200 == 0:
            print("progress", ok + fail, "ok", ok, "fail", fail, flush=True)
    print("patchram_done ok", ok, "fail", fail, "elapsed", round(time.time() - t0, 2), flush=True)
    time.sleep(0.25)
    send_cmd(fd, 0x0C03)
    rc, data = read_events(fd, 0x0C03, 3)
    print("final_reset", rc, data.hex() if isinstance(data, bytes) else data, flush=True)
    rc = set_baud(fd, BAUD)
    effective = BAUD if rc == 0 else PATCH_BAUD
    if rc != 0:
        # Stay at patchram speed: btattach will be told the same speed.
        print("baud_switch_skipped", flush=True)
    eff_path = os.environ.get("NUXEL_BT_EFFECTIVE_BAUD_FILE")
    if eff_path:
        try:
            with open(eff_path, "w", encoding="utf-8") as fh:
                fh.write("%d\n" % effective)
        except OSError as exc:
            print("baud_switch effective_file_error", exc, flush=True)
    os.close(fd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
