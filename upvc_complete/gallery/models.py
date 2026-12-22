from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


def gallery_upload_path(instance, filename):
    return f'gallery/{uuid4().hex}{Path(filename).suffix.lower()}'


def validate_image_size(image):
    if image.size > 8 * 1024 * 1024:
        raise ValidationError('Please upload an image no larger than 8 MB.')


class GalleryImage(models.Model):
    class Category(models.TextChoices):
        WINDOW = 'window', 'Windows'
        DOOR = 'door', 'Doors'
        SLIDING = 'sliding', 'Sliding systems'
        OTHER = 'other', 'Other'

    title = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER, db_index=True)
    image = models.ImageField(upload_to=gallery_upload_path, validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']), validate_image_size], help_text='JPEG, PNG or WebP; maximum 8 MB.')
    description = models.TextField(blank=True, help_text='Optional details displayed below the photo.')
    is_published = models.BooleanField(default=False, db_index=True, help_text='Select to show this photo in the public gallery.')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at', '-pk']
        verbose_name = 'gallery photo'
        verbose_name_plural = 'gallery photos'

    def __str__(self):
        return self.title