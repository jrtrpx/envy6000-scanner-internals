# Method

How the tables in `data/` were produced, so that the work can be checked or
repeated on another firmware version.

## Prerequisites you must supply yourself

An RTOS image extracted from a firmware package for your own device, rebuilt
into an ELF for analysis. Nothing of that kind is distributed here. The target
is the SOX real-time image, not the Linux root filesystem: the scanner driver
lives on the RTOS side.

The ELF used for this work was **ARM, 32-bit, EABI5, BE8**: big-endian data with
little-endian instruction encoding. This matters. A disassembler set to plain
big-endian or plain little-endian ARM will produce nonsense. In Ghidra the
language is `ARM:LEBE:32:v7LEInstruction`; with LLVM, `llvm-objdump` reads the
BE8 flag from the ELF header and needs `--triple=thumbv7` or `--triple=armv7`
chosen per function, because the image mixes both instruction sets.

## Finding the tables

All three table families were found the same way, and the method generalises:

1. Dump printable strings from read-only sections with their virtual addresses.
2. Filter for a naming convention — `REG_`, `FIELD_`, `Scan`, `SC_FIRMS_`.
3. Search initialised sections for 32-bit big-endian words equal to those string
   addresses. Those are the descriptor records referencing the names.
4. Examine the bytes around one hit to infer the record layout, then confirm the
   stride by checking that consecutive records all resolve to sensible names.
5. Walk the table forwards and backwards from a known-good record until the
   pattern breaks.

Step 4 is where care is needed. The first layout guess for the sensor tables was
off by one word, which produced a plausible-looking but wrong decoding where
field widths landed in the parent-index slot. The check that caught it: a field's
decoded register address must equal the address of the register its parent index
points at. When that invariant held for every record, the layout was right.

## Tools

In [`../tools/`](../tools/):

- `soxread.py` — ELF section reader with virtual-address lookup, big-endian
  accessors, C-string reads and a module descriptor dumper. Also a command-line
  tool: `sections`, `desc`, `u32`, `str`, `hex`
- `xref.py` — finds 32-bit big-endian words equal to given values, which is how
  pointer references are located
- `extract_all.py` — decodes all four table families and writes `data/`
- `check_leaks.py` — scans the tree for identifiers before publishing

All are plain Python 3 with no dependencies, and none of them execute anything
from the image. Run them against your own ELF:

```
python3 tools/extract_all.py /path/to/your-image.elf out/
```

## Module registry

The RTOS uses a module registry that is worth knowing about independently of the
scanner, because it makes the whole image navigable. Each module has a 76-byte
descriptor:

| Offset | Field |
| --- | --- |
| `+00` | module id (u16) |
| `+04` / `+08` | task records pointer / count |
| `+0c` / `+10` | interface offers pointer / count |
| `+14` / `+18` | dependencies pointer / count |
| `+1c` | primary getter |
| `+20` | module type |
| `+24` | name pointer |
| `+28` … `+44` | four further pointer/count group pairs |
| `+48` | secondary getter |

Task records are 20 bytes: key, name or argument pointer, stack size, unknown,
priority. Offers and dependencies are 24 bytes each and carry an interface id
that the two sides match on.

With the name pointer resolved, every module in the image is identifiable by
name — which is how `lib_scan_hw`, `scan_hw_mgr`, `hw_micci2`, `hw_quad_decoder`
and the rest were located rather than guessed.

## What was not done

No emulation, no dynamic analysis, no runtime memory inspection. Nothing here was
observed executing. Where a claim depends on runtime behaviour it is marked
**(T)** or **(A)**, not **(S)**.
