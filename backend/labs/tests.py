import uuid

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Track


class TrackModelTests(TestCase):
    def setUp(self):
        # Each test starts with its own unpublished track in the test database.
        self.track = Track.objects.create(
            name='React Engineering',
            slug='react',
            description='Practice building React components.',
            icon_name='atom',
        )

    def test_saved_track_and_defaults(self):
        # Look up the saved row by its URL label to check what PostgreSQL stored.
        track = Track.objects.get(slug='react')
        self.assertIsInstance(track.id, uuid.UUID)
        self.assertEqual(str(track), 'React Engineering')
        self.assertEqual(track.display_order, 0)
        self.assertFalse(track.is_published)
        self.assertIsNotNone(track.created_at)
        self.assertIsNotNone(track.updated_at)

    def test_renaming_keeps_the_slug_and_creation_time(self):
        created_at = self.track.created_at
        updated_at = self.track.updated_at
        self.track.name = 'React Fundamentals'
        self.track.save()

        self.track.refresh_from_db()
        self.assertEqual(str(self.track), 'React Fundamentals')
        self.assertEqual(self.track.slug, 'react')
        self.assertEqual(self.track.created_at, created_at)
        self.assertGreater(self.track.updated_at, updated_at)

    def test_invalid_slug_fails_validation(self):
        # Direct saves skip field validation. Run it explicitly as Admin does.
        self.track.slug = 'react basics'
        with self.assertRaises(ValidationError) as error:
            self.track.full_clean()
        self.assertIn('slug', error.exception.message_dict)

    def test_duplicate_slug_is_rejected_by_the_database(self):
        # Roll back just the failed insert so we can check the original row.
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Track.objects.create(
                    name='Another React track',
                    slug='react',
                    description='Practice React forms.',
                    icon_name='atom',
                )
        self.assertEqual(Track.objects.get(slug='react'), self.track)


class TrackAdminTests(TestCase):
    def test_admin_can_add_and_list_react_and_django(self):
        # Sign in only for this test. Submit both tracks through the Admin form.
        email = 'editor@example.com'
        editor = User.objects.create_superuser(username=email, email=email)
        self.client.force_login(editor)
        add_url = reverse('admin:labs_track_add')
        list_url = reverse('admin:labs_track_changelist')

        react = self.client.post(add_url, {
            'name': 'React Engineering',
            'slug': 'react',
            'description': 'Practice building React components.',
            'icon_name': 'atom',
            'display_order': 1,
        })
        self.assertRedirects(react, list_url)

        django = self.client.post(add_url, {
            'name': 'Django Backend',
            'slug': 'django',
            'description': 'Practice building Django applications.',
            'icon_name': 'server',
            'display_order': 2,
            'is_published': 'on',
        })
        self.assertRedirects(django, list_url)

        # An unchecked publication box is omitted from the submitted form.
        self.assertFalse(Track.objects.get(slug='react').is_published)
        self.assertTrue(Track.objects.get(slug='django').is_published)
        response = self.client.get(list_url)
        self.assertContains(response, 'React Engineering')
        self.assertContains(response, 'Django Backend')

    def test_staff_without_add_permission_cannot_create_a_track(self):
        # Staff can enter Admin, but adding a track needs its own permission.
        email = 'staff@example.com'
        staff = User.objects.create_user(username=email, email=email, is_staff=True)
        self.client.force_login(staff)
        response = self.client.post(reverse('admin:labs_track_add'), {
            'name': 'Django Backend',
            'slug': 'django',
            'description': 'Practice building Django applications.',
            'icon_name': 'server',
            'display_order': 2,
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Track.objects.exists())
