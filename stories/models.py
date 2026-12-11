from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify
from django.utils import timezone

from core.validators import validate_image_size


class Story(models.Model):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    excerpt = models.CharField(max_length=320)
    body = models.TextField()
    photograph = models.ImageField(upload_to="stories/", blank=True, validators=[validate_image_size])
    published_at = models.DateTimeField(null=True, blank=True)
    is_published = models.BooleanField(default=False, db_index=True)
    consent_confirmed = models.BooleanField(default=False, help_text="Confirm that publication consent and safeguarding review are complete.")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-published_at", "-created_at")

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:180] or "story"
            slug = base
            counter = 2
            while Story.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.is_published and not self.consent_confirmed:
            raise ValidationError({"consent_confirmed": "Confirm publication consent and safeguarding review before publishing."})
