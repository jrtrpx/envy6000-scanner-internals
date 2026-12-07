#!/usr/bin/env python3
"""Reader for an ARM BE8 RTOS analysis ELF.

Big-endian data, little-endian instruction encoding. This module only reads
data; it never executes anything from the image.

Usage:
    soxread.py <elf> sections
    soxread.py <elf> desc <addr-hex> [...]     module descriptors
    soxread.py <elf> u32  <addr-hex> [...]
    soxread.py <elf> str  <addr-hex> [...]
    soxread.py <elf> hex  <addr-hex> [len]
"""
import struct
import sys

SHT_NOBITS = 8


class Elf:
    def __init__(self, path):
        with open(path, 'rb') as fh:
            self.b = fh.read()
        if self.b[:7] != b'\x7fELF\x01\x02\x01':
            raise SystemExit('not a 32-bit big-endian ELF')
        h = struct.unpack_from('>16sHHIIIIIHHHHHH', self.b)
        shoff, shentsize, shnum, shstrndx = h[6], h[11], h[12], h[13]
        raw = [struct.unpack_from('>10I', self.b, shoff + i * shentsize)
               for i in range(shnum)]
        strtab = raw[shstrndx]
        names = self.b[strtab[4]:strtab[4] + strtab[5]]
        # (name, type, flags, vaddr, offset, size)
        self.secs = [(names[s[0]:].split(b'\0', 1)[0].decode(),
                      s[1], s[2], s[3], s[4], s[5]) for s in raw]

    def read(self, addr, n):
        for nm, typ, flags, va, off, size in self.secs:
            if typ == SHT_NOBITS or size == 0:
                continue
            if va <= addr < va + size:
                take = min(n, va + size - addr)
                o = off + (addr - va)
                return self.b[o:o + take]
        return b''

    def section_of(self, addr):
        for nm, typ, flags, va, off, size in self.secs:
            if size and va <= addr < va + size:
                return nm
        return None

    def u32(self, addr):
        d = self.read(addr, 4)
        return struct.unpack('>I', d)[0] if len(d) == 4 else None

    def u16(self, addr):
        d = self.read(addr, 2)
        return struct.unpack('>H', d)[0] if len(d) == 2 else None

    def cstr(self, addr, limit=200):
        d = self.read(addr, limit)
        return d.split(b'\0', 1)[0].decode('utf-8', 'replace') if d else None

    def words(self, name='.rodata'):
        """Yield (vaddr, word) for every aligned big-endian u32 in a section."""
        for nm, typ, flags, va, off, size in self.secs:
            if typ == SHT_NOBITS or not size or nm != name:
                continue
            blob = self.b[off:off + size]
            n = len(blob) // 4
            for i, w in enumerate(struct.unpack('>' + str(n) + 'I',
                                                blob[:n * 4])):
                yield va + i * 4, w


# Module descriptor: 76 bytes, see docs/06-method.md
DESC_FIELDS = [
    ('module_id16', 0x00, 2), ('reserved02', 0x02, 2),
    ('task_records', 0x04, 4), ('task_count', 0x08, 4),
    ('offers', 0x0c, 4), ('offer_count', 0x10, 4),
    ('dependencies', 0x14, 4), ('dependency_count', 0x18, 4),
    ('primary_getter', 0x1c, 4), ('module_type', 0x20, 4),
    ('name_ptr', 0x24, 4),
    ('group4', 0x28, 4), ('group4_count', 0x2c, 4),
    ('group5', 0x30, 4), ('group5_count', 0x34, 4),
    ('group6', 0x38, 4), ('group6_count', 0x3c, 4),
    ('group7', 0x40, 4), ('group7_count', 0x44, 4),
    ('secondary_getter', 0x48, 4),
]


def describe(e, addr):
    d = {nm: (e.u16(addr + off) if sz == 2 else e.u32(addr + off))
         for nm, off, sz in DESC_FIELDS}
    d['name'] = e.cstr(d['name_ptr']) if d['name_ptr'] else None
    return d


def print_desc(e, addr):
    d = describe(e, addr)
    print(f"--- 0x{addr:08x}  name={d['name']!r} id=0x{d['module_id16']:04x} "
          f"type={d['module_type']}")
    for nm, off, sz in DESC_FIELDS:
        v = d[nm]
        if v:
            print(f"    +{off:02x} {nm:<18} 0x{v:08x}")
    if d['task_records'] and d['task_count']:
        print(f"    tasks ({d['task_count']}):")
        for i in range(d['task_count']):
            a = d['task_records'] + i * 20
            w = [e.u32(a + k * 4) for k in range(5)]
            s = e.cstr(w[1]) if w[1] and e.section_of(w[1]) else None
            print(f"      [{i}] key=0x{w[0]:08x} "
                  f"{repr(s) + ' ' if s else ''}stack=0x{w[2]:x} "
                  f"entry=0x{w[3]:08x} prio=0x{w[4]:08x}")
    for label, ptr, cnt in (('offers', d['offers'], d['offer_count']),
                            ('deps', d['dependencies'],
                             d['dependency_count'])):
        if ptr and cnt:
            print(f"    {label} ({cnt}):")
            for i in range(cnt):
                a = ptr + i * 24
                w = [e.u32(a + k * 4) for k in range(6)]
                if w[0] is None:
                    break
                print(f"      [{i}] owner=0x{w[1]:08x} iface=0x{w[2]:08x} "
                      f"kind=0x{w[3]:08x} sel=0x{w[4]:08x}")


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    e, cmd = Elf(sys.argv[1]), sys.argv[2]
    args = sys.argv[3:]
    if cmd == 'sections':
        for nm, typ, flags, va, off, size in e.secs:
            if size:
                print(f"{nm:<22} va=0x{va:08x} size=0x{size:06x} type={typ}")
    elif cmd == 'desc':
        for a in args:
            print_desc(e, int(a, 16))
    elif cmd == 'u32':
        for a in args:
            v = e.u32(int(a, 16))
            print(f"0x{int(a, 16):08x} = "
                  + (f"0x{v:08x} ({v})" if v is not None else "<unmapped>"))
    elif cmd == 'str':
        for a in args:
            print(f"0x{int(a, 16):08x} = {e.cstr(int(a, 16))!r}")
    elif cmd == 'hex':
        a = int(args[0], 16)
        n = int(args[1], 0) if len(args) > 1 else 0x80
        d = e.read(a, n)
        for i in range(0, len(d), 16):
            c = d[i:i + 16]
            print(f"{a+i:08x}  {' '.join(f'{x:02x}' for x in c):<47}  "
                  + ''.join(chr(x) if 32 <= x < 127 else '.' for x in c))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
