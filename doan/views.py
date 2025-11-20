from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse, JsonResponse, FileResponse
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.conf import settings
from django.core.mail import send_mail
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response
from rest_framework.decorators import api_view
from io import BytesIO
from openpyxl import Workbook
from PIL import Image
import numpy as np
import cv2
import pytesseract
import re
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import DangKy, HoaDon, InvoiceLog

# ✅ Cấu hình đường dẫn Tesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Bộ nhớ tạm cho reset password
reset_tokens = {}


def home(request):
    username = request.session.get('username')
    if not username:
        return redirect('login')
    return render(request, 'home.html', {'username': username})


def login_page(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        try:
            user = DangKy.objects.get(username=username, password=password)
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            messages.success(request, f"Chào mừng {user.fullname}!")
            return redirect('home')
        except DangKy.DoesNotExist:
            messages.error(request, "Tên đăng nhập hoặc mật khẩu không đúng!")

    return render(request, 'login.html')


def logout_view(request):
    request.session.flush()
    return redirect('login')


def register_page(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        phone = request.POST.get('phone')

        if DangKy.objects.filter(username=username).exists():
            messages.error(request, "Tên đăng nhập đã tồn tại!")
        elif DangKy.objects.filter(email=email).exists():
            messages.error(request, "Email đã được sử dụng!")
        else:
            DangKy.objects.create(
                fullname=fullname,
                username=username,
                password=password,
                email=email,
                phone=phone
            )
            messages.success(request, "Đăng ký thành công! Vui lòng đăng nhập.")
            return redirect('login')

    return render(request, 'register.html')


def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = DangKy.objects.get(email=email)
            token = get_random_string(32)
            reset_tokens[token] = user.username
            reset_link = request.build_absolute_uri(f"/reset-password/{token}/")

            send_mail(
                subject="🔑 Đặt lại mật khẩu TK Checking",
                message=f"Xin chào {user.fullname},\n\n"
                        f"Nhấn vào liên kết sau để đặt lại mật khẩu:\n{reset_link}\n\n"
                        f"Nếu bạn không yêu cầu, hãy bỏ qua email này.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
            )

            messages.success(request, "✅ Liên kết đặt lại mật khẩu đã được gửi đến email của bạn.")
            return redirect('login')
        except DangKy.DoesNotExist:
            messages.error(request, "❌ Không tìm thấy tài khoản với email này.")

    return render(request, 'forgot_password.html')


def reset_password(request, token):
    username = reset_tokens.get(token)
    if not username:
        messages.error(request, "Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.")
        return redirect('login')

    if request.method == 'POST':
        new_password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if new_password != confirm_password:
            messages.error(request, "Mật khẩu xác nhận không khớp.")
        else:
            user = DangKy.objects.get(username=username)
            user.password = new_password
            user.save()
            del reset_tokens[token]
            messages.success(request, "🔒 Đặt lại mật khẩu thành công! Hãy đăng nhập lại.")
            return redirect('login')

    return render(request, 'reset_password.html', {'token': token})


# ==============================
# 📄 HÓA ĐƠN / LỊCH SỬ / XUẤT FILE
# ==============================

def chinh_sach(request):
    return render(request, 'chinh_sach.html')


def lich_su(request):
    lich_su = HoaDon.objects.all().order_by('-thoi_gian_tao')
    current_time = timezone.localtime(timezone.now())
    return render(request, "lich_su.html", {"lich_su": lich_su, "current_time": current_time})


def export_to_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Danh sách Hóa đơn"
    headers = ["Mã số thuế", "Tên công ty", "Địa chỉ", "Số tài khoản",
               "Ngày hóa đơn", "Số hóa đơn", "Mẫu số", "Ký hiệu", "Tổng tiền"]
    ws.append(headers)

    for hd in HoaDon.objects.all():
        ws.append([
            hd.ma_so_thue, hd.ten_cong_ty, hd.dia_chi, hd.so_tai_khoan,
            hd.ngay_hoa_don, hd.so_hoa_don, hd.mau_so, hd.ky_hieu, hd.tong_tien
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="hoa_don.xlsx"'
    wb.save(response)
    return response


# ==============================
# 🤖 OCR HÓA ĐƠN
# ==============================

@csrf_exempt
@api_view(['POST'])
def ocr_receipt(request):
    try:
        if 'file' not in request.FILES:
            return Response({"error": "Chưa có file nào được tải lên."}, status=400)

        file = request.FILES['file']

        # LƯU ẢNH HÓA ĐƠN VÀO DATABASE
        hd = HoaDon.objects.create(
            file_hoa_don=file,      # 🟩 Đây là ảnh gốc bạn muốn lưu
            nguoi_tai_len=DangKy.objects.get(id=request.session.get("user_id")),
        )

        # Chỉ OCR ảnh
        if not file.content_type.startswith("image/"):
            return Response({
                "error": f"File '{file.name}' không phải là ảnh."
            }, status=400)

        image = Image.open(hd.file_hoa_don.path)  # 🟩 đọc từ file đã lưu
        img = np.array(image)

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

        text = pytesseract.image_to_string(gray, lang='vie')

        # Tách dữ liệu
        data = {
            "ma_so_thue": re.search(r"Mã\s*số\s*thuế[:\s]*([0-9\-]+)", text),
            "ten_cong_ty": re.search(r"(CÔNG TY|Doanh nghiệp|Hộ kinh doanh)[^\n]+", text, re.IGNORECASE),
            "ngay_hoa_don": re.search(r"Ngày\s*[:\-]?\s*([0-9/:\s]+)", text),
            "so_hoa_don": re.search(r"Số\s*hóa\s*đơn[:\-]?\s*([A-Z0-9\-]+)", text),
            "tong_tien": re.search(r"(Tổng\s*(?:cộng|tiền)[^\d]*)([\d.,]+)", text),
        }

        parsed = {k: (v.group(1).strip() if v else None) for k, v in data.items()}

        # Cập nhật hóa đơn
        hd.ma_so_thue = parsed.get("ma_so_thue")
        hd.ten_cong_ty = parsed.get("ten_cong_ty")
        hd.ngay_hoa_don = parsed.get("ngay_hoa_don")
        hd.so_hoa_don = parsed.get("so_hoa_don")
        hd.tong_tien = parsed.get("tong_tien")
        hd.save()

        return Response({
            "status": "success",
            "raw_text": text,
            "data": parsed
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({"status": "error", "error": str(e)}, status=500)

#admin
def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_staff:
                login(request, user)
                return redirect("admin_dashboard")
            else:
                messages.error(request, "Bạn không có quyền truy cập!")
        else:
            messages.error(request, "Sai tên đăng nhập hoặc mật khẩu.")
    return render(request, "admin_login.html")


def xem_hoa_don(request, id):
    hd = HoaDon.objects.get(id=id)

    # Lưu nhật ký
    if request.user.is_authenticated:
        InvoiceLog.objects.create(
            user = request.user,
            hoadon = hd,
            action = "xem"
        )

    return render(request, 'doan/xem_hoa_don.html', {"hd": hd})
