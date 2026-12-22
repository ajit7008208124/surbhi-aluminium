from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.views.static import serve

from .models import GalleryImage


def make_photo(name='window.png', image_format='PNG'):
    data = BytesIO()
    Image.new('RGB', (12, 12), color='blue').save(data, format=image_format)
    return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')


class GalleryTests(TestCase):
    def setUp(self):
        self.media_dir = TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        self.media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_settings.enable()
        self.addCleanup(self.media_settings.disable)
        self.superuser = get_user_model().objects.create_superuser('admin', password='test-password')
        self.staff = get_user_model().objects.create_user('staff', password='test-password', is_staff=True)
        self.add_url = reverse('admin:gallery_galleryimage_add')

    def test_staff_upload_and_publish_for_customers(self):
        self.client.force_login(self.superuser)
        response = self.client.post(self.add_url, {
            'title': 'Modern window', 'category': 'window', 'image': make_photo(),
            'description': 'A bright room', 'is_published': 'on',
        })
        self.assertEqual(response.status_code, 302)
        photo = GalleryImage.objects.get()
        self.assertTrue(photo.is_published)
        self.assertTrue(Path(photo.image.path).is_file())
        self.assertTrue(photo.image.name.startswith('gallery/'))
        self.assertNotIn('window', photo.image.name)
        image_response = serve(RequestFactory().get(photo.image.url), photo.image.name, document_root=self.media_dir.name)
        self.assertEqual(image_response.status_code, 200)
        self.assertEqual(image_response.headers['Content-Type'], 'image/png')
        image_response.close()
        self.client.logout()
        response = self.client.get(reverse('gallery'))
        self.assertContains(response, 'Modern window')
        self.assertContains(response, 'A bright room')
        self.assertContains(response, photo.image.url)

    def test_unpublished_images_are_not_listed_and_filters_work(self):
        GalleryImage.objects.create(title='Visible window', category='window', image=make_photo(), is_published=True)
        GalleryImage.objects.create(title='Hidden door', category='door', image=make_photo(), is_published=False)
        GalleryImage.objects.create(title='Visible door', category='door', image=make_photo(), is_published=True)
        response = self.client.get(reverse('gallery'))
        self.assertContains(response, 'Visible window')
        self.assertContains(response, 'Visible door')
        self.assertNotContains(response, 'Hidden door')
        response = self.client.get(reverse('gallery'), {'category': 'door'})
        self.assertContains(response, 'Visible door')
        self.assertNotContains(response, 'Visible window')
        self.assertNotContains(response, 'Hidden door')
        response = self.client.get(reverse('gallery'), {'category': 'invalid'})
        self.assertContains(response, 'Visible window')

    def test_gallery_paginates_public_photos(self):
        GalleryImage.objects.bulk_create([
            GalleryImage(title=f'Window {i}', category='window', image=f'gallery/{i}.png', is_published=True)
            for i in range(13)
        ])
        response = self.client.get(reverse('gallery'), {'category': 'window'})
        self.assertEqual(len(response.context['page_obj']), 12)
        self.assertContains(response, 'Next')
        response = self.client.get(reverse('gallery'), {'category': 'window', 'page': 2})
        self.assertEqual(len(response.context['page_obj']), 1)

    def test_inspiration_examples_are_labelled_and_filter_by_category(self):
        response = self.client.get(reverse('gallery'))
        self.assertContains(response, 'Design examples')
        self.assertContains(response, 'not necessarily our products or completed projects')
        self.assertNotContains(response, 'href="https://www.pexels.com/')
        self.assertNotContains(response, 'href="https://images.pexels.com/')
        self.assertEqual(len(response.context['inspiration_photos']), 8)
        self.assertFalse(GalleryImage.objects.exists())
        for category in GalleryImage.Category.values:
            response = self.client.get(reverse('gallery'), {'category': category})
            self.assertEqual(len(response.context['inspiration_photos']), 2)
            self.assertTrue(all(photo['category'] == category for photo in response.context['inspiration_photos']))
            self.assertNotContains(response, 'EXAMPLE PHOTO')
            if category == 'other':
                self.assertContains(response, 'Frame details')

    def test_customer_pages_include_language_switch_and_correct_brand(self):
        for route in ('home', 'gallery'):
            response = self.client.get(reverse(route))
            self.assertContains(response, 'data-language-switch')
            self.assertContains(response, 'core/language.js')
            self.assertContains(response, 'Aluminium')
            self.assertNotContains(response, 'Alinimum')

    def test_invalid_images_and_mismatched_extensions_are_rejected(self):
        self.client.force_login(self.superuser)
        for upload in [SimpleUploadedFile('fake.png', b'not an image'), make_photo('wrong.jpg')]:
            response = self.client.post(self.add_url, {'title': 'Invalid', 'category': 'other', 'image': upload})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context['adminform'].form.errors)
        self.assertFalse(GalleryImage.objects.exists())

    def test_large_upload_is_rejected(self):
        self.client.force_login(self.superuser)
        upload = make_photo()
        upload.file.seek(0, 2)
        upload.file.write(b'0' * (8 * 1024 * 1024))
        upload.file.seek(0)
        upload.size = len(upload.file.getvalue())
        response = self.client.post(self.add_url, {'title': 'Too large', 'category': 'other', 'image': upload})
        self.assertContains(response, 'no larger than 8 MB')
        self.assertFalse(GalleryImage.objects.exists())

    def test_only_staff_with_permission_can_upload_and_publish(self):
        self.assertEqual(self.client.get(self.add_url).status_code, 302)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.add_url).status_code, 403)
        self.staff.user_permissions.add(Permission.objects.get(codename='view_galleryimage', content_type__app_label='gallery'))
        self.client.logout()
        self.client.force_login(self.staff)
        photo = GalleryImage.objects.create(title='Draft', category='other', image=make_photo())
        self.client.post(reverse('admin:gallery_galleryimage_changelist'), {'action': 'publish_photos', '_selected_action': [photo.pk]})
        photo.refresh_from_db()
        self.assertFalse(photo.is_published)

    def test_editing_metadata_does_not_require_upload_again(self):
        photo = GalleryImage.objects.create(title='Before', category='window', image=make_photo())
        self.client.force_login(self.superuser)
        response = self.client.post(reverse('admin:gallery_galleryimage_change', args=[photo.pk]), {
            'title': 'After', 'category': 'window', 'description': 'Updated', 'is_published': 'on',
        })
        self.assertEqual(response.status_code, 302)
        photo.refresh_from_db()
        self.assertEqual(photo.title, 'After')
        self.assertTrue(photo.is_published)

    def test_bulk_publishing_controls_public_visibility(self):
        photo = GalleryImage.objects.create(title='Draft window', category='window', image=make_photo())
        self.client.force_login(self.superuser)
        url = reverse('admin:gallery_galleryimage_changelist')
        response = self.client.post(url, {'action': 'publish_photos', '_selected_action': [photo.pk]})
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(reverse('gallery')), 'Draft window')
        response = self.client.post(url, {'action': 'unpublish_photos', '_selected_action': [photo.pk]})
        self.assertEqual(response.status_code, 302)
        self.assertNotContains(self.client.get(reverse('gallery')), 'Draft window')

    @override_settings(GALLERY_UPLOADS_ENABLED=False)
    def test_disabled_gallery_preserves_records_and_blocks_admin_uploads(self):
        photo = GalleryImage.objects.create(title='Existing photo', category='window', image=make_photo(), is_published=True)
        self.client.force_login(self.superuser)
        for url in (
            self.add_url,
            reverse('admin:gallery_galleryimage_changelist'),
            reverse('admin:gallery_galleryimage_change', args=[photo.pk]),
            reverse('admin:gallery_galleryimage_delete', args=[photo.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(self.add_url, {'title': 'New photo', 'category': 'window', 'image': make_photo()})
        self.assertEqual(response.status_code, 403)
        self.assertNotContains(self.client.get(reverse('admin:index')), reverse('admin:gallery_galleryimage_add'))
        response = self.client.get(reverse('gallery'))
        self.assertNotContains(response, 'Existing photo')
        self.assertContains(response, 'Design examples')
        self.assertEqual(GalleryImage.objects.count(), 1)
        photo.refresh_from_db()
        self.assertTrue(photo.is_published)

    def test_azure_without_blob_disables_uploads_but_does_not_require_credentials(self):
        env = os.environ.copy()
        for key in ('AZURE_STORAGE_CONNECTION_STRING', 'AZURE_STORAGE_CONTAINER', 'DB_HOST', 'DJANGO_DEBUG'):
            env.pop(key, None)
        env.update({
            'WEBSITE_SITE_NAME': 'example', 'WEBSITE_HOSTNAME': 'example.azurewebsites.net',
            'DJANGO_SECRET_KEY': 'test-only-secret', 'DB_SQLITE_PATH': '/home/data/db.sqlite3',
        })
        result = subprocess.run(
            [sys.executable, '-c', 'import settings; assert not settings.GALLERY_UPLOADS_ENABLED; '
             'assert settings.STORAGES["default"]["BACKEND"] == "gallery.storage.DisabledGalleryStorage"; '
             'import wsgi; assert callable(wsgi.application)'],
            env=env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_disabled_storage_cannot_store_or_serve_files(self):
        from django.core.exceptions import ImproperlyConfigured
        from .storage import DisabledGalleryStorage

        storage = DisabledGalleryStorage()
        with self.assertRaises(ImproperlyConfigured):
            storage.save('test.png', make_photo())
        with self.assertRaises(ImproperlyConfigured):
            storage.url('test.png')