import json
import os
import unittest
from pathlib import Path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

import django
from django.test import Client

django.setup()


def client():
    return Client(HTTP_HOST='localhost')


class SessionContract(unittest.TestCase):
    def test_login_gates_profiles(self):
        anonymous = client()
        denied = anonymous.get('/api/v1/profiles/')
        self.assertEqual(denied.status_code, 401)

        wrong = anonymous.post(
            '/api/v1/session/',
            data=json.dumps({'email': 'hello@localhost', 'password': 'wrong'}),
            content_type='application/json',
        )
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(anonymous.get('/api/v1/profiles/').status_code, 401)

        signed_in = client()
        logged_in = signed_in.post(
            '/api/v1/session/',
            data=json.dumps({'email': 'hello@localhost', 'password': 'hello'}),
            content_type='application/json',
        )
        self.assertEqual(logged_in.status_code, 200)
        self.assertEqual(logged_in.json()['email'], 'hello@localhost')
        self.assertNotIn('password_hash', logged_in.json())

        listed = signed_in.get('/api/v1/profiles/')
        self.assertEqual(listed.status_code, 200)
        emails = [row['email'] for row in listed.json()['profiles']]
        self.assertIn('hello@localhost', emails)
        for row in listed.json()['profiles']:
            self.assertNotIn('password_hash', row)

    def test_health_names_the_database(self):
        response = client().get('/api/v1/health/')
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['status'], 'ok')
        self.assertEqual(body['database'], 'blank')
        self.assertEqual(body['version'], template_version())
        self.assertNotIn('password', body)
        self.assertEqual(client().get('/api/health/').status_code, 404)


def template_version():
    backend_root = Path(__file__).resolve().parents[1]
    repo_root = backend_root.parent
    backend_version = (backend_root / 'VERSION').read_text(encoding='utf-8').strip()
    package_version = json.loads(
        (repo_root / 'frontend' / 'package.json').read_text(encoding='utf-8')
    )['version']
    if backend_version != package_version:
        raise AssertionError(
            f'backend/VERSION is {backend_version}, frontend/package.json is {package_version}'
        )
    return backend_version
