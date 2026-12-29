from rest_framework import serializers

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
