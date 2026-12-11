from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify

from core.validators import validate_image_size


class Campaign(models.Model):
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    summary = models.CharField(max_length=280)
    description = models.TextField()
    image = models.ImageField(upload_to="campaigns/", validators=[validate_image_size])
    goal_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("1.00"))])
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-is_featured", "-created_at")
        indexes = [models.Index(fields=("is_active", "is_featured"))]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:160] or "campaign"
            slug = base
            counter = 2
            while Campaign.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def verified_total(self):
        return self.donations.filter(status="succeeded").aggregate(total=models.Sum("amount"))["total"] or Decimal("0.00")

    @property
    def progress_percent(self):
        if not self.goal_amount:
            return 0
        return min(100, round(self.verified_total * 100 / self.goal_amount))

    def __str__(self):
        return self.title
