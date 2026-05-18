from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from data_bundles.views import dashboard_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard_view, name='home'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('accounts/', include('accounts.urls')),
    path('wallet/', include('wallet.urls')),
    path('data/', include('data_bundles.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
