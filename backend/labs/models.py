import uuid

from django.db import models


class Track(models.Model):
    # Django generates a new UUID for each track. Staff never type this ID.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Learners see this title, for example "React Engineering".
    name = models.CharField(max_length=100)

    # A short label such as "react" identifies one track in catalogue URLs.
    slug = models.SlugField(max_length=50, unique=True)

    # Explain what learners will practice in this track.
    description = models.TextField()

    # Store the catalogue icon's name, such as "atom", as plain text.
    icon_name = models.CharField()

    # Lower numbers put a track earlier when the catalogue sorts by this field.
    display_order = models.SmallIntegerField(default=0)

    # New tracks start unpublished so staff can prepare them before release.
    is_published = models.BooleanField(default=False)

    # Record when the track is first saved.
    created_at = models.DateTimeField(auto_now_add=True)

    # Refresh the edit time on each ordinary save.
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Keep the table name specified in the database design for the labs app.
        db_table = 'curriculum_track'

    def __str__(self):
        # Show the title when Django displays a track in Admin.
        return self.name;
