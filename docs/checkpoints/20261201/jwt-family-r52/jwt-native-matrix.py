import base64
import hashlib
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import ssl
import sys
from threading import Barrier
import time
from uuid import UUID

os.umask(0o077)
WORK = Path("/opt/eclipse/kura/data/r52-jwt-family")
STAGE = Path("/var/tmp/yofc-jwt-family-r52")
PRIVATE = STAGE / "private"
ISSUE = "/token/jwt/v1/issue"
REFRESH = "/token/jwt/v1/refresh"
INVENTORY = "/inventory/v1/inventory"
SESSION = "/session/v1"
OPERATOR = "r52.operator"
RETIRED = "r52.retire_control"
ISSUER = "yofc-standalone-jwt-r52"

pem = (STAGE / "https.pem").read_text()
pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
tls.check_hostname = False
tls.verify_mode = ssl.CERT_NONE  # Authenticate the exact leaf fingerprint from the isolated guest before HTTP.


def verified_request(label, code, method, path, *, authorization=None, body=None, content=None, session=None,
                     extra=None):
    headers = {"Accept": "application/json"}
    if authorization:
        headers["Authorization"] = authorization
    if content:
        headers["Content-Type"] = content
    if extra:
        headers.update(extra)
    if session:
        headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in session.items())
    if isinstance(body, dict):
        body = json.dumps(body)
    connection = HTTPSConnection("127.0.0.1", 443, context=tls, timeout=12)
    try:
        connection.connect()
        assert hashlib.sha256(connection.sock.getpeercert(binary_form=True)).hexdigest() == pin
        connection.request(method, "/services" + path, body=body, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        print(label, response.status, sep="\t", flush=True)
        expected_codes = code if isinstance(code, tuple) else (code,)
        assert response.status in expected_codes, (label, expected_codes, response.status)
        returned_headers = dict(response.getheaders())
        if session is not None:
            for item, value in response.getheaders():
                if item.lower() == "set-cookie":
                    cookie = SimpleCookie(value)
                    session.update({name: morsel.value for name, morsel in cookie.items() if morsel.value})
        normalized = {k.lower(): v for k, v in returned_headers.items()}
        return (payload, normalized, response.status) if isinstance(code, tuple) else (payload, normalized)
    finally:
        connection.close()


def read_secret(name):
    return (WORK / name).read_text().strip()


def basic(identity, password):
    return "Basic " + base64.b64encode(f"{identity}:{password}".encode()).decode()


def decoded_claims(token):
    header, claims, signature = token.split(".")
    fmt = lambda data: json.loads(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)))
    metadata = fmt(header)
    assert metadata["alg"] == "RS256" and metadata["kid"] == "r52-jwt-signing-key" and signature
    return fmt(claims)


def check_pair(label, expected_identity, expected_generation, response, expected_id=None):
    result, headers = response
    assert headers["cache-control"] == "no-store" and headers["pragma"] == "no-cache", label
    pair = json.loads(result)
    assert pair["tokenType"] == "Bearer", label
    assert pair["accessTokenExpiresInSeconds"] == 180 and pair["refreshTokenExpiresInSeconds"] == 1800, label
    access = decoded_claims(pair["accessToken"])
    refresh = decoded_claims(pair["refreshToken"])
    for claims, purpose in ((access, "access"), (refresh, "refresh")):
        assert claims["iss"] == ISSUER and claims["sub"] == expected_identity, (label, purpose)
        audience = claims["aud"]
        print(label + "." + purpose + ".audience-representation", type(audience).__name__, sep="\t", flush=True)
        exact = [audience] if isinstance(audience, str) else audience
        assert exact == [f"/token/jwt/v1/{purpose}"], (label, purpose)
        assert claims["exp"] > time.time(), (label, purpose)
    assert "family_id" not in access and "generation" not in access, label
    family = refresh["family_id"]
    UUID(family)
    assert refresh["generation"] == expected_generation, label
    if expected_id is not None:
        assert family == expected_id, label
    print(label + ".claims", "generation=" + str(expected_generation),
          "family_sha256=" + hashlib.sha256(family.encode()).hexdigest(), "audience=exact", "no-store", sep="\t",
          flush=True)
    return pair, family


def issue(label, identity, password, code=200):
    return verified_request(label, code, "POST", ISSUE, authorization=basic(identity, password))


def renew(label, token, code=200):
    return verified_request(label, code, "POST", REFRESH, body=token, content="text/plain")


def access(label, token, code=200):
    return verified_request(label, code, "GET", INVENTORY, authorization="Bearer " + token)


def signal_fixture(command, completed):
    assert not (WORK / command).exists() and not (WORK / completed).exists()
    draft = WORK / (command + ".tmp")
    with draft.open("x") as output:
        output.write("R52 synthetic identity only\n")
    draft.rename(WORK / command)
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if (WORK / "failure").exists():
            raise AssertionError("identity fixture provider reported a failure")
        if (WORK / completed).is_file():
            assert (WORK / completed).read_text().strip() == RETIRED
            print(command, completed, sep="\t", flush=True)
            return
        time.sleep(0.15)
    raise AssertionError("timeout awaiting the fixture identity read-back")


