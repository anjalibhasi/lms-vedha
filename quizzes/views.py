from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from groq import Groq
from django.conf import settings
from .models import Quiz, Question, StudentAnswer, Score
from accounts.models import Student
from courses.models import Enrollment  # ← NEW: Import Enrollment to check enrolled courses
import json
import os
import random  # for picking a random course


def get_groq_client():
    api_key = os.environ.get('GROQ_API_KEY') or getattr(settings, 'GROQ_API_KEY', None)
    if not api_key:
        print("[ERROR] Missing GROQ_API_KEY in environment or settings")
        return None

    try:
        client = Groq(api_key=api_key)
        return client
    except Exception as e:
        print(f"[ERROR] Groq client init failed: {e}")
        return None


def generate_ai_questions(topic, num_questions, is_exam=False):
    client = get_groq_client()
    if not client:
        return None

    difficulty = "exam level (challenging)" if is_exam else "quiz level (basic to intermediate)"
    prompt = f"""
Generate **exactly {num_questions}** multiple-choice questions about **{topic}**.
Focus only on important concepts, theory, practical applications, and key topics from this course/subject.
Make questions at {difficulty}.
Each question must have **exactly 4 options** (A, B, C, D) and **exactly one correct answer**.
Return **only clean JSON array** — no markdown, no extra text, no explanation.
Format:
[
  {{"question": "Question text here?", "options": {{"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}}, "correct": "A"}},
  ...
]
"""

    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=getattr(settings, 'GROQ_MODEL', 'groq/compound'),
            temperature=0.7,
            max_tokens=1800,
        )
        raw = completion.choices[0].message.content.strip()

        if raw.startswith("```json"):
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif raw.startswith("```"):
            raw = raw[3:].strip()

        data = json.loads(raw)
        if not isinstance(data, list) or len(data) != num_questions:
            print(f"[ERROR] Invalid response length: {len(data)} instead of {num_questions}. Raw payload: {raw[:500]}")
            return None
        return data

    except json.JSONDecodeError as e:
        print(f"[ERROR] JSON parse failed for Groq response: {e}. Raw: {raw[:1000]}")
        return None
    except Exception as e:
        print(f"[ERROR] Groq request failed: {e}")
        return None


def require_student_login(view_func):
    def wrapper(request, *args, **kwargs):
        if 'student_email' not in request.session:
            messages.error(request, "Please login as a student first.")
            return redirect('login/student/')
        return view_func(request, *args, **kwargs)
    return wrapper


@require_student_login
def start_quiz(request):
    student_email = request.session['student_email']
    
    try:
        student = Student.objects.get(email=student_email)
        
        # Get enrolled courses
        enrolled_courses = Enrollment.objects.filter(student=student, course__is_published=True)
        
        if enrolled_courses.exists():
            # Pick a random enrolled course (or you can sort by recent)
            enrollment = random.choice(enrolled_courses)
            course = enrollment.course
            subject = f"{course.domain} (from enrolled course: {course.title})"
        else:
            subject = student.domain.strip() or "General Knowledge"
            messages.info(request, "No enrolled courses found. Using your profile domain or general knowledge.")
    
    except Student.DoesNotExist:
        subject = "General Knowledge"
        messages.warning(request, "Student profile not found. Using general knowledge.")

    topic = f"{subject} (course-related concepts)"
    num_questions = 5

    questions_data = generate_ai_questions(topic, num_questions, is_exam=False)
    if not questions_data:
        messages.error(request, "Could not generate quiz questions right now. Please try again later.")
        return redirect('student_dashboard')

    quiz = Quiz.objects.create(
        title=f"Quiz on {subject}",
        topic=subject,
        is_exam=False
    )

    for qd in questions_data:
        Question.objects.create(
            quiz=quiz,
            text=qd.get('question', 'No question text'),
            option_a=qd['options'].get('A', 'Option A'),
            option_b=qd['options'].get('B', 'Option B'),
            option_c=qd['options'].get('C', 'Option C'),
            option_d=qd['options'].get('D', 'Option D'),
            correct_option=qd.get('correct', 'A')
        )

    request.session['current_quiz_id'] = quiz.id
    request.session.modified = True

    return render(request, 'quiz.html', {
        'quiz': quiz,
        'questions': quiz.questions.all(),
        'is_exam': False
    })


