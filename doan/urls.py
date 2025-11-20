from django.urls import path
from . import views
from .views import ocr_receipt
from django.contrib import admin

urlpatterns = [
    path('', views.login_page, name='login'),     # Trang mặc định là login
    path('login/', views.login_page, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_page, name='register'),
    path('home/', views.home, name='home'),
    path('export-excel/', views.export_to_excel, name='export_excel'),
    path('lich-su/', views.lich_su, name='lich_su'),
    path('chinh-sach/', views.chinh_sach, name='chinh_sach'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password, name='reset_password'),
    path('ocr/', views.ocr_receipt, name='ocr_receipt'),
    
    

]

