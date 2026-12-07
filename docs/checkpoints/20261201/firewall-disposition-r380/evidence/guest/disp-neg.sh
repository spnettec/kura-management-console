#!/bin/bash
# R380 guest: the dispositions as they must refuse (read-only: nothing pending, current history, not Root, unknown action).
set -uo pipefail
echo "--- not Root:"; setpriv --reuid=nobody --regid=nogroup --clear-groups /opt/eclipse/kura/bin/firewall --disposition status; echo "exit $?"
echo "--- unknown disposition:"; /opt/eclipse/kura/bin/firewall --disposition reopen; echo "exit $?"
echo "--- abandon-restore with nothing pending:"; /opt/eclipse/kura/bin/firewall --disposition abandon-restore; echo "exit $?"
echo "--- adopt-publication (there is no disposition for a history of another Root scope, R380):"; /opt/eclipse/kura/bin/firewall --disposition adopt-publication; echo "exit $?"
echo "--- closed-fallback.json: $(test -e /var/lib/kura-legacy-firewall/boot-restore/closed-fallback.json && echo present || echo none); pending.json: $(test -e /var/lib/kura-legacy-firewall/boot-restore/pending.json && echo present || echo none)"
