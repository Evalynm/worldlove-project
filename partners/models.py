from django.db import models
from django.utils.text import slugify

from core.validators import validate_image_size


class PartnerInquiry(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        REVIEWING = "reviewing", "Reviewing"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"

    organization = models.CharField(max_length=180)
    contact_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=24, blank=True)
    website = models.URLField(blank=True)
    category = models.CharField(max_length=120)
    support_type = models.CharField(max_length=280)
    message = models.TextField(max_length=3000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW, db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    admin_notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-submitted_at",)

    def __str__(self):
        return f"{self.organization} · {self.get_status_display()}"


class Partner(models.Model):
    class Category(models.TextChoices):
        HUMANITARIAN = "humanitarian", "Humanitarian organization"
        INTERNATIONAL = "international", "International development"
        COMMUNITY = "community", "Community organization"
        CORPORATE = "corporate", "Corporate partner"
        EDUCATION = "education", "Educational institution"
        HEALTH = "health", "Healthcare partner"
        OTHER = "other", "Other"

    organization_name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    logo = models.ImageField(upload_to="partners/", validators=[validate_image_size])
    description = models.TextField()
    website_url = models.URLField(blank=True)
    category = models.CharField(max_length=24, choices=Category.choices)
    is_approved = models.BooleanField(default=False, db_index=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("display_order", "organization_name")

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.organization_name)[:180] or "partner"
            slug = base
            counter = 2
            while Partner.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.organization_name
