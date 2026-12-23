from django.urls import path
from . import views

urlpatterns = [
    path('student/progress/', views.progress_dashboard, name='progress_dashboard'),
]