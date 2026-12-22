import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Inquiry, Product


class BootstrapAdminTests(TestCase):
    def test_creates_admin_with_supplied_password_and_never_resets_it(self):
        User = get_user_model()
        with patch.dict(os.environ, {'BOOTSTRAP_ADMIN_USERNAME': 'admin', 'BOOTSTRAP_ADMIN_PASSWORD': 'T3st-Unrelated-Secure-Example!'}, clear=False):
            call_command('bootstrap_admin', stdout=StringIO())
        user = User.objects.get(username='admin')
        self.assertTrue(user.is_superuser and user.is_staff)
        self.assertTrue(user.check_password('T3st-Unrelated-Secure-Example!'))
        old_password = user.password
        with patch.dict(os.environ, {'BOOTSTRAP_ADMIN_USERNAME': 'admin', 'BOOTSTRAP_ADMIN_PASSWORD': 'Another-Secure-Example-2026!'}, clear=False):
            call_command('bootstrap_admin', stdout=StringIO())
        user.refresh_from_db()
        self.assertEqual(user.password, old_password)
        self.assertEqual(User.objects.count(), 1)

    def test_weak_or_missing_password_is_rejected(self):
        for password in ('', 'admin', '123456789012'):
            with self.subTest(password=password), patch.dict(os.environ, {'BOOTSTRAP_ADMIN_USERNAME': 'admin', 'BOOTSTRAP_ADMIN_PASSWORD': password}, clear=False):
                with self.assertRaises(CommandError):
                    call_command('bootstrap_admin', stdout=StringIO())
        self.assertFalse(get_user_model().objects.exists())

    def test_existing_non_superuser_is_not_promoted(self):
        User = get_user_model()
        existing = User.objects.create_user(username='admin', password='existing-password')
        with patch.dict(os.environ, {'BOOTSTRAP_ADMIN_USERNAME': 'admin', 'BOOTSTRAP_ADMIN_PASSWORD': 'T3st-Unrelated-Secure-Example!'}, clear=False):
            with self.assertRaises(CommandError):
                call_command('bootstrap_admin', stdout=StringIO())
        existing.refresh_from_db()
        self.assertFalse(existing.is_superuser)
        self.assertTrue(existing.check_password('existing-password'))


