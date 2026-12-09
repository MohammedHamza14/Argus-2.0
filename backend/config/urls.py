import os
from pathlib import Path
from django.contrib import admin
from django.urls import path, re_path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse, FileResponse

def serve_spa(request, path=''):
    index_file = settings.FRONTEND_DIST_DIR / 'index.html'
    if index_file.exists():
        with open(index_file, 'r', encoding='utf-8') as f:
            return HttpResponse(f.read(), content_type='text/html')
    return HttpResponse(
        "<h1>Sentinel CCTV Backend Active</h1><p>Frontend dist not found. Run 'npm run build' inside frontend directory.</p>",
        content_type='text/html'
    )

def serve_dist_asset(request, path):
    file_path = settings.FRONTEND_DIST_DIR / path
    if file_path.exists() and file_path.is_file():
        return FileResponse(open(file_path, 'rb'))
    index_file = settings.FRONTEND_DIST_DIR / 'index.html'
    if index_file.exists():
        with open(index_file, 'r', encoding='utf-8') as f:
            return HttpResponse(f.read(), content_type='text/html')
    return HttpResponse(status=404)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    re_path(r'^(assets/.*)$', serve_dist_asset),
    re_path(r'^(?!api/|media/|admin/).*$', serve_spa),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
