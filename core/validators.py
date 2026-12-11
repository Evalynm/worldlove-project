from django.core.exceptions import ValidationError


MAX_IMAGE_SIZE = 8 * 1024 * 1024


def validate_image_size(image):
    if image.size > MAX_IMAGE_SIZE:
        raise ValidationError("Image files must be 8 MB or smaller.")