@require_student_login
def start_exam(request):
    student_email = request.session['student_email']
    
    try:
        student = Student.objects.get(email=student_email)
        
        # Get enrolled courses
        enrolled_courses = Enrollment.objects.filter(student=student, course__is_published=True)
        
        if enrolled_courses.exists():
            enrollment = random.choice(enrolled_courses)
            course = enrollment.course
            subject = f"{course.domain} (from enrolled course: {course.title})"
        else:
            subject = student.domain.strip() or "General Knowledge"
            messages.info(request, "No enrolled courses found. Using your profile domain or general knowledge.")
    
    except Student.DoesNotExist:
        subject = "General Knowledge"
        messages.warning(request, "Student profile not found. Using general knowledge.")

    topic = f"{subject} (course-related concepts)"
    num_questions = 10

    questions_data = generate_ai_questions(topic, num_questions, is_exam=True)
    if not questions_data:
        messages.error(request, "Could not generate exam questions right now. Please try again later.")
        return redirect('student_dashboard')

    exam = Quiz.objects.create(
        title=f"Exam on {subject}",
        topic=subject,
        is_exam=True
    )

    for qd in questions_data:
        Question.objects.create(
            quiz=exam,
            text=qd.get('question', 'No question text'),
            option_a=qd['options'].get('A', 'Option A'),
            option_b=qd['options'].get('B', 'Option B'),
            option_c=qd['options'].get('C', 'Option C'),
            option_d=qd['options'].get('D', 'Option D'),
            correct_option=qd.get('correct', 'A')
        )

    request.session['current_quiz_id'] = exam.id
    request.session.modified = True

    return render(request, 'quiz.html', {
        'quiz': exam,
        'questions': exam.questions.all(),
        'is_exam': True
    })


@require_student_login
def submit_quiz(request):
    if request.method != 'POST' or 'current_quiz_id' not in request.session:
        messages.error(request, "Invalid submission. Please start the quiz again.")
        return redirect('student_dashboard')

    quiz_id = request.session.pop('current_quiz_id', None)
    try:
        quiz = Quiz.objects.get(id=quiz_id)
    except Quiz.DoesNotExist:
        messages.error(request, "Quiz session expired or not found.")
        return redirect('student_dashboard')

    score = 0
    total = quiz.questions.count()

    for q in quiz.questions.all():
        selected = request.POST.get(f'q_{q.id}')
        correct = (selected == q.correct_option) if selected else False
        if correct:
            score += 1

        StudentAnswer.objects.create(
            question=q,
            selected_option=selected or 'N/A',
            is_correct=correct,
            student_email=request.session['student_email']
        )

    score_obj = Score.objects.create(
        quiz=quiz,
        student_email=request.session['student_email'],
        score=score,
        total_questions=total
    )

    messages.success(request, f"{'Exam' if quiz.is_exam else 'Quiz'} submitted! Your score: {score}/{total}")
    return redirect('quizzes:quiz_results_detail', score_id=score_obj.id)


@require_student_login
def submit_exam(request):
    return submit_quiz(request)


@require_student_login
def view_scores(request):
    scores = Score.objects.filter(
        student_email=request.session['student_email']
    ).order_by('-completed_at')

    return render(request, 'scores.html', {'scores': scores})


@require_student_login
def quiz_results(request, score_id=None):
    """Show detailed quiz results with correct/incorrect answers"""
    if score_id:
        # Viewing results from scores page
        try:
            score_obj = Score.objects.get(
                id=score_id,
                student_email=request.session['student_email']
            )
            quiz = score_obj.quiz
            score = score_obj.score
            total = score_obj.total_questions
        except Score.DoesNotExist:
            messages.error(request, "Score not found.")
            return redirect('view_scores')
    else:
        # Viewing results immediately after submission
        quiz_id = request.session.get('last_quiz_id')
        score = request.session.get('last_quiz_score')
        total = request.session.get('last_quiz_total')

        if not quiz_id or score is None or total is None:
            messages.error(request, "No recent quiz results found.")
            return redirect('view_scores')

        try:
            quiz = Quiz.objects.get(id=quiz_id)
        except Quiz.DoesNotExist:
            messages.error(request, "Quiz not found.")
            return redirect('view_scores')

        # Clear session data
        del request.session['last_quiz_id']
        del request.session['last_quiz_score']
        del request.session['last_quiz_total']

    # Get student's answers for this quiz
    student_answers = StudentAnswer.objects.filter(
        question__quiz=quiz,
        student_email=request.session['student_email']
    ).select_related('question')

    # Prepare results data
    results = []
    for answer in student_answers:
        question = answer.question
        results.append({
            'question': question,
            'selected_option': answer.selected_option,
            'correct_option': question.correct_option,
            'is_correct': answer.is_correct,
            'selected_text': get_option_text(question, answer.selected_option),
            'correct_text': get_option_text(question, question.correct_option),
        })

    percentage = round((score / total) * 100, 1) if total > 0 else 0
    dashoffset = round(283 - (283 * percentage / 100), 2)

    context = {
        'quiz': quiz,
        'results': results,
        'score': score,
        'total': total,
        'percentage': percentage,
        'dashoffset': dashoffset,
    }

    return render(request, 'quiz_results.html', context)


