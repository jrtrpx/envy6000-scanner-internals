# Sensor register maps

Data: [`../data/sensor_registers.csv`](../data/sensor_registers.csv) — 856 records.

## Descriptor format (S)

The firmware carries the register maps as tables of fixed 20-byte records in
read-only data, big-endian:

| Offset | Size | Field |
| --- | --- | --- |
| `+00` | u32 | index, increasing within a table |
| `+04` | u32 | pointer to the name string |
| `+08` | u32 | parent index — `0` for a register, otherwise the index of the register this field belongs to |
| `+0c` | u32 | encoding, see below |
| `+10` | u32 | flag |

The encoding word packs the geometry:

```
encoded = width << 24 | bit_position << 16 | register_address << 8
```

so `REG_LED_STATE1_ON` with `0x10003300` is 16 bits wide, starting at bit 0, at
register address `0x33`; and `FIELD_CLR_OP_UV` with `0x010e0100` is a 1-bit field
at bit 14 of register `0x01`.

Each table begins with a sentinel record named `_REG_MARKER`.

Registers are 16 bits wide and addressed with a single byte.

## Variant selection (S)

Three complete tables are present. A three-entry array of pointers to them sits
at `0xe63c1f00` in the analysed image:

| Variant | Table start | Registers | Fields | Distinguishing features |
| --- | --- | ---: | ---: | --- |
| 1 | `0xe63c1f20` | 41 | 96 | `REG_LED_STATE_0_CNTL`, `_1_3_`, `_2_`, `REG_LED_STATE_SEQ`; no per-channel PGA |
| 2 | `0xe63c29fc` | 80 | 203 | `REG_CH1/2/3_PGA`, seven LED states, `REG_RLC_CONFIG` |
| 3 | `0xe63c4040` | 123 | 313 | `REG_GAMMA_Y_LUT_1..7`, `REG_ALIGN_*` burst control, `REG_LVDS_DRIVER_CONFIG` |

**(A) Which variant a given printer uses is not established here.** Selection is
made in code, not through a pointer in data, so it was not resolved statically.
Read `REG_CHIP_ID` (`0x00`) and `REG_IC_REVISION` to settle it on a live module;
the latter splits into `FIELD_IC_MANUF_ID` and `FIELD_IC_REV`.

**(T)** Variant 2 is the best fit for an RGB platen scanner: three independent
video channels with per-channel gain, and a seven-state illumination sequencer.

## Variant 2 register map (S)

Condensed. Field-level detail is in the CSV.

