from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from groq import Groq
from django.conf import settings
from accounts.models import Student
from quizzes.models import Score  
from quizzes.models import Quiz, Question # Assume you have Score model from quiz module
from .models import LearningPath, PerformanceLog
from quizzes.views import generate_ai_questions
import os
import json

def require_student_login(func):
    def wrapper(request, *args, **kwargs):
        if 'student_email' not in request.session:
            messages.error(request, "Please login as student first.")
            return redirect('login/student/')
        return func(request, *args, **kwargs)
    return wrapper

@require_student_login
def personalized_dashboard(request):
    student_email = request.session['student_email']
    student = Student.objects.get(email=student_email)
    scores = Score.objects.filter(student_email=student_email).order_by('-completed_at')[:5]  # Last 5 scores
    path = LearningPath.objects.filter(student=student).first()  # Get or create path
    if not path:
        path = LearningPath.objects.create(student=student, recommended_topics="[]", progress=0)
    
    recommendations = json.loads(path.recommended_topics) if path.recommended_topics else []
    
    context = {
        'student': student,
        'scores': scores,
        'recommendations': recommendations,
        'progress': path.progress
    }
    return render(request, 'personalized_dashboard.html', context)

@require_student_login
def generate_recommendations(request):
    student_email = request.session['student_email']
    student = Student.objects.get(email=student_email)
    domain = student.domain or "General Front-End Development"
    api_key = os.environ.get('GROQ_API_KEY') or getattr(settings, 'GROQ_API_KEY', None)
    if not api_key:
        messages.error(request, "AI service unavailable.")
        return redirect('personalized_dashboard')

    client = Groq(api_key=api_key)

    # Get past performance
    logs = PerformanceLog.objects.filter(student=student)
    weak_topics = [log.topic for log in logs if log.score < 70]  # Example: weak if <70%
    weak_summary = ", ".join(weak_topics) or "no weak areas identified yet"

    prompt = f"""
You are a learning path AI advisor. 
Student's course: {domain}.
Weak areas from past quizzes: {weak_summary}.
Recommend 5-7 specific topics or subtopics to study next.
Make recommendations personalized, progressive (easy to advanced), and focused on improvement.
Output only JSON: {{"recommendations": ["Topic 1 - Brief reason", "Topic 2 - Brief reason", ...]}}
"""

    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=getattr(settings, 'GROQ_MODEL', 'groq/compound'),
            temperature=0.7,
            max_tokens=600,
        )
        raw = completion.choices[0].message.content.strip()
        data = json.loads(raw)
        recommendations = data.get('recommendations', [])

        # Update learning path
        path = LearningPath.objects.filter(student=student).first()
        path.recommended_topics = json.dumps(recommendations)
        path.progress = min(path.progress + 10, 100)  # Example progress update
        path.save()

        messages.success(request, "Personalized recommendations generated!")
    except Exception as e:
        messages.error(request, f"Failed to generate recommendations: {str(e)}")

    return redirect('personalized_dashboard')

@require_student_login
def start_adaptive_quiz(request):
    student_email = request.session['student_email']
    
    try:
        student = Student.objects.get(email=student_email)
        domain = student.domain.strip() if student.domain else "General Knowledge"
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please login again.")
        return redirect('student_dashboard')

    # Identify weak areas from past scores (example logic)
    weak_topics = []
    scores = Score.objects.filter(student_email=student_email)
    for score in scores:
        if score.score < 70:  # Adjust threshold as needed
            weak_topics.append(score.quiz.topic)

    weak_summary = ", ".join(set(weak_topics)) if weak_topics else "mixed topics"
    topic = f"{domain}, focusing on weak areas: {weak_summary}"

    # Generate questions
    questions_data = generate_ai_questions(topic, num_questions=5, is_exam=False)
    
    if not questions_data:
        messages.error(request, "Could not generate adaptive questions right now. Try again later or check your Groq API key.")
        return redirect('personalized_dashboard')

    # Create adaptive quiz
    adaptive_quiz = Quiz.objects.create(
        title=f"Adaptive Quiz - {domain} (Weak Areas Focus)",
        topic=topic,
        is_exam=False
    )

    for qd in questions_data:
        Question.objects.create(
            quiz=adaptive_quiz,
            text=qd.get('question', 'No question text'),
            option_a=qd['options'].get('A', 'Option A'),
            option_b=qd['options'].get('B', 'Option B'),
            option_c=qd['options'].get('C', 'Option C'),
            option_d=qd['options'].get('D', 'Option D'),
            correct_option=qd.get('correct', 'A')
        )

    # Store in session for submission
    request.session['current_quiz_id'] = adaptive_quiz.id
    request.session.modified = True

    return render(request, 'quiz.html', {
        'quiz': adaptive_quiz,
        'questions': adaptive_quiz.questions.all(),
        'is_exam': False,
        'is_adaptive': True  # Optional flag for template if needed
    })