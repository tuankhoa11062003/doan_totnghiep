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
import base64
import json
from .models import DangKy, HoaDon, InvoiceLog
from openai import OpenAI

# ✅ Cấu hình đường dẫn Tesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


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

def call_openai_ocr(image_path):
    # Đọc ảnh
    img = cv2.imread(image_path)

    # Tiền xử lý ảnh để tăng chất lượng OCR
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

    # Resize nếu ảnh nhỏ
    gray = cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_LINEAR)

    # OCR với Tesseract
    config = r"--oem 3 --psm 6 -l vie+eng"
    text = pytesseract.image_to_string(gray, config=config)

    # Trích xuất thông tin bằng regex
    def extract(regex, text):
        match = re.search(regex, text, re.IGNORECASE)
        return match.group(1).strip() if match else None

    mst = extract(r"(mã số thuế|mst)[^\d]{0,10}(\d{10,14})", text)
    ten_cong_ty = extract(r"(CÔNG TY[\sA-Z0-9\.\-,]{5,80})", text)
    ngay_hoa_don = extract(r"(ngày|date)[^\d]{0,10}(\d{1,2}[\/\.\-]\d{1,2}[\/\.\-]\d{2,4})", text)
    so_hoa_don = extract(r"(Số HĐ|Số hóa đơn|Invoice No)[^\d]{0,10}(\d{6,12})", text)
    tong_tien = extract(r"(Tổng tiền thanh toán|Total)[^\d]+([\d\.,]+)", text)


    # JSON tương tự OpenAI trả về
    result = {
        "ma_so_thue": mst,
        "ten_cong_ty": ten_cong_ty,
        "ngay_hoa_don": ngay_hoa_don,
        "so_hoa_don": so_hoa_don,
        "tong_tien": tong_tien,
        "raw_text": text
    }

    return json.dumps(result, ensure_ascii=False)

import re

def clean_text_segment(text):
    """Làm sạch sơ bộ văn bản để regex dễ bắt hơn"""
    if not text: return ""
    return text.strip().replace(":", "").replace(".", "").replace("\n", " ")

def extract_flexible(patterns, text, is_number=False):
    """
    Hàm tìm kiếm đa mẫu: Thử lần lượt các regex trong danh sách 'patterns'.
    Nếu tìm thấy trả về ngay.
    """
    for pattern in patterns:
        try:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                # Lấy group đầu tiên có dữ liệu
                result = next((m for m in match.groups() if m), None)
                if result:
                    result = result.strip()
                    # Nếu cần lấy số, lọc bỏ ký tự lạ
                    if is_number:
                        result = re.sub(r"[^0-9,\.]", "", result)
                    return result
        except:
            continue
    return ""

