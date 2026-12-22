from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    CATEGORY = [('window', 'Window'), ('door', 'Door'), ('sliding', 'Sliding')]

    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=CATEGORY)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=50, default='White')
    price_per_sqft = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    stock = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Customer(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Inquiry(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False, db_index=True)

    class Meta:
        verbose_name = 'enquiry'
        verbose_name_plural = 'enquiries'

    def __str__(self):
        return f'{self.name} - {self.phone}'


class Quote(models.Model):
    STATUS = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    width_mm = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    height_mm = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    unit_rate = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=12, choices=STATUS, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def area_sqft(self):
        return Decimal(self.width_mm) * Decimal(self.height_mm) / Decimal('92903.04')

    @property
    def total(self):
        return (self.area_sqft * self.unit_rate * self.quantity).quantize(Decimal('0.01'))

    def save(self, *args, **kwargs):
        if not self.pk and not self.unit_rate:
            self.unit_rate = self.product.price_per_sqft
        super().save(*args, **kwargs)

    def __str__(self):
        return f'QT-{self.pk or "New"} / {self.customer}'


class Order(models.Model):
    STATUS = [
        ('new', 'New'),
        ('production', 'In production'),
        ('installation', 'Installation'),
        ('completed', 'Completed'),
    ]

    quote = models.OneToOneField(Quote, on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS, default='new')
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f'Order #{self.pk}'