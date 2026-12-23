from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup, name= 'signup'),
    path('login/',auth_views.LoginView.as_view(template_name='registration/login.html'),name='login'),
    path('dashboard/', views.dashboard, name= 'dashboard'),
    path('complete-profile/', views.complete_profile, name='complete_profile'),
    path('verify-email/<str:token>/', views.verify_email, name='verify_email'),
    path('email-verification-sent/', views.email_verification_sent, name='email_verification_sent'),
    path('email-verification-required/', views.email_verification_required, name='email_verification_required'),
    path('learning-levels/', views.learning_levels, name = 'learning_levels'),
    path('programmes/<int:programme_id>/', views.programme_detail , name='programme_detail'),
    path('subjects/<int:subject_id>/', views.subject_detail, name='subject_detail'),
    path('modules/<int:module_id>/', views.module_detail, name='module_detail'),
    path('lessons/<int:lesson_id>/',views.lesson_detail,name='lesson_detail'),
    path('assessments/<int:assessment_id>/', views.assessment_detail, name='assessment_detail'),
    path('assessment-history/', views.assessment_history, name='assessment_history'),
    path('post-verification-redirect/', views.post_verification_redirect, name='post_verification_redirect'),
]