def parse_minvoice_text(text):
    data = {}
    
    # --- 1. SỐ HÓA ĐƠN ---
    # Ưu tiên tìm số dạng chuẩn (7-8 số), sau đó tìm dạng ngắn hơn
    # Regex xử lý cả lỗi OCR: 'So' thay vì 'Số', dấu ':' bị mờ
    so_hd_patterns = [
        r"(?:Số|So|No)\s*(?:\(No\))?[\.:\s]+([0-9]{3,8})\b",  # Chuẩn: Số: 00123
        r"(?:Số|So)[^0-9]*([0-9]{3,8})",                      # Lỗi: Số00123
        r"\b([0-9]{7})\b"                                     # Fallback: Tìm dãy 7 số đứng riêng (thường là số HD)
    ]
    data["so_hoa_don"] = extract_flexible(so_hd_patterns, text)

    # --- 2. KÝ HIỆU / MẪU SỐ ---
    # Thêm 'Kýhè' (lỗi OCR của bạn), 'Seri'
    ky_hieu_patterns = [
        r"(?:Ký hiệu|Ky hieu|Serial|Seri|Kýhè|Series)[^:0-9A-Z]*[:\s]+([A-Z0-9\/\-]+)",
        r"([A-Z0-9]{1,2}\/[0-9]{2}[A-Z]{1,3})"  # Dạng chuẩn thông tư 78: 1C/23...
    ]
    data["ky_hieu"] = extract_flexible(ky_hieu_patterns, text)

    mau_so_patterns = [
        r"(?:Mẫu số|Mau so|Form|Form No)[^:0-9]*[:\s]+([0-9A-Z\/]+)",
    ]
    data["mau_so"] = extract_flexible(mau_so_patterns, text)

    # --- 3. NGÀY HÓA ĐƠN ---
    # Pattern 1: dd/mm/yyyy
    # Pattern 2: Ngày ... tháng ... năm (bao gồm cả lỗi "Nga...thang...nam")
    ngay_lap_patterns = [
        r"(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{4})",                                              # 24/07/2025
        r"(?:Ngày|Nga|Ngay)[\s:]*(\d{1,2})[\s\/\-\.]+(?:tháng|thang)[\s\/\-\.]*(\d{1,2})[\s\/\-\.]+(?:năm|nam)[\s\/\-\.]*(\d{4})" # Ngày 24 tháng 7...
    ]
    raw_date = extract_flexible(ngay_lap_patterns, text)
    # Chuẩn hóa lại ngày nếu bắt được dạng text
    if raw_date and not re.match(r"\d{1,2}/\d{1,2}/\d{4}", raw_date):
        # Nếu regex 2 bắt được, nó trả về tuple (d, m, y), hàm extract_flexible trả về group đầu.
        # Nên ta cần chạy lại logic ghép chuỗi nếu cần thiết, hoặc đơn giản hóa ở đây:
        d_m_y = re.findall(r"\d+", raw_date) if raw_date else [] # Nếu raw_date là chuỗi
        if not d_m_y: # Nếu logic trên trả về chuỗi text
             # Tìm lại trong text gốc để format đẹp
             match = re.search(r"(?:Ngày|Nga).*?(\d{1,2}).*?(\d{1,2}).*?(\d{4})", text, re.DOTALL | re.IGNORECASE)
             if match:
                 data["ngay_lap"] = f"{match.group(1)}/{match.group(2)}/{match.group(3)}"
             else:
                 data["ngay_lap"] = raw_date
    else:
        data["ngay_lap"] = raw_date

    # --- 4. MÃ SỐ THUẾ (MST) ---
    # Tìm tất cả MST trong văn bản
    # Logic: MST đầu tiên thường là Người Bán, MST thứ 2 (nếu có) là Người Mua
    all_mst = re.findall(r"(?:Mã số thuế|MST|Tax|Code|MstMsv)[^0-9]*([0-9]{10}(?:-[0-9]{3})?)", text, re.IGNORECASE)
    
    data["mst_nguoi_ban"] = all_mst[0] if len(all_mst) > 0 else ""
    data["mst_nguoi_mua"] = all_mst[1] if len(all_mst) > 1 else ""

    # Đặc biệt cho hóa đơn SV: Nếu tìm thấy từ khóa MstMsv hoặc Mã SV, ưu tiên gán vào mst_nguoi_mua
    masv_match = re.search(r"(?:MstMsv|Mã SV|MSSV|Student ID)[^:0-9]*[:\s]*([0-9A-Z]+)", text, re.IGNORECASE)
    if masv_match:
        data["mst_nguoi_mua"] = masv_match.group(1).strip()

    # --- 5. TÊN NGƯỜI BÁN ---
    # Rất khó để chính xác 100%, nhưng thường nằm sau dòng "HÓA ĐƠN" hoặc bắt đầu bằng CÔNG TY / TRƯỜNG
    # Regex này tìm dòng bắt đầu bằng loại hình doanh nghiệp phổ biến
    ten_ban_patterns = [
        r"(CÔNG TY\s[^\n]+)",
        r"(TRƯỜNG\s[^\n]+)",
        r"(CHI NHÁNH\s[^\n]+)",
        r"(DOANH NGHIỆP\s[^\n]+)",
        r"(HỘ KINH DOANH\s[^\n]+)"
    ]
    data["ten_nguoi_ban"] = extract_flexible(ten_ban_patterns, text)

    # --- 6. TÊN NGƯỜI MUA ---
    # Tìm sau các từ khóa chỉ người mua
    ten_mua_patterns = [
        r"(?:Tên đơn vị|Đơn vị|Company Name)[^:]*[:\s]+([^\n]+)", # Doanh nghiệp
        r"(?:Họ tên người mua|Người mua hàng|Buyer|Khách hàng)[^:]*[:\s]+([^\n]+)", # Cá nhân
        r"(?:Người nộp|Họ\.? t[êé]n người nộp)[^:]*[:\s]+([^\n]+)" # Trường học/Dịch vụ công (như ảnh của bạn)
    ]
    data["ten_nguoi_mua"] = extract_flexible(ten_mua_patterns, text)
    # Làm sạch tên (bỏ các ký tự rác cuối dòng như '2%', '&' trong ảnh của bạn)
    if data["ten_nguoi_mua"]:
        data["ten_nguoi_mua"] = re.split(r"(\d+%|&|MstMsv|MST)", data["ten_nguoi_mua"])[0].strip()

    # --- 7. SỐ TIỀN (TỔNG CỘNG) ---
    # Tìm số tiền sau các từ khóa tổng kết. 
    # Hỗ trợ cả số tiền có 'đ' hoặc không, dấu chấm hoặc phẩy.
    tong_tien_patterns = [
        r"(?:Tổng tiền thanh toán|Tổng cộng|Thanh toán|Total Amount|Total)[^0-9]*[:\s]+([\d\.\,\s]+)",
        r"(?:Cộng tiền hàng)[^0-9]*[:\s]+([\d\.\,\s]+)" # Trường hợp hóa đơn bán lẻ đơn giản
    ]
    raw_amount = extract_flexible(tong_tien_patterns, text, is_number=True)
    data["tong_tien_thanh_toan"] = raw_amount

    # --- 8. THÔNG TIN KHÁC (Ngân hàng, Địa chỉ) ---
    # Địa chỉ
    data["dia_chi"] = extract_flexible([r"(?:Địa chỉ|Địachí|Address)[^:]*[:\s]+([^\n]+)"], text)
    
    # Số tài khoản (bao gồm cả lỗi chính tả 'Sd tdi khoan' trong ảnh của bạn)
    data["so_tai_khoan"] = extract_flexible([
        r"(?:Số TK|Số tài khoản|Account No|A\/C|STK|Sd tdi khoan)[^0-9]*([0-9\s\.]{6,20})"
    ], text)

    return data


