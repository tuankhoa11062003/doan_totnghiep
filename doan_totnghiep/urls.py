from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [

    # ⚙ Django admin mặc định
    path('django_admin/', admin.site.urls),

    # ⚙ API OCR, export excel, upload file...
    path('api/', include('doan.urls')),

    # ⚙ Website người dùng (home, login, upload, lịch sử...)
    path('', include('doan.urls')),

    # ⚙ Admin tùy chỉnh của bạn
    path('admin_doan/', include('admin_doan.urls')),
]

# Hỗ trợ upload ảnh hóa đơn + file media
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
