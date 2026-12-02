set -euo pipefail
umask 077
cd /srv/yofc-r160
test "$(hostname)" = yofc-gwt-purge-r160-20261203
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum --status -c machine.sha256
pkg=kura-management-ui
reg=/opt/eclipse/kura/framework/sibling-install-order
app=/opt/eclipse/kura/siblings/management-ui
cert="/opt/eclipse/kura/data/management-enrollment/$(cat original-request)/certificates"
assert_bound() {
    sha256sum --status --strict -c identity.sha256
    sha256sum --status --strict -c bound.sha256
    test "$(systemctl show -p InvocationID --value kura-management-agent-v2)" = "$(cat agent-invocation)"
    systemctl is-active kura-management-agent-v2 kura-key-recovery
}
state() {
    dpkg-query -W -f='Package=${Status}\n' "$pkg" || :
    printf 'Registry='; paste -sd, "$reg"
    printf 'GWT-JARs='; if test -d "$app"; then find "$app" -type f -name '*.jar' | wc -l; else echo 0; fi
}
case "$1" in
capture)
    test ! -e bound.sha256
    test "$(sha256sum gwt.deb | cut -d' ' -f1)" = b8d596eb0ab4ecca17af549aa2b657b37ef7fc380df8c76ca810f4b9e133d63d
    sha256sum /var/lib/kura-management-agent-runtime/enrollment/identity.json "$cert"/* > bound.sha256
    systemctl show -p InvocationID --value kura-management-agent-v2 > agent-invocation
    find "$app" -type f -name '*.jar' -exec sha256sum {} + > jars.sha256
    test -s jars.sha256
    sed '/^management-ui$/d' "$reg" > other-siblings
    assert_bound; state;;
interrupt)
    assert_bound; systemctl stop kura
    systemd-run --unit=r160-gwt-registry-lock -- /bin/sh -ec 'exec 9< /opt/eclipse/kura/framework/sibling-install-order.lock; flock -x 9; touch /run/r160-lock-held; exec sleep 90'
    trap 'systemctl stop r160-gwt-registry-lock' EXIT
    for i in {1..50}; do test ! -e /run/r160-lock-held || break; sleep 0.2; done
    test -e /run/r160-lock-held
    rc=0; dpkg --remove "$pkg" || rc=$?
    echo "dpkg remove with held registry lock rc=$rc"
    state; assert_bound; test "$rc" = 1;;
resume)
    ! systemctl is-active --quiet r160-gwt-registry-lock
    dpkg --remove "$pkg"; state
    cmp "$reg" other-siblings
    test ! -e "$app/6s/org.eclipse.kura.web2_3.0.0-SNAPSHOT.jar"
    dpkg --purge "$pkg"; state; cmp "$reg" other-siblings; assert_bound
    systemctl start kura;;
restore)
    systemctl stop kura
    dpkg -i gwt.deb
    test "$(grep -Fxc management-ui "$reg")" = 1
    sed '/^management-ui$/d' "$reg" | cmp - other-siblings
    sha256sum --status --strict -c jars.sha256
    assert_bound; state; systemctl start kura;;
direct-purge)
    test "$(dpkg-query -W -f='${Status}' "$pkg")" = 'install ok installed'
    systemctl stop kura
    dpkg --purge "$pkg"; state; cmp "$reg" other-siblings; assert_bound
    test ! -e "$app/6s/org.eclipse.kura.web2_3.0.0-SNAPSHOT.jar"
    systemctl start kura;;
check) assert_bound; state;;
*) exit 2;;
esac