@csrf_exempt
@api_view(['POST'])
def ocr_receipt(request):
    try:
        if 'file' not in request.FILES:
            return Response({"error": "Chưa có file nào được tải lên."}, status=400)

        file = request.FILES['file']
        hd = HoaDon.objects.create(file_hoa_don=file)
        image_path = hd.file_hoa_don.path

        # 1. Gọi OCR để lấy RAW TEXT (Bỏ qua phần extract trong hàm này nếu có thể, chỉ cần lấy text)
        ai_response_json = call_openai_ocr(image_path) 
        
        # Chuyển chuỗi JSON thành Dict
        extracted_from_ocr = json.loads(ai_response_json)
        
        # Lấy raw_text ra
        raw_text_content = extracted_from_ocr.get("raw_text", "")

        # 2. Dùng hàm parse chuyên biệt để tách dữ liệu từ raw_text
        full_data = parse_minvoice_text(raw_text_content)

        # 3. Cập nhật Database
        hd.ma_so_thue = full_data.get("ma_so_thue")
        hd.ten_cong_ty = full_data.get("ten_cong_ty")
        hd.ngay_hoa_don = full_data.get("ngay_hoa_don")
        hd.so_hoa_don = full_data.get("so_hoa_don")
        hd.tong_tien = full_data.get("tong_tien")
        
        # Lưu thêm các trường khác nếu Model có (ví dụ ký hiệu, mẫu số)
        if hasattr(hd, 'ky_hieu'): hd.ky_hieu = full_data.get("ky_hieu")
        if hasattr(hd, 'mau_so'): hd.mau_so = full_data.get("mau_so")
        
        hd.save()

        # Trả về kết quả đã clean cho Frontend
        return Response({
            "status": "success",
            "data": full_data 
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
