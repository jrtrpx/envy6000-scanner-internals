# Sanitisation

This repository was assembled from a larger private research archive. The
archive contained device- and owner-identifying data; this repository is the
subset that does not.

## Removed categories

| Category | Why |
| --- | --- |
| Device serial number | identifies one physical unit and its owner's purchase |
| Wi-Fi module MAC address and label barcodes | hardware identifiers |
| eSCL service UUIDs | stable per-device identifiers |
| Private network addresses from the owner's LAN | identifies the owner's network |
| HAR capture of the embedded web server | contains session data and identifiers |
| Absolute filesystem paths from the researcher's machine | contain a username |
| Photographs of the board and mechanism | background, reflections, labels |
| Firmware images, root filesystem, extracted libraries, reconstructed ELF | not ours to redistribute |

Note that `192.168.223.1` does appear in some documentation of this printer
family. That address is the printer's own fixed address on its setup access
point, identical on every unit, and is not an owner identifier.

## What is left, and why it is safe

Link addresses such as `0xe63c29fc` are offsets into a firmware image that is
the same for every unit running that version. Register names, MMIO addresses and
command names are properties of the silicon and the software, not of a device.
Nothing here varies per unit.

## Check before you publish

The repository ships a checker. Run it on the working tree before pushing, and
again after any change that pulls in new material:

```
python3 tools/check_leaks.py .
```

It flags serial-shaped strings, MAC addresses, UUIDs, private IPv4 addresses and
home-directory paths. It is a safety net, not a substitute for reading what you
are about to publish — in particular it cannot look inside images.

Expect false positives on **manufacturer part numbers**: a string like
`MX30LF1G18AC` has the shape of a serial number but identifies a part type, not
a device, and belongs in the documentation. Known ones are listed in the
script's `ALLOW` set; add to it rather than deleting the part number. Read each
flag and decide — do not strip everything the checker reports.

## If you extend this from your own device

Re-derive the tables with `tools/extract_all.py` against your own image rather
than copying values from here, note your firmware version, and run the checker
before committing. Device NVM contents, calibration data and anything read from
a live unit over the network should be assumed to carry identifiers until you
have checked otherwise.
