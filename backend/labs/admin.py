from django.contrib import admin

from .models import Track


# Use Django's standard forms and permissions to manage tracks.
@admin.register(Track)
class TrackAdmin(admin.ModelAdmin):
    # Staff can check the URL label, order and publication status at a glance.
    list_display = ['name', 'slug', 'display_order', 'is_published']
