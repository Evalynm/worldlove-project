from django.db import models

from .validators import validate_image_size

# Create your models here.
from django.db import models


class Founder(models.Model):
    name = models.CharField(max_length=160)
    country = models.CharField(max_length=100)
    position = models.CharField(max_length=160)
    photograph = models.ImageField(upload_to="founders/", validators=[validate_image_size])
    biography = models.TextField(blank=True)
    social_links = models.JSONField(default=dict, blank=True)
    is_published = models.BooleanField(default=True, db_index=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "name")

    def __str__(self):
        return self.name
