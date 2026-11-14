#!/usr/bin/env python3
"""maggie_uart.py [UART] [PIN_TX] BYTE [...] – EXPERIMENT: Bytes über eine AOP-UART an Maggie senden (root, iPhone 7).
Nachbau des AOP-Mux-Dienstes („MUX UART SYS/PLAY“, AOP 0x1011100 ff.): Maggie wählt per UART-Byte die
Audioquelle (PLAY 0x06 = AP / 0x02, SYS 0x7e / 0x4e). Vorher: AOP-Domänen 1-3 an (tools/aop_dom.py 0x18 0x20 0x28),
sonst friert der Zugriff ein.
UART-Klasse der AOP-Firmware (vtbl 0x1077b04): Öffnen (0x105fd44) = Reg 0 |= 3, Reg 8 |= 7, Reg 4 Bit 3:2 = 1,
Reg 0xc &= ~0x11; Baudrate (0x105fc90): Takt NClk = 24 MHz (TLV „NClk“), OSR 13, bei > 999 999 Baud OSR 4,
Reg 0x28 = (Teiler − 1) | ((16 − OSR) << 16). Maggie-Dienst: 1 MBaud -> 0x000c0005.
Senden: Samsung-UART UTXH +0x20, Status UTRSTAT +0x10 (Bit 1 = Sendepuffer leer), Empfang URXH +0x24.
UART: 0/1/2 = 0x2_10cc_0000/4000/8000 (Standard 1). PIN_TX: AOP-GPIO, das auf Peripheriefunktion 1 gestellt wird
(AOP-GPIO 0x2_100f_0000 + Pin·4, Wert 0x78a20; Standard: keiner)."""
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
    print(f"  -> {b:#04x}  Status {r(0x10):#x}")
t0, rx = time.time(), []
while time.time() - t0 < 0.3:
    if r(0x10) & 1:
        rx.append(r(0x24) & 0xff)
    else:
        time.sleep(0.001)
print("empfangen:", bytes(rx).hex(" ") or "(nichts)", " Status", hex(r(0x10)), "FIFO", hex(r(0x18)))
