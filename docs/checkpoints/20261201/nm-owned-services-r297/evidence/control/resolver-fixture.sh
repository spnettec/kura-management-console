set -euo pipefail
# OrbStack's /etc/resolv.conf is a read-only symlink to the macOS resolver (0.250.250.200) and NetworkManager cannot
# commit its DNS there. Replace the link with a writable file so the fixture upstream (198.51.100.2) is the system resolver.
cd /srv/yofc-r297
if test -L /etc/resolv.conf; then
    readlink /etc/resolv.conf | tee resolver-before.txt
    test "$(readlink /etc/resolv.conf)" = /opt/orbstack-guest/etc/resolv.conf
    rm /etc/resolv.conf
else
    grep -Fx 'nameserver 198.51.100.2' /etc/resolv.conf && echo "resolver already pinned" && exit 0
fi
printf 'nameserver 198.51.100.2\noptions edns0\n' > /etc/resolv.conf
chmod 0644 /etc/resolv.conf
grep -Fx 'nameserver 198.51.100.2' /etc/resolv.conf
systemctl restart NetworkManager
sleep 3
grep -Fx 'nameserver 198.51.100.2' /etc/resolv.conf
echo resolver-pinned
