First attempt of the R380 scene (Networking 657f344, i.e. 7f7eb9c + restore-at-once), stopped at main-closed-a:
curl https://localhost:9443 did not connect (exit 28).

What this boot was: the root device number of the overlay changed in the first cold boot (install boot Root 44, this
boot Root 147), so the product refused the restore on the R374 path ("Original firewall publication is pending") before
the pending.json of another boot that the driver had written was even read. The closed fallback was applied.

Why nothing on loopback answered: the five accept rules of the fallback had no target. Kernel trace of one SYN to
127.0.0.1:9443 taken in the container (copied from the diagnosis command's output of the session):

trace id 38da11f0 ip filter INPUT packet: iif "lo" ip saddr 127.0.0.1 ip daddr 127.0.0.1 ... tcp dport 9443 tcp flags == syn ...
trace id 38da11f0 ip filter INPUT rule ip daddr 127.0.0.1 tcp dport 9443 meta nftrace set 1 (verdict continue)
trace id 38da11f0 ip filter INPUT rule iifname "lo" counter packets 31 bytes 1836 (verdict continue)
trace id 38da11f0 ip filter INPUT policy drop

(the first rule is the trace marker the diagnosis inserted; the second is the fallback's own loopback rule: it counts
and falls through.) kernel-and-journal-of-the-closed-boot.txt has the complete ruleset and counters; the TRACE rule
visible there is the diagnosis's and was never part of the product. Fixed in kura-networking 17e377e. The container
was powered off (exit 0) and removed; its files are in this folder.
