set -uo pipefail
hostname; systemctl is-active kura kura-management-agent-v2 NetworkManager | paste -sd' '
dpkg-query -W -f='${Package}=${Version}\n' kura-core kura-networking kura-management-agent kura-management-nm-observer 2>&1
ls /var/lib/kura-management-nm-writer 2>&1 | head -2; ls /etc/kura/network-owner-agent 2>&1 | head -1
python3 /root/r304-review.py
