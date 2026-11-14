#!/usr/bin/env python3
"""aop_dom.py OFF [...] – AOP-Stromdomänen (PMGR-mini 0x2_1028_0000 + OFF) einschalten wie AOP setState(id, 2) (root).
Tabelle AOP 0x106a750: Kennung 1/2/3 -> 0x18/0x20/0x28 (AOP-UARTs), 0x0a -> 0x30, 0x15 -> 0x38 (MCLK/Audio), 0x18 -> 0x48 (aop_cpu)."""
import mmap, os, struct, sys, time
# Wert: (reg & ~0x30f) | 0xf, warten bis Bit 7:4 = 0xf
fd = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
m = mmap.mmap(fd, 0x4000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0x210280000)
for off in [int(x, 0) for x in sys.argv[1:]]:
    v = struct.unpack_from("<I", m, off)[0]
    struct.pack_into("<I", m, off, (v & ~0x30f) | 0xf)
    for _ in range(100):
        n = struct.unpack_from("<I", m, off)[0]
        if (n >> 4) & 0xf == 0xf: break
        time.sleep(0.001)
    print(f"{0x210280000 + off:#x}: {v:#010x} -> {n:#010x}")
