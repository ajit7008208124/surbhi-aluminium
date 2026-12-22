from django.contrib import admin
from django.conf import settings
from django.utils.html import format_html

from .forms import GalleryImageAdminForm
from .models import GalleryImage


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    form = GalleryImageAdminForm
    list_display = ('thumbnail', 'title', 'category', 'is_published', 'uploaded_at')
    list_filter = ('is_published', 'category', 'uploaded_at')
    search_fields = ('title', 'description')
    readonly_fields = ('preview', 'uploaded_at')
    list_per_page = 25
    actions = ('publish_photos', 'unpublish_photos')
    fieldsets = (
        ('Photo details', {'fields': ('title', 'category', 'description')}),
        ('Image and visibility', {'fields': ('image', 'preview', 'is_published', 'uploaded_at')}),
    )

    def has_module_permission(self, request):
        return settings.GALLERY_UPLOADS_ENABLED and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return settings.GALLERY_UPLOADS_ENABLED and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return settings.GALLERY_UPLOADS_ENABLED and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return settings.GALLERY_UPLOADS_ENABLED and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return settings.GALLERY_UPLOADS_ENABLED and super().has_delete_permission(request, obj)

    @admin.display(description='Photo')
    def thumbnail(self, obj):
        if not obj.image:
            return '—'
        return format_html('<img src="{}" alt="" style="width:75px;height:55px;object-fit:cover;border-radius:6px">', obj.image.url)

    @admin.display(description='Current image')
    def preview(self, obj):
        if not obj.image:
            return 'Save a photo to see its preview.'
        return format_html('<img src="{}" alt="{}" style="max-width:320px;max-height:220px;object-fit:contain;border-radius:8px">', obj.image.url, obj.title)

    @admin.action(permissions=['change'], description='Publish selected photos')
    def publish_photos(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=True)} photos published.')

    @admin.action(permissions=['change'], description='Unpublish selected photos')
    def unpublish_photos(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=False)} photos unpublished.')