# Board, flash and the NAND route

Data: [`../data/nand_partitions.csv`](../data/nand_partitions.csv)

## Main components (V)

Read off the board. Board silkscreen `VASARI BASE`, HP part numbers
`5SE16-80001` / `5SE16-60001`, copyright marking 2019.

| Ref | Part | Notes |
| --- | --- | --- |
| U1 | Marvell 88PAPF01 | marked `PUFF-Lite RevA .2 fab1`; the device tree calls the platform `hp,pf53_vr`. ARM Cortex-A7, Linux 4.9 on one side and an RTOS on the other |
| U100 | Nanya DDR3L | 128 MiB total, split roughly 96 MiB to Linux and 32 MiB to the RTOS according to the firmware |
| U150 | **Macronix MX30LF1G18AC-TI** | TSOP-48 parallel SLC NAND, 1 Gbit, 128 MiB of data |
| U200 | TI part, custom marking | **(T)** likely motor or power ASIC; not confirmed |
| — | SNPRC-1950 / HP 0960-4628 | Wi-Fi module; the root filesystem references RTL8821DS |
| J1 | OFF BOARD DEBUGGER | see [`07-debug-header.md`](07-debug-header.md) |
| J2 | PWR BTN / WIFI RESET | button module |
| J451 | SCANNER | scanner assembly, 19-conductor FFC |
| J500 | PWR SUPPLY | original power supply |

Supply rails observed on the board: +1.12 V, +1.5 V, +1.8 V, +3.3 V, +5.1 V and
+VPEN 15.7 V. **(A)** Not established whether all are active at all times.

## NAND geometry (V)

The part is a conventional parallel SLC NAND in TSOP-48, which matters: it can be
read with an ordinary programmer, unlike a BGA eMMC.

| | |
| --- | --- |
| Page | 2048 data bytes + 64 spare (OOB) |
| Block | 64 pages = 128 KiB of data |
| Device | 1024 blocks = 128 MiB of data |
| Full raw image including OOB | 132 MiB = 138 412 032 bytes |

A dump that is 134 217 728 bytes has dropped the spare area and is not a
complete image of the device.

## Partition layout (S)

From the firmware's own device tree, flash controller at `0x28008000`. The
`writable` flag is the device tree's, and describes how Linux mounts the
partition.

| Partition | Offset | Size | Label | Writable |
| --- | --- | --- | --- | ---: |
| mtd0 | `0x00000000` | 128 KiB | Boot | no |
| mtd1 | `0x00020000` | 9.875 MiB | UpdatableLBI | no |
| mtd2 | `0x00a00000` | 62.75 MiB | RootFS | no |
| mtd3 | `0x048c0000` | 19.125 MiB | RWFS | yes |
| mtd4 | `0x05be0000` | 30.25 MiB | RecoveryRootFS | no |
| mtd5 | `0x07a20000` | 5.875 MiB | RecoveryLBI | no |

The six partitions sum to exactly 134 217 728 bytes, so they account for the
whole 128 MiB device with nothing unmapped.

Kernel command line: `earlycon noinitrd ubi.mtd=2 root=ubi0_0
rootfstype=ubifs ro init=/init quiet`. So mtd2 is a UBI volume holding a
read-only UBIFS root, and mtd3 is the only partition the running system writes.

**(S)** Note the recovery pair, mtd4 and mtd5. The recovery image participates
in flashing, which is why a downgrade to genuine older firmware succeeds — see
[`05-negative-results.md`](05-negative-results.md).

## The NAND route (A)

This is the only remaining technical route to custom code that this work
identified, and it is important to be exact about its status.

**What supports it.** Static analysis shows the update path enforces an RSA-2048
signature, so modified content cannot be introduced through software. Empirical
testing confirmed that: genuine signed images flash, every modified image is
rejected. The serial consoles offer no prompt on any pad. Those two findings
together leave physical access to the storage device as the only avenue that was
not closed by something observed.

**What does not support it.** Nothing. The NAND route was **not attempted**, and
no evidence was gathered that it would work.

The open questions are substantial and none of them is answered here:

- whether the boot ROM or first-stage loader verifies the image it loads from
  NAND on every boot, independently of the update path
- whether the RTOS image carries its own signature check
- whether anything is bound to a per-unit key or fuse
- whether JTAG is accessible at all, and whether it is fused off

If the chain verifies at boot as thoroughly as it verifies on update, rewriting
the NAND changes nothing and the device simply refuses to start. That is the
likely outcome and it should be assumed until someone demonstrates otherwise.

**(T)** The practical reading: a programmer and a TSOP-48 socket make the
*reading* straightforward, and a full dump is a reasonable thing to take for
analysis. Writing a modified image back is a different proposition with an
unknown and probably unfavourable outcome, and it risks a device that no longer
boots at all.

Anyone who does attempt it should take a complete 132 MiB dump including OOB
first, verify it reads back identically twice, and keep it.
