#!/bin/bash
# Consumes only the public CSR and returns public certificates and the center registration receipt.
set -euo pipefail
umask 077
. "$(dirname "$0")/e2e-common.sh"
gw="$GWT_GATEWAY"
case "$gw" in yofc-gw-[1-4]) ;; *) die "未知网关标识";; esac
work="$E2E_ROOT/gw/$gw"
python3 -B "$SCRIPT_DIR/enrollment_evidence.py" csr "$work" "$gw"
( set -C; cat "$work/gateway.csr" > "$PKI_DIR/gw-$gw.csr" )
sed "s|@@ID@@|$gw|g" "$SCRIPT_DIR/pki/pki-sign-leaf.sh" > "$PKI_DIR/sign-$gw.sh"
test ! -e "$PKI_DIR/gw-$gw-leaf.pem"
openssl_box "sign-$gw.sh" > "$work/sign.log" 2>&1
cp "$PKI_DIR/gw-$gw-leaf.pem" "$work/leaf.pem"
python3 -B "$SCRIPT_DIR/enrollment_evidence.py" leaf "$work" "$gw" "$PKI_DIR/client-ca.pem"
api register "$gw" "YOFC Gateway ${gw##*-}" "$work/leaf.pem" "$work/registration.json"
