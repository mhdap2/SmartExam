# config/urls.py

from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from exams import views as exam_views

urlpatterns = [
    path('admin/', admin.site.urls),
    # Logout route – using custom view for reliable redirect
    path('logout/', exam_views.custom_logout, name='logout'),
    # Authentication: login and password change
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('password/change/', exam_views.LocalPasswordChangeView.as_view(), name='password_change'),
    path('password/change/done/', auth_views.PasswordChangeDoneView.as_view(template_name='registration/password_change_done.html'), name='password_change_done'),
    # Include exams app URLs
    path('', include(('exams.urls', 'exams'), namespace='exams')),
]