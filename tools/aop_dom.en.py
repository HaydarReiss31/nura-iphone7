#!/usr/bin/env python3
"""aop_dom.en.py OFF [...] – switch on AOP power domains (PMGR-mini 0x2_1028_0000 + OFF) like AOP setState(id, 2) (root).
Table AOP 0x106a750: ID 1/2/3 -> 0x18/0x20/0x28 (AOP UARTs), 0x0a -> 0x30, 0x15 -> 0x38 (MCLK/audio), 0x18 -> 0x48 (aop_cpu)."""
import mmap, os, struct, sys, time
# value: (reg & ~0x30f) | 0xf, wait until bits 7:4 = 0xf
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
