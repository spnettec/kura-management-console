#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-remove-r144b-current
cd /srv
for u in kura-management-agent-v2 NetworkManager; do systemctl show -P InvocationID "$u"; done > /tmp/invocations.before
sha256sum /etc/kura-management-agent-runtime/agent.env /var/lib/kura-management-agent-admin/initialization.json /var/lib/kura-management-agent-runtime/{results.sqlite.plan-key,remote-management.json} > /tmp/retained.sha
for path in /etc/kura/network-owner-agent /etc/kura/firewall-owner-agent /opt/eclipse/kura/framework/network-owner-agent /opt/eclipse/kura/framework/firewall-owner-agent; do
    test ! -e "$path" && test ! -L "$path"
    install -d "$(dirname "$path")"
    (set -C; echo "r144 isolated fence presence fixture" > "$path")
    inode=$(stat -c '%d:%i' "$path")
    rc=0
    dpkg --purge kura-management-nm-observer > /tmp/refusal 2>&1 || rc=$?
    grep -F 'Original Kura ownership fence' /tmp/refusal
    test "$rc" -ne 0
    test "$(stat -c '%d:%i' "$path")" = "$inode"
    systemctl is-active --quiet kura-management-nm-writer.socket
    systemctl is-enabled --quiet kura-management-nm-writer.socket
    echo "fence $path dpkg=$rc"
    # Only the isolated test's own marker is undone.
    test "$(cat "$path")" = 'r144 isolated fence presence fixture'
    rm "$path"
done
dpkg --purge kura-management-nm-observer
test ! -e /usr/lib/kura-management-nm-observer/maintenance.py
test ! -S /run/kura-management-nm-writer.sock
dpkg -i observer.deb
test "$(systemctl is-enabled kura-management-nm-writer.socket || true)" = disabled
test "$(systemctl is-enabled kura-management-nm-firewall-boot.service || true)" = disabled
for u in kura-management-agent-v2 NetworkManager; do systemctl show -P InvocationID "$u"; done | cmp - /tmp/invocations.before
sha256sum -c /tmp/retained.sha
test -z "$(dpkg --audit)"
