from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from .models import Student, Teacher
import logging
import os
from groq import Groq
from courses.models import Enrollment
# Temporary fix - not ideal long-term
from courses.views import require_student_login

logger = logging.getLogger(__name__)

def role_select(request):
    return render(request, 'role_select.html')

def student_register(request):
    if request.method == "POST":
        Student.objects.create(
            name=request.POST['name'],
            email=request.POST['email'],
            password=request.POST['password'],
            gender=request.POST['gender'],
            domain=request.POST['domain']
        )
        return redirect('/login/student/')
    return render(request, 'student_register.html')

def teacher_register(request):
    if request.method == "POST":
        Teacher.objects.create(
            name=request.POST['name'],
            email=request.POST['email'],
            password=request.POST['password'],
            gender=request.POST['gender']
        )
        return redirect('/login/teacher/')
    return render(request, 'teacher_register.html')

def student_login(request):
    if request.method == "POST":
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        
        # Check if email exists
        student = Student.objects.filter(email=email).first()
        
        if not student:
            from django.contrib import messages
            messages.error(request, 'Email not found. Please register first.')
            return render(request, 'login.html')
        
        # Check if password is correct
        if student.password != password:
            from django.contrib import messages
            messages.error(request, 'Incorrect password. Please try again.')
            return render(request, 'login.html')
        
        # Both email and password are correct
        request.session['student_email'] = email
        from django.contrib import messages
        messages.success(request, f'Welcome back, {student.name}!')
        return redirect('/student/dashboard/')
    
    return render(request, 'login.html')

def teacher_login(request):
    if request.method == "POST":
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        
        # Check if email exists
        teacher = Teacher.objects.filter(email=email).first()
        
        if not teacher:
            from django.contrib import messages
            messages.error(request, 'Email not found. Please register first.')
            return render(request, 'login.html')
        
        # Check if password is correct
        if teacher.password != password:
            from django.contrib import messages
            messages.error(request, 'Incorrect password. Please try again.')
            return render(request, 'login.html')
        
        # Both email and password are correct
        request.session['teacher_email'] = email
        from django.contrib import messages
        messages.success(request, f'Welcome back, {teacher.name}!')
        return redirect('/teacher/dashboard/')
    
    return render(request, 'login.html')

def student_dashboard(request):
    return render(request, 'student_dashboard.html')

def teacher_dashboard(request):
    return render(request, 'teacher_dashboard.html')

def student_chatbot_page(request):
    from django.middleware.csrf import get_token
    get_token(request)  # Ensure CSRF token is set
    return render(request, 'student_chatbot.html')

def chatbot_response(request):
    if 'student_email' not in request.session:
        return JsonResponse(
            {'error': 'Please log in as a student to use the chatbot.'},
            status=401,
        )

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    question = request.POST.get('question')
    if not question:
        return JsonResponse({'error': 'No question provided'}, status=400)

    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        return JsonResponse({'error': 'Groq API key is not configured'}, status=500)

    try:
        client = Groq(api_key=api_key)

        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a very knowledgeable, helpful and truthful AI assistant. "
                        "You can answer questions about **any topic in the universe** — science, history, "
                        "mathematics, philosophy, current events, technology, literature, languages, "
                        "geography, biology, physics, chemistry, psychology, economics, art, music, "
                        "sports, cooking, health, law, programming, and everything else. "
                        "Answer in a clear, concise, friendly and encouraging way. "
                        "Use examples when helpful. If you're not sure about something, say so honestly. "
                        "Never refuse to answer due to topic restrictions."
                    )
                },
                {
                    "role": "user",
                    "content": question,
                }
            ],
            model=settings.GROQ_CHAT_MODEL,
            temperature=0.7,
            max_tokens=700,
            top_p=0.9,
        )

        response_text = chat_completion.choices[0].message.content
        return JsonResponse({'response': response_text})

    except Exception as e:
        logger.exception('Groq chatbot request failed')
        if getattr(e, 'status_code', None) == 401:
            return JsonResponse(
                {'error': 'The Groq API key is invalid. Update GROQ_API_KEY in your .env file and restart Django.'},
                status=503,
            )
        return JsonResponse(
            {'error': 'The AI service is temporarily unavailable. Please try again shortly.'},
            status=502,
        )

@require_student_login
def student_profile(request):
    # Get current student from session
    student = get_object_or_404(Student, email=request.session["student_email"])
    
    # Get only enrolled courses
    enrollments = Enrollment.objects.filter(student=student).select_related('course')
    
    context = {
        'student': student,
        'enrollments': enrollments,
    }
    return render(request, 'profile.html', context)