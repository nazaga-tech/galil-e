"""
URLs principales — Galilée 2026
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('inscriptions.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Personnalisation du site admin Django
admin.site.site_header = "Galilée 2026 — Administration"
admin.site.site_title = "Galilée 2026"
admin.site.index_title = "Tableau de bord"
