# Debug header (J1)

Data: [`../data/j1_pads.csv`](../data/j1_pads.csv)

A header silkscreened `J1` and `OFF BOARD DEBUGGER` sits on the underside of the
main board. Two confirmed serial transmit pads are on it, which is the fastest
way into a unit of this family: boot messages, hardware identification and
failure causes are all readable without opening anything else.

**The pad names below are this project's own numbering, not HP's pinout.** No
vendor documentation was available. Anyone reproducing this should check the
orientation before trusting a name.

## Orientation

Viewed with the `J1` silkscreen above the header and `OFF BOARD DEBUGGER`
reading vertically to its right. A `+3.3 V` test point is at the upper left.

```
              J1
       M1            M2
       A1            B1
       A2            B2
       A3            B3
       A4            B4
       A5            B5
       A6            B6
       A7            B7
       A8            B8       OFF BOARD
       A9            B9       DEBUGGER
       A10           B10
       A11           B11
       A12           B12
       A13           B13
       A14           B14
       A15           B15
       M3            M4
```

Two columns of 17 positions: 15 signal pads each, plus a wider pad at each end.
All four wide pads (M1–M4) measured as ground and are probably mechanical
anchors.

## Confirmed serial (V)

| Pad | Function |
| --- | --- |
| **A1** | RTOS and boot console transmit. Carries `[Boot]`, `[nos_ui]` and ASIC identification output. |
| **A14** | Linux kernel console transmit, `ttyRS0` / `hprs0`, MMIO `0x401be000`. |
| **A15** | Linux console **receive**. Characters typed on it are echoed back on A14 during boot. No prompt is ever offered. |
| **B15** | Device event log transmit. Carries power state transitions, including the printer entering and leaving sleep. |
| **M3** | Ground. Used as the common return. |

Three outputs and one input. A14 and A15 are electrically a working
bidirectional pair; what that does and does not give you is set out in the
receive section below, and it is less than it sounds.

No capture from B15 survives in the source archive, so that entry rests on
direct observation by the operator rather than on an archived log.

Settings: 3.3 V logic, 115200 8N1 on all four pads. A USB serial adapter at
3.3 V I/O works directly. Do not power the board from the adapter.

### B15 and the second UART (T)

The device tree enables exactly two of the SoC's four serial controllers:
`serial0` at `0x401be000`, which is the Linux console on A14, and `serial1` at
`0x401bf000`. Earlier work on this family noted that no external pad had been
found for the second one.

B15 carrying an independent device event log is consistent with it being that
pad. The identification is an inference from the port count and from what the
pad carries, not something established by matching output to a known driver, so
treat it as a lead rather than a fact. Anyone with a working unit can settle it:
whatever appears on B15 that also appears in a Linux-side log belongs to one
port, and what appears only on B15 belongs to the other.

### Receive: present, but it leads nowhere (V)

**A15 is the Linux console receive line.** Characters typed on it are echoed
back on A14, so the line is wired correctly and the UART is listening.

Three things need saying plainly, because the echo is easy to over-read.

**No prompt is ever offered.** Not a login, not a shell, not a bootloader
prompt — nothing at any stage of boot. The echo is the tty returning characters,
not an interface waiting for a command.

**The echo stops as boot progresses** and does not come back for the rest of the
session. Seeing it stop is expected behaviour, not a wiring fault.

**No receive path exists for the other two consoles.** Every remaining candidate
pad was tested against both the RTOS console on A1 and the device event log on
B15. None of them opened input to either. This is a tested negative, not an
untried possibility.

So the accurate summary is that receive is physically present on one console and
functionally useless on all three: there is nothing on the far side that accepts
a command, at any point, on any pad.

## Measurements (V)

Resistance taken with the board unpowered on a 20 kΩ range. **`OL` means over
range on that range, not infinite resistance and not a confirmed
no-connect.** Voltages are DC multimeter readings on a running board, not
waveforms, so a steady 3.3 V reading does not by itself identify a serial pin.

