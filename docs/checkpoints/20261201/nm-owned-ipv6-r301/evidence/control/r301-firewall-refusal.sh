set -euo pipefail
umask 077
cd /srv/yofc-r297
test "$(stat -c '%d:%i' /)" = "$(cat root)"
phase=r301refuse
base=https://127.0.0.1
curl_local=(curl --silent --show-error --max-time 40 --insecure)
cookie="$PWD/rest-cookie-$phase"; header="$PWD/rest-xsrf-header-$phase"
login=$(printf '{"username":"admin","password":"%s"}' "$(cat fixture-password)")
code=$("${curl_local[@]}" -o "rest-login-$phase.json" -w '%{http_code}' -c "$cookie" -H 'Content-Type: application/json' --data "$login" "$base/services/session/v1/login/password"); echo "login $code"; test "$code" = 200
code=$("${curl_local[@]}" -o "rest-xsrf-$phase.json" -w '%{http_code}' -b "$cookie" "$base/services/session/v1/xsrfToken"); test "$code" = 200
printf 'X-XSRF-Token: %s\n' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["xsrfToken"])' "rest-xsrf-$phase.json")" > "$header"
route=/services/networkConfiguration/v1/configurableComponents/configurations
code=$("${curl_local[@]}" -o "read-$phase.json" -w '%{http_code}' -b "$cookie" -H "@$header" "$base$route"); echo "GET $code"
python3 - "read-$phase.json" "write-$phase.json" <<'PY'
import json, sys
configs = json.load(open(sys.argv[1]))["configs"]
pid = "org.eclipse.kura.net.admin.ipv6.FirewallConfigurationServiceIPv6"
config, = (c for c in configs if c["pid"] == pid)
print("confirmed ipv6 firewall properties:", {k: v["value"] for k, v in config["properties"].items()})
props = dict(config["properties"])
assert props["firewall.ipv6.nat"]["value"] == ""
props["firewall.ipv6.nat"] = {"type": "STRING", "value": "y289vlan,y289wan,udp,2001:db8:235::20/128,2001:db8:237::77/128,true,#"}
json.dump({"configs": [{"pid": pid, "properties": props}]}, open(sys.argv[2], "w"))
PY
code=$("${curl_local[@]}" -o "write-result-$phase.json" -w '%{http_code}' -b "$cookie" -H "@$header" -H 'Content-Type: application/json' -X PUT --data-binary "@write-$phase.json" "$base$route/_update") || true
echo "PUT firewall.ipv6.nat (owned mode) -> HTTP $code"; head -c 600 "write-result-$phase.json"; echo
code2=$("${curl_local[@]}" -o "read-after-$phase.json" -w '%{http_code}' -b "$cookie" -H "@$header" "$base$route"); echo "GET after $code2"
python3 - "read-after-$phase.json" <<'PY'
import json, sys
config, = (c for c in json.load(open(sys.argv[1]))["configs"] if c["pid"] == "org.eclipse.kura.net.admin.ipv6.FirewallConfigurationServiceIPv6")
print("after:", {k: v["value"] for k, v in config["properties"].items() if "nat" in k or "revision" in k or "Digest" in k})
assert config["properties"]["firewall.ipv6.nat"]["value"] == ""
PY
nft list chain ip6 filter forward-kura | grep -c '"y289wan"' || echo "no v6 forward accept for y289wan (unchanged)"
journalctl -u kura --no-pager --since "-2min" | grep -i -E 'explicit firewall transaction|UNSUPPORTED|ipv6.*nat' | tail -5 | cut -c1-240 || true