class InquiryFlowTests(TestCase):
    def setUp(self):
        self.active_product = Product.objects.create(
            name='Window', category='window', price_per_sqft='100.00', active=True
        )
        self.inactive_product = Product.objects.create(
            name='Old door', category='door', price_per_sqft='100.00', active=False
        )
        self.staff = get_user_model().objects.create_user(
            username='staff', password='test-password', is_staff=True
        )
        self.customer = get_user_model().objects.create_user(
            username='customer', password='test-password'
        )
        self.headers = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}

    def test_async_submission_creates_unread_enquiry(self):
        response = self.client.post(reverse('home'), {
            'name': 'Customer', 'phone': '1234567890',
            'product': self.active_product.pk, 'message': 'New windows',
        }, **self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.message, 'New windows')
        self.assertEqual(inquiry.product, self.active_product)
        self.assertFalse(inquiry.is_read)

    def test_invalid_and_inactive_product_return_field_errors(self):
        response = self.client.post(reverse('home'), {
            'phone': '1234567890', 'product': self.inactive_product.pk,
        }, **self.headers)
        self.assertEqual(response.status_code, 400)
        self.assertIn('name', response.json()['errors'])
        self.assertIn('product', response.json()['errors'])
        self.assertFalse(Inquiry.objects.exists())

    def test_standard_form_works_without_javascript(self):
        response = self.client.post(reverse('home'), {
            'name': 'Customer', 'phone': '1234567890',
        }, follow=True)
        self.assertContains(response, 'Your enquiry has been received')
        self.assertEqual(Inquiry.objects.count(), 1)

    def test_empty_standard_post_shows_errors(self):
        response = self.client.post(reverse('home'), {})
        self.assertContains(response, 'This field is required')
        self.assertFalse(Inquiry.objects.exists())

    def test_notifications_and_dashboard_are_staff_only(self):
        endpoints = [reverse('dashboard'), reverse('inquiry_notifications'), reverse('inquiry_list')]
        for endpoint in endpoints:
            self.assertEqual(self.client.get(endpoint).status_code, 302)
        self.client.force_login(self.customer)
        for endpoint in endpoints:
            self.assertEqual(self.client.get(endpoint).status_code, 302)
        self.client.force_login(self.staff)
        for endpoint in endpoints:
            self.assertEqual(self.client.get(endpoint).status_code, 200)

    def test_mark_read_requires_staff_and_post(self):
        inquiry = Inquiry.objects.create(name='Customer', phone='1234567890')
        url = reverse('mark_inquiry_read', args=[inquiry.pk])
        self.assertEqual(self.client.post(url).status_code, 302)
        inquiry.refresh_from_db()
        self.assertFalse(inquiry.is_read)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.post(url).status_code, 302)
        inquiry.refresh_from_db()
        self.assertFalse(inquiry.is_read)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.get(reverse('inquiry_notifications')).json()['unread_count'], 1)
        self.assertEqual(self.client.post(url).status_code, 302)
        inquiry.refresh_from_db()
        self.assertTrue(inquiry.is_read)
        self.assertEqual(self.client.get(reverse('inquiry_notifications')).json()['unread_count'], 0)

    def test_csrf_is_required_for_submission_and_read_action(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('home'), {'name': 'Customer', 'phone': '1234567890'}, **self.headers)
        self.assertEqual(response.status_code, 403)
        inquiry = Inquiry.objects.create(name='Customer', phone='1234567890')
        client.force_login(self.staff)
        response = client.post(reverse('mark_inquiry_read', args=[inquiry.pk]))
        self.assertEqual(response.status_code, 403)
        inquiry.refresh_from_db()
        self.assertFalse(inquiry.is_read)

    def test_admin_includes_notification_link_for_staff(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, reverse('inquiry_notifications'))
        self.assertContains(response, reverse('inquiry_list'))

    def test_inbox_shows_and_filters_enquiries(self):
        Inquiry.objects.create(name='Anita', phone='9876543210', product=self.active_product, message='Kitchen window')
        Inquiry.objects.create(name='Ravi', phone='1234567890', message='Office door', is_read=True)
        self.client.force_login(self.staff)
        url = reverse('inquiry_list')
        response = self.client.get(url)
        self.assertContains(response, 'Anita')
        self.assertContains(response, 'Ravi')
        self.assertContains(response, 'Kitchen window')
        self.assertContains(response, '9876543210')
        response = self.client.get(url, {'status': 'unread', 'q': 'window'})
        self.assertContains(response, 'Anita')
        self.assertNotContains(response, 'Ravi')
        response = self.client.get(url, {'status': 'read'})
        self.assertContains(response, 'Ravi')
        self.assertNotContains(response, 'Anita')
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_inbox_paginates_and_read_action_returns_to_filters(self):
        Inquiry.objects.bulk_create([
            Inquiry(name=f'Visitor {index}', phone='1234567890') for index in range(21)
        ])
        self.client.force_login(self.staff)
        url = reverse('inquiry_list')
        first_page = self.client.get(url, {'status': 'unread'})
        self.assertEqual(len(first_page.context['page_obj']), 20)
        self.assertContains(first_page, 'Next')
        second_page = self.client.get(url, {'status': 'unread', 'page': 2})
        self.assertEqual(len(second_page.context['page_obj']), 1)
        inquiry = second_page.context['page_obj'][0]
        response = self.client.post(reverse('mark_inquiry_read', args=[inquiry.pk]), {
            'source': 'inbox', 'status': 'unread', 'q': 'Visitor', 'page': '2',
        })
        self.assertRedirects(response, f'{url}?status=unread&q=Visitor&page=2')
        inquiry.refresh_from_db()
        self.assertTrue(inquiry.is_read)

    def test_erp_link_and_staff_login_flow(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, f'href="{reverse("dashboard")}">Staff ERP')
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, f'{reverse("login")}?next={reverse("dashboard")}')
        response = self.client.post(f'{reverse("login")}?next={reverse("dashboard")}', {
            'username': 'staff', 'password': 'test-password', 'next': reverse('dashboard'),
        })
        self.assertRedirects(response, reverse('dashboard'))
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, f'href="{reverse("admin:index")}"')
        self.assertContains(response, 'Open Django Admin')
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('home'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)

    def test_login_preserves_allowed_next_and_rejects_external_redirect(self):
        response = self.client.get(f'{reverse("login")}?next={reverse("inquiry_list")}')
        self.assertContains(response, f'name="next" value="{reverse("inquiry_list")}"')
        response = self.client.post(reverse('login'), {
            'username': 'staff', 'password': 'test-password', 'next': reverse('inquiry_list'),
        })
        self.assertRedirects(response, reverse('inquiry_list'))
        self.client.logout()
        response = self.client.post(reverse('login'), {
            'username': 'staff', 'password': 'test-password', 'next': 'https://example.com/',
        })
        self.assertRedirects(response, reverse('dashboard'))

    def test_invalid_or_nonstaff_login_does_not_create_erp_session(self):
        response = self.client.post(reverse('login'), {
            'username': 'staff', 'password': 'incorrect',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct')
        response = self.client.post(reverse('login'), {
            'username': 'customer', 'password': 'test-password', 'next': reverse('dashboard'),
        })
        self.assertContains(response, 'This account does not have staff access')
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)

    def test_admin_index_shows_only_authorized_model_cards(self):
        self.staff.user_permissions.add(Permission.objects.get(codename='view_product', content_type__app_label='core'))
        self.client.force_login(self.staff)
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'Manage your business')
        self.assertContains(response, reverse('admin:core_product_changelist'))
        self.assertNotContains(response, reverse('admin:core_customer_changelist'))
        self.assertNotContains(response, reverse('admin:core_product_add'))
        self.assertContains(response, reverse('dashboard'))
        self.assertContains(response, 'core/admin.css')

    def test_admin_bulk_mark_read_and_unread_requires_change_permission(self):
        inquiry = Inquiry.objects.create(name='Customer', phone='1234567890')
        self.staff.user_permissions.add(
            Permission.objects.get(codename='view_inquiry', content_type__app_label='core'),
            Permission.objects.get(codename='change_inquiry', content_type__app_label='core'),
        )
        self.client.force_login(self.staff)
        url = reverse('admin:core_inquiry_changelist')
        self.assertEqual(self.client.post(url, {'action': 'mark_read', '_selected_action': [inquiry.pk]}).status_code, 302)
        inquiry.refresh_from_db()
        self.assertTrue(inquiry.is_read)
        self.assertEqual(self.client.post(url, {'action': 'mark_unread', '_selected_action': [inquiry.pk]}).status_code, 302)
        inquiry.refresh_from_db()
        self.assertFalse(inquiry.is_read)
        self.staff.user_permissions.remove(Permission.objects.get(codename='change_inquiry', content_type__app_label='core'))
        self.client.logout()
        self.client.force_login(self.staff)
        self.client.post(url, {'action': 'mark_read', '_selected_action': [inquiry.pk]})
        inquiry.refresh_from_db()
        self.assertFalse(inquiry.is_read)