| Pad | DC V | R to GND (kΩ) | Observation |
| --- | ---: | ---: | --- |
| A1 | 3.31 | OL | boot / RTOS transmit, confirmed |
| A2 | 0 | 0 | ground |
| A3 | 0.17 | OL | open |
| A4 | 0 | OL | open |
| A5 | 0 | OL | open |
| A6 | 3.31 | 0.76 | common net with A7, A8 |
| A7 | 3.31 | 0.76 | common net with A6, A8 |
| A8 | 3.31 | 0.76 | common net with A6, A7 |
| A9 | 0 | OL | open |
| A10 | 0 | 0 | ground |
| A11 | 0 | 0 | ground |
| A12 | 3.30 | 2.26 | open |
| A13 | 3.28 | 10.73 | pull-up; tested as receive, no response |
| A14 | 3.31 | OL | Linux console transmit, confirmed |
| A15 | 3.28 | 10.74 | Linux console receive, confirmed by echo on A14 |
| B1 | 3.28 | 10.73 | pull-up; tested as receive, no response |
| B2 | 0 | OL | open |
| B3 | 0 | OL | open |
| B4 | 0 | OL | open |
| B5 | 0 | OL | open |
| B6 | 0 | OL | open |
| B7 | 3.26 | 15.73 | noise and NUL bytes only, not usable output |
| B8 | 0.16 | OL | open |
| B9 | 0 | OL | open |
| B10 | 0 | OL | open |
| B11 | 0.16 | OL | open |
| B12 | 0.16 | OL | open |
| B13 | 0.16 | OL | open |
| B14 | 0.16 | OL | open |
| B15 | 3.31 | OL | device event log transmit, confirmed |
| M1–M4 | — | 0 | ground, wide edge pads |

Supplementary readings: A13–A15 19.93 kΩ, A13–B1 19.92 kΩ, A13 to +3.3 V
9.96 kΩ, B1 to +3.3 V 9.97 kΩ. **(T)** A13, A15 and B1 are therefore separate
lines each with roughly a 10 kΩ pull-up. A15 is a confirmed receive input; A13
and B1 share the signature but produced no response when driven, so **(A)** what
they are remains open.

Rails observed elsewhere on the board: +1.12 V, +1.5 V, +1.8 V, +3.3 V, +5.1 V
and +VPEN 15.7 V. Not all are necessarily active at all times.

## How candidates were selected (V)

Pads were screened for investigation by DC voltage on a running board. A pad
idling near 3.3 V can be a driven output or an input with a pull-up; a pad at or
near 0 V is neither, and all nineteen such pads were set aside without further
work.

Eleven pads idle at a logic-high level. Three of them — A6, A7 and A8 — were
then excluded on a second criterion: they measured 0 Ω to each other, and one
net presented on three pads does not behave like three independent signals, so
the voltage alone did not make them worth instrumenting.

That left eight: **A1, A12, A13, A14, A15, B1, B7 and B15**, all of which were
wired, with M3 as the common ground. Three turned out to be transmit pads, one
is the Linux console receive line, one produced noise and NUL bytes only, and
the rest carried nothing usable in either direction.

The screen is sound for finding consoles, and it found all three. Note what it
cannot see: a pad held low by its driver at idle, or anything that is not a
simple logic line, would have been dropped in the first pass.

## A6, A7, A8 — one net, function open (A)

These three read 3.31 V with 0.76 kΩ to ground, and measured 0 Ω to each other.
They are the only logic-high pads on this header that were never instrumented,
for the reason given above.

**(T)** The electrical signature argues against a serial function. All three
confirmed transmit pads read `OL` to ground, and every receive candidate shows a
10 kΩ pull-up; 0.76 kΩ on three commoned pads looks instead like a supply or
reference given three pads for current capacity, which is ordinary practice on a
debug header. A6 to the board's +3.3 V test point read `OL`, so if it is a
supply it belongs to some other domain.

**(A)** This was not settled, and no attempt is made here to claim it was. Note
also that the 0 Ω reading was taken unpowered, where pins of one device can
connect through protection structures, so it is strong evidence of a common net
rather than proof.

A cheap way to resolve it without soldering: with the board running, measure AC
volts from A6 to ground during boot, then measure A1 and A14 the same way as
known-good references. A pad carrying console output shows an AC component; a
supply rail does not.

## Reproducing this safely

Resistance measurements only with the mains lead out and the board unpowered.
Never tie an unknown output to another output, never put 5 V logic on this
header, and keep the power supply's mains side covered while the board is open.
