# Scan path architecture

## Summary

The scan path has three stages, not the two that an analogue CIS design would
have.

```
  ┌─────────────────────────┐
  │  CIS sensor module      │   sensor dice · 3-channel AFE · ADC
  │                         │   LED current drivers · timing generator
  └───────┬─────────┬───────┘
          │         │
   MICCI  │         │  packetised serial data
   16-bit │         │  (LVDS-capable; see REG_LVDS_*)
  config  │         │
          ▼         ▼
  ┌─────────────────────────┐
  │  ASIC (Marvell 88PA)    │   SCIF0/SCIF1 deserialiser
  │                         │   clamp · averaging · LMW
  └───────────┬─────────────┘
              │
              ▼
        DMA → RTOS (SOX)
```

**(S)** The sensor module carries its own analogue front end. `REG_ANALOG_CONFIG`
(table 2, address `0x60`) has fields `VID1_EN`, `VID2_EN`, `VID3_EN`,
`FIELD_BIT_DEPTH`, `FIELD_ADC_SEQ` and `FIELD_CCD_MODE`. Per-channel gain and
offset live in `REG_CH1_PGA`, `REG_CH2_PGA`, `REG_CH3_PGA` (`0x61`–`0x63`), each
splitting into `FIELD_CHn_PGA` and `FIELD_CHn_DAC`. Reset-level clamping is
`REG_RLC_CONFIG` (`0x64`).

**(S)** Correlated double sampling happens inside the module. The scanner debug
command table includes `cdsmode`, and the sensor timing registers include the
sample-point pairs `REG_VSMP_EDGE_1/2` and `REG_BSMP_EDGE_1/2` that CDS needs.

**(T)** Consequently there is no analogue video output on the module connector,
and an external AFE such as an AD9826 has nothing to connect to.

## MICCI — the configuration bus

**(S)** Register access to the sensor goes over a bus HP calls MICCI. Evidence:

- SOX module `hw_micci2`, id `0x04eb`, descriptor `0xe636789c`
- clock domain string `CLOCKSYS_DASIC_MICCI2`
- sensor-side status register `REG_MICCI_STATUS` with `FIELD_LAST_MICCI_ERR`
  and `FIELD_CLR_LAST_MICCI_ERR`
- error identifiers `SC_ERROR_MICCI2` and `SC_ERROR_MICCI2_BACKSIDE`
- `REG_MICCI_XG_TRIGGER` with fields `MICCI_XG_TRIG`, `MICCI_XG_TRIG_LTH`,
  `MICCI_XG_TRIG_IGNORE`, `MICCI_XG_TRIG_QUEUE_LTH`, `FIELD_MICCI_XG_COUNT`

**(T)** The transfer-gate trigger being reachable over the same bus suggests
MICCI carries both register traffic and per-line timing events, not configuration
alone.

**(A) The physical framing, clock polarity, word order and pin count of MICCI
were not recovered.** This is the single largest gap in this repository. The
register semantics are known; how to put a register write on the wire is not.

## SCIF — the receiver

**(S)** The ASIC deserialises a packetised stream. Per-port registers:

| Register | Purpose |
| --- | --- |
| `ScanScif0Config` | port configuration |
| `ScanScif0PacketsPerLine` | packets making up one scan line |
| `ScanScif0SensorIdMap` | mapping of sensor ids to lanes |
| `ScanScif0ByteSync` | byte framing |
| `ScanScif0PacketErrorControl` | error handling |
| `ScanScif0ExpectedTestPattern` | built-in link test |
| `ScanScif0ClockFilterDelays` | clock deskew |
| `ScanScif0DataFilterDelays` | data deskew |

The same set exists for SCIF1, plus `ScanScifMergeLineCount`,
`ScanScifMergeClkSourceSel` and `ScanScifNewPixelLane` for combining two ports.

**(S)** Twelve clamp channels exist (`ScanClampCh0..11Average` / `Offset`), so
the block is dimensioned for duplex or multi-die sensors. A single-sided platen
scanner uses SCIF0 and three channels.

**(S)** On the sensor side, `REG_LVDS_CONFIG`, `REG_LVDS_PACKETIZER`
(`FIELD_PACKET_SIZE`, `FIELD_FULL_SCAN_LINE`) and `REG_LVDS_TEST_PATTERN` are
present in all three variants; variant 3 adds `REG_LVDS_DRIVER_CONFIG`. Firmware
settings include `SC_FIRMS_DASHER_LVDS_PREEMPHASIS`.

**(A) The line rate was not determined.** It decides whether a soft
deserialiser on a microcontroller is viable or whether an FPGA or a dedicated
deserialiser is required.

## Illumination

**(S)** Illumination is a hardware state machine with seven programmable states.
Each state *n* has:

