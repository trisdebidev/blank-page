"""Sign-in attempts must stop before the password hasher once a limit is hit.

POST /api/v1/session/ currently checks every password and, on a match, stores
that profile in the session. GET /api/v1/profiles/ then returns every stored
email and name. These tests fail while that stays true. They pass when both of
these buckets stop the next attempt:

- the same email, compared the way the profile lookup compares it
- the same client address

A refused attempt uses the same status and error text as a wrong password, does
not call the password hasher, and does not open a session. The buckets survive
into a second process, because production starts two Gunicorn workers that do
not share memory.

The client address is the X-Real-IP header when the request has one. Nginx sets
that header to the connecting client and overwrites a client-supplied value.
Behind the proxy, REMOTE_ADDR is the proxy, so it is not the client. When
X-Real-IP is absent, REMOTE_ADDR is the client. X-Forwarded-For is never the
client: a caller can put any list in it.

A correct password on an attempt that is still inside the limit still signs in.
That first success may list every profile. Attempts past the limit must not.
"""

import json
import os
import subprocess
import sys
import threading
import time
import unittest
import uuid
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "app.settings")

import django
from django.test import Client, override_settings

django.setup()

from psql.psqlManager import Manager
from psql.requests import psqlAuthReq

FAILED_ATTEMPT_LIMIT = 3
WRONG_DETAIL = "Email or password is wrong"
PLACEHOLDER_PASSWORD = "placeholder-correct"
PLACEHOLDER_WRONG = "placeholder-wrong"
PROXY_ADDR = "10.0.0.2"


def _new_email(label):
    return f"{label}.{uuid.uuid4().hex}@Example.com"


def _client():
    return Client(enforce_csrf_checks=True, HTTP_HOST="localhost")


def _request_extra(remote_addr, real_ip=None, forwarded_for=None):
    extra = {
        "secure": True,
        "HTTP_ORIGIN": "https://localhost",
        "REMOTE_ADDR": remote_addr,
    }
    if real_ip is not None:
        extra["HTTP_X_REAL_IP"] = real_ip
    if forwarded_for is not None:
        extra["HTTP_X_FORWARDED_FOR"] = forwarded_for
    return extra


def _csrf(client, extra):
    client.get("/api/v1/session/", **extra)
    return client.cookies["csrftoken"].value