| Addr | Register | Notes |
| --- | --- | --- |
| `0x00` | `REG_CHIP_ID` | identity |
| `0x01` | `REG_IC_SUPER_STATUS` | supply and FIFO status, forced reset |
| `0x02` | `REG_MICCI_STATUS` | bus error latch |
| `0x03` | `REG_FORCE_RESET` | |
| `0x06` | `REG_SLEEP_MODE_CNTL` | |
| `0x07` | `REG_PWR_MGMT` | |
| `0x08` | `REG_DITHER_CNTL` | |
| `0x09` | `REG_OSC_TRAINING` | |
| `0x0e` | `REG_PT_DRIVE_STRENGTH` | pad drive |
| `0x0f` | `REG_PT_LOCKOUT` | |
| `0x10` | `REG_PIXEL_CLK_PRESCALER` | `FIELD_PIXEL_CLK_PRESCALE` (8 b), `FIELD_PIXEL_COUNT_16` |
| `0x11` | `REG_PIXEL_COUNT` | 16 bits |
| `0x12` | `REG_TGEN_INIT_VAL` | initial levels: PHI1, PHI2, VSMP, BSMP, CCD_RS, RES_SEL, XG inversion |
| `0x13` | `REG_XG_HOLD_TIME` | `FIELD_XG_HO_TIME`, `FIELD_XG_HO_PRESCALE` |
| `0x14`–`0x17` | `REG_PHI1_EDGE_1..4` | clock edge placement |
| `0x18`–`0x1b` | `REG_PHI2_EDGE_1..4` | |
| `0x1c` | `REG_XG_PRESCALER` | |
| `0x1d`–`0x1f` | `REG_PHI_XG_TOGGLE_1..3` | |
| `0x20` | `REG_CCD_RS_EDGE` | reset gate |
| `0x21` | `REG_VSMP_EDGE` | video sample point |
| `0x22` | `REG_BSMP_EDGE` | black sample point |
| `0x23`–`0x25` | `REG_A2D_CLK_EDGE_1..3` | converter clocking |
| `0x2a` | `REG_PRNG_CNTL` | |
| `0x2b` | `REG_PRNG_SEED` | |
| `0x2e` | `REG_CP_DEADTIME_TRIM` | charge pump |
| `0x2f` | `REG_VLED_CP` | LED supply charge pump |
| `0x30` | `REG_ILLUM_STATUS` | current and next illumination state |
| `0x31` | `REG_LED_IDAC_SLEW` | |
| `0x32`–`0x34` | `REG_LED_STATE1_CNTL` / `_ON` / `_OFF` | |
| `0x36`–`0x38` | `REG_LED_STATE2_*` | |
| `0x3a`–`0x3c` | `REG_LED_STATE3_*` | |
| `0x3e`–`0x40` | `REG_LED_STATE4_*` | |
| `0x42`–`0x44` | `REG_LED_STATE5_*` | |
| `0x46`–`0x48` | `REG_LED_STATE6_*` | |
| `0x4a`–`0x4c` | `REG_LED_STATE7_*` | |
| `0x50` | `REG_GPIO_CONFIG` | |
| `0x51` | `REG_GPIO_A2D_CONFIG` | |
| `0x52` | `REG_RES_SEL` | `FIELD_RES_SEL_EN`, `_PRESCALE` (2 b), `_PULSES` (6 b) |
| `0x5c` | `REG_V3P3_PASS_SW` | |
| `0x5f` | `REG_ADC_LFSR_SEED` | |
| `0x60` | `REG_ANALOG_CONFIG` | `VID1/2/3_EN`, `FIELD_BIT_DEPTH` (2 b), `FIELD_ADC_SEQ` (2 b), `FIELD_CCD_MODE`, `FIELD_PGA_STRENGTH` |
| `0x61`–`0x63` | `REG_CH1/2/3_PGA` | `FIELD_CHn_PGA` (8 b), `FIELD_CHn_DAC` (8 b) |
| `0x64` | `REG_RLC_CONFIG` | `FIELD_RLC_CLAMP_EN`, `FIELD_RLC_DAC` (5 b), `FIELD_RLC_INT` |
| `0x70` | `REG_SZ_N_LOCKOUT` | |
| `0x71` | `REG_LVDS_CONFIG` | |
| `0x72` | `REG_LVDS_PACKETIZER` | `FIELD_PACKET_SIZE` (15 b), `FIELD_FULL_SCAN_LINE` |
| `0x73` | `REG_LVDS_TEST_PATTERN` | |
| `0x77`–`0x79` | `REG_VENDOR_ADDR_0..2` | |
| `0x7d` | `REG_IC_REVISION` | `FIELD_IC_MANUF_ID` (8 b), `FIELD_IC_REV` (8 b) |
| `0x7e`–`0x7f` | `REG_VENDOR_ADDR_3..4` | |

## Driver-level parameter names (S)

The scanner driver exposes a settings structure whose field names describe what
the registers above are programmed from. These are names only; per-unit values
live in device NVM, not in the firmware image.

Timing: `tgs_per_line`, `pixel_time`, `timing_res`, `TGsetup`, `TGassert`,
`TGhold`, `tgrise_ph`, `tg1q_ph`, `tghalf_ph`, `tg3q_ph`, `tgfall_ph`,
`tg_activelow`.

Sensor edges: `CisPhEdge1..4`, `Phi1edge1..4`, `RSedge1/2`, `VsampEdge1/2`,
`BsampEdge1/2`, `A2DStartEdge`, `A2Dclkedge1..6`, `AfeMclkEdge1..12`,
`PhiXGedge1..5`, `RSinit`, `Phi1init`, `Phi2init`, `A2Dinit`, `VSMPinit`,
`BSMPinit`, `RLCdac`, `PGAstrength`.

Illumination and gain: `led_setime`, `led_end`, `led_reg_ontime`,
`led_pwm_enable`, `led_current_setting`, `led_current`, `max_ontime`,
`led_alt_frac`, `led_light_lev`, `led_cal_valid`, and `rgb_`-prefixed
counterparts (`rgb_led_reg_ontime`, `rgb_led_current_setting`,
`rgb_led_cal_chan_peaks`, …).

Calibration: `cis_afe_gain`, `cis_afe_offset`, `cis_nominal_afe_gain`,
`sensor_nom_gain`, `sensor_res`, `res_select`, `prnu_offset_shift`,
`prnu_wh_tar`, `prnu_bl_tar`, `gain_targets`, `cspace`.

**(T)** The `rgb_` duplication of every illumination and gain field is further
support for sequential RGB illumination of a single sensor line.
