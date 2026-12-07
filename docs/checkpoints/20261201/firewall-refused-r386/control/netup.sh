#!/bin/bash
# R380 guest: the Networking successor package (the same branch head, another build qualifier and revision).
#   expect-refused: dpkg -i while the product refuses to maintain Networking packages (the gate must turn it away)
#   apply:          Kura stopped, dpkg -i, Kura started (the order the product wants for an addon)
set -uo pipefail
cd /srv/yofc-r386
mode=$1
before=$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-networking); want=$(dpkg-deb -f networking-succ.deb Version)
echo "before: kura-networking $before; successor $want"
if test "$mode" = apply; then systemctl stop kura.service; sleep 2; echo "kura $(systemctl is-active kura)"; fi
rc=0; dpkg -i networking-succ.deb > "netup-$mode.dpkg" 2>&1 || rc=$?
grep -vE '^\(Reading database' "netup-$mode.dpkg" | cut -c1-260 | tail -22
after=$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-networking)
echo "dpkg -i exit $rc; kura-networking $after; audit: [$(dpkg --audit | head -4 | paste -sd' ')]"
if test "$mode" = apply; then
  test "$rc" = 0 || exit 1
  systemctl start kura.service
  for t in $(seq 1 120); do systemctl is-active --quiet kura && break; sleep 2; done; sleep 20
  echo "kura $(systemctl is-active kura) agent $(systemctl is-active kura-management-agent-v2)"
  test "$(systemctl is-active kura)" = active
else
  test "$rc" != 0
  test "$after" = "$before"
fi
