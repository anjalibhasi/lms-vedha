from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from accounts.models import Student
from quizzes.models import Score
from courses.models import Enrollment, CourseModule, Certificate  # ← NEW: track per course
from .models import StudentProgress, SubjectProgress


def require_student_login(view_func):
    def wrapper(request, *args, **kwargs):
        if 'student_email' not in request.session:
            messages.error(request, "Please login as a student first.")
            return redirect('login/student/')
        return view_func(request, *args, **kwargs)
    return wrapper


@require_student_login
def progress_dashboard(request):
    student_email = request.session.get('student_email')
    if not student_email:
        messages.error(request, "Session expired. Please login again.")
        return redirect('login/student/')

    try:
        student = Student.objects.get(email=student_email)
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect('student_dashboard')

    # Get or create main progress record
    progress, _ = StudentProgress.objects.get_or_create(student=student)

    # Get all enrolled courses
    enrollments = Enrollment.objects.filter(student=student).select_related('course')

    # Update overall progress from enrolled courses
    total_progress = 0
    course_count = 0

    for enrollment in enrollments:
        course = enrollment.course
        modules = course.modules.all()
        total_modules = modules.count()

        if total_modules == 0:
            enrollment.progress = 0
            enrollment.save()
            continue

        # Example: progress = completed modules / total modules
        # (you can improve by tracking actual "completed" flag per module later)
        # For now: use quiz scores in course + simple count
        course_scores = Score.objects.filter(
            student_email=student_email,
            quiz__topic__icontains=course.domain  # rough match – improve if needed
        )
        if course_scores.exists():
            avg_score = sum(s.score / s.total_questions for s in course_scores) / course_scores.count() * 100
        else:
            avg_score = 0

        enrollment.progress = round(avg_score, 1)
        
        # Check if course is completed (progress >= 100%) and generate certificate
        if enrollment.progress >= 100 and not enrollment.completed:
            enrollment.completed = True
            enrollment.save()
            
            # Generate certificate
            grade = 'A'  # Default grade, could be calculated based on performance
            if avg_score >= 90:
                grade = 'A+'
            elif avg_score >= 80:
                grade = 'A'
            elif avg_score >= 70:
                grade = 'B+'
            elif avg_score >= 60:
                grade = 'B'
            else:
                grade = 'C'
            
            Certificate.objects.get_or_create(
                student=student,
                course=course,
                enrollment=enrollment,
                defaults={'grade': grade}
            )
        
        enrollment.save()

        total_progress += enrollment.progress
        course_count += 1

    # Overall progress = average of all course progresses
    if course_count > 0:
        progress.overall_progress = round(total_progress / course_count, 1)
    else:
        progress.overall_progress = 0
    progress.save()

    # Subject/Topic-wise progress (from quizzes + courses)
    subject_data = {}
    for score in Score.objects.filter(student_email=student_email):
        topic = score.quiz.topic or "Uncategorized"
        if topic not in subject_data:
            subject_data[topic] = {'total_score': 0, 'total_questions': 0, 'count': 0, 'last': score.completed_at}
        subject_data[topic]['total_score'] += score.score
        subject_data[topic]['total_questions'] += score.total_questions
        subject_data[topic]['count'] += 1
        if not subject_data[topic]['last'] or score.completed_at > subject_data[topic]['last']:
            subject_data[topic]['last'] = score.completed_at

    # Update subject progress records
    for subj, data in subject_data.items():
        avg = (data['total_score'] / data['total_questions']) * 100 if data['total_questions'] > 0 else 0
        SubjectProgress.objects.update_or_create(
            progress=progress,
            subject=subj,
            defaults={
                'average_score': round(avg, 1),
                'quizzes_taken': data['count'],
                'last_attempt': data['last']
            }
        )

    subject_progress_list = progress.subject_progress.all().order_by('-average_score')

    context = {
        'student': student,
        'progress': progress,
        'subject_progress': subject_progress_list,
        'enrollments': enrollments,  # Show course-wise progress
        'recent_scores': Score.objects.filter(student_email=student_email).order_by('-completed_at')[:5],
    }
    return render(request, 'progress_dashboard.html', context)