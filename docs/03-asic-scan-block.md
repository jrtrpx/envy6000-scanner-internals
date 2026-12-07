# ASIC scan block MMIO map

Data: [`../data/asic_scan_registers.csv`](../data/asic_scan_registers.csv) — 79 registers.

## Descriptor format (S)

The ASIC register map is carried as 12-byte records in read-only data,
big-endian:

| Offset | Size | Field |
| --- | --- | --- |
| `+00` | u32 | pointer to the name string |
| `+04` | u32 | physical MMIO address |
| `+08` | u32 | access width in the top byte (`0x04000000` = 4 bytes) |

Unlike the sensor tables these carry **absolute addresses**, not offsets from a
base, so the map is directly usable.

## Blocks (S)

| Base | Registers | Function |
| --- | --- | --- |
| `0x4007e000` | 12 | timing generator, illumination state machine readback |
| `0x40081000` | 7 | SCIF1 receiver |
| `0x40082000` | 12 | averaging, clamp control |
| `0x40083000` | 12 | SCIF0 receiver |
| `0x4008f000` | 35 | timing generator extensions, xgate control |
| `0x40091000` | 1 | LMW measurement readback |

For context, Linux-side peripherals on the same SoC sit nearby: the serial ports
at `0x401bc000`–`0x401bf000`, GPIO at `0x401b6000`, reset controller at
`0x40015000`. These are from the device tree, not from this table.

## Register groups (S)

**Timing generator** — `ScanTgSetup`, `ScanTgAssert`, `ScanTgHold`,
`ScanMinExp`, `ScanMaxExp`, `ScanTGControl`, `ScanPixelTime`,
`ScanTGStatusRd`, `ScanTGExpWindowMode`, `ScanTGNewPixelPeriods`,
`ScanTGXgateControl`, `ScanInterruptControl`.

**Clamp** — `ScanClampCh0..11Average`, `ScanClampCh0..11Offset`,
`ScanClampDarkAccShift`, `ScanClampControl`, `ScanClampChannelSelect`.
Twelve channels; a single-sided RGB scanner uses three.

**LMW** — `ScanLmw0ChEnable`, `ScanLmw1ChEnable`, and per-colour readbacks
`ScanLmw0RedDataRd`, `ScanLmw0GrnDataRd`, `ScanLmw0BluDataRd` and the Lmw1
equivalents. **(T)** A light-measurement window used for illumination feedback;
firmware settings `SC_FIRMS_LMW_FIND`, `SC_FIRMS_LMW_NUM_SAMPLES` and the
`SC_FIRMS_LMW_GAIN_ADJUST_*` family support this.

**SCIF** — per port: `Config`, `PacketsPerLine`, `SensorIdMap`, `ByteSync`,
`PacketErrorControl`, `ErrorFifoDataRd`, `ErrorFifoMask`, `ExpectedTestPattern`,
`CapturedTestPatternRd`, `TestPatternMismatchRd`, `ClockFilterDelays`,
`DataFilterDelays`. Shared: `ScanScifNewStart`, `ScanScifMergeLineCount`,
`ScanScifMergePadControl`, `ScanScifMergeIntStatusRd`, `ScanScifMergeIntMask`,
`ScanScifMergeClkSourceSel`, `ScanScifNewPixelLane`.

**(T)** `ExpectedTestPattern` / `CapturedTestPatternRd` /
`TestPatternMismatchRd` together with `REG_LVDS_TEST_PATTERN` on the sensor form
a built-in link integrity test. If the MICCI framing is ever recovered, this pair
is the cheapest way to prove a reimplemented link before attempting real pixels.

**(A)** Bit-level field definitions for the ASIC registers were not recovered.
The sensor-side tables carry fields; this table carries register granularity
only.
