from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='admin_doan_dashboard'),
    path('users/', views.user_list, name='user_list'),
    path('users/edit/<int:user_id>/', views.user_edit, name='user_edit'),
    path('users/delete/<int:user_id>/', views.user_delete, name='user_delete'),
    path('users/add/', views.user_add, name='user_add'),
    path('login/', views.admin_login, name='admin_login'),
    path('logout/', views.admin_logout, name='admin_logout'),
    path('logs/', views.log_list, name='log_list'),
    path("hoa-don/", views.danh_sach_hoa_don, name="admin_hoa_don"),


]
