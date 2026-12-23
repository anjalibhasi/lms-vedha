from django.urls import path
from . import views

app_name = 'quizzes'

urlpatterns = [
    path('student/quiz/start/',   views.start_quiz,   name='start_quiz'),
    path('student/quiz/submit/',  views.submit_quiz,  name='submit_quiz'),
    path('student/quiz/results/', views.quiz_results, name='quiz_results'),
    path('student/quiz/results/<int:score_id>/', views.quiz_results, name='quiz_results_detail'),
    path('student/exam/start/',   views.start_exam,   name='start_exam'),
    path('student/exam/submit/',  views.submit_exam,  name='submit_exam'),
    path('student/scores/',       views.view_scores,  name='view_scores'),
    
    # Teacher quiz management
    path('teacher/manage/', views.manage_quizzes, name='manage_quizzes'),
    path('teacher/create/', views.create_quiz, name='create_quiz'),
    path('teacher/<int:pk>/edit/', views.edit_quiz, name='edit_quiz'),
    path('teacher/<int:pk>/delete/', views.delete_quiz, name='delete_quiz'),
    path('teacher/<int:pk>/details/', views.view_quiz_details, name='quiz_details'),
]