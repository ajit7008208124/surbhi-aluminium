import os
from pathlib import Path, PurePosixPath

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent
IS_AZURE = bool(os.getenv('WEBSITE_SITE_NAME'))
DEBUG = os.getenv('DJANGO_DEBUG', '0' if IS_AZURE else '1') == '1'

if IS_AZURE and DEBUG:
    raise ImproperlyConfigured('DJANGO_DEBUG must be disabled on Azure App Service.')

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if IS_AZURE or not DEBUG:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY must be configured when DJANGO_DEBUG is disabled.'
        )
    SECRET_KEY = 'local-development-only-change-me'

default_hosts = os.getenv('WEBSITE_HOSTNAME', '') if IS_AZURE else '127.0.0.1,localhost'
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('DJANGO_ALLOWED_HOSTS', default_hosts).split(',')
    if host.strip()
]
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('DJANGO_CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
    'gallery',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]

ROOT_URLCONF = 'urls'
WSGI_APPLICATION = 'wsgi.application'
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

sqlite_path = os.getenv('DB_SQLITE_PATH', '').strip()
if sqlite_path:
    azure_path = PurePosixPath(sqlite_path)
    if (
        not azure_path.is_absolute()
        or '..' in azure_path.parts
        or not azure_path.is_relative_to('/home')
        or azure_path.is_relative_to('/home/site/wwwroot')
        or azure_path == PurePosixPath('/home')
    ):
        raise ImproperlyConfigured(
            'DB_SQLITE_PATH must be an absolute path under /home, outside /home/site/wwwroot.'
        )
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': sqlite_path}}
elif os.getenv('DB_HOST'):
    required_db_settings = ('DB_NAME', 'DB_USER', 'DB_PASSWORD')
    missing = [key for key in required_db_settings if not os.getenv(key)]
    if missing:
        raise ImproperlyConfigured('Missing database settings: ' + ', '.join(missing))
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ['DB_NAME'],
            'USER': os.environ['DB_USER'],
            'PASSWORD': os.environ['DB_PASSWORD'],
            'HOST': os.environ['DB_HOST'],
            'PORT': os.getenv('DB_PORT', '5432'),
            'OPTIONS': {'sslmode': os.getenv('DB_SSLMODE', 'verify-full')},
            'CONN_MAX_AGE': 60,
        },
    }
elif IS_AZURE:
    raise ImproperlyConfigured(
        'Set DB_SQLITE_PATH to a persistent path under /home, or configure DB_HOST for PostgreSQL.'
    )
else:
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'db.sqlite3'}}

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}
GALLERY_UPLOADS_ENABLED = True
if os.getenv('AZURE_STORAGE_CONNECTION_STRING'):
    container = os.getenv('AZURE_STORAGE_CONTAINER', '')
    if not container:
        raise ImproperlyConfigured('AZURE_STORAGE_CONTAINER is required for Azure media storage.')
    STORAGES['default'] = {
        'BACKEND': 'storages.backends.azure_storage.AzureStorage',
        'OPTIONS': {
            'connection_string': os.environ['AZURE_STORAGE_CONNECTION_STRING'],
            'azure_container': container,
            'expiration_secs': 3600,
        },
    }
elif IS_AZURE:
    # Do not silently store uploads on the temporary application filesystem.
    GALLERY_UPLOADS_ENABLED = False
    STORAGES['default'] = {'BACKEND': 'gallery.storage.DisabledGalleryStorage'}

if IS_AZURE and not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'same-origin'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'