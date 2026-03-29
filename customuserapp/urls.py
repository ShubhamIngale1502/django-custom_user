from django.urls import path
from .views import register_view, login_view, logout_view,show_view, recreate_password, recreate_password_confirm_view, recreate_password_done_view, password_reset_complete_view,edit_profile,view_profile

urlpatterns = [
    path('register/',register_view, name='register'),
    path('show/',show_view, name='show'),
    path('login/',login_view,name='login'),
    path('logout/',logout_view,name='logout'),
    path('password-reset/', recreate_password, name='password_reset'),
    path('password-reset-done/', recreate_password_done_view, name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/', recreate_password_confirm_view, name='password_reset_confirm'),
    path('password-reset-complete/', password_reset_complete_view, name='password_reset_complete'),
    path('profile/edit/',edit_profile, name='edit_profile'),
    path('profile/',view_profile, name='profile_view'),
]