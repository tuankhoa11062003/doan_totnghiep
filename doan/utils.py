from .models import HoaDon
import pytesseract
from PIL import Image
import re
from django.utils import timezone

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def import_from_image(image_path):
    # 1️⃣ Đọc ảnh bằng Tesseract OCR
    text = pytesseract.image_to_string(Image.open(image_path), lang='vie')

    # 2️⃣ Làm sạch nội dung OCR
    text = text.replace("\n", " ").replace("\r", " ").strip()

    # 3️⃣ Dùng regex để trích xuất thông tin chính
    data = {
        "ten_cong_ty": extract_first([
            r"(CÔNG TY\s+[A-Z0-9\s\.,\-&]+)",
            r"(DOANH NGHIỆP\s+[A-Z0-9\s\.,\-&]+)",
            r"(HỘ KINH DOANH\s+[A-Z0-9\s\.,\-&]+)",
        ], text),

        "ma_so_thue": extract_field(text, r"M[ÃA] S[ỐO]\s*THU[ẾE][: ]*([0-9\-]+)"),

        "ngay_hoa_don": extract_field(text, r"NG[ÀA]Y\s*(?:B[ÁA]N|H[ÓO]A[ ]?Ð[ƠƠ]N)?[:\- ]*([0-9/:\-\s]+)"),

        "so_hoa_don": extract_field(text, r"S[ỐO]\s*H[ÓO]A\s*Ð[ƠƠ]N[:\- ]*([A-Z0-9\-]+)"),

        "mau_so": extract_field(text, r"M[ẪA]U\s*S[ỐO][: ]*([0-9A-Z\-]+)"),

        "ky_hieu": extract_field(text, r"K[ÝY]\s*HI[ỆE]U[: ]*([A-Z0-9\-]+)"),

        "dia_chi": extract_field(text, r"Ð[ỊI]A\s*CH[ỈI][: ]*([A-Z0-9\s\.,\-\/]+)"),

        "so_tai_khoan": extract_field(text, r"(?:S[ỐO]\s*T[ÀA]I\s*KHO[ẢA]N|STK)[: ]*([0-9]+)"),

        "tong_tien": extract_first([
            r"T[ỔOÔƠ]NG\s*(?:C[ỘOÔ]NG|TI[ỀE]N|TH[ÀA]NH\s*TO[ÁA]N)[^\d]*([\d.,]+)",
        ], text),
    }

    # 4️⃣ Tạo bản ghi trong DB
    HoaDon.objects.create(
        ma_so_thue=data.get("ma_so_thue"),
        ten_cong_ty=data.get("ten_cong_ty"),
        dia_chi=data.get("dia_chi"),
        so_tai_khoan=data.get("so_tai_khoan"),
        ngay_hoa_don=data.get("ngay_hoa_don"),
        so_hoa_don=data.get("so_hoa_don"),
        mau_so=data.get("mau_so"),
        ky_hieu=data.get("ky_hieu"),
        tong_tien=data.get("tong_tien"),
        thoi_gian_tao=timezone.now(),
    )

    print("✅ Đã import hóa đơn thành công từ ảnh:", image_path)
    return data


def extract_field(text, pattern):
    """Trích giá trị đầu tiên khớp regex"""
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip() if match else None


def extract_first(patterns, text):
    """Thử nhiều regex khác nhau và trả về cái đầu tiên khớp"""
    for p in patterns:
        value = extract_field(text, p)
        if value:
            return value
    return None

def extract_fields(text):

    def find(pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else None

    # Mã số thuế (010..., 03..., 05...)
    ma_so_thue = find(r"(mã\s*số\s*thuế|mst|tax\s*code)[^\d]*(\d{10,13})")

    # Tên công ty: lấy dòng sau từ khoá
    ten_cong_ty = find(r"(công\s*ty|cty|enterprise|buyer.?s name)[\s:]*([A-Z0-9\s\.,\-\/]+)")

    # Ngày hóa đơn
    ngay_hoa_don = find(r"(ngày|date)[^\d]*(\d{1,2}[\/\.-]\d{1,2}[\/\.-]\d{2,4})")

    # Số hóa đơn
    so_hoa_don = find(r"(số\s*hóa\s*đơn|invoice\s*no)[^\d]*(\d{6,})")

    # Tổng tiền: lấy số lớn nhất có dạng xxx.xxx.xxx
    tong_tien_match = re.findall(r"(\d{1,3}(?:[\.,]\d{3})+(?:[\.,]\d{1,2})?)", text)
    tong_tien = max(tong_tien_match, key=lambda x: len(x)) if tong_tien_match else None

    return {
        "ma_so_thue": ma_so_thue,
        "ten_cong_ty": ten_cong_ty,
        "ngay_hoa_don": ngay_hoa_don,
        "so_hoa_don": so_hoa_don,
        "tong_tien": tong_tien,
    }