- `REG_LED_STATEn_CNTL` — `FIELD_STATEn_MUX` (which LED channel),
  `FIELD_STATEn_COARSE_IDAC` and `FIELD_STATEn_FINE_IDAC` (drive current),
  `FIELD_STATEn_NEXT` (successor state)
- `REG_LED_STATEn_ON` and `REG_LED_STATEn_OFF` — timing, 16 bits each

`REG_ILLUM_STATUS` exposes `FIELD_ILLUM_CURR_STATE` and
`FIELD_ILLUM_NEXT_STATE` (3 bits each), plus `FIELD_LED_FW_EN` and
`FIELD_LED_RESTART`. `REG_VLED_CP` drives an LED charge pump;
`REG_LED_IDAC_SLEW` controls current slew.

**(T)** Colour is produced by sequential illumination of one sensor line rather
than by separate colour sensor rows. Supporting evidence: the setting
`SC_FIRMS_DASHER_LED_RGB_MONO_GAP_PIXELS`, and firmware settings that separate
mono and colour timing at each resolution
(`SC_FIRMS_START_TG_DELAY_MONO_600` versus `..._COLOR_600`).

**(T)** Anyone who gets this module running has a freely programmable
illumination sequencer, which makes multi-exposure and narrowband work a matter
of register programming rather than added hardware.

## Timing generation

**(S)** Sensor-side timing is fully programmable: `REG_PIXEL_CLK_PRESCALER`,
`REG_PIXEL_COUNT` (16 bits), `REG_TGEN_INIT_VAL` (initial levels for PHI1, PHI2,
VSMP, BSMP, CCD_RS, RES_SEL and XG polarity), four `REG_PHI1_EDGE_*` and four
`REG_PHI2_EDGE_*`, `REG_CCD_RS_EDGE`, `REG_VSMP_EDGE`, `REG_BSMP_EDGE`, three
`REG_A2D_CLK_EDGE_*`, `REG_XG_HOLD_TIME` and `REG_XG_PRESCALER`.

**(S)** ASIC-side timing sits at `0x4007e000`: `ScanTgSetup`, `ScanTgAssert`,
`ScanTgHold`, `ScanMinExp`, `ScanMaxExp`, `ScanPixelTime`, `ScanTGControl`,
`ScanTGExpWindowMode`, `ScanTGNewPixelPeriods`, `ScanTGXgateControl`.

## Carriage drive

**(S)** The scan carriage is a **DC servo with a quadrature encoder**, not a
stepper. Evidence:

- SOX module `hw_quad_decoder`, id `0x0c74`, descriptor `0xe6368b6c`
- modules `mi_servo`, `lib_servo`, `lib_servo_remap`, `lib_mech_model`
- servo interface entries `position_native_set` / `position_native_get`,
  `speed_units_client_set`, `move_rel_accurate`, `move_abs_accurate`,
  `setpoint_start`, `feedback_active_set`, `pwm_cap_at_zero_velocity`
- servo names `SCAN_CARRIAGE` and `SCAN_SERVO` alongside `SCAN_ADF`,
  `SCAN_DESKEW`, `SCAN_PICK`, `SCAN_FEED`, `SCAN_LIFT`, `SCAN_LIGHTBAR`

**(V)** On the examined unit, the carriage was driven by a brushed DC motor
through a worm gear to a large reduction gear, with two optical interrupters
flanking the gear. The worm drive is self-locking and heavily smooths velocity
ripple.

**(T)** The two interrupters are the quadrature pair the decoder expects.

## Reported capabilities

**(V)** Read from the device's own eSCL `ScannerCapabilities` response:

- resolutions 75, 100, 150, 200, 300, 400, 600, 1200 dpi
- colour modes `BlackAndWhite1`, `Grayscale8`, `RGB24`
- platen 2550 × 3508 units on a 300 dpi scale = 215.9 × 297 mm
- `duplex=F`, `is=platen` — no sheet feeder on this model

**(T)** At 1200 dpi across 8.5 inches a line is 10 200 pixels, which fits the
16-bit `REG_PIXEL_COUNT`.

## If you want to reuse the sensor bar

In order:

1. Identify the connector lanes. A differential pair sits as adjacent conductors
   with a small idle voltage difference between them; MICCI lines will show
   pull-ups.
2. Bring up MICCI and read `REG_CHIP_ID` and `REG_IC_REVISION`. That single read
   proves the bus works and settles which register map applies.
3. Measure the data line rate before choosing a receiver.

Steps 1 and 3 need an oscilloscope. Step 2 needs the MICCI framing, which is not
in this repository.

**Honest assessment.** This is a hard target compared with a generic analogue CIS
bar, where the interface is four signals and fully documented by its vendor. If
your goal is to build a scanner, a generic bar will get you there faster. If your
goal is specifically to revive this module, the register semantics below are the
part that was missing, and the bus framing is the part that still is.
