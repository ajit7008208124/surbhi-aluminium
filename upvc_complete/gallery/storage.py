from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import Storage


class DisabledGalleryStorage(Storage):
    """Prevent accidental media reads or writes until persistent storage is configured."""

    def _open(self, name, mode='rb'):
        raise ImproperlyConfigured('Gallery uploads are disabled until media storage is configured.')

    def _save(self, name, content):
        raise ImproperlyConfigured('Gallery uploads are disabled until media storage is configured.')

    def exists(self, name):
        raise ImproperlyConfigured('Gallery uploads are disabled until media storage is configured.')

    def url(self, name):
        raise ImproperlyConfigured('Gallery uploads are disabled until media storage is configured.')