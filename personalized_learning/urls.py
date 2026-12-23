from django.urls import path
from . import views

urlpatterns = [
    path('student/personalized/', views.personalized_dashboard, name='personalized_dashboard'),
    path('student/personalized/recommend/', views.generate_recommendations, name='generate_recommendations'),
    path('student/personalized/adaptive-quiz/', views.start_adaptive_quiz, name='start_adaptive_quiz'),
]