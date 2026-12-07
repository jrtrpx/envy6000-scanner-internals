# Built-in scanner debug interface

Data: [`../data/debug_commands.csv`](../data/debug_commands.csv) — 380 commands
in 18 tables. The scanner driver is table 13, with 68 entries.

## What it is (S)

The shipping RTOS firmware contains command dispatch tables: 16-byte records
holding a name pointer and a handler address. Eighteen such tables were
recovered, covering 380 commands across several subsystems. The scanner driver's
table has 68 entries and provides direct hardware access.

| Command | Function |
| --- | --- |
| `aferead`, `afewrite` | sensor register read and write |
| `asicread16`, `asicwrite16`, `storwrite16` | ASIC scan block registers |
| `dasherread`, `dasherwrite`, `dasherlog`, `dasherdb` | variant-specific sensor access |
| `lockdasher`, `unlockdasher` | access gating |
| `setledcurr`, `led`, `sled`, `dbLedinfo` | LED drive |
| `xgstart` | transfer gate trigger |
| `timingchg`, `tchg`, `tgexptbl` | timing adjustment |
| `scif`, `scifstatus`, `scifskew`, `scifglitch`, `scifsanity`, `sciffilter` | link status |
| `lvds`, `testlvds` | link test |
| `darkclamp`, `afegain`, `afeoffset`, `lmw`, `lmwset`, `lmwget` | calibration |
| `adcseq`, `cdsmode`, `pixelsync`, `pixelmargin`, `idacsr` | converter configuration |
| `imech`, `pwmset`, `pwminc` | carriage and PWM |
| `prnuwiden`, `qprnu`, `mosaic`, `pfrac`, `3frac` | correction |
| `init`, `reset`, `info`, `dump`, `read`, `write`, `mread`, `log` | general |

A second command group covers calibration and homing: `homesearch`,
`homefindloc`, `twowallinit`, `docwallfound`, `saverestore`, `ledparmset`,
`ledontimepwm`, `LEDCURRSET`, `LEDONTIMESET`, `nomgainset`, `mingaincal`,
`clipthres`, `skipcals`, `runallalgos`, `lidopentest`, `sleepmode`.

## Why this is probably not usable (V, T)

**(T)** This looks like a complete bench interface to the scanner hardware. In
practice nobody appears to have reached it.

**(V)** On the examined unit, three pads of the debug header carry output and
one accepts input: A15 is the Linux console receive line, echoing on A14 during
boot. No prompt of any kind is offered at any stage, the echo stops as boot
progresses, and no receive path was found for the other two consoles despite
testing every candidate pad. No command was ever executed.

**(V)** Other people working on comparable HP devices have reported the same.

**(S)** A transport layer called UDW exists (`lib_serial_udw`, `lib_udw`,
`shell_udws`, `lib_ipc_udw`, `lib_mem_udw`), with operations including
`udw.mem_read`, `udw.mem_write` and `udw.func_call`. **(T)** The debug commands
are plausibly reached through UDW framing rather than as plain console lines,
which would explain why typing command names into a serial console does nothing.

**(S)** A network-side variant exists: SOX module `netshell` (id `0x04ce`) with
task `tNetShell`, and the string `NETUDW`.

**(A)** Whether any UDW transport is enabled on shipping consumer firmware is not
established, and was deliberately not pursued. The boot log line
`device FW is secure` suggests gating, but nothing here demonstrates what it
gates.

## A note on scope

Reaching these commands on a shipping unit would require either an
authentication secret that is not public, or an exploit against a network
service. Neither was attempted during this work, and neither is documented here.
The commands are listed because they describe the hardware — `aferead` existing
tells you the sensor is register-addressable, which is a fact about the design,
independent of whether you can invoke it.

If you are reusing a sensor bar on your own bench, you do not need any of this.
You need the MICCI framing, which is in [`01-architecture.md`](01-architecture.md)
as an open question.
