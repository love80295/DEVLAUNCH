from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from django.core import validators
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from psycopg.errors import UniqueViolation
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.serializers import (
    TokenBlacklistSerializer,
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)

from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile

        # Fields returned in the API response
        fields = [
            'id',
            'user',
            'role',
            'plan_tier',
            'is_email_verified',
            'created_at',
            'updated_at'
        ]

        # Fields that users cannot modify
        read_only_fields = [
            'id',
            'user',
            'role',
            'plan_tier',
            'is_email_verified',
            'created_at',
            'updated_at'
        ]


class RegisterSerializer(serializers.ModelSerializer):
    # Normalize the address before checking email syntax, including Unicode input.
    email = serializers.CharField()
    # Keep intentional spaces in passwords and never include either value in output.
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    duplicate_email_message = 'An account with this email already exists.'

    class Meta:
        model = User
        # Clients cannot choose a username, permissions, role or subscription plan.
        fields = ['first_name', 'last_name', 'email', 'password', 'confirm_password']

    def validate_email(self, value):
        # Use one spelling for login and contact, keeping dots and plus tags.
        email = User.normalize_username(value.strip()).lower()
        validators.validate_email(email)

        # Reuse Django's username character rules and 150-character limit.
        username_field = User._meta.get_field('username')
        username_field.run_validators(email)

        # Q with | checks either column, including accounts entered manually in Admin.
        matching_accounts = User.objects.filter(Q(username__iexact=email) | Q(email__iexact=email))
        if matching_accounts.exists():
            raise serializers.ValidationError(self.duplicate_email_message)
        return email

    def validate_password(self, value):
        # Reject an all-space password without changing a valid password.
        if not value.strip():
            raise serializers.ValidationError('Password cannot contain only whitespace.')
        return value

    def validate(self, attrs):
        # The default ModelSerializer update would assign a raw password directly.
        if self.instance is not None:
            raise serializers.ValidationError('Registration can only create a new account.')

        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})

        # An unsaved account lets Django compare the password with the names and email.
        user = User(
            username=attrs['email'],
            email=attrs['email'],
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )
        try:
            # Run all configured password checks once, with the account details available.
            password_validation.validate_password(attrs['password'], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': error.messages}) from error
        return attrs

    def create(self, validated_data):
        # Confirmation is only used for comparison and has no database column.
        validated_data.pop('confirm_password')
        email = validated_data['email']

        try:
            # Roll back the account too if saving the profile fails.
            with transaction.atomic():
                # Django hashes the password. Only pass the approved account fields.
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=validated_data['password'],
                    first_name=validated_data.get('first_name', ''),
                    last_name=validated_data.get('last_name', ''),
                )
                # Model defaults give every new learner a free beta, unverified profile.
                UserProfile.objects.create(user=user)
        except IntegrityError as error:
            # Another signup may have claimed the username after validate_email().
            # After rollback, translate only that PostgreSQL constraint violation.
            cause = error.__cause__
            if (
                isinstance(cause, UniqueViolation)
                and cause.diag.constraint_name == 'auth_user_username_key'
            ):
                raise serializers.ValidationError({'email': [self.duplicate_email_message]}) from error
            raise
        return user


class LoginSerializer(TokenObtainPairSerializer):
    # DRF passes the validated email to Simple JWT as Django's username.
    email = serializers.CharField(source='username', write_only=True)

    # Use the same error for unknown addresses, bad passwords and inactive accounts.
    default_error_messages = {'no_active_account': 'Invalid email or password.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Simple JWT adds a username input. The client only needs email and password.
        self.fields.pop('username')
        # The built-in password field is write-only. Preserve spaces as signup does.
        self.fields['password'].trim_whitespace = False

    def validate_email(self, value):
        # Apply the same normalization and username restrictions as registration.
        email = User.normalize_username(value.strip()).lower()
        validators.validate_email(email)
        User._meta.get_field('username').run_validators(email)
        return email

    @classmethod
    def get_token(cls, user):
        # Simple JWT calls this after Django authenticates the active account.
        # Manual accounts may have inconsistent addresses or no profile.
        if user.username != user.email or not hasattr(user, 'profile'):
            raise AuthenticationFailed(cls.default_error_messages['no_active_account'])

        # Check verification before asking Simple JWT to issue either token.
        if not user.profile.is_email_verified:
            raise PermissionDenied('Email verification is required.')
        return super().get_token(user)

    def validate(self, attrs):
        # Let Simple JWT call Django's authenticate() and build the token pair.
        data = super().validate(attrs)

        # Include only the account summary promised by the login contract.
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'role': self.user.profile.role,
            'plan_tier': self.user.profile.plan_tier,
            'is_email_verified': self.user.profile.is_email_verified,
        }
        return data


def validate_token_account(user):
    # The account or its verification may have changed since login.
    if not user.is_active or user.username != user.email or not hasattr(user, 'profile'):
        raise AuthenticationFailed('No active account found for the given token.')
    if not user.profile.is_email_verified:
        raise PermissionDenied('Email verification is required.')


class RefreshSerializer(TokenRefreshSerializer):
    # The submitted secret is input only. Simple JWT builds the response.
    refresh = serializers.CharField(write_only=True)

    def validate(self, attrs):
        # Verify the refresh token before trusting the account ID inside it.
        refresh = self.token_class(attrs['refresh'])
        try:
            user = User.objects.select_related('profile').get(pk=refresh.get('user_id'))
            validate_token_account(user)
            # Simple JWT handles access token creation and any configured rotation.
            return super().validate(attrs)
        except User.DoesNotExist as error:
            # The account can disappear before either lookup, including Simple JWT's.
            raise AuthenticationFailed(self.error_messages['no_active_account']) from error


class LogoutSerializer(TokenBlacklistSerializer):
    def validate_refresh(self, value):
        # DRF has authenticated the access token. Check the signed refresh token
        # belongs to that same account before the parent serializer revokes it.
        user = self.context['request'].user
        validate_token_account(user)
        refresh = self.token_class(value)
        if refresh.get('user_id') != str(user.pk):
            raise PermissionDenied('This refresh token belongs to another account.')
        return value


class ProfileSerializer(serializers.ModelSerializer):
    # Follow user.profile to show DevLaunch details without accepting nested edits.
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        # DRF uses Django's name fields and their 150-character limits.
        # Passwords and administrative permissions are never part of this API.
        fields = ['id', 'first_name', 'last_name', 'email', 'profile']
        read_only_fields = ['id', 'email']

    def update(self, instance, validated_data):
        if 'first_name' in validated_data:
            instance.first_name = validated_data['first_name']
        if 'last_name' in validated_data:
            instance.last_name = validated_data['last_name']

        # Save only the submitted names. A full User save could overwrite a
        # password or permission change made since authentication loaded the user.
        instance.save(update_fields=validated_data.keys())
        return instance
