from datetime import timedelta
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from rest_framework import serializers, status
from rest_framework.test import APIClient, APIRequestFactory, APITestCase
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .models import UserProfile
from .serializers import ProfileSerializer, RegisterSerializer, UserProfileSerializer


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


class RegisterSerializerTests(TestCase):
    def setUp(self):
        # These sample values are only for the temporary test database.
        self.data = {
            'first_name': 'Alex',
            'last_name': 'Rivera',
            'email': 'alex@example.com',
            'password': 'Paper lanterns by the river 42!',
            'confirm_password': 'Paper lanterns by the river 42!',
        }

    def test_normalized_registration_and_public_output(self):
        # Full-width characters need Unicode normalization before email validation.
        self.data['email'] = '  Ａlex.Lab+One＠EXAMPLE.COM  '
        serializer = RegisterSerializer(data=self.data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertFalse(User.objects.exists())

        user = serializer.save()
        user.refresh_from_db()
        self.assertEqual(user.username, 'alex.lab+one@example.com')
        self.assertEqual(user.email, user.username)
        self.assertEqual(serializer.data, {
            'first_name': 'Alex',
            'last_name': 'Rivera',
            'email': user.email,
        })

    def test_optional_names_and_username_length_limit(self):
        self.data.pop('first_name')
        self.data.pop('last_name')
        # The domain and punctuation take 90 characters, leaving 60 for the local part.
        domain = '@' + 'a' * 45 + '.' + 'b' * 39 + '.com'
        self.data['email'] = 'x' * 60 + domain
        self.assertEqual(len(self.data['email']), 150)
        serializer = RegisterSerializer(data=self.data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertEqual(user.first_name, '')
        self.assertEqual(user.last_name, '')

        self.data['email'] = 'x' + self.data['email']
        serializer = RegisterSerializer(data=self.data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('email', serializer.errors)

    def test_invalid_email_or_incompatible_username(self):
        for email in ('', 'missing-domain', 'a!b@example.com'):
            with self.subTest(email=email):
                self.data['email'] = email
                serializer = RegisterSerializer(data=self.data)
                self.assertFalse(serializer.is_valid())
                self.assertIn('email', serializer.errors)

    def test_duplicate_email_including_mixed_case(self):
        User.objects.create_user(username=self.data['email'], email=self.data['email'])
        for email in ('alex@example.com', ' Alex@EXAMPLE.COM '):
            with self.subTest(email=email):
                self.data['email'] = email
                serializer = RegisterSerializer(data=self.data)
                self.assertFalse(serializer.is_valid())
                self.assertIn('email', serializer.errors)

    def test_manual_account_can_already_use_either_field(self):
        User.objects.create_user(username='manual', email='Alex@example.com')
        User.objects.create_user(username='other@example.com', email='')
        for email in ('alex@example.com', 'OTHER@example.com'):
            with self.subTest(email=email):
                self.data['email'] = email
                serializer = RegisterSerializer(data=self.data)
                self.assertFalse(serializer.is_valid())
                self.assertIn('email', serializer.errors)

    def test_weak_passwords(self):
        for password in ('short', 'password', '147258369810', '          '):
            with self.subTest(password=password):
                self.data['password'] = password
                self.data['confirm_password'] = password
                serializer = RegisterSerializer(data=self.data)
                self.assertFalse(serializer.is_valid())
                self.assertIn('password', serializer.errors)

    def test_password_similar_to_account_details(self):
        self.data['first_name'] = 'MarigoldMeadow'
        for password in (self.data['first_name'], self.data['email']):
            with self.subTest(password=password):
                self.data['password'] = password
                self.data['confirm_password'] = password
                serializer = RegisterSerializer(data=self.data)
                self.assertFalse(serializer.is_valid())
                self.assertIn('password', serializer.errors)

    def test_password_confirmation_must_match_exactly(self):
        self.data['confirm_password'] += ' '
        serializer = RegisterSerializer(data=self.data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('confirm_password', serializer.errors)

    def test_password_is_hashed_with_intentional_spaces_preserved(self):
        self.data['password'] = ' ' + self.data['password'] + ' '
        self.data['confirm_password'] = self.data['password']
        serializer = RegisterSerializer(data=self.data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        user.refresh_from_db()
        self.assertNotEqual(user.password, self.data['password'])
        self.assertTrue(user.check_password(self.data['password']))

    def test_privileged_input_cannot_override_account_or_profile_defaults(self):
        self.data.update({
            'username': 'admin',
            'is_active': False,
            'is_staff': True,
            'is_superuser': True,
            'groups': [1],
            'user_permissions': [1],
            'role': 'admin',
            'plan_tier': 'pro',
            'is_email_verified': True,
            'profile': {'role': 'reviewer'},
        })
        serializer = RegisterSerializer(data=self.data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        user.refresh_from_db()
        self.assertEqual(user.username, self.data['email'])
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.groups.exists())
        self.assertFalse(user.user_permissions.exists())

        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.role, 'learner')
        self.assertEqual(profile.plan_tier, 'free_beta')
        self.assertFalse(profile.is_email_verified)

    def test_profile_failure_rolls_back_user_and_preserves_the_error(self):
        serializer = RegisterSerializer(data=self.data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        # Fail the second insert after the real account insert has succeeded.
        failure = IntegrityError('profile failed')
        with patch.object(UserProfile.objects, 'create', side_effect=failure):
            with self.assertRaisesMessage(IntegrityError, 'profile failed'):
                serializer.save()
        self.assertFalse(User.objects.exists())
        self.assertFalse(UserProfile.objects.exists())

    def test_duplicate_after_validation_returns_an_email_error(self):
        # Both requests pass the lookup before either writes to PostgreSQL.
        first = RegisterSerializer(data=self.data)
        second_data = self.data.copy()
        second_data['email'] = 'ALEX@example.com'
        second = RegisterSerializer(data=second_data)
        self.assertTrue(first.is_valid(), first.errors)
        self.assertTrue(second.is_valid(), second.errors)
        first.save()
        with self.assertRaises(serializers.ValidationError) as error:
            second.save()
        self.assertIn('email', error.exception.detail)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(UserProfile.objects.count(), 1)

    def test_registration_cannot_update_an_existing_account(self):
        user = User.objects.create_user(username='existing')
        serializer = RegisterSerializer(instance=user, data=self.data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('non_field_errors', serializer.errors)


class RegisterAPITests(APITestCase):
    url = '/api/auth/register/'

    def setUp(self):
        # Database rollback does not reset DRF's per-IP counter between tests.
        self.addCleanup(cache.delete, 'throttle_register_127.0.0.1')

        # Use the same cookie and header exchange as an anonymous Postman client.
        self.client = APIClient(enforce_csrf_checks=True)
        response = self.client.options(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('csrftoken', self.client.cookies)
        self.client.credentials(HTTP_X_CSRFTOKEN=response['X-CSRFToken'])
        self.data = {
            'first_name': 'Alex',
            'last_name': 'Rivera',
            'email': 'Alex@Example.com',
            'password': 'Copper lights over the bay 73!',
            'confirm_password': 'Copper lights over the bay 73!',
        }

    def test_anonymous_registration_creates_user_and_profile(self):
        response = self.client.post(self.url, self.data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Compare the entire response to catch any password or extra private field.
        self.assertEqual(response.json(), {
            'first_name': 'Alex',
            'last_name': 'Rivera',
            'email': 'alex@example.com',
        })
        user = User.objects.get()
        self.assertEqual(user.username, 'alex@example.com')
        self.assertEqual(user.email, user.username)
        self.assertNotEqual(user.password, self.data['password'])
        self.assertTrue(user.check_password(self.data['password']))

        profile = UserProfile.objects.get()
        self.assertEqual(profile.user, user)
        self.assertEqual(profile.role, 'learner')
        self.assertEqual(profile.plan_tier, 'free_beta')
        self.assertFalse(profile.is_email_verified)

    def test_invalid_authorization_header_does_not_block_registration(self):
        # Malformed Basic credentials would fail if DRF tried to authenticate them.
        for index, header in enumerate(('Basic invalid', 'Bearer expired')):
            with self.subTest(header=header):
                self.data['email'] = f'learner{index}@example.com'
                response = self.client.post(
                    self.url, self.data, format='json', HTTP_AUTHORIZATION=header
                )
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_invalid_email(self):
        self.data['email'] = 'invalid-address'
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {'email': ['Enter a valid email address.']})
        self.assertFalse(User.objects.exists())

    def test_duplicate_email_including_different_case(self):
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        for email in ('alex@example.com', 'ALEX@EXAMPLE.COM'):
            with self.subTest(email=email):
                self.data['email'] = email
                response = self.client.post(self.url, self.data, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json(), {
                    'email': ['An account with this email already exists.'],
                })
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(UserProfile.objects.count(), 1)

    def test_password_mismatch(self):
        self.data['confirm_password'] = 'different'
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {'confirm_password': ['Passwords do not match.']})
        self.assertFalse(User.objects.exists())

    def test_weak_password(self):
        self.data['password'] = '7z$wA'
        self.data['confirm_password'] = self.data['password']
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {
            'password': ['This password is too short. It must contain at least 8 characters.'],
        })
        self.assertFalse(User.objects.exists())

    def test_missing_required_fields(self):
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {
            'email': ['This field is required.'],
            'password': ['This field is required.'],
            'confirm_password': ['This field is required.'],
        })
        self.assertFalse(User.objects.exists())

    def test_clients_cannot_assign_privileges(self):
        self.data.update({
            'username': 'admin',
            'is_staff': True,
            'is_superuser': True,
            'role': 'admin',
            'plan_tier': 'pro',
            'is_email_verified': True,
        })
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get()
        self.assertEqual(user.username, 'alex@example.com')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.profile.role, 'learner')
        self.assertEqual(user.profile.plan_tier, 'free_beta')
        self.assertFalse(user.profile.is_email_verified)

    def test_unsupported_methods(self):
        for method in ('GET', 'HEAD', 'PUT', 'PATCH', 'DELETE'):
            with self.subTest(method=method):
                response = self.client.generic(method, self.url)
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(User.objects.exists())

    def test_missing_csrf_header_blocks_registration(self):
        # Keep the cookie but remove the matching request header.
        self.client.credentials()
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(User.objects.exists())

    def test_sixth_post_is_throttled_even_if_forwarded_header_changes(self):
        # Invalid attempts count too. OPTIONS does not use a signup attempt.
        for attempt in range(5):
            response = self.client.post(self.url, {}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.post(
            self.url, {}, format='json', HTTP_X_FORWARDED_FOR='192.0.2.1'
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn('Retry-After', response)


class LoginAPITests(APITestCase):
    url = '/api/auth/login/'

    def setUp(self):
        # Django rolls back the database, but DRF keeps attempt counts in the cache.
        self.addCleanup(cache.delete, 'throttle_login_127.0.0.1')
        self.client = APIClient(enforce_csrf_checks=True)
        response = self.client.options(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_X_CSRFTOKEN=response['X-CSRFToken'])

        # Create a verified test learner. Password spaces must survive login.
        self.data = {'email': 'alex+lab@example.com', 'password': ' Quiet rivers in spring 83! '}
        self.user = User.objects.create_user(
            username=self.data['email'],
            email=self.data['email'],
            password=self.data['password'],
        )
        self.profile = UserProfile.objects.create(user=self.user, is_email_verified=True)

    def test_login_returns_safe_user_summary_and_valid_token_pair(self):
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Cache-Control'], 'no-store')
        data = response.json()
        self.assertEqual(set(data), {'user', 'access', 'refresh'})
        self.assertEqual(data['user'], {
            'id': self.user.id,
            'email': self.user.email,
            'role': 'learner',
            'plan_tier': 'free_beta',
            'is_email_verified': True,
        })
        self.assertFalse(self.data['password'].encode() in response.content)
        self.assertFalse(self.user.password.encode() in response.content)

        # Simple JWT checks each token's signature, type and expiry when reading it.
        access = AccessToken(data['access'])
        refresh = RefreshToken(data['refresh'])
        for token in (access, refresh):
            self.assertEqual(int(token['user_id']), self.user.id)
            self.assertNotIn('password', token.payload)
        self.assertEqual(access['exp'] - access['iat'], 15 * 60)
        self.assertEqual(refresh['exp'] - refresh['iat'], 7 * 24 * 60 * 60)

    def test_only_access_token_authenticates_a_bearer_request(self):
        # Test authentication directly without creating a protected endpoint.
        data = self.client.post(self.url, self.data, format='json').json()
        factory = APIRequestFactory()
        request = factory.get('/', HTTP_AUTHORIZATION='Bearer ' + data['access'])
        user, token = JWTAuthentication().authenticate(request)
        self.assertEqual(user, self.user)
        self.assertEqual(token['token_type'], 'access')
        request = factory.get('/', HTTP_AUTHORIZATION='Bearer ' + data['refresh'])
        with self.assertRaises(InvalidToken):
            JWTAuthentication().authenticate(request)

    def test_normalized_email_and_stale_authorization_header(self):
        self.data['email'] = '  ＡLEX+Lab＠Example.COM  '
        response = self.client.post(
            self.url, self.data, format='json', HTTP_AUTHORIZATION='Bearer expired'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['user']['email'], self.user.email)

    def test_wrong_password_and_unknown_email_have_the_same_error(self):
        for email, password in (
            (self.user.email, 'wrong'),
            ('unknown@example.com', self.data['password']),
        ):
            with self.subTest(email=email):
                response = self.client.post(
                    self.url, {'email': email, 'password': password}, format='json'
                )
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
                self.assertEqual(response.json(), {'detail': 'Invalid email or password.'})

    def test_invalid_email_or_incompatible_username(self):
        for email in ('invalid-address', 'a!b@example.com', 'x' * 140 + '@example.com'):
            with self.subTest(email=email):
                self.data['email'] = email
                response = self.client.post(self.url, self.data, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(set(response.json()), {'email'})

    def test_each_credential_is_required(self):
        for field in ('email', 'password'):
            with self.subTest(field=field):
                data = self.data.copy()
                data.pop(field)
                response = self.client.post(self.url, data, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json(), {field: ['This field is required.']})

    def test_inactive_account_cannot_log_in(self):
        self.user.is_active = False
        self.user.save()
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json(), {'detail': 'Invalid email or password.'})

    def test_inconsistent_account_addresses_are_rejected(self):
        self.user.email = 'different@example.com'
        self.user.save()
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json(), {'detail': 'Invalid email or password.'})

    def test_missing_profile_is_rejected(self):
        self.profile.delete()
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json(), {'detail': 'Invalid email or password.'})

    def test_registration_requires_verification_before_login(self):
        self.addCleanup(cache.delete, 'throttle_register_127.0.0.1')
        self.data['email'] = 'new@example.com'
        signup = self.data.copy()
        signup['confirm_password'] = signup['password']
        response = self.client.post('/api/auth/register/', signup, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # The unverified account must be refused before any token is created.
        with patch.object(RefreshToken, 'for_user') as issue_token:
            response = self.client.post(self.url, self.data, format='json')
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(response.json(), {'detail': 'Email verification is required.'})
            issue_token.assert_not_called()

        # Simulate a verified profile only inside this isolated test.
        profile = UserProfile.objects.get(user__email=self.data['email'])
        profile.is_email_verified = True
        profile.save()
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['user']['id'], profile.user_id)

    def test_login_requires_csrf_header(self):
        self.client.credentials()
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_success_rotates_csrf_and_supplies_a_usable_header(self):
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # The cookie changed, so the original request header should now fail.
        stale = self.client.post(self.url, self.data, format='json')
        self.assertEqual(stale.status_code, status.HTTP_403_FORBIDDEN)
        self.client.credentials(HTTP_X_CSRFTOKEN=response['X-CSRFToken'])
        retry = self.client.post(self.url, {}, format='json')
        self.assertEqual(retry.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_limit_is_ten_posts_per_fifteen_minutes(self):
        # Invalid input counts without spending time checking ten passwords.
        for attempt in range(10):
            response = self.client.post(self.url, {}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertGreater(int(response['Retry-After']), 14 * 60)
        self.assertLessEqual(int(response['Retry-After']), 15 * 60)


class RefreshAndLogoutAPITests(APITestCase):
    refresh_url = '/api/auth/token/refresh/'
    logout_url = '/api/auth/logout/'

    def setUp(self):
        self.addCleanup(cache.delete, 'throttle_login_127.0.0.1')
        self.client = APIClient(enforce_csrf_checks=True)
        self.credentials = {'email': 'alex@example.com', 'password': 'Local test passphrase 85!'}
        self.user = User.objects.create_user(
            username=self.credentials['email'],
            email=self.credentials['email'],
            password=self.credentials['password'],
        )
        self.profile = UserProfile.objects.create(user=self.user, is_email_verified=True)

        # Use the real login endpoint and its new CSRF header, just as Postman would.
        response = self.client.options('/api/auth/login/')
        self.client.credentials(HTTP_X_CSRFTOKEN=response['X-CSRFToken'])
        login = self.client.post('/api/auth/login/', self.credentials, format='json')
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_X_CSRFTOKEN=login['X-CSRFToken'])
        self.access = login.json()['access']
        self.refresh = login.json()['refresh']
        self.data = {'refresh': self.refresh}

    def post_refresh(self):
        return self.client.post(self.refresh_url, self.data, format='json')

    def logout(self):
        return self.client.post(
            self.logout_url, self.data, format='json', HTTP_AUTHORIZATION='Bearer ' + self.access
        )

    def test_refresh_returns_a_new_access_token_without_a_bearer_header(self):
        response = self.post_refresh()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Cache-Control'], 'no-store')
        self.assertEqual(set(response.json()), {'access'})
        access = AccessToken(response.json()['access'])
        self.assertEqual(access['user_id'], str(self.user.pk))
        self.assertNotEqual(access['jti'], AccessToken(self.access)['jti'])
        self.assertEqual(access['exp'] - access['iat'], 15 * 60)

    def test_refresh_does_not_rotate_or_revoke_the_original_token(self):
        # An old bearer header must not prevent renewal after access expires.
        expired = AccessToken(self.access)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        for attempt in range(2):
            response = self.client.post(
                self.refresh_url, self.data, format='json', HTTP_AUTHORIZATION='Bearer ' + str(expired)
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(set(response.json()), {'access'})
        self.assertEqual(OutstandingToken.objects.get().user, self.user)
        self.assertFalse(BlacklistedToken.objects.exists())

    def test_missing_refresh_field(self):
        self.data = {}
        for response in (self.post_refresh(), self.logout()):
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(response.json(), {'refresh': ['This field is required.']})

    def test_invalid_expired_and_wrong_type_tokens(self):
        # Let Simple JWT set an expiry in the past so the test needs no delay.
        expired = RefreshToken(self.refresh)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        for value, message in (
            ('invalid', 'Token is invalid'),
            (str(expired), 'Token is expired'),
            (self.access, 'Token has wrong type'),
        ):
            with self.subTest(message=message):
                self.data = {'refresh': value}
                for response in (self.post_refresh(), self.logout()):
                    self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
                    self.assertEqual(response.json(), {'detail': message, 'code': 'token_not_valid'})
        self.assertFalse(BlacklistedToken.objects.exists())

    def test_both_posts_require_csrf(self):
        self.client.credentials()
        self.assertEqual(self.post_refresh().status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.logout().status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(BlacklistedToken.objects.exists())

    def test_logout_revokes_the_supplied_refresh_token(self):
        outstanding = OutstandingToken.objects.get(user=self.user)
        self.assertEqual(outstanding.jti, RefreshToken(self.refresh)['jti'])
        response = self.logout()
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b'')
        self.assertEqual(BlacklistedToken.objects.get().token, outstanding)

    def test_blacklisted_token_cannot_refresh_or_log_out_again(self):
        self.assertEqual(self.logout().status_code, status.HTTP_204_NO_CONTENT)
        for response in (self.post_refresh(), self.logout()):
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
            self.assertEqual(response.json(), {
                'detail': 'Token is blacklisted', 'code': 'token_not_valid',
            })
        self.assertEqual(BlacklistedToken.objects.count(), 1)

    def test_logout_can_revoke_a_token_issued_before_blacklist_installation(self):
        # Simulate the old login flow, which left no outstanding row for this token.
        OutstandingToken.objects.get(user=self.user).delete()
        self.assertEqual(self.post_refresh().status_code, status.HTTP_200_OK)
        self.assertEqual(self.logout().status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(BlacklistedToken.objects.get().token.user, self.user)
        self.assertEqual(self.post_refresh().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_access_token_still_authenticates_after_logout(self):
        self.assertEqual(self.logout().status_code, status.HTTP_204_NO_CONTENT)
        request = APIRequestFactory().get('/', HTTP_AUTHORIZATION='Bearer ' + self.access)
        user, token = JWTAuthentication().authenticate(request)
        self.assertEqual(user, self.user)
        self.assertEqual(token['token_type'], 'access')

    def test_logout_leaves_another_login_for_the_same_user_usable(self):
        second = self.client.post('/api/auth/login/', self.credentials, format='json')
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_X_CSRFTOKEN=second['X-CSRFToken'])
        self.assertEqual(self.logout().status_code, status.HTTP_204_NO_CONTENT)
        other_login = {'refresh': second.json()['refresh']}
        response = self.client.post(self.refresh_url, other_login, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_logout_requires_a_valid_access_token(self):
        response = self.client.post(self.logout_url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        expired = AccessToken(self.access)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        for value in ('invalid', str(expired), self.refresh):
            self.access = value
            self.assertEqual(self.logout().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(BlacklistedToken.objects.exists())

    def test_logout_cannot_revoke_another_users_refresh_token(self):
        other_email = 'sam@example.com'
        other = User.objects.create_user(username=other_email, email=other_email)
        UserProfile.objects.create(user=other, is_email_verified=True)
        self.data = {'refresh': str(RefreshToken.for_user(other)), 'user_id': self.user.pk}
        self.assertEqual(self.logout().status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(BlacklistedToken.objects.exists())
        response = self.post_refresh()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(AccessToken(response.json()['access'])['user_id'], str(other.pk))

    def test_unverified_account_cannot_refresh_or_log_out(self):
        self.profile.is_email_verified = False
        self.profile.save()
        self.assertEqual(self.post_refresh().status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.logout().status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(BlacklistedToken.objects.exists())

    def test_inactive_account_cannot_refresh_or_log_out(self):
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.post_refresh().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.logout().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_profile_blocks_refresh_and_logout(self):
        self.profile.delete()
        self.assertEqual(self.post_refresh().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.logout().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_mismatched_addresses_block_refresh_and_logout(self):
        self.user.email = 'different@example.com'
        self.user.save()
        self.assertEqual(self.post_refresh().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.logout().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_deleted_account_cannot_refresh_or_log_out(self):
        self.user.delete()
        self.assertIsNone(OutstandingToken.objects.get().user_id)
        self.assertEqual(self.post_refresh().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.logout().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unsupported_methods(self):
        for url in (self.refresh_url, self.logout_url):
            for method in ('GET', 'HEAD', 'PUT', 'PATCH', 'DELETE'):
                with self.subTest(url=url, method=method):
                    response = self.client.generic(
                        method, url, HTTP_AUTHORIZATION='Bearer ' + self.access
                    )
                    self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(BlacklistedToken.objects.exists())


class ProfileAPITests(APITestCase):
    url = '/api/auth/profile/'

    def setUp(self):
        self.addCleanup(cache.delete, 'throttle_login_127.0.0.1')
        self.client = APIClient(enforce_csrf_checks=True)
        self.password = 'Only for this profile test 76!'
        self.user = User.objects.create_user(
            username='alex@example.com',
            email='alex@example.com',
            first_name='Alex',
            last_name='Rivera',
            password=self.password,
        )
        self.profile = UserProfile.objects.create(user=self.user, is_email_verified=True)

        # Log in through the API so the tests use a real JWT and rotated CSRF cookie.
        start = self.client.options('/api/auth/login/')
        login = self.client.post(
            '/api/auth/login/',
            {'email': self.user.email, 'password': self.password},
            format='json',
            HTTP_X_CSRFTOKEN=start['X-CSRFToken'],
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.csrf = login['X-CSRFToken']
        self.access = login.json()['access']
        self.refresh = login.json()['refresh']
        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer ' + self.access,
            HTTP_X_CSRFTOKEN=self.csrf,
        )

    def test_get_returns_only_the_account_and_nested_profile_fields(self):
        # A read needs only the bearer token.
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + self.access)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {
            'id': self.user.pk,
            'first_name': 'Alex',
            'last_name': 'Rivera',
            'email': self.user.email,
            'profile': {
                'id': str(self.profile.pk),
                'user': self.user.pk,
                'role': 'learner',
                'plan_tier': 'free_beta',
                'is_email_verified': True,
                'created_at': self.profile.created_at.isoformat().replace('+00:00', 'Z'),
                'updated_at': self.profile.updated_at.isoformat().replace('+00:00', 'Z'),
            },
        })

    def test_patch_updates_both_names_and_returns_the_profile(self):
        data = {'first_name': 'Sam', 'last_name': 'Patel'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Sam')
        self.assertEqual(self.user.last_name, 'Patel')
        self.assertEqual(response.json(), self.client.get(self.url).json())
        self.assertEqual(response.json()['profile']['id'], str(self.profile.pk))

    def test_patch_one_name_leaves_the_other_unchanged(self):
        response = self.client.patch(self.url, {'last_name': '  Chen  '}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Alex')
        self.assertEqual(self.user.last_name, 'Chen')

    def test_invalid_name_prevents_the_entire_update(self):
        data = {'first_name': 'Sam', 'last_name': 'x' * 151}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {
            'last_name': ['Ensure this field has no more than 150 characters.'],
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Alex')
        self.assertEqual(self.user.last_name, 'Rivera')

    def test_read_only_and_privileged_input_is_ignored(self):
        data = {
            'first_name': 'Sam',
            'id': self.user.pk + 1,
            'email': 'changed@example.com',
            'username': 'changed@example.com',
            'password': 'Unwanted password change',
            'is_staff': True,
            'is_superuser': True,
            'is_active': False,
            'groups': [1],
            'user_permissions': [1],
            'role': 'admin',
            'plan_tier': 'pro',
            'is_email_verified': False,
            'profile': {'role': 'admin', 'plan_tier': 'pro', 'is_email_verified': False},
        }
        expected = self.client.get(self.url).json()
        expected['first_name'] = 'Sam'
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), expected)
        # Read from PostgreSQL too. Hidden credentials and permissions must stay intact.
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'alex@example.com')
        self.assertEqual(self.user.email, self.user.username)
        self.assertTrue(self.user.check_password(self.password))
        self.assertTrue(self.user.is_active)
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)
        self.assertFalse(self.user.groups.exists())
        self.assertFalse(self.user.user_permissions.exists())
        self.assertEqual(self.client.get(self.url).json(), expected)

    def test_read_only_input_alone_does_not_write_to_the_database(self):
        serializer = ProfileSerializer(
            self.user, data={'email': 'changed@example.com', 'profile': {'role': 'admin'}},
            partial=True,
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data, {})
        # Django skips the save when update_fields is empty.
        with self.assertNumQueries(0):
            serializer.save()

    def test_patch_does_not_restore_stale_account_fields(self):
        # Simulate another update after the request loaded the account.
        serializer = ProfileSerializer(self.user, data={'first_name': 'Sam'}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        User.objects.filter(pk=self.user.pk).update(last_name='Chen', is_active=False)
        serializer.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Sam')
        self.assertEqual(self.user.last_name, 'Chen')
        self.assertFalse(self.user.is_active)

    def test_another_users_id_cannot_select_their_profile(self):
        other = User.objects.create_user(
            username='jo@example.com', email='jo@example.com', first_name='Jo'
        )
        other_profile = UserProfile.objects.create(user=other, is_email_verified=True)
        url = f'{self.url}?id={other.pk}&user_id={other.pk}'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['id'], self.user.pk)
        self.assertEqual(response.json()['profile']['id'], str(self.profile.pk))

        data = {
            'id': other.pk,
            'user_id': other.pk,
            'profile': {'id': str(other_profile.pk), 'user': other.pk},
            'first_name': 'Sam',
        }
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Sam')
        self.assertEqual(other.first_name, 'Jo')
        by_id = self.client.get(f'{self.url}{other.pk}/')
        self.assertEqual(by_id.status_code, status.HTTP_404_NOT_FOUND)

    def assert_profile_access_denied(self, expected_status):
        # A rejected account must get neither a profile response nor a saved edit.
        read = self.client.get(self.url)
        write = self.client.patch(self.url, {'first_name': 'Sam'}, format='json')
        for response in (read, write):
            self.assertEqual(response.status_code, expected_status)
            self.assertNotIn('profile', response.json())
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Alex')

    def test_both_methods_require_authentication(self):
        self.client.credentials(HTTP_X_CSRFTOKEN=self.csrf)
        self.assert_profile_access_denied(status.HTTP_401_UNAUTHORIZED)

    def test_invalid_expired_and_refresh_tokens_cannot_authenticate(self):
        expired = AccessToken(self.access)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        for token in ('invalid', str(expired), self.refresh):
            self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + token, HTTP_X_CSRFTOKEN=self.csrf)
            self.assert_profile_access_denied(status.HTTP_401_UNAUTHORIZED)

    def test_missing_profile_is_rejected_without_creating_a_replacement(self):
        self.profile.delete()
        self.assert_profile_access_denied(status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(UserProfile.objects.filter(user=self.user).exists())

    def test_verification_removed_after_login(self):
        self.profile.is_email_verified = False
        self.profile.save()
        self.assert_profile_access_denied(status.HTTP_403_FORBIDDEN)

    def test_inactive_account_is_denied_after_login(self):
        self.user.is_active = False
        self.user.save()
        self.assert_profile_access_denied(status.HTTP_401_UNAUTHORIZED)

    def test_inconsistent_account_addresses_are_rejected(self):
        self.user.email = 'changed@example.com'
        self.user.save()
        self.assert_profile_access_denied(status.HTTP_401_UNAUTHORIZED)

    def test_patch_requires_csrf_even_with_valid_access(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + self.access)
        response = self.client.patch(self.url, {'first_name': 'Sam'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Alex')

    def test_allowed_methods_and_metadata(self):
        head = self.client.head(self.url)
        self.assertEqual(head.status_code, status.HTTP_200_OK)
        self.assertEqual(head.content, b'')
        options = self.client.options(self.url)
        self.assertEqual(options.status_code, status.HTTP_200_OK)
        self.assertEqual(set(options['Allow'].split(', ')), {'GET', 'PATCH', 'HEAD', 'OPTIONS'})
        for method in ('PUT', 'POST', 'DELETE'):
            with self.subTest(method=method):
                response = self.client.generic(method, self.url)
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