def _post_signin(client, email, password, remote_addr, real_ip=None, forwarded_for=None):
    extra = _request_extra(remote_addr, real_ip, forwarded_for)
    token = _csrf(client, extra)
    return client.post(
        "/api/v1/session/",
        data=json.dumps({"email": email, "password": password}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
        **extra,
    )


def _profiles(client, remote_addr, real_ip=None):
    extra = _request_extra(remote_addr, real_ip)
    return client.get("/api/v1/profiles/", **extra)


def _create_profile(email, password=PLACEHOLDER_PASSWORD):
    manager = Manager()
    try:
        created = manager.createProfile(email, "Probe", "User", password=password)
    finally:
        manager.close()
    if created is None:
        raise RuntimeError("profile was not created")
    return created


def _delete_profile(email):
    manager = Manager()
    try:
        profile = manager.getProfile(email=email)
        if profile is not None:
            manager.delete(profile)
    finally:
        manager.close()


class _HasherCounter:
    def __init__(self):
        self.calls = 0
        self._real = psqlAuthReq._password_matches

    def __enter__(self):
        def wrapped(password, encoded):
            self.calls += 1
            return self._real(password, encoded)

        self._wrapped = wrapped
        psqlAuthReq._password_matches = wrapped
        return self

    def __exit__(self, exc_type, exc, tb):
        psqlAuthReq._password_matches = self._real
        return False


class SignInRateLimit(unittest.TestCase):
    def setUp(self):
        self.emails = []
        settings_override = override_settings(DEBUG=False)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def tearDown(self):
        for email in self.emails:
            _delete_profile(email)

    def _profile(self, label):
        email = _new_email(label)
        _create_profile(email)
        self.emails.append(email)
        return email

    def _assert_refused(self, client, response, counter, calls_before, remote_addr, real_ip=None):
        listed = _profiles(client, remote_addr, real_ip)
        emails = []
        if listed.status_code == 200:
            emails = [row.get("email") for row in listed.json().get("profiles", [])]
        problems = []
        if counter.calls != calls_before:
            problems.append(f"password hasher calls {calls_before} -> {counter.calls}")
        if response.status_code != 401:
            problems.append(f"sign-in status {response.status_code}")
        detail = ""
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = response.content.decode()
        if detail != WRONG_DETAIL:
            problems.append(f"detail {detail!r}")
        if listed.status_code != 401:
            problems.append(f"profile list status {listed.status_code} emails {emails}")
        if problems:
            self.fail("; ".join(problems))

    def test_attempt_inside_the_limit_still_signs_in_and_lists_profiles(self):
        target = self._profile("inside")
        other = self._profile("other")
        client = _client()
        remote = "203.0.113.10"
        real_ip = "203.0.113.10"
        with _HasherCounter() as counter:
            for _ in range(FAILED_ATTEMPT_LIMIT - 1):
                wrong = _post_signin(
                    client, target, PLACEHOLDER_WRONG, remote, real_ip
                )
                self.assertEqual(wrong.status_code, 401)
                self.assertEqual(wrong.json()["detail"], WRONG_DETAIL)
            signed_in = _post_signin(
                client, target, PLACEHOLDER_PASSWORD, remote, real_ip
            )
        self.assertEqual(signed_in.status_code, 200)
        self.assertEqual(signed_in.json()["email"].lower(), target.lower())
        self.assertEqual(counter.calls, FAILED_ATTEMPT_LIMIT)
        listed = _profiles(client, remote, real_ip)
        self.assertEqual(listed.status_code, 200)
        emails = [row["email"].lower() for row in listed.json()["profiles"]]
        names = [(row["firstname"], row["lastname"]) for row in listed.json()["profiles"]]
        self.assertIn(target.lower(), emails)
        self.assertIn(other.lower(), emails)
        self.assertIn(("Probe", "User"), names)
        for row in listed.json()["profiles"]:
            self.assertNotIn("password_hash", row)

    def test_email_limit_stops_a_later_correct_password(self):
        target = self._profile("email-limit")
        client = _client()
        other_client = _client()
        with _HasherCounter() as counter:
            for _ in range(FAILED_ATTEMPT_LIMIT):
                wrong = _post_signin(
                    client,
                    target,
                    PLACEHOLDER_WRONG,
                    PROXY_ADDR,
                    real_ip="203.0.113.20",
                    forwarded_for="198.51.100.1",
                )
                self.assertEqual(wrong.status_code, 401)
                self.assertEqual(wrong.json()["detail"], WRONG_DETAIL)
            self.assertEqual(counter.calls, FAILED_ATTEMPT_LIMIT)
            calls_before = counter.calls
            # Different case is the same profile. A rotated X-Forwarded-For and
            # a different client address must not open another email bucket.
            refused = _post_signin(
                other_client,
                target.lower(),
                PLACEHOLDER_PASSWORD,
                PROXY_ADDR,
                real_ip="203.0.113.21",
                forwarded_for="198.51.100.99",
            )
            self._assert_refused(
                other_client,
                refused,
                counter,
                calls_before,
                PROXY_ADDR,
                real_ip="203.0.113.21",
            )

    def test_client_address_limit_uses_x_real_ip_and_ignores_forwarded_for(self):
        burned = self._profile("burned")
        fresh = self._profile("fresh")
        attacker = _client()
        someone_else = _client()
        with _HasherCounter() as counter:
            for _ in range(FAILED_ATTEMPT_LIMIT):
                wrong = _post_signin(
                    attacker,
                    burned,
                    PLACEHOLDER_WRONG,
                    PROXY_ADDR,
                    real_ip="203.0.113.30",
                    forwarded_for="198.51.100.2",
                )
                self.assertEqual(wrong.status_code, 401)
            calls_before = counter.calls
            refused = _post_signin(
                attacker,
                fresh,
                PLACEHOLDER_PASSWORD,
                PROXY_ADDR,
                real_ip="203.0.113.30",
                forwarded_for="203.0.113.99",
            )
            self._assert_refused(
                attacker,
                refused,
                counter,
                calls_before,
                PROXY_ADDR,
                real_ip="203.0.113.30",
            )
            allowed = _post_signin(
                someone_else,
                fresh,
                PLACEHOLDER_PASSWORD,
                PROXY_ADDR,
                real_ip="203.0.113.31",
                forwarded_for="203.0.113.30",
            )
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json()["email"].lower(), fresh.lower())

    def test_without_x_real_ip_the_limit_uses_remote_addr(self):
        burned = self._profile("direct-burned")
        fresh = self._profile("direct-fresh")
        attacker = _client()
        someone_else = _client()
        with _HasherCounter() as counter:
            for _ in range(FAILED_ATTEMPT_LIMIT):
                wrong = _post_signin(
                    attacker,
                    burned,
                    PLACEHOLDER_WRONG,
                    "203.0.113.40",
                )
                self.assertEqual(wrong.status_code, 401)
            calls_before = counter.calls
            refused = _post_signin(
                attacker,
                fresh,
                PLACEHOLDER_PASSWORD,
                "203.0.113.40",
            )
            self._assert_refused(
                attacker,
                refused,
                counter,
                calls_before,
                "203.0.113.40",
            )
            allowed = _post_signin(
                someone_else,
                fresh,
                PLACEHOLDER_PASSWORD,
                "203.0.113.41",
            )
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json()["email"].lower(), fresh.lower())

    def test_unknown_email_failures_count_against_the_client(self):
        fresh = self._profile("after-unknown")
        attacker = _client()
        with _HasherCounter() as counter:
            for _ in range(FAILED_ATTEMPT_LIMIT):
                wrong = _post_signin(
                    attacker,
                    _new_email("missing"),
                    PLACEHOLDER_WRONG,
                    PROXY_ADDR,
                    real_ip="203.0.113.50",
                )
                self.assertEqual(wrong.status_code, 401)
                self.assertEqual(wrong.json()["detail"], WRONG_DETAIL)
            self.assertEqual(counter.calls, 0)
            calls_before = counter.calls
            refused = _post_signin(
                attacker,
                fresh,
                PLACEHOLDER_PASSWORD,
                PROXY_ADDR,
                real_ip="203.0.113.50",
            )
            self._assert_refused(
                attacker,
                refused,
                counter,
                calls_before,
                PROXY_ADDR,
                real_ip="203.0.113.50",
            )

    def test_email_limit_is_visible_to_another_process(self):
        target = self._profile("shared")
        client = _client()
        for _ in range(FAILED_ATTEMPT_LIMIT):
            wrong = _post_signin(
                client,
                target,
                PLACEHOLDER_WRONG,
                PROXY_ADDR,
                real_ip="203.0.113.60",
            )
            self.assertEqual(wrong.status_code, 401)
            self.assertEqual(wrong.json()["detail"], WRONG_DETAIL)

        backend_root = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env["PYTHONPATH"] = str(backend_root)
        env["DJANGO_DEBUG"] = "false"
        env["SIGNIN_PROBE_EMAIL"] = target.lower()
        env["SIGNIN_PROBE_PASSWORD"] = PLACEHOLDER_PASSWORD
        probe = subprocess.run(
            [sys.executable, "-c", _PROBE],
            cwd=backend_root,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(probe.returncode, 0, probe.stdout + probe.stderr)

    def test_overlapping_attempts_cannot_all_enter_the_password_hasher(self):
        target = self._profile("overlap")
        burst = FAILED_ATTEMPT_LIMIT + 2
        entered = 0
        finished = 0
        state = threading.Lock()
        release = threading.Event()
        real = psqlAuthReq._password_matches

        def wrapped(password, encoded):
            nonlocal entered
            with state:
                entered += 1
            release.wait(timeout=15)
            return real(password, encoded)

        responses = []
        errors = []

        def attempt(index):
            nonlocal finished
            try:
                client = _client()
                response = _post_signin(
                    client,
                    target,
                    PLACEHOLDER_WRONG,
                    PROXY_ADDR,
                    real_ip="203.0.113.70",
                    forwarded_for=f"198.51.100.{index}",
                )
                responses.append(response)
            except Exception as caught:
                errors.append(caught)
            finally:
                with state:
                    finished += 1

        psqlAuthReq._password_matches = wrapped
        threads = []
        try:
            for index in range(burst):
                thread = threading.Thread(target=attempt, args=(index,))
                threads.append(thread)
                thread.start()
            # Requests the limit refuses must finish while the rest are still
            # inside the password check, before this releases them.
            deadline = time.monotonic() + 5
            seen = 0
            done = 0
            while time.monotonic() < deadline:
                with state:
                    seen = entered
                    done = finished
                if seen >= burst or seen + done >= burst:
                    break
                time.sleep(0.05)
            release.set()
            for thread in threads:
                thread.join(timeout=30)
        finally:
            release.set()
            psqlAuthReq._password_matches = real

        self.assertEqual(errors, [])
        self.assertGreaterEqual(seen + done, burst)
        self.assertLessEqual(seen, FAILED_ATTEMPT_LIMIT)
        self.assertEqual(len(responses), burst)
        for response in responses:
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.json()["detail"], WRONG_DETAIL)


