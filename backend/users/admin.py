from django.contrib import admin

from .models import UserProfile


# Manage DevLaunch profiles separately from Django's built-in User admin.
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'plan_tier', 'is_email_verified']
    # Follow the user relationship to search the account's username or email.
    search_fields = ['user__username', 'user__email']
    list_filter = ['role', 'plan_tier', 'is_email_verified']
