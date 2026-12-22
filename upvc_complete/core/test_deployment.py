import os
import subprocess
import sys

from django.test import SimpleTestCase


class AzureConfigurationTests(SimpleTestCase):
    def run_with_environment(self, code, **values):
        env = os.environ.copy()
        for key in ('WEBSITE_SITE_NAME', 'WEBSITE_HOSTNAME', 'DJANGO_DEBUG', 'DJANGO_SECRET_KEY',
                    'DJANGO_ALLOWED_HOSTS', 'DJANGO_CSRF_TRUSTED_ORIGINS', 'DB_HOST', 'DB_NAME',
                    'DB_USER', 'DB_PASSWORD', 'DB_PORT', 'DB_SSLMODE', 'DB_SQLITE_PATH',
                    'AZURE_STORAGE_CONNECTION_STRING', 'AZURE_STORAGE_CONTAINER'):
            env.pop(key, None)
        env.update(values)
        return subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)

    def test_local_wsgi_loads(self):
        result = self.run_with_environment('import wsgi; assert callable(wsgi.application)')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_azure_missing_secret_fails_closed(self):
        result = self.run_with_environment('import settings', WEBSITE_SITE_NAME='example')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY must be configured', result.stderr)

    def test_azure_does_not_fall_back_to_sqlite(self):
        result = self.run_with_environment('import settings', WEBSITE_SITE_NAME='example', DJANGO_SECRET_KEY='test-only-secret')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DB_SQLITE_PATH', result.stderr)

    def test_azure_sqlite_requires_a_persistent_path(self):
        common = {
            'WEBSITE_SITE_NAME': 'example', 'DJANGO_SECRET_KEY': 'test-only-secret',
            'AZURE_STORAGE_CONNECTION_STRING': 'test-connection',
            'AZURE_STORAGE_CONTAINER': 'test-media',
        }
        for invalid_path in ('db.sqlite3', '/tmp/db.sqlite3', '/home/site/wwwroot/db.sqlite3', '/home/../tmp/db.sqlite3'):
            result = self.run_with_environment('import settings', DB_SQLITE_PATH=invalid_path, **common)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('DB_SQLITE_PATH must be an absolute path', result.stderr)
        result = self.run_with_environment(
            'import settings; assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3"; '
            'assert settings.DATABASES["default"]["NAME"] == "/home/data/db.sqlite3"',
            DB_SQLITE_PATH='/home/data/db.sqlite3', DB_HOST='ignored.example.com', **common,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_azure_rejects_debug_and_missing_blob_storage(self):
        result = self.run_with_environment('import settings', WEBSITE_SITE_NAME='example', DJANGO_DEBUG='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DJANGO_DEBUG must be disabled', result.stderr)
        result = self.run_with_environment(
            'import settings', WEBSITE_SITE_NAME='example', DJANGO_SECRET_KEY='test-only-secret',
            DB_HOST='db.example.com', DB_NAME='testdb', DB_USER='testuser', DB_PASSWORD='test-password',
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Azure Blob storage', result.stderr)

    def test_azure_production_settings(self):
        code = (
            'import settings; '
            'assert not settings.DEBUG; '
            'assert settings.ALLOWED_HOSTS == ["example.azurewebsites.net"]; '
            'assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"; '
            'assert settings.DATABASES["default"]["OPTIONS"]["sslmode"] == "verify-full"; '
            'assert settings.STORAGES["default"]["BACKEND"] == "storages.backends.azure_storage.AzureStorage"; '
            'assert settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE; '
            'import wsgi; assert callable(wsgi.application)'
        )
        result = self.run_with_environment(
            code, WEBSITE_SITE_NAME='example', WEBSITE_HOSTNAME='example.azurewebsites.net',
            DJANGO_SECRET_KEY='test-only-secret', DB_HOST='db.example.com', DB_NAME='testdb',
            DB_USER='testuser', DB_PASSWORD='test-password',
            AZURE_STORAGE_CONNECTION_STRING='test-connection', AZURE_STORAGE_CONTAINER='test-media',
        )
        self.assertEqual(result.returncode, 0, result.stderr)