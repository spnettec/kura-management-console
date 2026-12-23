#!/bin/sh
# SPDX-License-Identifier: EPL-2.0
# Run only on a trusted release host with previously reviewed local inputs.
set -eu
umask 077
: "${YOFC_AGENT_SIGNING_KEY:?Set the path to the existing offline signing key}"
test "$#" -gt 0 || { echo "Usage: $0 reviewed.deb [more.deb ...]" >&2; exit 2; }
key=$YOFC_AGENT_SIGNING_KEY
test -f "$key" && test ! -L "$key" || { echo "Missing signing key" >&2; exit 1; }
for input do
    case "$input" in
        *.deb) ;;
        *) echo "Expected a deb file" >&2; exit 2;;
    esac
    case "$input" in /*) file=$input;; *) file=$PWD/$input;; esac
    test ! -L "$file" && test -f "$file" && test "$(head -c 8 "$file")" = '!<arch>' ||
        { echo "Not a regular deb archive" >&2; exit 1; }
    temp=$(mktemp -d "${file%/*}/.kura-sign.XXXXXXXX")
    trap 'rm -rf -- "$temp"' EXIT
    openssl pkey -in "$key" -pubout -out "$temp/public.pem"
    if [ -e "$file.sig" ] || [ -L "$file.sig" ]; then
        test ! -L "$file.sig" && test -f "$file.sig" || exit 1
        openssl dgst -sha256 -verify "$temp/public.pem" -signature "$file.sig" "$file"
    else
        openssl dgst -sha256 -sign "$key" -out "$temp/sig" "$file"
        openssl dgst -sha256 -verify "$temp/public.pem" -signature "$temp/sig" "$file"
        ln "$temp/sig" "$file.sig"
    fi
    openssl dgst -sha256 "$file"
    rm -rf -- "$temp"
    trap - EXIT
done