_PROBE = """
import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "app.settings")

import django
from django.test import Client

django.setup()

email = os.environ["SIGNIN_PROBE_EMAIL"]
password = os.environ["SIGNIN_PROBE_PASSWORD"]
remote = "203.0.113.61"
client = Client(enforce_csrf_checks=True, HTTP_HOST="localhost")
extra = {
    "secure": True,
    "HTTP_ORIGIN": "https://localhost",
    "REMOTE_ADDR": remote,
    "HTTP_X_REAL_IP": remote,
    "HTTP_X_FORWARDED_FOR": "198.51.100.61",
}
client.get("/api/v1/session/", **extra)
token = client.cookies["csrftoken"].value
response = client.post(
    "/api/v1/session/",
    data=json.dumps({"email": email, "password": password}),
    content_type="application/json",
    HTTP_X_CSRFTOKEN=token,
    **extra,
)
listed = client.get("/api/v1/profiles/", **extra)
emails = []
if listed.status_code == 200:
    emails = [row.get("email") for row in listed.json().get("profiles", [])]
detail = ""
try:
    detail = response.json().get("detail")
except ValueError:
    detail = response.content.decode()
print(f"sign-in {response.status_code} detail {detail}")
print(f"profiles {listed.status_code} emails {emails}")
ok = (
    response.status_code == 401
    and detail == "Email or password is wrong"
    and listed.status_code == 401
)
raise SystemExit(0 if ok else 1)
"""
