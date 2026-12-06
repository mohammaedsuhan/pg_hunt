from datetime import date, timedelta
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth.models import User

from blogs.models import Blog, Category, Comment, UserProfile, VisitInquiry


def _dummy_image():
    return SimpleUploadedFile(
        name='pg_test.gif',
        content=(
            b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!'
            b'\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00'
            b'\x00\x02\x02D\x01\x00;'
        ),
        content_type='image/gif',
    )


class PGHuntTests(TestCase):
    def setUp(self):
        self.loc1 = Category.objects.create(category_name='Koramangala')
        self.loc2 = Category.objects.create(category_name='Indiranagar')

        self.owner = User.objects.create_user(username='owner1', email='owner1@example.com', password='Password123!')
        UserProfile.objects.create(user=self.owner, role='pg_owner', phone='9876543210')

        self.other_owner = User.objects.create_user(username='owner2', email='owner2@example.com', password='Password123!')
        UserProfile.objects.create(user=self.other_owner, role='pg_owner', phone='9123456789')

        self.customer = User.objects.create_user(username='cust1', email='cust1@example.com', password='Password123!')
        UserProfile.objects.create(user=self.customer, role='customer', phone='9988776655')

        self.superuser = User.objects.create_superuser(
            username='mohammedsuhan690@gmail.com',
            email='mohammedsuhan690@gmail.com',
            password='Suhan@12345',
        )

        self.pg1 = Blog.objects.create(
            title='Green Nest Boys PG',
            category=self.loc1,
            author=self.owner,
            featured_image=_dummy_image(),
            short_description='Clean rooms with 3 meals and Wi-Fi.',
            blog_body='Near Sony Signal, 24/7 security and housekeeping.',
            rent=9500,
            deposit=15000,
            gender='Boys',
            sharing_type='Double',
            address='4th Block, Koramangala',
            amenities='Wi-Fi, Food Included, Laundry',
            contact_phone='9876543210',
            status='Published',
            is_featured=True,
        )
        self.pg2 = Blog.objects.create(
            title='Metro Comfort Girls PG',
            category=self.loc2,
            author=self.other_owner,
            featured_image=_dummy_image(),
            short_description='Walkable to Indiranagar Metro.',
            blog_body='AC rooms with biometric entry.',
            rent=14000,
            deposit=20000,
            gender='Girls',
            sharing_type='Single',
            address='100 Feet Road, Indiranagar',
            amenities='Wi-Fi, AC, CCTV',
            contact_phone='9123456789',
            status='Published',
            is_featured=False,
        )

    def test_unique_slug_preserved_on_add_and_edit(self):
        self.client.login(username='owner1', password='Password123!')
        res = self.client.post(reverse('add_post'), {
            'title': 'Green Nest Boys PG',
            'category': self.loc1.id,
            'featured_image': _dummy_image(),
            'rent': 10000,
            'deposit': 15000,
            'gender': 'Boys',
            'sharing_type': 'Double',
            'available_beds': 3,
            'address': 'Koramangala 5th Block',
            'contact_phone': '9876543210',
            'contact_email': 'owner1@example.com',
            'short_description': 'Duplicate title gets unique slug.',
            'blog_body': 'Full PG details.',
            'status': 'Published',
            'amenities_selected': ['Wi-Fi', 'AC'],
        })
        self.assertEqual(res.status_code, 302)
        new_pg = Blog.objects.order_by('-id').first()
        self.assertEqual(new_pg.slug, f'green-nest-boys-pg-{new_pg.id}')
        self.assertNotEqual(new_pg.slug, self.pg1.slug)

    def test_role_based_logins(self):
        # Customer cannot login on PG Owner Login
        res = self.client.post(reverse('pg_login'), {'username': 'cust1', 'password': 'Password123!'})
        self.assertRedirects(res, reverse('customer_login'))

        # PG Owner cannot login on Customer Login
        res = self.client.post(reverse('customer_login'), {'username': 'owner1', 'password': 'Password123!'})
        self.assertRedirects(res, reverse('pg_login'))

        # Superuser can login with email/username on PG Login
        res = self.client.post(reverse('pg_login'), {
            'username': 'mohammedsuhan690@gmail.com',
            'password': 'Suhan@12345',
        })
        self.assertRedirects(res, reverse('dashboard'))

    def test_search_and_filters(self):
        res = self.client.get(reverse('search'), {
            'category': self.loc1.id,
            'max_rent': '10000',
            'gender': 'Boys',
            'sharing_type': 'Double',
        })
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Green Nest Boys PG')
        self.assertNotContains(res, 'Metro Comfort Girls PG')

    def test_visit_inquiry_and_owner_status_update(self):
        self.client.login(username='cust1', password='Password123!')
        visit_day = (date.today() + timedelta(days=2)).isoformat()
        res = self.client.post(reverse('pg_detail', args=[self.pg1.slug]), {
            'action': 'inquiry',
            'name': 'Customer One',
            'phone': '9988776655',
            'email': 'cust1@example.com',
            'preferred_sharing': 'Double',
            'visit_date': visit_day,
            'message': 'Can I visit at 5 PM?',
        })
        self.assertEqual(res.status_code, 302)
        inquiry = VisitInquiry.objects.get(pg=self.pg1, customer=self.customer)
        self.assertEqual(inquiry.status, 'Pending')

        # Owner updates status
        self.client.logout()
        self.client.login(username='owner1', password='Password123!')
        res = self.client.post(reverse('update_inquiry_status', args=[inquiry.id]), {'status': 'Confirmed'})
        self.assertRedirects(res, reverse('inquiries'))
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, 'Confirmed')

    def test_ratings_and_reviews(self):
        self.client.login(username='cust1', password='Password123!')
        res = self.client.post(reverse('pg_detail', args=[self.pg1.slug]), {
            'action': 'review',
            'rating': 4,
            'comment': 'Very clean rooms and good food.',
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Comment.objects.filter(blog=self.pg1).count(), 1)
        self.assertEqual(self.pg1.average_rating(), 4.0)

    def test_owner_isolation_on_edit(self):
        self.client.login(username='owner1', password='Password123!')
        res = self.client.get(reverse('edit_post', args=[self.pg2.id]))
        self.assertRedirects(res, reverse('posts'))

    def test_guest_viewing_pg_redirects_to_customer_login_or_signup(self):
        detail_url = reverse('pg_detail', args=[self.pg1.slug])
        res = self.client.get(detail_url)
        self.assertRedirects(res, f"{reverse('customer_login')}?next={detail_url}")

        # Signing up as customer with ?next= logs in and opens the PG directly
        reg_res = self.client.post(f"{reverse('register')}?next={detail_url}", {
            'first_name': 'New Customer',
            'username': 'newcust',
            'email': 'newcust@example.com',
            'phone': '9000011111',
            'password1': 'StrongPass@123',
            'password2': 'StrongPass@123',
            'next': detail_url,
        })
        self.assertRedirects(reg_res, detail_url)

    def test_guest_adding_pg_redirects_to_pg_owner_login_or_signup(self):
        add_url = reverse('add_post')
        res = self.client.get(add_url)
        self.assertRedirects(res, f"{reverse('pg_login')}?next={add_url}")

        # Signing up as PG owner with ?next= logs in and opens Add PG directly
        reg_res = self.client.post(f"{reverse('pg_register')}?next={add_url}", {
            'first_name': 'New Owner',
            'username': 'newowner',
            'email': 'newowner@example.com',
            'phone': '9000022222',
            'password1': 'StrongPass@123',
            'password2': 'StrongPass@123',
            'next': add_url,
        })
        self.assertRedirects(reg_res, add_url)

    @override_settings(GOOGLE_CLIENT_ID='', GOOGLE_CLIENT_SECRET='')
    def test_google_oauth_unconfigured_redirects_gracefully(self):
        res = self.client.get(f"{reverse('google_oauth_start')}?role=customer")
        self.assertRedirects(res, reverse('customer_login'))

    @override_settings(GOOGLE_CLIENT_ID='test-id', GOOGLE_CLIENT_SECRET='test-secret')
    @patch('blog_main.views.exchange_code_for_userinfo')
    def test_google_oauth_signup_and_redirect(self, mock_userinfo):
        mock_userinfo.return_value = {
            'email': 'googleuser@example.com',
            'given_name': 'Google',
            'family_name': 'Tester',
        }
        detail_url = reverse('pg_detail', args=[self.pg1.slug])
        start_res = self.client.get(f"{reverse('google_oauth_start')}?role=customer&next={detail_url}")
        self.assertEqual(start_res.status_code, 302)
        self.assertIn('accounts.google.com', start_res.url)

        state = self.client.session['google_oauth_state']
        cb_res = self.client.get(reverse('google_oauth_callback'), {'state': state, 'code': 'fake-code'})
        self.assertRedirects(cb_res, detail_url)

        created_user = User.objects.get(email='googleuser@example.com')
        self.assertEqual(created_user.profile.role, 'customer')
