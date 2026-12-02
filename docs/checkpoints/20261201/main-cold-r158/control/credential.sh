set -euo pipefail
test "$(hostname)" = yofc-main-credentials-r158-20261203
test "$(findmnt -n -o FSTYPE /run)" = tmpfs
test "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)"
test "$(findmnt -n -o PROPAGATION /)" = private
findmnt -n -o TARGET,FSTYPE,PROPAGATION /run
mount --make-shared /run
findmnt -n -o TARGET,FSTYPE,PROPAGATION /run
systemd-run --unit=r158-shared-nobody --wait --pipe -p User=nobody -p LoadCredential=probe:/run/r158-public /bin/sh -ec 'id; stat -c "%u:%g %a" "$CREDENTIALS_DIRECTORY/probe"; grep -Fx R158-PUBLIC "$CREDENTIALS_DIRECTORY/probe"'
