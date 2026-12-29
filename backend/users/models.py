import uuid

from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    # Each pair contains the stored value and the label shown in Django Admin.
    ROLE_CHOICES = [
        ('learner', 'Learner'),
        ('reviewer', 'Reviewer'),
        ('admin', 'Admin'),
    ]
    PLAN_CHOICES = [
        ('free_beta', 'Free beta'),
        ('free', 'Free'),
        ('pro', 'Pro'),
    ]

    # The database design specifies a UUID for the profile's own ID.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # PostgreSQL stores the account's integer ID in a unique user_id column.
    # Each user can have one profile. For example, User.objects.get(pk=1).profile
    # reads it. Deleting the user through Django also deletes the profile.
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')

    # This role controls DevLaunch features. Django Admin uses separate staff permissions.
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='learner')

    # New learners start on the free beta plan.
    plan_tier = models.CharField(max_length=20, choices=PLAN_CHOICES, default='free_beta')

    # Only mark the address as verified after the user proves ownership.
    is_email_verified = models.BooleanField(default=False)

    # Django records when the profile is first saved.
    created_at = models.DateTimeField(auto_now_add=True)

    # Django refreshes this timestamp on each normal profile save.
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Choices validate forms. These checks also protect direct database writes.
        # it is a security feature by which is serializers get by passed to 
        # database koi galat value na daalde
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=['learner', 'reviewer', 'admin']),
                name='profile_valid_role',
            ),
            models.CheckConstraint(
                condition=models.Q(plan_tier__in=['free_beta', 'free', 'pro']),
                name='profile_valid_plan',
            ),
        ]

    def __str__(self):
        # Show the account name when Django displays the profile.
        return self.user.username
