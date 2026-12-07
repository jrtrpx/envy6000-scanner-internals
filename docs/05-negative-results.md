# Negative results

These are written down so that the next person does not spend weeks
re-deriving them. Each is marked with what actually established it.

## Write access to firmware is cryptographically closed (V)

The update path was tested exhaustively on a live unit.

- A **genuine, HP-signed** image flashes successfully through the normal update
  path. This is the result that initially looked like an absence of
  cryptographic enforcement, and it is misleading — the signature is enforced;
  what that test showed is only that a correctly signed payload is accepted.
- **Every modified image was rejected.** Both a patched root filesystem and a
  full modified image presented as a legitimate upgrade.
- Rejection takes one of two forms, and **neither leaves the device damaged**.
  Either the updater reports failure outright, or it reports "Update
  successful" while the previously installed firmware stays in effect. The
  second is a trap: the tool's status is not evidence that anything changed.
- **Check the device, not the updater.** Read the version from the device's own
  web interface, or watch the `.bio_dist` line on the serial console at the next
  boot. That is what tells you whether anything was written.
- The manifest digest formula was recovered exactly, but it is an integrity
  check only. The actual signature is RSA-2048 under HP's key.

**(T)** The update path is closed to modified content. There is no formula to
work out and no checksum to recompute.

**(V)** A practical consequence worth knowing before anyone repeats this:
attempting a modified image is not a risky operation. Across the attempts made,
nothing was ever written, so nothing was ever broken. The signature check runs
before anything takes effect.

## Downgrade works but does not help (V)

Downgrading to an older **genuine** firmware succeeded, and the device booted it.
Anti-rollback is not enforced in practice across the versions tested.

It is not as simple as running the older package, though. HP's updater refuses
by default: it checks the device's current version against a whitelist of source
versions carried in a config file beside the firmware, and an older package does
not list newer versions. Adding the running version to that list makes the
package applicable.

**The firmware payload is not modified by this and remains HP-signed.** The
applicability check is client-side policy in a Windows utility; the signature
check is in the device and is untouched. The full mechanism is in
[`09-update-path-and-downgrade.md`](09-update-path-and-downgrade.md).

None of this opens anything, because the obstacle was never the firmware
version. HP does not publish archived consumer firmware, so acquiring old images
is its own problem.

## The console echoes, but never offers a prompt (V)

Serial transmit is available and useful. Three pads on the debug header carry
output: the RTOS and boot log, the Linux kernel log, and a device event log that
includes power state transitions. Boot messages, hardware identification and
failure causes are all readable.

Receive exists and was identified. A15 is the Linux console receive line, and
characters typed on it are echoed back on A14 during boot.

That is the whole of it. **No login prompt, shell prompt or bootloader prompt
appears at any stage**, on any console. The echo is a tty returning characters,
not an interface waiting for a command, and it stops as boot progresses.

Every other candidate pad was tested as receive against the RTOS console and
against the device event log. None opened input to either. **No command was ever
executed on any console.**

This is worth stating precisely for two reasons. "Receive does not work" is
wrong and sends the next person back to re-probe pads that are already correct.
And "there is an input window before the shell loads" is also wrong, and sends
them chasing a prompt that does not exist.

**(T)** `mash` is the layer in the way, and it is reasonable to assume HP did not
invest in signed firmware and a locked shell while leaving an unauthenticated
console path open.

## What remained unattempted, and why

The only technical route to custom code that was ever identified is an
unauthenticated remote code execution exploit against a network service. That
was ruled out as out of scope: it produces a reusable weapon against every
device of the family rather than a repair for one unit. Breaking an
authentication secret was likewise not pursued.

This is a scope decision, not a technical finding. It is recorded because the
difference matters when reading the rest of this repository: the project stopped
at a line it chose not to cross, not at a problem it could not characterise.

## Practical consequence

If your goal is custom firmware on this printer family, the honest answer from
this work is that the remaining routes are physical NAND or JTAG access, or
nothing. If your goal is to reuse the scanner hardware, the firmware is not in
your way at all — see [`01-architecture.md`](01-architecture.md).
