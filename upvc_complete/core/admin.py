from django.contrib import admin

from .models import Customer, Inquiry, Order, Product, Quote

admin.site.site_header = 'Surbhi Aluminium ERP Administration'
admin.site.site_title = 'Surbhi Aluminium ERP'
admin.site.index_title = 'Business management'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price_per_sqft', 'stock', 'active')
    list_filter = ('category', 'active')
    search_fields = ('name', 'color', 'description')
    ordering = ('name',)
    fieldsets = (
        ('Product details', {'fields': ('name', 'category', 'color', 'description')}),
        ('Pricing and availability', {'fields': ('price_per_sqft', 'stock', 'active')}),
    )


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email')
    search_fields = ('name', 'phone', 'email')
    ordering = ('name',)


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'product', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('name', 'phone', 'message')
    readonly_fields = ('created_at',)
    list_select_related = ('product',)
    ordering = ('-created_at', '-pk')
    actions = ('mark_read', 'mark_unread')

    @admin.action(permissions=['change'], description='Mark selected enquiries as read')
    def mark_read(self, request, queryset):
        count = queryset.update(is_read=True)
        self.message_user(request, f'{count} enquiries marked as read.')

    @admin.action(permissions=['change'], description='Mark selected enquiries as unread')
    def mark_unread(self, request, queryset):
        count = queryset.update(is_read=False)
        self.message_user(request, f'{count} enquiries marked as unread.')


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'product', 'quantity', 'status', 'display_total')
    list_filter = ('status',)
    search_fields = ('customer__name', 'customer__phone', 'product__name')
    list_select_related = ('customer', 'product')
    ordering = ('-created_at', '-pk')

    @admin.display(description='Total (₹)')
    def display_total(self, obj):
        return obj.total


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'quote', 'status', 'due_date')
    list_filter = ('status',)
    search_fields = ('quote__customer__name', 'quote__customer__phone', 'quote__product__name')
    list_select_related = ('quote',)
    ordering = ('-pk',)