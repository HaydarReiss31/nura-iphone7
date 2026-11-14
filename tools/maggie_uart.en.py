#!/usr/bin/env python3
"""maggie_uart.en.py [UART] [PIN_TX] BYTE [...] – EXPERIMENT: send bytes to Maggie via an AOP UART (root, iPhone 7).
Re-creation of the AOP mux service ("MUX UART SYS/PLAY", AOP 0x1011100 ff.): Maggie selects the audio
source by a UART byte (PLAY 0x06 = AP / 0x02, SYS 0x7e / 0x4e). Prerequisite: AOP domains 1-3 on (tools/aop_dom.en.py 0x18 0x20 0x28),
otherwise the access freezes.
UART class of the AOP firmware (vtbl 0x1077b04): open (0x105fd44) = reg 0 |= 3, reg 8 |= 7, reg 4 bits 3:2 = 1,
reg 0xc &= ~0x11; baud rate (0x105fc90): clock NClk = 24 MHz (TLV "NClk"), OSR 13, above 999 999 baud OSR 4,
reg 0x28 = (divider − 1) | ((16 − OSR) << 16). Maggie service: 1 Mbaud -> 0x000c0005.
Send: Samsung UART UTXH +0x20, status UTRSTAT +0x10 (bit 1 = transmit buffer empty), receive URXH +0x24.
UART: 0/1/2 = 0x2_10cc_0000/4000/8000 (default 1). PIN_TX: AOP GPIO switched to peripheral function 1
(AOP GPIO 0x2_100f_0000 + pin·4, value 0x78a20; default: none)."""
import mmap, os, struct, sys, time

args = sys.argv[1:]
uart = int(os.environ.get("UART", "1"))
pin = os.environ.get("PIN_TX")
daten = bytes(int(x, 0) for x in args)
fd = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
m = mmap.mmap(fd, 0x4000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0x210cc0000 + uart * 0x4000)
r = lambda o: struct.unpack_from("<I", m, o)[0]
def w(o, v): struct.pack_into("<I", m, o, v)

if pin is not None:
    g = mmap.mmap(fd, 0x4000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0x2100f0000)
    p = int(pin, 0)
    alt = struct.unpack_from("<I", g, p * 4)[0]
    struct.pack_into("<I", g, p * 4, 0x78a20)
    print(f"AOP-GPIO {p}: {alt:#x} -> {struct.unpack_from('<I', g, p * 4)[0]:#x}")

w(0x00, r(0x00) | 3)
w(0x08, r(0x08) | 7)
w(0x04, (r(0x04) & ~0xf) | 0x5)
w(0x0c, r(0x0c) & ~0x11)
w(0x28, 0x000c0005)
print("UART", uart, "Reg:", " ".join(f"{r(o):08x}" for o in range(0, 0x40, 4)))
for b in daten:
    for _ in range(1000):
        if r(0x10) & 2: break
        time.sleep(0.0001)
    w(0x20, b)
    print(f"  -> {b:#04x}  status {r(0x10):#x}")
t0, rx = time.time(), []
while time.time() - t0 < 0.3:
    if r(0x10) & 1:
        rx.append(r(0x24) & 0xff)
    else:
        time.sleep(0.001)
print("received:", bytes(rx).hex(" ") or "(nothing)", " status", hex(r(0x10)), "FIFO", hex(r(0x18)))
