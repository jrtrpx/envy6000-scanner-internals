#!/usr/bin/env python3
"""Find 32-bit big-endian words equal to given values: pointer references.

    python3 xref.py <image.elf> <hex-value> [...]

This is how the descriptor tables were located: take a string's address, find
every word in initialised data equal to it, and look at the bytes around the
hit.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soxread import Elf                                      # noqa: E402


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    e = Elf(sys.argv[1])
    targets = {int(a, 16) for a in sys.argv[2:]}
    hits = 0
    for nm, typ, flags, va, off, size in e.secs:
        if typ == 8 or not size:
            continue
        for addr, w in e.words(nm):
            if w in targets:
                hits += 1
                print(f'{addr:08x}\t{nm}\t-> 0x{w:08x}')
    if not hits:
        print('no references found')


if __name__ == '__main__':
    main()
