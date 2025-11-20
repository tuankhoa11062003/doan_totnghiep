from django.contrib import admin
from .models import HoaDon
from .models import DangKy


@admin.register(HoaDon)
class HoaDonAdmin(admin.ModelAdmin):
    list_display = (
        'ma_so_thue',
        'ten_cong_ty',
        'dia_chi',
        'so_tai_khoan',
        'ngay_hoa_don',
        'so_hoa_don',
        'mau_so',
        'ky_hieu',
        'tong_tien',
        'file_hoa_don',
        'thoi_gian_tao',
    )
    search_fields = ("ma_so_thue", "ten_cong_ty", "so_hoa_don")
    list_filter = ("ngay_hoa_don",)

@admin.register(DangKy)
class DangKyAdmin(admin.ModelAdmin):
    list_display = ('fullname', 'username', 'email', 'phone', 'created_at')
    search_fields = ('fullname', 'username', 'email')
