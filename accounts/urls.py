from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path('', views.role_select, name='role_select'),
    path('register/student/', views.student_register, name='student_register'),
    path('register/teacher/', views.teacher_register, name='teacher_register'),
    path('login/student/', views.student_login, name='student_login'),
    path('login/teacher/', views.teacher_login, name='teacher_login'),
    
    # Dashboards
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    
    # Chatbot pages
    path('student/chatbot/', views.student_chatbot_page, name='student_chatbot_page'),
    path('student/chatbot/ask/', views.chatbot_response, name='chatbot_ask'),

    path('student/profile/', views.student_profile, name='student_profile'),
]