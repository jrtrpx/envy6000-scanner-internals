# The update path: two independent gates

A correction to a claim that is easy to get wrong, and the mechanism behind it.

## Two gates, not one (V)

Installing firmware on this family passes two checks that are completely
separate:

| Gate | Where it lives | Enforces | Bypassable |
| --- | --- | --- | --- |
| **Applicability** | `[DownloadID]` whitelist in a config file read by HP's Windows updater | which *source* firmware version may be updated from | yes — it is a client-side policy file |
| **Signature** | the device | RSA-2048 over the payload | no |

Conflating them produces two wrong conclusions in opposite directions. "A
genuine older image just flashes" is wrong: the updater refuses by default.
"Downgrade is blocked" is also wrong: the block is a line in a text file.

## The applicability gate (V)

HP's updater reads an INI alongside the firmware. The relevant keys:

```
VerifyDownloadID=1

[DownloadID]
1=<hex>
2=<hex>
...
```

Each entry is a **source firmware version the package is willing to install
over**, encoded as a fixed 128-byte field, hex-encoded in the file:

| Offset | Content |
| --- | --- |
| 0 | constant byte `0x42` — **(A)** meaning not established, identical in every entry observed |
| 1 … | the version string in ASCII, e.g. `VASBASPP1N001.2014B.00` |
| … 127 | zero padding |

A shipping package lists only versions **older than itself**. The package for
one release carried twelve entries running from the oldest release up to the one
immediately preceding it. The package for an older release carried two. That
ordering is the entire downgrade prevention.

If the device's running version is not in the list, the updater reports **Not
applicable** and stops. Adding the running version as a further entry makes the
package applicable and the update proceeds — to the device's own password
prompt, which is a separate matter and still enforced.

## What this does and does not prove (V)

**(V)** A downgrade performed this way succeeded: the device accepted and booted
a genuine older signed image, and reported the older version afterwards. So
**anti-rollback is not enforced in practice**, at least across the versions
tested.

**(V)** The firmware payload was not modified. Only the updater's config file
was. The device verified HP's signature as normal.

**(V)** Modified payloads remain rejected. This is the finding that matters and
it is unaffected: both a patched root filesystem and a full modified image were
refused. See [`05-negative-results.md`](05-negative-results.md).

**(T)** The architectural reading: on this family, downgrade prevention is
client-side policy in a Windows utility, while code authenticity is enforced in
silicon. The first is advisory. The second is not. It is worth being precise
about which one a given experiment actually tested, because an experiment that
only moved the policy gate says nothing at all about the signature gate.

## Practical notes (V)

- The updater expects the decrypted LBI and root filesystem payloads as separate
  files beside the package; it does not re-extract them.
- The device's own administrative password is required regardless. The
  applicability gate is upstream of it.
- A successful run reports success and the device reports the new version on its
  next boot; the serial console on the debug header is the reliable way to watch
  it happen.

## Failure modes of a modified payload (V)

A rejected payload produces one of two outcomes:

| Outcome | What the updater says | What the device does |
| --- | --- | --- |
| Visible failure | update failed | nothing; previous firmware intact |
| Silent failure | **"Update successful"** | nothing; previous firmware intact |

The second is the one to watch for. A success message from the updater is not
evidence that anything was written. Confirm against the device itself — the
version shown in its web interface, or the firmware line printed on the serial
console at the next boot.

**(V)** In neither case was the device left damaged. The signature is checked
before anything takes effect, so an attempt that fails the check writes nothing.

## Two very different risk profiles (V, A)

These are often lumped together and should not be:

| Operation | Payload | Writes to flash | Observed risk |
| --- | --- | --- | --- |
| Modified image | fails signature | never | **(V)** none observed across repeated attempts |
| Genuine downgrade | passes signature | **yes** | **(A)** real but unquantified; see below |

The counter-intuitive part is that the experiment that sounds dangerous is the
safe one, and the one that sounds routine is where the risk lives. Trying to
push modified firmware is blocked before it can do anything. Installing a
genuine older image actually rewrites the device.

## Risks of a genuine downgrade, stated plainly (A)

**Older firmware may carry unpatched vulnerabilities.** Rolling a
network-connected printer back to an older release is a security decision, not
just a technical one. At least one network-stack vulnerability is fixed in later
releases of this family.

**Anti-rollback was shown absent in software, not proven absent.** The
first-stage loader and any fuses are not visible to the running system. If one
of them enforces a rollback counter, a downgrade can fail cleanly — or leave a
device that does not boot.

**The recovery image is a safety net of unknown reach.** The device has an
independently bootable recovery partition that participates in flashing, but
**(A)** whether it can rewrite the main partition after a failed downgrade was
never established.

The conservative order is: confirm recovery boots, accept the risk knowingly,
and do not do this at all if the device still has a job to do.

None of this applies to modified-image attempts, which write nothing.
