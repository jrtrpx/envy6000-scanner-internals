#!/usr/bin/env python3
"""Decode every scanner table from an ARM BE8 RTOS analysis ELF.

    python3 extract_all.py <image.elf> <output-dir>

Writes four semicolon-separated UTF-8 BOM CSV files:
    sensor_registers.csv     sensor register and field definitions
    asic_scan_registers.csv  ASIC scan block MMIO map
    debug_commands.csv     scanner driver debug command table
    firmware_settings.csv    named scanner settings with defaults and ranges

Nothing from the image is executed. Addresses printed are link addresses from
the image you supply; they will differ between firmware versions.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soxread import Elf                                      # noqa: E402

RODATA_LO, RODATA_HI = None, None        # filled from the ELF at run time


def _rodata_bounds(e):
    for nm, typ, flags, va, off, size in e.secs:
        if nm == '.rodata' and size:
            return va, va + size
    raise SystemExit('.rodata not found')


def _name_at(e, ptr, prefixes=None, limit=64):
    if not (RODATA_LO <= ptr < RODATA_HI):
        return None
    s = e.cstr(ptr, limit)
    if not s or len(s) < 3:
        return None
    if prefixes and not s.startswith(prefixes):
        return None
    return s


def sensor_registers(e):
    """20-byte records: index, name, parent index, encoded, flag."""
    recs = []
    words = list(e.words('.rodata'))
    for i in range(len(words) - 4):
        nptr = words[i + 1][1]
        s = _name_at(e, nptr, ('REG_', 'FIELD_'))
        if not s:
            continue
        enc = words[i + 3][1]
        if enc & 0xff:
            continue
        width = (enc >> 24) & 0xff
        if not 1 <= width <= 32:
            continue
        recs.append((words[i][0], words[i][1], s, words[i + 2][1], enc))
    tables, cur = [], []
    for r in recs:
        if cur and r[0] - cur[-1][0] == 20:
            cur.append(r)
        else:
            if len(cur) > 10:
                tables.append(cur)
            cur = [r]
    if len(cur) > 10:
        tables.append(cur)
    rows = []
    for ti, t in enumerate(tables, 1):
        by_idx = {r[1]: r for r in t}
        for addr, idx, s, parent, enc in t:
            p = by_idx.get(parent)
            rows.append([ti, f'0x{t[0][0]:08x}', f'0x{addr:08x}', idx,
                         'REG' if parent == 0 else 'FIELD',
                         f'0x{(enc >> 8) & 0xff:02x}', (enc >> 16) & 0xff,
                         (enc >> 24) & 0xff, s, p[2] if p else ''])
    return (['table', 'table_addr', 'record_addr', 'index', 'kind',
             'register', 'bit', 'width', 'name', 'parent'], rows)


def asic_registers(e):
    """12-byte records: name pointer, MMIO address, width in top byte."""
    rows, words = [], list(e.words('.rodata'))
    for i in range(len(words) - 2):
        s = _name_at(e, words[i][1])
        if not s or not s[0].isalpha():
            continue
        addr, szw = words[i + 1][1], words[i + 2][1]
        if not (0x40000000 <= addr < 0x40200000) or szw & 0x00ffffff:
            continue
        sz = (szw >> 24) & 0xff
        if sz not in (1, 2, 4, 8):
            continue
        rows.append([f'0x{words[i][0]:08x}', f'0x{addr:08x}', sz, s])
    rows.sort(key=lambda r: int(r[1], 16))
    return ['record_addr', 'mmio_addr', 'bytes', 'name'], rows


_CMD_OK = set('abcdefghijklmnopqrstuvwxyz'
              'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.')


def command_table(e):
    """16-byte records: pad, name pointer, pad, handler.

    Only contiguous runs are kept: a genuine dispatch table is a solid block,
    while isolated matches are coincidence.
    """
    hits = []
    for addr, w in e.words('.rodata'):
        if addr % 4:
            continue
        nptr, h = e.u32(addr + 4), e.u32(addr + 12)
        if not nptr or not h or h & 1 == 0:
            continue
        if e.section_of(nptr) != '.rodata' or e.section_of(h) != '.text':
            continue
        s = _name_at(e, nptr, limit=32)
        if not s or not 2 <= len(s) <= 24 or not set(s) <= _CMD_OK:
            continue
        hits.append((addr, s, h))
    runs, cur = [], []
    for x in hits:
        if cur and x[0] - cur[-1][0] == 16:
            cur.append(x)
        else:
            if len(cur) >= 8:
                runs.append(cur)
            cur = [x]
    if len(cur) >= 8:
        runs.append(cur)
    rows = []
    for ri, run in enumerate(runs, 1):
        for addr, s, h in run:
            rows.append([ri, f'0x{addr:08x}', s, f'0x{h & ~1:08x}',
                         'Thumb' if h & 1 else 'ARM'])
    return ['table', 'record_addr', 'command', 'handler', 'mode'], rows


def firmware_settings(e):
    """20-byte records: type, name, default, min, max (signed)."""
    def sgn(v):
        return v - (1 << 32) if v >= 1 << 31 else v
    rows, words = [], list(e.words('.rodata'))
    for i in range(len(words) - 4):
        s = _name_at(e, words[i + 1][1], ('SC_FIRMS_',))
        if not s:
            continue
        rows.append([f'0x{words[i][0]:08x}', s, words[i][1],
                     sgn(words[i + 2][1]), sgn(words[i + 3][1]),
                     sgn(words[i + 4][1])])
    return ['record_addr', 'setting', 'type', 'default', 'min', 'max'], rows


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(header)
        w.writerows(rows)
    print(f'{os.path.basename(path):<26} {len(rows)} rows')


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    elf_path, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    e = Elf(elf_path)
    global RODATA_LO, RODATA_HI
    RODATA_LO, RODATA_HI = _rodata_bounds(e)
    for name, fn in (('sensor_registers.csv', sensor_registers),
                     ('asic_scan_registers.csv', asic_registers),
                     ('debug_commands.csv', command_table),
                     ('firmware_settings.csv', firmware_settings)):
        header, rows = fn(e)
        write_csv(os.path.join(outdir, name), header, rows)


if __name__ == '__main__':
    main()
