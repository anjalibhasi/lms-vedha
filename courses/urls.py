from django.urls import path
from . import views
app_name = "courses"

urlpatterns = [
    # Student views
    path('student/courses/', views.course_list, name='course_list'),
    path('student/courses/<int:pk>/', views.course_detail, name='course_detail'),
    path('student/courses/<int:pk>/enroll/', views.enroll_course, name='enroll_course'),
    path('student/my-courses/', views.my_courses, name='my_courses'),
     path('course/<int:pk>/unenroll/', views.unenroll, name='unenroll'),
    path('student/certificates/', views.my_certificates, name='my_certificates'),
    path('student/certificate/<str:certificate_id>/', views.view_certificate, name='view_certificate'),
    path('student/certificate/<str:certificate_id>/download/', views.download_certificate, name='download_certificate'),
    # Teacher views
    path('teacher/courses/', views.teacher_courses, name='teacher_courses'),
    path('teacher/courses/<int:pk>/enrollments/', views.course_enrollments, name='course_enrollments'),
    path('teacher/courses/create/', views.create_course, name='create_course'),
    path('teacher/courses/<int:pk>/generate-structure/', views.generate_structure, name='generate_structure'),
    path('teacher/courses/<int:pk>/edit/', views.edit_course, name='edit_course'),
    path('teacher/courses/<int:pk>/delete/', views.delete_course, name='delete_course'),
    path('teacher/courses/<int:pk>/publish/', views.publish_course, name='publish_course'),
    path('teacher/courses/<int:module_pk>/materials/', views.view_module_materials, name='view_module_materials'),
    path('teacher/courses/<int:module_pk>/upload-material/', views.upload_material, name='upload_material'),
]