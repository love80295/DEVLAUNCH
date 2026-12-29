from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase

from .models import UserProfile
from .serializers import UserProfileSerializer


# These tests use unsaved Python objects and never connect to PostgreSQL.
class UserProfileTests(SimpleTestCase):
    def test_builtin_user_and_admin(self):
        self.assertIs(get_user_model(), User)
        self.assertIs(type(admin.site.get_model_admin(User)), UserAdmin)
        self.assertTrue(admin.site.is_registered(UserProfile))

    def test_profile_defaults_and_relationship(self):
        user = User(username='alex')
        profile = UserProfile(user=user)

        self.assertIs(user.profile, profile)
        self.assertEqual(str(profile), 'alex')
        self.assertEqual(profile.role, 'learner')
        self.assertEqual(profile.plan_tier, 'free_beta')
        self.assertFalse(profile.is_email_verified)

    def test_invalid_choices(self):
        profile = UserProfile(role='owner', plan_tier='unlimited')
        # Check field choices without looking up an account in the database.
        with self.assertRaises(ValidationError) as error:
            profile.clean_fields(exclude=['user'])
        self.assertIn('role', error.exception.message_dict)
        self.assertIn('plan_tier', error.exception.message_dict)

    def test_profile_output(self):
        # Use a known account ID. The unsaved profile has no timestamps yet.
        profile = UserProfile(user=User(id=1, username='alex'))
        serializer = UserProfileSerializer(profile)
        self.assertEqual(serializer.data, {
            'id': str(profile.id),
            'user': 1,
            'role': 'learner',
            'plan_tier': 'free_beta',
            'is_email_verified': False,
            'created_at': None,
            'updated_at': None,
        })

    def test_privileged_input_is_ignored(self):
        # DRF discards read-only and unlisted fields during input validation.
        serializer = UserProfileSerializer(data={
            'role': 'admin',
            'plan_tier': 'pro',
            'is_email_verified': True,
            'is_staff': True,
            'is_superuser': True,
        })
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data, {})


# Django runs these ORM checks in its separate test database.
class UserProfileDatabaseTests(TestCase):
    def setUp(self):
        # Product accounts use the same normalized address in both fields.
        self.email = 'alex@example.com'
        self.user = User.objects.create_user(username=self.email, email=self.email)
        self.profile = UserProfile.objects.create(user=self.user)

    def test_saved_profile_and_defaults(self):
        # Read fresh objects to check both directions of the database relationship.
        user = User.objects.get(pk=self.user.pk)
        profile = UserProfile.objects.get(pk=self.profile.pk)
        self.assertEqual(user.profile, profile)
        self.assertEqual(profile.user, user)
        self.assertEqual(profile.role, 'learner')
        self.assertEqual(profile.plan_tier, 'free_beta')
        self.assertFalse(profile.is_email_verified)
        self.assertIsNotNone(profile.created_at)
        self.assertIsNotNone(profile.updated_at)

    def test_saved_password_is_hashed(self):
        # Verify the value read from PostgreSQL using Django's password methods.
        password = 'example test passphrase'
        self.user.set_password(password)
        self.user.save()
        self.user.refresh_from_db()
        self.assertNotEqual(self.user.password, password)
        self.assertTrue(self.user.password.startswith('argon2$argon2id$'))
        self.assertTrue(self.user.check_password(password))
        self.assertFalse(self.user.check_password('incorrect'))

    def test_duplicate_normalized_username_is_rejected(self):
        # The caller must normalize the address before Django checks uniqueness.
        email = '  Alex@EXAMPLE.com  '.strip().lower()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(username=email, email=email)

    def test_second_profile_is_rejected(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserProfile.objects.create(user=self.user)

    def test_deleting_user_removes_profile(self):
        self.user.delete()
        self.assertFalse(UserProfile.objects.filter(pk=self.profile.pk).exists())

    def test_database_checks_role_and_plan(self):
        # Bulk updates skip form validation, so PostgreSQL must reject these values.
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserProfile.objects.update(role='owner')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserProfile.objects.update(plan_tier='unlimited')
