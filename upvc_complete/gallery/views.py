from django.core.paginator import Paginator
from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .models import GalleryImage


# These stock photos are design references, not claims about completed projects.
INSPIRATION_PHOTOS = (
    {'category': 'window', 'label': 'Windows', 'title': 'Modern framed windows', 'alt': 'Large windows overlooking an enclosed balcony', 'id': '5691472'},
    {'category': 'window', 'label': 'Windows', 'title': 'Light-filled window design', 'alt': 'Contemporary apartment with large glass windows', 'id': '6908371'},
    {'category': 'door', 'label': 'Doors', 'title': 'Glass entrance doors', 'alt': 'Contemporary glass and metal double entrance doors', 'id': '7638806'},
    {'category': 'door', 'label': 'Doors', 'title': 'Glass interior doors', 'alt': 'Glass doors opening into a contemporary conference room', 'id': '6008847'},
    {'category': 'sliding', 'label': 'Sliding systems', 'title': 'Sliding glass doors', 'alt': 'Bright bedroom with large sliding glass doors', 'id': '7587855'},
    {'category': 'sliding', 'label': 'Sliding systems', 'title': 'Open-plan glass doors', 'alt': 'Modern living room with glass doors opening toward a pool', 'id': '8134753'},
    {'category': 'other', 'label': 'Other', 'title': 'Frame details', 'alt': 'A person examining an aluminium window frame section', 'id': '9729590'},
    {'category': 'other', 'label': 'Other', 'title': 'Aluminium frame example', 'alt': 'People examining an aluminium window frame', 'id': '9729583'},
)


@require_GET
def gallery_list(request):
    category = request.GET.get('category', '')
    if category not in GalleryImage.Category.values:
        category = ''
    photos = GalleryImage.objects.filter(is_published=True) if settings.GALLERY_UPLOADS_ENABLED else GalleryImage.objects.none()
    if category:
        photos = photos.filter(category=category)
    page = Paginator(photos, 12).get_page(request.GET.get('page'))
    return render(request, 'gallery/gallery.html', {
        'page_obj': page,
        'category': category,
        'categories': GalleryImage.Category.choices,
        'inspiration_photos': [photo for photo in INSPIRATION_PHOTOS if not category or photo['category'] == category] if page.number == 1 else [],
    })