Second attempt of the R380 scene, on the Networking package built from 657f344 + the ACCEPT fix (17e377e), third build.
The scene ran to its end (every step exit 0); it is kept as evidence of two things and is not the checkpoint of the
final package.

What held, on that build:
- (a) the closed boot after a restore record of another boot was planted: Kura, the agent and the local listeners kept
  working (main.sh exit 0, recovery HTTPS 200 on loopback); kernel INPUT/FORWARD DROP with loopback, the replies to
  the gateway's own connections, ICMP, the DHCP client and SSH accepted; a link in another namespace: outbound
  answered, unsolicited tcp/22 reached, tcp/443 and tcp/9443 dropped, ICMP echo answered; a Kura firewall update
  through the generic REST was stored (200) and NOT applied (publication refused); complete-restore exit 0, site
  rules back (nft 361), closed-fallback.json gone, the update of the next PUT applied; not Root / unknown
  disposition / abandon with nothing pending refused.
- (a2) abandon-restore: exit 0, the record archived with its receipt, the gateway stays closed, the next boot restores.

What failed, and why this build is superseded:
- (b) adopt-publication wrote <uuid>.adopt into the publication directory and exited 1 (its restore at once was
  refused: "Firewall publication failed: UNPAIRED: unexpected firewall journal entry"). The package gate accepted a
  Networking package afterwards (dpkg -i exit 0), but every later boot restore failed in the native worker's
  --boot-model with the same message: the worker reads that directory, knows only intents, staged results and
  results, and treats any other entry as "UNPAIRED: unexpected firewall journal entry". Three cold boots stayed
  closed. The product would have left such a gateway closed for good.

Also in this attempt: Kura started anew at 13:47:28 (new Equinox container in kura.log, no shutdown lines), 12 s
after the baseline firewall PUT and at the moment the veth pair of the channel test appeared; not reproduced in
attempt 3 with the link created before the PUT. The journal of this container was not archived; attempt 3 onwards
archive it. Not explained; recorded as it is.
