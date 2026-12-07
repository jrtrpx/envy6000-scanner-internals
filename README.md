# HP ENVY 6000 — scanner subsystem, recovered from firmware

Register maps, architecture notes and tooling for the scanner subsystem of the
HP ENVY 6000 / 6400 / DeskJet 6000 family (HP internal platform codename
**Vasari**, SoC `hp,pf53_vr`).

Everything here was derived by **static analysis of firmware the device owner
already had**, on their own hardware. No firmware, no extracted binaries and no
HP code are redistributed in this repository — only facts derived from them, in
tables written from scratch, plus the tools that produced those tables.

The headline finding, and the reason this repository exists:

> **The contact image sensor in these printers is not an analogue CIS module.**
> It is a digital sensor module with an integrated three-channel analogue front
> end, an integrated ADC and programmable LED current drivers. It is configured
> over a 16-bit register bus (HP calls it *MICCI*) and returns packetised serial
> data that a receiver block in the ASIC (*SCIF*) deserialises.

If you are holding one of these sensor bars and planning to drive it with an
AD9826 or a microcontroller ADC, stop. There is no analogue video output pin.

---

## Why this is published

Several people have independently tried to get write access to this printer
family and concluded it is not available. That conclusion is correct, and the
evidence for it is in [`docs/05-negative-results.md`](docs/05-negative-results.md).
Negative results are rarely written down, so people keep re-deriving them.

What *is* reusable is the hardware description underneath: the sensor register
maps, the ASIC memory map and the system architecture. Those took weeks to
recover and would otherwise be lost.

## What is new here

| | |
| --- | --- |
| **856** register and field definitions | three sensor generations, with addresses, bit positions and widths |
| **79** ASIC scan-block registers | physical MMIO addresses, six blocks, `0x4007e000`–`0x40091000` |
| **195** named firmware settings | defaults and valid ranges |
| **380** debug commands in 18 tables | names and handler addresses, compiled into the shipping firmware; 68 of them are the scanner driver's |
| architecture | the MICCI/SCIF split, the LED state machine, the servo feedback path |
| **34** debug header pads | measured, with three serial transmit pads and one receive pad identified |
| **6** NAND partitions | offsets, sizes and labels, with the flash part and its geometry |
| update path | the applicability whitelist format, and the line between client-side policy and device-enforced signing |

## Contents

```
data/     decoded tables (CSV, semicolon-separated, UTF-8 BOM)
docs/     architecture, method, negative results
tools/    the scripts that produced the tables
```

- [`docs/01-architecture.md`](docs/01-architecture.md) — how the scan path is
  put together, and what that means if you want to reuse the sensor bar
- [`docs/02-sensor-registers.md`](docs/02-sensor-registers.md) — the sensor-side
  register maps and the descriptor format they were decoded from
- [`docs/03-asic-scan-block.md`](docs/03-asic-scan-block.md) — the ASIC-side MMIO map
- [`docs/04-debug-interface.md`](docs/04-debug-interface.md) — the built-in
  scanner debug command table, and why it is probably not reachable
- [`docs/05-negative-results.md`](docs/05-negative-results.md) — what does not work
- [`docs/06-method.md`](docs/06-method.md) — how to reproduce all of it
- [`docs/07-debug-header.md`](docs/07-debug-header.md) — the J1 debug header:
  pad measurements, three transmit pads and the console receive line
- [`docs/08-board-and-flash.md`](docs/08-board-and-flash.md) — board components,
  NAND geometry and partition layout, and an honest account of the NAND route
- [`docs/09-update-path-and-downgrade.md`](docs/09-update-path-and-downgrade.md)
  — the two independent gates on the update path, why only one of them is a real
  barrier, and why a "successful" update message proves nothing

## Confidence marking

Every claim carries one of these. The marking applies to the specific claim, not
to everything around it.

| Mark | Meaning |
| --- | --- |
| **V** | verified by measurement on hardware, or read directly from device output |
| **S** | static analysis finding: read out of the firmware image, not observed running |
| **T** | interpretation, reasoned from S or V but not itself established |
| **A** | open, unverified |

Most of this repository is **S**. Nothing in it has been confirmed against a
running scan cycle, because the device that produced it could no longer scan.

## Scope and limits

The analysed firmware was one version on one unit. Register maps are from that
image; which of the three sensor variants applies to a given printer is **A**
and must be settled by reading `REG_CHIP_ID` from the sensor.

The MICCI bus framing and the SCIF line rate were **not** recovered. Those are
the two facts that would make the sensor bar independently usable, and both are
still open. See [`docs/01-architecture.md`](docs/01-architecture.md).

## What is deliberately absent

No firmware images, no unpacked root filesystem, no extracted libraries, no
reconstructed ELF, no HP source or decompiler output. Reverse engineering for
interoperability is one thing; redistributing the vendor's code is another, and
this repository does not do the second. The tools here operate on an image you
supply yourself, from your own device.

Also absent: anything that could identify the device or its owner. See
[`SANITISATION.md`](SANITISATION.md) for the checklist that was applied.

## Licence

Tables and documentation: CC0-1.0. Tools: MIT. Neither covers anything owned by
HP Inc.; see [`LICENSE`](LICENSE) and [`NOTICE.md`](NOTICE.md).
