from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from core import views
from gallery import views as gallery_views

urlpatterns = [
    path('', views.home, name='home'),
    path('gallery/', gallery_views.gallery_list, name='gallery'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/enquiries/', views.inquiry_list, name='inquiry_list'),
    path('dashboard/notifications/', views.inquiry_notifications, name='inquiry_notifications'),
    path('dashboard/inquiries/<int:pk>/read/', views.mark_inquiry_read, name='mark_inquiry_read'),
    path('admin/', admin.site.urls),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='login.html',
            authentication_form=views.StaffAuthenticationForm,
            next_page='dashboard',
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)