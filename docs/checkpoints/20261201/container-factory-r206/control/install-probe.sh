set -euo pipefail
test "$(stat -c '%d:%i' /)" = 1048610:12956569
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test "$(systemctl is-active kura)" = inactive
test ! -e /opt/eclipse/kura/data/r206-factory
install -d -o kurad -g kurad -m 0700 /opt/eclipse/kura/data/r206-factory
install -o root -g root -m 0644 /srv/yofc-r206/probe.jar /opt/eclipse/kura/plugins/6s/r206-probe.jar
sha256sum /opt/eclipse/kura/plugins/6s/r206-probe.jar
systemctl start kura
