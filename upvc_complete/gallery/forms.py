from pathlib import Path

from django import forms

from .models import GalleryImage


class GalleryImageAdminForm(forms.ModelForm):
    class Meta:
        model = GalleryImage
        fields = '__all__'

    def clean_image(self):
        image = self.cleaned_data.get('image')
        # Existing FieldFile values have already been validated during upload.
        if image and hasattr(image, 'image'):
            formats = {'JPEG': {'.jpg', '.jpeg'}, 'PNG': {'.png'}, 'WEBP': {'.webp'}}
            image_format = image.image.format
            if Path(image.name).suffix.lower() not in formats.get(image_format, set()):
                raise forms.ValidationError('The image content must match its JPEG, PNG or WebP file extension.')
        return image