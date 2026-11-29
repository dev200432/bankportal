from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('transfer/', views.transfer_money, name='transfer_money'),
    path('toggle-card/', views.toggle_card_block, name='toggle_card'),
    path('services/<slug:slug>/', views.service_detail, name='service_detail'),
]