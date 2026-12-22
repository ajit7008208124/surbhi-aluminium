from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .models import Customer, Inquiry, Order, Product, Quote


class StaffAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError(
                'This account does not have staff access. Please contact an administrator.',
                code='not_staff',
            )


class InquiryForm(forms.ModelForm):
    class Meta:
        model = Inquiry
        fields = ['name', 'phone', 'product', 'message']
        widgets = {
            key: forms.TextInput(attrs={'class': 'form-control', 'placeholder': key.title()})
            for key in ['name', 'phone']
        }
        widgets['product'] = forms.Select(attrs={'class': 'form-select'})
        widgets['message'] = forms.Textarea(attrs={'class': 'form-control', 'rows': 3})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(active=True).order_by(
            'category', 'name'
        )


def home(request):
    products = Product.objects.filter(active=True).order_by('category', 'name')
    form = InquiryForm(request.POST if request.method == 'POST' else None)

    if request.method == 'POST':
        is_async = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        if form.is_valid():
            form.save()
            text = (
                'Thank you! Your enquiry has been received. '
                'Our team can contact you to discuss your project.'
            )
            if is_async:
                return JsonResponse({'success': True, 'message': text})
            messages.success(request, text)
            return redirect('home')
        if is_async:
            return JsonResponse({'success': False, 'errors': form.errors.get_json_data()}, status=400)

    return render(request, 'home.html', {'products': products, 'form': form})


@staff_member_required(login_url='login')
def dashboard(request):
    context = {
        'products': Product.objects.count(),
        'customers': Customer.objects.count(),
        'quotes': Quote.objects.count(),
        'orders': Order.objects.count(),
        'inquiries': Inquiry.objects.select_related('product').order_by('is_read', '-created_at')[:30],
        'unread_inquiries': Inquiry.objects.filter(is_read=False).count(),
        'recent_quotes': Quote.objects.select_related('customer', 'product').order_by('-id')[:6],
    }
    return render(request, 'dashboard.html', context)


@staff_member_required(login_url='login')
@require_GET
@never_cache
def inquiry_list(request):
    status = request.GET.get('status', 'all')
    if status not in ('all', 'unread', 'read'):
        status = 'all'
    query = request.GET.get('q', '').strip()[:100]
    inquiries = Inquiry.objects.select_related('product').order_by('is_read', '-created_at', '-pk')

    if status == 'unread':
        inquiries = inquiries.filter(is_read=False)
    elif status == 'read':
        inquiries = inquiries.filter(is_read=True)
    if query:
        inquiries = inquiries.filter(
            Q(name__icontains=query)
            | Q(phone__icontains=query)
            | Q(message__icontains=query)
            | Q(product__name__icontains=query)
        )

    page = Paginator(inquiries, 20).get_page(request.GET.get('page'))
    return render(request, 'inquiries.html', {
        'page_obj': page,
        'status': status,
        'query': query,
        'total_inquiries': Inquiry.objects.count(),
        'unread_inquiries': Inquiry.objects.filter(is_read=False).count(),
    })


@staff_member_required(login_url='login')
@require_GET
@never_cache
def inquiry_notifications(request):
    return JsonResponse({'unread_count': Inquiry.objects.filter(is_read=False).count()})


@staff_member_required(login_url='login')
@require_POST
def mark_inquiry_read(request, pk):
    inquiry = get_object_or_404(Inquiry, pk=pk)
    if not inquiry.is_read:
        inquiry.is_read = True
        inquiry.save(update_fields=['is_read'])

    if request.POST.get('source') == 'inbox':
        params = {
            'status': request.POST.get('status', 'all'),
            'q': request.POST.get('q', '')[:100],
            'page': request.POST.get('page', '1'),
        }
        return redirect(f"{reverse('inquiry_list')}?{urlencode(params)}")
    return redirect(f"{reverse('dashboard')}#inquiries")