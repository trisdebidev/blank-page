import itertools
import json
import os
import time
import unittest
import uuid

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

import django
from django.conf import settings
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.test import Client

django.setup()

from psql.psqlManager import Manager


# A failed sign-in has to spend as long in the password hasher when the email
# is missing, or the stored hash is empty, as it does for a real profile with
# a wrong password. The response status and body stay the same either way.
# These tests fail until that hasher runs on both paths.

_HASHER_TIME_RATIO = 0.5
_SUBMITTED_PASSWORD = 'placeholder-wrong'
_STORED_PASSWORD = 'placeholder-password'

# Each sign-in comes from its own client address (X-Real-IP, which nginx sets in
# production). Otherwise every request shares 127.0.0.1 and the per-client limit
# refuses attempts before the hasher, which is not what these tests measure.
_ADDRESS_BASE = uuid.uuid4().int % 0xFFFFFF
_ADDRESS_COUNTER = itertools.count()


def _client_address():
    value = _ADDRESS_BASE + next(_ADDRESS_COUNTER)
    return '10.%d.%d.%d' % ((value >> 16) & 255, (value >> 8) & 255, value & 255)


def _client():
    return Client(enforce_csrf_checks=True, HTTP_HOST='localhost')


class _Attempt:
    def __init__(self, status, body, request_seconds, hasher_seconds, saw_submitted_password):
        self.status = status
        self.body = body
        self.request_seconds = request_seconds
        self.hasher_seconds = hasher_seconds
        self.saw_submitted_password = saw_submitted_password


def _sign_in(email, password):
    client = _client()
    client.get('/api/v1/session/')
    token = client.cookies['csrftoken'].value
    matched_durations = []
    original = PBKDF2PasswordHasher.encode

    def wrapped(hasher, raw, salt, iterations=None):
        started = time.perf_counter()
        try:
            return original(hasher, raw, salt, iterations)
        finally:
            if raw == password:
                matched_durations.append(time.perf_counter() - started)

    PBKDF2PasswordHasher.encode = wrapped
    try:
        started = time.perf_counter()
        response = client.post(
            '/api/v1/session/',
            data=json.dumps({'email': email, 'password': password}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
            HTTP_X_REAL_IP=_client_address(),
        )
        request_seconds = time.perf_counter() - started
    finally:
        PBKDF2PasswordHasher.encode = original

    hasher_seconds = max(matched_durations) if matched_durations else 0.0
    return _Attempt(
        response.status_code,
        response.content,
        request_seconds,
        hasher_seconds,
        bool(matched_durations),
    )


class SignInPasswordTiming(unittest.TestCase):
    def setUp(self):
        self._debug = settings.DEBUG
        settings.DEBUG = False

    def tearDown(self):
        settings.DEBUG = self._debug

    def _email(self, label):
        return f'{label}-{uuid.uuid4().hex}@example.com'

    def _create(self, email, password):
        manager = Manager()
        try:
            created = manager.createProfile(email, 'Probe', 'User', password=password)
        finally:
            manager.close()
        self.assertIsNotNone(created)
        self.addCleanup(self._delete, email)
        return created

    def _delete(self, email):
        manager = Manager()
        try:
            profile = manager.getProfile(email=email)
            if profile is not None:
                manager.delete(profile)
        finally:
            manager.close()

    def _failed(self, email):
        # Warm the pool, then measure a second attempt. The first call also
        # pays for any one-time hasher setup and would skew the comparison.
        _sign_in(email, _SUBMITTED_PASSWORD)
        return _sign_in(email, _SUBMITTED_PASSWORD)

    def _assert_same_failure(self, baseline, attempt):
        self.assertEqual(baseline.status, 401)
        self.assertTrue(baseline.saw_submitted_password)
        self.assertGreater(baseline.hasher_seconds, 0)
        self.assertEqual(attempt.status, baseline.status)
        self.assertEqual(attempt.body, baseline.body)
        self.assertTrue(
            attempt.saw_submitted_password,
            'sign-in returned without running the password hasher on the submitted password',
        )
        self.assertGreaterEqual(
            attempt.hasher_seconds,
            baseline.hasher_seconds * _HASHER_TIME_RATIO,
        )
        self.assertGreaterEqual(
            attempt.request_seconds,
            baseline.request_seconds * _HASHER_TIME_RATIO,
        )

    def test_unknown_email_sign_in_runs_the_password_hasher(self):
        registered = self._email('registered')
        self._create(registered, _STORED_PASSWORD)
        baseline = self._failed(registered)
        unknown = self._failed(self._email('unknown'))
        self._assert_same_failure(baseline, unknown)

    def test_empty_password_hash_sign_in_runs_the_password_hasher(self):
        registered = self._email('registered')
        self._create(registered, _STORED_PASSWORD)
        empty = self._email('empty')
        created = self._create(empty, '')
        self.assertEqual(created.password_hash, '')
        baseline = self._failed(registered)
        attempt = self._failed(empty)
        self._assert_same_failure(baseline, attempt)

    def test_correct_password_still_signs_in(self):
        email = self._email('registered')
        self._create(email, _STORED_PASSWORD)
        client = _client()
        client.get('/api/v1/session/')
        token = client.cookies['csrftoken'].value
        response = client.post(
            '/api/v1/session/',
            data=json.dumps({'email': email, 'password': _STORED_PASSWORD}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
            HTTP_X_REAL_IP=_client_address(),
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['email'], email)
        self.assertNotIn('password_hash', body)
