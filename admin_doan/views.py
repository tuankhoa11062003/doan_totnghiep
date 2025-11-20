from django.shortcuts import render
from doan.models import HoaDon, DangKy
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from doan.models import InvoiceLog
# Create your views here.
def dashboard(request):
    return render(request, 'admin_doan/dashboard.html')

def dashboard(request):
    # Tổng số hóa đơn
    total_invoices = HoaDon.objects.count()

    # Số người dùng đăng ký tài khoản
    total_users = DangKy.objects.count()

    # Hóa đơn lỗi (nếu đã có trường status)
    try:
        total_error_invoices = HoaDon.objects.filter(status="error").count()
    except:
        total_error_invoices = 0  # nếu chưa có trường này

    context = {
        "total_invoices": total_invoices,
        "total_users": total_users,
        "total_error_invoices": total_error_invoices,
    }
    return render(request, "admin_doan/dashboard.html", context)



def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        # kiểm tra trong bảng DangKy
        try:
            user = DangKy.objects.get(username=username, password=password)
        except DangKy.DoesNotExist:
            messages.error(request, "Sai tài khoản hoặc mật khẩu!")
            return render(request, "admin_doan/admin_login.html")

        # kiểm tra quyền
        if user.role != "admin":
            messages.error(request, "Bạn không có quyền truy cập Admin!")
            return render(request, "admin_doan/admin_login.html")

        # Lưu vào session
        request.session["admin_id"] = user.id
        request.session["admin_username"] = user.username

        return redirect("admin_doan_dashboard")

    return render(request, "admin_doan/admin_login.html")


def admin_logout(request):
    request.session.flush()
    return redirect("admin_login")




# Danh sách Users
def user_list(request):
    users = DangKy.objects.all().order_by('-created_at')
    return render(request, "admin_doan/user_list.html", {"users": users})


# Sửa user
def user_edit(request, user_id):
    user = get_object_or_404(DangKy, id=user_id)

    if request.method == "POST":
        user.fullname = request.POST.get("fullname")
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        user.phone = request.POST.get("phone")
        user.role = request.POST.get("role")  # cập nhật quyền
        user.save()

        return redirect("user_list")

    return render(request, "admin_doan/user_edit.html", {"user": user})



# Xóa user
def user_delete(request, user_id):
    user = get_object_or_404(DangKy, id=user_id)
    user.delete()
    return redirect("user_list")
# Thêm user
def user_add(request):
    if request.method == "POST":
        fullname = request.POST.get("fullname")
        username = request.POST.get("username")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        role = request.POST.get("role")
        password = request.POST.get("password")

        DangKy.objects.create(
            fullname=fullname,
            username=username,
            email=email,
            phone=phone,
            role=role,
            password=password,   # bạn nên mã hóa sau
        )

        return redirect("user_list")

    return render(request, "admin_doan/user_add.html")




def log_list(request):
    logs = InvoiceLog.objects.select_related("user", "hoadon").order_by("-timestamp")
    return render(request, "admin_doan/log_list.html", {"logs": logs})

def danh_sach_hoa_don(request):
    hoadons = HoaDon.objects.all().order_by("-thoi_gian_tao")
    return render(request, "admin_doan/danh_sach_hoa_don.html", {"hoadons": hoadons})