def seed():
    # This is a disposable identity realm. The signed JWT and passwords never leave this fixture.
    with (PRIVATE / "seed-dispatched").open("x") as marker:
        marker.write("R52 HTTP verification\n")
    password = read_secret("operator-pass")
    new_pass = read_secret("replacement-pass")
    retired_pass = read_secret("retirement-pass")
    verified_request("issue-without-credentials", 401, "POST", ISSUE)
    verified_request("inventory-without-credentials", 401, "GET", INVENTORY)
    renew("empty-refresh", "", 400)
    renew("oversized-refresh", "0" * 8193, 413)
    a0, a = check_pair("issue-family-a", OPERATOR, 0, issue("issue-family-a", OPERATOR, password))
    b0, b = check_pair("issue-family-b", OPERATOR, 0, issue("issue-family-b", OPERATOR, password))
    assert a != b
    access("authenticated-access-before-rotation", a0["accessToken"])
    access("refresh-credential-rejected-at-access-endpoint", a0["refreshToken"], 401)
    renew("access-credential-rejected-at-refresh-endpoint", a0["accessToken"], 401)
    a1, _ = check_pair("rotate-family-a", OPERATOR, 1, renew("rotate-family-a", a0["refreshToken"]), a)
    renew("previous-generation-rejected", a0["refreshToken"], 401)
    renew("revoked-current-generation-rejected", a1["refreshToken"], 401)
    b1, _ = check_pair("independent-family-b-remains-active", OPERATOR, 1,
                       renew("independent-family-b-remains-active", b0["refreshToken"]), b)

    session = {}
    verified_request("ordinary-session-login", 200, "POST", SESSION + "/login/password",
                     content="application/json", body={"username": OPERATOR, "password": password}, session=session)
    assert session
    xsrf, _ = verified_request("authenticated-password-change-xsrf", 200, "GET", SESSION + "/xsrfToken",
                               session=session)
    resource = SESSION + "/changePassword"
    verified_request("ordinary-password-change", 204, "POST", resource, content="application/json", session=session,
                     body={"currentPassword": password, "newPassword": new_pass},
                     extra={"X-XSRF-Token": json.loads(xsrf)["xsrfToken"]})
    renew("old-password-family-rejected", b1["refreshToken"], 401)
    issue("old-password-cannot-issue", OPERATOR, password, 401)
    current, c = check_pair("new-password-can-issue", OPERATOR, 0,
                            issue("new-password-can-issue", OPERATOR, new_pass))
    assert c not in {a, b}

    retired, old_identity_family = check_pair("retirement-fixture-issued", RETIRED, 0,
                                               issue("retirement-fixture-issued", RETIRED, retired_pass))
    signal_fixture("request-retire", "retired")
    renew("removed-identity-refresh-rejected", retired["refreshToken"], 401)
    access("removed-identity-access-rejected", retired["accessToken"], 401)
    signal_fixture("request-recreate", "recreated")
    renew("recreated-identity-does-not-revive-old-family", retired["refreshToken"], 401)
    _, readded = check_pair("recreated-identity-can-issue-new-family", RETIRED, 0,
                            issue("recreated-identity-can-issue-new-family", RETIRED, retired_pass))
    assert readded != old_identity_family

    with (PRIVATE / "cold-input.json").open("x") as output:
        json.dump({"revoked_refresh": a1["refreshToken"], "live_refresh": current["refreshToken"],
                   "old_family": c}, output)
    print("seed", "PASS", sep="\t", flush=True)


def cold():
    previous = json.loads((PRIVATE / "cold-input.json").read_text())
    assert decoded_claims(previous["live_refresh"])["exp"] > time.time(), "prior refresh should be unexpired"
    assert decoded_claims(previous["revoked_refresh"])["exp"] > time.time(), "revoked refresh should be unexpired"
    renew("cold-old-revoked-family-remains-unusable", previous["revoked_refresh"], 401)
    renew("cold-prior-live-family-fails-closed", previous["live_refresh"], 401)
    result, new_family = check_pair("cold-new-family-issued", OPERATOR, 0,
                                     issue("cold-new-family-issued", OPERATOR, read_secret("replacement-pass")))
    assert new_family != previous["old_family"]
    access("cold-new-family-access-authenticated", result["accessToken"])
    check_pair("cold-new-family-rotates", OPERATOR, 1,
               renew("cold-new-family-rotates", result["refreshToken"]), new_family)
    print("cold", "PASS", sep="\t", flush=True)


def concurrent_rotation():
    password = read_secret("replacement-pass")
    pair, family = check_pair("concurrent-fixture-issue", OPERATOR, 0,
                              issue("concurrent-fixture-issue", OPERATOR, password))
    ready = Barrier(2)

    def one_exchange(number):
        ready.wait(timeout=10)
        return renew(f"concurrent-refresh-{number}", pair["refreshToken"], (200, 401))

    with ThreadPoolExecutor(max_workers=2) as workers:
        futures = [workers.submit(one_exchange, number) for number in (1, 2)]
        results = [attempt.result(timeout=18) for attempt in futures]
    assert sorted(status for _, _, status in results) == [200, 401]
    successful = [(body, headers) for body, headers, status in results if status == 200]
    advanced, _ = check_pair("unique-concurrent-success", OPERATOR, 1, successful[0], family)
    renew("concurrent-family-successor-rejected", advanced["refreshToken"], 401)
    print("concurrent", "PASS", sep="\t", flush=True)


if sys.argv[1] == "seed":
    seed()
elif sys.argv[1] == "cold":
    cold()
elif sys.argv[1] == "concurrent":
    concurrent_rotation()
else:
    raise SystemExit("unknown phase")
