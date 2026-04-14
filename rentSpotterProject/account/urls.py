from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.RegisterView, name='register'),
    path('login/', views.LoginView, name='login'),
    path('logout/', views.LogoutView, name='logout'),
    path('verify-otp/<uuid:token>/', views.VerifyOtpView, name='verify_otp'),
    # path('forgot-password/', views.ForgotPassword, name='forgot-password'),
    # path('password-reset-sent/<str:reset_id>/', views.PasswordResetSent, name='password-reset-sent'),
    # path('reset-password/<str:reset_id>/', views.ResetPassword, name='reset-password'),
    path('profile/', views.ProfileView, name='profile'),
]
