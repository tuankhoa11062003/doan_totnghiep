from django.db import models
from django.utils import timezone

class DangKy(models.Model):

    ROLE_CHOICES = [
        ("admin", "Quản trị viên"),
        ("staff", "Nhân viên"),
        ("reviewer", "Người kiểm duyệt"),
        ("viewer", "Xem dữ liệu"),
    ]

    fullname = models.CharField(max_length=255)
    username = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="viewer")
    created_at = models.DateTimeField(auto_now_add=True)
    file_hoa_don = models.ImageField(upload_to="hoa_don_uploads/", blank=True, null=True)

    thoi_gian_tao = models.DateTimeField(auto_now_add=True)



class HoaDon(models.Model):
    file_hoa_don = models.FileField(upload_to='hoa_don/', blank=True, null=True)
    nguoi_upload = models.ForeignKey(DangKy, on_delete=models.SET_NULL, null=True)


    ma_so_thue = models.CharField("Mã số thuế", max_length=50, blank=True, null=True)
    ten_cong_ty = models.CharField("Tên công ty", max_length=255, blank=True, null=True)
    dia_chi = models.TextField("Địa chỉ", blank=True, null=True)
    so_tai_khoan = models.CharField("Số tài khoản", max_length=100, blank=True, null=True)
    ngay_hoa_don = models.CharField("Ngày hóa đơn", max_length=50, blank=True, null=True)
    so_hoa_don = models.CharField("Số hóa đơn", max_length=50, blank=True, null=True)
    mau_so = models.CharField("Mẫu số", max_length=50, blank=True, null=True)
    ky_hieu = models.CharField("Ký hiệu", max_length=50, blank=True, null=True)
    tong_tien = models.CharField("Tổng tiền", max_length=100, blank=True, null=True)
    thoi_gian_tao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ten_cong_ty or 'Không tên'} - {self.so_hoa_don or '---'}"

        


class InvoiceLog(models.Model):
    user = models.ForeignKey(DangKy, on_delete=models.CASCADE)
    hoadon = models.ForeignKey(HoaDon, on_delete=models.CASCADE)
    action = models.CharField(max_length=50, default="tra_cuu")  # tra_cuu / xem / xử lý
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} - {self.hoadon.so_hoa_don} - {self.action}"
