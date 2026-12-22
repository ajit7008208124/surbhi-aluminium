import django.core.validators
import gallery.models
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='GalleryImage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120)),
                ('category', models.CharField(choices=[('window', 'Windows'), ('door', 'Doors'), ('sliding', 'Sliding systems'), ('other', 'Other')], db_index=True, default='other', max_length=20)),
                ('image', models.ImageField(help_text='JPEG, PNG or WebP; maximum 8 MB.', upload_to=gallery.models.gallery_upload_path, validators=[django.core.validators.FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']), gallery.models.validate_image_size])),
                ('description', models.TextField(blank=True, help_text='Optional details displayed below the photo.')),
                ('is_published', models.BooleanField(db_index=True, default=False, help_text='Select to show this photo in the public gallery.')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'verbose_name': 'gallery photo', 'verbose_name_plural': 'gallery photos', 'ordering': ['-uploaded_at', '-pk']},
        ),
    ]