def get_option_text(question, option):
    """Helper function to get the text of an option"""
    if option == 'A':
        return question.option_a
    elif option == 'B':
        return question.option_b
    elif option == 'C':
        return question.option_c
    elif option == 'D':
        return question.option_d
    else:
        return 'Not answered'


# ===== TEACHER QUIZ MANAGEMENT =====

def require_teacher_login(view_func):
    """Redirect to teacher login if not authenticated as teacher"""
    def wrapper(request, *args, **kwargs):
        if "teacher_email" not in request.session:
            from django.contrib import messages
            messages.error(request, "Please login as teacher first.")
            return redirect("accounts:teacher_login")
        return view_func(request, *args, **kwargs)
    return wrapper


@require_teacher_login
def manage_quizzes(request):
    """List all quizzes for teacher management"""
    quizzes = Quiz.objects.all().order_by('-created_at')
    return render(request, 'manage_quizzes.html', {
        'quizzes': quizzes,
        'total_quizzes': quizzes.count()
    })


@require_teacher_login
def create_quiz(request):
    """Create a new quiz"""
    if request.method == "POST":
        title = request.POST.get('title', '').strip()
        topic = request.POST.get('topic', '').strip()
        num_questions = int(request.POST.get('num_questions', 5))
        is_exam = request.POST.get('is_exam') == 'on'
        
        if not title or not topic:
            from django.contrib import messages
            messages.error(request, "Title and topic are required.")
            return render(request, 'create_quiz.html')
        
        # Generate AI questions
        questions_data = generate_ai_questions(topic, num_questions, is_exam)
        
        if not questions_data:
            from django.contrib import messages
            messages.error(request, "Failed to generate questions. Please try again.")
            return render(request, 'create_quiz.html')
        
        # Create quiz
        quiz = Quiz.objects.create(
            title=title,
            topic=topic,
            is_exam=is_exam
        )
        
        # Create questions
        for q_data in questions_data:
            Question.objects.create(
                quiz=quiz,
                text=q_data['question'],
                option_a=q_data['options']['A'],
                option_b=q_data['options']['B'],
                option_c=q_data['options']['C'],
                option_d=q_data['options']['D'],
                correct_option=q_data['correct']
            )
        
        from django.contrib import messages
        messages.success(request, f"Quiz '{title}' created with {num_questions} questions.")
        return redirect('quizzes:manage_quizzes')
    
    return render(request, 'create_quiz.html')


@require_teacher_login
def edit_quiz(request, pk):
    """Edit quiz details"""
    quiz = get_object_or_404(Quiz, pk=pk)
    
    if request.method == "POST":
        quiz.title = request.POST.get('title', quiz.title).strip()
        quiz.topic = request.POST.get('topic', quiz.topic).strip()
        quiz.is_exam = request.POST.get('is_exam') == 'on'
        quiz.save()
        
        from django.contrib import messages
        messages.success(request, "Quiz updated successfully.")
        return redirect('quizzes:manage_quizzes')
    
    questions = quiz.questions.all()
    return render(request, 'edit_quiz.html', {
        'quiz': quiz,
        'questions': questions
    })


@require_teacher_login
def delete_quiz(request, pk):
    """Delete a quiz"""
    quiz = get_object_or_404(Quiz, pk=pk)
    
    if request.method == "POST":
        quiz_title = quiz.title
        quiz.delete()
        
        from django.contrib import messages
        messages.success(request, f"Quiz '{quiz_title}' deleted successfully.")
        return redirect('quizzes:manage_quizzes')
    
    return render(request, 'confirm_delete_quiz.html', {'quiz': quiz})


@require_teacher_login
def view_quiz_details(request, pk):
    """View quiz details and questions"""
    quiz = get_object_or_404(Quiz, pk=pk)
    questions = quiz.questions.all()
    scores = Score.objects.filter(quiz=quiz).order_by('-completed_at')
    
    # Calculate statistics
    avg_score = 0
    if scores.exists():
        avg_score = sum(s.score / s.total_questions * 100 for s in scores) / scores.count()
    
    return render(request, 'quiz_details.html', {
        'quiz': quiz,
        'questions': questions,
        'scores': scores,
        'avg_score': round(avg_score, 2),
        'total_attempts': scores.count()
    })