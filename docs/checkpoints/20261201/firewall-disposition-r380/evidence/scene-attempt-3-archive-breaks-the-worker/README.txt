Third attempt of the R380 scene, on the Networking package built from 1790188 (adopt-publication archives the
history and starts a new one). Stopped at main-restored-by-boot (exit 28: curl https://localhost:9443 did not
connect); the container's journal, kura.log and kernel state are in attempt-3-journal-kura-kernel.txt.

What happened:
- In the first cold boot after the driver had planted a restore record of another boot, the overlay's root device
  number had changed by itself (R374 happened on its own): the boot was refused on the publication path and left
  closed. The driver adopted (archived) the history first, then completed the restore; the site rules were back
  for that moment.
- From the adoption on, Kura's publications were refused by the native worker: "CONFLICT: managed rule 1 missing
  or out of order (ipv4/filter/input-kura)" - the worker did not know the kernel it met because its history was
  empty. Nothing was published again (publication directory empty from 14:13:34 on).
- After the abandon-restore step the next boot's restore completed (receipt 20c15edf..., completed
  standard-configuration) but left the kernel with the scaffold only: INPUT and FORWARD DROP, the kura chains
  empty, no loopback accept. The gateway was closed to everything, its own listeners included. Nothing in this
  state recovers by itself; only the console would reach it.

So a history written under another Root scope can neither be carried over by a receipt nor replaced by an empty
one without the native worker understanding it. The product change of 5f8d68f removes the disposition for that
case; such a boot stays closed until a boot pairs its Root again.
