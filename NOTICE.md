# Notice

## Trademarks and ownership

HP, ENVY and DeskJet are trademarks of HP Inc. This project is not affiliated
with, endorsed by or supported by HP Inc. Marvell is a trademark of Marvell
Technology. Names such as *Vasari*, *MICCI*, *SCIF*, *SOX* and *Sirius* appear in
the firmware and are used here only to describe what was found.

## What is not redistributed

Nothing owned by HP Inc. is included: no firmware packages, no extracted root
filesystem, no libraries, no reconstructed ELF, no disassembly, no decompiler
output, and none of HP's updater binaries or configuration files.
`docs/09-update-path-and-downgrade.md` describes the format of an updater
whitelist field; it does not ship the file, the tool or any firmware. The tables in `data/` are factual descriptions — register names,
addresses, bit positions — written out by the tools in `tools/`, which run
against an image that you supply from your own device.

## Purpose

This work was done on a device the researcher owned, to understand how its
scanner subsystem works, after the device had failed and could no longer be
repaired by normal means. It documents an interface so the hardware can
potentially be reused rather than discarded.

The authors are not lawyers and this is not legal advice. The deliberate split
here — publish derived facts and tooling, redistribute none of the vendor's
code — is the conservative practice in this area. If you build on this work,
form your own view of what applies where you are.

## Responsible disclosure

This repository documents no vulnerability and contains no exploit. Where the
firmware was found to resist modification, that is recorded as a negative result
in `docs/05-negative-results.md`. Routes that would have required attacking a
network service or breaking an authentication secret were deliberately not
pursued and are not described.

If you find something in this family of devices that *is* a security issue,
report it to the vendor rather than publishing it here.
